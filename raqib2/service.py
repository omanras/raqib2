"""The endpoint's one service (ADR-0005 decisions 1 and 2, Amendment A-3, A-4, A-8): `raqib2 agent service --home
DIR`, a supervisor, the standard library alone.

It runs the engine's own host watch as its child - the engine's own command, `python -I -B -m raqib watch --host
--no-page --no-notify`, by the interpreter it runs under (its bundle's engine is installed beside raqib2), with HOME
the folder ENGINE_DIR inside the agent's home, so that the engine writes under DIR/engine/.raqib/host/ its event
file events.jsonl (which the sender reads) and its state rounds.jsonl.watch.json (its own heartbeat, written on
every tick, as the engine documents it) - and ADR-0004's sender beside it, in the same loop. The child's
environment is HOME, PATH and LANG alone. Nothing of the engine is imported here: its heartbeat is read from its
documented file, and its version from the installed distribution's metadata.

A-3: the waits and deadlines are timed on a clock that only goes forward (mono); the wall's clock (now) is kept for
what is written. The child is looked at, and started again where due, at every tick, before every request a pass
of the sender makes, and a pass ends at a deadline of its own (PASS_MOST): a console that is slow holds back neither
the word of a death nor the engine's start again by more than one request.

A-4: alive is not well. At each look the engine's own heartbeat is read: a child that lives, past START_GRACE, and
whose heartbeat is not fresh (or is not its own) is a gap of the kind "engine silent", said once when it begins,
and is in what the endpoint cannot see for as long as it lasts. After a death the child is started again only once
its heartbeat is no longer fresh - the engine refuses a second watch of a home it holds fresh - and the service
says that it waits; the whole is one death. The wait before a start grows from WAIT_FIRST to WAIT_MOST (a minute);
a child that lived STEADY seconds begins it again at the first. Each death is a gap of the kind "engine ended",
said at once (rule 4).

A-8: at each start the engine's installed version is read; one that is not the one its bundle carried (raqib2/engine.py) is a gap of the kind "engine
version" and is in what the endpoint cannot see, in every beat. It is said, never refused: a blind endpoint is
worse than one that says.

B-1 (ADR-0005 Amendment B): what the endpoint cannot see is the engine's own word. In every pass of the sender the
service reads the holes the engine names in the files it documents under its home - its state rounds.jsonl.watch.json
(its watch's holes and its notifier's, "holes"; its blind spots, "host.blind"; and those of its notes, "host.notes",
that the engine's own words make holes - C-2: one table, NOTE_KINDS, of every kind of note the engine of engine/ can
make, each said a hole or not, held complete by a test that reads the engine's own text) and its latest round's
inventory inventory.json (that round's holes, "holes", the ones its round line counts; taken only where its round is
the state's round or a later one, and read again only when the state names another round) - importing nothing of
it, and sends them as what the endpoint cannot see. C-6: when the list must be cut, the service's own words of the
child (not running, not beating, not the engine its bundle carried) stand first, then the names an administrator gave by --blind, then
the engine's holes, the latest round's first and the watch's newest first. The list is bounded as the beat bounds it
(agent.LIST_MOST lines of agent.NAME bytes, a line past it cut and ended with "..."), its last line then saying how
many were left out (agent.LEFT_OUT); every entry not made into a line, and every note past NOTES_READ, is counted
there (C-1). A state that is not there, past its bound, not read, another process's, or (where it shows rounds were
run) with a part not of the shape read is one line (HOLES_UNREAD), as is a round whose holes cannot be read. C-5: the
service's own words, and those lines of what cannot be read, force a beat when they come or go; the engine's holes
travel in the next beat.

C-7: where an enrolled agent sends may be changed by `raqib2 agent server` while the service runs; a transport the
service made is made anew when the state's server or --ca changes.

ADR-0014 Amendment E (P4.3): a policy's protected places of this endpoint's system are handed to the engine's watch in
the same taking as its rules - the engine's file of places staged by the judging's child, put in place by the placing
(its journal), before the watch starts again; a return to the catalog writes an empty list; each beat says each place
by its label as the engine that runs says it (places_now), and the count of another system's places passed over.

ADR-0012 decisions 7 and 8 (raqib2/policy.py holds the form, the word, the judging, the placing and the record): the
sender says in every beat that it takes policies, the word held (read from the home at the start, so said from the
first beat), what the engine that runs reports off (policy_said, from its own state) and a refusal that stands; a
change of what it says forces a beat in that pass. Where the answer names another word (and no refusal of it by this
engine stands) the document is asked with the credential, bounded (fetched), held to the word and its form, and
judged by a child of the agent's own interpreter in a closed folder of the engine's home (judge_begin), looked at at
every tick and never waited for (policy_look). Accepted (policy_taken): the policy's own stop - the watch ended as at the
service's stop, never counted as a death, said as a gap of the kind "service stopped" with both words - the held file
written naming the folder being placed, the placing completed (complete_placing; completed, or the home brought
to the catalog, before any start: may_start), the record's line, the watch started again once its heartbeat is no longer fresh, its beat
the policy's. Refused (refuse): nothing taken, the held one stays, the refusal written, recorded and said. The
service is given no policy's word (ADR-0013 decision 9: no --policy on its command line). It stops nothing but its own
child and its own judging's.
Amendment C: a policy's forced beat waits for the pass's own time (C-1); before every start the held file is read
again and believed, a placing completed, and the engine's home held to what was placed - else it is brought to the
catalog as it comes and the watch started (to_catalog, C-4); a fault of the endpoint's or the road's is tried again
at growing waits and never stands (policy_fault, C-8); the record of refusals is written at most once a minute and a
minute parts two policies taken (C-6); a death found at the policy's stop is a death (C-7).

The service writes its word to its file SERVICE at least every KEEP_EVERY seconds, so that `raqib2 agent status`
can say its age and hold an old word as not known. At its own stop (SIGTERM, SIGINT or SIGHUP; on Windows the
system's Stop) and at each policy taken, the supervisor stops its child (end_child, ADR-0014 I-2): it first ASKS it to
end - a file in the watch's own home naming its process number, and on POSIX SIGTERM to that one process beside it -
and waits ASK_WAIT seconds for it to close its feeds as at a person's interrupt; only past that is it ended hard
(SIGKILL; on Windows the system's hard end, TerminateProcess, ADR-0010 C-5 now the last resort: the engine's run cut,
not closed, and what it may leave said). It says so: on its output, in its file, and in its last beat as a gap of the
kind "service stopped". It never judges, and stops nothing but its own child (D-1). Not enrolled, it runs the engine
all the same (the engine's file is the queue).

P4.5b (ADR-0015 Amendment A): the road's counts (answered, refused, busy, slow, gone, fault) travel in every beat as
counts alone (road), a caller's fault is said as a hole while the service runs, the watch leads a group of its own on
POSIX so that its helpers are ended with it at a hard end (G-4), and the loop's pause at a policy's stop is said with
its length in the gap that follows (G-5). P4.6 (ADR-0015 Amendment C, C-2): on Linux the group is looked at after
EVERY end of the watch - asked and ended, ended by itself, ended hard - and what was found and ended is said
(group_after); a road that failed for a reason other than a caller gone is tried again at each tick while its callers'
instances drain, within ROAD_DRAIN seconds (road_draining), then every notice.ROAD_AGAIN seconds as before.

ADR-0015 (P4.5), the person is told (raqib2/notice.py holds the form, the notice, the road and the app): at every
tick the engine's new findings are made into notices for their trees' people (notices_look: the policy held says what
a person is shown; the engine's own file of whose each tree is says whose) or counted - made, not made by the policy's
word, not made for no person known - and the counts alone travel in every beat (notices). The road (road_look): on
Linux a socket in notice.RUN_DIR, on Windows the pipe notice.PIPE_NAME, opened at the start and again where it could
not be or failed, every notice.ROAD_AGAIN seconds; while it is not open that is said in every beat as what the
endpoint cannot see. It answers each caller with its own notices alone (road_answer), refuses, delays and blocks
nothing of another program's, and its fault never ends the watch or the sending. A supervisor given no road (a
test's) opens none.

now(), mono() and sleep() are replaced by a test, with a child of the tests' own.
"""

import json
import math
import os
import random
import re
import signal
import subprocess
import sys
import threading
import time

from raqib2 import agent
from raqib2 import engine as carried
from raqib2 import notice
from raqib2 import policy as policies

_POPEN = subprocess.Popen   # P4.6 (C-2): a child this service made itself, in a group of its own (never a stand-in's)

ENGINE_DIR = "engine"          # the engine's home, inside the agent's home (decision 1)
SERVICE = agent.SERVICE        # what the supervisor last said of its child, for status
RECORD_MOST = 32 << 20   # ADR-0006 decision 4: the bound of the engine's record of rounds the service gives its flag
RECORD_FLAG = ("--record-most", str(RECORD_MOST))   # B-6: given only to the engine its bundle carried
ENGINE_COMMAND = ("-I", "-B", "-m", "raqib", "watch", "--host", "--no-page", "--no-notify")   # the engine's own
ENGINE_PATH = "/usr/sbin:/usr/bin:/sbin:/bin"
STATE_PARTS = (".raqib", "host", "rounds.jsonl.watch.json")   # the engine's own state, with its heartbeat
STATE_MOST = 1 << 20           # bytes of the engine's state read at most
INVENTORY_PARTS = (".raqib", "host", "inventory.json")   # B-1: the engine's latest round's inventory, with its holes
INVENTORY_MOST = 16 << 20      # bytes of the engine's inventory read at most
NOTES_READ = 1000              # B-1: the engine's notes looked at, at most, for the words it says as holes
HOLES_UNREAD = "the engine's own holes cannot be read"
ROUND_UNREAD = "the holes of the engine's round %d cannot be read: %s"
# C-2: every kind of note the engine's host watch can make (the engine of engine/), by the engine's own words (a part of its own
# text, %s and %d standing for what varies), and whether those words make it a hole. The first that a note holds
# decides; a note of no kind here is sent as a hole (said, never hidden). tests/test_engine_holes.py reads the
# engine's own text and fails where the engine can make a note this table does not hold.
NOTE_KINDS = (
    ("a tree that lives between two rounds is not seen", True),        # the first lines' hole, Linux and Windows
    ("a process that begins and ends between two rounds is heard", True),   # its words name what is not judged
    ("Linux: a tree is keyed by (pid, image", True),
    ("HOST-RHYTHM (M7.4) sees only what the rounds see", True),        # "the rule's holes"
    ("the round's inventory carries no process sample", True),
    ("the round's inventory carries no read of the Sysmon channel", True),
    ("finds no Sysmon", True),                                         # Windows: the sources fall back
    ("its read of the channel failed", True),                          # Windows: "the between-rounds hole ... stands"
    ("the between-rounds hole of the first lines is narrowed", False),  # Windows: Sysmon found
    ("the Sysmon channel: %s", True),                                  # a kind the channel does not carry
    ("rule(s) did not run on it", True),
    ("could not judge them by name", True),
    ("carry no input_meta.dest_sha256", True),
    ("tree %s, %s: rule %s %s: %s", True),                             # a rule of a tree's source not run whole
    ("hooks: not attached", True),
    ("the tracing, round %s: %s", True),                               # Windows: the bytes' tracing, a hole
    ("the tracing's stop: %s", True),
    ("the tracing: a session of a killed watch", False),
    ("dark after a live tree (note)", False),                          # "not a knock, not an alarm"
    ("left the live window", False),
    ("AGENT-DARK-LIVE of the %s footprint cleared", False),
    ("the RHYTHM streak of tree %s ended", False),
    ("hooks attached to %s for %s pid %s (--attach-hooks)", False),
    ("a Raqib hook entry writing to %s is %s", False),
    ("no event 1 from the channel for %s: left out by its configuration", False),   # "a note ..., never a hole"
    ("is withdrawn: an event 1", False),
    ("carries a time %s the time it was logged", False),
    ("the process events' helper at the stop: %s", False),            # "never a hole of the result"
    ("to the terminal %s lost since %s", False),                       # the lost words: "a note, never a hole"
    ("the record of rounds was turned over", False),                   # ADR-0006 decision 4: said, the rounds judged
    # ADR-0015 C-1 (P4.6): a note of its own, by the ruling - the reaches' rules judge the watch's own feed alone
    ("line(s) of the tree's own feed hold what the rules of a protected place's reach match", False),
    ("more trees' feeds hold line(s) that the rules of a protected place's reach would match", False),   # D-9
)


def note_pattern(words):
    """The engine's words of a kind of note as a pattern: %s any text, %d a number, the rest as it is."""
    parts = re.split(r"(%[sd%])", words)
    return re.compile("".join({"%s": ".*?", "%d": "-?[0-9]+", "%%": "%"}.get(p, re.escape(p)) for p in parts), re.S)


NOTE_PATTERNS = tuple((note_pattern(words), hole) for words, hole in NOTE_KINDS)


def note_is_hole(text):
    """C-2: whether the engine's own words make this note a hole (a note of no kind in NOTE_KINDS is one)."""
    for pattern, hole in NOTE_PATTERNS:
        if pattern.search(text):
            return hole
    return True
TICK = 1                       # seconds between two looks at the child
WAIT_FIRST, WAIT_MOST = 1, 60  # decision 1: the wait before a child is started again grows to a minute
STEADY = 300                   # seconds a child lives for its next wait to begin again at the first
HARD_END = os.name == "nt"     # ADR-0010 C-5: the child's end at a stop is the system's hard end (a test sets it)
ERRORS_NAME, ERRORS_BEFORE = "engine-errors.txt", "engine-errors.before.txt"   # D-10: the child's error stream
ERRORS_MOST = 1 << 20          # D-10: bytes of the child's error stream kept, at a start
ERRORS_FULL = "\nraqib2 agent service: the engine's error stream reached its bound of %d bytes; the rest is not kept\n"
TEMP_DIR = "tmp"               # D-10: the child's temporary folder, inside the engine's home, made closed
WHOLE = re.compile(r"[A-Za-z]:\\[^\"%*?<>|/:]*\Z")   # a whole path of a drive, as the system names its folders
PLAIN = re.compile(r"[A-Za-z0-9.;_-]{1,200}\Z")
SYSTEM_NAMES = (("SystemRoot", WHOLE), ("SystemDrive", re.compile(r"[A-Za-z]:\Z")), ("ProgramData", WHOLE),
                ("windir", WHOLE), ("ComSpec", WHOLE), ("PATHEXT", PLAIN))
STOP_WAIT = 20                 # seconds a child ended hard is waited for, to be seen ended (and on POSIX: SIGKILL's)
# ADR-0014 I-2 (P4.4b): at every stop the watch is first asked to end - by a file in its own home (the service's
# closed state) naming its process number, which it looks at every half second (the engine's host.POLL_SECONDS)
# between its ticks, and on POSIX by SIGTERM beside it - and waited for within ASK_WAIT seconds, in which it closes
# its feeds as at a person's interrupt. Only past that is it ended hard. On Windows the whole of a Stop stays inside
# the wait the service tells the system (winsvc.STOP_WAIT_HINT, 60 s): ASK_WAIT 25 + STOP_WAIT 20 + a last pass of the
# sender PASS_MOST 10 = 55 s.
ASK_NAME = "stop-asked.json"   # the engine's own name of the asking (raqib.host.STOP_ASKED_NAME; a test holds them)
ASK_WAIT = 25
WINDOWS_STATE_NAME = "protected-windows.json"   # the Windows feed's own state (raqib.winprotected.STATE_NAME)
BATCHES = 20                   # the batches of one pass of the sender
PASS_MOST = 10                 # A-3: seconds a pass of the sender lasts at most before it ends
UNENROLLED_LOOK = 10           # seconds between two looks at a home that is not enrolled
KEEP_EVERY = 5                 # A-4: the service writes its word at least this often (status reads its age)
START_GRACE = 60               # A-4: seconds a new child has to write its first heartbeat
STALE_DEFAULT = 30             # where the engine's state says no staleness of its own
ENDED, STOPPED, SILENT, VERSION = "engine ended", "service stopped", "engine silent", "engine version"
NOT_RUNNING = "the engine's watch is not running"
NOT_BEATING = "the engine's watch runs and does not beat"
WAITING = "not enrolled: the service runs the engine's watch and waits to be enrolled"
# ADR-0012 decision 7: the service says the word of the policy it holds, taken from its console; none is given to it
POLICY_GIVEN = ("the service says the word of the policy this endpoint holds, taken from its console (ADR-0012); a "
                "word is not given to it (ADR-0013 decision 9)")
FAULT_FIRST, FAULT_MOST = 30, 3600   # ADR-0012 C-8: the waits before a policy not taken for a fault is tried again
FAULTS_MOST = 16                     # E-4: the words whose fault's wait is kept, each its own
REFUSAL_EVERY = 60                 # C-6: seconds between two lines of the record of refusals, at least
TAKEN_EVERY = 60                   # C-6: seconds between two policies taken, at least
FOLDER_ANOTHER = ("brought to the catalog as it comes: NOT, for the engine's folder is not this service's own, or is "
                  "open to others - the rules in force are not the policy's: changed by another (%s)")
# ADR-0012 F-1: what a beat says while the engine's folder is not the service's own, or is open to others: in the
# words a console of 0.20.0 turns into its alarm of rules changed by another (store.changed_by_another), within the
# first 200 bytes a beat cut to its bound keeps of a refusal's reason (agent.fitted). P4.4 (ADR-0014 B-0): kept in the
# beat's refusal for such a console alone - its reading unbroken; the saying has words and a field of its own
# (NOT_POLICY, the beat's not_policy), whose opening is true, and a console of this number reads that and no copy.
NOT_POLICY = ("the rules in force are not the policy's: the engine's folder is not this service's own, or is open to "
              "others, and no policy is taken while it stands (%s)")
POLICY_STOP = ("the policy's own stop: the engine's watch was stopped at %s to take the policy %s (it held %s), the "
               "service's loop paused %d s for it - no beat, no sending and no look at notices meanwhile (P4.5b, "
               "ADR-0015 A-9, G-5) - and it is started again with it - not a death: %s")


def engine_home(home):
    return os.path.join(home, ENGINE_DIR)


def engine_temp(home):
    return os.path.join(engine_home(home), TEMP_DIR)


def windows_engine(home, code=None, executable=None, environ=None):
    """ADR-0010 C-2: on Windows, (the engine's watch's command, its environment). The bundle's own interpreter given
    the folder of our code and the word `engine` (packaging/windows/__main__.py runs the engine's own command line
    for it), with ENGINE_COMMAND's words of the watch and the record's flag; HOME and USERPROFILE the engine's home
    (Python reads USERPROFILE for a home on Windows), with the system's root and its folder where the environment
    names a whole path of a drive for it, and LANG; ADR-0015 decision 8: writing no bytecode (-B). D-10: the system's own names for its folders, each where the
    environment gives a whole path of a drive (a drive, a plain value) for it - SystemDrive, ProgramData, windir,
    ComSpec, PATHEXT - and TEMP and TMP a folder inside the engine's home, made closed by the service."""
    command = [executable or sys.executable, "-I", "-B", code or agent.CODE, "engine"] + list(
        ENGINE_COMMAND[ENGINE_COMMAND.index("watch"):]) + list(RECORD_FLAG)
    place = engine_home(home)
    env = {"HOME": place, "USERPROFILE": place, "LANG": "C.UTF-8", "TEMP": engine_temp(home),
           "TMP": engine_temp(home)}
    return command, system_names(env, environ)


def system_names(env, environ=None):
    """D-10: env with the system's own names for its folders, each where the environment gives a whole path of a
    drive (a drive, a plain value) for it, and PATH the system's folders where its root is named."""
    environ = os.environ if environ is None else environ
    for name, form in SYSTEM_NAMES:
        value = environ.get(name) or environ.get(name.upper())
        if isinstance(value, str) and form.match(value) and value.isprintable():
            env[name] = value
    if "SystemRoot" in env:
        root = env["SystemRoot"].rstrip("\\")
        env["PATH"] = "%s\\System32;%s" % (root, root)
    return env


def judging_environment(folder, environ=None, system=None):
    """ADR-0012 decision 7: the environment of a policy's judging's child - its home and its temporary place the
    judging's folder (removed with it) and LANG; on POSIX the PATH the engine's watch is given; on Windows the
    system's own names for its folders, as the watch is given them (system_names). Nothing else of the service's."""
    if (system or agent.SYSTEM) != "nt":
        return {"HOME": folder, "PATH": ENGINE_PATH, "LANG": "C.UTF-8", "TMPDIR": folder}
    return system_names({"HOME": folder, "USERPROFILE": folder, "LANG": "C.UTF-8", "TEMP": folder, "TMP": folder},
                        environ)


class WindowsJob:
    """ADR-0010 D-2: one job of the system's for the service's life - its handle kept, never closed - that ends its
    processes when the service's process ends (JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE): CreateJobObjectW,
    SetInformationJobObject (JobObjectExtendedLimitInformation), AssignProcessToJobObject on the child's handle.
    hold(child) answers None, or the fault in words; it never raises."""

    KILL_ON_CLOSE, EXTENDED = 0x2000, 9

    def __init__(self):
        self.handle, self.api = None, None

    def calls(self):
        if self.api is None:
            import ctypes
            from ctypes import wintypes

            class Basic(ctypes.Structure):
                _fields_ = [("PerProcessUserTimeLimit", ctypes.c_int64), ("PerJobUserTimeLimit", ctypes.c_int64),
                            ("LimitFlags", wintypes.DWORD), ("MinimumWorkingSetSize", ctypes.c_size_t),
                            ("MaximumWorkingSetSize", ctypes.c_size_t), ("ActiveProcessLimit", wintypes.DWORD),
                            ("Affinity", ctypes.c_size_t), ("PriorityClass", wintypes.DWORD),
                            ("SchedulingClass", wintypes.DWORD)]

            class Counters(ctypes.Structure):
                _fields_ = [(name, ctypes.c_uint64) for name in ("ReadOperationCount", "WriteOperationCount",
                                                                 "OtherOperationCount", "ReadTransferCount",
                                                                 "WriteTransferCount", "OtherTransferCount")]

            class Extended(ctypes.Structure):
                _fields_ = [("BasicLimitInformation", Basic), ("IoInfo", Counters),
                            ("ProcessMemoryLimit", ctypes.c_size_t), ("JobMemoryLimit", ctypes.c_size_t),
                            ("PeakProcessMemoryUsed", ctypes.c_size_t), ("PeakJobMemoryUsed", ctypes.c_size_t)]
            k32 = ctypes.WinDLL("kernel32", use_last_error=True)
            k32.CreateJobObjectW.restype = wintypes.HANDLE
            k32.CreateJobObjectW.argtypes = [ctypes.c_void_p, wintypes.LPCWSTR]
            k32.SetInformationJobObject.restype = wintypes.BOOL
            k32.SetInformationJobObject.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD]
            k32.AssignProcessToJobObject.restype = wintypes.BOOL
            k32.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
            k32.CloseHandle.argtypes = [wintypes.HANDLE]
            self.api = (ctypes, k32, Extended)
        return self.api

    def hold(self, child):
        try:
            ctypes, k32, extended = self.calls()
            if self.handle is None:
                handle = k32.CreateJobObjectW(None, None)
                if not handle:
                    return "CreateJobObjectW answered %d" % ctypes.get_last_error()
                info = extended()
                info.BasicLimitInformation.LimitFlags = self.KILL_ON_CLOSE
                if not k32.SetInformationJobObject(handle, self.EXTENDED, ctypes.byref(info), ctypes.sizeof(info)):
                    error = ctypes.get_last_error()
                    k32.CloseHandle(handle)   # a job that does not end its processes is no job of ours
                    return "SetInformationJobObject answered %d" % error
                self.handle = handle
            if not k32.AssignProcessToJobObject(self.handle, int(child._handle)):
                return "AssignProcessToJobObject answered %d" % ctypes.get_last_error()
            return None
        except Exception as exc:
            return "the job could not be had (%s)" % type(exc).__name__


def keep_errors(pipe, handle, most=None):
    """D-10: the child's error stream into its text file, bounded by most with its last line; read to its end."""
    most = ERRORS_MOST if most is None else most
    size, full = 0, False
    try:
        while True:
            data = pipe.read1(65536) if hasattr(pipe, "read1") else pipe.read(65536)
            if not data:
                break
            if full:
                continue
            last = (ERRORS_FULL % most).encode("ascii")
            if size + len(data) > most - len(last):
                data, full = data[:max(0, most - len(last) - size)] + last, True
            handle.write(data)
            handle.flush()
            size += len(data)
    except (OSError, ValueError):
        pass
    finally:
        for done in (pipe, handle):
            try:
                done.close()
            except (OSError, ValueError):
                pass


def engine_events(home):
    """The engine's own event file under its home: HOME/.raqib/host/events.jsonl (the watch --host's)."""
    return os.path.join(engine_home(home), ".raqib", "host", "events.jsonl")


def engine_state(home):
    """The engine's own state under its home, with its heartbeat: HOME/.raqib/host/rounds.jsonl.watch.json."""
    return os.path.join(engine_home(home), *STATE_PARTS)


def owners_path(home):
    """ADR-0015 decision 1: the engine's own file of whose each tree is: HOME/.raqib/host/owners.json."""
    return os.path.join(engine_home(home), ".raqib", "host", notice.OWNERS_NAME)


def ask_path(home):
    """ADR-0014 I-2: the asking of a stop, in the watch's own home: HOME/.raqib/host/stop-asked.json."""
    return os.path.join(engine_home(home), ".raqib", "host", ASK_NAME)


def asked_end(home, pid):
    """ADR-0014 I-2: the watch of process number pid asked to end - the asking written whole, the agent's own and
    closed, in the watch's own home (made closed where it is not there). None, or the words of why it could not be."""
    folder = os.path.dirname(ask_path(home))
    try:
        if not os.path.lexists(folder):
            os.makedirs(folder, 0o700)
        agent.write_private(ask_path(home), json.dumps({"v": 1, "pid": int(pid)}, sort_keys=True).encode("ascii"))
    except OSError as exc:
        return "the asking could not be written (%s)" % type(exc).__name__
    return None


def ask_cleared(home):
    """ADR-0014 I-2: an asking left by an earlier run, removed before a watch starts, so that it never ends one that
    nobody asked: the words of what was removed, or None."""
    path = ask_path(home)
    if not os.path.lexists(path):
        return None
    try:
        os.remove(path)
    except OSError as exc:
        return ("an asking of a stop left by an earlier run (%s) could NOT be removed before the watch starts (%s); "
                "the watch itself does not obey one that names another process" % (path, type(exc).__name__))
    return "an asking of a stop left by an earlier run (%s) was removed before the watch starts" % path


def left_on_windows(home):
    """ADR-0014 I-2: what a watch ended hard may have left on the machine, read from the Windows feed's own state
    (its entries not taken back, its claim on the audit): words, by the places' labels alone."""
    path = os.path.join(engine_home(home), ".raqib", "host", WINDOWS_STATE_NAME)
    try:
        with open(path, "rb") as handle:
            doc = json.loads(handle.read(STATE_MOST + 1).decode("ascii"))
    except FileNotFoundError:
        return "nothing of the protected places is left on the machine by its feed's own state (none there)"
    except (OSError, ValueError, UnicodeDecodeError, RecursionError) as exc:
        return ("what it set of the protected places on the machine is not known: its feed's state could not be read "
                "(%s)" % type(exc).__name__)
    entries = doc.get("entries") if isinstance(doc, dict) else None
    labels = sorted({str(e.get("label")) for e in entries or () if isinstance(e, dict)})
    claims = ([doc.get("audit")] if isinstance(doc, dict) and doc.get("audit") else []) + list(
        (doc.get("audits_left") or []) if isinstance(doc, dict) else [])
    said = []
    if labels:
        said.append("the watch's audit entry may be left on the protected place(s) %s (the next watch takes back "
                    "those no longer named)" % ", ".join('"%s"' % label for label in labels))
    if claims:
        said.append("the audit of the file system may be left on: a watch that did not close is never undone "
                    "(ADR-0014 C-3)")
    return "; ".join(said) or "nothing of the protected places is left on the machine by its feed's own state"


def read_state(path):
    """The engine's documented state, a JSON object of a host watch: (state, None), or (None, words of why not)."""
    try:
        with open(path, "rb") as handle:
            data = handle.read(STATE_MOST + 1)
        if len(data) > STATE_MOST:   # C-1: past its bound, said as that
            return None, "the engine's state is past its bound of %d bytes" % STATE_MOST
        state = json.loads(data.decode("ascii"))
    except FileNotFoundError:
        return None, "the engine's state is not there"
    except (OSError, ValueError, UnicodeDecodeError, RecursionError) as exc:
        return None, "the engine's state cannot be read (%s)" % type(exc).__name__
    if not isinstance(state, dict) or state.get("mode") != "host":
        return None, "the engine's state is no host watch's"
    return state, None


COUNT_MOST = 10 ** 9   # P4.6b: a count the beat carries, at most


def watch_counts(home):
    """P4.6b (ADR-0015 D-8, D-13): what the watch's own state counts that the beat carries as counts alone, with no
    alarm - own_feed: C-1's lines of a tree's own feed not judged by the reaches' rules (nothing under this service,
    which attaches no hooks); asked_again: an asking of a stop found again after it was said. None where the state
    says neither."""
    state, _words = read_state(engine_state(home))
    hosted = (state or {}).get("host")
    if not isinstance(hosted, dict):
        return None
    out = {}
    for key, name in (("reach_lines_held", "own_feed"), ("stop_asked_again", "asked_again")):
        value = hosted.get(key)
        if isinstance(value, int) and not isinstance(value, bool) and value >= 0:
            out[name] = min(value, COUNT_MOST)
    return out or None


def state_pid(state):
    pid = state.get("pid")
    return pid if isinstance(pid, int) and not isinstance(pid, bool) else None


def heartbeat(path, wall):
    """The engine's own heartbeat, read from its documented state (a JSON object: mode "host", pid, heartbeat,
    finished, stale_after_seconds) at the wall's time wall: (pid, fresh, words). fresh is True only where the state
    is a host watch's, not finished, and its heartbeat is no older than the state's own staleness."""
    state, words = read_state(path)
    if state is None:
        return None, False, words
    pid = state_pid(state)
    if state.get("finished"):
        return pid, False, "the engine's state is finished"
    beat = agent.parse_written(state.get("heartbeat"))
    if beat is None:
        return pid, False, "the engine's heartbeat cannot be read"
    stale = state.get("stale_after_seconds")
    if isinstance(stale, bool) or not isinstance(stale, (int, float)) or not math.isfinite(stale) or stale <= 0:
        stale = STALE_DEFAULT
    age = wall - beat
    if age > stale:
        return pid, False, "the engine's heartbeat is %d s old (stale past %d s)" % (age, stale)
    return pid, True, "the engine's heartbeat is %d s old" % max(0, age)


def one_line(text):
    """A text as one line the beat carries: printable ASCII (a control character a space, any other a ?), its
    spaces folded, at most agent.NAME bytes (past it, cut and ended with ...); None where nothing is left."""
    if not isinstance(text, str):
        return None
    text = " ".join("".join(ch if 32 <= ord(ch) < 127 else ("?" if ord(ch) >= 127 else " ")
                            for ch in text[:agent.NAME * 8]).split())
    if not text:
        return None
    return text if len(text) <= agent.NAME else text[:agent.NAME - 3] + "..."


def said_of(entry):
    """A hole or a blind spot of the engine's state as the engine's own event of it says it: "kind: detail"."""
    if isinstance(entry, dict) and isinstance(entry.get("detail"), str):
        kind = entry.get("kind")
        return one_line("%s: %s" % (kind, entry["detail"]) if isinstance(kind, str) and kind else entry["detail"])
    return one_line(entry)


def some(entries, newest=False):
    """At most agent.LIST_MOST lines of a list of the engine's (its newest first where asked), and how many more:
    those past the bound and every entry not made into a line (C-1)."""
    entries = entries[::-1] if newest else entries
    lines = [line for line in (said_of(e) for e in entries[:agent.LIST_MOST]) if line]
    return lines, len(entries) - len(lines)


def round_holes(home, run, n):
    """B-1: the holes of the engine's round n, from its inventory (inventory.json, "holes", of the run run, taken
    only where its round is n or a later one, C-1): (lines, more, read). Where they could not be read (read False)
    the lines are the one that says so."""
    path = os.path.join(engine_home(home), *INVENTORY_PARTS)
    why, inv = None, None
    try:
        with open(path, "rb") as handle:
            data = handle.read(INVENTORY_MOST + 1)
        if len(data) > INVENTORY_MOST:
            why = "its inventory is past its bound of %d bytes" % INVENTORY_MOST
        else:
            inv = json.loads(data.decode("ascii"))
    except FileNotFoundError:
        why = "its inventory is not there"
    except (OSError, ValueError, UnicodeDecodeError, RecursionError) as exc:
        why = "its inventory cannot be read (%s)" % type(exc).__name__
    if why is None:
        at = inv.get("host_watch") if isinstance(inv, dict) else None
        if not isinstance(at, dict) or at.get("run") != run:
            why = "its inventory is not of the watch that runs"
        elif not isinstance(at.get("round"), int) or isinstance(at.get("round"), bool) or at["round"] < n:
            why = "its inventory is of round %s, before the round the state names" % at.get("round")
        elif not isinstance(inv.get("holes"), list):
            why = "its inventory holds no list of holes"
        else:
            lines, more = some(inv["holes"])
            return lines, more, True
    return [one_line(ROUND_UNREAD % (n, why))], 0, False


def engine_holes(home, pid, kept=None):
    """B-1: the holes the engine names in its documented files, of the child pid alone: (lines, more, kept).
    In order: the holes of its latest round (round_holes), its blind spots (host.blind), those of its notes its own
    words make holes (host.notes, by NOTE_KINDS), and the holes of its watch and its notifier (holes), newest first;
    each list read to agent.LIST_MOST, the rest and every entry not made into a line counted in more, and so is every
    note past NOTES_READ. kept is the latest round's holes read before, (run, round, lines, more): they are read
    again only when the state names another round. A state not read, another process's, or not of the shape read
    here is one line; so is a part of it not of that shape where the state shows rounds were run (C-1)."""
    state, words = read_state(engine_state(home))
    if state is not None and state_pid(state) != pid:
        state, words = None, "the engine's state is another process's (pid %s)" % state_pid(state)
    if state is not None and (not isinstance(state.get("holes"), list) or not isinstance(state.get("host"), dict)):
        state, words = None, "the engine's state is not of the shape read here (holes, host)"
    if state is None:
        return [one_line("%s: %s" % (HOLES_UNREAD, words))], 0, kept
    part, run = state["host"], state.get("run")
    lines, more, odd = [], 0, []
    rounds, last = part.get("rounds"), part.get("last_round")
    ran = (isinstance(rounds, int) and not isinstance(rounds, bool) and rounds > 0) or last is not None
    n = last.get("round") if isinstance(last, dict) else None
    if not isinstance(n, int) or isinstance(n, bool):
        n = None
        if ran:
            odd.append("host.last_round")
    for key in ("blind", "notes"):
        if not isinstance(part.get(key), list) and (ran or part.get(key) is not None):
            odd.append("host." + key)
    if odd:
        lines.append(one_line("%s: the engine's state is not of the shape read here (%s)" % (
            HOLES_UNREAD, ", ".join(odd))))
    if n is not None:
        if kept is None or kept[:2] != (run, n):
            got, past, read = round_holes(home, run, n)
            if read:
                kept = (run, n, got, past)
            else:
                lines += got
        if kept is not None and kept[:2] == (run, n):
            lines, more = lines + kept[2], more + kept[3]
    notes = part.get("notes") if isinstance(part.get("notes"), list) else []
    blind = part.get("blind") if isinstance(part.get("blind"), list) else []
    holes = [note for note in notes[:NOTES_READ] if not isinstance(note, str) or note_is_hole(note)]
    more += max(0, len(notes) - NOTES_READ)
    for entries in (blind, holes):
        got, past = some(entries)
        lines, more = lines + got, more + past
    got, past = some(state["holes"], newest=True)
    return lines + got, more + past, kept


def bounded(lines, more=0):
    """The beat's bound (ADR-0004 A-11): agent.LIST_MOST lines; past it the last says how many were left out."""
    if len(lines) <= agent.LIST_MOST and not more:
        return lines
    keep = lines[:agent.LIST_MOST - 1]
    return keep + [agent.LEFT_OUT % (len(lines) - len(keep) + more)]


ROAD_DRAIN = notice.CALLER_SECONDS + 5   # P4.6 (C-2): seconds a failed road is tried at each tick, while it drains
LINUX = sys.platform.startswith("linux")
GROUP_UNHELD = ("its group was NOT looked at, and nothing of it was ended: its end was learned only as it was reaped, "
                "when its number may already be another program's (ADR-0015 D-2)")
GROUP_WAIT = 5   # P4.5b (G-4): seconds the watch's own helpers are waited for, seen ended, after its hard end


def group_members(group, proc="/proc"):
    """Linux: the process numbers of the live processes of a group (field 5 of /proc/PID/stat; one ended and not yet
    reaped - its state Z - is not counted: the leader, held unreaped while its group is looked at, among them), read
    with the reading of a process the engine already makes; [] where /proc cannot be read."""
    found = []
    try:
        names = [n for n in os.listdir(proc) if n.isdigit()]
    except OSError:
        return found
    for name in names:
        try:
            with open(os.path.join(proc, name, "stat"), "rb") as handle:
                text = handle.read(4096).decode("ascii", "replace")
            fields = text[text.rindex(")") + 2:].split()
            if int(fields[2]) == group and fields[0] not in ("Z", "X", "x"):   # P4.6b: an ended one is ended
                found.append(int(name))
        except (OSError, ValueError, IndexError):
            continue
    return found


def group_ended(group, sleep=None, mono=None, proc="/proc", kill=None):
    """P4.5b (ADR-0015 A-9, G-4): after the watch's end on POSIX, its own helpers looked for in the group it led (the
    product's own children, no other program's), ended with it (SIGKILL to that group alone), and said: words. P4.6b
    (D-2): called only while the leader's number is held (Supervisor.group_after), so the group is the watch's own."""
    sleep, mono = sleep or time.sleep, mono or time.monotonic
    kill = kill or (lambda: os.killpg(group, signal.SIGKILL))
    left = group_members(group, proc)
    if not left:
        return "no helper of its own was left in its group"
    try:
        kill()
    except ProcessLookupError:
        pass
    except OSError as exc:
        return "%d helper(s) of its own left in its group could NOT be ended (%s)" % (len(left), type(exc).__name__)
    deadline = mono() + GROUP_WAIT
    while group_members(group, proc) and mono() < deadline:
        sleep(0.1)
    still = group_members(group, proc)
    return ("%d helper(s) of its own left in its group (the protected places' marks among what they hold) were ended "
            "with it%s" % (len(left), "" if not still else "; %d NOT seen ended in %d s" % (len(still), GROUP_WAIT)))


ROAD_OLDS_MOST = 8   # ADR-0016 A-11 (P4.6b G-5): the failed roads followed while they drain, at most
CODE_NOT_KNOWN = "not known"   # ADR-0016 A-11 (P4.6b G-2): the code of a watch reaped by another road


def ended_words(code):
    if code is CODE_NOT_KNOWN:
        return "ended, its code not known (it was reaped by another road than the service's own look)"
    if code is None:
        return "could not be started"
    if code < 0:
        try:
            name = signal.Signals(-code).name
        except ValueError:
            name = "signal %d" % -code
        return "was ended by %s" % name
    return "ended with code %d" % code


class Supervisor:
    """The engine's watch as a child, and the sender beside it, over one agent's home."""

    def __init__(self, home, command=None, environ=None, output=None, transport=None, now=None, sleep=None,
                 out=None, beat=agent.BEAT, policy="none", blind=(), mono=None, version=None, job=None,
                 errors=None, judge_command=None, judge_seconds=None, fetch_seconds=None, road=None):
        if policy != policies.NONE:   # ADR-0012 decision 7: the word said is the one held
            raise agent.Fault(POLICY_GIVEN)
        self.home = home
        self.command = list(command) if command else [sys.executable] + list(ENGINE_COMMAND) + list(RECORD_FLAG)
        self.environ = dict(environ) if environ is not None else {
            "HOME": engine_home(home), "PATH": ENGINE_PATH, "LANG": "C.UTF-8"}
        self.output, self.transport = output, transport
        self.now, self.sleep = now or agent.now, sleep or agent.sleep
        self.mono = mono or time.monotonic
        self.version_of = version or agent.engine_version
        self.out = out or sys.stdout
        self.beat, self.policy, self.blind = beat, policy, list(blind)
        self.child, self.started, self.started_wall, self.restart_at, self.down_since = None, None, None, None, None
        self.deaths, self.wait, self.last_end, self.unsaid, self.unsaid_dropped = 0, WAIT_FIRST, None, [], 0
        self.stopping, self.send_at, self.failures, self.sender = False, 0, 0, None
        self.blind_said, self.beating, self.not_pin, self.waiting_said = None, None, None, False
        self.kept_at, self.cut, self.round_kept = None, False, None
        self.unread_now, self.made_transport, self.where = (False, False), transport is None, None
        self.restarts = []         # the waits kept before each start again, in order (said, and read by tests)
        self.job = job if job is not None else (WindowsJob() if HARD_END else None)   # ADR-0010 D-2
        self.errors, self.unended = errors, False   # D-10: the child's error stream's file; D-2: a hard end not seen
        # ADR-0012 decisions 7, 8: the policy held (read from the home; said from the first beat), its judging, the
        # word the console last named, the policy's own stop, a placing not yet whole, what was last said of it
        self.judge_command, self.judge_seconds = judge_command, judge_seconds or policies.JUDGE_SECONDS
        self.fetch_seconds = fetch_seconds or policies.FETCH_SECONDS
        self.held, self.unbelieved, self.judging, self.answered = policies.held_default(), None, None, None
        self.policy_down, self.catalog_said, self.record_fault, self.fault = None, None, None, None
        self.force_beat, self.policy_said_last, self.off_read, self.taken_mono = False, None, (None, []), None
        self.places_read = ([], 0, 0)   # ADR-0014 E-4: the places said (the list, past its bound, of another system)
        self.refusal_line_at, self.refusals_unwritten, self.refusal_pending = None, 0, None   # C-6
        # ADR-0012 E-1: the engine's folder not the service's, said once while it stands; E-3: a line owed for a
        # placing completed, carried through a return to the catalog; E-4: the waits after a fault, each word's own
        self.folder_wrong, self.owed, self.faults, self.folder_another = None, None, {}, None
        self.folder_not_policy = None   # ADR-0014 B-0: the same saying in words of its own
        self.ask_by_signal = not HARD_END   # ADR-0014 I-2: on POSIX SIGTERM asks beside the file (a test sets it)
        # ADR-0015 (P4.5): the notices made for a tree's person, and the road the status app calls by - a folder on
        # Linux (notice.RUN_DIR), the pipe's name on Windows; None: no road is opened (a test's supervisor)
        self.maker = notice.Maker(engine_events(home), owners_path(home), now=self.now, mono=self.mono)
        self.road_where, self.road, self.road_why, self.road_at, self.road_said = road, None, None, None, False
        # P4.5b (A-4): the counts of every road this service opened (a road opened again begins its own), and the
        # kind of a caller's fault last said
        self.road_carried, self.road_fault_said = {key: 0 for key in notice.ROAD_COUNTS}, None
        self.road_old, self.road_old_at = None, None   # P4.6 (ADR-0015 C-2): a road that failed, while it drains
        self.road_olds = []   # P4.6b (D-7): roads closed, their counts taken in full once each has drained (at
        #                       most ROAD_OLDS_MOST, A-11)
        self.load_policy()

    # what it says

    def say(self, text):
        try:
            self.out.write("raqib2 agent service: %s\n" % text)
            self.out.flush()
        except (OSError, ValueError):
            pass   # a closed output loses the words alone; the file SERVICE and the beats keep them

    def word(self):
        return "stopped" if self.stopping and self.child is None else (
            "running" if self.child is not None else "not running")

    def keep(self, engine=None):
        engine = engine or self.word()
        self.kept_at = self.mono()
        record = {"engine": engine, "at": agent.written(self.now()), "deaths": self.deaths,
                  "last_end": self.last_end, "pid": self.child.pid if self.child is not None else None,
                  "since": agent.written(self.started_wall if engine == "running" else (
                      self.down_since or self.now())),
                  "beating": self.beating if engine == "running" else None, "not_pin": self.not_pin,
                  "sender": self.sender, "command": " ".join(self.command[1:])[:400]}
        try:
            agent.write_private(os.path.join(self.home, SERVICE),
                                json.dumps(record, ensure_ascii=True, sort_keys=True).encode("ascii"))
        except OSError as exc:
            self.say("its file %s could not be written (%s)" % (SERVICE, type(exc).__name__))

    def queue(self, kind, detail):
        """A gap for the sender's next pass, bounded as the agent's own gaps are; past it, counted."""
        if len(self.unsaid) < agent.GAPS_MOST:
            self.unsaid.append((kind, detail))
        else:
            self.unsaid_dropped += 1

    # the home

    def prepare(self):
        """The service's start: on Windows its code and the interpreter judged whole (ADR-0010 B-3); its home and the
        engine's made where they are not and judged - on Windows cut, and a list not read refused (B-1, B-4)."""
        agent.code_judged(say=self.say)
        for folder in (self.home, engine_home(self.home)):
            agent.home_made(folder)
        self.load_policy()
        if self.unbelieved is None:   # C-4: a held file not believed names no folder to keep: its home is brought
            for folder in policies.leftovers(engine_home(self.home), keep=self.held["placing"]):   # to the catalog
                left = policies.removed_folder(folder)   # a judging a service that ended left: ours, removed
                self.say("a judging's folder an earlier run left, %s: %s" % (folder, "removed" if left is None else
                                                                              "NOT removed (%s)" % left))
            self.record_pending()

    # ADR-0012 decisions 7, 8, Amendment C: the policy

    def load_policy(self):
        """The policy held, read from the agent's home and judged; where it cannot be believed (C-4), that is kept in
        self.unbelieved and the word said is none - the engine's home is brought to the catalog before any start."""
        try:
            self.held, self.unbelieved = policies.read_held(self.home), None
        except (agent.Fault, OSError) as exc:
            self.held, self.unbelieved = policies.held_default(), policies.cut(str(exc), agent.NAME)

    def beat_now(self):
        """The beat: the policy's setting where it holds one (inside the agent's bounds, its form's), else the
        service's own."""
        return self.held["beat"] or self.beat

    def word_held(self):
        return self.held["word"]

    def held_written(self, held):
        """The policy held written in the home; True where it was (a fault said)."""
        try:
            policies.write_held(self.home, held)
        except (OSError, ValueError, agent.Fault) as exc:
            self.say("the policy held could not be written (%s)" % exc)
            return False
        self.held, self.unbelieved = held, None
        return True

    def record_pending(self):
        """C-6: the line of the endpoint's record a placing completed is to have, written where it was not yet -
        whatever died between; a line that could not be written is written at the next chance (every look). E-3: a
        line carried through a return to the catalog (self.owed) is written first."""
        if self.owed is not None:
            try:
                policies.record(self.home, *self.owed)
            except (OSError, agent.Fault) as exc:
                self.record_fault = policies.cut("the endpoint's own record of its policies could not be written (%s): "
                                                 "it is written at the next chance" % exc, agent.NAME)
                return
            self.owed, self.record_fault = None, None
        held = self.held
        if held["recorded"] or held["placing"] is not None or held["why"] is None:
            return
        try:
            policies.record(self.home, held["taken"] or agent.written(self.now()), held["was"] or policies.NONE,
                            held["word"], True, held["why"])
        except (OSError, agent.Fault) as exc:
            self.record_fault = policies.cut("the endpoint's own record of its policies could not be written (%s): "
                                             "it is written at the next chance" % exc, agent.NAME)
            return
        if self.held_written(dict(held, recorded=True)):
            self.record_fault = None

    def recorded_refusal(self, was, word, why):
        """C-6: a refusal's line in the record of refusals - at most one a minute; those within it counted into the
        next line (or, where none comes, the latest written once the minute is past: refusals_flush)."""
        if self.refusal_line_at is not None and self.mono() - self.refusal_line_at < REFUSAL_EVERY:
            self.refusals_unwritten += 1
            self.refusal_pending = (was, word, why, agent.written(self.now()))
            return
        self.refusal_written(was, word, why, agent.written(self.now()), self.refusals_unwritten)

    def refusal_written(self, was, word, why, at, more):
        said = why
        if more:
            said = "%s; and %d refusals more since the line before, counted here and not written one by one" % (
                why, more)
        try:
            policies.record(self.home, at, was, word, False, said)
        except (OSError, agent.Fault) as exc:
            self.record_fault = policies.cut("the endpoint's own record of its policies could not be written (%s): "
                                             "it is written at the next chance" % exc, agent.NAME)
            # E-3: kept as it was given - its words, and the refusals it stands for (itself and those counted) - so
            # that the count is said once, when it is written
            self.refusal_pending, self.refusals_unwritten = (was, word, why, at), more + 1
            return
        self.refusal_line_at, self.refusals_unwritten, self.refusal_pending = self.mono(), 0, None
        if self.owed is None:   # E-3: a line owed and carried is still said until it is written
            self.record_fault = None

    def refusals_flush(self):
        """C-6: the latest refusal not yet written, written once a minute is past since the line before."""
        if self.refusal_pending is not None and (self.refusal_line_at is None or
                                                 self.mono() - self.refusal_line_at >= REFUSAL_EVERY):
            was, word, why, at = self.refusal_pending
            self.refusal_written(was, word, why, at, self.refusals_unwritten - 1)

    def policy_fault(self, word, words):
        """C-8: a fault of the endpoint's own or of the road - said as what it is, never as its engine's refusal, and
        tried again at growing waits (FAULT_FIRST doubled, at most FAULT_MOST)."""
        before = self.faults.get(word)
        count = before["count"] + 1 if before is not None else 1
        wait = min(FAULT_MOST, FAULT_FIRST * 2 ** min(count - 1, 12))
        self.fault = {"word": word, "count": count, "next": self.mono() + wait, "words": policies.cut(
            "the policy %s could not be taken now: %s; it is tried again in %d s" % (word, words, wait), agent.NAME)}
        self.faults[word] = self.fault   # E-4: each word's own wait; at most FAULTS_MOST words kept, the newest
        while len(self.faults) > FAULTS_MOST:
            self.faults.pop(next(iter(self.faults)))
        self.say(self.fault["words"])

    def to_catalog(self, word, why):
        """C-4: never half, and the agent's alone - the engine's home brought to the catalog as it comes (no overlay,
        no added rule, the folders of a placing removed), none held, and the watch then started: said in what the
        endpoint cannot see, in its record and as a refusal (one that does not stand), and the group's policy is
        taken anew as any other, after the wait of a fault (C-8). Each time it is found."""
        if self.held["placing"] is None and not self.held["recorded"] and self.held["why"] is not None:
            self.record_pending()   # E-3: a line owed for a placing completed is written now, or carried
            if not self.held["recorded"]:
                held = self.held
                self.owed = (held["taken"] or agent.written(self.now()), held["was"] or policies.NONE, held["word"],
                             True, held["why"])
        keep = os.path.basename(self.judging.folder) if self.judging is not None else None   # E-1: left running
        left, linked = policies.catalog_home(engine_home(self.home), keep=keep)
        if linked is not None:
            why = "%s; %s" % (why, linked)
            self.say(linked)
        if left is not None:
            why = "%s; NOT removed from the engine's home: %s" % (why, left)
        try:
            digest = policies.digest_of(os.path.join(engine_home(self.home), policies.RAQIB_DIR))
        except OSError:
            digest = None
        was = self.word_held()
        refused = {"policy": word, "why": policies.cut("brought to the catalog as it comes: %s" % why,
                                                       policies.WHY_MOST),
                   "at": agent.written(self.now()), "engine": str(self.version_of()), "stands": False}
        held = dict(policies.held_default(), digest=digest, refused=refused)
        if not self.held_written(held):
            self.held, self.unbelieved = held, None
        self.policy_down = None
        self.catalog_said = policies.cut("the engine's home was brought to the catalog as it comes (%s): its group's "
                                         "policy is taken anew" % why, agent.NAME)
        self.say(self.catalog_said)
        self.recorded_refusal(was, word, refused["why"])
        self.force_beat = True
        self.policy_fault(word, "its engine's home was brought to the catalog as it comes")

    def complete_placing(self):
        """Decision 7, C-4, C-10: a placing begun (the held file names its folder) completed - the staged folder and
        the engine's own judged as the agent's files are, every step not yet done made, what the engine's home then
        holds held to what was judged, the held file written with it done, the folder removed, and the record's line
        written (C-6). Where any of it fails the home is brought to the catalog as it comes (to_catalog): False."""
        folder = os.path.join(engine_home(self.home), self.held["placing"])
        target = os.path.join(engine_home(self.home), policies.RAQIB_DIR)
        try:
            policies.judged_tree(os.path.join(folder, policies.RAQIB_DIR))
            policies.judged_tree(target)
            policies.place(engine_home(self.home), folder, self.held["overlay"])
            if policies.digest_of(target) != self.held["digest"]:
                raise OSError("what the engine's home holds once placed is not what its engine judged")
            policies.write_held(self.home, dict(self.held, placing=None))
        except (OSError, ValueError, agent.Fault) as exc:
            self.to_catalog(self.word_held(), "the policy %s could not be put whole in the engine's home (%s)" % (
                self.word_held(), exc))
            return False
        self.held, self.catalog_said, self.fault, self.taken_mono = dict(self.held, placing=None), None, None, (
            self.mono())
        self.faults.pop(self.held["word"], None)
        left = policies.removed_folder(folder)
        if left is not None:
            self.say("the judging's folder %s could NOT be removed (%s)" % (folder, left))
        self.record_pending()
        return True

    def check_placed(self):
        """C-4, C-10: the engine's home held to what was put there (its digest), its files judged as the agent's
        are: found other - changed by another - its home is brought to the catalog as it comes, each time. (That it
        is an alarm of the console's own is a later server task's; until then it is said.)"""
        if self.held["digest"] is None or self.held["placing"] is not None:
            return
        target = os.path.join(engine_home(self.home), policies.RAQIB_DIR)
        try:
            policies.judged_tree(target)
            found = policies.digest_of(target)
        except (OSError, agent.Fault) as exc:
            found = "not read: %s" % exc
        if found != self.held["digest"]:
            self.to_catalog(self.word_held(), "the engine's rules in its home were found other than what was placed "
                                              "of the policy %s: changed by another (%s)" % (
                                                  self.word_held(), "its files differ" if len(found) == 64 else found))

    def folder_judged(self):
        """ADR-0012 E-1: the engine's folder (.raqib) - where it is a folder, not a link - judged as the agent's other
        files are; one not the service's, or open to others, is said once as what it is and stands - no policy is
        taken while it does, and it is not said again at every start. True where it is well (or not there)."""
        target = os.path.join(engine_home(self.home), policies.RAQIB_DIR)
        try:
            st = os.lstat(target)
        except OSError:
            st = None
        if st is None or policies.is_link(st):
            self.folder_wrong = None
            return True
        try:
            agent.judged(target, 0o755, secret=False)
        except (agent.Fault, OSError) as exc:
            words = policies.cut("no policy is taken while the engine's folder is not this service's own, or is "
                                 "open to others: %s (%s)" % (target, exc), agent.NAME)
            if words != self.folder_wrong:
                self.say(words)
                self.folder_wrong = words
                self.folder_another = policies.cut(FOLDER_ANOTHER % exc, policies.WHY_MOST)
                self.folder_not_policy = policies.cut(NOT_POLICY % exc, policies.WHY_MOST)   # ADR-0014 B-0
            return False
        self.folder_wrong = self.folder_another = self.folder_not_policy = None
        return True

    def may_start(self):
        """Decision 7, C-4: before every start of the watch - the held file read again and believed, a placing begun
        completed, the engine's home held to what was placed; where any is not, the home is brought to the catalog
        as it comes. The watch then starts, always: every rule of the catalog judging is not half a policy. E-1: an
        engine's folder not the service's is said once, and stands."""
        self.load_policy()
        if not self.folder_judged():
            return True
        if self.unbelieved is not None:
            self.to_catalog(policies.word_in(self.home), "the file of the policy held could not be believed: %s" %
                            self.unbelieved)
        elif self.held["placing"] is not None:
            self.complete_placing()
        else:
            self.check_placed()
        return True

    def off_now(self):
        """What the engine that runs reports off (policies.rules_said), from its own state: (None, []) where no
        child runs or its state is not its own yet."""
        if self.child is None:
            return None, []
        state, _words = read_state(engine_state(self.home))
        if state is None or state_pid(state) != self.child.pid:
            return None, []
        return policies.rules_said(state, self.word_held())

    def places_now(self):
        """ADR-0014 E-4: what the engine that runs says of each protected place of the policy held, of this endpoint's
        system, by its label (policies.places_said, from its own state); where no watch runs, or its state is not its
        own yet, each is NOT protected, said so. (the list, the count past its bound, the count of another system's
        places passed over)."""
        doc = None
        if self.held["document"] is not None:
            try:
                doc = json.loads(self.held["document"])
            except ValueError:
                doc = None
        mine, other = policies.places_of(doc)
        if not mine:
            return [], 0, other
        state, unread = None, None
        if self.child is None:
            unread = "the engine's watch is not running"
        else:
            state, words = read_state(engine_state(self.home))
            if state is None or state_pid(state) != self.child.pid:
                state, unread = None, "the engine's state is not the running watch's (%s)" % (
                    words if state is None else "pid %s" % state_pid(state))
        said, more = policies.places_said(state, mine, unread)
        return said, more, other

    def policy_said(self):
        """Decision 7, A-3: what a beat says of its policy beside the word: it takes policies, the rules its engine
        reports off (where read: else not said, never none), and a refusal - its engine's or its form's, which
        stands, or (C-4) its home brought to the catalog; or (F-1), judged again at each pass, the engine's folder not
        the service's own or open to others: the rules in force are not the policy's, said as rules changed by
        another for as long as it stands - and, ADR-0014 B-0 (P4.4), in words and a field of its own (not_policy), the
        refusal's copy kept for a console of 0.20.0 alone. ADR-0014 E-4: each protected place of the policy held, of
        this endpoint's system, by its label - watched, or NOT protected with the watch's own reason (places,
        places_more past the bound) - and the count of another system's places passed over (places_other)."""
        said = {"takes": True}
        if self.off_read[0] is not None:
            said["off"] = self.off_read[0]
        places, more, other = self.places_read   # ADR-0014 E-4: each place by its label, in every beat
        said["places"], said["places_other"] = list(places), other
        if more:
            said["places_more"] = more
        refused = self.held["refused"]
        if not self.folder_judged():   # ADR-0012 F-1: the rules in force are not the policy's, for as long as it stands
            refused = {"policy": self.word_held(), "why": self.folder_another}   # a console of 0.20.0 reads this
            said["not_policy"] = {"policy": self.word_held(), "why": self.folder_not_policy}   # ADR-0014 B-0: its own
        if refused is not None:
            said["refused"] = {"policy": refused["policy"], "why": refused["why"]}
        return said

    # ADR-0015 (P4.5): the person is told

    def setting_now(self):
        """Decision 2: what the policy held shows a person (the default where it says nothing, or holds none)."""
        return notice.setting_of(self.held["document"]) if self.held["document"] is not None else dict(
            notice.DEFAULT)

    def notices_look(self):
        """Decision 3: the engine's new findings made into notices for their trees' people, or counted; a fault said
        once, as a hole, never the watch's end."""
        doc = self.held["document"]
        was = self.maker.fault
        self.maker.look(self.setting_now(), notice.added_titles(doc) if doc is not None else {})
        if self.maker.fault and self.maker.fault != was:
            self.say(self.maker.fault)

    def road_answer(self, caller, request):
        """Decisions 4, 5: one request answered for its caller (the system's word of who calls), from the notices
        kept; the policy read at the answer."""
        return self.maker.answer(caller, request, self.setting_now(), {"watch": self.word()})

    def road_draining(self):
        """P4.6 (ADR-0015 C-2): True while a road that failed (for a reason other than a caller gone, which is never
        its failure) still holds its listening thread or a caller's instance - within ROAD_DRAIN seconds of its
        failure, its callers' own bound - and once more at the first tick after it has drained; then None."""
        old = self.road_old
        if old is None:
            return False
        if old.draining() and self.mono() - self.road_old_at < ROAD_DRAIN:
            return True
        self.road_old, self.road_old_at = None, None   # drained (or past its bound): tried this once more
        return True

    def road_look(self):
        """Decision 4: the road opened where it is not, or failed - at most every notice.ROAD_AGAIN seconds, and
        (P4.6, ADR-0015 C-2) at each tick while a road that failed drains its callers' instances, within their bound;
        what stands in its way said once at each change, and in every beat while it stands (rule 4)."""
        if self.road_where is None or self.stopping:
            return
        if self.road is not None and self.road.failed is None:
            return
        self.road_drained()
        if self.road is not None:   # it failed: said, closed, and opened again at once
            why, road, self.road = self.road.failed, self.road, None
            road.close()
            self.road_olds.append(road)   # D-7: its counts taken in full once it has drained
            while len(self.road_olds) > ROAD_OLDS_MOST:   # A-11 (G-5): bounded; one that did not drain is said
                kept = self.road_olds.pop(0)
                self.road_carry(kept)
                self.say("the road to the person: a road that failed did NOT drain - a caller's thread of it had not "
                         "ended - and is no longer followed (at most %d are kept while they drain); what it counted "
                         "until now is carried, and what it counts after is not" % ROAD_OLDS_MOST)
            self.road_why = why
            self.road_old, self.road_old_at = road, self.mono()   # C-2: tried at each tick while it drains
        elif self.road_at is not None and self.mono() - self.road_at < notice.ROAD_AGAIN and not (
                self.road_draining()):
            return
        self.road_at = self.mono()
        road = notice.Road(self.road_answer, folder=self.road_where, pipe=self.road_where if agent.SYSTEM == "nt"
                           else None, told=self.maker.told)   # G-4: a count let go taken away once sent
        why = road.open()
        if why is None:
            self.road, self.road_why = road, None
        else:
            self.road_why = why
        said = self.road_why
        if said != self.road_said:
            self.road_said = said
            self.say("the road to the person at the machine is open (%s)" % self.road_where if said is None else
                     "the road to the person at the machine is NOT open: %s; no notice reaches a person, and it is "
                     "tried again every %d s" % (said, notice.ROAD_AGAIN))

    def road_close(self):
        if self.road is not None:
            road, self.road = self.road, None
            road.close()
            self.road_carry(road)
        for road in self.road_olds:   # the service's stop: what each counted until now, carried
            self.road_carry(road)
        self.road_olds = []

    def road_drained(self):
        """P4.6b (ADR-0015 D-7): each closed road that has drained (no listening thread, no caller's thread) has its
        counts carried in full; until then they are read live (road_counted). Looked at each tick."""
        for road in [r for r in self.road_olds if not r.draining()]:
            self.road_olds.remove(road)
            self.road_carry(road)

    def road_carry(self, road):
        """A-4: a closed road's counts carried into the service's own."""
        for key, value in road.counted().items():
            self.road_carried[key] = self.road_carried.get(key, 0) + value

    def road_counted(self):
        """P4.5b (A-4): what the road counted since the service's start - counts alone, nothing of who called; None
        where no road is the service's to open (a test's)."""
        if self.road_where is None:
            return None
        counts = dict(self.road_carried)
        for road in ([self.road] if self.road is not None else []) + list(self.road_olds):   # D-7: live while open,
            for key, value in road.counted().items():                                      # or while it drains
                counts[key] = counts.get(key, 0) + value
        return counts

    def road_fault(self):
        """A-4: a caller's thread ended by a fault of the service's own, said as a hole while the service runs (its
        count and its last kind), and its kind said once in the output where it is new. No alarm: a count."""
        counts = self.road_counted()
        if not counts or not counts.get("fault"):
            return None
        kinds = [r.fault_kind for r in list(self.road_olds) + ([self.road] if self.road is not None else [])
                 if getattr(r, "fault_kind", None)]   # D-7: a draining road's own fault too
        kind = (kinds[-1] if kinds else None) or self.road_fault_said or "not known"
        if kind != self.road_fault_said:
            self.road_fault_said = kind
            self.say("the road to the person: a caller's thread ended by a fault of the service's own (%s)" % kind)
        return ("the road to the person: %d caller(s) ended by a fault of the service's own since its start (the last: "
                "%s)" % (counts["fault"], kind))

    def road_stands(self):
        """ADR-0021 decision 10: whether the road to the person stands now - opened, and not failed."""
        return self.road is not None and self.road.failed is None

    def collection_tell(self, entry):
        """ADR-0021 decision 9: the person told, before a line of a collection leaves - the state's fixed line for 30
        days and a notice of the same to each person the service answers, whatever the policy shows; never the case,
        the reason or who asked. False where the road does not stand: then nothing is given."""
        if not self.road_stands():
            return False
        if self.maker.collected_told(entry):   # said in the service's own lines once for a collection
            self.say("the person at the machine is told: the organisation collects this machine's watcher's lines "
                     "from %s to %s (asked at %s)" % (entry["since"], entry["until"], entry["asked"]))
        return True

    def notices_said(self):
        """Decision 7: what the beat carries of the notices - counts alone, since the service's start."""
        return self.maker.counted()

    def floor(self):
        """C-6: the policy the console names, kept waiting for a minute after the one taken before - words, or None."""
        word = self.answered
        if word is None or word == self.word_held() or self.taken_mono is None or (
                self.mono() - self.taken_mono >= TAKEN_EVERY):
            return None
        return policies.cut("the policy %s is taken no sooner than %d s after the one taken before: it waits" % (
            word, TAKEN_EVERY), agent.NAME)

    def fetched(self, a, word):
        """Decision 7: the document of word asked on the road the lines go, with the credential, within one bound of
        time and size (C-3); None where it is not had now (a fault, C-8, or the word no longer the group's), else its
        text."""
        try:
            credential = a.credential()
            if self.look():   # ADR-0005 A-3: the child looked at before the request; a death is said first
                self.cut = True
                return None
            status, got = a.send("policy", {"policy": word}, credential, most=policies.ANSWER_MOST,
                                 seconds=self.fetch_seconds)
        except agent.Withdrawn:
            self.note(agent.NOT_ENROLLED)
            return None
        except (agent.Unreachable, agent.Wait, agent.Fault) as exc:
            self.policy_fault(word, "its document could not be had (%s)" % exc)
            return None
        finally:
            try:
                a.save()
            except (OSError, agent.Fault):
                pass
        if status == 404:   # its group's word changed meanwhile: the word now in force, where said, is asked next
            named = policies.word_said(got.get("policy"))
            self.answered = named if named != word else None
            self.note("the policy %s is no longer its group's (the console names %s)" % (word, named))
            return None
        if status != 200 or got.get("word") != "policy" or got.get("policy") != word or not isinstance(
                got.get("document"), str):
            self.policy_fault(word, "the console's answer holding its document is not of its form (%d), or is past "
                                    "its bound of %d bytes" % (status, policies.ANSWER_MOST))
            return None
        return got["document"]

    def policy_begin(self, a):
        """Decision 7: where the console named a word that is not the one held - no refusal of it by this engine or
        its form standing (C-8), no fault's wait running, a minute past the policy taken before (C-6) - its document
        had (none: the empty one, with no request), held to the word (else a fault of the road's) and to its form
        (else its form's refusal, which stands), and its judging begun."""
        word = self.answered
        if word is None or self.judging is not None or self.stopping or self.held["placing"] is not None:
            return
        if not self.folder_judged():   # E-1: no policy is taken while the engine's folder is not the service's
            return
        if word == self.word_held() and self.unbelieved is None:
            if self.held["refused"] is not None and self.held_written(dict(self.held, refused=None)):
                self.force_beat = True   # its group holds what it holds again: no refusal stands
            self.catalog_said, self.fault = None, None
            self.faults.pop(word, None)
            return
        refused = self.held["refused"]
        if refused is not None and refused["stands"] and refused["policy"] == word and (
                refused["engine"] == str(self.version_of())):
            return
        fault = self.faults.get(word)   # E-4: this word's own wait
        if fault is not None and self.mono() < fault["next"]:
            return
        if self.floor() is not None:
            return
        text = policies.EMPTY if word == policies.NONE else self.fetched(a, word)
        if text is None:
            return
        why = policies.made(word, text)
        if why is not None:
            self.policy_fault(word, why)
            return
        doc, lines = policies.document_of(text)
        if doc is None:
            self.refuse(word, lines)
            return
        self.judge_begin(word, text)

    def judge_begin(self, word, text):
        """Decision 7: the judging begun in a closed folder of its own inside the engine's home, by a child of the
        agent's own interpreter (on Windows held in the service's job: C-10, one not held and not seen ended ends
        the service with a failure, as the watch's); a fault said and tried again (C-8)."""
        folder = policies.folder_new(engine_home(self.home))
        try:
            agent.home_made(folder)
            command = (self.judge_command(folder) if self.judge_command is not None else
                       policies.child_command(folder, policies.code_folders()))
            self.judging = policies.Judging(word, text, folder, command, judging_environment(folder),
                                            self.judge_seconds, self.mono, hold=self.job.hold if self.job else None
                                            ).start()
        except policies.Unended as exc:
            self.judging, self.unended = None, True
            self.say("%s: the service stops, with a failure" % exc)
            self.stop()
            return
        except (agent.Fault, OSError, ValueError) as exc:
            self.judging = None
            left = policies.removed_folder(folder)
            self.policy_fault(word, "it could not be judged (%s%s)" % (exc, "" if left is None else
                                                                       "; its folder NOT removed: %s" % left))
            return
        self.say("the policy %s: its document is judged by this endpoint's engine, in a closed folder of its home "
                 "(%s; its bound %d s)" % (word, os.path.basename(folder), self.judge_seconds))

    def policy_look(self):
        """Decision 7: the judging looked at (never waited for); its end taken, refused (its engine's: it stands) or
        a fault (tried again, C-8). C-6: the record's lines owed are written."""
        self.record_pending()
        self.refusals_flush()
        if self.judging is None:
            return
        got = self.judging.poll()
        if got is None:
            return
        judging, self.judging = self.judging, None
        if got["answer"] == "judged":
            self.policy_taken(judging, got)
            return
        left = policies.removed_folder(judging.folder)
        if left is not None:
            self.say("the judging's folder %s could NOT be removed (%s)" % (judging.folder, left))
        if got["answer"] == "refused":
            self.refuse(judging.word, got["lines"])
        else:
            self.policy_fault(judging.word, "; ".join(got["lines"]))

    def policy_taken(self, judging, got):
        """Decision 7: everything accepted - the staged folder held to what was judged (C-4, C-10); the held file
        checked to be one that can be held (C-5); the watch looked at (C-7: one found ended is a death) and the
        policy's own stop (not a death, never counted); the held file written naming the folder placed; the placing
        completed with its record's line (C-6); the watch started again once its heartbeat is no longer fresh."""
        word, text, folder = judging.word, judging.text, judging.folder
        doc = json.loads(text)
        staged = os.path.join(folder, policies.RAQIB_DIR)
        was = self.word_held()
        why = ("taken: judged by this endpoint's engine - protected places handed to its watch: %d; of another "
               "system, passed over: %d; %d applied (%s); rules off: %s; rules added: %s" % (
                   got["places"], got["other"], len(got["applied"]), "; ".join(got["applied"]) or "none",
                   ", ".join(got["off"]) or "none", ", ".join(got["added"]) or "none"))   # E-1: before what is cut
        held = {"word": word, "document": text, "beat": doc["agent"].get("beat"), "taken": agent.written(self.now()),
                "placing": os.path.basename(folder), "digest": got["digest"], "overlay": bool(doc["overlay"]),
                "refused": None, "was": was, "why": policies.cut(why, policies.WHY_MOST), "recorded": False}
        try:
            policies.judged_tree(staged)
            if policies.digest_of(staged) != got["digest"]:
                raise OSError("its folder no longer holds what its engine judged")
        except (OSError, ValueError, agent.Fault) as exc:
            policies.removed_folder(folder)
            self.policy_fault(word, str(exc))
            return
        try:
            policies.held_bytes(held)   # C-5: a document that could not be held is not taken
        except ValueError as exc:       # E-4: a property of the document - a refusal that stands for its word
            policies.removed_folder(folder)
            self.refuse(word, [str(exc)])
            return
        if self.child is not None and self.ended(self.child) is not None:   # C-7: an end found here is a death
            words = self.end_group(self.child)   # P4.6b (ADR-0015 D-1): its group looked at on this road too
            self.died(self.code_of(self.child), max(0, int(self.mono() - self.started)), "(%s)" % words if words
                      else "")
        stopped = None
        paused = self.mono()   # G-5: the loop's pause at the policy's stop, said with its length
        if self.child is not None:
            self.policy_down = word
            stopped = self.end_child()
            if self.unended:   # D-2, G-8: not seen ended - the service stops, with a failure; nothing is placed
                self.say("the policy %s is not taken: %s" % (word, stopped))
                policies.removed_folder(folder)
                self.stop()
                return
        if not self.held_written(held):
            self.policy_down = None
            if self.restart_at is None:
                self.restart_at = self.mono()
            policies.removed_folder(folder)
            self.policy_fault(word, "the policy held could not be written in the agent's home")
            return
        if stopped is not None:
            detail = POLICY_STOP % (agent.written(self.now()), word, was, max(0, round(self.mono() - paused)), stopped)
            self.queue(STOPPED, policies.cut(detail, agent.NAME * 4))
            self.say(detail)
        self.complete_placing()
        if self.restart_at is None:
            self.restart_at = self.mono()
        self.waiting_said, self.force_beat = False, True
        self.keep()

    def refuse(self, word, lines):
        """Decision 7, 8, C-8: refused by its engine or its form - nothing of that policy taken, the one held stays;
        the refusal stands for its word while this engine runs, is said in every beat, and has its line in the
        record of refusals (C-6)."""
        why = policies.cut("; ".join(lines), policies.WHY_MOST)
        refused = {"policy": word, "why": why, "at": agent.written(self.now()), "engine": str(self.version_of()),
                   "stands": True}
        if not self.held_written(dict(self.held, refused=refused)):
            self.held = dict(self.held, refused=refused)
        self.fault = None
        self.faults.pop(word, None)
        self.recorded_refusal(self.word_held(), word, "refused: %s" % why)
        self.force_beat = True
        self.say("the policy %s is refused by this endpoint, which holds %s: %s" % (word, self.word_held(), why))

    # the child

    def start(self):
        self.restart_at, self.waiting_said, self.beating = None, False, None
        stale = ask_cleared(self.home)   # ADR-0014 I-2: an asking of an earlier run never ends this watch
        if stale is not None:
            self.say(stale)
        version, command = self.version_of(), self.command
        if version != carried.VERSION:   # A-8: said at each start, never refused
            if command[-len(RECORD_FLAG):] == list(RECORD_FLAG):   # B-6: an engine not carried may not know it
                command = command[:-len(RECORD_FLAG)]
            self.not_pin = ("the engine installed is %s, not the one this endpoint's bundle carried (%s): the "
                            "endpoint watches with it all the same, its record of rounds without a bound" % (
                                version, carried.VERSION))[:agent.NAME]
            self.queue(VERSION, self.not_pin)
            self.say(self.not_pin)
        else:
            self.not_pin = None
        kept = None
        if self.errors is not None:   # D-10: the child's error stream kept, bounded, the one before kept once
            try:
                try:
                    os.replace(self.errors, os.path.join(os.path.dirname(self.errors), ERRORS_BEFORE))
                except FileNotFoundError:
                    pass
                kept = open(self.errors, "xb")
            except OSError as exc:
                self.say("the engine's error stream is not kept: %s could not be begun (%s)" % (
                    self.errors, type(exc).__name__))
        try:
            self.child = subprocess.Popen(command, env=self.environ, cwd=engine_home(self.home),
                                          stdin=subprocess.DEVNULL, stdout=self.output,
                                          stderr=subprocess.PIPE if kept is not None else self.output,
                                          close_fds=True, **({} if os.name == "nt" else {"start_new_session": True}))
            # P4.5b (ADR-0015 A-9, G-4): on POSIX the watch leads a group of its own, which its helpers are in
        except OSError as exc:
            if kept is not None:
                kept.close()
            self.child = None
            self.died(None, 0, "(%s)" % type(exc).__name__)
            return
        # P4.6 (ADR-0015 C-2): the group it leads, looked at after every end of it (group_after)
        self.group = self.child.pid if os.name != "nt" and isinstance(self.child, _POPEN) else None
        self.group_said = None
        if kept is not None:
            threading.Thread(target=keep_errors, args=(self.child.stderr, kept), name="raqib2-engine-errors",
                             daemon=True).start()
        if self.job is not None:   # ADR-0010 D-2: no child outside a job of the system's
            fault = self.job.hold(self.child)
            if fault is not None:
                child, self.child = self.child, None
                try:
                    child.kill()
                    child.wait(STOP_WAIT)
                except (OSError, subprocess.SubprocessError):
                    pass
                if child.poll() is None:   # G-8: not seen ended - said so, and the service ends with a failure
                    self.unended = True
                    self.died(None, 0, "(it could not be held in a job of the system's that ends it with the service: "
                                       "%s; it was NOT seen ended in %d s: the service stops, with a failure)" % (
                                           fault, STOP_WAIT))
                    self.stop()
                    return
                self.died(None, 0, "(it could not be held in a job of the system's that ends it with the service: "
                                   "%s; it was seen ended)" % fault)
                return
        self.started, self.started_wall, self.down_since = self.mono(), self.now(), None
        self.say("the engine's watch started (pid %d): %s" % (self.child.pid, " ".join(command[1:])))
        if self.policy_down is not None:   # ADR-0012 decision 7: the policy's own stop ends
            self.say("the engine's watch is started again with the policy %s" % self.word_held())
            self.policy_down = None
        self.keep("running")

    def died(self, code, lived, more=""):
        """Rule 4: a death is a gap, said at once. ADR-0012 C-7: what stands after it is the death, not a policy's
        stop."""
        self.deaths += 1
        self.policy_down = None
        if lived >= STEADY:
            self.wait = WAIT_FIRST
        wait = self.wait
        self.wait = min(WAIT_MOST, self.wait * 2)
        self.restart_at, self.down_since, self.child, self.beating = self.mono() + wait, self.now(), None, None
        self.restarts.append(wait)
        self.last_end = ("the engine's watch %s%s at %s, after %d s; it is started again in %d s, once its own "
                         "heartbeat is no longer fresh (its end %d under this service)" % (
                             ended_words(code), " " + more if more else "", agent.written(self.now()), lived, wait,
                             self.deaths))
        self.queue(ENDED, self.last_end)
        self.say(self.last_end)
        self.keep("not running")

    def judge_beat(self):
        """A-4: the live child's own heartbeat; True where it is found silent now."""
        pid, fresh, words = heartbeat(engine_state(self.home), self.now())
        if fresh and pid == self.child.pid:
            if self.beating is False:
                self.say("the engine's watch (pid %d) beats again: %s" % (pid, words))
            if self.beating is not True:
                self.beating = True
                self.keep("running")
            return False
        if self.mono() - self.started < START_GRACE or self.beating is False:
            return False
        self.beating = False
        detail = ("the engine's watch (pid %d) runs and does not beat since %s: %s" % (
            self.child.pid, agent.written(self.now()), words if pid in (None, self.child.pid) else
            "the engine's state is another process's (pid %s)" % pid))[:agent.NAME * 4]
        self.queue(SILENT, detail)
        self.say(detail)
        self.keep("running")
        return True

    def look(self):
        """One look at the child: True where a death or a silence was found now (A-3, A-4)."""
        found = False
        if self.child is not None:
            code = self.ended(self.child)
            if code is not None:
                words = self.end_group(self.child)   # P4.6 (C-2): after an end of its own too
                self.died(code, max(0, int(self.mono() - self.started)), "(%s)" % words if words else "")
                found = True
            else:
                found = self.judge_beat()
        elif self.restart_at is not None and self.mono() >= self.restart_at and not self.stopping:
            _pid, fresh, words = heartbeat(engine_state(self.home), self.now())
            if not fresh:
                if self.may_start():   # ADR-0012 decision 7: never on half a policy
                    self.start()
            elif not self.waiting_said:   # one death, said once as a wait
                self.waiting_said = True
                self.say("the engine's watch is started again once its own heartbeat is no longer fresh (%s; the "
                         "engine refuses a second watch of a home it holds fresh): waiting" % words)
        if self.kept_at is None or self.mono() - self.kept_at >= KEEP_EVERY:
            self.keep()
        return found

    def ended(self, child):
        """P4.6b (ADR-0015 D-2): the child's code, or None while it runs. For a child of this service's own making on
        Linux its end is learned first WITHOUT reaping it (waitid, WNOWAIT - the system's own way): while it is ended
        and not yet reaped its number, which is its group's, is still held and cannot be another program's, so its
        group is looked at and what is left of it ended then (group_after), the words kept for the line that says the
        end (end_group); only then is it reaped. Any other child is read as before (poll)."""
        if getattr(self, "reaped_elsewhere", None) is child:   # G-2: learned once; its code stays not known
            return CODE_NOT_KNOWN
        if getattr(self, "group", None) != child.pid or not LINUX or not hasattr(os, "waitid"):
            return child.poll()
        if child.returncode is not None:
            return self.code_of(child)
        try:
            seen = os.waitid(os.P_PID, child.pid, os.WEXITED | os.WNOHANG | os.WNOWAIT)
        except ChildProcessError:   # reaped by another road: its number may be another's - nothing is ended
            self.group_said = self.group_after(child, held=False)
            child.poll()   # settles the child; the code it then holds is not the watch's (G-2): not known
            self.reaped_elsewhere = child
            return CODE_NOT_KNOWN
        if seen is None:
            return None   # it runs
        self.group_said = self.group_after(child)   # ended, not yet reaped: its number held
        return child.poll()

    def code_of(self, child):
        """ADR-0016 A-11 (P4.6b G-2): the child's code as known - CODE_NOT_KNOWN where it was reaped by another road
        (the system then gives none, and the library's 0 is not the watch's)."""
        return CODE_NOT_KNOWN if getattr(self, "reaped_elsewhere", None) is child else getattr(child, "returncode",
                                                                                                   None)

    def end_group(self, child):
        """D-1: the words of what was found of the group at this end - looked at once, on every road the end is
        found; None where no group of its own was made."""
        words, self.group_said = getattr(self, "group_said", None), None
        return words if words is not None else self.group_after(child)

    def group_after(self, child, held=None):
        """P4.6 (ADR-0015 C-2): after EVERY end of the watch on Linux - asked and ended, ended by itself, ended hard, or
        found ended at a policy's taking (D-1) - what is left of the group it led (its own helpers, the product's own
        children, no other program's) looked for, ended with it, and said (group_ended): words. P4.6b (D-2): only while
        the leader's number is still held - the leader running, or ended and not yet reaped (child.returncode None);
        once it is reaped its number may be another program's, so nothing is ended, and that is said. None where no
        group of its own was made (Windows; a child that is not one this service made). Off Linux the group is not read
        (it is read in /proc): said, not known."""
        if getattr(self, "group", None) is None or self.group != child.pid:
            return None
        self.group = None   # looked at once, at this end
        if not LINUX:
            return "what is left of its group is looked for on Linux alone (this system is %s): not known" % (
                sys.platform)
        if held is False or child.returncode is not None:
            return GROUP_UNHELD
        return group_ended(child.pid, self.sleep, self.mono)

    def end_child(self):
        """ADR-0014 I-2 (P4.4b): at every stop of the watch - a policy taken, the service's Stop (an uninstall's and an
        upgrade's among them) - its own child alone, first ASKED to end: the asking written in its own home, naming its
        process number (asked_end), and on POSIX SIGTERM beside it; then waited for within ASK_WAIT seconds, in which
        it closes its feeds as at a person's interrupt (on Windows each place's entry taken back, the audit put back
        where it is the run's to put back). Only past that bound is it ended hard - on Windows by the system's hard end
        (ADR-0010 C-5, now the last resort), on POSIX by SIGKILL - and that is said, with what it may leave on the
        machine (left_on_windows; on POSIX, P4.5b (ADR-0015 A-9, G-4), its own helpers - which hold the protected
        places' marks - looked for in the group it leads, ended with it and said: group_ended; measured as root,
        tests/test_notice_root.py). The words returned are said by the caller in a line and in the gap it sends."""
        if self.child is None:
            return "the engine's watch was not running"
        child, self.child = self.child, None
        if self.ended(child) is not None:
            words = "the engine's watch had %s" % ended_words(self.code_of(child))
            group = self.end_group(child)   # P4.6 (C-2): after every end, not a hard end alone
            words += "; %s" % group if group else ""
        else:
            not_asked = asked_end(self.home, child.pid)
            if self.ask_by_signal and not HARD_END:
                child.terminate()   # POSIX: SIGTERM, the asking it always had, beside the file
            deadline = self.mono() + ASK_WAIT
            while self.ended(child) is None and self.mono() < deadline:
                self.sleep(0.1)
            if self.ended(child) is not None:
                words = ("the engine's watch was asked to end and ended within %d s, its feeds closed as at a person's "
                         "interrupt: it %s%s" % (ASK_WAIT, ended_words(self.code_of(child)),
                                                 "" if not_asked is None else " (%s)" % not_asked))
                group = self.end_group(child)   # P4.6 (C-2): after every end, not a hard end alone
                words += "; %s" % group if group else ""
            elif HARD_END:   # ADR-0010 C-5, the last resort: on Windows terminate() is the system's hard end
                child.terminate()
                deadline = self.mono() + STOP_WAIT
                while child.poll() is None and self.mono() < deadline:
                    self.sleep(0.1)
                self.unended = child.poll() is None   # D-2: a hard end not seen ends the service with a failure
                words = ("the engine's watch was asked to end and did NOT end within %d s%s: it was ended by the "
                         "system's hard end (TerminateProcess), its run cut, not closed: %s%s" % (
                             ASK_WAIT, "" if not_asked is None else " (%s)" % not_asked, left_on_windows(self.home),
                             "" if not self.unended else "; it was NOT seen ended in %d s" % STOP_WAIT))
            else:
                child.kill()
                deadline = self.mono() + STOP_WAIT   # D-2: its end learned without reaping it, then its group
                while self.ended(child) is None and self.mono() < deadline:
                    self.sleep(0.1)
                self.unended = child.returncode is None
                words = ("the engine's watch was asked to end and did NOT end within %d s%s: it was killed (SIGKILL), "
                         "its run cut, not closed%s; %s" % (ASK_WAIT, "" if not_asked is None else " (%s)" % not_asked,
                                                           "" if not self.unended else "; it was NOT seen ended in %d s"
                                                           % STOP_WAIT, self.end_group(child) or
                                                           "its group was not looked at: it is not one of this "
                                                           "service's own making"))
        left = ask_cleared(self.home)   # an asking the watch did not take is never left for the next
        if left is not None and "could NOT" in left:
            words += "; " + left
        self.down_since = self.now()
        return words

    # the sender, beside it

    def own_blind(self):
        """What the service itself says it cannot see of its child: not running, not beating, not the engine carried."""
        blind = []
        if self.child is None:
            why = "the service stopped" if self.stopping else (
                "the policy's own stop, to take %s: started again with it once its heartbeat is no longer fresh" %
                self.policy_down if self.policy_down else (self.last_end or "not started"))
            blind.append(("%s since %s: %s" % (NOT_RUNNING, agent.written(self.down_since or self.now()),
                                               why))[:agent.NAME])
        elif self.beating is False:
            blind.append(("%s (pid %d): it watches nothing that is known" % (NOT_BEATING, self.child.pid))[
                :agent.NAME])
        if self.not_pin:
            blind.append(self.not_pin[:agent.NAME])
        road = ("the road to the person at the machine is not open (%s): no notice reaches a person" % self.road_why
                if self.road_where is not None and self.road_why else None)   # ADR-0015 decision 4: a hole
        for words in (self.catalog_said, self.fault and self.fault["words"], self.record_fault, self.floor(),
                      self.folder_wrong, road, self.maker.fault, self.road_fault()):   # ADR-0012 E-1: while it stands
            if words:   # ADR-0012 C-4, C-6, C-8: the policy's own words
                blind.append(words[:agent.NAME])
        return blind

    def blind_now(self):
        """B-1, C-6: the service's own words, then the flag's names, then the engine's own holes (of a child that
        runs); bounded as the beat bounds it, the count of what was left out said. C-5: whether its holes, and its
        round's, could not be read, kept in unread_now."""
        lines, more, self.unread_now = self.own_blind() + list(self.blind), 0, (False, False)
        self.off_read = self.off_now()   # ADR-0012 decision 6: what the engine that runs reports off, read once a pass
        self.places_read = self.places_now()   # ADR-0014 E-4: and what it says of each protected place
        lines += self.off_read[1]
        if self.child is not None:
            engine, more, self.round_kept = engine_holes(self.home, self.child.pid, self.round_kept)
            self.unread_now = (any(line.startswith(HOLES_UNREAD) for line in engine),
                               any(line.startswith(ROUND_UNREAD.split("%d")[0]) for line in engine))
            lines += engine
        return bounded(lines, more)

    def send(self, force=False, last=None):
        """One pass of ADR-0004's sender, where one is due (or forced by a death, or the last at the stop)."""
        if not force and self.mono() < self.send_at:
            return
        try:
            a = agent.Agent(self.home, transport=self.transport)
        except agent.Fault as exc:
            self.note("the sender refused its home: %s" % exc)
            self.send_at = self.mono() + UNENROLLED_LOOK
            return
        if a.state is None or not a.state.get("enrolled"):
            self.note(WAITING if a.state is None else agent.NOT_ENROLLED)
            self.send_at = self.mono() + UNENROLLED_LOOK
            return
        where = (a.state.get("server"), a.state.get("ca"))
        if where != self.where:   # C-7: moved by `raqib2 agent server`: a transport of the service's own made anew
            if self.where is not None:
                self.say("the sender: the console is now %s%s" % (where[0], " (verified by %s)" % where[1]
                                                                   if where[1] else ""))
            if self.made_transport and self.where is not None:
                self.transport = a.transport = None
            self.where = where
        self.transport = a.transport if self.transport is None else self.transport
        a.state["events"] = engine_events(self.home)
        for kind, detail in self.unsaid:
            a.gap(kind, detail)
        if self.unsaid_dropped:   # gaps past the bound: said as dropped (ADR-0004's own bound)
            a.state["dropped"] = a.state.get("dropped", 0) + self.unsaid_dropped
        self.unsaid, self.unsaid_dropped = [], 0
        if last is not None:
            a.gap(STOPPED, last)
        blind = self.blind_now()
        own = (self.own_blind() + list(self.blind), self.unread_now)
        said_now = self.policy_said()
        self.maker.collections_set(a.state.get("told") or [])   # ADR-0021 decision 9: what the person is told, kept
        collects = self.road_stands() and last is None   # decision 10: said only where the road to the person stands
        if own != self.blind_said or said_now != self.policy_said_last or self.force_beat:
            a.state["beat_at"] = 0   # C-5: what the service says, or what cannot be read, changed: said in this pass;
        deadline = self.mono() + PASS_MOST   # ADR-0012: so is what it says of its policy, and a policy taken or refused
        counts = watch_counts(self.home)   # P4.6b (ADR-0015 D-8, D-13): counts alone, no alarm

        def before():
            """A-3: before every request of the pass, the child looked at; a death or a silence ends the pass, to
            be said first in the next, and so does the pass's own deadline."""
            if last is None and (self.look() or self.unsaid):
                self.cut = True
                return False
            return self.mono() < deadline
        try:
            said, asked = a.step(self.beat_now(), self.word_held(), blind, batches=BATCHES, before=before,
                                 said=dict(said_now, notices=self.notices_said(),   # ADR-0015 decision 7
                                           **({"road": self.road_counted()} if self.road_where else {}),   # A-4
                                           **({"watch_counts": counts} if counts else {}),   # D-8, D-13
                                           **({"collects": 1} if collects else {})),   # ADR-0021 decision 10
                                 tell=self.collection_tell if collects else None)
            self.maker.collections_set(a.state.get("told") or [])
        except agent.Withdrawn:
            self.note(agent.NOT_ENROLLED)
            self.send_at = self.mono() + UNENROLLED_LOOK
            return
        self.transport = a.transport
        if said == "sent":
            self.failures, self.blind_said = 0, own
            self.send_at = self.mono() + agent.POLL
            self.note("sending")
            if a.answered is not agent.UNSAID:   # ADR-0012 decision 7: a beat said it; the word its answer named
                self.policy_said_last, self.force_beat, self.answered = said_now, False, a.answered
            if last is None:
                self.policy_begin(a)
        else:
            wait = min(agent.WAIT_MOST, agent.WAIT_FIRST * 2 ** min(self.failures, 10))
            self.failures += 1
            self.send_at = self.mono() + max(asked, wait / 2 + random.uniform(0, wait / 2))
            self.note(a.state.get("fault") or said)

    def note(self, sender):
        if sender != self.sender:
            self.sender = sender
            self.say("the sender: %s" % sender)
            self.keep()

    # the loop

    def run(self, ticks=None):
        """Until stopped (ticks bounds the looks, for a test); then the stop, said. Returns 0. D-6: its stop is looked at
        before its judging and before a child is started; D-2: the first start looks, as look() does, whether a watch
        still holds the home, and lies inside what ends the child."""
        done = 0
        try:
            if not self.stopping:
                self.prepare()
                self.say("begins over %s; the engine's home is %s" % (self.home, engine_home(self.home)))
            if not self.stopping:
                _pid, fresh, words = heartbeat(engine_state(self.home), self.now())
                if not fresh and self.may_start():   # ADR-0012 decision 7: never on half a policy
                    self.start()
                elif not fresh:   # a placing not yet whole: tried again at each look, said in every beat
                    self.restart_at, self.down_since = self.mono(), self.now()
                else:
                    self.restart_at, self.down_since, self.waiting_said = self.mono(), self.now(), True
                    self.say("a watch still holds this home (%s; the engine refuses a second watch of a home it "
                             "holds fresh): the first start waits until its heartbeat is no longer fresh" % words)
            while not self.stopping and (ticks is None or done < ticks):
                found = self.look()
                self.policy_look()   # ADR-0012 decision 7: a judging looked at, never waited for
                self.notices_look()   # ADR-0015 decision 3: the person told, never waited for
                self.road_look()
                force, self.cut = found or self.cut, False   # C-1: a policy's beat waits for the pass's own time
                self.send(force=force)
                done += 1
                if not self.stopping:
                    self.sleep(TICK)
        finally:
            self.stop()
        return 0

    def stop(self):
        self.stopping = True
        self.road_close()   # ADR-0015 decision 4: the road closed first; nothing of it waits for another program
        if self.judging is not None:   # ADR-0012: the agent's own judging child ended; nothing of it taken
            judging, self.judging = self.judging, None
            judging.end()
            left = policies.removed_folder(judging.folder)
            self.say("the judging of the policy %s was ended at the stop: nothing of it is taken%s" % (
                judging.word, "" if left is None else "; its folder NOT removed (%s)" % left))
        words = self.end_child()
        last = "the service stopped at %s; %s" % (agent.written(self.now()), words)
        self.say(last)
        self.send(force=True, last=last)
        self.keep("stopped")
        self.say("stopped")


def main(args):
    """`raqib2 agent service --home DIR [--beat S] [--blind TEXT]` (ADR-0013 decision 9: no --policy)."""
    try:
        agent.Agent.check(args.beat, policies.NONE, args.blind or ())
        supervisor = Supervisor(args.home, beat=args.beat, blind=args.blind or (), road=notice.RUN_DIR)
        supervisor.prepare()
    except (agent.Fault, OSError) as exc:
        print("raqib2 agent service: refused: %s" % exc, file=sys.stderr)
        return 2

    def stop(signum, _frame):
        supervisor.stopping = True
    for name in ("SIGTERM", "SIGINT", "SIGHUP"):
        if hasattr(signal, name):
            signal.signal(getattr(signal, name), stop)
    return supervisor.run()
