"""ADR-0015 (P4.5): the person is told - the notices the endpoint's service makes for a tree's person, the road
between the service and the status app, and the app (`raqib2 status`). The standard library alone, and nothing of
raqib2 imported: the app's kept-running mode imports the engine's own notifier, and nothing else of the engine.

Decision 2, what a person is shown: the policy's key `notices` - {level: all, high or none; places_always: whether a
reach of a protected place is always shown} - is in a document only where the setting is not the default (all, and
always); setting_of() reads it from the document the endpoint holds, the default where it says none.

Decision 3, a notice: its number, when, the level, the rule's id and its own short words (the title the engine's
catalog gives it, or the one the policy's form gave a rule it added), the agent as the engine names it, and - for a
reach of a protected place - the place by its label alone (else "a place whose label could not be believed").
Never a path, a command, a destination or a name inside a place: a finding's own sentence is never read into one.
Each part is bounded, and the whole.

Maker: the service's own reading of the engine's event file (its own cursor, from the end of the file at the
service's start; a file replaced or cut short read from its beginning), bounded at each look. A finding said with an
alarm (kinds finding and source-finding), once for each (run, about): shown by the policy's word or not; then, for a
tree's finding, the owner of the tree as the engine says it in its own home's owners.json (raqib/owner.py), read
again when it changes and believed for the run it names. A finding of no tree, of a tree whose owner is no person,
or whose owner is not said within PENDING_SECONDS, is not made for no person known. Three counts, since the
service's start, travel in the beat (decision 7). The notices are kept in memory alone, KEPT_MOST for a person,
PERSONS_MOST persons; numbered across the machine, so that a person's own grow.

The road (decision 4): one listening end. Linux: a socket, SOCKET_NAME, in RUN_DIR - a folder of root's own that no
other can write, made by the service (0755) or found so, never another's; the socket made 0666 so that anyone may
call; who calls is the kernel's word on the connection (SO_PEERCRED). Windows: a named pipe, PIPE_NAME, made as its
first instance (FILE_FLAG_FIRST_PIPE_INSTANCE), owned by the system's account, its list letting the system all and
the signed-in users read and write it and no more (no right to make an instance), remote callers refused; who calls
is the system's word on the client's token (ImpersonateNamedPipeClient, at the identification level the app asks).
What is read is one line, at most REQUEST_MOST bytes, of a fixed list of two: `state`, and `notices N` (the notices
after the number N); anything else is closed unanswered and counted. Nothing received is run, kept, or used to build
a command or a path. Bounds: CALLERS_MOST callers at once (the rest closed at once, counted), CALLER_SECONDS for
each, ANSWER_MOST bytes of an answer, KEPT_MOST notices for a person. The road changes nothing on the machine, and
refuses, delays and blocks nothing of another program's (D-1): a fault in it never ends the watch or the sending; it
is said as a hole and the road opened again.

Decision 5: the state says that the service runs, since when, when it last looked, and whether the engine's watch
runs - to anyone who asks, always. Under a policy that shows none (level none, a reach of a place not always shown)
an answer holds nothing of findings and nothing of the policy but NOT_SHOWN.

The app (decision 6): checks by the system's word that the other end is the system's before it believes a word -
on Linux the folder's owner (root) and that no other can write it, the socket's owner (root), and the listening
end's own account (SO_PEERCRED: root); on Windows the pipe's owner (the system, S-1-5-18). Once: the state and what
is new, and a code - ANSWERED, NOT_ANSWERED, NOT_BELIEVED. Kept running: it looks every EVERY seconds and hands each
new notice to the system's notifier through the engine's (raqib.notify), saying in a line where the session has none;
a service that does not answer, or an end not believed, is said once at each change, never as "nothing found". It
keeps the number it read up to in the person's own folder (READ_NAME in ~/.raqib2). Left, and said (T-10): a
program of the same user can drive the app, change that number or hide a notice; the finding is on the endpoint's
record and on the server first, whatever the app shows.

ADR-0015 Amendment C (P4.6). C-3: the agent's install starts `raqib2 status --keep` at each person's sign-in (on
Windows by the bundle's interpreter without a console window, where the app has no output: what it would say goes
nowhere, and its icon says the state); a person can end it, and nothing brings it back before the next sign-in, which
it says as it ends. C-4: on Windows, kept running, it shows the engine's own tray icon where the session has one - its
tip the state in a line (tip_of), its menu the state, the last ICON_NOTICES notices, and an item that ends the command
(menu_of); under a policy that shows none the icon is there and says NOT_SHOWN (no hidden mode). Where the session
gives no tray the command goes on without one and says so. On Linux there is no icon in this number: no one way
serves the desktops, and that is said.
"""

import calendar
import collections
import glob
import importlib.util
import json
import os
import re
import secrets
import socket
import stat
import struct
import sys
import threading
import time

NOTICES = "notices"            # decision 2: the document's key, where the setting is not the default
NOTICE_KEYS = ("level", "places_always")
LEVELS = ("all", "high", "none")
DEFAULT = {"level": "all", "places_always": True}
PLACE_RULES = ("PROTECTED-PATH", "PROTECTED-PATH-UNPLACED")   # a reach of a protected place
NOT_SHOWN = "what is found on this machine is not shown here"   # decision 5: the one fixed line
COLLECTED_MOST, COLLECTED_DAYS = 20, 30   # ADR-0021 decision 9: the collections told, kept, and for how many days
PLACE_UNREAD = "a place whose label could not be believed"
# decision 3: a place's label, at the end of the engine's own sentence of a reach (a label holds no quote mark)
PLACE_SAID = re.compile(r'in the protected place "([^"\x00-\x1f\x7f]{1,80})" \((?:file|folder|file or folder)\) '
                        r'at seq [0-9]+\Z')
FINDINGS = ("finding", "source-finding")
WORDS_MOST, AGENT_MOST, PLACE_MOST, RULE_MOST = 200, 64, 80, 64   # the parts of a notice, bounded
NOTICE_MOST = 1024             # the bytes of a notice as JSON, at most
KEPT_MOST = 100                # a person's notices kept
PERSONS_MOST = 256             # the persons kept; past it, the one told least lately is left out
SEEN_MOST = 8192               # the findings (run, about) remembered as told
NUMBERS_MOST = 4096            # P4.5b (A-3): the persons whose own count of notices is remembered
REACHES_TAG = "-paths.jsonl"   # P4.5b (A-6): the watch's own feed of reaches, in its sources (raqib.host PROTECTED_TAG)
PENDING_MOST = 256             # the findings waiting for their tree's owner to be said
PENDING_SECONDS = 30           # the wait for a tree's owner to be said, past which it is no person known
READ_MOST = 4 << 20            # the bytes of the event file read at one look
LINE_MOST = 1 << 20            # a line longer is passed over and counted
OWNERS_NAME = "owners.json"    # the engine's own file of whose each tree is (raqib.owner.OWNERS_NAME)
OWNERS_MOST = 4 << 20          # the bytes of it read at most
TITLE_MOST, CATALOG_FILES = 256 * 1024, 512   # the engine's catalog's titles: each file's bytes, and files, read
REQUEST_MOST = 64              # decision 4: the bytes of a request's line
ANSWER_MOST = 64 * 1024        # decision 4: the bytes of an answer
CALLERS_MOST = 8               # decision 4: the callers at once
CALLER_SECONDS = 5             # decision 4: the seconds each may take
NUMBER_MOST = 10 ** 18
RUN_DIR = "/run/raqib2"        # Linux: the folder of root's own the socket is made in
SOCKET_NAME = "notices.sock"
PIPE_NAME = "\\\\.\\pipe\\raqib2-notices"   # Windows
SYSTEM_SID = "S-1-5-18"        # the system's own account, which alone may own the pipe
ROAD_AGAIN = 60                # seconds before a road that could not be opened, or failed, is tried again
ROAD_COUNTS = ("answered", "refused", "busy", "slow", "gone", "fault")   # P4.5b (A-4): what the road counts
ANSWERED, NOT_ANSWERED, NOT_BELIEVED = 0, 1, 3   # decision 6: the app's codes (2: argparse's, a wrong command)
EVERY = 5                      # decision 6: the seconds between two looks of the app kept running
ICON_NOTICES = 5               # P4.6 (ADR-0015 C-4): the last notices the icon's menu shows
ICON_END = 1                   # C-4: the id of the menu's item that ends the command
TIP_MOST = 127                 # C-4: the characters of the icon's tip (the system's own bound)
SAID_NAME = "status-said.txt"  # P4.6b (D-3): the kept command's own lines where it has no console, in READ_DIR
SAID_LINES, SAID_LINE_MOST = 200, 300   # D-3: the last lines kept, and the characters of each
NOT_BELIEVED_WORDS = ("NOT BELIEVED: the other end is another account's, not the system's service: nothing it says "
                      "is shown")   # D-5: the kind of the other end alone, never an identifier
NOT_ANSWERED_WORDS = ("NOT ANSWERED: the service does not answer here: whether anything was found on this machine is "
                      "not known - it is never \"nothing found\"")
ENDED_WORDS = "this command ended: nothing starts it again before your next sign-in (or run `raqib2 status --keep`)"
READ_DIR, READ_NAME = ".raqib2", "notices-read.json"   # the number read up to, in the person's own folder
READ_FILE_MOST = 4096


def written(t):
    return time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime(t)) + ".%03dZ" % (int(t * 1000) % 1000)


def printable(text, most):
    """A text as one bounded line: its control characters a space, cut at most characters and ended with ..."""
    if not isinstance(text, str):
        return None
    text = " ".join("".join(c if c.isprintable() else " " for c in text[:most * 4]).split())
    if not text:
        return None
    return text if len(text) <= most else text[:most - 3] + "..."


# --- decision 2: what the policy says a person is shown ----------------------------------------------------------

def form_of(given):
    """The key's value judged of its form: {level, places_always} whole and of its kinds, as a new dict; ValueError
    (words) where it is not."""
    if not isinstance(given, dict) or set(given) != set(NOTICE_KEYS):
        raise ValueError("what a person is shown is {level, places_always}, both said")
    if given["level"] not in LEVELS:
        raise ValueError("what a person is shown: its level is all, high or none")
    if not isinstance(given["places_always"], bool):
        raise ValueError("what a person is shown: places_always is true or false")
    return {"level": given["level"], "places_always": given["places_always"]}


def setting_of(doc):
    """The setting of a document the endpoint holds (a dict, or its text): the key's, else the default. A document
    that cannot be read is the default: the more careful reading, showing more."""
    if isinstance(doc, str):
        try:
            doc = json.loads(doc)
        except (ValueError, RecursionError):
            doc = None
    try:
        return form_of(doc[NOTICES]) if isinstance(doc, dict) and NOTICES in doc else dict(DEFAULT)
    except ValueError:
        return dict(DEFAULT)


def shows_none(setting):
    return setting["level"] == "none" and not setting["places_always"]


def shown(setting, rule, severity):
    """Whether the policy shows a finding of this rule and severity to its person."""
    if setting["places_always"] and rule in PLACE_RULES:
        return True
    return setting["level"] == "all" or (setting["level"] == "high" and severity == "high")


def less(before, after):
    """What a change shows less of (a hole): the words of each - a lower level, a reach no longer always shown."""
    rank = {"all": 2, "high": 1, "none": 0}
    out = []
    if rank[after["level"]] < rank[before["level"]]:
        out.append("level")
    if before["places_always"] and not after["places_always"]:
        out.append("places_always")
    return out


# --- decision 3: a notice ----------------------------------------------------------------------------------------

def place_of(summary):
    """A reach's place, by its label alone, from the end of the engine's own sentence: (label or None)."""
    found = PLACE_SAID.search(summary) if isinstance(summary, str) else None
    return found.group(1) if found else None


def catalog_titles(origin=None):
    """{rule id: its title} of the engine's own catalog, read from its files as text (bounded), the engine not
    imported: found where its package is (origin: a test's)."""
    if origin is None:
        try:
            spec = importlib.util.find_spec("raqib")
        except (ImportError, ValueError):
            spec = None
        origin = spec.origin if spec is not None and spec.origin else None
    if not origin:
        return {}
    titles = {}
    for path in sorted(glob.glob(os.path.join(os.path.dirname(origin), "rules", "catalog", "*.yaml")))[
            :CATALOG_FILES]:
        try:
            with open(path, "rb") as handle:
                text = handle.read(TITLE_MOST).decode("utf-8", "replace")
        except OSError:
            continue
        rid = re.search(r"^id: *([A-Za-z0-9][A-Za-z0-9_.-]{0,63}) *$", text, re.M)
        title = re.search(r"^title: *(.+?) *$", text, re.M)
        if rid and title:
            said = title.group(1)
            if len(said) >= 2 and said[0] == said[-1] and said[0] in "'\"":
                said = said[1:-1]
            titles[rid.group(1)] = printable(said, WORDS_MOST)
    return titles


def added_titles(doc):
    """{rule id: its title} of the rules a policy added (the form's own answers), where it gave one."""
    if isinstance(doc, str):
        try:
            doc = json.loads(doc)
        except (ValueError, RecursionError):
            return {}
    out = {}
    for answers in (doc.get("added") or []) if isinstance(doc, dict) else []:
        if isinstance(answers, dict) and isinstance(answers.get("id"), str) and answers.get("title"):
            out[answers["id"]] = printable(answers["title"], WORDS_MOST)
    return out


def own_feed(event, reaches):
    """P4.5b (A-6): whether a finding names the watch's own feed of reaches as its evidence - a source finding whose
    source is os and whose file is a feed of reaches directly in the watch's own folder of feeds (reaches); a line of
    any other feed (a tree's hooks, written in the person's own space) is never believed for a place's label."""
    evidence = event.get("evidence") if isinstance(event.get("evidence"), dict) else {}
    trace = evidence.get("trace")
    if event.get("kind") != "source-finding" or evidence.get("source") != "os" or not isinstance(trace, str) or (
            not reaches or not trace.endswith(REACHES_TAG)):
        return False
    folder = os.path.normcase(os.path.realpath(os.path.dirname(trace)))
    return folder == os.path.normcase(os.path.realpath(reaches))


def notice_of(event, n, titles, reaches=None):
    """A notice of a finding's event: {n, at, level, rule, words, agent, place} - each part bounded; never a path,
    a command, a destination or a name inside a place. A place's label is taken from the watch's own feed of reaches
    alone (own_feed, reaches: its folder of feeds); else it is said as a place whose label could not be believed."""
    rule = event.get("rule") if isinstance(event.get("rule"), dict) else {}
    subject = event.get("subject") if isinstance(event.get("subject"), dict) else {}
    rid = printable(rule.get("id"), RULE_MOST) or "?"
    out = {"n": n, "at": printable(event.get("time"), 32), "level": printable(event.get("severity"), 16),
           "rule": rid, "words": titles.get(rid),
           "agent": printable(subject.get("agent") or subject.get("image"), AGENT_MOST)}
    if rid in PLACE_RULES:
        label = place_of(event.get("summary")) if own_feed(event, reaches) else None
        out["place"] = printable(label, PLACE_MOST) or PLACE_UNREAD
    return out


# --- the maker (decisions 3 and 7) -------------------------------------------------------------------------------

class Maker:
    """The service's notices: made from the engine's event file and its file of owners, kept, answered."""

    def __init__(self, events_path, owners_path, now=None, mono=None, titles=None):
        self.events_path, self.owners_path = events_path, owners_path
        # P4.5b (A-6): the watch's own folder of its trees' feeds; a reach's label is believed from its feed alone
        self.reaches = os.path.join(os.path.dirname(owners_path), "sources")
        self.now, self.mono = now or time.time, mono or time.monotonic
        self.lock = threading.Lock()
        self.cursor, self.partial, self.long_line = None, b"", False
        self.seen = collections.OrderedDict()
        self.pending = collections.deque()
        self.persons = collections.OrderedDict()   # owner -> {"kept": deque of notices, "dropped": count}
        self.numbers = collections.OrderedDict()   # P4.5b (A-3): owner -> that person's own last number
        self.let_go = collections.OrderedDict()    # P4.6b (D-6, G-2): owner -> its kept notices let go by the bound
        # A-7: before - findings of a watch still running at the service's first look, written before it: not made
        self.counts = {"made": 0, "policy": 0, "nobody": 0, "before": 0}
        self.lines_passed = 0   # lines not read (past LINE_MOST, or not of an event's form)
        self.since = written(self.now())
        self.looked = None
        self.owners, self.owners_run, self.owners_key = {}, None, None
        self.catalog = titles
        self.fault = None
        self.collected = []   # ADR-0021 decision 9: the collections the person is told of, as the agent keeps them

    def titles(self, added):
        if self.catalog is None:
            self.catalog = catalog_titles()
        return dict(self.catalog, **added)

    def counted(self):
        """Decision 7: what the beat carries - counts alone, since the service's start."""
        with self.lock:
            return dict(self.counts, since=self.since)

    def _owners_read(self):
        """The engine's file of owners, read again where it changed (bounded): its run and its trees."""
        try:
            info = os.stat(self.owners_path)
        except OSError:
            self.owners, self.owners_run, self.owners_key = {}, None, None
            return
        key = (info.st_ino, info.st_size, info.st_mtime_ns)
        if key == self.owners_key:
            return
        try:
            with open(self.owners_path, "rb") as handle:
                data = handle.read(OWNERS_MOST + 1)
            doc = json.loads(data.decode("ascii")) if len(data) <= OWNERS_MOST else None
        except (OSError, ValueError, UnicodeDecodeError, RecursionError):
            doc = None
        trees = doc.get("trees") if isinstance(doc, dict) else None
        self.owners = {k: (v.get("owner") if isinstance(v.get("owner"), str) else None)
                       for k, v in trees.items() if isinstance(v, dict)} if isinstance(trees, dict) else {}
        self.owners_run = doc.get("run") if isinstance(doc, dict) else None
        self.owners_key = key

    def _lines(self):
        """The new lines of the engine's event file since the last look (at most READ_MOST bytes of it)."""
        try:
            handle = open(self.events_path, "rb")
        except FileNotFoundError:
            if self.cursor is None:
                self.cursor = ("absent",)
            return []
        with handle:
            info = os.fstat(handle.fileno())
            ident = (info.st_dev, info.st_ino)
            if self.cursor is None:   # the service's start: what is found from now on; A-7: what is passed over,
                self.cursor = (ident, info.st_size)   # counted
                handle.seek(max(0, info.st_size - READ_MOST))
                self._passed_over(handle.read(READ_MOST), info.st_size > READ_MOST)
                return []
            if self.cursor == ("absent",) or self.cursor[0] != ident or info.st_size < self.cursor[1]:
                self.cursor, self.partial, self.long_line = (ident, 0), b"", False   # a new file: all of it new
            handle.seek(self.cursor[1])
            data = handle.read(READ_MOST)
            self.cursor = (ident, self.cursor[1] + len(data))
        data = self.partial + data
        lines = data.split(b"\n")
        self.partial = lines.pop()
        if len(self.partial) > LINE_MOST:
            self.partial, self.long_line = b"", True
        out = []
        for line in lines:
            if self.long_line:   # the rest of a line passed over
                self.long_line = False
                self.lines_passed += 1
                continue
            if line.strip():
                out.append(line)
        return out

    def _passed_over(self, data, cut):
        """P4.5b (A-7): at the service's first look, the findings with an alarm (once for each run and about) of each run
        in the last READ_MOST bytes of the file that has not said its end - a watch still running - counted as written
        before the service looked, and not made into notices for that reason; remembered as seen."""
        lines = data.split(b"\n")
        if cut and lines:
            lines = lines[1:]   # the first, cut by the bound, passed over
        runs, ended = {}, set()
        for line in lines:
            try:
                event = json.loads(line.decode("ascii")) if line.strip() and len(line) <= LINE_MOST else None
            except (ValueError, UnicodeDecodeError, RecursionError):
                event = None
            if not isinstance(event, dict):
                continue
            run = str((event.get("watch") if isinstance(event.get("watch"), dict) else {}).get("run"))
            if event.get("kind") == "watch" and event.get("state") == "end":
                ended.add(run)
            elif event.get("kind") in FINDINGS and event.get("alarm") is True:
                runs.setdefault(run, set()).add(str(event.get("about")))
        for run, abouts in runs.items():
            if run in ended:
                continue
            for about in sorted(abouts):
                self.seen[(run, about)] = True
                self.counts["before"] += 1
        while len(self.seen) > SEEN_MOST:
            self.seen.popitem(last=False)

    def look(self, setting, added=None):
        """One look: the new findings made into notices, or counted. Never raises: a fault is kept in self.fault
        (words of its kind) and said by the service as a hole."""
        try:
            self._look(setting, added or {})
            self.fault = None
        except Exception as exc:   # a fault of the reading: said, never the watch's end
            self.fault = "the notices could not be made at this look (%s)" % type(exc).__name__

    def _look(self, setting, added):
        lines = self._lines()
        titles = self.titles(added)
        events = []
        for line in lines:
            if len(line) > LINE_MOST:
                self.lines_passed += 1
                continue
            try:
                event = json.loads(line.decode("ascii"))
            except (ValueError, UnicodeDecodeError, RecursionError):
                self.lines_passed += 1
                continue
            if not isinstance(event, dict) or event.get("kind") not in FINDINGS or event.get("alarm") is not True:
                continue
            watch = event.get("watch") if isinstance(event.get("watch"), dict) else {}
            key = (str(watch.get("run")), str(event.get("about")))
            if key in self.seen:
                continue
            self.seen[key] = True
            while len(self.seen) > SEEN_MOST:
                self.seen.popitem(last=False)
            events.append((event, self.mono()))
        with self.lock:
            waiting, self.pending = list(self.pending) + events, collections.deque()
            if waiting:
                self._owners_read()
            for event, first in waiting:
                self._judge(event, first, setting, titles)
            self.looked = written(self.now())

    def _judge(self, event, first, setting, titles):
        rule = event.get("rule") if isinstance(event.get("rule"), dict) else {}
        if not shown(setting, rule.get("id"), event.get("severity")):
            self.counts["policy"] += 1
            return
        subject = event.get("subject") if isinstance(event.get("subject"), dict) else {}
        watch = event.get("watch") if isinstance(event.get("watch"), dict) else {}
        tree = subject.get("tree")
        if not isinstance(tree, str) or not tree:
            self.counts["nobody"] += 1
            return
        if watch.get("run") != self.owners_run or tree not in self.owners:
            if self.mono() - first < PENDING_SECONDS and len(self.pending) < PENDING_MOST:
                self.pending.append((event, first))   # its owner not said yet
            else:
                self.counts["nobody"] += 1
            return
        owner = self.owners[tree]
        if owner is None:
            self.counts["nobody"] += 1
            return
        number = self.numbers.pop(owner, 0) + 1   # A-3: the person's own, from one, since the service's start
        self.numbers[owner] = number
        while len(self.numbers) > NUMBERS_MOST:
            self.numbers.popitem(last=False)
        notice = notice_of(event, number, titles, self.reaches)
        held = self.persons.pop(owner, None) or {"kept": collections.deque(), "dropped": 0}
        held["kept"].append(notice)
        while len(held["kept"]) > KEPT_MOST:
            held["kept"].popleft()
            held["dropped"] += 1
        self.persons[owner] = held   # the one told last stands last
        while len(self.persons) > PERSONS_MOST:
            gone, was = self.persons.popitem(last=False)   # D-6 (G-2): said to that person at the next answer
            self.let_go[gone] = self.let_go.pop(gone, 0) + len(was["kept"])
            while len(self.let_go) > NUMBERS_MOST:
                self.let_go.popitem(last=False)
        self.counts["made"] += 1

    # decision 4, 5: the answers

    def told(self, caller, answer):
        """ADR-0016 A-11 (P4.6b G-4): an answer was sent whole to the caller - the count of notices let go that it held
        is taken away; a count let go since it was made stays to be told."""
        held = answer.get("let_go") if isinstance(answer, dict) else None
        if caller is None or not held:
            return
        with self.lock:
            left = self.let_go.pop(caller, 0) - held
            if left > 0:
                self.let_go[caller] = left

    def collected_told(self, entry):
        """ADR-0021 decision 9: a collection told, before its lines leave - kept in place of one of its id. True where
        it was not held before (A-7: told again after a restart, the same line)."""
        with self.lock:
            new = not any(e.get("id") == entry.get("id") for e in self.collected)
            self.collected = [e for e in self.collected if e.get("id") != entry.get("id")][-(COLLECTED_MOST - 1):] + [
                dict(entry)]
            return new

    def collections_set(self, entries):
        """ADR-0021 decision 9: the collections told, as the agent's state keeps them (its counts grow as parts are
        taken); an entry not of its form is passed over."""
        kept = [dict(e) for e in entries if isinstance(e, dict) and all(
            isinstance(e.get(k), str) and printable(e[k], 32) for k in ("id", "since", "until", "asked", "at"))
            and isinstance(e.get("lines"), int) and not isinstance(e.get("lines"), bool)][-COLLECTED_MOST:]
        with self.lock:
            held = {e["id"]: e for e in kept}
            for e in self.collected:   # one told in this pass, not yet in the state, stays
                held.setdefault(e.get("id"), e)
            self.collected = list(held.values())[-COLLECTED_MOST:]

    def collected_lines(self):
        """ADR-0021 decision 9: the fixed lines of the collections of the last COLLECTED_DAYS days (its `at` by this
        machine's clock) - to anyone who asks, whatever the policy shows."""
        lines, now = [], self.now()
        for e in self.collected:
            at = parse_time(e.get("at"))
            if at is not None and at >= now - COLLECTED_DAYS * 86400:
                lines.append("COLLECTED: the organisation collected this machine's watcher's lines from %s to %s, "
                             "asked at %s: %d lines given%s" % (printable(e["since"], 32), printable(e["until"], 32),
                                                                 printable(e["asked"], 32), e["lines"], "" if e.get(
                                                                     "done") else " (being given)"))
        return lines

    def answer(self, caller, request, setting, facts):
        """The answer to one request of the fixed list, for the caller (its owner as the system said it, or None):
        a dict, never holding another person's notice. A count let go is kept until told() (G-4)."""
        with self.lock:
            out = {"v": 1, "answer": request[0], "service": "runs", "since": self.since, "looked": self.looked,
                   "watch": facts.get("watch")}
        collected = self.collected_lines()   # ADR-0021 decision 9: told whatever the policy shows
        with self.lock:
            if collected:
                out["collected"] = collected
            if shows_none(setting):
                out["not_shown"] = NOT_SHOWN
                return out
            held = self.persons.get(caller) if caller is not None else None
            # P4.5b (A-5): under the policy in force when the answer is made - a notice kept from before a lowering
            # that it would not show is not given
            kept = [n for n in held["kept"] if shown(setting, n.get("rule"), n.get("level"))] if held else []
            if request[0] == "state":   # D-6 (G-1): numbered - the last number given to this person, whatever the
                out.update(shown=setting["level"], places_always=setting["places_always"],   # policy now shows; it
                           newest=kept[-1]["n"] if kept else 0,   # falls only where that person's numbers began again
                           numbered=self.numbers.get(caller, 0) if caller is not None else 0)
                return out
            after = request[1]
            new = [n for n in kept if n["n"] > after]
            out.update(notices=[], more=0, dropped=held["dropped"] if held else 0)
            let_go = self.let_go.get(caller, 0) if caller is not None else 0
            if let_go:   # D-6 (G-2): told with the count; kept until an answer that holds it was sent (told())
                out["let_go"] = let_go
            size = len(json.dumps(out, ensure_ascii=True)) + 64
            for notice in new:
                text = json.dumps(notice, ensure_ascii=True)
                if len(text) > NOTICE_MOST or size + len(text) + 1 > ANSWER_MOST:
                    out["more"] = len(new) - len(out["notices"])
                    break
                out["notices"].append(notice)
                size += len(text) + 1
            return out


def request_of(data):
    """A request's line, of the fixed list: ("state",) or ("notices", N); None where it is anything else."""
    if not isinstance(data, (bytes, bytearray)) or not data.endswith(b"\n") or len(data) > REQUEST_MOST:
        return None
    try:
        words = data[:-1].decode("ascii").split(" ")
    except UnicodeDecodeError:
        return None
    if words == ["state"]:
        return ("state",)
    if len(words) == 2 and words[0] == "notices" and re.fullmatch(r"0|[1-9][0-9]{0,17}", words[1]):
        number = int(words[1])
        return ("notices", number) if number <= NUMBER_MOST else None
    return None


def answer_bytes(answer):
    text = json.dumps(answer, ensure_ascii=True, sort_keys=True, separators=(",", ":")) + "\n"
    return text.encode("ascii")[:ANSWER_MOST]


# --- decision 4: the listening end -------------------------------------------------------------------------------

class Road:
    """The one listening end, its callers bounded. answer(caller, request) -> dict. open() -> None or the words of
    why it is not open (a hole). Its threads are the service's own; nothing of it waits for another program."""

    def __init__(self, answer, folder=RUN_DIR, system=None, pipe=None, euid=None, pipes=None, told=None):
        self.answer_for, self.folder = answer, folder
        self.told = told   # ADR-0016 A-11 (G-4): called with (caller, answer) once an answer was sent whole
        self.system = system or os.name
        self.pipe_name = pipe or PIPE_NAME
        self.pipes = pipes or WindowsPipes   # Windows: the system's calls (a test's stand-in where given)
        self.euid = euid
        self.slots = threading.BoundedSemaphore(CALLERS_MOST)
        # P4.5b (A-1, A-4): what the road counted - answered; refused (not of the fixed list); busy (past the callers
        # at once); slow (past its seconds); gone (a caller that left before it was taken); fault (a caller's thread
        # ended by a fault of the service's own, of any kind: its kind kept in fault_kind and said as a hole)
        self.counts = {key: 0 for key in ROAD_COUNTS}
        self.fault_kind = None
        self.lock = threading.Lock()
        self.listener, self.thread, self.stopping, self.failed = None, None, False, None
        self.callers = 0   # P4.6 (ADR-0015 C-2): the callers' threads alive, each holding an instance (or a socket)

    def draining(self):
        """C-2: True while this road, closed, still holds what it made - its listening thread, or a caller's thread
        within its bound (CALLER_SECONDS each); the service tries a road that failed again at each tick meanwhile."""
        with self.lock:
            callers = self.callers
        return callers > 0 or (self.thread is not None and self.thread.is_alive())

    def _held(self, step):
        with self.lock:
            self.callers += step

    def _started(self, start, closed):
        """A caller's thread started, counted as held; where it cannot be started, its slot given back, what it was to
        answer closed, and the fault raised (the listening end's failure, said)."""
        self._held(1)
        try:
            start()
        except BaseException:
            self._held(-1)
            self.slots.release()
            closed()
            raise

    def count(self, what):
        with self.lock:
            self.counts[what] += 1

    def counted(self):
        """A-4: the road's counts, since it was made - counts alone, nothing of who called."""
        with self.lock:
            return dict(self.counts)

    def faulted(self, exc):
        """A-4: a caller's thread ended by a fault of any kind - counted, its kind kept (said by the service)."""
        with self.lock:
            self.counts["fault"] += 1
            self.fault_kind = type(exc).__name__

    def path(self):
        return os.path.join(self.folder, SOCKET_NAME)

    def open(self):
        if self.system == "nt":
            return self._open_pipe()
        return self._open_socket()

    def _open_socket(self):
        euid = os.geteuid() if self.euid is None else self.euid
        try:
            if not os.path.lexists(self.folder):
                os.mkdir(self.folder, 0o755)
                os.chmod(self.folder, 0o755)   # the unit's umask is not the folder's
            info = os.lstat(self.folder)
            if not stat.S_ISDIR(info.st_mode) or info.st_uid != euid or info.st_mode & 0o022:
                return ("its folder %s is not the service's own, or others may write it: no socket is made there" %
                        self.folder)
            path = self.path()
            if os.path.lexists(path):
                was = os.lstat(path)
                if not stat.S_ISSOCK(was.st_mode) or was.st_uid != euid:
                    return "%s is there and is not a socket of the service's own: it is left as it is" % path
                os.remove(path)   # one an earlier run left
            listener = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
            try:
                listener.bind(path)
                os.chmod(path, 0o666)   # anyone may call; the answer is the caller's own
                listener.listen(CALLERS_MOST)
                listener.settimeout(1)
            except OSError:
                listener.close()
                raise
        except OSError as exc:
            return "the socket could not be made in %s (%s)" % (self.folder, type(exc).__name__)
        self.listener, self.stopping = listener, False
        self.thread = threading.Thread(target=self._accepting, name="raqib2-road", daemon=True)
        self.thread.start()
        return None

    def _accepting(self):
        try:
            while not self.stopping:
                try:
                    conn, _addr = self.listener.accept()
                except socket.timeout:
                    continue
                except OSError as exc:
                    if self.stopping:
                        return
                    raise exc
                if not self.slots.acquire(blocking=False):
                    self.count("busy")
                    conn.close()
                    continue
                self._started(lambda: threading.Thread(target=self._caller, args=(conn,), name="raqib2-caller",
                                                       daemon=True).start(), conn.close)
        except Exception as exc:   # said by the service as a hole; the road is opened again
            self.failed = "the listening end failed (%s)" % type(exc).__name__

    def _caller(self, conn):
        """One caller on Linux. P4.6b (ADR-0015 D-7): slow - a caller that took too long, and nothing else; gone - a
        caller that left while it was answered (its end of the connection reset or closed); any fault of the service's
        own - its answer, the kernel's word of who called - counted as a fault with its kind (said as a hole), alike
        on both systems."""
        try:
            end = time.monotonic() + CALLER_SECONDS
            data = b""
            try:
                while not data.endswith(b"\n") and len(data) <= REQUEST_MOST:
                    left = end - time.monotonic()
                    if left <= 0:
                        raise TimeoutError("past its seconds")
                    conn.settimeout(left)
                    got = conn.recv(REQUEST_MOST + 1 - len(data))
                    if not got:
                        break
                    data += got
            except TimeoutError:
                self.count("slow")
                return
            except CALLER_LEFT:
                self.count("gone")
                return
            request = request_of(data)
            if request is None:
                self.count("refused")
                return
            uid = peer_uid(conn)
            caller = "uid:%d" % uid if uid is not None else None
            answer = self.answer_for(caller, request)
            out = answer_bytes(answer)
            try:
                conn.settimeout(max(0.01, end - time.monotonic()))
                conn.sendall(out)
            except TimeoutError:
                self.count("slow")
                return
            except CALLER_LEFT:
                self.count("gone")
                return
            self.count("answered")
            if self.told is not None:
                self.told(caller, answer)
        except BaseException as exc:   # A-4, D-7: a fault of the service's own, of any kind, counted and said
            self.faulted(exc)
            if not isinstance(exc, Exception):
                raise
        finally:
            try:
                conn.close()
            finally:
                self.slots.release()
                self._held(-1)

    def close(self):
        """The road closed: on Windows its waiting instance is closed by its own thread within a second."""
        self.stopping = True
        if self.system == "nt":
            self.listener = None
            return
        if self.listener is not None:
            try:
                self.listener.close()
            except OSError:
                pass
        if self.listener is not None:
            try:
                path = self.path()
                info = os.lstat(path)
                if stat.S_ISSOCK(info.st_mode):
                    os.remove(path)
            except OSError:
                pass
        self.listener = None

    # Windows

    def _open_pipe(self):
        try:
            pipes = self.pipes()
            first = pipes.make(self.pipe_name, first=True)
        except OSError as exc:
            return "the pipe could not be made as its first instance (%s)" % (
                getattr(exc, "winerror", None) or type(exc).__name__)
        self.listener, self.stopping = (pipes, first), False
        self.thread = threading.Thread(target=self._piping, name="raqib2-road", daemon=True)
        self.thread.start()
        return None

    def _piping(self):
        pipes, handle = self.listener
        try:
            while not self.stopping:
                got = pipes.connected(handle, lambda: self.stopping)
                if got is False:
                    continue
                following = pipes.make(self.pipe_name, first=False)   # one of ours stands while this one answers
                if got is None:   # A-1: a caller that left before it was taken: one gone, never the road's failure
                    self.count("gone")
                    pipes.close(handle)
                elif not self.slots.acquire(blocking=False):
                    self.count("busy")
                    pipes.close(handle)
                else:   # P4.6: the one connected handed on; where its thread cannot start, it alone is closed here
                    taken, handle = handle, following
                    self._started(lambda: threading.Thread(target=self._piped, args=(pipes, taken),
                                                           name="raqib2-caller", daemon=True).start(),
                                  lambda: pipes.close(taken))
                handle = following
        except Exception as exc:
            self.failed = "the listening end failed (%s)" % (getattr(exc, "winerror", None) or type(exc).__name__)
        finally:
            pipes.close(handle)   # the instance that waits (or the one connected, not yet handed on)

    def _piped(self, pipes, handle):
        """One caller on Windows, counted as on Linux (D-7): slow, gone, refused, answered, or a fault of the
        service's own - its answer, the system's word of who called - of any kind."""
        try:
            end = time.monotonic() + CALLER_SECONDS
            data = b""
            try:
                while not data.endswith(b"\n") and len(data) <= REQUEST_MOST:
                    got = pipes.read(handle, REQUEST_MOST + 1 - len(data), end)
                    if not got:
                        break
                    data += got
            except TimeoutError:
                self.count("slow")
                return
            request = request_of(data)
            if request is None:
                self.count("refused")
                return
            sid = pipes.caller(handle)
            caller = "sid:%s" % sid if sid else None
            answer = self.answer_for(caller, request)
            out = answer_bytes(answer)
            try:
                pipes.write(handle, out, end)
                pipes.drained(handle, end)   # the caller reads its answer and closes, within the bound
            except TimeoutError:
                self.count("slow")
                return
            except OSError as exc:
                if not gone(getattr(exc, "winerror", None)):
                    raise
                self.count("gone")   # it left while it was answered
                return
            self.count("answered")
            if self.told is not None:
                self.told(caller, answer)
        except BaseException as exc:   # A-4: of any kind - the SystemExit of a thread that could not revert among
            self.faulted(exc)          # them, which still ends this thread after its instance is closed
            if not isinstance(exc, Exception):
                raise
        finally:
            try:
                pipes.close(handle)
            finally:
                self.slots.release()
                self._held(-1)


CALLER_LEFT = (ConnectionResetError, ConnectionAbortedError, BrokenPipeError)   # D-7: a caller's end gone


def peer_uid(conn):
    """Linux: the user id of the other end of a connection, by the kernel's word (SO_PEERCRED); None elsewhere."""
    option = getattr(socket, "SO_PEERCRED", None)
    if option is None:
        return None
    data = conn.getsockopt(socket.SOL_SOCKET, option, struct.calcsize("iII"))
    _pid, uid, _gid = struct.unpack("iII", data)
    return uid


# --- Windows: the pipe, by the system's calls (Windows alone; tests/windows_rig.py's seventh part runs it) --------

# The pipe's list: the system all; the signed-in users read, write, read its attributes and its list, and wait on it -
# not FILE_APPEND_DATA (on a pipe: making an instance) nor FILE_WRITE_ATTRIBUTES; its owner the system; protected.
USERS_RIGHTS = 0x0012008B      # FILE_READ_DATA|FILE_WRITE_DATA|FILE_READ_EA|FILE_READ_ATTRIBUTES|READ_CONTROL|SYNCHRONIZE
PIPE_LIST = "O:SYG:SYD:P(A;;GA;;;SY)(A;;0x%08x;;;AU)" % USERS_RIGHTS
CLIENT_RIGHTS = 0x0012008B     # the app asks no more than the list gives
PIPE_ACCESS_DUPLEX, OVERLAPPED, FIRST_INSTANCE = 0x3, 0x40000000, 0x00080000
REJECT_REMOTE = 0x8            # PIPE_REJECT_REMOTE_CLIENTS
SQOS_IDENTIFICATION = 0x00110000   # SECURITY_SQOS_PRESENT | SECURITY_IDENTIFICATION
OPEN_EXISTING, INFINITE_NOT = 3, 0
IO_PENDING, PIPE_CONNECTED, BROKEN_PIPE, NO_MORE = 997, 535, 109, 232
WAIT_TIMEOUT, WAIT_OBJECT_0 = 0x102, 0
NOT_FOUND, PIPE_BUSY = 2, 231


def gone(code):
    """P4.5b (A-1): whether the system's code of a connect says a caller left before it was taken (as CPython's own
    listener of pipes takes ERROR_NO_DATA): ERROR_NO_DATA (232), ERROR_BROKEN_PIPE (109)."""
    return code in (NO_MORE, BROKEN_PIPE)


class WindowsPipes:
    """The pipe's calls through ctypes, each with its argtypes and restype; overlapped I/O, every wait bounded."""

    def __init__(self):
        import ctypes
        from ctypes import wintypes
        self.c, self.w = ctypes, wintypes
        k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        adv = ctypes.WinDLL("advapi32", use_last_error=True)
        H, D, B, P = wintypes.HANDLE, wintypes.DWORD, wintypes.BOOL, ctypes.c_void_p
        Overlapped, Attributes = self.Overlapped, self.Attributes = pipe_structures(ctypes, wintypes)

        def fn(dll, name, restype, *argtypes):
            f = getattr(dll, name)
            f.restype, f.argtypes = restype, list(argtypes)
            return f
        ptr = ctypes.POINTER
        self.CreateNamedPipeW = fn(k32, "CreateNamedPipeW", H, wintypes.LPCWSTR, D, D, D, D, D, D, ptr(Attributes))
        self.ConnectNamedPipe = fn(k32, "ConnectNamedPipe", B, H, ptr(Overlapped))
        self.CreateFileW = fn(k32, "CreateFileW", H, wintypes.LPCWSTR, D, D, P, D, D, H)
        self.WaitNamedPipeW = fn(k32, "WaitNamedPipeW", B, wintypes.LPCWSTR, D)
        self.ReadFile = fn(k32, "ReadFile", B, H, P, D, ptr(D), ptr(Overlapped))
        self.WriteFile = fn(k32, "WriteFile", B, H, P, D, ptr(D), ptr(Overlapped))
        self.GetOverlappedResult = fn(k32, "GetOverlappedResult", B, H, ptr(Overlapped), ptr(D), B)
        self.CancelIoEx = fn(k32, "CancelIoEx", B, H, ptr(Overlapped))
        self.CreateEventW = fn(k32, "CreateEventW", H, P, B, B, wintypes.LPCWSTR)
        self.WaitForSingleObject = fn(k32, "WaitForSingleObject", D, H, D)
        self.CloseHandle = fn(k32, "CloseHandle", B, H)
        self.LocalFree = fn(k32, "LocalFree", P, P)
        self.GetCurrentThread = fn(k32, "GetCurrentThread", H)
        self.ConvertStringSecurityDescriptorToSecurityDescriptorW = fn(
            adv, "ConvertStringSecurityDescriptorToSecurityDescriptorW", B, wintypes.LPCWSTR, D, ptr(P), ptr(D))
        self.ImpersonateNamedPipeClient = fn(adv, "ImpersonateNamedPipeClient", B, H)
        self.RevertToSelf = fn(adv, "RevertToSelf", B)
        self.OpenThreadToken = fn(adv, "OpenThreadToken", B, H, D, B, ptr(H))
        self.GetTokenInformation = fn(adv, "GetTokenInformation", B, H, ctypes.c_int, P, D, ptr(D))
        self.ConvertSidToStringSidW = fn(adv, "ConvertSidToStringSidW", B, P, ptr(wintypes.LPWSTR))
        self.GetSecurityInfo = fn(adv, "GetSecurityInfo", D, H, ctypes.c_int, D, ptr(P), ptr(P), ptr(P), ptr(P),
                                  ptr(P))
        self.ConvertSecurityDescriptorToStringSecurityDescriptorW = fn(   # P4.5b (A-8): the rig reads the list
            adv, "ConvertSecurityDescriptorToStringSecurityDescriptorW", B, P, D, D, ptr(wintypes.LPWSTR), ptr(D))
        self.invalid = ctypes.c_void_p(-1).value

    def error(self, call):
        code = self.c.get_last_error()
        failure = OSError("%s answered %d" % (call, code))
        failure.winerror = code
        return failure

    def make(self, name, first):
        """An instance of the pipe, ours: the first (no other may be there) or a following one."""
        c = self.c
        descriptor = c.c_void_p()
        if not self.ConvertStringSecurityDescriptorToSecurityDescriptorW(PIPE_LIST, 1, c.byref(descriptor), None):
            raise self.error("ConvertStringSecurityDescriptorToSecurityDescriptorW")
        try:
            attributes = self.Attributes(c.sizeof(self.Attributes), descriptor, False)
            mode = PIPE_ACCESS_DUPLEX | OVERLAPPED | (FIRST_INSTANCE if first else 0)
            handle = self.CreateNamedPipeW(name, mode, REJECT_REMOTE, CALLERS_MOST + 2, ANSWER_MOST, REQUEST_MOST * 4,
                                           0, c.byref(attributes))
        finally:
            self.LocalFree(descriptor)
        if not handle or handle == self.invalid:
            raise self.error("CreateNamedPipeW")
        return handle

    def _overlapped(self):
        event = self.CreateEventW(None, True, False, None)
        if not event:
            raise self.error("CreateEventW")
        ov = self.Overlapped()
        ov.hEvent = event
        return ov

    def _finish(self, handle, ov, started, call, until, stop=None):
        """An overlapped call's end, waited for in steps of at most a second, to the bound; at the bound (or the stop)
        it is cancelled and its end waited for, so that nothing of it is left. The bytes it moved."""
        c, w = self.c, self.w
        moved = w.DWORD(0)
        try:
            if not started:
                code = c.get_last_error()
                if code == PIPE_CONNECTED:
                    return 0
                if code != IO_PENDING:
                    failure = OSError("%s answered %d" % (call, code))
                    failure.winerror = code
                    raise failure
                while True:
                    left = until - time.monotonic() if until is not None else 1.0
                    if left <= 0 or (stop is not None and stop()):
                        self.CancelIoEx(handle, c.byref(ov))
                        self.GetOverlappedResult(handle, c.byref(ov), c.byref(moved), True)
                        raise TimeoutError("%s did not end within its bound" % call)
                    if self.WaitForSingleObject(ov.hEvent, int(min(left, 1.0) * 1000)) == WAIT_OBJECT_0:
                        break
            if not self.GetOverlappedResult(handle, c.byref(ov), c.byref(moved), False):
                raise self.error(call)
            return moved.value
        finally:
            self.CloseHandle(ov.hEvent)

    def connected(self, handle, stop):
        """A caller connected to this instance (True), the stop asked (False), or (P4.5b, A-1) a caller that opened
        the pipe and left before it was taken (None: ERROR_NO_DATA, or the pipe broken) - one caller gone."""
        ov = self._overlapped()
        started = self.ConnectNamedPipe(handle, self.c.byref(ov))
        try:
            self._finish(handle, ov, started, "ConnectNamedPipe", None, stop)
        except TimeoutError:
            return False
        except OSError as exc:
            if gone(getattr(exc, "winerror", None)):
                return None
            raise
        return True

    def read(self, handle, most, until):
        c = self.c
        buffer = c.create_string_buffer(most)
        ov = self._overlapped()
        started = self.ReadFile(handle, buffer, most, None, c.byref(ov))
        try:
            got = self._finish(handle, ov, started, "ReadFile", until)
        except OSError as exc:
            if getattr(exc, "winerror", None) in (BROKEN_PIPE, NO_MORE):
                return b""
            raise
        return buffer.raw[:got]

    def write(self, handle, data, until):
        c = self.c
        buffer = c.create_string_buffer(data, len(data))
        ov = self._overlapped()
        started = self.WriteFile(handle, buffer, len(data), None, c.byref(ov))
        self._finish(handle, ov, started, "WriteFile", until)

    def drained(self, handle, until):
        """The caller's close waited for, within the bound: its answer read before the instance is closed."""
        try:
            while self.read(handle, 64, until):
                pass
        except (OSError, TimeoutError):
            pass

    def caller(self, handle):
        """The text of the caller's account, by its token as the system gives it (the identification level the
        app asks), or None. Where the service's own thread cannot be given back its own token, the thread ends here."""
        c, w = self.c, self.w
        if not self.ImpersonateNamedPipeClient(handle):
            return None
        token = w.HANDLE()
        try:
            opened = self.OpenThreadToken(self.GetCurrentThread(), 0x0008, True, c.byref(token))   # TOKEN_QUERY
        finally:
            if not self.RevertToSelf():   # never go on as another
                raise SystemExit("the service's thread could not take back its own token")
        if not opened:
            return None
        try:
            return self.token_user(token)
        finally:
            self.CloseHandle(token)

    def token_user(self, token):
        c, w = self.c, self.w
        size = w.DWORD(0)
        self.GetTokenInformation(token, 1, None, 0, c.byref(size))   # TokenUser: its size first
        if not 0 < size.value <= 4096:
            return None
        buffer = c.create_string_buffer(size.value)
        if not self.GetTokenInformation(token, 1, buffer, size.value, c.byref(size)):
            return None
        return self.sid_text(c.c_void_p.from_buffer(buffer).value)

    def sid_text(self, sid):
        c, w = self.c, self.w
        if not sid:
            return None
        text = w.LPWSTR()
        if not self.ConvertSidToStringSidW(sid, c.byref(text)):
            return None
        try:
            return text.value
        finally:
            self.LocalFree(text)

    # the app's side

    def opened(self, name, until):
        """The app's end of the pipe, asking no more than the list gives and letting the service identify it alone
        (never act as it): a handle, or OSError (winerror 2: no pipe; 231: busy past the bound)."""
        while True:
            handle = self.CreateFileW(name, CLIENT_RIGHTS, 0, None, OPEN_EXISTING, OVERLAPPED | SQOS_IDENTIFICATION,
                                      None)
            if handle and handle != self.invalid:
                return handle
            failure = self.error("CreateFileW")
            left = until - time.monotonic()
            if failure.winerror != PIPE_BUSY or left <= 0:
                raise failure
            self.WaitNamedPipeW(name, int(min(left, 1.0) * 1000))

    def owner(self, handle):
        """The text of the owner of the object the handle is of, by the system's word, or None."""
        c = self.c
        owner, descriptor = c.c_void_p(), c.c_void_p()
        code = self.GetSecurityInfo(handle, 6, 1, c.byref(owner), None, None, None, c.byref(descriptor))   # kernel
        if code != 0:   # object; OWNER_SECURITY_INFORMATION
            return None
        try:
            return self.sid_text(owner.value)
        finally:
            self.LocalFree(descriptor)

    def list_text(self, handle):
        """P4.5b (A-8): the owner and the list of who may do what of the object the handle is of, as the system says
        it (its descriptor's string form), or None."""
        c, w = self.c, self.w
        descriptor = c.c_void_p()
        if self.GetSecurityInfo(handle, 6, 0x1 | 0x4, None, None, None, None, c.byref(descriptor)) != 0:   # owner
            return None   # and the list (DACL)
        try:
            text = w.LPWSTR()
            if not self.ConvertSecurityDescriptorToStringSecurityDescriptorW(descriptor, 1, 0x1 | 0x4, c.byref(text),
                                                                              None):
                return None
            try:
                return text.value
            finally:
                self.LocalFree(text)
        finally:
            self.LocalFree(descriptor)

    def close(self, handle):
        if handle:
            self.CloseHandle(handle)


def pipe_structures(ctypes, wintypes):
    """The system's OVERLAPPED and SECURITY_ATTRIBUTES, as ctypes structures."""
    class Overlapped(ctypes.Structure):
        _fields_ = [("Internal", ctypes.c_size_t), ("InternalHigh", ctypes.c_size_t), ("Offset", wintypes.DWORD),
                    ("OffsetHigh", wintypes.DWORD), ("hEvent", wintypes.HANDLE)]

    class Attributes(ctypes.Structure):
        _fields_ = [("nLength", wintypes.DWORD), ("lpSecurityDescriptor", ctypes.c_void_p),
                    ("bInheritHandle", wintypes.BOOL)]
    return Overlapped, Attributes


# --- decision 6: the app ------------------------------------------------------------------------------------------

class NotAnswered(Exception):
    """The service does not answer here: words of why."""


class NotBelieved(Exception):
    """The other end is not believed to be the system's: words of why."""


def socket_believed(folder, path, root=0, lstat=os.lstat):
    """Linux, before a word is believed: the folder's and the socket's owner the system's (root), the folder not
    written by others - else NotBelieved; NotAnswered where there is no socket."""
    try:
        place = lstat(folder)
    except FileNotFoundError:
        raise NotAnswered("there is no folder %s: the service has not opened its road here" % folder) from None
    if not stat.S_ISDIR(place.st_mode) or place.st_uid != root or place.st_mode & 0o022:
        raise NotBelieved("the folder %s is not the system's own, or others may write it" % folder)
    try:
        info = lstat(path)
    except FileNotFoundError:
        raise NotAnswered("there is no socket %s: the service has not opened its road here" % path) from None
    if not stat.S_ISSOCK(info.st_mode) or info.st_uid != root:
        raise NotBelieved("%s is not a socket of the system's own" % path)


def ask_socket(request, folder=RUN_DIR, root=0, seconds=CALLER_SECONDS):
    """Linux: one request asked of the service, the other end believed first: its answer (a dict)."""
    path = os.path.join(folder, SOCKET_NAME)
    socket_believed(folder, path, root)
    end = time.monotonic() + seconds
    conn = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    try:
        conn.settimeout(seconds)
        try:
            conn.connect(path)
        except OSError as exc:
            raise NotAnswered("the socket did not answer (%s)" % type(exc).__name__) from None
        uid = peer_uid(conn)
        if uid != root:
            raise NotBelieved("the listening end is not the system's own account (it is another's)")
        try:
            conn.settimeout(max(0.01, end - time.monotonic()))   # ADR-0028 D-7: what is left
            conn.sendall(request)
            data = b""
            while not data.endswith(b"\n") and len(data) <= ANSWER_MOST:
                left = end - time.monotonic()
                if left <= 0:
                    raise NotAnswered("the service did not answer within %d s" % seconds)
                conn.settimeout(left)
                got = conn.recv(ANSWER_MOST + 1 - len(data))
                if not got:
                    break
                data += got
        except OSError as exc:
            raise NotAnswered("the service did not answer (%s)" % type(exc).__name__) from None
    finally:
        conn.close()
    return answer_read(data, request)


def ask_pipe(request, name=PIPE_NAME, seconds=CALLER_SECONDS, pipes=None):
    """Windows: one request asked of the service, the pipe's owner believed first: its answer (a dict)."""
    end = time.monotonic() + seconds
    try:
        pipes = pipes or WindowsPipes()
        handle = pipes.opened(name, end)
    except OSError as exc:
        raise NotAnswered("the pipe did not answer (%s)" % (getattr(exc, "winerror", None) or type(exc).__name__)) \
            from None
    try:
        owner = pipes.owner(handle)
        if owner != SYSTEM_SID:
            raise NotBelieved("the pipe's owner is not the system's account (%s)" % (
                "not read" if owner is None else "another" if not owner.startswith("S-1-5-") or "-21-" in owner
                else owner))
        try:
            pipes.write(handle, request, end)
            data = b""
            while not data.endswith(b"\n") and len(data) <= ANSWER_MOST:
                got = pipes.read(handle, ANSWER_MOST + 1 - len(data), end)
                if not got:
                    break
                data += got
        except (OSError, TimeoutError) as exc:
            raise NotAnswered("the service did not answer (%s)" % type(exc).__name__) from None
    finally:
        pipes.close(handle)
    return answer_read(data, request)


def answer_read(data, request):
    """An answer of the service's form to this request, or NotAnswered."""
    try:
        got = json.loads(data.decode("ascii")) if data.endswith(b"\n") and len(data) <= ANSWER_MOST else None
    except (ValueError, UnicodeDecodeError, RecursionError):
        got = None
    if not isinstance(got, dict) or got.get("v") != 1 or got.get("answer") != request.split(b" ")[0].strip().decode(
            "ascii") or got.get("service") != "runs":
        raise NotAnswered("what came back is not an answer of the service's form")
    return got


def ask(request, folder=None, system=None, pipe=None):
    """One request asked by the app of the service on this system: its answer, NotAnswered or NotBelieved."""
    if (system or os.name) == "nt":
        return ask_pipe(request, pipe or PIPE_NAME)
    return ask_socket(request, folder or RUN_DIR)


def read_upto(home=None):
    """The number the app read up to and the service's start it is of, from the person's own folder."""
    path = os.path.join(home or os.path.expanduser("~"), READ_DIR, READ_NAME)
    try:
        with open(path, "rb") as handle:
            doc = json.loads(handle.read(READ_FILE_MOST).decode("ascii"))
        number = doc.get("n")
        if isinstance(number, bool) or not isinstance(number, int) or not 0 <= number <= NUMBER_MOST:
            return None, 0
        return doc.get("since") if isinstance(doc.get("since"), str) else None, number
    except (OSError, ValueError, UnicodeDecodeError, RecursionError, AttributeError):
        return None, 0


def keep_upto(since, number, home=None):
    """The number read up to kept in the person's own folder (made 0700 where it is not; the file 0600)."""
    folder = os.path.join(home or os.path.expanduser("~"), READ_DIR)
    os.makedirs(folder, 0o700, exist_ok=True)
    path = os.path.join(folder, READ_NAME)
    temp = "%s.%s.new" % (path, secrets.token_hex(8))
    fd = os.open(temp, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_BINARY", 0),
                 0o600)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(json.dumps({"n": number, "since": since}, sort_keys=True).encode("ascii"))
        os.replace(temp, path)
    except OSError:
        try:
            os.remove(temp)
        except OSError:
            pass
        raise


def state_lines(got):
    """The state, in words; ADR-0021 decision 9: and the collections of this machine's watcher's lines, each its
    fixed line, whatever the policy shows."""
    lines = ["the service runs since %s; it last looked at %s; the engine's watch: %s" % (
        printable(got.get("since"), 32) or "?", printable(got.get("looked"), 32) or "not yet",
        printable(got.get("watch"), 32) or "not said")]
    for line in collected_of(got):
        lines.append(line)
    if got.get("not_shown"):
        lines.append(printable(got["not_shown"], 120))
    else:
        level = {"all": "every finding", "high": "findings of high severity alone",
                 "none": "no finding"}.get(got.get("shown"), "not said")
        lines.append("shown here: %s%s" % (level, "; a reach of a protected place always" if got.get(
            "places_always") else ""))
    return lines


def collected_of(got):
    """ADR-0021 decision 9: the collection lines an answer carries, each bounded and printable."""
    said = got.get("collected") if isinstance(got, dict) else None
    return [printable(line, 400) for line in said[:COLLECTED_MOST] if printable(line, 400)] if isinstance(
        said, list) else []


def parse_time(text):
    """A time of the one written form, in seconds since 1970 (None where it is not of it)."""
    try:
        return calendar.timegm(time.strptime(text[:19], "%Y-%m-%dT%H:%M:%S")) if isinstance(text, str) and len(
            text) == 24 and text.endswith("Z") else None
    except ValueError:
        return None


def notice_line(notice):
    """A notice, in words: its number, when, its level, its rule and words, its agent and its place."""
    words = printable(notice.get("words"), WORDS_MOST)
    place = printable(notice.get("place"), PLACE_MOST)
    return "notice %s at %s: [%s] %s%s; the agent %s%s" % (
        notice.get("n"), printable(notice.get("at"), 32) or "?", printable(notice.get("level"), 16) or "?",
        printable(notice.get("rule"), RULE_MOST) or "?", " - %s" % words if words else "",
        printable(notice.get("agent"), AGENT_MOST) or "not named",
        '; the place "%s"' % place if place and place != PLACE_UNREAD else "; %s" % place if place else "")


def tip_of(kind, lines, told=0, latest=None):
    """P4.6 (ADR-0015 C-4): the icon's tip, the state in one line of at most TIP_MOST characters. kind: "answered",
    "not answered", "not believed" or "none" (a policy that shows none); lines: the state's lines (state_lines) where
    answered; told: the notices said since the command began. Under a policy that shows none, the one fixed line.
    P4.6b (D-3): latest - the latest of "not answered", "not believed" and "no notifier" that stands - is what it says
    first. Pure."""
    if kind == "none":
        return printable("Raqib 2: " + NOT_SHOWN, TIP_MOST)
    if latest == "not believed" or kind == "not believed":
        text = "NOT BELIEVED: the other end is not the system's service"
    elif latest == "not answered" or kind == "not answered":
        text = "NOT ANSWERED: whether anything was found here is not known"
    elif kind != "answered":
        text = "looking"
    elif NOT_SHOWN in (lines or ()):
        text = NOT_SHOWN
    else:
        text = "the service runs; %d notice(s) since this began" % told
    if latest == "no notifier" and kind == "answered":
        text = "no notifier of the system's here: notices in this menu alone; " + text
    return printable("Raqib 2: " + text, TIP_MOST)


SCRUBBED = re.compile(r"\S*[/\\]\S*|S-1-[0-9-]+")


def said_line(text):
    """D-3: a line of the kept command as its own file keeps it - one line, printable, bounded; anything that looks like
    a path or an account's identifier said as such, never itself. Pure."""
    text = SCRUBBED.sub(lambda m: "(an identifier)" if m.group(0).startswith("S-1-") else "(a path)", str(text))
    return printable(text, SAID_LINE_MOST)


class SaidFile:
    """P4.6b (ADR-0015 D-3): where the kept command has no console (started at sign-in by the interpreter without one),
    its own lines - the last SAID_LINES alone, each a said_line - in one file of the person's own folder (SAID_NAME in
    READ_DIR, made 0700; the file 0600), written whole at each line. Nothing it would not say anyway. Left (T-10): any
    program of that user can read or change it. A fault of writing it is kept (fault) and never ends the command."""

    def __init__(self, home=None, now=None):
        self.home, self.now = home, now or time.time
        self.lines = collections.deque(maxlen=SAID_LINES)
        self.fault = None

    def path(self):
        return os.path.join(self.home or os.path.expanduser("~"), READ_DIR, SAID_NAME)

    def add(self, text):
        self.lines.append("%s %s" % (written(self.now()), said_line(text)))
        folder = os.path.dirname(self.path())
        temp = "%s.%s.new" % (self.path(), secrets.token_hex(8))
        try:
            os.makedirs(folder, 0o700, exist_ok=True)
            fd = os.open(temp, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0) |
                         getattr(os, "O_BINARY", 0), 0o600)
            with os.fdopen(fd, "wb") as handle:
                handle.write(("".join(line + "\n" for line in self.lines)).encode("ascii", "replace"))
            os.replace(temp, self.path())
            self.fault = None
        except OSError as exc:
            self.fault = type(exc).__name__
            try:
                os.remove(temp)
            except OSError:
                pass


def menu_of(lines, recent, kind=None):
    """C-4: the icon's menu - the state's lines, the last ICON_NOTICES notices (or that there was none), and the item
    that ends the command: [(id, label)], an id of 0 a line said, None a separator (the engine's tray.given_entries
    makes them safe to show). P4.6b (D-6): under a policy that shows none (kind "none"), the one fixed line alone and
    the item that ends. Pure."""
    if kind == "none":
        return [(0, NOT_SHOWN), None, (ICON_END, "End this command (nothing starts it again before your next sign-in)")]
    items = [(0, part) for line in lines or ("looking",) for part in str(line).split("; ")] + [None]   # short lines
    shown = list(recent or ())[-ICON_NOTICES:]
    items += [(0, line) for line in shown] or [(0, "no notice since this command began")]
    return items + [None, (ICON_END, "End this command (nothing starts it again before your next sign-in)")]


def engine_tray(on_action, menu, tip):
    """C-4: the engine's own tray icon (raqib.tray), its menu the app's own; ImportError where the engine is not here."""
    from raqib import tray
    return tray.Tray(on_action, tip=tip, menu=menu, actions={ICON_END: "quit"}, left="menu")


class _Nowhere:
    """C-3: the output of an app started with no console (the interpreter without one gives it none)."""

    def write(self, _text):
        return 0

    def flush(self):
        pass


class App:
    """The status app (decision 6): run as the person, with no right."""

    def __init__(self, out=None, home=None, folder=None, system=None, pipe=None, asker=None, notifier=None,
                 sleep=None, mono=None, icon=None):
        self.out = out if out is not None else sys.stdout if sys.stdout is not None else _Nowhere()
        self.home, self.folder, self.system, self.pipe = home, folder, system, pipe
        # D-3: no console of its own (sys.stdout None: the interpreter without one) - its lines kept in a file
        self.said = SaidFile(home) if out is None and sys.stdout is None else None
        self.latest = None   # D-3: the latest of not answered, not believed, no notifier, that stands
        self.icon_holes = 0   # D-3: the icon's holes said so far
        self.asker = asker or (lambda request: ask(request, self.folder, self.system, self.pipe))
        self.end_asked = threading.Event()   # C-4: the icon's menu ends the command
        self.notifier, self.mono = notifier, mono or time.monotonic
        self.sleep = sleep or (lambda seconds: self.end_asked.wait(seconds))
        self.condition = None
        self.icon = icon   # C-4: a maker of the icon (on_action, menu, tip); the engine's tray where None
        self.view = ("looking", ("looking",), ())   # C-4: (kind, the state's lines, the last notices), read by the icon
        self.told = 0
        self.collected_seen, self.collected_new = collections.OrderedDict(), []   # ADR-0021: collections said

    def collected_fresh(self, state):
        """ADR-0021 decision 9, A-15: the collections' lines of the state not said before - one notice for a collection,
        not one a part - and what the status keeps of them, bounded (ADR-0022 A-20, G-7: the one place of it)."""
        fresh = [line for line in collected_of(state) if line.split(": ", 2)[:2] and line.rsplit(":", 1)[0] not in
                 self.collected_seen]
        for line in fresh:
            self.collected_seen[line.rsplit(":", 1)[0]] = True
        while len(self.collected_seen) > COLLECTED_MOST * 4:
            self.collected_seen.popitem(last=False)
        return fresh

    def say(self, text):
        if self.said is not None:   # D-3: no console - its own file, the last lines alone
            self.said.add(text)
            return
        try:
            self.out.write("raqib2 status: %s\n" % text)
            self.out.flush()
        except (OSError, ValueError):
            pass

    def look(self, keep=False):
        """One look: (the code, the notices new). The road's condition said where it changed (always, once)."""
        try:
            state = self.asker(b"state\n")
            since, upto = read_upto(self.home)
            again = None
            if since is not None and since != state.get("since") and not state.get("not_shown"):
                again = "the service started again at %s: earlier notices are not kept" % (
                    printable(state.get("since"), 32) or "?")   # P4.5b (A-10, Q-6): said, its numbers begin again
            numbered = state.get("numbered")   # D-6 (G-1): the service's own word that your numbers began again
            begun = (isinstance(numbered, int) and not isinstance(numbered, bool) and numbered < upto) if (
                "numbered" in state) else (isinstance(state.get("newest"), int) and state["newest"] < upto)
            if since == state.get("since") and begun and not state.get("not_shown"):
                again = "the service's numbers of your notices began again: they are read from the first"
            if since != state.get("since") or begun:
                upto = 0   # another start of the service, or (A-3) your own numbers begun again: read from the first
            got = self.asker(("notices %d\n" % upto).encode("ascii")) if not state.get("not_shown") else state
        except NotBelieved as exc:   # D-5: the menu and the file say the kind alone; a console its words
            words = ("NOT BELIEVED: the other end is not the system's service (%s): nothing it says is shown" % exc)
            self.changed(("not believed", str(exc)), words if self.said is None else NOT_BELIEVED_WORDS)
            self.view, self.latest = ("not believed", (NOT_BELIEVED_WORDS,), self.view[2]), "not believed"
            return NOT_BELIEVED, []
        except NotAnswered as exc:
            words = ("NOT ANSWERED: the service does not answer here (%s): whether anything was found on this machine "
                     "is not known - it is never \"nothing found\"" % exc)
            self.changed(("not answered", str(exc)), words if self.said is None else NOT_ANSWERED_WORDS)
            self.view, self.latest = ("not answered", (NOT_ANSWERED_WORDS,), self.view[2]), "not answered"
            return NOT_ANSWERED, []
        if self.latest in ("not answered", "not believed"):
            self.latest = None   # answered again: it no longer stands
        lines = state_lines(state)
        self.changed(("answered", tuple(lines[1:])), None, lines)
        if again:
            self.say(again)
        notices = [n for n in got.get("notices") or () if isinstance(n, dict) and isinstance(n.get("n"), int)]
        for notice in notices:
            self.say(notice_line(notice))
        self.told += len(notices)   # C-4: what the icon shows, one tuple replaced whole (its thread reads it)
        self.collected_new = self.collected_fresh(state)
        if state.get("not_shown"):   # D-6: under none the menu holds the one fixed line alone, whatever it held
            self.view = ("none", (NOT_SHOWN,) + tuple(collected_of(state)), ())   # ADR-0021: and what was collected
        else:
            self.view = ("answered", tuple(lines), (self.view[2] + tuple(notice_line(n) for n in notices))[
                -ICON_NOTICES:])
        if got.get("let_go"):   # D-6 (G-2): told once, with the count
            self.say("%d earlier notice(s) of yours were let go by the service's bound of the people it keeps "
                     "notices for: they are not shown" % got["let_go"])
        if got.get("more"):
            self.say("%d more notices wait past the answer's bound: they come at the next look" % got["more"])
        if got.get("dropped") and not keep:
            self.say("%d earlier notices of yours were left out by the service's bound" % got["dropped"])
        newest = max([n["n"] for n in notices] + [upto])
        if not state.get("not_shown"):
            try:
                keep_upto(state.get("since"), newest, self.home)
            except OSError as exc:
                self.say("the number read up to could not be kept in your folder (%s): the same notices may be said "
                         "again" % type(exc).__name__)
        if not keep:
            self.say("%d new; read up to %d" % (len(notices), newest) if not state.get("not_shown") else
                     "nothing of findings is said here")
        return ANSWERED, notices

    def changed(self, condition, words, lines=None):
        if condition == self.condition and self.condition is not None:
            return
        self.condition = condition
        for line in ([words] if words else []) + list(lines or ()):
            self.say(line)

    def once(self):
        return self.look()[0]

    def kept(self, looks=None):
        """Kept running: a look every EVERY seconds, each new notice handed to the system's notifier through the
        engine's; looks bounds them (a test's)."""
        notifier = self.notifier if self.notifier is not None else engine_notifier()
        if notifier is None or getattr(notifier, "backend", "terminal") in ("terminal", "off"):
            self.say("this session has no notifier of the system's (%s): notices are said here, in this window, alone"
                     % (getattr(notifier, "reason", None) or "the engine's notifier is not here"))
            notifier, self.latest = None, "no notifier"   # D-3: the tip says it while it stands
        icon = self.icon_up()
        tip = None
        done = 0
        try:
            while (looks is None or done < looks) and not self.end_asked.is_set():
                _code, notices = self.look(keep=True)
                if notifier is None and self.latest is None:
                    self.latest = "no notifier"   # D-3: it stands again once the service answers
                if icon is not None:
                    now = tip_of(self.view[0], self.view[1], self.told, self.latest)
                    if now != tip:
                        tip = now
                        icon.set_tip(tip)   # C-4: the state in a line, at each change
                    self.icon_said(icon)
                for notice in notices:
                    if notifier is not None:
                        self.handed(notifier, notice)
                for line in self.collected_new:   # ADR-0021 decision 9: a notice of a collection, to each person
                    if notifier is not None and notifier.notify("COLLECTED", line[:200], self.mono(),
                                                                limit_id="collected %s" % line[:120]) != "sent":
                        self.say("a collection's notice was not shown by the system's notifier")
                if notifier is not None:   # P4.5b (A-2): what the notifier folded, handed on in its time
                    for event, count, status in notifier.tick(self.mono()) or ():
                        if status != "sent":
                            self.say("%d notice(s) of %s held back by the system's notifier were not shown by it "
                                     "(%s)" % (count, printable(event, RULE_MOST), status))
                done += 1
                if (looks is None or done < looks) and not self.end_asked.is_set():
                    self.sleep(EVERY)
        except KeyboardInterrupt:
            pass
        finally:
            if notifier is not None:   # A-2: closed at the app's end (its files of text removed)
                try:
                    notifier.close()
                except Exception as exc:   # said, never the app's end
                    self.say("the system's notifier could not be closed (%s)" % type(exc).__name__)
            if icon is not None:   # C-4: the icon goes with the command
                try:
                    icon.stop()
                except Exception as exc:
                    self.say("its icon could not be taken away (%s)" % type(exc).__name__)
                self.icon_said(icon)
            if self.end_asked.is_set():
                self.say("ended from its icon's menu")
            self.say(ENDED_WORDS)   # C-3: said as it ends
        return ANSWERED

    def icon_up(self):
        """C-4: on Windows the engine's own tray icon where the session has one; else said, and the command goes on
        without one. None, or the icon (start() None, set_tip, stop)."""
        if (self.system or os.name) != "nt":
            self.say("no icon: there is none on Linux in this number - no one way serves the desktops (ADR-0015 C-4) - "
                     "nor on any system but Windows; this command goes on without one")
            return None
        try:
            icon = (self.icon or engine_tray)(self.on_icon, self.icon_menu, tip_of("looking", ()))
            why = icon.start()
        except Exception as exc:   # the engine absent, or its tray not made: no tray, said
            icon, why = None, "the engine's tray could not be made (%s)" % type(exc).__name__
        if why is not None:
            self.say("no icon: this session gives no tray (%s); this command goes on without one" % printable(why, 200))
            return None
        self.say("its icon is in this session's tray: its tip says the state; its menu the state, the last notices, "
                 "and an item that ends this command")
        return icon

    def icon_said(self, icon):
        """D-3: the icon's holes said as they come, not at the end alone (at most ICON_NOTICES of them); an icon that
        went away said once."""
        holes = list(getattr(icon, "holes", None) or ())
        for hole in holes[self.icon_holes:ICON_NOTICES]:
            self.say("its icon: %s" % printable(hole, 200))
        self.icon_holes = max(self.icon_holes, min(len(holes), ICON_NOTICES))

    def on_icon(self, action):
        """C-4: what the icon's menu chose (on the tray's own thread: it only sets the end asked)."""
        if action == "quit":
            self.end_asked.set()

    def icon_menu(self):
        """C-4: the menu, made from the view the last look left (one tuple, read whole on the tray's thread)."""
        kind, lines, recent = self.view
        return menu_of(lines, recent, kind)

    def handed(self, notifier, notice):
        """P4.5b (A-2): one notice handed to the system's notifier under a limit of its own, so that no notice is folded
        into another and left; what the notifier answered, where it is not shown, said in a line."""
        rule = str(notice.get("rule"))
        where = "%s%s" % (notice.get("level"), ", place %s" % notice["place"] if notice.get("place") else "")
        status = notifier.notify(rule, where, self.mono(), limit_id="%s %s" % (rule, notice.get("n")),
                                 subject=notice.get("agent"))
        if status != "sent":
            holes = getattr(notifier, "holes", None) or [{}]
            said = printable((holes[-1] or {}).get("detail"), 200) if status == "failed" else None
            self.say("notice %s was not shown by the system's notifier: %s%s" % (
                notice.get("n"), status, " (%s)" % said if said else ""))
        return status


def engine_notifier():
    """The engine's own notifier for this session, or None where the engine is not here."""
    try:
        from raqib import notify
    except ImportError:
        return None
    return notify.Notifier("raqib2", host=True)


def main(args):
    """`raqib2 status [--keep]`: once, the state and what is new, ended by its code; kept running with --keep."""
    app = App(folder=getattr(args, "socket_folder", None))
    if getattr(args, "keep", False):
        return app.kept()
    return app.once()
