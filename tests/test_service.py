"""ADR-0005 decisions 1 and 2: the endpoint's one service, tested in process with a child of the tests' own that
dies, hangs and ends well. The supervisor's clock and its waits are replaced; a real wait is a moment alone, to
let a real child start or end. Nothing here touches the system outside the test's own folder."""

import ast
import io
import json
import os
import subprocess
import sys
import time

from raqib import eventlog, host

import pytest

from raqib2 import agent, cli, service
from raqib2 import engine as carried
from raqib2.server import api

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

    def __call__(self, method, url, headers, body):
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
    """A real child's start or end: looked at for a moment at a time, ten seconds at most."""
    for _ in range(2000):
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
    assert "the engine's watch was stopped: it ended with code 0" in words
    assert words.splitlines()[-1] == "raqib2 agent service: stopped"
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
    assert clock.t - started >= service.STOP_WAIT
    assert "did not end in %d s after SIGTERM, and was killed" % service.STOP_WAIT in out.getvalue()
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
    assert s.command == [sys.executable, "-I", "-m", "raqib", "watch", "--host", "--no-page", "--no-notify",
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
    with open(service.__file__, encoding="ascii") as handle:
        source = handle.read()
    tree = ast.parse(source)
    calls = [node.func for node in ast.walk(tree) if isinstance(node, ast.Call) and isinstance(node.func,
                                                                                            ast.Attribute)]
    for func in calls:
        assert func.attr not in ("kill", "killpg", "terminate", "send_signal", "pthread_kill") or (
            isinstance(func.value, ast.Name) and func.value.id == "child"), ast.dump(func)
    assert "os.kill" not in source and "killpg" not in source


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
