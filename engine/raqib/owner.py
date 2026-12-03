"""Raqib 2, ADR-0015 decision 1 (P4.5): whose each tree is, by the system's own word, kept on the machine alone.

For each tree the host watch follows, the owner of the tree's first process (its root), read once when the watch
first holds the tree:
- Linux: the real user id the kernel gives in /proc/PID/status (the first number of its "Uid:" line), said "uid:N";
- Windows: the string form of the security identifier of the user of the process's token (OpenProcess with
  PROCESS_QUERY_LIMITED_INFORMATION, OpenProcessToken with TOKEN_QUERY, GetTokenInformation(TokenUser),
  ConvertSidToStringSidW), said "sid:S-...".
Each is read with no right the watch does not already use to read a process, and believed only where the process
read is the tree's own: on Linux its start is read before and after its owner, and both are the start the tree is
keyed by; on Windows its start is read on the very handle its token is opened from, and is the tree's.

A tree whose owner could not be read so, or whose owner is one of the system's own accounts, has no person (None):
- Linux: a user id below UID_MIN of /etc/login.defs (1000 where it does not say one), the overflow id 65534
  ("nobody"), and systemd's range of dynamic users (61184 to 65519);
- Windows: every identifier but an account of a machine or a domain (S-1-5-21-...) and an account of a directory in
  the cloud (S-1-12-1-...): the system (S-1-5-18), the local and the network service (S-1-5-19, S-1-5-20), a
  service's own (S-1-5-80-...), and the rest.

It is kept in one file, owners.json, in the watch's own home (.raqib/host: the service's closed state), written whole
and atomically, made 0600 by mkstemp, at most OWNERS_MOST trees (the oldest left out first). Nothing of it is in an
event, the state, the inventory, a line of the record of rounds, an output or a log: nothing of an owner leaves the
machine (ADR-0015 decision 1; the threat model's T-16). A fault in writing it is said by its kind alone.
"""

import datetime
import json
import os
import re
import tempfile
import time

OWNERS_NAME = "owners.json"
OWNERS_VERSION = 1
OWNERS_MOST = 4096             # the trees the file holds at most; past it the oldest are left out
STATUS_MOST = 64 * 1024        # the bytes of /proc/PID/status read at most
LOGIN_DEFS = "/etc/login.defs"
LOGIN_DEFS_MOST = 64 * 1024
UID_MIN_DEFAULT = 1000         # the first id of a person's account where /etc/login.defs says none
NOBODY = 65534                 # the kernel's overflow id
DYNAMIC = (61184, 65519)       # systemd's dynamic users (its own documentation of the ranges it takes)
PERSON_SIDS = ("S-1-5-21-", "S-1-12-1-")   # an account of a machine or a domain; of a directory in the cloud
SID = re.compile(r"S-1-[0-9]+(-[0-9]+){1,15}\Z")
UNREAD, SYSTEM = "unread", "system"   # why a tree has no person
START_CLOSE = 0.002            # seconds two forms of one start may differ by (a start read as text of milliseconds)


def uid_min(path=LOGIN_DEFS):
    """The first user id of a person's account, by the system's own /etc/login.defs (UID_MIN), else 1000."""
    try:
        with open(path, "rb") as handle:
            text = handle.read(LOGIN_DEFS_MOST).decode("ascii", "replace")
    except OSError:
        return UID_MIN_DEFAULT
    for line in text.splitlines():
        parts = line.split()
        if len(parts) >= 2 and parts[0] == "UID_MIN" and parts[1].isdigit():
            return int(parts[1])
    return UID_MIN_DEFAULT


def system_uid(uid, first=UID_MIN_DEFAULT):
    """Whether a user id is one of the system's own accounts (no person)."""
    return uid < first or uid == NOBODY or DYNAMIC[0] <= uid <= DYNAMIC[1]


def system_sid(sid):
    """Whether a security identifier is no person's: every one but an account of a machine, a domain or a directory
    in the cloud."""
    return not (isinstance(sid, str) and SID.match(sid) and sid.startswith(PERSON_SIDS))


def real_uid(status_text):
    """The real user id of a /proc/PID/status text (the first number of its Uid: line), or None."""
    for line in status_text.splitlines():
        if line.startswith("Uid:"):
            parts = line[4:].split()
            return int(parts[0]) if parts and parts[0].isdigit() else None
    return None


def _instant(text):
    """Seconds since the epoch of a start as the readers write it (ISO UTC, with or without its fraction, a space or
    a T between), or None."""
    if not isinstance(text, str):
        return None
    found = re.match(r"(\d{4}-\d\d-\d\d)[T ](\d\d:\d\d:\d\d)(\.\d{1,9})?Z?\Z", text.strip())
    if found is None:
        return None
    try:
        whole = datetime.datetime.strptime(found.group(1) + "T" + found.group(2), "%Y-%m-%dT%H:%M:%S")
    except ValueError:
        return None
    seconds = whole.replace(tzinfo=datetime.timezone.utc).timestamp()
    return seconds + (float("0" + found.group(3)) if found.group(3) else 0.0)


def same_start(keyed, read):
    """Whether the start a tree is keyed by and the start read now are one process's: the same text, or the same
    instant within START_CLOSE seconds (a reader that wrote it to the millisecond)."""
    if not keyed or not read:
        return False
    if keyed == read:
        return True
    a, b = _instant(keyed), _instant(read)
    return a is not None and b is not None and abs(a - b) <= START_CLOSE


def linux_reader(proc_root="/proc", login_defs=LOGIN_DEFS):
    """A reader of a tree's owner on Linux: read(pid, started) -> (owner, why)."""
    first = uid_min(login_defs)

    def read(pid, started):
        from raqib import discover   # the very reading of a start the sample makes (proc_start_times)
        if isinstance(pid, bool) or not isinstance(pid, int) or pid <= 0:
            return None, UNREAD
        before = discover.proc_start_times([pid], proc_root)[0].get(pid)
        try:
            with open(os.path.join(proc_root, str(pid), "status"), "rb") as handle:
                uid = real_uid(handle.read(STATUS_MOST).decode("ascii", "replace"))
        except OSError:
            return None, UNREAD
        after = discover.proc_start_times([pid], proc_root)[0].get(pid)
        if uid is None or before is None or before != after or not same_start(started, before):
            return None, UNREAD
        if system_uid(uid, first):
            return None, SYSTEM
        return "uid:%d" % uid, None
    return read


class WindowsCalls:
    """The Windows calls of a process's start and its token's user: the live reader's own (raqib/hostwin.py Api:
    OpenProcess, GetProcessTimes, CloseHandle) and the protected places' (raqib/winprotected.py System:
    OpenProcessToken, GetTokenInformation) - no library loaded here of its own. Windows alone; a test gives its own
    with the same methods."""

    QUERY_LIMITED, TOKEN_QUERY, TOKEN_USER = 0x1000, 0x0008, 1

    def __init__(self):
        from raqib import hostwin, winprotected
        self.process_api, self.token_api = hostwin.Api(), winprotected.System()

    def start(self, pid):
        """(an open handle of the process, or None; its start as the Windows reader writes one, or "")."""
        from raqib import hostwin
        api = self.process_api
        handle = api.OpenProcess(self.QUERY_LIMITED, False, pid)
        if not handle:
            return None, ""
        times = [hostwin.u64(0) for _ in range(4)]
        if not api.GetProcessTimes(handle, *[api.byref(t) for t in times]):
            return handle, ""
        return handle, filetime(times[0].value)

    def close(self, handle):
        self.process_api.CloseHandle(handle)

    def user(self, handle):
        """The text of the identifier of the user of the token of the process open as handle, or None."""
        from raqib import winprotected
        api = self.token_api
        c, w = api.c, api.w
        token = w.HANDLE()
        if not api.OpenProcessToken(handle, self.TOKEN_QUERY, c.byref(token)):
            return None
        try:
            size = w.DWORD()
            api.GetTokenInformation(token, self.TOKEN_USER, None, 0, c.byref(size))   # its size first
            if not 0 < size.value <= 4096:
                return None
            buf = c.create_string_buffer(size.value)
            if not api.GetTokenInformation(token, self.TOKEN_USER, buf, size.value, c.byref(size)):
                return None
            at = c.c_void_p.from_buffer(buf).value   # TOKEN_USER: its SID_AND_ATTRIBUTES' first field
            if not at:
                return None
            return winprotected.sid_text(c.string_at(at, 8 + 4 * c.c_ubyte.from_address(at + 1).value))
        except ValueError:
            return None
        finally:
            api.CloseHandle(token)


def filetime(value):
    """ISO UTC text of a FILETIME, as the Windows reader writes a start (raqib/hostwin.py filetime)."""
    from raqib import hostwin
    return hostwin.filetime(value)


def windows_reader(calls=None):
    """A reader of a tree's owner on Windows: read(pid, started) -> (owner, why). The start is read on the very
    handle the token is opened from, so that the owner read is the process the tree is keyed by. calls: a test's."""
    made = {}

    def read(pid, started):
        if isinstance(pid, bool) or not isinstance(pid, int) or pid <= 0:
            return None, UNREAD
        api = calls or made.get("api")
        if api is None:
            api = made["api"] = WindowsCalls()
        handle, start = api.start(pid)
        if handle is None:
            return None, UNREAD
        try:
            if not same_start(started, start):
                return None, UNREAD   # the number is another process's now
            sid = api.user(handle)
        finally:
            api.close(handle)
        if not isinstance(sid, str) or not SID.match(sid):
            return None, UNREAD
        if system_sid(sid):
            return None, SYSTEM
        return "sid:%s" % sid, None
    return read


def reader(platform):
    """The reader of this system (Linux, Windows), or None: no owner is read elsewhere."""
    if platform.startswith("linux"):
        return linux_reader()
    if platform == "win32":
        return windows_reader()
    return None


def tree_word(key):
    """A tree's word, as the events say it (subject.tree): pid:image:started."""
    pid, image, started = key
    return "%s:%s:%s" % (pid, image, started or "-")


class Owners:
    """The owners of the trees one watch follows, and its file. read(pid, started) -> (owner or None, why)."""

    def __init__(self, path, read, run, most=OWNERS_MOST):
        self.path, self.read, self.run, self.most = path, read, run, most
        self.trees, self.changed = {}, False
        self.counts = {"person": 0, SYSTEM: 0, UNREAD: 0}

    def tree(self, key):
        """A tree the watch holds now for the first time: its owner read once, and kept."""
        word = tree_word(key)
        if word in self.trees:
            return
        try:
            owner, why = self.read(key[0], key[2])
        except Exception:   # a fault of the system's calls: no person, never the watch's end
            owner, why = None, UNREAD
        if owner is not None and not isinstance(owner, str):
            owner, why = None, UNREAD
        self.counts["person" if owner is not None else why if why in (SYSTEM, UNREAD) else UNREAD] += 1
        self.trees[word] = {"owner": owner} if owner is not None else {"none": why if why == SYSTEM else UNREAD}
        while len(self.trees) > self.most:
            self.trees.pop(next(iter(self.trees)))
        self.changed = True

    def write(self):
        """The file written whole where it changed: None, or the kind of the fault (said by its kind alone)."""
        if not self.changed:
            return None
        text = json.dumps({"v": OWNERS_VERSION, "run": self.run, "trees": self.trees}, sort_keys=True,
                          ensure_ascii=True)
        tmp = None
        try:
            fd, tmp = tempfile.mkstemp(prefix=".raqib-owners-", suffix=".tmp", dir=os.path.dirname(self.path))
            with os.fdopen(fd, "w", encoding="ascii", newline="\n") as handle:
                handle.write(text + "\n")
            for attempt in range(20):
                try:
                    os.replace(tmp, self.path)
                    tmp = None
                    break
                except PermissionError:   # Windows: the service is reading it
                    if attempt == 19:
                        raise
                    time.sleep(0.05)
        except OSError as exc:
            return type(exc).__name__
        finally:
            if tmp is not None:
                try:
                    os.remove(tmp)
                except OSError:
                    pass
        self.changed = False
        return None
