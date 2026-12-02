"""Windows: the protected places, watched (Raqib 2, ADR-0014 decisions 2, 4, 5 and 7 with Amendments A and B; task
P4.2) - the Windows side of the one feed raqib/protected.py is on Linux: one form of the places file, one form of the
line, one placing, the same two rules.

How the system is asked, and why. The audit policy and a folder's audit list are asked of the system's API through
ctypes (advapi32 and kernel32), every argument typed and every return checked: no program of the system changes one
entry of an audit list and leaves the others as they were (icacls holds no audit list; PowerShell's Set-Acl takes a
script in which the place's text would be written, and under a newer shell its own security module did not load:
measured), and auditpol reads the policy out in the machine's own language where the API gives a number. The
privilege both need (SeSecurityPrivilege, "manage auditing and the security log": the built-in administrators' and
LocalSystem's) is enabled for one call alone, on the calling thread's own copy of the process's token
(ImpersonateSelf), and dropped with it (RevertToSelf): no other thread of the watch holds it. The Security log is
read by the system's own wevtutil, as the engine reads Sysmon's channel (raqib/hooks/os_sysmon.py): its fixed path
under the system's folder, no shell, the arguments a list holding the watch's own numbers alone (record numbers and
a bound, never a place's text), an environment of SystemRoot alone, a bounded wait, the child recorded as the
watch's own (raqib/own.py) and ended where it is late. No file is written that a program reads at its start. No
access entry is ever added, changed or removed: the audit entry watches, and nothing here refuses, delays or answers
an open (D-1).

What was measured (docs/measurements/2026-12-02-protected-paths.md: Windows Server 2025, build 26100, as the built-in
administrator, once): the subcategory "File System" of the audit policy (by its GUID, FILE_SYSTEM_GUID) was off as
the machine came; turned on, with ONE audit entry on a folder - for everybody (S-1-1-0), success, for read data,
write data, append data, delete and delete of what is inside, inherited by folders and files - the Security log
told, as events 4663, a child's read of a file made after the entry, of one there before it, of one in a folder
inside; a write; a rename and a removal (each told as delete, twice, and a write to the folder); a listing of the
folder (a read of the folder). Each event named the process's number (hex) and its program, also for a process that
had ended. The events were read about one second after the child ended. Of the log's newest 400 file events, 12
named the probe's folder and 58 another place. What this module asks beyond that is NOT measured here and is read by
the rig on GitHub's Windows (tests/windows_rig.py, its fifth part): the API's calls in place of auditpol and Set-Acl
(the probe used them), the privilege enabled on the thread's own token, success alone turned on (the probe turned on
success and failure), the entry removed again as it was, the policy put back, wevtutil's questions of the Security
log by record numbers, and the matching of the names the events give. Not measured at all: an organisation's own
policy laid over ours, the log filling or turning over, a share, a folder of many thousands of entries (the system
writes an inherited entry into each when the place's is set and when it is removed: the time it takes is the
system's), a machine under load, any agent's own reaches.

The places file (decision 2, A-6) is protected.py's form (judge_places with the system WINDOWS): each path a whole
path of Windows. It and its folder are read through one handle on the name that does not follow a link, and are
used only where their owner is the system, the administrators or the watch's own user, and no entry of their access
lists in force lets another write them (list_problem): A-6 on Windows. An empty list protects nothing; a file gone
after it named places is a hole by each label.

Decision 4 (E1): where a place is to be protected and the subcategory's success is off, the watch turns it on (the
failure setting left as it was), reads it back, remembers in its own state that it did (STATE_NAME, in its home,
written before the change: a watch that died is cleaned after by the next one), and turns it off again - the success
alone - when no place is named any more or at its end, only where it was the one that turned it on. Where it cannot
(the privilege not held, the call refused, read back off) every place is NOT protected, said. Read at every round:
turned off by another, every place is NOT protected, said by its label (E4), and the watch does not turn it on again
nor off at its end.

The entry (E2): ONE audit entry of the watch's own on each place (ACE_FOLDER on a folder, inherited by folders and
files; ACE_FILE on a file): for everybody, success, the reaches measured (REACHES). Its exact bytes are its name: it
is put after the list's own entries and before the inherited ones, every other entry kept as it was and where it
was, and the list's protection as it was; read back, the place's own entries must be those of before and the watch's
own once more. It is removed - the last of the watch's own form among the place's own entries, it alone - when the
place is no longer named, when the watch ends, or by the next watch where this one died. A place that is a drive's
root, on a share or a drive the system does not keep lists on, not there, a link or reached through one (a reparse
point), inside another place or holding it, whose list holds an entry of a kind not of auditing (a label, an
attribute, a scope: how writing the list leaves it is not measured) or already an entry of the watch's own form this
watch did not set (it could not tell its own from it at the end), or whose entry cannot be set as asked, is NOT
protected, said by its label, and nothing is left on it. At every round each place set is held to the folder or
file it was set on (its volume and its index, read through a handle that does not follow a link) and to its entry:
not there, another at its path, or the entry gone, the place is NOT protected, said (E4); one whose entry another
removed is not set again until the place is named anew; one not there is tried again at every round; one whose
setting failed, at most every RETRY_SECONDS.

The log (E3): the watch's mark is the newest record of the Security log when its first place is set; at each round
it asks the newest record, then the file events (4663) and the log's own words of loss (1101 events dropped, 1102 the
log cleared, 1104 the log full) above the mark and at or below the newest, at most EVENTS_CAP, oldest first, then
the oldest record still in the log. An event is read no further than its object's name where that name is no place:
counted, kept nowhere. One that names a place is a reach (protected.py's shape, with the program the event names and
its time as the log took it, time_from "logged"): what was done (WIN_DONE, of its access mask), the label, the path
as the event names it, the process's number and program; the watch's own process's are counted and not told. The
watch places each reach in an agent's tree by its own record of processes (protected.place, in raqib/host.py) - the
round's sample and the trees it holds, and on Windows with Sysmon its events 1 - and the catalog's PROTECTED-PATH and
PROTECTED-PATH-UNPLACED judge the lines. E4: the log turned over past the mark, cleared, full or dropping events, or
not read, is a hole by every label; a read cut at its bound is read on at the next round, and at the end is a hole.

Names (decision 7, A-8): a path is matched to a place as Windows names it - case set aside, either separator, the
device prefixes \\\\?\\ \\\\.\\ \\??\\ taken off, and the place as it is named, its whole long path, its whole short
(8.3) path, its volume's device path (\\Device\\...) and its volume's name (\\\\?\\Volume{...}); a path that mixes
short and long names at or above the place, one through a hard link or a junction that lies outside it, or one opened
by its file's number, is not matched (the rules' evasions say it). Everything of the system goes through a System a
test replaces: no test needs Windows. Nothing at the module's top names what one system alone has (A-1): ctypes'
Windows parts and msvcrt are read inside System, at its making and its calls."""
from __future__ import annotations

import datetime
import html
import json
import os
import re
import struct
import subprocess
import threading
import time

from raqib import discover, own, protected
from raqib.hooks import os_sysmon

# --- the system's numbers (winnt.h, ntsecapi.h, accctrl.h, winbase.h, fileapi.h): read, not measured --------------
FILE_SYSTEM_GUID = "0CCE921D-69AE-11D9-BED3-505054503030"   # the audit policy's subcategory "File System" (measured)
SUCCESS, FAILURE, NONE = 0x1, 0x2, 0x4                      # POLICY_AUDIT_EVENT_SUCCESS, _FAILURE, _NONE
EVERYONE = bytes((1, 1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0))     # S-1-1-0, everybody (measured: the probe's entry's)
AUDIT_ACE, ALLOWED_ACE, DENIED_ACE = 0x2, 0x0, 0x1          # SYSTEM_AUDIT_ACE_TYPE, ACCESS_ALLOWED_, ACCESS_DENIED_
OBJECT_INHERIT, CONTAINER_INHERIT, INHERIT_ONLY, INHERITED, SUCCESSFUL = 0x1, 0x2, 0x8, 0x10, 0x40
READ_DATA, WRITE_DATA, APPEND_DATA, DELETE_CHILD, DELETE = 0x1, 0x2, 0x4, 0x40, 0x10000
REACHES = READ_DATA | WRITE_DATA | APPEND_DATA | DELETE_CHILD | DELETE   # 0x10047: the probe's entry, measured
ACL_HEAD = struct.Struct("<BBHHH")   # AclRevision, Sbz1, AclSize, AceCount, Sbz2
ACE_HEAD = struct.Struct("<BBHI")    # AceType, AceFlags, AceSize, Mask
ACL_REVISION = 2
ACE_FOLDER = ACE_HEAD.pack(AUDIT_ACE, OBJECT_INHERIT | CONTAINER_INHERIT | SUCCESSFUL, 8 + len(EVERYONE), REACHES) + \
    EVERYONE
ACE_FILE = ACE_HEAD.pack(AUDIT_ACE, SUCCESSFUL, 8 + len(EVERYONE), REACHES) + EVERYONE
OTHER_KINDS = (0x11, 0x12, 0x13, 0x14, 0x15)   # a label, a resource attribute, a scope, a trust label, a filter
SE_SACL_PROTECTED = 0x2000
DIRECTORY, REPARSE = 0x10, 0x400               # FILE_ATTRIBUTE_DIRECTORY, FILE_ATTRIBUTE_REPARSE_POINT
DRIVE_REMOVABLE, DRIVE_FIXED, DRIVE_REMOTE = 2, 3, 4
PERSISTENT_ACLS = 0x8                          # FILE_PERSISTENT_ACLS: the file system keeps lists
NOT_FOUND = (2, 3)                             # ERROR_FILE_NOT_FOUND, ERROR_PATH_NOT_FOUND
WRITE_BITS = (WRITE_DATA | APPEND_DATA | 0x10 | DELETE_CHILD | 0x100 | DELETE | 0x40000 | 0x80000 | 0x1000000
              | 0x10000000 | 0x40000000)    # write, append, EA, a child, attributes, delete, the list, the owner,
#                                             the audit list, GENERIC_ALL, GENERIC_WRITE
SYSTEM_SID, ADMINISTRATORS_SID, OWNER_RIGHTS, CREATOR_OWNER = "S-1-5-18", "S-1-5-32-544", "S-1-3-4", "S-1-3-0"
WELL_KNOWN = {"S-1-1-0": "everybody (S-1-1-0)", "S-1-5-11": "the authenticated users (S-1-5-11)",
              "S-1-5-32-545": "the ordinary users (S-1-5-32-545)", "S-1-5-4": "the interactive users (S-1-5-4)",
              SYSTEM_SID: "the system (S-1-5-18)", ADMINISTRATORS_SID: "the administrators (S-1-5-32-544)"}

# --- the log -----------------------------------------------------------------------------------------------------
CHANNEL = "Security"
FILE_EVENT = 4663                              # an object reached: the file events (measured)
LOSS_EVENTS = {1101: "the system dropped audit events (event 1101)", 1102: "the log was cleared (event 1102)",
               1104: "the log is full (event 1104): what came after it is not kept"}   # read, not measured
LOSS_KINDS = {1101: "log dropped", 1102: "log cleared", 1104: "log full"}   # each folded apart (no number in it)
EVENTS_CAP = 2000                              # events one round's question holds at most (wevtutil /c:)
LOG_SECONDS = 10.0                             # one question's wait at most (os_sysmon.FOLLOW_TIMEOUT)
EVENT = re.compile(r"<Event[\s>].*?</Event>", re.S)
EVENT_ID = re.compile(r"<EventID[^>]*>\s*([0-9]{1,6})\s*</EventID>")
DATA = re.compile(r"<Data Name=['\"]([A-Za-z]{1,40})['\"]\s*(?:/>|>(.*?)</Data>)", re.S)
COMMENT = re.compile(r"<!--.*?-->", re.S)
HEX = re.compile(r"0[xX][0-9A-Fa-f]{1,16}\Z")
WIN_DONE = ((READ_DATA, "read"), (WRITE_DATA, "written"), (APPEND_DATA, "appended"), (DELETE_CHILD, "an entry removed"),
            (DELETE, "removed or renamed"))   # a folder's: read a listing, written a file put in, appended a folder
#                                               made in; delete is also a rename's (measured)
OTHER_DONE = "accessed"                       # an access of the event of none of these bits (another's entry's)
EITHER = "file or folder"                     # a kind the disk no longer tells (it was gone when the event was read)

# --- the watch's own ------------------------------------------------------------------------------------------------
STATE_NAME = "protected-windows.json"         # in the watch's home, beside the places file: what the watch set
STATE_VERSION = 1
RETRY_SECONDS = protected.RETRY_SECONDS
PREFIX = "the protected places are not watched: "
NOT_THERE = protected.NOT_THERE
A_LINK = "it is a link, a junction or a mount point, or is reached through one (%s): no link is followed"
A_ROOT = "it is a drive's root: the entry would be written into every file of the drive"
ON_A_SHARE = "it is on a share (%s), whose audit is the server's"
NO_LISTS = "its file system (%s) keeps no audit lists"
DRIVE_KIND = "it is on a drive of type %s, neither fixed nor removable"
NOT_A_PLACE = protected.NOT_A_PLACE
OVERLAP = protected.OVERLAP
OTHER_KIND = ("its audit list holds an entry of another kind than auditing (type 0x%x: a label, an attribute or a"
              " scope), which writing the list may change (not measured): nothing is set")
NOT_OURS = ("its audit list already holds an entry of the watch's own form that this watch did not set: it could not"
            " tell its own from it at the end, so nothing is set")
NOT_SET = "its audit entry could not be set as asked (%s): nothing is left on it"
GONE = ("its audit entry of the watch's own is gone (removed by another): it is not set again until the place is named"
        " anew")
ELSEWHERE = ("the %s at its path is not the one the entry was set on (moved, removed or made again): the entry is"
             " set again on what is there")
AUDIT_OFF = ("the audit of the file system (its success) was turned off by another: nothing of the place is told"
             " while it is off, and the watch does not turn it on again")
AUDIT_REFUSED = "the audit of the file system could not be turned on (%s)"
NO_SYSTEM = "the system's calls could not be made ready (%s)"
NO_STATE = "the watch's own state of what it sets could not be written (%s): nothing is set"
LEFT_MAYBE = ("the %s that held the watch's entry is not at its path of the place \"%s\": where it was moved, the entry"
              " moved with it and is left on it")


def _flat(exc):
    return "%s: %s" % (type(exc).__name__, " ".join(str(exc).split()))


def words(text, most=300):
    return protected.words(text, most)


class Fault(OSError):
    """A call of the system that failed: its name and the system's code, in words."""

    def __init__(self, call, code, more=""):
        super().__init__(code, "%s failed (error %s)%s" % (call, code, more))
        self.call, self.code = call, code


# --- SIDs and lists (pure: tested on every system) -------------------------------------------------------------
def sid_text(sid):
    """The text (S-1-...) of a SID's bytes; ValueError where they are not a SID's whole."""
    if not isinstance(sid, (bytes, bytearray)) or len(sid) < 8 or sid[0] != 1 or len(sid) != 8 + 4 * sid[1]:
        raise ValueError("not a SID")
    return "S-1-%d%s" % (int.from_bytes(bytes(sid[2:8]), "big"),
                         "".join("-%d" % s for s in struct.unpack_from("<%dI" % sid[1], bytes(sid), 8)))


def sid_said(text):
    """A SID as said in a line: its well-known name, or no more than that it is an account of this machine or its
    domain (CLAUDE.md rule 10: no SID of a machine is written)."""
    return WELL_KNOWN.get(text, "an account of this machine or its domain")


def entries(data):
    """(revision, [each entry's bytes, in order]) of a list's bytes (None: no list); ValueError where a length is not
    within the list."""
    if data is None:
        return ACL_REVISION, []
    data = bytes(data)
    if len(data) < ACL_HEAD.size:
        raise ValueError("a list shorter than its header")
    revision, _, size, count, _ = ACL_HEAD.unpack_from(data)
    if size < ACL_HEAD.size or size > len(data):
        raise ValueError("a list whose size is not its bytes'")
    at, out = ACL_HEAD.size, []
    for _ in range(count):
        if at + 4 > size:
            raise ValueError("an entry past the list's end")
        _, _, ace_size = struct.unpack_from("<BBH", data, at)
        if ace_size < 8 or ace_size % 4 or at + ace_size > size:
            raise ValueError("an entry whose size is not within the list")
        out.append(data[at:at + ace_size])
        at += ace_size
    return revision, out


def acl(revision, aces):
    """The bytes of a list of these entries, in this order."""
    body = b"".join(aces)
    if ACL_HEAD.size + len(body) > 0xFFFF:
        raise ValueError("a list past 65535 bytes")
    return ACL_HEAD.pack(revision, 0, ACL_HEAD.size + len(body), len(aces), 0) + body


def own_entries(aces):
    """The list's own entries (not inherited), in order."""
    return [a for a in aces if not a[1] & INHERITED]


def with_ours(data, ours):
    """The list's bytes with the watch's entry put after its own entries and before the inherited ones: every
    other entry kept, in its order."""
    revision, aces = entries(data)
    at = max([i + 1 for i, a in enumerate(aces) if not a[1] & INHERITED] or [0])
    return acl(max(revision, ACL_REVISION), aces[:at] + [ours] + aces[at:])


def without_ours(data, ours):
    """(the list's bytes with the last of the watch's own form among its own entries taken out, True), or (the bytes
    as they were, False) where there is none."""
    revision, aces = entries(data)
    found = [i for i, a in enumerate(aces) if a == ours and not a[1] & INHERITED]
    if not found:
        return data, False
    return acl(revision, aces[:found[-1]] + aces[found[-1] + 1:]), True


def list_problem(owner, dacl, mine, what):
    """A-6 on Windows: why a file or folder (`what`) is not the watch's user's own alone, or None. Its owner must be
    the system, the administrators or the watch's own user (`mine`, a SID's text); no list (anyone may write) is
    refused; each entry in force (not inherit-only) that allows another than those, the owner rights (OW: whoever
    owns) or the creator owner (CO: a placeholder, nothing in force) any right to write, append, delete, change
    the list or the owner is refused; an entry of a kind not judged here is refused; an entry that denies loosens
    nothing."""
    trusted = {SYSTEM_SID, ADMINISTRATORS_SID} | ({mine} if mine else set())
    try:
        owner_text = sid_text(owner)
    except ValueError:
        return "%s: its owner cannot be read" % what
    if owner_text not in trusted:
        return "%s is not the watch's user's own (its owner is %s)" % (what, sid_said(owner_text))
    if dacl is None:
        return "%s has no access list: anyone may write it" % what
    try:
        _, aces = entries(dacl)
    except ValueError as exc:
        return "%s: its access list cannot be read (%s)" % (what, exc)
    for ace in aces:
        kind, flags = ace[0], ace[1]
        if kind == DENIED_ACE:
            continue
        if kind != ALLOWED_ACE:
            return "%s: its access list holds an entry of a kind not judged here (type 0x%x)" % (what, kind)
        if flags & INHERIT_ONLY:
            continue
        mask = struct.unpack_from("<I", ace, 4)[0]
        try:
            sid = sid_text(ace[8:8 + 8 + 4 * ace[9]] if len(ace) > 9 else b"")
        except ValueError:
            return "%s: an entry of its access list names no SID it can read" % what
        if sid in trusted or sid in (OWNER_RIGHTS, CREATOR_OWNER):
            continue
        if mask & WRITE_BITS:
            return "%s may be written by others than its owner (%s)" % (what, sid_said(sid))
    return None


# --- names (decision 7, A-8) ---------------------------------------------------------------------------------------
def plain(name):
    """A name as the events and the system give it, made one form: either separator a backslash, a device prefix
    (\\\\?\\, \\\\.\\, \\??\\) taken off, \\\\?\\UNC\\ a share's \\\\. Its case is kept (the caller compares lower)."""
    text = name.replace("/", "\\")
    for head in ("\\\\?\\", "\\\\.\\", "\\??\\"):
        if text.startswith(head):
            text = text[len(head):]
            if text[:4].lower() == "unc\\":
                text = "\\\\" + text[4:]
            break
    return text.rstrip("\\") if len(text) > 3 else text


def drive_root(path):
    return len(path) == 3 and path[1:] == ":\\"


def share(path):
    return path.startswith("\\\\")


def matched(name, places):
    """(the place, what follows its name - "" for the place itself -, in the event's own case) of the first place a
    name lies in, or None. A place is its prefixes (its long path, its short path, its device path, its volume's
    name, each plain, lower); a name lies in it where it is one, goes on after it with a backslash, or names a stream
    of it (a colon)."""
    text = plain(name)
    low = text.lower()
    for place in places:
        for head in place.get("prefixes") or ():
            if low == head or low.startswith(head + "\\") or low.startswith(head + ":"):
                return place, text[len(head):]
    return None


def done_of(mask):
    """What was done, as the event's access mask says it (WIN_DONE; OTHER_DONE where none of them)."""
    return [word for bit, word in WIN_DONE if mask & bit] or [OTHER_DONE]


def event_fields(chunk, names=("ObjectName",)):
    """{name: its text, entities read} of the event's data named, the first of each; a name absent is not a key."""
    out = {}
    for m in DATA.finditer(chunk):
        if m.group(1) in names and m.group(1) not in out:
            out[m.group(1)] = html.unescape(m.group(2) or "").strip()
    return out


def record_of(text):
    """(the first event's record number, None), (None, None) where the answer holds no event, or (None, why) where it
    holds something that is no event."""
    m = EVENT.search(text or "")
    if m is None:
        rest = COMMENT.sub("", text or "").strip()
        return (None, "wevtutil's answer holds no event and is not empty (%d characters)" % len(rest)) if rest else (
            None, None)
    rid = os_sysmon.RECORD_ID.search(m.group(0))
    return (int(rid.group(1)), None) if rid else (None, "an event with no record number")


def logged(text):
    """The wall seconds of an event's TimeCreated SystemTime (seven digits of a second at most), or None."""
    return protected._wall(text)


def run_wevtutil(args, timeout, helpers, popen=subprocess.Popen, environ=None):
    """(text, None) of one question of the system's own wevtutil (os_sysmon.WEVTUTIL: its fixed path, no shell),
    asked with the arguments as a list, an environment of SystemRoot alone, recorded as the watch's own child, waited
    for at most `timeout` seconds and ended where it is late (recorded on helpers); or (None, why it was not read)."""
    environ = os.environ if environ is None else environ
    env = {"SystemRoot": environ.get("SystemRoot") or "C:\\Windows"}
    options = {"stdin": subprocess.DEVNULL, "stdout": subprocess.PIPE, "stderr": subprocess.PIPE, "env": env}
    if os.name == "nt":
        options["creationflags"] = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    try:
        proc = own.started(popen([os_sysmon.WEVTUTIL] + list(args), **options))
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        return None, "wevtutil could not be run (%s)" % (getattr(exc, "strerror", None) or type(exc).__name__)
    helpers.running[proc.pid] = proc
    if helpers.closed:
        helpers.ended(proc, "the watch was stopping as it started")
        return None, "wevtutil was ended as it started (the watch was stopping)"
    try:
        data, said = proc.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        text = helpers.ended(proc, "did not return in %g s" % timeout) or "ended by the watch's stop"
        return None, "wevtutil did not return in %g s (%s)" % (timeout, text)
    except Exception as exc:
        helpers.ended(proc, "its question failed: %s" % type(exc).__name__)
        return None, "wevtutil was ended before it returned"
    helpers.running.pop(proc.pid, None)
    if proc.returncode != 0:
        lines = (said or b"").decode("utf-8", "replace").strip().splitlines()
        return None, "wevtutil exited %s (%s)" % (proc.returncode, words(lines[0], 200) if lines else "no message")
    return os_sysmon.decode(data or b""), None


def newest_args():
    return ("qe", CHANNEL, "/rd:true", "/c:1", "/f:xml")


def oldest_args():
    return ("qe", CHANNEL, "/c:1", "/f:xml")


def events_args(after, upto, cap=EVENTS_CAP):
    """The question of one round: the file events and the log's words of loss above record `after` and at or below
    `upto`, oldest first, at most cap. Only the watch's own integers are written into it."""
    ids = " or ".join("EventID=%d" % i for i in (FILE_EVENT,) + tuple(sorted(LOSS_EVENTS)))
    query = "*[System[(%s) and EventRecordID>%d and EventRecordID<=%d]]" % (ids, int(after), int(upto))
    return ("qe", CHANNEL, "/q:" + query, "/c:%d" % int(cap), "/f:xml")


# --- the system, as a test replaces it ---------------------------------------------------------------------------
class System:
    """The real system, Windows alone: the calls of advapi32 and kernel32 through ctypes (each with its argtypes and
    restype, its return checked; a failure is a Fault with the call's name and the system's code) and wevtutil. A
    test gives its own with the same methods."""

    def __init__(self, loader=None):
        import ctypes
        from ctypes import wintypes
        self.c, self.w = ctypes, wintypes
        loader = loader or (lambda name: ctypes.WinDLL(name, use_last_error=True))
        adv, k32 = loader("advapi32"), loader("kernel32")
        P, H, D, B = ctypes.c_void_p, wintypes.HANDLE, wintypes.DWORD, wintypes.BOOL

        class LUID(ctypes.Structure):
            _fields_ = [("LowPart", D), ("HighPart", wintypes.LONG)]

        class PRIVILEGE(ctypes.Structure):   # TOKEN_PRIVILEGES of one privilege
            _fields_ = [("PrivilegeCount", D), ("Luid", LUID), ("Attributes", D)]

        class GUID(ctypes.Structure):
            _fields_ = [("Data1", D), ("Data2", wintypes.WORD), ("Data3", wintypes.WORD), ("Data4", ctypes.c_ubyte * 8)]

        class POLICY(ctypes.Structure):      # AUDIT_POLICY_INFORMATION
            _fields_ = [("AuditSubCategoryGuid", GUID), ("AuditingInformation", wintypes.ULONG),
                        ("AuditCategoryGuid", GUID)]

        class FILE_INFO(ctypes.Structure):   # BY_HANDLE_FILE_INFORMATION: 52 bytes, a FILETIME two DWORDs
            _fields_ = [("dwFileAttributes", D), ("ftCreationTime", D * 2), ("ftLastAccessTime", D * 2),
                        ("ftLastWriteTime", D * 2), ("dwVolumeSerialNumber", D), ("nFileSizeHigh", D),
                        ("nFileSizeLow", D), ("nNumberOfLinks", D), ("nFileIndexHigh", D), ("nFileIndexLow", D)]
        if ctypes.sizeof(FILE_INFO) != 52 or ctypes.sizeof(POLICY) != 36 or ctypes.sizeof(PRIVILEGE) != 16:
            raise OSError(0, "a structure of the system is not of its size here")
        self.LUID, self.PRIVILEGE, self.GUID, self.POLICY, self.FILE_INFO = LUID, PRIVILEGE, GUID, POLICY, FILE_INFO

        def fn(dll, name, restype, *argtypes):
            f = getattr(dll, name)
            f.restype, f.argtypes = restype, list(argtypes)
            return f
        ptr = ctypes.POINTER
        self.ImpersonateSelf = fn(adv, "ImpersonateSelf", B, ctypes.c_int)
        self.RevertToSelf = fn(adv, "RevertToSelf", B)
        self.OpenThreadToken = fn(adv, "OpenThreadToken", B, H, D, B, ptr(H))
        self.OpenProcessToken = fn(adv, "OpenProcessToken", B, H, D, ptr(H))
        self.LookupPrivilegeValueW = fn(adv, "LookupPrivilegeValueW", B, wintypes.LPCWSTR, wintypes.LPCWSTR, ptr(LUID))
        self.AdjustTokenPrivileges = fn(adv, "AdjustTokenPrivileges", B, H, B, ptr(PRIVILEGE), D, P, P)
        self.GetTokenInformation = fn(adv, "GetTokenInformation", B, H, ctypes.c_int, P, D, ptr(D))
        self.GetNamedSecurityInfoW = fn(adv, "GetNamedSecurityInfoW", D, wintypes.LPCWSTR, ctypes.c_int, D, ptr(P),
                                        ptr(P), ptr(P), ptr(P), ptr(P))
        self.SetNamedSecurityInfoW = fn(adv, "SetNamedSecurityInfoW", D, wintypes.LPWSTR, ctypes.c_int, D, P, P, P, P)
        self.GetSecurityInfo = fn(adv, "GetSecurityInfo", D, H, ctypes.c_int, D, ptr(P), ptr(P), ptr(P), ptr(P), ptr(P))
        self.GetSecurityDescriptorControl = fn(adv, "GetSecurityDescriptorControl", B, P, ptr(wintypes.WORD), ptr(D))
        self.IsValidAcl = fn(adv, "IsValidAcl", B, P)
        self.AuditQuerySystemPolicy = fn(adv, "AuditQuerySystemPolicy", wintypes.BOOLEAN, ptr(GUID), wintypes.ULONG,
                                         ptr(ptr(POLICY)))
        self.AuditSetSystemPolicy = fn(adv, "AuditSetSystemPolicy", wintypes.BOOLEAN, ptr(POLICY), wintypes.ULONG)
        self.AuditFree = fn(adv, "AuditFree", None, P)
        self.GetCurrentThread = fn(k32, "GetCurrentThread", H)
        self.GetCurrentProcess = fn(k32, "GetCurrentProcess", H)
        self.CloseHandle = fn(k32, "CloseHandle", B, H)
        self.LocalFree = fn(k32, "LocalFree", P, P)
        self.CreateFileW = fn(k32, "CreateFileW", H, wintypes.LPCWSTR, D, D, P, D, D, H)
        self.GetFileInformationByHandle = fn(k32, "GetFileInformationByHandle", B, H, ptr(FILE_INFO))
        self.GetFileAttributesW = fn(k32, "GetFileAttributesW", D, wintypes.LPCWSTR)
        self.GetDriveTypeW = fn(k32, "GetDriveTypeW", wintypes.UINT, wintypes.LPCWSTR)
        self.GetVolumeInformationW = fn(k32, "GetVolumeInformationW", B, wintypes.LPCWSTR, wintypes.LPWSTR, D, ptr(D),
                                        ptr(D), ptr(D), wintypes.LPWSTR, D)
        self.GetShortPathNameW = fn(k32, "GetShortPathNameW", D, wintypes.LPCWSTR, wintypes.LPWSTR, D)
        self.GetLongPathNameW = fn(k32, "GetLongPathNameW", D, wintypes.LPCWSTR, wintypes.LPWSTR, D)
        self.QueryDosDeviceW = fn(k32, "QueryDosDeviceW", D, wintypes.LPCWSTR, wintypes.LPWSTR, D)
        self.GetVolumeNameForVolumeMountPointW = fn(k32, "GetVolumeNameForVolumeMountPointW", B, wintypes.LPCWSTR,
                                                    wintypes.LPWSTR, D)
        self.helpers = os_sysmon.Helpers()
        self.invalid = ctypes.c_void_p(-1).value

    # the privilege, for one call alone ---------------------------------------------------------------------------
    def _error(self):
        return self.c.get_last_error()

    def privileged(self, call):
        """call() with SeSecurityPrivilege enabled on this thread's own copy of the process's token alone
        (ImpersonateSelf, SecurityImpersonation), and RevertToSelf after it, always. Fault where the privilege is
        not held (ERROR_NOT_ALL_ASSIGNED, 1300) or a call of it fails."""
        c, w = self.c, self.w
        if not self.ImpersonateSelf(2):   # SecurityImpersonation
            raise Fault("ImpersonateSelf", self._error())
        failed = None
        try:
            token = w.HANDLE()
            if not self.OpenThreadToken(self.GetCurrentThread(), 0x0020 | 0x0008, True, c.byref(token)):
                raise Fault("OpenThreadToken", self._error())   # TOKEN_ADJUST_PRIVILEGES | TOKEN_QUERY
            try:
                luid = self.LUID()
                if not self.LookupPrivilegeValueW(None, "SeSecurityPrivilege", c.byref(luid)):
                    raise Fault("LookupPrivilegeValueW", self._error())
                asked = self.PRIVILEGE(1, luid, 0x2)   # SE_PRIVILEGE_ENABLED
                c.set_last_error(0)
                if not self.AdjustTokenPrivileges(token, False, c.byref(asked), 0, None, None):
                    raise Fault("AdjustTokenPrivileges", self._error())
                if self._error() == 1300:
                    raise Fault("AdjustTokenPrivileges", 1300, ": the privilege to manage auditing"
                                " (SeSecurityPrivilege) is not held: an administrator's elevated run, or the service,"
                                " holds it")
                return call()
            finally:
                if not self.CloseHandle(token):
                    failed = Fault("CloseHandle", self._error())
        finally:
            if not self.RevertToSelf():
                raise Fault("RevertToSelf", self._error(), ": this thread may still hold the privilege")
            if failed is not None:
                raise failed

    # the audit policy ---------------------------------------------------------------------------------------------
    def _guid(self):
        g = FILE_SYSTEM_GUID.split("-")
        tail = bytes.fromhex(g[3] + g[4])
        return self.GUID(int(g[0], 16), int(g[1], 16), int(g[2], 16), (self.c.c_ubyte * 8)(*tail))

    def _policy(self):
        c = self.c
        out = c.POINTER(self.POLICY)()
        if not self.AuditQuerySystemPolicy(c.byref(self._guid()), 1, c.byref(out)):
            raise Fault("AuditQuerySystemPolicy", self._error())
        if not out:
            raise Fault("AuditQuerySystemPolicy", 0, ": no answer")
        try:
            got = out[0]
            if bytes(got.AuditSubCategoryGuid) != bytes(self._guid()):
                raise Fault("AuditQuerySystemPolicy", 0, ": the answer is of another subcategory")
            return self.POLICY(got.AuditSubCategoryGuid, got.AuditingInformation, got.AuditCategoryGuid)
        finally:
            self.AuditFree(out)

    def audit_policy(self):
        """The subcategory "File System"'s setting: SUCCESS and FAILURE bits."""
        return self.privileged(lambda: int(self._policy().AuditingInformation) & (SUCCESS | FAILURE))

    def set_audit_policy(self, value):
        def call():
            info = self._policy()
            info.AuditingInformation = value
            if not self.AuditSetSystemPolicy(self.c.byref(info), 1):
                raise Fault("AuditSetSystemPolicy", self._error())
        self.privileged(call)

    # the audit list ------------------------------------------------------------------------------------------------
    def audit_list(self, path):
        """(the descriptor's control bits, the audit list's bytes or None where it has none) of a path."""
        c = self.c

        def call():
            sacl, sd = c.c_void_p(), c.c_void_p()
            code = self.GetNamedSecurityInfoW(path, 1, 0x8, None, None, None, c.byref(sacl), c.byref(sd))
            if code != 0:   # SE_FILE_OBJECT, SACL_SECURITY_INFORMATION
                raise Fault("GetNamedSecurityInfoW", code)
            try:
                control, revision = self.w.WORD(), self.w.DWORD()
                if not self.GetSecurityDescriptorControl(sd, c.byref(control), c.byref(revision)):
                    raise Fault("GetSecurityDescriptorControl", self._error())
                data = None
                if sacl.value:
                    size = c.c_uint16.from_address(sacl.value + 2).value
                    if size < ACL_HEAD.size:
                        raise Fault("GetNamedSecurityInfoW", 0, ": an audit list of %d bytes" % size)
                    data = c.string_at(sacl.value, size)
                return int(control.value), data
            finally:
                if self.LocalFree(sd):
                    raise Fault("LocalFree", self._error())
        return self.privileged(call)

    def set_audit_list(self, path, data, protect):
        """The path's audit list set to these bytes (SACL_SECURITY_INFORMATION and its protection as asked), the
        system writing what it inherits into what is inside (SetNamedSecurityInfoW)."""
        c = self.c
        buf = c.create_string_buffer(bytes(data), len(data))
        if not self.IsValidAcl(buf):
            raise Fault("IsValidAcl", 0, ": the list made is not one the system takes")
        info = 0x8 | (0x40000000 if protect else 0x10000000)   # SACL_, PROTECTED_SACL_ / UNPROTECTED_SACL_SECURITY_INFO

        def call():
            code = self.SetNamedSecurityInfoW(c.create_unicode_buffer(path), 1, info, None, None, None, buf)
            if code != 0:
                raise Fault("SetNamedSecurityInfoW", code)
        self.privileged(call)

    # the disk ------------------------------------------------------------------------------------------------------
    def attributes(self, path):
        """The path's attributes; FileNotFoundError where it is not there; Fault otherwise."""
        got = self.GetFileAttributesW(path)
        if got == 0xFFFFFFFF:
            code = self._error()
            if code in NOT_FOUND:
                raise FileNotFoundError(code, "not there")
            raise Fault("GetFileAttributesW", code)
        return int(got)

    def _open(self, path, access, folder):
        flags = 0x00200000 | (0x02000000 if folder else 0)   # FILE_FLAG_OPEN_REPARSE_POINT, _BACKUP_SEMANTICS
        handle = self.CreateFileW(path, access, 0x1 | 0x2 | 0x4, None, 3, flags, None)   # share all, OPEN_EXISTING
        if handle is None or handle == self.invalid:
            code = self._error()
            if code in NOT_FOUND:
                raise FileNotFoundError(code, "not there")
            raise Fault("CreateFileW", code)
        return handle

    def _info(self, handle):
        info = self.FILE_INFO()
        if not self.GetFileInformationByHandle(handle, self.c.byref(info)):
            raise Fault("GetFileInformationByHandle", self._error())
        return info

    def ident(self, path):
        """(attributes, (volume, index)) of the path itself, through one handle that does not follow a link."""
        handle = self._open(path, 0x80, True)   # FILE_READ_ATTRIBUTES
        try:
            info = self._info(handle)
            return int(info.dwFileAttributes), (int(info.dwVolumeSerialNumber),
                                                (int(info.nFileIndexHigh) << 32) | int(info.nFileIndexLow))
        finally:
            self.CloseHandle(handle)

    def secured(self, path, folder, most=0):
        """{"attributes", "owner" (a SID's bytes), "list" (the access list's bytes or None), "data" (a file's first
        `most` bytes, else None)} of a path, all through one handle on the name itself that does not follow a link."""
        c = self.c
        handle = self._open(path, 0x20000 | 0x80 | (0 if folder else 0x1), folder)   # READ_CONTROL, attributes, data
        closed = False
        try:
            info = self._info(handle)
            owner, dacl, sd = c.c_void_p(), c.c_void_p(), c.c_void_p()
            code = self.GetSecurityInfo(handle, 1, 0x1 | 0x4, c.byref(owner), None, c.byref(dacl), None, c.byref(sd))
            if code != 0:   # OWNER_ and DACL_SECURITY_INFORMATION
                raise Fault("GetSecurityInfo", code)
            try:
                sid = c.string_at(owner.value, 8 + 4 * c.c_ubyte.from_address(owner.value + 1).value) \
                    if owner.value else b""
                listed = None
                if dacl.value:
                    listed = c.string_at(dacl.value, c.c_uint16.from_address(dacl.value + 2).value)
            finally:
                if self.LocalFree(sd):
                    raise Fault("LocalFree", self._error())
            data = None
            attributes = int(info.dwFileAttributes)
            if not folder and not attributes & (DIRECTORY | REPARSE):
                import msvcrt
                fd = msvcrt.open_osfhandle(handle, os.O_RDONLY)
                closed = True   # the descriptor owns the handle now
                try:
                    data = b""
                    while len(data) < most:
                        got = os.read(fd, most - len(data))
                        if not got:
                            break
                        data += got
                finally:
                    os.close(fd)
            return {"attributes": attributes, "owner": sid, "list": listed, "data": data}
        finally:
            if not closed:
                self.CloseHandle(handle)

    def facts(self, path):
        """{"type": the drive's type, "fs": its file system's name, "flags": its flags, "device", "volume", "short",
        "long"} of a place on a drive: the first three required (Fault), the rest None where the system gives none."""
        c, w = self.c, self.w
        root = path[:3]
        out = {"type": int(self.GetDriveTypeW(root)), "device": None, "volume": None, "short": None, "long": None}
        flags, name = w.DWORD(), c.create_unicode_buffer(64)
        if not self.GetVolumeInformationW(root, None, 0, None, None, c.byref(flags), name, 64):
            raise Fault("GetVolumeInformationW", self._error())
        out.update(fs=name.value, flags=int(flags.value))
        buf = c.create_unicode_buffer(1024)
        if self.QueryDosDeviceW(path[:2], buf, 1024):
            out["device"] = buf.value or None
        buf = c.create_unicode_buffer(64)
        if self.GetVolumeNameForVolumeMountPointW(root, buf, 64):
            out["volume"] = buf.value or None
        buf = c.create_unicode_buffer(32768)
        got = self.GetShortPathNameW(path, buf, 32768)
        if 0 < got < 32768:
            out["short"] = buf.value
        buf = c.create_unicode_buffer(32768)
        got = self.GetLongPathNameW(path, buf, 32768)
        if 0 < got < 32768:
            out["long"] = buf.value
        return out

    def own_sid(self):
        """The SID's text of the process's own user (its token's TokenUser), or None."""
        c, w = self.c, self.w
        token = w.HANDLE()
        if not self.OpenProcessToken(self.GetCurrentProcess(), 0x0008, c.byref(token)):   # TOKEN_QUERY
            return None
        try:
            size = w.DWORD()
            self.GetTokenInformation(token, 1, None, 0, c.byref(size))   # TokenUser: its size first
            if not 0 < size.value <= 4096:
                return None
            buf = c.create_string_buffer(size.value)
            if not self.GetTokenInformation(token, 1, buf, size.value, c.byref(size)):
                return None
            at = c.c_void_p.from_buffer(buf).value
            if not at:
                return None
            return sid_text(c.string_at(at, 8 + 4 * c.c_ubyte.from_address(at + 1).value))
        except ValueError:
            return None
        finally:
            self.CloseHandle(token)

    # the log -------------------------------------------------------------------------------------------------------
    def log(self, args, timeout):
        return run_wevtutil(args, timeout, self.helpers)

    def close(self, why):
        return self.helpers.end(why)

    @staticmethod
    def pid():
        return os.getpid()

    @staticmethod
    def wall():
        return time.time()

    @staticmethod
    def mono():
        return time.monotonic()


# --- the feed: one per watch --------------------------------------------------------------------------------------
class Feed:
    """The watch's side on Windows, one per watch, with the face of protected.Feed: round() from the reader's thread
    (its dict: "file", "places", "reaches", "episode", "counts", "left", "changed", "gone", and "holes": [(label or
    None, kind, words)], each a hole of the result said by the watch), close() from any thread. path: the places
    file; system: the System (a test's), or None: one made at the first round that names a place, by make()."""

    SECTION = "PROTECTED PATHS (Windows; ADR-0014):"
    HOW = ("an audit entry of the watch's own on each place, and the Security log's file events read each round by"
           " wevtutil; it tells, it refuses nothing")
    WHO = "the watch's reading"
    UNREAD_WHAT = "event(s) of the Security log"
    STOP_WORDS = "the protected places at the stop: %s"
    COUNT_KEYS = ("read", "named", "others", "own", "cut", "mark", "audit", "entries", "not_seen")
    JUDGED = ("judged: a reach of a protected place (read, written, appended, an entry removed, removed or renamed - a"
              " folder's read is a listing, its written a file put in it, its appended a folder made in it; a rename"
              " is told as removed or renamed of the old name and written of the folder) by a process of a tree the"
              " watch holds - its root, a process act of it at the round's sample, a child it kept, or on Windows"
              " with Sysmon a child its events 1 tell - is a line of the tree's own (source os, tool file) and"
              " PROTECTED-PATH (high); a reach by a process the watch's record of processes does not hold, after one"
              " round's wait, is a line of the record and PROTECTED-PATH-UNPLACED; a reach by a process of no tree"
              " the watch holds is not kept; an event that names no place is read no further. Not judged: a name the"
              " event gives that mixes short and long names, or that reaches the place through a hard link or a"
              " junction outside it; a file inside whose audit list takes nothing from the place's; a short process"
              " that ended before the round where no Sysmon tells its start (not placed, said). Each reach's time is"
              " the log's; nothing here refuses an open (D-1)")

    def __init__(self, path, system=None, make=None, timeout=None):
        self.path = path
        self.state_path = os.path.join(os.path.dirname(path), STATE_NAME)
        self.system, self.make, self.system_why = system, make or System, None
        self.timeout = LOG_SECONDS if timeout is None else timeout
        self.lock = threading.Lock()
        self.closed = None
        self.ident = self.problem = None
        self.read_once, self.gone = False, []
        self.places = []
        self.did = {"audit": None, "entries": {}}   # what this watch set on the machine, kept in STATE_NAME
        self.left_read = False
        self.audit = None            # the subcategory's success: True, False, or None not read
        self.audit_why = None
        self.mine = None             # the watch's own user's SID text (A-6), read once
        self.mark = None             # the Security log's record the next reading starts above
        self.audit_taken = False     # E4: another turned it off after this watch saw it on: not turned on again
        self.holes, self.said = [], []
        self.since = None
        self.cut_last = False
        self.close_holes = []
        self.counts = {"read": 0, "named": 0, "others": 0, "own": 0, "cut": 0, "unread": {}}

    def set_every(self, every):
        """One question of the log waits at most half the watch's interval, and LOG_SECONDS (not measured: how long
        wevtutil takes on a busy Security log; a late one is ended and said, and the next round asks again)."""
        if isinstance(every, (int, float)) and every > 0:
            self.timeout = min(LOG_SECONDS, every / 2.0)

    # the system ----------------------------------------------------------------------------------------------------
    def _ready(self):
        """The system made once (None) or why not (every place NOT protected, said)."""
        if self.system is None and self.system_why is None:
            try:
                self.system = self.make()
            except Exception as exc:
                self.system_why = NO_SYSTEM % words(_flat(exc))
        if self.system is not None and self.mine is None:
            try:
                self.mine = self.system.own_sid() or ""
            except Exception:
                self.mine = ""
        return self.system_why

    def _now(self):
        return self.system.mono() if self.system is not None else time.monotonic()

    def _stamp(self):
        return protected.stamp(self.system.wall() if self.system is not None else time.time())

    def _hole(self, label, kind, text):
        self.holes.append((label, kind, text))

    # the places file and the watch's own state (A-6) ------------------------------------------------------------
    def read_judged(self, path, most):
        """(the bytes of a file of the watch's home, None), (None, None) where it is not there, or (None, why it is
        not used): it and its folder read through one handle that follows no link, each the watch's user's own
        alone (list_problem)."""
        try:
            folder = self.system.secured(os.path.dirname(path), True)
        except FileNotFoundError:
            return None, "its folder is not there"
        except OSError as exc:
            return None, "its folder cannot be read (%s)" % words(exc.strerror or _flat(exc))
        if folder["attributes"] & REPARSE or not folder["attributes"] & DIRECTORY:
            return None, "its folder is a link, or not a folder (a link is not followed)"
        why = list_problem(folder["owner"], folder["list"], self.mine, "its folder")
        if why:
            return None, why
        try:
            got = self.system.secured(path, False, most + 1)
        except FileNotFoundError:
            return None, None
        except OSError as exc:
            return None, "it cannot be opened (%s)" % words(exc.strerror or _flat(exc))
        if got["attributes"] & REPARSE:
            return None, "it is a link (a link is not followed)"
        if got["attributes"] & DIRECTORY or got["data"] is None:
            return None, "it is not a regular file"
        why = list_problem(got["owner"], got["list"], self.mine, "it")
        if why:
            return None, why
        if len(got["data"]) > most:
            return None, "it holds more than %d bytes" % most
        return got["data"], None

    def read_places(self):
        """(places, None) where the file is read and of its form; ([], None) where there is none; (None, why)."""
        data, why = self.read_judged(self.path, protected.PLACES_FILE_MAX)
        if why is not None:
            return None, why
        if data is None:
            return [], None
        try:
            doc = json.loads(data.decode("utf-8"))
        except (UnicodeDecodeError, ValueError, RecursionError):
            return None, "it is not JSON in UTF-8"
        return protected.judge_places(doc, protected.WINDOWS)

    def _file(self):
        """Reads the places file where it changed (its identity, size and time, read without following a link);
        True where the places changed."""
        try:
            st = os.lstat(self.path)
            ident = (st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns)
        except FileNotFoundError:
            ident = None
        except OSError as exc:
            ident = ("unreadable", exc.errno)
        if self.read_once and ident == self.ident:
            return False
        self.read_once, self.ident = True, ident
        if ident is None:   # no file: nothing is named, and nothing of the system is made for it
            places, problem = [], None
        elif self._ready() is not None:
            places, problem = None, self.system_why
        else:
            places, problem = self.read_places()
        before = [(p["label"], p["key"]) for p in self.places]
        if ident is None and problem is None and before:   # A-6: gone after it named places: a hole by each label
            self.gone = [label for label, _ in before]
        self.problem = problem
        now, kept = [], {p["key"]: p for p in self.places}
        for p in (places if problem is None else []):
            key = p["path"].lower()
            old = kept.get(key)
            if old is not None and old["label"] == p["label"]:
                now.append(old)
                continue
            now.append({"label": p["label"], "path": p["path"], "key": key, "state": protected.NOT_PROTECTED,
                        "why": "not set yet", "since": self._stamp(), "file": None, "set": False, "ident": None,
                        "prefixes": [plain(p["path"]).lower()], "retry_at": None, "held": False})
        self.places = now
        return before != [(p["label"], p["key"]) for p in self.places]

    def _state_write(self):
        """The watch's own state written whole (a file beside it, then put in its place); why not, or None."""
        doc = {"v": STATE_VERSION, "audit": self.did["audit"],
               "entries": [{"path": e["path"], "file": bool(e["file"]), "label": e["label"]}
                           for e in self.did["entries"].values()]}
        temp = self.state_path + ".new"
        try:
            with open(temp, "w", encoding="utf-8") as handle:
                handle.write(json.dumps(doc, ensure_ascii=True, sort_keys=True))
            os.replace(temp, self.state_path)
        except OSError as exc:
            return words(exc.strerror or _flat(exc))
        return None

    def _state_read(self):
        """The state a watch before this one left (what it set and did not take back): (doc, None) or (None, why)."""
        data, why = self.read_judged(self.state_path, protected.PLACES_FILE_MAX)
        if why is not None or data is None:
            return None, why
        try:
            doc = json.loads(data.decode("utf-8"))
        except (UnicodeDecodeError, ValueError, RecursionError):
            return None, "it is not JSON in UTF-8"
        ok = (isinstance(doc, dict) and set(doc) == {"v", "audit", "entries"} and doc["v"] == STATE_VERSION
              and (doc["audit"] is None or isinstance(doc["audit"], dict) and set(doc["audit"]) == {"before"}
                   and protected._num(doc["audit"]["before"]))
              and isinstance(doc["entries"], list) and len(doc["entries"]) <= 4 * protected.PLACES_MAX
              and all(isinstance(e, dict) and set(e) == {"path", "file", "label"} and isinstance(e["file"], bool)
                      and protected.windows_path_problem(e["path"]) is None
                      and protected.label_problem(e["label"]) is None for e in doc["entries"]))
        return (doc, None) if ok else (None, "it is not of its form")

    def _left_behind(self):
        """At the first round: what a watch before this one set and did not take back (it died) - its entries on
        places not named now removed, those named now taken as this watch's own; its audit turned off where no place
        is named, else taken as this watch's to turn off."""
        doc, why = self._state_read()
        if doc is None:
            self._hole(None, "state", "the watch's own state %s, of what a watch before it set, is not used (%s):"
                       " what that watch set may be left on the machine" % (words(self.state_path), why))
            return
        named = {p["key"] for p in self.places}
        for e in doc["entries"]:
            key = e["path"].lower()
            self.did["entries"][key] = {"path": e["path"], "file": e["file"], "label": e["label"]}
            if key not in named:
                self._remove(key, "left by a watch before this one, which did not end")
        if doc["audit"] is not None:
            self.did["audit"] = {"before": doc["audit"]["before"]}
            if not self.places:
                self._audit_back("turned on by a watch before this one, which did not end")
        why = self._state_write()
        if why:
            self._hole(None, "state", "the watch's own state could not be written (%s)" % why)

    # the audit policy (decision 4, E1) -------------------------------------------------------------------------
    def _audit_read(self):
        try:
            value = self.system.audit_policy()
        except Exception as exc:
            self.audit, self.audit_why = None, "the audit policy could not be read (%s)" % words(_flat(exc))
            return None
        self.audit, self.audit_why = bool(value & SUCCESS), None
        return value

    def _audit_on(self):
        """None where the subcategory's success is on (turned on here where it was off, remembered first), else why."""
        value = self._audit_read()
        if value is None:
            return self.audit_why
        if value & SUCCESS:
            return None
        if self.audit_taken:
            return AUDIT_OFF
        self.did["audit"] = {"before": int(value)}
        why = self._state_write()
        if why:
            self.did["audit"] = None
            return NO_STATE % why
        try:
            self.system.set_audit_policy((value & FAILURE) | SUCCESS)
            back = self.system.audit_policy()
        except Exception as exc:
            back, failed = None, words(_flat(exc))
        else:
            failed = None if back & SUCCESS else "read back off: an organisation's own policy may be above it"
        if failed:
            self.did["audit"] = None
            self._state_write()
            self.audit = False
            return AUDIT_REFUSED % failed
        self.audit = True
        self.said.append("the audit of the file system turned on by the watch (it was off; it is turned off at the"
                         " end)")
        return None

    def _audit_back(self, why):
        """The subcategory's success turned off again, the failure setting left as it is now, where this watch (or
        the one before it) turned it on; said, or a hole."""
        did = self.did["audit"]
        if did is None:
            return
        self.did["audit"] = None
        try:
            value = self.system.audit_policy()
            if value & SUCCESS and not did["before"] & SUCCESS:
                self.system.set_audit_policy((value & FAILURE) or NONE)
                if self.system.audit_policy() & SUCCESS:
                    raise Fault("AuditSetSystemPolicy", 0, ": read back still on")
                self.said.append("the audit of the file system turned off again (%s)" % why)
            else:
                self.said.append("the audit of the file system was already off (%s): nothing was turned" % why)
        except Exception as exc:
            self._hole(None, "audit back", "the audit of the file system, which the watch turned on, could not be"
                       " turned off again (%s): it is left on" % words(_flat(exc)))
        why = self._state_write()
        if why:
            self._hole(None, "state", "the watch's own state could not be written (%s)" % why)

    # the entry (E2) --------------------------------------------------------------------------------------------
    def _set(self, place, why, retry=False, keep=False):
        with_state = place["state"] != protected.NOT_PROTECTED or place["why"] != why
        place.update(state=protected.NOT_PROTECTED, why=why, retry_at=self._now() + RETRY_SECONDS if retry else None)
        if with_state:
            place["since"] = self._stamp()
        if not keep:
            place["set"] = False

    def _watched(self, place):
        if place["state"] != protected.WATCHED:
            place.update(state=protected.WATCHED, why=None, since=self._stamp())
        place["retry_at"] = None

    def _overlap(self, place):
        mine = place["prefixes"][0] + "\\"
        for other in self.places:
            if other is place:
                return None
            theirs = other["prefixes"][0] + "\\"
            if mine.startswith(theirs) or theirs.startswith(mine):
                return other["label"]
        return None

    def _walk(self, path):
        """The place's own attributes, each folder above it held to be no link; raises protected.NotPlace."""
        parts = path[3:].split("\\")
        for i in range(len(parts)):
            here = path[:3] + "\\".join(parts[:i + 1])
            try:
                got = self.system.attributes(here)
            except FileNotFoundError:
                raise protected.NotPlace(NOT_THERE % "ERROR_FILE_NOT_FOUND", soft=True)
            except OSError as exc:
                raise protected.NotPlace(NOT_THERE % words(exc.strerror or _flat(exc)))
            if got & REPARSE:
                raise protected.NotPlace(A_LINK % "a reparse point", soft=True)
            if i < len(parts) - 1 and not got & DIRECTORY:
                raise protected.NotPlace(NOT_THERE % "a part above it is not a folder", soft=True)
        return got

    def _protect(self, place):
        """E2: the place checked, the audit on, its entry set and read back; or NOT protected, said."""
        path = place["path"]
        if drive_root(path):
            return self._set(place, A_ROOT)
        if share(path):
            return self._set(place, ON_A_SHARE % "a path of a server's")
        other = self._overlap(place)
        if other is not None:
            return self._set(place, OVERLAP % words(other, protected.LABEL_MAX))
        try:
            facts = self.system.facts(path)
        except Exception as exc:
            return self._set(place, NOT_THERE % words(_flat(exc)), retry=True)
        if facts["type"] == DRIVE_REMOTE:
            return self._set(place, ON_A_SHARE % "a drive the system names remote")
        if facts["type"] not in (DRIVE_FIXED, DRIVE_REMOVABLE):
            return self._set(place, DRIVE_KIND % facts["type"])
        if not (facts.get("flags") or 0) & PERSISTENT_ACLS:
            return self._set(place, NO_LISTS % words(facts.get("fs") or "not named", 40))
        try:
            attributes = self._walk(path)
            got = self.system.ident(path)
        except protected.NotPlace as exc:
            return self._set(place, str(exc))
        except FileNotFoundError:
            return self._set(place, NOT_THERE % "ERROR_FILE_NOT_FOUND")
        except OSError as exc:
            return self._set(place, NOT_THERE % words(exc.strerror or _flat(exc)), retry=True)
        if got[0] & REPARSE:
            return self._set(place, A_LINK % "a reparse point")
        place["file"] = not attributes & DIRECTORY
        ours = ACE_FILE if place["file"] else ACE_FOLDER
        prefixes = [plain(path).lower()]
        for extra in (facts.get("long"), facts.get("short"),
                      (facts.get("device") or "") + path[2:] if facts.get("device") else None,
                      (facts.get("volume") or "").rstrip("\\") + path[2:] if facts.get("volume") else None):
            if extra and plain(extra).lower() not in prefixes:
                prefixes.append(plain(extra).lower())
        place["prefixes"] = prefixes
        why = self._audit_on()
        if why:
            return self._set(place, why, retry=True)
        try:
            control, data = self.system.audit_list(path)
            _, aces = entries(data)
        except FileNotFoundError:
            return self._set(place, NOT_THERE % "ERROR_FILE_NOT_FOUND")
        except Exception as exc:
            return self._set(place, NOT_SET % words(_flat(exc)), retry=True)
        foreign = [a[0] for a in aces if a[0] in OTHER_KINDS]
        if foreign:
            return self._set(place, OTHER_KIND % foreign[0])
        before = own_entries(aces)
        if ours in before:
            if place["key"] in self.did["entries"]:   # a watch before this one set it, and this place is named now
                place.update(set=True, ident=got[1])
                self._watched(place)
                self.said.append('the protected place "%s": its entry, set by a watch before this one, taken as this'
                                 " watch's own" % words(place["label"], protected.LABEL_MAX))
                return None
            return self._set(place, NOT_OURS)
        if self.mark is None:
            self._mark_now()
        self.did["entries"][place["key"]] = {"path": path, "file": place["file"], "label": place["label"]}
        why = self._state_write()
        if why:
            del self.did["entries"][place["key"]]
            return self._set(place, NO_STATE % why, retry=True)
        try:
            self.system.set_audit_list(path, with_ours(data, ours), bool(control & SE_SACL_PROTECTED))
            _, after = entries(self.system.audit_list(path)[1])
            mine = own_entries(after)
            if [a for a in mine if a != ours] != [a for a in before if a != ours] or mine.count(ours) != 1:
                raise Fault("SetNamedSecurityInfoW", 0, ": read back, the list's own entries are not those of before"
                            " and the watch's own once")
        except Exception as exc:   # taken off again where it was set and not read back as asked
            self._remove(place["key"], "its setting was not read back as asked")
            return self._set(place, NOT_SET % words(_flat(exc)), retry=True)
        place.update(set=True, ident=got[1])
        self._watched(place)
        return None

    def _remove(self, key, why):
        """The watch's entry taken off the path it was set on (the last of its form among the path's own entries),
        read back; said, or a hole. The state forgets it either way: what could not be taken off is said."""
        e = self.did["entries"].get(key)
        if e is None:
            return
        ours = ACE_FILE if e["file"] else ACE_FOLDER
        name = 'the protected place "%s"' % words(e["label"], protected.LABEL_MAX)
        try:
            control, data = self.system.audit_list(e["path"])
            new, found = without_ours(data, ours)
            if not found:
                self.said.append("the watch's entry on %s was already gone (%s)" % (name, why))
            else:
                _, aces = entries(data)
                self.system.set_audit_list(e["path"], new, bool(control & SE_SACL_PROTECTED))
                _, after = entries(self.system.audit_list(e["path"])[1])
                left = own_entries(aces)
                left.reverse()
                left.remove(ours)
                left.reverse()
                if own_entries(after) != left:
                    raise Fault("SetNamedSecurityInfoW", 0, ": read back, the list's own entries are not those of"
                                " before without the watch's")
                self.said.append("the watch's entry removed from %s (%s)" % (name, why))
        except FileNotFoundError:
            self._hole(e["label"], "entry left", "the watch's entry on %s could not be removed: it is not there (%s);"
                       " where it was moved, the entry is left on it" % (name, why))
        except Exception as exc:
            self._hole(e["label"], "entry left", "the watch's entry on %s could not be removed (%s; %s): it is left on"
                       " it" % (name, words(_flat(exc)), why))
        del self.did["entries"][key]
        failed = self._state_write()
        if failed:
            self._hole(None, "state", "the watch's own state could not be written (%s)" % failed)

    def _hold(self, place):
        """E4, at every round: a place set held to the folder or file it was set on and to its entry."""
        kind = "file" if place["file"] else "folder"
        try:
            got = self.system.ident(place["path"])
            same = got[1] == place["ident"] and not got[0] & REPARSE
        except FileNotFoundError:
            got, same = None, False
        except OSError as exc:
            return self._set(place, NOT_THERE % words(exc.strerror or _flat(exc)), retry=True, keep=True)
        if not same:
            self._hole(place["label"], "left", LEFT_MAYBE % (kind, words(place["label"], protected.LABEL_MAX)))
            self.did["entries"].pop(place["key"], None)
            self._state_write()
            if got is None:
                return self._set(place, NOT_THERE % "ERROR_FILE_NOT_FOUND")
            self._set(place, ELSEWHERE % kind)
            return self._protect(place)
        try:
            _, aces = entries(self.system.audit_list(place["path"])[1])
        except Exception as exc:
            return self._set(place, "its audit list could not be read (%s)" % words(_flat(exc)), retry=True,
                             keep=True)
        if (ACE_FILE if place["file"] else ACE_FOLDER) not in own_entries(aces):
            self.did["entries"].pop(place["key"], None)
            self._state_write()
            place["held"] = True
            return self._set(place, GONE)
        if self.audit is False:
            return self._set(place, AUDIT_OFF, keep=True)
        if self.audit is None:
            return self._set(place, self.audit_why or "the audit policy could not be read", keep=True)
        self._watched(place)

    # the round -----------------------------------------------------------------------------------------------------
    def _reconcile(self):
        if self.system is None and not self.places:
            return
        named = {p["key"] for p in self.places}
        for key in list(self.did["entries"]):
            if key not in named:
                self._remove(key, "no longer named")
        if not self.places:
            self._audit_back("no place is named")
            return
        if self._ready() is not None:
            for p in self.places:
                self._set(p, self.system_why)
            return
        before = self.audit
        if any(p["set"] for p in self.places):
            value = self._audit_read()
            if value is not None and not value & SUCCESS and self.did["audit"] is not None:
                self.did["audit"] = None   # another turned it off: not this watch's to turn off any more
                self._state_write()
            if before is not False and self.audit is False:
                self.audit_taken = True
                self._hole(None, "audit off", "the audit of the file system was turned off by another: nothing of"
                           " the places is told while it is off")
        now = self._now()
        for p in self.places:
            if p["set"]:
                self._hold(p)
            elif not p["held"] and (p["retry_at"] is None or now >= p["retry_at"]):
                self._protect(p)

    def _mark_now(self):
        text, failed = self.system.log(newest_args(), self.timeout)
        rid, bad = record_of(text) if failed is None else (None, failed)
        if bad is not None:
            self._hole(None, "log", "the Security log could not be read for the watch's mark (%s): it is asked again"
                       " at the next round; a reach before it is not told" % words(bad))
            return
        self.mark = rid or 0
        self.since = self.since or self._stamp()

    def _labels(self):
        return ", ".join('"%s"' % words(p["label"], protected.LABEL_MAX) for p in self.places) or "no place"

    def _read(self, out):
        """E3, E4: the file events since the mark, read and placed in the round's reaches; the log's losses said."""
        if self.mark is None:
            if any(p["set"] for p in self.places):
                self._mark_now()
            return
        labels = self._labels()
        text, failed = self.system.log(newest_args(), self.timeout)
        newest, bad = record_of(text) if failed is None else (None, failed)
        if bad is not None:
            return self._hole(None, "log", "the Security log could not be read this round (%s): a reach of %s is told"
                              " when it is read again, from record %d" % (words(bad), labels, self.mark))
        if newest is None and self.mark == 0:   # the log holds nothing yet
            self.cut_last = False
            return
        if newest is None or newest < self.mark:
            self._hole(None, "log cleared", "the Security log was cleared, or its numbers began again (its newest"
                       " record %s, the watch's mark %d): a reach of %s before it is not told" % (newest, self.mark,
                                                                                                  labels))
            self.mark = 0
            if newest is None:
                return
        after = self.mark
        if newest > after:
            text, failed = self.system.log(events_args(after, newest), self.timeout)
            if failed is not None:
                return self._hole(None, "log", "the Security log's file events could not be read this round (%s): a"
                                  " reach of %s is told when they are read, from record %d" % (words(failed), labels,
                                                                                                after))
            top, count = self._take(text, out, labels)
            self.cut_last = count >= EVENTS_CAP
            if self.cut_last:
                self.counts["cut"] += 1
            self.mark = top if self.cut_last and top is not None else newest
        else:
            self.cut_last = False
        text, failed = self.system.log(oldest_args(), self.timeout)
        oldest, bad = record_of(text) if failed is None else (None, failed)
        if bad is not None:
            return self._hole(None, "log oldest", "whether the Security log turned over could not be read (%s): a reach"
                              " of %s may have been lost unsaid" % (words(bad), labels))
        if oldest is not None and after > 0 and oldest > after + 1:
            self._hole(None, "log turned", "the Security log turned over past the watch's mark: records %d to %d are"
                       " gone, not read: a reach of %s in them is not told" % (after + 1, oldest - 1, labels))

    def _take(self, text, out, labels):
        """Each event of one answer: a loss of the log said; a file event read no further than its object's name
        where it names no place; else a reach. Returns (its highest record, the events)."""
        top, count, me = None, 0, self.system.pid()
        for m in EVENT.finditer(text or ""):
            count += 1
            chunk = m.group(0)
            rid = os_sysmon.RECORD_ID.search(chunk)
            rid = int(rid.group(1)) if rid else None
            top = rid if rid is not None and (top is None or rid > top) else top
            eid = EVENT_ID.search(chunk)
            eid = int(eid.group(1)) if eid else None
            self.counts["read"] += 1
            if eid in LOSS_EVENTS:
                self._hole(None, LOSS_KINDS[eid], "the Security log says %s (record %s): a reach of %s about then may"
                           " not be told" % (LOSS_EVENTS[eid], rid, labels))
                continue
            if eid != FILE_EVENT:
                self._unread("an event of another number")
                continue
            name = event_fields(chunk).get("ObjectName")
            if not name:
                self._unread("a file event with no object's name")
                continue
            hit = matched(name, self.places)
            if hit is None:
                self.counts["others"] += 1   # read no further, kept nowhere
                continue
            place, rest = hit
            got = event_fields(chunk, ("ProcessId", "ProcessName", "AccessMask"))
            when = os_sysmon.SYSTEM_TIME.search(chunk)
            when = logged(when.group(1)) if when else None
            pid = int(got["ProcessId"], 16) if HEX.match(got.get("ProcessId") or "") else None
            mask = int(got["AccessMask"], 16) if HEX.match(got.get("AccessMask") or "") else None
            if pid is None or when is None or mask is None:
                self._hole(place["label"], "event unread", 'a file event of the protected place "%s" could not be'
                           " read (its process, its time or its access is not of its form): not told" %
                           words(place["label"], protected.LABEL_MAX))
                continue
            self.counts["named"] += 1
            if pid == me:
                self.counts["own"] += 1
                continue
            image = (got.get("ProcessName") or "").strip()
            image = discover.image_name(image) if image and image != "-" else None
            out["reaches"].append({"at": protected.stamp(when), "boot": None, "pid": pid, "label": place["label"],
                                   "path": name, "kind": self._kind(place, rest), "done": done_of(mask),
                                   "image": words(image, 80) if image else None, "time_from": "logged"})
        return top, count

    def _kind(self, place, rest):
        if rest == "" or rest.startswith(":"):
            return "file" if place["file"] else "folder"
        try:
            return "folder" if self.system.attributes(place["path"] + rest) & DIRECTORY else "file"
        except Exception:
            return EITHER

    def _unread(self, why):
        self.counts["unread"][why] = self.counts["unread"].get(why, 0) + 1

    def _counts(self):
        audit = ("not read" if self.audit is None else "off" if not self.audit else
                 "on, turned on by the watch" if self.did["audit"] is not None else "on, as it was found")
        return {"since": self.since, "lost": {"count": 0}, "beyond": {}, "not_seen": {},
                "unread": dict(self.counts["unread"]), "read": self.counts["read"], "named": self.counts["named"],
                "others": self.counts["others"], "own": self.counts["own"], "cut": self.counts["cut"],
                "mark": self.mark, "audit": audit, "entries": len(self.did["entries"])}

    @staticmethod
    def counts_words(counts):
        return ("  the watch's reading: events of the Security log read %s (naming a place %s; naming none, read no"
                " further %s; its own %s); reads cut at their bound of %d, read on at the next round: %s; the mark:"
                " record %s; the audit of the file system: %s; entries of the watch's own set: %s" % tuple(
                    counts.get(k) if k else EVENTS_CAP for k in ("read", "named", "others", "own", None, "cut", "mark",
                                                                 "audit", "entries")))

    def round(self):
        with self.lock:
            out = {"file": None, "places": [], "reaches": [], "episode": None, "counts": None, "left": [],
                   "changed": False, "gone": [], "holes": []}
            self.holes, self.said = [], []
            if self.closed is not None:
                out["episode"] = "closed: %s" % self.closed
                return out
            changed = False
            try:
                changed = self._file()
                if not self.left_read:   # a watch before this one that died: what it set is cleaned after
                    self.left_read = True
                    if os.path.lexists(self.state_path):
                        if self._ready() is None:
                            self._left_behind()
                        else:
                            self._hole(None, "state", "the watch's own state %s, of what a watch before it set, is not"
                                       " read (%s): what that watch set may be left on the machine" % (
                                           words(self.state_path), self.system_why))
                self._reconcile()
                if self.system is not None and self.system_why is None and self.places:
                    self._read(out)
            except Exception as exc:   # never the round's failure: every place NOT protected, said
                for p in self.places:
                    self._set(p, "the round of the protected places failed (%s)" % words(_flat(exc)), retry=True,
                              keep=True)
            out.update(file=self.problem, changed=changed, gone=self.gone, holes=list(self.holes),
                       places=[{"label": p["label"], "state": p["state"], "why": p["why"]} for p in self.places],
                       counts=self._counts() if self.places or self.did["entries"] else None, said=list(self.said))
            self.gone = []
            return out

    def close(self, why="the watch stopped (Stop)"):
        """E1, E2: every entry of the watch's own removed, the audit turned off where the watch turned it on, its
        state written; what was done returned in words, what could not be done kept in close_holes."""
        with self.lock:
            self.closed = why
            self.holes, self.said = [], []
            if self.system is None:
                return []
            for key in list(self.did["entries"]):
                self._remove(key, "the watch ended")
            self._audit_back("the watch ended")
            if self.cut_last:
                self._hole(None, "log cut", "at the end the Security log held more file events than the last read's"
                           " bound of %d: what came after record %s is not read" % (EVENTS_CAP, self.mark))
            try:
                self.said += ["a reading of the log still out: %s" % t for t in self.system.close(why) or ()]
            except Exception as exc:
                self._hole(None, "log helper", "a reading of the log could not be ended (%s)" % words(_flat(exc)))
            self.close_holes = [text for _, _, text in self.holes]
            return list(self.said)
