"""ADR-0026 (P13.1 to P13.3): what Linux gives a listener that is asked before a file is opened or read (fanotify's
permission events), measured. Not a test, never run by the gate, no part of the product: run by a person, as root, on
a machine,

    python3 tests/measure_refusal.py MEASURE [--opens N] [--times N] [--seconds S] [--stuck S] [--queue N]
                                     [--watches N] [--forks N]

MEASURE is first, refused, carries, cost, waiting, itself, bounds, unseen (ADR-0026 decision 4 (a) to (g), decision
5), or all. `first` is run before every other, with one open and one read of each case: where one that waits is not
seen to be let go when its listener ends, nothing more is run. The standard library alone; ctypes for the interface's
two calls.

The rails (decision 3), held by tests/test_measure_refusal.py. The script makes one folder of its own in the system's
temporary folder and watches folders inside it alone: the path is walked from that folder by handles, no link followed,
and the handle so reached is what is watched - a folder with what is in it, never a mount, never a file system. An event
of a process that is not one of its own children is let go at once, whatever is measured. An event of its own child is
left unanswered in `waiting` alone (and in `first`, its smallest case), for --stuck seconds and the guard's margin after
them: two seconds at most whatever is asked. In `bounds` an open is asked for only when the queue is known to be full,
and --stuck bounds it too, were it to wait; the queue filled is the script's own listener's. What a user's listeners
share - their count, the count of their watches - is not reached by the script alone (Amendment A-4): one listener at a
time, and at most a tenth of the watches the system says a user may have; where other listeners hold what is left and
one is refused, no more is asked for and the run ends (B-3). Every listening is a process of its own, the only one that
holds the listener's handle; before it begins, a guard - another process, which shares no code with the measure - holds
it by a handle of the process and ends it at its bound, and a timer of the kernel's own ends it a moment later were the
guard gone: the kernel lets every waiting open go when the handle is closed. Outside its folder it reads /proc for the
number an event carries (and its parents) and for the system's three settings of a listener, printed as read and not
measured (A-4), nothing else. At its end - and where it is asked to end, or interrupted, or the session it was run from
drops (A-2), or its terminal's quit is given, or any other signal that a program can meet (B-2) - it removes its folder
and says what it removed. Ended by the signal no program can meet, or by a fault of its own that the system ends it for,
it leaves its folder there, and no listening."""

import argparse
import collections
import contextlib
import ctypes
import errno
import json
import math
import mmap
import os
import select
import shutil
import signal
import socket
import statistics
import struct
import sys
import tempfile
import threading
import time
import traceback

try:
    import fcntl
    import termios
except ImportError:         # not a POSIX system: the script runs nothing there (linux_alone)
    fcntl = termios = None

PREFIX = "raqib2-refusal-"
LISTEN_DEFAULT, LISTEN_MOST = 20.0, 60.0    # seconds one listening may last before its guard ends it
STUCK_DEFAULT, STUCK_MOST = 1.0, 1.5        # seconds a child of the script's own is left waiting on purpose
MARGIN = 0.25                               # the guard after the stuck bound, and the kernel's timer after the guard
BY_ITSELF, BY_THE_GUARD, BY_ITS_TIMER, BY_A_FAULT = "by itself", "by the guard", "by its timer", "by a fault"

# The interface's numbers (include/uapi/linux/fanotify.h). A mount's flag and a file system's are not here.
OPENING, READING, CLOSED = 0x00010000, 0x00020000, 0x00000010   # asked before an open, before a read; told of a close
OVERFLOW, ON_CHILD = 0x00004000, 0x08000000
MARK_ADD, MARK_ONLYDIR = 0x1, 0x8
INIT_CLOEXEC, INIT_CONTENT, INIT_PIDFD = 0x1, 0x4, 0x80
ALLOW, DENY = 1, 2
META, INFO, RESPONSE = struct.Struct("=IBBHQii"), struct.Struct("=BBH"), struct.Struct("=iI")
KINDS = (("opening", OPENING), ("reading", READING))

Event = collections.namedtuple("Event", "mask handle pid process")
TO_ALL = tuple(getattr(signal, name) for name in ("SIGINT", "SIGHUP", "SIGQUIT") if hasattr(signal, name))  # A-2, B-2:
#                                        a terminal's, given to its whole group: the script alone meets them for all
ENDS = TO_ALL + tuple(getattr(signal, name) for name in (       # B-2: each other that ends a program, and can be met
    "SIGTERM", "SIGUSR1", "SIGUSR2", "SIGALRM", "SIGVTALRM", "SIGPROF", "SIGXCPU", "SIGIO", "SIGPWR", "SIGSTKFLT")
    if hasattr(signal, name)) + (
        tuple(range(signal.SIGRTMIN, signal.SIGRTMAX + 1)) if hasattr(signal, "SIGRTMIN") else ())
SETTINGS = ("max_queued_events", "max_user_groups", "max_user_marks")     # A-4: under the kernel's own /proc/sys
WATCHES_SHARE, WATCHES_UNREAD = 10, 100     # A-4: a tenth of the watches a user may have; where that is not read, few
STARTED = set()     # the processes the script started and has not taken the end of yet
WOKEN = []       # C-1: the two ends of a line that the system's own handler of a signal writes to, the moment one comes
TAKEN = {}          # B-2: the end of each it has taken, until its number is another's
OURS = []       # the script's ends of its children's lines: each child closes them, so that a line's end is seen


class Refused(Exception):
    """The rails say no."""


class Fault(Exception):
    """A measure that did not run as written: said, and nothing more is run."""


# --- the rails -------------------------------------------------------------------------------------------------------

def linux_alone():
    if not sys.platform.startswith("linux"):
        raise Refused("this is a measure of Linux's own interface, and this system is not Linux: nothing is run")


def within(seconds, most):
    if not (math.isfinite(seconds) and 0 < seconds <= most):
        raise Refused("a bound of %s seconds is not one of more than 0 and at most %s" % (seconds, most))
    return seconds


class OwnFolder:
    """The one folder the script makes, known by its path and by its identity on the disk."""

    def __init__(self):
        self.path = os.path.realpath(tempfile.mkdtemp(prefix=PREFIX))
        self.identity = self._identity(os.lstat(self.path))

    @staticmethod
    def _identity(held):
        return held.st_dev, held.st_ino

    def folder(self, *names):
        path = os.path.join(self.path, *names)
        os.makedirs(path, mode=0o700, exist_ok=True)
        return path

    def file(self, folder, name, content=b"x" * 4096):
        path = os.path.join(folder, name)
        with open(path, "wb") as handle:
            handle.write(content)
        return path

    def handle_of(self, path):
        """A handle of a folder inside this one, walked to from this one's own handle with no link followed; Refused
        where that cannot be shown. A path outside is refused before anything of it is opened."""
        linux_alone()
        if not path or os.path.realpath(path) != path or not path.startswith(self.path + os.sep):
            raise Refused("not a folder inside the script's own by its real path: not watched")
        steps = path[len(self.path) + 1:].split(os.sep)
        flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC
        at = None
        try:
            at = os.open(self.path, flags)
            if self._identity(os.fstat(at)) != self.identity:
                raise Refused("the script's own folder is not the one it made: not watched")
            for step in steps:
                deeper = os.open(step, flags, dir_fd=at)
                os.close(at)
                at = deeper
                if os.fstat(at).st_dev != self.identity[0]:
                    raise Refused("another file system inside the script's own folder: not watched")
        except OSError as failed:
            if at is not None:
                os.close(at)
            raise Refused("not a folder the script can walk to (%s): not watched" % name_of(failed)) from failed
        except Refused:
            os.close(at)
            raise
        return at

    def remove(self):
        if self._identity(os.lstat(self.path)) != self.identity:
            raise Refused("the script's own folder is not the one it made: not removed")
        folders = files = 0
        for _at, inside, held in os.walk(self.path):
            folders, files = folders + len(inside), files + len(held)
        shutil.rmtree(self.path)
        say("removed: the script's own folder, %d folders and %d files in it; still there: %s"
            % (folders, files, "yes" if os.path.lexists(self.path) else "no"))


def _call(name, *arguments):
    call = getattr(ctypes.CDLL(None, use_errno=True), name)
    call.restype = ctypes.c_int
    answer = call(*arguments)
    if answer < 0:
        number = ctypes.get_errno()
        raise OSError(number, os.strerror(number))
    return answer


def _init(flags):
    return _call("fanotify_init", ctypes.c_uint(flags), ctypes.c_uint(os.O_RDONLY | os.O_CLOEXEC))


def _mark(listener, flags, mask, handle):
    _call("fanotify_mark", ctypes.c_int(listener), ctypes.c_uint(flags), ctypes.c_uint64(mask), ctypes.c_int(handle),
          None)


def watch(own, listener, path, mask):
    """The one place a watch is begun: a folder inside the script's own, by the handle the rails walked to."""
    if not mask or mask & ~(OPENING | READING | CLOSED):
        raise Refused("a watch for other events than the measure's: not begun")
    handle = own.handle_of(path)
    try:
        _mark(listener, MARK_ADD | MARK_ONLYDIR, mask | ON_CHILD, handle)
    finally:
        os.close(handle)


def settle(event, children, act, answer):
    """The one place an event that waits is met: not of the script's own children, it is let go at once."""
    if event.pid not in children:
        answer(event, ALLOW)
        return False
    act(event)
    return True


def taken(pid):
    """The end of a process of the script's own, waited for: its status, the same one where it was taken before (B-2).
    No signal is heard between its taking and its being known as taken, so that whoever ends the script waits for no
    process that is gone; the wait itself is cut short by any."""
    if pid in TAKEN and pid not in STARTED:
        return TAKEN[pid]
    ended(pid)
    held = signal.pthread_sigmask(signal.SIG_BLOCK, ENDS)
    try:
        TAKEN[pid] = os.waitpid(pid, 0)[1]
        STARTED.discard(pid)
    finally:
        signal.pthread_sigmask(signal.SIG_SETMASK, held)
    return TAKEN[pid]


def awaited(source, seconds=None):
    """Amendment C-1: waits until `source` can be read (None: nothing is waited for), `seconds` at most: whether it can.
    A signal that comes just before a wait begins would be met only when that wait ends: the system's own handler of it
    writes to WOKEN the moment it comes, and every wait of the script waits for that too, so it ends at once and the
    signal is met."""
    until = None if seconds is None else time.monotonic() + seconds
    while True:
        left = None if until is None else max(0.0, until - time.monotonic())
        ready = select.select([each for each in (source, *WOKEN[:1]) if each is not None], [], [], left)[0]
        if source is not None and source in ready:
            return True
        if ready:           # a signal, met by now where it ends the script: this one did not
            with contextlib.suppress(BlockingIOError):
                os.read(WOKEN[0], 4096)
        elif left is not None and until <= time.monotonic():
            return False


def ended(pid):
    """Waits for the end of a process of the script's own, which is not taken by it: a signal that ends the script cuts
    this short, one that came just before it too (C-1)."""
    handle = os.pidfd_open(pid)
    try:
        awaited(handle)
    finally:
        os.close(handle)
    os.waitid(os.P_PID, pid, os.WEXITED | os.WNOWAIT)


def _fork():
    """os.fork(), what it started kept in STARTED before any signal that ends the script is heard."""
    held = signal.pthread_sigmask(signal.SIG_BLOCK, ENDS)
    try:
        pid = os.fork()
        if pid:
            STARTED.add(pid)
            TAKEN.pop(pid, None)
        return pid
    finally:
        signal.pthread_sigmask(signal.SIG_SETMASK, held)


def _forked(work, line):
    """A process of the script's own that runs `work` and never the rest of the script: (its number)."""
    sys.stdout.flush()
    pid = _fork()
    if pid:
        return pid
    code = 1
    try:
        signal.set_wakeup_fd(-1)        # C-1: what comes to it wakes no wait of the script's
        for number in ENDS:     # what is given to the whole group the script itself meets, and its children end with
            signal.signal(number, signal.SIG_IGN if number in TO_ALL else signal.SIG_DFL)               # their lines
        for ours in OURS:
            if ours is not line:
                ours.close()
        work()
        code = 0
    except ConnectionError:         # its line is gone, and the script with it or at its end: this process's end too
        code = 0
    except BaseException as failed:         # said by its kind and its line alone: no place of the machine is named
        with contextlib.suppress(Exception):
            print("a fault of a process of the script's own: %s, at line %d" % (
                said_of(failed), traceback.extract_tb(failed.__traceback__)[-1].lineno), file=sys.stderr, flush=True)
    finally:
        os._exit(code)


class Held:
    """A process held by its guard; finish() closes its line, waits for both and says what ended it."""

    def __init__(self, pid, guard, line):
        self.pid, self.guard, self.line = pid, guard, line

    def finish(self):
        self.line.close()           # B-2: closed first, so that whoever ends the script here waits for no guard's bound
        if self.line in OURS:
            OURS.remove(self.line)
        ended, guarded_by = taken(self.pid), taken(self.guard)
        code = os.waitstatus_to_exitcode(ended)
        if os.waitstatus_to_exitcode(guarded_by) == 3 and code == -signal.SIGKILL:
            return BY_THE_GUARD
        return BY_ITSELF if code == 0 else BY_ITS_TIMER if code == -signal.SIGALRM else BY_A_FAULT


def _guard(process, seconds, armed):
    """The guard's whole life: it holds the process by its handle, and ends it at the bound if it has not ended."""
    os.setsid()
    for number in TO_ALL + (signal.SIGTERM,):
        signal.signal(number, signal.SIG_IGN)
    keep, at = sorted((process, armed)), 3
    for kept in keep + [os.sysconf("SC_OPEN_MAX")]:
        os.closerange(at, kept)
        at = kept + 1
    waiting = select.poll()
    waiting.register(process, select.POLLIN)
    os.write(armed, b"a")
    os.close(armed)
    if waiting.poll(seconds * 1000):
        os._exit(0)
    signal.pidfd_send_signal(process, signal.SIGKILL)
    os._exit(3)


def guarded(work, seconds):
    """`work(line)` in a process of its own that begins once its guard is armed, and lasts `seconds` at most."""
    within(seconds, LISTEN_MOST)
    linux_alone()
    ours, theirs = socket.socketpair(socket.AF_UNIX, socket.SOCK_SEQPACKET)
    OURS.append(ours)

    def begin():
        if theirs.recv(16) != b"go":
            return
        signal.signal(signal.SIGALRM, signal.SIG_DFL)       # the kernel's own end of it, a moment after the guard's
        signal.setitimer(signal.ITIMER_REAL, seconds + MARGIN)
        work(theirs)
    pid = _forked(begin, theirs)
    theirs.close()
    process = os.pidfd_open(pid)
    seen, armed = os.pipe()
    guard = _forked(lambda: _guard(process, seconds, armed), None)
    os.close(process)
    os.close(armed)
    held = Held(pid, guard, ours)
    awaited(seen)
    is_armed = os.read(seen, 1) == b"a"
    os.close(seen)
    if not is_armed:
        held.finish()
        raise Fault("the guard was not armed: nothing was listened to")
    ours.send(b"go")
    return held


# --- the listener, in its own process --------------------------------------------------------------------------------

def events_of(data):
    at = 0
    while at + META.size <= len(data):
        length, version, _none, head, mask, handle, pid = META.unpack_from(data, at)
        if version != 3 or length < META.size:
            raise Fault("an event of a form not known (version %d)" % version)
        process, more = None, at + head
        while more + INFO.size <= at + length:
            kind, _pad, size = INFO.unpack_from(data, more)
            if kind == 4:
                process, = struct.unpack_from("=i", data, more + INFO.size)
            more += max(size, INFO.size)
        yield Event(mask, handle, pid, process)
        at += length


def look(pid):
    """What /proc says of a number: its program (the name alone), its start, its parents up to the first process."""
    said = {"program": None, "name": None, "start": None, "parents": 0, "to_the_first": False}
    with contextlib.suppress(OSError):
        said["program"] = os.path.basename(os.readlink("/proc/%d/exe" % pid))
    at = pid
    with contextlib.suppress(OSError):
        while True:
            with open("/proc/%d/stat" % at, "rb") as handle:
                before, _sep, after = handle.read().rpartition(b")")
            fields = after.split()
            if at == pid:
                said["name"], said["start"] = before.partition(b"(")[2].decode("ascii", "replace"), int(fields[19])
            at = int(fields[1])
            if at == 0:
                said["to_the_first"] = True
                break
            said["parents"] += 1
    return said


class Listener:
    """One listening. `act` is what is done with an event of a child of the script's own: allow; deny (those of
    `denied`); look (read /proc, then allow); close (the listener's handle, at the first); hold (`holding` of them, for
    `stuck` seconds, then allow); never (left to the guard)."""

    def __init__(self, own, plan, line):
        self.own, self.plan, self.line = own, plan, line
        self.handle = _init(INIT_CLOEXEC | INIT_CONTENT | (INIT_PIDFD if plan.get("pidfd") else 0))
        self.act = getattr(self, plan["act"])
        self.children = frozenset(plan["children"])
        self.waiting, self.release = [], None
        self.looked, self.took, self.process, self.reads = [], [], None, 0
        self.counts = collections.Counter()
        self.paused = False

    def tell(self, **said):
        self.line.send(json.dumps(said).encode("ascii"))

    def run(self):
        held = 0
        try:
            for path in self.plan["folders"]:
                watch(self.own, self.handle, path, self.plan["mask"])
                held += 1
        except OSError as failed:
            self.tell(listening=held, refused=name_of(failed))
            return
        self.tell(listening=held)
        while True:
            left = None if self.release is None else max(0.0, self.release - time.monotonic())
            sources = [self.line] + ([self.handle] if self.handle is not None and not self.paused else [])
            ready = select.select(sources, [], [], left)[0]
            if self.release is not None and time.monotonic() >= self.release:
                self.let_go()
            if self.handle in ready:
                for event in events_of(os.read(self.handle, 4096)):
                    self.meet(event)
            if self.line in ready:
                word = self.line.recv(65536)
                if not word:
                    return          # the script closed the line, or is gone: the process ends, and its handle with it
                self.command(json.loads(word))

    def meet(self, event):
        kind = "opening" if event.mask & OPENING else "reading" if event.mask & READING else "told"
        if event.mask & OVERFLOW:
            self.counts["overflow"] += 1
            return
        who = ("itself" if event.pid == os.getpid() else "child" if event.pid in self.children else
               "free" if event.pid in self.plan.get("free", ()) else "other")
        self.counts["%s %s" % (kind, who)] += 1
        if kind == "told":
            os.close(event.handle)
        else:
            settle(event, self.children, self.act, self.answer)

    def answer(self, event, word):
        """The answer given, the event's handle closed: what the kernel said to the answer (None: taken)."""
        said = None
        try:
            os.write(self.handle, RESPONSE.pack(event.handle, word))
        except OSError as failed:
            said = name_of(failed)
        if self.plan.get("keep") and event.pid in self.children and not self.reads:
            self.reads = os.dup(event.handle)           # the event's own handle of the file, read by `own_handle`
        os.close(event.handle)
        if event.process is not None and event.process >= 0:
            if self.process is None and event.pid in self.children:
                self.process = event.process
            else:
                os.close(event.process)
        return said

    def allow(self, event):
        self.answer(event, ALLOW)

    def deny(self, event):
        self.answer(event, DENY if event.pid in self.plan["denied"] else ALLOW)

    def look(self, event):
        begun = time.perf_counter_ns()
        said = look(event.pid)
        self.took.append(time.perf_counter_ns() - begun)
        self.answer(event, ALLOW)
        self.looked.append(said)

    def close(self, _event):
        os.close(self.handle)
        self.handle = None

    def never(self, event):
        self.waiting.append(event)

    def hold(self, event):
        if self.counts["held"] >= self.plan["holding"]:
            return self.allow(event)
        self.counts["held"] += 1
        self.waiting.append(event)
        if self.release is None:
            self.release = time.monotonic() + self.plan["stuck"]
        if len(self.waiting) == self.plan["holding"]:
            self.tell(holding=len(self.waiting))

    def let_go(self):
        said = [dict(look(event.pid), pid=event.pid, answer=self.answer(event, ALLOW)) for event in self.waiting]
        self.waiting, self.release = [], None
        self.counts["held"] = self.plan["holding"]
        self.tell(answered=said)

    def command(self, word):
        what = word["do"]
        if what == "counts":
            said, self.counts = dict(self.counts), collections.Counter()
            self.tell(counts=said)
        elif what == "looked":
            self.tell(program=sum(1 for s in self.looked if s["program"]),
                      parents=sum(1 for s in self.looked if s["to_the_first"]), events=len(self.looked),
                      depth=max([s["parents"] for s in self.looked] or [0]),
                      last=self.looked[-1] if self.looked else None, took=summary(self.took))
        elif what == "watch":
            watch(self.own, self.handle, word["folder"], word["mask"])
            self.tell(done=True)
        elif what == "gone":        # what the event's own handle of the process says of it: ended, or not
            ended = None
            if self.process is not None:
                asked = select.poll()
                asked.register(self.process, select.POLLIN)
                ended = bool(asked.poll(0))
            socket.send_fds(self.line, [json.dumps({"ended": ended}).encode("ascii")],
                            [] if self.process is None else [self.process])
            if self.process is not None:
                os.close(self.process)
                self.process = None
        elif what == "itself":      # the listener's own open and reads of a watched file, from a thread beside it
            threading.Thread(target=self.by_itself, args=(word["path"], word["times"]), daemon=True).start()
        elif what == "own_handle":
            threading.Thread(target=self.by_the_event, args=(word["times"],), daemon=True).start()
        elif what == "queued":      # how many events wait in the queue, by the bytes it says it holds: none is read
            held = fcntl.ioctl(self.handle, termios.FIONREAD, b"\0" * 4)
            self.tell(queued=struct.unpack("=i", held)[0] // META.size)
        elif what == "pause":
            self.paused = word["on"]
            self.tell(done=True)

    def by_itself(self, path, times):
        for _ in range(times):
            handle = os.open(path, os.O_RDONLY)
            os.pread(handle, 1, 0)
            os.close(handle)
        self.tell(done=times)

    def by_the_event(self, times):
        for _ in range(times):
            os.pread(self.reads, 1, 0)
        self.tell(done=times)


class Listening:
    """A listening of the script's, under its guard, for the length of a `with`; `ended` is what ended it."""

    def __init__(self, script, folders, mask, children, act="allow", seconds=None, **more):
        plan = dict(more, folders=folders, mask=mask, children=[child.pid for child in children], act=act)
        self.script, self.ended, self.counting = script, None, act != "never"
        seconds = seconds or script.bounds.seconds
        if act in ("never", "hold") and seconds > script.held:      # decision 3: who leaves a child waiting, for long
            raise Refused("a listening that leaves a child waiting for %s seconds, past %s: not begun" % (
                seconds, script.held))
        self.held = guarded(lambda line: Listener(script.own, plan, line).run(), seconds)
        try:
            self.begun = self.hear()
        except SystemExit:          # A-2: the script asked to end here: this listening first
            self.end()
            raise
        if "refused" in self.begun and not more.get("may_be_refused"):
            self.end()
            raise Fault("a watch was refused: %s" % self.begun["refused"])

    def hear(self):
        self.held.line.settimeout(LISTEN_MOST + 10)
        if not awaited(self.held.line, LISTEN_MOST + 10):
            raise TimeoutError("the listening said nothing in time")
        said = self.held.line.recv(65536)
        if not said:
            self.counting = False
            raise Fault("the listening ended before it answered: %s" % self.end())
        return json.loads(said)

    def ask(self, do, **more):
        self.held.line.send(json.dumps(dict(more, do=do)).encode("ascii"))
        return self.hear()

    def counts(self):
        said = self.ask("counts")["counts"]
        self.script.others += said.get("opening other", 0) + said.get("reading other", 0)
        return collections.Counter(said)

    def end(self):
        if self.ended is None:
            if self.counting:
                self.counting = False
                with contextlib.suppress(OSError, ValueError, Fault):
                    self.counts()
                    self.script.counted += 1
            self.ended = self.held.finish()
            self.script.ends[self.ended] += 1
        return self.ended

    def __enter__(self):
        return self

    def __exit__(self, *_failed):
        self.end()


# --- the script's own children: plain calls in the script's own folder, each when told -------------------------------

class Acts:
    """What a child does when told; each answer says `done` or the error's name, and the milliseconds it took."""

    def __init__(self, pair):
        self.pair, self.kept, self.mapped, self.spent = pair, {}, {}, collections.defaultdict(list)

    def open(self, path, keep=None, flags=os.O_RDONLY):
        handle = os.open(path, flags, 0o600)
        if keep is None:
            os.close(handle)
        else:
            self.kept[keep] = handle

    def read(self, keep):
        os.pread(self.kept[keep], 1, 0)

    def map(self, keep):
        self.mapped[keep] = mmap.mmap(self.kept[keep], 0, prot=mmap.PROT_READ)

    def read_mapped(self, keep):
        return self.mapped[keep][0]

    def make(self, path):
        with open(path, "xb") as handle:
            handle.write(b"x" * 4096)

    def folder(self, path):
        os.mkdir(path)

    def second_name(self, path, other):
        os.link(path, other)

    def move(self, path, other):
        os.rename(path, other)

    def give(self, keep):
        socket.send_fds(self.pair[0], [b"h"], [self.kept[keep]])

    def take(self, keep):
        self.kept[keep] = socket.recv_fds(self.pair[1], 1, 1)[1][0]

    def opens(self, path, times):
        said = collections.Counter()
        for _ in range(times):
            try:
                os.close(os.open(path, os.O_RDONLY))
                said["done"] += 1
            except OSError as failed:
                said[name_of(failed)] += 1
        return dict(said)

    def reads(self, path, times):
        said, handle = collections.Counter(), os.open(path, os.O_RDONLY)
        for _ in range(times):
            try:
                os.pread(handle, 1, 0)
                said["done"] += 1
            except OSError as failed:
                said[name_of(failed)] += 1
        os.close(handle)
        return dict(said)

    def timed(self, name, kind, path, times):
        spent, clock = self.spent[name], time.perf_counter_ns
        if kind == "opening":
            for _ in range(times):
                begun = clock()
                handle = os.open(path, os.O_RDONLY)
                spent.append(clock() - begun)
                os.close(handle)
            return
        handle = os.open(path, os.O_RDONLY)
        for _ in range(times):
            begun = clock()
            os.pread(handle, 4096, 0)
            spent.append(clock() - begun)
        os.close(handle)

    def summary(self, name):
        return summary(self.spent[name])

    def each_once(self, folder, times):
        for number in range(times):
            os.close(os.open(os.path.join(folder, "%d" % number), os.O_RDONLY))


class Child:
    def __init__(self, script):
        ours, theirs = socket.socketpair(socket.AF_UNIX, socket.SOCK_SEQPACKET)
        OURS.append(ours)
        self.line, self.script = ours, script
        self.pid = _forked(lambda: self.serve(theirs, Acts(script.pair)), theirs)
        theirs.close()
        script.children.append(self)

    @staticmethod
    def serve(line, acts):
        while True:
            word = line.recv(65536)
            if not word:
                return
            name, arguments = json.loads(word)
            begun = time.perf_counter_ns()
            try:
                value, told = getattr(acts, name)(*arguments), "done"
            except OSError as failed:
                value, told = None, name_of(failed)
            took = (time.perf_counter_ns() - begun) / 1e6
            line.send(json.dumps({"told": told, "value": value, "ms": took}).encode("ascii"))

    def tell(self, name, *arguments):
        self.line.send(json.dumps([name, arguments]).encode("ascii"))

    def heard(self, seconds=LISTEN_MOST + 10):
        self.line.settimeout(seconds)
        if not awaited(self.line, seconds):
            raise TimeoutError("a child said nothing in time")
        return json.loads(self.line.recv(65536))

    def do(self, name, *arguments):
        self.tell(name, *arguments)
        return self.heard()

    def must(self, name, *arguments):
        said = self.do(name, *arguments)
        if said["told"] != "done":
            raise Fault("a child's own %s was told %s" % (name, said["told"]))
        return said["value"]

    def end(self, kill=False, reap=True):
        """Ended by its line's end, or by a signal; `reap` false leaves it ended and not yet taken by its parent."""
        if kill:
            os.kill(self.pid, signal.SIGKILL)
        if self.line in OURS:
            OURS.remove(self.line)
        self.line.close()
        if reap:
            taken(self.pid)
            if self in self.script.children:
                self.script.children.remove(self)
        else:
            ended(self.pid)


# --- the words -------------------------------------------------------------------------------------------------------

def say(words):
    print(words, flush=True)


def name_of(failed):
    return errno.errorcode.get(failed.errno, "error %s" % failed.errno)


def seen(count, of):
    return "%s (%d of %d)" % ("seen" if count else "not seen", count, of)


def told(answers):
    """What was told, each word with its count, and the least and the most milliseconds it took."""
    words = collections.Counter(each["told"] for each in answers)
    return "told %s after %.1f to %.1f ms" % (", ".join("%s %d" % each for each in sorted(words.items())),
                                              min(each["ms"] for each in answers), max(each["ms"] for each in answers))


def summary(spent):
    """(the median, the ninety-ninth of a hundred - the quickest of the slowest hundredth -, the slowest, the count),
    in microseconds."""
    if not spent:
        return [0.0, 0.0, 0.0, 0]
    ordered = sorted(spent)
    return [statistics.median(ordered) / 1e3, ordered[min(len(ordered) - 1, len(ordered) * 99 // 100)] / 1e3,
            ordered[-1] / 1e3, len(ordered)]


class Script:
    """One run: its folder, its children, its bounds, and what it says at its end."""

    def __init__(self, bounds):
        self.bounds, self.children, self.ends = bounds, [], collections.Counter()
        self.others = self.counted = 0
        self.pair = socket.socketpair(socket.AF_UNIX, socket.SOCK_STREAM)
        self.held = self.bounds.stuck + MARGIN      # the whole bound of a listening that leaves a child waiting
        self.own = OwnFolder()                      # last: whatever fails before it leaves no folder

    def close(self):
        """Its children ended, its words said, its folder removed - the last whatever becomes of the others: a terminal
        that is gone takes no word, and the folder is removed all the same (A-2)."""
        try:
            lines = [child.line for child in self.children]
            for line in [line for line in OURS if line not in lines]:       # a listening not ended yet ends with its
                OURS.remove(line)                                           # line: no child of the script's waits on it
                line.close()
            for child in list(self.children):
                child.end()
            for end in self.pair:
                end.close()
            for pid in list(STARTED):       # whatever else of its own is not taken yet: it ends with its line, or by
                with contextlib.suppress(ChildProcessError):                # its guard
                    taken(pid)
            say("events of processes not the script's own, let go at once: %d (counted in %d of %d listenings)" % (
                self.others, self.counted, sum(self.ends.values())))
            say("listenings ended: %s" % ", ".join("%d %s" % (self.ends[how], how) for how in (
                BY_ITSELF, BY_THE_GUARD, BY_ITS_TIMER, BY_A_FAULT)))
        finally:
            self.own.remove()


# --- the measures ----------------------------------------------------------------------------------------------------

def one_waits(script, kind, mask, act, path, folder):
    """One open or read of one child, met by a listener that closes its handle or that never answers."""
    child = Child(script)
    with Listening(script, [folder], mask, [child], act=act, seconds=script.held) as listening:
        if kind == "reading":
            child.must("open", path, "kept")
        said = child.do("open", path) if kind == "opening" else child.do("read", "kept")
        after = child.do("open", path) if kind == "opening" else child.do("read", "kept")
        ended = listening.end()
    child.end()
    return said, after, ended


def first(script, kinds=KINDS, times=1):
    """Decision 3's own check, and (d) where the listener ends: the smallest counts, before anything else; of an open
    and of a read (A-3)."""
    folder = script.own.folder("first")
    path = script.own.file(folder, "one")
    for kind, mask in kinds:
        for act, words in (("close", "the listener closes its handle"), ("never", "the guard ends the listener")):
            runs = [one_waits(script, kind, mask, act, path, folder) for _ in range(times)]
            say("(d) %s: one waits and %s: %s; the next one, with no listener: %s (%d of each)" % (
                kind, words, told([run[0] for run in runs]), told([run[1] for run in runs]), times))
            if any(run[at]["told"] != "done" for run in runs for at in (0, 1)):
                raise Fault("a waiting child was not let go at the listener's end: nothing more is run")
            ends = {run[2] for run in runs}
            if ends != {BY_ITSELF if act == "close" else BY_THE_GUARD}:
                raise Fault("the listening ended %s: nothing more is run" % " and ".join(sorted(ends)))


def refused(script):
    """(a), and (g) beside it."""
    folder, times = script.own.folder("refused"), min(script.bounds.opens, 1000)
    path = script.own.file(folder, "one")
    for kind, mask in KINDS:
        one, other = Child(script), Child(script)
        with Listening(script, [folder], mask, [one, other], act="deny", denied=[one.pid]) as listening:
            for child, words in ((one, "refused"), (other, "allowed")):
                tally = child.must("opens" if kind == "opening" else "reads", path, times)
                say("(a) %s: a child the listener answers `%s`: %s (of %d)" % (
                    kind, words, ", ".join("told %s %d" % each for each in sorted(tally.items())), times))
            counts = listening.counts()
            say("(a) %s: events of the two children: %d" % (kind, counts["%s child" % kind]))
        one.end()
        other.end()
    one, times = Child(script), script.bounds.times
    news = [os.path.join(folder, "new-%d" % number) for number in range(times)]
    content = bytes(range(256)) * 16
    whole, emptied, kept = script.own.file(folder, "whole", content), [], 0
    with Listening(script, [folder], OPENING, [one], act="deny", denied=[one.pid], free=[os.getpid()]):
        for _ in range(times):
            emptied.append(one.do("open", whole, None, os.O_WRONLY | os.O_TRUNC))
            with open(whole, "rb") as handle:       # by the script itself, whose opening is let go
                kept += handle.read() == content
        made = [one.do("open", new, None, os.O_WRONLY | os.O_CREAT | os.O_EXCL) for new in news]
    say("(a) opening: an open for writing that would empty the file, refused: %s; the file's content, read whole after "
        "each, is as it was: %s" % (told(emptied), seen(kept, times)))
    say("(a) opening: an open that would make a new file, refused: %s; the new file is there all the same, empty: %s"
        % (told(made), seen(sum(os.path.exists(new) and os.path.getsize(new) == 0 for new in news), times)))
    one.end()


def carries(script):
    """(b), and (g) beside it."""
    folder, opens, times = script.own.folder("carries"), min(script.bounds.opens, 1000), script.bounds.times
    path = script.own.file(folder, "one")
    for kind, mask in KINDS:
        children = [Child(script) for _ in range(times)]
        act, tally, first_of = "opens" if kind == "opening" else "reads", collections.Counter(), None
        with Listening(script, [folder], mask, children, act="look", pidfd=True) as listening:
            for number, one in enumerate(children):
                one.must(act, path, opens if number == 0 else 1)
                counts, looked = listening.counts(), listening.ask("looked")
                if number == 0:
                    say("(b) %s: events that carry the child's own process number: %d of %d; read before the answer "
                        "was given: its program %d of %d, its parents up to the first process %d of %d (%d parents)"
                        % (kind, counts["%s child" % kind], opens, looked["program"], looked["events"],
                           looked["parents"], looked["events"], looked["depth"]))
                    say("(b) %s: that reading of /proc took: median %.1f us, slowest hundredth from %.1f us (%d events)"
                        % ((kind,) + tuple(looked["took"][index] for index in (0, 1, 3))))
                start = looked["last"]["start"]
                one.end(kill=True, reap=False)
                ended = look(one.pid)
                taken(one.pid)
                script.children.remove(one)
                gone = look(one.pid)
                listening.held.line.send(json.dumps({"do": "gone"}).encode("ascii"))
                awaited(listening.held.line, LISTEN_MOST + 10)
                said, handles, _flags, _from = socket.recv_fds(listening.held.line, 65536, 1)
                tally.update({"ended program": bool(ended["program"]), "ended name": bool(ended["name"]),
                              "ended start": ended["start"] == start, "gone program": bool(gone["program"]),
                              "gone name": bool(gone["name"]), "gone start": gone["start"] is not None,
                              "handle": len(handles), "says": bool(json.loads(said)["ended"])})
                if number == 0:
                    first_of = one.pid, start, handles
                else:
                    for handle in handles:
                        os.close(handle)
        for state, words in (("ended", "the opener ended, its parent not yet told"), ("gone", "the opener gone")):
            say("(b) %s: %s: its program %s, its name %s, its start %s" % ((kind, words) + tuple(
                seen(tally["%s %s" % (state, what)], times) for what in ("program", "name", "start"))))
        say("(b) %s: a handle of the process came with the event: %s; it says that the opener ended: %s" % (
            kind, seen(tally["handle"], times), seen(tally["says"], times)))
        if kind == "opening":
            given_again(script, *first_of)
        for handle in first_of[2]:
            os.close(handle)


def given_again(script, number, start, handles):
    """The opener's number given to another child of the script's own, one short child after another; no listener."""
    waits, ends = os.pipe()
    try:
        for count in range(1, script.bounds.forks + 1):
            pid = _fork()
            if pid == 0:
                if os.getpid() == number:
                    os.close(ends)
                    os.read(waits, 1)
                os._exit(0)
            if pid == number:
                break
            taken(pid)
        else:
            say("(b) the opener's number was not given again in %d children: what is read then is NOT measured here"
                % script.bounds.forks)
            return
        again, still = look(number), select.poll()
        for handle in handles:
            still.register(handle, select.POLLIN)
        says = bool(handles and still.poll(0))
    finally:                    # the child that was given it ends with this, however this ends
        os.close(waits)
        os.close(ends)
    taken(number)
    say("(b) the opener's number given to another child, after %d made: a program is read under the number: %s; its "
        "start is another than the opener's: %s; the event's handle of the process still says ended: %s" % (
            count, seen(bool(again["program"]), 1), seen(again["start"] not in (None, start), 1), seen(says, 1)))


def cost(script):
    """(c), and (g) beside it: the arrangements in turn, round by round, so that a drift of the machine falls on all."""
    folder, beside = script.own.folder("cost"), script.own.folder("beside")
    path, other, rounds = script.own.file(folder, "one"), script.own.file(beside, "one"), 5
    times = max(1, script.bounds.opens // rounds)
    ways = (("no listener", None, path), ("a listener that allows at once", "allow", path),
            ("a listener that reads the program and its parents, then allows", "look", path),
            ("the same listener, the file in a folder beside, not watched", "allow", other))
    for kind, mask in KINDS:
        one, asked = Child(script), collections.Counter()
        one.must("timed", "warm", kind, path, min(1000, times))
        for _ in range(rounds):
            for words, act, at in ways:
                if act is None:
                    one.must("timed", words, kind, at, times)
                    continue
                with Listening(script, [folder], mask, [one], act=act) as listening:
                    one.must("timed", words, kind, at, times)
                    asked[words] += listening.counts()["%s child" % kind]
        for words, _act, _at in ways:
            median, hundredth, slowest, count = one.must("summary", words)
            say("(c) %s, %s: median %.1f us, slowest hundredth from %.1f us, slowest %.1f us (%d, in %d rounds; the "
                "listener was asked %d times)" % (kind, words, median, hundredth, slowest, count, rounds, asked[words]))
        one.end()


def waiting(script):
    """(d), and (g) beside it: where the listener ends, and where it is stuck for a bound and then answers."""
    times, stuck = script.bounds.times, script.bounds.stuck
    first(script, KINDS, times)
    folder = script.own.folder("waiting")
    path = script.own.file(folder, "one")
    for kind, mask in KINDS:
        stayed, taken, ended, read, late, others = [], 0, [], 0, collections.Counter(), []
        for _ in range(times):
            stays, killed, free = Child(script), Child(script), Child(script)
            with Listening(script, [folder], mask, [stays, killed], act="hold", holding=2, stuck=stuck,
                           free=[free.pid], seconds=script.held) as listening:
                if kind == "reading":
                    free.must("open", path, "kept")
                asks = ("open", path) if kind == "opening" else ("read", "kept")
                for child in (stays, killed):
                    if kind == "reading":
                        child.must("open", path, "kept")
                    child.tell(*asks)
                listening.hear()                                # both wait
                others.append(free.do(*asks))
                begun = time.monotonic()
                killed.end(kill=True)
                ended.append((time.monotonic() - begun) * 1e3)
                answered = {each["pid"]: each for each in listening.hear()["answered"]}
                stayed.append(stays.heard())
            taken += answered[stays.pid]["answer"] is None
            read += bool(answered[killed.pid]["program"])
            late[answered[killed.pid]["answer"] or "taken"] += 1
            stays.end()
            free.end()
        say("(d) %s: the listener stuck for %.2f s, then it allows: the child is %s; the listener's answer was "
            "taken: %s" % (kind, stuck, told(stayed), seen(taken, times)))
        say("(d) %s: a child that waits is ended by a signal, the listener still stuck: gone after %.1f to %.1f ms; "
            "its program read after that: %s; the listener's late answer for it: %s" % (
                kind, min(ended), max(ended), seen(read, times), ", ".join("%s %d" % each for each in late.items())))
        say("(d) %s: a process that is not one of the listener's children, meanwhile: %s" % (kind, told(others)))


def itself(script):
    """(e), and (g) beside it."""
    folder, times = script.own.folder("itself"), min(script.bounds.opens, 100)
    path = script.own.file(folder, "one")
    one = Child(script)
    with Listening(script, [folder], OPENING | READING, [one], keep=True) as listening:
        listening.ask("itself", path=path, times=times)
        counts = listening.counts()
        say("(e) the listener's own opens of a watched file come back to it: %s; its own reads: %s" % (
            seen(counts["opening itself"], times), seen(counts["reading itself"], times)))
        one.must("open", path)
        listening.counts()
        listening.ask("own_handle", times=times)
        say("(e) its reads by the handle an event brought come back to it: %s" % (
            seen(listening.counts()["reading itself"], times)))
    one.end()


def bounds(script):
    """(f): the queue filled with events nobody waits on (files closed), then one open more; and the watches held."""
    many, asked = script.own.folder("many"), script.own.folder("asked")
    path, times = script.own.file(asked, "one"), script.bounds.queue
    for number in range(times):
        script.own.file(many, "%d" % number, b"")
    one = Child(script)
    with Listening(script, [many], CLOSED, [one]) as listening:
        listening.ask("pause", on=True)
        one.must("each_once", many, times)
        queued = listening.ask("queued")["queued"]
        if queued < times:          # full: an open asked for now is known not to wait in the queue
            listening.ask("watch", folder=asked, mask=OPENING)
            answers = []
            for _ in range(script.bounds.times):
                one.tell("open", path)
                try:
                    answers.append(one.heard(script.bounds.stuck))
                except TimeoutError:
                    listening.ask("pause", on=False)
                    one.heard()
                    raise Fault("an open waited in a queue that said it was full: nothing more is run") from None
            listening.ask("pause", on=False)
            while listening.ask("queued")["queued"]:
                pass
            counts = listening.counts()
            say("(f) the queue: %d events made and none read; told of afterwards: %d, and the queue's own word that it "
                "overflowed: %s" % (times, counts["told child"], seen(counts["overflow"], 1)))
            say("(f) an open of a watched file while the queue is full: %s; the listener was asked about it: %s" % (
                told(answers), seen(counts["opening child"], len(answers))))
            answers = [one.do("open", path) for _ in answers]
            say("(f) an open after it, the queue read empty: %s; the listener was asked about it: %s" % (
                told(answers), seen(listening.counts()["opening child"], len(answers))))
        else:
            say("(f) the queue: %d events made, %d waiting: its bound was not reached, NOT measured" % (times, queued))
    one.end()
    asked = watches_most(script.bounds.watches, settings()["max_user_marks"])
    folders = [script.own.folder("watches", "%d" % number) for number in range(asked)]
    with Listening(script, folders, OPENING, [], may_be_refused=True) as listening:
        refusal = listening.begun.get("refused")
        say("(f) watches asked for by one listener: %d; held: %d; refused: %s" % (
            len(folders), listening.begun["listening"],
            "none. The bound itself is never reached here, and NOT measured" if refusal is None else
            "%s, and no more was asked for. What refused it - whether that was the bound of a user's watches is not "
            "known - is NOT measured" % refusal))
    if refusal is not None:     # B-3: what is left is what other listeners of the machine may need
        raise Fault("a watch was refused (%s): no more is asked for, and what was not run yet is NOT measured" % (
            refusal))


def unseen(script):
    """Decision 5: each state made plainly by the script's own children, and whether an event came."""
    rows = collections.OrderedDict()
    for number in range(script.bounds.times):
        for words, what, came in one_unseen(script, "unseen-%d" % number):
            rows.setdefault(words, collections.OrderedDict()).setdefault(what, []).append(came)
    for words, acts in rows.items():
        say("(5) %s: %s" % (words, "; ".join("%s %s" % (what, seen(sum(came), len(came)))
                                             for what, came in acts.items())))


def one_unseen(script, name):
    """One round of decision 5: (the state, the act, whether an event of a child came of it), act by act."""
    folder, outside, later = (script.own.folder(name, each) for each in ("watched", "outside", "later"))
    one, other = Child(script), Child(script)
    for each in ("plain", "before", "second", "moved", "mapped", "given"):
        script.own.file(folder, each)
    late, rows = script.own.file(later, "late"), []

    def at(each):
        return os.path.join(folder, each)

    def away(each):
        return os.path.join(outside, each)

    def did(words, what, child, *act):
        listening.counts()
        child.must(*act)
        counts = listening.counts()
        rows.append((words, what, bool(counts["opening child"] + counts["reading child"])))

    def opened_and_read(words, path, keep):
        did(words, "its opening", one, "open", path, keep)
        did(words, "its reading", one, "read", keep)

    one.must("open", at("before"), "before")
    with Listening(script, [folder], OPENING | READING, [one, other]) as listening:
        opened_and_read("a file of the folder, by its own name", at("plain"), "plain")
        did("by a handle opened before any listening began", "its reading", one, "read", "before")
        one.must("open", late, "late")
        listening.ask("watch", folder=later, mask=OPENING | READING)
        did("by a handle opened while the listener watched another folder alone, before the watch of this one",
            "its reading", one, "read", "late")
        opened_and_read("the same file, opened anew after that watch", late, "anew")
        one.must("second_name", at("second"), away("second"))
        opened_and_read("by a second name of the file, outside the folder", away("second"), "second")
        one.must("move", at("moved"), away("moved"))
        opened_and_read("a file moved out of the folder", away("moved"), "moved")
        one.must("make", at("new"))
        opened_and_read("a file made new in the folder after the watch began", at("new"), "new")
        one.must("folder", at("deeper"))
        one.must("make", os.path.join(at("deeper"), "new"))
        opened_and_read("a file in a folder made new in it", os.path.join(at("deeper"), "new"), "deeper")
        words = "a file's content mapped in memory"
        did(words, "its opening", one, "open", at("mapped"), "mapped")
        did(words, "its mapping", one, "map", "mapped")
        did(words, "its reading in memory", one, "read_mapped", "mapped")
        words = "by a handle another program gave"
        did(words, "the giver's opening", one, "open", at("given"), "given")
        one.must("give", "given")
        did(words, "its taking", other, "take", "taken")
        did(words, "its reading by the taker", other, "read", "taken")
    one.end()
    other.end()
    return rows


MEASURES = collections.OrderedDict((
    ("refused", refused), ("carries", carries), ("cost", cost), ("waiting", waiting), ("itself", itself),
    ("bounds", bounds), ("unseen", unseen)))


def arguments(words=None):
    def seconds(most):
        def read(text):
            try:
                return within(float(text), most)
            except Refused as no:
                raise argparse.ArgumentTypeError(str(no)) from no
        return read

    def count(most):
        def read(text):
            number = int(text)
            if not 1 <= number <= most:
                raise argparse.ArgumentTypeError("%d is not from 1 to %d" % (number, most))
            return number
        return read
    parser = argparse.ArgumentParser(description="ADR-0026: the kernel's permission events on opens, measured (root)")
    parser.add_argument("measure", choices=["all", "first"] + list(MEASURES))
    parser.add_argument("--opens", type=count(100000), default=20000, help="opens of each arrangement of (c)")
    parser.add_argument("--times", type=count(20), default=5,
                        help="times each case of (a), (b), (d), (f) and decision 5 is run")
    parser.add_argument("--seconds", type=seconds(LISTEN_MOST), default=LISTEN_DEFAULT,
                        help="the bound of one listening, held by its guard (at most %d)" % LISTEN_MOST)
    parser.add_argument("--stuck", type=seconds(STUCK_MOST), default=STUCK_DEFAULT,
                        help="how long a child of the script's own is left waiting (at most %s; the guard ends "
                        "the listening %s after it)" % (STUCK_MOST, MARGIN))
    parser.add_argument("--queue", type=count(100000), default=17000, help="events made to fill the queue in (f)")
    parser.add_argument("--watches", type=count(10000), default=1000, help="watches asked for in (f)")
    parser.add_argument("--forks", type=count(100000), default=40000, help="children made in (b) for a number's return")
    return parser.parse_args(words)


def machine():
    held = os.uname()
    say("the machine: %s %s, %s; %d processors; %.1f GiB of memory; Python %s" % (
        held.sysname, held.release, held.machine, os.cpu_count(),
        os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / 2 ** 30, sys.version.split()[0]))


def settings():
    """A-4: the system's three settings that bound a listener, each as it is read (None: not there, or not read)."""
    held = {}
    for name in SETTINGS:
        held[name] = None
        with contextlib.suppress(OSError, ValueError):
            with open(os.path.join("/proc/sys/fs/fanotify", name), encoding="ascii") as handle:
                held[name] = int(handle.read())
    return held


def settings_said():
    say("the system's own settings of a listener, read and not measured: %s" % ", ".join(
        "%s %s" % (name, "not read" if value is None else value) for name, value in sorted(settings().items())))


def watches_most(asked, marks):
    """A-4: the watches the script asks for: what other listeners of the machine may need is not taken."""
    return min(asked, WATCHES_UNREAD if marks is None else max(1, marks // WATCHES_SHARE))


def met():
    """A-2, B-2: a hang-up, an interrupt, the terminal's quit, the asking to end and every other signal that a program
    can meet, met alike: the script ends by its own road, which removes its folder and says so; a second one cuts
    nothing of it short. One the person set aside (nohup) stays set aside. A process of the script's own that would hear
    it here ends at once, and removes nothing."""
    mine = os.getpid()

    def stop(number, _frame):
        if os.getpid() != mine:
            os._exit(128 + number)
        set_aside()
        raise SystemExit(128 + number)
    if not WOKEN:       # C-1: before any signal is met
        WOKEN.extend(os.pipe())
        for end in WOKEN:
            os.set_blocking(end, False)
    signal.set_wakeup_fd(WOKEN[1], warn_on_full_buffer=False)
    for number in ENDS:
        if signal.getsignal(number) is not signal.SIG_IGN:
            signal.signal(number, stop)


def set_aside():
    for number in ENDS:
        signal.signal(number, signal.SIG_IGN)
    signal.set_wakeup_fd(-1)


def main(words=None):
    chosen = arguments(words)
    try:
        linux_alone()
    except Refused as no:
        print(no, file=sys.stderr)
        return 2
    if os.geteuid() != 0:
        print("the interface answers root alone: nothing is run", file=sys.stderr)
        return 2
    script, held = None, signal.pthread_sigmask(signal.SIG_BLOCK, ENDS)     # none is heard before the folder's making
    met()                                                                   # is on the road that removes it
    machine()
    settings_said()
    say("the measure asked: %s; the bounds: %s" % (chosen.measure, ", ".join(
        "--%s %s" % each for each in sorted(vars(chosen).items()) if each[0] != "measure")))
    try:
        try:
            try:
                script = Script(chosen)
                signal.pthread_sigmask(signal.SIG_SETMASK, held)
                first(script)           # always, and alone the smallest: nothing else is run where it does not hold
                for name, measure in MEASURES.items():
                    if chosen.measure in ("all", name):
                        measure(script)
                code = 0
            except (Fault, Refused, OSError) as failed:
                say("STOPPED: %s" % said_of(failed))
                code = 1
            finally:            # B-2: met() raises once at most, and sets every signal aside as it does: raised at
                set_aside()     # any step up to here, it is met below; past here none is heard, nor cuts the end short
        except SystemExit as ended:
            say("STOPPED: by the signal %d" % (ended.code - 128))
            raise
    finally:
        if script is not None:
            script.close()
    return code


def said_of(failed):
    """A failure in words that name no place of the machine (A-6): a file's error by its name alone."""
    return "%s: %s" % (type(failed).__name__, name_of(failed) if isinstance(failed, OSError) else failed)


if __name__ == "__main__":
    sys.exit(main())
