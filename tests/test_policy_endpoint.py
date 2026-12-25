"""ADR-0012 decisions 7 and 8, the endpoint's side (P3.3), on every system: the document's form and word as the
console makes them, the judging by this endpoint's own engine in a child of the agent's own interpreter (the engine
of engine/, called and not changed), the placing whole or not at all, the held policy and the endpoint's own record,
what the engine reports off, and the request's bound in time and size. The supervisor's taking of a policy, its
stop and its beats are in tests/test_service.py (Linux alone, ADR-0005 A-9), with the end to end on loopback. The
rule switched is a catalog rule turned off (NET-TOOL); the rule added names a made-up program."""

import ast
import hashlib
import http.server
import itertools
import json
import os
import subprocess
import sys
import threading
import time

import pytest

import server_fixtures as fx
from raqib2 import agent, policy, service
from raqib2.server import policy as console_policy
from raqib2.server import store

OFF = {"NET-TOOL": {"status": "off"}}
MADE_UP = {"fires": "raqib2-made-up-tool", "id": "MADE-UP-TOOL", "quiet": "ls", "severity": "low", "title": "",
           "values": ["raqib2-made-up-tool"], "when": "program"}
TAKEN = {"added": [MADE_UP], "agent": {"beat": 10}, "format": 1, "overlay": OFF}
NOT_A_RULE = {"added": [], "agent": {}, "format": 1, "overlay": {"NO-SUCH-RULE": {"status": "off"}}}
BOUND = 120   # seconds a real judging is waited for at most


def home_of(tmp_path, name="agent"):
    home = str(tmp_path / name)
    agent.home_made(home)
    agent.home_made(service.engine_home(home))
    return home


def judging(home, word, text, command=None, seconds=policy.JUDGE_SECONDS, mono=None):
    folder = policy.folder_new(service.engine_home(home))
    agent.home_made(folder)
    made = policy.Judging(word, text, folder, command or policy.child_command(folder, policy.code_folders()),
                          service.judging_environment(folder), seconds, mono=mono)
    return made.start()


def ended(judge, bound=BOUND):
    end = time.monotonic() + bound
    while time.monotonic() < end:
        got = judge.poll()
        if got is not None:
            return got
        time.sleep(0.05)
    judge.end()
    raise AssertionError("the judging did not end within %d s" % bound)


# --- E4: the form, as the console's; a form not known refused whole --------------------------------------------------

FORMS = [
    policy.empty(), TAKEN, NOT_A_RULE,
    {"added": [], "agent": {}, "format": 1, "overlay": {"HOST-RHYTHM": {"thresholds": {"k": 4}}}},
    dict(TAKEN, extra=1), {k: v for k, v in TAKEN.items() if k != "agent"}, dict(TAKEN, format=2),
    dict(TAKEN, format="1"), dict(TAKEN, overlay={"NET-TOOL": {"status": "off", "since": "now"}}),
    dict(TAKEN, overlay={"NET-TOOL": {"status": "sleeping"}}), dict(TAKEN, overlay={"NET-TOOL": {}}),
    dict(TAKEN, overlay={"NET: TOOL": {"status": "off"}}), dict(TAKEN, overlay={"R": {"thresholds": {"k": "4"}}}),
    dict(TAKEN, overlay={"R": {"thresholds": {"k": 0}}}), dict(TAKEN, overlay={"R": {"thresholds": {"k": True}}}),
    dict(TAKEN, overlay={"R": {"thresholds": {}}}), dict(TAKEN, agent={"beat": 5}),
    dict(TAKEN, agent={"beat": 3601}), dict(TAKEN, agent={"beat": "60"}), dict(TAKEN, agent={"server": "x"}),
    dict(TAKEN, added=[dict(MADE_UP, file="x.yaml")]), dict(TAKEN, added=[dict(MADE_UP, values="terraform")]),
    dict(TAKEN, added=[dict(MADE_UP, values=[""])]), dict(TAKEN, added=[dict(MADE_UP, id="")]),
    dict(TAKEN, added=[{k: v for k, v in MADE_UP.items() if k != "quiet"}]),
    dict(TAKEN, added=[dict(MADE_UP, id="R-%d" % n) for n in range(policy.ADDED_MOST + 1)]),
    dict(TAKEN, added=[dict(MADE_UP, title="t" * (policy.TEXT_MOST + 1))]), "not a document", [], None,
    # ADR-0014 E-1: the places, of their shape (whether a place is of a place's form is the engine's: below)
    dict(TAKEN, places=[]), dict(TAKEN, places=[{"label": "keys", "system": "linux", "path": "/srv/keys"},
                                                {"label": "keys", "system": "windows", "path": "C:\\Keys",
                                                 "names_leave": True}]),
    dict(TAKEN, places={}), dict(TAKEN, places=[{"label": "k", "system": "macos", "path": "/k"}]),
    dict(TAKEN, places=[{"label": "k", "system": "linux", "path": "/k", "names_leave": "yes"}]),
    dict(TAKEN, places=[{"label": "k", "system": "linux", "path": "/k", "names": True}]),
    dict(TAKEN, places=[{"label": "k", "system": "linux"}]), dict(TAKEN, places=[{"label": 7, "system": "linux",
                                                                                  "path": "/k"}]),
    dict(TAKEN, places=[{"label": "k%d" % n, "system": "linux", "path": "/k%d" % n} for n in range(129)]),
    # ADR-0015 decision 2: what a person is shown - held only where not the default, of its form or refused whole
    dict(TAKEN, notices={"level": "high", "places_always": True}), dict(TAKEN, notices={"level": "none",
                                                                                         "places_always": False}),
    dict(TAKEN, notices={"level": "all", "places_always": True}), dict(TAKEN, notices={"level": "some",
                                                                                        "places_always": True}),
    dict(TAKEN, notices={"level": "high"}), dict(TAKEN, notices={"level": "high", "places_always": "yes"}),
    dict(TAKEN, notices={"level": "high", "places_always": True, "hidden": True}), dict(TAKEN, notices=None),
]


@pytest.mark.parametrize("n", range(len(FORMS)))
def test_the_endpoint_s_form_is_the_console_s(n):
    doc = FORMS[n]
    try:
        console = console_policy.form(doc)
    except console_policy.Refused:
        console = "refused"
    try:
        mine = policy.form(doc)
    except policy.Refused as exc:
        mine = "refused"
        assert "the whole document is refused" in str(exc)
    assert mine == console


def test_a_key_the_form_does_not_know_refuses_the_whole_document_before_its_engine_is_asked():
    for doc in (dict(TAKEN, extra=1), dict(TAKEN, format=2), dict(TAKEN, agent={"server": "console.example"})):
        got, lines = policy.document_of(policy.canonical(doc))
        assert got is None and len(lines) == 1 and "the whole document is refused" in lines[0]


# --- E1: the word the bytes make -------------------------------------------------------------------------------------

def test_the_word_is_the_store_s_and_the_bytes_must_make_it():
    text = policy.canonical(TAKEN)
    for number in (1, 7, 123456789):
        assert policy.word_of(number, text) == store.policy_word(number, text)
    word = store.policy_word(3, text)
    assert policy.made(word, text) is None
    assert "do not make the word" in policy.made("p3-000000000000", text)
    assert policy.made(word.replace("p3-", "p4-"), text) is None   # the number is the group's, not of the bytes
    assert "fixed order" in policy.made(word, json.dumps(TAKEN))       # not the one fixed order: refused
    assert "ASCII" in policy.made(word, text.replace("low", "l\u00f6w"))
    assert policy.made("none", policy.EMPTY) is None and policy.made("none", text) is not None
    assert policy.made("p0-000000000000", text) is not None and policy.made(None, text) is not None
    for said in ("none", word):
        assert policy.word_said(said) == said and agent.POLICY_WORD.match(said)
    for said in (None, 3, "", "p1", "P3-" + word[3:], word + " ", "p3-ABCDEF012345"):
        assert policy.word_said(said) is None


# --- E2: judged again here, by this endpoint's own engine, in a closed folder of the engine's home -----------------

def test_a_policy_is_judged_by_the_endpoint_s_own_engine_in_a_child_of_its_own_interpreter(tmp_path):
    home = home_of(tmp_path)
    text = policy.canonical(TAKEN)
    judge = judging(home, store.policy_word(1, text), text)
    folder = judge.folder
    assert os.path.dirname(folder) == service.engine_home(home) and policy.FOLDER_NAME.match(os.path.basename(folder))
    if os.name != "nt":   # a fact of POSIX: the folder is closed to every other user
        assert oct(os.stat(folder).st_mode & 0o777) == "0o700"
    assert judge.command[:4] == [sys.executable, "-I", "-B", "-c"] and judge.command[5] == folder   # ADR-0015 decision 8
    got = ended(judge)
    staged = os.path.join(folder, policy.RAQIB_DIR)
    assert got == {"answer": "judged", "applied": ["NET-TOOL off (since -)"], "off": ["NET-TOOL"],
                   "added": ["MADE-UP-TOOL"], "overlay": True, "digest": policy.digest_of(staged),   # C-4
                   "places": 0, "other": 0}   # ADR-0014 E-3: no place - an empty list staged
    with open(os.path.join(staged, policy.HOST_NAME, policy.PLACES_NAME), "rb") as handle:
        assert json.loads(handle.read()) == {"v": 1, "places": []}
    policy.judged_tree(staged)   # C-10: what the child wrote is the agent's own, nobody else's to write
    if os.name != "nt":   # its mask: nobody else may read it either
        assert oct(os.stat(os.path.join(staged, policy.OVERLAY_NAME)).st_mode & 0o777) == "0o600"
    assert os.path.isfile(os.path.join(staged, policy.OVERLAY_NAME))
    assert sorted(os.listdir(os.path.join(staged, policy.RULES_NAME))) == ["MADE-UP-TOOL"]
    rule = os.path.join(staged, policy.RULES_NAME, "MADE-UP-TOOL")
    assert "MADE-UP-TOOL.yaml" in os.listdir(rule) and len(os.listdir(rule)) >= 3   # the rule and its two examples


@pytest.mark.parametrize("doc, said", [
    (NOT_A_RULE, "NO-SUCH-RULE: no such rule"),
    ({"added": [], "agent": {}, "format": 1, "overlay": {"HOST-RHYTHM": {"thresholds": {"k": 9}}}}, "no longer fires"),
    (dict(TAKEN, added=[dict(MADE_UP, fires="ls", quiet="git")]), "refused by the fixture runner"),
    (dict(TAKEN, added=[dict(MADE_UP, id="lower-case")]), "an id is upper-case"),
    (dict(TAKEN, added=[dict(MADE_UP, when="path", values=["~/.example"], fires="/srv/example/a",
                             quiet="/srv/other/a")]), "begins with ~"),
])
def test_what_the_endpoint_s_engine_refuses_is_said_in_its_words_and_nothing_is_left_to_place(tmp_path, doc, said):
    home = home_of(tmp_path)
    text = policy.canonical(doc)
    judge = judging(home, store.policy_word(2, text), text)
    got = ended(judge)
    assert got["answer"] == "refused" and any(said in line for line in got["lines"]), got
    assert not any(judge.folder in line for line in got["lines"])   # its folder said as words of its own


def test_a_judging_past_its_bound_is_ended_and_refused_and_its_child_alone_ended(tmp_path):
    home = home_of(tmp_path)
    slow = [sys.executable, "-I", "-c", "import time; time.sleep(600)"]
    clock = fx.OwnClock()   # ADR-0023 T-1: its bound is of the test's own clock
    judge = judging(home, "p1-000000000000", policy.EMPTY, command=slow, seconds=60, mono=clock)
    assert judge.poll() is None
    clock.moved(59)
    assert judge.poll() is None and judge.child.poll() is None   # a second before its bound it judges still
    clock.moved(1)
    got = judge.poll()   # at its bound, at the first look
    assert got["answer"] == "fault" and got["ended"] is True and "passed its bound of 60 s" in got["lines"][0]
    assert judge.child.poll() is not None
    quiet = [sys.executable, "-I", "-c", "pass"]   # a child that ends with no answer
    got = ended(judging(home, "p1-000000000000", policy.EMPTY, command=quiet))
    assert got == {"answer": "fault", "lines": ["the judging gave no answer of its form (its child ended with 0)"]}


def test_the_judging_s_child_has_no_shell_and_on_windows_no_console_window(tmp_path, monkeypatch):
    seen = []

    class Started:
        pid = 4242

        def poll(self):
            return None
    monkeypatch.setattr(policy.subprocess, "Popen", lambda command, **kw: seen.append((command, kw)) or Started())
    home = home_of(tmp_path)
    for system in ("posix", "nt"):
        folder = policy.folder_new(service.engine_home(home))
        agent.home_made(folder)
        policy.Judging("none", policy.EMPTY, folder, ["python", "-I"], {"HOME": folder}, system=system).start()
    (posix, kw_posix), (nt, kw_nt) = seen
    assert "shell" not in kw_posix and "shell" not in kw_nt and kw_posix["stdin"] == subprocess.DEVNULL
    assert "creationflags" not in kw_posix and kw_nt["creationflags"] == 0x08000000
    assert kw_nt["cwd"].startswith(service.engine_home(home))
    env = service.judging_environment("C:\\ProgramData\\Raqib2\\engine\\policy-judging-x", {
        "SystemRoot": "C:\\Windows", "ProgramData": "C:\\ProgramData", "RAQIB2_DB": "secret"}, system="nt")
    assert env["HOME"] == env["USERPROFILE"] == env["TEMP"] == env["TMP"] == "C:\\ProgramData\\Raqib2\\engine\\" \
        "policy-judging-x" and env["PATH"] == "C:\\Windows\\System32;C:\\Windows" and "RAQIB2_DB" not in env
    assert service.judging_environment("/x", {"RAQIB2_DB": "secret"}, system="posix") == {
        "HOME": "/x", "PATH": service.ENGINE_PATH, "LANG": "C.UTF-8", "TMPDIR": "/x"}


def test_the_policy_module_ends_nothing_but_its_judging_s_child():
    with open(policy.__file__, encoding="ascii") as handle:
        tree = ast.parse(handle.read())
    for func in [n.func for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)]:
        assert func.attr not in ("kill", "killpg", "terminate", "send_signal", "pthread_kill") or (
            isinstance(func.value, ast.Name) and func.value.id == "child"), ast.dump(func)


# --- E2: placing whole, a placing broken off completed ---------------------------------------------------------------

def judged_folder(home, doc):
    text = policy.canonical(doc)
    judge = judging(home, store.policy_word(1, text), text)
    assert ended(judge)["answer"] == "judged"
    return judge.folder


def test_what_was_judged_is_placed_whole_the_rules_folder_made_equal_to_the_policy(tmp_path):
    home = home_of(tmp_path)
    engine = service.engine_home(home)
    target = os.path.join(engine, policy.RAQIB_DIR)
    os.makedirs(os.path.join(target, policy.RULES_NAME, "OLD-RULE"))   # a rule of an earlier policy's
    folder = judged_folder(home, TAKEN)
    staged = policy.digest_of(os.path.join(folder, policy.RAQIB_DIR))
    policy.place(engine, folder, True)
    assert policy.digest_of(target) == staged
    assert os.listdir(os.path.join(target, policy.RULES_NAME)) == ["MADE-UP-TOOL"]   # equal to the policy
    assert os.listdir(os.path.join(folder, policy.BEFORE)) == [policy.RULES_NAME]   # the old one moved aside
    policy.place(engine, folder, True)   # done again: nothing more to do, nothing changed
    assert policy.digest_of(target) == staged
    assert policy.removed_folder(folder) is None and not os.path.lexists(folder)
    folder = judged_folder(home, policy.empty())   # the catalog as it comes: no overlay, no rule
    policy.place(engine, folder, False)
    assert not os.path.lexists(os.path.join(target, policy.OVERLAY_NAME))
    assert os.listdir(os.path.join(target, policy.RULES_NAME)) == []


def test_a_placing_broken_off_part_way_is_completed_by_the_same_call(tmp_path, monkeypatch):
    home = home_of(tmp_path)
    engine = service.engine_home(home)
    first = judged_folder(home, TAKEN)
    policy.place(engine, first, True)
    folder = judged_folder(home, dict(TAKEN, added=[], overlay={"NET-TOOL": {"status": "off"},
                                                                "SECRET-OUTPUT": {"status": "off"}}))
    staged = policy.digest_of(os.path.join(folder, policy.RAQIB_DIR))
    real, calls = os.replace, []

    def broken(source, target):   # the overlay's step fails, as a power cut there would leave it
        calls.append(target)
        raise OSError("broken off (a test)")
    monkeypatch.setattr(policy.os, "replace", broken)
    with pytest.raises(OSError):
        policy.place(engine, folder, True)
    target = os.path.join(engine, policy.RAQIB_DIR)
    assert os.listdir(os.path.join(target, policy.RULES_NAME)) == [] and calls   # half: the rules, not the overlay
    assert policy.digest_of(target) != staged
    monkeypatch.setattr(policy.os, "replace", real)
    policy.place(engine, folder, True)
    assert policy.digest_of(target) == staged


# --- E4: the held policy, and the endpoint's own record, private --------------------------------------------------

def test_the_held_policy_is_private_judged_and_of_its_form(tmp_path):
    home = home_of(tmp_path)
    assert policy.read_held(home) == policy.held_default()
    text = policy.canonical(TAKEN)
    held = dict(policy.held_default(), word=store.policy_word(2, text), document=text, beat=10, taken="t",
                digest="0" * 64, overlay=True, was="none")
    policy.write_held(home, held)
    assert policy.read_held(home) == held
    path = os.path.join(home, agent.POLICY_HELD)
    if os.name != "nt":
        assert oct(os.stat(path).st_mode & 0o777) == "0o600"
    for wrong in (dict(held, word="p9-000000000000"), dict(held, beat=5), dict(held, placing="../x"),
                  dict(held, extra=1), dict(held, refused={"policy": "x"})):
        with pytest.raises(ValueError):
            policy.write_held(home, wrong)
        agent.write_private(path, json.dumps(wrong).encode("ascii"))
        with pytest.raises(agent.Fault, match="not of its form"):
            policy.read_held(home)
    if os.name != "nt":
        policy.write_held(home, held)
        os.chmod(path, 0o644)
        with pytest.raises(agent.Fault, match="open wider than 600"):
            policy.read_held(home)
        with pytest.raises(agent.Fault, match="open wider than 600"):
            agent.Agent(home)   # judged at every load, as the agent's other private files


def test_each_policy_taken_or_refused_is_a_line_of_the_endpoint_s_own_record_each_kind_in_a_file_of_its_own(
        tmp_path, monkeypatch):
    """Decision 8, C-6: taken and refused in two files, each turned over by itself - refusals never push out what was
    taken."""
    home = home_of(tmp_path)
    policy.record(home, "2026-12-02T10:00:00.000Z", "none", "p1-aaaaaaaaaaaa", True, "taken: judged")
    policy.record(home, "2026-12-02T10:01:00.000Z", "p1-aaaaaaaaaaaa", "p2-bbbbbbbbbbbb", False,
                  "refused: its engine says: NO-SUCH-RULE: no such rule\nin its catalog")
    assert policy.record_lines(home) == [{"at": "2026-12-02T10:00:00.000Z", "held": "none", "word": "p1-aaaaaaaaaaaa",
                                          "taken": True, "why": "taken: judged"}]
    assert policy.record_lines(home, taken=False) == [
        {"at": "2026-12-02T10:01:00.000Z", "held": "p1-aaaaaaaaaaaa", "word": "p2-bbbbbbbbbbbb", "taken": False,
         "why": "refused: its engine says: NO-SUCH-RULE: no such rule in its catalog"}]
    for name in (agent.POLICY_RECORD, agent.POLICY_REFUSED):
        if os.name != "nt":
            assert oct(os.stat(os.path.join(home, name)).st_mode & 0o777) == "0o600"
    monkeypatch.setattr(policy, "RECORD_MOST", 400)
    for n in range(20):   # refusals past the bound: their own file turned over, the taken one untouched
        policy.record(home, "2026-12-02T10:02:00.000Z", "p1-aaaaaaaaaaaa", "p%d-cccccccccccc" % (n + 3), False,
                      "refused")
    assert [line["word"] for line in policy.record_lines(home)] == ["p1-aaaaaaaaaaaa"]
    assert os.path.isfile(os.path.join(home, agent.POLICY_REFUSED_OLDER))
    assert not os.path.lexists(os.path.join(home, agent.POLICY_RECORD_OLDER))
    agent.Agent(home)   # every one judged at the load, and accepted


# --- E1: what the engine reports off, from its own state ------------------------------------------------------------

def test_the_rules_the_engine_reports_off_are_read_from_its_own_state_with_why():
    state = {"rules_overlay": {
        "off": [{"rule_id": "NET-TOOL", "by": "the overlay /var/lib/raqib2-agent/engine/.raqib/rules.yaml",
                 "since": None},
                {"rule_id": "OLD-RULE", "by": "its YAML (status: disabled, A6)"},
                {"rule_id": "MY-RULE", "by": "refused at load", "refused": "a reason"}],
        "refused": ["HOST-RHYTHM: k: no longer fires"], "hole": None}}
    off, lines = policy.rules_said(state, "p2-bbbbbbbbbbbb")
    assert off == [{"rule": "NET-TOOL", "why": "off by the policy p2-bbbbbbbbbbbb"},
                   {"rule": "OLD-RULE", "why": "its YAML (status: disabled, A6)"},
                   {"rule": "MY-RULE", "why": "refused at its load by its engine: a reason"},
                   {"rule": "HOST-RHYTHM",
                    "why": "its entry in the policy p2-bbbbbbbbbbbb refused by its engine: k: no longer fires"}]
    assert lines == [] and not any("/var/lib" in o["why"] for o in off)   # no path of the endpoint's
    off, _ = policy.rules_said(state, "none")
    assert off[0]["why"] == "off by an overlay in its engine's home that is no policy's"
    assert policy.rules_said({"rules_overlay": {"off": [], "hole": "malformed"}}, "none") == (
        [], ["the engine's watch applies no overlay: malformed"])
    assert policy.rules_said({}, "none") == (None, []) and policy.rules_said(None, "none") == (None, [])
    many = {"rules_overlay": {"off": [{"rule_id": "R-%d" % n, "by": "x" * 500} for n in range(200)]}}
    off, _ = policy.rules_said(many, "none")
    assert len(off) == policy.SAID_OFF_MOST and all(len(o["why"]) <= policy.SAID_WHY_MOST for o in off)


# --- E1: the document's request, bounded in time and size -------------------------------------------------------------

class Slow(http.server.BaseHTTPRequestHandler):
    """A console of the test's own on loopback: an answer past its bound, or one that trickles."""

    def do_POST(self):
        self.rfile.read(int(self.headers.get("Content-Length", "0")))
        if self.path.endswith("/large"):
            body = b'{"word": "policy", "document": "' + b"x" * 5000 + b'"}'
            self.send_response(200)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        self.send_response(200)
        self.send_header("Content-Length", str(1 << 30))
        self.end_headers()
        while True:   # S-1: never whole - the caller's own bound alone ends it
            try:
                self.wfile.write(b" ")
                self.wfile.flush()
            except OSError:
                return
            self.server.trickled += 1
            time.sleep(0.05)

    def log_message(self, *args):
        pass


def on_own_clock(monkeypatch):
    """ADR-0023 T-1: the agent's requests on the test's own clock: what they read (mono), their watchdog's timer, and no
    other bound of the wire's below a wait's own end."""
    clock = fx.own_waits(monkeypatch, fx.OwnClock(), agent)
    monkeypatch.setattr(agent, "mono", clock), monkeypatch.setattr(agent, "TIMEOUT", 600)
    return clock


def test_the_document_s_request_is_bounded_in_size_and_in_time(tmp_path, monkeypatch):
    clock = on_own_clock(monkeypatch)
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Slow)
    server.trickled = 0
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        base = "http://127.0.0.1:%d" % server.server_address[1]
        send = agent.transport_for(base)
        status, data = send("POST", base + "/api/v1/large", {"content-type": "application/json"}, b"{}", most=1000)
        assert status == 200 and len(data) == 1001   # read to its bound and one more: read as no answer
        kind, got = fx.at_its_bound(clock, 600, lambda: send(
            "POST", base + "/api/v1/slow", {"content-type": "application/json"}, b"{}", seconds=600),
            lambda: server.trickled, "the answer's first bytes")
        assert kind == "raised" and isinstance(got, TimeoutError), got
        home = home_of(tmp_path)
        one = agent.Agent(home, transport=send)
        one.state = {"server": base}
        status, got = one.send("large", {"policy": "p1-000000000000"}, "a-credential", most=1000)
        assert (status, got) == (200, {})
        server.trickled = 0
        kind, got = fx.at_its_bound(clock, 600, lambda: one.send(
            "slow", {"policy": "p1-000000000000"}, "a-credential", seconds=600),
            lambda: server.trickled, "the answer's first bytes")
        assert kind == "raised" and isinstance(got, agent.Unreachable), got
    finally:
        server.shutdown()
        server.server_close()


def test_the_beat_s_answer_names_a_word_or_none_and_a_request_carries_the_credential(tmp_path):
    asked = []

    def wire(method, url, headers, body, **bound):
        asked.append((url.rsplit("/", 1)[1], json.loads(body), headers.get("authorization"), bound))
        if url.endswith("/beat"):
            return 200, json.dumps({"word": "heard", "policy": asked[-1][1].get("answer")}).encode("ascii")
        return 200, b'{"word": "policy"}'
    home = home_of(tmp_path)
    one = agent.Agent(home, transport=wire)
    one.state = {"server": "https://console.example", "gaps": [], "cursor": None, "events": "elsewhere"}
    for answer, held in (("p2-0123456789ab", "p2-0123456789ab"), ("none", "none"), (None, None),
                         ("not a word", None)):
        one.send_beat(None, "a-credential", 60, "none", [], {"takes": True, "answer": answer})
        assert one.answered == held
    assert asked[0][1]["takes"] is True and asked[0][2] == "Bearer a-credential"
    one.send("policy", {"policy": "p2-0123456789ab"}, "a-credential", most=policy.ANSWER_MOST,
             seconds=policy.FETCH_SECONDS)
    assert asked[-1][2] == "Bearer a-credential" and asked[-1][3] == {"most": policy.ANSWER_MOST,
                                                                      "seconds": policy.FETCH_SECONDS}


def test_status_says_the_policy_held_and_a_refusal_that_stands(tmp_path):
    home = home_of(tmp_path)
    one = agent.Agent(home)
    one.state = {"enrolled": True, "server": "https://console.example", "name": "alpha-laptop.example"}
    assert one.policy_lines() == ["the policy held: none (none taken: the engine's catalog as it comes)"]
    text = policy.canonical(TAKEN)
    word = store.policy_word(2, text)
    refused = {"policy": "p3-cccccccccccc", "why": "its engine says: no", "at": "t", "engine": "e", "stands": True}
    policy.write_held(home, dict(policy.held_default(), word=word, document=text, beat=10, taken="t1",
                                 digest="0" * 64, overlay=True, refused=refused))
    lines = one.policy_lines()
    assert lines == ["the policy held: %s, taken at t1, its beat 10 s" % word,
                     "a policy refused: p3-cccccccccccc at t: its engine says: no"]
    assert hashlib.sha256(text.encode("ascii")).hexdigest()[:12] in lines[0]


# --- ADR-0012 Amendment C (P3.3b) -------------------------------------------------------------------------------

def silent_peer(trickle=False):
    """A peer of the test's own on loopback that takes a connection and is slow with its first line: it says
    nothing, or (trickle) gives its status line one byte at a time, a line with no end (S-1). Ended by the test; what
    it took is counted (stop.taken)."""
    import socket
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.bind(("127.0.0.1", 0))
    server.listen(4)
    stop = threading.Event()
    stop.taken = 0

    def serve():
        server.settimeout(0.2)
        held = []
        while not stop.is_set():
            try:
                conn, _ = server.accept()
                held.append(conn)
                stop.taken += 1
            except OSError:
                continue
            if not trickle:
                fx.let_go_at_its_end(conn)   # ADR-0028 C-3
            if trickle:
                for ch in itertools.chain(b"HTTP/1.1 200 ", itertools.repeat(ord("O"))):
                    if stop.is_set():
                        break
                    try:
                        conn.sendall(bytes([ch]))
                    except OSError:
                        break
                    time.sleep(0.05)
        for conn in held:
            conn.close()
    threading.Thread(target=serve, daemon=True).start()
    return server, stop


@pytest.mark.parametrize("trickle", [False, True])
def test_one_bound_holds_the_whole_request_against_a_peer_slow_with_its_first_line(monkeypatch, trickle):
    """C-3: the connecting, the answer's first line and headers, the body - one bound over all, on the document's
    road (seconds given) and on the beat's (the wire's own, REQUEST_SECONDS). ADR-0023 T-1: on the test's own clock."""
    clock = on_own_clock(monkeypatch)
    server, stop = silent_peer(trickle)
    try:
        base = "http://127.0.0.1:%d" % server.getsockname()[1]
        send = agent.transport_for(base)
        for given, bound in (({"seconds": 600}, 600), ({}, 700)):
            if not given:
                monkeypatch.setattr(agent, "REQUEST_SECONDS", 700)   # the beat's road: the wire's own bound
            stop.taken = 0
            kind, got = fx.at_its_bound(clock, bound, lambda: send(
                "POST", base + "/api/v1/beat", {"content-type": "application/json"}, b"{}", **given),
                lambda: stop.taken, "its connection")
            assert kind == "raised" and isinstance(got, TimeoutError), (given, got)
            assert "within its bound of %d s" % bound in str(got), (given, got)
        one = agent.Agent(home_of_none(), transport=send)
        one.state, stop.taken = {"server": base}, 0
        kind, got = fx.at_its_bound(clock, 700, lambda: one.send("beat", {"beat": 60}, "a-credential"),
                                    lambda: stop.taken, "its connection")
        assert kind == "raised" and isinstance(got, agent.Unreachable) and "within its bound" in str(got), got
    finally:
        stop.set()
        server.close()


def home_of_none():
    return os.path.join(os.sep, "nowhere-a-test")


def test_an_answer_nested_past_the_reader_or_a_state_not_of_its_shape_is_no_answer_and_ends_nothing():
    """C-2."""
    def nested(method, url, headers, body, **bound):
        return 200, b"[" * 100000 + b"]" * 100000
    one = agent.Agent(home_of_none(), transport=nested)
    one.state = {"server": "https://console.example"}
    assert one.send("policy", {"policy": "p1-0123456789ab"}, "a-credential", most=policy.ANSWER_MOST) == (200, {})
    assert one.send("beat", {}, "a-credential") == (200, {})
    for odd in ({"off": [], "refused": "not a list"}, {"off": [], "refused": [], "hole": 7}, {"off": {}}):
        assert policy.rules_said({"rules_overlay": odd}, "none") == (None, [])


def test_the_beat_is_held_to_the_server_s_bound_its_policy_s_part_cut_first_and_the_cut_said():
    """C-9: the server takes a beat of at most BEAT_BODY_MOST bytes."""
    off = [{"rule": "R-%d" % n, "why": "w" * 200} for n in range(128)]
    blind = ["b" * 200] * 64
    gaps = [{"kind": "dropped", "detail": "d" * 900} for _ in range(64)]
    body = {"beat": 60, "engine": "e", "policy": "none", "blind": blind, "waiting": 0, "more": False, "gaps": gaps,
            "takes": True, "off": off, "refused": {"policy": "p1-0123456789ab", "why": "r" * 1000}}
    fitted = agent.fitted(body, "0" * 64)
    assert agent.size_of(fitted) <= agent.BEAT_BODY_MOST
    assert 0 < len(fitted["off"]) < len(off) and fitted["gaps"] == gaps   # its policy's part cut first
    assert fitted["blind"][-1] == agent.POLICY_CUT % (len(off) - len(fitted["off"]))
    assert len(fitted["blind"]) == agent.LIST_MOST and fitted["refused"] == body["refused"]
    identity = {"host": "h" * 200, "not read": ["n" * 200] * 33, "interfaces": [
        {"name": "eth%d" % n, "ipv6": ["2001:db8::%x" % m for m in range(8)]} for n in range(16)]}
    worst = dict(body, identity=dict(identity, filler="f" * 40000))   # still past it: all of it, then the rest
    fitted = agent.fitted(worst, "0" * 64)
    assert agent.size_of(fitted) <= agent.BEAT_BODY_MOST and "off" not in fitted   # none left: not said
    assert len(fitted["refused"]["why"]) == 200 and fitted["identity_digest"] == "0" * 64 and (
        "identity" not in fitted)
    assert fitted["blind"][-1] == agent.POLICY_CUT % len(off)
    small = dict(body, blind=[], gaps=[], off=off[:3])
    assert agent.fitted(small, "0" * 64) == small   # within its bound: as it was
    half = dict(body, gaps=[], blind=[], off=off * 5)   # only the rules off past it: cut, the rest kept and said
    got = agent.fitted(half, "0" * 64)
    assert 0 < len(got["off"]) < len(half["off"]) and agent.size_of(got) <= agent.BEAT_BODY_MOST
    assert got["blind"] == [agent.POLICY_CUT % (len(half["off"]) - len(got["off"]))]


def test_agent_run_says_nothing_of_policies(tmp_path):
    """C-11: the sender alone (`raqib2 agent run`) takes none, and says none of takes, off or refused."""
    said = []

    def wire(method, url, headers, body, **bound):
        given = json.loads(body)
        said.append((url.rsplit("/", 1)[1], given))
        if url.endswith("/beat"):
            return 200, b'{"word": "heard", "policy": "p1-0123456789ab"}'
        return 200, json.dumps({"word": "lines", "count": given["from"] + len(given["lines"])}).encode("ascii")
    home = home_of(tmp_path)
    agent.write_private(os.path.join(home, agent.CREDENTIAL), b"a-credential\n")
    agent.write_private(os.path.join(home, agent.STATE), json.dumps({
        "server": "https://console.example", "name": "alpha-laptop.example", "ca": None, "events": "elsewhere",
        "enrolled": True, "gaps": [], "cursor": None}).encode("ascii"))
    assert agent.Agent(home, transport=wire).run(once=True) == 0
    beats = [given for path, given in said if path == "beat"]
    assert beats and not set(beats[0]) & {"takes", "off", "refused"} and beats[0]["policy"] == "none"
    assert [path for path, _ in said if path == "policy"] == [] and not os.path.lexists(
        os.path.join(home, agent.POLICY_HELD))


def test_the_held_file_s_bound_is_on_what_is_written(tmp_path, monkeypatch):
    """C-5: a document near its bound, escaped as the held file writes it, is held and read back; past the bound
    the file is not written - it is never written to be refused at its reading."""
    home = home_of(tmp_path)
    values = ['"\\\\"' * 50] * 20
    doc = dict(TAKEN, added=[dict(MADE_UP, id="R-%d" % n, values=values) for n in range(policy.ADDED_MOST)])
    text = policy.canonical(doc)
    held = dict(policy.held_default(), word=store.policy_word(1, text), document=text, digest="0" * 64, overlay=True)
    assert len(json.dumps(text)) > len(text) * 1.3   # escaped, it grows
    policy.write_held(home, held)
    assert policy.read_held(home) == held
    monkeypatch.setattr(policy, "HELD_MOST", len(text))
    with pytest.raises(ValueError, match="past the bound"):
        policy.write_held(home, dict(held, beat=10))
    monkeypatch.undo()
    assert policy.read_held(home) == held   # the one written before stays


def test_the_engine_s_policy_files_are_judged_as_the_agent_s_own_before_they_are_read_or_placed(tmp_path):
    """C-10: whose they are and who may write them."""
    home = home_of(tmp_path)
    target = os.path.join(service.engine_home(home), policy.RAQIB_DIR)
    os.makedirs(os.path.join(target, policy.RULES_NAME, "A-RULE"))
    with open(os.path.join(target, policy.RULES_NAME, "A-RULE", "A-RULE.yaml"), "w") as handle:
        handle.write("id: A-RULE\n")
    policy.judged_tree(target)   # its own, written by nobody else: accepted
    if os.name != "nt":   # a fact of POSIX: a file others may write is refused
        os.chmod(os.path.join(target, policy.RULES_NAME, "A-RULE", "A-RULE.yaml"), 0o666)
        with pytest.raises(agent.Fault, match="open wider than 755"):
            policy.judged_tree(target)


def test_a_judging_s_child_not_held_in_the_job_and_not_seen_ended_is_said_so(tmp_path, monkeypatch):
    """C-10: as the watch's (ADR-0010 G-8): Unended, which ends the service with a failure."""
    home = home_of(tmp_path)
    slow = [sys.executable, "-I", "-c", "import time; time.sleep(600)"]
    folder = policy.folder_new(service.engine_home(home))
    agent.home_made(folder)
    judge = policy.Judging("none", policy.EMPTY, folder, slow, service.judging_environment(folder),
                           hold=lambda child: "AssignProcessToJobObject answered 5 (a test)")
    monkeypatch.setattr(judge, "end", lambda: None)   # as a kill not seen within its wait
    try:
        with pytest.raises(policy.Unended, match="NOT seen ended"):
            judge.start()
    finally:
        monkeypatch.undo()
        judge.end()
    assert judge.child.poll() is not None
    folder = policy.folder_new(service.engine_home(home))
    agent.home_made(folder)
    with pytest.raises(agent.Fault, match="it was ended") as told:   # seen ended: a fault, tried again
        policy.Judging("none", policy.EMPTY, folder, slow, service.judging_environment(folder),
                       hold=lambda child: "a test").start()
    assert not isinstance(told.value, policy.Unended)
