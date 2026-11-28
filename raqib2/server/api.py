"""The endpoints' API and the server's timer (ADR-0004).

Decision 1: JSON under /api/v1/, served by the console's own app (web.app). A request of the API carries no cookie
and is outside the forged-post guard: bind() is the one function that binds it to its tenant, by the endpoint's
credential alone (Authorization: Bearer TENANT.ID.RANDOM), as a page is by its session. Every answer is JSON with
a word of its own (WORDS). A credential not known and one not right get the same answer, after the same calls,
slowed by source as sign-in is: each is counted by the store's attempt (ADR-0003 B-1) and a source that must wait
is answered with its wait before any credential of it is looked at.

Decision 2: POST /api/v1/enrol {token, name, system, engine}. The token is TENANT.RANDOM: its tenant's id before its
random part, so it is bound with no question of the installation. A token not good is the one refused answer,
slowed as a credential is; a name enrolled is refused in its own word. The credential is answered once.

Decisions 3 and 4: POST /api/v1/lines {run, from, lines} - lines in order from the cursor, each its bytes in
base64, or {"too long": bytes, "sha256": hex} for a line the agent could not carry (a gap of its own, passed) -
and POST /api/v1/beat {beat, engine, policy, blind, waiting, gaps}. Each line goes to the store's take in order,
one write each with the run's count (A-1's one writer); the answer says, for each, taken, held (and why: it was
taken before), a gap, or again (a conflict: ask again), and the count the server now holds of the run - the
agent's cursor follows it. Every request of an endpoint bound and within its rate writes that it was heard.

Decision 5: Timer. Each TICK seconds the walk over tenants (the store's timer_tenants, the installation's, called
here and nowhere else) gives each tenant's newly silent endpoints their line (store.silences, tenant by tenant).

Decision 7: an endpoint's rate is RATE requests a second, answered past it with a wait; every length is bounded
before it is read whole: the body by its Content-Length and again as it streams, each field after.

Times come from web.now(), the console's one clock function. No call of the store runs on the event loop (B-11).
"""

import base64
import binascii
import json
import logging
import re
import secrets
import threading

from starlette.applications import Starlette
from starlette.concurrency import run_in_threadpool
from starlette.exceptions import HTTPException
from starlette.responses import JSONResponse
from starlette.routing import Route

from raqib2.server import store, web, words

LOG = logging.getLogger("raqib2.server.web")
BODY_MOST = 1024 * 1024        # decision 3: a body of lines, one mebibyte at most
LINES_MOST = 500               # decision 3: and 500 lines
SMALL_MOST = 64 * 1024         # an enrolment's or a beat's body
BEAT_LEAST, BEAT_MOST, BEAT_DEFAULT = 10, 3600, 60   # decision 4
RATE = 20                      # decision 7: requests a second, of one endpoint
RATES_MOST = 100000            # the endpoints whose rate the process keeps at once
SLOWED_MOST = 100000           # the sources the process keeps a wait of at once
TICK = 30                      # decision 5: the server's timer, in seconds
LIST_MOST = 64                 # the entries of blind and of gaps
SECRET_BYTES = 32              # the random part of a token and of a credential
CREDENTIAL = re.compile(r"([0-9a-f]{32})\.([0-9a-f]{32})\.([A-Za-z0-9_-]{32,128})\Z")
TOKEN = re.compile(r"([0-9a-f]{32})\.([A-Za-z0-9_-]{32,128})\Z")
SHA256 = re.compile(r"[0-9a-f]{64}\Z")
GAP_KINDS = ("cut short", "replaced", "gone", "too long", "dropped")   # what the agent may say of the engine's file
ORGANISATION = "(the endpoints' API)"   # the organisation's name an API attempt is counted under (ADR-0003 B-1)
MARK = 12                      # the hexadecimal digits of a digest a page and the record show of a token
WORDS = {200: "done", 400: "not understood", 401: "refused", 403: "withdrawn", 404: "not found",
         405: "not a method this address takes", 409: "name enrolled", 413: "too large", 429: "wait",
         500: "failed"}


def answer(status, word=None, **more):
    return JSONResponse(dict(more, word=word or WORDS.get(status, "failed")), status_code=status)


def text_of(value, bound):
    """A text of 1 to bound bytes of UTF-8 with no control character, or None."""
    if not isinstance(value, str) or any(ord(ch) < 32 or ord(ch) == 127 for ch in value):
        return None
    try:
        size = len(value.encode("utf-8"))
    except UnicodeEncodeError:
        return None
    return value if 0 < size <= bound else None


def count_of(value, least=0, most=store.BIGGEST - 1):
    if isinstance(value, bool) or not isinstance(value, int) or not least <= value <= most:
        return None
    return value


class Seat:
    """An API request as bind() found it: its tenant, its endpoint's name and its credential's id."""

    def __init__(self, tenant, endpoint, id):
        self.tenant, self.endpoint, self.id = tenant, endpoint, id


class Api:
    """The API over one store, beside the console (whose source() says where a request comes from, B-3)."""

    def __init__(self, s, console):
        self.store = s
        self.console = console
        self.rates = {}     # (tenant, id) -> [requests left, at]: decision 7
        self.slowed = {}    # a source -> the second it may ask again
        self.lock = threading.Lock()

    def routes(self):
        return [Route("/api/v1/enrol", self.route(self.enrol, bound=False, most=SMALL_MOST), methods=["POST"]),
                Route("/api/v1/lines", self.route(self.lines), methods=["POST"]),
                Route("/api/v1/beat", self.route(self.beat, most=SMALL_MOST), methods=["POST"])]

    def route(self, handler, bound=True, most=BODY_MOST):
        async def endpoint(request):
            seat = None
            if bound:
                seat = await run_in_threadpool(self.bind, request)
                if not isinstance(seat, Seat):
                    return seat
            body = await self.body(request, most)
            if body is None:
                return answer(413, most_bytes=most, most_lines=LINES_MOST)
            try:
                given = json.loads(body)
            except (ValueError, RecursionError):
                given = None
            if not isinstance(given, dict):
                return answer(400)
            return await run_in_threadpool(handler, request, given, seat)
        return endpoint

    @staticmethod
    async def body(request, most):
        """Decision 7: the body, bounded before it is read whole - by its Content-Length, and as it streams."""
        length = request.headers.get("content-length")
        if length is not None and (not length.isdigit() or len(length) > 12 or int(length) > most):
            return None
        chunks, size = [], 0
        async for chunk in request.stream():
            size += len(chunk)
            if size > most:
                return None
            chunks.append(chunk)
        return b"".join(chunks)

    # decision 1: the one function that binds an API request to its tenant

    def bind(self, request):
        """The tenant an API request is bound to, by the endpoint's credential alone - held by the store under the
        tenant its first part names, its random part's digest the one kept, not withdrawn - within its rate, and
        heard. A Seat, or the answer: one for a credential not known or not right, slowed by source."""
        at = web.now()
        t = web.seconds(at)
        source = self.console.source(request)
        wait = self.waiting(source, t)
        if wait:
            return answer(429, seconds=wait)
        scheme, _space, value = request.headers.get("authorization", "")[:400].partition(" ")
        match = CREDENTIAL.match(value) if scheme.lower() == "bearer" else None
        tenant, id, secret = match.groups() if match else (store.NO_TENANT, store.NO_TENANT, "-")
        row = self.store.credential(tenant, id)
        if row is None or not web.same(store.digest_of(secret), row["digest"]):
            return self.refused(source, tenant, id, at, t)
        if row["withdrawn"] is not None:
            return answer(403)
        seat = Seat(tenant, row["endpoint"], id)
        wait = self.rate(seat, t)
        if wait:
            return answer(429, seconds=wait)
        try:
            self.store.heard(tenant, seat.endpoint, at)
        except store.Conflict:
            return answer(429, seconds=1)
        return seat

    def waiting(self, source, t):
        with self.lock:
            until = self.slowed.get(source)
            if until is not None and until <= t:
                del self.slowed[source]
                until = None
        return int(until - t) + 1 if until is not None else 0

    def refused(self, source, organisation, name, at, t):
        """A credential or a token not known or not right: counted by the store as an attempt to sign in is
        (ADR-0003 B-1, by digests alone), one answer; past the free attempts the source waits, as at sign-in."""
        seen = {}
        judge = web.judge_at(t)

        def judging(side, failed, last):
            seen[side] = failed
            return judge(side, failed, last)

        try:
            waits = self.store.attempt(source, ORGANISATION, organisation + "." + name, at,
                                       web.written(t - web.SOURCE_WAIT_MOST), judging)
        except store.Conflict:
            waits = {"source": 1}
        wait = max(waits.values())
        if not wait:
            wait = web.wait_for(seen.get("source", 0) + 1, at, t, web.SOURCE_WAIT_MOST)
            if not wait:
                return answer(401)
        with self.lock:
            if len(self.slowed) >= SLOWED_MOST:
                self.slowed.clear()
            self.slowed[source] = t + wait
        return answer(429, seconds=wait) if max(waits.values()) else answer(401)

    def rate(self, seat, t):
        """Decision 7: RATE requests a second of one endpoint; past it, the seconds to wait."""
        key = (seat.tenant, seat.id)
        with self.lock:
            if key not in self.rates and len(self.rates) >= RATES_MOST:
                self.rates.clear()
            left, last = self.rates.get(key, (RATE, t))
            left = min(RATE, left + (t - last) * RATE)
            if left < 1:
                self.rates[key] = (left, t)
                return 1
            self.rates[key] = (left - 1, t)
        return 0

    # decision 2: enrolment

    def enrol(self, request, given, seat):
        at = web.now()
        t = web.seconds(at)
        source = self.console.source(request)
        wait = self.waiting(source, t)
        if wait:
            return answer(429, seconds=wait)
        name = text_of(given.get("name"), store.NAME)
        system, engine = text_of(given.get("system"), store.WORD), text_of(given.get("engine"), store.WORD)
        token = given.get("token") if isinstance(given.get("token"), str) else ""
        if name is None or system is None or engine is None:
            return answer(400)
        match = TOKEN.match(token[:200])
        tenant, secret = match.groups() if match else (store.NO_TENANT, "-")
        digest = store.digest_of(secret)
        id, value = secrets.token_hex(16), secrets.token_urlsafe(SECRET_BYTES)
        try:
            self.store.enrol(tenant, digest, name, system, engine, id, store.digest_of(value), at,
                             (words.RECORD_ENROLMENT, words.record_enrolled(name, system, digest[:MARK])))
        except store.Refused:
            return self.refused(source, tenant, "token", at, t)
        except store.Enrolled:
            return answer(409)
        except store.Conflict:
            return answer(429, seconds=1)
        return answer(200, "enrolled", credential="%s.%s.%s" % (tenant, id, value), endpoint=name)

    # decision 3: the lines

    def lines(self, request, given, seat):
        run, start, sent = given.get("run"), count_of(given.get("from")), given.get("lines")
        if not isinstance(run, str) or not store.RUN_ID.match(run) or start is None or not isinstance(sent, list):
            return answer(400)
        if len(sent) > LINES_MOST:
            return answer(413, most_bytes=BODY_MOST, most_lines=LINES_MOST)
        lines = []
        for entry in sent:
            if isinstance(entry, str):
                try:
                    lines.append((base64.b64decode(entry.encode("ascii"), validate=True), None))
                except (ValueError, binascii.Error, UnicodeEncodeError):
                    return answer(400)
            elif (isinstance(entry, dict) and set(entry) == {"too long", "sha256"} and count_of(entry["too long"])
                  is not None and isinstance(entry["sha256"], str) and SHA256.match(entry["sha256"])):
                lines.append((None, words.gap_too_long(entry["too long"], entry["sha256"])))
            else:
                return answer(400)
        at = web.now()
        answers, count = [], None
        for i, (line, gap) in enumerate(lines):
            try:
                got = self.store.take_run(seat.tenant, seat.endpoint, run, start + i, line, at, gap=gap)
            except store.Conflict:
                answers.append({"answer": "again"})
                break
            count = got["count"]
            if got["answer"] == "moved":
                break
            said = {"answer": got["answer"]}
            if got["answer"] == "held":
                said["why"] = "twice"
            elif got["answer"] == "taken":
                said["broken"] = got["broken"]
            answers.append(said)
        if count is None:
            count = self.store.run_count(seat.tenant, seat.endpoint, run)
        return answer(200, "lines", run=run, count=count, answers=answers)

    # decision 4: the beat

    def beat(self, request, given, seat):
        beat = count_of(given.get("beat", BEAT_DEFAULT), BEAT_LEAST, BEAT_MOST)
        engine, policy = text_of(given.get("engine"), store.WORD), text_of(given.get("policy"), store.WORD)
        waiting = count_of(given.get("waiting", 0))
        blind, gaps = given.get("blind", []), given.get("gaps", [])
        if beat is None or engine is None or policy is None or waiting is None:
            return answer(400)
        if not isinstance(blind, list) or not isinstance(gaps, list) or len(blind) > LIST_MOST or (
                len(gaps) > LIST_MOST):
            return answer(400)
        blind = [text_of(b, store.NAME) for b in blind]
        said = []
        for gap in gaps:
            if not isinstance(gap, dict) or gap.get("kind") not in GAP_KINDS:
                return answer(400)
            detail = text_of(gap.get("detail"), store.REASON - 32)
            if detail is None:
                return answer(400)
            said.append("%s: %s" % (gap["kind"], detail))
        if None in blind:
            return answer(400)
        at = web.now()
        try:
            self.store.endpoint_heard(seat.tenant, seat.endpoint, engine, policy, blind, at, beat=beat,
                                      waiting=waiting)
            for detail in said:
                self.store.gap_add(seat.tenant, seat.endpoint, detail, at)
        except store.Conflict:
            return answer(429, seconds=1)
        return answer(200, "heard", beat=beat, gaps=len(said))

    async def error(self, request, exc):
        return answer(exc.status_code)

    async def fault(self, request, exc):
        return answer(500)


def app(s, console):
    """The API as an ASGI app of its own, which web.app() puts under /api/ in the console's app."""
    api = Api(s, console)
    inner = Starlette(routes=api.routes(), exception_handlers={HTTPException: api.error, Exception: api.fault})
    inner.api = api
    return inner


class Timer:
    """Decision 5: the server's timer. tick() is one pass; start() runs one every TICK seconds until stop."""

    def __init__(self, s):
        self.store = s
        self.stop = threading.Event()
        self.thread = None

    def tick(self):
        """The walk over tenants (timer_tenants, the installation's, here alone), tenant by tenant: each tenant's
        endpoints newly silent get their line. Returns how many lines were written."""
        at = web.now()
        after, written = None, 0
        while True:
            tenants = self.store.timer_tenants(after=after, limit=store.BATCH)
            for tenant in tenants:
                while True:
                    try:
                        done = self.store.silences(tenant, at)
                    except store.StoreError as exc:
                        LOG.error(words.LOG_TIMER, type(exc).__name__)
                        break
                    written += done
                    if done < store.BATCH:
                        break
            if len(tenants) < store.BATCH:
                return written
            after = tenants[-1]

    def run(self):
        while not self.stop.wait(TICK):
            try:
                self.tick()
            except Exception as exc:   # the timer goes on; its fault is logged by its kind alone
                LOG.error(words.LOG_TIMER, type(exc).__name__)

    def start(self):
        self.thread = threading.Thread(target=self.run, name="raqib2-timer", daemon=True)
        self.thread.start()
        return self
