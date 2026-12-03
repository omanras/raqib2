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
