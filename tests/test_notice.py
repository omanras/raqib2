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
import socket
import sys
import threading
import time

import pytest

from raqib2 import notice, service
from raqib2 import policy as endpoint_policy

HUNG = 120   # ADR-0023 S-1: seconds after which a wait for an event that never came fails its test, and nothing else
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


def test_a_notice_holds_its_parts_bounded_and_never_a_path_a_command_or_a_destination(tmp_path):
    e = event(5, path=SECRET_PATH, image="claude" + "x" * 300)
    got = notice.notice_of(e, 9, {"NEW-AGENT": "An agent tree appears on the host"})
    assert set(got) == {"n", "at", "level", "rule", "words", "agent"} and got["n"] == 9 and got["level"] == "high"
    assert got["words"] == "An agent tree appears on the host" and len(got["agent"]) == notice.AGENT_MOST
    assert SECRET_PATH not in json.dumps(got) and "curl" not in json.dumps(got)
    feeds = str(tmp_path / "home" / ".raqib" / "host" / "sources")   # P4.5b (A-6): the watch's own feeds
    os.makedirs(feeds)
    reach = dict(event(6, kind="source-finding", rule="PROTECTED-PATH", summary='node (pid 7) of the tree: read in '
                                                                              'the protected place "keys" (file) at seq 3'),
                 evidence={"source": "os", "trace": os.path.join(feeds, "r1-101-t-paths.jsonl")})
    assert notice.notice_of(reach, 1, {}, feeds)["place"] == "keys" and notice.notice_of(reach, 1, {}, feeds)[
        "words"] is None
    for other in ({"source": "hooks", "trace": os.path.join(feeds, "r1-101-t-paths.jsonl")},   # a tree's hooks feed
                  {"source": "os", "trace": os.path.join(str(tmp_path), "r1-101-t-paths.jsonl")},   # another folder
                  {"source": "os", "trace": os.path.join(feeds, "r1-101-t.jsonl")}, {}):   # another feed; none
        assert notice.notice_of(dict(reach, evidence=other), 1, {}, feeds)["place"] == notice.PLACE_UNREAD, other
    assert notice.notice_of(dict(reach, kind="finding"), 1, {}, feeds)["place"] == notice.PLACE_UNREAD
    assert notice.notice_of(reach, 1, {})["place"] == notice.PLACE_UNREAD   # no folder of feeds known: not believed
    unread = dict(reach, summary="the line holds %s" % SECRET_PATH)
    assert notice.notice_of(unread, 1, {}, feeds)["place"] == notice.PLACE_UNREAD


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
    assert m.counted() == {"made": 3, "policy": 0, "nobody": 2, "before": 1, "since": notice.written(1793700000.0)}
    kept = {owner: [n["rule"] for n in held["kept"]] for owner, held in m.persons.items()}
    assert kept == {ALICE: ["NEW-AGENT", "PROTECTED-PATH"], BOB: ["NEW-AGENT"]}
    assert [n["n"] for n in m.persons[ALICE]["kept"]] == [1, 2] and m.looked   # A-3: each person's own numbers
    assert [n["n"] for n in m.persons[BOB]["kept"]] == [1]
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
    assert [n["n"] for n in m.persons["uid:5000"]["kept"]] == [7, 8, 9] and m.persons["uid:5000"]["dropped"] == 6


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
    assert [n["n"] for n in alice["notices"]] == [1, 2] and alice["more"] == 0 and alice["dropped"] == 0
    assert m.answer(ALICE, ("notices", 1), notice.DEFAULT, facts)["notices"][0]["n"] == 2
    bob = m.answer(BOB, ("notices", 0), notice.DEFAULT, facts)
    assert [n["agent"] for n in bob["notices"]] == ["codex"] and "claude" not in json.dumps(bob)
    for caller in (None, "uid:9999"):
        assert m.answer(caller, ("notices", 0), notice.DEFAULT, facts)["notices"] == []
    state = m.answer(None, ("state",), notice.DEFAULT, facts)
    assert state == {"v": 1, "answer": "state", "service": "runs", "since": m.since, "looked": m.looked,
                     "watch": "running", "shown": "all", "places_always": True, "newest": 0, "numbered": 0}
    assert m.answer(ALICE, ("state",), notice.DEFAULT, facts)["newest"] == 2   # A-3: nothing of BOB's in it
    assert m.answer(ALICE, ("state",), notice.DEFAULT, facts)["numbered"] == 2   # D-6: that person's own alone
    assert m.answer(BOB, ("state",), notice.DEFAULT, facts)["newest"] == 1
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
        self.events = []   # ("made", n) and ("closed", n), in the order they happened

    def make(self, name, first):
        if first and self.first_fails:
            failure = OSError("CreateNamedPipeW answered 5")
            failure.winerror = 5
            raise failure
        with self.lock:
            handle = {"n": len(self.made), "first": first, "name": name}
            self.made.append(handle)
            self.events.append(("made", handle["n"]))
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
        try:
            left = self.made[handle]["caller"].get("gone")
        except (IndexError, KeyError, TypeError, AttributeError):
            left = False
        if left:   # a caller that left while it was answered
            failure = OSError("the pipe is being closed")
            failure.winerror = 232
            raise failure
        self.written[handle] = data

    def drained(self, handle, until):
        pass

    def caller(self, handle):
        return self.made[handle]["caller"]["sid"]

    def close(self, handle):
        with self.lock:
            self.closed.append(handle)
            self.events.append(("closed", handle))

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
    end = time.monotonic() + HUNG
    while (road.counts["answered"] < 2 or road.counts["refused"] < 1) and time.monotonic() < end:
        time.sleep(0.02)
    road.close()
    road.thread.join(HUNG)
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
    assert said.count("notice ") == 2 and "notice 2 at" in said and "2 new; read up to 2" in said
    assert notice.read_upto(home) == (m.since, 2) and "started again" not in said
    if os.name == "posix":
        assert os.stat(os.path.join(home, notice.READ_DIR, notice.READ_NAME)).st_mode & 0o777 == 0o600
    out.truncate(0)
    out.seek(0)
    assert notice.App(out=out, home=home, asker=stand).once() == notice.ANSWERED and "0 new; read up to 2" in \
        out.getvalue()
    notice.keep_upto("another start", 2, home)   # the service started again: its numbers begin again
    out.truncate(0)
    out.seek(0)
    notice.App(out=out, home=home, asker=stand).once()
    assert "2 new; read up to 2" in out.getvalue()
    assert "the service started again at %s: earlier notices are not kept" % m.since in out.getvalue()   # A-10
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

    def tick(self, now):
        return []

    def close(self):
        self.calls.append("closed")


def test_kept_running_each_new_notice_goes_to_the_notifier_and_a_change_of_the_road_is_said_once(tmp_path):
    m = answered(tmp_path)
    stand, out, notifier = Service(m), io.StringIO(), Notifier()
    app = notice.App(out=out, home=str(tmp_path / "person"), asker=stand, notifier=notifier, sleep=lambda s: None)
    app.kept(looks=1)
    assert [c[0] for c in notifier.calls] == ["NEW-AGENT", "NEW-AGENT", "c"] and notifier.calls[0][2] == "claude"
    assert notifier.calls[-1] == "closed"   # A-2: closed at the app's end
    stand.fail = notice.NotAnswered("there is no socket")
    app.kept(looks=3)
    assert out.getvalue().count("NOT ANSWERED") == 1   # once at the change, never at each look
    stand.fail = None
    app.kept(looks=2)
    assert out.getvalue().count("the service runs since") == 2 and len([c for c in notifier.calls if c != "closed"]) == 2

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


# --- P4.5b: the fixes of ADR-0015 Amendment A --------------------------------------------------------------------

def test_a5_an_answer_is_made_under_the_policy_in_force_when_it_is_made(tmp_path):
    m, files, clock = maker(tmp_path)
    files.owned({TREE_A: ALICE})
    files.add(event(2, severity="medium", rule="NET-TOOL"), event(3, severity="high"))
    m.look(dict(notice.DEFAULT))
    high = {"level": "high", "places_always": True}
    got = m.answer(ALICE, ("notices", 0), high, {"watch": "running"})
    assert [n["rule"] for n in got["notices"]] == ["NEW-AGENT"]   # the medium one, kept from before, not given
    assert m.answer(ALICE, ("state",), {"level": "none", "places_always": True}, {})["newest"] == 0
    assert [n["rule"] for n in m.answer(ALICE, ("notices", 0), notice.DEFAULT, {})["notices"]] == ["NET-TOOL",
                                                                                                  "NEW-AGENT"]


def test_a7_findings_written_before_the_first_look_by_a_watch_still_running_are_counted_and_never_made(tmp_path):
    files = Files(tmp_path)
    files.add(event(1, run="ended"), {"kind": "watch", "state": "end", "about": "watch", "watch": {"run": "ended"}},
              event(2, run="running"), event(3, run="running"), event(3, run="running"), event(4, run="running",
                                                                                              alarm=False))
    m = notice.Maker(files.events, files.owners, titles={})
    m.look(dict(notice.DEFAULT))
    assert m.counted()["before"] == 2 and m.counted()["made"] == 0   # an ended run's: an earlier service's to tell
    files.owned({TREE_A: ALICE}, run="running")
    files.add(event(3, run="running"))   # said again after the look: never made, it was passed over
    m.look(dict(notice.DEFAULT))
    assert m.counted()["made"] == 0 and not m.pending


def test_a1_a_caller_gone_before_it_is_taken_is_counted_and_one_instance_of_ours_always_stands(tmp_path):
    assert notice.gone(232) and notice.gone(109) and not notice.gone(5) and not notice.gone(None)
    m = answered(tmp_path)
    callers = queue.Queue()

    class Gone(Pipes):
        def connected(self, handle, stop):
            got = super().connected(handle, stop)
            if got and self.made[handle]["caller"].get("gone"):
                return None
            return got
    stand = Gone(callers)
    road = notice.Road(lambda caller, request: m.answer(caller, request, notice.DEFAULT, {"watch": "running"}),
                       system="nt", pipes=lambda: stand)
    assert road.open() is None
    for _ in range(3):
        callers.put({"gone": True, "request": b"", "sid": None})
    callers.put({"request": b"state\n", "sid": None})
    end = time.monotonic() + HUNG
    while road.counts["answered"] < 1 and time.monotonic() < end:
        time.sleep(0.02)
    road.close()
    road.thread.join(HUNG)
    assert road.counted() == dict(road.counted(), gone=3, answered=1, fault=0) and road.failed is None
    for gone_handle in (0, 1, 2):   # P4.6b (D-11, G-4): each gone instance closed only after the next of ours was made
        assert stand.events.index(("made", gone_handle + 1)) < stand.events.index(("closed", gone_handle))
        assert stand.made[gone_handle + 1]["first"] is False and stand.closed.count(gone_handle) == 1


def test_a4_a_caller_s_fault_of_any_kind_is_counted_with_its_kind_and_the_road_goes_on(tmp_path):
    callers = queue.Queue()

    class Faulty(Pipes):
        def caller(self, handle):
            if self.made[handle]["caller"].get("revert"):
                raise SystemExit("the service's thread could not take back its own token")
            return super().caller(handle)
    stand = Faulty(callers)

    def answer(caller, request):
        if request == ("notices", 7):
            raise RuntimeError("a fault of the answer")
        return {"v": 1, "answer": request[0], "service": "runs"}
    road = notice.Road(answer, system="nt", pipes=lambda: stand)
    assert road.open() is None
    callers.put({"request": b"notices 7\n", "sid": None})
    callers.put({"request": b"state\n", "sid": None, "revert": True})
    callers.put({"request": b"state\n", "sid": None})
    end = time.monotonic() + HUNG
    while (road.counts["fault"] < 2 or road.counts["answered"] < 1) and time.monotonic() < end:
        time.sleep(0.02)
    road.close()
    road.thread.join(HUNG)
    assert road.counted() == {"answered": 1, "refused": 0, "busy": 0, "slow": 0, "gone": 0, "fault": 2}
    assert road.fault_kind in ("RuntimeError", "SystemExit") and road.failed is None
    assert sorted(stand.closed) == [0, 1, 2, 3]   # the instance of a thread that ended by a fault closed too


def test_a2_each_notice_is_handed_to_the_engine_s_own_notifier_none_folded_and_left_and_it_is_closed(tmp_path):
    from raqib import notify
    m, files, clock = maker(tmp_path)
    files.owned({TREE_A: ALICE})
    files.add(event(2), event(3), event(4))   # three of one rule at one look
    m.look(dict(notice.DEFAULT))
    shown_ = []

    def runner(argv, env, timeout):
        shown_.append(argv)
        return (0, None) if len(shown_) != 2 else (1, "notify-send exited 1")
    real = notify.Notifier("raqib2", host=True, environ={}, platform="linux", runner=runner, isfile=lambda p: True,
                           tmp_root=str(tmp_path / "notifier"))
    assert real.backend == "notify-send"
    out = io.StringIO()
    notice.App(out=out, home=str(tmp_path / "person"), asker=Service(m), notifier=real, mono=lambda: 5.0,
               sleep=lambda s: None).kept(looks=1)
    assert len(shown_) == 3 and real.counts["folded"] == 0   # each handed on: none folded into another and left
    assert "notice 2 was not shown by the system's notifier: failed (notify-send: notify-send exited 1)" in \
        out.getvalue()
    assert real.tmpdir is None and not os.listdir(str(tmp_path / "notifier"))   # closed: its files removed


def test_a8_the_pipe_is_made_first_of_ours_owned_by_the_system_its_list_given_and_no_remote_caller():
    import ctypes
    import ctypes.wintypes as wintypes
    made = {}

    class Calls(notice.WindowsPipes):
        def __init__(self):   # the system's calls stood in for; the structures the system's own
            self.c, self.w, self.invalid = ctypes, wintypes, ctypes.c_void_p(-1).value
            self.Overlapped, self.Attributes = notice.pipe_structures(ctypes, wintypes)

        def ConvertStringSecurityDescriptorToSecurityDescriptorW(self, text, revision, out, size):
            made["list"], made["revision"] = text, revision
            ctypes.cast(out, ctypes.POINTER(ctypes.c_void_p))[0] = 0x1234
            return 1

        def CreateNamedPipeW(self, name, mode, pipe_mode, most, out_size, in_size, timeout, attributes):
            got = ctypes.cast(attributes, ctypes.POINTER(self.Attributes))[0]
            made.update(name=name, mode=mode, pipe_mode=pipe_mode, most=most, descriptor=got.lpSecurityDescriptor,
                        inherit=got.bInheritHandle)
            return 0x99

        def LocalFree(self, pointer):
            made["freed"] = True

        def CreateFileW(self, name, rights, share, attributes, disposition, flags, template):
            made.update(open_rights=rights, open_flags=flags, share=share)
            return 0x77
    calls = Calls()
    assert calls.make(notice.PIPE_NAME, first=True) == 0x99
    assert made["list"] == notice.PIPE_LIST and made["revision"] == 1 and made["descriptor"] == 0x1234
    assert made["mode"] == 0x3 | 0x40000000 | 0x00080000 and made["pipe_mode"] == 0x8 and not made["inherit"]
    assert made["name"] == "\\\\.\\pipe\\raqib2-notices" and made["most"] == notice.CALLERS_MOST + 2 and made["freed"]
    calls.make(notice.PIPE_NAME, first=False)
    assert made["mode"] == 0x3 | 0x40000000   # a following instance of ours: no first flag
    assert calls.opened(notice.PIPE_NAME, time.monotonic() + 1) == 0x77
    assert made["open_rights"] == 0x0012008B and made["open_flags"] == 0x40000000 | 0x00110000 and made["share"] == 0


class Icon:
    """Stands in for the engine's tray: its start's answer, its tips and its stop recorded; its menu read as the tray's
    thread reads it."""

    def __init__(self, on_action, menu, tip, why=None):
        self.on_action, self.menu, self.tips, self.why, self.stopped, self.holes = on_action, menu, [tip], why, 0, []

    def start(self):
        return self.why

    def set_tip(self, text):
        self.tips.append(text)

    def stop(self):
        self.stopped += 1


def test_p46_c4_on_windows_the_kept_command_shows_the_icon_its_tip_the_state_its_menu_the_last_notices_and_an_end(
        tmp_path):
    from raqib import tray
    m = answered(tmp_path)
    made, out = [], io.StringIO()

    def icon(on_action, menu, tip):
        made.append(Icon(on_action, menu, tip))
        return made[-1]
    looked = []

    def sleep(_s):   # the person ends it from the menu after the second look
        looked.append(1)
        if len(looked) == 2:
            made[0].on_action(tray.menu_action(notice.ICON_END, {notice.ICON_END: "quit"}))
    app = notice.App(out=out, home=str(tmp_path / "person"), asker=Service(m), notifier=Notifier(), sleep=sleep,
                     system="nt", icon=icon)
    assert app.kept() == notice.ANSWERED and len(looked) == 2   # ended at once, no third look
    (shown,) = made
    assert shown.tips == ["Raqib 2: looking", "Raqib 2: the service runs; 2 notice(s) since this began"]
    assert shown.stopped == 1 and all(len(t) <= notice.TIP_MOST for t in shown.tips)
    entries = tray.given_entries(shown.menu())
    assert entries[0][1].startswith("the service runs since") and (0, "shown here: every finding") in entries
    assert (0, "the engine's watch: running") in entries
    assert [e for e in entries if e[1].startswith("notice ")] == [(0, l[1]) for l in entries if l[1].startswith(
        "notice ")] and len([e for e in entries if e[1].startswith("notice ")]) == 2
    assert entries[-1] == (notice.ICON_END, "End this command (nothing starts it again before your next sign-in)")
    said = out.getvalue()
    assert "its icon is in this session's tray" in said and "ended from its icon's menu" in said
    assert said.rstrip().endswith(notice.ENDED_WORDS)


def test_p46_c4_under_none_the_icon_says_the_fixed_line_no_tray_is_said_and_linux_has_no_icon(tmp_path):
    m = answered(tmp_path)
    made, out = [], io.StringIO()
    app = notice.App(out=out, home=str(tmp_path / "person"), sleep=lambda s: None, system="nt", notifier=Notifier(),
                     asker=Service(m, setting={"level": "none", "places_always": False}),
                     icon=lambda a, menu, tip: made.append(Icon(a, menu, tip)) or made[-1])
    app.kept(looks=1)
    assert made[0].tips[-1] == "Raqib 2: " + notice.NOT_SHOWN   # no hidden mode: the icon is there and says it
    assert (0, notice.NOT_SHOWN) in made[0].menu() and not [e for e in made[0].menu() if e and str(e[1]).startswith(
        "notice ")]
    out = io.StringIO()
    notice.App(out=out, home=str(tmp_path / "person"), sleep=lambda s: None, system="nt", notifier=Notifier(),
               asker=Service(m), icon=lambda a, menu, tip: Icon(a, menu, tip, why="Shell_NotifyIconW failed")).kept(1)
    assert "no icon: this session gives no tray (Shell_NotifyIconW failed); this command goes on without one" in \
        out.getvalue() and out.getvalue().count("notice ") >= 2   # it goes on
    out = io.StringIO()
    notice.App(out=out, home=str(tmp_path / "person"), sleep=lambda s: None, system="nt", notifier=Notifier(),
               asker=Service(m), icon=lambda a, menu, tip: 1 / 0).kept(1)
    assert "no icon: this session gives no tray (the engine's tray could not be made (ZeroDivisionError))" in \
        out.getvalue()
    out = io.StringIO()
    notice.App(out=out, home=str(tmp_path / "person"), sleep=lambda s: None, system="posix", notifier=Notifier(),
               asker=Service(m), icon=lambda *a: pytest.fail("no icon is made off Windows")).kept(1)
    assert "no icon: there is none on Linux in this number - no one way serves the desktops" in out.getvalue()
    stand = Service(m)
    stand.fail = notice.NotAnswered("there is no pipe")
    made = []
    notice.App(out=io.StringIO(), home=str(tmp_path / "person"), sleep=lambda s: None, system="nt",
               notifier=Notifier(), asker=stand, icon=lambda a, menu, tip: made.append(Icon(a, menu, tip)) or
               made[-1]).kept(1)
    assert made[0].tips[-1].startswith("Raqib 2: NOT ANSWERED") and "NOT ANSWERED" in made[0].menu()[0][1]


def test_p46_c3_with_no_output_of_its_own_the_app_says_nothing_and_runs(tmp_path, monkeypatch):
    """The interpreter without a console window gives the app no output (sys.stdout is None): it runs all the same."""
    monkeypatch.setattr(sys, "stdout", None)
    app = notice.App(home=str(tmp_path / "person"), asker=Service(answered(tmp_path)))
    assert app.once() == notice.ANSWERED


def test_p46b_d7_d11_a_caller_s_thread_that_cannot_start_gives_back_its_slot_and_closes_what_it_was_to_answer(
        tmp_path, monkeypatch):
    """ADR-0015 D-7, D-11: on Windows the instance connected alone is closed, once, and the one of ours that waits is
    closed by the listening thread's own end; on Linux the connection is closed; on both the slot is given back, the
    callers' count is nothing again, and the road's failure is said (the service opens it again)."""
    real_start = threading.Thread.start

    def refused(thread):
        if thread.name == "raqib2-caller":
            raise RuntimeError("can't start new thread")
        return real_start(thread)
    callers = queue.Queue()
    stand = Pipes(callers)
    road = notice.Road(lambda caller, request: {"v": 1}, system="nt", pipes=lambda: stand)
    assert road.open() is None
    monkeypatch.setattr(threading.Thread, "start", refused)
    callers.put({"request": b"state\n", "sid": None})
    road.thread.join(HUNG)
    monkeypatch.undo()
    assert road.failed == "the listening end failed (RuntimeError)" and road.callers == 0 and not road.draining()
    assert stand.closed.count(0) == 1 and stand.closed.count(1) == 1 and len(stand.closed) == 2   # each once
    assert stand.events.index(("made", 1)) < stand.events.index(("closed", 0))
    assert road.slots.acquire(blocking=False)   # the slot given back: CALLERS_MOST may still be taken
    for _ in range(notice.CALLERS_MOST - 1):
        assert road.slots.acquire(blocking=False)
    assert not road.slots.acquire(blocking=False)
    road.close()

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


@pytest.mark.skipif(not hasattr(socket, "AF_UNIX"), reason="the Linux road")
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


def test_p46b_d6_a_lowering_tells_nothing_again_and_under_none_the_menu_holds_the_fixed_line_alone(tmp_path):
    """ADR-0015 D-6 (G-1, F-6): the app reads from the first only where the service started again or says this
    person's numbers began again; a lowering while it runs re-tells nothing; under none the icon's menu holds the one
    fixed line alone, whatever it held before."""
    m = answered(tmp_path)
    stand, out, notifier, made = Service(m), io.StringIO(), Notifier(), []
    app = notice.App(out=out, home=str(tmp_path / "person"), asker=stand, notifier=notifier, sleep=lambda s: None,
                     system="nt", icon=lambda a, menu, tip: made.append(Icon(a, menu, tip)) or made[-1])
    app.kept(looks=1)
    assert out.getvalue().count("notice ") == 2 and len([e for e in made[0].menu() if e and str(e[1]).startswith(
        "notice ")]) == 2
    stand.setting = {"level": "none", "places_always": True}   # a lowering: the newest shown falls below what was read
    state = m.answer(ALICE, ("state",), stand.setting, {"watch": "running"})
    assert state["newest"] < notice.read_upto(str(tmp_path / "person"))[1] <= state["numbered"]
    app.kept(looks=1)
    assert out.getvalue().count("notice ") == 2 and "began again" not in out.getvalue()   # nothing told again
    stand.setting = {"level": "none", "places_always": False}   # shows none
    app.kept(looks=1)
    menu = [e for e in made[-1].menu() if e is not None]
    assert menu == [(0, notice.NOT_SHOWN), (notice.ICON_END, menu[-1][1])]   # the fixed line alone, and the end
    assert made[-1].tips[-1] == "Raqib 2: " + notice.NOT_SHOWN
    assert [c for c in notifier.calls if c != "closed"] == [c for c in notifier.calls[:2]]   # nothing handed again
    m.numbers.clear()   # the service forgot this person's count: its numbers begin again, said
    stand.setting = dict(notice.DEFAULT)
    out2 = io.StringIO()
    notice.App(out=out2, home=str(tmp_path / "person"), asker=stand).once()
    assert "the service's numbers of your notices began again: they are read from the first" in out2.getvalue()
    assert out2.getvalue().count("notice ") == 2


def test_p46b_d6_notices_let_go_by_the_bound_of_persons_are_said_to_that_person_with_the_count(tmp_path, monkeypatch):
    monkeypatch.setattr(notice, "PERSONS_MOST", 1)
    m = answered(tmp_path)   # ALICE, BOB, ALICE: by the bound of one person, ALICE's first let go, then BOB's
    facts = {"watch": "running"}
    first = m.answer(ALICE, ("notices", 0), notice.DEFAULT, facts)
    assert first["let_go"] == 1
    again = m.answer(ALICE, ("notices", 0), notice.DEFAULT, facts)   # ADR-0016 A-11 (G-4): not sent yet - kept
    assert again["let_go"] == 1 and [n["n"] for n in again["notices"]] == [2]
    m.told(ALICE, again)   # sent whole: taken away
    bob = m.answer(BOB, ("notices", 0), notice.DEFAULT, facts)
    assert bob["let_go"] == 1
    m.told(BOB, bob)
    assert "let_go" not in m.answer(ALICE, ("notices", 0), notice.DEFAULT, facts)   # told once it was sent
    assert "let_go" not in m.answer(BOB, ("notices", 0), notice.DEFAULT, facts)
    m2 = answered(tmp_path / "two" if os.mkdir(str(tmp_path / "two")) is None else None)
    out = io.StringIO()
    notice.App(out=out, home=str(tmp_path / "person"), asker=Service(m2)).once()
    assert ("1 earlier notice(s) of yours were let go by the service's bound of the people it keeps notices for: "
            "they are not shown") in out.getvalue()


def test_p46b_d3_d5_with_no_console_its_own_lines_go_to_one_bounded_file_and_the_kind_alone(tmp_path, monkeypatch):
    """ADR-0015 D-3: started with no console, the kept command keeps its own lines in one bounded file of the
    person's own folder - the last lines alone, nothing of a path or an account's identifier; the tip says the latest
    of not answered, not believed, no notifier. D-5: the menu says the kind of the other end alone."""
    monkeypatch.setattr(sys, "stdout", None)
    home = str(tmp_path / "person")
    stand, made = Service(answered(tmp_path)), []

    class Terminal:
        backend, reason = "terminal", "no notifier here"
    app = notice.App(home=home, asker=stand, notifier=Terminal(), sleep=lambda s: None, system="nt",
                     icon=lambda a, menu, tip: made.append(Icon(a, menu, tip, why=None)) or made[-1])
    app.kept(looks=1)
    path = os.path.join(home, notice.READ_DIR, notice.SAID_NAME)
    text = open(path, encoding="ascii").read()
    assert "this session has no notifier of the system's" in text and text.count("notice ") == 2
    assert text.rstrip().endswith(notice.ENDED_WORDS)
    if os.name == "posix":
        assert os.stat(path).st_mode & 0o777 == 0o600 and os.stat(os.path.dirname(path)).st_mode & 0o777 == 0o700
    assert made[0].tips[-1].startswith("Raqib 2: no notifier of the system's here")
    stand.fail = notice.NotBelieved("the pipe's owner is S-1-5-19, not the system")
    app.kept(looks=1)
    assert made[-1].tips[-1] == "Raqib 2: NOT BELIEVED: the other end is not the system's service"
    assert (0, notice.NOT_BELIEVED_WORDS) in made[-1].menu() and "S-1-5-19" not in json.dumps(made[-1].menu())
    stand.fail = notice.NotAnswered("there is no socket at /run/raqib2/notices.sock")
    app.kept(looks=1)
    text = open(path, encoding="ascii").read()
    assert notice.NOT_BELIEVED_WORDS in text and notice.NOT_ANSWERED_WORDS in text
    assert "S-1-5-19" not in text and "/run/" not in text   # nothing of an identifier or a path
    assert made[-1].tips[-1].startswith("Raqib 2: NOT ANSWERED")
    for n in range(notice.SAID_LINES + 50):   # bounded: the last lines alone
        app.say("a line %d with a path /home/user/x and S-1-5-21-1000000001-1000000002-1000000003-1001" % n)
    lines = open(path, encoding="ascii").read().splitlines()
    assert len(lines) == notice.SAID_LINES and lines[-1].endswith("a line %d with a path (a path) and (an identifier)"
                                                                  % (notice.SAID_LINES + 49))
    assert notice.said_line("x" * 1000).__len__() <= notice.SAID_LINE_MOST


def test_p46b_d3_the_icon_s_holes_are_said_as_they_come(tmp_path):
    made, out = [], io.StringIO()

    def icon(a, menu, tip):
        made.append(Icon(a, menu, tip))
        made[-1].holes = ["the tray's tooltip could not be changed (a fault)"]
        return made[-1]
    notice.App(out=out, home=str(tmp_path / "person"), asker=Service(answered(tmp_path)), notifier=Notifier(),
               sleep=lambda s: None, system="nt", icon=icon).kept(looks=2)
    said = out.getvalue()
    assert said.count("its icon: the tray's tooltip could not be changed (a fault)") == 1
    assert said.index("its icon: the tray's") < said.index(notice.ENDED_WORDS)


def test_p46b_d7_on_windows_slow_gone_and_a_fault_are_counted_as_on_linux(tmp_path):
    callers = queue.Queue()

    class Kinds(Pipes):
        def read(self, handle, most, until):
            if self.made[handle]["caller"].get("slow"):
                raise TimeoutError("ReadFile did not end within its bound")
            return super().read(handle, most, until)

        def write(self, handle, data, until):
            if self.made[handle]["caller"].get("left"):
                failure = OSError("WriteFile answered 232")
                failure.winerror = 232
                raise failure
            if self.made[handle]["caller"].get("broken"):
                failure = OSError("WriteFile answered 6")
                failure.winerror = 6
                raise failure
            return super().write(handle, data, until)
    stand = Kinds(callers)
    road = notice.Road(lambda caller, request: {"v": 1, "answer": request[0], "service": "runs"}, system="nt",
                       pipes=lambda: stand)
    assert road.open() is None
    for caller in ({"slow": True}, {"left": True}, {"broken": True}, {}):
        callers.put(dict(caller, request=b"state\n", sid=None))
    end = time.monotonic() + HUNG
    while sum(road.counted().values()) < 4 and time.monotonic() < end:
        time.sleep(0.02)
    road.close()
    road.thread.join(HUNG)
    assert road.counted() == {"answered": 1, "refused": 0, "busy": 0, "slow": 1, "gone": 1, "fault": 1}
    assert road.fault_kind == "OSError"   # the service's own write that failed otherwise: a fault, said as a hole


def test_g4_a_count_let_go_is_taken_away_only_once_an_answer_that_holds_it_was_sent(tmp_path, monkeypatch):
    """ADR-0016 A-11 (P4.6b G-4): an answer the caller left before it was sent keeps its count let go, to be told at
    the next answer that is sent whole; the road says what it sent to the maker (told)."""
    monkeypatch.setattr(notice, "PERSONS_MOST", 1)
    m = answered(tmp_path)   # ALICE's first let go, then BOB's
    callers = queue.Queue()
    stand = Pipes(callers)
    road = notice.Road(lambda caller, request: m.answer(caller, request, notice.DEFAULT, {"watch": "running"}),
                       system="nt", pipe="\\\\.\\pipe\\raqib2-test", pipes=lambda: stand, told=m.told)
    assert road.open() is None
    callers.put({"request": b"notices 0\n", "sid": BOB[4:], "gone": True})
    end = time.monotonic() + HUNG
    while road.counts["gone"] < 1 and time.monotonic() < end:
        time.sleep(0.02)
    assert m.let_go[BOB] == 1   # not sent: kept
    callers.put({"request": b"notices 0\n", "sid": BOB[4:]})
    while road.counts["answered"] < 1 and time.monotonic() < end:
        time.sleep(0.02)
    road.close()
    road.thread.join(HUNG)
    assert [json.loads(w)["let_go"] for w in stand.written.values()] == [1] and BOB not in m.let_go
    assert m.let_go[ALICE] == 1   # another person's, not told: kept
