"""ADR-0021 (P8.1): the collection on request, the endpoint's side - the standard library alone; it imports nothing of
raqib2/server/ and nothing of the engine. The agent (raqib2/agent.py) holds a request in its state and gives one part
of it a pass, from the one file it already reads - the engine's events file - and nothing else: never a path the
server names, never another file, the inventory, memory or a process (decision 1, T-8). Nothing on the endpoint is
stopped, changed, run or isolated (D-1, rule 6).

Decision 10: a request is judged whole (judged()); one not of its form is refused whole, in a fixed word (REFUSALS).
The agent takes the smaller of each bound and its own. Decision 7: it gives, with the lines, the fold of its run before
the first line given (its own word, worked out from the file's start), and the digests of the lines after the last one
given, up to the mark or snapshot the request names; lines not counted when asked (a backlog) after the others, where
their own time falls in the span. Decision 13: what it alone can see is said in its last part, each in a word of its
own (the span older than the file, an empty span and the lines seen around it, a cut at a bound, the digests past
their bound, the file not there, the run asked not the one read now, a refusal, places chosen by its clock) - times,
counts and fixed words, never a line's bytes.

Each read is bounded: a line is read at most LINE_MOST bytes at a time, its digest made as it streams; a part at most
its bounds of lines and bytes.
"""

import base64
import calendar
import hashlib
import json
import re
import time

FIRST = "first"   # a run's fold before its first line, and the engine's prev of a run's first line
REFUSED_FORM = "not of its form"   # decision 10: the agent's fixed words of a refusal
NOT_TOLD = "the person at the machine could not be told"   # decision 9: never given without the telling
REFUSALS = (REFUSED_FORM, NOT_TOLD)
ID = re.compile(r"[0-9a-f]{32}\Z")
RUN = re.compile(r"[A-Za-z0-9_-]{1,64}\Z")
TIME = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}\.[0-9]{3}Z\Z")
MOST_KEYS = ("lines", "bytes", "digests", "part_lines", "part_bytes", "part_digests")
REQUEST_KEYS = ("id", "run", "from", "to", "since", "until", "backlog", "most", "part", "ends", "asked")
BIG = 2 ** 62
LINE_MOST = 64 * 1024   # the bytes of a line read at once; a longer line's digest is made as it streams
TOLD_MOST = 20          # decision 9: the telling lines kept,
TOLD_DAYS = 30          # for this many days
# A-1: the agent's own copy of decision 5's bounds of a collection - it takes the smaller of each and the server's, and
# refuses whole, in the fixed word, a span past them (the server's own: raqib2/server/store.py; a test holds them equal).
# ADR-0022 A-18: every bound, a part's lines, bytes and digests among them
SPAN_HOURS, BACK_DAYS = 24, 30
OWN = {"lines": 20000, "bytes": 8 * 1024 * 1024, "digests": 100000,
       "part_lines": 500, "part_bytes": 1024 * 1024, "part_digests": 10000}
FOLD_PASS = 100000      # A-8: the lines one pass folds from the file's start, at most; the next goes on
TRIES = 5               # A-8: the tries of a part that failed, other than refused, before the collection is ended


def judged(request, arrival):
    """Decision 10: the request as a beat's answer carried it, judged whole - its keys, each of its form and bound - or
    None: not of its form. ADR-0022 A-18: arrival, the agent's own clock when it came (seconds), which its span's
    thirty days are measured from - never a time the server says."""
    if not isinstance(request, dict) or set(request) != set(REQUEST_KEYS):
        return None
    whole = (lambda v, least=0: isinstance(v, int) and not isinstance(v, bool) and least <= v <= BIG)
    most = request["most"]
    if not (isinstance(request["id"], str) and ID.match(request["id"]) and isinstance(request["run"], str)
            and RUN.match(request["run"]) and (request["from"] is None or whole(request["from"]))
            and whole(request["to"]) and (request["from"] is None or request["from"] <= request["to"])
            and all(isinstance(request[k], str) and TIME.match(request[k]) for k in ("since", "until", "ends",
                                                                                      "asked"))
            and request["since"] < request["until"] and isinstance(request["backlog"], bool)
            and within(request["since"], request["until"], request["asked"], arrival)
            and whole(request["part"], 1) and isinstance(most, dict) and set(most) == set(MOST_KEYS)
            and all(whole(most[k]) for k in MOST_KEYS) and all(most[k] >= 1 for k in MOST_KEYS if k != "bytes")):
        return None
    return dict(request)


def seconds(text):
    """A time of the written form, in seconds since 1970 (its milliseconds aside)."""
    return calendar.timegm(time.strptime(text[:19], "%Y-%m-%dT%H:%M:%S"))


def within(since, until, asked, arrival):
    """A-1: a span of at most SPAN_HOURS, ending no later than its asking - by the agent's own bounds, whatever the
    server says. ADR-0022 A-18: beginning no earlier than BACK_DAYS before arrival, the agent's own clock when the
    request came."""
    try:
        low, high, at = seconds(since), seconds(until), seconds(asked)
    except (ValueError, OverflowError):
        return False
    if isinstance(arrival, bool) or not isinstance(arrival, (int, float)):
        return False
    return high - low <= SPAN_HOURS * 3600 and high <= at + 1 and low >= arrival - BACK_DAYS * 86400


def bounded(most):
    """A-1: the smaller of each of the server's bounds of a collection and the agent's own."""
    return dict(most, **{k: min(most[k], v) for k, v in OWN.items()})


def bare(raw):
    return raw[:-1] if raw.endswith(b"\r") else raw


def time_of(raw):
    """The engine's own time of a line, where it holds one of the written form; else None."""
    try:
        obj = json.loads(raw.decode("ascii"))
    except (UnicodeDecodeError, ValueError, RecursionError):
        return None
    got = obj.get("time") if isinstance(obj, dict) else None
    return got if isinstance(got, str) and TIME.match(got) else None


def fold(before, digest):
    """A run's fold after one line more: the SHA-256 of the value before, one space and the line's digest (the
    server's chain value, ADR-0009 decision 3)."""
    return hashlib.sha256(("%s %s" % (before, digest)).encode("ascii")).hexdigest()


class Lines:
    """The whole lines of the open file from a byte offset, one at a time: (its bytes without its newline - None where
    it is longer than `longest` - the digest the run's fold took of it, its size, the offset after it), or None at the
    end of whole lines. digest_of(raw): the agent's own digest of a line it sends (agent.digest_entry's, else its
    bytes')."""

    def __init__(self, handle, offset, digest_of, longest):
        self.handle, self.offset, self.digest_of, self.longest = handle, offset, digest_of, longest
        handle.seek(offset)

    def next(self):
        start, tail, total, held = self.offset, b"", 0, []
        digest = hashlib.sha256()
        while True:
            part = self.handle.readline(LINE_MOST)
            if not part:   # not whole yet: the engine is writing it
                self.handle.seek(start)
                return None
            total += len(part)
            if total <= self.longest + 1:
                held.append(part)
            last = part.endswith(b"\n")
            data = tail + (part[:-1] if last else part)
            if last:   # the engine's digest of a line: a carriage return before its end aside
                digest.update(bare(data))
                break
            digest.update(data[:-1])
            tail = data[-1:]
        self.offset = start + total
        if total <= self.longest + 1:
            raw = b"".join(held)[:-1]
            return raw, self.digest_of(raw), len(raw), self.offset
        return None, digest.hexdigest(), total - 1, self.offset


def base64_of(raw):
    return base64.b64encode(raw).decode("ascii")
