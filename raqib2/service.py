"""The endpoint's one service (ADR-0005 decisions 1 and 2, Amendment A-3, A-4, A-8): `raqib2 agent service --home
DIR`, a supervisor, the standard library alone.

It runs the engine's own host watch as its child - the engine's own command, `python -I -m raqib watch --host
--no-page --no-notify`, by the interpreter it runs under (the pinned engine is installed beside raqib2), with HOME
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

A-8: at each start the engine's installed version is read; one that is not the pin is a gap of the kind "engine
version" and is in what the endpoint cannot see, in every beat. It is said, never refused: a blind endpoint is
worse than one that says.

B-1 (ADR-0005 Amendment B): what the endpoint cannot see is the engine's own word. In every pass of the sender the
service reads the holes the engine names in the files it documents under its home - its state rounds.jsonl.watch.json
(its watch's holes and its notifier's, "holes"; its blind spots, "host.blind"; the words it prints as "hole:" at its
start, "host.notes", but for the notes a round made, which name their round first) and its latest round's inventory
inventory.json (that round's holes, "holes", the ones its round line counts), read again only when the state names
a round not read before - importing nothing of it, and sends them as what the endpoint cannot see: first its own
words of the child (not running, not beating, not the pin), then the engine's, then what --blind names, added and
never in their place. The list is bounded as the beat bounds it (agent.LIST_MOST lines of agent.NAME bytes, a line
past it cut and ended with "..."), its last line then saying how many were left out (agent.LEFT_OUT). A state that
is not there, not read, another process's or not of the shape read here is itself one line (HOLES_UNREAD), as is a
round whose holes cannot be read. Only the service's own words force a beat when they change; the engine's travel
in the next beat.

The service writes its word to its file SERVICE at least every KEEP_EVERY seconds, so that `raqib2 agent status`
can say its age and hold an old word as not known. At its own stop (SIGTERM, SIGINT or SIGHUP) the supervisor
stops its child - SIGTERM to that one process, and SIGKILL to it after STOP_WAIT seconds - and says so: on its
output, in its file, and in its last beat as a gap of the kind "service stopped". It never judges, and stops
nothing but its own child (D-1). Not enrolled, it runs the engine all the same (the engine's file is the queue).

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
import time

from raqib2 import agent
from raqib2 import engine as pin

ENGINE_DIR = "engine"          # the engine's home, inside the agent's home (decision 1)
SERVICE = agent.SERVICE        # what the supervisor last said of its child, for status
ENGINE_COMMAND = ("-I", "-m", "raqib", "watch", "--host", "--no-page", "--no-notify")   # the engine's own
ENGINE_PATH = "/usr/sbin:/usr/bin:/sbin:/bin"
STATE_PARTS = (".raqib", "host", "rounds.jsonl.watch.json")   # the engine's own state, with its heartbeat
STATE_MOST = 1 << 20           # bytes of the engine's state read at most
INVENTORY_PARTS = (".raqib", "host", "inventory.json")   # B-1: the engine's latest round's inventory, with its holes
INVENTORY_MOST = 16 << 20      # bytes of the engine's inventory read at most
NOTES_READ = 1000              # B-1: the engine's notes looked at, at most, for the words it says as holes
HOLES_UNREAD = "the engine's own holes cannot be read"
ROUND_NOTE = re.compile(r"round [0-9]+: ")   # a note the engine makes in a round names its round first
TICK = 1                       # seconds between two looks at the child
WAIT_FIRST, WAIT_MOST = 1, 60  # decision 1: the wait before a child is started again grows to a minute
STEADY = 300                   # seconds a child lives for its next wait to begin again at the first
STOP_WAIT = 20                 # seconds a child is given to end after SIGTERM, at the supervisor's stop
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


def engine_home(home):
    return os.path.join(home, ENGINE_DIR)


def engine_events(home):
    """The engine's own event file under its home: HOME/.raqib/host/events.jsonl (the watch --host's)."""
    return os.path.join(engine_home(home), ".raqib", "host", "events.jsonl")


def engine_state(home):
    """The engine's own state under its home, with its heartbeat: HOME/.raqib/host/rounds.jsonl.watch.json."""
    return os.path.join(engine_home(home), *STATE_PARTS)


def read_state(path):
    """The engine's documented state, a JSON object of a host watch: (state, None), or (None, words of why not)."""
    try:
        with open(path, "rb") as handle:
            state = json.loads(handle.read(STATE_MOST).decode("ascii"))
    except FileNotFoundError:
        return None, "the engine's state is not there"
    except (OSError, ValueError, UnicodeDecodeError, RecursionError) as exc:
        return None, "the engine's state cannot be read (%s)" % type(exc).__name__
    if not isinstance(state, dict) or state.get("mode") != "host":
        return None, "the engine's state is no host watch's"
    return state, None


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
    """At most agent.LIST_MOST lines of a list of the engine's (its newest first where asked), and how many more."""
    entries = entries[::-1] if newest else entries
    lines = [line for line in (said_of(e) for e in entries[:agent.LIST_MOST]) if line]
    return lines, max(0, len(entries) - agent.LIST_MOST)


def round_holes(home, run, n):
    """B-1: the holes of the engine's round n, from its inventory (inventory.json, "holes", of the run run, written
    by that round or a later one): (lines, more, read). Where they could not be read (read False) the lines are the
    one that says so."""
    path = os.path.join(engine_home(home), *INVENTORY_PARTS)
    why, inv = None, None
    try:
        with open(path, "rb") as handle:
            data = handle.read(INVENTORY_MOST + 1)
        if len(data) > INVENTORY_MOST:
            why = "its inventory is past %d bytes" % INVENTORY_MOST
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
        elif not isinstance(inv.get("holes"), list):
            why = "its inventory holds no list of holes"
        else:
            lines, more = some(inv["holes"])
            return lines, more, True
    return [one_line("the holes of the engine's round %d cannot be read: %s" % (n, why))], 0, False


def engine_holes(home, pid, kept=None):
    """B-1: the holes the engine names in its documented files, of the child pid alone: (lines, more, kept).
    In order: the holes of its latest round (round_holes), its blind spots (host.blind), the words it says as holes
    at its start (host.notes, but for a note a round made), and the holes of its watch and its notifier (holes),
    newest first; each list read to agent.LIST_MOST, the rest counted in more. kept is the latest round's holes
    read before, (run, round, lines, more): they are read again only when the state names another round. A state
    not read, another process's, or not of the shape read here, is one line."""
    state, words = read_state(engine_state(home))
    if state is not None and state_pid(state) != pid:
        state, words = None, "the engine's state is another process's (pid %s)" % state_pid(state)
    if state is not None and (not isinstance(state.get("holes"), list) or not isinstance(state.get("host"), dict)):
        state, words = None, "the engine's state is not of the shape read here (holes, host)"
    if state is None:
        return [one_line("%s: %s" % (HOLES_UNREAD, words))], 0, kept
    part, run = state["host"], state.get("run")
    lines, more = [], 0
    last = part.get("last_round")
    n = last.get("round") if isinstance(last, dict) else None
    if isinstance(n, int) and not isinstance(n, bool):
        if kept is None or kept[:2] != (run, n):
            got, past, read = round_holes(home, run, n)
            if read:
                kept = (run, n, got, past)
            else:
                lines += got
        if kept is not None and kept[:2] == (run, n):
            lines, more = lines + kept[2], more + kept[3]
    notes = part.get("notes") if isinstance(part.get("notes"), list) else []
    for entries in (part.get("blind"), [note for note in notes[:NOTES_READ]
                                        if isinstance(note, str) and not ROUND_NOTE.match(note)]):
        if isinstance(entries, list):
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


def ended_words(code):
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
                 out=None, beat=agent.BEAT, policy="none", blind=(), mono=None, version=None):
        self.home = home
        self.command = list(command) if command else [sys.executable] + list(ENGINE_COMMAND)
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
        self.restarts = []         # the waits kept before each start again, in order (said, and read by tests)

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
        for folder in (self.home, engine_home(self.home)):
            if not os.path.lexists(folder):
                os.makedirs(folder, mode=0o700)
            agent.judged(folder, 0o700)

    # the child

    def start(self):
        self.restart_at, self.waiting_said, self.beating = None, False, None
        version = self.version_of()
        if version != pin.VERSION:   # A-8: said at each start, never refused
            self.not_pin = ("the engine installed is %s, not the pin %s: the endpoint watches with it all the same"
                            % (version, pin.VERSION))[:agent.NAME]
            self.queue(VERSION, self.not_pin)
            self.say(self.not_pin)
        else:
            self.not_pin = None
        try:
            self.child = subprocess.Popen(self.command, env=self.environ, cwd=engine_home(self.home),
                                          stdin=subprocess.DEVNULL, stdout=self.output, stderr=self.output,
                                          close_fds=True)
        except OSError as exc:
            self.child = None
            self.died(None, 0, "(%s)" % type(exc).__name__)
            return
        self.started, self.started_wall, self.down_since = self.mono(), self.now(), None
        self.say("the engine's watch started (pid %d): %s" % (self.child.pid, " ".join(self.command[1:])))
        self.keep("running")

    def died(self, code, lived, more=""):
        """Rule 4: a death is a gap, said at once."""
        self.deaths += 1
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
            code = self.child.poll()
            if code is not None:
                self.died(code, max(0, int(self.mono() - self.started)))
                found = True
            else:
                found = self.judge_beat()
        elif self.restart_at is not None and self.mono() >= self.restart_at and not self.stopping:
            _pid, fresh, words = heartbeat(engine_state(self.home), self.now())
            if not fresh:
                self.start()
            elif not self.waiting_said:   # one death, said once as a wait
                self.waiting_said = True
                self.say("the engine's watch is started again once its own heartbeat is no longer fresh (%s; the "
                         "engine refuses a second watch of a home it holds fresh): waiting" % words)
        if self.kept_at is None or self.mono() - self.kept_at >= KEEP_EVERY:
            self.keep()
        return found

    def end_child(self):
        """At the supervisor's stop: its own child alone, SIGTERM and then SIGKILL past STOP_WAIT."""
        if self.child is None:
            return "the engine's watch was not running"
        child, self.child = self.child, None
        if child.poll() is not None:
            words = "the engine's watch had %s" % ended_words(child.returncode)
        else:
            child.terminate()
            deadline = self.mono() + STOP_WAIT
            while child.poll() is None and self.mono() < deadline:
                self.sleep(0.1)
            if child.poll() is None:
                child.kill()
                child.wait()
                words = "the engine's watch did not end in %d s after SIGTERM, and was killed" % STOP_WAIT
            else:
                words = "the engine's watch was stopped: it %s" % ended_words(child.returncode)
        self.down_since = self.now()
        return words

    # the sender, beside it

    def own_blind(self):
        """What the service itself says it cannot see of its child: not running, not beating, not the pin."""
        blind = []
        if self.child is None:
            why = "the service stopped" if self.stopping else (self.last_end or "not started")
            blind.append(("%s since %s: %s" % (NOT_RUNNING, agent.written(self.down_since or self.now()),
                                               why))[:agent.NAME])
        elif self.beating is False:
            blind.append(("%s (pid %d): it watches nothing that is known" % (NOT_BEATING, self.child.pid))[
                :agent.NAME])
        if self.not_pin:
            blind.append(self.not_pin[:agent.NAME])
        return blind

    def blind_now(self):
        """B-1: the service's own words, then the engine's own holes (of a child that runs), then the flag's names;
        bounded as the beat bounds it, the count of what was left out said."""
        lines, more = self.own_blind(), 0
        if self.child is not None:
            engine, more, self.round_kept = engine_holes(self.home, self.child.pid, self.round_kept)
            lines += engine
        return bounded(lines + list(self.blind), more)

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
        self.transport = a.transport if self.transport is None else self.transport
        a.state["events"] = engine_events(self.home)
        for kind, detail in self.unsaid:
            a.gap(kind, detail)
        if self.unsaid_dropped:   # gaps past the bound: said as dropped (ADR-0004's own bound)
            a.state["dropped"] = a.state.get("dropped", 0) + self.unsaid_dropped
        self.unsaid, self.unsaid_dropped = [], 0
        if last is not None:
            a.gap(STOPPED, last)
        blind, own = self.blind_now(), self.own_blind() + list(self.blind)
        if own != self.blind_said:
            a.state["beat_at"] = 0   # what the service says it cannot see changed: said in this pass, not a beat later
        deadline = self.mono() + PASS_MOST

        def before():
            """A-3: before every request of the pass, the child looked at; a death or a silence ends the pass, to
            be said first in the next, and so does the pass's own deadline."""
            if last is None and (self.look() or self.unsaid):
                self.cut = True
                return False
            return self.mono() < deadline
        try:
            said, asked = a.step(self.beat, self.policy, blind, batches=BATCHES, before=before)
        except agent.Withdrawn:
            self.note(agent.NOT_ENROLLED)
            self.send_at = self.mono() + UNENROLLED_LOOK
            return
        self.transport = a.transport
        if said == "sent":
            self.failures, self.blind_said = 0, own
            self.send_at = self.mono() + agent.POLL
            self.note("sending")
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
        """Until stopped (ticks bounds the looks, for a test); then the stop, said. Returns 0."""
        self.prepare()
        self.say("begins over %s; the engine's home is %s" % (self.home, engine_home(self.home)))
        self.start()
        done = 0
        try:
            while not self.stopping and (ticks is None or done < ticks):
                found = self.look()
                force, self.cut = found or self.cut, False
                self.send(force=force)
                done += 1
                if not self.stopping:
                    self.sleep(TICK)
        finally:
            self.stop()
        return 0

    def stop(self):
        self.stopping = True
        words = self.end_child()
        last = "the service stopped at %s; %s" % (agent.written(self.now()), words)
        self.say(last)
        self.send(force=True, last=last)
        self.keep("stopped")
        self.say("stopped")


def main(args):
    """`raqib2 agent service --home DIR [--beat S] [--policy WORD] [--blind TEXT]`."""
    try:
        agent.Agent.check(args.beat, args.policy, args.blind or ())
        supervisor = Supervisor(args.home, beat=args.beat, policy=args.policy, blind=args.blind or ())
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
