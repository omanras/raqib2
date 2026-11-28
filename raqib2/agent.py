"""The agent's sending (ADR-0004 decisions 1, 2 and 6): the endpoint's side, the standard library alone. It imports
nothing of raqib2/server/ and nothing of the engine; it reads the engine's own event file and never writes it.

Enrolment: `raqib2 agent enrol --server URL --token TOKEN [--name NAME] [--ca FILE]` gives the token, a name (the
machine's own unless said), the system and the engine's version; the credential the server answers is kept in a
file of its own, CREDENTIAL, that others cannot read (mode 0600; on Windows its protection is not measured).

The wire: https alone, its certificate verified by the system's own store or by --ca FILE; plain http for a
loopback address alone. No redirect is followed. A request carries the credential and no cookie.

Sending: `raqib2 agent run [--once]` reads the engine's file from a cursor - the file (its device, its number, a
digest of its first bytes), the place in it, the count of lines passed and the run (an id the agent makes when it
begins a file) - kept in the state file, STATE. It sends whole lines in batches (LINES_MOST, BODY_MOST) and beats.
The cursor follows the server's count, never its own. The engine's file is the queue: offline, the agent holds no
more than a batch in memory and asks again after a wait that grows to WAIT_MOST, with a random part. A file cut
short, replaced or gone is a gap, said with the next beat (rule 4); a line longer than one request carries is
said to the server as a gap of its own, by its size and digest, and passed.

`raqib2 agent status` says, from the state file alone: enrolled to which server and as what name, last sent, the
server's last answer, lines waiting, the last fault. A credential withdrawn is "not enrolled any more". The agent
does not start the engine. now() is the one function that reads a clock, and sleep() the one that waits: tests
replace both, and give the agent a transport that calls the app in process.
"""

import base64
import hashlib
import http.client
import importlib.metadata
import ipaddress
import json
import os
import platform
import random
import secrets
import ssl
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

API = "/api/v1/"
STATE, CREDENTIAL = "state.json", "credential"
HOME = os.path.join(os.path.expanduser("~"), ".raqib2-agent")
EVENTS = os.path.join(os.path.expanduser("~"), ".raqib", "host", "events.jsonl")   # the engine's own (watch --host)
LINES_MOST = 500               # decision 3: the lines of one request
BODY_MOST = 1024 * 1024        # decision 3: the bytes of one request
ENVELOPE = 4096                # what a body holds beside its lines
LINE_MOST = (BODY_MOST - ENVELOPE) // 4 * 3   # the longest line one request carries, as base64
BEAT = 60                      # decision 4: seconds, unless said
POLL = 2                       # seconds between two looks at the engine's file, when all went well
WAIT_FIRST, WAIT_MOST = 5, 300   # decision 6: the wait after a failure grows to five minutes
HEAD = 4096                    # the first bytes of the file a cursor keeps a digest of
GAPS_MOST = 64                 # the gaps kept to be said; past them one more says how many were dropped
TIMEOUT = 30
ANSWER_MOST = 1024 * 1024
NOT_ENROLLED = "not enrolled any more"
NOT_MEASURED = "on Windows the protection of the credential's file is not measured (ADR-0004 decision 2)"


class Fault(Exception):
    """A refusal of the agent's own, in words."""


class Withdrawn(Exception):
    """The server said the credential is withdrawn: not enrolled any more."""


def now():
    """The agent's clock: the one function of the agent that reads one."""
    return time.time()


def sleep(seconds):
    """The agent's wait: the one function of the agent that waits."""
    time.sleep(seconds)


def written(t):
    return time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime(t)) + ".%03dZ" % (int(t * 1000) % 1000)


def server_url(text):
    """Decision 1: an https address, or plain http to a loopback address alone; scheme and host, nothing after."""
    parts = urllib.parse.urlsplit(text or "")
    if not parts.hostname or "@" in parts.netloc or parts.path not in ("", "/") or parts.query or parts.fragment:
        raise Fault("--server: the console's address, scheme and host alone, as https://console.example")
    if parts.scheme == "http":
        try:
            loopback = ipaddress.ip_address(parts.hostname).is_loopback
        except ValueError:
            loopback = False
        if not loopback:
            raise Fault("--server: plain http is taken for a loopback address alone; give an https address")
    elif parts.scheme != "https":
        raise Fault("--server: an https address")
    return parts.scheme + "://" + parts.netloc


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def transport_for(server, ca=None):
    """The wire: a function (method, url, headers, body) -> (status, body). https verifies the certificate by the
    system's own store, or by the file ca; no proxy is used for a loopback address; no redirect is followed."""
    handlers = [NoRedirect()]
    if server.startswith("https:"):
        handlers.append(urllib.request.HTTPSHandler(context=ssl.create_default_context(cafile=ca)))
    else:
        handlers.append(urllib.request.ProxyHandler({}))
    opener = urllib.request.build_opener(*handlers)

    def send(method, url, headers, body):
        request = urllib.request.Request(url, data=body, headers=headers, method=method)
        try:
            with opener.open(request, timeout=TIMEOUT) as got:
                return got.status, got.read(ANSWER_MOST + 1)
        except urllib.error.HTTPError as exc:
            return exc.code, exc.read(ANSWER_MOST + 1)
    return send


def engine_version():
    try:
        return importlib.metadata.version("raqib")[:64]
    except importlib.metadata.PackageNotFoundError:
        return "not installed"


def system():
    return (platform.system() or "unknown").lower()[:64]


def write_private(path, data):
    """A file others cannot read (mode 0600 where the system has modes), written whole or not at all."""
    temp = path + ".new"
    fd = os.open(temp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    try:
        os.write(fd, data)
        os.fsync(fd)
    finally:
        os.close(fd)
    if os.name != "nt":
        os.chmod(temp, 0o600)
    os.replace(temp, path)


def head_of(path, size):
    with open(path, "rb") as handle:
        return hashlib.sha256(handle.read(size)).hexdigest()


class Agent:
    """The agent over its home folder (its state file and its credential's file)."""

    def __init__(self, home=HOME, transport=None):
        self.home = home
        self.transport = transport
        self.state = self.load()
        self.most_lines, self.most_bytes = LINES_MOST, BODY_MOST

    # the state file

    def path(self, name):
        return os.path.join(self.home, name)

    def load(self):
        try:
            with open(self.path(STATE), "rb") as handle:
                state = json.loads(handle.read(ANSWER_MOST))
        except (OSError, ValueError):
            return None
        return state if isinstance(state, dict) else None

    def save(self):
        os.makedirs(self.home, mode=0o700, exist_ok=True)
        write_private(self.path(STATE), json.dumps(self.state, ensure_ascii=True, sort_keys=True).encode("ascii"))

    def credential(self):
        with open(self.path(CREDENTIAL), "rb") as handle:
            return handle.read(400).decode("ascii").strip()

    # the wire

    def send(self, path, given, credential):
        if self.transport is None:
            self.transport = transport_for(self.state["server"], self.state.get("ca"))
        body = json.dumps(given, ensure_ascii=True, separators=(",", ":")).encode("ascii")
        headers = {"content-type": "application/json"}
        if credential:
            headers["authorization"] = "Bearer " + credential
        status, data = self.transport("POST", self.state["server"] + API + path, headers, body)
        try:
            got = json.loads(data) if len(data) <= ANSWER_MOST else None
        except ValueError:
            got = None
        got = got if isinstance(got, dict) else {}
        self.state["answer"] = {"at": written(now()), "status": status, "word": str(got.get("word", ""))[:64]}
        if status == 403 and got.get("word") == "withdrawn":
            self.state["enrolled"], self.state["fault"] = False, NOT_ENROLLED
            raise Withdrawn()
        return status, got

    # decision 2: enrolment

    def enrol(self, server, token, name=None, ca=None, events=None):
        if self.state is not None and self.state.get("enrolled"):
            raise Fault("enrolled already to %s as %s; this agent's home holds its credential" % (
                self.state.get("server"), self.state.get("name")))
        if ca is not None and not os.path.isfile(ca):
            raise Fault("--ca: no file at %s" % ca)
        self.state = {"server": server_url(server), "name": name or platform.node() or "unnamed", "ca": ca,
                      "events": events or EVENTS, "enrolled": False, "gaps": [], "cursor": None}
        try:
            status, got = self.send("enrol", {"token": token, "name": self.state["name"], "system": system(),
                                              "engine": engine_version()}, None)
        except (OSError, http.client.HTTPException) as exc:
            raise Fault("the server could not be reached (%s)" % type(exc).__name__) from None
        credential = got.get("credential")
        if status != 200 or got.get("word") != "enrolled" or not isinstance(credential, str):
            raise Fault("the server refused the enrolment: %s (%d)" % (got.get("word", "no answer"), status))
        os.makedirs(self.home, mode=0o700, exist_ok=True)
        write_private(self.path(CREDENTIAL), credential.encode("ascii") + b"\n")
        self.state["enrolled"], self.state["fault"] = True, None
        self.save()
        return self.state["name"]

    # decision 6: the cursor

    def gap(self, kind, detail):
        gaps = self.state.setdefault("gaps", [])
        if len(gaps) < GAPS_MOST:
            gaps.append({"kind": kind, "detail": detail})
        else:
            self.state["dropped"] = self.state.get("dropped", 0) + 1

    def look(self):
        """The engine's file against the cursor: the same file, not shorter, its first bytes the same - else a gap
        (cut short, replaced, gone) and a new cursor at its start. False where there is no file to read."""
        path, cursor = self.state["events"], self.state.get("cursor")
        try:
            st = os.stat(path)
        except FileNotFoundError:
            if cursor is not None and not cursor.get("gone"):
                self.gap("gone", "the engine's file is not there; %d lines of it were passed" % cursor["count"])
                cursor["gone"] = True
            return False
        fresh = cursor is None or cursor.get("gone")
        if not fresh and [st.st_dev, st.st_ino] != [cursor["dev"], cursor["ino"]]:
            self.gap("replaced", "the engine's file is another file; what the first held after the line %d and was "
                                 "not sent is lost" % cursor["count"])
            fresh = True
        elif not fresh and st.st_size < cursor["offset"]:
            self.gap("cut short", "the engine's file holds %d bytes, fewer than the %d passed; what it held after "
                                  "is lost" % (st.st_size, cursor["offset"]))
            fresh = True
        elif not fresh and head_of(path, cursor["head_size"]) != cursor["head"]:
            self.gap("replaced", "the engine's file was written again from its start; what it held after the line "
                                 "%d and was not sent is lost" % cursor["count"])
            fresh = True
        if fresh:
            cursor = self.state["cursor"] = {"file": path, "dev": st.st_dev, "ino": st.st_ino, "offset": 0, "count": 0,
                                             "head": hashlib.sha256(b"").hexdigest(), "head_size": 0,
                                             "run": secrets.token_hex(16)}
        size = min(HEAD, cursor["offset"])
        if size > cursor["head_size"]:
            cursor["head"], cursor["head_size"] = head_of(path, size), size
        return True

    def batch(self):
        """The next whole lines after the cursor, at most a batch: (entries, the place after each)."""
        cursor = self.state["cursor"]
        entries, ends, size = [], [], ENVELOPE
        with open(cursor["file"], "rb") as handle:
            handle.seek(cursor["offset"])
            while len(entries) < self.most_lines:
                line = handle.readline(LINE_MOST + 1)
                if not line:
                    break
                if line.endswith(b"\n"):
                    entry = base64.b64encode(line[:-1]).decode("ascii")
                    cost = len(entry) + 4
                elif len(line) <= LINE_MOST:
                    break   # not whole yet: the engine is writing it
                else:
                    digest, total = hashlib.sha256(line), len(line)
                    while True:
                        part = handle.readline(65536)
                        if not part:
                            return entries, ends   # not whole yet
                        total += len(part)
                        if part.endswith(b"\n"):
                            digest.update(part[:-1])
                            break
                        digest.update(part)
                    entry, cost = {"too long": total - 1, "sha256": digest.hexdigest()}, 200
                if entries and size + cost > self.most_bytes:
                    break
                entries.append(entry)
                ends.append(handle.tell())
                size += cost
        return entries, ends

    def place_of(self, count):
        """The place after the first count lines of the cursor's file (a count the server said)."""
        cursor = self.state["cursor"]
        start, seen = (cursor["offset"], cursor["count"]) if count >= cursor["count"] else (0, 0)
        with open(cursor["file"], "rb") as handle:
            handle.seek(start)
            while seen < count:
                part = handle.readline(65536)
                if not part:
                    break
                start += len(part)
                if part.endswith(b"\n"):
                    seen += 1
        return start

    def follow(self, count, start, ends):
        """Decision 3: the cursor follows the server's count, never the agent's own."""
        cursor = self.state["cursor"]
        if start < count <= start + len(ends):
            cursor["offset"] = ends[count - start - 1]
        elif count != start:
            cursor["offset"] = self.place_of(count)
        cursor["count"] = count

    def waiting(self):
        """The whole lines after the cursor, counted by reading in parts (no more than a part in memory)."""
        cursor, count = self.state.get("cursor"), 0
        if cursor is None or cursor.get("gone"):
            return 0
        try:
            with open(cursor["file"], "rb") as handle:
                handle.seek(cursor["offset"])
                for part in iter(lambda: handle.read(65536), b""):
                    count += part.count(b"\n")
        except OSError:
            return 0
        return count

    # decision 6: a pass

    def send_lines(self, credential):
        """One batch: True where the server's count moved the cursor (on, or back to what it holds)."""
        entries, ends = self.batch()
        if not entries:
            return False
        cursor = self.state["cursor"]
        start = cursor["count"]
        status, got = self.send("lines", {"run": cursor["run"], "from": start, "lines": entries}, credential)
        if status == 413:
            self.most_lines = max(1, min(int(got.get("most_lines") or LINES_MOST), len(entries) // 2 or 1))
            self.most_bytes = max(ENVELOPE + 1024, min(int(got.get("most_bytes") or BODY_MOST), self.most_bytes))
            return len(entries) > 1
        count = got.get("count")
        if status != 200 or got.get("word") != "lines" or isinstance(count, bool) or not isinstance(count, int) or (
                count < 0):
            raise Fault("the server answered the lines %d %s" % (status, got.get("word", "with no word")))
        self.follow(count, start, ends)
        self.state["sent"] = written(now())
        return count != start

    def send_beat(self, credential, beat, policy, blind):
        gaps = list(self.state.get("gaps", []))
        if self.state.get("dropped"):
            gaps.append({"kind": "dropped", "detail": "%d gaps more were found and not kept" % self.state["dropped"]})
        waiting = self.waiting()
        status, got = self.send("beat", {"beat": beat, "engine": engine_version(), "policy": policy,
                                         "blind": list(blind), "waiting": waiting, "gaps": gaps[:GAPS_MOST]},
                                credential)
        if status != 200 or got.get("word") != "heard":
            raise Fault("the server answered the beat %d %s" % (status, got.get("word", "with no word")))
        kept, sent = len(self.state.get("gaps", [])), min(len(gaps), GAPS_MOST)
        self.state["gaps"] = self.state.get("gaps", [])[min(kept, sent):]
        if sent > kept:
            self.state["dropped"] = 0
        self.state["waiting"], self.state["beat_at"] = waiting, now()

    def step(self, beat=BEAT, policy="none", blind=()):
        """One pass: the file looked at, its whole lines sent batch by batch, a beat where one is due. Returns
        "sent", "wait" (the server asked a wait, or a fault) or "offline"."""
        credential = self.credential()
        try:
            if self.look():
                for _ in range(10000):
                    if not self.send_lines(credential):
                        break
            due = now() >= self.state.get("beat_at", 0) + beat
            if due or self.state.get("gaps") or self.state.get("dropped"):   # a gap is said at once
                self.send_beat(credential, beat, policy, blind)
            self.state["fault"] = None
            return "sent"
        except (OSError, http.client.HTTPException) as exc:
            self.state["fault"] = "the server could not be reached (%s) at %s" % (type(exc).__name__, written(now()))
            return "offline"
        except Fault as exc:
            self.state["fault"] = "%s, at %s" % (exc, written(now()))
            return "wait"
        finally:
            self.save()

    def run(self, once=False, beat=BEAT, policy="none", blind=(), passes=None):
        """Decision 6: passes until stopped (passes bounds them for a test); 0, or 1 where the pass of --once
        failed, or 3 where the credential was withdrawn."""
        if self.state is None or not self.state.get("enrolled"):
            raise Fault("not enrolled" if self.state is None else NOT_ENROLLED)
        failures, done = 0, 0
        while True:
            try:
                said = self.step(beat, policy, blind)
            except Withdrawn:
                self.save()
                return 3
            done += 1
            if once:
                return 0 if said == "sent" else 1
            if passes is not None and done >= passes:
                return 0
            if said == "sent":
                failures = 0
                sleep(POLL)
            else:
                wait = min(WAIT_MOST, WAIT_FIRST * 2 ** min(failures, 10))
                failures += 1
                sleep(wait / 2 + random.uniform(0, wait / 2))

    # decision 6: the status, from the state file alone

    def status(self):
        if self.state is None:
            return 2, ["raqib2 agent status: not enrolled (no state file in %s)" % self.home]
        lines = []
        if self.state.get("enrolled"):
            lines.append("enrolled to %s as %s" % (self.state.get("server"), self.state.get("name")))
        else:
            lines.append("%s (was enrolled to %s as %s)" % (NOT_ENROLLED, self.state.get("server"),
                                                             self.state.get("name")))
        answer = self.state.get("answer") or {}
        lines.append("last sent: %s" % (self.state.get("sent") or "never"))
        lines.append("the server's last answer: %s" % ("%s %s at %s" % (answer.get("status"), answer.get("word"),
                                                                          answer.get("at")) if answer else "none"))
        lines.append("lines waiting, at the last beat: %s" % self.state.get("waiting", "not yet said"))
        lines.append("gaps found and not yet said: %d" % len(self.state.get("gaps", [])))
        lines.append("last fault: %s" % (self.state.get("fault") or "none"))
        if os.name == "nt":
            lines.append(NOT_MEASURED)
        return (0 if self.state.get("enrolled") else 3), lines


def main(args):
    """`raqib2 agent enrol|run|status`, from the command's arguments."""
    agent = Agent(args.home)
    try:
        if args.agent_command == "enrol":
            name = agent.enrol(args.server, args.token, name=args.name, ca=args.ca, events=args.events)
            print("raqib2 agent enrol: enrolled as %s; the credential is kept in %s (mode 0600)" % (
                name, agent.path(CREDENTIAL)))
            if os.name == "nt":
                print("raqib2 agent enrol: %s" % NOT_MEASURED)
            return 0
        if args.agent_command == "run":
            if args.events and agent.state is not None:
                agent.state["events"] = args.events
            return agent.run(once=args.once, beat=args.beat, policy=args.policy, blind=args.blind or ())
        if args.agent_command == "status":
            code, lines = agent.status()
            for line in lines:
                print(line)
            return code
    except Fault as exc:
        print("raqib2 agent %s: refused: %s" % (args.agent_command, exc), file=sys.stderr)
        return 2
    return 2
