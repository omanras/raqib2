"""Raqib 2, ADR-0014 decisions 2, 4, 5 and 7 on Windows (tasks P4.2, P4.2b and P4.2c, Amendment C): the Windows side
of the protected places' feed, its system passed in (a FakeSystem holds the audit policy, the places held by handle
with their audit lists and the lists' mark of protection, the disk's names and the Security log, and answers as Windows
does: 0 leaves the audit's setting alone, NONE turns it off; a list set sets the mark as asked, no list given leaves
none and the mark set), run on Linux; and the real System's own order of calls, a stand in the library's place.
What only Windows tells - the calls' effects, the privilege on the thread's own token, wevtutil's answers, the names
the events give, what a held handle stops - is read by tests/windows_rig.py on GitHub's Windows."""
import ast
import ctypes
import html
import io
import json
import os
import re
import struct
import subprocess
import sys
from ctypes import wintypes
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

from raqib import discover, host, protected, winprotected as wp  # noqa: E402
from raqib.hooks import os_sysmon  # noqa: E402
from raqib.rules import engine  # noqa: E402
from hostthreads import raqib_threads_end  # noqa: E402,F401  (every HostWatch ended, no thread leaked)
from test_watch import FakeRunner, make_notifier  # noqa: E402

sys.path.insert(0, str(ROOT / "tests" / "fixtures" / "host"))
import make as host_fixtures  # noqa: E402

CATALOG = discover.load_catalog(discover.CATALOG)
RULES = engine.load_catalog(ROOT / "raqib" / "rules" / "catalog")
WALL0 = 1793700000.0
PLACE = "C:\\Data\\Contracts"
WHEN = "2026-11-02T09:20:01.1234567Z"   # within the rounds of WALL0
STARTED = "2026-11-02T09:00:00.000000Z"  # the trees' starts in the watch's tests (before every reach)
TREE = (87, "environment-manager", STARTED)


def sid(text):
    parts = [int(x) for x in text.split("-")[2:]]
    return bytes((1, len(parts) - 1)) + parts[0].to_bytes(6, "big") + struct.pack("<%dI" % (len(parts) - 1), *parts[1:])


def ace(kind, flags, mask, who):
    body = sid(who)
    return struct.pack("<BBHI", kind, flags, 8 + len(body), mask) + body


CLOSED = wp.acl(2, [ace(0, 0x3, 0x1F01FF, "S-1-5-18"), ace(0, 0x3, 0x1F01FF, "S-1-5-32-544")])
FROM_ABOVE = ace(2, 0x40 | wp.INHERITED | 0x3, 0x20000, "S-1-5-32-545")   # an entry the place takes from above


def event_xml(rid, eid=4663, name=PLACE + "\\offer.pdf", pid=95, image="C:\\Program Files\\nodejs\\node.exe",
              mask=0x1, when=WHEN):
    data = ""
    if eid == wp.FILE_EVENT:
        data = ("<EventData><Data Name='SubjectUserSid'>S-1-5-18</Data><Data Name='ObjectServer'>Security</Data>"
                "<Data Name='ObjectType'>File</Data><Data Name='ObjectName'>%s</Data><Data Name='HandleId'>0x1a4"
                "</Data><Data Name='AccessList'>%%%%4416\r\n\t\t\t\t</Data><Data Name='AccessMask'>0x%x</Data>"
                "<Data Name='ProcessId'>0x%x</Data><Data Name='ProcessName'>%s</Data><Data Name='ResourceAttributes'"
                "/></EventData>" % (html.escape(name, quote=False), mask, pid, html.escape(image, quote=False)))
    return ("<Event xmlns='urn:raqib-test'><System><Provider Name='Microsoft-Windows-Security-Auditing'/><EventID>%d"
            "</EventID><Version>1</Version><TimeCreated SystemTime='%s'/><EventRecordID>%d</EventRecordID><Computer>"
            "host.example</Computer></System>%s</Event>" % (eid, when, rid, data))


class FakeSystem:
    """The system as winprotected.System answers. names: lower path -> the object there ({"attributes", "ident",
    "control", "sacl"}); a handle holds the object it was opened on, whatever stands at the path later. The audit's
    setting: 0 leaves it as it is, NONE turns both off, else the bits given (as Windows reads its own value). The list's
    mark of protection (SE_SACL_PROTECTED in "control") is kept by the object whether it has a list or none, as Windows
    keeps it: a list set through SetSecurityInfo sets the mark as its flags ask, and none given there (NULL) leaves no
    list and the mark set whatever was asked - as GitHub's Windows read it for P4.2b (P4.2c); a descriptor of no list
    set by SetKernelObjectSecurity (clear_held_list) leaves none and the mark it holds. audit_holds: a hold of a place
    holding the watch's entry, with the audit's success on, is told in the log as the watch's own read of it."""

    def __init__(self, policy=0):
        self.policy, self.forced = policy, None    # forced: what the policy reads back whatever is set (another's)
        self.names, self.serial = {}, 100
        self.add("C:\\Data", folder=True)
        self.add(PLACE, folder=True)
        self.facts_of = {"type": wp.DRIVE_FIXED, "fs": "NTFS", "flags": wp.PERSISTENT_ACLS,
                         "device": "\\Device\\HarddiskVolume3",
                         "volume": "\\\\?\\Volume{00000000-0000-0000-0000-000000000001}\\", "short": None,
                         "long": None}
        self.log_events, self.log_fail = {}, None   # rid -> its text
        self.asked, self.sets, self.policy_sets, self.held, self.released = [], [], [], [], []
        self.owner, self.dacl, self.refuse, self.inside, self.on_hold, self.stuck = (
            sid("S-1-5-18"), CLOSED, {}, {}, None, None)
        self.on_set = None   # a stand-in for what the system does to the list as it sets it
        self.clears, self.audit_holds, self.looked, self.on_look = [], False, [], None

    def add(self, path, folder=False, attributes=None, sacl=None, control=0):
        self.serial += 1   # each thing made has an identity of its own, as a volume's index gives
        self.names[path.lower()] = {"attributes": attributes if attributes is not None else (
            wp.DIRECTORY if folder else 0x20), "ident": (7, self.serial), "control": control, "sacl": sacl}
        return self.names[path.lower()]

    def _refused(self, what):
        if what in self.refuse:
            raise self.refuse[what]

    def audit_policy(self):
        self._refused("audit_policy")
        return self.policy if self.forced is None else self.forced

    def set_audit_policy(self, value):
        self.policy_sets.append(value)
        self._refused("set_audit_policy")
        if value == 0:          # POLICY_AUDIT_EVENT_UNCHANGED
            return
        self.policy = 0 if value & wp.NONE else value & 3

    def _name(self, path):
        got = self.names.get(path.lower())
        if got is None:
            raise FileNotFoundError(2, "not there")
        return got

    def hold(self, path):
        self._refused("hold")
        self.held.append(path)
        if self.on_hold is not None:   # just before it opens the path
            self.on_hold(len(self.held))
        got = self._name(path)
        if self.audit_holds and self.audit_policy() & wp.SUCCESS and {wp.ACE_FOLDER, wp.ACE_FILE} & set(
                wp.own_entries(wp.entries(got["sacl"])[1])):   # P4.2c: the hold asks FILE_READ_DATA, audited
            self.happen(max(self.log_events, default=0) + 1, name=path, pid=self.pid(), mask=0x1,
                        image="C:\\Program Files\\Raqib2\\python.exe")
        return got

    def look(self, path):   # F-2 (P4.2d): a round's look, asking no right the system weighs: it refuses nobody
        self._refused("look")
        got = self._name(path)
        self.looked.append(path)
        if self.on_look is not None:
            self.on_look(len(self.looked))
        return got

    def release(self, handle):
        self.released.append(handle)

    def held_ident(self, handle):
        return handle["attributes"], handle["ident"]

    def held_list(self, handle):
        self._refused("held_list")
        return handle["control"], handle["sacl"]

    def set_held_list(self, handle, data, protect):
        self._refused("set_held_list")
        if data is not None:
            wp.entries(data)
        self.sets.append((handle["ident"], None if data is None else bytes(data), protect))
        handle["sacl"] = None if data is None else bytes(data)
        handle["control"] = handle["control"] & ~wp.SE_SACL_PROTECTED | (
            wp.SE_SACL_PROTECTED if protect or data is None else 0)   # NULL: none, the mark set (read, P4.2b)
        if self.on_set is not None:
            self.on_set(handle)

    def clear_held_list(self, handle, protect):
        self._refused("clear_held_list")
        self.clears.append((handle["ident"], protect))
        handle["sacl"] = None
        handle["control"] = handle["control"] & ~wp.SE_SACL_PROTECTED | (wp.SE_SACL_PROTECTED if protect else 0)

    def count(self, path, most):
        return self.inside.get(path.lower(), 0)

    def attributes(self, path):
        return self._name(path)["attributes"]

    def ident(self, path):
        got = self._name(path)
        return got["attributes"], got["ident"]

    def facts(self, path):
        self._refused("facts")
        return dict(self.facts_of)

    def secured(self, path, folder, most=0):
        st = os.lstat(path)
        data = None
        if not folder and not os.path.isdir(path):
            with open(path, "rb") as handle:
                data = handle.read(most)
        return {"attributes": wp.DIRECTORY if os.path.isdir(path) else 0x20, "owner": self.owner, "list": self.dacl,
                "data": data, "size": st.st_size}

    def own_sid(self):
        return "S-1-5-18"

    def log(self, args, timeout):
        self.asked.append(tuple(args))
        assert all(isinstance(a, str) for a in args) and not any("Data" in a or "\\" in a for a in args)
        if self.log_fail:
            return None, self.log_fail
        rids = sorted(self.log_events)
        if tuple(args) == wp.newest_args():
            return (self.log_events[rids[-1]] if rids else ""), None
        if tuple(args) == wp.oldest_args():
            return (self.log_events[rids[0]] if rids else ""), None
        m = re.search(r"EventRecordID>([0-9]+) and EventRecordID<=([0-9]+)\)( or EventRecordID=([0-9]+))?", args[2])
        cap = int(args[3][3:])
        lo, hi, mark = int(m.group(1)), int(m.group(2)), int(m.group(4)) if m.group(4) else None
        got = [self.log_events[r] for r in rids if (lo < r <= hi and (r == lo or re.search(
            r"<EventID>(4663|1101|1102|1104|1108|4612)<", self.log_events[r]))) or r == mark][:cap]
        return "".join(got), None

    def happen(self, rid, **kw):
        self.log_events[rid] = event_xml(rid, **kw)

    def other(self, rid, when=WHEN):   # an event of another kind: in the log, not of the question
        self.log_events[rid] = event_xml(rid, eid=4624, when=when)

    def close(self, why):
        return []

    @staticmethod
    def pid():
        return 4242

    @staticmethod
    def wall():
        return WALL0

    @staticmethod
    def mono():
        return 1000.0


def places_file(folder, places=(("contracts", PLACE),)):
    path = Path(folder) / protected.PLACES_NAME
    path.write_text(json.dumps({"v": 1, "places": [{"label": l, "path": p} for l, p in places]}), encoding="utf-8")
    return path


def feed(tmp_path, system=None, places=(("contracts", PLACE),)):
    system = system or FakeSystem()
    path = places_file(tmp_path, places) if places is not None else Path(tmp_path) / protected.PLACES_NAME
    return wp.Feed(str(path), system=system), system, path


def sub(tmp_path, name):
    (tmp_path / name).mkdir()
    return tmp_path / name


def ours_in(system, path=PLACE, ours=wp.ACE_FOLDER):
    return wp.own_entries(wp.entries(system.names[path.lower()]["sacl"])[1]).count(ours)


def state(folder):
    return json.loads((Path(folder) / wp.STATE_NAME).read_text(encoding="ascii"))


def why_of(got, label="contracts"):
    return next(p for p in got["places"] if p["label"] == label)


# --- the form: one places file, its paths whole paths of Windows ---------------------------------------------------

def test_e2_the_places_file_is_one_form_its_paths_whole_paths_of_windows_written_plainly():
    good = ["C:\\Data\\Contracts", "d:\\x", "\\\\server.example\\share\\folder", "C:\\a b\\c.d",
            "C:\\WindowsApps", "C:\\Data\\Windows"]
    for path in good:
        assert protected.windows_path_problem(path) is None, path
    for path, said in (("C:\\", protected.NOT_A_ROOT), ("\\\\server.example\\share", protected.NOT_A_ROOT),
                       ("C:\\Windows", protected.NOT_THE_SYSTEM), ("d:\\WINDOWS\\System32", protected.NOT_THE_SYSTEM),
                       ("C:\\Data\\\udcff", protected.PATH_TEXT)):   # P4.3b (G-7, G-8): on any system
        assert protected.windows_path_problem(path) == said, path
    for path in ("/srv/x", "C:/Data", "C:\\Data\\", "C:\\Data\\\\x", "C:\\Data\\..\\x", "C:\\a\\.", "Data\\x",
                 "\\\\?\\C:\\x", "\\\\.\\C:\\x", "\\\\server", "C:\\a:b", "C:\\a\\b.", "C:\\a\\b ", "C:\\a*",
                 "C:\\a\x01", "", None, "C:\\" + "a" * 5000):
        assert protected.windows_path_problem(path) is not None, path
    doc = {"v": 1, "places": [{"label": "a", "path": "C:\\Data"}, {"label": "b", "path": "c:\\data"}]}
    assert protected.judge_places(doc, protected.WINDOWS) == (None, "place 2: a label or a path named twice")
    assert protected.judge_places(doc)[1].startswith("place 1: a path is a whole path of Linux")   # Linux's as before
    doc["places"].pop()
    assert protected.judge_places(doc, protected.WINDOWS) == ([{"label": "a", "path": "C:\\Data", "names_leave": False}],
                                                              None)


# --- SIDs and lists -------------------------------------------------------------------------------------------

def test_sids_and_lists_are_read_and_made_byte_for_byte():
    assert wp.sid_text(wp.EVERYONE) == "S-1-1-0" and wp.sid_text(sid("S-1-5-32-544")) == "S-1-5-32-544"
    for bad in (b"", b"\x01\x05" + b"\x00" * 6, b"\x02\x00" + b"\x00" * 6):
        with pytest.raises(ValueError):
            wp.sid_text(bad)
    assert wp.ACE_FOLDER == bytes.fromhex("0243140047000100") + wp.EVERYONE   # audit, OI|CI|success, 0x10047
    assert wp.ACE_FILE[:4] == bytes.fromhex("02401400") and wp.REACHES == 0x10047
    other = ace(2, 0x40, 0x1, "S-1-5-32-545")
    inherited = ace(2, 0x40 | wp.INHERITED, 0x2, "S-1-1-0")
    data = wp.acl(2, [other, inherited])
    rev, aces = wp.entries(data)
    assert rev == 2 and aces == [other, inherited] and wp.inherited_entries(aces) == [inherited]
    mine = wp.with_ours(data, wp.ACE_FOLDER)
    assert wp.entries(mine)[1] == [other, wp.ACE_FOLDER, inherited]   # after its own, before the inherited
    assert wp.entries(wp.with_ours(None, wp.ACE_FOLDER))[1] == [wp.ACE_FOLDER]
    back, found = wp.without_ours(mine, wp.ACE_FOLDER)
    assert found and back == data
    assert wp.without_ours(data, wp.ACE_FOLDER) == (data, False)
    twice = wp.acl(2, [wp.ACE_FOLDER, other, wp.ACE_FOLDER])
    assert wp.entries(wp.without_ours(twice, wp.ACE_FOLDER)[0])[1] == [wp.ACE_FOLDER, other]   # the last alone
    for bad in (b"\x02\x00", wp.acl(2, [other])[:-4], struct.pack("<BBHHH", 2, 0, 8, 1, 0)):
        with pytest.raises(ValueError):
            wp.entries(bad)
    # C-5: the whole list read back - its own entries, those from above, its protection
    assert wp.read_back(0, data, 0, mine, wp.ACE_FOLDER, True) is None
    assert "own entries" in wp.read_back(0, data, 0, wp.acl(2, [wp.ACE_FOLDER, inherited]), wp.ACE_FOLDER, True)
    assert "from above" in wp.read_back(0, data, 0, wp.acl(2, [other, wp.ACE_FOLDER]), wp.ACE_FOLDER, True)
    assert "protection" in wp.read_back(0, data, wp.SE_SACL_PROTECTED, mine, wp.ACE_FOLDER, True)
    assert wp.read_back(0, None, 0, None, wp.ACE_FOLDER, True) == "read back, the place holds no list"


def test_a6_on_windows_the_file_and_its_folder_are_the_watch_users_own_alone():
    mine = "S-1-5-21-1000000001-1000000002-1000000003-1001"   # the made-up one (tools/gate.py)
    assert wp.list_problem(sid("S-1-5-18"), CLOSED, mine, "it") is None
    assert wp.list_problem(sid(mine), CLOSED, mine, "it") is None
    said = wp.list_problem(sid("S-1-5-32-545"), CLOSED, mine, "it")
    assert said == "it is not the watch's user's own (its owner is the ordinary users (S-1-5-32-545))"
    assert "an account of this machine or its domain" in wp.list_problem(sid("S-1-5-80-1-2"), CLOSED, mine, "x")
    assert wp.list_problem(sid("S-1-5-18"), None, mine, "it") == "it has no access list: anyone may write it"
    users = wp.acl(2, [ace(0, 0x3, 0x1301BF, "S-1-5-32-545")])
    assert wp.list_problem(sid("S-1-5-18"), users, mine, "its folder") == (
        "its folder may be written by others than its owner (the ordinary users (S-1-5-32-545))")
    read_only = wp.acl(2, [ace(0, 0x3, 0x1200A9, "S-1-5-32-545"), ace(0, 0xB, 0x1F01FF, "S-1-1-0"),
                           ace(1, 0, 0x1F01FF, "S-1-1-0"), ace(0, 0, 0x1F01FF, "S-1-3-0"),
                           ace(0, 0, 0x1F01FF, "S-1-3-4")])   # read; inherit-only; a deny; CO; OW
    assert wp.list_problem(sid("S-1-5-18"), read_only, mine, "it") is None
    generic = wp.acl(2, [ace(0, 0, 0x40000000, "S-1-5-11")])
    assert "authenticated users" in wp.list_problem(sid("S-1-5-18"), generic, mine, "it")
    odd = wp.acl(2, [struct.pack("<BBHI", 5, 0, 12, 0x1) + b"\x00" * 4])
    assert "a kind not judged here (type 0x5)" in wp.list_problem(sid("S-1-5-18"), odd, mine, "it")


def test_a6_a_places_file_another_may_write_is_a_hole_and_nothing_of_it_is_used(tmp_path):
    f, system, _ = feed(tmp_path)
    system.dacl = wp.acl(2, [ace(0, 0x3, 0x1301BF, "S-1-5-32-545")])
    got = f.round()
    assert got["places"] == [] and "may be written by others than its owner" in got["file"] and system.sets == []
    f, system, path = feed(sub(tmp_path, "b"))
    path.write_text('{"v": 1, "places": [{"label": "x", "path": "/srv/x"}]}', encoding="utf-8")
    got = f.round()
    assert got["file"].startswith("place 1: a path is a whole path of Windows") and system.sets == []


# --- names (decision 7, A-8, C-7) ---------------------------------------------------------------------------------

def test_a8_a_name_is_matched_to_a_place_as_windows_names_it_and_said_where_not():
    place = {"label": "contracts", "prefixes": [wp.plain(p).lower() for p in (
        PLACE, "C:\\Data\\CONTRA~1", "\\Device\\HarddiskVolume3\\Data\\Contracts",
        "\\\\?\\Volume{00000000-0000-0000-0000-000000000001}\\Data\\Contracts")]}
    for name, rest in ((PLACE, ""), ("c:\\data\\contracts\\Offer.pdf", "\\Offer.pdf"), ("C:/Data/Contracts/a", "\\a"),
                       ("\\\\?\\C:\\Data\\Contracts\\a", "\\a"), ("\\??\\C:\\Data\\Contracts\\a", "\\a"),
                       ("C:\\Data\\CONTRA~1\\a", "\\a"), ("\\Device\\HarddiskVolume3\\Data\\Contracts\\b", "\\b"),
                       ("\\\\?\\Volume{00000000-0000-0000-0000-000000000001}\\Data\\Contracts\\c", "\\c"),
                       ("C:\\Data\\Contracts:hidden", ":hidden")):
        assert wp.matched(name, [place]) == (place, rest), name
    for name in ("C:\\Data\\Contracts2\\a", "C:\\Data", "D:\\Data\\Contracts\\a", "C:\\Data\\CONTRA~2\\a",
                 "C:\\DATA~1\\Contracts\\a"):   # another; above; another drive; a mixed short name: not matched
        assert wp.matched(name, [place]) is None, name
    assert wp.plain("\\\\?\\UNC\\server.example\\share\\x") == "\\\\server.example\\share\\x"


def test_c7_places_are_held_apart_in_every_form_of_their_names_and_a_substituted_drive_is_not_protected(tmp_path):
    system = FakeSystem(wp.SUCCESS)
    system.add("C:\\Data\\CONTRA~1", folder=True)
    system.add("C:\\Data\\Contracts\\Inner", folder=True)
    facts = dict(system.facts_of)

    def facts_of(path):
        out = dict(facts)
        if path.lower() == "c:\\data\\contra~1":
            out.update(long=PLACE)
        return out
    system.facts = facts_of
    f, _, _ = feed(tmp_path, system, (("short", "C:\\Data\\CONTRA~1"), ("inner", "C:\\Data\\Contracts\\Inner")))
    got = f.round()
    assert why_of(got, "short")["state"] == "watched"
    assert why_of(got, "inner")["why"] == protected.OVERLAP % "short"   # inside the short name's long form
    system = FakeSystem(wp.SUCCESS)
    system.facts_of["device"] = "\\??\\D:\\Elsewhere"
    f, _, _ = feed(sub(tmp_path, "b"), system)
    assert f.round()["places"][0]["why"] == wp.STANDS_FOR % "a substituted drive" and system.sets == []


def test_e3_the_events_are_read_as_the_system_writes_them():
    text = event_xml(12, name="C:\\Data\\Contracts\\a&b.txt", pid=0x1F30, mask=0x10006)
    chunk = wp.EVENT.search(text).group(0)
    assert wp.event_fields(chunk) == {"ObjectName": "C:\\Data\\Contracts\\a&b.txt"}
    got = wp.event_fields(chunk, ("ProcessId", "AccessMask", "ResourceAttributes"))
    assert got == {"ProcessId": "0x1f30", "AccessMask": "0x10006", "ResourceAttributes": ""}
    # P4.4 (ADR-0014 C-9): the one vocabulary of both systems, by the kind of the thing the event names
    assert wp.done_of(0x10006, "file") == ["written", "removed or renamed away"] and wp.done_of(0x20000) == ["accessed"]
    assert wp.done_of(0x10006, "folder") == ["a file made or renamed into it", "a folder made or renamed into it",
                                             "removed or renamed away"]
    assert wp.done_of(0x10006) == ["written or a file made or renamed into it",
                                   "written or a folder made or renamed into it", "removed or renamed away"]
    assert wp.done_of(0x41, "folder") == ["read", "an entry removed or renamed out of it"]
    assert wp.done_of(0x41, "file") == ["read"] and wp.done_of(0x40, "file") == ["accessed"]
    for kind in ("file", "folder", wp.EITHER):   # every word of either system's is of the one vocabulary
        assert all(word in protected.VOCABULARY for _bit, word in wp.WIN_DONE[kind])
    assert wp.record_of(text) == (12, None) and wp.record_of("") == (None, None)
    assert wp.record_time(text) == (12, WHEN, None) and wp.record_time("") == (None, None, None)
    assert wp.record_of("<!-- none -->\r\n") == (None, None) and wp.record_of("Access is denied.")[1].startswith(
        "wevtutil's answer holds no event")
    assert wp.logged(WHEN) == pytest.approx(protected._wall("2026-11-02T09:20:01Z") + 0.1234567)
    ids = "EventID=4663 or EventID=1101 or EventID=1102 or EventID=1104 or EventID=1108 or EventID=4612"
    assert wp.events_args(5, 9, 10) == ("qe", "Security", "/q:*[System[((%s) and EventRecordID>5 and EventRecordID<=9)"
                                        " or EventRecordID=5]]" % ids, "/c:11", "/f:xml")   # the mark apart
    assert wp.events_args(0, 9, 10)[2] == "/q:*[System[((%s) and EventRecordID>0 and EventRecordID<=9)]]" % ids


# --- E1, E2, C-1, C-3, C-5: the audit turned on, the entry set through a held handle, both taken back ---------------

def test_e1_e2_c1_the_entry_is_set_and_read_back_through_one_held_handle_and_both_are_taken_back(tmp_path):
    system = FakeSystem(policy=wp.FAILURE)
    other = ace(2, 0x40, 0x1, "S-1-5-32-545")
    system.names[PLACE.lower()]["sacl"] = wp.acl(2, [other, FROM_ABOVE])
    system.happen(10, name="C:\\x")
    f, _, _ = feed(tmp_path, system)
    got = f.round()
    assert got["places"] == [{"label": "contracts", "state": "watched", "why": None}] and got["changed"]
    assert system.policy_sets == [wp.SUCCESS | wp.FAILURE]   # success turned on, failure left as it was
    assert system.looked == [PLACE] and system.held == [PLACE] and len(system.released) == 2   # F-2: judged by a look,
    #                                                                     then held to be set and read back
    assert wp.HELD_SAID % ("contracts", "setting") in got["said"]   # the moment the hold may refuse, said
    assert wp.entries(system.names[PLACE.lower()]["sacl"])[1] == [other, wp.ACE_FOLDER, FROM_ABOVE]
    assert [s[2] for s in system.sets] == [False]   # its protection as it was
    doc = state(tmp_path)
    assert doc["audit"] == {"before": wp.FAILURE, "set": wp.SUCCESS | wp.FAILURE, "at": protected.stamp(WALL0)}
    assert [(e["path"], e["ident"], e["absent"], e["left"]) for e in doc["entries"]] == [
        (PLACE, list(system.names[PLACE.lower()]["ident"]), False, None)]
    said = f.close()
    assert wp.entries(system.names[PLACE.lower()]["sacl"])[1] == [other, FROM_ABOVE]   # as before, the rest in place
    assert system.policy == wp.FAILURE and system.policy_sets[-1] == wp.FAILURE   # success off, failure as it is
    assert any('entry on the protected place "contracts" removed' in s for s in said) and f.close_holes == []
    assert wp.HELD_SAID % ("contracts", "taking back") in said and system.held == [PLACE, PLACE]
    assert state(tmp_path) == {"v": 4, "audit": None, "audits_left": [], "entries": []}
    assert system.names[PLACE.lower()]["control"] == 0 and system.clears == []   # its mark as found; a list: kept


def test_c8_the_value_that_turns_the_audit_off_is_none_never_the_value_that_leaves_it_alone(tmp_path):
    system = FakeSystem(policy=0)
    f, _, _ = feed(tmp_path, system)
    f.round()
    f.close()
    assert system.policy_sets == [wp.SUCCESS, wp.NONE] and system.policy == 0   # 0 would leave it on: never passed


def test_c5_a_folder_that_had_no_list_is_left_with_none_and_the_list_is_judged_before_the_audit_is_turned_on(
        tmp_path):
    for n, mark in enumerate((0, wp.SE_SACL_PROTECTED)):   # P4.2c: none, its mark of protection clear and set
        system = FakeSystem(policy=0)
        system.names[PLACE.lower()]["control"] = mark
        f, _, _ = feed(sub(tmp_path, "m%d" % n), system)
        f.round()
        kept = state(tmp_path / ("m%d" % n))["entries"][0]
        f.close()
        place = system.names[PLACE.lower()]
        assert place["sacl"] is None and place["control"] == mark, (mark, place)   # none, the mark as it was found
        assert kept.get("protected") is bool(mark)   # the mark found, kept in the record before the entry is set
        assert all(data is not None and protect is bool(mark) for _, data, protect in system.sets)   # never NULL
        assert system.sets[-1][1] == wp.acl(2, []) and system.clears == [(place["ident"], bool(mark))]
        assert f.close_holes == [] and state(tmp_path / ("m%d" % n))["entries"] == []
    system = FakeSystem(policy=wp.SUCCESS)
    system.names[PLACE.lower()]["sacl"] = wp.acl(2, [struct.pack("<BBHI", 0x11, 0, 20, 1) + wp.EVERYONE])
    f, _, _ = feed(sub(tmp_path, "b"), system)
    assert f.round()["places"][0]["why"] == wp.OTHER_KIND % 0x11
    assert system.policy_sets == [] and system.sets == []   # judged first: the audit not turned on for nothing


def test_c5_p42c_the_mark_of_protection_is_left_as_found_read_back_and_set_back_at_the_next_trying(tmp_path):
    other = ace(2, 0x40, 0x1, "S-1-5-32-545")
    for n, mark in enumerate((0, wp.SE_SACL_PROTECTED)):   # a place that had a list: the list and its mark as found
        system = FakeSystem(policy=wp.SUCCESS)
        system.names[PLACE.lower()].update(sacl=wp.acl(2, [other]), control=mark)
        f, _, _ = feed(sub(tmp_path, "h%d" % n), system)
        f.round()
        f.close()
        place = system.names[PLACE.lower()]
        assert place["sacl"] == wp.acl(2, [other]) and place["control"] == mark and system.clears == []
        assert [protect for _, _, protect in system.sets] == [bool(mark)] * 2 and f.close_holes == []
    # none could not be set back: the entry is off, the record kept and said; the next watch sets none back
    system = FakeSystem(policy=wp.SUCCESS)
    f, _, _ = feed(sub(tmp_path, "c"), system)
    f.round()
    system.refuse["clear_held_list"] = wp.Fault("SetKernelObjectSecurity", 5)
    f.close()
    place = system.names[PLACE.lower()]
    assert place["sacl"] == wp.acl(2, []) and ours_in(system) == 0   # the entry taken off; an empty list left
    assert any("is not taken back" in h and "SetKernelObjectSecurity" in h for h in f.close_holes)
    assert state(tmp_path / "c")["entries"][0]["left"]
    del system.refuse["clear_held_list"]
    places_file(tmp_path / "c", ())
    g = wp.Feed(str(tmp_path / "c" / protected.PLACES_NAME), system=system)
    got = g.round()
    assert any("was already gone" in s for s in got["said"]) and place["sacl"] is None and place["control"] == 0
    assert state(tmp_path / "c")["entries"] == [] and len(system.clears) == 1   # the one refused: not recorded
    g.close()
    # a system that leaves the mark otherwise than asked: read back, said, kept, and set back at the next trying
    system = FakeSystem(policy=wp.SUCCESS)
    system.names[PLACE.lower()]["sacl"] = wp.acl(2, [other])
    f, _, _ = feed(sub(tmp_path, "w"), system)
    f.round()

    def marked(handle):   # the taking back: the mark left set where it was clear
        if len(system.sets) == 2:
            handle["control"] |= wp.SE_SACL_PROTECTED
    system.on_set = marked
    f.close()
    place = system.names[PLACE.lower()]
    assert any("is not taken back" in h and "protection is not as it was" in h for h in f.close_holes)
    assert ours_in(system) == 0 and place["control"] == wp.SE_SACL_PROTECTED and state(tmp_path / "w")["entries"]
    places_file(tmp_path / "w", ())
    g = wp.Feed(str(tmp_path / "w" / protected.PLACES_NAME), system=system)
    got = g.round()
    assert place["sacl"] == wp.acl(2, [other]) and place["control"] == 0 and system.sets[-1][2] is False
    assert state(tmp_path / "w")["entries"] == [] and any("was already gone" in s for s in got["said"])
    g.close()
    system = FakeSystem(policy=wp.SUCCESS)   # a place that had no list, the mark left set by the empty list: set back
    f, _, _ = feed(sub(tmp_path, "e"), system)
    f.round()
    system.on_set = marked
    f.close()
    place = system.names[PLACE.lower()]
    assert place["sacl"] is None and place["control"] == 0 and f.close_holes == [] and system.clears[-1][1] is False


def test_c5_p42c_the_old_taking_back_by_no_list_is_caught_by_the_mark_kept_as_windows_keeps_it(tmp_path):
    """P4.2b took the entry back from a place that had no list by giving SetSecurityInfo none (NULL): the fake, as
    Windows, leaves none and the mark set; a feed that did so would leave the mark changed - the line asks it not."""
    system = FakeSystem(policy=wp.SUCCESS)
    handle = system.hold(PLACE)
    system.set_held_list(handle, wp.with_ours(None, wp.ACE_FOLDER), False)
    system.set_held_list(handle, None, False)   # what P4.2b's taking back asked
    assert handle["sacl"] is None and handle["control"] == wp.SE_SACL_PROTECTED   # read on GitHub's Windows
    system.clear_held_list(handle, False)   # what P4.2c's asks
    assert handle["sacl"] is None and handle["control"] == 0
    with pytest.raises(ValueError):
        wp.System.set_held_list(object(), 1, None, False)   # the real System never gives SetSecurityInfo none


def test_e1_p42c_the_holds_own_read_is_the_watchs_own_never_a_reach_and_floods_nothing(tmp_path):
    system = FakeSystem(policy=wp.SUCCESS)
    system.audit_holds = True   # the hold's FILE_READ_DATA told by the watch's entry, where the entry is on
    system.add("C:\\Data\\Other", folder=True)
    f, _, path = feed(tmp_path, system, (("contracts", PLACE), ("other", "C:\\Data\\Other")))
    got = f.round()
    assert [p["state"] for p in got["places"]] == ["watched", "watched"]
    for _ in range(5):   # F-2 (P4.2d): a round only looks - nothing asked that the entry tells, nothing refused
        got = f.round()
        assert got["reaches"] == [] and got["holes"] == [] and system.log_events == {}
    path.write_text(json.dumps({"v": 1, "places": [{"label": "contracts", "path": PLACE}]}), encoding="utf-8")
    got = f.round()   # "other" no longer named: its entry taken back through the hold, which its entry tells
    assert len(system.log_events) == 1 and wp.HELD_SAID % ("other", "taking back") in got["said"]
    got = f.round()   # of a place no longer named: read no further; never a reach
    assert got["reaches"] == [] and f.counts["others"] == 1 and f.counts["named"] == 0
    assert all("<Data Name='ProcessId'>0x%x</Data>" % system.pid() in t for t in system.log_events.values())
    system.happen(max(system.log_events) + 1, name=PLACE + "\\offer.pdf", pid=0x5F, mask=0x1)
    got = f.round()
    assert [(r["pid"], r["done"]) for r in got["reaches"]] == [(95, ["read"])]   # another's: told as ever
    f.close()
    assert wp.HOLD_ACCESS == 0x01000000 | 0x20000 | 0x80 | 0x1 and wp.HOLD_SHARE == 0x1 | 0x2
    assert not wp.HOLD_ACCESS & (0x2 | 0x4 | 0x10000 | 0x40000 | 0x80000)   # no write, no delete, no owner, no list
    assert not wp.HOLD_SHARE & 0x4   # no FILE_SHARE_DELETE: a rename or a removal of the place refused while held


def test_f2_a_round_only_looks_and_the_hold_the_system_weighs_is_taken_at_a_setting_and_a_taking_back_alone(
        tmp_path):
    system = FakeSystem(policy=wp.SUCCESS)
    f, _, path = feed(tmp_path, system)
    got = f.round()
    assert got["places"][0]["state"] == "watched" and system.held == [PLACE] and system.looked == [PLACE]
    for n in range(6):
        got = f.round()
        assert got["places"][0]["state"] == "watched" and not any("was held" in t for t in got["said"])
    assert system.held == [PLACE] and system.looked == [PLACE] * 7   # six rounds: six looks, no hold
    path.write_text(json.dumps({"v": 1, "places": []}), encoding="utf-8")
    got = f.round()   # its taking back: a look to find the very place, then the hold
    assert system.held == [PLACE, PLACE] and system.looked == [PLACE] * 8
    assert got["said"].count(wp.HELD_SAID % ("contracts", "taking back")) == 1
    # a record whose path names another: looked at, never held
    system = FakeSystem(policy=wp.SUCCESS)
    f, _, _ = feed(sub(tmp_path, "b"), system)
    f.round()
    system.add(PLACE, folder=True)   # another folder at the path now
    places_file(tmp_path / "b", ())
    g = wp.Feed(str(tmp_path / "b" / protected.PLACES_NAME), system=system)
    got = g.round()
    assert system.held == [PLACE] and any("another folder or file stands at its path" in h[2] for h in got["holes"])
    assert not any("was held" in t for t in got["said"])
    g.close()
    # the code: a round's look (Feed._hold) asks the system's look alone; the hold is asked at a setting
    # (Feed._protect) and a taking back (Feed._remove), nowhere else
    tree = ast.parse((ROOT / "raqib" / "winprotected.py").read_text(encoding="ascii"))
    feed_class = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == "Feed")
    asks = {}
    for fn in feed_class.body:
        if isinstance(fn, ast.FunctionDef):
            for n in ast.walk(fn):
                if isinstance(n, ast.Attribute) and n.attr in ("hold", "look") and isinstance(n.value, ast.Attribute) \
                        and n.value.attr == "system":
                    asks.setdefault(n.attr, set()).add(fn.name)
    assert asks == {"hold": {"_protect", "_remove"}, "look": {"_protect", "_hold", "_remove"}}


def test_f3_a_list_is_set_back_only_where_it_is_still_as_the_watch_left_it_else_left_and_said(tmp_path):
    other = ace(2, 0x40, 0x1, "S-1-5-32-545")
    theirs = ace(2, 0x40, 0x2, "S-1-5-32-544")

    def marked(handle):   # the taking back: the mark left set where it was clear
        if len(system.sets) == 2:
            handle["control"] |= wp.SE_SACL_PROTECTED
    # a list whose mark was left wrong, changed by another before the next trying: left as it is, said
    system = FakeSystem(policy=wp.SUCCESS)
    system.names[PLACE.lower()]["sacl"] = wp.acl(2, [other])
    f, _, _ = feed(tmp_path, system)
    f.round()
    system.on_set = marked
    f.close()
    kept = state(tmp_path)["entries"][0]
    place = system.names[PLACE.lower()]
    assert kept["as_left"] == {"list": wp.list_digest(place["sacl"]), "protected": True}
    place["sacl"] = wp.acl(2, [other, theirs])   # another's entry put on it since
    places_file(tmp_path, ())
    g = wp.Feed(str(tmp_path / protected.PLACES_NAME), system=system)
    got = g.round()
    assert place["sacl"] == wp.acl(2, [other, theirs]) and place["control"] == wp.SE_SACL_PROTECTED   # left
    assert len(system.sets) == 2 and state(tmp_path)["entries"] == []
    left = [h[2] for h in got["holes"] if h[1] == "list left"]
    assert len(left) == 1 and "changed by another since the watch took its entry off" in left[0]
    assert "there, 2 entries (protected True), where it was found there (protected False)" in left[0]
    g.close()
    # a place that had no list, none not set back, another's entry put on the empty list since: left as it is, said
    system = FakeSystem(policy=wp.SUCCESS)
    f, _, _ = feed(sub(tmp_path, "c"), system)
    f.round()
    system.refuse["clear_held_list"] = wp.Fault("SetKernelObjectSecurity", 5)
    f.close()
    place = system.names[PLACE.lower()]
    assert state(tmp_path / "c")["entries"][0]["as_left"] == {"list": wp.list_digest(wp.acl(2, [])),
                                                              "protected": False}
    del system.refuse["clear_held_list"]
    place["sacl"] = wp.acl(2, [theirs])
    places_file(tmp_path / "c", ())
    g = wp.Feed(str(tmp_path / "c" / protected.PLACES_NAME), system=system)
    got = g.round()
    assert place["sacl"] == wp.acl(2, [theirs]) and system.clears == [] and state(tmp_path / "c")["entries"] == []
    assert any(h[1] == "list left" and "where it was found none (protected False)" in h[2] for h in got["holes"])
    g.close()
    # the entry gone before the watch took it off: what is there is another's - as found, let go; else left, said
    for n, (sacl, control, hole) in enumerate(((None, 0, False), (wp.acl(2, []), 0, True),
                                               (None, wp.SE_SACL_PROTECTED, True))):
        system = FakeSystem(policy=wp.SUCCESS)
        f, _, _ = feed(sub(tmp_path, "g%d" % n), system)
        f.round()
        system.names[PLACE.lower()].update(sacl=sacl, control=control)   # another took the entry off
        said = f.close()
        assert system.names[PLACE.lower()]["sacl"] == sacl and system.names[PLACE.lower()]["control"] == control
        assert system.clears == [] and len(system.sets) == 1 and state(tmp_path / ("g%d" % n))["entries"] == []
        assert any("was already gone" in t for t in said)
        assert any("gone before the watch took it off" in h for h in f.close_holes) is hole
    # a place that had no list, given another's entry while the watch's was on: the watch's off, theirs left, said
    system = FakeSystem(policy=wp.SUCCESS)
    f, _, _ = feed(sub(tmp_path, "t"), system)
    f.round()
    place = system.names[PLACE.lower()]
    place["sacl"] = wp.acl(2, [theirs, wp.ACE_FOLDER])
    f.close()
    assert place["sacl"] == wp.acl(2, [theirs]) and place["control"] == 0 and system.clears == []
    assert any("given entries by another" in h for h in f.close_holes)
    assert state(tmp_path / "t")["entries"] == []


def test_c3_the_audit_found_on_is_left_and_a_setting_changed_since_is_not_the_watchs_to_turn_off(tmp_path):
    system = FakeSystem(policy=wp.SUCCESS)
    f, _, _ = feed(tmp_path, system)
    assert f.round()["places"][0]["state"] == "watched" and system.policy_sets == []
    f.close()
    assert system.policy == wp.SUCCESS and system.policy_sets == [] and ours_in(system) == 0
    system = FakeSystem(policy=0)
    f, _, _ = feed(sub(tmp_path, "b"), system)
    f.round()
    system.policy = wp.SUCCESS | wp.FAILURE   # another changed it since the watch set it
    got = f.round()
    assert any("not the 1 the watch set" in s for s in got["said"]) and f.claim is None
    f.close()
    assert system.policy == wp.SUCCESS | wp.FAILURE and system.policy_sets == [wp.SUCCESS]   # left as another set it


def test_c2_an_outcome_not_known_is_read_again_and_what_cannot_be_turned_on_makes_no_place_protected(tmp_path):
    system = FakeSystem(policy=0)
    real = system.set_audit_policy

    def took_then_failed(value):   # the call took effect, and then failed (a handle not given back, say)
        real(value)
        raise wp.Fault("CloseHandle", 6)
    system.set_audit_policy = took_then_failed
    f, _, _ = feed(tmp_path, system)
    got = f.round()
    assert got["places"][0]["state"] == "watched" and f.claim["known"] and state(tmp_path)["audit"]["set"] == 1
    system = FakeSystem(policy=0)
    system.forced = 0   # an organisation's own policy above it: read back off
    f, _, _ = feed(sub(tmp_path, "b"), system)
    got = f.round()
    assert got["places"][0]["state"] == "not protected" and "read back off" in got["places"][0]["why"]
    assert system.sets == [] and f.claim is None
    system = FakeSystem(policy=0)
    system.refuse["set_audit_policy"] = wp.Fault("AdjustTokenPrivileges", 1300, ": the privilege is not held")
    f, _, _ = feed(sub(tmp_path, "c"), system)
    got = f.round()
    assert "could not be turned on" in got["places"][0]["why"] and "1300" in got["places"][0]["why"]
    system = FakeSystem(policy=0)
    reads = {"n": 0}

    def read_fails_after_set():
        reads["n"] += 1
        if reads["n"] == 2:
            raise wp.Fault("AuditQuerySystemPolicy", 5)
        return system.policy
    system.audit_policy = read_fails_after_set
    f, _, _ = feed(sub(tmp_path, "d"), system)
    got = f.round()
    assert got["places"][0]["why"].startswith("whether the audit of the file system was turned on is not known")
    assert f.claim is not None and not f.claim["known"] and state(tmp_path / "d")["audit"]["before"] == 0
    f.places[0]["retry_at"] = 0.0   # tried again at its bounded rate
    got = f.round()   # read again: it took
    assert f.claim["known"] and got["places"][0]["state"] == "watched"


def test_c2_what_could_not_be_undone_is_kept_said_and_tried_again_by_this_watch_and_the_next(tmp_path):
    system = FakeSystem(policy=0)
    f, _, _ = feed(tmp_path, system)
    f.round()
    system.refuse["set_held_list"] = wp.Fault("SetSecurityInfo", 5)
    system.refuse["set_audit_policy"] = wp.Fault("AuditSetSystemPolicy", 5)
    f.close()
    assert any("is not taken back" in h for h in f.close_holes) and any("could not be turned off" in h
                                                                         for h in f.close_holes)
    doc = state(tmp_path)
    assert len(doc["entries"]) == 1 and doc["entries"][0]["left"] and doc["audit"]["before"] == 0
    assert ours_in(system) == 1 and system.policy == wp.SUCCESS
    # the next watch: the entry is its own to take back (held to its identity), the audit never undone (C-3)
    del system.refuse["set_held_list"], system.refuse["set_audit_policy"]
    places_file(tmp_path, ())
    g = wp.Feed(str(tmp_path / protected.PLACES_NAME), system=system)
    asked = len(system.policy_sets)
    got = g.round()
    assert ours_in(system) == 0 and system.policy == wp.SUCCESS and len(system.policy_sets) == asked   # not touched
    assert any("ended without turning it off" in s for s in got["said"])
    doc = state(tmp_path)
    assert doc["entries"] == [] and doc["audit"] is None and doc["audits_left"] == [
        {"before": 0, "set": 1, "at": protected.stamp(WALL0)}]
    g.close()
    h = wp.Feed(str(tmp_path / protected.PLACES_NAME), system=system)
    assert any("ended without turning it off" in s for s in h.round()["said"])   # said at each start
    h.close()
    assert system.policy == wp.SUCCESS and len(state(tmp_path)["audits_left"]) == 1   # kept, never undone


def test_c5_a_dead_watchs_entry_is_removed_only_from_the_very_place_it_was_set_on(tmp_path):
    system = FakeSystem(policy=wp.SUCCESS)
    f, _, _ = feed(tmp_path, system)
    f.round()
    # the watch died; another folder now stands at the path, holding an entry of the same form
    old = system.names[PLACE.lower()]
    new = system.add(PLACE, folder=True, sacl=wp.acl(2, [wp.ACE_FOLDER]))
    assert new["ident"] != old["ident"]
    places_file(tmp_path, ())
    g = wp.Feed(str(tmp_path / protected.PLACES_NAME), system=system)
    got = g.round()
    assert ours_in(system) == 1 and wp.own_entries(wp.entries(old["sacl"])[1]) == [wp.ACE_FOLDER]   # not touched
    assert any(h[1] == "entry left" and "another folder or file stands at its path" in h[2] for h in got["holes"])
    assert state(tmp_path)["entries"][0]["left"].startswith("no longer named: another")
    g.close()


def test_c5_a_list_changed_between_the_two_readings_refuses_the_setting(tmp_path):
    system = FakeSystem(policy=wp.SUCCESS)

    def change(n):
        if n == 1:   # the setting's hold: just before it is set, another writes the list
            system.names[PLACE.lower()]["sacl"] = wp.acl(2, [ace(2, 0x40, 0x1, "S-1-5-32-545")])
    system.on_hold = change
    f, _, _ = feed(tmp_path, system)
    got = f.round()
    assert got["places"][0]["why"] == wp.CHANGED and system.sets == [] and state(tmp_path)["entries"] == []


def test_c5_a_read_back_not_as_asked_is_taken_back_and_said(tmp_path):
    system = FakeSystem(policy=wp.SUCCESS)
    system.names[PLACE.lower()]["sacl"] = wp.acl(2, [FROM_ABOVE])

    def from_above_changed(handle):   # what the system wrote of the list from above is not as it was
        if len(system.sets) == 1:
            handle["sacl"] = wp.acl(2, [wp.ACE_FOLDER])
    system.on_set = from_above_changed
    f, _, _ = feed(tmp_path, system)
    got = f.round()
    assert "the entries that came from above are not those of before" in got["places"][0]["why"]
    assert ours_in(system) == 0 and state(tmp_path)["entries"] == [] and len(system.sets) == 2


def test_c1_the_path_held_to_the_handles_identity_a_place_replaced_is_not_set(tmp_path):
    system = FakeSystem(policy=wp.SUCCESS)

    def swap(n):
        if n == 1:   # a rename just as it is looked at: another folder at the path, the handle on the one before
            system.add(PLACE, folder=True)
    system.on_look = swap
    f, _, _ = feed(tmp_path, system)
    assert f.round()["places"][0]["why"] == wp.MOVED and system.sets == [] and system.held == []
    # F-2: between the look and the setting the place swapped - the setting's hold, held to the look's identity
    system = FakeSystem(policy=wp.SUCCESS)

    def swapped(n):
        if n == 1:
            system.add(PLACE, folder=True)
    system.on_hold = swapped
    f, _, _ = feed(sub(tmp_path, "b"), system)
    assert f.round()["places"][0]["why"] == wp.CHANGED and system.sets == [] and state(tmp_path / "b")["entries"] == []


def test_c6_a_place_past_the_bound_of_what_is_inside_it_is_not_protected(tmp_path):
    system = FakeSystem(policy=0)
    system.inside[PLACE.lower()] = wp.ENTRIES_MAX + 1
    f, _, _ = feed(tmp_path, system)
    got = f.round()
    assert got["places"][0]["why"] == wp.PAST_ENTRIES and system.sets == [] and system.policy_sets == []
    assert "20000" in wp.PAST_ENTRIES


def test_e2_a_place_that_is_a_root_a_share_a_link_not_there_or_holds_what_the_watch_cannot_leave_is_not_protected(
        tmp_path):
    system = FakeSystem(policy=wp.SUCCESS)
    system.add("C:\\Data\\Link", attributes=wp.DIRECTORY | wp.REPARSE)
    system.add("C:\\Data\\Link2", attributes=wp.DIRECTORY | wp.REPARSE)
    system.add("C:\\Data\\Theirs", folder=True, sacl=wp.acl(2, [wp.ACE_FOLDER]))
    system.add(PLACE + "\\Sub", folder=True)
    places = (("share", "\\\\server.example\\share\\x"), ("link", "C:\\Data\\Link"),
              ("under-link", "C:\\Data\\Link2\\x"), ("gone", "C:\\Data\\Gone"), ("theirs", "C:\\Data\\Theirs"),
              ("contracts", PLACE), ("inside", PLACE + "\\Sub"))
    f, _, _ = feed(tmp_path, system, places)
    why = {p["label"]: (p["state"], p["why"]) for p in f.round()["places"]}
    assert why["contracts"] == ("watched", None)
    assert why["share"][1].startswith("it is on a share")   # P4.3b (G-7): a drive's root is refused by the file's form
    f5, _, _ = feed(sub(tmp_path, "e"), system, (("root", "C:\\"), ("x", PLACE)))
    assert f5.round()["file"] == "place 1: " + protected.NOT_A_ROOT and wp.drive_root("C:\\")   # nothing of it used
    assert why["link"][1].startswith("it is a link") and why["under-link"][1].startswith("it is a link")
    assert why["gone"][1] == "not there (ERROR_FILE_NOT_FOUND)" and why["theirs"][1] == wp.NOT_OURS
    assert why["inside"][1] == protected.OVERLAP % "contracts"
    assert [s[0] for s in system.sets] == [system.names[PLACE.lower()]["ident"]]   # nothing set on another
    system.facts_of["type"] = wp.DRIVE_REMOTE
    f2, _, _ = feed(sub(tmp_path, "b"), system, (("x", PLACE),))
    assert f2.round()["places"][0]["why"].startswith("it is on a share")
    system.facts_of.update(type=wp.DRIVE_FIXED, flags=0, fs="FAT32")
    f3, _, _ = feed(sub(tmp_path, "c"), system, (("x", PLACE),))
    assert f3.round()["places"][0]["why"] == wp.NO_LISTS % "FAT32"
    system.facts_of.update(flags=wp.PERSISTENT_ACLS, fs="ReFS")   # G-10 (P4.3b): keeps lists, and is not NTFS
    f4, _, _ = feed(sub(tmp_path, "d"), system, (("x", PLACE),))
    assert f4.round()["places"][0]["why"] == wp.OTHER_FS % "ReFS"
    system.facts_of.update(fs="NTFS")
    f.close()
    assert ours_in(system) == 0 and ours_in(system, "C:\\Data\\Theirs") == 1   # another's entry left as it was


def test_e2_a_place_no_longer_named_is_taken_back_and_one_that_failed_is_tried_again_later(tmp_path):
    system = FakeSystem(policy=wp.SUCCESS)
    system.refuse["set_held_list"] = wp.Fault("SetSecurityInfo", 5)
    f, _, path = feed(tmp_path, system)
    got = f.round()
    assert got["places"][0]["why"].startswith("its audit entry could not be set as asked") and f.records == []
    del system.refuse["set_held_list"]
    assert f.round()["places"][0]["state"] == "not protected"   # tried again only after RETRY_SECONDS
    f.places[0]["retry_at"] = 0.0
    assert f.round()["places"][0]["state"] == "watched" and ours_in(system) == 1
    places_file(tmp_path, (("keys", "C:\\Data"),))
    os.utime(path, (WALL0 + 5, WALL0 + 5))
    got = f.round()
    assert got["changed"] and ours_in(system) == 0 and ours_in(system, "C:\\Data") == 1
    assert any('removed (no longer named)' in s for s in got["said"])
    path.write_text('{"v": 1, "places": []}', encoding="utf-8")
    os.utime(path, (WALL0 + 9, WALL0 + 9))
    got = f.round()
    assert ours_in(system, "C:\\Data") == 0 and got["places"] == [] and system.policy == wp.SUCCESS


# --- E3, C-4: the log read, a reach of each event that names a place ---------------------------------------------

def test_c4_a_place_is_watched_only_once_the_log_is_read_past_its_mark_and_not_while_it_is_not_read(tmp_path):
    system = FakeSystem(policy=wp.SUCCESS)
    system.happen(100, name="C:\\Elsewhere\\x")
    system.log_fail = "wevtutil exited 5 (Access is denied.)"
    f, _, _ = feed(tmp_path, system)
    got = f.round()
    assert got["places"][0]["why"].startswith("the Security log could not be read for the mark") and not system.sets
    system.log_fail = None
    got = f.round()
    assert got["places"][0]["state"] == "watched" and f.mark == 100
    system.log_fail = "wevtutil did not return in 5 s"
    got = f.round()
    assert got["places"][0] == {"label": "contracts", "state": "not protected", "why": wp.LOG_UNREAD % (
        "the Security log could not be read this round (wevtutil did not return in 5 s): a reach of \"contracts\" is"
        " told when it is read again, from record 100")}
    assert f.round()["places"][0]["state"] == "not protected"   # for as long as it stands
    system.log_fail = None
    assert f.round()["places"][0]["state"] == "watched"


def test_e3_the_file_events_since_the_mark_are_reaches_and_those_naming_no_place_are_read_no_further(tmp_path):
    system = FakeSystem(policy=wp.SUCCESS)
    system.happen(100, name="C:\\Elsewhere\\x")   # before the mark: never read
    f, _, _ = feed(tmp_path, system)
    assert f.round()["reaches"] == [] and f.mark == 100
    system.add(PLACE + "\\Sub", folder=True)
    system.add(PLACE + "\\offer.pdf")
    system.happen(101, name=PLACE + "\\offer.pdf", pid=0x5F, mask=0x1)
    system.happen(102, name="C:\\Windows\\Temp\\x", pid=0x5F)
    system.happen(103, name=PLACE, pid=0x5F, mask=0x1, image="C:\\Windows\\System32\\cmd.exe")
    system.happen(104, name=PLACE + "\\Sub\\gone.txt", pid=0x5F, mask=0x10000)
    system.happen(105, name=PLACE + "\\offer.pdf", pid=4242)   # the watch's own
    got = f.round()
    assert [(r["pid"], r["kind"], r["done"]) for r in got["reaches"]] == [
        (95, "file", ["read"]), (95, "folder", ["read"]), (95, "file or folder", ["removed or renamed away"])]
    r = got["reaches"][1]
    assert r["image"] == "cmd" and r["label"] == "contracts" and r["time_from"] == "logged" and r["boot"] is None
    assert r["at"] == protected.stamp(wp.logged(WHEN)) and r["path"] == PLACE
    c = got["counts"]
    assert (c["read"], c["named"], c["others"], c["own"], c["mark"]) == (5, 4, 1, 1, 105)
    assert f.round()["reaches"] == []   # each event once
    assert not any("Contracts" in a or "Data" in a for args in system.asked for a in args)   # numbers alone
    pre = protected.line_pair("host", 1, got["reaches"][0], False, unplaced="x")[0]
    assert pre["input_meta"]["image"] == "node" and pre["input_meta"]["time_from"] == "logged"


def test_a8_a_place_named_through_a_short_name_is_matched_by_its_long_one_too(tmp_path):
    system = FakeSystem(policy=wp.SUCCESS)
    system.add("C:\\Data\\CONTRA~1", folder=True)
    system.facts_of.update(long=PLACE, short="C:\\Data\\CONTRA~1")
    f, _, _ = feed(tmp_path, system, (("contracts", "C:\\Data\\CONTRA~1"),))
    f.round()
    assert f.places[0]["prefixes"][:2] == ["c:\\data\\contra~1", PLACE.lower()]
    system.happen(1, name=PLACE + "\\offer.pdf")
    system.happen(2, name="C:\\Data\\CONTRA~1\\offer.pdf")
    assert [r["path"] for r in f.round()["reaches"]] == [PLACE + "\\offer.pdf", "C:\\Data\\CONTRA~1\\offer.pdf"]


def test_e3_a_read_cut_at_its_bound_goes_on_at_the_next_round_and_at_the_end_is_a_hole(tmp_path, monkeypatch):
    monkeypatch.setattr(wp, "EVENTS_CAP", 2)
    real = wp.events_args
    monkeypatch.setattr(wp, "events_args", lambda a, b, cap=2: real(a, b, cap))
    system = FakeSystem(policy=wp.SUCCESS)
    system.other(1)
    f, _, _ = feed(tmp_path, system)
    f.round()
    for rid in (2, 3, 4):
        system.happen(rid, name=PLACE + "\\%d" % rid)
    assert len(f.round()["reaches"]) == 2 and f.mark == 3 and f.cut_last   # the bound is of events: the mark apart
    assert len(f.round()["reaches"]) == 1 and f.mark == 4 and not f.cut_last
    for rid in (5, 6, 7):
        system.happen(rid, name=PLACE + "\\%d" % rid)
    f.round()
    f.close()
    assert any("held more file events than the last read's bound" in h for h in f.close_holes)


# --- E4, C-7: what cannot be watched, said by the place's label --------------------------------------------------

def test_e4_c7_the_log_turned_over_cleared_refilled_full_or_lost_is_a_hole_by_every_label(tmp_path):
    system = FakeSystem(policy=wp.SUCCESS)
    system.other(50)
    f, _, _ = feed(tmp_path, system)
    f.round()
    system.happen(51, eid=1101)
    system.happen(52, eid=1104)
    system.happen(53, eid=4612)
    system.happen(54, eid=1108)
    holes = f.round()["holes"]
    assert [h[1] for h in holes] == ["log dropped", "log full", "log lost", "log fault"]
    assert all('"contracts"' in h[2] for h in holes)
    for rid in range(55, 62):
        system.other(rid)
    system.log_events = {r: t for r, t in system.log_events.items() if r >= 59}   # 55 to 58 gone before read
    (hole,) = f.round()["holes"]
    assert hole[1] == "log turned" and "records 55 to 58 are gone" in hole[2] and '"contracts"' in hole[2]
    # cleared and filled again past the mark: the mark's own record holds another event
    mark = f.mark
    system.log_events = {r: event_xml(r, eid=4624, when="2026-11-02T10:00:00.0000000Z") for r in range(1, mark + 3)}
    holes = f.round()["holes"]
    assert [h[1] for h in holes] == ["log refilled"] and "now holds another event" in holes[0][2]
    for rid in (f.mark + 1, f.mark + 2):
        system.other(rid)
    system.log_events = {r: t for r, t in system.log_events.items() if r != f.mark}   # the mark's record gone alone
    holes = f.round()["holes"]
    assert [h[1] for h in holes] == ["log refilled"] and "no longer holds the watch's mark" in holes[0][2]
    system.log_events = {3: event_xml(3, eid=4624)}
    (hole,) = f.round()["holes"]
    assert hole[1] == "log cleared" and f.mark == 3


def test_e4_the_audit_turned_off_by_another_and_the_entry_gone_are_said_by_the_label_and_not_fought(tmp_path):
    system = FakeSystem(policy=0)
    f, _, _ = feed(tmp_path, system, (("contracts", PLACE), ("keys", "C:\\Data")))
    assert [p["state"] for p in f.round()["places"]] == ["watched", "not protected"]   # keys holds contracts
    system.policy = 0   # another turned it off
    got = f.round()
    assert got["places"][0] == {"label": "contracts", "state": "not protected", "why": wp.AUDIT_OFF}
    assert [h[1] for h in got["holes"]] == ["audit off"] and f.claim is None
    assert f.round()["holes"] == [] and system.policy_sets == [wp.SUCCESS]   # not turned on again
    system.policy = wp.SUCCESS   # on again, by another: watched again
    assert f.round()["places"][0]["state"] == "watched"
    system.names[PLACE.lower()]["sacl"] = wp.acl(2, [])   # the entry removed by another
    got = f.round()
    assert got["places"][0]["why"] == wp.GONE and f.round()["places"][0]["why"] == wp.GONE   # not set again
    assert len(system.sets) == 1
    f.close()
    assert system.policy == wp.SUCCESS and system.policy_sets == [wp.SUCCESS]   # not the watch's to turn off now


def test_e4_a_place_moved_or_made_again_is_said_kept_and_set_on_what_is_there(tmp_path):
    system = FakeSystem(policy=wp.SUCCESS)
    f, _, _ = feed(tmp_path, system)
    f.round()
    old = system.names[PLACE.lower()]
    system.add(PLACE, folder=True)
    got = f.round()
    assert got["places"][0]["state"] == "watched" and "left" in [h[1] for h in got["holes"]]
    assert ours_in(system) == 1 and wp.own_entries(wp.entries(old["sacl"])[1]) == [wp.ACE_FOLDER]
    assert len(state(tmp_path)["entries"]) == 2   # the one left on what moved is kept, and tried again
    del system.names[PLACE.lower()]
    got = f.round()
    assert got["places"][0]["why"] == "not there (ERROR_FILE_NOT_FOUND)"


def test_c7_a_thread_that_cannot_give_back_what_it_took_on_ends_the_feed(tmp_path):
    system = FakeSystem(policy=wp.SUCCESS)
    f, _, _ = feed(tmp_path, system)
    assert f.round()["places"][0]["state"] == "watched"
    system.stuck = "RevertToSelf failed (error 6)"
    got = f.round()
    assert got["places"][0]["why"] == wp.ENDED % "RevertToSelf failed (error 6)" and f.ended
    held = len(system.held)
    got = f.round()
    assert got["places"][0]["why"].startswith("the watch's feed ended") and len(system.held) == held   # no more calls


def test_e1_no_system_no_privilege_every_place_is_not_protected_and_no_file_makes_no_system(tmp_path):
    made = []
    f = wp.Feed(str(tmp_path / protected.PLACES_NAME), make=lambda: made.append(1) or FakeSystem())
    assert f.round()["places"] == [] and made == []   # nobody named a place: nothing of the system is made
    places_file(tmp_path)

    def refused():
        raise OSError("not Windows")
    f = wp.Feed(str(tmp_path / protected.PLACES_NAME), make=refused)
    got = f.round()
    assert got["file"].startswith("the system's calls could not be made ready (OSError")
    assert f.close() == []
    system = FakeSystem(policy=wp.SUCCESS)
    system.refuse["hold"] = wp.Fault("CreateFileW", 1314, ": the privilege is not held")
    f, _, _ = feed(sub(tmp_path, "b"), system)
    assert f.round()["places"][0]["why"].startswith("it could not be held by one handle") and system.sets == []


def test_c3_state_files_are_of_their_form_or_not_used():
    good = {"v": 4, "audit": {"before": 0, "set": 1, "at": "x"}, "audits_left": [{"before": 0, "set": None,
                                                                                   "at": None}],
            "entries": [{"path": PLACE, "file": False, "label": "c", "ident": [7, 8], "absent": True,
                         "protected": False, "as_left": None, "at": "x", "left": None}]}
    assert wp.state_ok(good)
    record = good["entries"][0]
    assert wp.state_ok({**good, "entries": [{**record, "as_left": {"list": "0" * 64, "protected": True}}]})
    assert wp.state_ok({**good, "entries": [{**record, "as_left": {"list": None, "protected": False}}]})
    without_mark = {k: v for k, v in record.items() if k not in ("protected", "as_left")}   # P4.2b's form
    without_left = {k: v for k, v in record.items() if k != "as_left"}   # P4.2c's form: not kept as left
    for bad in ({**good, "v": 1}, {**good, "v": 2, "entries": [without_mark]},
                {**good, "v": 3, "entries": [without_left]}, {**good, "audit": {"before": 0}},
                {**good, "entries": [{**record, "path": "/srv"}]}, {**good, "entries": [{**record, "protected": 0}]},
                {**good, "entries": [{**record, "as_left": {"list": "x", "protected": True}}]},
                {**good, "entries": [{**record, "as_left": {"list": None}}]},
                {**good, "entries": [{**good["entries"][0], "ident": [7]}]},
                {**good, "entries": [good["entries"][0]] * (wp.RECORDS_MAX + 1)}):
        assert not wp.state_ok(bad), bad


# --- the placing (decision 5) with Windows' start keys -------------------------------------------------------------

def test_e3_a_windows_start_key_is_held_to_the_reachs_time_and_to_the_sample_as_ticks_are():
    at = protected._wall("2026-11-02T09:20:01Z")
    key = (95, "claude", STARTED)
    members = {95: [(key, STARTED, 0, "claude")]}
    assert protected.place(95, at, None, None, members, {}, {}) == (protected.AGENT, key, 0, "claude")
    later = {95: [(key, "2026-11-02T09:30:00.000000Z", 0, "claude")]}
    assert protected.place(95, at, None, None, later, {}, {})[0] == protected.UNKNOWN   # began after the reach
    taken = {95: "2026-11-02T09:20:30.500000Z"}   # the sample: another holds the number now
    assert protected.place(95, at, None, None, members, {}, taken)[0] == protected.UNKNOWN
    assert protected.place(95, at, None, None, members, {}, {95: "2026-11-02T09:00:00.400000Z"})[0] == protected.AGENT
    assert protected.place(77, at, None, None, members, {}, {77: "2026-11-02T08:00:00Z"}) == (
        protected.NOBODY, protected.SAMPLED_WORDS)
    assert protected._wall("2026-11-02T09:00:00.1234567Z") == pytest.approx(protected._wall(
        "2026-11-02T09:00:00Z") + 0.1234567) and protected._wall("boot+5") is None


# --- the watch: the lines, the placing, the two rules, the holes by label ------------------------------------------

class Clock:
    def __init__(self, t=1000.0):
        self.t = t

    def __call__(self):
        return self.t


def started_inventory():
    """The linux fixture's inventory, its trees given starts (C-10: a member with no start known is not believed)."""
    inv = host_fixtures.inventory("linux", CATALOG)
    for c in inv["candidates"]:
        c["started"] = STARTED
        for a in c.get("acts") or ():
            a["started"] = STARTED
    inv["processes"] = [{"pid": 87, "image": "environment-manager", "started": STARTED},
                        {"pid": 95, "image": "claude", "started": STARTED},
                        {"pid": 500, "image": "searchindexer", "started": "2026-11-01T00:00:00.000000Z"}]
    return inv


def watch(tmp_path, system, rounds=4):
    inv = started_inventory()
    clock = Clock()
    notifier = make_notifier(FakeRunner())
    notifier.host = True
    w = host.HostWatch(lambda: json.loads(json.dumps(inv)), CATALOG, RULES, notifier, every=10, out=io.StringIO(),
                       err=io.StringIO(), clock=clock, wall=lambda: WALL0 + clock.t - 1000.0,
                       home=str(tmp_path / "home"), platform="win32", sysmon=lambda: (False, "test: no Sysmon"),
                       protected=host.feed_maker(lambda path: wp.Feed(path, system=system)))
    places_file(w.dir)
    return w, clock


def run(w, clock, n):
    for _ in range(n):
        w.tick(wait=30)
        clock.t += w.every


def records(path):
    return [json.loads(x) for x in Path(path).read_text(encoding="ascii").splitlines()]


def test_e3_e5_under_the_watch_a_windows_reach_is_a_line_placed_judged_by_the_same_two_rules(tmp_path):
    system = FakeSystem(policy=0)
    system.other(1)
    w, clock = watch(tmp_path, system)
    assert isinstance(w.protected, wp.Feed)
    run(w, clock, 1)
    system.happen(w.protected.mark + 1, name=PLACE + "\\offer.pdf", pid=95, mask=0x1)
    system.happen(w.protected.mark + 2, name=PLACE + "\\offer.pdf", pid=7777, mask=0x10000,
                  image="C:\\Windows\\System32\\cmd.exe")
    system.happen(w.protected.mark + 3, name=PLACE + "\\offer.pdf", pid=500)   # nobody's: not kept
    run(w, clock, 2)
    lines = records(w.protected_state["feeds"][TREE].path)
    pre = lines[0]
    assert (pre["source"], pre["tool"], pre["session_id"]) == ("os", "file", "paths-87")
    meta = pre["input_meta"]
    assert meta["label"] == "contracts" and meta["placed"] is True and meta["pid"] == 95 and meta["image"] == "node"
    assert meta["done"] == "read" and meta["kind"] == "file or folder" and meta["time_from"] == "logged"
    (f,) = [f for f in w.source_findings if f["rule_id"] == "PROTECTED-PATH"]
    assert f["severity"] == "high" and '"contracts"' in f["summary"] and "Contracts" not in f["summary"]
    (u,) = [f for f in w.findings if f["rule_id"] == "PROTECTED-PATH-UNPLACED"]
    assert u["pid"] == 7777 and u["label"] == "contracts"
    st = w.protected_state
    assert st["placed"] == 1 and st["unplaced"] == 1 and st["nobody"] == 1
    text, code = w.finish()
    assert code == 1 and wp.Feed.SECTION in text and '"contracts": watched' in text
    assert "the watch's reading: events of the Security log read 3" in text and "answered by the watch's" in text
    assert ours_in(system) == 0 and system.policy == 0   # taken back at the stop
    assert "the audit of the file system turned off again" in text
    state_ = json.loads(Path(w.state_path).read_text(encoding="ascii"))
    assert "Contracts" not in json.dumps(state_["host"]["protected"])


def test_e4_under_the_watch_the_holes_are_said_by_the_label_and_what_the_stop_could_not_undo_too(tmp_path):
    system = FakeSystem(policy=wp.SUCCESS)
    system.other(1)
    w, clock = watch(tmp_path, system)
    run(w, clock, 1)
    system.happen(w.protected.mark + 1, eid=1102)
    system.names[PLACE.lower()]["sacl"] = None   # the entry removed by another
    run(w, clock, 1)
    holes = [h["detail"] for h in w.holes if h["kind"] == host.PROTECTED_HOLE]
    assert any("the log was cleared (event 1102)" in h and '"contracts"' in h for h in holes)
    assert any(h.endswith('the protected place "contracts" is NOT protected: %s' % wp.GONE) for h in holes)
    real = w.protected.round

    def last():   # after the last asking, before the close: an entry the close cannot take back
        got = real()
        system.refuse["held_list"] = wp.Fault("GetSecurityInfo", 5)
        w.protected.records.append({"path": "C:\\Data", "key": "c:\\data", "file": False, "label": "old",
                                    "ident": list(system.names["c:\\data"]["ident"]), "absent": False,
                                    "protected": False, "as_left": None, "at": "x", "left": None,
                                    "retry_at": None})
        return got
    w.protected.round = last
    text, code = w.finish()
    assert code == 3 and any(h["detail"].startswith("at the end: the watch's entry on the protected place \"old\""
                                                    " is not taken back") for h in w.holes)


def test_a1_the_windows_module_names_nothing_of_one_system_at_its_top_and_start_gives_its_feed_on_windows_alone():
    from test_protected import top_reads, EVERY_SYSTEM
    assert top_reads(ROOT / "raqib" / "winprotected.py") <= EVERY_SYSTEM
    text = (ROOT / "raqib" / "winprotected.py").read_text(encoding="ascii")
    assert "\nimport ctypes" not in text and "\nimport msvcrt" not in text and "\nimport winreg" not in text
    tree = ast.parse(text)
    calls = {n.func.attr for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)}
    assert not calls & {"AddAccessAllowedAce", "SetSecurityDescriptorDacl", "SetFileSecurityW",
                        "SetNamedSecurityInfoW", "GetNamedSecurityInfoW", "SetSecurityDescriptorOwner",
                        "SetSecurityDescriptorGroup"}   # C-1: no list read or set by name; no access list, no owner
    kernel = [n for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
              and n.func.attr == "SetKernelObjectSecurity"]
    assert len(kernel) == 1 and isinstance(kernel[0].args[1], ast.Constant) and kernel[0].args[1].value == 0x8
    #                                      P4.2c: none set back by SACL_SECURITY_INFORMATION alone, never another part
    sets = [n for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
            and n.func.attr.startswith("Set") and n.func.attr.endswith("SecurityInfo")]
    assert [n.func.attr for n in sets] == ["SetSecurityInfo"]   # one setting call: its owner, group and access
    assert all(isinstance(a, ast.Constant) and a.value is None for a in sets[0].args[3:6])   # list None: never set
    assert "info = 0x8 | (0x40000000 if protect else 0x10000000)" in text   # the audit list and its protection alone
    assert host.protected_windows.makes_feed and not getattr(host.protected_client, "makes_feed", False)
    with pytest.raises((AttributeError, OSError)):
        wp.System(loader=lambda name: (_ for _ in ()).throw(OSError("no %s here" % name)))


def test_the_log_is_asked_of_the_systems_own_wevtutil_by_a_list_with_a_bounded_wait():
    seen = {}

    class Proc:
        pid, returncode = 4, 0

        def communicate(self, timeout=None):
            seen["timeout"] = timeout
            return event_xml(9).encode("utf-8"), b""

    def popen(args, **kw):
        seen.update(args=args, kw=kw)
        return Proc()
    helpers = os_sysmon.Helpers()
    text, why = wp.run_wevtutil(wp.newest_args(), 2.5, helpers, popen=popen, environ={"SystemRoot": "C:\\Windows",
                                                                                       "PATH": "x", "SECRET": "y"})
    assert why is None and wp.record_of(text) == (9, None)
    assert seen["args"][0] == os_sysmon.WEVTUTIL and seen["args"][1:] == list(wp.newest_args())
    assert seen["kw"]["env"] == {"SystemRoot": "C:\\Windows"} and "shell" not in seen["kw"] and seen["timeout"] == 2.5

    class Late(Proc):
        def communicate(self, timeout=None):
            raise subprocess.TimeoutExpired("wevtutil", timeout)

        def terminate(self):
            pass

        def wait(self, timeout=None):
            return 0
    text, why = wp.run_wevtutil(wp.oldest_args(), 1.0, helpers, popen=lambda a, **k: Late())
    assert text is None and why.startswith("wevtutil did not return in 1 s") and helpers.record

    class Denied(Proc):
        returncode = 5

        def communicate(self, timeout=None):
            return b"", b"Failed to read events. Access is denied.\r\n"
    assert wp.run_wevtutil(wp.oldest_args(), 1.0, helpers, popen=lambda a, **k: Denied())[1] == (   # G-1: its code
        "wevtutil exited 5 (it said why on its error stream, which is not read into what the watch says)")


# --- C-8: the real System's own order of calls, a stand in the library's place ------------------------------------

class Library:
    """A stand for advapi32 and kernel32: each function the System takes records its call, by name, and answers from
    `answers` (a function of the call's arguments), else 1 (a call that took)."""

    def __init__(self, calls, answers):
        self._calls, self._answers = calls, answers

    def __getattr__(self, name):
        if name.startswith("_"):
            raise AttributeError(name)

        def call(*args):
            self._calls.append(name)
            answer = self._answers.get(name)
            return answer(*args) if answer is not None else 1
        return call


@pytest.fixture
def library(monkeypatch):
    """The real System made with the stand: Windows' widths of its types (on Linux wintypes' DWORD is eight bytes) and
    the thread's last error kept by the stand."""
    for name, kind in (("DWORD", ctypes.c_uint32), ("LONG", ctypes.c_int32), ("ULONG", ctypes.c_uint32),
                       ("BOOL", ctypes.c_int32)):
        monkeypatch.setattr(wintypes, name, kind)
    last = {"error": 0}
    monkeypatch.setattr(ctypes, "get_last_error", lambda: last["error"], raising=False)
    monkeypatch.setattr(ctypes, "set_last_error", lambda v: last.update(error=v), raising=False)
    calls, answers = [], {}
    system = wp.System(loader=lambda name: Library(calls, answers))
    return system, calls, answers, last


def test_c8_the_privilege_is_taken_for_one_call_and_given_back_on_every_way_out(library):
    system, calls, answers, last = library
    assert system.privileged(lambda: calls.append("the call") or 7) == 7
    assert calls == ["ImpersonateSelf", "GetCurrentThread", "OpenThreadToken", "LookupPrivilegeValueW",
                     "AdjustTokenPrivileges", "the call", "CloseHandle", "RevertToSelf"]
    del calls[:]

    def not_all(*args):
        last["error"] = 1300
        return 1
    answers["AdjustTokenPrivileges"] = not_all
    with pytest.raises(wp.Fault) as got:
        system.privileged(lambda: calls.append("the call"))
    assert got.value.code == 1300 and "the call" not in calls and calls[-2:] == ["CloseHandle", "RevertToSelf"]
    del calls[:]
    last["error"] = 0
    del answers["AdjustTokenPrivileges"]

    def raising():
        raise RuntimeError("the call failed")
    with pytest.raises(RuntimeError):
        system.privileged(raising)
    assert calls[-2:] == ["CloseHandle", "RevertToSelf"]
    del calls[:]
    answers["OpenThreadToken"] = lambda *a: 0
    with pytest.raises(wp.Fault):
        system.privileged(lambda: calls.append("the call"))
    assert calls == ["ImpersonateSelf", "GetCurrentThread", "OpenThreadToken", "RevertToSelf"]   # no token to close
    del answers["OpenThreadToken"], calls[:]
    answers["RevertToSelf"] = lambda *a: 0
    with pytest.raises(wp.Stuck):
        system.privileged(lambda: None)
    assert system.stuck and system.stuck.startswith("RevertToSelf failed")


def test_c8_the_place_is_held_and_its_list_read_and_set_through_the_handle_and_what_was_given_is_freed(library):
    system, calls, answers, last = library
    held = {}

    def create(path, access, share, security, disposition, flags, template):
        held.update(path=path, access=access, share=share, disposition=disposition, flags=flags)
        return 4242
    answers["CreateFileW"] = create
    assert system.hold(PLACE) == 4242
    assert held == {"path": PLACE, "access": 0x01000000 | 0x20000 | 0x80 | 0x1, "share": 0x1 | 0x2,
                    "disposition": 3, "flags": 0x00200000 | 0x02000000}   # no FILE_SHARE_DELETE, weighed (P4.2c: a
    #                                       right of data asked, FILE_READ_DATA); no link followed; the audit list
    assert calls.index("CreateFileW") < calls.index("RevertToSelf")   # opened under the privilege
    del calls[:]
    memory = []
    listed = wp.acl(2, [wp.ACE_FOLDER])

    def get(handle, kind, info, owner, group, dacl, sacl, sd):
        assert (handle, kind, info, owner, group, dacl) == (4242, 1, 0x8, None, None, None)
        buf = ctypes.create_string_buffer(listed, len(listed))
        whole = ctypes.create_string_buffer(64)
        memory.extend([buf, whole])
        sacl._obj.value, sd._obj.value = ctypes.addressof(buf), ctypes.addressof(whole)
        return 0

    def control(sd, got, revision):
        got._obj.value = wp.SE_SACL_PROTECTED
        return 1
    answers.update(GetSecurityInfo=get, GetSecurityDescriptorControl=control, LocalFree=lambda p: None)
    assert system.held_list(4242) == (wp.SE_SACL_PROTECTED, listed)
    assert calls.index("GetSecurityInfo") < calls.index("GetSecurityDescriptorControl") < calls.index("LocalFree") < \
        calls.index("RevertToSelf")
    del calls[:]
    answers["GetSecurityDescriptorControl"] = lambda *a: 0
    with pytest.raises(wp.Fault):
        system.held_list(4242)
    assert "LocalFree" in calls and calls[-1] == "RevertToSelf"   # freed on the way out too
    del calls[:]
    seen = []
    answers["SetSecurityInfo"] = lambda *a: seen.append(a) or 0
    system.set_held_list(4242, listed, True)
    assert calls.index("IsValidAcl") < calls.index("SetSecurityInfo") and seen[0][:4] == (4242, 1, 0x8 | 0x40000000,
                                                                                         None)
    assert seen[0][4:6] == (None, None) and seen[0][6] is not None
    del calls[:], seen[:]
    with pytest.raises(ValueError):   # P4.2c: never none through SetSecurityInfo (NULL: the mark set, measured)
        system.set_held_list(4242, None, False)
    assert calls == [] and seen == []
    made = {}

    def init(sd, revision):
        made.update(sd=sd, revision=revision)
        return 1

    def sacl(sd, present, data, defaulted):
        made.update(sacl=(sd is made["sd"], present, data, defaulted))
        return 1

    def control(sd, interest, bits):
        made.setdefault("control", []).append((sd is made["sd"], interest, bits))
        return 1

    def kernel(handle, info, sd):
        made.update(kernel=(handle, info, sd is made["sd"]))
        return 1
    answers.update(InitializeSecurityDescriptor=init, SetSecurityDescriptorSacl=sacl,
                   SetSecurityDescriptorControl=control, SetKernelObjectSecurity=kernel)
    for protect in (False, True):   # a folder that had no list: none set back, its mark as found (C-5, P4.2c)
        del calls[:]
        system.clear_held_list(4242, protect)
        assert calls.index("InitializeSecurityDescriptor") < calls.index("SetSecurityDescriptorSacl") < \
            calls.index("SetSecurityDescriptorControl") < calls.index("ImpersonateSelf") < \
            calls.index("SetKernelObjectSecurity") < calls.index("RevertToSelf")
        assert made["revision"] == 1 and made["sacl"] == (True, False, None, False)   # no list, not defaulted
        assert made["control"][-1] == (True, wp.SE_SACL_PROTECTED, wp.SE_SACL_PROTECTED if protect else 0)
        assert made["kernel"] == (4242, 0x8, True)   # SACL_SECURITY_INFORMATION alone: no owner, group or access
    del calls[:]
    answers["SetKernelObjectSecurity"] = lambda *a: last.update(error=5) or 0
    with pytest.raises(wp.Fault) as got:
        system.clear_held_list(4242, False)
    assert got.value.code == 5 and calls[-1] == "RevertToSelf"
    answers["SetSecurityDescriptorControl"] = lambda *a: last.update(error=87) or 0
    del calls[:]
    with pytest.raises(wp.Fault):
        system.clear_held_list(4242, False)
    assert "SetKernelObjectSecurity" not in calls and "ImpersonateSelf" not in calls   # nothing set at all
    last["error"] = 0
    answers["CloseHandle"] = lambda *a: 0
    with pytest.raises(wp.Fault):
        system.release(4242)


def test_f2_the_look_asks_no_right_the_system_weighs_and_the_hold_asks_the_least_of_them(library):
    system, calls, answers, last = library
    asked = []
    answers["CreateFileW"] = lambda path, access, share, security, disposition, flags, template: asked.append(
        (access, share, disposition, flags)) or 4242
    assert system.look(PLACE) == 4242 and system.hold(PLACE) == 4242
    look, hold = asked
    # the look: ACCESS_SYSTEM_SECURITY and READ_CONTROL (the descriptor: the machine refused the reading without
    # READ_CONTROL), FILE_READ_ATTRIBUTES (the identity); shared every way
    assert look == (0x01000000 | 0x20000 | 0x80, 0x1 | 0x2 | 0x4, 3, 0x00200000 | 0x02000000)
    assert not look[0] & wp.WEIGHED   # no right of data, no DELETE: nothing the system weighs against another's open
    assert wp.WEIGHED == 0x1 | 0x2 | 0x4 | 0x20 | 0x10000   # FILE_READ_DATA, WRITE_DATA, APPEND_DATA, EXECUTE, DELETE
    # the hold: ACCESS_SYSTEM_SECURITY, READ_CONTROL, FILE_READ_ATTRIBUTES and FILE_READ_DATA; not shared to delete
    assert hold == (0x01000000 | 0x20000 | 0x80 | 0x1, 0x1 | 0x2, 3, 0x00200000 | 0x02000000)
    assert hold[0] & wp.WEIGHED == 0x1   # the one right the system weighs: the least of them
    assert calls.count("RevertToSelf") == 2 and calls.index("CreateFileW") < calls.index("RevertToSelf")


def test_c8_the_policy_is_read_and_set_by_its_guid_and_what_the_system_gave_is_freed(library):
    system, calls, answers, last = library
    kept = []

    def query(guid, count, out):
        info = system.POLICY(guid._obj, wp.SUCCESS | wp.FAILURE, guid._obj)
        kept.append(info)
        out._obj.contents = info
        return 1
    answers["AuditQuerySystemPolicy"] = query
    freed = []
    answers["AuditFree"] = lambda p: freed.append(p)
    assert system.audit_policy() == wp.SUCCESS | wp.FAILURE and len(freed) == 1
    given = []
    answers["AuditSetSystemPolicy"] = lambda info, count: given.append(info._obj.AuditingInformation) or 1
    system.set_audit_policy(wp.NONE)
    assert given == [wp.NONE] and len(freed) == 2

    def other(guid, count, out):
        info = system.POLICY(system.GUID(1, 2, 3), 1, guid._obj)
        kept.append(info)
        out._obj.contents = info
        return 1
    answers["AuditQuerySystemPolicy"] = other
    with pytest.raises(wp.Fault):
        system.audit_policy()
    assert len(freed) == 3   # freed though the answer was of another subcategory


def test_p43_e2_a_windows_place_s_word_rides_on_its_reaches_and_a_line_of_names_kept_holds_no_path(tmp_path):
    """ADR-0014 E-2 on Windows: a place of the file whose names may not leave (not said, or said false) gives reaches
    whose lines hold no path, kept whole in the watch's own record; one that says they may leave, lines as before."""
    system = FakeSystem(policy=0)
    system.other(1)
    w, clock = watch(tmp_path, system)
    run(w, clock, 1)
    system.happen(w.protected.mark + 1, name=PLACE + "\\offer.pdf", pid=95, mask=0x1)
    run(w, clock, 2)
    (pre, _post) = records(w.protected_state["feeds"][TREE].path)
    assert "path" not in pre["input_meta"] and pre["input_meta"]["names"] == protected.NAMES_KEPT
    assert "offer" not in json.dumps(pre) and [f["rule_id"] for f in w.source_findings] == ["PROTECTED-PATH"]
    kept = [json.loads(x) for x in Path(w.dir, host.PROTECTED_KEPT_NAME).read_text(encoding="ascii").splitlines()]
    assert [(k["reach"]["path"], k["reach"]["pid"], k["placed"]) for k in kept] == [(PLACE + "\\offer.pdf", 95, True)]
    Path(w.dir, protected.PLACES_NAME).write_text(json.dumps({"v": 1, "places": [
        {"label": "contracts", "path": PLACE, "names_leave": True}]}), encoding="utf-8")
    run(w, clock, 1)
    assert w.protected.places[0]["leave"] is True   # the same place, its word as the file says it now
    system.happen(w.protected.mark + 1, name=PLACE + "\\offer.pdf", pid=95, mask=0x2)
    run(w, clock, 2)
    lines = records(w.protected_state["feeds"][TREE].path)
    assert lines[-2]["input_meta"]["path"] == PLACE + "\\offer.pdf" and "names" not in lines[-2]["input_meta"]
    assert len(Path(w.dir, host.PROTECTED_KEPT_NAME).read_text(encoding="ascii").splitlines()) == 1
    w.finish()


# --- P4.3b (ADR-0014 G-1, G-3, G-10): no name from inside a place in anything the watch says, on Windows ---------

SECRET = PLACE + "\\2026\\offer-of-host.example"   # a name inside the place, as Windows' own errors hold the path


class CountFails(FakeSystem):
    """The fake system, its count of what is inside a place failing, and its look of another, with an error whose
    text holds a name from inside the place, as Windows' own errors do (str(OSError) holds the path it failed on)."""

    def count(self, path, most):
        if path.lower() == PLACE.lower():
            raise FileNotFoundError(3, "The system cannot find the path specified", SECRET)
        return FakeSystem.count(self, path, most)

    def look(self, path):
        if path.lower() == "c:\\data\\keys":
            raise PermissionError(5, "Access is denied", SECRET)
        return FakeSystem.look(self, path)

    def ident(self, path):
        self.unreturned = (getattr(self, "unreturned", None) or []) + ["CloseHandle failed (error 6) after a test"]
        return FakeSystem.ident(self, path)


def test_p43b_g1_a_count_and_a_look_that_fail_say_their_kind_and_no_name_leaves_by_anything_the_watch_writes(
        tmp_path):
    system = CountFails(policy=wp.SUCCESS)
    system.other(1)
    system.add("C:\\Data\\Keys", folder=True)
    system.add("C:\\Data\\Tools", folder=True)
    w, clock = watch(tmp_path, system)
    places_file(w.dir, (("contracts", PLACE), ("keys", "C:\\Data\\Keys"), ("tools", "C:\\Data\\Tools")))
    run(w, clock, 2)
    why = {p["label"]: p for p in w.protected_state["places"].values()}
    kind = protected._flat(FileNotFoundError(3, "x", SECRET))   # its kind: on Windows its code, elsewhere its errno
    assert why["contracts"]["why"] == "what is inside it could not be counted (%s)" % kind and SECRET not in kind
    assert why["keys"]["why"] == wp.NOT_LOOKED % protected._flat(PermissionError(5, "x", SECRET))
    assert why["tools"]["state"] == "watched"
    system.happen(w.protected.mark + 1, name="C:\\Data\\Tools\\inside-name.txt", pid=95, mask=0x1,
                  image="C:\\Data\\Tools\\made-up-tool.exe")   # G-3: a program inside the place
    run(w, clock, 2)
    (pre, _post) = records(w.protected_state["feeds"][TREE].path)
    assert pre["input_meta"]["image"] == protected.IMAGE_KEPT % protected.IMAGE_WHY[protected.PROGRAM_INSIDE]
    (f,) = [f for f in w.source_findings if f["rule_id"] == "PROTECTED-PATH"]
    assert "made-up-tool" not in f["summary"] and "its program's name kept on the machine" in f["summary"]
    assert any("could not be given back (CloseHandle failed (error 6)" in h["detail"] for h in w.holes)   # G-10
    w.finish()
    written = "\n".join(p.read_bytes().decode("utf-8", "replace") for p in sorted(Path(tmp_path).rglob("*"))
                        if p.is_file() and not p.name.startswith(host.PROTECTED_KEPT_NAME))
    for part in (SECRET, "offer-of-host", "inside-name", "made-up-tool"):
        assert part not in written, part   # no line, hole, state, round's record, event or report holds it
    kept = Path(w.dir, host.PROTECTED_KEPT_NAME).read_text(encoding="ascii")
    assert "inside-name" in kept and "made-up-tool" in kept   # kept whole on the machine, in its record alone


def test_p43b_g10_the_places_marks_begin_again_with_a_cleared_log_and_a_claim_not_known_is_not_undone(tmp_path):
    system = FakeSystem(policy=0)
    system.happen(500, eid=4624)
    f, _, _ = feed(tmp_path, system)
    f.round()
    place = f.places[0]
    assert place["mark"] == 500 and place["set"]
    system.log_events = {}   # cleared: its numbers begin again
    system.happen(3, eid=4624)
    f.round()
    assert place["mark"] == 0 and f.round()["places"][0]["state"] == "watched"   # not held to the old numbers
    f.claim["known"] = False   # a claim whose outcome was never read
    f._audit_back("a test")
    assert system.policy & wp.SUCCESS and f.claim is not None and any("is not turned off" in s for s in f.said)
    f.close()


class RecordOfAnother(FakeSystem):
    """The fake system, the record of reaches in the watch's home owned by another user."""

    def secured(self, path, folder, most=0):
        got = FakeSystem.secured(self, path, folder, most)
        if os.path.basename(path).startswith(host.PROTECTED_KEPT_NAME):
            got["owner"] = sid("S-1-5-21-1000000001-1000000002-1000000003-1001")   # the made-up user
        return got


def test_p43b_g8_on_windows_the_record_of_reaches_is_judged_as_the_file_of_places_is(tmp_path):
    system = RecordOfAnother(policy=wp.SUCCESS)
    system.other(1)
    w, clock = watch(tmp_path, system)
    run(w, clock, 1)
    Path(w.dir, host.PROTECTED_KEPT_NAME).write_bytes(b"")
    assert w.protected.judge_own(str(Path(w.dir, host.PROTECTED_KEPT_NAME))).startswith(
        "it is not the watch's user's own")
    system.happen(w.protected.mark + 1, name=PLACE + "\\offer.pdf", pid=95, mask=0x1)
    run(w, clock, 2)
    assert Path(w.dir, host.PROTECTED_KEPT_NAME).read_bytes() == b"" and w.protected_state["kept_unwritten"] == 1
    assert any("could not be kept in the watch's own record" in h["detail"] and "is not the watch's user's own" in
               h["detail"] for h in w.holes)
    assert len(records(w.protected_state["feeds"][TREE].path)) == 2   # the line written all the same, no path in it
    w.finish()


def test_p43b_g7_on_windows_a_place_of_the_watch_s_own_home_is_not_protected_and_nothing_is_set_on_it(tmp_path):
    system = FakeSystem(policy=wp.SUCCESS)
    w, clock = watch(tmp_path, system)
    assert w.protected.home == os.path.dirname(os.path.dirname(os.path.abspath(w.dir)))   # given by its watch
    w.protected.home = "C:\\Data"   # as the service's home on Windows would hold a place named in it
    run(w, clock, 1)
    assert w.protected_state["places"]["contracts"]["why"] == protected.WATCH_HOME and system.sets == []
    w.finish()
