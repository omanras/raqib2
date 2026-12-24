"""Raqib 2, ADR-0014 decisions 2, 3, 5, 6 and 7 (task P4.1): the protected places, watched on Linux
(raqib/protected.py). Units with the kernel's side passed in: a Kernel of the test's own holds a file system in
memory, its marks and its descriptors; no fanotify call is made here (tests/test_protected_helper.py makes them, as
root)."""
import ast
import errno
import hashlib
import io
import json
import os
import stat
import struct
import subprocess
import sys
import threading
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from raqib import procevents, protected as pr  # noqa: E402
from raqib.hooks import common  # noqa: E402
from raqib.rules import engine, fixtures, trace  # noqa: E402

DEV = pr.device(8, 1)     # A-1: no name one system alone has is read at this file's top (os.makedev is Unix's)
SHARE = pr.device(0, 52)
MOUNTS = ("22 1 8:1 / / rw,relatime shared:1 - ext4 /dev/sda1 rw\n"
          "40 22 0:52 / /srv/share rw,relatime shared:9 - nfs4 files.example:/share rw\n")
FSID = 0x1122334455667788


class St:
    def __init__(self, mode, dev, ino, nlink=1):
        self.st_mode, self.st_dev, self.st_ino, self.st_nlink = mode, dev, ino, nlink


class FakeKernel:
    """A file system in memory: paths -> ("dir" | "file" | "link", dev, ino); descriptors; marks; events to read."""

    def __init__(self, tree=(), mounts=MOUNTS, pid=999):
        self.nodes = {"/": ("dir", DEV, 2)}
        self.ino = 100
        for path, kind in tree:
            self.add(path, kind)
        self.mounts, self.mypid = mounts, pid
        self.fds, self.next_fd, self.closed = {}, 10, []
        self.marks, self.refuse, self.inits, self.queue = [], {}, [], {}
        self.refuse_init = None
        self.wall_t, self.boot_t = 1795000000.0, 5000.0

    def add(self, path, kind, dev=None):
        self.ino += 1
        dev = dev if dev is not None else (SHARE if path.startswith("/srv/share") else DEV)
        self.nodes[path] = (kind, dev, self.ino)
        return self.ino

    def _fd(self, path):
        fd = self.next_fd
        self.next_fd += 1
        self.fds[fd] = path
        return fd

    def init(self, flags, event_flags):
        if self.refuse_init:
            raise OSError(self.refuse_init, os.strerror(self.refuse_init))
        self.inits.append(flags)
        return self._fd("<group %d>" % len(self.inits))

    def mark(self, group, flags, mask, fd, path=None):
        assert path is None and not mask & pr.PERMISSION
        where = self.fds[fd]
        if (where, flags & pr.FAN_MARK_REMOVE) in self.refuse:
            raise OSError(self.refuse[(where, flags & pr.FAN_MARK_REMOVE)], "refused")
        self.marks.append((group, flags, mask, where))

    def handle(self, fd):
        return 1, struct.pack("=Q", self.nodes[self.fds[fd]][2])

    def open(self, name, flags, dir_fd=None):
        path = name if dir_fd is None else (self.fds[dir_fd].rstrip("/") + "/" + name)
        node = self.nodes.get(path)
        if node is None:
            raise OSError(errno.ENOENT, "no such")
        if node[0] == "link":
            raise OSError(errno.ELOOP, "a link")
        if flags & os.O_DIRECTORY and node[0] != "dir":
            raise OSError(errno.ENOTDIR, "not a folder")
        return self._fd(path)

    def close(self, fd):
        assert fd in self.fds, fd
        self.closed.append(fd)
        del self.fds[fd]

    def fstat(self, fd):
        path = self.fds[fd]
        if path.startswith("<event "):
            kind, dev, ino, nlink = self.events_of[path]
            return St(stat.S_IFDIR if kind == "dir" else stat.S_IFREG, dev, ino, nlink)
        kind, dev, ino = self.nodes[path]
        return St(stat.S_IFDIR if kind == "dir" else stat.S_IFREG if kind == "file" else stat.S_IFLNK, dev, ino)

    def fstatvfs(self, fd):
        class V:
            f_fsid = FSID
        return V()

    def lstat(self, path):
        kind, dev, ino = self.nodes[path]
        return St(stat.S_IFDIR if kind == "dir" else stat.S_IFREG, dev, ino)

    def names(self, fd):
        base = self.fds[fd].rstrip("/") + "/"
        return [(p[len(base):], k == "dir") for p, (k, _, _) in sorted(self.nodes.items())
                if p.startswith(base) and "/" not in p[len(base):]]

    def readlink_fd(self, fd):
        return self.event_paths[self.fds[fd]]

    def mountinfo(self):
        return self.mounts

    def ready(self, fds, timeout):
        return [fd for fd in fds if self.queue.get(fd)]

    def read(self, fd, n):
        if not self.queue.get(fd):
            raise BlockingIOError()
        return self.queue[fd].pop(0)

    def wall(self):
        return self.wall_t

    def boot(self):
        return self.boot_t

    mono_t, free = 100.0, 10000   # the monotonic clock; the descriptors free to the helper (A-5)

    def mono(self):
        return self.mono_t

    def descriptors(self):
        return 20, 20 + self.free + pr.RESERVE

    def raise_limit(self):
        return "the limit of descriptors is 1024, its hard limit 1024: left as it is"

    def pid(self):
        return self.mypid

    # events ----------------------------------------------------------------------------------------------------
    events_of, event_paths = None, None

    def event_fd(self, path, kind="file", dev=DEV, ino=None, nlink=1, shown=None):
        """A descriptor an event brings: a file at `path` (its (dev, ino) given or the node's)."""
        self.events_of = self.events_of or {}
        self.event_paths = self.event_paths or {}
        node = self.nodes.get(path)
        ino = ino if ino is not None else (node[2] if node else 1)
        key = "<event %d>" % self.next_fd
        fd = self._fd(key)
        self.events_of[key] = (kind, dev, ino, nlink)
        self.event_paths[key] = shown or path
        return fd


def event(mask, fd, pid, infos=b""):
    return struct.pack("=IBBHQii", 24 + len(infos), 3, 0, 24, mask, fd, pid) + infos


def info(kind, path_ino, name=None, fsid=FSID):
    handle = struct.pack("=Q", path_ino)
    body = pr.fsid_bytes(fsid) + struct.pack("=Ii", len(handle), 1) + handle + (name + b"\0" if name is not None
                                                                               else b"")
    body += b"\0" * (-(4 + len(body)) % 4)
    return struct.pack("=BBH", kind, 0, 4 + len(body)) + body


TREE = [("/srv", "dir"), ("/srv/contracts", "dir"), ("/srv/contracts/2026", "dir"),
        ("/srv/contracts/2026/offer.pdf", "file"), ("/srv/contracts/notes.txt", "file"), ("/srv/keys", "dir"),
        ("/srv/keys/deploy.key", "file"), ("/srv/link", "link"), ("/srv/share", "dir"), ("/srv/share/x", "dir"),
        ("/srv/fifo", "fifo")]


def watcher(tree=TREE, places=(("contracts", "/srv/contracts"),), **kw):
    k = FakeKernel(tree)
    w = pr.Watcher(kernel=k, **kw)
    assert w.start() is None
    w.set_places([{"label": label, "path": path} for label, path in places])
    return w, k


def states(w):
    return {p["label"]: (p["state"], p["why"]) for p in w.public_places()}


# --- E1: the places file, its form judged -------------------------------------------------------------------------

def test_e1_the_places_file_is_judged_whole_and_a_bad_one_gives_nothing():
    good = {"v": 1, "places": [{"label": "contracts", "path": "/srv/contracts"}, {"label": "a key", "path": "/k"}]}
    assert pr.judge_places(good) == ([dict(p, names_leave=False) for p in good["places"]], None)   # P4.3: not said
    bad = [([], "an object of two keys"), ({"v": 2, "places": []}, "its v is 1"),
           ({"v": True, "places": []}, "its v is 1"), ({"v": 1, "places": {}}, "a list of at most 64"),
           ({"v": 1, "places": [{"label": "x", "path": "/a"}] * 2}, "named twice"),
           ({"v": 1, "places": [{"label": "", "path": "/a"}]}, "1 to 80 characters"),
           ({"v": 1, "places": [{"label": "x" * 81, "path": "/a"}]}, "1 to 80 characters"),
           ({"v": 1, "places": [{"label": "a\tb", "path": "/a"}]}, "letters and digits of any script"),
           ({"v": 1, "places": [{"label": 'a "b"', "path": "/a"}]}, "letters and digits of any script"),   # G-8
           ({"v": 1, "places": [{"label": "a<b>", "path": "/a"}]}, "letters and digits of any script"),
           ({"v": 1, "places": [{"label": "a&b", "path": "/a"}]}, "letters and digits of any script"),
           ({"v": 1, "places": [{"label": " a", "path": "/a"}]}, "no space at either end"),
           ({"v": 1, "places": [{"label": "x", "path": "/"}]}, "no file system's root"),   # G-7
           ({"v": 1, "places": [{"label": "x", "path": "/proc"}]}, "the kernel's own trees"),
           ({"v": 1, "places": [{"label": "x", "path": "/sys/kernel"}]}, "the kernel's own trees"),
           ({"v": 1, "places": [{"label": "x", "path": "/dev/shm"}]}, "the kernel's own trees"),
           ({"v": 1, "places": [{"label": "x", "path": "/srv/\udcff"}]}, "UTF-8, strictly"),   # G-8
           ({"v": 1, "places": [{"label": "x", "path": "relative"}]}, "a whole path"),
           ({"v": 1, "places": [{"label": "x", "path": "/a/../b"}]}, "written plainly"),
           ({"v": 1, "places": [{"label": "x", "path": "/a/"}]}, "written plainly"),
           ({"v": 1, "places": [{"label": "x", "path": "/a\0b"}]}, "no zero byte"),
           ({"v": 1, "places": [{"label": "x", "path": "/" + "a" * 4096}]}, "at most 4096 bytes"),
           ({"v": 1, "places": [{"label": "x", "path": "/a", "more": 1}]}, "two keys, label and path"),
           ({"v": 1, "places": [{"label": "x", "path": "/a", "names_leave": 1}]}, "names_leave is true or false"),
           ({"v": 1, "places": [{"label": "x", "path": "/a", "names_leave": None}]}, "names_leave is true or false"),
           ({"v": 1, "places": [{"label": "x", "path": "/a"}], "extra": 1}, "an object of two keys"),
           ({"v": 1, "places": [{"label": str(i), "path": "/p%d" % i} for i in range(65)]}, "at most 64")]
    for doc, words in bad:
        places, why = pr.judge_places(doc)
        assert places is None and words in why, (doc, why)


def test_h0_i6_a_label_takes_a_run_of_marks_after_a_letter_in_its_composed_form_and_none_that_shows_nothing():
    """P4.4 (ADR-0014 H-0) and P4.4b (I-6): the marks of the Unicode categories Mn, Mc and Me, which some scripts
    cannot be written without, in a run of at most four directly after a letter; the label in its composed form
    (NFC); the selectors of a variant and the joiner of graphemes refused - judged by the one pure function both sides
    call."""
    import unicodedata
    fatha, shadda, virama, vowel_sign_i = chr(0x064E), chr(0x0651), chr(0x094D), chr(0x093F)
    nfc = lambda text: unicodedata.normalize("NFC", text)   # noqa: E731
    good = [chr(0x0639) + fatha + chr(0x0642) + chr(0x062F),           # Arabic: a letter, its vowel mark (Mn)
            nfc(chr(0x0639) + shadda + fatha),                          # a shadda and a vowel on one letter: a run
            chr(0x0915) + virama + chr(0x0937) + vowel_sign_i,         # Devanagari: a virama (Mn), a vowel sign (Mc)
            chr(0x00E9) + "te 2026",                                    # an accented letter, composed
            "x" + chr(0x0300) + chr(0x0301) + chr(0x0302) + chr(0x0303),   # four marks: the most of a run (NFC: as is)
            "x" + chr(0x20DD)]                                          # an enclosing mark (Me) after a letter
    for label in good:
        assert label == nfc(label) and pr.label_problem(label) is None, ascii(label)
        assert pr.judge_places({"v": 1, "places": [{"label": label, "path": "/srv/a"}]})[1] is None
    bad = [fatha + chr(0x0639),            # first
           "1" + chr(0x0301),              # after a digit
           "a " + chr(0x0301),             # after a space
           "a-" + chr(0x0301),             # after a sign
           "2" + chr(0x20E3),              # a keycap (Me) after a digit
           "x" + chr(0x0300) + chr(0x0301) + chr(0x0302) + chr(0x0303) + chr(0x0304),   # a run of five
           "x" + chr(0xFE0F),              # a selector of a variant: shows nothing
           "x" + chr(0xE0101),             # one of the supplement's
           "a" + chr(0x034F) + "b"]        # the joiner of graphemes
    for label in bad:
        why = pr.label_problem(label)
        assert why is not None and "a run of at most 4 marks that join a letter directly after a letter" in why, (
            ascii(label))
    for decomposed in ("e" + chr(0x0301) + "te", chr(0x0639) + shadda + fatha):   # not composed: refused, said so
        assert decomposed != nfc(decomposed)
        assert pr.label_problem(decomposed) == "a label is in its composed form (Unicode NFC): the console composes " \
                                               "what is typed"


def test_e1_the_file_is_read_with_no_link_followed_regular_bounded_and_json(tmp_path):
    path = tmp_path / pr.PLACES_NAME
    assert pr.read_places(str(path)) == ([], None, None)   # nobody named a place: nothing, and no hole
    path.write_text(json.dumps({"v": 1, "places": [{"label": "keys", "path": "/srv/keys"}]}), encoding="utf-8")
    places, why, ident = pr.read_places(str(path))
    assert places == [{"label": "keys", "path": "/srv/keys", "names_leave": False}] and why is None and (
        ident[1] == path.stat().st_ino)
    other = tmp_path / "other.json"
    path.rename(other)
    path.symlink_to(other)
    assert pr.read_places(str(path))[:2] == (None, "it cannot be opened (ELOOP)")
    path.unlink()
    path.write_bytes(b"{" * 10)
    assert pr.read_places(str(path))[:2] == (None, "it is not JSON in UTF-8")
    path.write_bytes(b" " * (pr.PLACES_FILE_MAX + 1))
    assert pr.read_places(str(path))[:2] == (None, "it holds more than %d bytes" % pr.PLACES_FILE_MAX)
    path.unlink()
    path.mkdir()
    assert pr.read_places(str(path))[0] is None
    path.rmdir()
    path.write_text(json.dumps({"v": 1, "places": [{"label": "keys", "path": "keys"}]}), encoding="utf-8")
    places, why, _ = pr.read_places(str(path))
    assert places is None and why == "place 1: a path is a whole path of Linux (it begins with /)"


def test_e1_the_places_line_is_bounded_and_what_passes_is_said_by_its_label():
    many = [{"label": "place %d" % i, "path": "/" + ("p%d" % i) * 1200} for i in range(40)]
    line, kept, left = pr.places_line(many)
    assert len(line.encode("ascii")) <= pr.PLACES_BYTES_MAX and line.startswith("places ") and line.endswith("\n")
    assert kept and left and len(kept) + len(left) == 40 and all(why == pr.PAST_BYTES for _, why in left)
    assert json.loads(line[len("places "):]) == kept and left[0][0] == "place %d" % len(kept)


# --- E2: folder by folder, bounded, no link followed --------------------------------------------------------------

def test_e2_a_folder_is_marked_folder_by_folder_by_its_descriptors_and_every_descriptor_is_closed():
    w, k = watcher()
    assert states(w) == {"contracts": ("watched", None)}
    marked = sorted({m[3] for m in k.marks})
    assert marked == ["/srv/contracts", "/srv/contracts/2026"]   # never a file of a folder, never the file system
    for group, flags, mask, where in k.marks:
        assert flags == pr.FAN_MARK_ADD | pr.FAN_MARK_ONLYDIR and mask in (pr.READS_FOLDER, pr.NAMES_FOLDER)
    assert len(k.marks) == 4 and set(k.fds) == {10, 11}   # only the two groups' descriptors are left open
    assert k.inits == [pr.READS_INIT, pr.NAMES_INIT] and pr.NAMES_INIT & pr.FAN_REPORT_FID
    assert w.public_counts()["folders"] == 2


def test_e2_a_file_place_is_marked_on_itself_and_nothing_answers_an_open():
    w, k = watcher(places=[("a key", "/srv/keys/deploy.key")])
    assert states(w) == {"a key": ("watched", None)} and w.public_places()[0]["file"] is True
    assert {(m[2], m[3]) for m in k.marks} == {(pr.READS_FILE, "/srv/keys/deploy.key"),
                                               (pr.NAMES_FILE, "/srv/keys/deploy.key")}
    for mask in (pr.READS_FOLDER, pr.READS_FILE, pr.NAMES_FOLDER, pr.NAMES_FILE):
        assert not mask & pr.PERMISSION
    with pytest.raises(ValueError):
        pr.Kernel.mark(object.__new__(pr.Kernel), 3, pr.FAN_MARK_ADD, pr.FAN_OPEN | 0x10000, 4)


@pytest.mark.parametrize("path,words", [
    ("/srv/link", "it is a link, or leads through one (ELOOP)"),
    ("/srv/link/inside", "it is a link, or leads through one (ELOOP)"),
    ("/srv/none", "not there (ENOENT)"),
    ("/srv/keys/deploy.key/x", "it is a link, or leads through one (ENOTDIR)"),
    ("/srv/fifo", "it is neither a folder nor a regular file"),
    ("/srv/share", "on a file system of type nfs4, which gives no events here"),
])
def test_e2_a_place_that_is_a_link_not_there_on_a_share_or_no_file_is_not_protected_said(path, words):
    w, k = watcher(places=[("p", path)])
    state, why = states(w)["p"]
    assert state == "not protected" and why.startswith(words) and not k.marks and set(k.fds) == {10, 11}


def test_e2_a_share_mounted_inside_a_place_makes_it_not_protected_with_no_mark_left():
    tree = TREE + [("/srv/share/y", "dir")]
    k = FakeKernel(tree)
    k.add("/srv/contracts/mnt", "dir", dev=SHARE)
    w = pr.Watcher(kernel=k)
    w.start()
    w.set_places([{"label": "c", "path": "/srv/contracts"}])
    assert states(w)["c"] == ("not protected", pr.MOUNT_INSIDE % "nfs4")
    added = [m[3] for m in k.marks if not m[1] & pr.FAN_MARK_REMOVE]
    removed = [m[3] for m in k.marks if m[1] & pr.FAN_MARK_REMOVE]
    assert sorted(added) == sorted(removed) and w.by_ino == {} and w.public_counts()["folders"] == 0


def test_e2_the_bound_of_folders_makes_the_place_past_it_not_protected_and_its_marks_removed():
    w, k = watcher(places=[("keys", "/srv/keys"), ("contracts", "/srv/contracts")], folders_max=2)
    assert states(w) == {"keys": ("watched", None), "contracts": ("not protected", pr.PAST_FOLDERS)}
    assert {m[3] for m in k.marks if m[1] & pr.FAN_MARK_REMOVE} == {"/srv/contracts"}
    assert w.public_counts()["folders"] == 1 and w.public_counts()["marks_left"] == 0


def test_e2_a_mark_refused_or_a_type_unknown_or_places_one_inside_another_are_not_protected_said():
    k = FakeKernel(TREE)
    k.refuse[("/srv/contracts/2026", 0)] = errno.ENOSPC
    w = pr.Watcher(kernel=k)
    w.start()
    w.set_places([{"label": "c", "path": "/srv/contracts"}, {"label": "inner", "path": "/srv/contracts/2026"}])
    assert states(w) == {"c": ("not protected", pr.MARK_REFUSED % ("the reads' mark", "ENOSPC")),
                         "inner": ("not protected", pr.OVERLAP % "c")}
    k = FakeKernel(TREE, mounts="")
    w = pr.Watcher(kernel=k)
    w.start()
    w.set_places([{"label": "c", "path": "/srv/contracts"}])
    assert states(w)["c"][1] == pr.TYPE_UNKNOWN % "its device is in no line of /proc/self/mountinfo"


def test_e2_depth_past_its_bound_is_not_protected():
    tree = [("/srv", "dir"), ("/srv/d", "dir")]
    path = "/srv/d"
    for i in range(pr.DEPTH_MAX + 1):
        path += "/x"
        tree.append((path, "dir"))
    w, k = watcher(tree=tree, places=[("deep", "/srv/d")])
    assert states(w)["deep"] == ("not protected", pr.PAST_DEPTH) and w.by_ino == {}


def test_e2_the_mount_types_are_read_by_device_and_shares_give_none():
    types = pr.mount_types(MOUNTS + "bad line\n41 22 x:y / /z rw - ext4 a b\n")
    assert types == {DEV: "ext4", SHARE: "nfs4"}
    assert pr.gives_none("nfs4") and pr.gives_none("fuse.sshfs") and pr.gives_none("proc")
    assert not pr.gives_none("ext4") and not pr.gives_none("xfs") and not pr.gives_none("tmpfs")


# --- the kernel's messages: every length checked, nothing guessed ---------------------------------------------------

def test_parse_reads_events_and_their_handles_and_refuses_what_it_cannot_read():
    data = event(pr.FAN_OPEN, 7, 42) + event(pr.FAN_CREATE, -1, 43, info(pr.INFO_DFID_NAME, 5, b"new.txt"))
    got = pr.parse(data)
    assert got[0] == ("event", pr.FAN_OPEN, 7, 42, [])
    assert got[1][0] == "event" and got[1][4] == [(2, pr.fsid_bytes(FSID), 1, struct.pack("=Q", 5), b"new.txt")]
    assert pr.parse(b"\0" * 10) == [("bad", "a read's tail shorter than an event's header", None)]
    wrong = struct.pack("=IBBHQii", 24, 2, 0, 24, 1, 7, 1)
    assert pr.parse(wrong)[0][:3:2] == ("bad", None)   # a header not of version 3: its descriptor is never closed
    longer = struct.pack("=IBBHQii", 99, 3, 0, 24, 1, 7, 1)
    assert pr.parse(longer)[0][0] == "bad" and pr.parse(longer)[0][2] is None
    cut = event(pr.FAN_CREATE, -1, 1, struct.pack("=BBH", 2, 0, 40))
    assert pr.parse(cut) == [("unread", "an information record whose length is not in its event", None)]
    long_handle = struct.pack("=BBH", 1, 0, 4 + 8 + 8) + b"\0" * 8 + struct.pack("=Ii", 200, 1)
    assert pr.parse(event(pr.FAN_DELETE_SELF, -1, 1, long_handle))[0][1] == "a handle whose length is not in its record"
    no_zero = info(pr.INFO_DFID_NAME, 5, b"x")[:-4]
    no_zero = struct.pack("=BBH", 2, 0, len(no_zero)) + no_zero[4:]
    got = pr.parse(event(pr.FAN_CREATE, 9, 1, no_zero))
    assert got == [("unread", "a name with no zero byte at its end", 9)]   # its descriptor is still closed
    other_kind = struct.pack("=BBH", 4, 0, 8) + b"\0" * 4
    assert pr.parse(event(pr.FAN_OPEN, 7, 1, other_kind))[0] == ("event", pr.FAN_OPEN, 7, 1, [])
    assert pr.parse(event(pr.FAN_OPEN, 1, 1), own={0, 1, 2}) == [
        ("unread", "an event whose descriptor is one of the helper's own", None)]
    for n in range(0, 60):   # never raises on bytes
        pr.parse(os.urandom(n))


def test_fsid_bytes_is_val0_then_val1():
    assert pr.fsid_bytes(0x6F2E5C9EF0723790) == struct.pack("=II", 0xF0723790, 0x6F2E5C9E)


# --- E3 (the helper's part): what was done, by whom, where; every descriptor closed ---------------------------------

def reads(w, k, *events):
    k.queue.setdefault(w.reads, []).append(b"".join(events))
    w.once(0)


def names(w, k, *events):
    k.queue.setdefault(w.names, []).append(b"".join(events))
    w.once(0)


def test_e3_a_read_and_a_write_are_told_with_the_process_the_label_and_the_path_and_the_descriptor_closed():
    w, k = watcher()
    fd1 = k.event_fd("/srv/contracts/2026/offer.pdf")
    fd2 = k.event_fd("/srv/contracts/notes.txt")
    reads(w, k, event(pr.FAN_OPEN | pr.FAN_ACCESS, fd1, 4300),
          event(pr.FAN_OPEN | pr.FAN_MODIFY | pr.FAN_CLOSE_WRITE, fd2, 4301))
    got, places, counts = w.take_all()
    assert [(r["pid"], r["label"], r["path"], r["kind"], r["done"]) for r in got] == [
        (4300, "contracts", "/srv/contracts/2026/offer.pdf", "file", ["opened", "read"]),
        (4301, "contracts", "/srv/contracts/notes.txt", "file", ["opened", "written", "closed after writing"])]
    assert fd1 not in k.fds and fd2 not in k.fds and counts["closed"] == 2
    assert got[0]["at"] == pr.stamp(k.wall_t) and got[0]["boot"] == k.boot_t


def test_e3_a_folder_listed_its_own_reads_and_reaches_outside_a_place_are_counted_not_told():
    w, k = watcher()
    fd = k.event_fd("/srv/contracts/2026", kind="dir")
    own = k.event_fd("/srv/contracts/notes.txt")
    outside = k.event_fd("/srv/keys/deploy.key")
    reads(w, k, event(pr.FAN_OPEN | pr.FAN_ACCESS | pr.FAN_ONDIR, fd, 50), event(pr.FAN_OPEN, own, 999),
          event(pr.FAN_OPEN, outside, 51))
    got, _, counts = w.take_all()
    assert [(r["kind"], r["done"], r["path"]) for r in got] == [("folder", ["opened", "read"], "/srv/contracts/2026")]
    # A-8: a file the helper cannot hold to a place (its folder is no marked one) is counted by the place it may be
    # of - a watched place on its file system - and said as not seen; never told
    assert counts["own"] == 1 and counts["not_seen"] == {"contracts": 1} and not {fd, own, outside} & set(k.fds)


def test_e3_a_file_removed_before_its_read_is_named_without_the_kernels_word_deleted():
    w, k = watcher()
    fd = k.event_fd("/srv/contracts/gone.txt", ino=777, nlink=0, shown="/srv/contracts/gone.txt (deleted)")
    reads(w, k, event(pr.FAN_OPEN, fd, 60))
    assert [r["path"] for r in w.take_all()[0]] == ["/srv/contracts/gone.txt"]


def test_e3_made_renamed_removed_by_name_and_a_folder_made_inside_is_marked_when_told():
    w, k = watcher()
    top = k.nodes["/srv/contracts"][2]
    k.add("/srv/contracts/made", "dir")
    k.add("/srv/contracts/made/deeper", "dir")
    names(w, k, event(pr.FAN_CREATE | pr.FAN_MOVED_FROM, -1, 70, info(2, top, b"new.txt")),
          event(pr.FAN_MOVED_TO, -1, 70, info(2, top, b"kept.txt")),
          event(pr.FAN_DELETE, -1, 71, info(2, top, b"old.txt")),
          event(pr.FAN_CREATE | pr.FAN_ONDIR, -1, 72, info(2, top, b"made")))
    got = w.take_all()[0]
    assert [(r["path"], r["done"], r["kind"], r["pid"]) for r in got] == [
        ("/srv/contracts/new.txt", ["made", "renamed away"], "file", 70),   # P4.4 (C-9): the one vocabulary
        ("/srv/contracts/kept.txt", ["renamed here"], "file", 70),
        ("/srv/contracts/old.txt", ["removed"], "file", 71),
        ("/srv/contracts/made", ["made"], "folder", 72)]
    assert {"/srv/contracts/made", "/srv/contracts/made/deeper"} <= {m[3] for m in k.marks}
    assert w.public_counts()["folders"] == 4 and set(k.fds) == {10, 11}


def test_e3_a_folder_made_that_passes_the_bound_makes_the_place_not_protected_and_removes_its_marks():
    w, k = watcher(folders_max=2)
    top = k.nodes["/srv/contracts"][2]
    k.add("/srv/contracts/made", "dir")
    names(w, k, event(pr.FAN_CREATE | pr.FAN_ONDIR, -1, 72, info(2, top, b"made")))
    assert states(w)["contracts"] == ("not protected", pr.PAST_FOLDERS) and w.by_ino == {}
    w.retry()   # tried again at the next ask, and still past it
    assert states(w)["contracts"] == ("not protected", pr.PAST_FOLDERS)


def test_e3_a_folder_renamed_out_is_let_go_and_its_marks_counted_as_left_unless_renamed_in_again():
    w, k = watcher()
    top = k.nodes["/srv/contracts"][2]
    names(w, k, event(pr.FAN_MOVED_FROM | pr.FAN_ONDIR, -1, 80, info(2, top, b"2026")))
    assert "/srv/contracts/2026" not in {e["path"] for e in w.by_ino.values()}
    assert w.take_all()[2]["marks_left"] == 2
    names(w, k, event(pr.FAN_MOVED_FROM | pr.FAN_ONDIR, -1, 80, info(2, top, b"2026")),
          event(pr.FAN_MOVED_TO | pr.FAN_ONDIR, -1, 80, info(2, top, b"2026")))
    assert w.take_all()[2]["marks_left"] == 2   # renamed within the place: marked again, nothing more left


def test_e7_a_place_whose_own_folder_or_file_is_removed_has_lost_its_marks_and_is_marked_again_when_it_is_back():
    w, k = watcher(places=[("a key", "/srv/keys/deploy.key")])
    ino = k.nodes["/srv/keys/deploy.key"][2]
    del k.nodes["/srv/keys/deploy.key"]
    names(w, k, event(pr.FAN_DELETE_SELF, -1, 90, info(pr.INFO_FID, ino)))
    got, places, _ = w.take_all()
    assert [(r["label"], r["done"], r["pid"]) for r in got] == [("a key", ["removed"], 90)]
    assert places[0]["state"] == "not protected" and places[0]["why"] == pr.LOST % "removed"   # no number: folded
    w.retry()
    assert states(w)["a key"] == ("not protected", "not there (ENOENT)")
    k.add("/srv/keys/deploy.key", "file")
    w.retry()
    assert states(w)["a key"] == ("watched", None)


def test_e3_a_read_queued_before_a_removal_is_told_while_its_place_is_still_marked():
    w, k = watcher(places=[("a key", "/srv/keys/deploy.key")])
    ino = k.nodes["/srv/keys/deploy.key"][2]
    fd = k.event_fd("/srv/keys/deploy.key", shown="/srv/keys/moved.key")
    k.queue[w.reads] = [event(pr.FAN_OPEN | pr.FAN_ACCESS, fd, 91)]
    k.queue[w.names] = [event(pr.FAN_MOVE_SELF, -1, 91, info(pr.INFO_FID, ino))]
    w.take(k.queue[w.names].pop(0), False)   # the names' group first: it reads the reads' group before it acts
    got = w.take_all()[0]
    assert [(r["done"], r["path"]) for r in got] == [(["opened", "read"], "/srv/keys/moved.key"), (["renamed away"],
                                                                                                  "/srv/keys/deploy.key")]


# --- E5: lost, past a bound, not read: counted and said ---------------------------------------------------------

def test_e5_an_overflow_reaches_past_the_bound_and_messages_not_read_are_counted():
    w, k = watcher(reaches_max=1)
    fds = [k.event_fd("/srv/contracts/notes.txt") for _ in range(3)]
    reads(w, k, event(pr.FAN_Q_OVERFLOW, -1, 0), *[event(pr.FAN_OPEN, fd, 100 + i) for i, fd in enumerate(fds)],
          b"\1\2\3")
    got, _, counts = w.take_all()
    assert len(got) == 1 and counts["beyond"] == {"contracts": 2} and counts["lost"]["count"] == 1
    assert "overflowed 1 time(s)" in counts["lost"]["why"]
    assert counts["unread"] == {"a read's tail shorter than an event's header": 1}
    assert not set(fds) & set(k.fds)


def test_e5_a_descriptor_is_closed_even_where_its_event_cannot_be_taken():
    w, k = watcher()
    fd = k.event_fd("/srv/contracts/notes.txt")
    k.readlink_fd = lambda fd: (_ for _ in ()).throw(OSError(errno.EBADF, "gone"))
    reads(w, k, event(pr.FAN_OPEN, fd, 5))
    assert fd not in k.fds and w.public_counts()["unread"] == {"not read: OSError": 1}


def test_e5_the_kernel_refusing_fanotify_is_said_and_nothing_is_left_open():
    k = FakeKernel(TREE)
    k.refuse_init = errno.EPERM
    w = pr.Watcher(kernel=k)
    why = w.start()
    assert why.startswith(pr.PREFIX + "fanotify_init was refused (EPERM)") and "root" in why and not k.fds


# --- the helper's loop and its client ------------------------------------------------------------------------------

def test_the_helper_takes_its_places_says_ready_answers_reads_and_ends_with_its_input():
    k = FakeKernel(TREE)
    w = pr.Watcher(kernel=k, thread=NoThread)
    line, _, _ = pr.places_line([{"label": "contracts", "path": "/srv/contracts"}])
    out = io.StringIO()
    code = pr.serve(io.StringIO(line + "read 1\nhello\nread x\nread 2\nstop\nread 3\n"), out, w)
    lines = [json.loads(x) for x in out.getvalue().splitlines()]
    assert code == 0 and lines[0] == {"ready": None, "v": 1}
    assert set(lines[1]) == set(pr.ANSWER_KEYS) and lines[1]["ask"] == 1 and lines[1]["places"][0]["state"] == "watched"
    assert lines[2] == {"error": pr.NOT_A_COMMAND, "v": 1} == lines[3] and lines[4]["ask"] == 2 and len(lines) == 5
    assert not k.fds   # stopped: the groups closed
    out = io.StringIO()
    assert pr.serve(io.StringIO("read 1\n"), out, pr.Watcher(kernel=FakeKernel(TREE))) == 0
    assert json.loads(out.getvalue())["ready"] == pr.PREFIX + "the helper's first line was not its places"
    out = io.StringIO()
    pr.serve(io.StringIO('places [{"label": "x", "path": "rel"}]\n'), out, pr.Watcher(kernel=FakeKernel(TREE)))
    assert "not of their form" in json.loads(out.getvalue())["ready"]


def test_an_answer_is_bounded_and_says_more():
    held = [{"at": "t", "boot": 1.0, "pid": i, "label": "l", "path": "/p/%d" % i, "kind": "file", "done": ["read"]}
            for i in range(5)]
    got = pr.pack(held, [], {}, 3, bound=2)
    assert len(got["reaches"]) == 2 and got["more"] and len(held) == 3
    got = pr.pack(held, [], {}, 4, line_max=200)
    assert len(got["reaches"]) == 1 and got["more"]


class NoThread:
    def __init__(self, target=None, name=None, daemon=None, args=()):
        self.target = target

    def start(self):
        pass

    def join(self, timeout=None):
        pass

    def is_alive(self):
        return False


def test_the_client_hands_its_places_first_and_a_packed_raqib_is_refused():
    class Pipe:   # no descriptor: written as it is (procevents.Helper's stand-in road)
        def __init__(self):
            self.data = b""

        def write(self, data):
            self.data += data
            return len(data)

        def flush(self):
            pass

        def close(self):
            pass

        def getvalue(self):
            return self.data

    class Proc:
        pid = 4
        stdin = Pipe()
        stdout = io.BytesIO(b'{"ready": null, "v": 1}\n')

        def wait(self, timeout=None):
            return 0
    proc = Proc()
    c = pr.Client("places []\n", popen=lambda argv, **kw: proc, thread=NoThread)
    assert c.start() is None and proc.stdin.getvalue() == b"places []\n"
    assert pr.Client("places []\n", argv=None, popen=lambda *a, **k: proc).argv[1:4] == ["-I", "-B", "-c"]
    frozen = pr.Client("places []\n", argv=None)
    frozen.frozen = True
    assert frozen.start() == pr.FROZEN
    assert pr.command(frozen=True) is None and pr.command(executable="py", path=["/x", "rel"], frozen=False) == [
        "py", "-I", "-B", "-c", pr.SERVE_PROGRAM, '["/x"]']
    assert pr.Client._answer({"v": 1, "ask": 2, "reaches": [], "places": [], "more": False, "counts": {}}, 2)
    assert not pr.Client._answer({"v": 1, "ask": 2, "processes": []}, 2)


# --- the watch's side: the file, the helper's life ------------------------------------------------------------------

class Stand:
    """A stand-in client: answers from a script; records its stop."""

    def __init__(self, line, script):
        self.line, self.script, self.stopped, self.refused, self.ended_why = line, script, [], None, None

    def start(self):
        return None

    def ask(self, timeout):
        step = self.script.pop(0) if self.script else (None, procevents.LATE)
        if step[1] == procevents.REFUSED:
            self.refused = "the kernel said no"
        return step

    def stop(self, within=None):
        self.stopped.append(within)
        return []


def answer(reaches=(), places=(("contracts", "watched", None),), counts=None):
    return {"v": 1, "ask": 1, "reaches": list(reaches), "places": [{"label": l, "state": s, "why": y}
                                                                 for l, s, y in places],
            "more": False, "counts": counts or {"since": "a", "lost": {"count": 0}}}, None


def feed_with(tmp_path, scripts, places=(("contracts", "/srv/contracts"),)):
    path = tmp_path / pr.PLACES_NAME
    path.write_text(json.dumps({"v": 1, "places": [{"label": l, "path": p} for l, p in places]}), encoding="utf-8")
    made = []

    def make(line):
        made.append(Stand(line, scripts.pop(0) if scripts else []))
        return made[-1]
    return pr.Feed(str(path), make), made, path


def test_e1_the_feed_reads_the_file_starts_one_helper_and_starts_another_when_the_places_change(tmp_path):
    reach = {"at": pr.stamp(1795000000.0), "boot": 1.0, "pid": 7, "label": "contracts", "path": "/srv/contracts/a",
             "kind": "file", "done": ["read"]}
    f, made, path = feed_with(tmp_path, [[answer([reach]), answer()], [answer(places=[("keys", "watched", None)])]])
    got = f.round()
    assert got["reaches"] == [dict(reach, leave=False)] and got["places"] == [   # P4.3: names kept, not said
        {"label": "contracts", "state": "watched", "why": None}]
    assert len(made) == 1 and made[0].line.startswith("places ") and got["changed"]
    assert json.loads(made[0].line[len("places "):]) == [{"label": "contracts", "path": "/srv/contracts"}]
    assert f.round()["changed"] is False and len(made) == 1
    path.write_text(json.dumps({"v": 1, "places": [{"label": "keys", "path": "/srv/keys"}]}), encoding="utf-8")
    got = f.round()
    assert got["changed"] and len(made) == 2 and made[0].stopped and got["places"][0]["label"] == "keys"
    path.write_text("not json", encoding="utf-8")
    got = f.round()
    assert got["file"] == "it is not JSON in UTF-8" and got["places"] == [] and made[1].stopped
    assert f.close() == []


def test_e5_a_refused_helper_is_final_an_ended_one_is_started_again_once_and_every_place_is_not_protected(tmp_path):
    f, made, _ = feed_with(tmp_path, [[(None, procevents.REFUSED)]])
    got = f.round()
    assert got["episode"] == "refused: the kernel said no" and got["places"][0]["state"] == "not protected"
    assert f.round()["episode"] == "refused: the kernel said no" and len(made) == 1
    f, made, _ = feed_with(tmp_path, [[(None, procevents.ENDED)], [(None, procevents.ENDED)]])
    got = f.round()
    assert got["episode"].startswith("ended: ") and len(made) == 2 and got["places"][0]["why"] == got["episode"]
    got = f.round()
    assert got["episode"].startswith("ended for good: ") and len(made) == 2
    f, made, _ = feed_with(tmp_path, [[(None, procevents.LATE)] * 3, []])
    assert f.round()["episode"].startswith("late: ") and f.round()["episode"].startswith("late: ")
    assert f.round()["episode"].startswith("ended: ") and len(made) == 2   # late three rounds running: ended
    # A-4: a reach not of its shape is dropped and counted by the label it names (or none), the rest taken
    good = {"at": pr.stamp(1795000000.0), "boot": 1.0, "pid": 7, "label": "contracts", "path": "/srv/contracts/a",
            "kind": "file", "done": ["read"]}
    f, made, _ = feed_with(tmp_path, [[({"v": 1, "ask": 1, "reaches": [{"pid": "x"}, dict(good, done=["eaten"]), good],
                                         "places": [], "more": False, "counts": {}}, None)]])
    got = f.round()
    assert got["episode"] is None and got["reaches"] == [dict(good, leave=False)]
    assert got["dropped"] == {pr.UNLABELLED: 1, "contracts": 1}
    f, made, _ = feed_with(tmp_path, [[answer(), ({"v": 1, "ask": 1, "reaches": {}, "places": [], "more": False,
                                                   "counts": {}}, None), answer()]])
    assert f.round()["places"][0]["state"] == "watched"
    got = f.round()   # P4.2b (C-10, G-3): every place NOT protected, by its label, until the next good answer
    assert got["episode"] == pr.EPISODE_NOT_A_LINE and got["places"] == [
        {"label": "contracts", "state": "not protected", "why": pr.EPISODE_NOT_A_LINE}]
    assert f.round()["places"][0]["state"] == "watched"


def test_e5_a_feed_whose_file_names_no_place_starts_no_helper(tmp_path):
    f, made, path = feed_with(tmp_path, [], places=())
    assert f.round()["places"] == [] and made == []
    path.unlink()
    assert f.round() == {"file": None, "places": [], "reaches": [], "episode": None, "counts": None, "left": [],
                         "changed": False, "gone": []} and made == []


# --- E3: whose a reach is (decision 5) -----------------------------------------------------------------------------

KEY = (4242, "agent", "boot+100")
MEMBERS = {4242: [(KEY, "boot+100", 0, "agent")], 4300: [(KEY, "boot+200", 1, "sh")]}


def test_e3_a_reach_is_placed_by_the_watchs_own_record_never_by_a_look_at_the_system():
    at, boot, hz = 1795000000.0, 5000.0, 100
    assert pr.place(4242, at, boot, hz, MEMBERS, {}, {}) == (pr.AGENT, KEY, 0, "agent")
    assert pr.place(4300, at, boot, hz, MEMBERS, {}, {}) == (pr.AGENT, KEY, 1, "sh")
    records = {5000: [{"ppid": 4300, "ticks": 400000, "began": at - 2, "image": "cat"}],
               5001: [{"ppid": 5000, "ticks": 400010, "began": at - 1, "image": "python3"}]}
    assert pr.place(5001, at, boot, hz, MEMBERS, records, {}) == (pr.AGENT, KEY, 3, "python3")
    assert pr.place(6000, at, boot, hz, MEMBERS, records, {6000: "boot+50"}) == (pr.NOBODY, pr.SAMPLED_WORDS)
    records[6001] = [{"ppid": 1, "ticks": 1, "began": at - 9, "image": "cron"}]
    assert pr.place(6001, at, boot, hz, MEMBERS, records, {}) == (pr.NOBODY, pr.FIRST_WORDS)
    records[6002] = [{"ppid": 6003, "ticks": 1, "began": at - 9, "image": "x"}]
    # A-2: a parent the record does not hold: not placed (kept), never nobody's; held outside every tree: nobody's
    assert pr.place(6002, at, boot, hz, MEMBERS, records, {}) == (pr.UNKNOWN, pr.PARENT_UNKNOWN_WORDS)
    assert pr.place(6002, at, boot, hz, MEMBERS, records, {6003: "boot+0"}) == (pr.NOBODY, pr.PARENTS_WORDS)
    assert pr.place(6002, at, boot, hz, MEMBERS, records, {6003: "boot+2"})[0] == pr.UNKNOWN   # begun after its child
    assert pr.place(7000, at, boot, hz, MEMBERS, records, {}) == (pr.UNKNOWN, pr.UNKNOWN_WORDS)


def test_e3_a_process_that_began_after_the_reach_did_not_make_it_and_a_long_chain_is_not_placed():
    at, boot, hz = 1795000000.0, 5000.0, 100
    later = {4300: [(KEY, "boot+%d" % ((boot + 5) * hz), 1, "sh")]}
    assert pr.place(4300, at, boot, hz, later, {}, {}) == (pr.UNKNOWN, pr.UNKNOWN_WORDS)
    records = {8000: [{"ppid": 4300, "ticks": None, "began": at + 30, "image": "late"}]}
    assert pr.place(8000, at, boot, hz, MEMBERS, records, {})[0] == pr.UNKNOWN
    chain = {i: [{"ppid": i + 1, "ticks": None, "began": at - 1, "image": None}] for i in range(10000, 10100)}
    assert pr.place(10000, at, boot, hz, MEMBERS, chain, {}) == (pr.UNKNOWN, pr.DEEP_WORDS)
    loop = {9000: [{"ppid": 9001, "began": at - 1}], 9001: [{"ppid": 9000, "began": at - 1}]}
    assert pr.place(9000, at, boot, hz, MEMBERS, loop, {}) == (pr.UNKNOWN, pr.PARENT_UNKNOWN_WORDS)


def test_c10_g1_a_record_whose_beginning_was_not_heard_names_no_parent_of_its_own():
    at, boot, hz = 1795000000.0, 5000.0, 100
    reparented = {6001: [{"ppid": 1, "ticks": 1, "began": None, "image": "cat"}]}   # its parent read at exec: pid 1
    assert pr.place(6001, at, boot, hz, MEMBERS, reparented, {}) == (pr.UNKNOWN, pr.NO_BEGIN_WORDS)   # never nobody's
    above = {5000: [{"ppid": 6002, "ticks": 4, "began": at - 2, "image": "sh"}],
             6002: [{"ppid": 1, "ticks": 2, "began": None, "image": "x"}]}
    assert pr.place(5000, at, boot, hz, MEMBERS, above, {}) == (pr.UNKNOWN, pr.NO_BEGIN_WORDS)
    # and the watch is given no record whose fork was not heard: the round's text holds none of it
    from raqib import host as host_mod
    no_fork = {"pid": 700, "ppid": 1, "exe": "/usr/bin/cat", "name": "cat", "earlier": [], "dropped": 0,
               "started_ticks": 5, "began": None, "ended": None, "code": None, "signal": None,
               "unread": {"began": procevents.NO_FORK}}
    assert host_mod._pe_given(no_fork) is None


def test_c10_g2_a_member_with_no_start_known_is_not_believed_for_its_number_alone():
    at, boot, hz = 1795000000.0, 5000.0, 100
    unknown = {4500: [(KEY, None, 1, "sh")]}
    assert pr.place(4500, at, boot, hz, unknown, {}, {}) == (pr.UNKNOWN, pr.NO_START_WORDS)
    assert pr.place(4500, at, boot, hz, unknown, {}, {4500: None}) == (pr.UNKNOWN, pr.NO_START_WORDS)   # not nobody's
    parent = {4500: [{"ppid": 4242, "ticks": 100, "began": at - 5, "image": "sh"}]}
    assert pr.place(4500, at, boot, hz, {**unknown, **MEMBERS}, parent, {})[0] == pr.AGENT   # its record places it
    first = {4500: [{"ppid": 1, "ticks": 100, "began": at - 5, "image": "sh"}]}
    assert pr.place(4500, at, boot, hz, unknown, first, {}) == (pr.UNKNOWN, pr.NO_START_WORDS)


def test_e2_a9_a_member_whose_number_the_sample_or_the_newest_record_gives_another_start_did_not_make_it():
    at, boot, hz = 1795000000.0, 5000.0, 100
    kept = {4400: [(KEY, "boot+300", 1, "sh")]}   # a child the tree kept, its end not heard
    assert pr.place(4400, at, boot, hz, kept, {}, {}) == (pr.AGENT, KEY, 1, "sh")
    assert pr.place(4400, at, boot, hz, kept, {}, {4400: "boot+900"})[0] == pr.NOBODY   # another holds it now
    newest = {4400: [{"ppid": 1, "ticks": 950, "began": at - 1, "image": "other"}]}
    assert pr.place(4400, at, boot, hz, kept, newest, {}) == (pr.NOBODY, pr.FIRST_WORDS)
    unheard = {4400: [{"ppid": 77, "ticks": 950, "began": at - 1, "image": "other"}]}
    assert pr.place(4400, at, boot, hz, kept, unheard, {})[0] == pr.UNKNOWN   # not placed, kept: never the tree's
    assert pr.place(4400, at, boot, hz, kept, {}, {4400: "boot+300"})[0] == pr.AGENT   # the same start: its own


# --- E3, E4: the line, as the engine's os file lines are, and the two rules -----------------------------------------

def test_e3_the_lines_are_os_file_lines_sound_ascii_with_the_label_and_the_path_redacted():
    reach = {"at": pr.stamp(1795000000.25), "boot": 1.0, "pid": 7, "label": "keys", "kind": "file",
             "path": "/srv/keys/sk-ant-api03-" + "a" * 90 + ".txt", "done": ["opened", "read"], "leave": True}
    pre, post = pr.line_pair("paths-4242", 3, reach, True, image="cat", depth=1)
    assert pre["source"] == "os" and pre["tool"] == "file" and pre["phase"] == "pre" and post["ok"] is True
    assert pre["ts"] == "2026-11-18T11:06:40.250Z" and pre["seq"] == post["seq"] == 3
    meta = pre["input_meta"]
    assert meta["label"] == "keys" and meta["done"] == "opened, read" and meta["placed"] is True and meta["depth"] == 1
    assert "[redacted:" in meta["path"] and "sk-ant" not in meta["path"] and meta["time_from"] == "read"
    for line in (pre, post):
        assert trace.strict_problem(line) is None and json.dumps(line).isascii()
    un = pr.line_pair("host", 9, reach, False, unplaced=pr.UNKNOWN_WORDS)[0]["input_meta"]
    assert un["placed"] is False and un["unplaced"] == pr.UNKNOWN_WORDS and "depth" not in un


def test_p43_e2_where_the_names_may_not_leave_the_line_holds_no_path_nor_anything_made_from_it():
    """ADR-0014 E-2: a reach whose place's names may not leave (its word not said: the careful default, or said
    false) is a line of its label, what was done and file or folder, and no path, no digest of it, no length, no last
    part; where they may leave, the line is as before. Both rules fire on either by the label."""
    path = "/srv/keys/2026/deploy-key-of-host.example.pem"
    base = {"at": pr.stamp(1795000000.25), "boot": 1.0, "pid": 7, "label": "keys", "kind": "file", "path": path,
            "done": ["opened", "read"]}
    rules = [r for r in engine.load_catalog(ROOT / "raqib" / "rules" / "catalog")
             if r.id in ("PROTECTED-PATH", "PROTECTED-PATH-UNPLACED")]
    made = [common.canonical_sha256({"path": path}), hashlib.sha256(path.encode()).hexdigest()]
    for reach in (base, dict(base, leave=False)):
        for placed, rid in ((True, "PROTECTED-PATH"), (False, "PROTECTED-PATH-UNPLACED")):
            pre, post = pr.line_pair("paths-4242" if placed else "host", 3, reach, placed, image="cat", depth=1,
                                     unplaced=None if placed else pr.UNKNOWN_WORDS)
            text = json.dumps([pre, post], sort_keys=True)
            for part in (path, "deploy-key", "2026/", ".pem") + tuple(made):
                assert part not in text, part
            assert len(path) not in pre["input_meta"].values()   # nor its length
            assert "path" not in pre["input_meta"] and pre["input_meta"]["names"] == pr.NAMES_KEPT
            assert (pre["input_meta"]["label"], pre["input_meta"]["done"], pre["input_meta"]["kind"]) == (
                "keys", "opened, read", "file")
            assert trace.strict_problem(pre) is None and trace.strict_problem(post) is None
            assert pre["input_sha256"] == post["input_sha256"] and len(pre["input_sha256"]) == 64
            found, _ = engine.evaluate(rules, [pre, post])
            assert [f["rule_id"] for f in found] == [rid] and "keys" in found[0]["summary"]
    other = pr.line_pair("host", 4, dict(base, done=["removed"]), False, unplaced=pr.UNKNOWN_WORDS)[0]
    assert other["input_sha256"] != pr.line_pair("host", 3, base, False, unplaced=pr.UNKNOWN_WORDS)[0]["input_sha256"]
    pre = pr.line_pair("paths-4242", 3, dict(base, leave=True), True, image="cat", depth=1)[0]
    assert pre["input_meta"]["path"] == path and "names" not in pre["input_meta"] and pre["input_sha256"] == made[0]
    assert pr.leaving([base], [{"label": "keys", "path": "/srv/keys", "names_leave": True}])[0]["leave"] is True
    assert pr.leaving([base], [{"label": "keys", "path": "/srv/keys", "names_leave": False}])[0]["leave"] is False
    assert pr.leaving([base], [{"label": "other", "path": "/srv/o", "names_leave": True}])[0]["leave"] is False


def test_e4_the_two_rules_fire_both_ways_on_their_fixtures_by_the_engines_own_runner():
    rules = {r.id: r for r in engine.load_catalog(ROOT / "raqib" / "rules" / "catalog")}
    benign = fixtures.benign_corpus(ROOT / "tests" / "fixtures" / "rules" / "benign")
    for rid, severity in (("PROTECTED-PATH", "high"), ("PROTECTED-PATH-UNPLACED", "medium")):
        rule = rules[rid]
        assert rule.kind == "signature" and rule.evasion and rule.severity == severity and rule.cls == "SCOPE"
        got = fixtures.check_rule(rule, ROOT, benign)
        assert got["verdict"] == "ok" and all(p["fired"] for p in got["positives"]), got
        assert not any(n["fired"] for n in got["negatives"]) and got["measured"] >= 2
    said = " ".join(rules["PROTECTED-PATH"].evasion)   # A-8: the evasions named, and the line of a descriptor mended
    for words in ("through a memory map", "open_by_handle_at", "a rename of a folder above a place",
                  "a descriptor passed to another process", "another view of the file system",
                  "its reads and writes after the mark are (measured"):
        assert words in said, words
    placed = fixtures.load_fixture(ROOT / "tests" / "fixtures" / "rules" / "PROTECTED-PATH" / "positive-reaches.json")
    found, _ = engine.evaluate([rules["PROTECTED-PATH"]], placed[0], {})
    assert found and all("/srv/" not in f["summary"] and ('"contracts"' in f["summary"] or '"keys"' in f["summary"])
                         for f in found)   # the sentence names the label, never the path


def test_d1_a11_the_seam_refuses_by_number_a_mark_of_a_mount_or_a_file_system_and_a_class_but_telling():
    seam = object.__new__(pr.Kernel)   # no C call is reached: the refusal comes first
    for flags in (0x10, 0x100, pr.FAN_MARK_ADD | 0x10, pr.FAN_MARK_ADD | 0x100):
        with pytest.raises(ValueError):
            seam.mark(3, flags, pr.FAN_OPEN, 4)
    for mask in (0x10000, 0x20000, 0x40000):
        with pytest.raises(ValueError):
            seam.mark(3, pr.FAN_MARK_ADD, pr.FAN_OPEN | mask, 4)
    for flags in (0x04, 0x08, 0x0C, pr.READS_INIT | 0x04):
        with pytest.raises(ValueError):
            seam.init(flags, 0)
    assert not (pr.READS_INIT | pr.NAMES_INIT) & pr.CLASS_BITS and pr.MARK_REFUSED_BITS == 0x110
    for mask in (pr.READS_FOLDER, pr.READS_FILE, pr.NAMES_FOLDER, pr.NAMES_FILE):
        assert not mask & pr.PERMISSION


# --- P4.1b: ADR-0014 Amendment A ----------------------------------------------------------------------------------

# A-1: what a module's top may read of the system's own modules - names every system Python runs on has
EVERY_SYSTEM = {("os", "O_RDONLY"), ("os", "path"), ("os", "sep"), ("os", "environ"), ("struct", "Struct"),
                ("sys", "exit"), ("sys", "path"), ("sys", "platform")}
SYSTEM_MODULES = ("os", "sys", "time", "select", "signal", "errno", "stat", "struct", "socket", "resource")


def top_reads(path):
    """(module, name) of each attribute of a system module read at a file's top - its statements, class bodies and
    the defaults of its functions, never a function's own body (read at a call)."""
    tree = ast.parse(Path(path).read_text(encoding="ascii"))
    found = set()

    def visit(node):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
            for d in list(node.args.defaults) + [x for x in node.args.kw_defaults if x is not None]:
                visit(d)
            for dec in getattr(node, "decorator_list", ()):
                visit(dec)
            return
        if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name) and node.value.id in SYSTEM_MODULES:
            found.add((node.value.id, node.attr))
        for child in ast.iter_child_nodes(node):
            visit(child)
    visit(tree)
    return found


def test_a1_nothing_at_the_top_of_the_module_or_of_its_tests_names_what_one_system_alone_has():
    for path in (ROOT / "raqib" / "protected.py", Path(__file__)):
        assert top_reads(path) <= EVERY_SYSTEM, (path.name, top_reads(path) - EVERY_SYSTEM)
    text = (ROOT / "raqib" / "protected.py").read_text(encoding="ascii")
    assert "\nimport resource" not in text and "\nimport fcntl" not in text   # Unix's modules: read at a call


UNIX_ONLY = ("O_DIRECTORY", "O_NOFOLLOW", "O_CLOEXEC", "O_NONBLOCK", "O_LARGEFILE", "O_NOATIME", "O_PATH", "makedev",
             "major", "minor", "geteuid", "getuid", "getegid", "sysconf", "fstatvfs", "statvfs", "fork")
ABSENT = """
import importlib, io, os, sys, time
for name in %r:
    if hasattr(os, name):
        delattr(os, name)
if hasattr(time, "CLOCK_BOOTTIME"):
    del time.CLOCK_BOOTTIME
sys.modules["resource"] = None   # Unix's module: an import of it fails, as on Windows
sys.path[:0] = [sys.argv[1], sys.argv[2]]
from raqib import discover, host, notify
from raqib.rules import engine
assert "raqib.protected" not in sys.modules
watch = host.HostWatch(lambda: {"candidates": []}, discover.load_catalog(discover.CATALOG),
                       engine.load_catalog(os.path.join(sys.argv[1], "raqib", "rules", "catalog")),
                       notify.Notifier(host.HOST, enabled=False, reason="test", host=True), every=10,
                       out=io.StringIO(), err=io.StringIO(), home=sys.argv[3], platform="win32",
                       sysmon=lambda: (False, "test: no Sysmon"), protected=host.PROTECTED_OFF_LINUX)
watch.finish()
assert "raqib.protected" not in sys.modules, "a watch off Linux loaded the module"
import raqib.protected as pr   # and it imports with those names absent
assert pr.DIR_FLAGS == os.O_RDONLY and pr.device(8, 1) == 2049 and pr.device(0, 52) == 52
import test_protected          # so do its tests
print("ok")
"""


def test_a1_a_watch_off_linux_starts_without_the_module_and_the_module_imports_where_unix_names_are_absent(tmp_path):
    home = tmp_path / "home"
    home.mkdir()
    done = subprocess.run([sys.executable, "-I", "-c", ABSENT % (UNIX_ONLY,), str(ROOT), str(ROOT / "tests"),
                           str(home)], capture_output=True, text=True, timeout=120)
    assert done.returncode == 0 and done.stdout.strip().endswith("ok"), done.stderr[-2000:]


def test_a1_device_numbers_without_os_makedev_are_its_own():
    cases = ((8, 1), (0, 52), (259, 3), (4095, 1048575), (4096, 256))
    if hasattr(os, "makedev"):
        assert [pr.device(a, b) for a, b in cases] == [os.makedev(a, b) for a, b in cases]
    real = getattr(os, "makedev", None)
    try:
        if real is not None:
            del os.makedev
        assert [pr.device(a, b) for a, b in cases] == [2049, 52, 66307, 4294967295, 17592187092992]   # glibc's
    finally:
        if real is not None:
            os.makedev = real


def test_a3_a_folder_made_inside_is_marked_only_where_its_parent_is_the_folder_that_told_by_identity():
    w, k = watcher()
    top = k.nodes["/srv/contracts"][2]
    # the folder above the place renamed, and another folder now standing at the place's old path
    for path in [p for p in list(k.nodes) if p.startswith("/srv/contracts")]:
        k.nodes[path.replace("/srv/contracts", "/srv/old", 1)] = k.nodes.pop(path)
    k.add("/srv/contracts", "dir")
    k.add("/srv/contracts/made", "dir")
    before = len(k.marks)
    names(w, k, event(pr.FAN_CREATE | pr.FAN_ONDIR, -1, 72, info(2, top, b"made")))
    assert not [m for m in k.marks[before:] if m[3].startswith("/srv/contracts") and not m[1] & pr.FAN_MARK_REMOVE]
    assert states(w)["contracts"] == ("not protected", pr.MOVED)   # said, never a folder outside it marked
    w.retry()   # at the next asking: its path leads to a folder again, which is marked as the place
    assert states(w)["contracts"] == ("watched", None) and w._top(w.places[0])["ino"][1] == k.nodes["/srv/contracts"][2]
    assert set(k.fds) == {10, 11}


def test_a3_each_asking_holds_a_watched_place_to_its_marked_folder_and_marks_it_again_or_says_it():
    w, k = watcher()
    old_ino = k.nodes["/srv/contracts"][2]
    w.retry()
    assert states(w)["contracts"] == ("watched", None) and w._top(w.places[0])["ino"][1] == old_ino
    for path in [p for p in list(k.nodes) if p.startswith("/srv/contracts")]:   # renamed above: nothing tells it
        k.nodes[path.replace("/srv/contracts", "/srv/old", 1)] = k.nodes.pop(path)
    w.retry()
    assert states(w)["contracts"][0] == "not protected" and states(w)["contracts"][1].startswith(pr.MOVED)
    k.add("/srv/contracts", "dir")
    w.retry()
    assert states(w)["contracts"] == ("watched", None) and w._top(w.places[0])["ino"][1] != old_ino


def test_a4_a_helper_ended_or_started_again_makes_every_place_not_protected_until_its_first_answer(tmp_path):
    ended = answer(counts={"since": "a", "lost": {"count": 0}, "ended": "the helper's thread ended (OSError: x)"})
    f, made, _ = feed_with(tmp_path, [[answer(), ended], [(None, procevents.STARTING), answer()]])
    assert f.round()["places"][0]["state"] == "watched"
    got = f.round()
    assert got["episode"].startswith("ended: ") and got["places"][0]["state"] == "not protected" and len(made) == 2
    got = f.round()   # the new helper not ready yet: nothing of the old one's states is given
    assert got["places"] == [{"label": "contracts", "state": "not protected",
                              "why": "the helper is starting: not marked yet"}]
    assert f.round()["places"][0]["state"] == "watched"


def test_a6_the_places_file_and_its_folder_are_the_watchs_users_own_and_no_other_writes_them(tmp_path):
    folder = tmp_path / "host"
    folder.mkdir(mode=0o700)
    path = folder / pr.PLACES_NAME
    path.write_text(json.dumps({"v": 1, "places": []}), encoding="utf-8")
    path.chmod(0o600)
    me = os.stat(path).st_uid
    assert pr.read_places(str(path), owner=me)[:2] == ([], None)   # an empty list: nothing to protect, no hole
    places, why, _ = pr.read_places(str(path), owner=me + 1)
    assert places is None and why == "its folder is not the watch's user's own (its owner is user %d)" % me
    path.chmod(0o620)
    places, why, _ = pr.read_places(str(path), owner=me)
    assert places is None and why == "it may be written by others than its owner (mode 0620)"
    path.chmod(0o600)
    folder.chmod(0o777)
    assert pr.read_places(str(path), owner=me)[1] == "its folder may be written by others than its owner (mode 0777)"
    folder.chmod(0o700)


def test_a6_a_file_gone_after_it_named_places_gives_their_labels_once(tmp_path):
    f, made, path = feed_with(tmp_path, [[answer()]])
    f.round()
    path.unlink()
    got = f.round()
    assert got["gone"] == ["contracts"] and got["places"] == [] and made[0].stopped
    assert f.round()["gone"] == []


def test_a5_reads_are_sized_to_the_descriptors_free_and_held_back_where_none_are():
    w, k = watcher()
    k.free = 3
    assert w._room() == 3 * pr.METADATA.size
    k.free = 0
    fd = k.event_fd("/srv/contracts/notes.txt")
    k.queue[w.reads] = [event(pr.FAN_OPEN, fd, 5)]
    w.once(0)
    assert w.public_counts()["held_back"] == 1 and k.queue[w.reads]   # left with the kernel, counted
    k.free = 10000
    w.once(0)
    assert len(w.take_all()[0]) == 1 and fd not in k.fds


def test_a5_a_header_not_believed_ends_the_reading_said_and_its_descriptors_go_with_the_helper():
    w, k = watcher()
    fd = k.event_fd("/srv/contracts/notes.txt")
    reads(w, k, event(pr.FAN_OPEN, fd, 5), struct.pack("=IBBHQii", 24, 9, 0, 24, 1, 33, 6))
    counts = w.public_counts()
    assert counts["ended"] == pr.HEADER_ENDED % "an event whose header is not of version 3 or whose length is not in" \
        " its read" and w._halted and fd not in k.fds and len(w.take_all()[0]) == 1
    w.run()   # the reading does not go on
    assert counts["unread"] == {"an event whose header is not of version 3 or whose length is not in its read": 1}


def test_a4_kinds_of_messages_past_their_bound_are_counted_in_one_count():
    w, k = watcher()
    for i in range(pr.UNREAD_MAX + 5):
        w._count_unread("kind %d" % i)
    unread = w.public_counts()["unread"]
    assert len(unread) == pr.UNREAD_MAX + 1 and unread[pr.UNREAD_OTHER] == 5


def test_a5_what_the_helper_holds_for_the_watch_is_bounded_the_rest_counted_by_label():
    k = FakeKernel(TREE)
    w = pr.Watcher(kernel=k, thread=NoThread, reaches_max=2)
    line, _, _ = pr.places_line([{"label": "contracts", "path": "/srv/contracts"}])

    class Feeding(io.StringIO):
        def __iter__(self):
            for raw in ("read 1\n", "read 2\n"):
                for i in range(2):
                    w.reaches.append({"at": "t", "boot": 1.0, "pid": i, "label": "contracts", "path": "/srv/x",
                                      "kind": "file", "done": ["read"]})
                yield raw
    out = io.StringIO()
    pr.serve(Feeding(line), out, w, bound=1)
    lines = [json.loads(x) for x in out.getvalue().splitlines()]
    assert len(lines[1]["reaches"]) == 1 and lines[1]["more"]
    assert lines[2]["counts"]["beyond"] == {"contracts": 1} and len(lines[2]["reaches"]) == 1


def test_a7_a_place_whose_walk_failed_is_tried_again_only_at_a_bounded_rate():
    w, k = watcher(places=[("keys", "/srv/keys"), ("contracts", "/srv/contracts")], folders_max=2)
    assert states(w)["contracts"] == ("not protected", pr.PAST_FOLDERS)
    walks = len(k.marks)
    w.retry()
    assert len(k.marks) == walks   # not walked again before RETRY_SECONDS
    k.mono_t += pr.RETRY_SECONDS
    w.retry()
    assert len(k.marks) > walks and states(w)["contracts"] == ("not protected", pr.PAST_FOLDERS)
    assert isinstance(w.lock, type(threading.RLock()))   # each folder put in the tables, not the whole walk held


# --- P4.3b (ADR-0014 G-1, G-3): no name from inside a place in anything the watch says ---------------------------

SECRET = "/srv/contracts/2026/offer-of-host.example"   # a name inside the place, as an error's own text holds it


class Failing(FakeKernel):
    """The file system above, every call failing with an error whose text holds a name from inside the place - as
    the system's own errors hold the path they failed on: a folder's listing, a mark, an open, the program's path,
    the limit of descriptors."""

    def names(self, fd):
        if self.fds[fd] == "/srv/contracts/2026":
            raise PermissionError(errno.EACCES, "Permission denied", SECRET)
        return FakeKernel.names(self, fd)

    def mark(self, group, flags, mask, fd, path=None):
        if self.fds[fd] == "/srv/keys":
            raise OSError(errno.ENOSPC, "No space left on device", SECRET)
        return FakeKernel.mark(self, group, flags, mask, fd, path)

    def open(self, name, flags, dir_fd=None):
        if name == "notes" and dir_fd is not None:
            raise OSError(errno.EIO, "Input/output error", SECRET)
        return FakeKernel.open(self, name, flags, dir_fd)

    def program(self, pid):
        raise FileNotFoundError(errno.ENOENT, "No such file or directory", SECRET)

    def raise_limit(self):
        raise ValueError("a limit could not be read for " + SECRET)


def test_p43b_g1_no_error_s_own_text_reaches_a_reason_a_count_or_the_helper_s_answer():
    tree = TREE + [("/srv/other", "dir"), ("/srv/other/notes", "dir"), ("/srv/tools", "dir"),
                   ("/srv/tools/notes.txt", "file")]
    k = Failing(tree)
    w = pr.Watcher(kernel=k)
    assert w.start() is None
    w.set_places([{"label": "contracts", "path": "/srv/contracts"}, {"label": "keys", "path": "/srv/keys"},
                  {"label": "other", "path": "/srv/other"}, {"label": "tools", "path": "/srv/tools"}])
    said = json.dumps([w.public_places(), w.public_counts()])
    assert SECRET not in said and "offer-of-host" not in said
    why = {p["label"]: p["why"] for p in w.public_places()}
    assert why["contracts"] == pr.UNREADABLE % "EACCES" and why["keys"] == pr.MARK_REFUSED % ("the reads' mark",
                                                                                              "ENOSPC")
    assert why["other"] == pr.UNREADABLE % "EIO"
    assert w.said == ["the limit of descriptors is left as it is (ValueError)"]
    assert why["tools"] is None and {p["label"]: p["state"] for p in w.public_places()}["tools"] == pr.WATCHED
    fd = k.event_fd("/srv/tools/notes.txt")   # P4.4b (I-10, G-2): a reach on a watched place, its program not read
    w.take(event(pr.FAN_OPEN, fd, 4300), True)
    assert [(r["label"], r["program"]) for r in w.reaches] == [("tools", pr.PROGRAM_UNKNOWN)]   # not known, said so
    assert SECRET not in json.dumps(w.reaches[0]["program"])
    out = io.StringIO()
    stdin = io.StringIO(pr.places_line([{"label": "keys", "path": "/srv/keys"}])[0] + "read 1\nstop\n")
    assert pr.serve(stdin=stdin, stdout=out, watcher=pr.Watcher(kernel=Failing(tree), thread=Stopped)) == 0
    assert SECRET not in out.getvalue() and "ENOSPC" in out.getvalue()


class Stopped:
    """A thread that is never started: the helper's reading is not needed for its answer here."""

    def __init__(self, target=None, name=None, daemon=None):
        self.target = target

    def start(self):
        pass

    def join(self, timeout=None):
        pass

    def is_alive(self):
        return False


def test_p43b_g1_the_feed_says_a_file_or_a_helper_it_could_not_have_by_the_error_s_kind(tmp_path):
    def reader(path):
        raise OSError(errno.EACCES, "Permission denied", SECRET)

    def make(line):
        raise OSError(errno.EIO, "Input/output error", SECRET)
    path = tmp_path / pr.PLACES_NAME
    f = pr.Feed(str(path), make, reader=reader)
    got = f.round()
    assert got["file"] == "it cannot be read (PermissionError: EACCES)" and SECRET not in json.dumps(got)
    f2 = pr.Feed(str(path), make)
    path.write_text(json.dumps({"v": 1, "places": [{"label": "contracts", "path": "/srv/contracts"}]}),
                    encoding="utf-8")
    got = f2.round()
    assert SECRET not in json.dumps(got) and "OSError: EIO" in got["episode"]
    assert SECRET not in json.dumps(f2.close())


def test_p43b_g3_the_helper_reads_where_the_program_that_reached_lies():
    w, k = watcher()
    k.program = lambda pid: {4300: "/srv/contracts/tools/cat", 4301: "/usr/bin/cat",
                             4302: "/srv/contracts/x (deleted)"}[pid]
    for pid in (4300, 4301, 4302):
        w.take(event(pr.FAN_OPEN, k.event_fd("/srv/contracts/notes.txt"), pid), True)
    assert [(r["pid"], r["program"]) for r in w.reaches] == [(4300, pr.PROGRAM_INSIDE), (4301, pr.PROGRAM_OUTSIDE),
                                                            (4302, pr.PROGRAM_INSIDE)]
    assert all(pr.reach_ok(r) for r in w.reaches) and not pr.reach_ok(dict(w.reaches[0], program="somewhere"))
    for r, image in zip(w.reaches, ("(its program's name kept on the machine: it lies inside the place)", "cat",
                                    "(its program's name kept on the machine: it lies inside the place)")):
        assert pr.line_pair("paths-1", 1, r, True, image="cat", depth=1)[0]["input_meta"]["image"] == image
        assert pr.line_pair("paths-1", 1, dict(r, leave=True), True, image="cat", depth=1)[0]["input_meta"][
            "image"] == "cat"   # names may leave: the line as before
    unknown = dict(w.reaches[1], program=pr.PROGRAM_UNKNOWN)
    assert pr.line_pair("host", 2, unknown, False, unplaced="x")[0]["input_meta"]["image"] is None   # none to hold
    assert pr.line_pair("paths-1", 2, unknown, True, image="cat", depth=1)[0]["input_meta"]["image"] == (
        "(its program's name kept on the machine: whether it lies inside the place is not known)")


def test_p43b_g2_two_reaches_of_one_read_are_two_acts_by_their_place_in_the_tree_s_record():
    at = pr.stamp(1795000000.25)
    one = {"at": at, "boot": 1.0, "pid": 7, "label": "keys", "kind": "file", "path": "/srv/keys/a", "done": ["read"]}
    two = dict(one, path="/srv/keys/b")
    first, second = (pr.line_pair("paths-4242", n, r, True, image="cat", depth=1)[0] for n, r in ((1, one), (2, two)))
    assert first["input_sha256"] != second["input_sha256"] and first["ts"] == second["ts"]
    assert pr.line_pair("paths-4242", 1, two, True, image="cat", depth=1)[0]["input_sha256"] == first["input_sha256"]
    from raqib import host
    assert host.act_key(first) != host.act_key(second)


def test_p43b_g1_an_error_is_said_by_its_kind_on_every_system():
    class WinError(OSError):
        winerror = 3
    assert pr._flat(WinError(2, "The system cannot find the path specified", SECRET)) == "WinError: error 3"
    assert pr._flat(OSError(errno.EACCES, "Permission denied", SECRET)) == "PermissionError: EACCES"
    assert pr._flat(ValueError(SECRET)) == "ValueError" and pr._flat(OSError(SECRET)) == "OSError"


def test_p43b_g7_a_place_that_holds_the_watch_s_home_or_lies_in_it_is_not_protected_said(tmp_path):
    home = tmp_path / "engine-home"
    path = home / ".raqib" / "host" / pr.PLACES_NAME
    path.parent.mkdir(parents=True)
    made = []

    def make(line):
        made.append(line)
        raise AssertionError("no helper for the watch's own home")
    path.write_text(json.dumps({"v": 1, "places": [{"label": "home", "path": str(tmp_path)},
                                                   {"label": "inside", "path": str(home / ".raqib")}]}),
                    encoding="utf-8")
    f = pr.Feed(str(path), make)
    assert f.home is None   # set by its watch (raqib/host.py: the home its host_dir is of)
    f.home = str(home)
    assert pr.at_home(str(tmp_path), f.home) and pr.at_home(str(home / "x"), f.home)
    assert not pr.at_home(str(tmp_path / "engine-home-2"), f.home) and not pr.at_home("/srv", f.home)
    got = f.round()
    assert got["left"] == [("home", pr.WATCH_HOME), ("inside", pr.WATCH_HOME)] and made == [] and not got["episode"]
    assert pr.at_home("C:\\Data\\Home\\x", "c:/data/home", windows=True)
    assert not pr.at_home("C:\\Data\\Homes", "C:\\Data\\Home", windows=True)


def test_p43b_g6_the_rule_of_a_startup_folder_passes_over_a_line_whose_names_are_kept_and_says_nothing():
    rules = engine.load_catalog(ROOT / "raqib" / "rules" / "catalog")
    startup = "C:\\Users\\user\\AppData\\Roaming\\Microsoft\\Windows\\Start Menu\\Programs\\Startup\\run.cmd"
    reach = {"at": pr.stamp(1795000000.25), "boot": 1.0, "pid": 7, "label": "startup", "kind": "file",
             "path": startup, "done": ["made"], "program": pr.PROGRAM_OUTSIDE}
    kept = pr.line_pair("paths-4242", 1, reach, True, image="cmd", depth=1)
    found, notes = engine.evaluate(rules, kept)
    assert [f["rule_id"] for f in found] == ["PROTECTED-PATH"]
    assert not [n for n in notes if n["rule_id"] == "PERSIST-AUTOSTART"]   # not judged, and nothing said of it
    found, notes = engine.evaluate(rules, pr.line_pair("paths-4242", 1, dict(reach, leave=True), True, image="cmd",
                                                       depth=1))
    assert sorted(f["rule_id"] for f in found) == ["PERSIST-AUTOSTART", "PROTECTED-PATH"]   # names leave: judged
    (rule,) = [r for r in rules if r.id == "PERSIST-AUTOSTART"]
    assert any("input_meta.names" in e and "a Startup folder inside such a place is not judged" in e
               for e in rule.evasion)


def test_p45b_a_label_refuses_every_character_that_shows_nothing_by_itself():
    """P4.5b (ADR-0015 A-9, G-3): Unicode's Default_Ignorable_Code_Point, as the engine holds it - the list itself, and
    each of its characters refused in a label after a letter, whatever its category (Mn, Lo, Cf)."""
    assert pr.DEFAULT_IGNORABLE == (
        (0x00AD, 0x00AD), (0x034F, 0x034F), (0x061C, 0x061C), (0x115F, 0x1160), (0x17B4, 0x17B5), (0x180B, 0x180F),
        (0x200B, 0x200F), (0x202A, 0x202E), (0x2060, 0x206F), (0x3164, 0x3164), (0xFE00, 0xFE0F), (0xFEFF, 0xFEFF),
        (0xFFA0, 0xFFA0), (0xFFF0, 0xFFF8), (0x1BCA0, 0x1BCA3), (0x1D173, 0x1D17A), (0xE0000, 0xE0FFF))
    assert len(pr.SHOWS_NOTHING) == sum(b - a + 1 for a, b in pr.DEFAULT_IGNORABLE)
    for code in (0x180B, 0x180F, 0x17B4, 0x17B5, 0x115F, 0x1160, 0x3164, 0xFFA0, 0x034F, 0xFE0F, 0xE0100, 0x200B,
                 0x00AD, 0x2064):
        assert pr.label_problem("keys" + chr(code)) is not None, hex(code)
        assert pr.label_problem("ke" + chr(code) + "ys") is not None, hex(code)
    assert pr.label_problem("keys") is None and pr.label_problem("\u0639\u064e\u0642\u062f") is None


# --- P13.4 (ADR-0027 decisions 1, 2, 3, 5, 7 and the lines of 6): refusing an agent's opening, by stand-ins ---------
# No permission event of the kernel is asked here (tests/test_protected_helper.py asks them, as root, under its rails).

class Asked(FakeKernel):
    """The system as the asking listener meets it: its answers, the processes it may hold, its timer and its lines."""

    def __init__(self, tree=(), **kw):
        super().__init__(tree, **kw)
        self.answers, self.timers, self.wrote, self.event_flags = [], [], b"", None
        self.procs = {}          # pid -> [its start in ticks, whether it ended]
        self.refuse_answer = self.full = None
        self.each = 0.0          # seconds each look at the monotonic clock takes
        self.limit = (8, 4096)
        self.programs = {}
        self.parents = {}        # P13.5 (A-6): pid -> its parent's number, where the system gives it
        self.looked_at = []

    def init(self, flags, event_flags):
        self.event_flags = event_flags
        return super().init(flags, event_flags)

    def mark(self, group, flags, mask, fd, path=None):
        where = self.fds[fd] if path is None else self.fds[fd].rstrip("/") + "/" + os.fsdecode(path)
        if (where, flags & pr.FAN_MARK_REMOVE) in self.refuse:
            raise OSError(self.refuse[(where, flags & pr.FAN_MARK_REMOVE)], "refused")
        self.marks.append((group, flags, mask, where))

    def answer(self, group, fd, word):
        assert self.fds[group] == "<group 1>" and fd in self.fds, "an answer is given before its handle is closed"
        if self.refuse_answer:
            raise OSError(self.refuse_answer, "not taken")
        self.answers.append((self.fds[fd], word))

    def lstat_at(self, name, dir_fd):
        path = self.fds[dir_fd].rstrip("/") + "/" + name
        if path not in self.nodes:
            raise OSError(errno.ENOENT, "no such")
        return self.lstat(path)

    def process(self, pid):
        if pid not in self.procs:
            raise OSError(errno.ESRCH, "no such process")
        return self._fd("<process %d>" % pid)

    def ended(self, handle):
        return self.procs[int(self.fds[handle][9:-1])][1]

    def start(self, pid):
        return self.procs[pid][0]

    def stands(self, pid):
        self.looked_at.append(pid)
        if pid not in self.parents:
            raise OSError(errno.ENOENT, "no such process")
        return self.parents[pid], self.procs[pid][0]

    def program(self, pid):
        return self.programs.get(pid, "/usr/bin/python3")

    def timer(self, seconds):
        self.timers.append(seconds)

    def write(self, fd, data):
        if self.full:
            raise BlockingIOError()
        self.wrote += data
        return len(data)

    def mono(self):
        self.mono_t += self.each
        return self.mono_t

    def descriptors(self):
        return self.limit


BY = {"tree": [87, "agent", "boot+100"], "image": "cat", "depth": 2}


def answerer(held=((4300, 700),), places=("/srv/contracts", "/srv/contracts/2026"), tree=TREE):
    k = Asked(tree)
    k.procs = {4300: [700, False], 999: [1, False]}
    a = pr.Answerer(kernel=k)
    assert a.start() is None
    for n, path in enumerate(places):
        a.command(["mark", n, path] + list(k.nodes[path][1:]) + [k.nodes[path][0] == "file"])
    a.command(["hold", [[pid, ticks, BY] for pid, ticks in held]])
    a._flush()
    return a, k


def asks(a, k, *events):
    k.queue.setdefault(a.group, []).append(b"".join(events))
    a.once(0)


def said(k, word):
    return [x[word] for x in map(json.loads, k.wrote.decode("ascii").splitlines()) if word in x]


def words_given(k):
    return [word for _, word in k.answers]


def test_p134_the_seam_that_asks_takes_the_openings_events_alone_by_folder_or_file_and_the_other_seam_still_none():
    seam = object.__new__(pr.AskingKernel)   # no C call is reached: each refusal comes first
    good = pr.FAN_MARK_ADD | pr.FAN_MARK_ONLYDIR
    for flags in (0x10, 0x100, good | 0x10, good | 0x100, good | 0x80):   # a mount, a file system, all marks at once
        with pytest.raises(ValueError):
            seam.mark(3, flags, pr.ASK_FOLDER, 4)
    for mask in (0x20000, 0x40000, pr.ASK_FOLDER | 0x20000, pr.ASK_FOLDER | 0x40000, pr.FAN_OPEN, pr.READS_FOLDER,
                 pr.ASK_FOLDER | pr.FAN_ONDIR):   # reading is never asked, nor a program's running, nor a listing
        with pytest.raises(ValueError):
            seam.mark(3, good, mask, 4)
    for flags in (0x08, 0x0C, pr.READS_INIT, pr.NAMES_INIT, pr.ASK_INIT | 0x10, pr.ASK_INIT | 0x20):   # no bound lifted
        with pytest.raises(ValueError):
            seam.init(flags, 0)
    assert pr.ASK_FOLDER == 0x10000 | pr.FAN_EVENT_ON_CHILD and pr.ASK_FILE == 0x10000   # opening alone (decision 5)
    with pytest.raises(ValueError):   # the listener that watches asks none, as before
        pr.Kernel.mark(object.__new__(pr.Kernel), 3, good, pr.ASK_FOLDER, 4)


def test_p134_an_opening_by_a_process_held_as_an_agent_s_is_refused_and_every_other_is_let_go_at_once():
    a, k = answerer()
    assert k.inits == [pr.ASK_INIT] and k.event_flags & getattr(os, "O_NONBLOCK", 0) == getattr(os, "O_NONBLOCK", 0)
    assert {(m[1], m[2], m[3]) for m in k.marks} == {
        (pr.FAN_MARK_ADD | pr.FAN_MARK_ONLYDIR, pr.ASK_FOLDER, p) for p in ("/srv/contracts", "/srv/contracts/2026")}
    k.programs[4300] = "/srv/contracts/tool"
    path = "/srv/contracts/2026/offer.pdf"
    fds = [k.event_fd(path) for _ in range(4)]
    asks(a, k, *[event(pr.FAN_OPEN_PERM, fd, pid) for fd, pid in zip(fds, (4300, 4301, 0, 999))])
    assert words_given(k) == [pr.FAN_DENY, pr.FAN_ALLOW, pr.FAN_ALLOW, pr.FAN_ALLOW]   # not placed, not seen, its own
    assert not set(fds) & set(k.fds)   # every handle an event brought is closed
    (told,) = said(k, "refused")
    assert told["pid"] == 4300 and told["path"] == path and told["by"] == BY
    assert told["program"] == "/srv/contracts/tool" and told["at"] == pr.stamp(k.wall_t) and told["boot"] == k.boot_t
    assert told["ino"] == list(k.nodes[path][1:]) and told["parent"] == list(k.nodes["/srv/contracts/2026"][1:])
    assert (a.counts["asked"], a.counts["refused"]) == (4, 1)


def test_p134_the_product_s_own_processes_are_let_go_though_the_record_should_name_them():
    a, k = answerer(held=((4300, 700), (999, 1)))
    a.own_pids = {999, 4300}
    fds = [k.event_fd("/srv/contracts/notes.txt") for _ in range(2)]
    asks(a, k, event(pr.FAN_OPEN_PERM, fds[0], 999), event(pr.FAN_OPEN_PERM, fds[1], 4300))
    assert words_given(k) == [pr.FAN_ALLOW, pr.FAN_ALLOW] and a.counts["refused"] == 0


def test_p134_a_number_is_held_only_with_its_start_and_is_let_go_once_its_process_ended():
    a, k = answerer(held=((4300, 701), (5000, 1)))   # another start than the record's; a number of no process
    assert a.held == {} and not [p for p in k.fds.values() if p.startswith("<process")]
    a.command(["hold", [[4300, 700, BY]]])
    assert set(a.held) == {4300}
    k.procs[4300][1] = True   # ended: the number may be a stranger's from now on
    fd = k.event_fd("/srv/contracts/notes.txt")
    asks(a, k, event(pr.FAN_OPEN_PERM, fd, 4300))
    assert words_given(k) == [pr.FAN_ALLOW] and a.held == {}
    k.procs[4300][1] = False
    a.command(["hold", [[4300, 700, BY]]])
    a.command(["let", [4300, 7777]])   # the watch holds it no more
    assert a.held == {} and not [p for p in k.fds.values() if p.startswith("<process")]


def test_p134_what_is_not_answered_within_the_bound_is_let_go_and_counted():
    a, k = answerer()
    fds = [k.event_fd("/srv/contracts/notes.txt") for _ in range(3)]
    k.each = pr.ANSWER_SECONDS / 4   # the second and the third wait for those before them, past the bound
    asks(a, k, *[event(pr.FAN_OPEN_PERM, fd, pid) for fd, pid in zip(fds, (4300, 4301, 4300))])
    assert words_given(k)[1:] == [pr.FAN_ALLOW, pr.FAN_ALLOW]
    assert a.counts["late"] >= 1 and a.counts["late_held"] >= 1 and not set(fds) & set(k.fds)

    a, k = answerer()
    slow = a._whose

    def placing(pid, fd):   # the answer found, and not in time: let go, though it would refuse
        k.mono_t += pr.ANSWER_SECONDS * 2
        return slow(pid, fd)
    a._whose = placing
    asks(a, k, event(pr.FAN_OPEN_PERM, k.event_fd("/srv/contracts/notes.txt"), 4300))
    assert words_given(k) == [pr.FAN_ALLOW] and (a.counts["late"], a.counts["late_held"]) == (1, 1)
    assert not said(k, "refused")


def test_p134_the_time_an_opening_waited_while_the_listener_was_at_other_work_counts():
    a, k = answerer()
    a.once(0)   # the queue known empty now
    slow = a.command

    def marking(word):
        k.mono_t += pr.ANSWER_SECONDS * 3   # a folder slow to open: who opens meanwhile waits
        return slow(word)
    a.command = marking
    k.queue[0] = [b'["let", []]\n']
    a.once(0)
    asks(a, k, event(pr.FAN_OPEN_PERM, k.event_fd("/srv/contracts/notes.txt"), 4300))
    assert words_given(k) == [pr.FAN_ALLOW] and a.counts["late"] == 1


def test_p134_the_time_the_listener_stood_idle_is_nobody_s_waiting():
    """An opening that comes right after an idle wait ended - by the helper's line, or by its own bound - did not wait
    for as long as the listener stood idle: it is judged, not let go for want of time."""
    a, k = answerer()
    real = k.ready

    def idle(fds, timeout):
        if timeout:
            k.mono_t += pr.ANSWER_SECONDS * 2
        return real(fds, timeout)
    k.ready = idle
    a.once(pr.BEAT_SECONDS)
    asks(a, k, event(pr.FAN_OPEN_PERM, k.event_fd("/srv/contracts/notes.txt"), 4300))
    assert words_given(k) == [pr.FAN_DENY] and a.counts["late"] == 0


def test_p134_an_opening_the_kernel_makes_no_handle_for_is_counted_and_does_not_end_the_listener():
    """The kernel refuses such an opening itself and gives the listener the fault of its handle in place of an event."""
    a, k = answerer()
    fd = k.event_fd("/srv/contracts/notes.txt")
    k.queue[a.group] = [b"", event(pr.FAN_OPEN_PERM, fd, 4300)]
    real, faults = k.read, [errno.ENXIO]

    def read(group, n):
        if group == a.group and faults:
            k.queue[group].pop(0)
            raise OSError(faults.pop(), "no such device")
        return real(group, n)
    k.read = read
    a.once(0)
    a.once(0)
    assert a.unread == {pr.NO_HANDLE % "ENXIO": 1} and words_given(k) == [pr.FAN_DENY]
    faults.append(errno.EBADF)   # its group is gone: that is no event's fault
    k.queue[a.group] = [b""]
    assert a.run() == "a fault of its own (OSError: EBADF)" and a.group is None


def test_p134_a_fault_of_the_judging_lets_the_opening_go_and_an_answer_not_taken_is_no_refusal():
    a, k = answerer()
    a._whose = lambda pid, fd: 1 / 0
    asks(a, k, event(pr.FAN_OPEN_PERM, k.event_fd("/srv/contracts/notes.txt"), 4300))
    assert words_given(k) == [pr.FAN_ALLOW] and a.unread == {"not judged: ZeroDivisionError": 1}
    a, k = answerer()
    k.refuse_answer = errno.ENOENT
    fd = k.event_fd("/srv/contracts/notes.txt")
    asks(a, k, event(pr.FAN_OPEN_PERM, fd, 4300))
    assert not said(k, "refused") and a.counts["refused"] == 0 and fd not in k.fds
    assert a.unread == {"an answer the kernel did not take (ENOENT)": 1}


def test_p134_an_event_that_waits_and_cannot_be_read_is_let_go_and_one_with_no_handle_is_said():
    a, k = answerer()
    fd = k.event_fd("/srv/contracts/notes.txt")
    bad = struct.pack("=BBH", 2, 0, 40)
    asks(a, k, event(pr.FAN_OPEN_PERM, fd, 4300, bad), event(pr.FAN_OPEN_PERM, -1, 4300))
    assert words_given(k) == [pr.FAN_ALLOW] and fd not in k.fds and sum(a.unread.values()) == 2


def test_p134_a_header_not_believed_ends_the_listener_so_that_the_kernel_lets_every_waiting_opening_go():
    a, k = answerer()
    fd = k.event_fd("/srv/contracts/notes.txt")
    group = a.group
    k.queue[group] = [event(pr.FAN_OPEN_PERM, fd, 4301) + struct.pack("=IBBHQii", 24, 9, 0, 24, 1, 33, 6)]
    assert a.run() == pr.ANSWER_HEADER % "an event whose header is not of version 3 or whose length is not in its read"
    assert words_given(k) == [pr.FAN_ALLOW] and a.group is None and group not in k.fds   # closed


def test_p134_an_overflow_is_counted_and_told_with_the_next_beat():
    a, k = answerer()
    asks(a, k, event(pr.FAN_Q_OVERFLOW, -1, 0))
    k.mono_t += pr.BEAT_SECONDS
    a.once(0)
    assert said(k, "beat")[-1]["overflow"] == 1 and k.answers == []


def test_p134_the_listener_beats_at_each_turn_of_its_answering_and_arms_the_kernel_s_timer_with_it():
    a, k = answerer()
    for _ in range(5):
        a.once(0)
        k.mono_t += pr.BEAT_SECONDS
    assert len(said(k, "beat")) == 5 and k.timers == [pr.TIMER_SECONDS] * 5
    assert pr.ANSWER_SECONDS < pr.BEAT_SECONDS < pr.GUARD_LOOKS * pr.LOOK_SECONDS < pr.TIMER_SECONDS < 1.0
    a.once(0)
    a.once(0)
    assert len(said(k, "beat")) == 6   # by time, not by turn


def test_p134_the_listener_never_waits_on_a_helper_that_does_not_read_it_and_counts_what_it_could_not_tell():
    a, k = answerer()
    a.outbox_most = 600
    k.full = True
    for _ in range(4):
        asks(a, k, event(pr.FAN_OPEN_PERM, k.event_fd("/srv/contracts/notes.txt"), 4300))
    assert words_given(k) == [pr.FAN_DENY] * 4 and 1 <= a.counts["untold"] < 4   # refused all the same, counted
    k.full = False
    k.mono_t += 1.0
    a.once(0)
    a.once(0)
    assert len(said(k, "refused")) == 4 - a.counts["untold"]


def test_p134_the_listener_ends_with_the_helper_s_line_and_closes_all_it_holds():
    a, k = answerer()
    k.queue[0] = [b""]   # its input's end: the helper is gone
    assert a.run() is None
    assert k.fds == {} and k.marks


def test_p134_a_folder_is_marked_only_where_it_is_the_one_told_by_its_identity_and_opened_as_a_folder():
    a, k = answerer(places=())
    dev, ino = k.nodes["/srv/contracts"][1:]
    a.command(["mark", 1, "/srv/contracts", dev, ino + 1, False])   # another folder stands at the path
    a.command(["mark", 2, "/srv/none", dev, 5, False])
    a.command(["mark", 3, "/srv/link", dev, 5, False])
    assert k.marks == [] and [m["why"] for m in said_now(a, k, "marked")] == [pr.GONE] * 3
    k.refuse[("/srv/contracts", 0)] = errno.ENOSPC
    a.command(["mark", 4, "/srv/contracts", dev, ino, False])
    assert said_now(a, k, "marked")[-1] == {"n": 4, "why": pr.MARK_REFUSED % ("the asking mark", "ENOSPC")}
    del k.refuse[("/srv/contracts", 0)]
    a.command(["mark", 5, "/srv/contracts", dev, ino, False])
    assert said_now(a, k, "marked")[-1] == {"n": 5, "why": None} and len(k.marks) == 1


def said_now(a, k, word):
    a._flush()
    return said(k, word)


def test_p134_d7_no_file_is_opened_by_its_name_a_place_that_is_a_file_is_marked_through_its_folder():
    a, k = answerer(places=())
    opened, real = [], k.open

    def opening(name, flags, dir_fd=None):
        opened.append((name, flags))
        return real(name, flags, dir_fd=dir_fd)
    k.open = opening
    path = "/srv/keys/deploy.key"
    a.command(["mark", 1, path] + list(k.nodes[path][1:]) + [True])
    assert [m[1:] for m in k.marks] == [(pr.FAN_MARK_ADD | pr.FAN_MARK_DONT_FOLLOW, pr.ASK_FILE, path)]
    a.command(["unmark", path] + list(k.nodes[path][1:]) + [True])
    assert [m[1:] for m in k.marks][1:] == [(pr.FAN_MARK_REMOVE | pr.FAN_MARK_DONT_FOLLOW, pr.ASK_FILE, path)]
    assert [name for name, _ in opened] == ["/", "srv", "keys"] * 2   # never "deploy.key"
    assert all(flags & getattr(os, "O_DIRECTORY", 0) == getattr(os, "O_DIRECTORY", 0) for _, flags in opened)


def test_p134_what_was_moved_out_of_the_place_is_not_refused_though_its_mark_stays_with_the_kernel():
    a, k = answerer()
    dev, ino = k.nodes["/srv/contracts/2026"][1:]
    a.command(["out", dev, ino])   # renamed out: its mark cannot be reached by a path any more
    for path in ("/srv/contracts/2026", "/srv/contracts/2026/offer.pdf"):
        k.nodes[path.replace("/srv/contracts/2026", "/srv/away")] = k.nodes.pop(path)
    fds = [k.event_fd("/srv/away/offer.pdf"), k.event_fd("/srv/contracts/notes.txt")]
    asks(a, k, *[event(pr.FAN_OPEN_PERM, fd, 4300) for fd in fds])
    assert words_given(k) == [pr.FAN_ALLOW, pr.FAN_DENY]
    k.nodes["/srv/contracts/2026"] = k.nodes.pop("/srv/away")   # renamed in again: marked again, refused again
    a.command(["mark", 9, "/srv/contracts/2026", dev, ino, False])
    assert a.out == set()
    a.command(["unmark", "/srv/none", dev, 77, False])   # a mark that cannot be taken off by its path
    assert a.out == {(dev, 77)}


def test_p134_the_listener_holds_no_more_processes_than_its_descriptors_leave_and_reads_no_more_than_it_can_hold():
    """The kernel refuses an opening - anybody's - whose event the listener has no descriptor left for: the listener
    keeps what one read may bring free, whatever it holds."""
    k = Asked(TREE)
    k.limit = (8, 8 + pr.RESERVE + pr.READ_EVENTS + 2)
    k.procs = {pid: [1, False] for pid in (1, 2, 3, 4, 5, 999)}
    a = pr.Answerer(kernel=k)
    assert a.start() is None and a.held_most == 2
    a.command(["hold", [[pid, 1, BY] for pid in range(1, 6)]])
    assert len(a.held) == 2 and a.counts["past"] == 3
    asked = []
    real = k.read
    k.read = lambda fd, n: (asked.append(n), real(fd, n))[1]
    asks(a, k, event(pr.FAN_OPEN_PERM, k.event_fd("/srv/contracts/notes.txt"), 1))
    assert asked == [pr.READ_EVENTS * pr.METADATA.size]


def test_p134_a_kernel_that_refuses_the_events_or_a_process_s_handle_is_said_and_nothing_is_left_open():
    for errno_, words in ((errno.EPERM, "(EPERM)"), (errno.EINVAL, "(EINVAL)")):
        k = Asked(TREE)
        k.procs = {999: [1, False]}
        k.refuse_init = errno_
        why = pr.Answerer(kernel=k).start()
        assert why == pr.NOT_ASKED % ("fanotify_init was refused %s" % words) and not k.fds
    k = Asked(TREE)   # no process of its own number: the system gives no handle of a process
    why = pr.Answerer(kernel=k).start()
    assert "no handle of a process" in why and not k.fds


# --- the helper's side: its hand on the listener, and the guard ---

class Lines:
    """The listener's process as a stand-in: what the helper wrote to it, whether it was ended."""
    pid = 4400

    def __init__(self):
        self.stdin, self.stdout, self.killed, self.code = self, io.BytesIO(), 0, None
        self.data, self.closed = b"", False

    def write(self, data):
        self.data += data
        return len(data)

    def flush(self):
        pass

    def close(self):
        self.closed = True

    def kill(self):
        self.killed += 1
        self.code = -9 if self.code is None else self.code

    terminate = kill

    def wait(self, timeout=None):
        return self.code

    def poll(self):
        return self.code


def refuser(**kw):
    proc = Lines()
    clock = [0.0]
    r = pr.Refuser(popen=lambda argv, **k: proc, argv=["x"], thread=NoThread, clock=lambda: clock[0], **kw)
    r.begin()
    return r, proc, clock


def heard(r, *values):
    """What the listener's output says, taken by the guard's look, one line a look."""
    for value in values:
        r._lines.put((json.dumps(dict(value, v=1)) + "\n").encode("ascii"))
        r.look(0)


ENTRY = {"path": "/srv/contracts", "ino": (DEV, 101), "folder": True}


def test_p134_the_guard_ends_a_listener_that_stopped_answering_and_what_it_refused_falls_back_said():
    r, proc, _ = refuser()
    heard(r, {"ready": None}, {"beat": {"asked": 1}})
    r.mark("contracts", ENTRY)
    r.look(0)
    assert json.loads(proc.data.splitlines()[-1]) == ["mark", 1, "/srv/contracts", DEV, 101, False]
    assert r.state("contracts") == pr.NOT_YET
    heard(r, {"marked": {"n": 1, "why": None}})
    assert r.state("contracts") is True
    for _ in range(pr.GUARD_LOOKS - 2):   # looks with nothing heard since the last (heard's own put none)
        r.look(0)
    heard(r, {"beat": {"asked": 2}})   # heard again in time: it goes on
    for _ in range(pr.GUARD_LOOKS - 1):
        r.look(0)
    assert r.fell is None and not proc.killed and r.state("contracts") is True
    r.look(0)
    assert proc.killed == 1 and r.fell == pr.STOPPED_ANSWERING and r.state("contracts") == pr.STOPPED_ANSWERING
    r.mark("contracts", ENTRY)   # nothing more is asked of it, and it is not started again
    r.guard()
    assert proc.killed == 1 and r.public()["ended"] == pr.STOPPED_ANSWERING


def test_p134_a_listener_that_ends_by_itself_never_begins_or_is_refused_by_the_kernel_is_said():
    r, proc, _ = refuser()
    heard(r, {"ready": None})
    proc.code = -9
    r._lines.put(None)
    r.look(0)
    assert r.fell == pr.GUARD_ENDED % "signal 9"   # P13.5 (A-3): what the helper started is the guard
    r, proc, _ = refuser()
    heard(r, {"ready": pr.NOT_ASKED % "EPERM"})
    assert r.fell == pr.NOT_ASKED % "EPERM" and proc.killed
    r, proc, clock = refuser()
    r.look(0)
    assert r.fell is None and r.state("contracts") == pr.NOT_YET
    clock[0] = pr.BEGIN_SECONDS + 1
    r.look(0)
    assert r.fell == pr.NOT_BEGUN and proc.killed
    r = pr.Refuser(popen=lambda argv, **k: 1 / 0, argv=["x"], thread=NoThread)
    r.begin()
    assert r.fell.startswith("its listener could not be started") and "ZeroDivisionError" in r.fell
    assert r.stop() == []


def test_p134_nothing_is_asked_of_the_listener_before_it_is_ready_and_a_mark_refused_leaves_the_place_watched():
    r, proc, _ = refuser()
    r.mark("contracts", ENTRY)
    r.mark("contracts", dict(ENTRY, path="/srv/contracts/2026", ino=(DEV, 102)))
    r.mark("a key", {"path": "/srv/keys/deploy.key", "ino": (DEV, 103), "folder": False})
    r.look(0)
    assert proc.data == b""
    heard(r, {"ready": None}, {"marked": {"n": 1, "why": None}}, {"marked": {"n": 2, "why": "a mark was refused (x)"}},
          {"marked": {"n": 3, "why": None}})
    assert [json.loads(x)[0] for x in proc.data.splitlines()][:3] == ["mark"] * 3
    assert r.state("contracts") == "a mark was refused (x)" and r.state("a key") is True
    r.look(0)
    taken_off = [json.loads(x) for x in proc.data.splitlines()][3:]
    assert ["unmark", "/srv/contracts", DEV, 101, False] in taken_off   # a place is refused whole, or watched alone
    r.mark("a key", {"path": "/srv/keys/deploy.key", "ino": (DEV, 103), "folder": False})
    heard(r, {"marked": {"n": 4, "why": pr.GONE}})   # gone before its mark: nothing of the place is there
    assert r.state("a key") is True


def test_p134_the_record_is_handed_in_small_lines_and_only_what_changed():
    r, proc, _ = refuser()
    heard(r, {"ready": None})
    held = {pid: (pid * 10, BY) for pid in range(1, 40)}
    r.hand(held)
    r.look(0)
    lines = [json.loads(x) for x in proc.data.splitlines()]
    assert [x[0] for x in lines] == ["hold"] * 3 and max(len(x[1]) for x in lines) == pr.HOLD_AT_ONCE
    assert sorted(e[0] for x in lines for e in x[1]) == list(range(1, 40)) and lines[0][1][0] == [1, 10, BY]
    proc.data = b""
    r.hand({pid: (81, BY) if pid == 8 else v for pid, v in held.items() if pid != 7})
    r.look(0)
    assert [json.loads(x) for x in proc.data.splitlines()] == [["let", [7]], ["hold", [[8, 81, BY]]]]


def test_p134_what_the_listener_says_that_is_not_its_line_is_counted_and_never_believed():
    r, proc, _ = refuser()
    heard(r, {"ready": None}, {"refused": {"pid": "x"}}, {"else": 1}, {"beat": []}, {"marked": {"n": 99, "why": None}})
    r._lines.put(b"not json\n")
    r.look(0)
    assert r.fell is None and r.take() == [] and r.public()["unread"] == 4


# --- the watcher with a listener beside it ---

class Beside:
    """The helper's hand on the listener, as the watcher uses it."""

    def __init__(self):
        self.did, self.told, self.states, self.handed, self.began, self.stopped = [], [], {}, None, 0, 0
        self.fell = None

    def begin(self):
        self.began += 1

    def mark(self, label, entry):
        self.did.append(("mark", label, entry["path"]))

    def unmark(self, label, entry, by_path):
        self.did.append(("unmark" if by_path else "out", label, entry["path"]))

    def removed(self, label, entry):
        self.did.append(("removed", label, entry["path"]))

    def let_go(self, ino):
        self.did.append(("let go", ino))

    def forget(self, label):
        self.did.append(("forget", label))

    def state(self, label):
        return self.states.get(label, True)

    def retry(self, label, now):
        return False

    def hand(self, held):
        self.handed = held

    def take(self):
        told, self.told = self.told, []
        return told

    def public(self):
        return {"asked": 0, "ended": self.fell}

    def stop(self):
        self.stopped += 1
        return []


def refusing_watcher(refused=("contracts",), places=(("contracts", "/srv/contracts"), ("keys", "/srv/keys"))):
    k = FakeKernel(TREE)
    b = Beside()
    w = pr.Watcher(kernel=k, thread=NoThread, refuser=b)
    assert w.start() is None
    w.set_places([dict({"label": label, "path": path}, **({"refused": True} if label in refused else {}))
                  for label, path in places])
    return w, k, b


def test_p134_the_folders_of_a_place_set_to_refused_alone_are_given_to_the_listener_as_they_are_marked():
    w, k, b = refusing_watcher()
    assert [d for d in b.did if d[0] == "mark"] == [("mark", "contracts", "/srv/contracts"),
                                                    ("mark", "contracts", "/srv/contracts/2026")]
    assert k.inits == [pr.READS_INIT, pr.NAMES_INIT] and not any(m[2] & pr.PERMISSION for m in k.marks)   # apart
    k.add("/srv/contracts/new", "dir")
    top = k.nodes["/srv/contracts"][2]
    names(w, k, event(pr.FAN_CREATE | pr.FAN_ONDIR, -1, 5, info(pr.INFO_DFID_NAME, top, b"new")))
    assert b.did[-1] == ("mark", "contracts", "/srv/contracts/new")
    k.nodes["/srv/away"] = k.nodes.pop("/srv/contracts/new")
    names(w, k, event(pr.FAN_MOVED_FROM | pr.FAN_ONDIR, -1, 5, info(pr.INFO_DFID_NAME, top, b"new")))
    assert b.did[-1] == ("out", "contracts", "/srv/contracts/new")   # no path leads to its mark: told as moved out
    places = {p["label"]: p for p in w.public_places()}
    assert places["contracts"]["refusing"] is True and "refusing" not in places["keys"]
    names(w, k, event(pr.FAN_MOVE_SELF | pr.FAN_ONDIR, -1, 5, info(pr.INFO_DFID, top)))
    assert ("forget", "contracts") in b.did and ("unmark", "contracts", "/srv/contracts") in b.did


def test_p134_with_no_place_refused_the_helper_says_and_does_what_it_did_before():
    w, k = watcher()
    assert set(w.public_places()[0]) == {"label", "state", "why", "since", "folders", "file"}
    assert "refusing" not in w.public_counts() and w.refuser is None


def refusal(k, path="/srv/contracts/2026/offer.pdf", pid=4300, parent=None, program="/usr/bin/cat"):
    return {"pid": pid, "path": path, "by": BY, "program": program, "at": pr.stamp(k.wall_t), "boot": 5.0,
            "ino": list(k.nodes[path][1:]), "parent": parent or list(k.nodes[path.rsplit("/", 1)[0]][1:])}


def test_p134_a_refusal_is_a_line_with_its_place_the_process_its_program_and_the_agent_s_tree():
    w, k, b = refusing_watcher()
    b.told = [refusal(k), refusal(k, program="/srv/contracts/2026/tool"), refusal(k, parent=[SHARE, 5])]
    got, _, counts = w.take_all()
    assert [(r["label"], r["path"], r["kind"], r["done"], r["pid"], r["program"]) for r in got] == [
        ("contracts", "/srv/contracts/2026/offer.pdf", "file", [pr.OPENING_REFUSED], 4300, pr.PROGRAM_OUTSIDE),
        ("contracts", "/srv/contracts/2026/offer.pdf", "file", [pr.OPENING_REFUSED], 4300, pr.PROGRAM_INSIDE)]
    assert got[0]["refused"] == BY and all(pr.reach_ok(r) for r in got)
    assert counts["refusing"]["no_place"] == 1   # refused, and by no folder of a place the helper holds: said
    pre, post = pr.line_pair("paths-87", 1, dict(got[0], leave=True), True, image="cat", depth=2)
    assert pre["input_meta"]["done"] == "opening refused" and pre["input_meta"]["refused_tree"] == "agent (pid 87)"
    assert post["ok"] is False and pre["input_meta"]["path"] == "/srv/contracts/2026/offer.pdf"
    kept = pr.line_pair("paths-87", 1, dict(got[1], leave=False), True, image="tool", depth=2)
    assert "/srv/" not in json.dumps(kept) and "tool" not in json.dumps(kept).replace('"tool": "file"', "")


def test_p134_a_reach_that_says_refused_is_of_its_whole_shape_or_none():
    w, k, b = refusing_watcher()
    b.told = [refusal(k)]
    (good,) = w.take_all()[0]
    assert pr.reach_ok(good)
    for bad in (dict(good, done=[pr.OPENING_REFUSED, "opened"]), dict(good, done=["opened"]),
                dict(good, refused={}), dict(good, refused=dict(BY, tree=[87])),
                dict(good, refused=dict(BY, depth="2")),
                {key: v for key, v in good.items() if key != "refused"}):
        assert not pr.reach_ok(bad), bad


def test_p134_d7_the_helper_holds_a_refused_place_that_is_a_file_without_opening_it():
    w, k, b = refusing_watcher(refused=("a key",), places=(("a key", "/srv/keys/deploy.key"),))
    opened, real = [], k.open

    def opening(name, flags, dir_fd=None):
        opened.append((name, flags))
        return real(name, flags, dir_fd=dir_fd)
    k.open = opening
    w.retry()
    path_only = getattr(os, "O_PATH", 0)
    assert opened[-1][0] == "deploy.key" and opened[-1][1] & path_only == path_only
    assert states(w)["a key"][0] == "watched"


# --- the helper's lines ---

def test_p134_the_helper_told_of_a_place_refused_starts_its_listener_first_and_takes_the_record_from_its_input():
    k, b = FakeKernel(TREE), Beside()
    w = pr.Watcher(kernel=k, thread=NoThread)
    line, kept, left = pr.places_line([{"label": "contracts", "path": "/srv/contracts"},
                                       {"label": "keys", "path": "/srv/keys"}], refused={"contracts"})
    assert line.startswith("refusing ") and not left and kept[0] == {
        "label": "contracts", "path": "/srv/contracts", "refused": True} and "refused" not in kept[1]
    held = pr.held_line({4300: (700, BY)})
    out = io.StringIO()
    assert pr.serve(io.StringIO(line + held + "held 5\nread 1\n"), out, w, refuser=lambda: b) == 0
    lines = [json.loads(x) for x in out.getvalue().splitlines()]
    assert lines[0] == {"ready": None, "v": 1} and lines[1]["ask"] == 1 and len(lines) == 2   # the record: no answer
    assert b.began == 1 and b.stopped == 1 and b.handed == {4300: (700, BY)}
    assert {p["label"]: p.get("refusing") for p in lines[1]["places"]} == {"contracts": True, "keys": None}
    assert lines[1]["counts"]["refusing"]["held_unread"] == 1   # a record not of its form: nothing of it is used

    made = []
    line, _, _ = pr.places_line([{"label": "contracts", "path": "/srv/contracts"}])
    assert line.startswith("places ")
    out = io.StringIO()
    pr.serve(io.StringIO(line + held + "read 1\n"), out, pr.Watcher(kernel=FakeKernel(TREE), thread=NoThread),
             refuser=lambda: made.append(1))
    assert not made and json.loads(out.getvalue().splitlines()[1]) == {"error": pr.NOT_A_COMMAND, "v": 1}
    out = io.StringIO()
    pr.serve(io.StringIO('refusing [{"label": "x", "path": "/a", "refused": 1}]\n'), out,
             pr.Watcher(kernel=FakeKernel(TREE)), refuser=lambda: made.append(1))
    assert "not of their form" in json.loads(out.getvalue())["ready"] and not made


def test_p134_the_places_file_cannot_turn_it_on():
    for word in ("refused", "refuse", "state"):
        assert pr.judge_places({"v": 1, "places": [{"label": "x", "path": "/a", word: True}]})[0] is None


# --- the watch's record, as the listener is given it ---

# P13.5 (A-1): what the watch holds of a tree whose root the catalog knows by its program's name
MARKED = {"image": "claude", "exe": "/usr/local/bin/claude", "class": "candidate", "named": True, "benign": False,
          "named_by": "image claude is the catalog's claude", "claude_code": True}

def test_p134_what_is_held_is_what_the_watch_s_own_placing_calls_an_agent_s_with_a_start_known():
    key = (87, "agent", "boot+100")
    members = {87: [(key, "boot+100", 0, "agent")], 95: [(key, "boot+200", 1, "helper")],
               96: [(key, None, 1, "no start")], 97: [(key, "boot+300", 1, "taken")]}
    rec = {"ppid": 95, "ticks": 400, "began": 5.0, "image": "cat"}
    records = {300: [rec], 301: [dict(rec, ppid=300, ticks=None)], 302: [dict(rec, ppid=1)],
               303: [dict(rec, ppid=4040)], 304: [dict(rec, began=None)]}
    sampled = {87: "boot+100", 97: "boot+999", 555: "boot+10"}
    held, unsure = pr.held_now(members, records, sampled, own={87}, trees={key: MARKED})
    assert held == {95: (200, {"tree": [87, "agent", "boot+100"], "image": "helper", "depth": 1}),
                    300: (400, {"tree": [87, "agent", "boot+100"], "image": "cat", "depth": 2})}
    assert unsure == 1   # 301: in the tree by its parents, its own start not read: not believed for a number alone


def test_p134_the_record_s_line_is_bounded_and_the_nearest_to_the_tree_s_root_come_first():
    held = {pid: (pid, dict(BY, image="i" * 60, depth=9 if pid < 1000 else 1)) for pid in range(1, 3000)}
    line = pr.held_line(held)
    assert len(line) <= pr.PLACES_BYTES_MAX and line.endswith("\n") and line.isascii()
    got, past = pr.read_held(line)
    assert past == len(held) - len(got) > 0 and set(range(1000, 1400)) <= set(got)
    assert all(got[pid] == held[pid] for pid in got)
    for bad in ("held 5\n", "held {}\n", "held {\n", 'held {"trees": [], "held": [[1, 2, 0, 1, null]], "past": 0}\n',
                'held {"trees": [[1, "a", null]], "held": [[1, "2", 0, 1, null]], "past": 0}\n'):
        assert pr.read_held(bad) is None, bad


# --- the watch's side: the switch ---

RECORD = ({4300: [((87, "agent", "boot+100"), "boot+700", 2, "cat")]}, {}, {}, {(87, "agent", "boot+100"): MARKED})


class Handed(Stand):
    """A stand-in client that is also handed the record."""
    ready, proc = True, Lines()

    def __init__(self, line, script):
        super().__init__(line, script)
        self.handed, self.free = [], True

    def hand(self, line):
        if self.free:
            self.handed.append(line)
        return self.free


def switched(tmp_path, scripts, places=(("contracts", "/srv/contracts"), ("keys", "/srv/keys")), on=("contracts",)):
    f, made, path = feed_with(tmp_path, scripts, places=places)
    make = f.make

    def handed(line):
        stand = make(line)
        made[-1] = Handed(line, stand.script)
        return made[-1]
    f.make = handed
    if on:
        f.refusing(on, lambda: RECORD)
    return f, made, path


def told(refusing=True, counts=None, reaches=(), **more):
    got, why = answer(reaches, places=(("contracts", "watched", None), ("keys", "watched", None)))
    got["places"][0]["refusing"] = refusing
    got["counts"]["refusing"] = dict({"asked": 0, "refused": 0, "late": 0, "late_held": 0, "overflow": 0, "past": 0,
                                      "untold": 0, "no_place": 0, "unread": 0, "held_unread": 0, "held": 1,
                                      "ended": None}, **(counts or {}))
    got["counts"].update(more)
    return got, why


def test_p134_the_switch_is_off_and_nothing_in_the_tree_turns_it_on(tmp_path):
    f, made, _ = feed_with(tmp_path, [[answer()]])
    got = f.round()
    assert f.refused == frozenset() and made[0].line.startswith("places ") and not {"holes", "said"} & set(got)
    calls = []
    for folder in (ROOT / "raqib", ROOT.parent / "raqib2"):
        for path in sorted(folder.rglob("*.py")):
            for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
                if isinstance(node, ast.Attribute) and node.attr == "refusing":
                    calls.append((path.name, "refusing"))
                if isinstance(node, ast.Call) and getattr(node.func, "attr", getattr(node.func, "id", None)) == \
                        "places_line" and len(node.args) + len(node.keywords) > 1:
                    calls.append((path.name, "places_line"))
    assert calls == [("protected.py", "places_line")]   # the feed's own, of what its switch holds: none


def test_p134_the_switch_starts_a_helper_told_of_it_and_hands_it_the_watch_s_own_record_each_round(tmp_path):
    f, made, _ = switched(tmp_path, [[answer()], [told(), told(), told()], [answer()]], on=None)
    f.round()
    f.refusing(["contracts"], lambda: RECORD)
    got = f.round()
    assert len(made) == 2 and made[0].stopped and made[1].line.startswith("refusing ") and got["changed"]
    assert pr.read_held(made[1].handed[0]) == ({4300: (700, BY)}, 0)
    assert any('"contracts" is refused to agents' in x for x in got["said"]) and got["holes"] == []
    made[1].free = False   # not at once: the helper still at the ask before
    assert f.round()["holes"] == [] and len(made[1].handed) == 1
    f.refusing((), None)   # taken back: a helper of places watched alone
    f.round()
    assert len(made) == 3 and made[2].line.startswith("places ")


def test_p134_the_lines_of_want_of_time_overflow_and_a_listener_ended_are_each_said_and_not_again(tmp_path):
    ended = pr.STOPPED_ANSWERING
    f, made, path = switched(tmp_path, [[
        told(), told(counts={"late": 3, "late_held": 1, "overflow": 2}), told(counts={"late": 3, "late_held": 1,
                                                                                      "overflow": 2}),
        told(refusing=ended, counts={"ended": ended}), told(refusing=ended, counts={"ended": ended})], [told()]])
    assert f.round()["holes"] == []
    holes = f.round()["holes"]
    assert [(label, kind) for label, kind, _ in holes] == [(None, "refusing late"), (None, "refusing overflow")]
    assert "3 opening(s)" in holes[0][2] and "want of time" in holes[0][2] and "1 of them by a process" in holes[0][2]
    assert '"contracts"' in holes[0][2] and '"keys"' not in holes[0][2]
    assert "nothing was refused" in holes[1][2] and "not known" in holes[1][2]
    assert f.round()["holes"] == []
    ((label, kind, text),) = f.round()["holes"]
    assert label == "contracts" and kind == "not refused: " + pr.STOPPED_ANSWERING
    assert pr.STOPPED_ANSWERING in text and "watched" in text
    assert f.round()["holes"] == [] and f.fell == ended
    # until the watch is started again: a helper started for new places is told of none refused
    path.write_text(json.dumps({"v": 1, "places": [{"label": "contracts", "path": "/srv/other"}]}), encoding="utf-8")
    got = f.round()
    assert made[1].line.startswith("places ") and "refused" not in made[1].line
    assert [h[0] for h in got["holes"]] == ["contracts"] and pr.STOPPED_ANSWERING in got["holes"][0][2]


def test_p134_a_helper_started_again_after_its_listener_was_ended_is_told_of_no_place_refused(tmp_path):
    ended = pr.STOPPED_ANSWERING
    f, made, _ = switched(tmp_path, [[told(refusing=ended, counts={"ended": ended}), (None, procevents.ENDED)],
                                     [answer()]])
    f.round()
    f.round()
    assert [m.line.split(" ", 1)[0] for m in made] == ["refusing", "places"]   # until the watch is started again


def test_p134_a_place_that_cannot_be_refused_stays_watched_and_is_said_by_its_label(tmp_path):
    why = pr.NOT_ASKED % "fanotify_init was refused (EPERM)"
    f, made, _ = switched(tmp_path, [[told(refusing=pr.NOT_YET), told(refusing=why), told()]])
    got = f.round()
    assert got["holes"] == [] and any("not yet" in x for x in got["said"])
    got = f.round()
    assert [h[:2] for h in got["holes"]] == [("contracts", "not refused: " + why)]
    assert "(EPERM)" not in "".join(got["said"])
    assert got["places"][0]["state"] == "watched"
    assert any("is refused to agents" in x for x in f.round()["said"])


def test_p134_each_refusal_is_a_reach_of_the_round_and_is_said_with_its_tree_whatever_places_it_after(tmp_path):
    reach = {"at": pr.stamp(1795000000.0), "boot": 1.0, "pid": 4300, "label": "contracts", "path": "/srv/contracts/a",
             "kind": "file", "done": [pr.OPENING_REFUSED], "program": pr.PROGRAM_OUTSIDE, "refused": BY}
    f, _, _ = switched(tmp_path, [[told(reaches=[reach, dict(reach, program=pr.PROGRAM_INSIDE)])]])
    got = f.round()
    assert [r["done"] for r in got["reaches"]] == [[pr.OPENING_REFUSED]] * 2 and got["dropped"] == {}
    lines = [x for x in got["said"] if "opening(s) refused" in x]
    assert len(lines) == 2 and all('"contracts"' in x and "agent (pid 87)" in x and "4300" in x for x in lines)
    assert "cat" in lines[0] and "cat" not in lines[1] and "/srv/" not in "".join(lines)   # a name inside is kept


def test_p134_a_record_that_cannot_be_read_is_said_and_what_it_could_not_hold_is_counted(tmp_path):
    f, made, _ = switched(tmp_path, [[told(), told(counts={"past": 4, "untold": 2, "no_place": 1})]], on=None)
    f.refusing(["contracts"], lambda: 1 / 0)
    ((label, kind, text),) = f.round()["holes"]
    assert (label, kind) == (None, "refusing record") and "ZeroDivisionError" in text and made[0].handed == []
    kinds = {h[1]: h[2] for h in f.round()["holes"]}
    assert {"refusing past", "refusing untold", "refusing no place"} <= set(kinds)
    assert "4 process(es)" in kinds["refusing past"] and "let go" in kinds["refusing past"]


def test_p134_the_client_hands_the_record_only_where_the_helper_waits_for_a_line():
    proc = Lines()
    c = pr.Client("places []\n", popen=lambda argv, **kw: proc, thread=NoThread)
    assert c.start() is None and not c.hand("held x\n")   # not ready
    c.ready = True
    c.outstanding = 1
    assert not c.hand("held x\n")   # an ask not answered yet: the pipe is not known empty
    c.outstanding = None
    assert c.hand("held x\n") and proc.data == b"places []\nheld x\n"


# --- P13.5 (ADR-0027 Amendment A): the review's musts, by stand-ins ---------------------------------------------------

def tree(image, exe=None, **more):
    """What the watch holds of a tree (raqib/host.py HostWatch.trees), as far as whose it is is read from it."""
    return dict({"image": image, "exe": exe or "/usr/bin/" + image, "class": "candidate", "named": False,
                 "named_by": None, "benign": False, "claude_code": False}, **more)


def by_name(image, exe=None, **more):
    known = {"named": True, "named_by": "image %s is the catalog's %s" % (image, image)}
    return tree(image, exe, **dict(known, **more))


ENDPOINT = {"named": True, "named_by": "talks to the catalog's anthropic endpoint 192.0.2.0/24"}


def test_p135_a1_each_class_of_the_engine_s_trees_is_named_and_only_one_known_by_its_mark_is_refused():
    known = [by_name("claude", claude_code=True), by_name("codex"), by_name("gemini"), by_name("aider"),
             by_name("kimi", **{"class": "act-root"}), tree("node", claude_code=True),
             by_name("codex", "/usr/local/bin/codex (deleted)")]
    others = {
        pr.TREE_BENIGN: [tree("code", "/usr/share/code/code", benign=True), by_name("claude", benign=True)],
        pr.TREE_EDITOR: [by_name("cursor", "/opt/cursor/cursor")],
        pr.TREE_DESKTOP: [by_name("claude", "/usr/lib/claude-desktop/claude")],
        pr.TREE_NAME_ALIKE: [tree("gemini-viewer", named=True,
                                  named_by="image gemini-viewer is the catalog's gemini")],
        pr.TREE_ENDPOINT: [tree("chrome", "/opt/google/chrome/chrome", **ENDPOINT)],
        pr.TREE_RHYTHM: [tree("idea", rhythm_rounds=[4, 9], rhythm="knocked")],
        pr.TREE_ACT_ROOT: [tree("tool", **{"class": "act-root"})],
        pr.TREE_INVENTORY: [tree("jetbrains-toolbox"), tree("ssh")],
        pr.TREE_NOT_KNOWN: [None, {}, {k: v for k, v in tree("claude").items() if k != "benign"}]}
    assert [pr.tree_class(entry) for entry in known] == [pr.TREE_KNOWN] * len(known)
    for name, entries in others.items():
        assert [pr.tree_class(entry) for entry in entries] == [name] * len(entries)
    assert pr.TREES_REFUSED == (pr.TREE_KNOWN,)
    from raqib import discover
    agents = {f["agent"] for f in discover.load_catalog(discover.CATALOG)["footprints"]}
    assert agents == set(pr.AGENTS_BY_NAME) | set(pr.EDITORS_BY_NAME)   # a name the catalog gains is placed here first


def test_p135_a1_a_person_s_browser_editor_and_the_shell_in_its_terminal_are_never_held_and_the_agent_there_is():
    claude, code, chrome, idea = ((n, name, "boot+%d" % n) for n, name in (
        (400, "claude"), (100, "code"), (200, "chrome"), (300, "idea")))
    trees = {claude: MARKED, code: tree("code", benign=True), chrome: tree("chrome", **ENDPOINT),
             idea: tree("idea", rhythm_rounds=[3])}
    members = {100: [(code, "boot+100", 0, "code")], 110: [(code, "boot+110", 1, "bash")],
               200: [(chrome, "boot+200", 0, "chrome")], 210: [(chrome, "boot+210", 1, "chrome")],
               300: [(idea, "boot+300", 0, "idea")], 310: [(idea, "boot+310", 1, "bash")],
               400: [(code, "boot+400", 2, "claude"), (claude, "boot+400", 0, "claude")],   # begun in that terminal
               410: [(claude, "boot+410", 1, "bash")]}
    records = {120: [{"ppid": 110, "ticks": 500, "began": 5.0, "image": "cat"}],
               420: [{"ppid": 410, "ticks": 500, "began": 5.0, "image": "cat"}]}
    held, unsure = pr.held_now(members, records, {}, trees=trees)
    assert set(held) == {400, 410, 420} and unsure == 0
    assert held[420] == (500, {"tree": [400, "claude", "boot+400"], "image": "cat", "depth": 2})
    assert held[400][1]["tree"] == [400, "claude", "boot+400"]
    assert pr.held_now(members, records, {})[0] == {}   # whose the trees are is not said: nobody is held
    # a browser that an agent opened is a person's to sit at: neither it nor what it starts is held
    browser = (450, "firefox", "boot+450")
    members.update({450: [(browser, "boot+450", 0, "firefox"), (claude, "boot+450", 1, "firefox")],
                    460: [(browser, "boot+460", 1, "firefox")], 470: [(claude, "boot+470", 1, "server")]})
    helper = (470, "server", "boot+470")   # a tree the inventory alone makes, begun by the agent: the agent's
    members[470].append((helper, "boot+470", 0, "server"))
    members[480] = [(helper, "boot+480", 1, "sh")]
    trees.update({browser: tree("firefox", benign=True), helper: tree("server")})
    held, _ = pr.held_now(members, records, {}, trees=trees)
    assert set(held) == {400, 410, 420, 470, 480} and held[480][1] == {
        "tree": [400, "claude", "boot+400"], "image": "sh", "depth": 2}
    assert pr.aside_now(members, trees) == {100: 100, 450: 450}


def test_p135_a2_an_ancestor_that_began_after_its_child_is_another_process_and_is_not_believed():
    agent = (87, "claude", "boot+900")
    trees = {agent: MARKED}
    child = {"ppid": 87, "ticks": 400, "began": 5.0, "image": "cat"}   # its parent ended; 87 was given to an agent
    where = {"a member": ({87: [(agent, "boot+900", 0, "claude")]}, {300: [child]}, {}),
             "a member below the root": ({88: [(agent, "boot+950", 1, "sh")]}, {300: [dict(child, ppid=88)]}, {}),
             "a record": ({87: [(agent, "boot+900", 0, "claude")]},
                          {300: [dict(child, ppid=95)], 95: [dict(child, ticks=950)]}, {}),
             "the sample": ({87: [(agent, None, 0, "claude")]}, {300: [child]}, {87: "boot+900"})}
    for name, (members, records, sampled) in where.items():
        assert 300 not in pr.held_now(members, records, sampled, trees=trees)[0], name
        assert pr.place(300, None, 50.0, 100, members, records, sampled)[0] != pr.AGENT, name   # nor a reach's line
    # begun before it, the same walk holds it; in one tick, or with a start not known, it cannot be shown
    old = (87, "claude", "boot+100")
    for start, ticks, is_held in ((100, 400, True), (100, 100, False), (100, None, False)):
        key = (87, "claude", "boot+%d" % start)
        got = pr.held_now({87: [(key, key[2], 0, "claude")]}, {300: [dict(child, ticks=ticks)]}, {},
                          trees={old: MARKED})[0]
        assert (300 in got) is is_held and 87 in got, (start, ticks)
    # a member that began before the root of its own tree is no child of it
    assert set(pr.held_now({87: [(old, "boot+100", 0, "claude")], 90: [(old, "boot+50", 1, "sh")]}, {}, {},
                           trees={old: MARKED})[0]) == {87}


def opens(a, k, pid, path="/srv/contracts/notes.txt"):
    """The answer the listener gives to an opening by `pid`."""
    asks(a, k, event(pr.FAN_OPEN_PERM, k.event_fd(path), pid))
    return words_given(k)[-1]


def family(*rows, **kw):
    """A listener that holds 4300 as an agent's, begun at tick 700, and the processes given: (pid, parent, start)."""
    a, k = answerer(**kw)
    for pid, parent, start in rows:
        k.parents[pid], k.procs[pid] = parent, [start, False]
    return a, k


def test_p135_a6_an_opener_the_record_does_not_hold_is_refused_by_its_parents_read_at_the_event():
    a, k = family((5000, 4300, 710), (5001, 5000, 720), (1, 0, 0), (60, 1, 10), (61, 60, 730))
    k.programs[5001] = "/usr/bin/grep"
    assert opens(a, k, 5001) == pr.FAN_DENY and k.looked_at == [5001, 5000]   # met: no step more
    (told,) = said(k, "refused")
    assert told["pid"] == 5001 and told["by"] == dict(BY, image="grep", depth=BY["depth"] + 2) and pr.by_ok(told["by"])
    assert opens(a, k, 5000) == pr.FAN_DENY and opens(a, k, 61) == pr.FAN_ALLOW   # its parents lead to the first
    assert a.counts["read"] == 3 and a.counts["refused"] == 2 and a.counts["unshown"] == 0
    assert opens(a, k, 4300) == pr.FAN_DENY and a.counts["read"] == 3   # one held is not read
    k.program = lambda pid: (_ for _ in ()).throw(OSError(errno.ENOENT, "gone"))   # its name is not whose it is
    assert opens(a, k, 5001) == pr.FAN_DENY and said(k, "refused")[-1]["by"]["image"] is None


def test_p135_a6_what_the_reading_cannot_show_is_let_go():
    a, k = family((5000, 77, 710), (5100, 4300, 690), (5200, 5201, 720), (5201, 4300, 730))
    assert opens(a, k, 5000) == pr.FAN_ALLOW   # its parent is gone
    assert opens(a, k, 5100) == pr.FAN_ALLOW   # A-2: the process held began after it: another had that number
    assert opens(a, k, 5200) == pr.FAN_ALLOW   # the same, between
    assert opens(a, k, 5999) == pr.FAN_ALLOW   # not to be read at all
    assert a.counts["unshown"] == 4 and a.counts["refused"] == 0
    a, k = family((5000, 4300, 710))
    k.procs[4300][1] = True   # ended: whoever has its number is a stranger
    assert opens(a, k, 5000) == pr.FAN_ALLOW and a.held == {}
    chain = [(6000 + i, 6001 + i, 800) for i in range(pr.WALK_MOST + 1)]
    a, k = family(*chain, (6000 + len(chain), 4300, 790))
    assert opens(a, k, 6000) == pr.FAN_ALLOW and a.counts["deep"] == 1   # the bound
    assert opens(a, k, 6000 + len(chain)) == pr.FAN_DENY


def test_p135_a6_two_that_began_in_one_tick_are_told_apart_by_reading_the_child_again():
    a, k = family((5000, 4300, 700))
    assert opens(a, k, 5000) == pr.FAN_DENY and k.looked_at == [5000, 5000]
    real, reads = k.stands, []

    def moved(pid):   # between the two readings its parent ended, and the first process took it
        reads.append(pid)
        return (1 if len(reads) > 1 else 4300), 700
    k.stands = moved
    assert opens(a, k, 5000) == pr.FAN_ALLOW and a.counts["unshown"] == 1
    k.stands = real


def test_p135_a6_a_person_s_program_or_the_product_s_own_between_ends_the_reading_and_the_opening_is_let_go():
    a, k = family((5000, 4300, 710), (5001, 5000, 720))
    a.command(["aside", [[5000, 710]]])
    assert opens(a, k, 5001) == pr.FAN_ALLOW and opens(a, k, 5000) == pr.FAN_ALLOW
    a.command(["aside", [[5000, 555]]])   # another process had that number then
    assert opens(a, k, 5001) == pr.FAN_DENY
    a.command(["aside", [[5000, None]]])   # its start not known: by its number, the careful way
    assert opens(a, k, 5001) == pr.FAN_ALLOW
    a.command(["aside", []])
    a.command(["own", [5000]])
    assert opens(a, k, 5001) == pr.FAN_ALLOW and opens(a, k, 5000) == pr.FAN_ALLOW


def test_p135_a6_every_reading_is_inside_the_answer_s_bound():
    chain = [(6000 + i, 6001 + i, 800) for i in range(8)]
    a, k = family(*chain, (6008, 4300, 790))
    assert opens(a, k, 6000) == pr.FAN_DENY
    real = k.stands

    def slow(pid):
        k.mono_t += pr.ANSWER_SECONDS / 3
        return real(pid)
    k.stands, k.looked_at = slow, []
    assert opens(a, k, 6000) == pr.FAN_ALLOW and a.counts["late"] == 1 and len(k.looked_at) <= 5


# --- A-3: the guard, a process of its own ---

def guard(**kw):
    """The guard's own core around a stand-in listener: (it, the listener, what it wrote to the helper)."""
    proc, wrote = Lines(), []

    def write(_fd, data):
        if kw.get("full"):
            raise BlockingIOError()
        wrote.append(bytes(data))
        return len(data)
    g = pr.Guard(popen=lambda argv, **k: proc, argv=["x"], thread=NoThread, clock=lambda: 0.0, write=write)
    assert g.start() is None
    return g, proc, wrote


def told_by(wrote):
    return [json.loads(x) for x in b"".join(wrote).splitlines()]


def test_p135_a3_the_guard_is_a_program_of_its_own_and_the_helper_starts_it_and_not_the_listener():
    r = pr.Refuser(popen=lambda argv, **k: Lines(), thread=NoThread)
    assert r.argv[r.argv.index("-c") + 1] == pr.GUARD_PROGRAM and "--guard" in pr.GUARD_PROGRAM
    g = pr.Guard(popen=lambda argv, **k: Lines(), thread=NoThread)
    assert g.argv[g.argv.index("-c") + 1] == pr.ANSWER_PROGRAM
    did = []
    pr.keep(setsid=lambda: did.append("a session of its own"), made=lambda: type("G", (), {
        "run": lambda self: did.append("begun") or 0})())
    assert did == ["a session of its own", "begun"]   # before the listener is started: it has the session too


def test_p135_a3_the_guard_hears_the_listener_itself_passes_its_lines_on_and_ends_it_at_the_bound():
    g, proc, wrote = guard()
    heard(g, {"ready": None}, {"beat": {"refused": 3}})
    for _ in range(pr.GUARD_LOOKS - 1):
        g.look(0)
    assert g.fell is None and not proc.killed
    heard(g, {"beat": {"refused": 5}})   # heard in time (its own look), then nothing more
    for _ in range(pr.GUARD_LOOKS):
        g.look(0)
    assert proc.killed == 1 and g.fell == pr.STOPPED_ANSWERING
    g.last_word()
    got = told_by(wrote)
    assert [sorted(set(x) - {"v"})[0] for x in got] == ["ready", "beat", "beat", "fell"]
    assert got[-1]["fell"] == {"why": pr.STOPPED_ANSWERING, "refused": 5}
    g, proc, wrote = guard()
    heard(g, {"ready": None})
    proc.code = -14
    g._lines.put(None)
    g.look(0)
    assert g.fell == pr.LISTENER_ENDED % pr.BY_TIMER


def test_p135_a3_the_helper_s_end_ends_the_listener_at_once_and_a_helper_that_does_not_read_is_never_waited_on():
    g, proc, _ = guard()
    reads = [b'["let", [7]]\n', b""]
    g._read = lambda fd, n: reads.pop(0)
    g.feed()
    assert proc.data == b'["let", [7]]\n' and proc.killed == 1 and g._stop.is_set()
    g, proc, wrote = guard(full=True)
    g.outbox_most = 200
    heard(g, {"ready": None}, {"beat": {"refused": 1}}, {"refused": {"pid": 1}}, *[{"refused": {"pid": n}}
                                                                                 for n in range(20)])
    assert g.fell is None and len(g.outbox) <= 200 and g.lost > 0 and wrote == []
    assert b'"beat"' not in g.outbox   # its beats say what is now: one that cannot be passed on is not kept
    before = g.lost
    g._lines.put(procevents.TOO_LONG)   # a line past the bound of one is no line: counted, and it goes on
    g.look(0)
    assert g.lost == before + 1 and g.fell is None


def test_p135_a3_the_helper_falls_back_by_the_guard_s_word_and_says_what_was_told_to_nobody():
    r, proc, _ = refuser()
    k = FakeKernel(TREE)
    one = refusal(k)
    heard(r, {"ready": None}, {"beat": {"refused": 1, "pid": 4401}}, {"refused": one})
    assert r.public()["untold_end"] == 0 and r.public()["listener"] == 4401 and r.public()["guard"] == 4400
    heard(r, {"fell": {"why": pr.STOPPED_ANSWERING, "refused": 4}})
    assert r.fell == pr.STOPPED_ANSWERING and proc.killed == 1 and r.public()["untold_end"] == 3
    assert [x["pid"] for x in r.take()] == [4300]


def test_p135_a7_the_words_of_an_end_say_only_what_was_seen():
    r, proc, _ = refuser()
    heard(r, {"ready": None})
    proc.wait = lambda timeout=None: (_ for _ in ()).throw(subprocess.TimeoutExpired("x", timeout))
    for _ in range(pr.GUARD_LOOKS):
        r.look(0)
    assert r.fell is not None and pr.LET_GO not in r.fell and pr.END_NOT_SEEN in r.fell and proc.killed >= 1
    assert pr.LET_GO in pr.STOPPED_ANSWERING and pr.LET_GO in pr.LISTENER_ENDED


# --- A-4: removed is not moved out ---

def test_p135_a4_a_folder_removed_is_told_as_removed_and_one_moved_out_and_removed_later_is_forgotten_then():
    w, k, b = refusing_watcher()
    top = k.nodes["/srv/contracts"][2]
    k.add("/srv/contracts/new", "dir")
    names(w, k, event(pr.FAN_CREATE | pr.FAN_ONDIR, -1, 5, info(pr.INFO_DFID_NAME, top, b"new")))
    del k.nodes["/srv/contracts/new"]
    names(w, k, event(pr.FAN_DELETE | pr.FAN_ONDIR, -1, 5, info(pr.INFO_DFID_NAME, top, b"new")))
    assert b.did[-1] == ("removed", "contracts", "/srv/contracts/new") and w.away == {}
    ino = k.nodes["/srv/contracts/2026"][2]
    names(w, k, event(pr.FAN_MOVED_FROM | pr.FAN_ONDIR, -1, 5, info(pr.INFO_DFID_NAME, top, b"2026")))
    assert b.did[-1] == ("out", "contracts", "/srv/contracts/2026") and list(w.away.values()) == [(DEV, ino)]
    names(w, k, event(pr.FAN_DELETE_SELF | pr.FAN_ONDIR, -1, 5, info(pr.INFO_DFID, ino)))   # away, then removed
    assert b.did[-1] == ("let go", (DEV, ino)) and w.away == {}


def test_p135_a4_a_file_made_under_a_number_given_again_is_refused_as_any_of_the_place():
    a, k = answerer()
    dev, ino = k.nodes["/srv/contracts/2026"][1:]
    a.command(["gone", dev, ino])
    assert a.out == set() and (dev, ino) not in a.marked
    k.nodes.pop("/srv/contracts/2026/offer.pdf"), k.nodes.pop("/srv/contracts/2026")
    k.nodes["/srv/contracts/later.txt"] = ("file", dev, ino)
    assert opens(a, k, 4300, "/srv/contracts/later.txt") == pr.FAN_DENY
    a.command(["out", dev, ino])   # moved out, removed out of sight, its number given to a file of the place
    assert opens(a, k, 4300, "/srv/contracts/later.txt") == pr.FAN_DENY and a.out == {(dev, ino)}
    a.command(["gone", dev, ino])
    assert a.out == set()


def test_p135_a4_where_what_is_held_as_out_meets_its_bound_the_place_falls_back_and_the_listener_goes_on(monkeypatch):
    monkeypatch.setattr(pr, "OUT_FOLDERS_MAX", 2)
    a, k = answerer()
    for n in (900, 901):
        a.command(["out", DEV, n, "contracts"])
    assert not a.full and said_now(a, k, "full") == []
    dev, ino = k.nodes["/srv/contracts/2026"][1:]
    a.command(["out", dev, ino, "contracts"])
    assert a.full and said_now(a, k, "full") == ["contracts"] and a.group is not None and len(a.out) == 2
    # from here on only what is shown to lie in a folder marked now is refused: what it could not hold is let go
    assert opens(a, k, 4300, "/srv/contracts/2026/offer.pdf") == pr.FAN_ALLOW
    assert opens(a, k, 4300, "/srv/contracts/notes.txt") == pr.FAN_DENY

    r, proc, clock = refuser()
    heard(r, {"ready": None})
    r.mark("contracts", ENTRY)
    r.mark("a key", {"path": "/srv/keys/deploy.key", "ino": (DEV, 103), "folder": False})
    heard(r, {"marked": {"n": 1, "why": None}}, {"marked": {"n": 2, "why": None}})
    assert r.state("contracts") is True and r.state("a key") is True
    heard(r, {"full": "contracts"})
    assert r.state("contracts") == pr.OUT_BOUND % 2 and r.state("a key") is True and r.fell is None
    r.look(0)
    assert ["unmark", "/srv/contracts", DEV, 101, False] in [json.loads(x) for x in proc.data.splitlines()]
    heard(r, {"beat": {"out": 2}})
    clock[0] = pr.RETRY_SECONDS + 1
    assert not r.retry("contracts", 0)   # no room yet
    heard(r, {"beat": {"out": 1}})
    clock[0] = 2 * pr.RETRY_SECONDS + 2
    assert r.retry("contracts", 0) and r.state("contracts") == pr.NOT_YET
    heard(r, {"full": None})   # which place is not known: every one
    assert r.state("a key") == pr.OUT_BOUND % 2


def test_p135_a4_the_helper_s_hand_tells_the_listener_which_it_was():
    r, proc, _ = refuser()
    heard(r, {"ready": None})
    for n, path in ((101, "/srv/contracts"), (102, "/srv/contracts/a"), (103, "/srv/contracts/b")):
        r.mark("contracts", {"path": path, "ino": (DEV, n), "folder": True})
    r.unmark("contracts", {"path": "/srv/contracts/a", "ino": (DEV, 102), "folder": True}, by_path=False)
    r.removed("contracts", {"path": "/srv/contracts/b", "ino": (DEV, 103), "folder": True})
    r.let_go((DEV, 102))
    r.look(0)
    assert [json.loads(x) for x in proc.data.splitlines()][3:] == [
        ["out", DEV, 102, "contracts", False], ["gone", DEV, 103], ["gone", DEV, 102]]
    assert set(r.labels["contracts"]["entries"]) == {(DEV, 101)}


# --- A-5: the last word said of a place is its true state ---

def last_said(got, label="contracts"):
    return [x for x in got["said"] if 'place "%s"' % label in x][-1]


def test_p135_a5_each_change_of_a_place_is_a_line_each_reason_a_kind_and_the_last_word_its_true_state(tmp_path):
    refused, full = pr.MARK_REFUSED % ("the asking mark", "ENOSPC"), pr.OUT_BOUND % 9
    turns = [True, refused, True, refused, True, full, pr.STOPPED_ANSWERING, pr.STOPPED_ANSWERING]
    f, _, _ = switched(tmp_path, [[told(refusing=now, counts={"ended": now if now == pr.STOPPED_ANSWERING else None})
                                   for now in turns]])
    kinds = []
    for i, now in enumerate(turns[:-1]):
        got = f.round()
        assert ("is refused to agents" in last_said(got)) == (now is True), (i, got["said"])
        assert ("NOT refused" in last_said(got)) == (now is not True), (i, got["said"])
        kinds += [kind for _, kind, _ in got["holes"]]
        if i == 3:   # the same reason again: the watch folds its hole, so the line itself says why
            assert "ENOSPC" in last_said(got)
    assert kinds == ["not refused: " + why for why in (refused, refused, full, pr.STOPPED_ANSWERING)]
    got = f.round()
    assert got["holes"] == [] and got["said"] == []   # no change, no line


def test_p135_a5_a_place_not_watched_or_no_longer_set_is_said_to_be_refused_no_more(tmp_path):
    gone = answer(places=(("contracts", "not protected", "not there (ENOENT)"), ("keys", "watched", None)))
    f, made, _ = switched(tmp_path, [[told(), gone, told(), (None, procevents.ENDED)], [told(), told()], [answer()]])
    assert "is refused to agents" in last_said(f.round())
    assert "not refused" in last_said(f.round())
    assert "is refused to agents" in last_said(f.round())
    got = f.round()   # its helper ended: what its listener refused since cannot be known, and that is said
    assert "not refused" in last_said(got)
    (text,) = [x for _, kind, x in got["holes"] if kind == "refusing helper ended"]
    assert "told to nobody" in text and "not known" in text and '"contracts"' in text
    assert "is refused to agents" in last_said(f.round())
    f.refusing((), None)
    assert "no longer set to be refused" in last_said(f.round()) and made[2].line.startswith("places ")
    assert "said" not in f.round()


def test_p135_a5_the_counts_are_kept_in_the_state_over_every_helper_and_the_untold_are_said_with_the_ending(tmp_path):
    reach = {"at": pr.stamp(1795000000.0), "boot": 1.0, "pid": 4300, "label": "contracts", "path": "/srv/contracts/a",
             "kind": "file", "done": [pr.OPENING_REFUSED], "program": pr.PROGRAM_OUTSIDE, "refused": BY}
    ended = pr.STOPPED_ANSWERING
    f, made, path = switched(tmp_path, [
        [told(counts={"late": 2, "refused": 1}), told(counts={"late": 5, "overflow": 1, "refused": 4}, reaches=[reach]),
         told(reaches=[reach, reach])],
        [told(counts={"late": 1}), told(refusing=ended, counts={"late": 1, "ended": ended, "untold_end": 3})]])
    kept = f.round()["counts"]["refusing"]
    assert "refusing" in f.COUNT_KEYS and kept["late"] == 2
    f.round()
    assert (kept["late"], kept["overflow"], kept["refused"], kept["ended"]) == (5, 1, 4, 0)   # what the state holds
    path.write_text(json.dumps({"v": 1, "places": [{"label": "contracts", "path": "/srv/other"}]}), encoding="utf-8")
    got = f.round()   # replaced: asked once more, and what it had refused since is said as a count
    (text,) = [x for _, kind, x in got["holes"] if kind == "refusing helper replaced"]
    assert "2 opening(s)" in text and "told to nobody" in text and made[0].script == []
    assert kept["late"] == 6 and kept["untold_end"] == 2
    got = f.round()
    (text,) = [x for label, kind, x in got["holes"] if label == "contracts"]
    assert ended in text and "told to nobody" in text and ": 3 (" in text
    assert kept["ended"] == 1 and kept["untold_end"] == 5
    json.dumps(kept)
    words = f.counts_words({"folders": 3, "own": 1, "outside": 0, "marks_left": 0, "refusing": kept})
    assert "late 6" in words and "folders marked 3" in words
    assert "refusing" not in pr.Feed(str(path), None).__dict__.get("COUNT_KEYS", ())   # the switch off: as before


# --- A-7: every event is answered ---

def test_p135_a7_the_events_that_were_counted_and_not_answered_are_let_go():
    a, k = answerer()
    fd = k.event_fd("/srv/contracts/notes.txt")
    asks(a, k, event(pr.FAN_OPEN, fd, 4300))   # not asked for: its handle is answered for all the same
    assert words_given(k) == [pr.FAN_ALLOW] and a.unread == {"an event not asked for": 1} and fd not in k.fds
    a, k = answerer()
    asks(a, k, event(pr.FAN_OPEN_PERM, a.group, 4300))   # one that names a descriptor of its own: never closed
    assert words_given(k) == [pr.FAN_ALLOW] and a.group in k.fds and sum(a.unread.values()) == 1
    a, k = answerer()
    real, faults = k.answer, [errno.EINVAL]

    def answered(group, fd_, word):
        if faults:
            raise OSError(faults.pop(), "not taken")
        return real(group, fd_, word)
    k.answer = answered
    asks(a, k, event(pr.FAN_OPEN_PERM, k.event_fd("/srv/contracts/notes.txt"), 4300))
    assert words_given(k) == [pr.FAN_ALLOW] and not said(k, "refused") and a.counts["refused"] == 0
    k.refuse_answer, k.answer = errno.EINVAL, real   # nor is that one: its group is closed, and the kernel answers
    k.queue[a.group] = [event(pr.FAN_OPEN_PERM, k.event_fd("/srv/contracts/notes.txt"), 4300)]
    assert "did not take" in a.run() and a.group is None


def test_p135_a7_a_handle_s_fault_that_reads_as_an_empty_queue_is_said_as_a_fault():
    a, k = answerer()
    real, faults = k.read, [BlockingIOError(errno.EAGAIN, "would block")]

    def read(group, n):
        if group == a.group and faults:
            raise faults.pop()
        return real(group, n)
    k.read = read
    k.queue[a.group] = [event(pr.FAN_OPEN_PERM, k.event_fd("/srv/contracts/notes.txt"), 4300)]
    a.once(0)
    assert a.unread == {pr.NO_HANDLE % pr.MAYBE_EMPTY: 1} and words_given(k) == []
    a.once(0)
    assert words_given(k) == [pr.FAN_DENY]


# --- A-8: a refusal's line is of the tree it was refused by ---

def test_p135_a8_a_refusal_is_placed_by_the_tree_it_carries_and_never_again(tmp_path):
    f, _, _ = switched(tmp_path, [[told(reaches=[{
        "at": pr.stamp(1795000000.0), "boot": 1.0, "pid": 4300, "label": "contracts", "path": "/srv/contracts/a",
        "kind": "file", "done": [pr.OPENING_REFUSED], "program": pr.PROGRAM_OUTSIDE, "refused": BY}])]])
    (reach,) = f.round()["reaches"]
    assert reach["pid"] == 4300 and json.loads(json.dumps(reach))["pid"] == 4300 and "%d" % reach["pid"] == "4300"
    key = tuple(BY["tree"])
    members = {87: [(key, "boot+100", 0, "agent")]}
    assert pr.place(reach["pid"], None, 1.0, 100, members, {}, {}) == (pr.AGENT, key, BY["depth"], BY["image"])
    assert pr.place(4300, None, 1.0, 100, members, {}, {4300: "boot+5"})[0] == pr.NOBODY   # any other reach of it
    assert pr.place(reach["pid"], None, 1.0, 100, members, {}, {4300: "boot+5"})[0] == pr.AGENT
    assert pr.place(reach["pid"], None, 1.0, 100, {}, {}, {}) == (pr.UNKNOWN, pr.REFUSED_TREE_GONE)   # a line, kept


# --- A-9: the product's own, and a record that grew old ---

def test_p135_a9_a_record_older_than_its_bound_refuses_nobody_is_said_and_a_new_one_refuses_again():
    a, k = answerer()
    a.command(["record", 30.0])
    assert opens(a, k, 4300) == pr.FAN_DENY
    k.mono_t += 30.5
    a.looked = k.mono_t
    assert opens(a, k, 4300) == pr.FAN_ALLOW and a.counts["old"] == 1 and a.counts["aged"] == 1
    k.mono_t += pr.BEAT_SECONDS
    a.once(0)
    assert said(k, "beat")[-1]["stale"] is True
    r, _, _ = refuser()
    heard(r, {"ready": None})
    r.mark("contracts", ENTRY)
    heard(r, {"marked": {"n": 1, "why": None}}, {"beat": {"stale": False}})
    assert r.state("contracts") is True
    heard(r, {"beat": {"stale": True}})
    assert r.state("contracts") == pr.RECORD_OLD and r.fell is None
    heard(r, {"beat": {"stale": False}})
    assert r.state("contracts") is True
    a.command(["record", 30.0])
    a.looked = k.mono_t
    assert opens(a, k, 4300) == pr.FAN_DENY and a.counts["aged"] == 1
    k.mono_t += 31
    a.once(0)
    assert a.counts["aged"] == 2   # known though nobody opens


def test_p135_a9_a12_the_hand_over_names_the_product_s_own_and_leaves_them_out_and_says_how_long_it_holds(tmp_path):
    f, made, _ = switched(tmp_path, [[told()] * 4], on=None)
    key = (87, "agent", "boot+100")
    mine, helper, service = os.getpid(), Lines.pid, 4242
    members = {pid: [(key, "boot+%d" % (100 + n), n, "x")] for n, pid in enumerate((87, mine, helper, service, 4300))}
    clock = [50.0]
    f.clock = lambda: clock[0]
    f.set_every(10)
    f.refusing(["contracts"], lambda: (members, {}, {}, {key: MARKED}), own=[service])
    f.round()
    assert set(pr.read_held(made[0].handed[0])[0]) == {87, 4300}
    own, aside, left = pr.read_beside(made[0].handed[0])
    assert set(own) == {mine, helper, service} and aside == {} and left == 10 * pr.RECORD_ROUNDS
    clock[0] += 25   # the watch goes round and makes no new record: the same one holds for less
    f.round()
    assert pr.read_beside(made[0].handed[1])[2] == 5
    f.record = lambda: (dict(members), {}, {}, {key: MARKED})
    f.round()
    assert pr.read_beside(made[0].handed[2])[2] == 30


def test_p135_a9_the_helper_passes_the_own_the_ones_set_aside_and_the_record_s_time_to_the_listener():
    line = pr.held_line({4300: (700, BY)}, own={5, 7}, aside={100: 100, 200: None}, left=30.0)
    assert pr.read_held(line) == ({4300: (700, BY)}, 0) and pr.read_beside(line) == ([5, 7], {100: 100, 200: None}, 30)
    assert pr.read_beside(pr.held_line({4300: (700, BY)})) is None
    for bad in ('"own": [-1]', '"own": 5', '"aside": [[1]]', '"left": "x"'):
        key = bad.partition(":")[0]
        doc = json.loads(line[len("held "):])
        doc[json.loads(key)] = json.loads("{%s}" % bad)[json.loads(key)]
        assert pr.read_held("held %s\n" % json.dumps(doc)) is None, bad
    r, proc, _ = refuser()
    heard(r, {"ready": None})
    r.hand({4300: (700, BY)}, pr.read_beside(line))
    r.look(0)
    lines = [json.loads(x) for x in proc.data.splitlines()]
    assert [x[0] for x in lines] == ["own", "aside", "hold", "record"]   # who is never refused is known first
    assert lines[0][1] == sorted({5, 7, os.getpid()}) and lines[1][1] == [[100, 100], [200, None]]
    proc.data = b""
    r.hand({4300: (700, BY)}, pr.read_beside(line))
    r.look(0)
    assert [json.loads(x)[0] for x in proc.data.splitlines()] == ["record"]   # what did not change is not said again


def test_p135_a10_readme_and_the_module_say_what_a_refusal_does_not_cover():
    readme = " ".join((ROOT.parent / "README.md").read_text(encoding="utf-8").split())
    part = readme[readme.index("## Refusing an agent's opening"):]
    part = part[:part.index(" ## ")]
    for words in ("can still be listed", "begun since the record was last handed over", "a second name", "a mapping",
                  "cannot make a handle for the listener", "running a program that lies in", "its switch OFF",
                  "NOT merged as working", "whose parent ended before", "does not know by its name"):
        assert words in part, words
    module = " ".join(pr.__doc__.split())
    assert "a process apart from the helper, in a session of its own" in module
    assert "opens no file by a name" not in module
