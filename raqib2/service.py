"""The endpoint's one service (ADR-0005 decisions 1 and 2): `raqib2 agent service --home DIR`, a supervisor, the
standard library alone.

It runs the engine's own host watch as its child - the engine's own command, `python -I -m raqib watch --host
--no-page --no-notify`, by the interpreter it runs under (the pinned engine is installed beside raqib2), with HOME
the folder ENGINE_DIR inside the agent's home, so that the engine writes its record and its event file under
DIR/engine/.raqib/host/ (the event file events.jsonl, which the sender reads) - and ADR-0004's sender beside it,
in the same loop. The child's environment is HOME, PATH and LANG alone: nothing of the service's own.

A child that dies is started again after a wait that begins at WAIT_FIRST seconds and doubles to WAIT_MOST (a
minute); a child that lived STEADY seconds or more begins the wait again at its first. Each death is a gap said
at once (rule 4): a line on the service's output at the tick it is seen, and a gap of the kind "engine ended"
given to the sender, whose pass follows in that same tick and says it in a beat before the backlog (ADR-0004
A-7). While the child is not running, every beat says it among what the endpoint cannot see: an engine that is
not running is never an endpoint that looks well. A pass of the sender is bounded (BATCHES batches) so that the
child is looked at again soon; a pass waits at most the wire's own timeout.

At its own stop (SIGTERM, SIGINT or SIGHUP) the supervisor stops its child - SIGTERM to that one process, and
SIGKILL to it after STOP_WAIT seconds where it did not end - and says so: on its output, in its file SERVICE, and
in its last beat as a gap of the kind "service stopped". It never judges, and stops nothing but its own child
(D-1). Not enrolled, it runs the engine all the same (the engine's file is the queue) and waits; `raqib2 agent
status` says so from the file SERVICE. Deaths seen while not enrolled are given to the sender once it is: at most
GAPS_MOST of them as gaps, the rest counted as gaps dropped (ADR-0004's own bound).

now() and sleep() are the agent's own and are replaced by a test, with a child of the tests' own.
"""

import json
import os
import random
import signal
import subprocess
import sys

from raqib2 import agent

ENGINE_DIR = "engine"          # the engine's home, inside the agent's home (decision 1)
SERVICE = agent.SERVICE        # what the supervisor last said of its child, for status
ENGINE_COMMAND = ("-I", "-m", "raqib", "watch", "--host", "--no-page", "--no-notify")   # the engine's own
ENGINE_PATH = "/usr/sbin:/usr/bin:/sbin:/bin"
TICK = 1                       # seconds between two looks at the child
WAIT_FIRST, WAIT_MOST = 1, 60  # decision 1: the wait before a child is started again grows to a minute
STEADY = 300                   # seconds a child lives for its next wait to begin again at the first
STOP_WAIT = 20                 # seconds a child is given to end after SIGTERM, at the supervisor's stop
BATCHES = 20                   # the batches of one pass of the sender
UNENROLLED_LOOK = 10           # seconds between two looks at a home that is not enrolled
ENDED, STOPPED = "engine ended", "service stopped"   # the kinds of gap the service says (the server takes them)
NOT_RUNNING = "the engine's watch is not running"
WAITING = "not enrolled: the service runs the engine's watch and waits to be enrolled"


def engine_home(home):
    return os.path.join(home, ENGINE_DIR)


def engine_events(home):
    """The engine's own event file under its home: HOME/.raqib/host/events.jsonl (the watch --host's)."""
    return os.path.join(engine_home(home), ".raqib", "host", "events.jsonl")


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
                 out=None, beat=agent.BEAT, policy="none", blind=()):
        self.home = home
        self.command = list(command) if command else [sys.executable] + list(ENGINE_COMMAND)
        self.environ = dict(environ) if environ is not None else {
            "HOME": engine_home(home), "PATH": ENGINE_PATH, "LANG": "C.UTF-8"}
        self.output, self.transport = output, transport
        self.now, self.sleep = now or agent.now, sleep or agent.sleep
        self.out = out or sys.stdout
        self.beat, self.policy, self.blind = beat, policy, list(blind)
        self.child, self.started, self.restart_at, self.down_since = None, None, None, None
        self.deaths, self.wait, self.last_end, self.unsaid, self.unsaid_dropped = 0, WAIT_FIRST, None, [], 0
        self.stopping, self.send_at, self.failures, self.sender = False, 0, 0, None
        self.blind_said = None
        self.restarts = []         # the waits kept before each start again, in order (said, and read by tests)

    # what it says

    def say(self, text):
        try:
            self.out.write("raqib2 agent service: %s\n" % text)
            self.out.flush()
        except (OSError, ValueError):
            pass   # a closed output loses the words alone; the file SERVICE and the beats keep them

    def keep(self, engine):
        record = {"engine": engine, "at": agent.written(self.now()), "deaths": self.deaths,
                  "last_end": self.last_end, "pid": self.child.pid if self.child is not None else None,
                  "since": agent.written(self.started if engine == "running" else (self.down_since or self.now())),
                  "sender": self.sender, "command": " ".join(self.command[1:])[:400]}
        try:
            agent.write_private(os.path.join(self.home, SERVICE),
                                json.dumps(record, ensure_ascii=True, sort_keys=True).encode("ascii"))
        except OSError as exc:
            self.say("its file %s could not be written (%s)" % (SERVICE, type(exc).__name__))

    # the home

    def prepare(self):
        for folder in (self.home, engine_home(self.home)):
            if not os.path.lexists(folder):
                os.makedirs(folder, mode=0o700)
            agent.judged(folder, 0o700)

    # the child

    def start(self):
        self.restart_at = None
        try:
            self.child = subprocess.Popen(self.command, env=self.environ, cwd=engine_home(self.home),
                                          stdin=subprocess.DEVNULL, stdout=self.output, stderr=self.output,
                                          close_fds=True)
        except OSError as exc:
            self.child = None
            self.died(None, 0, "(%s)" % type(exc).__name__)
            return
        self.started, self.down_since = self.now(), None
        self.say("the engine's watch started (pid %d): %s" % (self.child.pid, " ".join(self.command[1:])))
        self.keep("running")

    def died(self, code, lived, more=""):
        """Rule 4: a death is a gap, said at once."""
        now = self.now()
        self.deaths += 1
        if lived >= STEADY:
            self.wait = WAIT_FIRST
        wait = self.wait
        self.wait = min(WAIT_MOST, self.wait * 2)
        self.restart_at, self.down_since, self.child = now + wait, now, None
        self.restarts.append(wait)
        self.last_end = ("the engine's watch %s%s at %s, after %d s; it is started again in %d s (its end %d "
                         "under this service)" % (ended_words(code), " " + more if more else "", agent.written(now),
                                                  lived, wait, self.deaths))
        if len(self.unsaid) < agent.GAPS_MOST:   # bounded as the agent's own gaps are; past it, counted
            self.unsaid.append(self.last_end)
        else:
            self.unsaid_dropped += 1
        self.say(self.last_end)
        self.keep("not running")

    def look(self):
        """One look at the child: True where it was found dead."""
        if self.child is not None:
            code = self.child.poll()
            if code is not None:
                self.died(code, max(0, int(self.now() - self.started)))
                return True
        elif self.restart_at is not None and self.now() >= self.restart_at and not self.stopping:
            self.start()
        return False

    def end_child(self):
        """At the supervisor's stop: its own child alone, SIGTERM and then SIGKILL past STOP_WAIT."""
        if self.child is None:
            return "the engine's watch was not running"
        child, self.child = self.child, None
        if child.poll() is not None:
            words = "the engine's watch had %s" % ended_words(child.returncode)
        else:
            child.terminate()
            deadline = self.now() + STOP_WAIT
            while child.poll() is None and self.now() < deadline:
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

    def blind_now(self):
        blind = list(self.blind)
        if self.child is None:
            why = "the service stopped" if self.stopping else (self.last_end or "not started")
            blind.append(("%s since %s: %s" % (NOT_RUNNING, agent.written(self.down_since or self.now()),
                                               why))[:agent.NAME])
        return blind

    def send(self, force=False, last=None):
        """One pass of ADR-0004's sender, where one is due (or forced by a death, or the last at the stop)."""
        if not force and self.now() < self.send_at:
            return
        try:
            a = agent.Agent(self.home, transport=self.transport)
        except agent.Fault as exc:
            self.note("the sender refused its home: %s" % exc)
            self.send_at = self.now() + UNENROLLED_LOOK
            return
        if a.state is None or not a.state.get("enrolled"):
            self.note(WAITING if a.state is None else agent.NOT_ENROLLED)
            self.send_at = self.now() + UNENROLLED_LOOK
            return
        self.transport = a.transport if self.transport is None else self.transport
        a.state["events"] = engine_events(self.home)
        for detail in self.unsaid:
            a.gap(ENDED, detail)
        if self.unsaid_dropped:   # deaths past the bound, seen while not enrolled: said as dropped gaps
            a.state["dropped"] = a.state.get("dropped", 0) + self.unsaid_dropped
        self.unsaid, self.unsaid_dropped = [], 0
        if last is not None:
            a.gap(STOPPED, last)
        blind = self.blind_now()
        if blind != self.blind_said:
            a.state["beat_at"] = 0   # what it cannot see changed: said in this pass, not a beat later
        try:
            said, asked = a.step(self.beat, self.policy, blind, batches=BATCHES)
        except agent.Withdrawn:
            self.note(agent.NOT_ENROLLED)
            self.send_at = self.now() + UNENROLLED_LOOK
            return
        self.transport = a.transport
        if said == "sent":
            self.failures, self.blind_said = 0, blind
            self.send_at = self.now() + agent.POLL
            self.note("sending")
        else:
            wait = min(agent.WAIT_MOST, agent.WAIT_FIRST * 2 ** min(self.failures, 10))
            self.failures += 1
            self.send_at = self.now() + max(asked, wait / 2 + random.uniform(0, wait / 2))
            self.note(a.state.get("fault") or said)

    def note(self, sender):
        if sender != self.sender:
            self.sender = sender
            self.say("the sender: %s" % sender)
            self.keep("running" if self.child is not None else "not running")

    # the loop

    def run(self, ticks=None):
        """Until stopped (ticks bounds the looks, for a test); then the stop, said. Returns 0."""
        self.prepare()
        self.say("begins over %s; the engine's home is %s" % (self.home, engine_home(self.home)))
        self.start()
        done = 0
        try:
            while not self.stopping and (ticks is None or done < ticks):
                died = self.look()
                self.send(force=died)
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
