"""A measuring probe, never merged: what Linux's fanotify gives a root service about who opens a path.

For docs/specs/PROTECTED-PATHS.md (the layer "watched", and a first reading for "blocked", decision D-7). Run as
root on a throwaway machine. It prints what it read; it writes nothing outside a temporary folder of its own,
which it removes. Paths are printed relative to that folder, and no name of the machine is printed.
"""
import ctypes
import ctypes.util
import os
import platform
import select
import shutil
import struct
import subprocess
import sys
import tempfile
import time

libc = ctypes.CDLL(ctypes.util.find_library("c"), use_errno=True)
libc.fanotify_init.argtypes = [ctypes.c_uint, ctypes.c_uint]
libc.fanotify_mark.argtypes = [ctypes.c_int, ctypes.c_uint, ctypes.c_uint64, ctypes.c_int, ctypes.c_char_p]

FAN_ACCESS, FAN_MODIFY, FAN_CLOSE_WRITE, FAN_OPEN = 0x1, 0x2, 0x8, 0x20
FAN_MOVED_FROM, FAN_MOVED_TO, FAN_CREATE, FAN_DELETE = 0x40, 0x80, 0x100, 0x200
FAN_OPEN_PERM = 0x10000
FAN_ONDIR, FAN_EVENT_ON_CHILD = 0x40000000, 0x08000000
FAN_CLOEXEC, FAN_NONBLOCK, FAN_CLASS_NOTIF, FAN_CLASS_CONTENT = 0x1, 0x2, 0x0, 0x4
FAN_REPORT_DFID_NAME = 0xC00
FAN_MARK_ADD, FAN_MARK_FILESYSTEM = 0x1, 0x100
FAN_ALLOW, FAN_DENY = 0x1, 0x2
AT_FDCWD = -100
NAMES = ((FAN_ACCESS, "access"), (FAN_MODIFY, "modify"), (FAN_CLOSE_WRITE, "close-write"), (FAN_OPEN, "open"),
         (FAN_MOVED_FROM, "moved-from"), (FAN_MOVED_TO, "moved-to"), (FAN_CREATE, "create"), (FAN_DELETE, "delete"),
         (FAN_OPEN_PERM, "open-perm"), (FAN_ONDIR, "on-dir"))
EVENT = struct.Struct("=IBBHQii")   # event_len, vers, reserved, metadata_len, mask, fd, pid


def say(part, what, read):
    print("%s | %s | %s" % (part, what, read), flush=True)


def init(flags):
    fd = libc.fanotify_init(flags, os.O_RDONLY)
    if fd < 0:
        raise OSError(ctypes.get_errno(), os.strerror(ctypes.get_errno()))
    return fd


def mark(fd, flags, mask, path):
    if libc.fanotify_mark(fd, flags, mask, AT_FDCWD, os.fsencode(path)) != 0:
        raise OSError(ctypes.get_errno(), os.strerror(ctypes.get_errno()))


def bits(mask):
    return "+".join(name for bit, name in NAMES if mask & bit) or hex(mask)


def events(fd, seconds, base, answer=None):
    """What arrives within the seconds: (mask, pid, path relative to base or None, whether /proc/pid was there)."""
    out, end = [], time.monotonic() + seconds
    while True:
        left = end - time.monotonic()
        if left <= 0:
            return out
        ready, _, _ = select.select([fd], [], [], left)
        if not ready:
            return out
        try:
            data = os.read(fd, 65536)
        except BlockingIOError:
            continue
        at = 0
        while at + EVENT.size <= len(data):
            length, _vers, _res, _meta, mask, efd, pid = EVENT.unpack_from(data, at)
            at += length
            path, alive = None, os.path.exists("/proc/%d" % pid)
            if efd >= 0:
                try:
                    whole = os.readlink("/proc/self/fd/%d" % efd)
                    path = os.path.relpath(whole, base) if whole.startswith(base) else None
                except OSError:
                    path = "?"
                if mask & FAN_OPEN_PERM and answer is not None:
                    os.write(fd, struct.pack("=iI", efd, answer(pid)))
                os.close(efd)
            out.append((mask, pid, path, alive))


def child(code, *args, wait=True):
    process = subprocess.Popen([sys.executable, "-I", "-c", code] + list(args), stdin=subprocess.PIPE,
                               stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if wait:
        out, _ = process.communicate(timeout=20)
        return process.pid, out.decode("ascii", "replace").strip()
    return process


def told(found, pid, base_only=True):
    mine = [(bits(m), p, a) for m, q, p, a in found if q == pid]
    other = len([1 for m, q, p, a in found if q != pid and (p is not None or not base_only)])
    return "%d of the child's: %s; %d of other processes under the folder" % (
        len(mine), sorted(set("%s %s%s" % (b, p, "" if a else " (process gone when read)") for b, p, a in mine)), other)


READ = "import sys; open(sys.argv[1], 'rb').read()"
WRITE = "import sys; open(sys.argv[1], 'ab').write(b'x')"
GATED = "import sys; sys.stdin.readline()\ntry:\n    open(sys.argv[1], 'rb').read(); print('opened')\n" \
        "except OSError as e:\n    print('refused: errno %d' % e.errno)"


def main():
    say("0", "kernel", platform.release().split("-")[0])
    say("0", "the user's id", os.geteuid())
    base = os.path.realpath(tempfile.mkdtemp(prefix="raqib2-probe-"))
    try:
        os.mkdir(os.path.join(base, "sub"))
        a, b = os.path.join(base, "a.txt"), os.path.join(base, "sub", "b.txt")
        for path in (a, b):
            with open(path, "wb") as handle:
                handle.write(b"probe\n")
        kind = "?"
        with open("/proc/mounts") as mounts:
            best = ""
            for line in mounts:
                parts = line.split()
                if base.startswith(parts[1]) and len(parts[1]) >= len(best):
                    best, kind = parts[1], parts[2]
        say("0", "the folder's file system", kind)

        # A: a mark on the folder itself, with its children
        try:
            fd = init(FAN_CLASS_NOTIF | FAN_CLOEXEC | FAN_NONBLOCK)
            mark(fd, FAN_MARK_ADD, FAN_OPEN | FAN_ACCESS | FAN_MODIFY | FAN_CLOSE_WRITE | FAN_ONDIR
                 | FAN_EVENT_ON_CHILD, base)
            say("A", "a mark on the folder, with its children", "set")
            pid, _ = child(READ, a)
            say("A", "a child read a file of the folder", told(events(fd, 2, base), pid))
            pid, _ = child(READ, b)
            say("A", "a child read a file of a folder inside it", told(events(fd, 2, base), pid))
            pid, _ = child(WRITE, a)
            say("A", "a child wrote a file of the folder", told(events(fd, 2, base), pid))
            stays = child("import sys; open(sys.argv[1], 'rb').read(); print('read', flush=True); "
                          "sys.stdin.readline()", a, wait=False)
            stays.stdout.readline()
            say("A", "a child read it and was still there when the events were read",
                told(events(fd, 2, base), stays.pid))
            stays.communicate(b"go\n", timeout=10)
            cat = subprocess.Popen(["/bin/cat", a], stdout=subprocess.DEVNULL)
            cat.wait(timeout=10)
            time.sleep(1)
            say("A", "a short program read it and ended before the events were read",
                told(events(fd, 2, base), cat.pid))
            os.close(fd)
        except OSError as exc:
            say("A", "a mark on the folder", "FAILED: errno %d %s" % (exc.errno, exc.strerror))

        # B: a mark on the whole file system
        try:
            fd = init(FAN_CLASS_NOTIF | FAN_CLOEXEC | FAN_NONBLOCK)
            mark(fd, FAN_MARK_ADD | FAN_MARK_FILESYSTEM, FAN_OPEN | FAN_MODIFY | FAN_CLOSE_WRITE, base)
            say("B", "a mark on the folder's whole file system", "set")
            pid, _ = child(READ, b)
            found = events(fd, 3, base)
            say("B", "a child read a file of a folder inside it", told(found, pid))
            say("B", "events of that file system in three seconds, in all", "%d, of which %d under the folder" % (
                len(found), len([1 for m, q, p, al in found if p is not None])))
            os.close(fd)
        except OSError as exc:
            say("B", "a mark on the whole file system", "FAILED: errno %d %s" % (exc.errno, exc.strerror))

        # C: making, renaming and removing, told by name
        try:
            fd = init(FAN_CLASS_NOTIF | FAN_CLOEXEC | FAN_NONBLOCK | FAN_REPORT_DFID_NAME)
            mark(fd, FAN_MARK_ADD, FAN_CREATE | FAN_DELETE | FAN_MOVED_FROM | FAN_MOVED_TO | FAN_ONDIR
                 | FAN_EVENT_ON_CHILD, base)
            say("C", "a mark for making, renaming and removing, told by name", "set")
            pid, _ = child("import os, sys; p = sys.argv[1]; open(p + '/n', 'wb').close(); "
                           "os.rename(p + '/n', p + '/m'); os.remove(p + '/m')", base)
            found = events(fd, 2, base)
            say("C", "a child made, renamed and removed a file",
                "%d events: %s; the child's pid on %d of them" % (
                    len(found), [bits(m) for m, q, p, al in found], len([1 for m, q, p, al in found if q == pid])))
            os.close(fd)
        except OSError as exc:
            say("C", "a mark told by name", "FAILED: errno %d %s" % (exc.errno, exc.strerror))

        # D: the open asked of the service (decision D-7's mechanism, read here and not built)
        try:
            fd = init(FAN_CLASS_CONTENT | FAN_CLOEXEC | FAN_NONBLOCK)
            mark(fd, FAN_MARK_ADD, FAN_OPEN_PERM, a)
            say("D", "a mark that asks before an open of one file", "set")
            one, two = child(GATED, a, wait=False), child(GATED, a, wait=False)
            for process in (one, two):
                process.stdin.write(b"go\n")
                process.stdin.flush()
            found = events(fd, 4, base, answer=lambda pid: FAN_DENY if pid == one.pid else FAN_ALLOW)
            said = [p.communicate(timeout=10)[0].decode("ascii", "replace").strip() for p in (one, two)]
            say("D", "the first child's open, refused by the answer", said[0])
            say("D", "the second child's open, allowed by the answer", said[1])
            say("D", "the asks that came", "%d: %s" % (len(found), [bits(m) for m, q, p, al in found]))
            three = child(GATED, a, wait=False)
            three.stdin.write(b"go\n")
            three.stdin.flush()
            time.sleep(3)
            say("D", "an open nobody answered, after three seconds", "still waiting" if three.poll() is None
                else "returned by itself")
            os.close(fd)
            try:
                out = three.communicate(timeout=10)[0].decode("ascii", "replace").strip()
            except subprocess.TimeoutExpired:
                three.kill()
                out = "STILL WAITING after the service's descriptor was closed (ended by the probe)"
            say("D", "the same open, once the service's descriptor was closed", out)
        except OSError as exc:
            say("D", "a mark that asks", "FAILED: errno %d %s" % (exc.errno, exc.strerror))
    finally:
        shutil.rmtree(base, ignore_errors=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
