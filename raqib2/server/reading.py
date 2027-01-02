"""ADR-0020 (P7.1): a program reads the console - the reading API under /api/read/v1/, by a reading token alone.

Decision 7: a token is read from the Authorization header alone, as Bearer, and only here; this app never reads a
cookie, and the pages never read that header. A token in an address is refused: an address with any query is refused
as one the API does not take, and a path that is not of the API's forms is not held - neither said back. Decision 8:
bind() is the one function that binds a request to its tenant - from the token alone, never from an address, a header
or a body; every read below takes seat.tenant first, and no read joins, unions or counts across tenants.

Decision 4: the token is raqib2-read.TENANT.ID.SECRET, its secret 32 random bytes; the store keeps the id and the
SHA-256 digest of the secret alone. bind() makes the same calls whatever was wrong - the tenant, the id or the secret
(one read of the store, one comparing in constant time, one count) - and a token not good is slowed by its source as
the endpoints' API's A-1 is, counted in the process by source (decision 15), and in the store under its id where the
id is the tenant's: past store.READ_FAILURES_MOST in a clock hour, a finding of the server's with an alarm.

Decision 6: the fixed kinds (KINDS), each a fixed list of fields here (FIELDS; the timeline's by its sources,
TIMELINE_FIELDS); nothing else is ever given. The kept line whole is given to no token; a protected place's label is
never given (T-15): a summary of a place's rule is said in words of its own, and the words searched for are never
looked for in it. Decision 9: no administrators' record, account, session, token, enrolment token, output setting or
person's tree is readable by any kind.

Decision 10: GET /api/read/v1/{kind}/{number} for one thing of ONE; POST /api/read/v1/{kind} with a JSON body for a
list, its filters (FILTERS) each of a fixed form and each a bound parameter of the store's reads; a key not known, a
value that does not fit, a body past BODY_MOST: refused in words, never said back. Every other method: 405.

Decision 11: a list gives at most PAGE rows and a next page's seal - of the token's id, the tenant, the query's digest,
where it reads from and the opening's second - by this process's own key (a restart voids every seal), good for
SEAL_SECONDS from the opening. Spans: SPAN_DAYS at most, TIMELINE_DAYS for a timeline; a list that met its bound says
so and how far it read. Decision 12: times are the console's one form, UTC; not read, not seen, declared none, a blind
time and a silence are words of their own, never null, nought or empty. Decision 13: every error is
{"error": WORD, "say": WORDS} of words.READ_ERRORS with its status. Decision 14: the bounds on asking, named once
below; past one, 429 with Retry-After and nothing read. Decision 16: one line of the record per token per clock hour,
written before the hour's first answer (store.read_hour); a reading whose line cannot be written is refused. The hour's
counts are a row of the token's. Decision 17: no Access-Control header is ever sent, a request that carries an Origin
header is refused, every answer is JSON of UTF-8 under the console's headers (no-store among them, web.Guard), and no
redirect is answered.

No call of the store runs on the event loop (ADR-0003 B-11); times come from web.now(), the console's one clock.
"""

import asyncio
import base64
import binascii
import collections
import hashlib
import heapq
import hmac
import json
import logging
import math
import re
import secrets
import threading

from starlette.concurrency import run_in_threadpool
from starlette.requests import Request
from starlette.responses import Response

from raqib2.server import report, store, web, words

LOG = logging.getLogger("raqib2.server.web")
ROOT = "/api/read/"                      # every address under it is this app's
PREFIX = "/api/read/v1/"                 # decision 10: fixed; a later shape is a new number
TOKEN_WORD = "raqib2-read"
TOKEN = re.compile(r"raqib2-read\.([0-9a-f]{32})\.([0-9a-f]{32})\.([A-Za-z0-9_-]{43})\Z")
SECRET_BYTES = 32                        # decision 4: the secret's random bytes (43 characters of base64url)
HELD_NONE = "0" * 64                     # what a secret is compared with where no digest is held: the same work
KINDS = store.READ_KINDS                 # decision 6: (a), (c) to (g); (b), the kept line whole, is no kind
ONE = ("alarms", "findings", "cases")    # the kinds read one by its number (GET)
NUMBER = re.compile(r"[1-9][0-9]{0,17}\Z")
PAGE = 200                               # decision 11: the rows of a list at most
BODY_MOST = 64 * 1024                    # decision 10
SPAN_DAYS, TIMELINE_DAYS = store.SEARCH_DAYS, store.TIMELINE_DAYS   # decision 11: 31 days; 7 for a timeline
SPAN_DEFAULT = 24 * 3600                 # a span not given: the last day
SEAL_SECONDS = 3600                      # decision 11: a seal ends an hour after the opening
NEXT_MOST = 32 * 1024                    # the characters of a next page's seal read at all
BODY_SECONDS = 10                        # A-4: the body whole within this, before any seat is taken, or 408 `slow`
JUMPS_MOST = 256                         # A-9: the runs whose last time a timeline's seal carries across a page's edge
# decision 14: the bounds on asking - a token's, a tenant's tokens' together, and the server's own
TOKEN_AT_ONCE, TOKEN_A_MINUTE, TOKEN_AN_HOUR = 2, 60, 1000
TENANT_AT_ONCE, TENANT_A_MINUTE = 4, 240
SERVER_AT_ONCE = 32
NOT_SERVED_WAIT = 60   # ADR-0023 decision 4: the seconds a reader of a customer not served is asked to wait
SOURCES_MOST = 100000                    # the sources the process keeps a count of failures of at once
JSON_TYPE = "application/json; charset=utf-8"
# decision 6: each kind's fields, fixed - nothing else is ever given
FIELDS = {
    "alarms": ("order", "endpoint", "kind", "received", "engine_time", "rule", "level", "techniques", "program",
               "summary", "broken", "not_read"),
    "findings": ("order", "kind", "endpoint", "at", "alarm", "blind"),
    "endpoints": ("name", "group", "heard", "state", "blind", "engine", "policy"),
    "timeline": ("source", "at"),
    "cases": ("number", "name", "state", "made", "maker", "closed", "closer", "lines", "findings", "runs", "notes",
              "collections"),   # ADR-0021 decision 2: a collection's number, state and counts - never a line
    "reports": ("report", "zone", "week_begins", "grain", "first", "last", "span", "said", "sight", "timer", "tables"),
}
TIMELINE_FIELDS = {   # decision 6 (e): a timeline's row by its source (ADR-0016 decision 2 and A-1), after FIELDS's
    "line": FIELDS["alarms"] + ("alarm", "jump"),
    "finding": ("order", "kind", "alarm", "heard"),
    "absence": ("order", "blind"),
    "run": ("run", "count", "whole"),
}
# A-7 (F-14): each field's type and each filter's form, in the code - README's tables are held to them whole
TYPES = {
    "order": "whole number", "number": "whole number", "count": "whole number",
    "endpoint": "text, or a word (of no endpoint)", "name": "text", "maker": "text", "run": "text", "span": "text",
    "zone": "text", "kind": "word", "level": "word, or a word of not read", "state": "word", "source": "word",
    "alarm": "word", "broken": "word", "report": "word", "grain": "word", "week_begins": "word",
    "jump": "word", "timer": "word", "received": "time", "at": "time", "made": "time",
    "engine_time": "time, or a word of not read", "heard": "time, or a word", "closed": "time, or a word",
    "closer": "text, or a word", "rule": "text, or a word of not read", "program": "text, or a word of not read",
    "summary": "text, or a word", "group": "text, or a word", "engine": "text, or a word",
    "techniques": "list of texts, or a word", "not_read": "list of words, or a word",
    "blind": "list of texts (an endpoint's), {from, to} (a finding's), or a word", "whole": "whole number, or a word",
    "policy": "{state, in_force, held}", "first": "day (YYYY-MM-DD)", "last": "day (YYYY-MM-DD)",
    "said": "list of texts", "sight": "object of texts", "tables": "list of {title, columns, rows, others, note, refused}",
    "lines": "whole number; one case by its number: list of order numbers",
    "findings": "whole number; one case by its number: list of order numbers",
    "runs": "whole number; one case by its number: list of {endpoint, run}",
    "notes": "whole number; one case by its number: list of {n, at, who, text}",
    "collections": "list of {number, state, lines, not_counted, bytes, proof, alarms_unchecked}"}
FORMS = {
    "since": "a time of the one form, UTC; with until, or neither (the last day)",
    "until": "a time of the one form, UTC, not taken; with since, or neither",
    "endpoint": "an endpoint's name, exactly", "kind": "of the engine's kinds (alarms), of the server's own (findings)",
    "rule": "a rule's id, of the rule's form", "technique": "T and four digits, a sub-technique's three after a dot",
    "level": "high, medium, low, info or hole", "broken": "true or false", "program": "a program's name, exactly",
    "words": "1 to 200 bytes the summary holds, whatever their case", "unread": "rule, level, techniques, time or program",
    "state": "open or closed", "report": "sight, alarms, endpoints, places, acts or cases",
    "grain": "day, week, month or period", "first": "a day, YYYY-MM-DD, of the organisation's own calendar; with last",
    "last": "a day, YYYY-MM-DD, of the organisation's own calendar; with first", "next": "the seal a list gave"}
CASE_ITEMS = ("lines", "findings", "runs", "notes")   # decision 6 (f): one case's items by key, and its notes
# decision 10: each list's filters (ADR-0016 decision 3, those that fit the kind); "next" is a next page's seal
FILTERS = {
    "alarms": ("since", "until", "endpoint", "kind", "rule", "technique", "level", "broken", "program", "words",
               "unread"),
    "findings": ("since", "until", "endpoint", "kind"),
    "endpoints": ("endpoint",),
    "timeline": ("endpoint", "since", "until"),
    "cases": ("state",),
    "reports": ("report", "grain", "first", "last"),
}
SPANNED = ("alarms", "findings", "timeline")


def fits(kind, name, value):
    """Decision 10: whether a filter's value is of its field's one form (each a text of a fixed list, an exact form or
    a bounded text; broken a JSON true or false). Nothing is altered: a space at an end is refused."""
    if name == "broken":
        return isinstance(value, bool)
    if not isinstance(value, str) or not value or value != value.strip():
        return False
    if name in ("since", "until"):
        return len(value) <= web.TIME_MOST and web.time_param(value) is not None
    if name == "kind":
        return value in (store.LINE_KINDS if kind == "alarms" else store.FINDING_KINDS)
    if name in ("first", "last"):
        return report.DATE.match(value) is not None
    return {"endpoint": lambda v: web.name_problem(v) is None,
            "rule": lambda v: len(v) <= store.RULE_MOST and store.RULE_FORM.match(v) is not None,
            "technique": lambda v: store.TECHNIQUE.match(v) is not None,
            "level": lambda v: v in store.LEVELS,
            "program": lambda v: web.text_fits(v, store.NAME),
            "words": lambda v: web.text_fits(v, store.SEARCH_WORDS),
            "unread": lambda v: v in store.FIELDS,
            "state": lambda v: v in (store.CASE_OPEN, store.CASE_CLOSED),
            "report": lambda v: v in report.KINDS,
            "grain": lambda v: v in report.GRAINS}[name](value)


class Refusal(Exception):
    """An answer of the error's one form: its word (of words.READ_ERRORS), and the seconds to wait where it has any."""

    def __init__(self, word, retry=None):
        super().__init__(word)
        self.word, self.retry = word, retry


class Seat:
    """A reading request as bind() found it: its tenant, its token's id and name, and the kinds it may read."""

    def __init__(self, tenant, id, name, kinds):
        self.tenant, self.id, self.name, self.kinds = tenant, id, name, kinds


def error(word, retry=None):
    """Decision 13: {"error": WORD, "say": WORDS}, both fixed, with the status; Retry-After where there is a wait."""
    status, say = words.READ_ERRORS[word]
    headers = {"retry-after": str(max(1, int(retry)))} if retry is not None else None
    return Response(json.dumps({"error": word, "say": say}, ensure_ascii=True).encode("ascii"), status_code=status,
                    media_type=JSON_TYPE, headers=headers)


def answered(payload):
    return Response(json.dumps(payload, ensure_ascii=True, separators=(",", ":")).encode("ascii"), status_code=200,
                    media_type=JSON_TYPE)


def filled(value, key=None):
    """Decision 12, A-8: no null in an answer - a value not held is its field's own word (words.READ_UNSAID); a
    field with no word of its own is a fault of the code (500), never a null."""
    if value is None:
        return words.READ_UNSAID[key]
    if isinstance(value, dict):
        return {k: filled(v, k) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [filled(v, key) for v in value]
    return value


# --- decision 6: what each kind gives of a row ---------------------------------------------------------------------

def line_of(row):
    """The kept line as a JSON object, or {} where it is none (its words are read from it, never given whole)."""
    try:
        obj = json.loads(bytes(row["line"]).decode("utf-8"))
    except (UnicodeDecodeError, ValueError, RecursionError):
        return {}
    return obj if isinstance(obj, dict) else {}


def line_fields(row):
    """Decision 6 (a): a kept line's fields - the five things read from it (ADR-0016 decision 1), its summary (a place's
    said in words of its own, T-15) and whether it broke its chain. A thing not read is said so; a line of which nothing
    was written is said so."""
    read = row["read"]
    unread = words.READ_NOT_READ if read else words.READ_NOT_WRITTEN
    obj = line_of(row)
    rule = obj.get("rule") if isinstance(obj.get("rule"), dict) else {}
    summary = obj.get("summary") if isinstance(obj.get("summary"), str) else None
    if row["rule_id"] in store.PLACE_RULES or rule.get("id") in store.PLACE_RULES or (
            summary is not None and store.PLACE_SAID in summary):
        summary = words.READ_PLACE_SUMMARY
    techniques = store.techniques_of(row["techniques"]) if read else None
    return {"order": row["seq"], "endpoint": row["endpoint"], "kind": row["kind"] or words.READ_NOT_EVENT,
            "received": row["received"], "engine_time": row["engine_time"] or unread,
            "rule": row["rule_id"] or unread, "level": row["level"] or unread,
            "techniques": unread if techniques is None else (techniques or words.READ_DECLARED_NONE),
            "program": row["program"] or unread, "summary": summary if summary else words.READ_NOT_READ,
            "broken": words.READ_BROKEN if row["broken"] else words.READ_WHOLE,
            "not_read": [f for f, k in zip(store.FIELDS, ("rule_id", "level", "techniques", "engine_time", "program"))
                         if row[k] is None] if read else words.READ_NOT_WRITTEN}


def blind_of(row):
    """An absence's blind time - from the timer's last pass before it to its finding and the hold after it."""
    if row["kind"] != store.ABSENT or not row["heard"]:
        return words.READ_NOT_BLIND
    return {"from": row["heard"], "to": web.written(web.seconds(row["at"]) + store.HOLD)}


def finding_fields(row):
    """Decision 6 (c): a finding of the server's own - by kind, endpoint, order and time; never its detail."""
    return {"order": row["seq"], "kind": row["kind"], "endpoint": row["endpoint"] or words.READ_NO_ENDPOINT,
            "at": row["at"], "alarm": words.READ_ALARM if row["alarm"] else words.READ_NO_ALARM, "blind": blind_of(row)}


def endpoint_fields(row, state, t):
    """Decision 6 (d): an endpoint of the fleet - its name, its group, last heard by the server's clock, silent or not,
    what it says it cannot see, its engine's version and its policy in force (what it said of it). ADR-0029 AR-4: one
    that says the rules in force are not its policy's has a state of its own, whatever word it holds."""
    shown = web.policy_shown(state)
    return {"name": row["name"], "group": (shown["group"] or store.ALL_NAME) if shown["kept"] else
            words.READ_GROUP_NOT_KEPT, "heard": row["heard"] or words.READ_NEVER_HEARD,
            "state": web.state_of(row["heard"], row["quiet"], t), "blind": list(row["blind"]) or words.READ_SAYS_NONE,
            "engine": row["engine"] or None, "policy": {"state": words.READ_POLICY_STATES[shown["state"]],
                                                # a group not kept has no word: said as its group is, never null
                                                "in_force": shown["word"] or words.READ_GROUP_NOT_KEPT,
                                                "held": shown["held"]}}


def case_fields(row, collections):
    """Decision 6 (f): a case - its number, name, state, who and when made and closed, and its counts; ADR-0021
    decision 2: and each of its collections' number, state and counts, never a line nor a word of what was not
    given."""
    return {"number": row["number"], "name": row["name"], "state": row["state"], "made": row["made"],
            "maker": row["maker"], "closed": row["closed"], "closer": row["closer"],
            "lines": row["lines"], "findings": row["findings"], "runs": row["runs"], "notes": row["notes"],
            "collections": [dict(k) for k in collections]}


# --- the app ---------------------------------------------------------------------------------------------------

class Reading:
    """The reading API over one store, beside the console (whose source() says where a request comes from and whose
    makings bound the reports)."""

    def __init__(self, s, console):
        self.store = s
        self.console = console
        self.key = secrets.token_bytes(32)   # decision 11: seals next pages; a restart voids every seal
        self.lock = threading.Lock()
        self.flying = {}    # ("t", id), ("n", tenant), ("s",) -> requests in the server now
        self.counted = {}   # ("tm", id, minute), ("th", id, hour), ("nm", tenant, minute) -> requests taken
        self.slowed = {}    # a source -> (failures, the second of the last, the second it may fail again)
        # ADR-0021 A-17 (G-1): (tenant, id, clock hour) -> a held id's wrong tries counted in this process; written at
        # the first, at the bound with its finding, and by the timer once the hour is over (flush): a restart loses
        # what was counted and not yet written
        self.tries = collections.OrderedDict()

    async def __call__(self, scope, receive, send):
        try:
            response = await self.answer(scope, receive)
        except Exception as exc:   # decision 13: one word, logged by its kind alone
            LOG.error(words.LOG_READ_FAULT, type(exc).__name__)
            response = error("failed")
        await response(scope, receive, send)

    async def answer(self, scope, receive):
        request = Request(scope, receive)
        headers = request.headers
        if "origin" in headers:
            return error("origin")   # decision 17: a browser's page never reads this API
        if scope.get("query_string"):
            return error("query")    # decision 7: nothing in an address's query - never said back
        path = str(scope.get("path", ""))
        rest = path[len(PREFIX):] if path.startswith(PREFIX) else None
        kind, slash, number = (rest or "").partition("/")
        if rest is None or kind not in KINDS or (slash and not NUMBER.match(number)):
            return error("address")
        bodied = headers.get("content-length", "0") != "0" or "transfer-encoding" in headers
        if (slash and (scope.get("method") != "GET" or bodied or kind not in ONE)) or (
                not slash and scope.get("method") != "POST"):
            return error("method")
        length = headers.get("content-length")
        if length is not None and (not length.isdigit() or len(length) > 12 or int(length) > BODY_MOST):
            return error("too large")
        body = None
        if not slash:   # A-4: the body whole, within its time, before any seat is taken
            try:
                body = await asyncio.wait_for(self.body(request), BODY_SECONDS)
            except asyncio.TimeoutError:
                return error("slow")
        seat = await run_in_threadpool(self.bind, request)
        if not isinstance(seat, Seat):
            return seat
        try:   # a seat is held across the store's work alone
            return await run_in_threadpool(self.read, seat, kind, int(number) if slash else None, body)
        finally:
            self.land(seat)

    @staticmethod
    async def body(request):
        """Decision 10: the body, bounded before it is read whole, and as it streams; False past BODY_MOST."""
        chunks, size = [], 0
        async for chunk in request.stream():
            size += len(chunk)
            if size > BODY_MOST:
                return False
            chunks.append(chunk)
        return b"".join(chunks)

    # decisions 4, 7, 8: the one function that binds a reading request to its tenant

    def bind(self, request):
        """The tenant a reading request is bound to, from its token alone (Authorization: Bearer
        raqib2-read.TENANT.ID.SECRET): the token held under the tenant and the id its words name, its secret's digest
        compared in constant time, not ended, before its end. The same calls whatever was wrong. A Seat within the
        bounds on asking, or the answer."""
        at = web.now()
        t = web.seconds(at)
        scheme, _space, value = request.headers.get("authorization", "")[:200].partition(" ")
        match = TOKEN.match(value) if scheme.lower() == "bearer" else None
        tenant, id, secret = match.groups() if match else (store.NO_TENANT, store.NO_TENANT, "-")
        try:
            row = self.store.read_token(tenant, id)
        except store.NotServed:   # ADR-0023 decision 4: its customer's store is not served - busy, a time to come back
            return error("busy", retry=NOT_SERVED_WAIT)
        except store.Busy:   # A-4: no connection came within its wait - busy, no fault line
            return error("busy", retry=1)
        except store.StoreError as exc:
            LOG.error(words.LOG_READ_FAULT, type(exc).__name__)
            return error("failed")
        held = row is not None and row["digest"] is not None
        right = web.same(store.digest_of(secret), row["digest"] if held else HELD_NONE)
        if not right or row["ended"] is not None or store.millis(row["ends"]) <= store.millis(at):
            return self.failed(request, tenant, id, at, t, counted=held and not right)
        seat = Seat(tenant, id, row["name"], tuple(row["kinds"].split(",")))
        refused = self.room(seat, t)
        return refused if refused is not None else seat

    def failed(self, request, tenant, id, at, t, counted):
        """Decision 15: a token not good - one answer. A-2: a try of an id the tenant holds with a secret not right
        (counted) is counted under the id first, whatever the source's wait; A-5: nothing else is written before a
        secret is known right. A source asked to wait is answered its wait; else its failure is counted here - read
        and written under one hold of the lock (A-3) - and past web.FREE_ATTEMPTS it waits before it may fail again,
        the wait doubling to web.SOURCE_WAIT_MOST. The map of sources, at its most, sheds its oldest (A-3)."""
        if counted:   # A-17 (G-1): counted whatever the wait; written at the first and at the bound alone
            hour = store._instant_text(store.millis(at) // store.HOUR * store.HOUR)
            with self.lock:
                key = (tenant, id, hour)
                tries = self.tries.pop(key, 0) + 1
                self.tries[key] = tries
                while len(self.tries) > SOURCES_MOST:
                    del self.tries[next(iter(self.tries))]   # the oldest, never all
            if tries in (1, store.READ_FAILURES_MOST + 1):
                self.tried(tenant, id, at, tries, hour)
        source = self.console.source(request)
        with self.lock:
            failures, last, until = self.slowed.pop(source, (0, t, 0))
            if until > t:
                self.slowed[source] = (failures, last, until)
                return error("wait", retry=math.ceil(until - t))
            if t - last > web.SOURCE_WAIT_MOST:
                failures = 0
            failures += 1
            wait = 0 if failures < web.FREE_ATTEMPTS else min(
                web.WAIT_FIRST * 2 ** min(failures - web.FREE_ATTEMPTS, 20), web.SOURCE_WAIT_MOST)
            while len(self.slowed) >= SOURCES_MOST:
                del self.slowed[next(iter(self.slowed))]   # the oldest, never all
            self.slowed[source] = (failures, t, t + wait)
        return error("token")

    def tried(self, tenant, id, at, tries, hour):
        try:
            self.store.read_token_failed(tenant, id, at, lambda name, id_: words.read_failed_detail(
                name, id_, store.READ_FAILURES_MOST), count=tries, hour=hour)
        except store.StoreError as exc:
            LOG.error(words.LOG_READ_FAILED, type(exc).__name__)

    def flush(self, at):
        """A-17 (G-1), the server's timer's: each count of wrong tries of an hour that is over, written once."""
        now_hour = store._instant_text(store.millis(at) // store.HOUR * store.HOUR)
        with self.lock:
            over = [(key, n) for key, n in self.tries.items() if key[2] < now_hour]
            for key, _n in over:
                del self.tries[key]
        for (tenant, id, hour), tries in over:
            self.tried(tenant, id, at, tries, hour)
        return len(over)

    def room(self, seat, t):
        """Decision 14: the request taken where every bound has room - the server's at once (busy, nothing of whom),
        the tenant's tokens' at once and a minute, the token's at once, a minute and an hour - else the answer with
        the seconds to wait; nothing read, nothing written. land() after a request taken."""
        minute, hour = int(t // 60), int(t // 3600)
        to_minute, to_hour = 60 - t % 60, 3600 - t % 3600
        with self.lock:
            if self.flying.get(("s",), 0) >= SERVER_AT_ONCE:
                return error("busy", retry=1)
            if self.flying.get(("n", seat.tenant), 0) >= TENANT_AT_ONCE or self.flying.get(
                    ("t", seat.id), 0) >= TOKEN_AT_ONCE:
                return error("wait", retry=1)
            for key, most, left in ((("tm", seat.id, minute), TOKEN_A_MINUTE, to_minute),
                                    (("nm", seat.tenant, minute), TENANT_A_MINUTE, to_minute),
                                    (("th", seat.id, hour), TOKEN_AN_HOUR, to_hour)):
                if self.counted.get(key, 0) >= most:
                    return error("wait", retry=math.ceil(left))
            stale = [k for k in self.counted if k[2] != (hour if k[0] == "th" else minute)]
            for k in stale:
                del self.counted[k]
            for key in (("tm", seat.id, minute), ("nm", seat.tenant, minute), ("th", seat.id, hour)):
                self.counted[key] = self.counted.get(key, 0) + 1
            for key in (("s",), ("n", seat.tenant), ("t", seat.id)):
                self.flying[key] = self.flying.get(key, 0) + 1
        return None

    def land(self, seat):
        with self.lock:
            for key in (("s",), ("n", seat.tenant), ("t", seat.id)):
                left = self.flying.get(key, 1) - 1
                if left > 0:
                    self.flying[key] = left
                else:
                    self.flying.pop(key, None)

    # decision 16: the hour's line first, then the reading, then its counts

    def read(self, seat, kind, number, body):
        at = web.now()
        try:
            hour = self.store.read_hour(seat.tenant, seat.id, at, kind, lambda name, before: (
                words.read_who(name), words.record_read_hour(name, seat.id, kind, before)))
        except (store.Busy, store.NotServed):   # ADR-0023 A-4: busy, no fault line
            return error("busy", retry=1)
        except store.StoreError as exc:
            LOG.error(words.LOG_READ_UNRECORDED, type(exc).__name__)
            return error("unrecorded")
        if hour is None:   # ended, or past its end, since it was bound
            return error("token")
        rows, refused = 0, None
        try:
            if kind not in seat.kinds:
                raise Refusal("kind")
            if number is not None:
                payload, rows = self.one(seat, kind, number)
            else:
                payload, rows = self.listed(seat, kind, self.given(body), at)
            response = answered(filled(payload))
        except Refusal as exc:
            refused, response = exc, error(exc.word, retry=exc.retry)
        except (store.Busy, store.NotServed):   # ADR-0023 A-4: busy, no fault line
            response = error("busy", retry=1)
        except store.StoreError as exc:
            LOG.error(words.LOG_READ_FAULT, type(exc).__name__)
            response = error("failed")
        except Exception as exc:   # ADR-0021 A-3 (G-2): a fault of the code too - every seated answer is counted
            LOG.error(words.LOG_READ_FAULT, type(exc).__name__)
            response = error("failed")
        try:   # A-10: the answer leaves counted, or not at all
            self.store.read_counted(seat.tenant, seat.id, hour, rows=rows, refused=refused is not None)
        except store.StoreError as exc:
            LOG.error(words.LOG_READ_FAULT, type(exc).__name__)
            return error("failed")
        return response

    @staticmethod
    def given(body):
        if body is False:
            raise Refusal("too large")
        try:
            given = json.loads(body) if body else {}
        except (ValueError, RecursionError):
            raise Refusal("value") from None
        if not isinstance(given, dict):
            raise Refusal("value")
        return given

    def one(self, seat, kind, number):
        """GET: one thing of the kind, by its number within the tenant; another tenant's is not held."""
        if kind == "alarms":
            row = self.store.alarm_one(seat.tenant, number)
            if row is None:
                raise Refusal("not held")
            return {"kind": kind, "row": line_fields(row)}, 1
        if kind == "findings":
            row = self.store.finding_one(seat.tenant, number)
            if row is None:
                raise Refusal("not held")
            return {"kind": kind, "row": finding_fields(row)}, 1
        row = self.store.case(seat.tenant, number)
        if row is None:
            raise Refusal("not held")
        out = case_fields(row, self.store.collections_counted(seat.tenant, [number])[number])
        for part in CASE_ITEMS:
            out[part] = self.case_items(seat, number, part)
        return {"kind": kind, "row": out}, 1 + sum(len(out[part]) for part in CASE_ITEMS)   # A-10: its items counted

    def case_items(self, seat, number, part):
        """Decision 6 (f): a case's items by key - its lines' and findings' order numbers, its runs by endpoint and id
        - and its notes, read in bounded batches up to the case's own bounds."""
        got, after = [], None
        while True:
            rows = self.store.case_part(seat.tenant, number, part, after=after, limit=store.BATCH)
            for r in rows:
                if part in ("lines", "findings"):
                    got.append(r["seq"])
                elif part == "runs":
                    got.append({"endpoint": r["endpoint"], "run": r["run"]})
                else:
                    got.append({"n": r["n"], "at": r["at"], "who": r["who"], "text": r["text"]})
            if len(rows) < store.BATCH:
                return got
            after = rows[-1]["ref" if part == "runs" else "n" if part == "notes" else "seq"]

    # decision 10: the lists, by POST, each of its fixed filters

    def values(self, kind, given):
        if any(k not in FILTERS[kind] + ("next",) for k in given):
            raise Refusal("value")
        values = {}
        for name, value in given.items():
            if name == "next":
                if not isinstance(value, str) or not 0 < len(value) <= NEXT_MOST or not value.isascii():
                    raise Refusal("seal")
                values[name] = value
            elif not fits(kind, name, value):
                raise Refusal("value")
            else:
                values[name] = value
        return values

    def digest(self, kind, values):
        return hashlib.sha256(json.dumps([kind, sorted(values.items())], ensure_ascii=True).encode("ascii")).hexdigest()

    def seal(self, seat, query, stamp, where, since, until):
        """Decision 11: a next page's seal - where it reads from, the span and the opening's second, sealed with the
        token's id, the tenant and the query's digest by this process's own key."""
        said = json.dumps([stamp, where, since, until], ensure_ascii=True, separators=(",", ":")).encode("ascii")
        mac = hmac.new(self.key, json.dumps([seat.id, seat.tenant, query]).encode("ascii") + b"|" + said,
                       hashlib.sha256).hexdigest()[:32]
        return base64.urlsafe_b64encode(said).decode("ascii").rstrip("=") + "." + mac

    def unsealed(self, seat, query, sealed, t):
        """(stamp, where, since, until) of a seal this process made for this token, tenant and query within its
        hour; else Refusal("seal")."""
        text, _dot, mac = sealed.partition(".")
        try:
            said = base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))
            stamp, where, since, until = json.loads(said.decode("ascii"))
        except (ValueError, binascii.Error, UnicodeDecodeError, TypeError, RecursionError):
            raise Refusal("seal") from None
        good = hmac.new(self.key, json.dumps([seat.id, seat.tenant, query]).encode("ascii") + b"|" + said,
                        hashlib.sha256).hexdigest()[:32]
        if (not hmac.compare_digest(good, mac) or isinstance(stamp, bool) or not isinstance(stamp, int)
                or not 0 <= t - stamp <= SEAL_SECONDS):
            raise Refusal("seal")
        return stamp, where, since, until

    def opened(self, seat, kind, values, at, days):
        """The page's query: (its digest, the opening's second, where it reads from, since, until) - from a seal where
        one is given (its span the opening's), else the span given or the last day."""
        t = web.seconds(at)
        sealed = values.pop("next", None)
        query = self.digest(kind, values)
        since, until = values.pop("since", None), values.pop("until", None)
        if sealed is not None:
            stamp, where, since_, until_ = self.unsealed(seat, query, sealed, t)
            return query, stamp, where, since_, until_
        if kind in SPANNED:
            if (since is None) != (until is None):
                raise Refusal("value")
            if since is None:   # the last day, up to and with the millisecond of now
                since, until = web.written(t - SPAN_DEFAULT), web.written(t + 0.0015)
            elif not store.millis(since) < store.millis(until) <= store.millis(since) + days * store.DAY:
                raise Refusal("value")
        return query, int(t), None, since, until

    def listed(self, seat, kind, given, at):
        values = self.values(kind, given)
        days = TIMELINE_DAYS if kind == "timeline" else SPAN_DAYS
        query, stamp, where, since, until = self.opened(seat, kind, values, at, days)
        return getattr(self, "list_" + kind)(seat, values, at, query, stamp, where, since, until)

    def sight(self, seat, since, until, at):
        """Decision 12 (ADR-0016 A-1): what was not seen over a span - the timer's own word where the span reaches past
        its last whole pass, or it never passed; the absences whose blind time touches the span."""
        passed = self.store.passed(seat.tenant)
        if passed is None:
            timer = words.READ_TIMER_NEVER
        elif store.millis(passed) < store.millis(until) - store.STALE * 1000:
            timer = words.read_timer_past(passed)
        else:
            timer = None
        blind = self.store.blind_times(seat.tenant, since, until, limit=PAGE)
        times = [blind_of(r) for r in blind["rows"]]
        seen = words.READ_JUDGED if timer is None and not times else words.READ_NOT_WHOLLY_SEEN
        return {"seen": seen, "timer": timer or words.READ_TIMER_PASSED, "blind": times,
                "blind_bounded": words.read_blind_bounded(PAGE) if blind["bounded"] else words.READ_NOT_BOUNDED}

    def list_alarms(self, seat, values, at, query, stamp, where, since, until):
        if "broken" in values:
            values["broken"] = bool(values["broken"])
        got = self.store.search_fleet(seat.tenant, since, until, before=where, limit=PAGE, alarmed=True,
                                      places=False, **values)
        rows = [line_fields(r) for r in got["rows"]]
        return {"kind": "alarms", "over": {"since": since, "until": until}, "rows": rows,
                "next": self.seal(seat, query, stamp, got["next"], since, until) if got["next"] is not None
                else None,
                "bounded": words.read_bounded(got["read"], got["reached"]) if got["bounded"] else
                words.READ_NOT_BOUNDED, "sight": self.sight(seat, since, until, at)}, len(rows)

    def list_findings(self, seat, values, at, query, stamp, where, since, until):
        got = self.store.findings_read(seat.tenant, since, until, endpoint=values.get("endpoint"),
                                       kind=values.get("kind"), before=where, limit=PAGE)
        rows = [finding_fields(r) for r in got["rows"]]
        return {"kind": "findings", "over": {"since": since, "until": until}, "rows": rows,
                "next": self.seal(seat, query, stamp, got["next"], since, until) if got["next"] is not None
                else None, "bounded": words.READ_NOT_BOUNDED,
                "sight": self.sight(seat, since, until, at)}, len(rows)

    def list_endpoints(self, seat, values, at, query, stamp, where, since, until):
        t = web.seconds(at)
        if "endpoint" in values:
            one = self.store.endpoint(seat.tenant, values["endpoint"])
            held, more = ([one] if one is not None else []), False
        else:
            if where is not None and not isinstance(where, str):
                raise Refusal("seal")
            held = self.store.endpoints(seat.tenant, after=where, limit=PAGE + 1)
            more, held = len(held) > PAGE, held[:PAGE]
        states = self.store.policy_states(seat.tenant, [e["name"] for e in held])
        rows = [endpoint_fields(e, states.get(e["name"]), t) for e in held]
        passed = self.store.passed(seat.tenant)
        day = web.written(t - SPAN_DEFAULT)
        sight = self.sight(seat, day, at, at)
        return {"kind": "endpoints", "rows": rows,
                "next": self.seal(seat, query, stamp, held[-1]["name"], "", "") if more else None,
                "server": {"last_pass": passed or words.READ_TIMER_NEVER, "timer": sight["timer"],
                           "blind_last_day": sight["blind"], "blind_bounded": sight["blind_bounded"]}}, len(rows)

    def list_timeline(self, seat, values, at, query, stamp, where, since, until):
        """Decision 6 (e): one endpoint's timeline (ADR-0016 decision 2 and A-1) - its kept lines, the server's own
        findings of it (a silence and its hearing again among them, each with the time it was last heard), the
        absences whose blind time touches the span, and each run as begun - merged newest first by the server's
        time, at most PAGE rows; a next page reads each source on from the last of its rows given (decision 11), so
        that no row is lost or given twice. Whether it was silent as the span began is a field of its own. A jump of
        the endpoint's clock is judged among the rows of the page."""
        if "endpoint" not in values:
            raise Refusal("value")
        before, times = cursor_of(where)
        got = self.store.timeline(seat.tenant, values["endpoint"], since, until, limit=PAGE, before=before)
        if got is None:   # A-1: a fault of the store is the store's (500, logged), never a refusal
            raise Refusal("not held")
        keyed = {"lines": [(store.millis(r["received"]), r) for r in got["lines"]],
                 "findings": [(r["moment"], r) for r in got["findings"]],
                 "absences": [(r["moment"], r) for r in got["absences"]],
                 "runs": [(r["made"], r) for r in got["runs"]]}
        merged = list(heapq.merge(*[[(t, source, r) for t, r in keyed[source]] for source in keyed],
                                  key=lambda x: x[0], reverse=True))
        page = merged[:PAGE]
        cursors = dict(before)
        for _t, source, r in page:
            cursors[source] = [r["made"], r["run"]] if source == "runs" else r["seq"]
        more = len(merged) > PAGE or any(got["bounded"].values())
        jumps, last = {}, {}
        for r in sorted(got["lines"], key=lambda r: r["seq"]):   # in the order received, by instants
            when = r["engine_time"]
            if r["run_key"] is None or not r["read"] or when is None or web.time_param(when) is None:
                continue
            held = last.get(r["run_key"])
            if held is not None and store.millis(when) < store.millis(held):
                jumps[r["seq"]] = words.clock_jumped(held)
            last[r["run_key"]] = when
        given = [r for _t, source, r in page if source == "lines" and r["run_key"] is not None and r["read"]
                 and r["engine_time"] is not None and web.time_param(r["engine_time"]) is not None]
        newest, oldest = {}, {}
        for r in given:
            run = r["run_key"][:16]
            if run not in newest or r["seq"] > newest[run]["seq"]:
                newest[run] = r
            if run not in oldest or r["seq"] < oldest[run]["seq"]:
                oldest[run] = r
        for run, r in newest.items():   # A-9: a jump across the page's edge, by the time the seal carries
            after = times.get(run)
            if after is not None and r["seq"] not in jumps and store.millis(r["engine_time"]) > store.millis(after):
                jumps[r["seq"]] = words.read_jump_after(after)
        carried = dict(times)
        for run, r in oldest.items():
            carried.pop(run, None)
            carried[run] = r["engine_time"]
        dropped = 0
        while len(carried) > JUMPS_MOST:
            del carried[next(iter(carried))]
            dropped += 1
        rows = []
        for _t, source, r in page:
            if source == "lines":
                rows.append(dict({"source": "line", "at": r["received"]}, **line_fields(r), alarm=words.READ_ALARM if
                                 r["alarm"] else words.READ_NO_ALARM, jump=jumps.get(r["seq"])))
            elif source == "findings":
                rows.append({"source": "finding", "at": r["at"], "order": r["seq"], "kind": r["kind"],
                             "alarm": words.READ_ALARM if r["alarm"] else words.READ_NO_ALARM,
                             "heard": r["heard"]})
            elif source == "absences":
                rows.append({"source": "absence", "at": r["at"], "order": r["seq"], "blind": blind_of(r)})
            else:
                rows.append({"source": "run", "at": web.written(r["made"] / 1000.0), "run": r["run"],
                             "count": r["count"], "whole": r["whole"] if r["whole"] is not None else
                             words.READ_NOT_KEPT})
        before = got["silent_before"]
        return {"kind": "timeline", "endpoint": values["endpoint"], "over": {"since": since, "until": until},
                "rows": rows, "next": self.seal(seat, query, stamp, {"before": cursors, "times": carried}, since, until)
                if more else None,
                "silent_as_it_began": {"since": before["heard"] or before["at"]} if before else None,
                "bounded": words.read_timeline_more(PAGE) if more else words.READ_NOT_BOUNDED,
                # ADR-0020 B-2 (Q-3): runs the seal let go past its bound - a jump across the edge not judged for them
                "jumps_not_judged": words.read_jumps_dropped(dropped, JUMPS_MOST) if dropped and more else
                words.READ_UNSAID["jumps_not_judged"],
                "sight": self.sight(seat, since, until, at)}, len(rows)

    def list_cases(self, seat, values, at, query, stamp, where, since, until):
        if where is not None and (isinstance(where, bool) or not isinstance(where, int)):
            raise Refusal("seal")
        held = self.store.cases(seat.tenant, before=where, limit=PAGE + 1, state=values.get("state"))
        more, held = len(held) > PAGE, held[:PAGE]
        counted = self.store.collections_counted(seat.tenant, [r["number"] for r in held])
        rows = [case_fields(r, counted[r["number"]]) for r in held]
        return {"kind": "cases", "rows": rows,
                "next": self.seal(seat, query, stamp, held[-1]["number"], "", "") if more else None}, len(
            rows)

    def list_reports(self, seat, values, at, query, stamp, where, since, until):
        """Decision 6 (g): one of the six reports of ADR-0018 as counts, by the organisation's own zone and the day its
        week begins (fields of the answer), within ADR-0018's bounds and A-6's makings."""
        if "report" not in values:
            raise Refusal("value")
        held = self.store.tenant_time(seat.tenant)
        t = store.millis(at)
        try:
            span = report.span_of(values.get("grain", "day"), values.get("first", ""), values.get("last", ""),
                                  held["zone"], held["week"], t)
        except report.Refused:
            raise Refusal("value") from None
        busy = self.console.makings.start(seat.tenant)
        if busy:
            raise Refusal("busy" if busy == words.REPORT_SERVER_BUSY else "wait", retry=1)
        try:
            got = report.made(self.store, seat.tenant, values["report"], span, t, "", "", at)
        except report.Past:
            raise Refusal("too wide") from None
        except report.Refused:
            raise Refusal("value") from None
        finally:
            self.console.makings.stop(seat.tenant)
        tables = [{"title": tb["title"], "columns": tb["columns"], "rows": tb["rows"],
                   "others": tb["others"], "note": tb["note"],
                   "refused": tb["refused"]} for tb in got["tables"]]
        return {"kind": "reports", "report": got["kind"], "zone": got["zone"],
                "week_begins": store.WEEKDAYS[got["week"]], "grain": got["grain"], "first": got["first"],
                "last": got["last"], "span": got["span"], "said": got["said"], "sight": got["sight"],
                "timer": got["timer"], "tables": tables}, got["rows"]


def cursor_of(where):
    """A-1, A-9: a timeline's seal's place - where each source reads on from, and the last time of each run given -
    judged here before the store is asked; a place not of its form is the seal's refusal, never the store's."""
    if where is None:
        return {}, {}
    if not isinstance(where, dict) or set(where) != {"before", "times"}:
        raise Refusal("seal")
    before, times = where["before"], where["times"]
    whole = (lambda v: isinstance(v, int) and not isinstance(v, bool) and 0 <= v <= store.BIGGEST)
    if (not isinstance(before, dict) or set(before) - {"lines", "findings", "absences", "runs"}
            or not all(whole(before[k]) for k in ("lines", "findings", "absences") if k in before)
            or ("runs" in before and not (isinstance(before["runs"], list) and len(before["runs"]) == 2
                                          and whole(before["runs"][0]) and isinstance(before["runs"][1], str)
                                          and store.RUN_ID.match(before["runs"][1])))
            or not isinstance(times, dict) or len(times) > JUMPS_MOST
            or not all(isinstance(k, str) and isinstance(v, str) and web.time_param(v) for k, v in times.items())):
        raise Refusal("seal")
    return before, times


# A-7 (F-14): the bounds of the reading API, one named list - README's table is held to it whole
BOUNDS = (("TOKEN_AT_ONCE", TOKEN_AT_ONCE, "a token's requests in the server at once"),
          ("TOKEN_A_MINUTE", TOKEN_A_MINUTE, "a token's requests in a clock minute"),
          ("TOKEN_AN_HOUR", TOKEN_AN_HOUR, "a token's requests in a clock hour"),
          ("TENANT_AT_ONCE", TENANT_AT_ONCE, "an organisation's tokens' requests at once, together"),
          ("TENANT_A_MINUTE", TENANT_A_MINUTE, "an organisation's tokens' requests in a clock minute"),
          ("SERVER_AT_ONCE", SERVER_AT_ONCE, "the server's reading requests at once (past it: busy)"),
          ("PAGE", PAGE, "the rows of a list"),
          ("BODY_MOST", BODY_MOST, "the bytes of a body"),
          ("BODY_SECONDS", BODY_SECONDS, "the seconds a body has to come whole"),
          ("NEXT_MOST", NEXT_MOST, "the characters of a seal"),
          ("SPAN_DAYS", SPAN_DAYS, "the days of a span"),
          ("TIMELINE_DAYS", TIMELINE_DAYS, "the days of a timeline's span"),
          ("SEAL_SECONDS", SEAL_SECONDS, "the seconds a seal is good for, from its list's first page"),
          ("JUMPS_MOST", JUMPS_MOST, "the runs whose last time a timeline's seal carries"),
          ("SOURCES_MOST", SOURCES_MOST, "the sources whose failures the process keeps (the oldest shed)"),
          ("SEARCH_ASKED", store.SEARCH_ASKED, "the rows the database is asked for by one list with words"),
          ("READ_TOKENS_MOST", store.READ_TOKENS_MOST, "an organisation's live tokens"),
          ("READ_DAYS", store.READ_DAYS, "a token's end by default, in days"),
          ("READ_DAYS_MOST", store.READ_DAYS_MOST, "a token's end at the longest, in days"),
          ("READ_FAILURES_MOST", store.READ_FAILURES_MOST, "failures of one id in a clock hour before a finding"),
          ("READ_QUIET_MOST", store.READ_QUIET_MOST, "a reader's longest quiet, in hours"))


def made_token(tenant):
    """Decision 4: (the token, its id, the digest the store keeps) - the secret 32 random bytes; shown once."""
    id = secrets.token_hex(16)
    secret = secrets.token_urlsafe(SECRET_BYTES)
    return "%s.%s.%s.%s" % (TOKEN_WORD, tenant, id, secret), id, store.digest_of(secret)
