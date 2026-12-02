"""Raqib 2, ADR-0014 decisions 2, 4, 5 and 7 on Windows (task P4.2): the Windows side of the protected places' feed,
its system passed in (a FakeSystem holds the audit policy, the audit lists, the disk's names and the Security log as
the real System answers them), run on Linux. What only Windows tells - the API's calls, the privilege on the thread's
own token, wevtutil's answers, the names the events give - is read by tests/windows_rig.py on GitHub's Windows."""
import ast
import html
import io
import json
import os
import re
import struct
import subprocess
import sys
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
TREE = (87, "environment-manager", None)   # the linux fixture's candidate; pid 95 (claude) is its process act
PLACE = "C:\\Data\\Contracts"
WHEN = "2026-11-02T09:20:01.1234567Z"   # within the rounds of WALL0


def sid(text):
    parts = [int(x) for x in text.split("-")[2:]]
    return bytes((1, len(parts) - 1)) + parts[0].to_bytes(6, "big") + struct.pack("<%dI" % (len(parts) - 1), *parts[1:])


def ace(kind, flags, mask, who):
    body = sid(who)
    return struct.pack("<BBHI", kind, flags, 8 + len(body), mask) + body


CLOSED = wp.acl(2, [ace(0, 0x3, 0x1F01FF, "S-1-5-18"), ace(0, 0x3, 0x1F01FF, "S-1-5-32-544")])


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
    """The system as winprotected.System answers: the policy, the lists, the names on the disk, the log."""

    def __init__(self, policy=0):
        self.policy, self.forced = policy, None    # forced: what the policy reads back whatever is set (another's)
        self.names = {}                             # lower path -> {"attributes", "ident", "control", "sacl"}
        self.add("C:\\Data", folder=True)
        self.add(PLACE, folder=True)
        self.facts_of = {"type": wp.DRIVE_FIXED, "fs": "NTFS", "flags": wp.PERSISTENT_ACLS,
                         "device": "\\Device\\HarddiskVolume3",
                         "volume": "\\\\?\\Volume{00000000-0000-0000-0000-000000000001}\\", "short": None,
                         "long": None}
        self.log_events, self.log_fail, self.oldest_from = [], None, None
        self.asked, self.sets, self.policy_sets = [], [], []
        self.owner, self.dacl, self.refuse = sid("S-1-5-18"), CLOSED, {}

    def add(self, path, folder=False, attributes=None, sacl=None, control=0):
        self.names[path.lower()] = {"attributes": attributes if attributes is not None else (
            wp.DIRECTORY if folder else 0x20), "ident": (7, len(self.names) + 100), "control": control, "sacl": sacl}

    def _refused(self, what):
        if what in self.refuse:
            raise self.refuse[what]

    def audit_policy(self):
        self._refused("audit_policy")
        return self.policy if self.forced is None else self.forced

    def set_audit_policy(self, value):
        self._refused("set_audit_policy")
        self.policy_sets.append(value)
        self.policy = 0 if value & wp.NONE else value & 3

    def _name(self, path):
        got = self.names.get(path.lower())
        if got is None:
            raise FileNotFoundError(2, "not there")
        return got

    def audit_list(self, path):
        self._refused("audit_list")
        got = self._name(path)
        return got["control"], got["sacl"]

    def set_audit_list(self, path, data, protect):
        self._refused("set_audit_list")
        wp.entries(data)
        got = self._name(path)
        self.sets.append((path, bytes(data), protect))
        got["sacl"] = bytes(data)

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
        events = sorted(self.log_events)
        if self.oldest_from is not None:
            events = [e for e in events if e[0] >= self.oldest_from]
        if tuple(args) == wp.newest_args():
            return (event_xml(events[-1][0], eid=4624) if events else ""), None
        if tuple(args) == wp.oldest_args():
            return (event_xml(events[0][0], eid=4624) if events else ""), None
        m = re.search(r"EventRecordID>([0-9]+) and EventRecordID<=([0-9]+)", args[2])
        cap = int(args[3][3:])
        got = [x for r, x in events if int(m.group(1)) < r <= int(m.group(2))][:cap]
        return "".join(got), None

    def happen(self, rid, **kw):
        self.log_events.append((rid, event_xml(rid, **kw)))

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


def ours_in(system, path=PLACE, ours=wp.ACE_FOLDER):
    return wp.own_entries(wp.entries(system.names[path.lower()]["sacl"])[1]).count(ours)


# --- the form: one places file, its paths whole paths of Windows ---------------------------------------------------

def test_e2_the_places_file_is_one_form_its_paths_whole_paths_of_windows_written_plainly():
    good = ["C:\\Data\\Contracts", "d:\\x", "C:\\", "\\\\server.example\\share\\folder", "C:\\a b\\c.d"]
    for path in good:
        assert protected.windows_path_problem(path) is None, path
    for path in ("/srv/x", "C:/Data", "C:\\Data\\", "C:\\Data\\\\x", "C:\\Data\\..\\x", "C:\\a\\.", "Data\\x",
                 "\\\\?\\C:\\x", "\\\\.\\C:\\x", "\\\\server", "C:\\a:b", "C:\\a\\b.", "C:\\a\\b ", "C:\\a*",
                 "C:\\a\x01", "", None, "C:\\" + "a" * 5000):
        assert protected.windows_path_problem(path) is not None, path
    doc = {"v": 1, "places": [{"label": "a", "path": "C:\\Data"}, {"label": "b", "path": "c:\\data"}]}
    assert protected.judge_places(doc, protected.WINDOWS) == (None, "place 2: a label or a path named twice")
    assert protected.judge_places(doc)[1].startswith("place 1: a path is a whole path of Linux")   # Linux's as before
    doc["places"].pop()
    assert protected.judge_places(doc, protected.WINDOWS) == ([{"label": "a", "path": "C:\\Data"}], None)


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
    assert rev == 2 and aces == [other, inherited]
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
    f, system, path = feed(tmp_path / "b" if (tmp_path / "b").mkdir() is None else None)
    path.write_text('{"v": 1, "places": [{"label": "x", "path": "/srv/x"}]}', encoding="utf-8")
    got = f.round()
    assert got["file"].startswith("place 1: a path is a whole path of Windows") and system.sets == []


# --- names (decision 7, A-8) ------------------------------------------------------------------------------------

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


def test_e3_the_events_are_read_as_the_system_writes_them():
    text = event_xml(12, name="C:\\Data\\Contracts\\a&b.txt", pid=0x1F30, mask=0x10006)
    chunk = wp.EVENT.search(text).group(0)
    assert wp.event_fields(chunk) == {"ObjectName": "C:\\Data\\Contracts\\a&b.txt"}
    got = wp.event_fields(chunk, ("ProcessId", "AccessMask", "ResourceAttributes"))
    assert got == {"ProcessId": "0x1f30", "AccessMask": "0x10006", "ResourceAttributes": ""}
    assert wp.done_of(0x10006) == ["written", "appended", "removed or renamed"] and wp.done_of(0x20000) == ["accessed"]
    assert wp.done_of(0x41) == ["read", "an entry removed"]
    assert wp.record_of(text) == (12, None) and wp.record_of("") == (None, None)
    assert wp.record_of("<!-- none -->\r\n") == (None, None) and wp.record_of("Access is denied.")[1].startswith(
        "wevtutil's answer holds no event")
    assert wp.logged(WHEN) == pytest.approx(protected._wall("2026-11-02T09:20:01Z") + 0.1234567)
    assert wp.events_args(5, 9, 10) == ("qe", "Security", "/q:*[System[(EventID=4663 or EventID=1101 or EventID=1102"
                                        " or EventID=1104) and EventRecordID>5 and EventRecordID<=9]]", "/c:10",
                                        "/f:xml")


# --- E1, E2: the audit turned on, the entry set, both taken back --------------------------------------------------

def test_e1_e2_the_audit_is_turned_on_remembered_and_the_entry_set_alone_and_both_taken_back_at_the_end(tmp_path):
    system = FakeSystem(policy=wp.FAILURE)
    other = ace(2, 0x40, 0x1, "S-1-5-32-545")
    system.names[PLACE.lower()]["sacl"] = wp.acl(2, [other])
    f, _, _ = feed(tmp_path, system)
    got = f.round()
    assert got["places"] == [{"label": "contracts", "state": "watched", "why": None}] and got["changed"]
    assert system.policy_sets == [wp.SUCCESS | wp.FAILURE]   # success turned on, failure left as it was
    assert any("turned on by the watch" in s for s in got["said"])
    state = json.loads((tmp_path / wp.STATE_NAME).read_text(encoding="ascii"))
    assert state == {"v": 1, "audit": {"before": wp.FAILURE}, "entries": [{"path": PLACE, "file": False,
                                                                           "label": "contracts"}]}
    assert wp.entries(system.names[PLACE.lower()]["sacl"])[1] == [other, wp.ACE_FOLDER]
    assert [s[2] for s in system.sets] == [False]   # its protection as it was
    assert got["counts"]["audit"] == "on, turned on by the watch" and got["counts"]["entries"] == 1
    said = f.close()
    assert wp.entries(system.names[PLACE.lower()]["sacl"])[1] == [other]   # the other entry where it was
    assert system.policy == wp.FAILURE and system.policy_sets[-1] == wp.FAILURE
    assert any("entry removed from the protected place \"contracts\"" in s for s in said) and f.close_holes == []
    assert json.loads((tmp_path / wp.STATE_NAME).read_text(encoding="ascii")) == {"v": 1, "audit": None,
                                                                                  "entries": []}


def test_e1_the_audit_found_on_is_left_as_it_is_and_one_that_cannot_be_turned_on_makes_no_place_protected(tmp_path):
    system = FakeSystem(policy=wp.SUCCESS)
    f, _, _ = feed(tmp_path, system)
    assert f.round()["places"][0]["state"] == "watched" and system.policy_sets == []
    f.close()
    assert system.policy == wp.SUCCESS and system.policy_sets == [] and ours_in(system) == 0
    system = FakeSystem(policy=0)
    system.forced = 0   # an organisation's own policy above it: read back off
    f, _, _ = feed(tmp_path / "b" if (tmp_path / "b").mkdir() is None else None, system)
    got = f.round()
    assert got["places"][0]["state"] == "not protected" and "read back off" in got["places"][0]["why"]
    assert system.sets == [] and f.did["audit"] is None
    system = FakeSystem(policy=0)
    system.refuse["set_audit_policy"] = wp.Fault("AdjustTokenPrivileges", 1300, ": the privilege is not held")
    f, _, _ = feed(tmp_path / "c" if (tmp_path / "c").mkdir() is None else None, system)
    got = f.round()
    assert "could not be turned on" in got["places"][0]["why"] and "1300" in got["places"][0]["why"]


def test_e2_a_place_that_is_a_root_a_share_a_link_not_there_or_holds_what_the_watch_cannot_leave_is_not_protected(
        tmp_path):
    system = FakeSystem(policy=wp.SUCCESS)
    system.add("C:\\Data\\Link", attributes=wp.DIRECTORY | wp.REPARSE)
    system.add("C:\\Data\\Link2", attributes=wp.DIRECTORY | wp.REPARSE)
    system.add("C:\\Data\\Labelled", folder=True, sacl=wp.acl(2, [struct.pack("<BBHI", 0x11, 0, 20, 1) + wp.EVERYONE]))
    system.add("C:\\Data\\Theirs", folder=True, sacl=wp.acl(2, [wp.ACE_FOLDER]))
    places = (("root", "C:\\"), ("share", "\\\\server.example\\share\\x"), ("link", "C:\\Data\\Link"),
              ("under-link", "C:\\Data\\Link2\\x"), ("gone", "C:\\Data\\Gone"), ("labelled", "C:\\Data\\Labelled"),
              ("theirs", "C:\\Data\\Theirs"), ("contracts", PLACE), ("inside", PLACE + "\\Sub"))
    system.add(PLACE + "\\Sub", folder=True)
    f, _, _ = feed(tmp_path, system, places)
    why = {p["label"]: (p["state"], p["why"]) for p in f.round()["places"]}
    assert why["contracts"] == ("watched", None)
    assert why["root"][1] == wp.A_ROOT and why["share"][1].startswith("it is on a share")
    assert why["link"][1].startswith("it is a link") and why["under-link"][1].startswith("it is a link")
    assert why["gone"][1] == "not there (ERROR_FILE_NOT_FOUND)" and why["labelled"][1] == wp.OTHER_KIND % 0x11
    assert why["theirs"][1] == wp.NOT_OURS and why["inside"][1] == protected.OVERLAP % "contracts"
    assert [s[0] for s in system.sets] == [PLACE]   # nothing is set on any other
    system.facts_of["type"] = wp.DRIVE_REMOTE
    f2, _, _ = feed(tmp_path / "b" if (tmp_path / "b").mkdir() is None else None, system, (("x", PLACE),))
    assert f2.round()["places"][0]["why"].startswith("it is on a share")
    system.facts_of.update(type=wp.DRIVE_FIXED, flags=0, fs="FAT32")
    f3, _, _ = feed(tmp_path / "c" if (tmp_path / "c").mkdir() is None else None, system, (("x", PLACE),))
    assert f3.round()["places"][0]["why"] == wp.NO_LISTS % "FAT32"
    f.close()
    assert ours_in(system) == 0 and ours_in(system, "C:\\Data\\Theirs") == 1   # another's entry left as it was


def test_e2_an_entry_that_cannot_be_set_as_asked_leaves_nothing_and_a_place_no_longer_named_is_taken_back(tmp_path):
    system = FakeSystem(policy=wp.SUCCESS)
    system.refuse["set_audit_list"] = wp.Fault("SetNamedSecurityInfoW", 5)
    f, _, path = feed(tmp_path, system)
    got = f.round()
    assert got["places"][0]["why"].startswith("its audit entry could not be set as asked") and f.did["entries"] == {}
    del system.refuse["set_audit_list"]
    assert f.round()["places"][0]["state"] == "not protected"   # tried again only after RETRY_SECONDS
    f.places[0]["retry_at"] = 0.0
    assert f.round()["places"][0]["state"] == "watched" and ours_in(system) == 1
    places_file(tmp_path, (("keys", "C:\\Data"),))
    os.utime(path, (WALL0 + 5, WALL0 + 5))
    got = f.round()
    assert got["changed"] and ours_in(system) == 0 and ours_in(system, "C:\\Data") == 1
    assert any("removed from the protected place \"contracts\" (no longer named)" in s for s in got["said"])
    path.write_text('{"v": 1, "places": []}', encoding="utf-8")
    os.utime(path, (WALL0 + 9, WALL0 + 9))
    got = f.round()
    assert ours_in(system, "C:\\Data") == 0 and got["places"] == [] and system.policy == wp.SUCCESS


# --- E3: the log read, a reach of each event that names a place -------------------------------------------------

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
        (95, "file", ["read"]), (95, "folder", ["read"]), (95, "file or folder", ["removed or renamed"])]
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
    system.happen(f.mark + 1, name=PLACE + "\\offer.pdf")
    system.happen(f.mark + 2, name="C:\\Data\\CONTRA~1\\offer.pdf")
    assert [r["path"] for r in f.round()["reaches"]] == [PLACE + "\\offer.pdf", "C:\\Data\\CONTRA~1\\offer.pdf"]


def test_e3_a_read_cut_at_its_bound_goes_on_at_the_next_round_and_at_the_end_is_a_hole(tmp_path, monkeypatch):
    monkeypatch.setattr(wp, "EVENTS_CAP", 2)
    monkeypatch.setattr(wp, "events_args", lambda a, b, cap=2: wp.Feed and ("qe", "Security", "/q:*[System[(EventID="
                                                                            "4663) and EventRecordID>%d and EventRecord"
                                                                            "ID<=%d]]" % (a, b), "/c:%d" % cap,
                                                                            "/f:xml"))
    system = FakeSystem(policy=wp.SUCCESS)
    f, _, _ = feed(tmp_path, system)
    f.round()
    for rid in (1, 2, 3):
        system.happen(rid, name=PLACE + "\\%d" % rid)
    assert len(f.round()["reaches"]) == 2 and f.mark == 2 and f.cut_last
    assert len(f.round()["reaches"]) == 1 and f.mark == 3 and not f.cut_last
    for rid in (4, 5, 6):
        system.happen(rid, name=PLACE + "\\%d" % rid)
    f.round()
    f.close()
    assert any("held more file events than the last read's bound" in h for h in f.close_holes)


# --- E4: what cannot be watched, said by the place's label --------------------------------------------------------

def test_e4_the_log_turned_over_cleared_full_or_not_read_is_a_hole_by_every_label(tmp_path):
    system = FakeSystem(policy=wp.SUCCESS)
    system.happen(50, name="C:\\x")
    f, _, _ = feed(tmp_path, system)
    f.round()
    system.happen(51, eid=1101)
    system.happen(52, eid=1104)
    holes = [h for h in f.round()["holes"]]
    assert [h[1] for h in holes] == ["log dropped", "log full"] and all('"contracts"' in h[2] for h in holes)
    for rid in range(53, 60):
        system.happen(rid, name="C:\\x")
    system.oldest_from = 57   # records 53 to 56 gone before they were read
    f.mark = 52
    system.log_events = [e for e in system.log_events if e[0] >= 57]
    (hole,) = f.round()["holes"]
    assert hole[1] == "log turned" and "records 53 to 56 are gone" in hole[2] and '"contracts"' in hole[2]
    system.log_fail = "wevtutil exited 5 (Access is denied.)"
    (hole,) = f.round()["holes"]
    assert hole[1] == "log" and "could not be read this round (wevtutil exited 5" in hole[2]
    system.log_fail, system.log_events, system.oldest_from = None, [], None
    system.happen(3, name="C:\\x")
    (hole,) = f.round()["holes"]
    assert hole[1] == "log cleared" and f.mark == 3


def test_e4_the_audit_turned_off_by_another_and_the_entry_gone_are_said_by_the_label_and_not_fought(tmp_path):
    system = FakeSystem(policy=0)
    f, _, _ = feed(tmp_path, system, (("contracts", PLACE), ("keys", "C:\\Data")))
    assert [p["state"] for p in f.round()["places"]] == ["watched", "not protected"]   # keys holds contracts
    system.policy = 0   # another turned it off
    got = f.round()
    assert got["places"][0] == {"label": "contracts", "state": "not protected", "why": wp.AUDIT_OFF}
    assert [h[1] for h in got["holes"]] == ["audit off"] and f.did["audit"] is None
    assert f.round()["holes"] == [] and system.policy_sets == [wp.SUCCESS]   # not turned on again
    system.policy = wp.SUCCESS   # on again, by another: watched again
    assert f.round()["places"][0]["state"] == "watched"
    system.names[PLACE.lower()]["sacl"] = wp.acl(2, [])   # the entry removed by another
    got = f.round()
    assert got["places"][0]["why"] == wp.GONE and f.round()["places"][0]["why"] == wp.GONE   # not set again
    assert len(system.sets) == 1
    f.close()
    assert system.policy == wp.SUCCESS and system.policy_sets == [wp.SUCCESS]   # not the watch's to turn off now


def test_e4_a_place_moved_or_made_again_is_said_and_set_on_what_is_there(tmp_path):
    system = FakeSystem(policy=wp.SUCCESS)
    f, _, _ = feed(tmp_path, system)
    f.round()
    system.names[PLACE.lower()] = {"attributes": wp.DIRECTORY, "ident": (7, 999), "control": 0, "sacl": None}
    got = f.round()
    assert got["places"][0]["state"] == "watched" and [h[1] for h in got["holes"]] == ["left"]
    assert "is not at its path of the place \"contracts\"" in got["holes"][0][2] and ours_in(system) == 1
    del system.names[PLACE.lower()]
    got = f.round()
    assert got["places"][0]["why"] == "not there (ERROR_FILE_NOT_FOUND)" and f.did["entries"] == {}


def test_e1_e2_what_a_watch_that_died_set_is_cleaned_after_by_the_next(tmp_path):
    system = FakeSystem(policy=0)
    f, _, path = feed(tmp_path, system, (("contracts", PLACE), ("keys", "C:\\Data\\Keys")))
    system.add("C:\\Data\\Keys", folder=True)
    f.round()
    assert ours_in(system) == 1 and ours_in(system, "C:\\Data\\Keys") == 1 and system.policy == wp.SUCCESS
    # the watch died here (no close); the next names contracts alone
    places_file(tmp_path, (("contracts", PLACE),))
    g = wp.Feed(str(path), system=system)
    got = g.round()
    assert ours_in(system, "C:\\Data\\Keys") == 0 and ours_in(system) == 1 and len(system.sets) == 3
    assert any("taken as this watch's own" in s for s in got["said"])
    assert got["places"][0]["state"] == "watched" and g.did["audit"] == {"before": 0}
    g.close()
    assert ours_in(system) == 0 and system.policy == 0
    # a state another may write is not used, and said
    f, system, _ = feed(tmp_path / "b" if (tmp_path / "b").mkdir() is None else None, FakeSystem(wp.SUCCESS))
    (tmp_path / "b" / wp.STATE_NAME).write_text('{"v": 1, "audit": {"before": 0}, "entries": []}', encoding="utf-8")
    system.dacl = wp.acl(2, [ace(0, 0, 0x2, "S-1-1-0")])
    got = f.round()
    assert got["places"] == [] and system.policy_sets == []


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


# --- the placing (decision 5) with Windows' start keys -------------------------------------------------------------

def test_e3_a_windows_start_key_is_held_to_the_reachs_time_and_to_the_sample_as_ticks_are():
    at = protected._wall("2026-11-02T09:20:01Z")
    key = (95, "claude", "2026-11-02T09:00:00.000000Z")
    members = {95: [(key, "2026-11-02T09:00:00.000000Z", 0, "claude")]}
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


def watch(tmp_path, system, rounds=4):
    inv = host_fixtures.inventory("linux", CATALOG)
    inv["processes"] = [{"pid": 87, "image": "environment-manager", "started": None},
                        {"pid": 95, "image": "claude", "started": None},
                        {"pid": 500, "image": "searchindexer", "started": "2026-11-01T00:00:00.000000Z"}]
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
    state = json.loads(Path(w.state_path).read_text(encoding="ascii"))
    assert "Contracts" not in json.dumps(state["host"]["protected"])


def test_e4_under_the_watch_the_holes_are_said_by_the_label_and_what_the_stop_could_not_undo_too(tmp_path):
    system = FakeSystem(policy=wp.SUCCESS)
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
        system.refuse["audit_list"] = wp.Fault("GetNamedSecurityInfoW", 5)
        w.protected.did["entries"]["c:\\data"] = {"path": "C:\\Data", "file": False, "label": "old"}
        return got
    w.protected.round = last
    text, code = w.finish()
    assert code == 3 and any(h["detail"].startswith("at the end: the watch's entry on the protected place \"old\""
                                                    " could not be removed") for h in w.holes)


def test_a1_the_windows_module_names_nothing_of_one_system_at_its_top_and_start_gives_its_feed_on_windows_alone():
    from test_protected import top_reads, EVERY_SYSTEM
    assert top_reads(ROOT / "raqib" / "winprotected.py") <= EVERY_SYSTEM
    text = (ROOT / "raqib" / "winprotected.py").read_text(encoding="ascii")
    assert "\nimport ctypes" not in text and "\nimport msvcrt" not in text and "\nimport winreg" not in text
    tree = ast.parse(text)
    calls = {n.func.attr for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)}
    assert not calls & {"AddAccessAllowedAce", "SetSecurityDescriptorDacl", "SetFileSecurityW", "SetSecurityInfo"}
    sets = [n for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
            and n.func.attr.startswith("Set") and n.func.attr.endswith("SecurityInfoW")]
    assert [n.func.attr for n in sets] == ["SetNamedSecurityInfoW"]   # one setting call: its owner, group and access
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
    assert wp.run_wevtutil(wp.oldest_args(), 1.0, helpers, popen=lambda a, **k: Denied())[1] == (
        "wevtutil exited 5 (Failed to read events. Access is denied.)")
