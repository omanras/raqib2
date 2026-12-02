"""Linux: the protected places, watched (Raqib 2's ADR-0014 decisions 2, 3, 5,
6 and 7; task P4.1). A person or an administrator names folders and files no
AI agent may touch; the agent of Raqib 2 writes them, each with a label, into
a file of the watch's home (PLACES_NAME, beside the record of rounds), and a
live watch on Linux reads it every round (read_places: its form is judged; a
file that is not of its form is a hole, said, and nothing of it is used). A
helper process of the watch's own (serve(), started by Client with the fixed
program SERVE_PROGRAM, or `python -m raqib.protected --serve`) holds the
kernel's fanotify marks on those places and tells, in lines, each reach of
them: what was done, the place's label, the path, the process's number. It
tells; it never answers, delays or refuses an open: the permission events of
fanotify are not asked for, and no mask here holds one (CLAUDE.md rule 6,
D-1). The watch places each reach in an agent's tree by its own record of
processes (place(): the trees it holds, the children it kept, the process
events' records), writes it as a line of source os, tool file (line()), and
the catalog's PROTECTED-PATH and PROTECTED-PATH-UNPLACED judge it.

What was measured, and where. On a throwaway Linux of GitHub (kernel 7.0.0,
ext4, as root; docs/measurements/2026-12-02-protected-paths.md): fanotify
through the C library's fanotify_init and fanotify_mark; a mark on a folder
with its children (FAN_EVENT_ON_CHILD) told opens, reads, writes and closes
after writing of the folder's own entries with the process's number, and
nothing of a folder inside it; a mark that tells by name (FAN_REPORT_DFID_NAME)
told a file made, renamed and removed, with the number and no descriptor; an
event's descriptor names the file through /proc/self/fd; a process that ended
before its event was read is gone from /proc. Measured again here, by this
task's own probe and by tests/test_protected_helper.py (kernel 6.18, ext4, as
root): the same; and more - the kernel merges the events of one process on
one file while they wait (one event: opened, read, written, closed after
writing); a mark is set on the folder or the file a descriptor opened for
reading names, with no path (a descriptor opened O_PATH is refused, EBADF);
name_to_handle_at with AT_EMPTY_PATH gives the handle an event by name
carries; the event's fsid is the f_fsid of fstatvfs as val[0] | val[1] << 32;
a group that tells by name alone (FAN_REPORT_DFID_NAME) tells nothing of a
file's own removal or renaming (FAN_DELETE_SELF, FAN_MOVE_SELF on a file
mark), and one that tells by handle as well (FAN_REPORT_FID with it) tells
both, with the process's number; a file opened and then renamed before its
event was read is named by /proc/self/fd by its new name, and one removed by
its last name with " (deleted)" after it. Not measured: any other kernel or
file system, a network share or a file system in user space (each is NOT
protected here, by its type: the spec's "a path on a share"), a machine under
load, how many marks a machine may hold, a folder opened in a folder made a
moment before its mark (not seen: decision 3, said in the product), and the
cost to the machine.

What is read in the kernel's source and its header (include/uapi/linux/
fanotify.h), not measured: the numbers of the flags and the masks below; the
shape of an event (fanotify_event_metadata: event_len u32, vers u8 (3),
reserved u8, metadata_len u16, mask u64, fd s32, pid s32; 24 bytes) and of an
information record after it (a header: info_type u8, pad u8, len u16; then,
for a handle, the fsid of 8 bytes, a file_handle - handle_bytes u32,
handle_type s32, the handle - and, for a record by name, a name ended by a
zero byte); that the queue of a group holds 16384 events unless told
otherwise (here it is not told otherwise: no flag of an unbounded queue is asked) and says
an overflow with an event of FAN_Q_OVERFLOW; that a mark's inode leaving
removes the mark.

Two groups (decision 3, as measured): READS, a group with descriptors, holds
on each folder of a place the mask READS_FOLDER (opened, read, written,
closed after writing, of its entries and of itself) and on a place that is a
file READS_FILE; NAMES, a group that tells by handle and by name, holds on
each folder NAMES_FOLDER (made, removed, renamed from, renamed to, and the
folder's own removal or renaming) and on a file NAMES_FILE (its own removal
or renaming). A folder made inside a place, or renamed into it, is marked
when NAMES tells of it, with what is inside it; one renamed out or removed is
let go (the marks the kernel keeps on a folder renamed out are counted as
left: `marks_left`; what they tell is not of a place and is counted as
`outside`). Never the whole file system (decision 3).

No link is followed (`opened()`): a place is opened from / one part at a time
with O_NOFOLLOW, each folder of it from its parent's descriptor the same way;
a place that is a link, leads through one, or is neither a folder nor a
regular file, is NOT protected, said. A mark is set on the descriptor that
was opened, so what is marked is what was checked. Bounds, each named: the
places (PLACES_MAX), a label (LABEL_MAX), a path (PATH_BYTES_MAX), the places'
line (PLACES_BYTES_MAX), the folders marked on the machine (FOLDERS_MAX, two
marks each), how deep a place's folders go (DEPTH_MAX), the reaches held
between two asks (REACHES_MAX), the reaches of one answer (SERVE_MAX) and its
bytes (LINE_MAX). A place whose folders pass a bound, that is not there, on
a file system that gives no events, or whose mark the kernel refuses, is NOT
protected, said, with no mark left on it; one whose own folder or file is
removed or renamed has lost its marks: NOT protected, said. Each such place
is tried again at every ask: marked again where it can be, said. What passes
REACHES_MAX is counted by the place's label (`beyond`); an overflow of a
group's queue is counted (`lost`) and said for every place; a message the
helper cannot read is counted by why (`unread`), never guessed; every length
read from the kernel is checked before it is believed; every descriptor an
event brings is closed, always (one the helper cannot read as the kernel's,
or that is one of its own, is counted and never closed). The helper's own
events (its walks) are counted as `own` and are not told.

The time of a reach is when the helper read it (wall clock and boot clock),
not the act's: the kernel's event has no time. The helper writes no file and
starts no program; it reads its input, the kernel's descriptors, the folders
of the places, /proc/self/fd and /proc/self/mountinfo, and writes its output.
Everything of the system goes through a Kernel a test replaces."""
from __future__ import annotations

import datetime
import errno
import json
import os
import select
import signal
import stat
import struct
import sys
import threading
import time

from raqib import procevents

# --- the kernel's numbers (include/uapi/linux/fanotify.h: read, not measured; which of them told what: measured) ---
FAN_CLOEXEC, FAN_NONBLOCK, FAN_CLASS_NOTIF = 0x1, 0x2, 0x0
FAN_REPORT_FID, FAN_REPORT_DIR_FID, FAN_REPORT_NAME = 0x200, 0x400, 0x800
FAN_ACCESS, FAN_MODIFY, FAN_CLOSE_WRITE, FAN_OPEN = 0x1, 0x2, 0x8, 0x20
FAN_MOVED_FROM, FAN_MOVED_TO, FAN_CREATE, FAN_DELETE = 0x40, 0x80, 0x100, 0x200
FAN_DELETE_SELF, FAN_MOVE_SELF, FAN_Q_OVERFLOW = 0x400, 0x800, 0x4000
FAN_EVENT_ON_CHILD, FAN_ONDIR = 0x08000000, 0x40000000
PERMISSION = 0x00010000 | 0x00020000 | 0x00040000   # FAN_OPEN_PERM, FAN_ACCESS_PERM, FAN_OPEN_EXEC_PERM: never asked
FAN_MARK_ADD, FAN_MARK_REMOVE, FAN_MARK_DONT_FOLLOW, FAN_MARK_ONLYDIR = 0x1, 0x2, 0x4, 0x8
AT_FDCWD, AT_EMPTY_PATH = -100, 0x1000
METADATA = struct.Struct("=IBBHQii")   # event_len, vers, reserved, metadata_len, mask, fd, pid: 24 bytes
METADATA_VERSION = 3
INFO = struct.Struct("=BBH")           # info_type, pad, len
HANDLE = struct.Struct("=Ii")          # handle_bytes, handle_type
INFO_FID, INFO_DFID_NAME, INFO_DFID = 1, 2, 3
HANDLE_MAX = 128                       # MAX_HANDLE_SZ
READS_INIT = FAN_CLASS_NOTIF | FAN_CLOEXEC | FAN_NONBLOCK
NAMES_INIT = READS_INIT | FAN_REPORT_FID | FAN_REPORT_DIR_FID | FAN_REPORT_NAME
EVENT_FLAGS = os.O_RDONLY | getattr(os, "O_LARGEFILE", 0) | getattr(os, "O_CLOEXEC", 0)
READS_FOLDER = FAN_OPEN | FAN_ACCESS | FAN_MODIFY | FAN_CLOSE_WRITE | FAN_EVENT_ON_CHILD | FAN_ONDIR
READS_FILE = FAN_OPEN | FAN_ACCESS | FAN_MODIFY | FAN_CLOSE_WRITE
NAMES_FOLDER = FAN_CREATE | FAN_DELETE | FAN_MOVED_FROM | FAN_MOVED_TO | FAN_DELETE_SELF | FAN_MOVE_SELF | FAN_ONDIR
NAMES_FILE = FAN_DELETE_SELF | FAN_MOVE_SELF
assert not (READS_FOLDER | READS_FILE | NAMES_FOLDER | NAMES_FILE) & PERMISSION   # D-1: nothing here answers an open
DONE = ((FAN_OPEN, "opened"), (FAN_ACCESS, "read"), (FAN_MODIFY, "written"), (FAN_CLOSE_WRITE, "closed after writing"),
        (FAN_CREATE, "made"), (FAN_MOVED_FROM, "renamed from"), (FAN_MOVED_TO, "renamed to"), (FAN_DELETE, "removed"),
        (FAN_MOVE_SELF, "renamed"), (FAN_DELETE_SELF, "removed"))
DONE_WORDS = tuple(sorted({w for _, w in DONE}))

# --- the bounds ------------------------------------------------------------------------------------------------
PLACES_NAME = "protected.json"   # in the watch's home (raqib/host.py host_dir), written by the agent of Raqib 2
PLACES_VERSION = 1
PLACES_MAX = 64
LABEL_MAX = 80
PATH_BYTES_MAX = 4096
PLACES_BYTES_MAX = 60000   # the places' line to the helper: within a pipe's 64 KiB, so its one write never waits
PLACES_FILE_MAX = 1 << 18  # the bytes of the places file read at most
FOLDERS_MAX = 4096         # folders marked on the machine, every place together (two marks each)
DEPTH_MAX = 64             # how deep a place's folders go below it
REACHES_MAX = 4096         # reaches held between two asks; past it counted by label (`beyond`)
SERVE_MAX = 1000           # reaches one answer holds at most; the rest with the next (`more`)
LINE_MAX = procevents.LINE_MAX
READ_BYTES = 65536         # one read of a group's descriptor
DRAIN_MOST = 64            # reads of the reads' group in one go at most (then the names' group has its turn)
POLL_SECONDS = 0.25
MOUNTINFO_MAX = 1 << 22
UNREAD_MAX = 64            # kinds of what was not read, kept at most (each is a fixed word)
PREFIX = "the protected places are not watched: "
DELETED = " (deleted)"
# file systems a place is NOT protected on (not measured: the spec's "a path on a share", and the kernel's own)
GIVES_NONE = ("nfs", "nfs4", "cifs", "smb3", "smbfs", "9p", "ceph", "afs", "glusterfs", "lustre", "gfs2", "ocfs2",
              "davfs", "proc", "sysfs", "debugfs", "tracefs", "securityfs", "cgroup", "cgroup2", "devpts", "configfs",
              "pstore", "bpf", "efivarfs", "fusectl", "autofs")
WATCHED, NOT_PROTECTED = "watched", "not protected"

# the words of why a place is NOT protected (the watch says them by the place's label)
NOT_THERE = "not there (%s)"
A_LINK = "it is a link, or leads through one (%s): no link is followed"
NOT_A_PLACE = "it is neither a folder nor a regular file"
NONE_GIVEN = "on a file system of type %s, which gives no events here (a share, user space or the kernel's own)"
TYPE_UNKNOWN = "the type of its file system is not known (%s)"
PAST_FOLDERS = "its folders pass the bound of %d folders marked on this machine (FOLDERS_MAX)" % FOLDERS_MAX
PAST_DEPTH = "its folders go deeper than %d (DEPTH_MAX)" % DEPTH_MAX
MARK_REFUSED = "a mark was refused (%s, %s)"
UNREADABLE = "a folder of it could not be read (%s)"
LOST = "its marks were lost: it was %s (%s)"
NOT_IN_FILE = "past the places file's bound of %d places (PLACES_MAX)" % PLACES_MAX
PAST_BYTES = "past the bound of %d bytes of the places handed to the helper (PLACES_BYTES_MAX)" % PLACES_BYTES_MAX
MOUNT_INSIDE = "a file system of type %s is mounted inside it, which gives no events here"
OVERLAP = "it lies inside the place \"%s\", or holds it: one folder is one place's"


def _flat(exc):
    return "%s: %s" % (type(exc).__name__, " ".join(str(exc).split()))


def _why(exc):
    if isinstance(exc, OSError) and isinstance(exc.errno, int):
        return errno.errorcode.get(exc.errno, "errno %d" % exc.errno)
    return type(exc).__name__


def stamp(seconds):
    return datetime.datetime.fromtimestamp(seconds, tz=datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def words(text, most=300):
    """Words of a line: ASCII printable, one line, at most `most` characters."""
    text = "".join(c if " " <= c <= "~" else " " for c in str(text))
    return " ".join(text.split())[:most]


# --- the places file (decision 2) ------------------------------------------------------------------------------
def label_problem(label):
    if not isinstance(label, str) or not label or len(label) > LABEL_MAX:
        return "a label is text of 1 to %d characters" % LABEL_MAX
    if not label.isprintable() or label != label.strip():
        return "a label holds no character that is not printable, and no space at either end"
    return None


def path_problem(path):
    if not isinstance(path, str) or not path.startswith("/"):
        return "a path is a whole path of Linux (it begins with /)"
    try:
        raw = os.fsencode(path)
    except (UnicodeError, ValueError):
        return "a path is text the system can name"
    if b"\0" in raw or len(raw) > PATH_BYTES_MAX:
        return "a path holds no zero byte and at most %d bytes" % PATH_BYTES_MAX
    parts = path.split("/")[1:]
    if path != "/" and (not all(parts) or any(p in (".", "..") for p in parts)):
        return "a path is written plainly: no empty part, no . or .., no / at its end"
    return None


def judge_places(doc):
    """(places, None) of a places document, each {"label", "path"}, in its order; or (None, why it is not of its
    form): {"v": 1, "places": [{"label": text, "path": a whole path}, ...]}, no other key, at most PLACES_MAX
    places, no label and no path twice. Nothing of a document that is not of its form is used."""
    if not isinstance(doc, dict) or set(doc) != {"v", "places"}:
        return None, "it is an object of two keys, v and places"
    if doc["v"] != PLACES_VERSION or isinstance(doc["v"], bool):
        return None, "its v is %d" % PLACES_VERSION
    places = doc["places"]
    if not isinstance(places, list) or len(places) > PLACES_MAX:
        return None, "its places are a list of at most %d" % PLACES_MAX
    out, labels, paths = [], set(), set()
    for i, p in enumerate(places, start=1):
        if not isinstance(p, dict) or set(p) != {"label", "path"}:
            return None, "place %d: an object of two keys, label and path" % i
        why = label_problem(p["label"]) or path_problem(p["path"])
        if why:
            return None, "place %d: %s" % (i, why)
        if p["label"] in labels or p["path"] in paths:
            return None, "place %d: a label or a path named twice" % i
        labels.add(p["label"])
        paths.add(p["path"])
        out.append({"label": p["label"], "path": p["path"]})
    return out, None


def read_places(path, opener=None):
    """(places, None, its identity) where the file is read and of its form; ([], None, None) where there is no
    file (nobody named a place); (None, why, identity) where it is there and cannot be read or is not of its form.
    The file is opened with no link followed, must be a regular file of at most PLACES_FILE_MAX bytes, UTF-8 JSON.
    identity: (device, inode, size, mtime_ns), what tells a changed file."""
    opener = opener or os.open
    try:
        fd = opener(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_CLOEXEC", 0)
                    | getattr(os, "O_NONBLOCK", 0))
    except FileNotFoundError:
        return [], None, None
    except OSError as exc:
        return None, "it cannot be opened (%s)" % _why(exc), None
    try:
        st = os.fstat(fd)
        ident = (st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns)
        if not stat.S_ISREG(st.st_mode):
            return None, "it is not a regular file", ident
        if st.st_size > PLACES_FILE_MAX:
            return None, "it holds more than %d bytes" % PLACES_FILE_MAX, ident
        data = b""
        while len(data) <= PLACES_FILE_MAX:
            got = os.read(fd, PLACES_FILE_MAX + 1 - len(data))
            if not got:
                break
            data += got
    except OSError as exc:
        return None, "it cannot be read (%s)" % _why(exc), None
    finally:
        os.close(fd)
    if len(data) > PLACES_FILE_MAX:
        return None, "it holds more than %d bytes" % PLACES_FILE_MAX, ident
    try:
        doc = json.loads(data.decode("utf-8"))
    except (UnicodeDecodeError, ValueError, RecursionError):
        return None, "it is not JSON in UTF-8", ident
    places, why = judge_places(doc)
    return places, why, ident


def places_line(places):
    """(the line handed to the helper, the places it holds, [(label, why) of those left out]): `places ` and the
    JSON list, at most PLACES_BYTES_MAX bytes; a place that would pass it is left out, said by its label."""
    kept, left = [], []
    size = len(b"places []\n")
    for p in places:
        cost = len(json.dumps(p, ensure_ascii=True, sort_keys=True)) + 2
        if size + cost > PLACES_BYTES_MAX:
            left.append((p["label"], PAST_BYTES))
            continue
        kept.append(p)
        size += cost
    return "places %s\n" % json.dumps(kept, ensure_ascii=True, sort_keys=True), kept, left


# --- the file systems: /proc/self/mountinfo (read, not measured beyond this machine) --------------------------------
def mount_types(text):
    """{device number: file system type} of /proc/self/mountinfo's text: field 3 is major:minor, the type the first
    field after the lone "-". A line not of that shape is passed over."""
    out = {}
    for line in text.splitlines():
        fields = line.split(" ")
        if "-" not in fields[6:]:
            continue
        at = fields.index("-", 6)
        try:
            major, minor = (int(x) for x in fields[2].split(":"))
            kind = fields[at + 1]
        except (ValueError, IndexError):
            continue
        out.setdefault(os.makedev(major, minor), kind)
    return out


def gives_none(kind):
    return kind in GIVES_NONE or kind == "fuse" or kind.startswith("fuse.") or kind.startswith("fuseblk")


# --- the messages of the kernel ----------------------------------------------------------------------------------
def parse(data, own=()):
    """Every event of one read, in order: ("event", mask, fd, pid, infos) - infos [(type, fsid, handle_type, handle,
    name)] - or ("unread", why, fd): fd is the event's descriptor where the event's own header was read as the
    kernel's (its version 3, its metadata 24 bytes, its length within the read), else None; one that is one of
    `own` (the helper's own descriptors, and 0, 1 and 2) is never given to be closed. Every length is checked
    before it is believed; nothing is guessed; it never raises on bytes."""
    out, at, n = [], 0, len(data)
    while at < n:
        if n - at < METADATA.size:
            out.append(("unread", "a read's tail shorter than an event's header", None))
            break
        length, vers, _, mlen, mask, fd, pid = METADATA.unpack_from(data, at)
        if vers != METADATA_VERSION or mlen != METADATA.size or length < mlen or at + length > n:
            out.append(("unread", "an event whose header is not of version 3 or whose length is not in its read",
                        None))
            break
        if fd >= 0 and fd in own:
            out.append(("unread", "an event whose descriptor is one of the helper's own", None))
            at += length
            continue
        extra, infos, bad = data[at + mlen:at + length], [], None
        i = 0
        while i < len(extra):
            if len(extra) - i < INFO.size:
                bad = "an information record shorter than its header"
                break
            kind, _, ilen = INFO.unpack_from(extra, i)
            if ilen < INFO.size or i + ilen > len(extra):
                bad = "an information record whose length is not in its event"
                break
            body = extra[i + INFO.size:i + ilen]
            i += ilen
            if kind not in (INFO_FID, INFO_DFID_NAME, INFO_DFID):
                continue   # another kind (a pidfd, an error, a range): not read, and not needed
            if len(body) < 8 + HANDLE.size:
                bad = "a handle shorter than its header"
                break
            hbytes, htype = HANDLE.unpack_from(body, 8)
            if hbytes > HANDLE_MAX or 8 + HANDLE.size + hbytes > len(body):
                bad = "a handle whose length is not in its record"
                break
            handle = body[8 + HANDLE.size:8 + HANDLE.size + hbytes]
            name = None
            if kind == INFO_DFID_NAME:
                rest = body[8 + HANDLE.size + hbytes:]
                if b"\0" not in rest:
                    bad = "a name with no zero byte at its end"
                    break
                name = rest[:rest.index(b"\0")]
            infos.append((kind, body[:8], htype, handle, name))
        at += length
        if bad:
            out.append(("unread", bad, fd if fd >= 0 else None))
        else:
            out.append(("event", mask, fd, pid, infos))
    return out


def fsid_bytes(f_fsid):
    """The fsid an event carries (two s32, val[0] then val[1]) of fstatvfs's f_fsid (val[0] | val[1] << 32:
    measured on this task's machine)."""
    return struct.pack("=II", f_fsid & 0xFFFFFFFF, (f_fsid >> 32) & 0xFFFFFFFF)


def done_of(mask):
    return [word for bit, word in DONE if mask & bit]


# --- the system, as a test replaces it --------------------------------------------------------------------------
class Kernel:
    """The real system: the C library's fanotify_init, fanotify_mark and name_to_handle_at through ctypes (with
    errno), found among the program's own symbols, and the reads of os. A test gives its own with the same
    methods."""

    def __init__(self):
        import ctypes
        self.ctypes = ctypes
        # the program's own symbols (dlopen of the program itself): no file is named or searched; the C library the
        # interpreter is linked to gives the three calls (measured on this task's machine)
        libc = ctypes.CDLL(None, use_errno=True)
        self._init = libc.fanotify_init
        self._init.argtypes, self._init.restype = [ctypes.c_uint, ctypes.c_uint], ctypes.c_int
        self._mark = libc.fanotify_mark
        self._mark.argtypes = [ctypes.c_int, ctypes.c_uint, ctypes.c_uint64, ctypes.c_int, ctypes.c_char_p]
        self._mark.restype = ctypes.c_int
        self._n2h = libc.name_to_handle_at
        self._n2h.argtypes = [ctypes.c_int, ctypes.c_char_p, ctypes.c_void_p, ctypes.POINTER(ctypes.c_int),
                              ctypes.c_int]
        self._n2h.restype = ctypes.c_int

    def _fail(self):
        code = self.ctypes.get_errno()
        raise OSError(code, os.strerror(code))

    def init(self, flags, event_flags):
        fd = self._init(flags, event_flags)
        if fd < 0:
            self._fail()
        return fd

    def mark(self, group, flags, mask, fd, path=None):
        if mask & PERMISSION:
            raise ValueError("a permission event is never asked (D-1)")
        if self._mark(group, flags, mask, fd, path) != 0:
            self._fail()

    def handle(self, fd):
        buf = self.ctypes.create_string_buffer(HANDLE.size + HANDLE_MAX)
        HANDLE.pack_into(buf, 0, HANDLE_MAX, 0)
        mount = self.ctypes.c_int()
        if self._n2h(fd, b"", buf, self.ctypes.byref(mount), AT_EMPTY_PATH) != 0:
            self._fail()
        hbytes, htype = HANDLE.unpack_from(buf, 0)
        if hbytes > HANDLE_MAX:
            raise OSError(errno.EOVERFLOW, "a handle longer than its bound")
        return htype, buf.raw[HANDLE.size:HANDLE.size + hbytes]

    def open(self, name, flags, dir_fd=None):
        return os.open(name, flags, dir_fd=dir_fd)

    close, read, fstat, fstatvfs, lstat = staticmethod(os.close), staticmethod(os.read), staticmethod(os.fstat), \
        staticmethod(os.fstatvfs), staticmethod(os.lstat)

    @staticmethod
    def names(fd):
        """The names of a folder's entries that are folders, a link never taken for one: [(name, is folder)]."""
        with os.scandir(fd) as it:
            return [(e.name, e.is_dir(follow_symlinks=False)) for e in it]

    @staticmethod
    def readlink_fd(fd):
        return os.readlink("/proc/self/fd/%d" % fd)

    @staticmethod
    def mountinfo():
        with open("/proc/self/mountinfo", "rb") as f:
            return f.read(MOUNTINFO_MAX + 1).decode("utf-8", "surrogateescape")

    @staticmethod
    def ready(fds, timeout):
        return select.select(fds, [], [], timeout)[0]

    @staticmethod
    def wall():
        return time.time()

    @staticmethod
    def boot():
        return time.clock_gettime(time.CLOCK_BOOTTIME)

    @staticmethod
    def pid():
        return os.getpid()


DIR_FLAGS = os.O_RDONLY | os.O_DIRECTORY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_CLOEXEC", 0) | \
    getattr(os, "O_NONBLOCK", 0)
ANY_FLAGS = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_CLOEXEC", 0) | getattr(os, "O_NONBLOCK", 0)


class NotPlace(Exception):
    """Why a place, or a folder of it, is not marked: its words. soft: it is not there, or is a link (a folder
    made inside a place that is gone again before its mark is nothing of the place)."""

    def __init__(self, text, soft=False):
        super().__init__(text)
        self.soft = soft


def opened(kernel, path):
    """A descriptor of the folder or regular file at `path`, opened from / one part at a time with no link
    followed (O_NOFOLLOW at each part, the parts folders); raises NotPlace with why. The caller closes it."""
    parts = [p for p in path.split("/") if p]
    fd = kernel.open("/", DIR_FLAGS)
    try:
        for i, part in enumerate(parts):
            last = i == len(parts) - 1
            try:
                nxt = kernel.open(part, ANY_FLAGS if last else DIR_FLAGS, dir_fd=fd)
            except OSError as exc:
                if exc.errno == errno.ENOENT:
                    raise NotPlace(NOT_THERE % _why(exc), soft=True)
                if exc.errno in (errno.ELOOP, errno.ENOTDIR):
                    raise NotPlace(A_LINK % _why(exc), soft=True)
                raise NotPlace(NOT_THERE % _why(exc))
            kernel.close(fd)
            fd = nxt
        mode = kernel.fstat(fd).st_mode
        if not (stat.S_ISDIR(mode) or stat.S_ISREG(mode)):
            raise NotPlace(NOT_A_PLACE)
        out, fd = fd, None
        return out
    finally:
        if fd is not None:
            kernel.close(fd)


class Watcher:
    """The helper's core: the two groups, the places and their marks, the reaches held. start() returns None or why
    the kernel refused (beginning with PREFIX) and raises nothing; set_places() marks the places; the thread
    (run()) reads both groups; take() gives the reaches and the places' states, under the lock; stop() closes."""

    def __init__(self, kernel=None, thread=None, folders_max=FOLDERS_MAX, reaches_max=REACHES_MAX):
        self.kernel = kernel
        self._thread_class = thread or threading.Thread
        self.folders_max, self.reaches_max = folders_max, reaches_max
        self.lock = threading.Lock()
        self.reads = self.names = None
        self.places = []            # [{"label", "path", "state", "why", "since", "file", "folders"}]
        self.by_ino = {}            # (device, inode) -> entry of a marked folder or file
        self.by_handle = {}         # (fsid, handle type, handle) -> the same entry
        self.reaches = []
        self.counts = {"own": 0, "outside": 0, "marks_left": 0, "events": {"reads": 0, "names": 0}, "overflow": 0,
                       "closed": 0}
        self.unread, self.beyond, self.said = {}, {}, []
        self.since = self.last = None
        self.ended = None
        self._stopping = False
        self._thread = None
        self.moved_out = {}         # path -> (device, inode) of a folder renamed out of a place since the last ask

    # the groups ----------------------------------------------------------------------------------------------
    def start(self):
        try:
            self.kernel = self.kernel or Kernel()
            self.reads = self.kernel.init(READS_INIT, EVENT_FLAGS)
            self.names = self.kernel.init(NAMES_INIT, EVENT_FLAGS)
        except Exception as exc:
            self._close_groups()
            more = ""
            if isinstance(exc, OSError) and exc.errno in (errno.EPERM, errno.EACCES):
                more = "; fanotify is the root's here (the service runs as root), and no right is asked"
            return PREFIX + "fanotify_init was refused (%s)%s" % (_why(exc) if isinstance(exc, OSError) else
                                                                  _flat(exc), more)
        self.since = stamp(self.kernel.wall())
        return None

    def _close_groups(self):
        for name in ("reads", "names"):
            fd = getattr(self, name)
            setattr(self, name, None)
            if fd is not None:
                try:
                    self.kernel.close(fd)
                except OSError:
                    pass

    def own(self):
        return {0, 1, 2} | {fd for fd in (self.reads, self.names) if fd is not None}

    # the places ----------------------------------------------------------------------------------------------
    def set_places(self, places):
        with self.lock:
            now = stamp(self.kernel.wall())
            self.places = [{"label": p["label"], "path": p["path"], "state": NOT_PROTECTED, "why": "not marked yet",
                            "since": now, "file": False, "folders": 0} for p in places]
            for place in self.places:
                self._mark_place(place)

    def retry(self):
        """Every place NOT protected is tried again (at each ask)."""
        with self.lock:
            for place in self.places:
                if place["state"] != WATCHED:
                    self._mark_place(place)

    def _types_now(self):
        try:
            text = self.kernel.mountinfo()
        except OSError as exc:
            return None, _why(exc)
        if len(text) > MOUNTINFO_MAX:
            return None, "/proc/self/mountinfo holds more than %d bytes" % MOUNTINFO_MAX
        return mount_types(text), None

    def _entries(self, place):
        return [k for k, e in self.by_ino.items() if e["place"] is place]

    def _folders(self):
        return sum(p["folders"] for p in self.places)

    def _drop(self, entry, remove, left=True):
        """An entry let go: out of both tables; where `remove`, its marks removed through its path, opened again
        with no link followed and found to be the same folder or file; where that cannot be done and `left`, its
        marks are counted as left with the kernel (`marks_left`)."""
        self.by_ino.pop(entry["ino"], None)
        self.by_handle.pop(entry["handle"], None)
        if entry["folder"]:
            entry["place"]["folders"] -= 1
        if not remove:
            return
        try:
            fd = opened(self.kernel, entry["path"])
        except NotPlace:
            self.counts["marks_left"] += 2 if left else 0
            return
        try:
            st = self.kernel.fstat(fd)
            if (st.st_dev, st.st_ino) != entry["ino"]:
                self.counts["marks_left"] += 2 if left else 0
                return
            for group, mask in ((self.reads, READS_FOLDER if entry["folder"] else READS_FILE),
                                (self.names, NAMES_FOLDER if entry["folder"] else NAMES_FILE)):
                try:
                    self.kernel.mark(group, FAN_MARK_REMOVE | (FAN_MARK_ONLYDIR if entry["folder"] else 0), mask, fd,
                                     None)
                except OSError:
                    self.counts["marks_left"] += 1 if left else 0
        finally:
            self.kernel.close(fd)

    def _state(self, place, state, why):
        """A place's state; its `since` moves only where the state or its why changes."""
        if (place["state"], place["why"]) != (state, why):
            place.update(state=state, why=why, since=stamp(self.kernel.wall()))

    def _unmark(self, place, why, left=True):
        for key in self._entries(place):
            self._drop(self.by_ino[key], remove=True, left=left)
        place["folders"] = 0
        self._state(place, NOT_PROTECTED, why)

    def _inside(self, place):
        """The label of another place this one lies inside, or holds (one folder is one place's), or None."""
        mine = place["path"].rstrip("/") + "/"
        for other in self.places:
            if other is place:
                return None
            theirs = other["path"].rstrip("/") + "/"
            if mine.startswith(theirs) or theirs.startswith(mine):
                return other["label"]
        return None

    def _mark_place(self, place):
        for key in self._entries(place):   # a place marked again starts clean
            self._drop(self.by_ino[key], remove=True)
        place["folders"] = 0
        other = self._inside(place)
        if other is not None:
            self._state(place, NOT_PROTECTED, OVERLAP % words(other, LABEL_MAX))
            return
        types, why = self._types_now()
        try:
            if types is None:
                raise NotPlace(TYPE_UNKNOWN % why)
            fd = opened(self.kernel, place["path"])
        except NotPlace as exc:
            self._state(place, NOT_PROTECTED, str(exc))
            return
        try:
            place["file"] = not stat.S_ISDIR(self.kernel.fstat(fd).st_mode)
        except OSError as exc:
            self.kernel.close(fd)
            self._state(place, NOT_PROTECTED, UNREADABLE % _why(exc))
            return
        try:
            self._mark_tree(place, fd, place["path"], types, 0, top=True)   # it closes fd
        except NotPlace as exc:
            self._unmark(place, str(exc))
            return
        self._state(place, WATCHED, None)

    def _mark_one(self, place, fd, path, types, top):
        st = self.kernel.fstat(fd)
        folder = stat.S_ISDIR(st.st_mode)
        kind = types.get(st.st_dev)
        if kind is None:
            raise NotPlace(TYPE_UNKNOWN % "its device is in no line of /proc/self/mountinfo")
        if gives_none(kind):
            raise NotPlace((NONE_GIVEN if top else MOUNT_INSIDE) % words(kind, 40))
        if folder and (st.st_dev, st.st_ino) not in self.by_ino and self._folders() >= self.folders_max:
            raise NotPlace(PAST_FOLDERS)
        try:
            handle = self.kernel.handle(fd)
            fsid = fsid_bytes(self.kernel.fstatvfs(fd).f_fsid)
        except OSError as exc:
            raise NotPlace(MARK_REFUSED % ("name_to_handle_at", _why(exc)))
        for group, mask, word in ((self.reads, READS_FOLDER if folder else READS_FILE, "the reads' mark"),
                                  (self.names, NAMES_FOLDER if folder else NAMES_FILE, "the names' mark")):
            try:
                self.kernel.mark(group, FAN_MARK_ADD | (FAN_MARK_ONLYDIR if folder else 0), mask, fd, None)
            except OSError as exc:
                raise NotPlace(MARK_REFUSED % (word, _why(exc)))
        entry = {"place": place, "path": path, "folder": folder, "ino": (st.st_dev, st.st_ino),
                 "handle": (fsid, handle[0], handle[1]), "top": top}
        old = self.by_ino.get(entry["ino"])
        if old is not None:
            self.by_handle.pop(old["handle"], None)
            old["place"]["folders"] -= 1 if old["folder"] else 0
        self.by_ino[entry["ino"]] = entry
        self.by_handle[entry["handle"]] = entry
        place["folders"] += 1 if folder else 0
        return folder

    def _mark_tree(self, place, fd, path, types, depth, top=False):
        """Marks the folder or file `fd` names and, for a folder, every folder below it (a descriptor each, from its
        parent's, no link followed); closes fd. Raises NotPlace."""
        try:
            if depth > DEPTH_MAX:
                raise NotPlace(PAST_DEPTH)
            if not self._mark_one(place, fd, path, types, top):
                return
            try:
                names = self.kernel.names(fd)
            except OSError as exc:
                raise NotPlace(UNREADABLE % _why(exc))
            for name, folder in names:
                if not folder:
                    continue
                try:
                    child = self.kernel.open(name, DIR_FLAGS, dir_fd=fd)
                except OSError as exc:
                    if exc.errno in (errno.ENOENT, errno.ELOOP, errno.ENOTDIR):
                        continue   # gone, or a link, since it was listed: no folder of the place
                    raise NotPlace(UNREADABLE % _why(exc))
                self._mark_tree(place, child, path.rstrip("/") + "/" + name, types, depth + 1)
        finally:
            self.kernel.close(fd)

    def _made(self, entry, name):
        """A folder made inside a marked folder, or renamed into it: marked with what is inside it; a place that
        then passes a bound, or whose mark is refused, is NOT protected, its marks removed."""
        place = entry["place"]
        if place["state"] != WATCHED:
            return
        path = entry["path"].rstrip("/") + "/" + name
        self.moved_out.pop(path, None)
        types, why = self._types_now()
        try:
            if types is None:
                raise NotPlace(TYPE_UNKNOWN % why)
            depth = path.count("/") - place["path"].rstrip("/").count("/")
            fd = opened(self.kernel, path)
            try:
                folder = stat.S_ISDIR(self.kernel.fstat(fd).st_mode)
            except OSError:
                folder = False
            if not folder:
                self.kernel.close(fd)
                return
            self._mark_tree(place, fd, path, types, depth)   # it closes fd
        except NotPlace as exc:
            if not exc.soft:   # gone again, or a link, before its mark: nothing of the place is there
                self._unmark(place, str(exc))

    def _gone(self, entry, name, removed):
        """A folder removed, or renamed out of a marked folder: it and what was marked below it are let go. Removed,
        its marks went with it; renamed, they stay with the kernel unless it is renamed into a place again before
        the next ask (then it is marked again there): counted as left at that ask (`marks_left`)."""
        path = entry["path"].rstrip("/") + "/" + name
        for key in [k for k, e in self.by_ino.items() if e["path"] == path or e["path"].startswith(path + "/")]:
            e = self.by_ino[key]
            if not e["top"]:
                self._drop(e, remove=False)
                if not removed:
                    self.moved_out[e["path"]] = e["ino"]

    # the thread ----------------------------------------------------------------------------------------------
    def run_thread(self):
        self._thread = self._thread_class(target=self.run, name="raqib-protected", daemon=True)
        self._thread.start()

    def run(self):
        try:
            while not self._stopping:
                self.once(POLL_SECONDS)
        except BaseException as exc:
            with self.lock:
                if not self._stopping and self.ended is None:
                    self.ended = "the helper's thread ended (%s): from then on nothing is told" % _flat(exc)

    def once(self, timeout):
        """One wait for either group (at most `timeout`); the reads' group is read before the names' group, so a read
        queued before a renaming or a removal is told while its place is still marked."""
        fds = [fd for fd in (self.reads, self.names) if fd is not None]
        ready = self.kernel.ready(fds, timeout)
        if self.reads in ready:
            with self.lock:
                self._drain()
        if self.names in ready:
            data = self._read(self.names)
            if data:
                self.take(data, False)

    def _read(self, fd):
        try:
            return self.kernel.read(fd, READ_BYTES)
        except (BlockingIOError, InterruptedError):
            return b""

    def _drain(self, most=DRAIN_MOST):
        """The reads' group read until it holds nothing (at most `most` reads), under the lock."""
        for _ in range(most):
            if self.reads is None:
                return
            data = self._read(self.reads)
            if not data:
                return
            self._take(data, True)

    def _count_unread(self, why):
        if why in self.unread or len(self.unread) < UNREAD_MAX:
            self.unread[why] = self.unread.get(why, 0) + 1

    def take(self, data, reads):
        """Every event of one read of a group, under the lock; every descriptor closed. Raises nothing."""
        with self.lock:
            self._take(data, reads)

    def _take(self, data, reads):
        wall, boot = self.kernel.wall(), self.kernel.boot()
        self.last = stamp(wall)
        try:
            items = parse(data, self.own())
        except Exception as exc:
            self._count_unread("not read: %s" % type(exc).__name__)
            return
        me = self.kernel.pid()
        for item in items:
            fd = item[2]
            try:
                if item[0] == "unread":
                    self._count_unread(item[1])
                    continue
                _, mask, fd, pid, infos = item
                self.counts["events"]["reads" if reads else "names"] += 1
                if mask & FAN_Q_OVERFLOW:
                    self.counts["overflow"] += 1
                    continue
                if pid == me:
                    self.counts["own"] += 1
                    continue
                if reads:
                    self._on_read(mask, fd, pid, wall, boot)
                else:
                    if mask & (FAN_DELETE | FAN_MOVED_FROM | FAN_DELETE_SELF | FAN_MOVE_SELF):
                        self._drain()   # what was read before this change is told while the place is marked
                    self._on_name(mask, pid, infos, wall, boot)
            except Exception as exc:
                self._count_unread("not read: %s" % type(exc).__name__)
            finally:
                if fd is not None and fd >= 0:
                    try:
                        self.kernel.close(fd)
                        self.counts["closed"] += 1
                    except OSError:
                        self._count_unread("a descriptor that could not be closed")

    def _reach(self, entry, path, kind, done, pid, wall, boot):
        label = entry["place"]["label"]
        if entry["place"]["state"] != WATCHED:
            self.counts["outside"] += 1
            return
        if len(self.reaches) >= self.reaches_max:
            self.beyond[label] = self.beyond.get(label, 0) + 1
            return
        self.reaches.append({"at": stamp(wall), "boot": round(boot, 3), "pid": pid, "label": label,
                             "path": path, "kind": kind, "done": done})

    def _on_read(self, mask, fd, pid, wall, boot):
        if fd is None or fd < 0:
            self._count_unread("a read with no descriptor")
            return
        st = self.kernel.fstat(fd)
        path = self.kernel.readlink_fd(fd)
        folder = stat.S_ISDIR(st.st_mode)
        if not folder and st.st_nlink == 0 and path.endswith(DELETED):
            path = path[:-len(DELETED)]
        entry = self.by_ino.get((st.st_dev, st.st_ino))
        if entry is None or (not folder and not entry["top"]):
            parent = None
            if not folder and path.startswith("/"):
                try:
                    pst = self.kernel.lstat(os.path.dirname(path) or "/")
                    parent = self.by_ino.get((pst.st_dev, pst.st_ino))
                except OSError:
                    parent = None
            if parent is None or not parent["folder"]:
                self.counts["outside"] += 1   # moved out of every place before it was read, or never in one
                return
            entry = parent
        self._reach(entry, path, "folder" if folder else "file", done_of(mask & READS_FOLDER), pid, wall, boot)

    def _on_name(self, mask, pid, infos, wall, boot):
        by_name = [x for x in infos if x[0] == INFO_DFID_NAME]
        dirent = mask & (FAN_CREATE | FAN_DELETE | FAN_MOVED_FROM | FAN_MOVED_TO)
        folder = bool(mask & FAN_ONDIR)
        if dirent:
            if not by_name:
                self._count_unread("an event by name with no name")
                return
            _, fsid, htype, handle, raw = by_name[0]
            entry = self.by_handle.get((fsid, htype, handle))
            if entry is None or not entry["folder"]:
                self.counts["outside"] += 1
                return
            name = os.fsdecode(raw)
            if not name or "/" in name or name in (".", ".."):
                self._count_unread("an event by name whose name is not one part")
                return
            path = entry["path"].rstrip("/") + "/" + name
            self._reach(entry, path, "folder" if folder else "file", done_of(dirent), pid, wall, boot)
            if folder and mask & (FAN_DELETE | FAN_MOVED_FROM):
                self._gone(entry, name, removed=bool(mask & FAN_DELETE))
            if folder and mask & (FAN_CREATE | FAN_MOVED_TO):
                self._made(entry, name)
        selfish = mask & (FAN_DELETE_SELF | FAN_MOVE_SELF)
        if not selfish:
            return
        for kind, fsid, htype, handle, raw in infos:
            entry = self.by_handle.get((fsid, htype, handle))
            if entry is None or kind == INFO_DFID_NAME and raw not in (b".", b""):
                continue
            if entry["top"]:   # the place's own folder or file: its marks are lost (decision 7)
                place = entry["place"]
                if place["state"] == WATCHED:
                    self._reach(entry, place["path"], "file" if place["file"] else "folder", done_of(selfish), pid,
                                wall, boot)
                    gone = "removed" if selfish & FAN_DELETE_SELF else "renamed"
                    self._unmark(place, LOST % (gone, "by process %d" % pid), left=gone == "renamed")
            return
        if dirent == 0:
            self.counts["outside"] += 1

    # the face ------------------------------------------------------------------------------------------------
    def take_all(self):
        """(the reaches since the take before, the places' states, the counts): copies, under the lock."""
        with self.lock:
            live = set(self.by_ino)
            self.counts["marks_left"] += 2 * sum(1 for ino in self.moved_out.values() if ino not in live)
            self.moved_out = {}
            reaches, self.reaches = self.reaches, []
            return reaches, self.public_places(), self.public_counts()

    def public_places(self):
        return [{"label": p["label"], "state": p["state"], "why": p["why"], "since": p["since"],
                 "folders": p["folders"], "file": p["file"]} for p in self.places]

    def public_counts(self):
        lost = None
        if self.counts["overflow"]:
            lost = ("the kernel's queue of a group overflowed %d time(s) (FAN_Q_OVERFLOW): what came while it was"
                    " full is gone, for every place" % self.counts["overflow"])
        return {"since": self.since, "last": self.last, "events": dict(self.counts["events"]),
                "own": self.counts["own"], "outside": self.counts["outside"], "closed": self.counts["closed"],
                "marks_left": self.counts["marks_left"], "folders": self._folders(),
                "lost": {"count": self.counts["overflow"], "why": lost}, "unread": dict(self.unread),
                "beyond": dict(self.beyond), "ended": self.ended, "said": list(self.said)}

    def stop(self):
        self._stopping = True
        problems = []
        if self._thread is not None:
            self._thread.join(procevents.JOIN_SECONDS)
            if self._thread.is_alive():
                problems.append("the helper's thread did not end within %g s" % procevents.JOIN_SECONDS)
        self._close_groups()
        return problems


# --- the helper (a process of the watch's own) --------------------------------------------------------------------
VERSION = procevents.VERSION
ANSWER_KEYS = ("v", "ask", "reaches", "places", "more", "counts")
NOT_A_COMMAND = "not a command: the helper answers `read`, `read N` and `stop`, after its one `places` line"
PATH_PROGRAM = procevents.PATH_PROGRAM
SERVE_PROGRAM = PATH_PROGRAM + "; from raqib import protected; sys.exit(protected.main(['--serve']))"


def _line(value):
    return json.dumps(dict(value, v=VERSION), sort_keys=True, ensure_ascii=True) + "\n"


def pack(held, places, counts, ask, bound=SERVE_MAX, line_max=LINE_MAX):
    """One answer from `held` (the reaches, taken from in place): in order until the line would pass `line_max`
    bytes or hold `bound` reaches; "more" where any is left."""
    out = {"ask": ask, "reaches": [], "places": places, "more": False, "counts": counts}
    size = len(_line(out))
    while held and len(out["reaches"]) < bound:
        cost = len(json.dumps(held[0], sort_keys=True, ensure_ascii=True)) + 2
        if size + cost > line_max and out["reaches"]:
            break
        out["reaches"].append(held.pop(0))
        size += cost
    out["more"] = bool(held)
    return out


def serve(stdin=None, stdout=None, watcher=None, bound=SERVE_MAX, line_max=LINE_MAX):
    """The helper's loop. Its first line of input is `places` and the JSON list of the places ({"label", "path"});
    it starts the two groups, marks the places, says {"ready": null, "v": 1} (or why not, and returns 0), then
    answers each line: `read` or `read N` -> {"v", "ask", "reaches", "places", "more", "counts"} (the places NOT
    protected tried again first); `stop` or the end of its input -> 0; anything else -> {"error": NOT_A_COMMAND}
    (the line not echoed). 1 where the output cannot be written."""
    stdin = sys.stdin if stdin is None else stdin
    stdout = sys.stdout if stdout is None else stdout
    watcher = Watcher() if watcher is None else watcher

    def say(value):
        stdout.write(_line(value))
        stdout.flush()

    held = []
    try:
        first = stdin.readline(PLACES_BYTES_MAX + 1)
        places, why = None, None
        if not first.startswith("places ") or len(first) > PLACES_BYTES_MAX or not first.endswith("\n"):
            why = PREFIX + "the helper's first line was not its places"
        else:
            try:
                places = json.loads(first[len("places "):])
            except (ValueError, RecursionError):
                places = None
            got, bad = judge_places({"v": PLACES_VERSION, "places": places})
            why = PREFIX + "the helper's places are not of their form (%s)" % bad if bad else None
            places = got
        if why is None:
            why = watcher.start()
        if why is None:
            watcher.set_places(places)
            watcher.run_thread()
        try:
            say({"ready": why})
        except (OSError, ValueError):
            return 1
        if why:
            return 0
        for raw in stdin:
            parts = raw.split()
            if parts == ["stop"]:
                return 0
            number, ok = None, bool(parts) and parts[0] == "read" and len(parts) <= 2
            if ok and len(parts) == 2:
                try:
                    number = int(parts[1])
                except ValueError:
                    ok = False
            if not ok:
                out = {"error": NOT_A_COMMAND}
            else:
                watcher.retry()
                reaches, states, counts = watcher.take_all()
                held.extend(reaches)
                out = pack(held, states, counts, number, bound, line_max)
            try:
                say(out)
            except (OSError, ValueError):
                return 1
        return 0
    finally:
        watcher.stop()


def main(argv=None):
    """`python -m raqib.protected --serve`, the helper's own program (SERVE_PROGRAM). A Ctrl-C at the terminal does not
    end it: the end of its input does, so a watch that dies leaves none behind."""
    argv = sys.argv[1:] if argv is None else argv
    if argv != ["--serve"]:
        sys.stderr.write("usage: python -m raqib.protected --serve\n")
        return 2
    if hasattr(signal, "SIGINT"):
        signal.signal(signal.SIGINT, signal.SIG_IGN)
    return serve()


FROZEN = PREFIX + ("a packed Raqib carries no protected places' helper (on Linux the engine runs from its wheel, with"
                   " an interpreter)")


def command(executable=None, path=None, frozen=None):
    """The helper's command, as procevents.command makes its own: this interpreter, -I, -c SERVE_PROGRAM (a constant),
    and this process's absolute import path as JSON; None for a packed program (FROZEN)."""
    if bool(getattr(sys, "frozen", False)) if frozen is None else frozen:
        return None
    executable = sys.executable if executable is None else executable
    path = [p for p in (sys.path if path is None else path) if isinstance(p, str) and os.path.isabs(p)]
    return [executable, "-I", "-c", SERVE_PROGRAM, json.dumps(path)]


class Client(procevents.Helper):
    """The watch's client of the helper: procevents.Helper's (one ask out at a time, every wait bounded, lines of at
    most LINE_MAX, a pipe that never blocks the watch), its first write the places' line."""

    def __init__(self, line, started=None, popen=None, argv=None, thread=None, clock=None):
        self.line = line.encode("ascii")
        argv = command() if argv is None else argv
        self.frozen = argv is None
        super().__init__(started=started, popen=popen, argv=argv or ["-"], thread=thread, clock=clock)

    def start(self):
        if self.frozen:
            return FROZEN
        why = super().start()
        if why is not None or self.proc is None:
            return why
        try:
            if getattr(self, "_fd", None) is None:
                self.proc.stdin.write(self.line)
                self.proc.stdin.flush()
            elif getattr(self.proc.stdin, "raw", self.proc.stdin).write(self.line) != len(self.line):
                raise BlockingIOError("a part of the places was written")
        except (OSError, ValueError) as exc:
            self.stop(0)
            return "the places could not be handed to the helper (%s)" % _flat(exc)
        return None

    @staticmethod
    def _answer(got, number):
        return (got is not None and set(got) == set(ANSWER_KEYS) and got["ask"] == number
                and isinstance(got["ask"], int) and not isinstance(got["ask"], bool)
                and isinstance(got["reaches"], list) and isinstance(got["places"], list)
                and isinstance(got["more"], bool) and isinstance(got["counts"], dict))


# --- the watch's side: the places file, the helper's life, one ask a round ------------------------------------------
LATE_RUN = 3               # rounds late running after which the watch ends the helper and starts it again
EPISODE_NOT_STARTED = "not started: the helper of the protected places could not be started (%s)"
EPISODE_REFUSED = "refused: %s"
EPISODE_LATE = "late: the helper's answer did not come within %g s"
EPISODE_NOT_A_LINE = "not a line: the helper's answer was not its line"
EPISODE_ENDED = "ended: the helper of the protected places ended (%s); it is started again, once"
EPISODE_FINAL = ("ended for good: the helper of the protected places ended again (%s): no place is watched for the rest"
                 " of the watch")
LATE_WHY = "late %d rounds running (%g s each): ended by the watch"


def _num(x):
    return isinstance(x, int) and not isinstance(x, bool) and 0 <= x < 1 << 63


def reach_ok(r):
    """A reach of an answer in its shape: {"at", "boot", "pid", "label", "path", "kind", "done"}."""
    return (isinstance(r, dict) and set(r) == {"at", "boot", "pid", "label", "path", "kind", "done"}
            and isinstance(r["at"], str) and isinstance(r["boot"], (int, float)) and not isinstance(r["boot"], bool)
            and isinstance(r["pid"], int) and not isinstance(r["pid"], bool) and isinstance(r["label"], str)
            and isinstance(r["path"], str) and r["kind"] in ("file", "folder") and isinstance(r["done"], list)
            and r["done"] and all(d in DONE_WORDS for d in r["done"]))


def place_ok(p):
    return (isinstance(p, dict) and isinstance(p.get("label"), str) and p.get("state") in (WATCHED, NOT_PROTECTED)
            and (p.get("why") is None or isinstance(p.get("why"), str)))


class Feed:
    """The watch's side, one per watch (the reader's thread calls round(); close() from any thread). path: the
    places file; make(line): a factory of the helper's client for that places' line (a test gives a stand-in);
    timeout: the longest an ask waits (at most a quarter of the watch's interval: set_every). round() returns
    {"file": None | why the file is not used, "places": [{"label", "state", "why"}], "reaches": [...], "episode":
    None | the helper's hole, "counts": the helper's counts or None, "left": [(label, why)] of places past the
    line's bound, "changed": whether the places changed}; it raises nothing."""

    def __init__(self, path, make, timeout=None, reader=None):
        self.path, self.make = path, make
        self.read_places = reader or read_places
        self.timeout = procevents.ASK_SECONDS if timeout is None else timeout
        self.lock = threading.Lock()
        self.ident = self.problem = None
        self.places, self.left, self.line = [], [], None
        self.client, self.starts, self.final, self.closed, self.late_run = None, 0, None, None, 0
        self.states = []          # the places' states from the last answer
        self.problems = []
        self.read_once = False

    def set_every(self, every):
        if isinstance(every, (int, float)) and every > 0:
            self.timeout = min(procevents.ASK_SECONDS, every / 4.0)

    def _stop_client(self, within=None):
        client, self.client = self.client, None
        if client is not None:
            try:
                self.problems += (client.stop() if within is None else client.stop(within)) or []
            except Exception as exc:
                self.problems.append("the helper's stop failed: %s" % _flat(exc))

    def _start(self):
        self.starts += 1
        self.late_run = 0
        try:
            client = self.make(self.line)
            why = client.start()
        except Exception as exc:
            client, why = None, _flat(exc)
        if why:
            self.final = (EPISODE_NOT_STARTED if self.starts == 1 else EPISODE_FINAL) % words(why)
            return
        self.client = client

    def _not_protected(self, why):
        return [{"label": p["label"], "state": NOT_PROTECTED, "why": why} for p in self.places]

    def _ended(self, why):
        self._stop_client(self.timeout)
        if self.starts >= 2:
            self.final = EPISODE_FINAL % why
            return self.final
        self._start()
        return self.final or EPISODE_ENDED % why

    def _file(self):
        """Reads the places file where it changed; True where the places changed."""
        try:
            st = os.lstat(self.path)
            ident = (st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns)
        except FileNotFoundError:
            ident = None
        except OSError as exc:
            ident = ("unreadable", _why(exc))
        if self.read_once and ident == self.ident:
            return False
        self.read_once = True
        places, problem, got = self.read_places(self.path)
        self.ident = ident if got is None else got
        before = [(p["label"], p["path"]) for p in self.places]
        self.problem = problem
        self.places = places if problem is None else []
        if self.places:
            self.line, kept, self.left = places_line(self.places)
        else:
            self.line, self.left = None, []
        return before != [(p["label"], p["path"]) for p in self.places]

    def round(self):
        with self.lock:
            out = {"file": None, "places": [], "reaches": [], "episode": None, "counts": None, "left": [],
                   "changed": False}
            if self.closed is not None:
                out["episode"] = EPISODE_NOT_STARTED % self.closed
                return out
            try:
                changed = self._file()
            except Exception as exc:
                self.problem, self.places, self.line, changed = "it cannot be read (%s)" % _flat(exc), [], None, True
            out.update(file=self.problem, changed=changed, left=list(self.left))
            if changed:   # the places changed: the helper of the old ones is ended, one of the new ones started
                self._stop_client(self.timeout)
                self.starts, self.final, self.states = 0, None, []
                if self.line is not None:
                    self._start()
            if not self.places:
                return out
            if self.final is not None:
                out.update(episode=self.final, places=self._not_protected(self.final))
                return out
            try:
                answer, why = self.client.ask(self.timeout)
            except Exception as exc:
                answer, why = None, procevents.ENDED
                self.problems.append("the helper's client failed: %s" % _flat(exc))
            if why == procevents.STARTING:
                out["places"] = self.states or self._not_protected("the helper is starting: not marked yet")
                return out
            if why == procevents.REFUSED:
                self.final = EPISODE_REFUSED % words(getattr(self.client, "refused", None) or "no reason given")
                self._stop_client(self.timeout)
                out.update(episode=self.final, places=self._not_protected(self.final))
                return out
            if why == procevents.ENDED:
                said = getattr(self.client, "ended_why", None)
                episode = self._ended(words(said) if isinstance(said, str) and said else "its output ended")
                out.update(episode=episode, places=self._not_protected(episode))
                return out
            if why == procevents.LATE:
                self.late_run += 1
                if self.late_run >= LATE_RUN:
                    episode = self._ended(LATE_WHY % (LATE_RUN, self.timeout))
                    out.update(episode=episode, places=self._not_protected(episode))
                    return out
                out.update(episode=EPISODE_LATE % self.timeout, places=self.states or self._not_protected(
                    "the helper has not answered yet"))
                return out
            reaches, places, counts = (answer or {}).get("reaches"), (answer or {}).get("places"), \
                (answer or {}).get("counts")
            if why is not None or not (isinstance(reaches, list) and all(reach_ok(r) for r in reaches)
                                       and isinstance(places, list) and all(place_ok(p) for p in places)
                                       and isinstance(counts, dict)):
                out.update(episode=EPISODE_NOT_A_LINE, places=self.states or self._not_protected(EPISODE_NOT_A_LINE))
                return out
            self.late_run = 0
            known = {p["label"] for p in self.places}
            self.states = [{"label": p["label"], "state": p["state"], "why": p.get("why")} for p in places
                           if p["label"] in known]
            out.update(places=list(self.states), reaches=[r for r in reaches if r["label"] in known], counts=counts,
                       more=answer.get("more"))
            ended = counts.get("ended")
            if isinstance(ended, str) and ended:
                out["episode"] = self._ended("its thread ended: %s" % words(ended))
            return out

    def close(self, why="the watch stopped (Stop)"):
        with self.lock:
            self.closed = why
            self._stop_client()
            problems, self.problems = self.problems, []
            return problems


# --- whose a reach is (decision 5) --------------------------------------------------------------------------------
SLACK = 1.0       # seconds: a process that began later than a reach was read by more than this did not make it
DEPTH_MOST = 64   # parents walked at most
AGENT, NOBODY, UNKNOWN = "agent", "nobody", "unknown"
UNKNOWN_WORDS = ("the watch's record of processes does not hold it: it ended before it was known, or its beginning"
                 " was not heard")
DEEP_WORDS = "its parents in the record go deeper than %d" % DEPTH_MOST
SAMPLED_WORDS = "it is in the round's process sample and in no tree the watch holds"
PARENTS_WORDS = "its parents, by the process events' record, lead to no tree the watch holds"


def _ticks(start):
    """The ticks since boot of a start key "boot+N", or None."""
    if isinstance(start, str) and start.startswith("boot+"):
        try:
            return int(start[5:])
        except ValueError:
            return None
    return None


def place(pid, at, boot, hz, members, records, sampled, depth_most=DEPTH_MOST):
    """Whose the reach of process `pid`, read at `at` (wall seconds) and `boot` (seconds since boot), is, by the
    watch's own record of processes alone - nothing of the system is read here (a short process is gone by then:
    measured). members: {pid: [(tree key, its start key or None, its depth in the tree, its image)]}, the trees
    the watch holds (their roots, their process acts, the children they kept); records: {pid: [{"ppid", "ticks",
    "began" (wall seconds), "image"}]}, the process events' records (newest last); sampled: {pid: start key or
    None}, the round's process sample; hz: clock ticks a second (None: start keys are not compared). A process
    that began later than the reach by more than SLACK is not the one that made it. Returns (AGENT, key, depth,
    image), (NOBODY, why) or (UNKNOWN, why)."""
    def began_ok(start):
        ticks = _ticks(start)
        return ticks is None or not hz or boot is None or ticks / hz <= boot + SLACK

    def record(p):
        for rec in reversed(records.get(p) or ()):
            ticks, began = rec.get("ticks"), rec.get("began")
            if isinstance(ticks, int) and hz and boot is not None and ticks / hz > boot + SLACK:
                continue
            if isinstance(began, (int, float)) and at is not None and began > at + SLACK:
                continue
            return rec
        return None

    image = None
    p, steps, seen = pid, 0, set()
    while True:
        for key, start, depth, mimage in members.get(p) or ():
            if began_ok(start):
                return AGENT, key, depth + steps, image if steps else (mimage or image)
        rec = record(p)
        if steps == 0 and rec is not None:
            image = rec.get("image")
        if rec is None:
            if steps == 0:
                if p in sampled and began_ok(sampled[p]):
                    return NOBODY, SAMPLED_WORDS
                return UNKNOWN, UNKNOWN_WORDS
            return NOBODY, PARENTS_WORDS
        seen.add(p)
        p, steps = rec.get("ppid"), steps + 1
        if steps > depth_most:
            return UNKNOWN, DEEP_WORDS
        if not isinstance(p, int) or isinstance(p, bool) or p <= 1 or p in seen:
            return NOBODY, PARENTS_WORDS


# --- the line (decision 2) ------------------------------------------------------------------------------------------
TOOL = "file"
SOURCE = "os"
CWD = "host"      # no working directory is read for a reach: the host lines' word (raqib/host.py CWD)


def iso_ms(seconds):
    moment = datetime.datetime.fromtimestamp(seconds, tz=datetime.timezone.utc)
    return moment.strftime("%Y-%m-%dT%H:%M:%S.") + "%03dZ" % (moment.microsecond // 1000)


def reach_time(reach):
    """The wall seconds of a reach's `at`, or None."""
    try:
        return datetime.datetime.strptime(reach["at"], "%Y-%m-%dT%H:%M:%S.%fZ").replace(
            tzinfo=datetime.timezone.utc).timestamp()
    except (KeyError, TypeError, ValueError):
        return None


def line_pair(sid, seq, reach, placed, image=None, depth=None, unplaced=None, extra=None):
    """The two lines (pre, post) of one reach, as the engine's os file lines are (raqib/hooks/os_sysmon.py: one seq,
    tool file, source os, the path redacted as the hook redacts it and only its hash beside it): input_meta {"path",
    "label", "done" (words joined by ", "), "kind", "pid", "placed", "image", "depth", "time_from": "read"} - and
    "unplaced", why, on a reach not placed. The time is when the helper read the event (the kernel's event has
    none)."""
    from raqib.hooks import common
    at = reach_time(reach)
    meta = {"path": common.redact(reach["path"]), "label": reach["label"], "done": ", ".join(reach["done"]),
            "kind": reach["kind"], "pid": reach["pid"], "placed": bool(placed), "image": image,
            "time_from": "read"}
    if placed:
        meta["depth"] = depth
    else:
        meta["unplaced"] = unplaced
    if extra:
        meta.update(extra)
    digest = common.canonical_sha256({"path": reach["path"]})
    base = {"ts": iso_ms(at) if at is not None else reach["at"], "seq": seq, "session_id": sid, "cwd": CWD,
            "source": SOURCE, "tool": TOOL, "input_sha256": digest}
    return [dict(base, phase="pre", input_meta=dict(meta)),
            dict(base, phase="post", input_meta=dict(meta), output_meta={}, ok=True)]


if __name__ == "__main__":
    sys.exit(main())
