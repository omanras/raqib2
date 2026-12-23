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
ADR-0009: a line may come as its digest alone, {sha256, prev, host, run, n} (digest_of_line judges it); the store
checks it against the run's chain and stores nothing of it, and answers it counted - as it answers a line sent
whole that carries no alarm and breaks nothing (an older agent's). A beat writes no row of a line.

A-3, A-5, A-8: a right credential is under its endpoint's rate (RATE a second), withdrawn or not; a credential has
at most CREDENTIAL_AT_ONCE requests in the server at once, a tenant TENANT_AT_ONCE; past any of these the answer
is a wait, and nothing is written. Every request that is taken writes that its endpoint was heard.

ADR-0007 decisions 1 to 4: an enrolment and a beat may carry what the endpoint says of itself (identity_of judges
it whole, and bounds it, before anything is written); the address the console heard it from is the console's
source() of the request - the proxy's word behind an --origin - kept apart from it. GET /api/v1/bundle answers the
endpoint's bundle to a request bearing a good enrolment token alone: a request without one, or with one not good,
gets the one answer and the slowing of A-1, and is not told whether a bundle is there. ADR-0010 F-3: with
?system=windows the same route, by the same rule, answers the Windows endpoint's bundle the console read at its start
(a word chosen from two, never a path); a word it does not know is answered as no bundle.

ADR-0012 decisions 6, 7: a beat may say that its agent takes policies (takes: true) and, with it, the rules its
engine reported off or refused and a refusal of a policy - ADR-0014 B-0 (P4.4): or, in a field of its own (not_policy),
that the rules in force are not its policy's, taken in place of the refusal's copy an agent keeps for a console of
0.20.0 (said_of takes them, bounded: A-3, what it says of its policy
never costs its beat - a list past its bound cut and the rest counted, a reason past its bound cut and marked, no
list kept as not said); ADR-0014 E-4: and each of its protected places by its label, watched or NOT protected with the
watch's reason, and the count of another system's passed over (places_of: bounded, never the cost of the beat; no
list: not said); the store keeps what it said in place of the last, and the answer names the word of its
group's policy in force (policy), its own group read alone - to such an agent alone, and none where its group is not
kept (A-6): an agent of 0.14.0 says none of it and is answered as before. POST /api/v1/policy {policy} gives the
document of that word to the credential of an endpoint whose group's policy in force it is, and to none other.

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
import hashlib
import ipaddress
import json
import logging
import re
import secrets
import threading

from starlette.applications import Starlette
from starlette.concurrency import run_in_threadpool
from starlette.exceptions import HTTPException
from starlette.responses import JSONResponse, Response
from starlette.routing import Route

from raqib import event

from raqib2 import agent as wire
from raqib2.server import apart, machine, store, web, words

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
NOT_SERVED_WAIT = 60           # ADR-0023 decision 4: the seconds an endpoint of a customer not served waits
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
IDENTITY_INTERFACES, IDENTITY_ADDRESSES, IDENTITY_NOT_READ = 16, 8, 33   # ADR-0007 decision 1 (the agent's 32, and
                                                                           # the line that counts what it cut)
IDENTITY_BYTES = 32 * 1024     # A-4: what an identity whole may add to a beat's body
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


def address_of(text, version=None):
    """ADR-0007 A-4: an address with no zone (of the version given), as its normal text; None for anything else."""
    if not isinstance(text, str) or not text.isascii() or "%" in text or len(text) > 64:
        return None
    try:
        address = ipaddress.ip_address(text)
    except ValueError:
        return None
    return str(address) if version is None or address.version == version else None


def digest_of_line(entry):
    """ADR-0009 decision 2: a line's digest in its place - {sha256, prev, host, run[, n]} judged whole - or None."""
    if not isinstance(entry, dict) or not {"sha256", "prev", "host", "run"} <= set(entry) <= {
            "sha256", "prev", "host", "run", "n"}:
        return None
    prev, n = entry["prev"], entry.get("n")
    if not isinstance(entry["sha256"], str) or not SHA256.match(entry["sha256"]) or not isinstance(prev, str) or not (
            prev == "first" or SHA256.match(prev)):
        return None
    if text_of(entry["host"], store.NAME) is None or text_of(entry["run"], store.NAME) is None:
        return None
    if "n" in entry and count_of(n, 0, wire.N_MOST) is None:   # A-6: the one bound
        return None
    return entry


def digest_of_said(value):
    """A-4: the digest of an identity as the agent sent it (its canonical JSON): what a beat names it by after."""
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode(
        "ascii")).hexdigest()


def identity_of(value):
    """ADR-0007 decision 1 and A-4: what an endpoint says of itself, each part judged and bounded: a part not of its
    form is left out and said. Returns (the identity - {host, system, version, interfaces: [{name, mac, device,
    ipv4, ipv6}], not read} - or None where nothing of it is of its form, the server's words of what was left)."""
    left = []
    if not isinstance(value, dict):
        return None, [words.identity_left_whole()]
    strange = [key for key in value if key not in ("host", "system", "version", "interfaces", "not read")]
    if strange:
        left.append(words.identity_left_words(len(strange)))
    said = {"host": None, "system": None, "version": None, "interfaces": [], "not read": []}
    for key, bound in (("host", store.NAME), ("system", store.WORD), ("version", store.NAME)):
        if value.get(key) is not None:
            said[key] = text_of(value[key], bound)
            if said[key] is None:
                left.append(words.identity_left_part(key))
    interfaces = value.get("interfaces", [])
    if not isinstance(interfaces, list):
        left.append(words.identity_left_part("interfaces"))
        interfaces = []
    if len(interfaces) > IDENTITY_INTERFACES:
        left.append(words.identity_cut("interfaces", len(interfaces) - IDENTITY_INTERFACES, IDENTITY_INTERFACES))
    for place, entry in enumerate(interfaces[:IDENTITY_INTERFACES], 1):
        name = text_of(entry.get("name"), store.WORD) if isinstance(entry, dict) else None
        if name is None:
            left.append(words.identity_left_interface(place))
            continue
        mac, device = entry.get("mac"), entry.get("device")
        if mac is not None and not (isinstance(mac, str) and MAC.match(mac)):
            left.append(words.identity_left_of(place, "hardware address"))
            mac = None
        if device is not None and not isinstance(device, bool):
            left.append(words.identity_left_of(place, "word of a device"))
            device = None
        found = {"name": name, "mac": mac, "device": device, "ipv4": [], "ipv6": []}
        bad = 0
        for family, version in (("ipv4", 4), ("ipv6", 6)):
            given = entry.get(family, [])
            for text in given if isinstance(given, list) else [None]:
                address = address_of(text, version)
                if address is None:
                    bad += 1
                else:
                    found[family].append(address)
        if bad:
            left.append(words.identity_left_addresses(place, bad))
        more = len(found["ipv4"]) + len(found["ipv6"]) - IDENTITY_ADDRESSES
        if more > 0:
            left.append(words.identity_cut("addresses of the interface at place %d" % place, more, IDENTITY_ADDRESSES))
            found["ipv4"] = found["ipv4"][:IDENTITY_ADDRESSES]
            found["ipv6"] = found["ipv6"][:IDENTITY_ADDRESSES - len(found["ipv4"])]
        said["interfaces"].append(found)
    nots = value.get("not read", [])
    nots = nots if isinstance(nots, list) else [None]
    if len(nots) > IDENTITY_NOT_READ:
        left.append(words.identity_cut("lines of what it could not read", len(nots) - IDENTITY_NOT_READ,
                                       IDENTITY_NOT_READ))
    kept = [text_of(line, store.NAME) for line in nots[:IDENTITY_NOT_READ]]
    if None in kept:
        left.append(words.identity_left_part("not read"))
    said["not read"] = [line for line in kept if line is not None]
    if said["system"] is None:
        said["system"] = words.NOT_SAID_WORD
    return said, left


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
                Route("/api/v1/beat", self.route(self.beat, most=SMALL_MOST + IDENTITY_BYTES), methods=["POST"]),
                Route("/api/v1/policy", self.route(self.policy_of, most=SMALL_MOST), methods=["POST"]),   # ADR-0012
                Route("/api/v1/collected", self.route(self.collected), methods=["POST"]),   # ADR-0021 decision 11
                Route("/api/v1/bundle", self.fetched(self.bundle_of), methods=["GET"]),
                Route(machine.SCRIPT_PATH + "{key}", self.fetched(self.script_of), methods=["GET"])]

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
            with self.lock:   # ADR-0020 A-3: at its most the map sheds its oldest, never all
                self.slowed.pop(source, None)
                while len(self.slowed) >= SLOWED_MOST:
                    del self.slowed[next(iter(self.slowed))]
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
        identity, left = identity_of(given["identity"]) if "identity" in given else (None, [])
        digest = digest_of_said(given["identity"]) if identity is not None else None
        if name is None or system is None or engine is None:
            return answer(400)
        match = TOKEN.match(token[:200])
        tenant, secret = match.groups() if match else (store.NO_TENANT, "-")
        said_digest, digest = digest, store.digest_of(secret)
        if not self.store.token_good(tenant, digest, at):
            return self.refused(self.console.source(request), tenant, "token", at, t)
        id, value = secrets.token_hex(16), secrets.token_urlsafe(SECRET_BYTES)
        try:
            self.store.enrol(tenant, digest, name, system, engine, id, store.digest_of(value), at,
                             (words.RECORD_ENROLMENT, words.record_enrolled(name, system, digest[:MARK])),
                             identity=identity, origin=origin_of(self.console.source(request)),
                             identity_digest=said_digest, left=left)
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
                    lines.append((base64.b64decode(entry.encode("ascii"), validate=True), None, None))
                except (ValueError, binascii.Error, UnicodeEncodeError):
                    return answer(400)
            elif (isinstance(entry, dict) and set(entry) == {"too long", "sha256"}
                  and count_of(entry["too long"], LINE_CARRIED + 1) is not None
                  and isinstance(entry["sha256"], str) and SHA256.match(entry["sha256"])):
                lines.append((None, words.gap_too_long(entry["too long"], entry["sha256"]),
                              {"sha256": entry["sha256"]}))
            elif digest_of_line(entry) is not None:
                lines.append((None, None, entry))
            elif (isinstance(entry, dict) and set(entry) == {"refused", "sha256"}
                  and text_of(entry["refused"], wire.REFUSED_MOST) is not None
                  and isinstance(entry["sha256"], str) and SHA256.match(entry["sha256"])):   # A-6: passed as a gap
                lines.append((None, words.gap_refused(entry["refused"], entry["sha256"]), {"sha256": entry["sha256"]}))
            else:
                return answer(400, why="line %d of the request is neither a line, a digest of one, nor a gap" % (
                    len(lines) + 1))
        at = web.now()
        answers, count = [], None
        for i, (line, gap, counted) in enumerate(lines):
            try:
                got = self.store.take_run(seat.tenant, seat.endpoint, run, start + i, line, at, gap=gap,
                                          credential=seat.id, counted=counted)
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
        if None in blind:
            return answer(400)
        takes = given.get("takes") is True   # ADR-0012 A-3: what it says of its policy never costs its beat
        policy_said = said_of(given) if takes else None
        places = places_of(given) if takes else None   # ADR-0014 E-4: and of its places: never the cost of its beat
        notices = notices_of(given) if takes else None   # ADR-0015 decision 7: what it told its person, in counts
        identity, left, said_digest, kept = None, [], None, None
        if "identity" in given:   # A-4: whole, at enrolment and when it changes; a part not of its form left out
            identity, left = identity_of(given["identity"])
            said_digest = digest_of_said(given["identity"]) if identity is not None else None
            kept = "kept"
        elif isinstance(given.get("identity_digest"), str):   # A-4: otherwise its digest
            held = self.store.endpoint(seat.tenant, seat.endpoint)
            kept = "kept" if held is not None and web.same(given["identity_digest"],
                                                          held.get("identity_digest") or "") else "wanted"
        local = None
        if given.get("local") is not None:   # A-5: the address it reaches the console from, by its socket's word
            local = address_of(given["local"])
            if local is None:
                left.append(words.LOCAL_NOT_AN_ADDRESS)
        at = web.now()
        try:
            self.store.endpoint_heard(seat.tenant, seat.endpoint, engine, policy, blind, at, beat=beat,
                                      waiting=waiting, more=more, file=file or "", identity=identity,
                                      origin=origin_of(self.console.source(request)), identity_digest=said_digest,
                                      local=local, left=left, said=policy_said, places=places, notices=notices)
            for detail in said:
                self.store.gap_add(seat.tenant, seat.endpoint, detail, at)
        except store.Conflict:
            return answer(429, seconds=1)
        more_ = {"identity": kept} if kept else {}
        try:   # ADR-0021 decisions 10, 14: what it says of collections kept; a request in hand to a beat that collects
            held = self.store.collection_heard(seat.tenant, seat.endpoint, given.get("collects") == 1, at,
                                               words.record_collection)
        except store.Conflict:
            return answer(429, seconds=1)
        if held is not None and given.get("collects") == 1:
            more_["collect"] = request_of(held)
        if takes:   # ADR-0012 decision 7: the word of its group's policy, to an agent that takes policies alone; A-6:
            state = self.store.endpoint_policy(seat.tenant, seat.endpoint)   # its own group read alone, and a group
            if state is not None and state["kept"]:                          # not kept gives it none
                more_["policy"] = state["word"]
        return answer(200, "heard", beat=beat, gaps=len(said), **more_)

    # ADR-0012 decision 7: the policy's document, on the road the lines go

    def policy_of(self, request, given, seat):
        """POST /api/v1/policy {policy: WORD}: the document of the policy in force in the group of the endpoint the
        credential is of, where WORD is its word - {policy, document}, the document its bytes as text, which the
        agent holds to the word before it gives them to its own engine; else 404, with the word in force. It is the
        credential's endpoint's group's alone: no other group's, no other policy of its history."""
        asked = text_of(given.get("policy"), store.WORD)
        if asked is None or set(given) != {"policy"}:
            return answer(400)
        state = self.store.endpoint_policy(seat.tenant, seat.endpoint)   # A-6: its own group, read alone
        if state is None or not state["kept"]:
            return answer(404)   # A-6: a group not kept gives no policy
        row = self.store.policy(seat.tenant, state["group"], state["number"]) if (
            state["number"] and asked == state["word"]) else None
        if row is None or row["word"] != asked:
            return answer(404, policy=state["word"])
        return answer(200, "policy", policy=row["word"], document=row["document"])

    # ADR-0021 decisions 11, 12: a part of a collection, on the road the lines go

    def collected(self, request, given, seat):
        """POST /api/v1/collected {id, part, kind, place or places, lines or digests, before, last, said}: one part of
        a collection, taken by the store only where it answers a request of this credential's tenant, made for its
        endpoint, in hand, before its end, the next part in its order. Anything else gets the one answer (404, the
        same words, after the same calls) and is a finding of the server's own for that endpoint, bounded; no error
        names a tenant, an id or a value sent, and nothing of a line is logged (rule 11)."""
        part = part_of(given)
        if part is None:
            return answer(400)
        try:
            got = self.store.collection_part(seat.tenant, seat.endpoint, given["id"], given["part"], part, web.now(),
                                             words.record_collection)
        except store.Conflict:
            return answer(429, seconds=1)
        if got is None:
            return answer(404, COLLECT_NONE)
        return answer(200, "collected", ended=got["ended"])

    # ADR-0007 decision 4, A-6 and A-7: the endpoint's bundle and the script, to a good token alone

    def fetched(self, handler):
        async def endpoint(request):
            return await run_in_threadpool(handler, request)
        return endpoint

    def fetch(self, request, tenant, digest, at, t, what):
        """A-7: a token's fetch, under the rate and the requests at once of any credential, at most
        store.FETCHES_MOST, each in the record. None where it may go on; else the answer."""
        seat = Seat(tenant, "(a fetch)", "fetch." + digest[:24])
        wait = self.rate(seat, t)
        if wait:
            return answer(429, seconds=wait)
        if not self.fly(seat):
            return answer(429, seconds=1)
        try:
            self.store.token_fetched(tenant, digest, at, (words.RECORD_ENROLMENT, what))
        except store.Refused:
            return answer(403, "fetches spent")
        except store.Conflict:
            return answer(429, seconds=1)
        finally:
            self.land(seat)
        return None

    def bundle_of(self, request):
        """The token is read first, as a credential is (A-1); not good: the one answer, slowed by source, whether a
        bundle is there or not. Good: a fetch (A-7), then the endpoint's bundle the console read at its start, or
        "no bundle"."""
        at = web.now()
        t = web.seconds(at)
        scheme, _space, value = request.headers.get("authorization", "")[:400].partition(" ")
        match = TOKEN.match(value) if scheme.lower() == "bearer" else None
        tenant, secret = match.groups() if match else (store.NO_TENANT, "-")
        digest = store.digest_of(secret)
        if not self.store.token_good(tenant, digest, at):
            return self.refused(self.console.source(request), tenant, "token", at, t)
        system = request.query_params.get("system", "linux")   # ADR-0010 F-3: a word, never a path
        if system == machine.WINDOWS_SYSTEM:
            found, said, kind = self.console.windows, words.record_windows_bundle_fetched, "application/zip"
        elif system == "linux":
            found, said, kind = self.console.bundle, words.record_bundle_fetched, "application/x-tar"
        else:
            found = None
        if found is None:
            return answer(404, "no bundle")
        stop = self.fetch(request, tenant, digest, at, t, said(digest[:MARK]))
        if stop is not None:
            return stop
        return Response(found["data"], media_type=kind, headers={
            "content-disposition": "attachment; filename=%s" % found["file"]})

    def script_of(self, request):
        """A-6: the script of a token for one machine, at the address good for its hour (TENANT.RANDOM, the random
        part's digest kept with the token); not good: the one answer, slowed by source."""
        at = web.now()
        t = web.seconds(at)
        key = request.path_params.get("key", "")
        tenant, _dot, secret = key.partition(".") if machine.FETCH_KEY.match(key) else (store.NO_TENANT, ".", "-")
        held = self.store.machine_token(tenant, store.digest_of(secret), at)
        if held is None:
            return self.refused(self.console.source(request), tenant, "script", at, t)
        try:
            script = self.console.machine_script(held["address"])
        except machine.Refused:
            return answer(404, "no script")
        stop = self.fetch(request, tenant, held["digest"], at, t, words.record_script_fetched(held["digest"][:MARK]))
        if stop is not None:
            return stop
        return Response(script.encode("ascii"), media_type="text/x-shellscript; charset=us-ascii")

    async def error(self, request, exc):
        return answer(exc.status_code)

    async def fault(self, request, exc):
        return answer(500)

    async def busy_now(self, request, exc):
        """ADR-0023 A-4: no connection of its customer's store came within its wait - 429 busy, a second, no fault."""
        return answer(429, "busy", seconds=1)

    async def busy(self, request, exc):
        """ADR-0023 decision 4: its customer's store is not served - the endpoint is answered busy with a time to come
        back, and keeps its queue (rule 4); its absence is written when it is served again."""
        return answer(429, "busy", seconds=NOT_SERVED_WAIT)


def cut_text(value, most):
    """ADR-0012 A-3: a text of the endpoint's, kept whole where it is at most `most` bytes of UTF-8 with no control
    character, else cut there and marked cut: (text, cut) - or (None, False) where it is no text at all."""
    if not isinstance(value, str) or not value or any(ord(ch) < 32 or ord(ch) == 127 for ch in value):
        return None, False
    try:
        data = value.encode("utf-8")
    except UnicodeEncodeError:
        return None, False
    if len(data) <= most:
        return value, False
    return data[:most].decode("utf-8", "ignore"), True


def said_of(given):
    """ADR-0012 decision 6, A-3: what an agent that takes policies says of its policy beside its word - never the cost
    of its beat: {off: None (it said no list) or the rules its engine reported off or refused, each {rule, why, cut}
    - at most store.SAID_OFF_MOST kept, a reason past store.SAID_WHY_MOST bytes cut and marked cut; more: those said
    past the bound, or not of their form; refused: None or its engine's refusal of a policy, {policy, why, cut}}."""
    off, more = given.get("off"), 0
    kept = None
    if isinstance(off, list):
        kept = []
        for entry in off:
            rule = text_of(entry.get("rule"), store.WORD) if isinstance(entry, dict) else None
            why, cut = cut_text(entry.get("why"), store.SAID_WHY_MOST) if isinstance(entry, dict) else (None, False)
            if rule is None or why is None or len(kept) >= store.SAID_OFF_MOST:
                more += 1
                continue
            kept.append({"rule": rule, "why": why, "cut": cut})
    refused = given.get("refused")
    if isinstance(refused, dict):
        word = text_of(refused.get("policy"), store.WORD)
        why, cut = cut_text(refused.get("why"), store.REASON)
        refused = {"policy": word, "why": why, "cut": cut} if word is not None and why is not None else None
    else:
        refused = None
    not_policy = given.get("not_policy")   # ADR-0014 B-0 (P4.4): the saying in words and a field of its own
    if isinstance(not_policy, dict):
        word = text_of(not_policy.get("policy"), store.WORD)
        why, cut = cut_text(not_policy.get("why"), store.REASON)
        if word is not None and store.not_the_policys(why):   # read in its own words alone; in place of the copy
            refused = {"policy": word, "why": why, "cut": cut}   # the beat's refusal holds for a console of 0.20.0
    return {"off": kept, "more": more, "refused": refused}


def places_of(given):
    """ADR-0014 E-4: what an agent that takes policies says of its protected places - never the cost of its beat:
    None where it says no list of them (an agent before P4.3: shown as not having said), else {places: each {label,
    state (watched or not protected), why (None where watched), cut} - at most store.PLACES_SAID_MOST kept, a label
    past store.PLACE_LABEL_MOST bytes or of no form, or a state not known, counted and not kept; a reason past
    store.SAID_WHY_MOST bytes cut and marked cut - more: those not kept, and those the agent said it left out
    (places_more), other: the places of another system it said it passed over (places_other)}."""
    listed = given.get("places")
    if not isinstance(listed, list):
        return None
    kept, more = [], count_of(given.get("places_more", 0)) or 0
    for entry in listed:
        label = text_of(entry.get("label"), store.PLACE_LABEL_MOST) if isinstance(entry, dict) else None
        state = entry.get("state") if isinstance(entry, dict) else None
        why, cut = (None, False)
        if state == "not protected":
            why, cut = cut_text(entry.get("why"), store.SAID_WHY_MOST)
            if why is None:
                why = words.PLACE_NO_REASON
        if label is None or state not in store.PLACE_STATES or len(kept) >= store.PLACES_SAID_MOST:
            more += 1
            continue
        kept.append({"label": label, "state": state, "why": why, "cut": cut})
    return {"places": kept, "more": min(more, store.BIGGEST), "other": count_of(given.get("places_other", 0)) or 0}


def notices_of(given):
    """ADR-0015 decision 7: what an agent that takes policies said it told the person at the machine - counts alone,
    never the cost of its beat: None where it said nothing of it, or not of its form; else {made, policy, nobody,
    since (its service's start, None where not of the written form), before (P4.5b, A-7: None where not said), road
    (A-4: what its road counted, each of store.ROAD_COUNTS, or None)} - nothing of who called."""
    said = given.get("notices")
    if not isinstance(said, dict):
        return None
    counts = {key: count_of(said.get(key)) for key in ("made", "policy", "nobody")}
    if any(value is None or value > store.BIGGEST for value in counts.values()):
        return None
    since = said.get("since")
    before = count_of(said.get("before"))   # P4.5b (A-7): None where not said
    road = given.get("road")   # P4.5b (A-4): what its road counted - counts alone, or None
    road = {key: count_of(road.get(key)) for key in store.ROAD_COUNTS} if isinstance(road, dict) else None
    if road is not None and any(value is None for value in road.values()):
        road = None
    return dict(counts, since=since if isinstance(since, str) and event.instant(since) else None, before=before,
                road=road)


COLLECT_NONE = "no such collection"   # ADR-0021 decision 12: the one answer to a part that answers no request held
PART_KINDS = {"lines": 0, "digests": 1, "not counted": 2, "end": 3}   # decision 6: a part's kinds, in their order
# decision 13: what the endpoint may say at a collection's end - its words, each judged, never a line's bytes
PART_SAID = {"older": {"first"}, "empty": {"before", "after"}, "cut": {"bound"}, "digests": set(), "file": {"how"},
             "run": set(), "refused": {"refused"}, "clock": set(), "long": {"count", "place"},   # A-5: a line too long
             "fault": {"kind"}}   # ADR-0023 C-12: the agent's own work failed, by the kind of its fault
FAULT_KIND = re.compile(r"[A-Za-z][A-Za-z0-9_]{0,63}\Z")
FILE_HOW = ("not there", "not readable")
SAID_MOST = 16


def request_of(row):
    """Decision 10: a collection in hand as a beat's answer carries it - its id, the run, the places (from None: the
    endpoint's to choose by each line's time), the span, whether lines not counted when asked are asked too, the
    bounds, the part the server takes next, its end, and when it was asked (the person is told it)."""
    return {"id": row["id"], "run": row["run"], "from": row["place_from"], "to": row["place_to"],
            "since": row["since"], "until": row["until"], "backlog": bool(row["backlog"]), "most": row["bounds"],
            "part": row["parts"] + 1, "ends": store._instant_text(row["ends"]), "asked": row["asked"]}


def part_of(given):
    """Decisions 11, 12: a part judged whole before the store is asked - its fields, each of its form and bound (at
    most store.COLLECT_PART_LINES lines of store.COLLECT_PART_BYTES bytes, or store.COLLECT_PART_DIGESTS digests); the
    endpoint's words of its end, each one of PART_SAID with its own values. Returns the part as the store takes it,
    or None."""
    if not isinstance(given, dict) or not {"id", "part", "kind"} <= set(given) <= {
            "id", "part", "kind", "place", "places", "lines", "digests", "before", "said"}:
        return None
    if not isinstance(given["id"], str) or not store.READ_ID.match(given["id"]) or count_of(given["part"], 1) is None:
        return None
    kind = PART_KINDS.get(given["kind"]) if isinstance(given["kind"], str) else None
    if kind is None or (kind == 3) != ("said" in given) or (kind == 3 and set(given) - {"id", "part", "kind", "said"}
                                                            not in (set(), {"place", "before"})):
        return None
    out = {"kind": kind, "lines": [], "digests": [], "digest": hashlib.sha256(json.dumps(
        given, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("ascii")).hexdigest()}   # A-9
    if kind == 3:
        pass
    elif kind in (0, 2):
        lines = given.get("lines", [])
        if not isinstance(lines, list) or len(lines) > store.COLLECT_PART_LINES or "digests" in given:
            return None
        size = 0
        for entry in lines:
            try:
                raw = base64.b64decode(entry.encode("ascii"), validate=True) if isinstance(entry, str) else None
            except (ValueError, binascii.Error, UnicodeEncodeError):
                raw = None
            if raw is None:   # ADR-0023 A-20: a line holding a line feed is judged by the store - the one answer and
                return None   # its finding with an alarm (ADR-0022 A-19), never a 400 of its own
            size += len(raw)
            out["lines"].append(raw)
        if size > store.COLLECT_PART_BYTES:
            return None
    else:
        digests = given.get("digests", [])
        if not isinstance(digests, list) or len(digests) > store.COLLECT_PART_DIGESTS or "lines" in given or not all(
                isinstance(d, str) and SHA256.match(d) for d in digests):
            return None
        out["digests"] = list(digests)
    if kind == 3 and "place" not in given:
        pass
    elif kind == 2:
        places = given.get("places")
        if not isinstance(places, list) or len(places) != len(out["lines"]) or "place" in given or not all(
                count_of(p) is not None for p in places) or any(a >= b for a, b in zip(places, places[1:])):
            return None
        out["places"] = places
    else:
        if count_of(given.get("place")) is None or "places" in given:
            return None
        out["place"] = given["place"]
    before = given.get("before")
    if before is not None and not (isinstance(before, str) and (before == store.CHAIN_FIRST or SHA256.match(before))):
        return None
    out["before"] = before
    said = given.get("said", [])
    if not isinstance(said, list) or len(said) > SAID_MOST:
        return None
    out["said"] = []
    for entry in said:
        word = entry.get("word") if isinstance(entry, dict) else None
        if word not in PART_SAID or set(entry) != PART_SAID[word] | {"word"}:
            return None
        for key in PART_SAID[word]:
            value = entry[key]
            if key in ("first", "before", "after"):
                if not (value is None and key != "first") and not (isinstance(value, str) and web.time_param(value)):
                    return None
            elif key == "bound" and value not in ("lines", "bytes", "digests", "part"):
                return None
            elif key == "how" and value not in FILE_HOW:
                return None
            elif key == "refused" and value not in wire.COLLECT_REFUSALS:
                return None
            elif key == "kind" and not (isinstance(value, str) and FAULT_KIND.match(value)):
                return None
            elif key in ("count", "place") and count_of(value, 1 if key == "count" else 0) is None:
                return None
        out["said"].append(dict(entry))
    return out


def origin_of(text):
    """A-4: the address the console heard an endpoint from: an address with no zone, or said as not one."""
    return address_of(text) or words.NOT_AN_ADDRESS


def app(s, console):
    """The API as an ASGI app of its own, which web.app() puts under /api/ in the console's app."""
    api = Api(s, console)
    inner = Starlette(routes=api.routes(), exception_handlers={HTTPException: api.error, store.NotServed: api.busy,
                                                               store.Busy: api.busy_now, Exception: api.fault})
    inner.api = api
    return inner


class Timer:
    """Decision 5 and A-6: the server's timer. tick() is one pass; start() runs one at once in the caller and then
    one every TICK seconds in a thread of its own until stop is set."""

    def __init__(self, s, console=None):
        self.store = s
        self.console = console   # ADR-0008 A-1: the console whose entered sessions that lapsed are left
        self.outputs = console.outputs if console is not None else None   # ADR-0011: the console's sending
        self.stop = threading.Event()
        self.thread = None
        self.faults, self.faults_lock = 0, threading.Lock()
        self.codes_beyond = False   # ADR-0024 F-8: said that more codes are open than a pass reads, while it lasts
        self.apart = getattr(console, "apart", None) or apart.SHARED   # ADR-0023 decision 6
        # decision 6, C-7: whether a customer's pass is a finding open is read from the directory at each pass

    def tick(self):
        """The walk over tenants (timer_tenants, the installation's, here alone), tenant by tenant: each tenant's
        endpoints newly silent get their line, and its last whole pass is kept. Returns the lines written."""
        at = web.now()
        before = web.written(web.seconds(at) - store.PENDING_MOST)   # ADR-0008 A-5: keys made, not confirmed
        after, written, due = None, 0, {}
        if self.console is not None:
            try:   # C-3: a fault of the lapses is logged by its kind; the silences are judged all the same
                self.console.lapse(at, run=self.apart_run)   # A-1, C-5: each leaving written apart, by the deadline
            except Exception as exc:
                LOG.error("the timer: the entered sessions' lapses: a fault of the kind %s", type(exc).__name__)
            try:   # ADR-0013 A-4: the pair in force ended or ending, said once a day at most
                self.console.pair_ending(at, daily=True)
            except Exception as exc:
                LOG.error(words.LOG_TIMER, type(exc).__name__)
        self.store.operator_factor_pending_clear(before)
        self.stores_tick(at)
        reading_ = getattr(self.console, "reading", None) if self.console is not None else None
        if reading_ is not None:
            try:   # ADR-0021 A-17 (G-1): the wrong tries of an hour that is over, written once
                reading_.flush(at)
            except Exception as exc:
                LOG.error(words.LOG_TIMER, type(exc).__name__)
        while True:
            tenants = self.store.timer_tenants(after=after, limit=store.BATCH)
            # ADR-0023 decision 6: each customer passed apart - a deadline of its own, four at once - so that one slow
            # or failing is a finding of the installation's and the next customer's silences are judged on time
            got = self.apart.each("timer", tenants, lambda tenant: self.tenant_pass(tenant, at, before),
                                  apart.TIMER_SECONDS)
            late, unpassed = 0, self.unpassed_held()   # C-7: the findings open, read from the directory
            for tenant in tenants:
                kind, value = got[tenant]
                if kind == apart.DONE:
                    done, since, failed = value
                    written += done
                    if since is not None:
                        due[tenant] = since
                    if not failed:   # C-2: a pass ended whole and within its deadline alone ends its finding
                        if tenant in unpassed:
                            self.passed_said(tenant, None, at)
                        continue
                    kind = None   # C-2: a step failed - a failed pass (its fault counted and logged by the step)
                elif kind == apart.FAULT:
                    self.fault(value)
                late += 1   # F-10 (T-2): a pass that could not begin is said as that, not as late
                self.passed_said(tenant, "fault" if kind in (apart.FAULT, None) else "not begun" if kind in (
                    apart.RUNNING, apart.CROWDED) else "late", at)
            if late:
                LOG.error(words.LOG_PASS_LATE, late)
            if len(tenants) < store.BATCH:
                if due:
                    try:   # decision 4, A-7: the passes begin in threads of their own; the tick goes on
                        self.outputs.dispatch(due)
                    except Exception as exc:
                        self.fault()
                        LOG.error(words.LOG_TIMER, type(exc).__name__)
                return written
            after = tenants[-1]

    def tenant_pass(self, tenant, at, before):
        """One customer's pass of the timer (decision 6: run apart, by its deadline): its factors' pending keys, its
        endpoints' silences, its sign-in's sweeps, its collections and reading tokens due, its output. Returns (the
        lines written, the time its output is due from or None, whether any step failed)."""
        written, due_since, failed = 0, None, False   # C-2: any step failed is a failed pass
        try:
            self.store.factor_pending_clear(tenant, before)
        except store.StoreError as exc:
            failed = self.fault() or True
            LOG.error(words.LOG_TIMER, type(exc).__name__)
        while True:
            try:
                done = self.store.silences(tenant, at)
            except store.StoreError as exc:
                failed = self.fault() or True
                LOG.error(words.LOG_TIMER, type(exc).__name__)
                break
            written += done
            if done < store.BATCH:
                break
        if self.console is not None:
            try:   # ADR-0022 decisions 4, 19: starts and marks swept; a provider's discovery once a day
                self.console.sso_tick(tenant, at)
            except Exception as exc:
                failed = self.fault() or True
                LOG.error(words.LOG_TIMER, type(exc).__name__)
        try:   # ADR-0021 decision 5: collections past their end, ended as not answered; A-9, A-12
            self.store.collections_due(tenant, at, words.record_collection)
        except store.StoreError as exc:
            failed = self.fault() or True
            LOG.error(words.LOG_TIMER, type(exc).__name__)
        try:   # ADR-0020 decisions 5, 15 (rule 4), A-6: tokens past their end, readers that stopped, hours over
            self.store.read_tokens_due(tenant, at, lambda name, id, ends, hours: (
                words.READ_SERVER, words.record_read_by_date(name, id, ends, hours)), words.read_quiet_detail,
                lambda name, id, hours: (words.read_who(name), words.record_read_hours(name, id, hours)))
        except store.StoreError as exc:
            failed = self.fault() or True
            LOG.error(words.LOG_READ_DUE, type(exc).__name__)
        if self.outputs is not None:
            try:   # ADR-0011 A-6: the finding of a failing at its bound, by the tick; A-7: who is due
                self.store.output_failing(tenant, at)
                since = self.outputs.due(tenant, at)
                if since is not None:
                    due_since = since
            except Exception as exc:
                failed = self.fault() or True
                LOG.error(words.LOG_TIMER, type(exc).__name__)
        return written, due_since, failed

    def apart_run(self, kind, keys, one):
        """C-5: the tick's other work, each customer (or session) apart and by the timer's deadline, as the passes
        are: one late or failing is logged by its kind, and the others go on."""
        got = self.apart.each(kind, keys, one, apart.TIMER_SECONDS)
        skipped = 0
        for _key, (k, value) in got.items():
            if k == apart.FAULT:
                self.fault(value)
            elif k != apart.DONE:
                skipped += 1
        if skipped:   # F-10 (T-2): what was skipped, counted - late, or not begun
            LOG.error(words.LOG_TIMER_SKIPPED, kind, skipped)
        return got

    def unpassed_held(self):
        """C-7: the customers whose "not passed" finding is open in the directory (read, never kept in memory)."""
        try:
            return {f["tenant"] for f in self.store.installation_findings(limit=store.BATCH)
                    if f["kind"] == store.PASS_KIND}
        except Exception as exc:
            self.fault(exc)
            return set()

    def fault(self, exc=None):
        with self.faults_lock:
            self.faults += 1
        if exc is not None:
            LOG.error(words.LOG_TIMER, type(exc).__name__)

    def passed_said(self, tenant, why, at):
        """Decision 6: a customer's pass late or failing - a finding of the installation's with an alarm (one open row),
        and a line of the installation's record where opened; its pass on time again ends it. A fault is logged."""
        try:
            held = self.store.customer(tenant)
            suffix = held["suffix"] if held else "-"
            if why is None:
                if self.store.finding_ended(tenant, store.PASS_KIND, at) is not None:
                    self.store.installation_record_add(words.SERVER_START, words.record_passed_again(suffix), at)
            elif self.store.finding(store.PASS_KIND, tenant, why, at):
                self.store.installation_record_add(words.SERVER_START, words.record_not_passed(
                    suffix, store.WHY[why]), at)
        except Exception as exc:
            self.fault(exc)

    def stores_tick(self, at):
        """ADR-0023, each its own guarded step: engines idle closed (decision 5), customers not served looked at again
        and those served again said (decision 4), and the lines owed to customers' records written (decision 5)."""
        try:
            self.store.sweep(at)
        except Exception as exc:
            self.fault()
            LOG.error(words.LOG_TIMER, type(exc).__name__)
        try:   # decision 7: a customer detached or destroyed at the machine let go; one attached again taken
            self.store.removed_let_go(at)
        except Exception as exc:
            self.fault()
            LOG.error(words.LOG_TIMER, type(exc).__name__)
        try:   # A-2, A-3: stores looked at again; every change into "not served" or out of it said
            self.store.recheck(run=self.apart_run)   # C-5: each customer apart, by the timer's deadline
            if self.console is not None:
                self.console.served_said(at)
        except Exception as exc:
            self.fault()
            LOG.error(words.LOG_TIMER, type(exc).__name__)
        try:
            self.store.owed_write(run=self.apart_run)
        except Exception as exc:
            self.fault()
            LOG.error(words.LOG_TIMER, type(exc).__name__)
        try:   # ADR-0024 E-1: a first administrator's code left open where an account stands, closed and said
            closed, beyond = self.store.codes_stood(at, web.CODE_STOOD, run=self.apart_run)
            if closed:
                LOG.warning(words.LOG_CODES_CLOSED, closed)
            if beyond and not self.codes_beyond:   # F-8
                LOG.error(words.LOG_CODES_BEYOND, beyond)
            self.codes_beyond = bool(beyond)
        except Exception as exc:
            self.fault()
            LOG.error(words.LOG_TIMER, type(exc).__name__)

    def safe(self):
        try:
            return self.tick()
        except Exception as exc:   # the timer goes on; its fault is logged by its kind alone, and seen on the pages
            self.fault()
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
