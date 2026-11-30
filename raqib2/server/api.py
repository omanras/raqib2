"""The endpoints' API and the server's timer (ADR-0004 with its Amendment A).

Decision 1: JSON under /api/v1/, served by the console's own app (web.app). A request of the API carries no cookie
and is outside the forged-post guard: bind() is the one function that binds it to its tenant, by the endpoint's
credential alone (Authorization: Bearer TENANT.ID.RANDOM), as a page is by its session. Every answer is JSON with
a word of its own (WORDS). A credential not known and one not right get the same answer, after the same calls.
A-1: the credential is read first; the wait of a source is given only to a request whose credential is not right
(and to an enrolment whose token is not good), and those failures are counted by the store under keys of the
API's own, apart from the sign-in's.

Decision 2: POST /api/v1/enrol {token, name, system, engine}. The token is TENANT.RANDOM. It is judged by a read
before any lock, one read for a tenant known or not (A-11); a token not good is the one refused answer, slowed as
a credential is; a name enrolled is refused in its own word. The credential is answered once.

Decisions 3 and 4: POST /api/v1/lines {run, from, lines} - each line its bytes in base64, or {"too long": bytes,
"sha256": hex} for a line longer than a request carries (A-9: a stated size a request could carry is refused) -
and POST /api/v1/beat {beat, engine, policy, blind, waiting, more, file, gaps}. Each line goes to the store's
take_run in order, one write each with the run's count, under the credential's id (A-3: withdrawn now, it takes
nothing more); the answer says, for each, taken, held (twice), a gap, again (ask again) or bounded (A-5: no new
run past the day's bound), and the count the server holds of the run - the agent's cursor follows it.

A-3, A-5, A-8: a right credential is under its endpoint's rate (RATE a second), withdrawn or not; a credential has
at most CREDENTIAL_AT_ONCE requests in the server at once, a tenant TENANT_AT_ONCE; past any of these the answer
is a wait, and nothing is written. Every request that is taken writes that its endpoint was heard.

ADR-0007 decisions 1 to 4: an enrolment and a beat may carry what the endpoint says of itself (identity_of judges
it whole, and bounds it, before anything is written); the address the console heard it from is the console's
source() of the request - the proxy's word behind an --origin - kept apart from it. GET /api/v1/bundle answers the
endpoint's bundle to a request bearing a good enrolment token alone: a request without one, or with one not good,
gets the one answer and the slowing of A-1, and is not told whether a bundle is there.

Decision 5 and A-6: Timer. The app starts it at its own start (a first pass at once, then every TICK seconds).
Each pass walks the tenants (the store's timer_tenants, the installation's, called here and nowhere else) and gives
each tenant's newly silent endpoints their line (store.silences); the store keeps each tenant's last whole pass,
and a pass that finds silence was not judged for longer than two ticks writes the server's absence instead.

Decision 7: every length is bounded before it is read whole: the body by its Content-Length and again as it
streams, each field after. Times come from web.now(), the console's one clock function. No call of the store runs
on the event loop (ADR-0003 B-11).
"""

import base64
import binascii
import ipaddress
import json
import logging
import re
import secrets
import threading

from starlette.applications import Starlette
from starlette.concurrency import run_in_threadpool
from starlette.exceptions import HTTPException
from starlette.responses import FileResponse, JSONResponse
from starlette.routing import Route

from raqib2.server import machine, store, web, words

LOG = logging.getLogger("raqib2.server.web")
BODY_MOST = 1024 * 1024        # decision 3: a body of lines, one mebibyte at most
LINES_MOST = 500               # decision 3: and 500 lines
LINE_CARRIED = (BODY_MOST - 4096) // 4 * 3   # A-9: the longest line a request carries, as base64
SMALL_MOST = 64 * 1024         # an enrolment's or a beat's body
BEAT_LEAST, BEAT_MOST, BEAT_DEFAULT = 10, 3600, 60   # decision 4
RATE = 20                      # decision 7: requests a second, of one endpoint
CREDENTIAL_AT_ONCE = 2         # A-5: requests of one credential in the server at once
TENANT_AT_ONCE = 8             # A-5: and of one tenant
RATES_MOST = 100000            # the endpoints whose rate the process keeps at once
SLOWED_MOST = 100000           # the sources the process keeps a wait of at once
TICK = store.TICK              # decision 5: the server's timer, in seconds
LIST_MOST = 64                 # the entries of blind and of gaps
SECRET_BYTES = 32              # the random part of a token and of a credential
CREDENTIAL = re.compile(r"([0-9a-f]{32})\.([0-9a-f]{32})\.([A-Za-z0-9_-]{32,128})\Z")
TOKEN = re.compile(r"([0-9a-f]{32})\.([A-Za-z0-9_-]{32,128})\Z")
SHA256 = re.compile(r"[0-9a-f]{64}\Z")
# What the agent may say; the last two are the endpoint's service's (ADR-0005 decision 1): the engine's watch ended
# (a death, said at once), and the service stopped with its child.
# ADR-0005 A-4 and A-8: and the engine's watch alive and not beating; the engine installed not the one its bundle carried.
GAP_KINDS = ("cut short", "replaced", "gone", "too long", "dropped", "ahead", "engine ended", "service stopped",
             "engine silent", "engine version")
ORGANISATION = "(the endpoints' API)"   # the organisation's name an API attempt is counted under
IDENTITY_INTERFACES, IDENTITY_ADDRESSES, IDENTITY_NOT_READ = 16, 8, 32   # ADR-0007 decision 1 (the agent's)
MAC = re.compile(r"[0-9a-f]{2}(:[0-9a-f]{2}){5,19}\Z")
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


def addresses_of(value, version):
    if not isinstance(value, list):
        return None
    out = []
    for text in value:
        try:
            address = ipaddress.ip_address(text) if isinstance(text, str) and len(text) <= 64 else None
        except ValueError:
            address = None
        if address is None or address.version != version:
            return None
        out.append(str(address))
    return out


def identity_of(value):
    """ADR-0007 decision 1: what an endpoint says of itself, judged whole and bounded - {host, system, version,
    interfaces: [{name, mac, ipv4, ipv6}], not read} - or None where any part of it is not of its shape."""
    if not isinstance(value, dict) or set(value) != {"host", "system", "version", "interfaces", "not read"}:
        return None
    host = value["host"] if value["host"] is None else text_of(value["host"], store.NAME)
    version = value["version"] if value["version"] is None else text_of(value["version"], store.NAME)
    system = text_of(value["system"], store.WORD)
    nots, interfaces = value["not read"], value["interfaces"]
    if (host is None and value["host"] is not None) or (version is None and value["version"] is not None) or (
            system is None or not isinstance(nots, list) or not isinstance(interfaces, list)
            or len(nots) > IDENTITY_NOT_READ or len(interfaces) > IDENTITY_INTERFACES):
        return None
    nots = [text_of(line, store.NAME) for line in nots]
    said = []
    for entry in interfaces:
        if not isinstance(entry, dict) or set(entry) != {"name", "mac", "ipv4", "ipv6"}:
            return None
        name = text_of(entry["name"], store.WORD)
        mac = entry["mac"]
        ipv4, ipv6 = addresses_of(entry["ipv4"], 4), addresses_of(entry["ipv6"], 6)
        if name is None or ipv4 is None or ipv6 is None or len(ipv4) + len(ipv6) > IDENTITY_ADDRESSES or not (
                mac is None or (isinstance(mac, str) and MAC.match(mac))):
            return None
        said.append({"name": name, "mac": mac, "ipv4": ipv4, "ipv6": ipv6})
    if None in nots:
        return None
    return {"host": host, "system": system, "version": version, "interfaces": said, "not read": nots}


class Seat:
    """An API request as bind() found it: its tenant, its endpoint's name and its credential's id."""

    def __init__(self, tenant, endpoint, id):
        self.tenant, self.endpoint, self.id = tenant, endpoint, id


class Api:
    """The API over one store, beside the console (whose source() says where a request comes from, B-3)."""

    def __init__(self, s, console):
        self.store = s
        self.console = console
        self.rates = {}     # (tenant, id) -> (requests left, at): decision 7
        self.slowed = {}    # a source -> the second it may fail again (A-1: only a failing request waits)
        self.flying = {}    # (tenant, id) and tenant -> requests in the server now (A-5)
        self.lock = threading.Lock()

    def routes(self):
        return [Route("/api/v1/enrol", self.route(self.enrol, bound=False, most=SMALL_MOST), methods=["POST"]),
                Route("/api/v1/lines", self.route(self.lines), methods=["POST"]),
                Route("/api/v1/beat", self.route(self.beat, most=SMALL_MOST), methods=["POST"]),
                Route("/api/v1/bundle", self.bundle, methods=["GET"])]

    def route(self, handler, bound=True, most=BODY_MOST):
        async def endpoint(request):
            seat = None
            if bound:
                seat = await run_in_threadpool(self.bind, request)
                if not isinstance(seat, Seat):
                    return seat
            try:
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
            finally:
                if seat is not None:
                    self.land(seat)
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
        tenant its first part names, its random part's digest the one kept - read first (A-1). Not right: the one
        answer, slowed by source. Right: within its rate (withdrawn or not, A-3), answered as withdrawn where it
        is, within the requests at once (A-5), and heard (A-8). A Seat, or the answer."""
        at = web.now()
        t = web.seconds(at)
        scheme, _space, value = request.headers.get("authorization", "")[:400].partition(" ")
        match = CREDENTIAL.match(value) if scheme.lower() == "bearer" else None
        tenant, id, secret = match.groups() if match else (store.NO_TENANT, store.NO_TENANT, "-")
        row = self.store.credential(tenant, id)
        if row is None or not web.same(store.digest_of(secret), row["digest"]):
            return self.refused(self.console.source(request), tenant, id, at, t)
        seat = Seat(tenant, row["endpoint"], id)
        wait = self.rate(seat, t)
        if wait:
            return answer(429, seconds=wait)
        if row["withdrawn"] is not None:
            return answer(403)
        if not self.fly(seat):
            return answer(429, seconds=1)
        try:
            self.store.heard(tenant, seat.endpoint, at)
        except store.StoreError:
            self.land(seat)
            return answer(429, seconds=1)
        return seat

    def fly(self, seat):
        """A-5: one more request of the seat's credential and tenant in the server, where both have room."""
        with self.lock:
            mine, theirs = self.flying.get((seat.tenant, seat.id), 0), self.flying.get(seat.tenant, 0)
            if mine >= CREDENTIAL_AT_ONCE or theirs >= TENANT_AT_ONCE:
                return False
            self.flying[(seat.tenant, seat.id)], self.flying[seat.tenant] = mine + 1, theirs + 1
        return True

    def land(self, seat):
        with self.lock:
            for key in ((seat.tenant, seat.id), seat.tenant):
                left = self.flying.get(key, 1) - 1
                if left > 0:
                    self.flying[key] = left
                else:
                    self.flying.pop(key, None)

    def refused(self, source, organisation, name, at, t):
        """A credential or a token not known or not right: one answer. A source asked to wait is answered with its
        wait; else the failure is counted by the store under the API's own keys (A-1, digests alone), and past the
        free attempts its source waits before it may fail again."""
        with self.lock:
            until = self.slowed.get(source)
            if until is not None and until <= t:
                del self.slowed[source]
                until = None
        if until is not None:
            return answer(429, seconds=int(until - t) + 1)
        seen = {}
        judge = web.judge_at(t)

        def judging(side, failed, last):
            seen[side] = failed
            return judge(side, failed, last)

        try:
            waits = self.store.attempt(source, ORGANISATION, organisation + "." + name, at,
                                       web.written(t - web.SOURCE_WAIT_MOST), judging, api=True)
        except store.Conflict:
            waits = {"source": 1}
        asked = max(waits.values())
        wait = asked or web.wait_for(seen.get("source", 0) + 1, at, t, web.SOURCE_WAIT_MOST)
        if wait:
            with self.lock:
                if len(self.slowed) >= SLOWED_MOST:
                    self.slowed.clear()
                self.slowed[source] = t + wait
        return answer(429, seconds=asked) if asked else answer(401)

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
        name = text_of(given.get("name"), store.NAME)
        system, engine = text_of(given.get("system"), store.WORD), text_of(given.get("engine"), store.WORD)
        token = given.get("token") if isinstance(given.get("token"), str) else ""
        identity = identity_of(given["identity"]) if "identity" in given else None
        if name is None or system is None or engine is None or (identity is None and "identity" in given):
            return answer(400)
        match = TOKEN.match(token[:200])
        tenant, secret = match.groups() if match else (store.NO_TENANT, "-")
        digest = store.digest_of(secret)
        if not self.store.token_good(tenant, digest, at):
            return self.refused(self.console.source(request), tenant, "token", at, t)
        id, value = secrets.token_hex(16), secrets.token_urlsafe(SECRET_BYTES)
        try:
            self.store.enrol(tenant, digest, name, system, engine, id, store.digest_of(value), at,
                             (words.RECORD_ENROLMENT, words.record_enrolled(name, system, digest[:MARK])),
                             identity=identity, origin=self.console.source(request))
        except store.Refused:
            return self.refused(self.console.source(request), tenant, "token", at, t)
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
            elif (isinstance(entry, dict) and set(entry) == {"too long", "sha256"}
                  and count_of(entry["too long"], LINE_CARRIED + 1) is not None
                  and isinstance(entry["sha256"], str) and SHA256.match(entry["sha256"])):
                lines.append((None, words.gap_too_long(entry["too long"], entry["sha256"])))
            else:
                return answer(400)
        at = web.now()
        answers, count = [], None
        for i, (line, gap) in enumerate(lines):
            try:
                got = self.store.take_run(seat.tenant, seat.endpoint, run, start + i, line, at, gap=gap,
                                          credential=seat.id)
            except store.Withdrawn:
                return answer(403)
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
            if got["answer"] == "bounded":
                break
        if count is None:
            count = self.store.run_count(seat.tenant, seat.endpoint, run)
        return answer(200, "lines", run=run, count=count, answers=answers)

    # decision 4: the beat

    def beat(self, request, given, seat):
        beat = count_of(given.get("beat", BEAT_DEFAULT), BEAT_LEAST, BEAT_MOST)
        engine, policy = text_of(given.get("engine"), store.WORD), text_of(given.get("policy"), store.WORD)
        waiting, more = count_of(given.get("waiting", 0)), given.get("more", False)
        file = given.get("file")
        blind, gaps = given.get("blind", []), given.get("gaps", [])
        if beat is None or engine is None or policy is None or waiting is None or not isinstance(more, bool):
            return answer(400)
        if file is not None and text_of(file, store.REASON) is None:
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
        identity = identity_of(given["identity"]) if "identity" in given else None
        if None in blind or (identity is None and "identity" in given):
            return answer(400)
        at = web.now()
        try:
            self.store.endpoint_heard(seat.tenant, seat.endpoint, engine, policy, blind, at, beat=beat,
                                      waiting=waiting, more=more, file=file or "", identity=identity,
                                      origin=self.console.source(request))
            for detail in said:
                self.store.gap_add(seat.tenant, seat.endpoint, detail, at)
        except store.Conflict:
            return answer(429, seconds=1)
        return answer(200, "heard", beat=beat, gaps=len(said))

    # ADR-0007 decision 4: the endpoint's bundle, to a good enrolment token alone

    async def bundle(self, request):
        return await run_in_threadpool(self.bundle_of, request)

    def bundle_of(self, request):
        """The token is read first, as a credential is (A-1); not good: the one answer, slowed by source, whether a
        bundle is there or not. Good: the endpoint's bundle of this console's number, or "no bundle"."""
        at = web.now()
        t = web.seconds(at)
        scheme, _space, value = request.headers.get("authorization", "")[:400].partition(" ")
        match = TOKEN.match(value) if scheme.lower() == "bearer" else None
        tenant, secret = match.groups() if match else (store.NO_TENANT, "-")
        if not self.store.token_good(tenant, store.digest_of(secret), at):
            return self.refused(self.console.source(request), tenant, "token", at, t)
        try:
            found = machine.endpoint_bundle(self.console.bundles)
        except machine.Refused:
            return answer(404, "no bundle")
        return FileResponse(found["path"], media_type="application/x-tar", filename=found["file"])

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
    """Decision 5 and A-6: the server's timer. tick() is one pass; start() runs one at once in the caller and then
    one every TICK seconds in a thread of its own until stop is set."""

    def __init__(self, s):
        self.store = s
        self.stop = threading.Event()
        self.thread = None
        self.faults = 0

    def tick(self):
        """The walk over tenants (timer_tenants, the installation's, here alone), tenant by tenant: each tenant's
        endpoints newly silent get their line, and its last whole pass is kept. Returns the lines written."""
        at = web.now()
        after, written = None, 0
        while True:
            tenants = self.store.timer_tenants(after=after, limit=store.BATCH)
            for tenant in tenants:
                while True:
                    try:
                        done = self.store.silences(tenant, at)
                    except store.StoreError as exc:
                        self.faults += 1
                        LOG.error(words.LOG_TIMER, type(exc).__name__)
                        break
                    written += done
                    if done < store.BATCH:
                        break
            if len(tenants) < store.BATCH:
                return written
            after = tenants[-1]

    def safe(self):
        try:
            return self.tick()
        except Exception as exc:   # the timer goes on; its fault is logged by its kind alone, and seen on the pages
            self.faults += 1
            LOG.error(words.LOG_TIMER, type(exc).__name__)
            return 0

    def run(self):
        while not self.stop.wait(TICK):
            self.safe()

    def start(self):
        self.safe()
        self.thread = threading.Thread(target=self.run, name="raqib2-timer", daemon=True)
        self.thread.start()
        return self
