"""The console, a web system (ADR-0003 and its Amendment A).

Decision 1: Starlette for the requests, Jinja2 for the pages with escaping on for every value, uvicorn to serve.
Pages are made here; none needs a script, none loads anything from another site (T-18, T-14).

Decision 3 and A-2, A-3: `raqib2 server init` makes the store, the first tenant of the organisation's name and a
one-time code (init(), below), of which the store keeps only the digest. While the first run is open every page
leads to the first-run page; it makes the first administrator once, and then the page is gone and the code void.
There is no default account and no default password.

Decision 4 and A-3: an account of one tenant and one role; its password kept as a salted scrypt digest (KDF);
sign-in by the organisation's name, the account's name and the password, with one answer and one slowing for
every failure - counted in the store by tenant and account, and in this process by source address for every
attempt. A session is a row of the store, named by a random value in a cookie sent only to this site, over this
scheme, hidden from scripts; it ends SESSION_IDLE after its last use, SESSION_MOST after it began, and at
sign-out. Every request that changes anything carries a value against forged posts: its session's, or before a
session one of its own (posted()). The second factor of T-7 is not built, and the sign-in page says so (A-6).

Decision 5 and A-5: the Fleet, one endpoint, Findings, the administrators' record and Accounts; every read has a
bound and the lists run newest first; every word is of words.py; silence and a break are said as alarms.

Decision 6: bind() is the one function that binds a request to its tenant, and every store call of a page
passes seat.tenant. The web layer calls of the installation's methods (store.INSTALLATION) only those A-2 lets
it - finding a tenant by name, and the first run - and never the provider's list, nor a method the copy alone
uses.

Decision 7: Guard, round the whole app: the headers of HEADERS on every answer; a fault answered by a page that
says its number alone and logged by its kind alone; one log line for each request, which holds the method, the
route's fixed path and the status - never a query, never a value of any tenant, never a secret.

Times: now() is the one function that reads a clock; the tests replace it.
"""

import datetime
import hashlib
import hmac
import json
import logging
import math
import os
import re
import secrets
import urllib.parse

import uvicorn
from jinja2 import Environment, FileSystemLoader, StrictUndefined
from raqib import event
from starlette.applications import Starlette
from starlette.concurrency import run_in_threadpool
from starlette.datastructures import MutableHeaders
from starlette.exceptions import HTTPException
from starlette.responses import HTMLResponse, RedirectResponse, Response
from starlette.routing import Route

from raqib2.server import store, words

HERE = os.path.dirname(os.path.abspath(__file__))
TEMPLATES = os.path.join(HERE, "templates")
STYLESHEET = os.path.join(HERE, "static", "console.css")
STYLESHEET_PATH = "/static/console.css"
LOG = logging.getLogger("raqib2.server.web")

SCRYPT_N, SCRYPT_R, SCRYPT_P, SCRYPT_LENGTH = 2 ** 14, 8, 1, 32   # decision 4: a password's digest
SCRYPT_MEMORY = 64 * 1024 * 1024
KDF = "scrypt:%d:%d:%d:%d" % (SCRYPT_N, SCRYPT_R, SCRYPT_P, SCRYPT_LENGTH)
SALT_BYTES = 16
DUMMY_SALT = "00" * SALT_BYTES     # a sign-in that finds no account costs what one that finds it costs
PASSWORD_LEAST, PASSWORD_MOST = 12, 1024
SESSION_BYTES, FORM_BYTES, CODE_BYTES = 32, 32, 24
SESSION_IDLE = 30 * 60             # seconds without use after which a session ends
SESSION_MOST = 12 * 3600           # seconds after its beginning at which a session ends however used
FREE_FAILURES = 3                  # failed sign-ins of one count before it is slowed
WAIT_FIRST, WAIT_MOST = 2, 900     # seconds: the first wait, doubled at each failure after, and the longest
FORGET = 3600                      # seconds after its last failure at which a count begins again
COUNTED_MOST = 10000               # the counts this process keeps; the oldest is forgotten first
SILENT_BEATS = 3                   # A-5: silent when last heard more than three of its own beats ago
PAGE = 200                         # the rows one page shows at most
BODY_MOST = 64 * 1024
FIELDS_MOST = 16
FINDING_KINDS = tuple(k for k in event.KINDS if "rule" in event.REQUIRED.get(k, ()))   # the engine's findings
SEVERITIES = ("high", "medium", "low", "info")
CAN = {"account_add": ("administrator",)}   # the acts that change anything, and the roles that may: one list
SESSION_COOKIE, FORM_COOKIE = "raqib2_session", "raqib2_form"
TOKEN = re.compile(r"[A-Za-z0-9_-]{32,128}\Z")
SEQ = re.compile(r"[0-9]{1,18}\Z")
METHODS = ("GET", "HEAD", "POST")
PATHS = ("/", "/first-run", "/sign-in", "/sign-out", "/fleet", "/endpoint", "/findings", "/record", "/accounts",
         STYLESHEET_PATH)
HEADERS = (
    ("content-security-policy", "default-src 'none'; style-src 'self'; img-src 'self'; form-action 'self'; "
                                "frame-ancestors 'none'; base-uri 'none'"),
    ("x-frame-options", "DENY"),
    ("x-content-type-options", "nosniff"),
    # same-origin, not no-referrer: under no-referrer a browser sends "Origin: null" with the console's own
    # forms, and posted() rightly refuses a null origin - nobody could sign in (measured in a browser).
    ("referrer-policy", "same-origin"),
    ("cross-origin-opener-policy", "same-origin"),
    ("cross-origin-resource-policy", "same-origin"),
    ("permissions-policy", "camera=(), microphone=(), geolocation=()"),
    ("cache-control", "no-store"),
)
HSTS = ("strict-transport-security", "max-age=31536000")


# --- the clock, digests ------------------------------------------------------------------------------------------

def now():
    """The server's clock, in the one written form: the one function of the console that reads a clock."""
    return written(datetime.datetime.now(datetime.timezone.utc).timestamp())


def written(at_seconds):
    """Seconds since the epoch, in the one written form (2026-11-28T10:00:00.000Z)."""
    moment = datetime.datetime.fromtimestamp(at_seconds, datetime.timezone.utc)
    return moment.strftime("%Y-%m-%dT%H:%M:%S.") + "%03dZ" % (moment.microsecond // 1000)


def seconds(at):
    """A time of the one written form, in seconds since the epoch."""
    moment = datetime.datetime.strptime(at, "%Y-%m-%dT%H:%M:%S.%fZ")
    return moment.replace(tzinfo=datetime.timezone.utc).timestamp()


def digest_of(value):
    """The digest the store keeps of a one-time code or a session's value: never the value."""
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def password_digest(password, salt, kdf=KDF):
    """A password's salted scrypt digest, by the standard library, with the parameters kdf names."""
    name, n, r, p, length = kdf.split(":")
    if name != "scrypt":
        raise ValueError("not a digest this console makes")
    return hashlib.scrypt(password.encode("utf-8"), salt=bytes.fromhex(salt), n=int(n), r=int(r), p=int(p),
                          maxmem=SCRYPT_MEMORY, dklen=int(length)).hex()


def same(given, held):
    return isinstance(given, str) and isinstance(held, str) and bool(held) and hmac.compare_digest(
        given.encode("utf-8"), held.encode("utf-8"))


def wait_for(failed, last, t):
    """The seconds a count of failed sign-ins (failed, its last at last) asks to wait at t: none for the first
    FREE_FAILURES, then WAIT_FIRST doubled at each failure, at most WAIT_MOST; none FORGET after the last."""
    if failed < FREE_FAILURES or t - last > FORGET:
        return 0
    wait = min(WAIT_FIRST * 2 ** min(failed - FREE_FAILURES, 20), WAIT_MOST)
    return max(0, int(math.ceil(last + wait - t)))


def state_of(heard, beat, t):
    """A-5 and rule 4: "never" where the console never heard the endpoint; "silent" where it last heard it more
    than SILENT_BEATS of its own beats before t; else "active"."""
    if not heard:
        return "never"
    return "silent" if t - seconds(heard) > SILENT_BEATS * beat else "active"


def init(s, organisation):
    """`raqib2 server init` on a store just made (store.make): the first tenant, of the organisation's name, with
    the digest of a one-time code beside it. Returns the code, which nothing keeps."""
    code = secrets.token_urlsafe(CODE_BYTES)
    s.tenant_add(store.new_tenant_id(), organisation, now(), code=digest_of(code))
    return code


# --- what a page shows of an event -------------------------------------------------------------------------------

def _text(value):
    if value is None:
        return ""
    if isinstance(value, str):
        return value
    return json.dumps(value, sort_keys=True, ensure_ascii=True)


def shown(row):
    """What a page shows of one event the store holds: fields read from its line, as texts (the page escapes
    them); the line whole where it is no JSON object."""
    try:
        obj = json.loads(row["line"])
    except (ValueError, RecursionError):
        obj = None
    line = "" if isinstance(obj, dict) else row["line"]
    obj = obj if isinstance(obj, dict) else {}
    rule = obj.get("rule") if isinstance(obj.get("rule"), dict) else {}
    subject = obj.get("subject")
    if isinstance(subject, dict):
        subject = " ".join("%s=%s" % (k, _text(subject[k])) for k in sorted(subject))
    severity = _text(obj.get("severity"))
    return {"seq": row["seq"], "received": row["received"], "endpoint": row["endpoint"],
            "href": "/endpoint?" + urllib.parse.urlencode({"name": row["endpoint"]}),
            "kind": _text(obj.get("kind")), "severity": severity,
            "tone": severity if severity in SEVERITIES else "other", "time": _text(obj.get("time")),
            "rule": _text(rule.get("id")), "summary": _text(obj.get("summary")), "subject": _text(subject),
            "alarm": obj.get("alarm") is True, "broken": row["broken"],
            "why": words.break_why(row["broken"]) if row["broken"] else "", "line": line}


def field(form, name, bound=PASSWORD_MOST):
    value = form.get(name)
    return value[:bound + 1] if isinstance(value, str) else ""


def name_problem(name):
    if not 0 < len(name) <= store.NAME or any(ord(ch) < 32 or ord(ch) == 127 for ch in name):
        return words.NAME_WRONG
    return None


def password_problem(password, again):
    if not PASSWORD_LEAST <= len(password) <= PASSWORD_MOST:
        return words.password_short(PASSWORD_LEAST)
    if not same(password, again):
        return words.PASSWORDS_DIFFER
    return None


def redirect(url):
    return RedirectResponse(url, status_code=303)


def cookie_name(request, base):
    return "__Host-" + base if request.url.scheme == "https" else base


def set_cookie(request, response, base, value):
    """A cookie sent only to this site (no Domain, SameSite strict), only over this scheme (Secure over https),
    hidden from scripts (HttpOnly)."""
    https = request.url.scheme == "https"
    response.set_cookie(cookie_name(request, base), value, path="/", secure=https, httponly=True, samesite="strict")


def end_cookie(request, response, base):
    https = request.url.scheme == "https"
    response.delete_cookie(cookie_name(request, base), path="/", secure=https, httponly=True, samesite="strict")


def seq_param(request, name):
    value = request.query_params.get(name, "")
    return int(value) if SEQ.match(value) else None


def name_param(request, name):
    value = request.query_params.get(name, "")
    return value if 0 < len(value) <= store.NAME else None


class Seat:
    """Who a request is, as bind() found it: the tenant it is bound to, the organisation's name, the account and
    its role, its session's value against forged posts, and its session's digest."""

    def __init__(self, tenant, organisation, account, role, form, digest):
        self.tenant, self.organisation, self.account, self.role = tenant, organisation, account, role
        self.form, self.digest = form, digest


class Counted:
    """Failed sign-ins counted in this process (A-3): by source address for every attempt, and by the names given
    where the organisation named is not known; at most COUNTED_MOST, the oldest forgotten first."""

    def __init__(self):
        self._held = {}

    def wait(self, key, t):
        got = self._held.get(key)
        return wait_for(got[0], got[1], t) if got else 0

    def fail(self, key, t):
        got = self._held.pop(key, None)
        self._held[key] = (1 if got is None or t - got[1] > FORGET else got[0] + 1, t)
        while len(self._held) > COUNTED_MOST:
            del self._held[next(iter(self._held))]


# --- the console -------------------------------------------------------------------------------------------------

class Console:
    """The console's pages over one store."""

    def __init__(self, s):
        self.store = s
        self.closed = False
        self.counted = Counted()
        self.pages = Environment(loader=FileSystemLoader(TEMPLATES), autoescape=True, undefined=StrictUndefined,
                                 trim_blocks=True, lstrip_blocks=True)
        with open(STYLESHEET, "rb") as handle:
            self.css = handle.read()

    def routes(self):
        return [Route("/", self.home, methods=["GET"]),
                Route("/first-run", self.first_run_page, methods=["GET", "POST"]),
                Route("/sign-in", self.sign_in, methods=["GET", "POST"]),
                Route("/sign-out", self.sign_out, methods=["POST"]),
                Route("/fleet", self.seated(self.fleet), methods=["GET"]),
                Route("/endpoint", self.seated(self.endpoint), methods=["GET"]),
                Route("/findings", self.seated(self.findings), methods=["GET"]),
                Route("/record", self.seated(self.record), methods=["GET"]),
                Route("/accounts", self.seated(self.accounts), methods=["GET", "POST"]),
                Route(STYLESHEET_PATH, self.stylesheet, methods=["GET"])]

    # decision 6: the one function that binds a request to its tenant

    def bind(self, request):
        """The tenant a request is bound to, and who it is: the session its cookie names (the tenant's id and a
        random value), held by the store under that tenant, alive by the clock. A Seat, or None: no session."""
        value = request.cookies.get(cookie_name(request, SESSION_COOKIE), "")
        tenant, dot, secret = value.partition(".")
        if not dot or not store.TENANT_ID.match(tenant) or not TOKEN.match(secret):
            return None
        digest = digest_of(secret)
        row = self.store.session(tenant, digest)
        if row is None:
            return None
        at = now()
        t = seconds(at)
        if t - seconds(row["used"]) > SESSION_IDLE or t - seconds(row["made"]) > SESSION_MOST:
            self.store.session_end(tenant, digest)
            return None
        held = self.store.tenant(tenant)
        if held is None:
            return None
        try:
            self.store.session_used(tenant, digest, at)
        except store.Unknown:
            return None
        return Seat(tenant, held["name"], row["account"], row["role"], row["form"], digest)

    def first_run(self):
        """Whether the installation's first run is still open (A-2); once closed it stays closed here."""
        if self.closed:
            return False
        if self.store.first_run_open():
            return True
        self.closed = True
        return False

    def seated(self, page):
        async def seated(request):
            if self.first_run():
                return redirect("/first-run")
            seat = self.bind(request)
            if seat is None:
                return redirect("/sign-in")
            return await page(request, seat)
        return seated

    async def posted(self, request, value):
        """A request that changes anything is taken only from the console's own pages: its Origin and its
        Sec-Fetch-Site, where sent, are this site's, and its form carries the value given with the page (its
        session's, or before a session its own cookie's). Returns the form; else 403."""
        form = await request.form(max_files=0, max_fields=FIELDS_MOST)
        origin, site = request.headers.get("origin"), request.headers.get("sec-fetch-site")
        own = request.url.scheme + "://" + request.url.netloc
        if (origin is not None and origin != own) or (site is not None and site != "same-origin") or not same(
                form.get("form"), value):
            raise HTTPException(403)
        return form

    # making pages

    def render(self, name, status=200, **values):
        page = self.pages.get_template(name).render(w=words, **values)
        return HTMLResponse(page, status_code=status)

    def page(self, name, seat, place, status=200, **values):
        values.setdefault("message", None)
        values.setdefault("tone", "calm")
        return self.render(name, status, seat=seat, place=place, title=words.TITLES[place], at=now(), **values)

    def door(self, request, name, place, status=200, **values):
        """A page before a session: it carries a value of its own against forged posts, in its form and in a
        cookie (A-3)."""
        value = request.cookies.get(cookie_name(request, FORM_COOKIE), "")
        value = value if TOKEN.match(value) else secrets.token_urlsafe(FORM_BYTES)
        values.setdefault("message", None)
        values.setdefault("tone", "calm")
        response = self.render(name, status, form=value, title=words.TITLES[place], **values)
        set_cookie(request, response, FORM_COOKIE, value)
        return response

    async def error(self, request, exc):
        return self.render("error.html", exc.status_code, code=exc.status_code)

    async def fault(self, request, exc):
        return self.render("error.html", 500, code=500)

    # before a session

    async def home(self, request):
        return redirect("/first-run" if self.first_run() else "/fleet")

    async def stylesheet(self, request):
        return Response(self.css, media_type="text/css; charset=utf-8")

    async def first_run_page(self, request):
        if not self.first_run():
            raise HTTPException(404)
        if request.method == "GET":
            return self.door(request, "first_run.html", "first-run")
        form = await self.posted(request, request.cookies.get(cookie_name(request, FORM_COOKIE)))
        code, admin = field(form, "code").strip(), field(form, "name", store.NAME)
        password, again = field(form, "password"), field(form, "again")
        problem = name_problem(admin) or password_problem(password, again)
        if problem:
            return self.door(request, "first_run.html", "first-run", 400, message=problem, tone="alarm")
        salt = secrets.token_hex(SALT_BYTES)
        digest = await run_in_threadpool(password_digest, password, salt)
        try:
            made = self.store.first_run_take(digest_of(code), admin, KDF, salt, digest, now(),
                                             (admin, words.RECORD_FIRST_RUN))
        except store.StoreError:
            return self.door(request, "first_run.html", "first-run", 403, message=words.FIRST_RUN_REFUSED,
                             tone="alarm")
        self.closed = True
        return redirect("/sign-in?" + urllib.parse.urlencode({"organisation": made["name"], "done": "first-run"}))

    async def sign_in(self, request):
        if self.first_run():
            return redirect("/first-run")
        if request.method == "GET":
            done = request.query_params.get("done") == "first-run"
            return self.door(request, "sign_in.html", "sign-in",
                             organisation=request.query_params.get("organisation", "")[:store.NAME],
                             message=words.FIRST_RUN_DONE if done else None)
        form = await self.posted(request, request.cookies.get(cookie_name(request, FORM_COOKIE)))
        organisation, name = field(form, "organisation", store.NAME), field(form, "name", store.NAME)
        password = field(form, "password")
        at = now()
        t = seconds(at)
        source = ("source", (request.client.host if request.client else "-")[:store.NAME])
        tenant = self.store.tenant_named(organisation) if 0 < len(name) <= store.NAME else None
        stranger = ("unknown", organisation, name)
        if tenant is not None:
            held = self.store.failures(tenant, name)
            named_wait = wait_for(held["failed"], seconds(held["last"]), t) if held else 0
        else:
            named_wait = self.counted.wait(stranger, t)
        wait = max(self.counted.wait(source, t), named_wait)
        if wait:
            return self.door(request, "sign_in.html", "sign-in", 429, organisation=organisation,
                             message=words.sign_in_wait(wait), tone="alarm")
        account = self.store.account(tenant, name) if tenant is not None else None
        salt, kdf = (account["salt"], account["kdf"]) if account else (DUMMY_SALT, KDF)
        digest = await run_in_threadpool(password_digest, password[:PASSWORD_MOST], salt, kdf)
        if account is None or len(password) > PASSWORD_MOST or not same(digest, account["digest"]):
            self.counted.fail(source, t)
            if tenant is not None:
                self.store.failure_add(tenant, name, at, written(t - FORGET))
            else:
                self.counted.fail(stranger, t)
            return self.door(request, "sign_in.html", "sign-in", 403, organisation=organisation,
                             message=words.SIGN_IN_REFUSED, tone="alarm")
        self.store.failures_clear(tenant, name)
        secret, value = secrets.token_urlsafe(SESSION_BYTES), secrets.token_urlsafe(FORM_BYTES)
        self.store.session_add(tenant, digest_of(secret), name, value, at)
        self.store.record_add(tenant, name, words.RECORD_SIGNED_IN, at)
        response = redirect("/fleet")
        set_cookie(request, response, SESSION_COOKIE, "%s.%s" % (tenant, secret))
        end_cookie(request, response, FORM_COOKIE)
        return response

    async def sign_out(self, request):
        seat = self.bind(request)
        if seat is None:
            return redirect("/sign-in")
        await self.posted(request, seat.form)
        self.store.session_end(seat.tenant, seat.digest)
        self.store.record_add(seat.tenant, seat.account, words.RECORD_SIGNED_OUT, now())
        response = redirect("/sign-in")
        end_cookie(request, response, SESSION_COOKIE)
        return response

    # the pages of a session: every store call passes seat.tenant

    async def fleet(self, request, seat):
        t = seconds(now())
        held = self.store.endpoints(seat.tenant, after=name_param(request, "after"), limit=PAGE + 1)
        more, held = len(held) > PAGE, held[:PAGE]
        rows = []
        for e in held:
            state = state_of(e["heard"], e["beat"], t)
            rows.append({"name": e["name"], "href": "/endpoint?" + urllib.parse.urlencode({"name": e["name"]}),
                         "state": state, "heard": e["heard"], "since": words.ago(t - seconds(e["heard"])),
                         "beat": words.beat(e["beat"]), "engine": e["engine"], "policy": e["policy"],
                         "blind": words.blind_count(len(e["blind"]))})
        rows.sort(key=lambda r: (r["state"] == "active", r["name"]))
        silent = sum(r["state"] != "active" for r in rows)
        after = "/fleet?" + urllib.parse.urlencode({"after": held[-1]["name"]}) if more else None
        return self.page("fleet.html", seat, "fleet", rows=rows, silent=silent, more=after)

    async def endpoint(self, request, seat):
        name = name_param(request, "name")
        held = self.store.endpoint(seat.tenant, name) if name is not None else None
        if held is None:
            raise HTTPException(404)
        t = seconds(now())
        rows = self.store.events(seat.tenant, endpoint=name, newest=True, before=seq_param(request, "before"),
                                 limit=PAGE + 1)
        more, rows = len(rows) > PAGE, [shown(r) for r in rows[:PAGE]]
        base = {"name": name}
        older = "/endpoint?" + urllib.parse.urlencode(dict(base, before=rows[-1]["seq"])) if more else None
        about = {"name": name, "engine": held["engine"], "policy": held["policy"], "heard": held["heard"],
                 "state": state_of(held["heard"], held["beat"], t), "since": words.ago(t - seconds(held["heard"])),
                 "beat": words.beat(held["beat"]), "blind": held["blind"]}
        return self.page("endpoint.html", seat, "endpoint", about=about, rows=rows, older=older,
                         newest="/endpoint?" + urllib.parse.urlencode(base),
                         breaks=sum(1 for r in rows if r["broken"]), paged=seq_param(request, "before") is not None)

    async def findings(self, request, seat):
        rows = self.store.events(seat.tenant, kinds=list(FINDING_KINDS), newest=True,
                                 before=seq_param(request, "before"), limit=PAGE + 1)
        more, rows = len(rows) > PAGE, [shown(r) for r in rows[:PAGE]]
        older = "/findings?" + urllib.parse.urlencode({"before": rows[-1]["seq"]}) if more else None
        return self.page("findings.html", seat, "findings", rows=rows, older=older, kinds=FINDING_KINDS,
                         paged=seq_param(request, "before") is not None)

    async def record(self, request, seat):
        rows = self.store.record(seat.tenant, newest=True, before=seq_param(request, "before"), limit=PAGE + 1)
        more, rows = len(rows) > PAGE, rows[:PAGE]
        problems, low, high = [], 0, 0
        if rows:
            low, high = rows[-1]["seq"], rows[0]["seq"]
            problems = self.store.record_check(seat.tenant, after=low - 1, limit=high - low + 1)
        older = "/record?" + urllib.parse.urlencode({"before": low}) if more else None
        return self.page("record.html", seat, "record", rows=rows, problems=problems, low=low, high=high,
                         older=older, paged=seq_param(request, "before") is not None)

    async def accounts(self, request, seat):
        may = seat.role in CAN["account_add"]
        message, tone, status = None, "calm", 200
        if request.method == "POST":
            form = await self.posted(request, seat.form)
            if not may:
                raise HTTPException(403)
            name, role = field(form, "name", store.NAME), field(form, "role", store.WORD)
            password, again = field(form, "password"), field(form, "again")
            message = name_problem(name) or (None if role in store.ROLES else words.ROLE_WRONG) or (
                password_problem(password, again))
            if message is None:
                salt = secrets.token_hex(SALT_BYTES)
                digest = await run_in_threadpool(password_digest, password, salt)
                try:
                    self.store.account_add(seat.tenant, name, role, KDF, salt, digest, now(),
                                           (seat.account, words.record_account_added(name, role)))
                except store.StoreError:
                    message = words.ACCOUNT_HELD
                else:
                    return redirect("/accounts?done=added")
            tone, status = "alarm", 400
        elif request.query_params.get("done") == "added":
            message = words.ACCOUNT_ADDED
        rows = self.store.accounts(seat.tenant, after=name_param(request, "after"), limit=PAGE + 1)
        more, rows = len(rows) > PAGE, rows[:PAGE]
        after = "/accounts?" + urllib.parse.urlencode({"after": rows[-1]["name"]}) if more else None
        return self.page("accounts.html", seat, "accounts", status, rows=rows, may=may, roles=store.ROLES,
                         message=message, tone=tone, more=after)


class Guard:
    """Decision 7, round the whole app: HEADERS on every answer (and HSTS over https); a fault answered by the
    error page alone, or by its number where even that failed, and logged by its kind alone; one log line for
    each request: its method, the route's fixed path (or words for a path no route has) and its status."""

    def __init__(self, inner, console):
        self.inner = inner
        self.console = console

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.inner(scope, receive, send)
            return
        https = scope.get("scheme") == "https"
        said = {}

        async def sending(message):
            if message["type"] == "http.response.start":
                headers = MutableHeaders(scope=message)
                for name, value in HEADERS + ((HSTS,) if https else ()):
                    headers[name] = value
                said["status"] = message["status"]
            await send(message)

        where = "%s %s" % (scope.get("method") if scope.get("method") in METHODS else "-",
                           scope.get("path") if scope.get("path") in PATHS else words.OTHER_PATH)
        try:
            await self.inner(scope, receive, sending)
        except Exception as exc:
            LOG.error(words.LOG_FAULT, where, type(exc).__name__)
            if "status" not in said:
                await Response(b"500", status_code=500, media_type="text/plain")(scope, receive, sending)
            return
        LOG.info(words.LOG_ANSWER, where, said.get("status", 0))


def app(s):
    """The console over the store s, as an ASGI app (the console itself is its .console)."""
    console = Console(s)
    inner = Starlette(routes=console.routes(), exception_handlers={HTTPException: console.error,
                                                                   Exception: console.fault},
                      max_body_size=BODY_MOST)
    return Guard(inner, console)


def serve(application, host, port, cert=None, key=None):
    """Serve the app with uvicorn: its access log off and its server header off - the console logs its own
    lines (decision 7); forwarded headers not trusted."""
    uvicorn.run(application, host=host, port=port, ssl_certfile=cert, ssl_keyfile=key, access_log=False,
                server_header=False, proxy_headers=False, log_level="info")
