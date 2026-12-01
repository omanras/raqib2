"""The endpoint's service on Windows (ADR-0010 decision 1, Amendment C-1 to C-3 and C-5): its process, and its
making, reading and removal. The standard library, and the engine's measured calls, which take a service's name as a
thing given (C-1): nothing of the engine is changed.

The service's process (C-2) - `raqib2 agent service run`, the command the service manager is given - is a Runner of
Raqib 2's own over the engine's measured calls to the service manager (raqib.winservice.System: dispatch, register,
set_status, raise_interrupt, begin_text), in the shape the engine measured: the control dispatcher in a second thread,
with the name NAME; where it answers NOT_BY_THE_MANAGER (1063: this process was not started by the service manager),
fails, or does not call the service's main within CONNECT_WAIT, that is said on the error stream and nothing runs
(exit 2). In the service's main (the system's thread): the handler registered, START_PENDING said. Then in the main
thread: its home (the folder the environment names ProgramData, PLACE) made where it is not and judged as the agent
judges its home (agent.home_made: cut, a secret's, a list not read refused) before a word is written in it; its text
file begun there (TEXT_NAME, the one before kept as TEXT_BEFORE; bounded by TEXT_MOST; a service has no console, so
what the supervisor says goes there); its code judged whole (agent.code_judged, B-3); the engine's home made and
judged (B-4); the supervisor built as Linux's entry builds it, its child the bundle's own interpreter given the
folder of our code and the word `engine` (service.windows_engine). Only then RUNNING is said, accepting Stop and
Shutdown, and the supervisor runs. A Stop or a Shutdown says STOP_PENDING and raises the interrupt to the main thread
(System.raise_interrupt, as measured); the runner's own handler of that interrupt sets the supervisor's stop, and its
ordinary stop follows (C-5: on Windows the child is ended by the system's hard end); then STOPPED with exit 0. A
refusal or a fault before RUNNING is STOPPED with SERVICE_SPECIFIC (1066) and a number of the service's own
(EXIT_WORDS), and its words in the text file where it was begun (on the error stream where it was not). The
supervisor ending by itself, or by an exception, is STOPPED with EXIT_ENDED, a failure, so that the system starts it
again (the failure actions and their flag, below).

Its making, reading and removal (C-3): by the system's own tool for services, sc.exe, called by its whole path in the
system's folder (winlist.system_folder), never through a shell, its `name= value` arguments each two items: made a
process of its own, started automatically, as the system's account, its description with MARK first, started again
after a failure at the engine's measured waits (DELAYS, the count forgotten after RESET_PERIOD), with the failure
flag set. Read back by the engine's measured reading with no rights (raqib.winmanager.System) and held against what
was asked; where the reading differs it is said and undone. The command is the bundle's interpreter and the folder of
our code, each quoted, and is refused before anything is made where either path holds a double quote, a percent sign
or a character that is not printable, or is not a whole path of a drive. A service of the name whose description does
not begin with MARK is not ours: nothing of it is touched. Every call of the system is a seam: a test hands its own."""

import json
import ntpath
import os
import re
import signal
import subprocess
import sys
import threading
import time
import traceback

from raqib import winmanager, winservice

from raqib2 import agent, service, winlist

NAME = "Raqib2Agent"
DISPLAY = "Raqib 2 agent"
MARK = "raqib2-agent/1"
DESCRIPTION = (MARK + " - Raqib 2's endpoint agent: the engine's host watch as a child, the sender beside it "
               "(ADR-0010)")
PLACE = "Raqib2"                # under the folders the environment names ProgramFiles (the code) and ProgramData
TEXT_NAME, TEXT_BEFORE = "service.txt", "service.before.txt"
TEXT_MOST = 8 << 20             # bytes of the text file, its last line included
FULL = "raqib2 agent service run: this file reached its bound of %d bytes; nothing more is written to it\n"

# The system's numbers and the engine's measured waits (raqib/winservice.py, raqib/winmanager.py), taken from there
STOPPED, START_PENDING, STOP_PENDING, RUNNING = (winservice.STOPPED, winservice.START_PENDING,
                                                 winservice.STOP_PENDING, winservice.RUNNING)
ACCEPTED = winservice.ACCEPT_STOP | winservice.ACCEPT_SHUTDOWN
CONTROLS = (winservice.CONTROL_STOP, winservice.CONTROL_SHUTDOWN)
NOT_BY_THE_MANAGER = winservice.NOT_BY_THE_MANAGER     # 1063
SERVICE_SPECIFIC = winservice.SERVICE_SPECIFIC         # 1066
CONNECT_WAIT, END_WAIT = winservice.CONNECT_WAIT, winservice.END_WAIT
START_WAIT_HINT, STOP_WAIT_HINT = winservice.CHECK_WAIT_HINT, winservice.STOP_WAIT_HINT   # the code judged whole
NOT_THERE = winmanager.NOT_THERE                       # 1060
OWN_PROCESS, AUTO_START, RESTART = winmanager.OWN_PROCESS, winmanager.AUTO_START, winmanager.RESTART
DELAYS, RESET_PERIOD = winmanager.DELAYS, winmanager.RESET_PERIOD
SYSTEM_ACCOUNT = winmanager.SYSTEM_ACCOUNT             # LocalSystem
ACTIONS = "/".join("restart/%d" % delay for delay in DELAYS)   # restart/5000/restart/30000/restart/300000
NOT_ACTIVE = 1062               # ERROR_SERVICE_NOT_ACTIVE: sc.exe's stop of a service that is stopped

# The service's own numbers, told with SERVICE_SPECIFIC (the customer's bit of winerror.h, a range of Raqib 2's own)
EXIT_BASE = 0x20000000 + 0x200
EXIT_PLACE = EXIT_BASE + 1
EXIT_HOME = EXIT_BASE + 2
EXIT_TEXT = EXIT_BASE + 3
EXIT_CODE = EXIT_BASE + 4
EXIT_ENGINE_HOME = EXIT_BASE + 5
EXIT_BUILT = EXIT_BASE + 6
EXIT_ENDED = EXIT_BASE + 7
EXIT_RUNNER = EXIT_BASE + 8
EXIT_WORDS = {
    EXIT_PLACE: "the folder the environment names ProgramData is not there, or is not a whole path of a drive",
    EXIT_HOME: "its home could not be made, or was refused by its judging (its owner or its list)",
    EXIT_TEXT: "its text file could not be begun in its home",
    EXIT_CODE: "the code it runs was refused by its judging at this start (ADR-0010 B-3)",
    EXIT_ENGINE_HOME: "the engine's home could not be made, or was refused by its judging",
    EXIT_BUILT: "its supervisor could not be built (its arguments refused)",
    EXIT_ENDED: "its supervisor ended with no Stop or Shutdown asked, or by an exception",
    EXIT_RUNNER: "an exception of the runner's own",
}
SAID_MOST = 400                 # characters of sc.exe's words said
SC_WAIT = 60                    # seconds sc.exe is given
STATE_WORDS = winmanager.STATES


class Fault(Exception):
    """A refusal of the making, the reading or the removal, in words."""


def told(code):
    """What the system is told at STOPPED, in words."""
    if code == 0:
        return "STOPPED with exit 0"
    return "STOPPED with %d and its own number %d (0x%08X: %s)" % (SERVICE_SPECIFIC, code, code, EXIT_WORDS[code])


def say_error(text):
    """One line on the error stream, where there is one (a service has none: then nothing fails)."""
    try:
        if sys.stderr is not None:
            sys.stderr.write(text + "\n")
            sys.stderr.flush()
    except (OSError, ValueError, AttributeError):
        pass


def drive_path(text):
    """A whole path of a drive (X:\\...), as the system writes it: the path without a trailing back slash, or None
    where it is not one - empty, not a drive's, past 240 characters, holding a double quote, a percent sign, a
    forward slash or a character that is not printable, or a part `.` or `..`."""
    if not isinstance(text, str) or not re.match(r"[A-Za-z]:\\", text) or len(text) > 240:
        return None
    if any(c in '"%/' or not c.isprintable() for c in text):
        return None
    parts = text[3:].rstrip("\\").split("\\") if len(text) > 3 else []
    if any(part in ("", ".", "..") for part in parts):
        return None
    return text[:3] + "\\".join(parts) if parts else text[:3]


def command_for(code):
    """C-3: (the service's command, None) - the bundle's interpreter and the folder of our code under the code's
    folder `code`, each quoted, then `agent service run` - or (None, the refusal's words)."""
    python, app = ntpath.join(code, "python", "python.exe"), ntpath.join(code, "app")
    for path in (python, app):
        if drive_path(path) != path:
            return None, ("%r is not a whole path of a drive free of a double quote, a percent sign and any "
                          "character that is not printable: the service's command is refused" % path[:300])
    return '"%s" "%s" agent service run' % (python, app), None


def bounded(data, most=SAID_MOST):
    """A tool's words as one printable ASCII line, bounded."""
    text = data.decode("ascii", "replace") if isinstance(data, bytes) else str(data)
    text = " ".join("".join(c if c.isprintable() and c.isascii() else " " for c in text).split())
    return text if len(text) <= most else text[:most - 3] + "..."


# --- made, read and removed (C-3) -----------------------------------------------------------------------------------

class Services:
    """The service NAME made, read and removed: sc.exe by its whole path (run: subprocess.run or a test's; folder: the
    system's folder or a test's), read back by the engine's reading (reader: winmanager.System or a test's)."""

    def __init__(self, run=None, reader=None, folder=None, clock=None, pause=None):
        self.run_tool = run or subprocess.run
        self.reader = reader or winmanager.System()
        self.folder = folder
        self.clock, self.pause = clock or time.monotonic, pause or time.sleep

    def tool(self):
        if self.folder is None:
            folder, fault = winlist.system_folder()
            if folder is None:
                raise Fault("the system's folder could not be read (%s): sc.exe is not run" % fault)
            self.folder = folder
        return ntpath.join(self.folder, "sc.exe")

    def sc(self, *args):
        """(sc.exe's exit, its words bounded): its arguments each one item of the list, never through a shell."""
        argv = [self.tool()] + list(args)
        try:
            done = self.run_tool(argv, capture_output=True, timeout=SC_WAIT, shell=False)
        except Exception as exc:
            return -1, "sc.exe could not be run (%s)" % type(exc).__name__
        return done.returncode, bounded((done.stdout or b"") + b" " + (done.stderr or b""))

    def read(self):
        """The service as the engine's reading gives it - {state, pid, exit, own, type, start, command, account,
        description, reset, actions, flag, unread} - or None where no service has the name (1060). Fault where the
        manager or the service cannot be asked."""
        manager, error = self.reader.connect()
        if manager is None:
            raise Fault("the service manager could not be asked (%s)" % (error,))
        try:
            handle, error = self.reader.open(manager, NAME)
            if handle is None:
                if error == NOT_THERE:
                    return None
                raise Fault("the service %s could not be asked (%s)" % (NAME, error))
            try:
                got, unread = {}, []
                for what in ("state", "making", "description", "actions", "flag"):
                    value, error = getattr(self.reader, what)(handle)
                    if error != 0:
                        unread.append("%s (%s)" % (what, error))
                    elif what in ("state", "making"):
                        got.update(value)
                    elif what == "actions":
                        got["reset"] = value.get("reset")
                        got["actions"] = [tuple(action) for action in value.get("actions", [])]
                    else:
                        got[what] = value
                got["unread"] = unread
                return got
            finally:
                self.reader.close(handle)
        finally:
            self.reader.close(manager)

    @staticmethod
    def ours(got):
        return isinstance(got.get("description"), str) and got["description"].startswith(MARK)

    @staticmethod
    def held(got, command):
        """What of the reading differs from what was asked: [words], empty where it is all as asked."""
        differs = ["%s was not read" % what for what in got.get("unread", [])]
        asked = (("type", OWN_PROCESS, "its type"), ("start", AUTO_START, "its start"),
                 ("command", command, "its command"), ("description", DESCRIPTION, "its description"),
                 ("reset", RESET_PERIOD, "the seconds after which its failures are forgotten"),
                 ("actions", [(RESTART, delay) for delay in DELAYS], "its failure actions"),
                 ("flag", 1, "its failure flag"))
        for key, value, words in asked:
            if got.get(key) != value:
                differs.append("%s is %r, not %r" % (words, got.get(key), value))
        if str(got.get("account") or "").lower() != SYSTEM_ACCOUNT.lower():
            differs.append("its account is %r, not %r" % (got.get("account"), SYSTEM_ACCOUNT))
        return differs

    def wait(self, wanted, bound):
        """Reads until the state is `wanted` (STOPPED, RUNNING; None: the name not there) or `bound` seconds pass:
        the last reading (None where not there)."""
        end = self.clock() + bound
        while True:
            got = self.read()
            if (got is None and wanted is None) or (got is not None and got.get("state") == wanted):
                return got
            if self.clock() >= end:
                return got
            self.pause(0.5)

    def make(self, command, say):
        """C-3: made by sc.exe, read back and held; where anything fails or differs, said, undone and Fault."""
        got = self.read()
        if got is not None:
            if self.ours(got):
                raise Fault("a service %s of ours is there already: uninstall first" % NAME)
            raise Fault("a service named %s is there and is not ours (its description does not begin with %s): "
                        "nothing of it is touched" % (NAME, MARK))
        steps = (("made", ["create", NAME, "binPath=", command, "type=", "own", "start=", "auto", "obj=",
                           SYSTEM_ACCOUNT, "DisplayName=", DISPLAY]),
                 ("its description, our mark first", ["description", NAME, DESCRIPTION]),
                 ("its failure actions", ["failure", NAME, "reset=", str(RESET_PERIOD), "actions=", ACTIONS]),
                 ("its failure flag", ["failureflag", NAME, "1"]))
        made = False
        try:
            for what, args in steps:
                code, words = self.sc(*args)
                if code != 0:
                    raise Fault("sc.exe %s answered %d: %s" % (args[0], code, words))
                made = True
                say("the service %s: %s" % (NAME, what))
            got = self.read()
            differs = ["it is not there"] if got is None else self.held(got, command)
            if differs:
                raise Fault("the service %s, read back, is not as asked: %s" % (NAME, "; ".join(differs)))
        except Fault:
            if made:
                code, words = self.sc("delete", NAME)
                say("the service %s made here is removed: %s" % (NAME, "done" if code == 0 else
                                                                   "NOT done: sc.exe answered %d: %s" % (code, words)))
            raise
        say("the service %s, read back by the engine's reading: %s" % (NAME, summary(got)))
        return got

    def start(self, bound):
        code, words = self.sc("start", NAME)
        if code != 0:
            raise Fault("sc.exe start answered %d: %s" % (code, words))
        got = self.wait(RUNNING, bound)
        if got is None or got.get("state") != RUNNING:
            raise Fault("the service %s was not read as running within %d s: %s" % (
                NAME, bound, summary(got) if got else "not there"))
        return got

    def stop(self, bound):
        """Its stop asked where it is not stopped, and its state read until stopped: the reading, or Fault."""
        got = self.read()
        if got is None or got.get("state") == STOPPED:
            return got
        if not self.ours(got):
            raise Fault("the service named %s is not ours: nothing of it is touched" % NAME)
        code, words = self.sc("stop", NAME)
        if code not in (0, NOT_ACTIVE):
            raise Fault("sc.exe stop answered %d: %s" % (code, words))
        got = self.wait(STOPPED, bound)
        if got is not None and got.get("state") != STOPPED:
            raise Fault("the service %s was not read as stopped within %d s: %s" % (NAME, bound, summary(got)))
        return got

    def remove(self, bound, say):
        """Stopped and removed where it is ours; nothing touched where it is not. True where removed, False where
        not there; Fault otherwise."""
        got = self.read()
        if got is None:
            say("the service %s: not there (%d)" % (NAME, NOT_THERE))
            return False
        if not self.ours(got):
            raise Fault("a service named %s is there and is not ours (its description does not begin with %s): "
                        "nothing of it is touched" % (NAME, MARK))
        got = self.stop(bound)
        say("the service %s: stopped" % NAME)
        code, words = self.sc("delete", NAME)
        if code != 0:
            raise Fault("sc.exe delete answered %d: %s" % (code, words))
        if self.wait(None, bound) is not None:
            raise Fault("the service %s is still there %d s after its removal was asked" % (NAME, bound))
        say("the service %s: removed, and asked again: not there (%d)" % (NAME, NOT_THERE))
        return True


def summary(got):
    """The reading in one line."""
    if got is None:
        return "not there (%d)" % NOT_THERE
    return "%s%s, %s, %s, the account %s, ours %s" % (
        STATE_WORDS.get(got.get("state"), got.get("state")), " (pid %s)" % got.get("pid") if got.get("pid") else "",
        "a process of its own" if got.get("type") == OWN_PROCESS else "type %r" % got.get("type"),
        "automatic" if got.get("start") == AUTO_START else "start %r" % got.get("start"), got.get("account"),
        "yes" if Services.ours(got) else "NO")


# --- the service's process (C-2) ------------------------------------------------------------------------------------

class Text:
    """The service's text file: ASCII (anything else escaped), flushed at each write, bounded by `most` with its
    last line; a write that fails ends it. The supervisor's output."""

    def __init__(self, raw, most=TEXT_MOST):
        self.raw, self.most, self.size, self.failed, self.full = raw, most, 0, None, False
        self.lock = threading.Lock()

    def write(self, text):
        data = str(text).encode("ascii", "backslashreplace")
        with self.lock:
            if self.full or self.failed:
                return len(text)
            last = (FULL % self.most).encode("ascii")
            if self.size + len(data) > self.most - len(last):
                data, self.full = last, True
            try:
                self.raw.write(data)
                self.raw.flush()
            except (OSError, ValueError) as exc:
                self.failed = type(exc).__name__
                return len(text)
            self.size += len(data)
        return len(text)

    def flush(self):
        pass


def state_home(getenv):
    """The agent's home on Windows: PLACE under the folder the environment names ProgramData, or None."""
    base = drive_path(getenv("ProgramData"))
    return None if base is None else ntpath.join(base, PLACE)


def build_supervisor(home, out, beat=agent.BEAT, policy="none", blind=()):
    """The supervisor as Linux's entry builds it (raqib2/service.py main), its child Windows' own."""
    agent.Agent.check(beat, policy, blind)
    command, environ = service.windows_engine(home)
    return service.Supervisor(home, command=command, environ=environ, output=subprocess.DEVNULL, out=out,
                              beat=beat, policy=policy, blind=blind)


class Runner:
    """C-2: the dispatcher in a second thread; the home, the text, the judging, the supervisor in this one."""

    def __init__(self, system, home=None, build=None, beat=agent.BEAT, policy="none", blind=(),
                 connect_wait=CONNECT_WAIT, end_wait=END_WAIT):
        self.system, self.home, self.build = system, home, build or build_supervisor
        self.beat, self.policy, self.blind = beat, policy, tuple(blind or ())
        self.connect_wait, self.end_wait = connect_wait, end_wait
        self.handle, self.failed, self.why = None, None, None
        self.code = EXIT_RUNNER         # what STOPPED carries until the road decides it
        self.text, self.early, self.supervisor, self.stopped, self.interrupts = None, [], None, False, 0
        self.lock, self.status_lock, self.note_lock = threading.Lock(), threading.Lock(), threading.Lock()
        self.answered, self.done, self.ended = threading.Event(), threading.Event(), threading.Event()
        self.stop_asked = threading.Event()

    # the system's thread

    def _dispatch(self):
        try:
            self.failed = self.system.dispatch(NAME, self._service_main) or None
        except Exception as exc:
            self.why = exc
        self.ended.set()
        self.answered.set()

    def _service_main(self):
        try:
            self.handle = self.system.register(NAME, self._control)
        except Exception as exc:
            self.why = exc
            self.answered.set()
            return
        self._status(START_PENDING)
        self.answered.set()
        self.done.wait()
        self._status(STOPPED)

    def _status(self, state, hint=None):
        if hint is None:
            hint = {START_PENDING: START_WAIT_HINT, STOP_PENDING: STOP_WAIT_HINT}.get(state, 0)
        with self.status_lock:
            if self.stopped:
                return False
            specific = self.code if state == STOPPED else 0
            self.stopped = state == STOPPED
            try:
                ok = self.system.set_status(self.handle, state, ACCEPTED if state == RUNNING else 0,
                                            SERVICE_SPECIFIC if specific else 0, specific, hint, 0)
            except Exception as exc:
                ok = False
                self._note("the status %d could not be told: %s" % (state, type(exc).__name__))
        if not ok:
            self._note("the system did not take the status %d" % state)
        return ok

    def _control(self, control):
        if control not in CONTROLS:
            return
        try:
            with self.lock:
                if self.stop_asked.is_set() or self.stopped:
                    return
                self.stop_asked.set()
                self._note("%s asked: STOP_PENDING said, the interrupt raised to the main thread" % (
                    "a Stop" if control == CONTROLS[0] else "a Shutdown"))
                self._status(STOP_PENDING)
                self.system.raise_interrupt()
        except Exception as exc:
            self._note("the control %d could not be acted on: %s" % (control, type(exc).__name__))

    # the main thread

    def _interrupted(self, _signum, _frame):
        """The interrupt's handler (the main thread's): the supervisor's ordinary stop, nothing raised."""
        self.interrupts += 1
        if self.supervisor is not None:
            self.supervisor.stopping = True

    def _note(self, words):
        line = "raqib2 agent service run: %s\n" % words
        with self.note_lock:
            if self.text is None:
                self.early.append(line)
            else:
                self.text.write(line)

    def _refuse(self, number, words):
        self.code = number
        self._note("%s; nothing runs; %s" % (words, told(number)))
        if self.text is None:
            say_error("raqib2 agent service run: %s; nothing runs; %s" % (words, told(number)))

    def run(self):
        handlers = {}
        if threading.current_thread() is threading.main_thread():
            for name in ("SIGINT", "SIGBREAK", "SIGTERM"):
                if hasattr(signal, name):
                    handlers[name] = signal.signal(getattr(signal, name), self._interrupted)
        try:
            threading.Thread(target=self._dispatch, name="raqib2-service-dispatcher", daemon=True).start()
            if not self.answered.wait(self.connect_wait):
                say_error("raqib2 agent service run: the service manager did not answer in %d s; nothing runs"
                          % self.connect_wait)
                return 2
            if self.handle is None:
                if self.failed == NOT_BY_THE_MANAGER:
                    say_error("raqib2 agent service run: not started by the service manager (error %d): this "
                              "command is run by Windows as the service %s; nothing runs" % (NOT_BY_THE_MANAGER,
                                                                                             NAME))
                elif self.failed is not None:
                    say_error("raqib2 agent service run: the service manager's dispatcher failed (error %s); "
                              "nothing runs" % self.failed)
                else:
                    say_error("raqib2 agent service run: the service's handler was not registered (%s); nothing "
                              "runs" % type(self.why).__name__)
                return 2
            try:
                self._serve()
            except BaseException as exc:
                self.code = EXIT_RUNNER
                if self.text is not None:
                    self.text.write(traceback.format_exc())
                self._refuse(EXIT_RUNNER, "the runner ended by %s" % type(exc).__name__)
            finally:
                self.done.set()
                self.ended.wait(self.end_wait)
            return 0 if self.code == 0 else 2
        finally:
            for name, handler in handlers.items():
                signal.signal(getattr(signal, name), handler)

    def _serve(self):
        home = self.home if self.home is not None else state_home(self.system.getenv)
        if home is None:
            return self._refuse(EXIT_PLACE, EXIT_WORDS[EXIT_PLACE])
        try:   # B-4: its home made where it is not and judged before a word is written in it
            agent.home_made(home)
        except (agent.Fault, OSError) as exc:
            return self._refuse(EXIT_HOME, "its home %s: %s" % (home, exc))
        try:
            raw = self.system.begin_text(os.path.join(home, TEXT_NAME), os.path.join(home, TEXT_BEFORE))
        except OSError as exc:
            return self._refuse(EXIT_TEXT, "its text file was not begun in %s (%s)" % (home, type(exc).__name__))
        with self.note_lock:
            self.text = Text(raw)
            for line in self.early:
                self.text.write(line)
            self.early = []
        for name in ("stdout", "stderr"):
            if getattr(sys, name) is None:
                setattr(sys, name, self.text)
        own, fault = agent.own_account()
        self._note("begins: its home %s, judged; the account it runs as %s; its code is judged whole" % (
            home, own or "not read (%s)" % fault))
        try:
            count = agent.code_judged()
        except (agent.Fault, OSError) as exc:
            return self._refuse(EXIT_CODE, "its code: %s" % exc)
        self._note("its code and its interpreter judged whole: %d things" % count)
        try:
            agent.home_made(service.engine_home(home))
        except (agent.Fault, OSError) as exc:
            return self._refuse(EXIT_ENGINE_HOME, "the engine's home: %s" % exc)
        try:
            supervisor = self.build(home, self.text, beat=self.beat, policy=self.policy, blind=self.blind)
        except (agent.Fault, OSError, ValueError) as exc:
            return self._refuse(EXIT_BUILT, "its supervisor: %s" % exc)
        with self.lock:
            if self.stop_asked.is_set():
                self.code = 0
                self._note("a Stop came before it ran: nothing was started; %s" % told(0))
                return None
            self.supervisor = supervisor
            self._status(RUNNING)
        self._note("RUNNING said (Stop and Shutdown accepted); the supervisor runs (C-5: at a Stop the engine's "
                   "watch is ended by the system's hard end)")
        try:
            supervisor.run()
        except BaseException as exc:
            self.text.write(traceback.format_exc())
            self.code = EXIT_ENDED
            self._note("the supervisor ended by %s; %s" % (type(exc).__name__, told(self.code)))
            return None
        if self.stop_asked.is_set():
            self.code = 0
            self._note("the supervisor stopped as asked; %s" % told(0))
        else:
            self.code = EXIT_ENDED
            self._note("the supervisor ended with no Stop or Shutdown asked (%d interrupts came); %s" % (
                self.interrupts, told(self.code)))
        return None


# --- the commands ---------------------------------------------------------------------------------------------------

def status_main(services=None, getenv=None, out=None):
    """`raqib2 agent service status`: the service read and said; 0 where it is there and ours, 3 where no service
    has the name (1060), 2 otherwise. Its last line is the reading as JSON, for the rig."""
    out = out or sys.stdout
    try:
        got = (services or Services()).read()
    except Fault as exc:
        print("raqib2 agent service status: refused: %s" % exc, file=sys.stderr)
        return 2
    if got is None:
        out.write("raqib2 agent service status: %s: not there (%d)\n" % (NAME, NOT_THERE))
        return 3
    getenv = getenv or os.environ.get
    base = drive_path(getenv("ProgramFiles"))
    command = command_for(ntpath.join(base, PLACE))[0] if base else None
    differs = Services.held(got, command) if command else ["the folder the environment names ProgramFiles is not "
                                                           "a whole path of a drive"]
    out.write("raqib2 agent service status: %s: %s\n" % (NAME, summary(got)))
    out.write("raqib2 agent service status: its command %s\n" % bounded(got.get("command") or "", 600))
    out.write("raqib2 agent service status: as made by the install: %s\n" % ("; ".join(differs) or "yes"))
    out.write("raqib2 agent service status: read %s\n" % json.dumps(
        {k: got.get(k) for k in sorted(got)}, sort_keys=True, ensure_ascii=True))
    return 0 if Services.ours(got) else 2


def main(args, system=None):
    """`raqib2 agent service run|status` (Windows)."""
    if agent.SYSTEM != "nt" and system is None:
        print("raqib2 agent service %s: Windows alone (on this system the service is `raqib2 agent service --home "
              "DIR`, run by systemd)" % args.action, file=sys.stderr)
        return 2
    if args.action == "status":
        return status_main()
    return Runner(system or winservice.System(), beat=args.beat, policy=args.policy, blind=args.blind or ()).run()
