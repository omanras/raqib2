"""ADR-0015 (P4.5): the person is told - the parts of raqib2/notice.py that hold on every system: what the policy
shows (decision 2), a notice and what it never holds (3), the making of notices from the engine's own files and their
counts (3, 7), the fixed list of two requests and the answers - each caller's own alone, and nothing under a policy
that shows none (4, 5) - the Windows road and the app's check of the pipe with stand-ins of the system's calls
(4, 9), the app (6), and the judging children with no bytecode (8). The socket on Linux is held in
tests/test_service.py (Linux alone) and, as root with callers of other numbers, in tests/test_notice_root.py."""

import io
import json
import os
import queue
import sys
import threading
import time

import pytest

from raqib2 import notice, service
from raqib2 import policy as endpoint_policy

RUN = "2026-12-03T10:00:00.000Z-4242"
ALICE, BOB = "uid:4321", "sid:S-1-5-21-1000000001-1000000002-1000000003-1001"   # made-up owners
TREE_A, TREE_B, TREE_SYS = "101:claude:2026-12-03T10:00:01.000000Z", "202:codex:2026-12-03T10:00:02.000000Z", \
    "303:agent:2026-12-03T10:00:03.000000Z"
SECRET_PATH = "/home/alice/secret-plans/keys.txt"   # a made-up path no notice may hold


def event(about, rule="NEW-AGENT", severity="high", tree=TREE_A, kind="finding", alarm=True, summary=None, run=RUN,
          image="claude", path=None):
    subject = {"tree": tree, "pid": 101, "image": image}
    if path:
        subject["path"] = path
    if tree is None:
        subject.pop("tree")
    return {"schema": "raqib-event/1", "id": "%s:%d" % (run, about), "n": about, "time": "2026-12-03T10:00:05.000Z",
            "kind": kind, "about": "%s:%d" % (kind, about), "rev": 1, "severity": severity, "alarm": alarm,
            "summary": summary or "claude ran curl %s" % SECRET_PATH, "rule": {"id": rule, "attack": []},
            "subject": subject, "watch": {"run": run, "host": "host.example", "beat": 60}}


class Files:
    """The engine's event file and its file of owners, written as the engine writes them."""

    def __init__(self, tmp_path):
        self.events = str(tmp_path / "events.jsonl")
        self.owners = str(tmp_path / notice.OWNERS_NAME)

    def add(self, *events):
        with open(self.events, "ab") as handle:
            for e in events:
                handle.write((json.dumps(e, sort_keys=True) + "\n").encode("ascii"))

    def owned(self, trees, run=RUN):
        with open(self.owners, "w", encoding="ascii") as handle:
            json.dump({"v": 1, "run": run, "trees": {k: ({"owner": v} if v else {"none": "system"})
                                                    for k, v in trees.items()}}, handle)


class Clock:
    def __init__(self):
        self.t = 1000.0

    def __call__(self):
        return self.t


def maker(tmp_path, titles=None):
    files = Files(tmp_path)
    files.add(event(1))   # before the service's start: history, never told
    clock = Clock()
    m = notice.Maker(files.events, files.owners, now=lambda: 1793700000.0, mono=clock,
                     titles={"NEW-AGENT": "An agent tree appears on the host"} if titles is None else titles)
    m.look(dict(notice.DEFAULT))
    return m, files, clock


# --- decision 2 --------------------------------------------------------------------------------------------------

def test_what_a_person_is_shown_its_form_its_default_and_what_shows_less():
    assert notice.setting_of(None) == notice.setting_of('{"added":[]}') == notice.DEFAULT == {
        "level": "all", "places_always": True}
    assert notice.setting_of({"notices": {"level": "high", "places_always": False}}) == {
        "level": "high", "places_always": False}
    assert notice.setting_of("not json") == notice.DEFAULT   # the more careful reading: showing more
    for bad in ({"level": "high"}, {"level": "some", "places_always": True}, {"level": "all", "places_always": 1},
                {"level": "all", "places_always": True, "hidden": True}, None, []):
        with pytest.raises(ValueError):
            notice.form_of(bad)
    assert notice.shown(notice.DEFAULT, "NET-TOOL", "low")
    high = {"level": "high", "places_always": True}
    assert notice.shown(high, "NEW-AGENT", "high") and not notice.shown(high, "NET-TOOL", "medium")
    assert notice.shown(high, "PROTECTED-PATH-UNPLACED", "medium")   # a reach of a place, always
    places = {"level": "none", "places_always": True}
    assert notice.shown(places, "PROTECTED-PATH", "high") and not notice.shown(places, "NEW-AGENT", "high")
    assert not notice.shows_none(places) and notice.shows_none({"level": "none", "places_always": False})
    assert notice.less(notice.DEFAULT, {"level": "none", "places_always": False}) == ["level", "places_always"]
    assert notice.less({"level": "none", "places_always": False}, notice.DEFAULT) == []
    assert notice.less(high, {"level": "high", "places_always": True}) == []


def test_the_endpoint_holds_the_key_only_where_it_is_not_the_default():
    base = endpoint_policy.empty()
    assert endpoint_policy.form(dict(base, notices={"level": "all", "places_always": True})) == base
    assert endpoint_policy.form(dict(base, notices={"level": "high", "places_always": True}))["notices"] == {
        "level": "high", "places_always": True}
    with pytest.raises(endpoint_policy.Refused, match="the whole document is refused"):
        endpoint_policy.form(dict(base, notices={"level": "high", "places_always": True, "hide": True}))


# --- decision 3 --------------------------------------------------------------------------------------------------

def test_a_place_is_its_label_alone_read_at_the_end_of_the_engine_s_own_sentence():
    said = 'node (pid 7) of the tree: read in the protected place "Tax papers" (file) at seq 12'
    assert notice.place_of(said) == "Tax papers"
    image_lies = ('x in the protected place "Not it" (file) at seq 1 (pid 7) of the tree: written in the protected '
                  'place "\u0645\u0644\u0641\u0627\u062a" (folder) at seq 9')   # a program's name that holds the words
    assert notice.place_of(image_lies) == "\u0645\u0644\u0641\u0627\u062a"
    for said in ('read in the protected place "a"b" (file) at seq 1', "read in the protected place keys at seq 1",
                 'read in the protected place "keys" (file) at seq 1 and more', None, 7):
        assert notice.place_of(said) is None


def test_a_notice_holds_its_parts_bounded_and_never_a_path_a_command_or_a_destination():
    e = event(5, path=SECRET_PATH, image="claude" + "x" * 300)
    got = notice.notice_of(e, 9, {"NEW-AGENT": "An agent tree appears on the host"})
    assert set(got) == {"n", "at", "level", "rule", "words", "agent"} and got["n"] == 9 and got["level"] == "high"
    assert got["words"] == "An agent tree appears on the host" and len(got["agent"]) == notice.AGENT_MOST
    assert SECRET_PATH not in json.dumps(got) and "curl" not in json.dumps(got)
    reach = event(6, rule="PROTECTED-PATH", summary='node (pid 7) of the tree: read in the protected place "keys" '
                                                     '(file) at seq 3')
    assert notice.notice_of(reach, 1, {})["place"] == "keys" and notice.notice_of(reach, 1, {})["words"] is None
    unread = event(7, rule="PROTECTED-PATH", summary="the line holds %s" % SECRET_PATH)
    assert notice.notice_of(unread, 1, {})["place"] == notice.PLACE_UNREAD


def test_the_rule_s_own_words_are_the_engine_s_catalog_s_titles_and_the_form_s_for_a_rule_added():
    titles = notice.catalog_titles()
    assert titles["PROTECTED-PATH"] == "A protected place reached by a process of an agent's tree"
    assert titles["NEW-AGENT"] == "An agent tree appears on the host" and len(titles) >= 19
    assert notice.added_titles({"added": [{"id": "MINE-1", "title": "A tool of ours"}, {"id": "MINE-2", "title": ""}]}
                               ) == {"MINE-1": "A tool of ours"}
    assert notice.catalog_titles(origin=os.path.join("no", "such", "raqib", "__init__.py")) == {}


# --- decisions 3 and 7: the maker --------------------------------------------------------------------------------

def test_findings_after_the_start_are_made_for_their_tree_s_person_or_counted(tmp_path):
    m, files, clock = maker(tmp_path)
    files.owned({TREE_A: ALICE, TREE_B: BOB, TREE_SYS: None})
    files.add(event(2), event(3, tree=TREE_B, image="codex"), event(4, tree=TREE_SYS),   # made, made, nobody (system)
              event(5, tree=None),                                                       # nobody: no tree
              event(2),                                                                  # said again: once
              event(6, alarm=False), dict(event(7), kind="note"),                         # no alarm, no finding: none
              event(8, kind="source-finding", rule="PROTECTED-PATH", tree=TREE_A,
                    summary='a (pid 1) of the tree: read in the protected place "keys" (file) at seq 3'))
    m.look(dict(notice.DEFAULT))
    assert m.counted() == {"made": 3, "policy": 0, "nobody": 2, "since": notice.written(1793700000.0)}
    kept = {owner: [n["rule"] for n in held["kept"]] for owner, held in m.persons.items()}
    assert kept == {ALICE: ["NEW-AGENT", "PROTECTED-PATH"], BOB: ["NEW-AGENT"]}
    assert [n["n"] for n in m.persons[ALICE]["kept"]] == [1, 3] and m.looked
    files.add(event(9, severity="medium", rule="NET-TOOL"), event(10, severity="high"))
    m.look({"level": "high", "places_always": True})
    assert m.counted()["policy"] == 1 and m.counted()["made"] == 4


def test_a_finding_whose_owner_is_not_said_yet_waits_and_past_its_wait_is_told_to_nobody(tmp_path):
    m, files, clock = maker(tmp_path)
    files.add(event(2), event(3, tree=TREE_B))
    m.look(dict(notice.DEFAULT))
    assert m.counted()["made"] == 0 and len(m.pending) == 2
    files.owned({TREE_A: ALICE})
    m.look(dict(notice.DEFAULT))
    assert m.counted()["made"] == 1 and len(m.pending) == 1
    clock.t += notice.PENDING_SECONDS
    m.look(dict(notice.DEFAULT))
    assert m.counted() == dict(m.counted(), made=1, nobody=1) and not m.pending
    files.owned({TREE_A: ALICE}, run="another run")   # owners of another run are not believed for this one
    files.add(event(11))
    m.look(dict(notice.DEFAULT))
    assert len(m.pending) == 1


def test_a_file_replaced_or_cut_short_is_read_from_its_start_and_a_line_too_long_is_passed_over(tmp_path, monkeypatch):
    m, files, clock = maker(tmp_path)
    files.owned({TREE_A: ALICE})
    os.remove(files.events)
    files.add(event(2, run="r2"))
    files.owned({TREE_A: ALICE}, run="r2")
    m.look(dict(notice.DEFAULT))
    assert m.counted()["made"] == 1
    monkeypatch.setattr(notice, "LINE_MOST", 50)
    files.add(event(3, run="r2"))
    m.look(dict(notice.DEFAULT))
    assert m.counted()["made"] == 1 and m.lines_passed == 1


def test_a_person_s_notices_and_the_persons_are_bounded(tmp_path, monkeypatch):
    monkeypatch.setattr(notice, "KEPT_MOST", 3)
    monkeypatch.setattr(notice, "PERSONS_MOST", 2)
    m, files, clock = maker(tmp_path)
    owners = ["uid:5000"] * 6 + ["uid:5001"] + ["uid:5000"] * 3 + ["uid:5002"]
    files.owned({"%d:a:x" % n: owner for n, owner in enumerate(owners)})
    files.add(*[event(10 + n, tree="%d:a:x" % n) for n in range(len(owners))])
    m.look(dict(notice.DEFAULT))
    assert list(m.persons) == ["uid:5000", "uid:5002"] and m.counted()["made"] == 11   # the one told least lately out
    assert [n["n"] for n in m.persons["uid:5000"]["kept"]] == [8, 9, 10] and m.persons["uid:5000"]["dropped"] == 6


def test_a_fault_of_a_look_is_kept_in_words_and_never_raised(tmp_path, monkeypatch):
    m, files, clock = maker(tmp_path)
    monkeypatch.setattr(m, "_lines", lambda: 1 / 0)
    m.look(dict(notice.DEFAULT))
    assert m.fault == "the notices could not be made at this look (ZeroDivisionError)"


# --- decisions 4 and 5: the requests and the answers -------------------------------------------------------------

def test_the_fixed_list_of_two_requests_and_nothing_else():
    assert notice.request_of(b"state\n") == ("state",)
    assert notice.request_of(b"notices 0\n") == ("notices", 0) and notice.request_of(b"notices 17\n") == (
        "notices", 17)
    for other in (b"state", b"state \n", b"STATE\n", b"notices\n", b"notices -1\n", b"notices 01\n",
                  b"notices 1 2\n", b"notices 9999999999999999999\n", b"notices \xd9\xa1\n", b"run /bin/sh\n",
                  b"state\nstate\n", b"x" * 70 + b"\n", b"", None, "state\n"):
        assert notice.request_of(other) is None, other


def answered(tmp_path):
    m, files, clock = maker(tmp_path)
    files.owned({TREE_A: ALICE, TREE_B: BOB})
    files.add(event(2), event(3, tree=TREE_B, image="codex"), event(4))
    m.look(dict(notice.DEFAULT))
    return m


def test_each_caller_is_answered_with_its_own_notices_alone_and_the_state_to_anyone(tmp_path):
    m = answered(tmp_path)
    facts = {"watch": "running"}
    alice = m.answer(ALICE, ("notices", 0), notice.DEFAULT, facts)
    assert [n["n"] for n in alice["notices"]] == [1, 3] and alice["more"] == 0 and alice["dropped"] == 0
    assert m.answer(ALICE, ("notices", 1), notice.DEFAULT, facts)["notices"][0]["n"] == 3
    bob = m.answer(BOB, ("notices", 0), notice.DEFAULT, facts)
    assert [n["agent"] for n in bob["notices"]] == ["codex"] and "claude" not in json.dumps(bob)
    for caller in (None, "uid:9999"):
        assert m.answer(caller, ("notices", 0), notice.DEFAULT, facts)["notices"] == []
    state = m.answer(None, ("state",), notice.DEFAULT, facts)
    assert state == {"v": 1, "answer": "state", "service": "runs", "since": m.since, "looked": m.looked,
                     "watch": "running", "shown": "all", "places_always": True, "newest": 0}
    assert m.answer(ALICE, ("state",), notice.DEFAULT, facts)["newest"] == 3
    assert SECRET_PATH not in json.dumps([alice, bob, state])


def test_under_a_policy_that_shows_none_an_answer_holds_one_fixed_line_and_nothing_of_findings_or_the_policy(tmp_path):
    m = answered(tmp_path)
    none = {"level": "none", "places_always": False}
    for request in (("state",), ("notices", 0)):
        got = m.answer(ALICE, request, none, {"watch": "running"})
        assert got == {"v": 1, "answer": request[0], "service": "runs", "since": m.since, "looked": m.looked,
                       "watch": "running", "not_shown": notice.NOT_SHOWN}


def test_an_answer_is_bounded_and_says_how_many_more_wait(tmp_path, monkeypatch):
    m = answered(tmp_path)
    whole = m.answer(ALICE, ("notices", 0), notice.DEFAULT, {"watch": "running"})
    most = len(notice.answer_bytes(whole)) + 64 - len(json.dumps(whole["notices"][-1])) // 2
    monkeypatch.setattr(notice, "ANSWER_MOST", most)
    got = m.answer(ALICE, ("notices", 0), notice.DEFAULT, {"watch": "running"})
    assert len(got["notices"]) == 1 and got["more"] == 1 and len(notice.answer_bytes(got)) <= most


# --- decision 4 on Windows, by stand-ins of the system's calls (the rig's seventh part runs the calls) -------------

class Pipes:
    """Stands in for WindowsPipes: instances made, callers connected from a queue, what each wrote and read."""

    def __init__(self, callers, owner=notice.SYSTEM_SID, first_fails=False):
        self.callers, self.owned_by, self.first_fails = callers, owner, first_fails
        self.made, self.closed, self.written, self.lock = [], [], {}, threading.Lock()

    def make(self, name, first):
        if first and self.first_fails:
            failure = OSError("CreateNamedPipeW answered 5")
            failure.winerror = 5
            raise failure
        with self.lock:
            handle = {"n": len(self.made), "first": first, "name": name}
            self.made.append(handle)
        return handle["n"]

    def connected(self, handle, stop):
        while not stop():
            try:
                caller = self.callers.get(timeout=0.05)
            except queue.Empty:
                continue
            self.made[handle]["caller"] = caller
            return True
        return False

    def read(self, handle, most, until):
        caller = self.made[handle]["caller"]
        data, caller["request"] = caller["request"][:most], caller["request"][most:]
        return data

    def write(self, handle, data, until):
        self.written[handle] = data

    def drained(self, handle, until):
        pass

    def caller(self, handle):
        return self.made[handle]["caller"]["sid"]

    def close(self, handle):
        with self.lock:
            self.closed.append(handle)

    def opened(self, name, until):
        return 0

    def owner_of(self, handle):
        return self.owned_by


def test_windows_the_pipe_its_first_instance_each_caller_by_its_token_and_anything_else_closed_unanswered(tmp_path):
    m = answered(tmp_path)
    callers = queue.Queue()
    stand = Pipes(callers)
    road = notice.Road(lambda caller, request: m.answer(caller, request, notice.DEFAULT, {"watch": "running"}),
                       system="nt", pipe="\\\\.\\pipe\\raqib2-test", pipes=lambda: stand)
    assert road.open() is None and stand.made[0]["first"] is True and stand.made[0]["name"].endswith("raqib2-test")
    callers.put({"request": b"notices 0\n", "sid": BOB[4:]})
    callers.put({"request": b"run something\n", "sid": BOB[4:]})
    callers.put({"request": b"state\n", "sid": None})
    end = time.monotonic() + 10
    while (road.counts["answered"] < 2 or road.counts["refused"] < 1) and time.monotonic() < end:
        time.sleep(0.02)
    road.close()
    road.thread.join(5)
    assert road.counts["answered"] == 2 and road.counts["refused"] == 1
    assert all(not h["first"] for h in stand.made[1:]) and len(stand.made) == 4   # one of ours always stands
    bob = json.loads(stand.written[0])
    assert [n["agent"] for n in bob["notices"]] == ["codex"]
    assert 1 not in stand.written and json.loads(stand.written[2])["answer"] == "state"
    assert sorted(stand.closed) == [0, 1, 2, 3]   # each instance closed, the one waiting at the stop too


def test_windows_a_pipe_another_holds_first_is_said_and_the_road_is_not_open():
    stand = Pipes(queue.Queue(), first_fails=True)
    road = notice.Road(lambda caller, request: {}, system="nt", pipes=lambda: stand)
    assert road.open() == "the pipe could not be made as its first instance (5)"


def test_windows_the_pipe_s_list_gives_others_no_instance_and_no_remote_caller():
    rights = notice.USERS_RIGHTS
    assert not rights & 0x4 and not rights & 0x100 and not rights & 0x10 and not rights & 0x000C0000   # FILE_APPEND_
    assert rights & 0x3 == 0x3 and notice.CLIENT_RIGHTS == rights   # DATA (an instance), attributes, EA, DAC, owner
    assert notice.PIPE_LIST.startswith("O:SYG:SYD:P(A;;GA;;;SY)(A;;0x0012008b;;;AU)")
    assert notice.REJECT_REMOTE == 0x8 and notice.FIRST_INSTANCE == 0x80000 and notice.SYSTEM_SID == "S-1-5-18"
    assert notice.SQOS_IDENTIFICATION == 0x00110000   # the app lets the service identify it, never act as it


def test_windows_the_app_believes_the_pipe_only_where_the_system_owns_it():
    class Owned(Pipes):
        def owner(self, handle):
            return self.owner_of(handle)

        def read(self, handle, most, until):
            data, self.answer = self.answer[:most], self.answer[most:]
            return data
    good = Owned(None)
    good.answer = notice.answer_bytes({"v": 1, "answer": "state", "service": "runs", "since": "x"})
    assert notice.ask_pipe(b"state\n", pipes=good)["since"] == "x" and good.written[0] == b"state\n"
    for owner in ("S-1-5-32-544", "S-1-5-21-1000000001-1000000002-1000000003-1001", None):
        bad = Owned(None, owner=owner)
        bad.answer = b""
        with pytest.raises(notice.NotBelieved) as caught:
            notice.ask_pipe(b"state\n", pipes=bad)
        assert "1000000001" not in str(caught.value) and bad.written == {}
    wrong = Owned(None)
    wrong.answer = b'{"v": 1, "answer": "notices"}\n'
    with pytest.raises(notice.NotAnswered):
        notice.ask_pipe(b"state\n", pipes=wrong)

    class Absent(Pipes):
        def opened(self, name, until):
            failure = OSError("CreateFileW answered 2")
            failure.winerror = 2
            raise failure
    with pytest.raises(notice.NotAnswered, match=r"\(2\)"):
        notice.ask_pipe(b"state\n", pipes=Absent(None))


# --- decision 6: the app -----------------------------------------------------------------------------------------

class Service:
    """Stands in for the road: answers as the maker does, or fails as asked."""

    def __init__(self, m, caller=ALICE, setting=None):
        self.m, self.caller, self.setting, self.fail = m, caller, setting or dict(notice.DEFAULT), None

    def __call__(self, request):
        if self.fail is not None:
            raise self.fail
        return self.m.answer(self.caller, notice.request_of(request), self.setting, {"watch": "running"})


def test_once_the_state_and_what_is_new_and_a_code_for_answered_not_answered_not_believed(tmp_path):
    m = answered(tmp_path)
    stand, out, home = Service(m), io.StringIO(), str(tmp_path / "person")
    app = notice.App(out=out, home=home, asker=stand)
    assert app.once() == notice.ANSWERED
    said = out.getvalue()
    assert "the service runs since %s" % m.since in said and "shown here: every finding" in said
    assert said.count("notice ") == 2 and "notice 3 at" in said and "2 new; read up to 3" in said
    assert notice.read_upto(home) == (m.since, 3)
    if os.name == "posix":
        assert os.stat(os.path.join(home, notice.READ_DIR, notice.READ_NAME)).st_mode & 0o777 == 0o600
    out.truncate(0)
    out.seek(0)
    assert notice.App(out=out, home=home, asker=stand).once() == notice.ANSWERED and "0 new; read up to 3" in \
        out.getvalue()
    notice.keep_upto("another start", 3, home)   # the service started again: its numbers begin again
    out.truncate(0)
    out.seek(0)
    notice.App(out=out, home=home, asker=stand).once()
    assert "2 new; read up to 3" in out.getvalue()
    stand.fail = notice.NotAnswered("there is no socket")
    out.truncate(0)
    out.seek(0)
    assert notice.App(out=out, home=home, asker=stand).once() == notice.NOT_ANSWERED
    assert "NOT ANSWERED" in out.getvalue() and "never \"nothing found\"" in out.getvalue()
    stand.fail = notice.NotBelieved("the folder is another's")
    assert notice.App(out=out, home=home, asker=stand).once() == notice.NOT_BELIEVED


def test_under_a_policy_that_shows_none_the_app_says_the_fixed_line_and_keeps_no_number(tmp_path):
    m = answered(tmp_path)
    out, home = io.StringIO(), str(tmp_path / "person")
    app = notice.App(out=out, home=home, asker=Service(m, setting={"level": "none", "places_always": False}))
    assert app.once() == notice.ANSWERED
    assert notice.NOT_SHOWN in out.getvalue() and "notice " not in out.getvalue()
    assert notice.read_upto(home) == (None, 0)


class Notifier:
    backend, reason = "notify-send", None

    def __init__(self):
        self.calls = []

    def notify(self, event, where, now, limit_id=None, subject=None):
        self.calls.append((event, where, subject))
        return "sent"


def test_kept_running_each_new_notice_goes_to_the_notifier_and_a_change_of_the_road_is_said_once(tmp_path):
    m = answered(tmp_path)
    stand, out, notifier = Service(m), io.StringIO(), Notifier()
    app = notice.App(out=out, home=str(tmp_path / "person"), asker=stand, notifier=notifier, sleep=lambda s: None)
    app.kept(looks=1)
    assert [c[0] for c in notifier.calls] == ["NEW-AGENT", "NEW-AGENT"] and notifier.calls[0][2] == "claude"
    stand.fail = notice.NotAnswered("there is no socket")
    app.kept(looks=3)
    assert out.getvalue().count("NOT ANSWERED") == 1   # once at the change, never at each look
    stand.fail = None
    app.kept(looks=2)
    assert out.getvalue().count("the service runs since") == 2 and len(notifier.calls) == 2

    class Terminal:
        backend, reason = "terminal", "no /usr/bin/notify-send"
    out = io.StringIO()
    notice.App(out=out, home=str(tmp_path / "person"), asker=stand, notifier=Terminal(),
               sleep=lambda s: None).kept(looks=1)
    assert "this session has no notifier of the system's (no /usr/bin/notify-send)" in out.getvalue()


def test_the_command_is_raqib2_status():
    from raqib2 import cli
    args = cli.parser().parse_args(["status", "--keep", "--road", "folder"])
    assert args.command == "status" and args.keep and args.socket_folder == "folder"


# --- decision 8: the judging children write no bytecode ----------------------------------------------------------

def test_the_children_that_judge_write_no_bytecode_beside_the_code_they_judge():
    from raqib2.server import policy as console_policy
    assert console_policy.child_command(["a"])[:4] == [sys.executable, "-I", "-B", "-c"]
    assert endpoint_policy.child_command("folder", ["a"])[:4] == [sys.executable, "-I", "-B", "-c"]
    assert service.ENGINE_COMMAND[:2] == ("-I", "-B")
    assert service.windows_engine("C:\\x", code="C:\\code", executable="python.exe")[0][:3] == [
        "python.exe", "-I", "-B"]
