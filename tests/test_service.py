"""ADR-0005 decisions 1 and 2: the endpoint's one service, tested in process with a child of the tests' own that
dies, hangs and ends well. The supervisor's clock and its waits are replaced; a real wait is a moment alone, to
let a real child start or end. Nothing here touches the system outside the test's own folder."""

import ast
import io
import json
import http.server
import os
import socket
import subprocess
import sys
import stat
import threading
import time
import types

from raqib import eventlog, host

import pytest

from raqib2 import agent, cli, service
from raqib2 import engine as carried
from raqib2 import policy as policy_
from raqib2.server import api, store

HUNG = 120   # ADR-0023 S-1: seconds after which a wait for an event that never came fails its test, and nothing else

CHILD = """
import os, signal, sys, time
mode, log = sys.argv[1], sys.argv[2]
def write(text):
    with open(log, "a") as handle:
        handle.write(text + "\\n")
write("start %d" % os.getpid())
if mode == "die":
    sys.exit(3)
if mode == "hang":
    signal.signal(signal.SIGTERM, signal.SIG_IGN)
def ended(signum, frame):
    write("stopped")
    sys.exit(0)
if mode == "well":
    signal.signal(signal.SIGTERM, ended)
write("ready")
deadline = time.monotonic() + 60
while time.monotonic() < deadline:
    time.sleep(0.02)
sys.exit(9)
"""


class Clock:
    """The supervisor's clock and its waits: a wait moves the clock, and lets a real moment pass."""

    def __init__(self):
        self.t = 1800000000.0
        self.slept = []

    def now(self):
        return self.t

    def sleep(self, seconds):
        self.slept.append(seconds)
        self.t += seconds
        time.sleep(0.001)


class Wire:
    """A console of the tests' own: every beat heard, every line taken."""

    def __init__(self):
        self.sent = []

    def __call__(self, method, url, headers, body, **bound):
        given = json.loads(body)
        path = url.rsplit("/", 1)[1]
        self.sent.append((path, given))
        if path == "beat":
            return 200, b'{"word": "heard"}'
        return 200, json.dumps({"word": "lines", "count": given["from"] + len(given["lines"])}).encode("ascii")

    def beats(self):
        return [given for path, given in self.sent if path == "beat"]


CLOCK = None


@pytest.fixture(autouse=True)
def the_clock(monkeypatch):
    """One clock for the supervisor (its wall and its forward clock) and the agent's own, replaced together."""
    global CLOCK
    CLOCK = Clock()
    monkeypatch.setattr(agent, "now", CLOCK.now)
    return CLOCK


def until(test):
    """A real child's start or end: looked at for a moment at a time, HUNG seconds at most (S-1)."""
    end = time.monotonic() + HUNG
    while time.monotonic() < end:
        if test():
            return True
        time.sleep(0.005)
    return False


def lines_of(log):
    try:
        with open(log) as handle:
            return handle.read().splitlines()
    except FileNotFoundError:
        return []


def supervisor(tmp_path, mode, transport=None, home=None):
    child = tmp_path / "child.py"
    child.write_text(CHILD)
    log = str(tmp_path / "child.log")
    clock, out = CLOCK, io.StringIO()
    s = service.Supervisor(home or str(tmp_path / "agent"), command=[sys.executable, str(child), mode, log],
                           now=clock.now, mono=clock.now, sleep=clock.sleep, out=out, output=subprocess.DEVNULL,
                           transport=transport, version=lambda: carried.VERSION)   # what its bundle carried
    return s, clock, out, log


def enrolled_home(tmp_path):
    home = tmp_path / "agent"
    os.makedirs(str(home), mode=0o700)
    os.chmod(str(home), 0o700)
    agent.write_private(str(home / agent.CREDENTIAL), b"a-credential\n")
    state = {"server": "https://console.example", "name": "alpha-laptop.example", "ca": None, "events": "elsewhere",
             "enrolled": True, "gaps": [], "cursor": None}
    agent.write_private(str(home / agent.STATE), json.dumps(state).encode("ascii"))
    return str(home)


def test_a_child_that_dies_is_started_again_after_a_wait_that_grows_to_a_minute_each_death_said_at_once(tmp_path):
    s, clock, out, log = supervisor(tmp_path, "die")
    s.prepare()
    s.start()
    for n in range(1, 9):
        assert until(lambda: s.child.poll() is not None)
        assert s.look() is True
        assert s.deaths == n and s.child is None
        said = out.getvalue().splitlines()[-1]
        assert "the engine's watch ended with code 3" in said and "its end %d under this service" % n in said
        assert s.look() is False and s.child is None   # not before its wait
        clock.t = s.restart_at
        s.look()
        assert s.child is not None
    assert s.restarts == [1, 2, 4, 8, 16, 32, 60, 60]
    assert until(lambda: len([line for line in lines_of(log) if line.startswith("start ")]) == 9)
    code, lines = agent.Agent(s.home).status()
    assert code == 2 and lines[0].endswith(": the service runs and waits to be enrolled")
    s.stop()
    code, lines = agent.Agent(s.home).status()
    assert code == 2 and lines[0].endswith(": the service stopped, and waited to be enrolled")
    assert any("ended 8 time(s) under it" in line for line in lines)
    assert len(s.unsaid) == 8   # kept for the sender until it is enrolled


def test_deaths_seen_while_not_enrolled_are_bounded_and_the_rest_said_as_dropped_once_enrolled(tmp_path):
    wire = Wire()
    s, clock, out, log = supervisor(tmp_path, "die", transport=wire, home=enrolled_home(tmp_path))
    s.prepare()
    for _ in range(agent.GAPS_MOST + 5):   # as where no sender's pass followed: a home not enrolled yet
        s.died(3, 0)
    assert len(s.unsaid) == agent.GAPS_MOST and s.unsaid_dropped == 5 and s.deaths == agent.GAPS_MOST + 5
    s.send(force=True)
    first = wire.beats()[-1]
    assert len(first["gaps"]) == agent.GAPS_MOST and {g["kind"] for g in first["gaps"]} == {service.ENDED}
    assert s.unsaid == [] and s.unsaid_dropped == 0
    s.send(force=True)   # the agent's own bound: what did not fit one beat is said in the next
    assert {"kind": "dropped", "detail": "5 gaps more were found and not kept"} in wire.beats()[-1]["gaps"]


def test_a_child_that_lived_long_begins_the_wait_again_at_the_first(tmp_path):
    s, clock, out, log = supervisor(tmp_path, "die")
    s.prepare()
    s.wait = 32
    s.start()
    clock.t += service.STEADY
    assert until(lambda: s.child.poll() is not None)
    s.look()
    assert s.restarts == [service.WAIT_FIRST]
    s.stop()


def test_a_death_is_said_to_the_console_in_the_same_tick_and_the_engine_down_in_every_beat(tmp_path):
    wire = Wire()
    s, clock, out, log = supervisor(tmp_path, "die", transport=wire, home=enrolled_home(tmp_path))
    s.prepare()
    s.start()
    s.send()
    before = len(wire.beats())
    assert until(lambda: s.child.poll() is not None)
    died = s.look()
    s.send(force=died)
    beats = wire.beats()
    assert len(beats) == before + 1
    last = beats[-1]
    assert [gap["kind"] for gap in last["gaps"]] == [service.ENDED]
    assert "ended with code 3" in last["gaps"][0]["detail"]
    assert any(b.startswith(service.NOT_RUNNING) for b in last["blind"])
    assert last["file"].endswith(service.engine_events(s.home))   # the sender reads the engine's file in its home
    assert set(api.GAP_KINDS) >= {service.ENDED, service.STOPPED}   # kinds the console takes
    s.stop()
    stopped = wire.beats()[-1]
    assert [gap["kind"] for gap in stopped["gaps"]] == [service.STOPPED]
    assert any("the service stopped" in b for b in stopped["blind"])


def test_at_its_stop_a_child_that_ends_well_is_stopped_and_the_last_beat_says_so(tmp_path):
    wire = Wire()
    s, clock, out, log = supervisor(tmp_path, "well", transport=wire, home=enrolled_home(tmp_path))
    s.prepare()
    s.start()
    assert until(lambda: "ready" in lines_of(log))
    s.send()
    s.stop()
    assert lines_of(log)[-1] == "stopped"
    words = out.getvalue()
    assert ("the engine's watch was asked to end and ended within %d s, its feeds closed as at a person's interrupt: "
            "it ended with code 0" % service.ASK_WAIT) in words   # ADR-0014 I-2: asked first
    assert words.splitlines()[-1] == "raqib2 agent service: stopped"
    assert not os.path.lexists(service.ask_path(s.home))   # an asking not taken is never left for the next
    last = wire.beats()[-1]
    assert last["gaps"][0]["kind"] == service.STOPPED and "ended with code 0" in last["gaps"][0]["detail"]
    code, lines = agent.Agent(s.home).status()
    assert code == agent.ENGINE_NOT_KNOWN and any("the service stopped at" in line for line in lines)


def test_at_its_stop_a_child_that_hangs_is_killed_after_its_wait_by_the_replaced_clock(tmp_path):
    s, clock, out, log = supervisor(tmp_path, "hang")
    s.prepare()
    s.start()
    pid = s.child.pid
    assert until(lambda: "ready" in lines_of(log))
    started = clock.t
    s.stop()
    assert clock.t - started >= service.ASK_WAIT   # ADR-0014 I-2: asked, waited for within its bound, then hard
    assert ("the engine's watch was asked to end and did NOT end within %d s: it was killed (SIGKILL), its run cut, "
            "not closed" % service.ASK_WAIT) in out.getvalue()
    last = [line for line in out.getvalue().splitlines() if "the service stopped at" in line][-1]
    assert "did NOT end within" in last   # said in the line, and in the last beat's gap with it
    assert "stopped" not in lines_of(log)
    try:
        os.kill(pid, 0)
        alive = True
    except ProcessLookupError:
        alive = False
    assert not alive


def test_the_loop_runs_its_child_and_its_sender_and_ends_with_its_stop(tmp_path):
    wire = Wire()
    s, clock, out, log = supervisor(tmp_path, "well", transport=wire, home=enrolled_home(tmp_path))
    assert s.run(ticks=5) == 0
    words = out.getvalue().splitlines()
    assert words[0].startswith("raqib2 agent service: begins over ")
    assert "the engine's watch started (pid" in words[1]
    assert words[-1] == "raqib2 agent service: stopped"
    assert wire.beats() and wire.beats()[-1]["gaps"][-1]["kind"] == service.STOPPED
    assert clock.slept[:5] == [service.TICK] * 5


def test_the_child_is_the_engine_s_own_host_watch_its_home_inside_the_agent_s(tmp_path):
    home = str(tmp_path / "agent")
    s = service.Supervisor(home)
    assert s.command == [sys.executable, "-I", "-B", "-m", "raqib", "watch", "--host", "--no-page", "--no-notify",
                         "--record-most", str(32 * 1024 * 1024)]
    assert s.environ == {"HOME": os.path.join(home, "engine"), "PATH": service.ENGINE_PATH, "LANG": "C.UTF-8"}
    assert service.engine_events(home) == os.path.join(host.host_dir(os.path.join(home, "engine")), eventlog.NAME)
    engine_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "engine")
    done = subprocess.run([sys.executable, "-m", "raqib", "watch", "--help"], capture_output=True, text=True,
                          timeout=60, cwd=engine_dir)   # ADR-0006 A-4: the engine of engine/ and no other
    assert done.stdout.startswith("usage: raqib watch ")
    for word in ("[--host]", "[--no-page]", "[--no-notify]", "[--record-most BYTES]"):
        assert word in done.stdout, word


def test_the_supervisor_signals_nothing_but_its_own_child():
    """And (P4.5b, ADR-0015 A-9, G-4) the group its own child leads - its helpers, the product's own children - in
    group_ended alone, called with the child's own number alone."""
    with open(service.__file__, encoding="ascii") as handle:
        source = handle.read()
    tree = ast.parse(source)
    grouped = next(f for f in tree.body if isinstance(f, ast.FunctionDef) and f.name == "group_ended")
    inside = {id(node) for node in ast.walk(grouped)}
    calls = [node.func for node in ast.walk(tree) if isinstance(node, ast.Call) and isinstance(node.func,
                                                                                            ast.Attribute)]
    for func in calls:
        assert func.attr not in ("kill", "killpg", "terminate", "send_signal", "pthread_kill") or (
            isinstance(func.value, ast.Name) and func.value.id == "child") or (
            func.attr == "killpg" and id(func) in inside), ast.dump(func)
    assert "os.kill(" not in source and source.count("killpg") == 1
    uses = [node for node in ast.walk(tree) if isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
            and node.func.id == "group_ended"]
    assert len(uses) == 1 and ast.unparse(uses[0].args[0]) == "child.pid"


def test_the_service_refuses_a_beat_out_of_bounds_and_a_home_open_wider_than_its_own(tmp_path, capsys):
    assert cli.main(["agent", "service", "--home", str(tmp_path / "a"), "--beat", "5"]) == 2
    wide = tmp_path / "wide"
    wide.mkdir()
    os.chmod(str(wide), 0o755)
    assert cli.main(["agent", "service", "--home", str(wide)]) == 2
    assert "open wider than 700" in capsys.readouterr().err


def test_status_says_the_engine_not_running_from_the_service_s_file(tmp_path):
    s, clock, out, log = supervisor(tmp_path, "die")
    s.prepare()
    s.start()
    assert until(lambda: s.child.poll() is not None)
    s.look()
    code, lines = agent.Agent(s.home).status()
    assert any("the engine's watch is NOT running, since" in line for line in lines)
    assert oct(os.stat(os.path.join(s.home, service.SERVICE)).st_mode & 0o777) == "0o600"
    s.stop()


def engine_beats(s, clock, pid=None, finished=False, stale=30):
    """The engine's own state, as the engine documents it, with a heartbeat at the clock's time."""
    path = service.engine_state(s.home)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="ascii") as handle:
        json.dump({"mode": "host", "pid": s.child.pid if pid is None else pid, "heartbeat": agent.written(clock.t),
                   "finished": finished, "stale_after_seconds": stale}, handle)


def test_a_child_that_lives_and_no_longer_beats_is_a_gap_and_in_what_the_endpoint_cannot_see(tmp_path):
    wire = Wire()
    s, clock, out, log = supervisor(tmp_path, "well", transport=wire, home=enrolled_home(tmp_path))
    s.prepare()
    s.start()
    assert until(lambda: "ready" in lines_of(log))
    assert s.look() is False and s.beating is None   # no heartbeat yet, inside its grace
    engine_beats(s, clock)
    assert s.look() is False and s.beating is True
    clock.t += service.START_GRACE + 31
    assert s.look() is True and s.beating is False and s.child.poll() is None   # alive, and not well
    assert [kind for kind, _ in s.unsaid] == [service.SILENT]
    assert s.look() is False and len(s.unsaid) == 1   # said once
    s.send(force=True)
    last = wire.beats()[-1]
    assert [gap["kind"] for gap in last["gaps"]] == [service.SILENT]
    assert any(b.startswith(service.NOT_BEATING) for b in last["blind"])
    engine_beats(s, clock)
    s.look()
    assert s.beating is True and "beats again" in out.getvalue()
    assert not any(b.startswith(service.NOT_BEATING) for b in s.blind_now())
    assert set(api.GAP_KINDS) >= {service.SILENT, service.VERSION}
    s.stop()


def test_after_a_death_the_start_waits_for_the_engine_s_own_heartbeat_to_go_stale_and_it_is_one_death(tmp_path):
    s, clock, out, log = supervisor(tmp_path, "die")
    s.prepare()
    s.start()
    engine_beats(s, clock, pid=s.child.pid)   # an unclean end leaves the engine's state unfinished and fresh
    assert until(lambda: s.child.poll() is not None)
    assert s.look() is True and s.deaths == 1
    clock.t = s.restart_at
    s.look()
    s.look()
    assert s.child is None and s.deaths == 1 and out.getvalue().count(": waiting") == 1
    clock.t += 31
    s.look()
    assert s.child is not None and s.deaths == 1 and s.restarts == [1]
    s.stop()


def test_the_waits_are_timed_on_a_clock_that_only_goes_forward(tmp_path):
    s, clock, out, log = supervisor(tmp_path, "die")
    wall = [clock.t]
    s.now = lambda: wall[0]
    s.prepare()
    s.start()
    assert until(lambda: s.child.poll() is not None)
    s.look()
    wall[0] -= 3600   # the wall's clock stepped back an hour
    clock.t = s.restart_at
    s.look()
    assert s.child is not None   # started again after its wait, the step of the wall's clock not waited out
    s.stop()


def test_a_pass_looks_at_its_child_before_every_request_and_ends_at_its_own_deadline(tmp_path):
    class Slow(Wire):
        def __call__(self, method, url, headers, body):
            got = Wire.__call__(self, method, url, headers, body)
            CLOCK.t += service.PASS_MOST / 2   # each request takes half of a pass's whole deadline
            return got
    wire = Slow()
    home = enrolled_home(tmp_path)
    s, clock, out, log = supervisor(tmp_path, "well", transport=wire, home=home)
    s.prepare()
    s.start()
    assert until(lambda: "ready" in lines_of(log))
    os.makedirs(os.path.dirname(service.engine_events(home)), exist_ok=True)
    with open(service.engine_events(home), "w", encoding="ascii") as handle:
        for n in range(api.LINES_MOST * 6):
            handle.write('{"n": %d}\n' % n)
    s.send(force=True)
    assert len([path for path, _ in wire.sent if path == "lines"]) == 2   # the pass's deadline ended it
    s.child.terminate()   # the test's own child, ended by the test: a death between two requests
    assert until(lambda: s.child.poll() is not None)
    sent = len(wire.sent)
    s.send(force=True)
    assert s.cut is True and [path for path, _ in wire.sent[sent:] if path == "lines"] == []
    assert s.deaths == 1 and [kind for kind, _ in s.unsaid] == [service.ENDED]
    s.send(force=True)
    beats = [given for path, given in wire.sent[sent:] if path == "beat"]
    assert beats and beats[-1]["gaps"][0]["kind"] == service.ENDED   # said first, in the next pass
    s.stop()


def test_an_engine_that_is_not_the_pin_is_a_gap_at_each_start_and_in_every_beat_and_is_never_refused(tmp_path):
    wire = Wire()
    s, clock, out, log = supervisor(tmp_path, "well", transport=wire, home=enrolled_home(tmp_path))
    s.version_of = lambda: "0.16.0"
    s.prepare()
    s.start()
    assert s.child is not None   # started all the same
    assert [kind for kind, _ in s.unsaid] == [service.VERSION]
    s.send(force=True)
    last = wire.beats()[-1]
    assert last["gaps"][0]["kind"] == service.VERSION and "0.16.0" in last["gaps"][0]["detail"]
    assert any("not the one this endpoint's bundle carried (%s)" % carried.VERSION in b for b in last["blind"])
    s.stop()


def test_status_says_the_age_of_the_service_s_word_and_an_old_word_of_running_is_not_known(tmp_path):
    s, clock, out, log = supervisor(tmp_path, "well", home=enrolled_home(tmp_path))
    s.prepare()
    s.start()
    assert until(lambda: "ready" in lines_of(log))
    engine_beats(s, clock)
    s.look()
    code, lines = agent.Agent(s.home).status()
    assert code == 0 and any("and beats" in line and ", 0 s ago:" in line for line in lines)
    clock.t += agent.SERVICE_FRESH + 1   # as after a service that ended without its stop: it writes no more
    code, lines = agent.Agent(s.home).status()
    assert code == agent.ENGINE_NOT_KNOWN and any("is NOT known" in line for line in lines)
    s.stop()


class _Started:
    pid = 4242

    def poll(self):
        return None


def test_b6_the_bound_s_flag_goes_only_to_the_engine_its_bundle_carried_and_a8_says_the_other_watches_unbound(
        tmp_path, monkeypatch):
    started = []
    monkeypatch.setattr(service.subprocess, "Popen", lambda command, **kwargs: started.append(list(command)) or _Started())
    head = [sys.executable] + list(service.ENGINE_COMMAND)
    for version, flagged in ((carried.VERSION, True), ("0.17.0", False)):
        s = service.Supervisor(str(tmp_path / ("agent-" + version)), version=lambda v=version: v, out=io.StringIO())
        s.start()
        assert started[-1][:len(head)] == head
        assert (started[-1][len(head):] == list(service.RECORD_FLAG)) is flagged and len(started[-1]) in (
            len(head), len(head) + 2)
        assert s.command[-2:] == list(service.RECORD_FLAG)   # the command kept is the carried engine's
    assert s.not_pin.startswith("the engine installed is 0.17.0, not the one this endpoint's bundle carried")
    assert s.not_pin.endswith("its record of rounds without a bound")


# --- ADR-0012 decisions 7 and 8 (P3.3): the policy on the endpoint, taken by the service's sender ------------------

from raqib2 import policy  # noqa: E402

OFF = {"NET-TOOL": {"status": "off"}}   # a catalog rule switched off: harmless
MADE_UP = {"fires": "raqib2-made-up-tool", "id": "MADE-UP-TOOL", "quiet": "ls", "severity": "low", "title": "",
           "values": ["raqib2-made-up-tool"], "when": "program"}   # a form rule naming a made-up program
TAKEN = {"added": [MADE_UP], "agent": {"beat": 10}, "format": 1, "overlay": OFF}
NOT_A_RULE = {"added": [], "agent": {}, "format": 1, "overlay": {"NO-SUCH-RULE": {"status": "off"}}}


class Console(Wire):
    """A console of the tests' own that names its group's policy in each beat's answer to an agent that takes
    policies, and gives its document by POST policy to the word in force alone."""

    def __init__(self, word=None, document=None):
        Wire.__init__(self)
        self.word, self.document, self.asked = word, document, []

    def __call__(self, method, url, headers, body, **bound):
        given = json.loads(body)
        path = url.rsplit("/", 1)[1]
        if path == "beat":
            self.sent.append((path, given))
            answer = {"word": "heard"}
            if given.get("takes") is True and self.word is not None:
                answer["policy"] = self.word
            return 200, json.dumps(answer).encode("ascii")
        if path == "policy":
            self.asked.append((given, headers.get("authorization"), bound))
            if given.get("policy") != self.word:
                return 404, json.dumps({"word": "not found", "policy": self.word}).encode("ascii")
            return 200, json.dumps({"word": "policy", "policy": self.word, "document": self.document}).encode("ascii")
        return Wire.__call__(self, method, url, headers, body)


def made(doc, number=1):
    text = policy.canonical(doc)
    return policy.word_of(number, text), text


def judged_by_now(s, bound=HUNG):
    """A real judging's child (the engine of engine/) ended, then looked at by the service: HUNG at most."""
    end = time.monotonic() + bound
    while s.judging.child.poll() is None and time.monotonic() < end:
        time.sleep(0.02)
    assert s.judging.child.poll() is not None, "the judging did not end within %d s" % bound
    s.policy_look()


def broken_off(s, monkeypatch):
    """As a service that died between writing the held file and placing it: the placing is not made in this run."""
    monkeypatch.setattr(s, "complete_placing", lambda: False)
    judged_by_now(s)
    monkeypatch.undo()


def engine_said(s, clock, off=(), refused=()):
    """The engine's own state of the running child, with its rules_overlay as a watch writes it."""
    path = service.engine_state(s.home)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    overlay_path = os.path.join(service.engine_home(s.home), ".raqib", "rules.yaml")
    with open(path, "w", encoding="ascii") as handle:
        json.dump({"mode": "host", "pid": s.child.pid, "heartbeat": agent.written(clock.t), "finished": False,
                   "stale_after_seconds": 30, "rules_overlay": {
                       "off": [{"rule_id": r, "by": "the overlay %s" % overlay_path, "since": None} for r in off],
                       "refused": list(refused), "hole": None}}, handle)


def test_a_policy_named_is_asked_with_the_credential_judged_here_taken_and_the_watch_started_again_by_its_own_stop(
        tmp_path):
    word, text = made(TAKEN)
    console = Console(word, text)
    s, clock, out, log = supervisor(tmp_path, "well", transport=console, home=enrolled_home(tmp_path))
    s.prepare()
    s.start()
    assert until(lambda: "ready" in lines_of(log))
    s.send(force=True)
    first = console.beats()[0]   # E3: the word held said from the first beat; no list said, never none off
    assert first["takes"] is True and first["policy"] == "none" and "off" not in first and "refused" not in first
    assert console.asked == [({"policy": word}, "Bearer a-credential", {"most": policy.ANSWER_MOST,
                                                                        "seconds": policy.FETCH_SECONDS})]
    pid = s.child.pid
    judged_by_now(s)
    assert s.child is None and s.deaths == 0 and lines_of(log)[-1] == "stopped"   # its own stop: SIGTERM, no death
    assert s.held["word"] == word and policy.read_held(s.home)["word"] == word and s.held["placing"] is None
    engine = os.path.join(service.engine_home(s.home), ".raqib")
    assert os.listdir(os.path.join(engine, "rules.d")) == ["MADE-UP-TOOL"]
    with open(os.path.join(engine, "rules.yaml"), encoding="ascii") as handle:
        assert 'NET-TOOL:\n    status: "off"' in handle.read()
    assert policy.leftovers(service.engine_home(s.home)) == []   # the judging's folder removed
    (line,) = policy.record_lines(s.home)
    assert (line["held"], line["word"], line["taken"]) == ("none", word, True) and "NET-TOOL off" in line["why"]
    assert [kind for kind, _ in s.unsaid] == [service.STOPPED]
    assert "the policy's own stop" in s.unsaid[0][1] and word in s.unsaid[0][1] and "not a death" in s.unsaid[0][1]
    s.send(force=True)   # the policy said at once: its word, its beat, the stop as the policy's own
    second = console.beats()[-1]
    assert second["policy"] == word and second["beat"] == 10 and "off" not in second
    assert [gap["kind"] for gap in second["gaps"]] == [service.STOPPED]
    assert any(b.startswith(service.NOT_RUNNING) and "the policy's own stop, to take %s" % word in b
               for b in second["blind"])
    assert len(console.asked) == 1   # held now: not asked again
    s.look()   # started again at once: the test's child writes no heartbeat, so none is fresh
    assert s.child is not None and s.child.pid != pid and s.deaths == 0 and s.restarts == []
    assert "started again with the policy %s" % word in out.getvalue()
    engine_said(s, clock, off=["NET-TOOL"])
    beats = len(console.beats())
    clock.t += agent.POLL   # the next pass, before its beat of 10 s is due
    s.send()   # what the engine reports off changed: said in this pass, not a beat later
    assert len(console.beats()) == beats + 1
    assert console.beats()[-1]["off"] == [{"rule": "NET-TOOL", "why": "off by the policy %s" % word}]
    code, lines = agent.Agent(s.home).status()
    assert "the policy held: %s, taken at %s, its beat 10 s" % (word, s.held["taken"]) in lines
    s.stop()
    assert s.deaths == 0 and "ended 0 time(s)" in "\n".join(agent.Agent(s.home).status()[1])


def test_a_policy_refused_here_is_kept_out_said_in_every_beat_and_in_the_record_and_not_asked_again(tmp_path):
    word, text = made(NOT_A_RULE, 2)
    console = Console(word, text)
    s, clock, out, log = supervisor(tmp_path, "well", transport=console, home=enrolled_home(tmp_path))
    s.prepare()
    s.start()
    assert until(lambda: "ready" in lines_of(log))
    pid = s.child.pid
    s.send(force=True)
    judged_by_now(s)
    assert s.child is not None and s.child.pid == pid and s.held["word"] == "none"   # nothing taken, never stopped
    assert not os.path.lexists(os.path.join(service.engine_home(s.home), ".raqib", "rules.yaml"))
    assert policy.record_lines(s.home) == [] and s.held["refused"]["stands"] is True   # its engine's: it stands
    (line,) = policy.record_lines(s.home, taken=False)   # C-6: the record of refusals, apart
    assert (line["held"], line["word"], line["taken"]) == ("none", word, False) and "NO-SUCH-RULE" in line["why"]
    clock.t += agent.POLL
    s.send()   # the refusal said at once, not a beat later
    refused = console.beats()[-1]["refused"]
    assert refused["policy"] == word and "NO-SUCH-RULE: no such rule" in refused["why"]
    clock.t += 3600
    s.send(force=True)   # a refusal of this engine stands: not asked, nor judged, again
    assert len(console.asked) == 1 and s.judging is None and console.beats()[-1]["refused"]["policy"] == word
    console.word = "none"   # its group holds what it holds again: the refusal no longer stands
    clock.t += 3600
    s.send(force=True)
    s.send(force=True)
    assert "refused" not in console.beats()[-1] and s.held["refused"] is None
    s.stop()


@pytest.mark.parametrize("change, said", [
    (lambda word, text: made(dict(TAKEN, extra=1)), "a key its form does not know"),
    (lambda word, text: made(dict(TAKEN, format=2)), "its format"),
])
def test_a_document_whose_form_is_not_known_is_refused_whole_and_its_refusal_stands(tmp_path, change, said):
    word, text = change(*made(TAKEN))
    console = Console(word, text)
    s, clock, out, log = supervisor(tmp_path, "well", transport=console, home=enrolled_home(tmp_path))
    s.prepare()
    s.send(force=True)
    assert s.judging is None and s.held["word"] == "none" and s.held["refused"]["policy"] == word
    assert said in s.held["refused"]["why"] and s.held["refused"]["stands"] is True and s.fault is None
    (line,) = policy.record_lines(s.home, taken=False)
    assert line["taken"] is False and said in line["why"]
    s.stop()


@pytest.mark.parametrize("change, said", [
    (lambda word, text: ("p2-000000000000", text), "do not make the word"),
    (lambda word, text: (word, text + " "), "fixed order"),
])
def test_bytes_that_do_not_make_the_word_are_the_road_s_fault_tried_again_at_growing_waits_never_a_refusal(
        tmp_path, change, said):
    """C-8: what is not the engine's or the form's is said as what it is - a fault - and tried again, the waits
    growing to an hour; never a refusal that stands."""
    word, text = change(*made(TAKEN))
    console = Console(word, text)
    s, clock, out, log = supervisor(tmp_path, "well", transport=console, home=enrolled_home(tmp_path))
    s.prepare()
    s.start()
    assert until(lambda: "ready" in lines_of(log))
    s.send(force=True)
    assert s.judging is None and s.held["word"] == "none" and s.held["refused"] is None
    assert s.fault["count"] == 1 and said in s.fault["words"] and "tried again in 30 s" in s.fault["words"]
    assert policy.record_lines(s.home, taken=False) == [] and any(said in b for b in s.blind_now())
    waits = []
    for _ in range(9):   # each try at its time, and none between
        asked = len(console.asked)
        clock.t += agent.POLL
        engine_beats(s, clock)
        s.send()
        assert len(console.asked) == asked
        clock.t = max(clock.t, s.fault["next"])
        engine_beats(s, clock)
        s.send(force=True)
        assert len(console.asked) == asked + 1
        waits.append(s.fault["next"] - clock.t)
    assert waits[:3] == [60, 120, 240] and waits[-1] == service.FAULT_MOST
    s.stop()


def test_an_answer_with_no_word_keeps_what_is_held_and_offline_the_policy_held_is_judged_with(tmp_path):
    word, text = made(TAKEN)
    home = enrolled_home(tmp_path)
    console = Console(word, text)
    s, clock, out, log = supervisor(tmp_path, "well", transport=console, home=home)
    s.prepare()
    s.send(force=True)
    judged_by_now(s)
    s.stop()
    console.word = None   # a console whose answer names no word (its group not kept): keep what is held
    offline = [False]

    def wire(method, url, headers, body, **bound):
        if offline[0]:
            raise ConnectionRefusedError("offline (a test)")
        return console(method, url, headers, body, **bound)
    again, clock, out, log = supervisor(tmp_path, "well", transport=wire, home=home)
    assert again.held["word"] == word and again.beat_now() == 10   # E3: held, from its home, before any beat
    again.prepare()
    again.start()
    again.send(force=True)
    assert console.beats()[-1]["policy"] == word and again.judging is None and len(console.asked) == 1
    offline[0] = True
    again.send(force=True)   # offline: nothing waits, nothing changes
    assert again.held["word"] == word and again.child is not None and again.judging is None
    assert policy.read_held(home)["word"] == word
    again.stop()


def test_a_document_not_had_now_is_asked_again_after_its_wait_and_never_at_every_pass(tmp_path):
    word, text = made(TAKEN, 2)
    console = Console(word, text)
    fail = [True]

    def wire(method, url, headers, body, **bound):
        if url.endswith("/policy") and fail[0]:
            console.asked.append("failed")
            raise ConnectionRefusedError("the console's document not reached (a test)")
        return console(method, url, headers, body, **bound)
    s, clock, out, log = supervisor(tmp_path, "well", transport=wire, home=enrolled_home(tmp_path))
    s.prepare()
    s.start()
    assert until(lambda: "ready" in lines_of(log))
    s.send(force=True)
    assert console.asked == ["failed"] and s.judging is None and s.held["refused"] is None   # not a refusal
    for _ in range(3):   # passes before its wait is out (C-8): not asked
        clock.t += agent.POLL
        engine_beats(s, clock)
        s.send()
    assert console.asked == ["failed"]
    fail[0] = False
    clock.t += service.FAULT_FIRST   # its wait out: asked again
    engine_beats(s, clock)
    s.send()
    assert len(console.asked) == 2 and s.judging is not None
    judged_by_now(s)
    assert s.held["word"] == word and s.child is None
    clock.t += 31   # the old watch's heartbeat no longer fresh: started again
    s.look()
    assert s.child is not None and s.deaths == 0
    console.word, beats = "p3-0123456789ab", len(console.beats())   # named in the beat, gone when asked: 404

    def moved(method, url, headers, body, **bound):
        if url.endswith("/policy"):
            console.asked.append("moved")
            return 404, json.dumps({"word": "not found", "policy": word}).encode("ascii")
        return console(method, url, headers, body, **bound)
    s.transport = moved
    clock.t += 3600
    engine_beats(s, clock)
    s.send(force=True)   # the word the console names now is the one held: nothing more is asked, nothing refused
    assert console.asked[-1] == "moved" and s.answered == word and s.held["word"] == word
    assert len(console.beats()) == beats + 1 and s.held["refused"] is None and s.judging is None
    asked = len(console.asked)
    clock.t += agent.POLL
    engine_beats(s, clock)
    s.send()
    assert len(console.asked) == asked
    s.stop()


def test_the_word_none_takes_the_catalog_as_it_comes_with_no_request(tmp_path):
    word, text = made(TAKEN)
    console = Console(word, text)
    s, clock, out, log = supervisor(tmp_path, "well", transport=console, home=enrolled_home(tmp_path))
    s.prepare()
    s.send(force=True)
    judged_by_now(s)
    console.word = "none"
    clock.t += 60
    s.send(force=True)
    s.send(force=True)
    judged_by_now(s)
    assert s.held["word"] == "none" and len(console.asked) == 1
    engine = os.path.join(service.engine_home(s.home), ".raqib")
    assert not os.path.lexists(os.path.join(engine, "rules.yaml")) and os.listdir(os.path.join(engine, "rules.d")) == []
    assert [line["word"] for line in policy.record_lines(s.home)] == [word, "none"]
    s.stop()


def catalog_as_it_comes(home):
    engine = os.path.join(service.engine_home(home), ".raqib")
    return (not os.path.lexists(os.path.join(engine, "rules.yaml")) and not os.path.lexists(
        os.path.join(engine, "rules.d")) and policy.leftovers(service.engine_home(home)) == [])


def test_a_placing_that_cannot_be_completed_brings_the_home_to_the_catalog_starts_the_watch_and_says_it_three_ways(
        tmp_path, monkeypatch):
    """C-4: never half - every rule of the catalog judging, and a watch, rather than none; said in what the endpoint
    cannot see, in its record and as a refusal; the group's policy taken anew after a fault's wait."""
    word, text = made(TAKEN)
    console = Console(word, text)
    home = enrolled_home(tmp_path)
    s, clock, out, log = supervisor(tmp_path, "well", transport=console, home=home)
    s.prepare()
    s.start()
    assert until(lambda: "ready" in lines_of(log))
    s.send(force=True)

    def broken(engine_home, folder, kept):
        raise OSError("a step that could not be made (a test)")
    monkeypatch.setattr(policy, "place", broken)
    judged_by_now(s)
    monkeypatch.undo()
    assert s.held["word"] == "none" and s.held["placing"] is None and catalog_as_it_comes(home)
    assert s.held["refused"]["policy"] == word and s.held["refused"]["stands"] is False
    assert "brought to the catalog as it comes" in s.held["refused"]["why"]
    assert any("brought to the catalog as it comes" in b for b in s.blind_now())
    (line,) = policy.record_lines(home, taken=False)
    assert line["word"] == word and "could not be put whole" in line["why"] and policy.record_lines(home) == []
    s.look()   # the watch is started: the catalog, not no watch
    assert s.child is not None and s.deaths == 0
    clock.t += agent.POLL
    s.send()
    assert console.beats()[-1]["policy"] == "none" and console.beats()[-1]["refused"]["policy"] == word
    clock.t = s.fault["next"]   # after a fault's wait, the group's policy taken anew as any other
    engine_beats(s, clock)
    s.send(force=True)
    judged_by_now(s)
    assert s.held["word"] == word and s.held["refused"] is None and s.catalog_said is None
    assert [line["word"] for line in policy.record_lines(home)] == [word]
    s.stop()


def test_a_placing_broken_off_is_completed_before_any_watch_starts_with_its_record_s_line(tmp_path, monkeypatch):
    """C-6: a placing completed has its line whatever died between - here the service, before its placing, then
    (again) before the line."""
    word, text = made(TAKEN)
    console = Console(word, text)
    home = enrolled_home(tmp_path)
    s, clock, out, log = supervisor(tmp_path, "well", transport=console, home=home)
    s.prepare()
    s.send(force=True)
    broken_off(s, monkeypatch)
    assert policy.read_held(home)["placing"] is not None and policy.record_lines(home) == []
    s.stop()
    again, clock, out, log = supervisor(tmp_path, "well", transport=console, home=home)
    assert again.run(ticks=1) == 0   # its start completes the placing first, then starts the watch
    held = policy.read_held(home)
    assert held["placing"] is None and held["recorded"] is True and policy.leftovers(service.engine_home(home)) == []
    words = out.getvalue()
    assert words.index("the engine's watch started") > words.index("begins over")
    assert os.listdir(os.path.join(service.engine_home(home), ".raqib", "rules.d")) == ["MADE-UP-TOOL"]
    (line,) = policy.record_lines(home)
    assert (line["word"], line["taken"]) == (word, True)
    policy.write_held(home, dict(held, recorded=False))   # as a death after the placing, before its line
    os.remove(os.path.join(home, agent.POLICY_RECORD))
    third, clock, out, log = supervisor(tmp_path, "well", transport=console, home=home)
    third.prepare()
    assert [(line["word"], line["taken"]) for line in policy.record_lines(home)] == [(word, True)]
    assert policy.read_held(home)["recorded"] is True


def test_a_held_file_not_believed_in_the_middle_of_a_placing_brings_the_home_to_the_catalog(tmp_path, monkeypatch):
    """C-4: a journal that cannot be believed neither keeps the folders it may name nor lets a watch start on what
    they left: the home is brought to the catalog as it comes, none held, the watch started, said."""
    word, text = made(TAKEN)
    console = Console(word, text)
    home = enrolled_home(tmp_path)
    s, clock, out, log = supervisor(tmp_path, "well", transport=console, home=home)
    s.prepare()
    s.send(force=True)
    broken_off(s, monkeypatch)
    folder = policy.read_held(home)["placing"]
    s.stop()
    rules = os.path.join(service.engine_home(home), ".raqib", "rules.d")
    os.makedirs(os.path.join(rules, "HALF-RULE"))   # as half of a placing
    os.chmod(os.path.join(home, agent.POLICY_HELD), 0o644)   # its held file no longer its own alone
    again, clock, out, log = supervisor(tmp_path, "well", transport=console, home=home)
    assert again.held["word"] == "none" and again.unbelieved is not None   # the word said none, from the first beat
    assert again.run(ticks=1) == 0
    assert catalog_as_it_comes(home) and folder not in os.listdir(service.engine_home(home))
    held = policy.read_held(home)
    assert held["word"] == "none" and held["refused"]["policy"] == word and held["refused"]["stands"] is False
    assert "could not be believed" in held["refused"]["why"]
    words = out.getvalue()
    assert words.index("the engine's watch started") > words.index("brought to the catalog as it comes")
    assert "could not be believed" in policy.record_lines(home, taken=False)[-1]["why"]


def test_the_engine_s_rules_changed_by_another_are_found_each_time_and_the_home_brought_to_the_catalog(tmp_path):
    word, text = made(TAKEN)
    console = Console(word, text)
    s, clock, out, log = supervisor(tmp_path, "well", transport=console, home=enrolled_home(tmp_path))
    s.prepare()
    s.send(force=True)
    judged_by_now(s)
    rules = os.path.join(service.engine_home(s.home), ".raqib", "rules.d")
    for n in range(2):   # each time it is found, not once a run
        os.makedirs(os.path.join(rules, "ANOTHER-RULE"), exist_ok=True)
        assert s.may_start() and catalog_as_it_comes(s.home) and s.held["word"] == "none"
        assert "changed by another" in s.held["refused"]["why"] and s.held["refused"]["stands"] is False
        assert any("brought to the catalog as it comes" in b for b in s.blind_now())
        clock.t = s.fault["next"] + agent.TIMEOUT
        s.send(force=True)
        judged_by_now(s)
        assert os.listdir(rules) == ["MADE-UP-TOOL"] and s.held["word"] == word, n
        clock.t += service.TAKEN_EVERY
    assert len(policy.record_lines(s.home, taken=False)) == 2 and len(policy.record_lines(s.home)) == 3
    s.stop()


def test_the_service_is_given_no_policy_s_word_and_a_judging_at_its_stop_is_ended(tmp_path, capsys):
    with pytest.raises(agent.Fault, match="a word is not given to it"):
        service.Supervisor(str(tmp_path / "a"), policy="p1-0123456789ab")
    with pytest.raises(SystemExit) as ended:   # ADR-0013 decision 9: the word is out of its command line
        cli.main(["agent", "service", "--home", str(tmp_path / "b"), "--policy=p1-0123456789ab"])
    assert ended.value.code == 2 and "unrecognized arguments: --policy" in capsys.readouterr().err
    word, text = made(TAKEN)
    s, clock, out, log = supervisor(tmp_path, "well", transport=Console(word, text), home=enrolled_home(tmp_path))
    s.judge_command = lambda folder: [sys.executable, "-I", "-c", "import time; time.sleep(60)"]
    s.prepare()
    s.send(force=True)
    child = s.judging.child
    s.stop()
    assert child.poll() is not None and s.judging is None and policy.leftovers(service.engine_home(s.home)) == []
    assert "nothing of it is taken" in out.getvalue() and policy.record_lines(s.home) == []


def test_a_beat_forced_by_a_policy_honours_the_wait_after_a_pass_that_failed_and_a_wait_the_console_asked(tmp_path):
    """C-1: offline, and asked to wait, a policy taken or refused forces no pass at every tick."""
    for answer in ("offline", "wait"):
        asked = []

        def wire(method, url, headers, body, **bound):
            asked.append(url.rsplit("/", 1)[1])
            if answer == "offline":
                raise ConnectionRefusedError("offline (a test)")
            return 429, b'{"word": "wait", "seconds": 30}'
        home = enrolled_home(tmp_path / answer)
        s, clock, out, log = supervisor(tmp_path / answer, "well", transport=wire, home=home)
        s.force_beat = True   # as after a policy taken or refused
        assert s.run(ticks=12) == 0   # twelve looks, a second apart
        passes = [p for p in asked if p == "beat"]
        assert 1 <= len(passes) <= (4 if answer == "offline" else 2), (answer, asked)
        assert s.force_beat is True   # still owed: said at the pass the waits allow


def test_a_death_found_at_the_policy_s_stop_is_a_death_counted_and_said_not_the_policy_s_stop(tmp_path):
    """C-7: the watch looked at before the policy's stop."""
    word, text = made(TAKEN)
    console = Console(word, text)
    s, clock, out, log = supervisor(tmp_path, "well", transport=console, home=enrolled_home(tmp_path))
    s.prepare()
    s.start()
    assert until(lambda: "ready" in lines_of(log))
    s.send(force=True)
    s.child.terminate()   # the test's own child, ended by the test while the policy is judged
    assert until(lambda: s.child.poll() is not None)
    judged_by_now(s)
    assert s.deaths == 1 and [kind for kind, _ in s.unsaid] == [service.ENDED] and s.policy_down is None
    assert s.held["word"] == word and s.child is None
    assert not any("the policy's own stop" in b for b in s.own_blind())   # what stands is the death
    assert "its end 1 under this service" in out.getvalue() and "the policy's own stop" not in out.getvalue()
    s.stop()


def test_a_judging_past_its_bound_is_a_fault_tried_again_never_a_refusal_that_stands(tmp_path):
    """C-8."""
    word, text = made(TAKEN)
    console = Console(word, text)
    s, clock, out, log = supervisor(tmp_path, "well", transport=console, home=enrolled_home(tmp_path))
    s.judge_command = lambda folder: [sys.executable, "-I", "-c", "import time; time.sleep(60)"]
    s.prepare()
    s.send(force=True)
    child = s.judging.child
    clock.t += s.judge_seconds + 1
    s.policy_look()
    assert child.poll() is not None and s.judging is None and s.held["refused"] is None
    assert "passed its bound" in s.fault["words"] and policy.record_lines(s.home, taken=False) == []
    assert policy.leftovers(service.engine_home(s.home)) == []
    s.stop()


def test_refusals_are_written_once_a_minute_the_rest_counted_and_a_minute_parts_two_policies_taken(tmp_path):
    """C-6: what a console can use up is bounded: refusals at most a line a minute; policies taken a minute apart,
    the wait said."""
    words_ = [made(dict(NOT_A_RULE, overlay={"NO-SUCH-RULE-%d" % n: {"status": "off"}}), n + 1) for n in range(4)]
    console = Console(*words_[0])
    s, clock, out, log = supervisor(tmp_path, "well", transport=console, home=enrolled_home(tmp_path))
    s.prepare()
    for word, text in words_:   # four refused, a few seconds apart
        console.word, console.document = word, text
        s.send(force=True)
        judged_by_now(s)
        clock.t += 5
    lines = policy.record_lines(s.home, taken=False)
    assert [line["word"] for line in lines] == [words_[0][0]]
    clock.t += service.REFUSAL_EVERY
    s.policy_look()   # the latest, written once the minute is past, with the count of the others
    lines = policy.record_lines(s.home, taken=False)
    assert [line["word"] for line in lines] == [words_[0][0], words_[3][0]]
    assert "and 2 refusals more since the line before" in lines[1]["why"]
    first, second = made(TAKEN, 5), made(dict(TAKEN, agent={}), 6)
    console.word, console.document = first
    clock.t += 60
    s.send(force=True)
    judged_by_now(s)
    assert s.held["word"] == first[0]
    console.word, console.document = second
    clock.t += 5
    s.send(force=True)
    assert s.judging is None and s.held["word"] == first[0]   # within the minute: it waits, and says so
    assert any("is taken no sooner than %d s after the one taken before" % service.TAKEN_EVERY in b
               for b in s.blind_now())
    clock.t += service.TAKEN_EVERY
    s.send(force=True)
    judged_by_now(s)
    assert s.held["word"] == second[0] and not any("no sooner than" in b for b in s.blind_now())
    s.stop()


def test_a_judging_s_child_not_held_in_the_job_and_not_seen_ended_ends_the_service_with_a_failure(
        tmp_path, monkeypatch):
    """C-10: as the watch's (ADR-0010 G-8)."""
    word, text = made(TAKEN)

    class Job:
        def hold(self, child):
            return "AssignProcessToJobObject answered 5 (a test)"
    s, clock, out, log = supervisor(tmp_path, "well", transport=Console(word, text), home=enrolled_home(tmp_path))
    s.job = Job()
    s.judge_command = lambda folder: [sys.executable, "-I", "-c", "import time; time.sleep(60)"]
    started = []
    real = policy.Judging.end
    monkeypatch.setattr(policy.Judging, "end", lambda self: started.append(self.child))   # a kill not seen
    s.prepare()
    s.send(force=True)
    monkeypatch.setattr(policy.Judging, "end", real)
    assert s.unended is True and s.stopping is True and "NOT seen ended" in out.getvalue()
    for child in started:
        child.kill()
        child.wait(30)


# what the beat of a console of 0.14.0 reads (raqib2/server/api.py's beat, as that console holds it): it refuses no
# field it does not read
BEAT_READ_0_14_0 = {"beat", "engine", "policy", "waiting", "more", "file", "blind", "gaps", "identity",
                    "identity_digest", "local"}


def test_this_agent_s_beat_is_taken_by_a_console_that_knows_nothing_of_policies(tmp_path):
    """C-11: the fields it adds are ones such a console does not read; what it reads is of the form it takes."""
    word, text = made(TAKEN)
    sent = []
    console = Console(word, text)

    def wire(method, url, headers, body, **bound):
        sent.append((url.rsplit("/", 1)[1], json.loads(body)))
        return console(method, url, headers, body, **bound)
    s, clock, out, log = supervisor(tmp_path, "well", transport=wire, home=enrolled_home(tmp_path))
    s.prepare()
    s.start()
    assert until(lambda: "ready" in lines_of(log))
    s.send(force=True)
    judged_by_now(s)
    s.look()
    engine_said(s, clock, off=["NET-TOOL"])
    clock.t += agent.POLL
    s.send()
    beat = [given for path, given in sent if path == "beat"][-1]
    assert set(beat) - BEAT_READ_0_14_0 == {"takes", "off", "places", "places_other", "notices"} and beat["off"]
    assert beat["places"] == [] and beat["places_other"] == 0   # E-4: a policy that names no place
    assert set(beat["notices"]) == {"made", "policy", "nobody", "before", "since"}   # ADR-0015 decision 7, A-7
    import test_ingest
    import server_fixtures as fx
    from raqib2.server import store, web
    url = fx.sqlite_url(tmp_path)
    s_, tenant, application, c = test_ingest.console_of(url)
    try:
        _got, token = test_ingest.make_token(c)
        one, _events = test_ingest.enrolled(tmp_path, application, token, name="older-console.example")
        read = {key: value for key, value in beat.items() if key in BEAT_READ_0_14_0 - {"identity_digest"}}
        got = test_ingest.raw(application, "beat", read, credential=one.credential())
        assert got.status_code == 200 and got.json()["word"] == "heard" and "policy" not in got.json()
    finally:
        s_.close()
    s.stop()


def test_a_link_in_the_engine_s_rules_is_never_followed(tmp_path):
    home = str(tmp_path / "agent")
    target = os.path.join(service.engine_home(home), ".raqib")
    os.makedirs(target)
    os.symlink(str(tmp_path), os.path.join(target, "rules.d"))
    with pytest.raises(OSError, match="is a link"):
        policy.digest_of(target)


# --- E5 on Linux: a real console on loopback, a policy made by its own code, the engine's own watch ----------------

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENGINE_WATCH = ("import sys; sys.path[:0] = [sys.argv[1]]; from raqib import cli; "
                "sys.exit(cli.main(sys.argv[2:]))")   # the engine of engine/, its own command line


def free_port():
    import socket
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


def answering(port):
    import socket
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=2):
            return True
    except OSError:
        return False


def test_end_to_end_a_console_on_loopback_names_a_policy_its_endpoint_takes_says_and_refuses_another(
        tmp_path, monkeypatch):
    import server_fixtures as fx
    import test_ingest
    import test_policy
    from raqib2.server import store, web
    monkeypatch.setitem(web.SCRYPT, "n", 16)
    for name in ("http_proxy", "HTTP_PROXY", "all_proxy", "ALL_PROXY", "no_proxy", "NO_PROXY"):
        monkeypatch.delenv(name, raising=False)
    url = fx.sqlite_url(tmp_path)
    s_, tenant, application, c = test_ingest.console_of(url)   # the console's own pages, in process, on its store
    _got, token = test_ingest.make_token(c)
    port = free_port()
    env = {"PATH": "/usr/bin:/bin", "LANG": "C.UTF-8",
           "PYTHONPATH": os.pathsep.join([ROOT, os.path.join(ROOT, "engine")])}
    with open(str(tmp_path / "console.log"), "wb") as console_log:
        console = subprocess.Popen([sys.executable, "-m", "raqib2.cli", "server", "run", "--db", url, "--listen",
                                    "127.0.0.1:%d" % port], stdout=console_log, stderr=subprocess.STDOUT, env=env,
                                   cwd=str(tmp_path))
    s = None
    shift = [0.0, 0.0]   # the wall's clock of the agent, and the service's forward clock, moved on by the test
    monkeypatch.setattr(agent, "now", lambda: time.time() + shift[0])
    try:
        end = time.monotonic() + HUNG
        while not answering(port) and console.poll() is None and time.monotonic() < end:
            time.sleep(0.2)
        assert answering(port), (tmp_path / "console.log").read_text()
        home = str(tmp_path / "agent")
        server = "http://127.0.0.1:%d" % port   # loopback: plain http, the agent's own rule
        agent.Agent(home).enrol(server, token, name="loop.example")
        page = test_policy.group_page()
        for act in ({"act": "beat", "beat": "10"}, {"act": "switch", "rule": "NET-TOOL", "status": "off",
                                                    "reason": "a test: a catalog rule switched off"},
                    dict(MADE_UP, act="add", values="raqib2-made-up-tool")):
            assert test_policy.act(c, page, **act).status_code == 200, act
        word = s_.policy(tenant, store.ALL)["word"]
        s = service.Supervisor(home, command=[sys.executable, "-I", "-c", ENGINE_WATCH, os.path.join(ROOT, "engine"),
                                              "watch", "--host", "--no-page", "--no-notify"],
                               output=subprocess.DEVNULL, out=io.StringIO(), version=lambda: carried.VERSION,
                               mono=lambda: time.monotonic() + shift[1])
        s.prepare()
        s.start()

        def said_until(test, bound=120):
            end = time.monotonic() + bound
            while time.monotonic() < end:
                s.look()
                s.policy_look()
                s.send(force=True)
                got = s_.policy_states(tenant, ["loop.example"])["loop.example"]["said"]
                if got is not None and test(got):
                    return got
                time.sleep(0.2)
            raise AssertionError("not said within %d s: %s" % (bound, s.out.getvalue()[-3000:]))
        said = said_until(lambda got: got["word"] == word and got["off"] and any(
            o["rule"] == "NET-TOOL" for o in got["off"]))
        assert {"rule": "NET-TOOL", "why": "off by the policy %s" % word, "cut": False} in said["off"]
        assert said["takes"] is True and said["refused_word"] is None
        engine = os.path.join(service.engine_home(home), ".raqib")
        assert os.listdir(os.path.join(engine, "rules.d")) == ["MADE-UP-TOOL"] and s.deaths == 0
        state, _words = service.read_state(service.engine_state(home))
        assert [u["rule_id"] for u in state["rules_overlay"]["user"]] == ["MADE-UP-TOOL"]   # the watch loaded it
        page_text = c.get("/endpoint?name=loop.example").text
        assert word in page_text and "NET-TOOL" in page_text
        # a policy its engine refuses, put in the store as one who holds the database would: kept out, and said
        held = s_.policy(tenant, store.ALL)
        bad = policy.canonical(NOT_A_RULE)
        refused = s_.policy_add(tenant, store.ALL, held["number"] + 1, bad, web.now(),
                                ("alpha-admin", "a policy put in the store by hand (a test)"))["word"]
        shift[0] += 11   # its beat of 10 s, come
        shift[1] += service.TAKEN_EVERY + 1   # C-6: and the minute after the policy taken before
        said = said_until(lambda got: got["refused_word"] == refused)
        assert said["word"] == word and "NO-SUCH-RULE: no such rule" in said["refused"]
        assert s.held["word"] == word and os.listdir(os.path.join(engine, "rules.d")) == ["MADE-UP-TOOL"]
        assert [(line["word"], line["taken"]) for line in policy.record_lines(home)] == [(word, True)]
        assert [(line["word"], line["taken"]) for line in policy.record_lines(home, taken=False)] == [
            (refused, False)]   # C-6: the refusals in a record of their own
    finally:
        if s is not None:
            s.stop()
        console.terminate()
        try:
            console.wait(30)
        except subprocess.TimeoutExpired:
            console.kill()
            console.wait(30)
        s_.close()


# --- ADR-0012 Amendment E (P3.4b): the engine's own folder, the one bound, the record's lines, what stands -----------
# Linux alone with the rest of this file (tools/gate.py LINUX_ALONE): links and modes of POSIX, loopback sockets.

def engine_folder(s):
    return os.path.join(service.engine_home(s.home), policy_.RAQIB_DIR)


def placed_home(tmp_path):
    """A service whose engine's home holds what it placed: a held file naming the digest of its folder."""
    s, clock, out, _log = supervisor(tmp_path, "well", home=enrolled_home(tmp_path))
    s.prepare()
    target = engine_folder(s)
    os.makedirs(os.path.join(target, policy_.RULES_NAME), mode=0o700)
    held = dict(policy_.held_default(), digest=policy_.digest_of(target))
    policy_.write_held(s.home, held)
    s.load_policy()
    return s, clock, out, target


# --- E-1: the engine's own folder ----------------------------------------------------------------------------------

def test_an_engine_s_folder_that_is_a_link_is_removed_as_a_link_alone_and_said_as_changed_by_another(tmp_path):
    s, _clock, out, target = placed_home(tmp_path)
    elsewhere = tmp_path / "elsewhere"
    (elsewhere / policy_.RULES_NAME).mkdir(parents=True)
    (elsewhere / policy_.RULES_NAME / "a-rule").write_text("held elsewhere\n")
    (elsewhere / policy_.OVERLAY_NAME).write_text("held elsewhere\n")
    os.rename(target, str(tmp_path / "placed-aside"))
    os.symlink(str(elsewhere), target)
    assert s.may_start()
    assert not os.path.islink(target)   # the link itself is gone ...
    assert os.listdir(target) == [policy_.HOST_NAME] and os.listdir(os.path.join(target, policy_.HOST_NAME)) == [
        policy_.PLACES_NAME]   # ADR-0014 E-3: in its place the engine's folder, holding an empty list of places alone
    with open(os.path.join(target, policy_.HOST_NAME, policy_.PLACES_NAME), "rb") as handle:
        assert json.loads(handle.read()) == {"v": 1, "places": []}
    assert (elsewhere / policy_.RULES_NAME / "a-rule").read_text() == "held elsewhere\n"   # ... never what it led to
    assert sorted(os.listdir(str(elsewhere))) == sorted([policy_.OVERLAY_NAME, policy_.RULES_NAME])   # none written there
    assert (elsewhere / policy_.OVERLAY_NAME).exists()
    why = s.held["refused"]["why"]
    assert "changed by another" in why and "was a link - changed by another: the link itself was removed" in why
    assert "the link itself was removed, never what it leads to" in out.getvalue()


def test_a_link_is_removed_by_the_call_that_removes_the_link_alone_on_each_system(tmp_path):
    """Both seams held on Linux: on Windows a link or a junction to a folder by rmdir (RemoveDirectory takes the point
    away, not what it points at), a link to a file by unlink; on POSIX every link by unlink. The Windows half is not
    run here: Windows' own calls are not measured by this test."""
    called = []

    def calls(attributes, mode=stat.S_IFLNK):
        return {"lstat": lambda path: types.SimpleNamespace(st_mode=mode, st_file_attributes=attributes),
                "rmdir": lambda path: called.append(("rmdir", path)),
                "unlink": lambda path: called.append(("unlink", path))}
    assert policy_.link_removed("a-junction", "nt", calls(0x410, stat.S_IFDIR)) is None   # a junction to a folder
    assert policy_.link_removed("a-link-to-a-folder", "nt", calls(0x410)) is None
    assert policy_.link_removed("a-link-to-a-file", "nt", calls(0x400, stat.S_IFREG)) is None
    assert policy_.link_removed("a-posix-link", "posix", calls(0)) is None
    assert policy_.link_removed("a-folder", "nt", calls(0x10, stat.S_IFDIR)) == "not a link"
    assert called == [("rmdir", "a-junction"), ("rmdir", "a-link-to-a-folder"), ("unlink", "a-link-to-a-file"),
                      ("unlink", "a-posix-link")]
    real = tmp_path / "real"
    real.mkdir()
    (real / "kept").write_text("kept\n")
    os.symlink(str(real), str(tmp_path / "link"))
    assert policy_.link_removed(str(tmp_path / "link")) is None
    assert not os.path.lexists(str(tmp_path / "link")) and (real / "kept").read_text() == "kept\n"


def test_an_engine_s_folder_not_the_service_s_is_said_once_and_no_policy_is_taken_while_it_stands(tmp_path):
    s, _clock, out, target = placed_home(tmp_path)
    os.chmod(target, 0o777)
    for _ in range(3):
        assert s.may_start()
    said = [line for line in out.getvalue().splitlines() if "while the engine's folder is not this service's own" in line]
    assert len(said) == 1 and "no policy is taken" in said[0]
    assert s.held["refused"] is None   # not brought to the catalog: nothing of the folder is touched
    assert s.folder_wrong in s.blind_now()
    for _ in range(2):   # ADR-0012 F-1: said in each beat, as long as it stands
        said = s.policy_said()
        refused, own = said["refused"], said["not_policy"]
        # ADR-0014 B-0 (P4.4): in words and a field of its own, whose opening is true ...
        assert own["policy"] == s.word_held() and own["why"].startswith(service.NOT_POLICY.split("%s")[0])
        assert own["why"].startswith(store.NOT_POLICY_SAID) and store.not_the_policys(own["why"][:200])
        assert "open wider" in own["why"] and not store.changed_by_another(own["why"])
        # ... and the copy a console of 0.20.0 reads, in the words it turns into its alarm: its reading unbroken
        assert refused["policy"] == s.word_held() and older_changed_by_another(refused["why"])
        assert older_changed_by_another(refused["why"][:200])   # what a beat cut to its bound keeps of it
        assert refused["why"].startswith(store.NOT_POLICY_BEFORE) and not store.changed_by_another(refused["why"])
    s.answered = "p1-0123456789ab"
    s.policy_begin(None)   # no request is made: nothing is taken while it stands
    assert s.judging is None
    os.chmod(target, 0o700)
    assert "refused" not in s.policy_said() and "not_policy" not in s.policy_said() and s.folder_wrong is None
    assert s.may_start() and s.folder_wrong is None
    os.chmod(target, 0o777)   # a folder opened while the watch runs: said at the next pass, not the next start
    assert store.not_the_policys(s.policy_said()["not_policy"]["why"])


def older_changed_by_another(why):
    """A console of 0.20.0's own reading (its store.changed_by_another, as that number holds it)."""
    return isinstance(why, str) and why.startswith("brought to the catalog as it comes: ") and (
        ": changed by another (" in why)


def test_the_console_raises_its_own_alarm_of_rules_not_the_policy_s_for_a_folder_not_the_service_s(tmp_path):
    """ADR-0014 B-0 (P4.4): the beat as this console's API reads it - the field of its own taken in place of the copy
    - is an alarm of its own kind, once each time it is said, and never one of rules changed by another; an agent of
    0.20.0, which said it in the copy's words alone, is read as saying the same."""
    s, _clock, _out, target = placed_home(tmp_path)
    os.chmod(target, 0o777)
    assert s.may_start()
    import server_fixtures as fx
    from raqib2.server import api
    said = api.said_of(s.policy_said())
    assert said["refused"]["why"].startswith(store.NOT_POLICY_SAID)   # its own words, not the copy's
    older = api.said_of({"takes": True, "refused": s.policy_said()["refused"]})   # an agent of 0.20.0's beat
    assert older["refused"]["why"].startswith(store.NOT_POLICY_BEFORE)
    with store.make(fx.sqlite_url(tmp_path, "console.db")) as console_:
        tenant = store.new_tenant_id()
        console_.tenant_add(tenant, "Alpha organisation", fx.at(0))
        for second in (1, 2):   # said at each beat while it stands: the alarm once
            console_.endpoint_heard(tenant, "ep.example", fx.ENGINE_VERSION, s.word_held(), [], fx.at(second),
                                    said=said)
        for second in (3, 4):   # an agent of 0.20.0, its own saying: once more, as its own kind
            console_.endpoint_heard(tenant, "older.example", fx.ENGINE_VERSION, s.word_held(), [], fx.at(second),
                                    said=older)
        for second in (5, 6):   # ADR-0014 I-8: a beat cut to its bound, then one not cut: one saying, once
            cut = dict(said, refused=dict(said["refused"], why=said["refused"]["why"][:agent.FITTED_WHY]))
            console_.endpoint_heard(tenant, "ep.example", fx.ENGINE_VERSION, s.word_held(), [], fx.at(second),
                                    said=cut if second == 5 else said)
        alarms = [f for f in console_.findings(tenant) if f["kind"] == store.NOT_POLICY]
        assert [(f["endpoint"], f["alarm"]) for f in alarms] == [("ep.example", 1), ("older.example", 1)]
        assert store.SAYING_CUT == agent.FITTED_WHY
        assert all("are not its policy's" in f["detail"] and "open wider" in f["detail"] for f in alarms)
        assert not [f for f in console_.findings(tenant) if f["kind"] == store.ANOTHER]


def test_the_saying_of_rules_not_the_policy_s_is_cut_to_the_beat_s_bound_as_the_refusal_is_and_still_read():
    """ADR-0014 B-0 (P4.4): a beat past its bound cuts both - the field of its own and the copy - to 200 bytes, in which
    each is still read as what it says."""
    why = service.NOT_POLICY % ("x" * 2000)
    body = {"beat": 60, "blind": [], "gaps": [], "takes": True, "pad": "y" * agent.BEAT_BODY_MOST,
            "refused": {"policy": "p1-0123456789ab", "why": service.FOLDER_ANOTHER % ("x" * 2000)},
            "not_policy": {"policy": "p1-0123456789ab", "why": why}}
    got = agent.fitted(body, "0" * 64)
    assert len(got["not_policy"]["why"]) == 200 and len(got["refused"]["why"]) == 200
    assert store.not_the_policys(api.said_of(got)["refused"]["why"])
    assert older_changed_by_another(got["refused"]["why"])


def test_a_return_to_the_catalog_leaves_the_folder_of_a_judging_that_runs(tmp_path):
    s, _clock, _out, target = placed_home(tmp_path)
    running = policy_.folder_new(service.engine_home(s.home))
    agent.home_made(running)
    left = policy_.folder_new(service.engine_home(s.home))
    agent.home_made(left)
    s.judging = types.SimpleNamespace(folder=running, word="p1-0123456789ab")
    s.to_catalog("p1-0123456789ab", "a test's return to the catalog")
    assert os.path.isdir(running) and not os.path.lexists(left)
    s.judging = None


# --- E-3: the record ------------------------------------------------------------------------------------------------

def failing_once(monkeypatch):
    real, failed = policy_.record, []

    def record(*given):
        if not failed:
            failed.append(given)
            raise OSError("a record that cannot be written now")
        return real(*given)
    monkeypatch.setattr(policy_, "record", record)
    return failed


def test_a_line_owed_for_a_placing_completed_is_carried_through_a_return_to_the_catalog(tmp_path, monkeypatch):
    s, _clock, _out, _target = placed_home(tmp_path)
    word = "p3-0123456789ab"
    s.held = dict(s.held, word=word, recorded=False, why="taken: a test's placing", was="none",
                  taken="2026-12-02T10:00:00.000Z")
    failing_once(monkeypatch)
    s.to_catalog(word, "a test's return to the catalog")
    assert s.owed is not None and s.held["word"] == "none" and s.record_fault is not None
    s.record_pending()
    assert s.owed is None
    taken = policy_.record_lines(s.home)
    assert [(line["word"], line["taken"], line["why"]) for line in taken] == [(word, True, "taken: a test's placing")]


def test_the_count_of_refusals_is_said_once_after_a_line_that_could_not_be_written(tmp_path, monkeypatch):
    s, _clock, _out, _target = placed_home(tmp_path)
    failing_once(monkeypatch)
    s.refusal_written("none", "p2-0123456789ab", "refused: a test's refusal", "2026-12-02T10:00:00.000Z", 2)
    assert s.refusal_pending is not None and s.refusals_unwritten == 3
    s.refusals_flush()
    (line,) = policy_.record_lines(s.home, taken=False)
    assert line["why"].count("refusals more") == 1 and "and 2 refusals more" in line["why"]


# --- E-4: what stands ------------------------------------------------------------------------------------------------

def test_a_document_that_cannot_be_held_is_a_refusal_that_stands_and_each_word_has_its_own_wait(tmp_path,
                                                                                                monkeypatch):
    s, _clock, _out, _target = placed_home(tmp_path)
    folder = policy_.folder_new(service.engine_home(s.home))
    agent.home_made(folder)
    staged = os.path.join(folder, policy_.RAQIB_DIR)
    got = {"answer": "judged", "digest": policy_.digest_of(staged), "applied": [], "off": [], "added": [],
           "places": 0, "other": 0}   # ADR-0014 E-3: answer_of's form
    word = "p4-0123456789ab"

    def too_long(held):
        raise ValueError("the policy held: past the bound its reading takes")
    monkeypatch.setattr(policy_, "held_bytes", too_long)
    s.policy_taken(types.SimpleNamespace(word=word, text=policy_.EMPTY, folder=folder), got)
    assert s.held["refused"]["policy"] == word and s.held["refused"]["stands"] is True
    assert "past the bound" in s.held["refused"]["why"] and word not in s.faults
    monkeypatch.undo()
    s.policy_fault("p5-0123456789ab", "a fault of the road")
    s.policy_fault("p5-0123456789ab", "a fault of the road")
    s.policy_fault("p6-0123456789ab", "a fault of the road")
    assert s.faults["p5-0123456789ab"]["count"] == 2 and s.faults["p6-0123456789ab"]["count"] == 1
    assert s.faults["p6-0123456789ab"]["next"] < s.faults["p5-0123456789ab"]["next"]   # its own wait, not p5's


# --- E-2: the one bound ----------------------------------------------------------------------------------------------

class Answering(http.server.BaseHTTPRequestHandler):
    """A console of the tests' own on loopback: it answers once the test lets it (S-1)."""

    def do_POST(self):
        length = int(self.headers.get("content-length") or 0)
        self.rfile.read(length)
        self.server.arrived.set()
        assert self.server.let_go.wait(HUNG)
        body = json.dumps({"word": "heard"}).encode("ascii")
        self.send_response(200)
        self.send_header("content-type", "application/json")
        self.send_header("content-length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *given):
        pass


def answering_when_let():
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Answering)
    server.arrived, server.let_go, server.daemon_threads = threading.Event(), threading.Event(), True
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def silent_listener():
    """A listener that takes connections and says nothing."""
    held = socket.socket()
    held.bind(("127.0.0.1", 0))
    held.listen(8)
    return held


def test_what_a_request_s_bound_ends_is_its_own_alone(tmp_path):
    """S-1: the first request begun, the second begun and arrived while the first waited still, then the first ended at
    its bound, then the second answered - each told by an event. Where the machine stood still so long that the first
    ended before the second had arrived, the order was not had and it is asked again with a longer bound."""
    for bound in (1, 5, 30):
        if one_bound_beside_another(bound):
            return
    raise AssertionError("the second request never arrived while the first waited")


def one_bound_beside_another(bound):
    quiet, slow = silent_listener(), answering_when_let()
    send = agent.transport_for("http://127.0.0.1:1")
    results, begun = {}, threading.Event()

    def first():
        begun.set()
        try:
            send("POST", "http://127.0.0.1:%d/api/v1/beat" % quiet.getsockname()[1], {}, b"{}", seconds=bound)
        except TimeoutError as exc:
            results["first"] = str(exc)

    def second():
        results["second"] = send("POST", "http://127.0.0.1:%d/api/v1/beat" % slow.server_address[1],
                                 {"content-type": "application/json"}, b"{}", seconds=HUNG)
    try:
        a = threading.Thread(target=first)
        a.start()
        assert begun.wait(HUNG)
        quiet.settimeout(HUNG)
        held, _address = quiet.accept()   # the first's connection made before the second's request begins
        b = threading.Thread(target=second)
        b.start()
        assert slow.arrived.wait(HUNG)
        beside = a.is_alive()
        a.join(HUNG)
        assert not a.is_alive() and "within its bound of %d s" % bound in results["first"]   # ended at its bound ...
        assert "second" not in results
        slow.let_go.set()
        b.join(HUNG)
        assert not b.is_alive() and results["second"][0] == 200   # ... and the second, alive then, was not ended by it
        held.close()
        return beside
    finally:
        slow.let_go.set()
        quiet.close()
        slow.shutdown()
        slow.server_close()


def test_a_connection_made_after_the_bound_has_passed_is_ended_at_once(monkeypatch):
    """S-1: on the test's own forward clock, moved past the bound by the slow look-up; the listener never answers."""
    quiet = silent_listener()
    made, forward = [], [0.0]
    real = socket.create_connection

    def late(address, timeout=None, *given, **more):
        forward[0] += 1.5   # a name looked up slowly: the connection is made after the bound has passed
        sock = real(address, HUNG, *given, **more)
        made.append(sock)
        return sock
    monkeypatch.setattr(socket, "create_connection", late)
    monkeypatch.setattr(agent, "mono", lambda: forward[0])
    waited, settimeout = [], socket.socket.settimeout
    monkeypatch.setattr(socket.socket, "settimeout", lambda self, value: waited.append((self, value)) or settimeout(
        self, value))
    send = agent.transport_for("http://127.0.0.1:1")
    try:
        with pytest.raises(TimeoutError):
            send("POST", "http://127.0.0.1:%d/api/v1/beat" % quiet.getsockname()[1], {}, b"{}", seconds=1)
        assert len(made) == 1 and forward == [1.5]   # not the 30 s each wait was given before: no wait was given it
        assert [value for sock, value in waited if sock is made[0]] == [HUNG]   # the look-up's own, and no other
    finally:
        quiet.close()


# --- ADR-0014 Amendment E (P4.3): the policy's protected places handed to the engine's watch, and said ------------

PLACES = [{"label": "contracts", "system": "linux", "path": "/srv/contracts"},
          {"label": "contracts-w", "system": "windows", "path": "C:\\Data\\Contracts", "names_leave": True}]
PLACED = dict(TAKEN, places=PLACES)


def places_file(home):
    return os.path.join(service.engine_home(home), policy.RAQIB_DIR, policy.HOST_NAME, policy.PLACES_NAME)


def places_in(home):
    with open(places_file(home), "rb") as handle:
        return json.loads(handle.read())


def engine_said_places(s, clock, places, file=None):
    """The engine's own state of the running child, with what its watch says of the protected places."""
    path = service.engine_state(s.home)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="ascii") as handle:
        json.dump({"mode": "host", "pid": s.child.pid, "heartbeat": agent.written(clock.t), "finished": False,
                   "stale_after_seconds": 30, "rules_overlay": {"off": [], "refused": [], "hole": None},
                   "host": {"protected": {"file": file, "places": places}}}, handle)


def test_p43_e3_a_policy_s_places_of_this_system_are_written_for_the_watch_whole_before_it_starts_again(tmp_path):
    word, text = made(PLACED)
    console = Console(word, text)
    s, clock, out, log = supervisor(tmp_path, "well", transport=console, home=enrolled_home(tmp_path))
    s.prepare()
    s.start()
    assert until(lambda: "ready" in lines_of(log))
    s.send(force=True)
    first = console.beats()[0]
    assert first["places"] == [] and first["places_other"] == 0   # none held yet: no place
    judged_by_now(s)
    assert s.held["word"] == word and s.child is None and s.policy_down == word   # stopped for the policy
    assert places_in(s.home) == {"v": 1, "places": [{"label": "contracts", "names_leave": False,
                                                     "path": "/srv/contracts"}]}   # before the watch starts again
    assert stat.S_IMODE(os.stat(places_file(s.home)).st_mode) == 0o600
    assert [p for p in os.listdir(os.path.dirname(places_file(s.home))) if p.endswith(".new")] == []
    places, why, _ident = host_places(places_file(s.home))
    assert why is None and places == [{"label": "contracts", "path": "/srv/contracts", "names_leave": False}]
    (line,) = policy.record_lines(s.home)
    assert "protected places handed to its watch: 1; of another system, passed over: 1" in line["why"]
    clock.t += 31
    s.look()
    assert s.child is not None and s.deaths == 0
    assert until(lambda: lines_of(log).count("ready") == 2)
    clock.t += agent.POLL
    s.send()   # E-4: said from what the watch says - here nothing yet: NOT protected, said so
    said = console.beats()[-1]
    assert said["places"] == [{"label": "contracts", "state": "not protected", "why": (
        "the engine's watch says nothing of it: the engine's state is not the running watch's (the engine's state is "
        "not there)")}] and said["places_other"] == 1
    engine_said_places(s, clock, [{"label": "contracts", "state": "watched", "why": None}])
    clock.t += agent.POLL
    s.send()
    assert console.beats()[-1]["places"] == [{"label": "contracts", "state": "watched", "why": None}]
    engine_said_places(s, clock, [{"label": "contracts", "state": "not protected", "why": "not there (ENOENT)"}])
    beats = len(console.beats())
    clock.t += agent.POLL
    s.send()   # a place no longer watched forces a beat in the pass that reads it
    assert len(console.beats()) == beats + 1
    assert console.beats()[-1]["places"][0] == {"label": "contracts", "state": "not protected",
                                                "why": "not there (ENOENT)"}
    s.stop()


def host_places(path):
    from raqib import protected
    return protected.read_places(path)


def test_p43_e3_a_place_this_endpoint_s_engine_refuses_refuses_the_policy_whole(tmp_path):
    word, text = made(dict(TAKEN, places=[{"label": "contracts", "system": "linux", "path": "srv/contracts"}]))
    console = Console(word, text)
    s, clock, out, log = supervisor(tmp_path, "well", transport=console, home=enrolled_home(tmp_path))
    s.prepare()
    s.send(force=True)
    judged_by_now(s)
    assert s.held["word"] == "none" and s.held["refused"]["policy"] == word and s.held["refused"]["stands"] is True
    assert "its protected places of linux" in s.held["refused"]["why"] and "a whole path of Linux" in (
        s.held["refused"]["why"])
    assert not os.path.lexists(places_file(s.home))   # nothing of it taken: not its rules, not its places
    assert not os.path.lexists(os.path.join(service.engine_home(s.home), ".raqib", "rules.d"))
    s.stop()


def test_p43_e3_the_places_are_in_the_placing_s_journal_and_a_change_by_another_brings_an_empty_list(
        tmp_path, monkeypatch):
    word, text = made(PLACED)
    console = Console(word, text)
    home = enrolled_home(tmp_path)
    s, clock, out, log = supervisor(tmp_path, "well", transport=console, home=home)
    s.prepare()
    s.send(force=True)
    broken_off(s, monkeypatch)   # the held file names the folder; nothing of it placed yet
    assert not os.path.lexists(places_file(home))
    staged = os.path.join(service.engine_home(home), policy.read_held(home)["placing"], policy.RAQIB_DIR,
                          policy.HOST_NAME, policy.PLACES_NAME)
    assert os.path.isfile(staged)
    s.stop()
    again, clock, out, log = supervisor(tmp_path, "well", transport=console, home=home)
    assert again.run(ticks=1) == 0   # its start completes the placing - the places among it - then starts the watch
    assert places_in(home)["places"][0]["label"] == "contracts" and not os.path.lexists(staged)
    assert policy.read_held(home)["placing"] is None
    for change in ("another's place", "gone"):   # E-3, C-4: found each time; no place watched under rules not held
        held = policy.read_held(home)
        if change == "gone":
            os.remove(places_file(home))
        else:
            agent.write_private(places_file(home), json.dumps({"v": 1, "places": [
                {"label": "elsewhere", "path": "/srv/elsewhere"}]}).encode("ascii"))
        third, clock, out, log = supervisor(tmp_path, "well", transport=console, home=home)
        assert third.may_start() and third.held["word"] == "none" and "changed by another" in third.held["refused"][
            "why"]
        assert places_in(home) == {"v": 1, "places": []}, change
        assert third.places_now() == ([], 0, 0)   # none held: no place said
        clock.t = third.fault["next"] + agent.TIMEOUT
        third.send(force=True)
        judged_by_now(third)
        assert third.held["word"] == word and places_in(home)["places"][0]["label"] == "contracts"
        assert held["word"] == word
        third.stop()


# --- ADR-0015 (P4.5): the road on Linux, a socket; the test's own user stands for the system's (root: tests/
# test_notice_root.py holds it with callers of other numbers) -----------------------------------------------------

from raqib2 import notice   # noqa: E402

OWNER_TREE = "101:claude:2026-12-03T10:00:01.000000Z"


def road_of(tmp_path, answer=None):
    folder = str(tmp_path / "run")
    calls = []

    def answered(caller, request):
        calls.append((caller, request))
        return {"v": 1, "answer": request[0], "service": "runs", "since": "s", "caller": caller}
    road = notice.Road(answer or answered, folder=folder)
    return road, folder, calls


def test_the_road_is_a_socket_in_a_folder_of_the_service_s_own_and_each_caller_is_the_kernel_s_word(tmp_path):
    road, folder, calls = road_of(tmp_path)
    assert road.open() is None
    try:
        assert os.stat(folder).st_mode & 0o777 == 0o755 and os.stat(road.path()).st_mode & 0o777 == 0o666
        got = notice.ask_socket(b"notices 5\n", folder, root=os.geteuid())
        assert got["caller"] == "uid:%d" % os.getuid() and calls == [("uid:%d" % os.getuid(), ("notices", 5))]
        for other in (b"run /bin/sh\n", b"state", b"x" * 100):   # closed unanswered, counted
            with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as conn:
                conn.settimeout(10)
                conn.connect(road.path())
                conn.sendall(other)
                if not other.endswith(b"\n") and len(other) < 64:
                    conn.shutdown(socket.SHUT_WR)
                try:   # closed unanswered: its end, or (past the line's bound, unread bytes left) a reset
                    assert conn.recv(100) == b""
                except ConnectionResetError:
                    pass
        assert until(lambda: road.counts["refused"] == 3) and len(calls) == 1
        with pytest.raises(notice.NotBelieved, match="is not the system's own"):   # another's: not believed
            notice.ask_socket(b"state\n", folder, root=os.geteuid() + 1)
    finally:
        road.close()
    assert not os.path.lexists(road.path())


def test_a_folder_others_may_write_or_a_thing_not_a_socket_is_never_taken_and_the_app_does_not_believe_it(tmp_path):
    road, folder, _calls = road_of(tmp_path)
    os.mkdir(folder)
    os.chmod(folder, 0o777)
    assert "is not the service's own, or others may write it" in road.open()
    with pytest.raises(notice.NotBelieved, match="others may write it"):
        notice.ask_socket(b"state\n", folder, root=os.geteuid())
    os.chmod(folder, 0o755)
    with open(os.path.join(folder, notice.SOCKET_NAME), "w") as handle:
        handle.write("a file of another's\n")
    assert "is there and is not a socket of the service's own" in road.open()
    with pytest.raises(notice.NotBelieved, match="is not a socket of the system's own"):
        notice.ask_socket(b"state\n", folder, root=os.geteuid())
    os.remove(os.path.join(folder, notice.SOCKET_NAME))
    with pytest.raises(notice.NotAnswered, match="there is no socket"):
        notice.ask_socket(b"state\n", folder, root=os.geteuid())
    with pytest.raises(notice.NotAnswered, match="there is no folder"):
        notice.ask_socket(b"state\n", str(tmp_path / "none"), root=os.geteuid())
    stale = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)   # one an earlier run left: the service's own, removed
    stale.bind(os.path.join(folder, notice.SOCKET_NAME))
    stale.close()
    assert road.open() is None
    road.close()


def test_the_callers_at_once_and_the_seconds_each_may_take_are_bounded(tmp_path, monkeypatch):
    """S-1: the places are held for as long as the test holds them where the callers at once are asked, and the bound of
    each is then asked of callers that never speak: no order of the two rests on a second of the machine's."""
    monkeypatch.setattr(notice, "CALLER_SECONDS", 10 * HUNG)
    road, folder, calls = road_of(tmp_path)
    assert road.open() is None
    held = []

    def silent():   # each says nothing: each holds a place until its bound
        for _ in range(notice.CALLERS_MOST):
            conn = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
            conn.connect(road.path())
            held.append(conn)
        assert until(lambda: road.callers == notice.CALLERS_MOST)
    try:
        silent()
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as late:
            late.settimeout(HUNG)
            late.connect(road.path())
            assert late.recv(10) == b""   # closed at once
        assert until(lambda: road.counts["busy"] >= 1)
        assert road.counts["slow"] == 0 and road.callers == notice.CALLERS_MOST   # none of them ended by its bound
        while held:
            held.pop().close()
        assert until(lambda: road.callers == 0)
        busy = road.counts["busy"]
        monkeypatch.setattr(notice, "CALLER_SECONDS", 1)
        for _ in range(notice.CALLERS_MOST):
            conn = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
            conn.connect(road.path())
            held.append(conn)
        assert until(lambda: road.counts["slow"] == notice.CALLERS_MOST)   # each ended at its bound
        assert until(lambda: road.callers == 0) and road.counts["busy"] == busy
        assert notice.ask_socket(b"state\n", folder, root=os.geteuid())["answer"] == "state"
    finally:
        for conn in held:
            conn.close()
        road.close()


def test_the_service_makes_notices_answers_its_people_and_says_its_counts_and_a_road_not_open(tmp_path):
    s, clock, out, log = supervisor(tmp_path, "well", home=enrolled_home(tmp_path))
    s.road_where = str(tmp_path / "run")
    os.makedirs(os.path.join(service.engine_home(s.home), ".raqib", "host"))
    events = service.engine_events(s.home)
    with open(events, "w", encoding="ascii") as handle:
        handle.write("{}\n")
    s.notices_look()   # the start: what is found from now on
    with open(service.owners_path(s.home), "w", encoding="ascii") as handle:
        json.dump({"v": 1, "run": "r1", "trees": {OWNER_TREE: {"owner": "uid:4321"}}}, handle)
    line = {"kind": "finding", "alarm": True, "about": "finding:1", "severity": "high", "time": "t",
            "rule": {"id": "NEW-AGENT"}, "summary": "claude ran something", "watch": {"run": "r1"},
            "subject": {"tree": OWNER_TREE, "image": "claude"}}
    with open(events, "a", encoding="ascii") as handle:
        handle.write(json.dumps(line) + "\n" + json.dumps(dict(line, about="finding:2", subject={})) + "\n")
    s.notices_look()
    assert s.notices_said() == {"made": 1, "policy": 0, "nobody": 1, "before": 0, "since": s.maker.since}
    got = s.road_answer("uid:4321", ("notices", 0))
    assert [n["rule"] for n in got["notices"]] == ["NEW-AGENT"] and got["notices"][0]["words"]
    assert s.road_answer("uid:1", ("notices", 0))["notices"] == []
    s.road_look()
    try:
        assert s.road is not None and s.road_why is None and "the road to the person at the machine is open" in \
            out.getvalue()
        assert notice.ask_socket(b"state\n", s.road_where, root=os.geteuid())["watch"] == "not running"
    finally:
        s.road_close()
    os.chmod(s.road_where, 0o777)
    s.road_at = None
    s.road_look()
    assert s.road is None and "NOT open" in out.getvalue()
    assert any(line.startswith("the road to the person at the machine is not open") for line in s.own_blind())
    clock.t += 1
    s.road_look()   # not again before ROAD_AGAIN; said once
    assert out.getvalue().count("NOT open") == 1


def test_p45b_the_road_s_counts_leave_in_the_beat_a_caller_s_fault_is_a_hole_and_the_loop_s_pause_is_said(tmp_path):
    """ADR-0015 A-4: counts alone, since the service's start, carried across a road opened again; a caller's fault of
    any kind said as a hole (no alarm); G-5: the policy's stop's words carry the loop's pause and its length."""
    s, clock, out, log = supervisor(tmp_path, "well", home=enrolled_home(tmp_path))
    assert s.road_counted() is None   # a test's supervisor: no road
    s.road_where = str(tmp_path / "run")
    s.road_look()
    try:
        assert s.road is not None
        assert notice.ask_socket(b"state\n", s.road_where, root=os.geteuid())["service"] == "runs"
        assert until(lambda: s.road_counted()["answered"] == 1)
        s.road.faulted(RuntimeError("a fault of the answer"))
        line = [x for x in s.own_blind() if x.startswith("the road to the person: 1 caller(s) ended by a fault")]
        assert line and "(the last: RuntimeError)" in line[0]
        assert "a caller's thread ended by a fault of the service's own (RuntimeError)" in out.getvalue()
        s.road_close()   # its counts carried
        assert s.road_counted() == {"answered": 1, "refused": 0, "busy": 0, "slow": 0, "gone": 0, "fault": 1}
    finally:
        s.road_close()
    assert "%d s for it" in service.POLICY_STOP and "no beat, no sending and no look at notices" in \
        service.POLICY_STOP
    words = service.POLICY_STOP % ("t", "p2-aaaaaaaaaaaa", "none", 45, "stopped")
    assert "the service's loop paused 45 s for it" in words


def test_p45b_after_a_hard_end_the_group_of_the_watch_is_looked_at_and_its_helpers_ended(tmp_path):
    """G-4 (its words; the real helper's end is read as root in tests/test_notice_root.py)."""
    proc = tmp_path / "proc"
    for pid, group in ((10, 10), (11, 10), (12, 99)):
        (proc / str(pid)).mkdir(parents=True)
        (proc / str(pid) / "stat").write_text("%d (py) S 1 %d %d 0 0" % (pid, group, group), encoding="ascii")
    assert sorted(service.group_members(10, str(proc))) == [10, 11] and service.group_members(5, str(proc)) == []
    ended = []

    def kill():
        ended.append(10)
        for pid in (10, 11):
            (proc / str(pid) / "stat").unlink()
    words = service.group_ended(10, sleep=lambda s: None, mono=time.monotonic, proc=str(proc), kill=kill)
    assert ended == [10] and words.startswith("2 helper(s) of its own left in its group") and "NOT" not in words
    assert service.group_ended(10, proc=str(proc), kill=kill) == "no helper of its own was left in its group"


class _Failing:
    """A road that opens, fails, and drains for a number of looks (ADR-0015 C-2)."""
    made = []

    clock = None

    def __init__(self, answer, folder=None, pipe=None, told=None):
        self.failed, self.until, self.opened = None, 0, False
        self.counts, self.fault_kind = {key: 0 for key in notice.ROAD_COUNTS}, None
        _Failing.made.append(self)

    def open(self):
        self.opened = True
        return None if len(_Failing.made) == 1 else "the first instance is held by a caller's (the stand-in's)"

    def close(self):
        pass

    def counted(self):
        return dict(self.counts)

    def draining(self):
        return _Failing.clock.t < self.until


def test_p46_c2_a_road_that_failed_is_tried_again_at_each_tick_while_it_drains_then_every_minute(tmp_path,
                                                                                               monkeypatch):
    s, clock, out, log = supervisor(tmp_path, "well", home=enrolled_home(tmp_path))
    s.road_where = str(tmp_path / "run")
    _Failing.made, _Failing.clock = [], clock
    monkeypatch.setattr(service.notice, "Road", _Failing)
    s.road_look()
    first = _Failing.made[0]
    assert s.road is first and s.road_why is None
    first.failed, first.until = "the listening end failed (OSError)", clock.t + 3.5
    s.road_look()   # failed: closed, opened again at once - its first instance still held
    assert len(_Failing.made) == 2 and s.road is None and "NOT open" in out.getvalue()
    for tick in range(4):   # at each tick while it drains (three), and once more after
        clock.t += service.TICK
        s.road_look()
        assert len(_Failing.made) == 3 + tick, tick
    for _ in range(5):   # drained: every ROAD_AGAIN seconds, as before
        clock.t += service.TICK
        s.road_look()
    assert len(_Failing.made) == 6 and out.getvalue().count("NOT open") == 1   # said once
    clock.t += notice.ROAD_AGAIN
    s.road_look()
    assert len(_Failing.made) == 7
    first.until = clock.t + 10 ** 6   # one that never drains: tried at each tick within ROAD_DRAIN seconds alone
    s.road_old, s.road_old_at = first, clock.t
    tries = len(_Failing.made)
    for _ in range(service.ROAD_DRAIN + 5):
        clock.t += service.TICK
        s.road_look()
    assert len(_Failing.made) - tries == service.ROAD_DRAIN and service.ROAD_DRAIN == notice.CALLER_SECONDS + 5


GRANDCHILD = ("import subprocess, sys, time; subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)']); "
              "time.sleep(float(sys.argv[1])); sys.exit(int(sys.argv[2]))")


@pytest.mark.parametrize("end", ["its own", "asked"])
def test_p46_c2_after_every_end_of_the_watch_its_group_is_looked_at_and_what_is_left_ended_and_said(tmp_path, end):
    """ADR-0015 C-2: not after a hard end alone - a watch that ended by itself, and one asked that ended within its
    bound, each leaving a child of its own in its group (as the watch's helpers are): ended with it and said. The
    real watch's helpers are read as root in tests/test_notice_root.py."""
    s = service.Supervisor(str(tmp_path / "agent"), command=[sys.executable, "-I", "-c", GRANDCHILD,
                                                             "1" if end == "its own" else "60", "3"],
                           out=io.StringIO(), output=subprocess.DEVNULL, version=lambda: carried.VERSION)
    s.prepare()
    s.start()
    group = s.child.pid
    try:
        assert until(lambda: len(service.group_members(group)) >= 2)   # the child and its own
        if end == "its own":   # D-2: its end learned without reaping it, as the service learns it
            assert until(lambda: os.waitid(os.P_PID, group, os.WEXITED | os.WNOHANG | os.WNOWAIT) is not None)
            assert s.look() is True
            said = s.out.getvalue()
            assert "the engine's watch ended with code 3 (1 helper(s) of its own left in its group" in said, said
        else:
            words = s.end_child()
            assert words.startswith("the engine's watch was asked to end and ended within") and (
                "; 1 helper(s) of its own left in its group (the protected places' marks among what they hold) were "
                "ended with it") in words, words
        assert service.group_members(group) == [] and s.group is None
    finally:
        if s.child is not None:
            s.child.kill()
            s.child.wait(30)
        s.stop()


def test_p46_c2_a_child_not_of_the_service_s_own_making_has_no_group_looked_at(tmp_path, monkeypatch):
    s, clock, out, log = supervisor(tmp_path, "well")
    monkeypatch.setattr(service.subprocess, "Popen", lambda command, **kwargs: _Started())
    s.prepare()
    s.start()
    assert s.group is None and s.group_after(s.child) is None


def test_g2_a_watch_reaped_by_another_road_is_said_with_its_code_not_known(tmp_path):
    """ADR-0016 A-11 (P4.6b G-2): a leader reaped by a road that is not the child object's own (the system's wait
    alone) leaves the system nothing to say of its code: the line says it as not known, never as 0, and nothing of
    its group is ended. The child left in the group is the test's own, ended by the test."""
    s = service.Supervisor(str(tmp_path / "agent"), command=[sys.executable, "-I", "-c", GRANDCHILD, "1", "3"],
                           out=io.StringIO(), output=subprocess.DEVNULL, version=lambda: carried.VERSION)
    s.prepare()
    s.start()
    group = s.child.pid
    left = []
    try:
        assert until(lambda: len(service.group_members(group)) >= 2)
        left = [pid for pid in service.group_members(group) if pid != group]
        os.waitpid(group, 0)   # reaped by the system's own wait: the child object never learns its code
        assert s.child.returncode is None
        assert s.look() is True
        said = s.out.getvalue()
        assert "the engine's watch %s (%s)" % (service.ended_words(service.CODE_NOT_KNOWN), service.GROUP_UNHELD) in (
            said), said
        assert "ended with code 0" not in said and "its code not known" in said
        assert [pid for pid in service.group_members(group) if pid in left] == left   # nothing of it was ended
    finally:
        for pid in left:
            try:
                os.kill(pid, 9)   # the test's own grandchild
            except ProcessLookupError:
                pass
        s.stop()


def test_p46b_d2_a_watch_reaped_before_its_group_was_looked_at_has_nothing_of_its_group_ended_and_it_is_said(tmp_path):
    """ADR-0015 D-2: once the leader is reaped its number may be another program's: nothing is ended, and that is
    said. The child left in the group is the test's own, ended by the test."""
    s = service.Supervisor(str(tmp_path / "agent"), command=[sys.executable, "-I", "-c", GRANDCHILD, "1", "3"],
                           out=io.StringIO(), output=subprocess.DEVNULL, version=lambda: carried.VERSION)
    s.prepare()
    s.start()
    group = s.child.pid
    left = []
    try:
        assert until(lambda: len(service.group_members(group)) >= 2)
        left = [pid for pid in service.group_members(group) if pid != group]
        s.child.wait(30)   # reaped by another road than the service's look
        assert s.look() is True
        said = s.out.getvalue()
        assert "the engine's watch ended with code 3 (%s)" % service.GROUP_UNHELD in said, said
        assert [pid for pid in service.group_members(group) if pid in left] == left   # nothing of it was ended
    finally:
        for pid in left:
            try:
                os.kill(pid, 9)   # the test's own grandchild
            except ProcessLookupError:
                pass
        s.stop()


def test_p46b_d1_an_end_found_at_a_policy_s_taking_has_its_group_looked_at(tmp_path):
    """ADR-0015 D-1: the road where the service finds its watch ended as it takes a policy (C-7), driven whole: the
    watch's own child left in its group is looked for, ended and said there too."""
    word, text = made(TAKEN)
    console = Console(word, text)
    s, clock, out, log = supervisor(tmp_path, "well", transport=console, home=enrolled_home(tmp_path))
    s.command = [sys.executable, "-I", "-c", GRANDCHILD, "60", "3"]
    s.prepare()
    s.start()
    group = s.child.pid
    try:
        assert until(lambda: len(service.group_members(group)) >= 2)
        s.send(force=True)
        s.child.terminate()   # the test's own child alone, ended while the policy is judged; not reaped by the test
        assert until(lambda: os.waitid(os.P_PID, group, os.WEXITED | os.WNOHANG | os.WNOWAIT) is not None)
        judged_by_now(s)
        said = out.getvalue()
        assert s.deaths == 1 and s.held["word"] == word
        assert ("the engine's watch was ended by SIGTERM (1 helper(s) of its own left in its group (the protected "
                "places' marks among what they hold) were ended with it)") in said, said[-1500:]
        assert service.group_members(group) == []
    finally:
        s.stop()


def test_p46b_d7_a_failed_road_s_counts_are_taken_in_full_once_it_has_drained_and_its_fault_said(tmp_path,
                                                                                                monkeypatch):
    """ADR-0015 D-7: what its callers count while it drains reaches the beat; a fault of the service's own in a
    caller's thread of the draining road is said as a hole."""
    s, clock, out, log = supervisor(tmp_path, "well", home=enrolled_home(tmp_path))
    s.road_where = str(tmp_path / "run")
    _Failing.made, _Failing.clock = [], clock
    monkeypatch.setattr(service.notice, "Road", _Failing)
    s.road_look()
    first = _Failing.made[0]
    first.counts["answered"] = 2
    first.failed, first.until = "the listening end failed (OSError)", clock.t + 3.5
    s.road_look()
    first.counts["answered"], first.counts["fault"], first.fault_kind = 3, 1, "KeyError"   # counted after it failed
    assert s.road_counted()["answered"] == 3 and s.road_counted()["fault"] == 1   # read live while it drains
    assert [x for x in s.own_blind() if "1 caller(s) ended by a fault" in x and "(the last: KeyError)" in x]
    for _ in range(5):
        clock.t += service.TICK
        s.road_look()
    assert s.road_olds == [] and s.road_carried["answered"] == 3 and s.road_carried["fault"] == 1   # carried whole
    assert s.road_counted()["answered"] == 3 and s.road_counted()["fault"] == 1   # once, never twice
    s.road_close()


def test_p46b_d8_d13_the_watch_s_own_counts_leave_in_the_beat_as_counts_alone(tmp_path):
    """ADR-0015 D-8, D-13: C-1's count (nothing under the service) and an asking's repeats, read from the watch's own
    state, in the beat as counts alone; none where the state says neither."""
    home = enrolled_home(tmp_path)
    assert service.watch_counts(home) is None
    path = service.engine_state(home)
    os.makedirs(os.path.dirname(path), mode=0o700)
    for top, _dirs, _names in os.walk(os.path.join(home, service.ENGINE_DIR)):
        os.chmod(top, 0o700)
    with open(path, "w", encoding="ascii") as handle:
        json.dump({"mode": "host", "host": {"reach_lines_held": 0, "stop_asked_again": 3}}, handle)
    assert service.watch_counts(home) == {"own_feed": 0, "asked_again": 3}
    with open(path, "w", encoding="ascii") as handle:
        json.dump({"mode": "host", "host": {"reach_lines_held": True, "stop_asked_again": -1}}, handle)
    assert service.watch_counts(home) is None
    with open(path, "w", encoding="ascii") as handle:
        json.dump({"mode": "host", "host": {"reach_lines_held": 2, "stop_asked_again": 0}}, handle)
    wire = Wire()
    s, clock, out, log = supervisor(tmp_path, "well", transport=wire, home=home)
    s.prepare()
    s.send(force=True)
    beats = [body for kind, body in wire.sent if kind == "beat"]
    assert beats and beats[-1]["watch_counts"] == {"own_feed": 2, "asked_again": 0}
    s.stop()


def test_g5_the_failed_roads_followed_are_bounded_and_one_that_did_not_drain_is_said(tmp_path, monkeypatch):
    """ADR-0016 A-11 (P4.6b G-5): failed roads whose callers' threads never end are followed while they drain at most
    ROAD_OLDS_MOST; past it the oldest is let go - its counts until then carried - and that is said."""
    s, clock, out, log = supervisor(tmp_path, "well", home=enrolled_home(tmp_path))
    s.road_where = str(tmp_path / "run")
    _Failing.made, _Failing.clock = [], clock
    monkeypatch.setattr(service.notice, "Road", _Failing)
    monkeypatch.setattr(service, "ROAD_OLDS_MOST", 2)
    monkeypatch.setattr(_Failing, "open", lambda self: None)
    monkeypatch.setattr(_Failing, "draining", lambda self: True)   # a caller's thread of each never ends
    s.road_look()
    for n in range(4):
        _Failing.made[-1].counts["answered"] = 1
        _Failing.made[-1].failed = "the listening end failed (OSError)"
        s.road_look()
    assert len(s.road_olds) == 2 and s.road_carried["answered"] == 2
    said = out.getvalue()
    assert said.count("a road that failed did NOT drain") == 2 and "at most 2 are kept while they drain" in said
    s.road_close()


# --- ADR-0028 decision 3 (P14.1): the Linux road's own tests, from tests/test_notice.py, whole as they were: a
#     socket of a path is not in Windows' Python, where the gate does not collect this file and says so --------

def test_p46b_d7_d11_on_linux_a_caller_s_thread_that_cannot_start_closes_the_connection_and_gives_back_its_slot(
        tmp_path, monkeypatch):
    """ADR-0015 D-7, D-11: on Linux the connection is closed, the callers' count is nothing again, and the road's
    failure is said (the service opens it again)."""
    from test_notice import no_caller_s_thread
    refused = no_caller_s_thread()
    folder = str(tmp_path / "run")
    linux = notice.Road(lambda caller, request: {"v": 1}, folder=folder)
    assert linux.open() is None
    monkeypatch.setattr(threading.Thread, "start", refused)
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as conn:
        conn.connect(linux.path())
        linux.thread.join(HUNG)
        conn.settimeout(5)
        assert conn.recv(16) == b""   # closed by the service
    monkeypatch.undo()
    assert linux.failed == "the listening end failed (RuntimeError)" and linux.callers == 0
    assert not linux.draining()
    linux.close()


def test_p46b_d7_on_linux_slow_is_a_caller_that_took_too_long_and_the_service_s_own_fault_is_a_fault(tmp_path,
                                                                                                 monkeypatch):
    folder = str(tmp_path / "run")

    def answer(caller, request):
        if request == ("notices", 7):
            raise RuntimeError("a fault of the answer")
        return {"v": 1, "answer": request[0], "service": "runs"}
    road = notice.Road(answer, folder=folder)
    assert road.open() is None
    try:
        def ask(data):
            with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as conn:
                conn.connect(road.path())
                conn.sendall(data)
                conn.settimeout(HUNG)
                try:
                    return conn.recv(4096)
                except OSError:
                    return b""
        ask(b"notices 7\n")   # the service's own answer at fault
        monkeypatch.setattr(notice, "peer_uid", lambda conn: (_ for _ in ()).throw(OSError("getsockopt")))
        ask(b"state\n")       # the kernel's word of who called, at fault
        monkeypatch.undo()
        monkeypatch.setattr(notice, "CALLER_SECONDS", 0.3)
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as conn:   # says nothing: past its seconds
            conn.connect(road.path())
            conn.settimeout(HUNG)
            assert conn.recv(16) == b""
        monkeypatch.undo()
        end = time.monotonic() + HUNG
        while (road.counted()["fault"] < 2 or road.counted()["slow"] < 1) and time.monotonic() < end:
            time.sleep(0.02)
        assert road.counted() == dict(road.counted(), fault=2, slow=1, answered=0)
        assert road.fault_kind in ("RuntimeError", "OSError")
    finally:
        road.close()
