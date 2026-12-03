"""Raqib 2, ADR-0015 decision 1 (P4.5): whose each tree is, by the system's own word, kept on the machine alone.

The readers of Linux and of Windows are held with stand-ins (a /proc of the test's own; the calls' stand-in); a watch
given a stand-in reader keeps each tree's owner in its own home's owners.json and in nothing else it writes or says:
its events, its state, its inventory, its record of rounds, its output and its errors hold nothing of an owner.
"""
import io
import json
import os
import stat
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from raqib import host, owner  # noqa: E402

sys.path.insert(0, str(ROOT / "tests"))
import test_host as th  # noqa: E402

UID = 987654321          # an owner's number no other thing the watch writes holds by chance
SID = "S-1-5-21-1000000001-1000000002-1000000003-1001"   # a made-up account of a machine


def proc(tmp_path, pid=4242, uid=1000, ticks=500):
    root = tmp_path / "proc"
    (root / str(pid)).mkdir(parents=True, exist_ok=True)
    (root / "stat").write_text("cpu  1 2 3\nbtime 1793700000\n", encoding="ascii")
    rest = " ".join(["0"] * 18 + [str(ticks)] + ["0"] * 5)
    (root / str(pid) / "stat").write_text("%d (agent) S %s\n" % (pid, rest), encoding="ascii")
    (root / str(pid) / "status").write_text("Name:\tagent\nUid:\t%d\t%d\t%d\t%d\n" % (uid, uid, uid, uid),
                                            encoding="ascii")
    return str(root)


def started(root, pid=4242):
    from raqib import discover
    return discover.proc_start_times([pid], root)[0][pid]


def test_the_system_s_own_accounts_have_no_person(tmp_path):
    defs = tmp_path / "login.defs"
    defs.write_text("# the system's\nUID_MIN\t\t 2000\n", encoding="ascii")
    assert owner.uid_min(str(defs)) == 2000 and owner.uid_min(str(tmp_path / "none")) == 1000
    for uid in (0, 1, 999, 65534, 61184, 65519):
        assert owner.system_uid(uid), uid
    for uid in (1000, 1001, 60000, 65520, 100000):
        assert not owner.system_uid(uid), uid
    assert owner.system_uid(1500, 2000)
    for sid in ("S-1-5-18", "S-1-5-19", "S-1-5-20", "S-1-5-80-1-2-3-4-5", "S-1-5-90-0-1", "S-1-5-32-544", "", None,
                "S-1-5-21-x"):
        assert owner.system_sid(sid), sid
    assert owner.PERSON_SIDS == ("S-1-5-21-", "S-1-12-1-")   # a directory in the cloud's accounts too
    for sid in (SID,):
        assert not owner.system_sid(sid), sid


def test_linux_the_real_id_of_the_process_the_tree_is_keyed_by(tmp_path):
    root = proc(tmp_path, uid=1001)
    read = owner.linux_reader(root, str(tmp_path / "no-login-defs"))
    at = started(root)
    assert read(4242, at) == ("uid:1001", None)
    assert read(4242, "2026-01-01T00:00:00.000000Z") == (None, owner.UNREAD)   # another process's start
    assert read(4243, at) == (None, owner.UNREAD)                               # no such process
    assert read(True, at) == (None, owner.UNREAD) and read(-1, at) == (None, owner.UNREAD)
    root = proc(tmp_path, uid=0)
    assert read(4242, at) == (None, owner.SYSTEM)
    (Path(root) / "4242" / "status").write_text("Name:\tagent\n", encoding="ascii")
    assert read(4242, at) == (None, owner.UNREAD)


def test_a_start_is_the_same_by_its_text_or_its_instant_within_two_milliseconds():
    assert owner.same_start("2026-12-03T10:00:00.123456Z", "2026-12-03T10:00:00.123456Z")
    assert owner.same_start("2026-12-03 10:00:00.123", "2026-12-03T10:00:00.123456Z")
    assert not owner.same_start("2026-12-03T10:00:00.120Z", "2026-12-03T10:00:00.130Z")
    assert not owner.same_start(None, "2026-12-03T10:00:00Z") and not owner.same_start("guid x", "guid x ")


class Calls:
    """Stands in for the Windows calls: a process's start and its token's user."""

    def __init__(self, start, sid):
        self.start_text, self.sid, self.closed = start, sid, 0

    def start(self, pid):
        return (None, "") if pid == 9 else ("handle", self.start_text)

    def user(self, handle):
        return self.sid

    def close(self, handle):
        self.closed += 1


def test_windows_the_identifier_of_the_token_s_user_read_on_the_handle_of_the_tree_s_process():
    at = "2026-12-03T10:00:00.123456Z"
    calls = Calls(at, SID)
    read = owner.windows_reader(calls)
    assert read(500, at) == ("sid:" + SID, None) and calls.closed == 1
    assert read(500, "2026-12-03T10:00:01.000000Z") == (None, owner.UNREAD) and calls.closed == 2
    assert read(9, at) == (None, owner.UNREAD)
    calls.sid = "S-1-5-18"
    assert read(500, at) == (None, owner.SYSTEM)
    calls.sid = None
    assert read(500, at) == (None, owner.UNREAD)


def test_the_owners_are_bounded_read_once_and_a_reader_s_fault_is_no_person(tmp_path):
    asked = []

    def read(pid, start):
        asked.append(pid)
        if pid == 3:
            raise OSError("a fault of the system's")
        return ("uid:%d" % (2000 + pid), None) if pid % 2 else (None, owner.SYSTEM)
    kept = owner.Owners(str(tmp_path / owner.OWNERS_NAME), read, "run-1", most=3)
    for pid in (1, 1, 2, 3, 5):
        kept.tree((pid, "agent", "2026-12-03T10:00:00Z"))
    assert asked == [1, 2, 3, 5] and kept.write() is None and kept.write() is None
    doc = json.loads((tmp_path / owner.OWNERS_NAME).read_text(encoding="ascii"))
    assert doc == {"v": 1, "run": "run-1", "trees": {"2:agent:2026-12-03T10:00:00Z": {"none": "system"},
                                                     "3:agent:2026-12-03T10:00:00Z": {"none": "unread"},
                                                     "5:agent:2026-12-03T10:00:00Z": {"owner": "uid:2005"}}}
    assert kept.counts == {"person": 2, "system": 1, "unread": 1}
    if os.name == "posix":
        assert stat.S_IMODE(os.stat(str(tmp_path / owner.OWNERS_NAME)).st_mode) == 0o600
    kept.path = str(tmp_path / "no-such-folder" / owner.OWNERS_NAME)
    kept.tree((7, "agent", None))
    assert kept.write() == "FileNotFoundError"


def watch_of(tmp_path, read):
    clock = th.Clock()
    notifier = th.make_notifier(th.FakeRunner())
    notifier.host = True
    w = host.HostWatch(lambda: th.inv("linux"), th.CATALOG, th.RULES, notifier, every=10, out=io.StringIO(),
                       err=io.StringIO(), clock=clock, wall=lambda: 1793700000.0 + clock.t - 1000.0,
                       home=str(tmp_path / "home"), platform="test", event_host="host.example", owner=read)
    return w, clock


def test_a_watch_keeps_each_tree_s_owner_in_its_own_home_and_nothing_of_an_owner_leaves(tmp_path):
    w, clock = watch_of(tmp_path, lambda pid, start: ("uid:%d" % UID, None))
    th.run_rounds(w, clock, 3)
    w.finish()
    base = tmp_path / "home" / ".raqib" / "host"
    doc = json.loads((base / owner.OWNERS_NAME).read_text(encoding="ascii"))
    assert doc["run"] == w.run and doc["trees"] and set(doc["trees"]) == {host.tree_word(tuple(t["key"]))
                                                                          for t in w.trees.values()}
    assert all(v == {"owner": "uid:%d" % UID} for v in doc["trees"].values())
    said, read = [w.out.getvalue(), w.err.getvalue()], []
    for top, _folders, names in os.walk(str(tmp_path / "home")):   # P4.5b (A-8): every file under the home, deep
        for name in names:
            path = os.path.join(top, name)
            if path != str(base / owner.OWNERS_NAME):
                read.append(os.path.relpath(path, str(tmp_path / "home")))
                with open(path, "rb") as handle:
                    said.append(handle.read().decode("ascii", "replace"))
    assert {".raqib/host/events.jsonl", ".raqib/host/inventory.json", ".raqib/host/rounds.jsonl",
            ".raqib/host/rounds.jsonl.watch.json"} <= {r.replace(os.sep, "/") for r in read}
    for text in said:
        assert str(UID) not in text and owner.OWNERS_NAME not in text


def test_a_watch_given_no_reader_writes_no_owners_and_a_windows_owner_leaves_nothing_either(tmp_path):
    w, clock = watch_of(tmp_path / "none", None)
    th.run_rounds(w, clock, 2)
    w.finish()
    assert not (tmp_path / "none" / "home" / ".raqib" / "host" / owner.OWNERS_NAME).exists()
    w, clock = watch_of(tmp_path / "sid", lambda pid, start: ("sid:" + SID, None))
    th.run_rounds(w, clock, 2)
    w.finish()
    base = tmp_path / "sid" / "home" / ".raqib" / "host"
    assert SID in (base / owner.OWNERS_NAME).read_text(encoding="ascii")
    for path in base.iterdir():
        if path.name != owner.OWNERS_NAME and path.is_file():
            assert "1000000003" not in path.read_text(encoding="ascii", errors="replace"), path.name


def test_a_file_that_cannot_be_written_is_a_hole_said_by_its_kind_alone(tmp_path):
    w, clock = watch_of(tmp_path, lambda pid, start: ("uid:%d" % UID, None))
    w.owners.path = str(tmp_path / "no-such-folder" / owner.OWNERS_NAME)
    th.run_rounds(w, clock, 2)
    w.finish()
    holes = [h for h in w.holes if h["kind"] == host.OWNERS_HOLE]
    assert len(holes) == 1 and "FileNotFoundError" in holes[0]["detail"] and str(UID) not in holes[0]["detail"]
