"""The console, a web system (ADR-0003 with its Amendments A and B).

Decision 1: Starlette for the requests, Jinja2 for the pages with escaping on for every value, uvicorn to serve.
Pages are made here; none needs a script, none loads anything from another site (T-18, T-14).

Decision 3, A-2, A-3 and B-9: `raqib2 server init` (the command, not this module) makes the store, the first
tenant of the organisation's name and a one-time code, of which the store keeps only the digest. While the first
run is open every page leads to the first-run page; it counts the source and checks the code before any digest
is made (B-8), makes the first administrator once, and then the page is gone and the code void.

Decision 4, A-3, B-1, B-2, B-7, B-8 and B-10: an account of one tenant and one role; its password kept as a
salted scrypt digest at the ruled parameters (SCRYPT, the one place the tests replace), at most DIGESTS_AT_ONCE
worked at once. Every attempt to sign in is counted by the store in the step that reads its wait, before its
password is looked at, by digests of the source and of the names typed - an organisation known or not, the same
calls (attempt, tenant_named, account) and the same work. The long wait is the source's; the account's never
passes ACCOUNT_WAIT_MOST. A session is a row of the store, named by a random value in a cookie sent only to this
site, over this scheme, hidden from scripts; it ends SESSION_IDLE after its last use, SESSION_MOST after it
began, at sign-out, and at the browser's next sign-in; an account holds at most store.SESSIONS_MOST. Adding an
account asks the administrator's own password again (B-7). The second factor of T-7 is not built, and the
sign-in page says so (A-6). A page's words of success follow from the act just done, never from its address.

Decision 5, A-5, B-4 and B-5: the Fleet (whose first lines say, by counts of their own, how many endpoints of the
organisation are silent and how many hold a break, whatever page is shown), one endpoint, Findings (every event
that carries an alarm: ALARM_KINDS), the administrators' record (its page checks the entries it shows), and
Accounts. Every read has a bound and the lists run newest first; every word is of words.py.

Decision 6 and B-9: bind() is the one function that binds a request to its tenant; every store call of a page
passes seat.tenant. Of the installation's methods the web layer calls only first_run_open, first_run_take,
tenant_named, attempt and attempt_passed - never the provider's list, the adding of a tenant, nor a method of
the copy's.

Decision 7, B-3, B-6: Guard, round the whole app: HEADERS on every answer (and the transport header under a
certificate or an --origin); a fault answered by a page that says its number alone and logged by its kind
alone; one log line for each request - method, the route's fixed path, status - never a query, a value of any
tenant or a secret; serve() gives the console's logger its handler. With an --origin the console stands behind
the organisation's proxy: it listens on loopback alone, compares a post's Origin to that origin, sets its
cookies as under a certificate, and takes the source from the last entry of X-Forwarded-For; without one it
reads no forwarded header at all. Not measured behind a real proxy.

ADR-0007: the Fleet shows beside an endpoint's enrolled name what it says of itself - its host name, its first
address, its system - and is searched by any of these within the tenant; the Endpoint's page shows all it says of
itself, and apart where the console heard it from. The Enrolment page gains "Add a machine" (decision 4): a token
for one use and one hour, and a script made for this console (machine.py), pinned to the certificate the console
serves and to the endpoint's bundle it holds (decision 5, --bundles); where the console listens on loopback alone,
stands behind a proxy, or holds no bundle, the page says so and what to give it. ADR-0030: beside one machine, many
by one key - the same token, for so many machines and days - with the texts that carry it, run by an administrator
or his organisation's own tool: the console logs in to no machine.

ADR-0012: the Groups page and a group's page (decisions 1 to 6): groups made, named, removed while empty; an endpoint
moved on its page; a group's next policy made - a rule switched, a threshold set, a rule added by the engine's form or
removed, the agent's beat, a way back, a copy to another group - each a guarded act of the organisation's
administrator (CAN), judged whole by the engine before it is kept (policy.Judge: off the loop, one at a time,
bounded), with a reason required where a rule goes off or away, a line in the record and a finding of the server's
own. The Fleet, an endpoint's page and a group's page show what each endpoint said of its policy - held, behind,
refused, its rules in force not the policy's, taking none - never what the server believes it sent. The Settings page
(decision 10) says every setting and where it is set.

B-11: no call of the store runs on the event loop: the loop reads a posted form, and the rest of each request
runs in the thread pool. Times: now() is the one function that reads a clock; the tests replace it.

ADR-0004: the Enrolment page (an administrator makes a token - shown once, kept as its digest - lists the tokens
with what is left of each, and withdraws one; each act in the record); an endpoint's page says its enrolment, and
an administrator withdraws its credential there (in the record); the Findings page shows the engine's findings
and the server's own (a silence, heard again, a gap) apart. The endpoints' API is api.py's, put under /api/ by
app(); the app starts the server's timer at its own start.

ADR-0008 (D-11): a person signs in as name@suffix - the organisation's sign-in suffix, one in the installation - or by
the bare name where the installation holds one organisation alone; the page asks nothing else, and a suffix not
known, a name not known and a password not right are one answer at one cost, by the same calls (attempt,
tenant_signing, account). The provider's operators belong to no organisation: they sign in as name@provider, their
second factor is required from the first sign-in, and /provider, theirs alone, shows every customer read through
that customer's own calls, one after another (D-10), a page at a time; there they add a customer, an operator, and
enter a customer - as an auditor by choosing it, as an administrator by their own password, their code and a
reason - each entry and leaving in that customer's own record, every page saying so while entered. bind() binds an
operator's session too: to no customer (every tenant page refuses it) or to exactly one, by exactly one role. The
second factor is RFC 6238 by the standard library: a key shown once as text and as an otpauth address, counted
only once confirmed by a code; a code taken within WINDOW steps and never twice; ten spare codes kept as digests;
an organisation's administrator may require it of every account (D-20). With it on, signing in asks its code on a
page of its own (/sign-in/code), and the acts B-7 guards by the password again ask the code as well.

ADR-0008 Amendment A: an entered session always has its leaving - written in the customer's record before the binding
is taken away (leave), at a sign-out, a lapse (bind, and the server's timer: lapse), a new entry elsewhere and an
operator's removal; one customer at a time across an operator's sessions. A factor is turned on by the password again,
off by the password and a code, reset by an administrator or another operator, and by the server's own command for
one locked out with nobody above; a new operator comes by a code of its own. Attempts are counted under the tenant's
id (or the provider) and the name, codes at guarded acts too; the code's step lasts five minutes from the password,
and the session is named anew when the code is taken. Keys are sealed with the server's own key (Fernet, of the
pinned cryptography library), outside the database; a console given none says so. /first-run answers the same
everywhere; a customer's code ends after seven days. The installation's own record is the operators' to read.

ADR-0016 (P5.1): an endpoint's timeline (/timeline, from its page) and the search across the organisation (/search),
read by every role and by an operator only inside the customer entered, each read by seat.tenant alone. Each opening
of a timeline and each search writes one line in the tenant's record - never the rows, never the words searched for;
a next page carries a seal of the console's own key (page_seal) and writes none. Techniques are shown as the
endpoint's engine declared them. Removing what is held (decision 8) is not built.

ADR-0018 (P6.1): general reports (/reports) - six, fixed, of the seat's tenant alone, over a span of the organisation's
own days cut by its zone (Settings, a recorded act of its administrator), shown as a page or given once as one file made
in memory (report.py); each opening and each file taken one line of the record under the hour's bound of readings; at
most report.AT_ONCE made at once. The provider's report (/provider/reports), the operators' alone: one row for each
customer, counts alone, each customer read through its own calls (report.provider_made), each making a line of the
installation's record and in each customer's record one line a day of each operator. Nothing is scheduled or sent.

ADR-0004 Amendment A: Fleet and Findings say when the timer's last whole pass is older than two ticks (A-6);
Findings says the count of the server's findings (A-5); making a token asks the administrator's own password again
(A-10); the tokens' list is paged, the good ones first (A-11); an endpoint's page says what its agent says of the
engine's file (A-2).

ADR-0029 Amendment A (P15.1): the frame every page stands in (base.html): the places in groups, by plain names
(the older names above are the design's own: Fleet is the place Endpoints, Findings Alerts, Enrolment Add
machines, Record Activity record, Output Outputs, Groups Groups and policies); the zone as a short mark
(zone_mark), its sentence in "About this page" at the page's foot; the strip of a customer's endpoints beneath
the head (strip), by the Fleet's own read; and /glossary, which reads nothing itself.

ADR-0029 Amendment D (P15.2): /overview, the page a sign-in into a customer lands on - what needs attention,
the endpoints at a glance, the latest alerts, what the console cannot see, getting started - by the reads of
the Fleet and of the first page of Findings (fleet_page, alerts_page), each part that fails said in its place
(part_read); the strip gains the alarms among the newest alerts, read once for a page.
"""

import base64
import contextlib
import datetime
import hashlib
import heapq
import hmac
import ipaddress
import json
import logging
import math
import os
import re
import secrets
import stat
import struct
import sys
import threading
import unicodedata
import urllib.parse

import uvicorn

try:   # ADR-0023 N-8: the lock the emptying of the judging folder is held by (none on Windows: nothing emptied there)
    import fcntl
except ImportError:   # pragma: no cover - not on Linux nor macOS
    fcntl = None
from jinja2 import Environment, FileSystemLoader, StrictUndefined, Template
from raqib import event, protected
from starlette.applications import Starlette
from starlette.concurrency import run_in_threadpool
from starlette.datastructures import MutableHeaders
from starlette.exceptions import HTTPException
from starlette.responses import HTMLResponse, RedirectResponse, Response
from starlette.routing import Route
from cryptography.fernet import Fernet, InvalidToken   # A-5: the pinned library's authenticated encryption

from raqib2 import agent
from raqib2.server import apart, case, installation, machine, output, policy, reading, report, sso, store, words
from raqib2.server.shown import (SHOWN_UTC, Html, Kept, Told, escape, kept, said_together, shown_in,
                                 shown_zone, time_markup, time_shown)   # ADR-0025: the one way a time is shown

HERE = os.path.dirname(os.path.abspath(__file__))
TEMPLATES = os.path.join(HERE, "templates")
STYLESHEET = os.path.join(HERE, "static", "console.css")
STYLESHEET_PATH = "/static/console.css"
LOG = logging.getLogger("raqib2.server.web")

SCRYPT_RULED = (2 ** 17, 8, 1)   # B-8: N, r, p
SCRYPT = {"n": SCRYPT_RULED[0], "r": SCRYPT_RULED[1], "p": SCRYPT_RULED[2]}   # the one place the tests replace
SCRYPT_LENGTH = 32
DIGESTS_AT_ONCE = 2              # B-8: the rest wait their turn
SALT_BYTES = 16
DUMMY_SALT = "00" * SALT_BYTES   # a name not known costs what a known account's digest costs
PASSWORD_LEAST, PASSWORD_MOST = 12, 1024
SESSION_BYTES, FORM_BYTES = 32, 32
SESSION_IDLE = 30 * 60           # seconds without use after which a session ends
SESSION_MOST = 12 * 3600         # seconds after its beginning at which a session ends however used
FREE_ATTEMPTS = 3                # attempts of one count before it is slowed
CONTINUE_SOURCE = "continue\0"    # ADR-0023 A-5: the count of "continue" by its source, of a kind of its own -
CONTINUE_SIDE = "\0continue"      # never a sign-in's source nor any organisation's
WAIT_FIRST = 2                   # seconds: the first wait, doubled at each attempt after
SOURCE_WAIT_MOST = 900           # B-2: the source's wait grows to this, the longest; counts older are swept
ACCOUNT_WAIT_MOST = 5            # B-2: the wait by the names typed, across all sources, never passes this
PAGE = 200                       # the rows one page shows at most
# ADR-0016: an endpoint's timeline (decision 2) and the search (decision 3) - the spans offered, in hours before now,
# the last day by default; a span given by its start and its end is of UTC, a day, a minute or the written form
TIMELINE_HOURS = (1, 6, 24, 72, 168)
SEARCH_HOURS = (1, 6, 24, 72, 168, 744)
SPAN_DEFAULT = 24
SPAN_PARAMS = ("hours", "since", "until")
SEARCH_PARAMS = ("endpoint", "kind", "rule", "technique", "level", "broken", "program", "words", "unread")
SEAL_DIGITS = 32                 # decision 5: the hexadecimal digits of a next page's seal
SEAL_SECONDS = 3600              # ADR-0017 A-8 (G-5): a seal ends an hour after the opening it was made at
READINGS_AN_HOUR = 120           # A-7: the reading lines (timelines, searches) one account writes in a clock hour
TIME_MOST = 40                   # the characters of a time typed that are read at all
BODY_MOST = 64 * 1024
FIELDS_MOST = 16
# B-5: the Findings page holds every kind that carries an alarm - the engine's findings and a hole in capture
# alike (CLAUDE.md rule 4) - and of them each line that says alarm: true.
# ADR-0009 decision 1: the list is the agent's, in one place - the kinds it sends whole (the engine's own derivation,
# its kinds that require alarm, is set against it by a test).
ALARM_KINDS = agent.ALARM_KINDS
SEVERITIES = ("high", "medium", "low", "info", "hole")
CAN = {"account_add": ("administrator",), "token_add": ("administrator",), "token_withdraw": ("administrator",),
       "credential_withdraw": ("administrator",), "factor_required": ("administrator",),
       "factor_reset": ("administrator",),
       "output_set": ("administrator",),
       # ADR-0012 decision 5: groups, policies and an endpoint's group - its administrator's (an operator's only
       # while entered as its administrator); an auditor and an analyst read
       "group_set": ("administrator",), "policy_set": ("administrator",), "endpoint_move": ("administrator",),
       # ADR-0013 decision 1: the installation's settings - with one organisation alone, its administrator's (with a
       # provider, its operators', who are not accounts of any organisation)
       "installation_set": ("administrator",),
       # ADR-0017 decisions 1 and 7: a case made, added to, noted, closed and made anew, and its export (a guarded act)
       # - an analyst's and an administrator's; an auditor reads
       "case_set": ("administrator", "analyst"), "case_export": ("administrator", "analyst"),
       # ADR-0018 decision 11 (D-20): the organisation's own time - its administrator's, a recorded act
       "time_set": ("administrator",),
       # ADR-0020 decisions 1, 5: a reading token made (a guarded act) and ended - an organisation's administrator's
       # (an operator, entered as one, makes none: decision 2)
       "read_make": ("administrator",), "read_end": ("administrator",),
       # ADR-0021 decisions 3, 4: a collection asked (a guarded act) and withdrawn - an organisation's administrator's
       # (an operator only while entered as one); an analyst and an auditor read what it gave on the case's page
       "collect_ask": ("administrator",), "collect_withdraw": ("administrator",),
       # ADR-0022 decision 2: the organisation's single sign-on - its administrator's (an operator only while entered
       # as its administrator); an analyst and an auditor read whether it is on
       "sso_set": ("administrator",),
       # ADR-0024 decisions 3, 4: another account's role changed, another account removed - an organisation's
       # administrator's (an operator only while entered as its administrator, under its own name)
       "account_role": ("administrator",), "account_remove": ("administrator",)}
SYSTEMS = ("linux", "windows")   # ADR-0010 F-2: the systems "Add a machine" names
MACHINE_HOURS = 1                # ADR-0007 decision 4: a token for one machine: one use, one hour
LATELY = 3600                    # ADR-0029 I-2: the seconds within which an endpoint is said as enrolled lately
TOKEN_HOURS, TOKEN_USES = 24, 1  # ADR-0004 decision 2: a token's end and its uses, unless said
TOKEN_BYTES = 32                 # the random part of a token
MARK = 12                        # the hexadecimal digits of a token's digest a page shows
SESSION_COOKIE, FORM_COOKIE = "raqib2_session", "raqib2_form"
LANDING = "/overview"            # ADR-0029 D-1, E-2: where a sign-in, an operator's entering and "/" lead
FIRST_RUN_ORGANISATION = ""      # the names a first-run attempt is counted under: no organisation yet
TOKEN = re.compile(r"[A-Za-z0-9_-]{32,128}\Z")
SEQ = re.compile(r"[0-9]{1,18}\Z")
METHODS = ("GET", "HEAD", "POST")
PATHS = ("/", "/first-run", "/sign-in", "/sign-in/code", "/second-factor", "/provider", "/provider/record",
         "/sign-out", "/overview", "/fleet", "/endpoint", "/findings", "/record", "/accounts", "/output",
         "/enrolment", "/enrolment/add-machine.sh", "/enrolment/add-machine.cmd", STYLESHEET_PATH, "/api/v1/enrol", "/api/v1/lines",
         "/api/v1/beat", "/api/v1/bundle", "/api/v1/script",
         "/groups", "/group", "/settings", "/api/v1/policy",   # ADR-0012
         "/api/v1/collected",   # ADR-0021
         "/installation",   # ADR-0013
         "/timeline", "/search",   # ADR-0016
         "/cases", "/case", "/case/add", "/case/export",   # ADR-0017
         "/reports", "/reports/file", "/provider/reports", "/provider/reports/file",   # ADR-0018
         "/sign-in/local", "/sign-in/oidc/start", "/sign-in/oidc/back",   # ADR-0022: logged by path alone
         "/password") + tuple(   # ADR-0024 decision 2
    "/api/read/v1/" + kind for kind in store.READ_KINDS)   # ADR-0020: a list's address (reading.PREFIX; one thing's
#                                                             is logged as a path the console does not serve)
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
_digesting = threading.BoundedSemaphore(DIGESTS_AT_ONCE)
STEP, DIGITS, WINDOW = 30, 6, 1   # ADR-0008 decision 6, RFC 6238: seconds a step, digits a code, steps either side
KEY_BYTES = 20                   # the second factor's key: 160 bits, as RFC 4226 asks
CODE_MOST = 5 * 60               # seconds a sign-in whose password was right waits for its code
CODE_BYTES = 24                  # a customer's first administrator's one-time code (as `server init`'s)
SPARE_BYTES = 8                  # a spare code: 64 random bits, as 16 hexadecimal digits
OPERATOR_NAME_MOST = store.NAME - 16   # an operator's name, with "@provider", is a name of the record
PROVIDER_PAGE = 50               # the customers one page of /provider shows: each is read through its own calls
ENTER_ROLES = ("auditor", "administrator")
CODE = re.compile(r"[0-9]{6}\Z")
SPARE = re.compile(r"[0-9a-f]{16}\Z")
# ADR-0022: single sign-on - the binding cookie of the road there and back (decision 6), a session by the provider's
# bound (decision 14), the secret's owner beside its tenant (decision 3), and the guarded acts' marks (decision 15)
BINDING_COOKIE, BINDING_PATH, BINDING_SECONDS = "__Secure-raqib2_oidc", "/sign-in/oidc", 10 * 60
BACK_PATH = "/sign-in/oidc/back"
SSO_SESSION_MOST = 8 * 3600      # decision 14: a session that came by the provider ends eight hours after it began
SSO_OWNER = "@sso"               # decision 3: a sealed secret's owner beside its tenant - a name no account can have
STATE_MOST = 512                 # the characters of a state read at all
# decision 15, Amendment A-14: a fresh mark is for one act, by its own name (its page's word, a dot, the act) - the
# fixed list of guarded acts - and it leads back to the act's page; FRESH_PATHS: a request's path, its page's word and
# the act a form names where it names none
FRESH_PAGE_ACTS = {"accounts": ("add", "provider", "way", "require", "reset", "unbind", "role", "remove"),   # ADR-0024
                   "output": ("set", "trial"),
                   "settings": ("sso_discover", "sso_set", "sso_roles", "read_make"),
                   "enrolment": ("make", "machine", "machines"),
                   "group": ("place-add", "place-change", "place-remove", "switch", "threshold", "add", "remove-rule",
                             "notices", "beat", "back", "copy", "rename", "remove"), "groups": ("make",),
                   "endpoint": ("move",), "case": ("collect", "export"), "second-factor": ("begin", "off"),
                   "installation": ("request", "certificate", "pair", "back", "address", "trust", "restart", "letgo")}
FRESH_RETURN = {"accounts": "/accounts", "output": "/output", "settings": "/settings", "enrolment": "/enrolment",
                "group": "/groups", "groups": "/groups", "endpoint": "/fleet", "case": "/cases",
                "second-factor": "/second-factor", "installation": "/installation"}
FRESH_ACTS = {"%s.%s" % (page, act): FRESH_RETURN[page] for page, acts in FRESH_PAGE_ACTS.items() for act in acts}
FRESH_PATHS = {"/accounts": ("accounts", "add"), "/output": ("output", None), "/settings": ("settings", None),
               "/enrolment": ("enrolment", None), "/group": ("group", None), "/groups": ("groups", "make"),
               "/endpoint": ("endpoint", "move"), "/case": ("case", None), "/case/export": ("case", "export"),
               "/second-factor": ("second-factor", None), "/installation": ("installation", None)}
FRESH_OF_PLACE = {"accounts": "accounts", "case": "case", "cases": "case", "endpoint": "endpoint",
                  "enrolment": "enrolment", "group": "group", "groups": "groups", "installation": "installation",
                  "output": "output", "second-factor": "second-factor", "settings": "settings"}


# ADR-0029 X-2: the fields of each act of a group's page that makes a policy: what its confirmation carries, and
# no other thing that was sent
GROUP_FIELDS = {
    "switch": ("rule", "status"), "threshold": ("rule", "name", "value"), "remove-rule": ("rule",),
    "add": ("id", "title", "when", "values", "severity", "fires", "quiet"), "beat": ("beat",),
    "back": ("number",), "copy": ("group",),
    "place-add": ("label", "system", "path", "names"), "place-change": ("place", "path", "names"),
    "place-remove": ("place",), "notices": ("level", "places")}


def act_of(request, form):
    """Amendment A-14: the guarded act a request does, by its own name from FRESH_ACTS - or None."""
    page, fixed = FRESH_PATHS.get(request.url.path, (None, None))
    if page is None:
        return None
    act = fixed if fixed in ("export", "move") else (field(form, "act", store.WORD) or fixed)
    name = "%s.%s" % (page, act)
    return name if name in FRESH_ACTS else None


def totp(key, step):
    """RFC 6238 (HMAC-SHA1, DIGITS digits) of a base32 key at a time step, by the standard library alone."""
    raw = base64.b32decode(key + "=" * (-len(key) % 8))
    mac = hmac.new(raw, struct.pack(">Q", step), hashlib.sha1).digest()
    at = mac[-1] & 0x0F
    return "%0*d" % (DIGITS, (struct.unpack(">I", mac[at:at + 4])[0] & 0x7FFFFFFF) % 10 ** DIGITS)


def steps(t):
    """The time steps a code is taken at, at t: the step of t and WINDOW either side, the latest first."""
    here = int(t // STEP)
    return [here + d for d in range(WINDOW, -WINDOW - 1, -1) if here + d >= 0]


def otpauth(key, label):
    """The address an authenticator takes: the key, its issuer and the label, as text (no image, no script)."""
    return "otpauth://totp/%s?%s" % (urllib.parse.quote("%s:%s" % (words.PRODUCT, label), safe=""),
                                     urllib.parse.urlencode({"secret": key, "issuer": words.PRODUCT,
                                                             "algorithm": "SHA1", "digits": DIGITS,
                                                             "period": STEP}, quote_via=urllib.parse.quote))


def signed_name(typed):
    """Decision 1: (the name, the suffix or None) of what a person typed: name@suffix, or the bare name."""
    if "@" in typed:
        name, _at, suffix = typed.rpartition("@")
        return name, suffix.strip().lower()
    return typed, None


# --- the clock, digests ------------------------------------------------------------------------------------------

def now():
    """The server's clock, in the one written form: the one function of the console that reads a clock."""
    return written(datetime.datetime.now(datetime.timezone.utc).timestamp())


EMPTY = event.digest(b"")   # the digest of a line of no bytes


def written(at_seconds):
    """Seconds since the epoch, in the one written form (2026-11-28T10:00:00.000Z)."""
    moment = datetime.datetime.fromtimestamp(at_seconds, datetime.timezone.utc)
    return moment.strftime("%Y-%m-%dT%H:%M:%S.") + "%03dZ" % (moment.microsecond // 1000)


def seconds(at):
    """A time of the one written form, in seconds since the epoch."""
    return store.millis(at) / 1000.0


# --- ADR-0025: a time shown in the organisation's own time (shown.py; here, what reads the console's clock) ----------
# Decision 6: a time typed with its own offset
TYPED_OFFSET = re.compile(r"([0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2})(\.[0-9]{3})?([+-])([0-9]{2}):"
                          r"([0-9]{2})\Z")


def offset_now():
    """Decision 6: the page's zone's present offset, the example of a time typed with its own."""
    return time_shown(now(), shown_zone()["tz"]).rsplit(" ", 1)[1]


def zones_said():
    """Decision 5: the page's zone said once, in the same place on each page; where it could not be read, so said."""
    zone = shown_zone()
    return words.TIME_ZONE_UNREAD if zone["unread"] else words.times_shown(zone["zone"], offset_now(),
                                                                          zone["provider"])


def zone_mark():
    """ADR-0029 A-4: the page's zone as the head's short mark: {said: its name and its offset now, unread:
    whether it could not be read} - then its sentence stands open beneath the head (A-6: what a page could not
    read is not moved), else in "About this page"."""
    zone = shown_zone()
    return {"said": words.zone_mark(zone["zone"], offset_now()), "unread": zone["unread"]}


def kdf():
    """The kind of digest an account is made with now: scrypt at SCRYPT's parameters."""
    return "scrypt:%d:%d:%d:%d" % (SCRYPT["n"], SCRYPT["r"], SCRYPT["p"], SCRYPT_LENGTH)


def password_digest(password, salt, kind=None):
    """A password's salted scrypt digest, by the standard library, with the parameters kind names (kdf() where
    None); at most DIGESTS_AT_ONCE at once, the rest waiting their turn."""
    name, n, r, p, length = (kind or kdf()).split(":")
    if name != "scrypt":
        raise ValueError("not a digest this console makes")
    n, r, p = int(n), int(r), int(p)
    with _digesting:
        return hashlib.scrypt(password.encode("utf-8", "surrogatepass"), salt=bytes.fromhex(salt), n=n, r=r, p=p,
                              maxmem=256 * r * n * p + (1 << 20), dklen=int(length)).hex()


def same(given, held):
    return isinstance(given, str) and isinstance(held, str) and bool(held) and hmac.compare_digest(
        given.encode("utf-8", "surrogatepass"), held.encode("utf-8", "surrogatepass"))


def wait_for(failed, last, t, most):
    """The seconds a count (failed attempts, its last at last) asks to wait at t: none for the first
    FREE_ATTEMPTS, then WAIT_FIRST doubled at each attempt, at most most."""
    if failed < FREE_ATTEMPTS:
        return 0
    wait = min(WAIT_FIRST * 2 ** min(failed - FREE_ATTEMPTS, 20), most)
    return max(0, int(math.ceil(seconds(last) + wait - t)))


CONTINUE_FREE = 20   # ADR-0023 C-14 (Q-7): "continue" free twenty times from one source in the window (chosen)


def continue_judge(t):
    """C-14 (Q-7): the start's waits, past CONTINUE_FREE attempts of one source's "continue" count."""
    most = {"source": SOURCE_WAIT_MOST, "account": ACCOUNT_WAIT_MOST}
    return lambda side, failed, last: wait_for(max(0, failed - (CONTINUE_FREE - FREE_ATTEMPTS)), last, t, most[side])


def judge_at(t):
    """B-2: the waits of an attempt at t, by side: the source's grows to SOURCE_WAIT_MOST, the account's never
    passes ACCOUNT_WAIT_MOST."""
    most = {"source": SOURCE_WAIT_MOST, "account": ACCOUNT_WAIT_MOST}
    return lambda side, failed, last: wait_for(failed, last, t, most[side])


def state_of(heard, quiet, t):
    """A-5 and rule 4: "never" where the console never heard the endpoint; "silent" where its moment of silence
    (heard and three of its own beats, store.SILENT_BEATS) is past at t; else "active"."""
    if not heard:
        return "never"
    return "silent" if t * 1000 > quiet else "active"


# --- what a page shows of an event -------------------------------------------------------------------------------

def _text(value):
    if value is None:
        return ""
    if isinstance(value, str):
        return value
    return json.dumps(value, sort_keys=True, ensure_ascii=False)


def page_param(request, name):
    """A-7, C-7: how many rows a page passes - a count in the query, 0 unless said."""
    value = request.query_params.get(name, "")
    return int(value) if SEQ.match(value) else 0


def run_shown(row):
    """ADR-0009 decision 4: a run of the agent's as the Endpoint's page says it - its count, the lines of it held
    whole and those only counted (None: begun before the server kept them)."""
    whole = row["whole"]
    return {"run": row["run"], "begun": written(row["made"] / 1000.0), "count": row["count"], "whole": whole,
            "counted": row["count"] - whole if whole is not None else None,
            "chain": row["chain"][:MARK] if row["chain"] else None,
            "unproven": words.GAP_NOT_PROVEN if whole is not None and row["chain"] is None else None}


PLACE_RULES = ("PROTECTED-PATH", "PROTECTED-PATH-UNPLACED")   # ADR-0014 decision 6: the engine's two rules
# their summary's own words of the place (the catalog's summary): a label holds no quote (G-8)
PLACE_SUMMARY = re.compile(r' in the protected place "([^"]{1,320})" \((?:file|folder|file or folder)\) at seq '
                           r'[0-9]+\Z')


def shown(row):
    """What a page shows of one event the store holds: fields read from its line, as texts (the page escapes
    them); the line whole, as text, where it is no JSON object. ADR-0014 E-5 (P4.4): a finding of PROTECTED-PATH or
    PROTECTED-PATH-UNPLACED with its place's label, read from its summary's own words."""
    text = row["line"].decode("utf-8", "replace")
    try:
        obj = json.loads(text)
    except (ValueError, RecursionError):
        obj = None
    line = "" if isinstance(obj, dict) else text
    if isinstance(obj, dict) and obj.get("kind") not in event.KINDS:   # ADR-0009 A-3: a line, not a finding
        line = text
    if not row["line"] and row.get("digest") != EMPTY:   # ADR-0009: a break that came as its digest alone
        line = words.digest_only(row["digest"], row.get("n"))
    obj = obj if isinstance(obj, dict) else {}
    rule = obj.get("rule") if isinstance(obj.get("rule"), dict) else {}
    subject = obj.get("subject")
    if isinstance(subject, dict):
        subject = " ".join("%s=%s" % (k, _text(subject[k])) for k in sorted(subject))
    severity = _text(obj.get("severity"))
    summary = _text(obj.get("summary"))
    taken = store.taken(row["line"])   # as it was read when the line was kept
    techniques = store.techniques_of(taken["techniques"])   # ADR-0016 decision 6: as declared
    found = PLACE_SUMMARY.search(summary) if _text(rule.get("id")) in PLACE_RULES else None
    return {"seq": row["seq"], "received": row["received"], "endpoint": row["endpoint"],
            # ADR-0014 E-5 (P4.4): shown with its place's label - P4.4b (I-8): only where the engine's own judging of
            # a label passes it; else said as a place whose label could not be believed
            "place": found.group(1) if found and protected.label_problem(found.group(1)) is None else None,
            "place_unbelieved": bool(found) and protected.label_problem(found.group(1)) is not None,
            "href": "/endpoint?" + urllib.parse.urlencode({"name": row["endpoint"]}),
            "kind": _text(obj.get("kind")), "severity": severity, "level": taken["level"],
            "graded": obj.get("severity") is not None,   # ADR-0029 R-1: a severity it gave, an empty one too
            "tone": severity if severity in SEVERITIES else "other", "time": _text(obj.get("time")),
            "rule": _text(rule.get("id")), "summary": _text(obj.get("summary")), "subject": _text(subject),
            "alarm": obj.get("alarm") is True, "broken": row["broken"], "techniques": techniques,
            "why": words.break_why(row["broken"]) if row["broken"] else "", "line": line}


def field(form, name, bound=PASSWORD_MOST):
    value = form.get(name) if form is not None else None
    return value[:bound + 1] if isinstance(value, str) else ""


def name_problem(name):
    try:
        size = len(name.encode("utf-8"))
    except UnicodeEncodeError:
        size = 0
    if not 0 < size <= store.NAME or any(ord(ch) < 32 or ord(ch) == 127 for ch in name):
        return words.NAME_WRONG
    return None


FACTOR_KEY_MOST = 256   # A-5: the bytes of the server's key file


def removed_said(entry):
    """ADR-0023 decision 7: the words of a customer's row that is detached or destroyed (a directory's row), or None."""
    if entry.get("state") == store.DETACHED:
        since, let_go = store.detached_at(entry.get("why")), store.let_go_at(entry.get("why"))   # ADR-0025: shown
        return Told(words.customer_detached, Kept(since) if since else "-", Kept(let_go) if let_go else None)
    if entry.get("state") == store.DESTROYED:
        return words.customer_destroyed(entry.get("why") or "-")
    return None


def factor_key_make(path):
    """A-5: the server's own key (Fernet's), made in a new file, 0600. False where a file is there: never written
    again."""
    try:
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except FileExistsError:
        return False
    with os.fdopen(fd, "wb") as handle:
        handle.write(Fernet.generate_key() + b"\n")
    return True


COUNTS_KEY = "sign-in-counts.key"   # ADR-0023 (ruled, D): the key of the sign-in counts' digests of names
KEY_SUFFIX = ".key"                 # ADR-0023 (ruled, A): a customer's key is <tenant id>.key in the key folder
CUSTOMER_KEYS_KEPT = 1000           # the customers' keys a console keeps read at once
KEY_LOOK = 60                       # ADR-0029 AK-5: the seconds, at least, between two looks at a key in trouble
KEY_FILE_WHY = ("key missing", "key unreadable", "key another")   # ADR-0029 AM-2: the trouble of a key's file itself
KEY_PLACES = ("accounts", "second-factor", "output", "settings")   # A-9: the pages of sealed fields, which say a key missing


def key_in(folder, name):
    """ADR-0023 decision 2: a key of the installation's key folder, made there where it is not (0600, as the factor
    key is), and read as the factor key is: a ValueError in words where it is not the service's own, or is open to
    others."""
    path = os.path.join(folder, name)
    try:
        factor_key_make(path)
    except OSError as exc:
        raise ValueError("the key folder: a key cannot be made there (%s)" % type(exc).__name__) from None
    return factor_key_read(path)


class KeyMissing(Exception):
    """ADR-0023 A-9: a customer's key missing, unreadable, or another than the one it was made with (args[0]: a word of
    store.WHY). Never made anew: nothing of that customer is sealed, its sealed fields read as not set, and a page says
    it in words - never a fault page."""


def key_id_of(key):
    """A-9: a key's identifier - the first bytes of its digest (SHA-256), in hexadecimal - kept in the directory."""
    return hashlib.sha256(key).hexdigest()[:store.KEY_ID]


def modes_judged():
    """ADR-0028 C-1: whether this system's files have the modes and the owners the console judges its own by.
    Where they have not, the console serves (for a test and a developer) and says first that it judges
    none."""
    return os.name != "nt"


def keys_problem(folder, state=None, stores=None):
    """A-9: the installation's key folder judged at the console's start - a folder, the service's user's own, open to
    no other (0700), and neither inside the state nor inside a stores' folder (a customer's partition). The problem in
    words, or None."""
    try:
        st = os.stat(folder)
    except OSError:
        return "no folder at %s" % folder
    if not stat.S_ISDIR(st.st_mode):
        return "%s is not a folder" % folder
    if os.name != "nt" and st.st_uid != os.geteuid():
        return "the folder is not the service's user's own"
    if os.name != "nt" and st.st_mode & 0o077:
        return "the folder can be reached by others (mode %o): 0700" % (st.st_mode & 0o777)
    real = os.path.realpath(folder)
    for name, place in (("the state", state), ("a stores' folder", stores)):
        if place is None:
            continue
        place = os.path.realpath(place)
        if real == place or real.startswith(place.rstrip(os.sep) + os.sep):
            return "the folder lies inside %s: it is kept beside the factor key, never with a customer's store" % name
    return None


def factor_key_read(path):
    """A-5: the server's own key, from a regular file others cannot read; ValueError, in words, where it is not."""
    try:
        with open(path, "rb") as handle:
            st = os.fstat(handle.fileno())
            if not stat.S_ISREG(st.st_mode):
                raise ValueError("not a regular file")
            if os.name != "nt" and st.st_uid != os.geteuid():   # C-7: read only where it is the service's own
                raise ValueError("it is not the service's user's own")
            if os.name != "nt" and st.st_mode & 0o077:
                raise ValueError("it can be read by others (mode %o): 0600 at most" % (st.st_mode & 0o777))
            data = handle.read(FACTOR_KEY_MOST + 1).strip()
    except OSError as exc:
        raise ValueError("cannot be read (%s)" % type(exc).__name__) from None
    try:
        Fernet(data)
    except (ValueError, TypeError):
        raise ValueError("not a key made by raqib2 server factor-key") from None
    return data


def account_name_problem(name):
    """A-4: an account's or an operator's name: a name, and no @ in it - so that an operator's line in a customer's
    record cannot be made by an account's name."""
    return name_problem(name) or (words.NAME_AT if "@" in name else None)


def operator_code_state(code, at):
    """ADR-0008 B-5: a new operator's code, in a word, as a customer's is: taken, withdrawn, ended, open."""
    if code["used"] is not None:
        return "taken" if code["taker"] is not None else "withdrawn"
    return "ended" if code["ends"] <= at else "open"


def code_state(code, at):
    """A-6: a customer's first administrator's code, in a word: none, taken, withdrawn, ended, open; and (ADR-0024 E-1)
    closed: by the console, because an account of the customer stood (store.Directory.code_stood)."""
    if code is None:
        return "none"
    if code["used"] is not None:
        return "taken" if code["withdrawn"] is None else "closed"
    if code["withdrawn"] is not None:
        return "withdrawn"
    return "ended" if code["ends"] is not None and code["ends"] <= at else "open"


CODE_STOOD = (words.THE_CONSOLE, words.record_code_stood, words.RECORD_CODE_CLOSED)   # ADR-0024 E-1, F-6: the entry of
#                                                a code closed so - in the installation's record, in the customer's own
CODE_GAVE = (words.THE_CONSOLE, words.record_code_gave)   # F-7: a giving's, whose code was closed before it ended


def password_problem(password, again):
    if not PASSWORD_LEAST <= len(password) <= PASSWORD_MOST:
        return words.password_short(PASSWORD_LEAST)
    if not same(password, again):
        return words.PASSWORDS_DIFFER
    return None


def redirect(url):
    return RedirectResponse(url, status_code=303)


def seq_param(request, name):
    value = request.query_params.get(name, "")
    return int(value) if SEQ.match(value) else None


def name_param(request, name):
    value = request.query_params.get(name, "")
    return value if name_problem(value) is None else None


def place_asked(request, form):
    """ADR-0029 AI-1: (the search, the place) the provider's page is read with - its address's, and on a POST those of
    the act's own form, which the page it was sent from wrote there - each judged alike: None where it is no name."""
    given = request.query_params if form is None else form
    q, after = (value if isinstance(value, str) else "" for value in (given.get("q"), given.get("after")))
    return tuple(value if name_problem(value) is None else None for value in (q.strip(), after))


class Seat:
    """Who a request is, as bind() found it: the tenant it is bound to, the organisation's name, the account and
    its role, its session's value against forged posts, and its session's digest."""

    def __init__(self, tenant, organisation, account, role, form, digest, operator=None, factor=False,
                 required=False, suffix=None, provider=False, made=None):
        self.tenant, self.organisation, self.account, self.role = tenant, organisation, account, role
        self.form, self.digest = form, digest
        self.operator = operator   # ADR-0008: the provider's operator's own name; None for an account
        self.factor, self.required, self.suffix = factor, required, suffix
        self.provider = provider   # ADR-0022: an account that comes by the organisation's provider (decision 15)
        self.made = made           # A-10: when its session was made


# --- the console -------------------------------------------------------------------------------------------------

# ADR-0029 E-1: half of a pair standing alone, the one kind of character UTF-8 cannot write; and the words of
# it, which base.html, door.html and error.html hold between two marks (a value cannot hold them: it is escaped)
LONE = re.compile(r"[\ud800-\udfff]")
UNWRITTEN = re.compile(r"<!--unwritten-->.*?<!--/unwritten-->\n?", re.S)
UNWRITTEN_MARKS = re.compile(r"<!--/?unwritten-->\n?")


class Written(Template):
    """ADR-0029 E-1: the one place through which every page's text goes, whole, as it is made - what a value,
    an attribute, a macro or a filter wrote alike. A character that cannot be written stands there as the
    replacement character, and the page keeps the words that say so, once and in sight; else those words are
    taken out."""

    def render(self, *args, **kwargs):
        text, lone = LONE.subn("\ufffd", super().render(*args, **kwargs))
        return (UNWRITTEN_MARKS if lone else UNWRITTEN).sub("", text)


class Pages(Environment):
    """The templates of the console's pages, each made through Written."""
    template_class = Written


class Console:
    """The console's pages over one store; origin: the https address a browser sees in front of the proxy."""

    def __init__(self, s, origin=None, cert=None, listen=None, bundles=None, factor_key=None, key=None, state=None,
                 unit=None, started=None, restarts=False, keys=None):
        self.store = s
        self.origin = origin
        # ADR-0013: the state's folder its settings are kept in (None: started without it, by an earlier unit), the
        # unit's own arguments, what the start composed, whether its unit starts it again, the key served, what
        # serves TLS (set by serve()), and the service's own end (set by serve()); one act on them at a time
        self.state, self.started, self.restarts, self.key = state, started, restarts, key
        self.unit = unit or {"listen": installation.listen_text(*(listen or ("127.0.0.1", 8443))), "cert": cert,
                             "key": key, "origin": origin}
        self.serving, self.ending, self.end_asked = None, None, False
        self.installation_lock = threading.Lock()
        settings = started.settings if started is not None else None
        self.trust = settings["trust"] if settings else None
        self.authority = settings["authority"] if settings else None   # A-3: the organisation's own, where set
        self.confirm_key = secrets.token_bytes(32)   # A-1: seals the value a refusal asking a confirmation makes
        self.page_key = secrets.token_bytes(32)   # ADR-0016 decision 5: seals a search's next page (no record line)
        self.exporting = threading.BoundedSemaphore(case.EXPORTS_AT_ONCE)   # ADR-0017 decision 5: two at once
        self.makings = Makings(report.AT_ONCE, report.SERVER_AT_ONCE)   # ADR-0018 A-6: two of each, and the server's
        self.confirms_spent = {}   # ADR-0013 C-2: the values taken, within CONFIRM_MOST (each good once)
        self.confirm_lock = threading.Lock()   # P4.4: a value is spent once, by whichever page's act takes it first
        # ADR-0014 E-4 (P4.4): a group's policy's places, by its word - which names the very bytes - read once and kept
        # (bounded), each under its tenant's own key and given to that tenant's pages alone (rule 11)
        self.named_kept, self.named_lock = {}, threading.Lock()
        self.ending_said = None   # A-4: when the pair in force was last said as ended or ending (the server's clock)
        self.sealer = Fernet(factor_key) if factor_key is not None else None   # A-5: the server's own key
        # ADR-0023 decision 2 (ruled, A): the installation's key folder, beside the factor key - each customer's own
        # key, made there at its first need, and the key the sign-in counts' digests of names are made with (D)
        self.keys, self.customer_keys, self.keys_lock = keys, {}, threading.Lock()
        self.keys_said = {}   # A-9: tenant -> the word of a key's trouble said (its finding open), in this process
        self.keys_looked = {}   # ADR-0029 AK-5: tenant -> when its key was last looked at, by the server's clock
        if keys is not None:
            s.counting(base64.urlsafe_b64decode(key_in(keys, COUNTS_KEY)))
        self.unopened = False   # C-1: the server's key opens none of the keys the store holds (read at the start)
        self.no_key, self.no_key_lock = False, threading.Lock()   # ADR-0024 D-4: said that it holds no key, once
        self.codes_unclosed, self.codes_unclosed_lock = set(), threading.Lock()   # ADR-0024 E-1, F-2: what was said
        self.apart = apart.SHARED   # ADR-0023 decision 6: each customer read apart, by a deadline of its own
        self.cert, self.listen, self.bundles = cert, listen, bundles   # ADR-0007 decisions 4 and 5
        # A-1, A-7: the certificate it serves and the endpoint's bundle it holds, read once, at its start (and again
        # when ADR-0013 puts another in force while it serves)
        self.facts = None
        self.facts_read()
        try:
            self.bundle, self.bundle_said = machine.endpoint_bundle(bundles), None
        except machine.Refused as exc:
            self.bundle, self.bundle_said = None, exc.args[0]
        try:   # ADR-0010 F-3: the Windows endpoint's bundle, beside Linux's, read once, at its start
            self.windows, self.windows_said = machine.windows_bundle(bundles), None
        except machine.Refused as exc:
            self.windows, self.windows_said = None, exc.args[0]
        self.closed = False
        self.timer = None   # A-6: the server's timer, made and started by the app's own start
        self.outputs = output.Outputs(s, self.output_token, lambda: now(),   # ADR-0011: the timer's sending
                                      private_ok=self.output_private_ok)
        self.sso_road = sso.Road()   # ADR-0022 decision 7: the calls to organisations' providers, and their keys
        self.sso_daily, self.sso_daily_lock = {}, threading.Lock()   # decision 4: the daily fetch, per organisation
        self.reading = None   # ADR-0020: the reading API (reading.Reading), made by app()
        # ADR-0012 decision 4, A-1: the engine's judging of a policy - a child process, one at a time, bounded; a
        # folder of its act not removed is said in the log (A-5)
        self.judge = policy.Judge(left=self.judging_left,   # M-9: the folder's own name and where, no customer's path
                                  unended=lambda seconds: LOG.error(words.LOG_JUDGING_UNENDED, seconds))   # C-13
        self.judging_said, self.judging_said_lock = set(), threading.Lock()   # ADR-0023 O-1: what a judging found
        #                                                                      of the lock, said once each
        self.judging_taking = threading.RLock()   # P-1: the folder's making and its lock's test and taking, one at once
        self.zones_unread, self.zones_unread_lock = set(), threading.Lock()   # ADR-0025 A-4: the kinds said
        # ADR-0029 A-5, D-2, D-8: what of the strip and the Overview could not be read, by its kinds, said once
        self.strips_unread, self.strips_unread_lock = set(), threading.Lock()
        self.judging_emptied()   # M-10: the installation's judging folder emptied at its start, before it serves
        self.pages = Pages(loader=FileSystemLoader(TEMPLATES), autoescape=True, undefined=StrictUndefined,
                           trim_blocks=True, lstrip_blocks=True)
        # ADR-0025 decision 4: every kept time a page prints, by one filter (and kept: one given to words, told)
        self.pages.filters.update(when=time_markup, kept=kept, sent=sent_shown)   # sent: ADR-0029 U-6
        self.pages.globals.update(told=Told, offset_now=offset_now, zones_said=zones_said, zone_mark=zone_mark)
        with open(STYLESHEET, "rb") as handle:
            self.css = handle.read()

    def routes(self):
        return [Route("/", self.route(self.home), methods=["GET"]),
                Route("/first-run", self.route(self.first_run_page), methods=["GET", "POST"]),
                Route("/sign-in", self.route(self.sign_in), methods=["GET", "POST"]),
                Route("/sign-in/code", self.route(self.sign_in_code), methods=["GET", "POST"]),
                Route("/sign-in/local", self.route(self.sign_in_local), methods=["GET", "POST"]),   # ADR-0022
                Route("/sign-in/oidc/start", self.route(self.oidc_start), methods=["GET"]),
                Route(BACK_PATH, self.route(self.oidc_back), methods=["GET"]),
                Route("/second-factor", self.route(self.second_factor, seated="factor"), methods=["GET", "POST"]),
                Route("/provider", self.route(self.provider_page, seated="provider"), methods=["GET", "POST"]),
                Route("/provider/record", self.route(self.provider_record, seated="provider"), methods=["GET"]),
                Route("/sign-out", self.route(self.sign_out), methods=["POST"]),
                Route("/overview", self.route(self.overview, seated=True), methods=["GET"]),   # ADR-0029 D-1
                Route("/fleet", self.route(self.fleet, seated=True), methods=["GET"]),
                Route("/endpoint", self.route(self.endpoint, seated=True), methods=["GET", "POST"]),
                Route("/enrolment", self.route(self.enrolment, seated=True), methods=["GET", "POST"]),
                Route("/enrolment/add-machine.sh", self.route(self.machine_download, seated=True), methods=["GET"]),
                Route("/enrolment/add-machine.cmd", self.route(self.windows_download, seated=True), methods=["POST"]),
                Route("/findings", self.route(self.findings, seated=True), methods=["GET"]),
                Route("/timeline", self.route(self.timeline, seated=True), methods=["GET"]),   # ADR-0016
                Route("/search", self.route(self.search, seated=True), methods=["GET", "POST"]),
                Route("/cases", self.route(self.cases, seated=True), methods=["GET", "POST"]),   # ADR-0017
                Route("/case", self.route(self.case_page, seated=True), methods=["GET", "POST"]),
                Route("/case/add", self.route(self.case_add, seated=True), methods=["POST"]),
                Route("/case/export", self.route(self.case_export, seated=True), methods=["POST"]),
                Route("/reports", self.route(self.reports, seated=True), methods=["GET"]),   # ADR-0018
                Route("/reports/file", self.route(self.reports_file, seated=True), methods=["POST"]),
                Route("/provider/reports", self.route(self.provider_reports, seated="provider"),
                      methods=["GET", "POST"]),
                Route("/provider/reports/file", self.route(self.provider_reports_file, seated="provider"),
                      methods=["POST"]),
                Route("/record", self.route(self.record, seated=True), methods=["GET"]),
                Route("/accounts", self.route(self.accounts, seated=True), methods=["GET", "POST"]),
                Route("/password", self.route(self.password_page, seated=True), methods=["GET", "POST"]),   # ADR-0024
                Route("/output", self.route(self.output_page, seated=True), methods=["GET", "POST"]),
                Route("/groups", self.route(self.groups_page, seated=True), methods=["GET", "POST"]),   # ADR-0012
                Route("/group", self.route(self.group_page, seated=True), methods=["GET", "POST"]),
                Route("/settings", self.route(self.settings_page, seated=True), methods=["GET", "POST"]),
                Route("/installation", self.route(self.installation_page, seated="installation"),   # ADR-0013
                      methods=["GET", "POST"]),
                Route("/glossary", self.route(self.glossary, seated="signed"), methods=["GET"]),   # ADR-0029
                Route(STYLESHEET_PATH, self.stylesheet, methods=["GET"])]

    def route(self, handler, seated=False):
        """B-11: the loop reads a posted form and nothing else; the request's work runs in the thread pool."""
        async def endpoint(request):
            form = None
            if request.method == "POST":
                form = await request.form(max_files=0, max_fields=FIELDS_MOST, max_part_size=BODY_MOST)
            return await run_in_threadpool(self.call, handler, request, form, seated)
        return endpoint

    def call(self, handler, request, form, seated):
        if not seated:
            return handler(request, form)
        if self.first_run():
            return redirect("/first-run")
        seat = self.bind(request)
        if seat is None:
            return redirect("/sign-in")
        if seat.required and not seat.factor and seated != "factor":
            return redirect("/second-factor")   # decision 6: required, and not on - nothing else first
        if seated == "provider" and seat.operator is None:
            raise HTTPException(404)            # the master page is the operators' alone, and says nothing else
        if seated == "installation":            # ADR-0013 decision 1: whose it is, judged by the page itself
            return handler(request, form, seat)
        if seated is True and seat.tenant is None:   # ("signed", ADR-0029 A-8: any signed-in person's page)
            return redirect("/provider")        # decision 5: an operator not entered is refused by every tenant page
        return handler(request, form, seat)

    # B-3: under a certificate, or behind the proxy an --origin names

    def secure(self, request):
        return self.origin is not None or request.url.scheme == "https"

    def cookie_name(self, request, base):
        return "__Host-" + base if self.secure(request) else base

    def set_cookie(self, request, response, base, value):
        """A cookie sent only to this site (no Domain, SameSite strict), only over this scheme (Secure under a
        certificate or an origin), hidden from scripts (HttpOnly)."""
        response.set_cookie(self.cookie_name(request, base), value, path="/", secure=self.secure(request),
                            httponly=True, samesite="strict")

    def end_cookie(self, request, response, base):
        response.delete_cookie(self.cookie_name(request, base), path="/", secure=self.secure(request),
                               httponly=True, samesite="strict")

    def source(self, request):
        """The address an attempt comes from: the last entry of X-Forwarded-For behind an --origin, and only then."""
        if self.origin is not None:
            last = request.headers.get("x-forwarded-for", "").split(",")[-1].strip()
            if last:
                return last[:store.NAME]
        return (request.client.host if request.client else "-")[:store.NAME]

    # decision 6: the one function that binds a request to its tenant

    def bind(self, request, pending=False, touch=True):
        """The tenant a request is bound to, and who it is: the session its cookie names (the tenant's id, or the
        word provider for an operator's, and a random value), held by the store, alive by the clock. An operator's
        session is bound here, and only here, to the one customer it entered by its one role, or to none (ADR-0008
        decision 5). pending: a session whose password was right and whose code is not yet given, alive CODE_MOST
        from its making (A-3). A Seat, or None: no session. An entered session that lapsed is left - its leaving
        written first (A-1) - and ended. touch False (C-5): read alone - nothing marked used, no lapse written."""
        value = request.cookies.get(self.cookie_name(request, SESSION_COOKIE), "")
        tenant, dot, secret = value.partition(".")
        if not dot or not TOKEN.match(secret):
            return None
        digest = store.digest_of(secret)
        operator = tenant == store.PROVIDER_SUFFIX
        if operator:
            row = self.store.operator_session(digest)
        elif store.TENANT_ID.match(tenant):
            row = self.store.session(tenant, digest)
        else:
            return None
        if row is None or bool(row["pending"]) != pending:
            return None
        if operator:
            tenant = row["tenant"]   # the customer entered, or None
        at = now()
        t = seconds(at)
        most = SSO_SESSION_MOST if not operator and row["way"] == "provider" else SESSION_MOST   # ADR-0022 dec. 14
        lapsed = (t - seconds(row["made"]) > CODE_MOST if pending else
                  t - seconds(row["used"]) > SESSION_IDLE or t - seconds(row["made"]) > most)
        if lapsed and not touch:
            return None
        if lapsed:
            if operator:
                self.leave(digest, row["operator"], at, lapsed=True, end=True, still=not pending)
            else:
                self.store.session_end(tenant, digest)
            return None
        held = self.store.tenant(tenant) if tenant is not None else None
        if tenant is not None and held is None:
            return None
        try:
            if not touch:
                pass
            elif operator:
                self.store.operator_session_used(digest, at)
            else:
                self.store.session_used(tenant, digest, at)
        except store.StoreError:
            return None
        if operator:
            return self.operator_seat(row, digest, held)
        by_provider = row["way"] == "provider"   # ADR-0022 decision 16: an administrator by the provider, always
        return Seat(tenant, held["name"], row["account"], row["role"], row["form"], digest, factor=row["factor"],
                    required=bool(held["factor"]) or (by_provider and row["role"] == "administrator"),
                    suffix=held["suffix"], provider=by_provider, made=row["made"])

    @staticmethod
    def operator_seat(row, digest, held):
        """The seat of an operator's session (row, as the directory holds it): inside the customer held, or none."""
        return Seat(row["tenant"], held["name"] if held else None, words.operator_who(row["operator"]), row["role"],
                    row["form"], digest, operator=row["operator"], factor=row["factor"], required=True,
                    suffix=held["suffix"] if held else None, made=row["made"])

    def leave(self, digest, operator, at, lapsed=False, end=False, still=True):
        """ADR-0008 C-2: an operator's session leaves the customer it is in - read as the binding is in one write of
        the store, which writes that customer's leaving and takes the binding away (end: and ends the session).
        lapsed (and still): D-1, the store reads in that write whether it is lapsed still at at by SESSION_IDLE and
        SESSION_MOST, and leaves a session used since as it is (False); a pending session, lapsed by CODE_MOST, is
        ended as it was judged (still False). Returns {tenant, role} of the customer left, None, or False."""
        t = seconds(at)
        bounds = (written(t - SESSION_IDLE), written(t - SESSION_MOST)) if lapsed and still else None
        return self.store.operator_leave(digest, at, words.operator_who(operator), self.left_words(operator, lapsed),
                                         end=end, lapsed=bounds)

    @staticmethod
    def left_words(operator, lapsed=False):
        return {role: words.record_left(operator, role, lapsed) for role in ENTER_ROLES}

    def lapse(self, at, run=None):
        """A-1, the server's timer's: every session bound to a customer that lapsed is left, its leaving written,
        and ended - each its own guarded step (C-3): a fault in one is logged by its kind, and the rest go on.
        Returns how many were ended."""
        t = seconds(at)
        rows = {row["digest"]: row for row in self.store.operator_sessions_lapsed(written(t - SESSION_IDLE),
                                                                                   written(t - SESSION_MOST))}

        def one(digest):
            try:   # D-1: a session used since the read above is left as it is, and not counted
                return self.leave(digest, rows[digest]["operator"], at, lapsed=True, end=True) is not False
            except Exception as exc:   # C-3: the tick goes on to the others and to the silences
                LOG.error("the timer: an entered session's lapse: a fault of the kind %s; it is tried again at the "
                          "next tick", type(exc).__name__)
                return False
        run = run or (lambda kind, keys, fn: {k: (apart.DONE, fn(k)) for k in keys})   # C-5: apart, by the deadline
        return sum(1 for kind, value in run("lapse", sorted(rows), one).values() if kind == apart.DONE and value)

    def plain(self):
        """A-6: whether the installation holds one organisation alone and no provider: then no page speaks of a
        suffix, of a provider or of several organisations (D-2)."""
        return self.store.provider() is None and self.store.tenant_signing(None) is not None

    # A-5: a second factor's key, sealed with the server's own key, outside the database

    @staticmethod
    def sealed_for(seat):
        """Whose a sealed key is: what is sealed with it, so that a key moved to another row is not opened there."""
        if seat.operator is not None:
            return [store.PROVIDER_SUFFIX, seat.operator]
        return [seat.tenant, seat.account]

    def seal(self, seat, key):
        """The key sealed by Fernet (the cryptography library's authenticated encryption: AES-128-CBC and
        HMAC-SHA256, its key the server's own), with whose it is."""
        return self.seal_as(self.sealed_for(seat), key)

    def seal_as(self, owner, key):
        """ADR-0023 (ruled, A): a customer's field sealed by that customer's own key where the installation's key folder
        is given; the operators' by the installation's."""
        said = json.dumps([owner, key], ensure_ascii=False).encode("utf-8")
        return (self.customer_sealer(owner[0], make=True) or self.sealer).encrypt(said).decode("ascii")

    def customer_sealer(self, tenant, make=False):
        """ADR-0023 decision 2 (ruled, A): the customer's own key, in the installation's key folder (0600, never on the
        customer's partition), made at its first sealing; None where no folder was given, where the owner is no
        customer, or (make False) where its key is not made yet. A-9: its identifier kept in the directory from its
        making; a key missing, unreadable or of another identifier is never made anew - KeyMissing, and a finding of
        the installation with an alarm. ADR-0029 AL-1: one held as in trouble and read here from its file is said well
        only where it opens what is held; where that could not be counted nothing is said, and a look judges it."""
        if self.keys is None or self.sealer is None or not isinstance(tenant, str) or not store.TENANT_ID.match(tenant):
            return None
        with self.keys_lock:
            held = self.customer_keys.get(tenant)
        if held is not None:
            return held
        try:
            held = self.key_read(tenant, make)
        except KeyMissing as exc:
            self.key_said(tenant, exc.args[0])
            raise
        if held is None:
            return None
        with self.keys_lock:
            if len(self.customer_keys) >= CUSTOMER_KEYS_KEPT:
                self.customer_keys.clear()
            self.customer_keys[tenant] = held
            counted = tenant in self.keys_said
        try:
            why = self.key_left(tenant, held) if counted else None
        except store.StoreError:
            return held
        self.key_said(tenant, why)
        return held

    def key_seen(self, tenant):
        """ADR-0029 AB-2: the key a customer's sealed field would be opened by now, for a page that only shows
        what is so - the one in this console's memory, as the timer that sends takes it, else read from its file
        and judged as customer_sealer judges it; and nothing said, made, kept or put into that memory. None where
        its key is not made yet; KeyMissing where it is in trouble."""
        with self.keys_lock:
            held = self.customer_keys.get(tenant)
        return held if held is not None else self.key_read(tenant, False, keep=False)

    def key_read(self, tenant, make, keep=True):
        """A-9: the customer's key read from its file and judged by the identifier the directory keeps - made only
        where none was ever made (no identifier kept, and no file), and its identifier kept at its making. keep:
        False (key_seen) keeps no identifier where the directory holds none; the judgement is the same."""
        path = os.path.join(self.keys, tenant + KEY_SUFFIX)
        kept = self.store.customer_key(tenant)
        if not os.path.lexists(path):
            if kept is not None:
                raise KeyMissing("key missing")
            if not make:
                return None
            held = self.sealed_kinds(tenant, None)   # C-14 (Q-2): no key is made for a customer that holds sealed
            if held:                                  # fields - they were sealed by another key, and stay unread
                raise KeyMissing(words.counted_why("sealed no key", held))
            try:
                factor_key_make(path)
            except OSError:
                raise KeyMissing("key unreadable") from None
        try:
            data = factor_key_read(path)
        except ValueError:
            raise KeyMissing("key unreadable") from None
        made = key_id_of(data)
        if kept is None:   # made now, or made before the directory kept identifiers: kept from here on
            kept = self.store.customer_key_set(tenant, made) if keep else made
        if kept != made:
            raise KeyMissing("key another")
        return Fernet(data)

    def key_said(self, tenant, why, who=words.SERVER_START, seen=None):
        """A-9 (rule 4): a key's trouble said once while it lasts - a finding of the installation with an alarm (one open
        row for the customer), a line of the installation's record and a log line naming no customer; its end, once
        the key reads well again, ends the finding. A fault in saying it is logged by its kind alone. ADR-0029 AK-5:
        who, the lines' own; seen, the trouble a look on the clock set out from - where another road has said
        otherwise since, nothing is said; and where the saying failed it is held again, for the next look to say."""
        with self.keys_lock:
            before = self.keys_said.get(tenant)
            if seen is not None and before != seen:
                return
            if before == why and why is not None:   # C-7: a key reading well ends the finding the directory holds
                return
            if why is None:
                self.keys_said.pop(tenant, None)
            else:
                self.keys_said[tenant] = why
        at = now()
        try:
            held = self.store.customer(tenant)
            suffix = held["suffix"] if held else "-"
            if why is None:
                if self.store.finding_ended(tenant, store.KEY_KIND, at) is not None:
                    self.store.installation_record_add(who, words.record_key_well(suffix), at)
                return
            if self.store.finding(store.KEY_KIND, tenant, why, at):
                self.store.installation_record_add(who, words.record_key_trouble(
                    suffix, words.finding_why(why, store.WHY)), at)
            LOG.error(words.LOG_KEY_TROUBLE)
        except store.StoreError as exc:
            LOG.error(words.LOG_TIMER, type(exc).__name__)
            if seen is not None:
                with self.keys_lock:
                    if self.keys_said.get(tenant) == why:
                        self.keys_said[tenant] = seen

    def keys_checked(self):
        """A-9: every customer's key read at the console's start - each one missing, unreadable or another said, for
        each customer and not the first found alone. Returns how many are in trouble."""
        if self.keys is None or self.sealer is None:
            return 0
        bad, after = 0, None
        while True:   # the directory alone, by name (as keys_unopened walks it)
            listed = self.store.directory(after=after, limit=store.BATCH)
            for entry in listed:
                customer = entry["tenant"]
                if entry.get("state") in store.REMOVED:   # decision 7: not read - its finding neither opened nor ended
                    continue
                try:
                    why = self.key_judged(customer, words.SERVER_START)
                except store.StoreError:
                    continue
                if why is not None:
                    bad += 1
                    with self.keys_lock:   # ADR-0029 AK-5: the start's look is its first
                        self.keys_looked[customer] = seconds(now())
            if len(listed) < store.BATCH:
                return bad
            after = listed[-1]["name"]

    def key_judged(self, customer, who, seen=None):
        """A-9, C-14: one customer's key looked at, by the console's start and (ADR-0029 AK-5) by its clock alike: its
        file read and judged, and what it does not open counted - never the key this console holds in memory. AL-1:
        a look takes no key out of that memory - the one it finds well is the one held from here on, and where it
        finds trouble what is held stays; a start holds each key that reads, as before. AL-3: a look (seen given)
        keeps no identifier. What is found is said (key_said; who and seen are its own). Returns the word of the
        trouble, or None; StoreError where it could not be judged, and then nothing is said."""
        look = seen is not None
        try:
            mine = self.key_read(customer, False, keep=not look)
            why = self.key_left(customer, mine)
        except KeyMissing as exc:
            mine, why = None, exc.args[0]
        if mine is not None and (why is None or not look):
            with self.keys_lock:
                if not look or self.keys_said.get(customer) == seen:
                    self.customer_keys[customer] = mine
        self.key_said(customer, why, who, seen)   # C-7: none - an open one ended, read from the directory
        return why

    def key_left(self, customer, sealer):
        """C-14 (Q-2, Q-4): the word of a customer's sealed fields that its key does not open, or that are held with no
        key (sealer None) - a key finding, each kind counted; None where there is none."""
        left = self.sealed_kinds(customer, sealer)
        return words.counted_why("key unopened" if sealer is not None else "sealed no key", left) if left else None

    def keys_look(self, at):
        """ADR-0029 AK-5, the server's timer's (served_said): each customer whose key this console holds as in trouble
        looked at again as its start looks - those alone, each no oftener than once in KEY_LOOK seconds by the
        timer's own time (at), the one that waited longest first. Each apart, by the timer's deadline, and the whole
        within one such deadline: the customers' passes of this tick wait for the looks that long at most. AM-1: a
        family of their own (apart.LOOK_KINDS) - looks that run late, on a store or a key folder that does not
        answer, keep other looks from beginning (beyond apart.LATE_MOST), and never a customer's pass or a page's
        read; and neither of those, late, keeps a look. One not reached is looked at by a later tick. Nothing is
        written where what is found is what was found before. Those late, cut or not begun are logged as the timer's
        other steps log theirs (AL-4; Timer.apart_run). Returns how many were begun."""
        if self.keys is None or self.sealer is None:
            return 0
        moment, never = seconds(at), float("-inf")
        with self.keys_lock:
            said = dict(self.keys_said)
            looked = self.keys_looked = {   # one of a time to come: the clock was set back
                t: m for t, m in self.keys_looked.items() if m <= moment and (t in said or moment - m < KEY_LOOK)}
            due = sorted((t for t in said if moment - looked.get(t, never) >= KEY_LOOK),
                         key=lambda t: (looked.get(t, never), t))
        if not due:
            return 0
        got = self.apart.each("key", due, lambda t: self.key_look(t, said[t], moment), apart.TIMER_SECONDS,
                              whole=apart.TIMER_SECONDS)
        skipped = 0
        for kind, value in got.values():
            if kind == apart.FAULT:
                LOG.error(words.LOG_TIMER, type(value).__name__)
            elif kind != apart.DONE:
                skipped += 1
        if skipped:
            LOG.error(words.LOG_TIMER_SKIPPED, "key", skipped)
        return sum(1 for kind, _value in got.values() if kind not in (apart.CUT, apart.RUNNING, apart.CROWDED))

    def key_look(self, customer, seen, moment):
        """AK-5: one customer's. Not looked at where it is detached or destroyed, as at a start; and where its store
        does not answer nothing is said, as at a start: its alarm stands."""
        with self.keys_lock:
            self.keys_looked[customer] = moment
        try:
            held = self.store.customer(customer)
            if held is not None and held["state"] not in store.REMOVED:
                self.key_judged(customer, words.SERVER_TIMER, seen)
        except store.StoreError:
            pass

    def sealed_kinds(self, customer, sealer):
        """C-14, D-5: the customer's sealed fields that sealer does not open (all of them where None), counted by
        kind (FIELD_KINDS) - the second factors of every account (F-10, T-3: paged), its output's token, its single
        sign-on's client secret. Numbers alone."""
        counts = {}

        def judged(kind, value):
            if not value:
                return
            if sealer is not None:
                try:
                    sealer.decrypt(value.encode("ascii"))
                    return
                except (InvalidToken, ValueError, UnicodeError):
                    pass
            counts[kind] = counts.get(kind, 0) + 1
        after = None
        while True:   # F-10 (T-3): every account, page by page - never one left unjudged
            listed = self.store.accounts(customer, after=after, limit=store.BATCH)
            for a in listed:
                row = self.store.account(customer, a["name"])
                if row is not None:
                    judged("f", row["factor_key"])
                    judged("f", row["factor_pending"])
            if len(listed) < store.BATCH:
                break
            after = listed[-1]["name"]
        judged("o", (self.store.output(customer) or {}).get("token"))
        judged("s", (self.store.sso(customer) or {}).get("secret"))
        return counts

    def own_findings(self, seat):
        """C-11: the installation's findings never without a reader - where it holds no provider's operator, shown at
        the head of its one organisation's administrators' pages, in words; else none here (the master page).
        ADR-0029 G-2: None where they could not be read - said there too, and once in the journal."""
        if seat is None or seat.tenant is None or seat.operator is not None or seat.role != "administrator":
            return []
        found = self.part_read(lambda: [] if self.store.provider() is not None else (
            self.store.installation_findings(limit=PAGE)), words.LOG_OWN_FINDINGS_UNREAD)
        if found is None:
            return None
        return [Told(words.installation_finding, seat.suffix or "-", words.finding_why(f["why"], store.WHY),
                     Kept(f["first"]), Kept(f["last"]), f["kind"])   # ADR-0025 A-1: its times in the page's zone
                for f in found if f["tenant"] == seat.tenant]

    def key_missing(self, seat):
        """A-9: the words a customer's page says while its key is in trouble, or None. ADR-0029 AM-2: where the
        trouble is its file's (missing, unreadable, another's) and this console holds a key of that customer in
        memory, that it works with that one still, and what is lost if the file is not back. Read from this console's
        memory alone: no store, no file."""
        if seat is None or seat.tenant is None:
            return None
        with self.keys_lock:
            why, held = self.keys_said.get(seat.tenant), seat.tenant in self.customer_keys
        if not why:
            return None
        its_file = "key missing" if why.startswith("sealed no key ") else why   # no file, and no identifier kept
        if held and its_file in KEY_FILE_WHY:
            return words.key_missing_held(words.finding_why(its_file, store.WHY))
        return words.key_missing(words.finding_why(why, store.WHY))

    def token_unopened(self, tenant, sealed):
        """ADR-0029 F-3, G-3, H-1, AB-2: whether the token of a customer's output opens now - by the key the timer
        that sends would open it with (key_seen), for the Outputs page and the Overview's step alike; a read:
        nothing is said, made or kept by it. None where it does; else (why, in words; whether to set the token
        again, on the Outputs page, is what mends it): the server's key not given, or the customer's own key in
        trouble, is mended by whoever runs the server; a token that the key read now does not open is set
        again. AB-4: where no token is held it says so, and never that one cannot be opened; AK-4: and where there is
        no server's key to seal one with, that, and what follows from it, in one sentence of its own."""
        sealer, why = self.sealer, None
        if sealer is not None and self.keys is not None:
            try:
                sealer = self.key_seen(tenant)
                if sealer is None and sealed:   # C-14: none is made while a sealed field is held
                    why = words.counted_why("sealed no key", {"o": 1})
                elif sealer is None:   # no token is held: another sealed field may be, as was found before
                    with self.keys_lock:
                        why = self.keys_said.get(tenant)
            except KeyMissing as exc:
                why = exc.args[0]
        trouble = words.finding_why(why, store.WHY) if why is not None else None
        if not sealed and self.sealer is None:
            return words.STARTED_OUTPUT_KEYLESS_NONE, False
        if not sealed:   # what else must be mended before one can be set is said with it
            more = words.key_missing(trouble) if trouble is not None else None
            return " ".join(filter(None, (words.STARTED_OUTPUT_NO_TOKEN, more))), more is None
        if self.sealer is None:
            return words.STARTED_OUTPUT_KEYLESS, False
        if trouble is not None:
            return words.STARTED_OUTPUT_KEY % trouble, False
        if self.opened_by(sealer, [tenant, output.OWNER], sealed) is not None:
            return None
        return words.STARTED_OUTPUT_TOKEN, True

    def output_private_ok(self, tenant):
        """ADR-0011 A-4: a private network's address is taken in an installation of one organisation; in a
        provider's, only where its operator allowed it for this customer."""
        return self.store.provider() is None or self.store.output_private(tenant)

    def output_token(self, tenant, sealed):
        """ADR-0011 decision 2: an output's token, sealed as a second factor's key is, bound to its tenant: the
        token in plain where the server's key opens it and it is that tenant's; else None."""
        return self.unseal_as([tenant, output.OWNER], sealed)

    def unseal(self, seat, sealed):
        """The key a sealed text holds, where it is the seat's and the server's key opens it; else None."""
        return self.unseal_as(self.sealed_for(seat), sealed)

    def unseal_as(self, owner, sealed):
        """The value sealed for owner. ADR-0023 A-10: where the installation's key folder is given, a customer's field
        is opened by that customer's own key alone - never by the installation's (the split sealed each one again); a
        key in trouble (A-9) reads it as not set. The operators' by the installation's key."""
        if self.sealer is None or not sealed:
            return None
        sealer = self.sealer
        if self.keys is not None and isinstance(owner[0], str) and store.TENANT_ID.match(owner[0]):
            try:
                sealer = self.customer_sealer(owner[0])
            except KeyMissing:
                return None
            if sealer is None:   # no key made for it: nothing of it was sealed by one
                return None
        return self.opened_by(sealer, owner, sealed)

    @staticmethod
    def opened_by(sealer, owner, sealed):
        """The value sealed for owner, where sealer opens it and it is that owner's; else None."""
        try:
            said = json.loads(sealer.decrypt(sealed.encode("ascii")).decode("utf-8"))
        except (InvalidToken, ValueError, UnicodeError):
            return None
        if isinstance(said, list) and len(said) == 2 and said[0] == owner:
            return said[1]
        return None

    def cannot_open(self, seat, me, code):
        """ADR-0008 C-1: a code of a key the server's own key does not open - said as what it is, never as a code
        not right (a spare code needs no key, and is taken as before)."""
        code = code.strip().replace(" ", "").lower()
        return (self.sealer is not None and me is not None and me["factor_key"] is not None
                and CODE.match(code) is not None and self.unseal(seat, me["factor_key"]) is None)

    def say_unopened(self, seat, at):
        """C-1: a line of its own in the record - the organisation's, or the installation's - and in the log."""
        LOG.error("a second factor could not be checked: the server's key does not open its key")
        if seat.operator is not None:
            self.store.installation_record_add(seat.account, words.RECORD_FACTOR_UNOPENED, at)
        else:
            self.store.record_add(seat.tenant, seat.account, words.RECORD_FACTOR_UNOPENED, at)

    def keys_unopened(self):
        """C-1 (rule 4): whether the store holds second factors' keys and the server's key opens none of them - read
        once, at the console's start: the operators', then customer by customer through each one's own calls."""
        if self.sealer is None:
            return False
        held = 0
        for o in self.store.operators(limit=store.BATCH):
            row = self.store.operator(o["name"]) if o["factor"] else None
            if row is not None and row["factor_key"]:
                held += 1
                if self.unseal_as([store.PROVIDER_SUFFIX, o["name"]], row["factor_key"]) is not None:
                    return False
        for entry in self.store.directory(limit=store.BATCH):
            customer = entry["tenant"]
            try:
                accounts = self.store.accounts(customer, limit=store.BATCH)
                for a in accounts:
                    row = self.store.account(customer, a["name"])
                    if row is not None and row["factor_key"]:
                        held += 1
                        if self.unseal_as([customer, a["name"]], row["factor_key"]) is not None:
                            return False
            except store.NotServed:   # ADR-0023 decision 4: a customer not served is said apart (served_said)
                continue
        return held > 0

    def customer_unread(self, customer, got, seconds_):
        """ADR-0023 decision 6: the words of a customer's row whose reads did not end well - not reached in its time,
        not served, busy, or not read - or None where they did."""
        kind, value = got
        if kind == apart.DONE:
            return None
        if kind == apart.LATE:
            return words.customer_not_reached(seconds_)
        if kind in (apart.CUT, apart.CUT_BEGUN):   # K-8 q-1: the bound on the whole page fell - its own row says so
            return words.customer_cut(apart.WHOLE_SECONDS, kind == apart.CUT_BEGUN)
        if kind == apart.RUNNING:   # C-6
            return words.CUSTOMER_RUNNING
        if kind == apart.CROWDED:
            return words.CUSTOMER_CROWDED
        if isinstance(value, store.NotServed):
            return words.customer_not_served(self.store.served(customer) or words.NOT_SERVED_UNSAID)
        if isinstance(value, store.Busy):
            return words.CUSTOMER_BUSY
        LOG.error(words.LOG_CUSTOMER_UNREAD, type(value).__name__)
        return words.REPORT_CUSTOMER_UNREAD

    def served_said(self, at):
        """ADR-0023 decision 4 and Amendment A-3: every change into "not served" and every "served again" since the
        last - at the console's start and at each timer's pass - kept by the store in the directory (its state; a
        finding of the installation with an alarm, opened or ended) and said here: a line of the installation's record
        each (its suffix and why), and a line of the log that names no customer (rule 11). Returns how many.
        ADR-0029 AK-5: and then, on this same clock, the keys held as in trouble are looked at again (keys_look)."""
        said = self.store.changes(at)
        for kind, _tenant, suffix, why, _first in said:
            if kind == "not served":
                self.store.installation_record_add(words.SERVER_START, words.record_not_served(
                    suffix, store.WHY.get(why, why)), at)
            else:
                self.store.installation_record_add(words.SERVER_START, words.record_served_again(suffix), at)
        for kind, log in (("not served", words.LOG_NOT_SERVED), ("served again", words.LOG_SERVED_AGAIN)):
            count = sum(1 for k, *_rest in said if k == kind)
            if count:
                LOG.error(log, count)
        self.keys_look(at)
        return len(said)

    async def busy_page(self, request, exc):
        """ADR-0023 A-4: busy - no connection of the customer's store came within its wait: 503, its number, and
        (ADR-0029 I-4) the words of a busy store, not of one that is not served."""
        seat = await run_in_threadpool(self.entered_seat, request)
        return self.render("error.html", 503, code=503, seat=seat, said=words.STORE_BUSY)

    async def key_missing_page(self, request, exc):
        """A-9: an act that would seal a field of a customer whose key is in trouble: refused in words, never a fault."""
        seat = await run_in_threadpool(self.entered_seat, request)
        return self.render("error.html", 503, code=503, seat=seat, said=words.key_missing(words.finding_why(
            exc.args[0] if exc.args else "", {"": words.KEY_MISSING_SAID}) if exc.args else words.KEY_MISSING_SAID))

    async def not_served_page(self, request, exc):
        """ADR-0023 decision 4: a page of a customer whose store is not served - its number and words alone."""
        seat = await run_in_threadpool(self.entered_seat, request)
        return self.render("error.html", 503, code=503, seat=seat)

    def first_run(self):
        """Whether the installation's first run is still open (A-2); once closed it stays closed here. ADR-0024 E-1: an
        open one whose customer is found to hold an account is closed there and then, and said - it leads no sign-in to
        the first run, whether or not its closing was taken now (it is then tried again; said once for each kind). F-1:
        open is what a code can still take, at this moment. F-2: where the look itself failed it stays open, and the
        journal says that whether an account stands is not known (once for each kind)."""
        if self.closed:
            return False
        at = now()
        if self.store.first_run_open(at=at):
            got = self.store.first_run_stood(at, CODE_STOOD)
            if got is None:
                return True
            closed, kind = got
            if closed:
                LOG.warning(words.LOG_CODES_CLOSED, 1)
            if kind is not None:
                line = words.LOG_CODE_NOT_LOOKED if closed is None else words.LOG_CODE_NOT_CLOSED
                with self.codes_unclosed_lock:
                    said = (line, kind) in self.codes_unclosed
                    self.codes_unclosed.add((line, kind))
                if not said:
                    LOG.error(line, kind)
                return closed is None
        self.closed = True
        return False

    def check_post(self, request, form, value):
        """A request that changes anything is taken only from the console's own pages: its Origin and its
        Sec-Fetch-Site, where sent, are this site's (the --origin's, behind a proxy), and its form carries the
        value given with the page (its session's, or before a session its own cookie's). Else 403."""
        origin, site = request.headers.get("origin"), request.headers.get("sec-fetch-site")
        own = self.origin or request.url.scheme + "://" + request.url.netloc
        if (origin is not None and origin != own) or (site is not None and site != "same-origin") or not same(
                field(form, "form", 128), value):
            raise HTTPException(403)

    def continue_counted(self, request):
        """ADR-0023 A-5 (B-3): "continue" counted by its source, by a count of its own kind - apart from the sign-in's,
        so that an ordinary sign-in is not counted twice - and with the start's bound (judge_at); the wait it asks."""
        at = now()
        t = seconds(at)
        source = self.source(request)
        try:
            waits = self.store.attempt(CONTINUE_SOURCE + source, CONTINUE_SIDE, source, at,
                                       written(t - SOURCE_WAIT_MOST), continue_judge(t))
        except store.Conflict:
            return 1
        return max(waits.values())

    def continue_passed(self, request):
        """A-5: a sign-in that passed forgets its source's count of "continue", as the sign-in's own is forgotten."""
        source = self.source(request)
        self.store.attempt_passed(CONTINUE_SOURCE + source, CONTINUE_SIDE, source)

    def counted(self, request, organisation, name):
        """B-1: an attempt counted by the store before its password is looked at; the wait it asks, in seconds."""
        at = now()
        t = seconds(at)
        try:
            waits = self.store.attempt(self.source(request), organisation, name, at, written(t - SOURCE_WAIT_MOST),
                                       judge_at(t))
        except store.Conflict:
            return 1
        return max(waits.values())

    # making pages

    def render(self, name, status=200, zone_shown=None, **values):
        """A page made in the zone its request read (ADR-0025 decision 3): UTC where it has none - no seat, a fault."""
        with shown_in(**(zone_shown or SHOWN_UTC)):
            page = self.pages.get_template(name).render(w=words, **values)
        return HTMLResponse(page, status_code=status)

    PROVIDER_PLACES = ("provider", "provider-record", "provider-reports")   # ADR-0025 A-2: the provider's own pages

    def provider_s(self, seat, place):
        """Whether a page is the provider's own and not a customer's (ADR-0025 A-2; ADR-0029 A-5): a page of an
        operator entered nowhere, and the provider's own pages whoever is seated."""
        return seat.tenant is None or place in self.PROVIDER_PLACES or (
            place == "installation" and seat.operator is not None)

    def zone_of(self, seat, place):
        """ADR-0025 decision 3, made exact by Amendment A-2: the zone is the page's, not the seat's alone - {tz, zone,
        provider, unread}, read once, where the page is made. The provider's own time on the provider's own pages - its
        page of customers, its record, its reports' pages, the installation's page where a provider is (its operators'
        alone: whose()) - whoever is seated, an operator entered into a customer too, and on a page of an operator
        entered nowhere; every other page of a seat with a tenant in that tenant's own zone, read from that tenant
        alone (rule 11). A zone that cannot be read, or is not known to this server, is UTC, said on the page and once
        for each kind of failure in the journal (A-4, rule 4), never a zone guessed."""
        provider = self.provider_s(seat, place)
        try:
            held = self.store.provider_time() if provider else self.store.tenant_time(seat.tenant)
            return {"tz": report.tz_of(held["zone"]), "zone": held["zone"], "provider": provider, "unread": False}
        except Exception as exc:   # whatever failed, the page is shown in UTC and says so; nothing of it is said back
            self.zone_unread_said(type(exc).__name__)
            return dict(SHOWN_UTC, provider=provider, unread=True)

    def zone_unread_said(self, kind):
        """A-4 (S-5): a zone that could not be read, in the journal: one line for each kind of failure for the life of
        the console, naming no customer and holding nothing of the failure but its kind."""
        with self.zones_unread_lock:
            if kind in self.zones_unread:
                return
            self.zones_unread.add(kind)
        LOG.error(words.LOG_ZONE_UNREAD, kind)

    def part_read(self, read, log, *part, stop=()):
        """ADR-0029 A-5, D-2: what read() gives, or None where it failed, whatever failed: the page stands and
        says so in that part's own place - never nothing and never nought - and the journal says it once for
        each part and kind of failure, naming no customer; nothing of the failure is said back. stop: the
        failures that end the page instead (the Overview's: a busy store)."""
        try:
            return read()
        except stop:
            raise
        except Exception as exc:
            self.part_unread(exc, log, *part)
            return None

    def part_unread(self, exc, log, *part):
        """The journal's line of a part of a page not read, once for each part and kind of failure."""
        said = (log,) + part + (type(exc).__name__,)
        with self.strips_unread_lock:
            known, self.strips_unread = said in self.strips_unread, self.strips_unread | {said}
        if not known:
            LOG.error(*said)

    def strip(self, seat, given=None):
        """ADR-0029 A-5, D-8, E-4, E-6: the strip of a customer's page - how many alarms stand among its newest
        alerts, by a count alone, and how many of its endpoints are silent, how many of their records broken and
        how many are heard, by the read the Fleet makes - each bound to the seat's tenant alone (rule 11), and
        read once for a page: given holds what the page read itself (alerts, alerts_page(), whose alarms are
        counted here to the same number; alarms; None there: it failed, and was said). An item for each: {to,
        state, mark, count, said}, its count None where it could not be read."""
        given = given or {}
        if "alerts" in given:
            count = alarms_among(given["alerts"]) if given["alerts"] is not None else None
        else:
            count = self.part_read(lambda: self.store.alarms_count(seat.tenant, newest=PAGE),
                                   words.LOG_STRIP_ALERTS_UNREAD)
        alarms = given["alarms"] if "alarms" in given else self.part_read(
            lambda: self.store.alarms(seat.tenant, now()), words.LOG_STRIP_UNREAD)
        items = [{"to": findings_at(ALARMS), "state": "alarm", "count": count,   # O-9: the list it counts
                  "said": words.STRIP_ALERTS_UNREAD if count is None else words.strip_alarms(count)}]
        if alarms is None:
            items.append({"to": "/fleet", "state": "silent", "count": None, "said": words.STRIP_UNREAD})
        else:   # the store holds an endpoint from its enrolment, a hearing: none is never heard (B-1)
            items += [{"to": listed_at(state), "state": state, "count": n, "said": words.strip_said(state, n)}
                      for state, n in (("silent", alarms["silent"]), ("break", alarms["broken"]),
                                       ("active", alarms["endpoints"] - alarms["silent"]))]
        return [dict(i, mark="unseen" if i["count"] is None else words.MARKS[i["state"]]) for i in items]

    def page(self, name, seat, place, status=200, **values):
        values.setdefault("message", None)
        values.setdefault("tone", "calm")
        values.setdefault("unopened", self.unopened and place in ("provider", "accounts"))   # C-1
        values.setdefault("key_missing", self.key_missing(seat) if place in KEY_PLACES else None)   # A-9
        values.setdefault("own_findings", self.own_findings(seat))   # C-11
        # ADR-0029 A-5: a customer's pages; C-1: none, and nothing read, for a person who must still turn a
        # second factor on (must: the page's own word, read again after its act) - "nothing else first"
        held = values.get("must", seat.required and not seat.factor)
        values["strip"] = None if held or self.provider_s(seat, place) else (
            self.strip(seat, values))
        page_word = FRESH_OF_PLACE.get(place)   # ADR-0022 A-14: each guarded act of the page, its own mark
        values.setdefault("fresh", ["%s.%s" % (page_word, a) for a in FRESH_PAGE_ACTS[page_word]] if page_word else None)
        return self.render(name, status, zone_shown=self.zone_of(seat, place), seat=seat, place=place,
                           title=words.TITLES[place], at=now(), **values)

    def door(self, request, name, place, status=200, **values):
        """A page before a session: it carries a value of its own against forged posts, in its form and in a
        cookie (A-3)."""
        value = request.cookies.get(self.cookie_name(request, FORM_COOKIE), "")
        value = value if TOKEN.match(value) else secrets.token_urlsafe(FORM_BYTES)
        values.setdefault("message", None)
        values.setdefault("tone", "calm")
        if name in ("sign_in.html", "sign_in_local.html") and "plain" not in values:
            values["plain"] = self.plain()   # A-6: a suffix spoken of only where there is one to speak of
        response = self.render(name, status, form=value, title=words.TITLES[place], **values)
        self.set_cookie(request, response, FORM_COOKIE, value)
        return response

    async def error(self, request, exc):
        seat = await run_in_threadpool(self.entered_seat, request)
        return self.render("error.html", exc.status_code, code=exc.status_code, seat=seat)

    async def fault(self, request, exc):
        seat = await run_in_threadpool(self.entered_seat, request)
        return self.render("error.html", 500, code=500, seat=seat)

    def entered_seat(self, request):
        """ADR-0008 B-6: a page that refuses or fails says that the operator is entered, as every other page does:
        the seat where an operator is entered into a customer, else None. A fault in reading it shows no seat."""
        if request.url.path.startswith("/api/"):
            return None
        try:
            seat = self.bind(request, touch=False)   # C-5: read alone, nothing written
        except Exception:   # the page of a fault is shown whatever failed; it says nothing of it
            return None
        return seat if seat is not None and seat.operator and seat.tenant else None

    async def stylesheet(self, request):
        return Response(self.css, media_type="text/css; charset=utf-8")

    # before a session

    def home(self, request, form):
        return redirect("/first-run" if self.first_run() else LANDING)   # ADR-0029 E-2

    def first_run_page(self, request, form):
        """The installation's first run (ADR-0003 decision 3), and ADR-0008's: the page takes any open one-time
        code - the installation's own, a customer's first administrator's (seven days, A-6), the provider's first
        operator's, a new operator's (A-2) - and makes the account it is for. It answers the same in every
        installation, whether a code is open or not, and a code not good gets the one answer (A-6). ADR-0024 D-1: a
        making whose write was not answered is not that: it is said as not known, and that signing in shows it. E-2:
        nor is a store that failed, was busy or was not served when a right code was given - the store's failure -,
        nor an account that stands already, nor an operator's name held; and nothing after a making can fail it. E-2's
        one exception (F-8): the code of a customer detached or destroyed is no code. F-2: that no account was made is
        said only where one was looked for and none stood. F-9: a directory that fails before the code is judged - at
        its count, or at its reading - is answered in words that say nothing of the code."""
        if request.method == "GET":
            return self.first_run_door(request)
        self.check_post(request, form, request.cookies.get(self.cookie_name(request, FORM_COOKIE)))
        code, admin = field(form, "code").strip(), field(form, "name", store.NAME)
        password, again = field(form, "password"), field(form, "again")
        digest_ = store.digest_of(code)
        tenant, dot, secret = code.partition(".")   # ADR-0023 decision 2: a first administrator's code is TENANT.CODE,
        tenant = tenant if dot and store.TENANT_ID.match(tenant) else None   # found from its tenant first
        try:
            wait = self.counted(request, FIRST_RUN_ORGANISATION, admin)
            if wait:
                return self.first_run_door(request, 429, message=words.sign_in_wait(wait), tone="alarm")
            at = now()
            kind = self.first_run_kind(digest_, secret, tenant, at)
        except store.StoreError as exc:   # F-9: not judged, nothing made; the status such a failure had
            LOG.error(words.LOG_FIRST_RUN_NOT_JUDGED, type(exc).__name__)
            return self.first_run_door(request, 500, message=words.FIRST_RUN_NOT_JUDGED, tone="alarm")
        if kind is None:
            return self.first_run_door(request, 403, message=words.FIRST_RUN_REFUSED, tone="alarm")
        problem = account_name_problem(admin) or (words.NAME_WRONG if kind != "account" and len(admin.encode(
            "utf-8")) > OPERATOR_NAME_MOST else None) or password_problem(password, again)
        if problem:
            return self.first_run_door(request, 400, message=problem, tone="alarm")
        salt = secrets.token_hex(SALT_BYTES)
        digest = password_digest(password, salt)
        made = {}
        try:
            plain = self.plain()   # E-2: read before the making: what the answer is made of needs no read after it
            if kind == "first operator":   # D-1: each making, its code's closing and its line are one write
                self.store.provider_take(digest_, admin, kdf(), salt, digest, at,
                                         line=(words.operator_who(admin), words.record_first_operator(admin)))
                signs = words.operator_who(admin)
            elif kind == "operator":
                self.store.operator_code_take(digest_, admin, kdf(), salt, digest, at, line=(
                    words.operator_who(admin), lambda maker: words.record_operator_made(admin, maker)))
                signs = words.operator_who(admin)
            else:
                made = self.store.first_run_take(store.digest_of(secret), admin, kdf(), salt, digest, at,
                                                 (admin, words.RECORD_FIRST_RUN), tenant=tenant, stood=CODE_STOOD,
                                                 gave=CODE_GAVE)
                signs = admin if plain else "%s@%s" % (admin, made["suffix"])
        except store.StoreError as exc:
            if exc.closed:   # E-1: its code closed because an account stood, and said
                LOG.warning(words.LOG_CODES_CLOSED, 1)
            if kind != "account" and not exc.unsure:   # F-2: an operator and its code's closing are one write: the code
                try:                                   # open still says that none was made with it
                    exc.none = self.first_run_kind(digest_, secret, tenant, at) == kind
                except store.StoreError:
                    pass
            status, said = self.first_run_refused(exc)
            return self.first_run_door(request, status, tone="alarm", message=said)
        if made.get("open") is not None:   # E-1: its code left open: the console closes it (first_run, the timer)
            LOG.error(words.LOG_CODE_LEFT_OPEN, made["open"])
        if made.get("unsaid") is not None:   # F-7: closed between by the console, its giving's own line not written
            LOG.error(words.LOG_CODE_GAVE_UNSAID, made["unsaid"])
        try:   # E-2: guarded as a sign-in's: a count that cannot be passed refuses nothing, and is said
            self.store.attempt_passed(self.source(request), FIRST_RUN_ORGANISATION, admin)
        except Exception as exc:
            LOG.error(words.LOG_FIRST_RUN_COUNTS_NOT_PASSED, type(exc).__name__)
        done = words.first_run_done(signs)   # ADR-0029 I-1: an administrator's sign-in lands on the Overview
        return self.door(request, "sign_in.html", "sign-in", plain=plain, message=(
            "%s %s" % (done, words.FIRST_RUN_NEXT) if kind == "account" else done))

    def first_run_door(self, request, status=200, **values):
        """The first run's page (ADR-0029 I-1), the same words whatever is open: what a password must hold said
        before it is typed, in the words a refusal says it."""
        return self.door(request, "first_run.html", "first-run", status,
                         password_says=words.password_short(PASSWORD_LEAST), least=PASSWORD_LEAST, **values)

    def first_run_kind(self, digest_, secret, tenant, at):
        """What an open one-time code is for - "account", "first operator", "operator" - or None: no such code."""
        if tenant is not None and self.store.first_run_open(store.digest_of(secret), at, tenant=tenant):
            return "account"
        if (self.store.provider(digest_) or {}).get("same"):
            return "first operator"
        return "operator" if self.store.operator_code_open(digest_, at) else None

    @staticmethod
    def first_run_refused(exc):
        """ADR-0024 D-1, E-2: (the status, the words) of a making the store did not answer as done. The one refusal is
        of a code no first run is open with, alone; a failure of the store is a line of the journal by its kind, and
        (F-2) says that no account was made only where one was looked for and none stood."""
        if isinstance(exc, store.NotOpen):
            return 403, words.FIRST_RUN_REFUSED
        if isinstance(exc, store.Stands):
            return 403, words.FIRST_RUN_STANDS
        if isinstance(exc, store.NameHeld):
            return 403, words.FIRST_RUN_NAME_HELD
        LOG.error(words.LOG_FIRST_RUN_FAILED, type(exc).__name__)   # its status as it was (ADR-0023 C-3: never a 503)
        if exc.unsure:
            return 500, words.FIRST_RUN_NOT_KNOWN
        return 403, words.FIRST_RUN_STORE_FAILED if exc.none else words.FIRST_RUN_NOT_LOOKED

    def sign_in(self, request, form):
        """ADR-0022 decision 5: the name first, in every installation, so that the page's shape says nothing of any
        organisation's setting. Continue reads the suffix alone (tenant_signing) and whether that organisation's
        single sign-on is on (sso_lead) - the same two reads whatever is found, and no account. Where it is on (and the
        console has its https address), the person is led to its provider by a page of the console's own; otherwise
        - a suffix not known, one without single sign-on, or the operators' own - to the password page, the name
        carried in its form. No outbound call is made here."""
        if self.first_run():
            return redirect("/first-run")
        if request.method == "GET":
            return self.door(request, "sign_in.html", "sign-in")
        self.check_post(request, form, request.cookies.get(self.cookie_name(request, FORM_COOKIE)))
        typed = field(form, "name", store.NAME + store.WORD).strip()
        wait = self.continue_counted(request)   # ADR-0023 A-5: counted by its source, before anything is read
        if wait:
            return self.door(request, "sign_in.html", "sign-in", 429, message=words.sign_in_wait(wait), tone="alarm")
        _name, suffix = signed_name(typed)
        tenant = self.store.tenant_signing(suffix) or store.NO_TENANT
        if self.store.served(tenant) is not None:   # ADR-0023 A-6: a customer not served answered as one not known
            tenant = store.NO_TENANT
        try:
            lead = self.store.sso_lead(tenant)
        except (store.NotServed, store.Busy):   # A-6: as any refusal - the password page, which refuses alike
            tenant = store.NO_TENANT
            lead = self.store.sso_lead(tenant)
        if lead is not None and suffix != store.PROVIDER_SUFFIX and self.sso_origin() is not None:
            start = "/sign-in/oidc/start?" + urllib.parse.urlencode({"name": typed})
            return self.door(request, "sign_in_lead.html", "sign-in-lead", start=start, address=lead)
        return self.door(request, "sign_in_local.html", "sign-in-local", typed=typed)

    def sign_in_local(self, request, form):
        """ADR-0008 decisions 1 and 2: name@suffix, or the bare name where one organisation is alone, and the
        password; nothing else. A suffix not known, a name not known and a password not right: one answer, by the
        same calls - tenant_signing, attempt, then account (operator, for the provider's suffix) - and one digest.
        A-3: counted under the tenant's own id (or the provider) and the name, whichever way the name was typed.
        ADR-0022 decision 11: the same page in every installation and for every suffix; while an organisation's
        single sign-on is on, only its break-glass administrators sign in here - each such sign-in a line of the
        record and a finding with an alarm - and every other password of it is refused with the one answer (kept,
        not cleared). The way and the setting are read for every attempt alike."""
        if self.first_run():
            return redirect("/first-run")
        if request.method == "GET":
            return self.door(request, "sign_in_local.html", "sign-in-local", typed="")
        self.check_post(request, form, request.cookies.get(self.cookie_name(request, FORM_COOKIE)))
        typed, password = field(form, "name", store.NAME + store.WORD).strip(), field(form, "password")
        name, suffix = signed_name(typed)
        tenant = self.store.tenant_signing(suffix) or store.NO_TENANT
        operator = suffix == store.PROVIDER_SUFFIX
        side = store.PROVIDER_SUFFIX if operator else tenant
        wait = self.counted(request, side, name)
        if wait:
            return self.door(request, "sign_in_local.html", "sign-in-local", 429, message=words.sign_in_wait(wait),
                             tone="alarm", typed=typed)
        digested = []
        try:
            return self.signed_local(request, typed, password, name, tenant, operator, side, digested)
        except (store.NotServed, store.Busy):   # ADR-0023 B-2 Q-4: a store turning not served or busy while it is
            if not digested:                    # answered - the one refusal, at the one cost, never a 503
                password_digest(password[:PASSWORD_MOST], DUMMY_SALT, kdf())
            return self.door(request, "sign_in_local.html", "sign-in-local", 403, message=words.SIGN_IN_REFUSED,
                             tone="alarm", typed=typed)

    def signed_local(self, request, typed, password, name, tenant, operator, side, digested):
        """sign_in_local's reads and writes after its count (ADR-0008 decisions 1 and 2, ADR-0022 decision 11)."""
        if name_problem(name) is not None:
            account = None
        elif operator:
            account = self.store.operator(name)
        else:
            account = self.store.account(tenant, name)
        on = self.store.sso_lead(tenant) is not None   # ADR-0022 decision 11: read alike for every attempt
        glass = self.store.account_break_glass(tenant, name)   # A-2: the store's one test, one read whatever is found
        salt, kind = (account["salt"], account["kdf"]) if account else (DUMMY_SALT, kdf())
        digest = password_digest(password[:PASSWORD_MOST], salt, kind)
        digested.append(True)
        if account is None or len(password) > PASSWORD_MOST or not same(digest, account["digest"]):
            return self.door(request, "sign_in_local.html", "sign-in-local", 403, message=words.SIGN_IN_REFUSED,
                             tone="alarm", typed=typed)
        if not operator and on and not glass:   # decision 11, A-3: the one answer at the one cost - no line of its own
            return self.door(request, "sign_in_local.html", "sign-in-local", 403, message=words.SIGN_IN_REFUSED,
                             tone="alarm", typed=typed)
        at = now()
        t = seconds(at)
        pending = account["factor_key"] is not None or (on and not operator)   # A-2: never whole before the code
        secret, value = secrets.token_urlsafe(SESSION_BYTES), secrets.token_urlsafe(FORM_BYTES)
        # ADR-0024 D-6: the answer is made before the write it answers, as C-2 rules
        response = redirect("/sign-in/code" if pending else "/provider" if operator else LANDING)
        self.set_cookie(request, response, SESSION_COOKIE, "%s.%s" % (
            store.PROVIDER_SUFFIX if operator else tenant, secret))
        self.end_cookie(request, response, FORM_COOKIE)
        # D-6: the sign-in's line (once its code is given, where one is asked), and a break-glass sign-in's line and
        # alarm while single sign-on is on (ADR-0022 decision 11), are of the session's own write
        if operator:
            try:   # ADR-0024 B-2: an operator's as an account's - the digest it checked read again in the write
                self.store.operator_session_add(store.digest_of(secret), name, value, at, written(t - SESSION_IDLE),
                                                written(t - SESSION_MOST), pending=pending, checked=account["digest"],
                                                line=None if pending else (words.operator_who(name),
                                                                           words.RECORD_SIGNED_IN))
            except store.Unknown:   # removed (and made again), or its second factor turned on, since the check
                return self.door(request, "sign_in_local.html", "sign-in-local", 403,
                                 message=words.SIGN_IN_REFUSED, tone="alarm", typed=typed)
        else:
            try:   # ADR-0024 A-6, B-3: made only where the digest checked is still the one held, and its way of signing
                self.store.session_add(   # in still allowed to it, read under the lock
                    tenant, store.digest_of(secret), name, value, at, written(t - SESSION_IDLE),
                    written(t - SESSION_MOST), pending=pending, checked=account["digest"],
                    line=None if pending else (name, words.RECORD_SIGNED_IN), glass=words.sso_local_alarm(name))
            except store.Unknown:   # the password changed, or the account removed (and made again), since the check:
                return self.door(request, "sign_in_local.html", "sign-in-local", 403,   # the one answer; nothing
                                 message=words.SIGN_IN_REFUSED, tone="alarm", typed=typed)   # passed, nothing said
        self.earlier_ended(request, at, words.LOG_SIGN_IN_EARLIER_NOT_ENDED)   # E-4: after the session's own write
        try:   # A-6: passed once its session is made; D-6: a count that cannot be passed refuses nothing, and is said
            self.store.attempt_passed(self.source(request), side, name)
            self.continue_passed(request)
        except Exception as exc:
            LOG.error(words.LOG_SIGN_IN_COUNTS_NOT_PASSED, type(exc).__name__)
        return response

    DAY = 24 * 3600   # ADR-0022 decision 4: the provider's discovery fetched again once a day

    def sso_tick(self, tenant, at):
        """ADR-0022 decisions 4 and 19, the server's timer's, for one organisation: its starts past ten minutes and
        its marks past their end swept; and where its single sign-on is on, once a day, its provider's discovery
        fetched again in a thread of its own (a silent provider slows no tick and no other organisation)."""
        self.store.sso_swept(tenant, at)
        held = self.store.sso(tenant)
        if held is None or not held["enabled"]:
            return False
        moment = seconds(at)   # the server's one clock (now(), passed in by the tick)
        with self.sso_daily_lock:
            last = self.sso_daily.get(tenant)
            if last is None and held["checked"] is not None:
                last = seconds(held["checked"])
            if last is not None and 0 <= moment - last < self.DAY:
                self.sso_daily.setdefault(tenant, last)
                return False
            self.sso_daily[tenant] = moment
        thread = threading.Thread(target=self.sso_daily_fetch, args=(tenant, held), name="raqib2-sso-daily",
                                  daemon=True)
        thread.start()
        return thread

    def sso_daily_fetch(self, tenant, held):
        """Decision 4: an address that changed is not taken - the confirmed ones serve on - and a finding with an
        alarm says so (sso_checked), until an administrator confirms the new ones with the secret again. A fetch
        that fails is said in the log by its kind alone."""
        try:
            try:
                found = self.sso_road.discover(tenant, held["issuer"], held["trust"], self.sso_private_ok(tenant))
            except sso.SettingRefused as exc:
                self.store.sso_checked(tenant, now(), words.sso_differs([exc.args[0]]))
                return
            except sso.CallFailed as exc:   # A-11 (rule 4): a line of its record; two in a row a finding, once
                self.store.sso_check_failed(tenant, now(), words.sso_fetch_failed_line(exc.words()),
                                            words.sso_check_alarm(store.SSO_CHECK_ALARM))
                return
            changes = ["%s %s" % (word, found[key]) for key, word in (
                ("authorization", "the authorization address"), ("token", "the token address"),
                ("keys", "the keys address"), ("auth", "the client's authentication")) if found[key] != held[key]]
            if bool(found["iss_sent"]) != bool(held["iss_sent"]):
                changes.append("iss %s" % ("sent" if found["iss_sent"] else "not sent"))
            self.store.sso_checked(tenant, now(), words.sso_differs(changes) if changes else None)
        except Exception as exc:   # the timer goes on; a fault by its kind alone, never an organisation's data
            LOG.error(words.LOG_SSO_DAILY, exc.kind if isinstance(exc, sso.CallFailed) else type(exc).__name__)

    # ADR-0022: single sign-on - the road there and back (decisions 5, 6, 9, 12 to 15, 19)

    def sso_origin(self):
        """Decision 6: the console's one https address, from its origin (--origin, or the installation's address that
        a start composed into it) - never a request's Host; None without one: no single sign-on."""
        return self.origin if isinstance(self.origin, str) and self.origin.startswith("https://") else None

    def sso_private_ok(self, tenant):
        """Decision 7: a private network's address for the provider - in an installation of one organisation, or by
        the provider's operator's allowance for this customer (SSO_PRIVATE), off by default."""
        return self.store.provider() is None or self.store.sso_private(tenant)

    def sso_secret(self, tenant, sealed):
        """Decision 3: the client secret, sealed as an output's token is, bound to its tenant; None where the server's
        key does not open it."""
        return self.unseal_as([tenant, SSO_OWNER], sealed)

    def binding_set(self, response, tenant, row, verifier):
        """Decision 6: the binding cookie - SameSite=Lax (sent on the provider's navigation back), HttpOnly, Secure,
        path /sign-in/oidc, ten minutes - holding the pending row's value and the PKCE verifier alone. Amendment A-7:
        sealed by the server's own key (Fernet: the library's authenticated encryption), read before the store is."""
        sealed = self.sealer.encrypt(json.dumps([tenant, row, verifier]).encode("ascii")).decode("ascii")
        response.set_cookie(BINDING_COOKIE, sealed, max_age=BINDING_SECONDS, path=BINDING_PATH, secure=True,
                            httponly=True, samesite="lax")

    def binding_read(self, request):
        """A-7: the binding cookie's (tenant, row, verifier) where the server's own seal opens it within its ten
        minutes; else None - and nothing of the store read or written."""
        raw = request.cookies.get(BINDING_COOKIE, "")
        if self.sealer is None or not raw or len(raw) > 1024:
            return None
        try:
            got = json.loads(self.sealer.decrypt(raw.encode("ascii"), ttl=BINDING_SECONDS).decode("ascii"))
        except (InvalidToken, ValueError, UnicodeError):
            return None
        if not isinstance(got, list) or len(got) != 3 or not all(isinstance(x, str) for x in got):
            return None
        tenant, row, verifier = got
        if not store.TENANT_ID.match(tenant) or not TOKEN.match(row) or not TOKEN.match(verifier):
            return None
        return tenant, row, verifier

    def binding_end(self, response):
        response.delete_cookie(BINDING_COOKIE, path=BINDING_PATH, secure=True, httponly=True, samesite="lax")

    def oidc_refused(self, request, said=None, status=403):
        """Decision 6: the one answer of the road (or fixed words chosen by the console), its binding cookie ended."""
        response = self.door(request, "sign_in_back.html", "sign-in-refused", status, message=said or (
            words.SSO_ROAD_REFUSED), tone="alarm", next=None)
        self.binding_end(response)
        return response

    def oidc_start(self, request, form):
        """Decisions 5, 6, 15, 19: the start, reached by a link or a refresh of the console's own page, never a posted
        form - counted by source and by the name typed, as a sign-in is; it reads the store alone (no outbound call):
        a pending row of digests, bounded per organisation, and the binding cookie; then the browser is sent to the
        authorization address confirmed, with state, nonce and the PKCE challenge (S256), response_mode=query. A
        fresh sign-in (decision 15) is a session's that came by the provider, for one act's page, with prompt=login
        and max_age=0."""
        if self.first_run():
            return redirect("/first-run")
        at = now()
        fresh = request.query_params.get("fresh")
        if fresh is not None:
            seat = self.bind(request)
            if seat is None or seat.operator is not None or not seat.provider or fresh not in FRESH_ACTS:
                return self.oidc_refused(request)
            tenant, counted_name, session = seat.tenant, seat.account, seat.digest
        else:
            typed = request.query_params.get("name", "")[:store.NAME + store.WORD].strip()
            _name, suffix = signed_name(typed)
            tenant = self.store.tenant_signing(suffix)   # A-5: the same reads whatever the suffix
            tenant = tenant if tenant is not None and suffix != store.PROVIDER_SUFFIX else store.NO_TENANT
            counted_name, session = typed, None
        wait = self.counted(request, tenant, counted_name)
        if wait:
            return self.oidc_refused(request, words.sign_in_wait(wait), 429)
        try:
            setting = self.store.sso(tenant)   # A-5: read for every suffix - one not held answers None by the same read
        except (store.NotServed, store.Busy):   # ADR-0023 C-3: answered as a suffix not held is, by the same read
            tenant = store.NO_TENANT
            setting = self.store.sso(tenant)
        origin = self.sso_origin()
        if setting is None or not setting["enabled"] or origin is None or self.sealer is None:
            return self.oidc_refused(request)
        state, nonce, row, verifier = (sso.random_value() for _ in range(4))
        try:
            self.store.sso_pending_add(tenant, store.digest_of(row), "fresh" if fresh else "sign-in",
                                       store.digest_of(state), store.digest_of(nonce), at, act=fresh, session=session,
                                       counted=(tenant, counted_name[:store.NAME]))   # A-6: what it counted
        except store.StoreError:
            return self.oidc_refused(request, words.SSO_NOT_REACHED, 429)
        query = {"response_type": "code", "client_id": setting["client_id"], "redirect_uri": origin + BACK_PATH,
                 "scope": setting["scopes"], "state": state, "nonce": nonce,
                 "code_challenge": sso.challenge_of(verifier), "code_challenge_method": "S256",
                 "response_mode": "query"}
        if fresh:
            query.update(prompt="login", max_age="0")
        response = redirect(sso.authorization_address(setting, query))
        self.binding_set(response, tenant, row, verifier)
        return response

    def oidc_refuse(self, request, tenant, kind, said=None, detail=None, alarm=None):
        """A refusal of the return, by its kind: a line of the organisation's record (never the token, the code, the
        state or a description) - and a finding with an alarm where one is given - and the page's fixed words."""
        at = now()
        self.store.record_add(tenant, words.SSO_WHO, words.record_sso_refused(kind, detail), at)
        if alarm is not None:
            self.store.console_finding(tenant, alarm, at, kind=store.SSO_REFUSED)
        return self.oidc_refused(request, said)

    def oidc_back(self, request, form):
        """Decisions 6, 9, 12 to 15: the return. The pending row is taken by the binding cookie, once (it is removed
        whatever follows); the state compared by its digest in constant time; iss, where sent and where the document
        says it is sent, equal to the issuer (RFC 9207). Only then is the code taken to the token endpoint, and the ID
        token verified whole. A sign-in finds its account by iss and sub, or binds the one the name claim names (made
        first, never bound elsewhere), its role from the claim by the table; it ends the earlier session, makes a new
        one, and answers a page of the console's own that leads on. A fresh sign-in marks its session for its act."""
        bound = self.binding_read(request)   # A-7: the server's own seal, before any read or write of the store
        if bound is None:
            return self.oidc_refused(request)
        tenant, row, verifier = bound
        returned = "@return " + store.digest_of(row)   # A-7: counted by its source before its first write
        wait = self.counted(request, tenant, returned)
        if wait:
            return self.oidc_refused(request, words.sign_in_wait(wait), 429)
        try:
            return self.oidc_returned(request, tenant, row, verifier, returned)
        except store.StoreError:   # an organisation not held, two returns of one state at once: the one answer
            return self.oidc_refused(request)
        except Exception as exc:   # ADR-0023 A-21 (G-6): any fault at the return - the one answer, logged by its kind
            LOG.error(words.LOG_RETURN_FAULT, type(exc).__name__)
            return self.oidc_refused(request)

    def oidc_returned(self, request, tenant, row, verifier, returned):
        """The return, its pending row taken: from then on it is known whether it is a fresh sign-in's. ADR-0024 E-5: of
        one that is, a store that fails anywhere on the road - the setting's read, a refusal's own line - is said as the
        store's failure, and in the journal by its kind; nothing was judged yet, and the words say of nobody that the
        provider vouched. What the return rests on gone (Unknown) stays the road's one answer."""
        at = now()
        pending = self.store.sso_pending_take(tenant, store.digest_of(row), at)
        if pending is None:
            return self.oidc_refused(request)
        pending["returned"] = returned
        if pending["purpose"] != "fresh":
            return self.oidc_judged(request, tenant, verifier, pending, at)
        try:
            return self.oidc_judged(request, tenant, verifier, pending, at)
        except store.Unknown:
            raise
        except store.StoreError as exc:
            LOG.error(words.LOG_FRESH_FAILED, type(exc).__name__)
            return self.oidc_refused(request, words.SSO_FRESH_STORE_FAILED, 503)

    def oidc_judged(self, request, tenant, verifier, pending, at):
        """oidc_returned's reads, its calls to the provider and its judging (ADR-0022 decisions 6, 9)."""
        q = request.query_params
        state = q.get("state", "")[:STATE_MOST]
        if not same(store.digest_of(state), pending["state"]):
            return self.oidc_refuse(request, tenant, "state")
        setting = self.store.sso(tenant)
        origin = self.sso_origin()
        if setting is None or not setting["enabled"] or origin is None:
            return self.oidc_refused(request)
        iss = q.get("iss")
        if (iss is None and setting["iss_sent"]) or (iss is not None and iss != setting["issuer"]):
            return self.oidc_refuse(request, tenant, "iss")
        if "error" in q:   # decision 6: by its code, from a short list; the description never read
            word = sso.error_word(q.get("error"))
            return self.oidc_refuse(request, tenant, "provider error", said=words.sso_provider_said(word),
                                    detail=word)
        code = q.get("code", "")
        if not 0 < len(code) <= sso.CODE_MOST or not all(33 <= ord(ch) < 127 for ch in code):
            return self.oidc_refuse(request, tenant, "code")
        secret = self.sso_secret(tenant, setting["secret"])
        if secret is None:
            return self.oidc_refuse(request, tenant, "unsealed", said=words.SSO_NOT_REACHED)
        private_ok = self.sso_private_ok(tenant)
        try:
            token = self.sso_road.token(tenant, setting, secret, code, verifier, origin + BACK_PATH, private_ok)
            header, _parts = sso.header_of(token)   # decision 9: refused before any key is looked at or fetched
            keys = self.sso_road.keys_for(tenant, setting["keys"], setting["trust"], private_ok)
            try:
                claims = sso.verified(token, keys, setting["issuer"], setting["client_id"], pending["nonce"],
                                      seconds(at))
            except sso.UnknownKey:   # decision 7: fetched again at most once in five minutes per organisation
                keys = self.sso_road.keys_for(tenant, setting["keys"], setting["trust"], private_ok,
                                              kid=header["kid"])
                claims = sso.verified(token, keys, setting["issuer"], setting["client_id"], pending["nonce"],
                                      seconds(at))
        except sso.CallFailed as exc:
            return self.oidc_refuse(request, tenant, "not reached", said=words.SSO_NOT_REACHED, detail=exc.words())
        except sso.UnknownKey:
            return self.oidc_refuse(request, tenant, "key unknown", said=words.SSO_KEYS_WAIT)
        except sso.Refused as exc:
            return self.oidc_refuse(request, tenant, exc.kind)
        if pending["purpose"] == "fresh":
            try:
                return self.oidc_fresh(request, tenant, setting, pending, claims, at)
            except store.Unknown:   # what it rests on no longer stands: the road's one answer
                raise
            except store.StoreError as exc:   # ADR-0024 D-8: said as the store's failure, in the journal by its kind
                LOG.error(words.LOG_FRESH_FAILED, type(exc).__name__)
                return self.oidc_refused(request, not_known(exc, words.SSO_STORE_FAILED, words.SSO_STORE_NOT_KNOWN),
                                         503)
        return self.oidc_signed(request, tenant, setting, claims, at, pending)

    def oidc_fresh(self, request, tenant, setting, pending, claims, at):
        """Decision 15: a fresh sign-in - its token of the session's own subject, and an auth_time no earlier than
        the start, less the skew - marks the session for its act, five minutes, once; else the act is refused. ADR-0024
        D-8: a store that fails on this road is raised to oidc_returned, which says it as that; "no role" is said, and
        chained, of claims that give none and of the break-glass rule alone."""
        session = self.store.session(tenant, pending["session"])
        way = self.store.account_way(tenant, session["account"]) if session is not None else None
        if way is None or way["way"] != "provider" or (way["iss"], way["sub"]) != (claims["iss"], claims["sub"]):
            return self.oidc_refuse(request, tenant, "fresh")
        auth_time = claims.get("auth_time")
        if auth_time is None or auth_time < seconds(pending["made"]) - sso.SKEW:
            return self.oidc_refuse(request, tenant, "fresh", said=words.SSO_FRESH_OLD)
        account = self.store.account(tenant, session["account"])   # A-1: a fresh sign-in is a sign-in - its roles
        if account is None:
            return self.oidc_refused(request)
        role, refused = self.oidc_role(request, tenant, setting, claims, account["name"], at)
        if refused is not None:   # no match: its sessions ended, no mark made
            return refused
        if role is not None:
            try:   # ADR-0024 B-1: written only where the account's tie still stands, read again in the write
                self.store.account_role_set(tenant, account["name"], role, at, (   # C-3: the role before, its write's
                    words.SSO_WHO, lambda before: words.record_role_changed(account["name"], before, role)),
                    subject=(claims["iss"], claims["sub"]))
            except store.Unknown:
                return self.oidc_refused(request)
            except store.BreakGlass:   # ADR-0022 decision 11, as on the sign-in's road
                return self.oidc_refuse(request, tenant, "no role", said=words.SSO_NO_ROLE)
        self.store.sso_fresh_add(tenant, pending["session"], pending["act"], at,
                                 (session["account"], words.record_fresh(pending["act"])))
        try:   # A-6: what its start and its return counted, passed; D-8: the mark is made, and a count that fails
            source = self.source(request)   # refuses nothing of it
            self.store.attempt_passed(source, pending["counted_org"], pending["counted_name"])
            self.store.attempt_passed(source, tenant, pending["returned"])
            self.continue_passed(request)
        except Exception as exc:
            LOG.error(words.LOG_COUNTS_NOT_PASSED, type(exc).__name__)
        response = self.door(request, "sign_in_back.html", "sign-in-back", message=words.SSO_FRESH_DONE,
                             next=FRESH_ACTS[pending["act"]])
        self.binding_end(response)
        return response

    def oidc_role(self, request, tenant, setting, claims, name, at, first=None):
        """Decision 13, Amendment A-1 - at every return that vouches for a person, a sign-in's and a fresh one's alike:
        the highest role a row of the table gives the values the roles claim holds, for its caller to write with the
        account's tie read again (ADR-0024 B-1: never before it); no match (or the values sent elsewhere) ends the
        account's sessions, in a write that reads that tie first, and gives no entry and no mark. first: a first
        sign-in's, whose account is not bound yet: the provider's name it waits under (C-1: what that write reads).
        (the role or None, the refusal's answer or None)."""
        if not setting["group_claim"]:
            return None, None
        values = sso.values_of(claims, setting["group_claim"])
        role = sso.role_matched(values, setting["roles"]) if values != sso.MOVED else None
        if role is not None:
            return role, None
        try:
            self.store.sessions_end(tenant, name, at, (words.SSO_WHO, words.record_no_role(name, values == sso.MOVED)),
                                    subject=(claims["iss"], claims["sub"]), first=first)
        except store.Unknown:   # the tie no longer stands: nothing written on an account that is not the person's
            return None, self.oidc_refused(request)
        return None, self.oidc_refused(request, words.SSO_NO_ROLE)

    def oidc_signed(self, request, tenant, setting, claims, at, started):
        """Decisions 12, 13, 14, 16: the account the token names - bound by iss and sub, or the one made first under
        the name claim's value, bound now for good (one bound to another sub: refused, recorded, an alarm) - its role
        from the claim by the table (no match: the fixed words, its sessions ended, no session), then a new session:
        pending where the console's own second factor is on (asked next), and an administrator without one is led to
        turn it on. ADR-0024 B-1, C-1: the first binding and the role are written in the session's own write, after what
        the sign-in rests on is read again there - its tie, or at a first one the account that waits under its name at
        the provider - or not at all. C-2: the alarm of an administrator's first binding and the sign-in's line are of
        that same write, the answer is made before it, and what follows it - the browser's earlier session ended, the
        counts passed - cannot fail the sign-in."""
        iss, sub = claims["iss"], claims["sub"]
        name, bind = self.store.account_by_subject(tenant, iss, sub), None
        provider_name = sso.name_of(claims, setting["name_claim"])
        if name is None:
            if setting["name_claim"] == "email" and claims.get("email_verified") is not True:   # A-8
                return self.oidc_refuse(request, tenant, "email not verified", said=words.SSO_NO_ACCOUNT)
            held = self.store.account_by_provider_name(tenant, provider_name) if provider_name else None
            if held is None:
                return self.oidc_refuse(request, tenant, "no account", said=words.SSO_NO_ACCOUNT)
            if held["sub"] is not None:   # A-9: a name bound to another subject - its own kind, an alarm
                said = words.sso_bound_elsewhere(held["name"])
                return self.oidc_refuse(request, tenant, "bound elsewhere", detail=held["name"], alarm=said)
            name = held["name"]
            bind = (name, words.record_sso_bound(name, iss)), provider_name, words.sso_admin_bound(name)
        account = self.store.account(tenant, name)
        if account is None:
            return self.oidc_refuse(request, tenant, "no account", said=words.SSO_NO_ACCOUNT)
        role, refused = self.oidc_role(request, tenant, setting, claims, name, at,
                                       first=provider_name if bind is not None else None)
        if refused is not None:
            return refused
        t = seconds(at)
        pending = account["factor_key"] is not None
        secret, value = secrets.token_urlsafe(SESSION_BYTES), secrets.token_urlsafe(FORM_BYTES)
        response = self.door(request, "sign_in_back.html", "sign-in-back", message=words.SIGN_IN_BACK,
                             next="/sign-in/code" if pending else LANDING)   # C-2: made before its write
        self.set_cookie(request, response, SESSION_COOKIE, "%s.%s" % (tenant, secret))
        self.binding_end(response)
        try:   # ADR-0024 A-6, B-3: made only where the account's tie to this subject still stands, and single
            self.store.session_add(   # sign-on is on with this issuer, read under the lock
                tenant, store.digest_of(secret), name, value, at, written(t - SESSION_IDLE),
                written(t - SSO_SESSION_MOST), pending=pending, subject=(iss, sub), bind=bind,
                role=None if role is None else (role, (words.SSO_WHO, lambda before: words.record_role_changed(
                    name, before, role))),
                line=None if pending else (name, words.record_sso_signed_in(provider_name or name)))
        except store.Unknown:   # removed (and its name made again), or its tie changed, since it was found: the
            return self.oidc_refused(request)   # road's one answer; nothing passed, no line of a sign-in
        except store.NotBound:   # A-9: two first sign-ins of one name at once - their own kind, an alarm
            return self.oidc_refuse(request, tenant, "bound at once", detail=name, alarm=words.sso_bound_at_once(name))
        except store.BreakGlass:   # ADR-0022 decision 11: a role that would leave no break-glass administrator
            return self.oidc_refuse(request, tenant, "no role", said=words.SSO_NO_ROLE)
        except store.StoreError as exc:   # the road's one answer (oidc_back); D-5: a commit not answered is said in the
            if exc.unsure:                # journal by its kind - the binding, the line and a session may stand
                LOG.error(words.LOG_SIGN_IN_NOT_KNOWN, type(exc).__name__)
            raise
        # C-2: neither step below can fail the sign-in, whose session is made and whose account is bound: one that
        # fails is a line of the journal by the kind of its failure, naming no customer
        self.earlier_ended(request, at, words.LOG_EARLIER_NOT_ENDED)   # where the strict cookie is sent at all here
        try:   # A-6: a sign-in passes what its start counted, and its return's own count
            source = self.source(request)
            self.store.attempt_passed(source, started["counted_org"], started["counted_name"])
            self.store.attempt_passed(source, tenant, started["returned"])
            self.continue_passed(request)
        except Exception as exc:
            LOG.error(words.LOG_COUNTS_NOT_PASSED, type(exc).__name__)
        return response

    def earlier_ended(self, request, at, unended):
        """ADR-0024 C-2, E-4: the session the browser held before a sign-in that stands, ended after that sign-in's own
        write, which it can then not refuse. One that cannot be ended - another organisation's, whose store is not
        served, say - is a line of the journal (unended) by the kind of its failure, naming no customer."""
        try:   # the second read ends one that lapsed
            earlier = self.bind(request, touch=False) or self.bind(request)
            if earlier is not None:
                self.end(earlier, at)
        except Exception as exc:
            LOG.error(unended, type(exc).__name__)

    def pending_ended(self, request):
        """ADR-0024 B-2: a pending session ended before its code was given - its password changed, its role changed, its
        account or operator removed, its five minutes over, or its way no longer allowed (B-3) - answered in the one
        words of a refused sign-in, on the page a sign-in begins at; its cookie ended, nothing passed, no line."""
        response = self.door(request, "sign_in.html", "sign-in", 403, message=words.SIGN_IN_REFUSED, tone="alarm")
        self.end_cookie(request, response, SESSION_COOKIE)
        return response

    def sign_in_code(self, request, form):
        """ADR-0008 decision 6 and A-3: the code of a sign-in whose password was right, on a page of its own, five
        minutes from the password at most, counted and slowed under the sign-in's own key; taken once, and the
        session named anew by a new value. A code not right is a line of the record (A-7). ADR-0023 C-3: a store not
        served or busy - the session not found (the sign-in again), or the code's one refusal; never a 503."""
        try:
            return self.code_signed(request, form)
        except (store.NotServed, store.Busy):
            if request.method == "GET":
                return redirect("/sign-in")
            return self.door(request, "sign_in_code.html", "sign-in-code", 403, message=words.FACTOR_CODE_REFUSED,
                             tone="alarm")

    def code_signed(self, request, form):
        """sign_in_code's reads and writes (ADR-0008 decision 6, A-3)."""
        seat = self.bind(request, pending=True)
        if seat is None:
            if request.method == "POST" and request.cookies.get(self.cookie_name(request, SESSION_COOKIE)) and (
                    self.bind(request, touch=False) is None):   # ADR-0024 B-2: a code for a session that ended, and no
                return self.pending_ended(request)              # session made whole beside it
            return redirect("/sign-in")
        if request.method == "GET":
            return self.door(request, "sign_in_code.html", "sign-in-code")
        self.check_post(request, form, request.cookies.get(self.cookie_name(request, FORM_COOKIE)))
        if self.cannot_open(seat, self.own(seat), field(form, "code", 64)):   # C-1: no attempt counted
            self.say_unopened(seat, now())
            return self.door(request, "sign_in_code.html", "sign-in-code", 403, message=words.FACTOR_UNOPENED,
                             tone="alarm")
        side, name = self.counted_as(seat)
        wait = self.counted(request, side, name)
        if wait:
            return self.door(request, "sign_in_code.html", "sign-in-code", 429, message=words.sign_in_wait(wait),
                             tone="alarm")
        me = self.own(seat)
        at = now()
        taken = me is not None and me["factor_key"] is not None and self.code_taken(seat, me, field(form, "code", 64))
        if not taken and not self.code_judged(seat, me):   # B-2, C-4: its account, or its operator, removed since
            return self.pending_ended(request)
        if not taken:
            judged = self.code_by_key(field(form, "code", 64))   # D-4: no line of a wrong code for one not judged
            if judged and seat.operator is not None:
                self.store.installation_record_add(seat.account, words.RECORD_CODE_WRONG, at)
            elif judged:
                self.store.record_add(seat.tenant, seat.account, words.RECORD_CODE_WRONG, at)
            said = words.FACTOR_CODE_REFUSED if judged else words.FACTOR_NO_KEY   # E-6: a spare code was judged
            return self.door(request, "sign_in_code.html", "sign-in-code", 403, message=said, tone="alarm")
        secret = secrets.token_urlsafe(SESSION_BYTES)
        response = redirect("/provider" if seat.operator is not None else LANDING)
        self.set_cookie(request, response, SESSION_COOKIE, "%s.%s" % (
            store.PROVIDER_SUFFIX if seat.operator is not None else seat.tenant, secret))
        self.end_cookie(request, response, FORM_COOKIE)
        line = (seat.account, words.RECORD_SIGNED_IN)   # D-6: of the write that makes the session whole
        try:   # ADR-0024 B-2, B-3: whole only where it still stands and its way is still allowed, read in the write
            if seat.operator is not None:
                self.store.operator_session_used(seat.digest, at, confirm=True, anew=store.digest_of(secret), line=line)
            else:
                self.store.session_used(seat.tenant, seat.digest, at, confirm=True, anew=store.digest_of(secret),
                                        line=line)
        except store.Unknown:
            return self.pending_ended(request)
        try:   # A-6: passed once its session is made; D-6: a count that cannot be passed refuses nothing, and is said
            self.store.attempt_passed(self.source(request), side, name)
        except Exception as exc:
            LOG.error(words.LOG_SIGN_IN_COUNTS_NOT_PASSED, type(exc).__name__)
        return response

    def sign_out(self, request, form):
        seat = self.bind(request)
        if seat is None:
            return redirect("/sign-in")
        self.check_post(request, form, seat.form)
        at = now()
        self.end(seat, at)
        if seat.operator is None:
            self.store.record_add(seat.tenant, seat.account, words.RECORD_SIGNED_OUT, at)
        else:
            self.store.installation_record_add(seat.account, words.RECORD_SIGNED_OUT, at)
        response = redirect("/sign-in")
        self.end_cookie(request, response, SESSION_COOKIE)
        return response

    def end(self, seat, at):
        """A session ended; an operator's leaves the customer it is in then, in the same write (C-2)."""
        if seat.operator is not None:
            self.leave(seat.digest, seat.operator, at, end=True)
        else:
            self.store.session_end(seat.tenant, seat.digest)

    # ADR-0008 decision 6: who a seat is, its own password again, and its code

    def own(self, seat):
        """The seat's own row - the operator's, or the tenant's account's - with its digest and second factor."""
        if seat.operator is not None:
            return self.store.operator(seat.operator)
        return self.store.account(seat.tenant, seat.account)

    @staticmethod
    def counted_as(seat):
        """A-3: the key a seat's attempts are counted under - its tenant's id, or the provider - and its name."""
        if seat.operator is not None:
            return store.PROVIDER_SUFFIX, seat.operator
        return seat.tenant, seat.account

    def guarded(self, request, seat, form):
        """ADR-0003 B-7 and A-3: an act asks the own password again - with the second factor on, its code (or a
        spare code) as well - counted and slowed as a sign-in is, under the same key. None where the act may go
        on; else (the words, the status). ADR-0022 decisions 15, 16: a person who came by the provider has no
        password: its session's fresh mark for this act's page is spent in its place, once, and the console's own
        code is asked beside it where the factor is on; an operator's are its own password and code (decision 17)."""
        side, name = self.counted_as(seat)
        wait = self.counted(request, side, name)
        if wait:
            return words.sign_in_wait(wait), 429
        me = self.own(seat)
        if seat.provider:   # ADR-0022 decision 15, A-14: in the password's place, the session's mark for this act
            act = act_of(request, form)
            if me is None or act is None or not self.store.sso_fresh_spend(seat.tenant, seat.digest, act, now()):
                return words.SSO_FRESH_NEEDED, 403
        elif me is None or not same(password_digest(field(form, "mine")[:PASSWORD_MOST], me["salt"], me["kdf"]),
                                    me["digest"]):
            return words.OWN_PASSWORD_WRONG, 403
        if self.cannot_open(seat, me, field(form, "code", 64)):   # C-1: said as what it is; the attempt not counted
            self.store.attempt_passed(self.source(request), side, name)
            self.say_unopened(seat, now())
            return words.FACTOR_UNOPENED, 403
        if me["factor_key"] is not None and not self.code_taken(seat, me, field(form, "code", 64)):
            return words.OWN_PASSWORD_WRONG, 403
        self.store.attempt_passed(self.source(request), side, name)
        return None

    def code_taken(self, seat, me, code):
        """A code of the seat's key (unsealed, A-5) within WINDOW steps of now and after the last taken, or a spare
        code, once: compared in constant time, taken by the store in one write. ADR-0024 D-4: a console that holds no
        key judges none but a spare code, and says so in the journal once."""
        if not self.code_by_key(code):
            self.no_key_said()
            return False
        code = code.strip().replace(" ", "").lower()
        if CODE.match(code):
            key = self.unseal(seat, me["factor_key"])
            if key is None:
                return False
            for step in steps(seconds(now())):
                if same(totp(key, step), code):
                    return self.use_factor(seat, step=step)
            return False
        if SPARE.match(code):
            return self.use_factor(seat, spare=store.digest_of(code))
        return False

    def code_by_key(self, code):
        """ADR-0024 D-4: whether this console can judge that code: it holds the server's key that opens the second
        factors' own, or the code is of a spare code's form, which needs none (its digest is the store's)."""
        return self.sealer is not None or SPARE.match(code.strip().replace(" ", "").lower()) is not None

    def no_key_said(self):
        """ADR-0024 D-4: that this console holds no key for the second factor, said in the journal once for its life -
        at the first code it could not judge - naming no one."""
        with self.no_key_lock:
            said, self.no_key = self.no_key, True
        if not said:
            LOG.error(words.LOG_NO_FACTOR_KEY)

    def code_judged(self, seat, me):
        """ADR-0024 C-4: whether a code that was not taken was judged by the seat's own second factor - me, its row as
        it was read before the code was used: its account, or its operator, made no later than the session that waits
        (one made after it is another's, by the same name), and held still by that same second factor. Else - removed,
        or removed and its name made again, or its factor taken away - the code was judged by nothing of its own: no
        wrong code, and no line of one."""
        if me is None or me["factor_key"] is None or me["made"] > seat.made:
            return False
        held = self.own(seat)
        return held is not None and held["factor_key"] == me["factor_key"]

    def use_factor(self, seat, step=None, spare=None):
        if seat.operator is not None:
            return self.store.operator_factor_use(seat.operator, step=step, spare=spare)
        return self.store.factor_use(seat.tenant, seat.account, step=step, spare=spare)

    def second_factor(self, request, form, seat):
        """Decision 6 and A-2, A-5: turn the second factor on - a guarded act: a key sealed with the server's own,
        shown once, as text and as an otpauth address, counted only once a code of it is given within ten
        minutes; then ten spare codes, shown once and kept as digests - and off again, by the password and a code
        or a spare code. Each act in a record: the tenant's, or the installation's for an operator."""
        me = self.own(seat)
        act, message, tone, status, key, address, spare = None, None, "calm", 200, None, None, None
        if request.method == "POST":
            self.check_post(request, form, seat.form)
            act = field(form, "act", store.WORD)
            at = now()
            if me is None:
                raise HTTPException(403)
            if act not in ("begin", "confirm", "off"):
                raise HTTPException(400)
            refused = self.guarded(request, seat, form) if act in ("begin", "off") else None
            if refused:
                message, tone, status = refused[0], "alarm", refused[1]
            elif act == "off":
                message = words.FACTOR_TURNED_OFF
                if seat.operator is not None:
                    self.store.operator_factor_off(seat.operator)
                    self.store.installation_record_add(seat.account, words.RECORD_FACTOR_OFF, at)
                else:
                    try:
                        self.store.factor_off(seat.tenant, seat.account, at, (seat.account, words.RECORD_FACTOR_OFF))
                    except store.BreakGlass:   # ADR-0022 decision 11: never the last way in
                        message, tone, status = words.BREAK_GLASS_REFUSED, "alarm", 400
            elif me["factor_key"] is not None:
                message, tone, status = words.FACTOR_ALREADY, "alarm", 400
            elif self.sealer is None:
                message, tone, status = words.FACTOR_NO_KEY, "alarm", 400
            elif act == "begin":
                key = base64.b32encode(secrets.token_bytes(KEY_BYTES)).decode("ascii").rstrip("=")
                if seat.operator is not None:
                    self.store.operator_factor_begin(seat.operator, self.seal(seat, key), at)
                else:
                    self.store.factor_begin(seat.tenant, seat.account, self.seal(seat, key), at)
                label = seat.account if seat.operator is not None or self.plain() else "%s@%s" % (seat.account,
                                                                                                  seat.suffix)
                address, message = otpauth(key, label), words.FACTOR_KEY_SAYS
            else:
                code = field(form, "code", 64).strip().replace(" ", "")
                pending = self.unseal(seat, me["factor_pending"])
                step = next((n for n in steps(seconds(at)) if pending and CODE.match(code)
                             and same(totp(pending, n), code)), None)
                spare = [secrets.token_hex(SPARE_BYTES) for _ in range(store.SPARE_CODES)] if step is not None else None
                try:
                    if step is None:
                        raise store.StoreError("not confirmed")
                    digests = [store.digest_of(c) for c in spare]
                    if seat.operator is not None:   # ADR-0024 D-9: its line in the same write, as an account's is
                        self.store.operator_factor_confirm(seat.operator, step, digests, at,
                                                           (seat.account, words.RECORD_FACTOR_ON))
                    else:
                        self.store.factor_confirm(seat.tenant, seat.account, step, digests, at,
                                                  (seat.account, words.RECORD_FACTOR_ON))
                except store.StoreError as exc:
                    message = not_known(exc, words.FACTOR_NOT_CONFIRMED, words.FACTOR_CONFIRM_NOT_KNOWN)   # D-9
                    tone, status, spare = "alarm", 400, None
                else:
                    message = words.FACTOR_CONFIRMED
            me = self.own(seat)
        on = me is not None and me["factor_key"] is not None
        return self.page("second_factor.html", seat, "second-factor", status, on=on, must=seat.required and not on,
                         key=key, address=address, spare=spare, message=message, tone=tone,
                         sealed=self.sealer is not None,
                         refused_act=act if status != 200 else None)   # ADR-0029 AG-5: its closed part, open

    # the pages of a session: every store call passes seat.tenant

    def timer_said(self, seat, t):
        """A-6: words where the server's timer's last whole pass of the tenant is older than two ticks, or never."""
        passed = self.store.passed(seat.tenant)
        if passed is None:
            return words.TIMER_NEVER
        return Told(words.timer_old, Kept(passed), words.ago(t - seconds(passed))) if (   # ADR-0025 A-1: shown
            t - seconds(passed) > store.STALE) else None

    def glossary(self, request, form, seat):
        """ADR-0029 A-8: each plain word with the design's exact one and what it means; read from no store."""
        return self.page("glossary.html", seat, "glossary", kinds=ALARM_KINDS)

    def fleet_page(self, seat, at, after=None, before=None, **chosen):
        """One page of the tenant's endpoints, those that need someone first (ADR-0029 L-3) - the Endpoints
        page's read, and the Overview's: (rows, whether there are more on the side it was read towards). after,
        before: a place in that order, (one of store.ENDPOINTS_FIRST, a name); chosen: the read's filters."""
        held = self.store.endpoints(seat.tenant, at=at, after=after, before=before, limit=PAGE + 1, **chosen)
        return held[-PAGE:] if before is not None else held[:PAGE], len(held) > PAGE

    def endpoint_rows(self, seat, held, seen, t):
        """ADR-0029 L-1, U-5: what one row says of an endpoint, on the Endpoints list and on its group's page:
        held, a page of them (fleet_page); seen, what each said of its protected places (places_counted)."""
        states = self.store.policy_states(seat.tenant, [e["name"] for e in held])   # ADR-0012 decision 6
        rows = []
        for e in held:
            since = t - seconds(e["heard"])
            rows.append({"name": e["name"], "href": endpoint_at(e["name"]), "heard": e["heard"],
                         "state": "silent" if e["first"] == "silent" else "active",   # as the read judged it
                         "since": words.ago(since), "ago": words.since_ago(words.ago_short(since)),
                         "beat": words.beat(e["beat"]), "every": words.beat_said(e["beat"]),
                         "breaks": words.many(e["breaks"], "break") if e["breaks"] else None,
                         "engine": e["engine"], "policy": policy_shown(states.get(e["name"])),
                         "blind": blind_named(e["blind"]), "names": bool(e["blind"]), "host": e["host"],
                         "address": e["address"], "os": e["os"], "places": seen["rows"].get(e["name"]),
                         "unwatched": unwatched_of(seen["rows"].get(e["name"])),
                         "unsaid": unsaid_of(seen["rows"].get(e["name"]))})
        return rows

    def fleet_counted(self, seat, at, held, placed, more, chosen):
        """L-4: (how many of the list stand ahead of the rows read, how many it holds), counted by the same read
        under the same filters - and only what the rows do not say themselves: a list whose end was read holds
        those ahead of its rows, and its rows."""
        ahead = self.store.endpoints(seat.tenant, at=at, count=True, before=(held[0]["first"], held[0]["name"]),
                                     **chosen) if placed else 0
        past = ahead + len(held)
        if not more:
            return ahead, past
        return ahead, max(past, self.store.endpoints(seat.tenant, at=at, count=True, **chosen))

    def alerts_page(self, seat, before=None, server_before=None, only=None):
        """One page of Findings' two lists, newest first, as the store holds them - Findings' read, the
        Overview's and the strip's: {rows, more: the endpoints' lines that carry an alarm; server,
        server_more: the server's own findings}. only (O-5): a word of store.ALARMS_ONLY, of the endpoints'."""
        rows = self.store.events(seat.tenant, alarmed=True, newest=True, before=before, limit=PAGE + 1,
                                 only=only)
        server = self.store.findings(seat.tenant, newest=True, before=server_before, limit=PAGE + 1)
        return {"rows": rows[:PAGE], "more": len(rows) > PAGE,
                "server": server[:PAGE], "server_more": len(server) > PAGE}

    def overview(self, request, form, seat):
        """ADR-0029 Amendment D: what needs a person now. Each part by the reads the Fleet and the first page
        of Findings make, bound to the seat's tenant (rule 11); a part whose read failed is None, said in its
        place, and the others are shown (D-2) - but a busy store ends it at the first wait, as it ends the Fleet
        (E-6: Busy goes on to busy_page, said once). Reading it is recorded as reading those two is: not yet."""
        at = now()
        t = seconds(at)

        def read(part, reading_):
            return self.part_read(reading_, words.LOG_OVERVIEW_UNREAD, part, stop=store.Busy)
        alarms = read("endpoints counted", lambda: self.store.alarms(seat.tenant, at))
        alerts = read("newest alerts", lambda: self.alerts_page(seat))
        fleet = read("endpoints", lambda: self.fleet_page(seat, at))
        held, more = fleet if fleet is not None else (None, False)
        silent, broken = [read("endpoints", lambda only=only: self.fleet_page(seat, at, only=only))
                          for only in ("silent", "broken")]   # M-2: the rows, by the list's own two filters
        names = [e["name"] for e in held or ()]
        states = read("policies", lambda: self.store.policy_states(seat.tenant, names)) if (
            held is not None) else None
        places = read("protected places", lambda: self.places_counted(seat, names=set(names))) if (
            held is not None) else None
        timer = read("server's timer", lambda: self.timer_said(seat, t) or "")
        lines, server = (), ()
        if alerts is not None:
            lines, server = [shown(r) for r in alerts["rows"]], alerts["server"]
        older, past = bool(alerts) and (alerts["more"] or alerts["server_more"]), 0
        if older:   # E-5: the alarms past the newest alerts, counted where there are more alerts than were read
            total = read("older alarms", lambda: self.store.alarms_count(seat.tenant))
            past = max(0, total - alarms_among(alerts)) if total is not None else None
        return self.page(
            "overview.html", seat, "overview", alarms=alarms, alerts=alerts, most=PAGE,
            needs=attention(alarms, lines, server, *(got and got[0] for got in (silent, broken)), t, past),
            read={"alerts": alerts is not None, "counts": alarms is not None, "endpoints": held is not None,
                  "rows": silent is not None and broken is not None, "places": places is not None,
                  "timer": timer is not None, "past": past is not None},
            counted=counts_read(alarms, alerts),
            older=older, first=more, timer=timer, cut=any(got and got[1] for got in (silent, broken)),
            numbers=[(state, count, listed_at(state)) for state, count in (
                ("active", alarms["endpoints"] - alarms["silent"]), ("silent", alarms["silent"]))] if (
                    alarms is not None) else None,
            policies=[(state, n, listed_at(state)) for state, n in policies_counted(held, states)] if (
                states is not None) else None,
            latest=latest(lines, server, t) if alerts is not None else None,
            unseen=unseen_kinds(held or (), places, lines), holds=bool(held),
            started=self.first_steps(seat, alarms, read), adds=seat.role in CAN["token_add"])

    def first_steps(self, seat, alarms, read):
        """D-7: the steps of getting started, to whoever may do each: [{done, said, to, link}] - done None
        where it could not be read; [] when each of them is done. E-7: where the server was given no key to
        seal a second factor or an output's token with, those two are no links: link None, and why in their
        words; F-3, G-3, H-1: an output set, whose token does not open now, is not done, and its link leads to
        the Outputs page where setting the token again there mends it."""
        steps_ = []
        if seat.role in CAN["token_add"]:
            done = alarms["endpoints"] > 0 if alarms is not None else None
            steps_.append((done, words.STARTED_MACHINE, words.STARTED_MACHINE_UNREAD, "/enrolment"))
        if seat.role in CAN["output_set"]:
            def output_read():
                row = self.store.output(seat.tenant)
                return {"set": row, "unopened": row and self.token_unopened(seat.tenant, row["token"])}
            output_ = read("output", output_read)
            row, unopened = (output_["set"], output_["unopened"]) if output_ is not None else (None, None)
            done, said = row is not None if output_ is not None else None, words.STARTED_OUTPUT
            if unopened is not None:   # F-3, G-3: set, and nothing can be sent on
                done, said = False, (None, unopened[0], words.STARTED_OUTPUT_TOKEN_DO if unopened[1] else None)
            elif self.sealer is None:   # E-7: none can be set
                said = (None, words.STARTED_OUTPUT_NO_KEY, None)
            elif row is not None and not row["enabled"]:   # set, and turned off: never said as sent on
                said = (words.STARTED_OUTPUT_OFF,) + said[1:]
            steps_.append((done, said, words.STARTED_OUTPUT_UNREAD, "/output"))
        said = words.STARTED_FACTOR
        if self.sealer is None:
            said = (said[0], words.STARTED_FACTOR_NO_KEY, None)
        steps_.append((bool(seat.factor), said, None, "/second-factor"))
        if all(done for done, *_rest in steps_):
            return []
        return [{"done": done, "said": unread if done is None else said[0] if done else said[1], "to": to,
                 "link": said[2]} for done, said, unread, to in steps_]

    def fleet(self, request, form, seat):
        """ADR-0029 Amendment L: the Endpoints list. What of the address chooses the list is taken from fixed
        words - show, of words.FLEET_SHOWN; among, of store.ENDPOINTS_FIRST, which beside a name (after, before)
        is a place in it - and from the tenant's own groups (group): anything else is refused in words, 400, and
        no list is read. q: what was typed; M-4: what cannot be looked for is refused beside its field, 400, and
        no list is read either - never the whole list as if nothing was typed."""
        at = now()
        t = seconds(at)
        alarms = self.store.alarms(seat.tenant, at)
        groups = {g["id"]: g["name"] for g in self.store.group_list(seat.tenant)}
        q, typed, wrong = find_typed(request.query_params.get("q", ""))
        show, group, among = (request.query_params.get(key) or None for key in ("show", "group", "among"))
        known = (show is None or show in words.FLEET_SHOWN) and (group is None or group in groups) and (
            among is None or among in store.ENDPOINTS_FIRST)
        if not known:
            show = group = among = None
        listed = known and wrong is None
        chosen = {"search": q, "only": show, "group": group}
        after, before = ((among, name) if among and name else None for name in (
            name_param(request, "after"), name_param(request, "before")))
        before = before if after is None else None
        held, more = self.fleet_page(seat, at, after=after, before=before, **chosen) if listed else ([], False)
        if listed and ((before and not more) or (after and not held)):   # come to its start, or past its end
            after = before = None   # from its start, whole
            held, more = self.fleet_page(seat, at, **chosen)
        placed, past = after or before, bool(before) or more
        counted = self.part_read(lambda: self.fleet_counted(seat, at, held, placed, past, chosen),
                                 words.LOG_FLEET_COUNT_UNREAD, stop=store.Busy) if listed else None
        seen = self.places_counted(seat, names={e["name"] for e in held})   # ADR-0014 E-4: the whole fleet's
        rows = self.endpoint_rows(seat, held, seen, t)

        def place(key, e):
            return fleet_at(show, group, q, among=e["first"], **{key: e["name"]})
        said = words.fleet_list(show, groups.get(group), q)
        return self.page(
            "fleet.html", seat, "fleet", 200 if listed else 400, rows=rows, alarms=alarms, listed=listed,
            message=None if known else words.FLEET_FILTER_UNKNOWN, tone="calm" if known else "alarm",
            timer=self.timer_said(seat, t), q=typed, wrong=wrong, show=show, group=group,
            filters=[{"said": link, "to": fleet_at(word, group, q), "here": word == show}
                     for word, (link, _head) in words.FLEET_SHOWN.items()],
            groups=[{"said": name, "to": fleet_at(show, id_, q), "here": id_ == group}
                    for id_, name in groups.items()],
            chosen=not known or bool(show or group or typed), chosen_group=groups.get(group),
            head=said if counted is None else words.fleet_count(said, counted[1]),
            range=words.fleet_range(counted[0] + 1, counted[0] + len(rows), counted[1]) if (
                counted and rows) else None,
            unread=listed and counted is None,
            previous=place("before", held[0]) if placed and held else None,
            more=place("after", held[-1]) if past and held else None,
            unwatched=seen["count"], apart=seen["apart"])

    def endpoint(self, request, form, seat):
        name = name_param(request, "name")
        held = self.store.endpoint(seat.tenant, name) if name is not None else None
        if held is None:
            raise HTTPException(404)
        may = seat.role in CAN["credential_withdraw"]
        movable = seat.role in CAN["endpoint_move"]
        message, tone, status, act = None, "calm", 200, None
        if request.method == "POST":
            self.check_post(request, form, seat.form)
            act = field(form, "act", store.WORD) or "withdraw"
            if act not in ("withdraw", "move"):
                raise HTTPException(400)
            if not (may if act == "withdraw" else movable):
                raise HTTPException(403)
            if act == "move":   # ADR-0012 decision 1: a guarded act, with a reason where one is given
                message, tone, status = self.endpoint_moved(request, form, seat, name)
            else:
                try:
                    self.store.credential_withdraw(seat.tenant, name, now(),
                                                   (seat.account, words.record_credential_withdrawn(name)))
                except store.StoreError as exc:
                    message, tone, status = not_known(exc, words.CREDENTIAL_NOT_HELD), "alarm", 400
                else:
                    message = words.CREDENTIAL_WITHDRAWN
        enrolled = self.store.credential_of(seat.tenant, name)
        t = seconds(now())
        server = [server_shown(r, t) for r in self.store.findings(seat.tenant, endpoint=name, newest=True,
                                                                 limit=PAGE + 1)]   # U-6: past it, it is said
        before = seq_param(request, "before")
        rows = self.store.events(seat.tenant, endpoint=name, newest=True, before=before, limit=PAGE + 1)
        more, rows = len(rows) > PAGE, [alert_shown(r, t) for r in rows[:PAGE]]
        newest = rows if before is None else [shown(r) for r in self.store.events(
            seat.tenant, endpoint=name, newest=True, limit=PAGE)]   # U-6: the newest, whatever place is shown
        alarmed = sum(1 for r in newest if r["alarm"])
        older = endpoint_at(name, LINES_AT, before=rows[-1]["seq"]) if more else None   # R-5: at its lines
        skip = page_param(request, "runs")
        runs = [run_shown(r) for r in self.store.runs(seat.tenant, name, limit=PAGE + 1, skip=skip)]
        runs_more = endpoint_at(name, RUNS_AT, runs=skip + PAGE) if len(runs) > PAGE else None
        runs = runs[:PAGE]
        since = t - seconds(held["heard"])
        about = {"name": name, "engine": held["engine"], "policy": held["policy"], "heard": held["heard"],
                 "state": state_of(held["heard"], held["quiet"], t), "since": words.ago(since),
                 "ago": words.since_ago(words.ago_short(since)), "every": words.beat_said(held["beat"]),
                 "beat": words.beat(held["beat"]), "blind": held["blind"], "breaks": held["breaks"],
                 "blind_count": blind_named(held["blind"]),
                 "waiting": held["waiting"], "more": held["more"], "file": held["file"],
                 "identity": json.loads(held["identity"]) if held["identity"] else None,
                 "identity_at": held["identity_at"], "origin": held["origin"], "origin_at": held["origin_at"],
                 "address": held["address"]}
        state = self.store.policy_states(seat.tenant, [name]).get(name)   # ADR-0012 decision 6: what it said
        shown_policy = policy_shown(state)
        said_places = (state or {}).get("places") or {}   # ADR-0014 E-4: from what it said, never what was sent
        said_policy = (state or {}).get("said") or {}
        places = places_seen(said_places.get("places"), self.named_places(seat, state["group"], state["word"])
                             if state is not None and state["kept"] else {}, held.get("os"),
                             said_places.get("more", 0), said_places.get("other", 0),
                             said_policy.get("word") if said_policy.get("takes") else None,
                             state["word"] if state is not None and state["kept"] else None,
                             said_policy.get("refused_word") if said_policy.get("takes") else None)
        if shown_policy["off"]:   # A-6: the reasons of the policy whose word it holds, where kept; else none, said
            worded = None
            if shown_policy["held"] != store.NO_POLICY:
                worded = self.store.policy_worded(seat.tenant, shown_policy["held"], group=state["group"])
                shown_policy["reasons_kept"] = worded is not None
            reasons = worded["offs"] if worded is not None else {}
            shown_policy["off"] = [dict(o, reason=reasons.get(o["rule"])) for o in shown_policy["off"]]
        notices = self.store.notices_said(seat.tenant, name)   # ADR-0015 decision 7: its counts
        return self.page("endpoint.html", seat, "endpoint", status, about=about, rows=rows, older=older,
                         newest=endpoint_at(name, LINES_AT), paged=before is not None, sections=words.SECTIONS,
                         standing=standing(held["file"], shown_policy, places, alarmed, notices),
                         alarmed=words.standing_lines(alarmed) if alarmed else None, runs_paged=skip > 0,
                         runs_newest=endpoint_at(name, RUNS_AT), enrolled=enrolled, server=server[:PAGE],
                         server_cut=words.server_cut(PAGE) if len(server) > PAGE else None, may=may,
                         refused_act=act if status != 200 else None,
                         message=message, tone=tone, runs=runs,
                         runs_more=runs_more, policy=shown_policy, movable=movable, said_most=store.SAID_OFF_MOST,
                         places=places, move_said=self.move_said(seat, places) if movable else None,
                         groups=self.store.group_list(seat.tenant) if movable else [],
                         here=endpoint_at(name),
                         timeline="/timeline?" + urllib.parse.urlencode({"name": name}),   # ADR-0016 decision 2
                         notices=notices)

    def move_said(self, seat, places):
        """ADR-0014 I-7 (P4.4b): on the move's form of an endpoint that does not say its places, the groups offered
        whose policy names places, counted - such an agent refuses their policy whole; None where it says them."""
        if places["said"] is not None:
            return None
        named = [g["name"] for g in self.store.group_list(seat.tenant)
                 if self.named_places(seat, g["id"], g["word"])]
        return words.move_unsaid_says(named) if named else None

    def endpoint_moved(self, request, form, seat, name):
        """ADR-0012 decisions 1, 5: the endpoint moved to another group of the organisation - a guarded act, a line
        in the record (who, when, the reason where one is given, the words of the policy before and after) and a
        finding of the server's own, which leaves by the output where it is on. (message, tone, status)."""
        refused = self.guarded(request, seat, form)
        if refused:
            return refused[0], "alarm", refused[1]
        reason, problem = reason_of(form)
        try:
            target = whole(form, "group", 32, words.GROUP)
        except policy.Refused as exc:
            problem = problem or exc.lines[0]
        if problem:
            return problem, "alarm", 400
        groups = {g["id"]: g for g in self.store.group_list(seat.tenant)}
        state = self.store.endpoint_policy(seat.tenant, name)
        if target not in groups or state is None:
            return words.GROUP_NOT_HELD, "alarm", 400
        try:   # A-6: from a group not kept, said as such
            self.store.endpoint_move(seat.tenant, name, target, now(), (seat.account, words.record_moved(
                name, state["group_name"] or words.GROUP_NOT_KEPT, state["word"] or words.GROUP_NOT_KEPT,
                groups[target]["name"], groups[target]["word"], reason)))
        except store.StoreError as exc:
            return not_known(exc, words.MOVE_REFUSED), "alarm", 400
        return words.moved(groups[target]["name"]), "calm", 200

    def findings(self, request, form, seat):
        """ADR-0029 Amendment O: the Alerts page - what the server itself found, and the endpoints' lines that
        carry an alarm, two lists kept apart. show, a word of words.ALERTS_SHOWN, chooses among the second
        alone, and is looked up before any read of either: anything else is refused in words, 400, and no list
        is read. P-3: the word the counts of alarms lead by (ALARMS) names the whole list, as no word does."""
        t = seconds(now())
        show = request.query_params.get("show") or None
        show = None if show == ALARMS else show
        values = {"kinds": ALARM_KINDS, "timer": self.timer_said(seat, t), "listed": show is None or
                  show in words.ALERTS_SHOWN}
        values["filters"] = [{"said": link, "to": findings_at(word), "here": word == show}
                             for word, (link, _head) in words.ALERTS_SHOWN.items()]
        if not values["listed"]:
            return self.page("findings.html", seat, "findings", 400, message=words.ALERTS_FILTER_UNKNOWN,
                             tone="alarm", show=None, all_here=False, **values)
        before, server_before = seq_param(request, "before"), seq_param(request, "server_before")
        got = self.alerts_page(seat, before, server_before, show)
        rows, server = [alert_shown(r, t) for r in got["rows"]], [server_shown(r, t) for r in got["server"]]
        counted = len(rows) if before is None and not got["more"] else self.part_read(   # else each is here
            lambda: self.store.events(seat.tenant, alarmed=True, only=show, count=True),
            words.LOG_ALERTS_COUNT_UNREAD, stop=store.Busy)
        if show is None and before is None and server_before is None:
            values["alerts"] = got   # D-8: read once for a page; an older one, or a filter's, is not it
        said = words.alerts_list(show)
        return self.page(
            "findings.html", seat, "findings", rows=rows, server=server, show=show, all_here=show is None,
            head=said if counted is None else words.fleet_count(said, counted), unread=counted is None,
            count=self.store.findings_count(seat.tenant), newest=findings_at(show),
            paged=before is not None, server_paged=server_before is not None,
            older=findings_at(show, before=rows[-1]["seq"]) if got["more"] else None,
            server_older=findings_at(show, server_before=server[-1]["seq"]) if got["server_more"] else None,
            **values)

    def timer_over(self, seat, until):
        """A-1: the timer's own word (as Fleet and Findings say it) where a span reaches past the timer's last whole
        pass by more than its allowance (store.STALE), or the timer never passed; else None."""
        passed = self.store.passed(seat.tenant)
        if passed is None:
            return words.TIMER_NEVER
        if store.millis(passed) < store.millis(until) - store.STALE * 1000:
            return Told(words.timer_old, Kept(passed), words.ago(seconds(now()) - seconds(passed)))
        return None

    def reading_written(self, seat, what, probe=False):
        """A-7: the reading's line written in the tenant's record, unless the account met READINGS_AN_HOUR this
        clock hour: then nothing of the reading is shown, and the refusal's line is written once that hour. None
        where it was written; else the page's words of the refusal. ADR-0018 A-6: probe - the bound judged before a
        making, the reading's own line not written."""
        got = self.store.record_reading(seat.tenant, seat.account, what, now(), (
            words.READING_TIMELINE, words.READING_SEARCH, words.READING_CASE, words.READING_REPORT,
            words.READING_REPORT_FILE), READINGS_AN_HOUR,
            lambda until: words.record_reading_refused(READINGS_AN_HOUR, until), words.READING_REFUSED, probe=probe)
        return Told(words.reading_refused, READINGS_AN_HOUR, Kept(got["until"])) if got["refused"] else None

    def provider_reading(self, seat, what, probe=False):
        """ADR-0018 A-6: an operator's reading of the provider's report in the installation's own record, under the same
        bound of an hour as an account's readings. None where it may go on; else the page's words of the refusal."""
        got = self.store.installation_record_reading(
            seat.account, what, now(), (words.READING_PROVIDER_MADE, words.READING_PROVIDER_TAKEN), READINGS_AN_HOUR,
            lambda until: words.record_reading_refused(READINGS_AN_HOUR, until), words.READING_REFUSED, probe=probe)
        return Told(words.reading_refused, READINGS_AN_HOUR, Kept(got["until"])) if got["refused"] else None

    def timeline(self, request, form, seat):
        """ADR-0016 decisions 2, 4, 5 and 9: one endpoint's timeline over a span (at most seven days, the last day by
        default), read by the seat's tenant alone; each opening writes one line in that tenant's record - who, which
        endpoint, the span, how many rows were shown; never the rows (A-7: refused past the record's bound). An
        endpoint's, never a person's. A-1: an absence of the server's whose blind time touches the span is a row; the
        timer's own word where the span reaches past its last pass; the quiet word only where neither holds."""
        name = name_param(request, "name")
        held = self.store.endpoint(seat.tenant, name) if name is not None else None
        if held is None:
            raise HTTPException(404)
        since, until, hours, problem = span_of(request.query_params, TIMELINE_HOURS, store.TIMELINE_DAYS)
        typed = span_typed(request.query_params, hours, problem)
        values = {"endpoint_name": name, "endpoint_href": "/endpoint?" + urllib.parse.urlencode({"name": name}),
                  "offered": TIMELINE_HOURS, "hours": hours, "since": typed["since"], "until": typed["until"],
                  "rows": None, "bounded": [], "span": None, "timer": None, "quiet": False, "adding": None,
                  "sections": ()}   # ADR-0029 AD-6: none, where nothing was read
        if problem:
            return self.page("timeline.html", seat, "timeline", 400, message=problem, tone="alarm", **values)
        got = self.store.timeline(seat.tenant, name, since, until, limit=store.TIMELINE_MOST)
        if got is None:
            raise HTTPException(404)
        rows = timeline_rows(got, since, seconds(now()))
        refused = self.reading_written(seat, words.record_timeline(name, since, until, len(rows)))
        if refused:
            return self.page("timeline.html", seat, "timeline", 429, message=refused, tone="alarm", **values)
        timer = self.timer_over(seat, until)
        values["adding"] = self.adding(seat, name, lines=[r["seq"] for r in got["lines"]], findings=[
            r["seq"] for r in got["findings"] + got["absences"]], runs=[r["run"] for r in got["runs"]])
        values.update(rows=rows, span=Told(words.span_said, Kept(since), Kept(until)), timer=timer,
                      quiet=not rows and timer is None,
                      sections=words.timeline_sections(values["adding"] and values["adding"]["kinds"]),
                      bounded=[words.timeline_bounded(source, store.TIMELINE_MOST)
                               for source in ("lines", "findings", "absences", "runs") if got["bounded"][source]])
        return self.page("timeline.html", seat, "timeline", **values)

    def page_seal(self, seat, canon, before, stamp):
        """ADR-0016 decision 5: the seal of a search's next page - its tenant, who, its fields and span, where it reads
        from, and (ADR-0017 A-8, G-5) the second its opening was written - by the console's own key: a next page that
        carries it was written in the record at its opening, within SEAL_SECONDS of it."""
        said = json.dumps([seat.tenant, seat.account, canon, before, stamp], ensure_ascii=True)
        return hmac.new(self.page_key, said.encode("ascii"), hashlib.sha256).hexdigest()[:SEAL_DIGITS]

    def sealed_at(self, form, seat, canon, before):
        """G-5: the second the opening of a next page's search was written, where its seal is this console's and it
        was made within SEAL_SECONDS; else None (the page is a search of its own, written in the record)."""
        stamp = field(form, "sealed", 20)
        if before is None or not SEQ.match(stamp) or not 0 <= seconds(now()) - int(stamp) <= SEAL_SECONDS:
            return None
        return int(stamp) if same(field(form, "seal", SEAL_DIGITS), self.page_seal(seat, canon, before,
                                                                                int(stamp))) else None

    def search(self, request, form, seat):
        """ADR-0016 decisions 3, 4 and 5: the search of fixed fields across the seat's tenant alone - the span (at
        most 31 days, the last day by default), each other field optional and exact; a value that does not fit is
        refused in words, never said back. A-8: a search is a posted form, so that its words travel in a body and
        never in an address; its next page is a posted form too, carrying its seal. Each search writes one line in
        the tenant's record - who, which fields, the span, the rows of its first page; never the rows, never the words
        searched for (A-7: refused past the record's bound). A next page, sealed at the opening, writes none."""
        page = {"offered": SEARCH_HOURS, "fields": {}, "hours": SPAN_DEFAULT, "since": "", "until": "", "got": None,
                "rows": [], "next": None, "span": None, "bounded": None, "kinds_lines": store.LINE_KINDS,
                "kinds_server": store.FINDING_KINDS, "levels": store.LEVELS, "unread": store.FIELDS, "adding": None,
                "sections": (), "asked_for": [], "others_open": False, "onward": False}   # ADR-0029 AD-2
        if request.method != "POST":
            return self.page("search.html", seat, "search", **page)   # the form alone: nothing searched, nothing read
        self.check_post(request, form, seat.form)
        values, kept, wrong = search_values(form)
        since, until, hours, problem = span_of(form, SEARCH_HOURS, store.SEARCH_DAYS)
        typed = span_typed(form, hours, problem)
        page.update(fields=kept, hours=hours, since=typed["since"], until=typed["until"],
                    others_open=any(k in SEARCH_MORE for k in list(kept) + wrong))
        if wrong or problem:
            return self.page("search.html", seat, "search", 400, message=words.search_wrong(wrong) if wrong
                             else problem, tone="alarm", **page)
        before = field(form, "before", 20)
        before = int(before) if SEQ.match(before) else None
        canon = sorted([(k, v) for k, v in kept.items()] + [("since", since), ("until", until)])
        stamp = self.sealed_at(form, seat, canon, before)
        sealed = stamp is not None
        stamp = stamp if sealed else int(seconds(now()))
        try:
            got = self.store.search_fleet(seat.tenant, since, until, before=before, limit=PAGE, **values)
        except store.StoreError:
            return self.page("search.html", seat, "search", 400, message=words.SEARCH_REFUSED, tone="alarm", **page)
        t = seconds(now())
        rows = [line_shown(r, t) for r in got["rows"]] if got["source"] == "lines" else [
            server_shown(r, t) for r in got["rows"]]
        if not sealed:
            refused = self.reading_written(seat, words.record_search(
                got["source"], [(k, v) for k, v in canon if k in SEARCH_PARAMS and k != "words"], since, until,
                len(rows), "words" in values))
            if refused:
                return self.page("search.html", seat, "search", 429, message=refused, tone="alarm", **page)
        if got["next"] is not None:
            page["next"] = [(k, typed.get(k) or v) for k, v in canon] + [   # ADR-0025 B-4: a time as it was typed;
                ("before", got["next"]), ("sealed", stamp),                 # the seal is of the instants it names
                ("seal", self.page_seal(seat, canon, got["next"], stamp))]
        page["adding"] = self.adding(seat, None, **{got["source"]: [r["seq"] for r in got["rows"]]})
        page.update(got=got, rows=rows, asked_for=search_asked(kept), onward=before is not None,
                    sections=words.search_sections(got["source"], page["adding"] and page["adding"]["kinds"]),
                    span=Told(words.span_said, Kept(since), Kept(until)),
                    bounded=Told(words.search_bounded, got["read"], Kept(got["reached"])) if got["bounded"] else None)
        return self.page("search.html", seat, "search", **page)

    # ADR-0017: a case and its export

    def adding(self, seat, endpoint, lines=(), findings=(), runs=()):
        """ADR-0017 decision 2: what a timeline's or a search's page offers to add to a case - the order numbers of
        what it shows (and a run's id), by kind, and the organisation's open cases - for a role that may; else None."""
        if seat.role not in CAN["case_set"]:
            return None
        return {"cases": self.store.cases(seat.tenant, state=store.CASE_OPEN, limit=PAGE), "endpoint": endpoint,
                "kinds": [(kind, label, " ".join(str(x) for x in got)) for kind, label, got in (
                    ("lines", words.CASE_ADD_LINES, lines), ("findings", words.CASE_ADD_FINDINGS, findings),
                    ("runs", words.CASE_ADD_RUNS, runs)) if got]}

    def cases(self, request, form, seat):
        """ADR-0017 decision 1: the organisation's cases, newest first, and the making of one (an analyst's and an
        administrator's): one line of the record, in the act's own transaction. The list says names and counts alone."""
        may = seat.role in CAN["case_set"]
        message, tone, status = None, "calm", 200
        if request.method == "POST":
            self.check_post(request, form, seat.form)
            if not may:
                raise HTTPException(403)
            name = field(form, "name", store.NAME)
            if not store._case_name_fits(name) or name != name.strip():   # A-6
                message, tone, status = words.CASE_NAME_WRONG, "alarm", 400
            else:
                number = self.store.case_make(seat.tenant, name, now(), seat.account,
                                              lambda n: words.record_case_made(n, name))
                message = words.case_made(number)
        return self.cases_page(seat, status, may, seq_param(request, "before"), message, tone,
                               "make" if status != 200 else None)

    def cases_page(self, seat, status, may, before, message, tone, refused_act=None):
        """ADR-0029 AD-3: the list of the cases, read as before - the newest first, a page at a time - and shown with
        those open before those closed: of the page's own rows alone, whose head says so where it does not hold them
        all (whole). Where the next page begins is the last row's as it was read, never as it is shown."""
        rows = self.store.cases(seat.tenant, before=before, limit=PAGE + 1)
        more, rows = len(rows) > PAGE, rows[:PAGE]
        older = "/cases?" + urllib.parse.urlencode({"before": rows[-1]["number"]}) if more else None
        rows = sorted(rows, key=lambda r: r["state"] != store.CASE_OPEN)   # each state's newest first, as read
        opened = sum(1 for r in rows if r["state"] == store.CASE_OPEN)
        return self.page("cases.html", seat, "cases", status, rows=rows, may=may, older=older, message=message,
                         tone=tone, paged=before is not None, whole=before is None and not more,
                         counted_open=opened, counted_closed=len(rows) - opened, refused_act=refused_act,
                         sections=words.cases_sections(may))

    def case_view(self, request, seat, number, message=None, tone="calm", status=200, confirm=None, act=None):
        """ADR-0017 decisions 1, 7, 9, 10: one case - its items, notes and acts with each export's manifest's digest,
        and the forms of its acts for a role that may. Showing it is a reading: one line of the record, under the
        hour's bound (ADR-0016 A-7); past it nothing of the case is shown. ADR-0029 AD-4: act, the act this answers:
        its part stands open where the act was refused, or asks to be confirmed."""
        held = self.store.case(seat.tenant, number)
        if held is None:
            raise HTTPException(404)
        afters = {part: seq_param(request, part) for part in ("lines", "findings", "notes", "acts")}
        ref = request.query_params.get("runs", "") if request.method == "GET" else ""
        afters["runs"] = ref if RUN_REF.match(ref) else None
        afters["collected"] = seq_param(request, "place")   # ADR-0029 AE-4: of the lines of the collection asked for
        parts = {part: self.store.case_part(seat.tenant, number, part, after=afters[part], limit=PAGE + 1)
                 for part in ("lines", "findings", "runs", "notes", "acts")}
        more = {}
        for part, rows in parts.items():
            key = "ref" if part == "runs" else "seq" if part in ("lines", "findings") else "n"
            more[part] = ("/case?" + urllib.parse.urlencode({"n": number, part: rows[PAGE - 1][key]})
                          if len(rows) > PAGE else None)
            parts[part] = rows[:PAGE]
        values = {"case": held, "may": seat.role in CAN["case_set"], "export": seat.role in CAN["case_export"],
                  "confirm": confirm, "rows": None, "more": more, "here": "/case?" + urllib.parse.urlencode({"n": number}),
                  "refused": False, "refused_act": act if status != 200 else None}
        collections = [collection_shown(r) for r in self.store.collections(seat.tenant, number)]   # ADR-0021
        given = None
        asked = seq_param(request, "collection") if request.method == "GET" else None
        if asked is not None and any(r["number"] == asked for r in collections):   # decision 18: paged at a page
            rows = self.store.collected(seat.tenant, number, asked, after=afters["collected"], limit=PAGE + 1)
            given = {"number": asked, "rows": [collected_shown(r) for r in rows[:PAGE]],
                     "here": "/case?" + urllib.parse.urlencode({"n": number, "collection": asked}),
                     "more": "/case?" + urllib.parse.urlencode({"n": number, "collection": asked,
                                                               "place": rows[PAGE - 1]["place"]})
                     if len(rows) > PAGE else None}
        shown = len(parts["lines"]) + len(parts["findings"]) + len(parts["runs"]) + (
            len(given["rows"]) if given else 0)
        refused = self.reading_written(seat, words.record_case_opened(number, held["name"], shown))
        if refused:   # A-4 (F-5): past the bound, no more than the list of cases shows of it, and no act's form
            values.update(may=False, export=False, case={k: held[k] for k in LISTED_OF_A_CASE}, refused=True)
            return self.page("case.html", seat, "case", 429, message=Told(said_together, message, refused),
                             tone="alarm", **values)
        t = seconds(now())
        values["rows"] = {"lines": [shown_(r, t) for r in parts["lines"]],
                          "findings": [server_shown(r, t) for r in parts["findings"]],
                          "runs": [dict(run_shown(r), endpoint=r["endpoint"]) for r in parts["runs"]],
                          "notes": parts["notes"], "acts": parts["acts"]}
        values.update(collections=collections, given=given, may_collect=seat.role in CAN["collect_ask"] and (
            held["state"] == store.CASE_OPEN), may_withdraw=seat.role in CAN["collect_withdraw"],
            sections=words.case_sections(held["state"], values["may"]),
            onward_of={part: after is not None for part, after in afters.items()})   # its "None." is of that place on
        return self.page("case.html", seat, "case", status, message=message, tone=tone, **values)

    def case_number(self, request, form):
        text = field(form, "case", 20) if form is not None else request.query_params.get("n", "")
        return int(text) if SEQ.match(text) and int(text) > 0 else None

    def case_page(self, request, form, seat):
        """ADR-0017 decision 1: a case's page (a reading), and its acts - a note added, the case closed (asked again
        with a sealed confirmation: it cannot be undone), a new case made from a closed one - each an analyst's and an
        administrator's, each one line of the record in its own transaction."""
        number = self.case_number(request, form)
        if number is None:
            raise HTTPException(404)
        if request.method != "POST":
            return self.case_view(request, seat, number)
        self.check_post(request, form, seat.form)
        act = field(form, "act", store.WORD)
        if act in ("collect", "withdraw"):   # ADR-0021: an administrator's alone
            return self.collect_act(request, form, seat, number, act)
        if seat.role not in CAN["case_set"]:
            raise HTTPException(403)
        if act not in ("note", "close", "anew"):
            raise HTTPException(400)
        held = self.store.case(seat.tenant, number)
        if held is None:
            raise HTTPException(404)
        name, at = held["name"], now()
        try:
            if act == "note":
                text = field(form, "note", store.NOTE_MOST)
                if not store._note_fits(text):
                    return self.case_view(request, seat, number, words.CASE_NOTE_WRONG, "alarm", 400, act=act)
                try:
                    self.store.case_note(seat.tenant, number, text, at, seat.account,
                                         lambda n, digest: words.record_case_noted(number, name, n, digest))
                except store.Bound as exc:   # A-4 (F-8): a case's notes are bounded
                    return self.case_view(request, seat, number, words.case_bound(exc.what, exc.most), "alarm", 400,
                                          act=act)
                return self.case_view(request, seat, number, words.CASE_NOTED)
            if act == "close":
                if held["state"] != store.CASE_OPEN:
                    raise store.Closed("closed")
                if not self.confirmed(form, seat, "case_close", str(number), 0):
                    return self.case_view(request, seat, number, words.CASE_CLOSE_ASK, "alarm", 409, confirm=(
                        self.confirm_value(seat, "case_close", str(number), 0)), act=act)
                self.store.case_close(seat.tenant, number, at, seat.account, words.record_case_closed(number, name),
                                      said=words.record_collection)   # ADR-0021: its collections in hand end
                return self.case_view(request, seat, number, words.CASE_CLOSED_SAID)
            new_name = field(form, "name", store.NAME)
            if not store._case_name_fits(new_name) or new_name != new_name.strip():   # A-6
                return self.case_view(request, seat, number, words.CASE_NAME_WRONG, "alarm", 400, act=act)
            if held["state"] != store.CASE_CLOSED:
                return self.case_view(request, seat, number, words.CASE_ANEW_ONLY_CLOSED, "alarm", 400)
            new = self.store.case_anew(seat.tenant, number, new_name, at, seat.account,
                                       lambda n: words.record_case_anew(n, new_name, number, name))
            return self.case_view(request, seat, number, words.case_anew_made(new))
        except store.Closed:
            return self.case_view(request, seat, number, words.CASE_CLOSED_TAKES_NOTHING, "alarm", 400)

    def collect_act(self, request, form, seat, number, act):
        """ADR-0021 decisions 3, 4: a collection asked from the case's page - an administrator's guarded act (the
        password again, and the code where the second factor is on): the endpoint by its name, the span and a reason,
        each judged before the store is asked; the request's row, the reason as a note and the record's line in one
        transaction, before anything can reach the endpoint. Withdrawn: an administrator's, not guarded (it weakens
        nothing). Every refusal is said in words, and nothing is written of it."""
        if seat.role not in CAN["collect_ask" if act == "collect" else "collect_withdraw"]:
            raise HTTPException(403)
        held = self.store.case(seat.tenant, number)
        if held is None:
            raise HTTPException(404)
        if act == "withdraw":
            text = field(form, "collection", 20)
            if not SEQ.match(text) or int(text) < 1:
                return self.case_view(request, seat, number, words.COLLECT_NOT_HELD, "alarm", 404)
            try:
                self.store.collection_withdraw(seat.tenant, number, int(text), now(), seat.account,
                                               words.record_collection)
            except store.Unknown:
                return self.case_view(request, seat, number, words.COLLECT_NOT_HELD, "alarm", 404)
            except store.Closed:
                return self.case_view(request, seat, number, words.COLLECT_ENDED_ALREADY, "alarm", 409)
            return self.case_view(request, seat, number, words.COLLECT_WITHDRAWN_DONE)
        refused = self.guarded(request, seat, form)
        if refused:
            return self.case_view(request, seat, number, refused[0], "alarm", refused[1], act=act)
        at = now()
        since, until = typed_time(field(form, "since", TIME_MOST)), typed_time(field(form, "until", TIME_MOST))
        t = store.millis(at)
        if since is None or until is None or not (
                t - store.COLLECT_BACK_DAYS * store.DAY <= store.millis(since) < store.millis(until) <= t
                and store.millis(until) - store.millis(since) <= store.COLLECT_SPAN_HOURS * store.HOUR):
            return self.case_view(request, seat, number, words.COLLECT_SPAN_WRONG, "alarm", 400, act=act)
        reason = field(form, "reason", 4 * store.COLLECT_REASON_MOST)
        if not store.reason_fits(reason):
            return self.case_view(request, seat, number, words.COLLECT_REASON_WRONG, "alarm", 400, act=act)
        endpoint = field(form, "endpoint", store.NAME)
        if name_problem(endpoint) is not None:
            return self.case_view(request, seat, number, words.COLLECT_ENDPOINT_WRONG, "alarm", 400, act=act)
        try:
            row = self.store.collection_ask(seat.tenant, number, endpoint, since, until, at, seat.account, reason,
                                            secrets.token_hex(16), words.record_collection)
        except store.Unknown:
            return self.case_view(request, seat, number, words.COLLECT_ENDPOINT_WRONG, "alarm", 404, act=act)
        except store.Closed:
            return self.case_view(request, seat, number, words.CASE_CLOSED_TAKES_NOTHING, "alarm", 400)
        except store.Bound as exc:
            return self.case_view(request, seat, number, words.collect_bound(exc.what, exc.most), "alarm", 400,
                                  act=act)
        return self.case_view(request, seat, number, words.COLLECT_ASKED_DONE if row["state"] == store.COLLECT_WAITING
                              else words.COLLECT_ASKED_ENDED)

    def case_add(self, request, form, seat):
        """ADR-0017 decision 2: things added to an open case from the timeline and the search, by their order numbers
        (a run by its id) in the request's body, at most store.CASE_ADD_MOST of a kind - what a page showed can be
        added whole. A key the organisation does not hold is answered as one of another's: not held, nothing said
        back. Past a bound nothing is added, in words that name it; a thing added twice is one item, said so."""
        self.check_post(request, form, seat.form)
        if seat.role not in CAN["case_set"]:
            raise HTTPException(403)
        number = self.case_number(request, form)
        held = self.store.case(seat.tenant, number) if number is not None else None
        if held is None:   # A-4 (F-7): said as not held, with the list as it is - never as an organisation with none
            return self.cases_page(seat, 404, True, None, words.CASE_NOT_HELD, "alarm")
        given = {}
        for kind, form_of_one in (("lines", SEQ), ("findings", SEQ), ("runs", store.RUN_ID)):
            text = field(form, kind, store.CASE_ADD_MOST * 66)
            named = [x for x in re.split(r"[,\s]+", text) if x] if text else []
            if len(text) > store.CASE_ADD_MOST * 66 or len(named) > store.CASE_ADD_MOST or not all(
                    form_of_one.match(x) for x in named):
                return self.case_view(request, seat, number, words.CASE_ADD_WRONG, "alarm", 400)
            given[kind] = named
        endpoint = field(form, "endpoint", store.NAME)
        if given["runs"] and name_problem(endpoint) is not None:
            return self.case_view(request, seat, number, words.CASE_ADD_WRONG, "alarm", 400)
        if not any(given.values()):
            return self.case_view(request, seat, number, words.CASE_ADD_NOTHING, "alarm", 400)
        try:
            got = self.store.case_add(seat.tenant, number, now(), seat.account,
                                      lambda g: words.record_case_added(number, held["name"], g),
                                      lines=[int(x) for x in given["lines"]],
                                      findings=[int(x) for x in given["findings"]],
                                      runs=[(endpoint, r) for r in given["runs"]])
        except store.Unknown:
            return self.case_view(request, seat, number, words.CASE_NOT_HELD, "alarm", 404)
        except store.Closed:
            return self.case_view(request, seat, number, words.CASE_CLOSED_TAKES_NOTHING, "alarm", 400)
        except store.Bound as exc:
            return self.case_view(request, seat, number, words.case_bound(exc.what, exc.most), "alarm", 400)
        return self.case_view(request, seat, number, words.case_added(got))

    def case_export(self, request, form, seat):
        """ADR-0017 decisions 3 to 7: the case's archive, made in memory and given once as an attachment of this
        posted answer - never written to the server's disk, never kept. A guarded act (the password again, and the
        code where the second factor is on) of an analyst or an administrator; at most EXPORTS_AT_ONCE at once. Its
        line of the record (who, the case, the counts, the bytes, the manifest's digest - never a line's content), a
        finding of the server's own that says the digest, and its act, in one write after it is made; at a bound
        nothing is given and the refusal is a line of the record."""
        self.check_post(request, form, seat.form)
        if seat.role not in CAN["case_export"]:
            raise HTTPException(403)
        number = self.case_number(request, form)
        held = self.store.case(seat.tenant, number) if number is not None else None
        if held is None:
            raise HTTPException(404)
        refused = self.guarded(request, seat, form)
        if refused:
            return self.case_view(request, seat, number, refused[0], "alarm", refused[1], act="export")
        name = held["name"]
        if not self.exporting.acquire(blocking=False):
            self.store.case_refused(seat.tenant, number, now(), seat.account, words.record_case_refused(
                number, name, "busy", case.EXPORTS_AT_ONCE))
            return self.case_view(request, seat, number, words.CASE_EXPORT_BUSY, "alarm", 503, act="export")
        try:
            at = now()
            try:
                got = case.made(self.store, seat.tenant, number, seat.account, at)
            except case.Past as exc:
                self.store.case_refused(seat.tenant, number, now(), seat.account, words.record_case_refused(
                    number, name, exc.what, exc.most))
                return self.case_view(request, seat, number, words.case_export_past(exc.what, exc.most), "alarm", 413,
                                      act="export")
            try:
                self.store.case_exported(seat.tenant, number, got["export"], at, seat.account,
                                         words.record_case_exported(number, name, got["export"], got["state"],
                                                                    got["counts"], got["size"], got["manifest"]),
                                         words.case_exported_detail(seat.account, number, name, got["export"],
                                                                    got["manifest"], got["size"]),
                                         got["manifest"], got["size"])
            except store.Conflict as exc:
                return self.case_view(request, seat, number, not_known(exc, words.CASE_EXPORT_RACE), "alarm", 409,
                                      act="export")
        finally:
            self.exporting.release()
        return Response(got["data"], media_type="application/zip", headers={   # A-5: no digest in a header
            "content-disposition": 'attachment; filename="%s"' % got["name"]})

    # ADR-0018: general reports, with statistics

    def report_asked(self, seat, params, file=False):
        """Decisions 1 to 7: the report a page or a file asks - its kind, its cut and its first and last days of the
        organisation's own calendar - made of the seat's tenant alone, at most report.AT_ONCE at once; its line of the
        record written under the hour's bound of readings (a span refused at its bound is a line too). (the report or
        None, the page's words or None, the status)."""
        held = self.store.tenant_time(seat.tenant)
        kind = field(params, "kind", store.WORD)
        if kind not in report.KINDS:
            return None, words.REPORT_KIND_WRONG, 400
        at = now()
        t = store.millis(at)
        try:
            span = report.span_of(field(params, "grain", store.WORD), field(params, "first", 12),
                                  field(params, "last", 12), held["zone"], held["week"], t)
        except report.Refused as exc:
            return None, exc.args[0], 400
        line = lambda rows, said=None: words.record_report(kind, span.said(), rows, said=said, file=file)
        refused = self.reading_written(seat, line(0), probe=True)   # A-6: an account at its bound costs no making
        if refused:
            return None, refused, 429
        busy = self.makings.start(seat.tenant)
        if busy:
            return None, busy, 503
        got, said, status = None, None, 200
        try:
            got = report.made(self.store, seat.tenant, kind, span, t, seat.organisation, seat.account, at,
                              page=not file)   # ADR-0025 B-1: a time in its words shown on the page alone
        except report.Refused as exc:   # decision 3: past its bound - refused in words, and the refusal recorded
            said, status = exc.args[0], 413
        except store.StoreError as exc:   # A-2: a fault of the store's in the making is said in words, and recorded
            LOG.error("a report could not be made: a fault of the kind %s", type(exc).__name__)
            said, status = words.REPORT_FAULT, 503
        finally:
            self.makings.stop(seat.tenant)
        try:   # A-2: where a reading was begun its line is still written
            refused = self.reading_written(seat, line(got["rows"] if got else 0, said))
        except store.StoreError:
            return None, words.REPORT_FAULT, 503
        if refused:
            return None, refused, 429
        return got, said, status

    def report_values(self, seat, params):
        held = self.store.tenant_time(seat.tenant)
        return {"kinds": report.KINDS, "grains": report.GRAINS, "kind": field(params, "kind", store.WORD),
                "grain": field(params, "grain", store.WORD) or "day", "first": field(params, "first", 12),
                "last": field(params, "last", 12), "time": held, "got": None, "action": "/reports",
                "file_action": "/reports/file"}

    def reports(self, request, form, seat):
        """ADR-0018 decisions 1 to 8: the organisation's reports - the form alone (nothing read, nothing recorded), or
        one report of the six over a span of its own days, by day, week, month or as one period; read by every role
        (and an operator inside the customer entered), by seat.tenant alone."""
        values = self.report_values(seat, request.query_params)
        if "kind" not in request.query_params:
            return self.page("reports.html", seat, "reports", **values)
        got, message, status = self.report_asked(seat, request.query_params)
        values["got"] = got
        return self.page("reports.html", seat, "reports", status, message=message,
                         tone="alarm" if message else "calm", **values)

    def reports_file(self, request, form, seat):
        """Decision 1: the report as one file, made in memory and given once as an attachment of this posted answer -
        never written to the server's disk; taking it is recorded, not guarded (it holds counts and names, no line)."""
        self.check_post(request, form, seat.form)
        got, message, status = self.report_asked(seat, form, file=True)
        if got is None:
            values = self.report_values(seat, form)
            return self.page("reports.html", seat, "reports", status, message=message, tone="alarm", **values)
        data, name = report.file_of(got)
        return Response(data, media_type="text/csv; charset=utf-8", headers={
            "content-disposition": 'attachment; filename="%s"' % name})

    def provider_report_asked(self, seat, params, file=False):
        """Decision 6: the provider's report over a day, a week, a month or a period of the provider's own days - each
        customer read inside its own (report.provider_made); a line of the installation's record, and in each customer
        read one line a day of each operator. (the report or None, the page's words or None, the status)."""
        held = self.store.provider_time()
        at = now()
        t = store.millis(at)
        try:
            span = report.provider_span(field(params, "span", store.WORD), field(params, "on", 12),
                                        field(params, "first", 12), field(params, "last", 12), held["zone"],
                                        held["week"], t)
        except report.Refused as exc:
            return None, exc.args[0], 400
        refused = self.provider_reading(seat, words.record_provider_report(span.said(), 0, 0, file=file),
                                        probe=True)   # A-6: an operator's reading, under the hour's bound
        if refused:
            return None, refused, 429
        busy = self.makings.start(PROVIDER_MAKER)
        if busy:
            return None, busy, 503
        try:   # ADR-0023 C-1: each customer's day's line written inside its own read, under its deadline
            got = report.provider_made(self.store, span, t, seat.account, at, page=not file, daily=lambda customer: (
                self.store.record_daily(customer, seat.account, words.record_provider_read(
                    seat.operator, span.said()), at, words.PROVIDER_READ)))
        except store.StoreError as exc:   # A-2: said in words, and the reading still written
            LOG.error("the provider's report could not be made: a fault of the kind %s", type(exc).__name__)
            got = None
        finally:
            self.makings.stop(PROVIDER_MAKER)
        try:   # then the installation's line - of a report shown, or of the making's fault (ADR-0018 A-2)
            refused = self.provider_reading(seat, words.record_provider_report(
                span.said(), len(got["read"]) if got else 0, got["others"] if got else 0, file=file,
                said=None if got else words.REPORT_FAULT))
            if got is None:
                return None, words.REPORT_FAULT, 503
            if refused:
                return None, refused, 429
        except store.StoreError:
            return None, words.REPORT_FAULT, 503
        return got, None, 200

    def provider_daily_written(self, read, seat, span, at):
        """ADR-0019 A-10 (G-2) and B-2 (Q-6): the line of the day of this operator in each customer read (T-7), each
        written in that customer's own record - record_daily reads there whether it is written today, and writes it
        where it is not - so that no list waits in this process and a stop of the server loses nothing: at a fault
        nothing of the report is shown, and the next reading writes what is not written. None; else the page's
        words."""
        for n, customer in enumerate(read):
            try:
                self.store.record_daily(customer, seat.account, words.record_provider_read(seat.operator, span.said()),
                                        at, words.PROVIDER_READ)
            except store.StoreError:
                LOG.error("a line of the provider's reading was not written in a customer's record: a fault of the "
                          "kind StoreError; nothing of the report is shown")
                return words.provider_daily_unwritten(n, len(read))
        return None

    def provider_report_values(self, params):
        held = self.store.provider_time()
        return {"spans": report.PROVIDER_SPANS, "span": field(params, "span", store.WORD) or "week",
                "on": field(params, "on", 12), "first": field(params, "first", 12), "last": field(params, "last", 12),
                "time": held, "got": None, "weekdays": store.WEEKDAYS, "refused_act": None}

    def provider_reports(self, request, form, seat):
        """Decision 6, the operators' alone: the provider's report across customers, counts alone; and the provider's
        own time set (a line of the installation's record)."""
        message, tone, status = None, "calm", 200
        if request.method == "POST":
            self.check_post(request, form, seat.form)
            if field(form, "act", store.WORD) != "time":
                raise HTTPException(400)
            zone, week = field(form, "zone", 64), field(form, "week", 12)
            problem = report.zone_problem(zone) or (None if week in store.WEEKDAYS else words.WEEK_WRONG)
            if problem:
                message, tone, status = problem, "alarm", 400
            else:
                index = store.WEEKDAYS.index(week)
                self.store.provider_time_set(zone, index, now(), seat.account,
                                             lambda before: words.record_provider_time(before, zone, index))
                message = words.PROVIDER_TIME_SET
            values = dict(self.provider_report_values({}), refused_act="time" if problem else None)   # ADR-0029 AG-4
            return self.page("provider_reports.html", seat, "provider-reports", status, message=message, tone=tone,
                             **values)
        values = self.provider_report_values(request.query_params)
        if "span" in request.query_params:
            got, message, status = self.provider_report_asked(seat, request.query_params)
            values["got"] = got
            tone = "alarm" if message else "calm"
        return self.page("provider_reports.html", seat, "provider-reports", status, message=message, tone=tone,
                         **values)

    def provider_reports_file(self, request, form, seat):
        """Decisions 1 and 6: the provider's report as one file, made in memory and given once."""
        self.check_post(request, form, seat.form)
        got, message, status = self.provider_report_asked(seat, form, file=True)
        if got is None:
            return self.page("provider_reports.html", seat, "provider-reports", status, message=message,
                             tone="alarm", **self.provider_report_values(form))
        data, name = report.file_of(got)
        return Response(data, media_type="text/csv; charset=utf-8", headers={
            "content-disposition": 'attachment; filename="%s"' % name})

    def enrolment(self, request, form, seat):
        """ADR-0004 decision 2: make a token (shown once, kept as its digest), list them, withdraw one. ADR-0029
        I-2, I-3: adding a machine in three steps - its system, what to run there, the endpoints enrolled in the
        last hour - and beneath them, closed until an act of its own is answered, the token made by hand. ADR-0030
        decision 2: its second way, many machines by one key - the same token, for so many machines and days."""
        may = seat.role in CAN["token_add"]
        message, tone, status, made, machine_made = None, "calm", 200, None, None
        act = asked = None
        at = now()
        t = seconds(at)
        if request.method == "POST":
            self.check_post(request, form, seat.form)
            if not may:
                raise HTTPException(403)
            act, asked = field(form, "act", store.WORD), field(form, "system", store.WORD)
            refused = self.guarded(request, seat, form) if act in ("make", "machine", "machines") else None
            if refused:
                message, tone, status = refused[0], "alarm", refused[1]   # A-10, as ADR-0003 B-7
            elif act == "make":
                hours = field(form, "hours", 8).strip() or str(TOKEN_HOURS)
                uses = field(form, "uses", 8).strip() or str(TOKEN_USES)
                if not (SEQ.match(hours) and SEQ.match(uses) and 1 <= int(hours) <= store.TOKEN_HOURS_MOST
                        and 1 <= int(uses) <= store.TOKEN_USES_MOST):
                    message, tone, status = words.TOKEN_BOUNDS, "alarm", 400
                else:
                    secret = secrets.token_urlsafe(TOKEN_BYTES)
                    digest = store.digest_of(secret)
                    self.store.token_add(seat.tenant, digest, written(t + int(hours) * 3600), int(uses), at,
                                         (seat.account, words.record_token_made(digest[:MARK], int(hours),
                                                                                int(uses))))
                    made, message = "%s.%s" % (seat.tenant, secret), words.TOKEN_MADE
            elif act in ("machine", "machines"):   # ADR-0007 decision 4 and A-1: an address the served certificate
                # names; ADR-0030 decision 2: one machine's token, or a key for many
                address = field(form, "address", store.NAME)
                system = field(form, "system", store.WORD)
                secret = secrets.token_urlsafe(TOKEN_BYTES)
                try:
                    if system not in SYSTEMS:
                        raise machine.Refused("MACHINE_SYSTEM_WRONG")
                    offered = self.machine_offered(system)
                    if system == machine.WINDOWS_SYSTEM and address not in offered and address in machine.offered(
                            self.facts):
                        raise machine.Refused("WINDOWS_BY_NUMBER")   # G-5
                    if address not in offered:
                        raise machine.Refused("ADDRESS_NOT_OFFERED")
                    many = self.many_asked(form) if act == "machines" else None
                    if system == machine.WINDOWS_SYSTEM:   # ADR-0010 F-2: the script carries the token
                        script = self.windows_script(address, "%s.%s" % (seat.tenant, secret), many)
                    else:
                        script = self.machine_script(address, many=many is not None)
                except machine.Refused as exc:
                    message, tone, status = getattr(words, exc.args[0]), "alarm", 400
                else:
                    digest, fetch = store.digest_of(secret), None
                    if system == "linux" and many is None:   # A-6: the address of the script, good for the token's hour
                        fetch = secrets.token_urlsafe(TOKEN_BYTES)
                    uses, hours, entry, message, needs = (
                        1, MACHINE_HOURS, words.record_machine_token(digest[:MARK], system, address),
                        words.MACHINE_MADE, words.stage_needs) if many is None else (
                        many[0], many[1] * 24, words.record_many_token(digest[:MARK], system, address, *many),
                        words.many_made(*many), words.many_needs)
                    # ADR-0030 B-3: a key for many Linux machines keeps no address and no fetch key, as a token made
                    # by hand: nothing of it answers for the script, and it is no Windows one (an address, no fetch key)
                    self.store.token_add(seat.tenant, digest, written(t + hours * 3600), uses, at, (seat.account, entry),
                                         address=address if fetch or system == machine.WINDOWS_SYSTEM else None,
                                         fetch=store.digest_of(fetch) if fetch else None)
                    made = "%s.%s" % (seat.tenant, secret)
                    machine_made = {"system": system, "script": script, "address": address, "many": many,
                                    "needs": needs(system, address, self.listen[1]),
                                    "digest": hashlib.sha256(script.encode("ascii")).hexdigest()}
                    if system == machine.WINDOWS_SYSTEM:   # ADR-0010 F-2: no one-line command (not measured)
                        machine_made["checks"] = words.windows_checks(machine.colons(self.facts["fingerprint"]),
                                                                      self.windows["digest"],
                                                                      machine.way_of(self.facts))
                    else:
                        machine_made.update({
                            "download": "/enrolment/add-machine.sh?" + urllib.parse.urlencode({"address": address}),
                            "checks": words.machine_checks(machine.colons(self.facts["fingerprint"]),
                                                           self.bundle["digest"], machine.way_of(self.facts))})
                    if fetch is not None:   # one Linux machine's: A-6
                        machine_made["command"] = machine.command(address, self.listen[1], self.facts, script,
                                                                  "%s.%s" % (seat.tenant, fetch))
                    if many is not None:   # ADR-0030 B-2: what becomes of the texts, by this system and this trust
                        machine_made["renewed"] = words.many_renewed(system, machine.way_of(self.facts))
                        if system == machine.WINDOWS_SYSTEM:   # decision 4: what a management tool runs
                            machine_made["tool"] = machine.TOOL
                        else:   # decision 3: what carries the script made for many
                            machine_made.update({"download": "%s&many=1" % machine_made["download"],
                                                 "loop": machine.loop(script), "play": machine.PLAY})
            elif act == "withdraw":
                digest = field(form, "token", store.DIGEST)
                try:
                    self.store.token_withdraw(seat.tenant, digest, at,
                                              (seat.account, words.record_token_withdrawn(digest[:MARK])))
                except store.StoreError as exc:
                    message, tone, status = not_known(exc, words.TOKEN_NOT_HELD), "alarm", 400
                else:
                    message = words.TOKEN_WITHDRAWN
            else:
                raise HTTPException(400)
        part, after = request.query_params.get("part"), request.query_params.get("after", "")
        after = after if store.HEX.match(after) else None
        if part == "rest":
            held, link = self.store.tokens(seat.tenant, at, good=False, after=after, limit=PAGE + 1), ("rest", True)
        else:
            held, link = self.store.tokens(seat.tenant, at, good=True, after=after, limit=PAGE + 1), ("good", True)
            if len(held) <= PAGE:   # the good ones all shown: the others after them, from their start
                link = ("rest", len(held) < PAGE)
                held = held + self.store.tokens(seat.tenant, at, good=False, limit=PAGE + 1 - len(held))
        more = None
        if len(held) > PAGE:
            query = {"part": link[0]}
            if link[1]:
                query["after"] = held[PAGE - 1]["digest"]
            more = "/enrolment?" + urllib.parse.urlencode(query)
        rows = []
        for token in held[:PAGE]:
            state = ("withdrawn" if token["withdrawn"] else "ended" if seconds(token["ends"]) <= t else
                     "spent" if token["used"] >= token["uses"] else "good")
            rows.append({"mark": token["digest"][:MARK], "digest": token["digest"], "made": token["made"],
                         "maker": token["maker"], "ends": token["ends"], "state": state,
                         "left": words.token_left(token["uses"] - token["used"], token["uses"]),
                         "withdrawn": token["withdrawn"]})
        systems, fingerprint, way = [], None, None
        for name, (title, differs) in zip(SYSTEMS, self.bundles_differ()):
            try:   # ADR-0010 F-2, F-3: offered where this console can make its script; J-4: else why, below
                offered = self.machine_offered(name)
            except machine.Refused:
                offered = []
            systems.append({"name": name, "title": title, "offered": offered, "differs": differs, "note": None})
        if any(one["offered"] for one in systems):
            fingerprint = machine.colons(self.facts["fingerprint"])
            way = words.machine_way(machine.way_of(self.facts))   # ADR-0013 decision 6, A-3: the trust set
            if systems[1]["offered"] and machine.way_of(self.facts) == "store":   # G-6
                systems[1]["note"] = words.MACHINE_WINDOWS_STORE
        opened = None if machine_made else asked if act in ("machine", "machines") and asked in SYSTEMS else SYSTEMS[0]
        many_opened = opened if act == "machines" else None   # ADR-0030: a refused key's own part, in sight again
        lately, unread = None, words.ENROLLED_UNREAD
        try:
            lately = self.part_read(lambda: self.enrolled_lately(seat, t), words.LOG_ENROLLED_UNREAD,
                                    stop=store.Busy)
        except store.Busy as exc:   # J-4: a page opened stops at its first wait; the answer to an act, which
            self.part_unread(exc, words.LOG_ENROLLED_UNREAD)   # K-2: its line, as any other failure's
            if request.method != "POST":   # can hold a token shown this once, says it in the step's own place
                raise
            unread = words.ENROLLED_BUSY
        return self.page("enrolment.html", seat, "enrolment", status, rows=rows, may=may, made=made, more=more,
                         message=message, tone=tone, hours=TOKEN_HOURS, uses=TOKEN_USES,
                         hours_most=store.TOKEN_HOURS_MOST, uses_most=store.TOKEN_USES_MOST,
                         machine_made=machine_made, fingerprint=fingerprint, way=way, systems=systems,
                         reasons=self.machine_reasons(), opened=opened, lately=lately, unread=unread,
                         most=store.ENROLLED_MOST, many_opened=many_opened,
                         machines_most=machine.MACHINES_MOST, days_most=machine.DAYS_MOST,
                         by_hand=act in ("make", "withdraw") or part is not None or bool(
                             machine_made and machine_made["many"]))   # a key's uses, and its withdrawal, in sight

    @staticmethod
    def many_asked(form):
        """ADR-0030 decision 2: (machines, days) of a key for many, each a whole number of its bounds; else
        machine.Refused, by the key of its words."""
        given = [field(form, name, 8).strip() for name in ("machines", "days")]
        many = tuple(int(n) for n in given) if all(SEQ.match(n) for n in given) else (0, 0)
        if not machine.key_bounds(*many):
            raise machine.Refused("MANY_BOUNDS")
        return many

    def enrolled_lately(self, seat, t):
        """ADR-0029 I-2, J-1, step three: the endpoints enrolled within LATELY of t, of all the tenant's, the
        latest first, by the store's one read of them: {rows, more: whether others were, past its bound}."""
        got = self.store.enrolled_since(seat.tenant, written(t - LATELY))
        return {"more": got["more"], "rows": [
            {"name": e["name"], "href": "/endpoint?" + urllib.parse.urlencode({"name": e["name"]}),
             "state": state_of(e["heard"], e["quiet"], t), "enrolled": e["made"], "withdrawn": e["withdrawn"],
             "said": words.enrolled_ago(words.ago(t - seconds(e["made"])))} for e in got["rows"]]}

    def bundles_differ(self):
        """ADR-0029 J-2: of each of SYSTEMS, its name in words, and the words of an alarm where the bundle this
        console holds for it does not match its digest, whatever else keeps it from being offered; else None."""
        return ((words.MACHINE_LINUX, words.BUNDLE_DIFFERS if self.bundle_said == "BUNDLE_DIFFERS" else None),
                (words.MACHINE_WINDOWS, words.WINDOWS_BUNDLE_DIFFERS if (
                    self.windows_said == "WINDOWS_BUNDLE_DIFFERS") else None))

    def console_refused(self):
        """The key of the words for which this console can give no machine at all its agent, whatever its
        system: it stands behind a proxy, is reached on its own machine alone, or its certificate was not read;
        else None."""
        if self.origin is not None:
            return "BEHIND_ORIGIN"
        try:
            loopback = self.listen is None or ipaddress.ip_address(self.listen[0]).is_loopback
        except ValueError:
            loopback = True
        if self.cert is None or loopback:
            return "LOOPBACK_ALONE"
        return "CERTIFICATE_NOT_READ" if self.facts is None else None

    def machine_reasons(self):
        """ADR-0029 J-4: each reason for which a system is not offered, and not the first alone, by which
        machine_offered refuses: [(the system, in words - None: every system -, the reason's words)]. K-2: what
        is wrong with the certificate too, where the console is reached on its machine alone or by a proxy."""
        every, names = self.console_refused(), machine.offered(self.facts) if self.facts is not None else []
        found = [(None, every)] if every else []
        if self.facts is not None and not names:
            found.append((None, "NO_ADDRESS"))
        elif self.facts is None and self.cert is not None and every != "CERTIFICATE_NOT_READ":
            found.append((None, "CERTIFICATE_NOT_READ"))
        if self.bundle is None:
            found.append((words.MACHINE_LINUX, self.bundle_said or "NO_BUNDLE"))
        if self.windows is None:
            found.append((words.MACHINE_WINDOWS, self.windows_said or "NO_WINDOWS_BUNDLE"))
        if names and not machine.offered_names(self.facts):   # G-5
            found.append((words.MACHINE_WINDOWS, "WINDOWS_NO_NAME"))
        return [(system, getattr(words, key)) for system, key in found]

    def machine_offered(self, system="linux"):
        """ADR-0007 decisions 4, 5 and A-1: the addresses a script may be made for - the names the served
        certificate holds, of their closed form, no loopback - or machine.Refused with the key of its words. Nothing
        of a request is read here. For Windows (ADR-0010 F-2, F-3, G-5, G-6): the Windows endpoint's bundle held, and
        the certificate's names alone, no address by number; an authority's certificate is taken (G-6)."""
        refused = self.console_refused()
        if refused is not None:
            raise machine.Refused(refused)
        if system == machine.WINDOWS_SYSTEM:
            if self.windows is None:
                raise machine.Refused(self.windows_said or "NO_WINDOWS_BUNDLE")
        elif self.bundle is None:
            raise machine.Refused(self.bundle_said or "NO_BUNDLE")
        offered = machine.offered(self.facts)
        if system == machine.WINDOWS_SYSTEM:   # G-5: names alone
            if offered and not machine.offered_names(self.facts):
                raise machine.Refused("WINDOWS_NO_NAME")
            offered = machine.offered_names(self.facts)
        if not offered:
            raise machine.Refused("NO_ADDRESS")
        return offered

    def machine_script(self, address, many=False):
        """The script for a machine to reach this console at an address its certificate names (A-1); many: the one
        made for many machines (ADR-0030 decision 3)."""
        if address not in self.machine_offered():
            raise machine.Refused("ADDRESS_NOT_OFFERED")
        return machine.make(address, self.listen[1], self.facts, self.bundle, many=many)

    def machine_download(self, request, form, seat):
        """ADR-0007 decision 4: the script, to download, for an address offered - one machine's, or (many=1, ADR-0030
        decision 3) the one made for many. Neither holds a token."""
        if seat.role not in CAN["token_add"]:
            raise HTTPException(403)
        many = request.query_params.get("many") == "1"
        try:
            script = self.machine_script(request.query_params.get("address", "")[:store.NAME], many=many)
        except machine.Refused:
            raise HTTPException(404) from None
        return Response(script.encode("ascii"), media_type="text/x-shellscript; charset=us-ascii", headers={
            "content-disposition": "attachment; filename=%s" % (   # ADR-0030 B-6: a name of its own
                machine.MANY_NAME if many else machine.SCRIPT_NAME)})

    def windows_script(self, address, token, many=None):
        """ADR-0010 F-2: the script for a Windows machine to reach this console at an address its certificate names
        (A-1), carrying the token given; many: (machines, days), the key's (ADR-0030 decision 4)."""
        if address not in self.machine_offered(machine.WINDOWS_SYSTEM):
            raise machine.Refused("ADDRESS_NOT_OFFERED")
        return machine.windows_script(address, self.listen[1], self.facts, self.windows, token, many=many)

    def made_for_many(self, seat, digest, at):
        """ADR-0030 A-4: (machines, days) of the tenant's good token of that digest, as the store holds them, where it
        was made for many; None for one machine's. Its time tells the two apart: one machine's is good for
        MACHINE_HOURS, a key for a day at the least. machine.Refused where the store holds it as good no more."""
        after = None
        while True:
            held = self.store.tokens(seat.tenant, at, good=True, after=after, limit=store.BATCH)
            for token in held:
                if token["digest"] == digest:
                    days = round((seconds(token["ends"]) - seconds(token["made"])) / 86400)
                    return (token["uses"], days) if days else None
            if len(held) < store.BATCH:
                raise machine.Refused("TOKEN_NOT_HELD")
            after = held[-1]["digest"]

    def windows_download(self, request, form, seat):
        """ADR-0010 F-2: the script for Windows, given as a file, the same bytes as the page shows: posted with the
        session's value against forged posts, by an administrator of the tenant whose token for one machine it
        carries - good, made for Windows (an address and no fetch key) - and of the address it was made for. Any
        other: 404, the same for a token of another tenant as for none. A key for many (ADR-0030): the script made for
        many, its count and days read of the store, never of the request."""
        self.check_post(request, form, seat.form)
        if seat.role not in CAN["token_add"]:
            raise HTTPException(403)
        tenant, _dot, secret = field(form, "token", 200).partition(".")
        address = field(form, "address", store.NAME)
        if tenant != seat.tenant or not TOKEN.match(secret):
            raise HTTPException(404)
        held = self.store.windows_token(seat.tenant, store.digest_of(secret), now())
        if held is None or held["address"] != address:
            raise HTTPException(404)
        try:
            many = self.made_for_many(seat, held["digest"], now())
            script = self.windows_script(address, "%s.%s" % (seat.tenant, secret), many)
        except machine.Refused:
            raise HTTPException(404) from None
        self.store.record_add(seat.tenant, seat.account, words.record_windows_script_given(held["digest"][:MARK],
                                                                                          address), now())
        return Response(script.encode("ascii"), media_type="application/octet-stream", headers={
            "content-disposition": 'attachment; filename="%s"' % (
                machine.WINDOWS_SCRIPT_NAME if many is None else machine.WINDOWS_MANY_NAME)})


    def record(self, request, form, seat):
        before = seq_param(request, "before")
        rows = self.store.record(seat.tenant, newest=True, before=before, limit=PAGE + 1)
        return self.record_shown(seat, "record", "/record", rows, before, (
            lambda after, limit: self.store.record_check(seat.tenant, after=after, limit=limit)))

    def provider_record(self, request, form, seat):
        """A-7: the installation's own record, the operators' to read, checked as the Record page checks a
        tenant's."""
        before = seq_param(request, "before")
        rows = self.store.installation_record(newest=True, before=before, limit=PAGE + 1)
        return self.record_shown(seat, "provider-record", "/provider/record", rows, before, (
            lambda after, limit: self.store.installation_record_check(after=after, limit=limit)))

    def record_shown(self, seat, place, base, rows, before, check):
        """ADR-0029 AA-6: a record's page - its rows as they were read, newest first, one more than the page
        shows; the entries shown checked as they were: check(after, limit) gives the problems of them."""
        more, rows = len(rows) > PAGE, rows[:PAGE]
        problems, low, high, t = [], 0, 0, seconds(now())
        if rows:
            low, high = rows[-1]["seq"], rows[0]["seq"]
            problems = check(low - 1, len(rows))
        older = base + "?" + urllib.parse.urlencode({"before": low}) if more else None
        return self.page("record.html", seat, place, rows=[dict(r, ago=ago_of(r["at"], t)) for r in rows],
                         problems=problems, low=low, high=high, older=older, paged=before is not None,
                         base=base, sections=words.ACTIVITY_SECTIONS,
                         standing=[(words.ACTIVITY_STANDING, "chain")] if problems else [])

    def accounts(self, request, form, seat):
        """The organisation's accounts; an administrator adds one, sets whether a second factor is required of
        every account (its own entry of CAN), and resets another account's second factor (A-2) - each guarded.
        ADR-0024: an administrator changes another account's role and removes another account (each its own entry
        of CAN), each guarded."""
        may = seat.role in CAN["account_add"]
        message, tone, status, act = None, "calm", 200, None
        if request.method == "POST":
            self.check_post(request, form, seat.form)
            act = field(form, "act", store.WORD)
            if seat.role not in CAN[{"require": "factor_required", "reset": "factor_reset", "role": "account_role",
                                     "remove": "account_remove"}.get(act, "account_add")]:
                raise HTTPException(403)
            name, role = field(form, "name", store.NAME), field(form, "role", store.WORD)
            password, again = field(form, "password"), field(form, "again")
            judged = self.account_act_judged(seat, form, act, name, role)   # ADR-0024 A-2: before the guard
            refused = self.guarded(request, seat, form) if act != "end" and not judged else None   # ending weakens
            if judged:                                                                             # nothing
                message, tone, status = judged
            elif refused:
                message, tone, status = refused[0], "alarm", refused[1]
            elif act == "role":   # ADR-0024 decision 3
                message, tone, status = self.role_changed(seat, name, role)
            elif act == "remove":   # ADR-0024 decisions 4 to 7
                message, tone, status = self.account_removed(seat, form, name)
            elif act == "end":   # ADR-0022 decision 14: an account's sessions ended at once, recorded
                try:
                    if self.store.account(seat.tenant, name) is None:
                        raise store.Unknown("no such account")
                    self.store.sessions_end(seat.tenant, name, now(), (seat.account, words.record_sessions_ended(name)))
                except store.StoreError as exc:
                    message, tone, status = not_known(exc, words.ACCOUNT_NOT_HELD), "alarm", 400
                else:
                    message = words.SESSIONS_ENDED
            elif act == "provider":   # ADR-0022 decision 12: made first, marked to come by the provider
                provider_name = field(form, "provider_name", store.NAME).strip()
                message = account_name_problem(name) or name_problem(provider_name) or (
                    None if role in store.ROLES else words.ROLE_WRONG)
                if message is None:
                    try:   # no password anyone knows: a digest of random bytes, as ACCOUNTS requires one
                        self.store.account_add_provider(seat.tenant, name, role, provider_name, kdf(),
                                                        secrets.token_hex(SALT_BYTES), secrets.token_hex(32), now(),
                                                        (seat.account, words.record_provider_account(
                                                            name, role, provider_name)))
                    except store.StoreError as exc:
                        message, tone, status = not_known(exc, words.ACCOUNT_PROVIDER_HELD), "alarm", 400
                    else:
                        message = words.ACCOUNT_PROVIDER_ADDED
                else:
                    tone, status = "alarm", 400
            elif act == "unbind":   # ADR-0022 A-10: after an issuer's change, one account at a time, recorded
                try:
                    self.store.account_unbind(seat.tenant, name, now(), (seat.account, words.record_unbound(name)))
                except store.StoreError as exc:
                    message, tone, status = not_known(exc, words.ACCOUNT_NOT_HELD), "alarm", 400
                else:
                    message = words.ACCOUNT_UNBOUND
            elif act == "way":   # ADR-0022 decision 11: break-glass marked, or the mark taken away, in one write
                way = "break-glass" if field(form, "glass", 8) == "on" else "local"
                try:
                    self.store.account_way_set(seat.tenant, name, way, now(), (seat.account, words.record_way(
                        name, way)))
                except store.StoreError as exc:
                    message, tone, status = not_known(exc, words.BREAK_GLASS_REFUSED), "alarm", 400
                else:
                    message = words.BREAK_GLASS_DONE
            elif act == "require":   # ADR-0008 decision 6, D-20: the organisation's setting
                required = field(form, "required", 8) == "on"
                self.store.tenant_factor(seat.tenant, required, now(),
                                         (seat.account, words.record_factor_required(required)))
                message = words.REQUIRED_SET
            elif act == "reset":     # A-2: another account's second factor, reset by an administrator
                try:
                    if name == seat.account:
                        raise store.StoreError("its own")
                    self.store.factor_off(seat.tenant, name, now(),
                                          (seat.account, words.record_factor_reset(name, seat.account)))
                except store.BreakGlass:   # ADR-0022 decision 11: never the last way in
                    message, tone, status = words.BREAK_GLASS_REFUSED, "alarm", 400
                except store.StoreError as exc:
                    message, tone, status = not_known(exc, words.ACCOUNT_NOT_HELD), "alarm", 400
                else:
                    message = words.FACTOR_RESET
            else:
                message = account_name_problem(name) or (None if role in store.ROLES else words.ROLE_WRONG) or (
                    password_problem(password, again))
                if message is None:
                    salt = secrets.token_hex(SALT_BYTES)
                    digest = password_digest(password, salt)
                    try:
                        self.store.account_add(seat.tenant, name, role, kdf(), salt, digest, now(),
                                               (seat.account, words.record_account_added(name, role)))
                    except store.StoreError as exc:
                        message, tone, status = not_known(exc, words.ACCOUNT_HELD), "alarm", 400
                    else:
                        message = words.ACCOUNT_ADDED
                else:
                    tone, status = "alarm", 400
        first = name_param(request, "after")
        rows = self.store.accounts(seat.tenant, after=first, limit=PAGE + 1)
        more, rows = len(rows) > PAGE, rows[:PAGE]
        after = "/accounts?" + urllib.parse.urlencode({"after": rows[-1]["name"]}) if more else None
        ways = self.store.account_ways(seat.tenant, [r["name"] for r in rows])   # ADR-0022: how each signs in
        rows = [dict(r, **ways.get(r["name"], {"way": "local", "provider_name": None, "bound": None})) for r in rows]
        return self.page("accounts.html", seat, "accounts", status, rows=rows, may=may, roles=store.ROLES,
                         message=message, tone=tone, more=after, plain=self.plain(),
                         # ADR-0029 AA-3: counted over the rows read here alone; whole: they are all of them
                         administrators=sum(1 for r in rows if r["role"] == "administrator"),
                         whole=first is None and not more, paged=first is not None,
                         sections=words.ACCOUNTS_SECTIONS,
                         refused_act=(act or "add") if status != 200 else None,
                         required=bool(self.store.tenant(seat.tenant)["factor"]))

    @staticmethod
    def account_act_judged(seat, form, act, name, role):
        """ADR-0024 Amendment A-1, A-2: the refusals of the role's act and the removal's act that read nothing of the
        store, judged before the guard - so that no password is counted, no code and no spare code is spent and no
        fresh mark is used on them: a role that is none of the three; the name's form, judged as the store judges it
        (1 to store.NAME bytes of UTF-8); the account that asks; the name typed again not the same. (message, tone,
        status), or None for every other act and where the act may go on to the guard."""
        if act not in ("role", "remove"):
            return None
        if act == "role" and role not in store.ROLES:
            return words.ROLE_WRONG, "alarm", 400
        try:
            size = len(name.encode("utf-8"))
        except UnicodeEncodeError:
            size = 0
        if not 0 < size <= store.NAME:
            return words.ACCOUNT_NAME_FORM, "alarm", 400
        if name == seat.account:
            return (words.ROLE_SELF if act == "role" else words.REMOVE_SELF), "alarm", 400
        if act == "remove" and field(form, "again_name", store.NAME) != name:
            return words.REMOVE_NAME_DIFFERS, "alarm", 400
        return None

    def role_changed(self, seat, name, role):
        """ADR-0024 decisions 3, 8: another account's role changed - refused, each in its own words, nothing written:
        the account that asks, one not held, one that comes by the provider, one that would leave no administrator that
        holds a password (A-4), or no break-glass administrator; the same role is said, nothing written; else one write:
        the role, every session of the account ended, and the record's line with the role before and after. The
        refusals that read nothing of the store are judged before the guard (account_act_judged, A-2); an error of the
        store's write is answered in words (A-1). (message, tone, status)"""
        try:
            before = self.store.account_role_set(seat.tenant, name, role, now(), (
                seat.account, lambda held, ended: words.record_role_set(name, held, role, ended)), by_hand=True)
        except store.Unknown:
            return words.ACCOUNT_NOT_HELD, "alarm", 400
        except store.ByProvider:
            return words.ROLE_BY_PROVIDER, "alarm", 400
        except store.LastAdministrator:
            return words.LAST_ADMINISTRATOR, "alarm", 400
        except store.BreakGlass:   # ADR-0022 decision 11, kept as built
            return words.BREAK_GLASS_REFUSED, "alarm", 400
        except (store.NotServed, store.Busy):   # decision 10: ADR-0023's page, as for every act
            raise
        except store.StoreError as exc:   # A-1: never the fault page
            return self.account_act_failed(exc)
        return (words.ROLE_SAME if before is None else words.ROLE_CHANGED), "calm", 200

    def account_removed(self, seat, form, name):
        """ADR-0024 decisions 4 to 8: another account removed, its name typed again - refused, each in its own words,
        nothing written: the account that asks, the name again not the same, one not held, one that would leave no
        administrator that holds a password (A-4), or no break-glass administrator; else the store's one write, and
        its answer says what ended with it and how many reading tokens of its making stay live. The box that ends
        those is on unless the form says it was shown and taken off. The refusals that read nothing of the store are
        judged before the guard (account_act_judged, A-2); an error of the store's write is answered in words (A-1).
        (message, tone, status)"""
        reading = not (field(form, "reading_box", 8) == "on" and field(form, "reading", 8) != "on")
        try:
            said = self.store.account_remove(seat.tenant, name, now(), (
                seat.account, lambda got: words.record_account_removed(name, got)), reading=reading)
        except store.Unknown:
            return words.ACCOUNT_NOT_HELD, "alarm", 400
        except store.LastAdministrator:
            return words.LAST_ADMINISTRATOR, "alarm", 400
        except store.BreakGlass:   # ADR-0022 decision 11, kept as built
            return words.BREAK_GLASS_REFUSED, "alarm", 400
        except (store.NotServed, store.Busy):   # decision 10: ADR-0023's page, as for every act
            raise
        except store.StoreError as exc:   # A-1: never the fault page
            return self.account_act_failed(exc)
        return words.removed_said(said), "calm", 200

    @staticmethod
    def account_act_failed(exc):
        """A-1: an error of the store's write on the role's act or the removal's (the database failed; another wrote
        at the same moment) - whether it was written is not known here (B-4, C-5): answered in words that say so and
        where to look, and said in the journal by its kind alone, naming no customer and no account."""
        LOG.error(words.LOG_ACCOUNT_ACT_FAILED, type(exc).__name__)
        return words.ACCOUNT_ACT_FAILED, "alarm", 400

    def password_page(self, request, form, seat):
        """ADR-0024 decision 2: a person's own password, of a seated account of an organisation that holds one (its
        way local or break-glass): asked again as every guarded act asks it, the new one twice under a new account's
        rules, never the old one; one write - a new salt, the digest, how it was made, every other session of the
        account ended, this one kept - and one line of the record that holds neither password. An account that comes
        by the provider holds no password anyone knows: the page says so and changes nothing. An operator's own
        password is not in this task: the page is not served to one."""
        if seat.operator is not None:
            raise HTTPException(404)
        holds = not seat.provider
        message, tone, status = None, "calm", 200
        if request.method == "POST":
            self.check_post(request, form, seat.form)
            refused = self.guarded(request, seat, form) if holds else (words.PASSWORD_BY_PROVIDER, 400)
            if refused:
                message, tone, status = refused[0], "alarm", refused[1]
            else:
                message, tone, status = self.password_changed(seat, field(form, "password"), field(form, "again"))
        return self.page("password.html", seat, "password", status, holds=holds, message=message, tone=tone)

    def password_changed(self, seat, password, again):
        """Decision 2: the new password judged and written by the store's one write. (message, tone, status)"""
        me = self.own(seat)
        problem = password_problem(password, again)
        if me is None:
            return words.ACCOUNT_NOT_HELD, "alarm", 400
        if problem:
            return problem, "alarm", 400
        if same(password_digest(password, me["salt"], me["kdf"]), me["digest"]):
            return words.PASSWORD_SAME, "alarm", 400
        salt = secrets.token_hex(SALT_BYTES)
        try:
            self.store.account_password_set(seat.tenant, seat.account, kdf(), salt, password_digest(password, salt),
                                            seat.digest, now(), (seat.account, lambda ended: (
                                                words.record_password_changed(seat.account, ended))))
        except store.Unknown:
            return words.ACCOUNT_NOT_HELD, "alarm", 400
        except store.ByProvider:
            return words.PASSWORD_BY_PROVIDER, "alarm", 400
        return words.PASSWORD_CHANGED, "calm", 200

    def output_page(self, request, form, seat):
        """ADR-0011 decisions 1, 2, 7: the organisation's output to a collector. Every role sees whether it is on and
        its state, never the token; its administrator alone (its own entry of CAN - a provider's operator only while
        entered as the customer's administrator) sets it, a guarded act whose line in the record never holds the
        token, and sends a trial. A console without the server's key says that it cannot be set, and why."""
        may = seat.role in CAN["output_set"]
        message, tone, status, act = None, "calm", 200, None
        if request.method == "POST":
            self.check_post(request, form, seat.form)
            if not may:
                raise HTTPException(403)
            act = field(form, "act", store.WORD)
            held = self.store.output(seat.tenant)
            if act == "trial":   # A-2: asked here, sent by the timer; the page says its answer when it has come
                refused = self.guarded(request, seat, form) if held is not None else None
                if held is None:
                    message, tone, status = words.OUTPUT_TRIAL_NONE, "alarm", 400
                elif refused:
                    message, tone, status = refused[0], "alarm", refused[1]
                else:
                    try:
                        asked = self.store.output_trial_ask(seat.tenant, now(), (seat.account, words.record_output(
                            [words.RECORD_TRIAL_ASKED])))
                    except store.Waits:   # ADR-0019 A-2: no trial while a change is being told
                        message, tone, status = words.OUTPUT_TRIAL_TOLD, "alarm", 409
                    else:
                        if asked:
                            message = words.OUTPUT_TRIAL_ASKED
                        else:
                            message, tone, status = words.OUTPUT_TRIAL_WAITS, "alarm", 409
            elif act != "set":
                raise HTTPException(400)
            elif self.sealer is None:
                message, tone, status = words.OUTPUT_NO_KEY, "alarm", 403
            else:
                refused = self.guarded(request, seat, form)
                if refused:
                    message, tone, status = refused[0], "alarm", refused[1]
                else:
                    try:
                        settings = self.output_settings(form, held, seat.tenant)
                    except output.Refused as exc:
                        message, tone, status = exc.args[0], "alarm", 400
                    else:
                        try:
                            self.store.output_set(seat.tenant, settings, now(), (seat.account, words.record_output(
                                output_changes(held, settings))))
                            message = words.OUTPUT_SET
                        except store.Waits:   # ADR-0019 decision 6: one change of the destination told at a time
                            message, tone, status = words.OUTPUT_WAITS_TOLD, "alarm", 409
                        except store.TokenNone:   # ADR-0029 AK-3, AL-2: none given, none held: never "the one held"
                            message, tone, status = words.OUTPUT_TOKEN_NEEDED_NONE, "alarm", 400
                        except store.SecretNeeded:   # ADR-0019 A-4: a secret goes only where it was entered for
                            message, tone, status = words.OUTPUT_SECRET_AGAIN, "alarm", 400
        row = self.store.output(seat.tenant)
        unopened = self.token_unopened(seat.tenant, row["token"]) if row is not None else None   # H-1
        return self.page("output.html", seat, "output", status, row=output_shown(row), may=may,
                         sealed=self.sealer is not None, message=message, tone=tone, forms=store.OUTPUT_FORMS,
                         kinds=store.DESTINATION_KINDS, sections=words.OUTPUT_SECTIONS,   # ADR-0029 AA-5
                         refused_act=act if status != 200 else None,
                         token_trouble=unopened[0] if unopened else None,   # AB-1: a name the frame does not read
                         ago=ago_of(row["sent_at"], seconds(now())) if row is not None else None,
                         standing=output_standing(row, self.sealer is not None, unopened))

    def output_settings(self, form, held, tenant):
        """Decisions 1, 2, 6: the page's settings, each judged; the token sealed at once, bound to its tenant."""
        shape = field(form, "line_form", store.WORD) or store.FORM_PRESENT   # ADR-0019 decisions 1, 7
        kind = field(form, "kind", store.WORD) or store.KIND_COLLECTOR
        if shape not in store.OUTPUT_FORMS or kind not in store.DESTINATION_KINDS:
            raise HTTPException(400)
        typed = field(form, "token", 128)
        token = self.seal_as([tenant, output.OWNER], output.token_judged(typed)) if typed else None
        if token is None and held is None:
            raise output.Refused(words.OUTPUT_TOKEN_NEEDED)
        private_ok = self.output_private_ok(tenant)
        if kind == store.KIND_RECEIVER:
            address, path = output.receiver_judged(field(form, "address", 2 * store.NAME), private_ok)
        else:
            address, path = output.address_judged(field(form, "address", store.NAME), private_ok), None
        return {"address": address, "path": path, "form": shape, "kind": kind,
                "token": token,
                "index": output.field_judged(field(form, "index", store.OUTPUT_FIELD)),
                "source": output.field_judged(field(form, "source", store.OUTPUT_FIELD)),
                "sourcetype": output.field_judged(field(form, "sourcetype", store.OUTPUT_FIELD)),
                "trust": output.trust_judged(field(form, "trust", store.TRUST_MOST)),
                "enabled": field(form, "enabled", 8) == "on", "beginning": field(form, "beginning", 8) == "on"}

    def entry_refused(self, seat, refused):
        """ADR-0029 AO-2, AO-3, AO-5, AO-6, AP-1: an operator's entry that was refused once the store was asked for it -
        (its words, the seat of the session as it is now, or None: it has ended). The store leaves every customer the
        operator is in before it writes the entry asked for, so the session is read again, and the names said with it:
        of the provider's own directory alone, no customer's store. refused: the words of the refusal; after them what
        was read of this session, and last, in every state, what may be so and this page cannot read: the operator's
        other sessions left, and the entry's line written."""
        was = seat.tenant
        try:
            row = self.store.operator_session(seat.digest)
            inside = row["tenant"] if row is not None else None
            left = was is not None and inside != was
            held = {one: self.store.customer(one) for one in ({was} if left else set()) | {inside} if one is not None}
            if None in held.values():
                raise store.Unknown("no row of that customer")
        except store.StoreError:   # rule 4: not known is said, and no customer's frame is shown as if it were
            return " ".join((refused, words.SESSION_UNREAD if was is None else words.SESSION_UNREAD_LEFT,
                             words.ENTER_MAY_BE)), (
                Seat(None, None, seat.account, None, seat.form, seat.digest, operator=seat.operator, factor=seat.factor,
                     required=True, made=seat.made))
        if row is None:   # no page of the provider's is made for it, so no customer is named
            return " ".join((refused, words.SESSION_ENDED, words.ENTER_MAY_BE)), None
        said = [refused]
        if left:
            said.append(words.SESSION_LEFT_DESTROYED if held[was]["state"] == store.DESTROYED else
                        words.session_left(held[was]["name"]))
        said.append(words.SESSION_NOWHERE if inside is None else
                    words.session_inside(held[inside]["name"], words.ROLES[row["role"]]))
        return " ".join(said + [words.ENTER_MAY_BE]), self.operator_seat(row, seat.digest, held.get(inside))

    def removal_refused(self, name, entries, left, exc):
        """ADR-0029 AO-4: the words of an operator's removal that was refused. entries: those it held as the act read
        them; left: whether one was left by the act, as the store answered - where it is not known from that, for the
        store can fail after a leaving is made, they are read again in the directory. No customer is named (rule 11)."""
        if not entries:
            return not_known(exc, words.OPERATOR_NOT_REMOVED, words.OPERATOR_REMOVAL_NOT_KNOWN)
        said = not_known(exc, words.OPERATOR_STAYS, words.OPERATOR_REMOVAL_NOT_KNOWN)
        if not left:
            try:
                now_ = self.store.operator_entries(name)
            except store.StoreError:
                return "%s %s" % (said, words.OPERATOR_LEFT_UNREAD)
            left = any(entry not in now_ for entry in entries)
        if not left and exc.unsure:
            return said
        return "%s %s" % (said, words.OPERATOR_LEFT if left else words.OPERATOR_LEFT_NONE)

    def provider_page(self, request, form, seat, said=None, opened=None):
        """ADR-0008 decisions 4 and 5, the operators' alone: every customer - its name, its suffix, its endpoints,
        how many are silent, how many alarms it holds, its first administrator's code - read customer by customer
        through each one's own calls, never by a query across them (D-10), a page at a time, searched by name;
        adding a customer, making or withdrawing its code (A-6); a new operator's code, removing an operator or
        resetting its second factor (A-2); entering a customer and leaving it (A-1). Each act in a record.
        opened (ADR-0029 AG-2): (the act asked, the customer it named) - where the answer refuses it, its own closed
        part stands open, a customer's act in that customer's part alone. AI-1: an act's answer reads the page the act
        was sent from, by the search and the place its form carries."""
        at = now()
        message, tone, status, made = None, "calm", 200, None
        if said is not None:
            message, tone, status = said
        if request.method == "POST" and said is None:
            self.check_post(request, form, seat.form)
            act = field(form, "act", store.WORD)
            if act == "leave":
                self.leave(seat.digest, seat.operator, at)   # C-2: the customer it is in now, if any
                return redirect("/provider")
            if act not in ("enter", "customer", "code", "withdraw", "operator", "operator-withdraw", "remove",
                           "reset", "private", "sso_private"):
                raise HTTPException(400)
            customer = field(form, "tenant", 32)
            # ADR-0029 AG-2: entering as an auditor is one button, with no part to open
            opened = None if act == "enter" and field(form, "role", store.WORD) != "administrator" else (act, customer)
            if store.TENANT_ID.match(customer):   # ADR-0023 F-5: by the row's state first, whatever this console holds
                removed = self.store.customer(customer)
                if removed is not None and removed["state"] in store.REMOVED:
                    return self.provider_page(request, form, seat, opened=opened,
                                              said=(words.CUSTOMER_REMOVED, "alarm", 409))
            try:
                held = self.store.tenant(customer) if store.TENANT_ID.match(customer) else None
            except store.NotServed:   # ADR-0023 decisions 4, 6: no act of a customer whose store is not served
                return self.provider_page(request, form, seat, opened=opened,
                                          said=(words.CUSTOMER_NOT_SERVED, "alarm", 503))
            except store.Busy:   # decision 6: nor of one whose store is busy - refused in words
                return self.provider_page(request, form, seat, opened=opened,
                                          said=(words.CUSTOMER_BUSY, "alarm", 503))
            if act in ("enter", "code", "withdraw", "private", "sso_private") and held is None:
                raise HTTPException(400)
            name = field(form, "name", store.NAME)
            role = field(form, "role", store.WORD)
            reason = field(form, "reason", store.REASON + 1).strip()
            if act == "enter" and role not in ENTER_ROLES:
                raise HTTPException(400)
            refused = None
            if act == "enter" and role == "administrator" and (not reason or len(reason.encode("utf-8")) > store.REASON
                                                               or any(ord(ch) < 32 or ord(ch) == 127 for ch in reason)):
                refused = (words.ENTER_REFUSED, 403)   # the whole reason is checked (A-9)
            elif (act == "enter" and role == "administrator") or act in ("customer", "code", "operator", "remove",
                                                                         "reset", "private", "sso_private"):
                refused = self.guarded(request, seat, form)
                if refused and act == "enter":
                    refused = (words.ENTER_REFUSED, refused[1])
            if refused:
                message, tone, status = refused[0], "alarm", refused[1]
            elif act == "enter":
                # A-1: one customer at a time across all its sessions - every entry left first, each leaving
                # written; then the entry, then the binding, by a write that names no customer as expected
                # C-2: one write - every entry of the operator left, each leaving written, then this entry
                kept = reason[:store.REASON] if role == "administrator" else None
                try:
                    entered = self.store.operator_enter_one(seat.digest, seat.operator, customer, role, kept, at,
                                                            seat.account, words.record_entered(seat.operator, role,
                                                                                               kept or ""),
                                                            self.left_words(seat.operator))
                except store.Removed:   # ADR-0023 F-5: detached or destroyed since the page was read
                    refusal, status = words.ENTER_REMOVED, 409
                except store.StoreError as exc:   # ADR-0023 decision 5: its record cannot be written: refused
                    refusal, status = not_known(exc, words.ENTER_FAILED, words.ENTER_NOT_KNOWN), 503
                else:
                    if entered:
                        return redirect(LANDING)   # ADR-0029 E-2
                    refusal, status = words.ENTER_MOVED, 409
                (message, seat), tone = self.entry_refused(seat, refusal), "alarm"   # AO-5: its seat as it is
                if seat is None:
                    return self.render("error.html", status, code=status, seat=None, said=message)
            elif act == "private":   # ADR-0011 A-4: a private network's address, allowed for this customer or not
                allowed = field(form, "allowed", 8) == "on"
                try:
                    self.store.output_private_set(customer, allowed, at, (seat.account, words.record_private(
                        allowed, seat.operator)))
                except store.Removed:   # ADR-0023 H-3 (S-3): detached since the page's read
                    message, tone, status = words.CUSTOMER_REMOVED, "alarm", 409
                else:
                    self.store.installation_record_add(seat.account, words.record_private_customer(
                        held["name"], allowed), at)
                    message = words.PRIVATE_SET
            elif act == "sso_private":   # ADR-0022 decision 7: a private network's address for its sign-in provider
                allowed = field(form, "allowed", 8) == "on"
                try:
                    self.store.sso_private_set(customer, allowed, at, (seat.account, words.record_sso_private(
                        allowed, seat.operator)))
                except store.Removed:   # ADR-0023 H-3 (S-3): detached since the page's read
                    message, tone, status = words.CUSTOMER_REMOVED, "alarm", 409
                else:
                    self.store.installation_record_add(seat.account, words.record_sso_private_customer(
                        held["name"], allowed), at)
                    message = words.SSO_PRIVATE_SET
            elif act == "operator-withdraw":   # B-5: a new operator's code, withdrawn on the master page
                which = field(form, "which", 64)
                try:
                    if not store.SHA256.match(which):
                        raise store.StoreError("not a code's digest")
                    self.store.operator_code_withdraw(which, at)
                except store.StoreError as exc:
                    message, tone, status = not_known(exc, words.CODE_NOT_OPEN_OPERATOR), "alarm", 400
                else:
                    self.store.installation_record_add(seat.account, words.RECORD_OPERATOR_CODE_WITHDRAWN, at)
                    message = words.CODE_WITHDRAWN
            elif act == "withdraw":
                try:
                    self.store.customer_code_withdraw(customer, at, (seat.account, words.record_code_withdrawn(
                        seat.operator)))
                except store.Removed:   # ADR-0023 H-3 (S-3): detached since the page's read, judged in the write
                    message, tone, status = words.CUSTOMER_REMOVED, "alarm", 409
                except store.Unknown:   # no code of it is open, judged in the same write
                    message, tone, status = words.CODE_NOT_OPEN, "alarm", 400
                except store.StoreError as exc:   # ADR-0029 AO-4: it can fail after the code was voided: read again
                    tone, status = "alarm", 400
                    try:
                        voided = not exc.unsure and (self.store.customer_code(customer) or {}).get("withdrawn") == at
                        message = not_known(exc, words.CODE_VOIDED if voided else words.CODE_NOT_VOIDED)
                    except store.StoreError:
                        message = words.STORE_ACT_NOT_KNOWN
                else:
                    self.store.installation_record_add(seat.account, words.record_customer_code(
                        held["suffix"], "withdrawn"), at)
                    message = words.CODE_WITHDRAWN
            elif act == "code":
                code = secrets.token_urlsafe(CODE_BYTES)
                try:
                    self.store.customer_code_make(customer, store.digest_of(code), at, self.code_ends(at), (
                        seat.account, words.record_code_made(seat.operator)))
                except store.Removed:   # ADR-0023 H-3 (S-3): detached since the page's read; AO-4: or after its line
                    message, tone, status = words.CODE_REMOVED, "alarm", 409
                except store.StoreError as exc:
                    message, tone, status = not_known(exc, words.CODE_NOT_MADE, words.CODE_NOT_KNOWN), "alarm", 400
                else:
                    self.store.installation_record_add(seat.account, words.record_customer_code(held["suffix"],
                                                                                                "made"), at)
                    made, message = customer + "." + code, words.customer_code_made(held["suffix"])
            elif act == "customer":
                suffix = field(form, "suffix", store.WORD).strip().lower() or None
                message = name_problem(name) or (words.SUFFIX_WRONG if suffix is not None and (
                    not store.SUFFIX.match(suffix) or suffix == store.PROVIDER_SUFFIX) else None)
                if message is None:
                    code, ids = secrets.token_urlsafe(CODE_BYTES), []   # B-4: one finished keeps its own id
                    try:
                        suffix = self.store.customer_add(store.new_tenant_id(), name, suffix, at,
                                                         store.digest_of(code), self.code_ends(at), ids=ids)
                    except store.NeedsDatabase:   # ADR-0023 (ruled, B): made beforehand at the machine
                        message = words.CUSTOMER_AT_THE_MACHINE
                    except store.AtItsPlace:   # ADR-0028 C-7: what was refused, never "held already"
                        message = words.CUSTOMER_AT_ITS_PLACE
                    except store.BeingMade as exc:   # C-6; D-4: the true wait
                        message = (words.CUSTOMER_BEING_MADE if exc.seconds <= store.MAKING_SECONDS else
                                   words.CUSTOMER_BEING_MADE_AHEAD)
                    except store.StoreError as exc:
                        message = not_known(exc, words.CUSTOMER_HELD)
                    else:
                        (new,) = ids
                        self.store.record_add(new, seat.account, words.record_customer_made(seat.operator), at)
                        self.store.installation_record_add(seat.account, words.record_customer_added(suffix), at)
                        made, message = new + "." + code, words.customer_added(suffix)
                if made is None:
                    tone, status = "alarm", 400
            elif act == "operator":   # A-2: a new operator by a code of its own; it chooses its name and password
                code = secrets.token_urlsafe(CODE_BYTES)
                self.store.operator_code_add(store.digest_of(code), at, self.code_ends(at), seat.operator)
                self.store.installation_record_add(seat.account, words.RECORD_OPERATOR_CODE, at)
                made, message = code, words.OPERATOR_CODE_MADE
            elif act == "remove":     # A-2: its entries left, each leaving written; then it and its sessions removed
                entries, left = [], False
                try:
                    if name == seat.operator or self.store.operator(name) is None:
                        raise store.StoreError("not another operator")
                    entries = self.store.operator_entries(name)
                    for entry in entries:   # C-2: each read as it is in its own write
                        left = bool(self.leave(entry["digest"], name, at)) or left
                    self.store.operator_remove(name, seat.operator)
                except store.StoreError as exc:   # ADR-0029 AO-4: its entries may have been left before it
                    message, tone, status = self.removal_refused(name, entries, left, exc), "alarm", 400
                else:
                    self.store.installation_record_add(seat.account, words.record_operator_removed(name), at)
                    message = words.OPERATOR_REMOVED
            else:                     # A-2: another operator's second factor reset
                try:
                    if name == seat.operator:
                        raise store.StoreError("its own")
                    self.store.operator_factor_off(name)
                except store.StoreError as exc:
                    message, tone, status = not_known(exc, words.OPERATOR_NOT_REMOVED), "alarm", 400
                else:
                    self.store.installation_record_add(seat.account, words.record_factor_reset(
                        words.operator_who(name), seat.operator), at)
                    message = words.FACTOR_RESET
        codes_skip = page_param(request, "codes")   # C-7: the codes are paged
        codes = [dict(c, state=operator_code_state(c, at), mark=c["digest"][:MARK])
                 for c in self.store.operator_codes(limit=PAGE + 1, skip=codes_skip)]
        q, place = place_asked(request, form)
        listed = self.store.directory(after=place, limit=PROVIDER_PAGE + 1, search=q)
        more, listed = len(listed) > PROVIDER_PAGE, listed[:PROVIDER_PAGE]
        rows = []

        def provider_page_read(customer):   # D-10: each customer through its own calls
            return (self.store.alarms(customer, at), self.store.open_alarms(customer),
                    self.store.output_private(customer), self.store.sso_private(customer),
                    self.store.customer_held(customer))   # ADR-0024 F-3
        got = self.apart.each("page", [e["tenant"] for e in listed if e.get("state") not in store.REMOVED],
                              provider_page_read, apart.PAGE_SECONDS, whole=apart.WHOLE_SECONDS)   # K-8 q-1
        for entry in listed:   # ADR-0023 decision 6: a deadline for each customer, four at once
            customer = entry["tenant"]
            removed = removed_said(entry)   # decision 7: said, never read, never a nought, and no act offered
            said = removed if removed is not None else self.customer_unread(customer, got[customer],
                                                                            apart.PAGE_SECONDS)
            if said is not None:   # decisions 4, 6: a row that says so, never left out, never a nought
                rows.append({"tenant": customer, "name": entry["name"], "suffix": entry["suffix"], "served": said})
                continue
            counts, alarms, private, sso_private, holds = got[customer][1]
            code = self.store.customer_code(customer)
            rows.append({"tenant": customer, "name": entry["name"], "suffix": entry["suffix"], "served": None,
                         "endpoints": counts["endpoints"], "silent": counts["silent"],
                         "alarms": words.customer_alarms(alarms["events"], alarms["findings"]),
                         "alarmed": alarms["events"] + alarms["findings"] > 0,
                         "code": code_state(code, at), "open": code_state(code, at) == "open",
                         "another": not holds and code_state(code, at) not in ("taken", "closed"),   # ADR-0024 F-3
                         "private": private, "sso_private": sso_private})   # ADR-0022 decision 7
        after = "/provider?" + urllib.parse.urlencode(dict({"after": listed[-1]["name"]}, **({"q": q} if q else {}))) if (
            more) else None
        owed = len(self.store.owed(limit=store.BATCH))   # ADR-0023 decision 5: said while they wait
        names = {}
        findings = []
        for f in self.store.installation_findings(limit=PAGE):   # A-3: the installation's own, at the page's head
            held = names.get(f["tenant"]) or self.store.customer(f["tenant"])
            names[f["tenant"]] = held
            findings.append(dict(f, suffix=held["suffix"] if held else "-", said=words.finding_why(f["why"], store.WHY)))
        try:   # ADR-0023 F-6: the rows kept as destroyed, listed apart from the customers
            destroyed, destroyed_said = self.store.destroyed_rows(limit=PAGE), None
            beyond = self.store.destroyed_count() - len(destroyed)   # H-3 (S-7): beyond the bound, counted and said
            if beyond > 0:
                destroyed_said = words.destroyed_beyond(beyond)
        except store.StoreError:
            destroyed, destroyed_said = [], words.DESTROYED_UNREAD
        seen = [r for r in rows if r["served"] is None]
        operators = self.store.operators(limit=PAGE)
        refused_act, refused_of = opened if opened is not None and status != 200 else (None, None)
        return self.page("provider.html", seat, "provider", status, rows=rows, more=after, q=q or "", made=made,
                         # ADR-0029 AG-2: counted over the rows read here alone; whole: they are all of them
                         tally={"listed": len(rows), "read": len(seen), "alarmed": sum(r["alarmed"] for r in seen),
                                "silent": sum(r["silent"] > 0 for r in seen)},
                         whole=place is None and q is None and not more, after_given=place or "",
                         sections=words.PROVIDER_SECTIONS, refused_act=refused_act, refused_of=refused_of,
                         owed=owed, findings=findings, destroyed=destroyed, destroyed_said=destroyed_said,
                         fell=self.started.fell if self.started else [],   # ADR-0013: this start's alarms
                         operators=operators, operators_most=len(operators) >= PAGE, message=message, tone=tone,
                         codes=codes[:PAGE], codes_more="/provider?" + urllib.parse.urlencode(
                             {"codes": codes_skip + PAGE}) if len(codes) > PAGE else None)

    # ADR-0012: groups, policies, and the page of settings

    def groups_page(self, request, form, seat, said=None):
        """Decision 1: the organisation's groups - `all` first - each with its endpoints and the policy in force;
        its administrator makes one, a guarded act. said: (message, tone, status) of an act done on a group's page
        that left no group to show (a group removed)."""
        may = seat.role in CAN["group_set"]
        message, tone, status = said or (None, "calm", 200)
        if request.method == "POST" and said is None:
            self.check_post(request, form, seat.form)
            if not may:
                raise HTTPException(403)
            if field(form, "act", store.WORD) != "make":
                raise HTTPException(400)
            message, tone, status = self.group_made(request, form, seat)
        t = seconds(now())
        # U-4: by the read the Endpoints page makes of them, bound to the tenant (rule 11); not read, it is said
        said_ = self.part_read(lambda: self.places_counted(seat)["policies"], words.LOG_GROUPS_UNREAD,
                               stop=store.Busy)
        rows = [dict(g, href=group_at(g["id"]), listed=fleet_at(None, g["id"]),
                     ago=made_ago(g["policy_made"], t),
                     says=None if said_ is None else group_says(g["id"], said_))
                for g in self.store.group_list(seat.tenant)]
        return self.page("groups.html", seat, "groups", status, rows=rows, may=may, message=message, tone=tone,
                         head=words.fleet_count(words.GROUPS_LIST, len(rows)), read=said_ is not None,
                         refused_act=status != 200)

    def group_made(self, request, form, seat):
        refused = self.guarded(request, seat, form)
        if refused:
            return refused[0], "alarm", refused[1]
        try:
            name = whole(form, "name", store.NAME, words.GROUP_NAME).strip()
        except policy.Refused as exc:
            return exc.lines[0], "alarm", 400
        reason, problem = reason_of(form)
        problem = problem or name_problem(name)
        if problem:
            return problem, "alarm", 400
        try:
            self.store.group_add(seat.tenant, secrets.token_hex(16), name, now(),
                                 (seat.account, words.record_group_made(name, reason)))
        except store.StoreError as exc:
            return not_known(exc, words.GROUP_HELD), "alarm", 400
        return words.group_made(name), "calm", 200

    GROUP_ACTS = ("rename", "remove", "switch", "threshold", "add", "remove-rule", "beat", "back", "copy",
                  "place-add", "place-change", "place-remove",   # ADR-0014 E-5 (P4.4): a group's protected places
                  "notices")   # ADR-0015 decision 2 (P4.5): what a person is shown

    GROUP_ACTS_AT = ("rename", "remove", "remove-rule", "back", "copy", "place-change", "place-remove")
    # V-6: those whose part is on the page only where the group holds what they act on; the others' always is

    def group_page(self, request, form, seat):
        """Decisions 1 to 6: one group - its endpoints and what each said of its policy, when, and whether it is
        silent (A-6), its policy in force (the rules it turns off with the reason given, its thresholds, the rules it
        adds, the agent's beat), the engine's catalog beside it, and its history. Its administrator renames it,
        removes it while it holds no endpoint, and makes its next policy - a rule switched, a threshold set, a rule
        added by the engine's form or removed, the beat set, a way back to an earlier one, or its policy copied to
        another group - each a guarded act, judged by the engine before it is kept (decision 4, A-1), with a reason
        where a rule goes off or away."""
        gid = request.query_params.get("id", "")
        group = self.group_of(seat, gid)
        may = seat.role in CAN["policy_set"]
        message, tone, status, lines, confirm, act = None, "calm", 200, [], None, None
        if request.method == "POST":
            self.check_post(request, form, seat.form)
            if not may:
                raise HTTPException(403)
            act = field(form, "act", store.WORD)
            if act not in self.GROUP_ACTS:
                raise HTTPException(400)
            refused = self.guarded(request, seat, form)
            if refused:
                message, tone, status = refused[0], "alarm", refused[1]
            else:
                try:
                    message, lines = self.group_act(seat, group, act, form)
                except policy.Ended as exc:   # A-1: a finding of the tenant's, a line of the server's log
                    removed = getattr(exc, "removed", False)   # C-13: said removed only where it was
                    LOG.error(words.LOG_JUDGING_ENDED if removed else words.LOG_JUDGING_ENDED_LEFT, self.judge.seconds)
                    self.store.judging_ended(seat.tenant, words.judging_ended_said(self.judge.seconds, seat.account,
                                                                                   removed), now())
                    message, tone, status, lines = words.POLICY_REFUSED, "alarm", 400, exc.lines
                except Asked as exc:   # ADR-0014 G-5, I-6, I-7: the confirmation, as ADR-0013 A-1's, asked by a refusal
                    message, tone, status, lines, confirm = " ".join(exc.lines), "alarm", 409, [], exc.confirm
                except policy.Refused as exc:
                    message, tone, status, lines = words.POLICY_REFUSED, "alarm", 400, exc.lines
                except store.Stale:
                    message, tone, status = words.POLICY_STALE, "alarm", 409
                except store.StoreError as exc:
                    message, tone, status = not_known(exc, words.GROUP_ACT_REFUSED), "alarm", 400
                else:
                    if act == "remove":
                        return self.groups_page(request, None, seat, said=(message, "calm", 200))
            group = self.group_of(seat, gid)
        in_force = self.store.policy(seat.tenant, group["id"]) if group["number"] else None
        doc = policy.read(in_force["document"]) if in_force is not None else policy.empty()
        offs = in_force["offs"] if in_force is not None else {}
        before = seq_param(request, "before")
        history = self.store.policies(seat.tenant, group["id"], before=before, limit=PAGE + 1)
        older = group_at(group["id"], "history", before=history[PAGE - 1]["number"]) if (
            len(history) > PAGE) else None
        at = now()
        t = seconds(at)
        among, name = request.query_params.get("among"), name_param(request, "after")
        after = (among, name) if among in store.ENDPOINTS_FIRST and name else None
        held, more = self.fleet_page(seat, at, after=after, group=group["id"])   # U-5: the Endpoints list's
        seen = self.places_counted(seat, group["id"], {e["name"] for e in held})   # E-4: from what each said
        counts = {only: self.store.endpoints(seat.tenant, at=at, only=only, group=group["id"], limit=1,
                                             count=True)   # rule 4: of the whole group, whatever page is shown
                  for only in ("silent", "broken")}
        shown_ = document_shown(doc, offs)
        places = [dict(p, key=place_key(p)) for p in doc.get(policy.PLACES) or ()]
        others = [g for g in self.store.group_list(seat.tenant) if g["id"] != group["id"]]
        own, history = group["id"] != store.ALL, history[:PAGE]
        acts = [one for one, stands in (   # V-6: the acts whose part is on the page: where the link may lead
            ("rename", own), ("remove", own and not group["endpoints"]), ("remove-rule", doc["added"]),
            ("back", history), ("copy", in_force is not None and others), ("place-change", places),
            ("place-remove", places)) if stands]
        acts = acts + [one for one in self.GROUP_ACTS if one not in self.GROUP_ACTS_AT] if may else []
        off = sum(1 for rule in shown_["catalog"] if rule["off"] or rule["yaml_off"])
        return self.page("group.html", seat, "group", status, group=group, may=may, message=message, tone=tone,
                         lines=lines, shown=shown_, in_force=in_force, history=history,
                         rules_on=len(shown_["catalog"]) - off, rules_off=off,
                         older=older, history_paged=before is not None, confirm=confirm, places=places,
                         members=self.endpoint_rows(seat, held, seen, t), members_paged=after is not None,
                         members_more=group_at(group["id"], "endpoints", among=held[-1]["first"],
                                               after=held[-1]["name"]) if more else None,
                         members_first=group_at(group["id"], "endpoints"), listed=fleet_at(None, group["id"]),
                         sections=words.GROUP_SECTIONS, ago=made_ago(group["policy_made"], t),
                         standing=group_standing(counts, seen, shown_["strange"]),
                         refused_act=act if status != 200 and not confirm and act in acts else None, acts=acts,
                         unwatched=seen["count"], unsaid=seen["unsaid"], counted=seen["total"], apart=seen["apart"],
                         names_choices=words.PLACE_NAMES_CHOICES, systems=policy.SYSTEMS,
                         others=others,
                         here=group_at(group["id"]), forms=policy.choices(),
                         rules=sorted(set(r["id"] for r in policy.catalog()) | set(a["id"] for a in doc["added"])),
                         beat_least=agent.BEAT_LEAST, beat_most=agent.BEAT_MOST, all_id=store.ALL,
                         notices=policy.setting_of(doc))   # ADR-0015 decision 2

    def group_of(self, seat, gid):
        group = next((g for g in self.store.group_list(seat.tenant) if g["id"] == gid), None) if (
            store.GROUP_ID.match(gid)) else None
        if group is None:
            raise HTTPException(404)
        return group

    def group_act(self, seat, group, act, form):
        """One act of a group's page, its guard passed: (the words of success, the engine's lines); else
        policy.Refused (the engine's words, or the console's), store.Stale or a store.StoreError. A-2: the policy in
        force is read once, here: it serves the document the change is built on, the number it follows and the
        record's word before; a field past its bound is refused, never cut (A-5)."""
        reason, problem = reason_of(form)
        if problem:
            raise policy.Refused([problem])
        at = now()
        in_force = self.store.policy(seat.tenant, group["id"])   # A-2: the one read
        word = in_force["word"] if in_force is not None else store.NO_POLICY
        if act == "rename":
            name = whole(form, "name", store.NAME, words.GROUP_NAME).strip()
            if name_problem(name):
                raise policy.Refused([name_problem(name)])
            self.store.group_rename(seat.tenant, group["id"], name, at, (seat.account, words.record_group_renamed(
                group["name"], name, word, reason)))
            return words.group_renamed(name), []
        if act == "remove":
            self.store.group_remove(seat.tenant, group["id"], at, (seat.account, words.record_group_removed(
                group["name"], word, reason)))
            return words.group_removed(group["name"]), []
        doc = policy.read(in_force["document"]) if in_force is not None else policy.empty()
        if act == "copy":   # decision 1: the roadmap's rollout in stages - this group's policy, another's next
            target = next((g for g in self.store.group_list(seat.tenant) if g["id"] == whole(
                form, "group", 32, words.POLICY_COPY_TO) and g["id"] != group["id"]), None)
            if target is None:
                raise policy.Refused([words.GROUP_NOT_HELD])
            if in_force is None:
                raise policy.Refused([words.POLICY_NONE_TO_COPY])
            return self.policy_made(seat, target, self.store.policy(seat.tenant, target["id"]), doc, reason, "copy",
                                    in_force["word"], group["name"], form=form)
        if act == "back":   # decision 3: a way back is a new policy holding an old one's document
            number = whole(form, "number", 18, words.POLICY_WORD)
            old = self.store.policy(seat.tenant, group["id"], int(number)) if SEQ.match(number) else None
            if old is None:
                raise policy.Refused([words.POLICY_NOT_HELD])
            return self.policy_made(seat, group, in_force, policy.read(old["document"]), reason, "back", old["word"],
                                    form=form)
        if act == "switch":
            status = whole(form, "status", 8, words.POLICY_STATUS)
            if status not in policy.STATUSES:
                raise policy.Refused([words.policy_form_wrong(words.POLICY_OVERLAY)])
            new = policy.switched(doc, whole(form, "rule", store.WORD, words.POLICY_RULE).strip(), status)
        elif act == "threshold":
            value = whole(form, "value", 18, words.POLICY_THRESHOLD_VALUE).strip()
            if value and not SEQ.match(value):
                raise policy.Refused([words.THRESHOLD_WRONG])
            new = policy.threshold(doc, whole(form, "rule", store.WORD, words.POLICY_RULE).strip(),
                                   whole(form, "name", store.WORD, words.POLICY_THRESHOLD_NAME).strip(),
                                   int(value) if value else None)
        elif act == "add":   # decision 4: a rule is added by the engine's form alone, never as a file
            answers = {k: whole(form, k, policy.TEXT_MOST, words.FORM_FIELDS[k]).strip()
                       for k in policy.ADDED_KEYS if k != "values"}
            answers["values"] = policy.split(whole(form, "values", policy.VALUES_TEXT_MOST, words.FORM_VALUES))
            new = policy.added(doc, answers)
        elif act == "remove-rule":
            rid = whole(form, "rule", store.WORD, words.POLICY_RULE).strip()
            if rid not in [a["id"] for a in doc["added"]]:
                raise policy.Refused([words.RULE_NOT_ADDED])
            new = policy.removed(doc, rid)
        elif act in ("place-add", "place-change", "place-remove"):   # ADR-0014 E-5 (P4.4)
            new = self.place_act(seat, group, act, form, doc, word, reason)
        elif act == "notices":   # ADR-0015 decision 2: what a person is shown; less than before is a hole
            level = whole(form, "level", 8, words.NOTICES_LEVEL).strip()
            places = whole(form, "places", 8, words.NOTICES_PLACES).strip()
            if level not in dict(words.NOTICE_LEVELS) or places not in dict(words.NOTICE_PLACES):
                raise policy.Refused([words.NOTICES_WRONG])
            new = policy.notices_set(doc, level, places == "always")
        else:
            value = whole(form, "beat", 8, words.POLICY_BEAT).strip()
            if value and not SEQ.match(value):
                raise policy.Refused([words.policy_form_wrong(words.POLICY_AGENT)])
            new = policy.beat(doc, int(value) if value else None)
        return self.policy_made(seat, group, in_force, new, reason, "change", form=form)

    def place_act(self, seat, group, act, form, doc, word, reason):
        """ADR-0014 E-5 (P4.4): a protected place added (its label, its system, its whole path, whether the names
        inside it leave - kept unless said), changed (its path, or its names) or taken away: the group's next document,
        which policy_made judges whole by the engine (the place's form is the engine's to judge) before anything is
        kept; what it asks before (G-5, I-6) is policy_made's. P4.4b (I-6): the label typed is composed (Unicode NFC)
        before it is judged."""
        named = policy.places_of(doc)
        if act == "place-add":
            system = whole(form, "system", 16, words.PLACE_SYSTEM).strip()
            label = unicodedata.normalize("NFC", whole(form, "label", policy.PLACE_TEXT_MOST, words.PLACE_LABEL).strip())
            if (system, label) in named:
                raise policy.Refused([words.PLACE_HELD])
        else:
            system, _colon, label = whole(form, "place", policy.PLACE_TEXT_MOST + 16, words.PLACE_WHICH).partition(":")
            if (system, label) not in named:
                raise policy.Refused([words.PLACE_NOT_HELD])
        if act == "place-remove":
            return policy.place_taken(doc, system, label)
        if system not in policy.SYSTEMS:
            raise policy.Refused([words.policy_form_wrong(words.PLACE_SYSTEM)])
        path = whole(form, "path", policy.PLACE_TEXT_MOST, words.PLACE_PATH)
        names = whole(form, "names", 8, words.PLACE_NAMES).strip() or "kept"
        if names not in ("kept", "leave"):
            raise policy.Refused([words.PLACE_NAMES_WRONG])
        return policy.place_put(doc, {"label": label, "names_leave": names == "leave", "path": path, "system": system})

    def asked_before(self, seat, group, in_force, before, formed, form):
        """ADR-0014 G-5, I-6, I-7 (P4.4b): what a change asks before it is judged, whatever act made it - a place added, a
        way back or a copy. A group's first place: its endpoints that have not said their places, counted. A label that
        holds a mark that joins a letter, new to the group: its endpoints whose engine does not take such a label,
        counted. Where any is counted the change is refused (Asked) in words that say so, until the value that refusal
        made comes back with the act - made from the organisation, the session, the group, the policy in force, the
        very document and the counts (ADR-0013 A-1, C-2), good once."""
        asks, counts = [], []
        if not before.get(policy.PLACES) and formed.get(policy.PLACES):
            unsaid = self.places_unsaid(seat, group["id"])
            if unsaid:
                asks.append(words.places_first_asks(unsaid))
                counts.append(["unsaid", unsaid])
        was = policy.places_of(before)
        marked = sorted({p["label"] for p in formed.get(policy.PLACES) or () if (p["system"], p["label"]) not in was
                         and any(unicodedata.category(c)[0] == "M" for c in p["label"])})
        if marked:
            older = self.engines_before(seat, group["id"])
            if older:
                asks.append(words.labels_marks_asks(older, marked))
                counts.append(["before", older])
        if policy.NOTICES not in before and policy.NOTICES in formed:   # ADR-0015 decision 2, as G-5 asks
            unsaid = self.store.notices_unsaid(seat.tenant, group["id"])
            if unsaid:
                asks.append(words.notices_first_asks(unsaid))
                counts.append(["notices", unsaid])
        if not asks:
            return
        what = ["policy", group["id"], in_force["word"] if in_force is not None else store.NO_POLICY,
                policy.canonical(formed)]
        if self.confirmed(form, seat, "policy", what, counts):
            return
        asked, own = Asked(asks), GROUP_FIELDS.get(field(form, "act", store.WORD), ())
        asked.confirm = {"notices": [c[0] for c in counts] == ["notices"],   # P4.5b (A-10, Q-4): its own words
                         # ADR-0029 V-3: a copy's stands on another group's page: whose policy is replaced
                         "into": group["name"] if field(form, "act", store.WORD) == "copy" else None,
                         "value": self.confirm_value(seat, "policy", what, counts),
                         "fields": [(k, v) for k, v in sorted((form or {}).items()) if isinstance(v, str) and (
                             k == "act" or k in own)],   # X-2: the act's own fields alone
                         "reason": field(form, "reason", store.REASON + 1)}
        raise asked

    def engines_before(self, seat, gid):
        """ADR-0014 I-6: the group's endpoints whose engine, as each said it, does not take a label that holds a mark."""
        count, after = 0, None
        while True:
            rows = self.store.places_overview(seat.tenant, group=gid, after=after, limit=store.BATCH_MOST)
            count += sum(1 for r in rows if not takes_marks(r["engine"]))
            if len(rows) < store.BATCH_MOST:
                return count
            after = rows[-1]["name"]

    def places_unsaid(self, seat, gid):
        """ADR-0014 G-5: the group's endpoints that have not said their places (an agent before 0.20.0 says nothing of
        them), counted from what each said."""
        count, after = 0, None
        while True:
            rows = self.store.places_overview(seat.tenant, group=gid, after=after, limit=store.BATCH_MOST)
            count += sum(1 for r in rows if r["places"] is None)
            if len(rows) < store.BATCH_MOST:
                return count
            after = rows[-1]["name"]

    def named_places(self, seat, gid, word):
        """ADR-0014 E-4 (P4.4): the places the group's policy in force (word) names, {system: [place]} - read once for
        a word and kept, bounded, under the tenant's own key; {} for a group that has none (`none`)."""
        if not word or word == store.NO_POLICY:
            return {}
        key = (seat.tenant, gid, word)
        with self.named_lock:
            if key in self.named_kept:
                return self.named_kept[key]
        held = self.store.policy(seat.tenant, gid)
        named = {}
        if held is not None and held["word"] == word:
            for p in policy.read(held["document"]).get(policy.PLACES) or ():
                named.setdefault(p["system"], []).append(p)
        else:
            return named   # another was made meanwhile: not kept under this word
        with self.named_lock:
            if len(self.named_kept) >= NAMED_KEPT_MOST:
                self.named_kept.clear()
            self.named_kept[key] = named
        return named

    def places_counted(self, seat, gid=None, names=()):
        """ADR-0014 E-4 (P4.4): of the tenant's endpoints - of one group where gid is given - from what each said:
        {total, count: those with a protected place not watched (places_seen), unsaid: those that never said their
        places, rows: {name: places_seen} for the names given alone}. ADR-0029 U-4, U-5: and by the same read
        policies, {a group's id: {a state of policy_shown: how many of its endpoints stand so}}, and refusals,
        how many keep the word of a policy as refused, or say that the rules in force are not the policy's. V-4,
        W-3 (rule 4): one that says that is counted "not_policy" there, whatever word it holds."""
        words_of = {g["id"]: g["word"] for g in self.store.group_list(seat.tenant)}
        out = {"total": 0, "count": 0, "unsaid": 0, "apart": 0, "before": 0, "rows": {}, "policies": {},
               "refusals": 0}
        after = None
        while True:
            rows = self.store.places_overview(seat.tenant, group=gid, after=after, limit=store.BATCH_MOST)
            doubted = [r["name"] for r in rows if r["refused"] is not None]   # V-4: why, read of these alone
            said = self.store.policy_states(seat.tenant, doubted) if doubted else {}
            for r in rows:
                named = self.named_places(seat, r["group"], words_of.get(r["group"])) if (
                    r["group"] in words_of) else {}
                seen = places_seen(r["places"], named, r["os"], r["more"], r["other"], r["held"],
                                   words_of.get(r["group"]), r["refused"])
                out["total"] += 1
                out["count"] += 1 if seen["count"] else 0
                out["unsaid"] += 1 if r["places"] is None else 0
                out["apart"] += 1 if seen["apart"] is not None else 0   # I-5: counted apart
                out["before"] += 1 if not takes_marks(r["engine"]) else 0   # I-6: an engine before r2.5
                out["refusals"] += 1 if r["refused"] is not None else 0
                stands = out["policies"].setdefault(r["group"], {})
                state = policy_shown(said[r["name"]])["state"] if r["name"] in said else (   # AR-1: one reading
                    policy_stands(r["held"], r["refused"], words_of.get(r["group"])))
                stands[state] = stands.get(state, 0) + 1
                if r["name"] in names:
                    out["rows"][r["name"]] = seen
            if len(rows) < store.BATCH_MOST:
                return out
            after = rows[-1]["name"]

    def policy_made(self, seat, group, in_force, new, reason, kind, from_word=None, from_group=None, form=None):
        """Decisions 3 to 5, A-1, A-2, A-4: the group's next policy, holding new, after in_force - the policy in force
        as read once by the act: a change that changes nothing refused before the engine is asked; a reason required
        where it turns a rule off or takes an added rule away; judged whole by the engine (self.judge: a child
        process, one at a time, bounded) and kept only where it accepts all of it, the store refusing (Stale) where
        in_force is no longer in force; its line in the record and its finding, with an alarm where it turns a rule
        off or takes one away. (words, lines)."""
        before = policy.read(in_force["document"]) if in_force is not None else policy.empty()
        formed = policy.form(new)
        if formed == before:
            raise policy.Refused([words.POLICY_UNCHANGED])
        holes = policy.holes(before, formed)
        if holes and not reason:
            raise policy.Refused([words.policy_reason_needed(holes)])
        self.asked_before(seat, group, in_force, before, formed, form)   # G-5, I-6, I-7: asked in words first
        judged, said = self.judged(formed, seat.tenant)
        if judged == before:
            raise policy.Refused([words.POLICY_UNCHANGED])
        number = (in_force["number"] if in_force is not None else 0) + 1
        text = policy.canonical(judged)
        word = store.policy_word(number, text)
        was = in_force["word"] if in_force is not None else store.NO_POLICY
        what = words.record_policy(group["name"], was, word, policy.holes(before, judged),
                                   policy.changes(before, judged), reason, kind, from_word, from_group)
        self.store.policy_add(seat.tenant, group["id"], number, text, now(), (seat.account, what), reason=reason,
                              offs=policy.offs(in_force["offs"] if in_force else {}, before, judged, reason),
                              kind=kind, from_word=from_word, alarm=bool(policy.holes(before, judged)))
        return words.policy_made(group["name"], word), said["applied"]

    JUDGING = "judging"   # K-8 q-2: the folder of policies judged, in the state's closed folder (a database server)

    def judged(self, formed, tenant):
        """K-8 q-2: the engine's judging of a customer's policy, its act's folder made where the customer's own store
        lies where that store is a file (SQLite) - on its own partition, with its store - and on a database server in
        the installation's own private folder (the state's closed folder, 0700), never the system's temporary folder;
        refused in words where there is neither. A judge given another way (the tests') is asked as it is."""
        folder = self.judging_own(tenant)   # N-2: the row read once, before anything is judged or written
        if not isinstance(self.judge, policy.Judge) or self.judge.base is not None:
            return self.judge(formed)
        return self.judge(formed, base=self.judging_place(tenant, folder))

    def judging_own(self, tenant):
        """M-4, N-2: the customer's row read once, on every kind of database: where it is not serving the change of
        policy is refused in words true of both kinds (nothing judged, nothing kept); else the folder of its own store
        (SQLite), or None (a database server)."""
        try:
            return self.store.own_folder(tenant)
        except store.Removed:
            raise policy.Refused([words.POLICY_NOT_SERVED]) from None

    UNREAD = object()   # judging_place: the customer's row not read yet by the act

    def judging_place(self, tenant, folder=UNREAD):
        if folder is self.UNREAD:
            folder = self.judging_own(tenant)
        if folder is not None:
            return folder
        if not self.state:
            raise policy.Refused([words.POLICY_NO_PLACE])
        try:
            closed = installation.closed(self.state, make=True)
            path = os.path.join(closed, self.JUDGING)
            with self.judging_taking:   # ADR-0023 P-1: made once by two judgings at once
                if not os.path.lexists(path):
                    os.mkdir(path, 0o700)
            installation.judged_folder(path)
        except (installation.Refused, OSError):
            raise policy.Refused([words.POLICY_NO_PLACE]) from None
        if self.judging_lock is None:   # N-8: a folder made after the start is held from its first judging (no wait)
            held = self.judging_held(path)
            if held is not True:   # ADR-0023 O-1: what it found said in the journal once while the console runs; the
                self.judging_unheld_said(held)   # judging goes on, as built
        return path

    def judging_unheld_said(self, held):
        """O-1 (S-3, q-1): the lock a judging did not have, said once for the life of the console and not at every
        judging - each finding once: another console holds the folder; the system gives no such lock; the folder could
        not be opened (the kind of its failure). Names no customer."""
        why, kind = held
        with self.judging_said_lock:
            if why in self.judging_said:
                return
            self.judging_said.add(why)
        reason = words.JUDGING_NOT_HELD[why] % kind if kind is not None else words.JUDGING_NOT_HELD[why]
        LOG.error(words.LOG_JUDGING_NOT_HELD, reason)

    def judging_left(self, path, said):
        """A-5, M-9: a judging folder not removed, said in the journal by its own name and by where it lies - under the
        installation's judging folder or under a customer's store folder - never by a path that holds a customer's
        identifier."""
        under = "installation" if os.path.basename(os.path.dirname(path)) == self.JUDGING else "customer"
        LOG.error(words.LOG_POLICY_FOLDER_LEFT, os.path.basename(path), words.JUDGING_UNDER[under], said)

    judging_lock = None   # N-8: the open folder whose lock this console holds while it runs (None: none held)

    def judging_held(self, path):
        """N-8: the installation's judging folder held for this console alone - a lock taken without waiting on the
        folder itself (a link never followed), kept while the console runs. Returns True where held now; else why not,
        (why, kind): another holds it ("held", None), the system gives no such lock ("unlocked", None), or the folder
        could not be opened ("unopened", the kind of the failure). ADR-0023 P-1: whether it is held and the taking are
        under one lock of the console's own, so that of two judgings at once the second waits for the first and finds
        it held here, never taken for another console's."""
        with self.judging_taking:
            return self._judging_taken(path)

    def _judging_taken(self, path):
        """judging_held, under the console's own lock (judging_taking)."""
        if self.judging_lock is not None:
            return True
        if fcntl is None:
            return "unlocked", None
        try:
            fd = os.open(path, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0))
        except OSError as exc:
            return "unopened", type(exc).__name__
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)   # no wait: held by another, or not at all
        except BlockingIOError:
            _fd_let_go(fd)
            return "held", None
        except OSError:
            _fd_let_go(fd)
            return "unlocked", None
        self.judging_lock = _Held(fd)
        return True

    def judging_emptied(self):
        """M-10: the installation's judging folder is the console's own and closed: at its start, before it serves,
        whatever lies in it is removed - real folders of the judge's name (a link is never followed); anything else is
        left and named in the journal - and how many were removed is said, naming no customer. N-8: only where this
        console holds the folder by its lock, taken without waiting and kept while it runs - where another holds it, or
        the system gives no such lock, nothing is removed and the journal says so. N-7: each finding in its own words
        (not the service's alone; could not be listed). Returns how many were removed (None: none)."""
        if not self.state:
            return None
        try:
            closed = installation.closed(self.state)
            path = os.path.join(closed, self.JUDGING) if closed is not None else None
            if path is None or not os.path.lexists(path):
                return None
            installation.judged_folder(path)
        except installation.Refused:   # N-7: a link, not a folder, another user's or open to others
            LOG.error(words.LOG_JUDGING_UNJUDGED)
            return None
        except OSError as exc:   # N-7: it could not be looked at
            LOG.error(words.LOG_JUDGING_UNLISTED, type(exc).__name__)
            return None
        held = self.judging_held(path)
        if held is not True:   # N-8: nothing emptied - another console's work in hand is never removed
            why, kind = held
            LOG.error({"held": words.LOG_JUDGING_HELD, "unlocked": words.LOG_JUDGING_UNLOCKED}.get(why) or (
                words.LOG_JUDGING_UNLISTED % kind))
            return None
        try:
            names = sorted(os.listdir(path))
        except OSError as exc:   # N-7
            LOG.error(words.LOG_JUDGING_UNLISTED, type(exc).__name__)
            return None
        removed = 0
        for name in names:
            one = os.path.join(path, name)
            if not name.startswith(policy.PREFIX) or os.path.islink(one) or not os.path.isdir(one):
                LOG.error(words.LOG_JUDGING_STRANGER, name)
                continue
            said = policy.removed_folder(one)
            if said is None:
                removed += 1
            else:
                self.judging_left(one, said)
        (LOG.warning if removed else LOG.info)(words.LOG_JUDGING_EMPTIED, removed)
        return removed

    def settings_page(self, request, form, seat):
        """Decision 10: every setting of the organisation, and where each is set - on the console, or still the
        server's shell, with the task that brings it, or the shell's for good, with the reason. ADR-0018 decision 11
        (D-20): the organisation's own time set here by its administrator - a zone this server knows and the day its
        week begins - a recorded act; a zone not known refused in words that do not say it back."""
        message, tone, status = None, "calm", 200
        may = seat.role in CAN["time_set"]
        made = None
        if request.method == "POST":
            self.check_post(request, form, seat.form)
            act = field(form, "act", store.WORD)
            if act in ("read_make", "read_end"):   # ADR-0020 A-7: the act's own roles, judged by the act itself
                message, tone, status, made = self.read_act(request, form, seat, act)
                return self.settings_shown(seat, status, message, tone, may, made, act=act)
            if act in ("sso_discover", "sso_set", "sso_roles"):   # ADR-0022 decisions 2 to 4, 13: its own entry of CAN
                message, tone, status, shown = self.sso_act(request, form, seat, act)
                return self.settings_shown(seat, status, message, tone, may, None, shown, act=act)
            if not may:
                raise HTTPException(403)
            if act != "time":
                raise HTTPException(400)
            zone, week = field(form, "zone", 64), field(form, "week", 12)
            problem = report.zone_problem(zone) or (None if week in store.WEEKDAYS else words.WEEK_WRONG)
            if problem:
                message, tone, status = problem, "alarm", 400
            else:
                index = store.WEEKDAYS.index(week)
                self.store.tenant_time_set(seat.tenant, zone, index, now(), (seat.account, lambda before: (
                    words.record_time_set(before, zone, index))))
                message = words.TIME_SET
        return self.settings_shown(seat, status, message, tone, may, made, act="time")

    def settings_shown(self, seat, status, message, tone, may, made, shown=None, act=None):
        """The page, whole; act: the one that was asked, whose part stands open where it was refused (U-3)."""
        at = now()
        listed = self.store.read_tokens(seat.tenant, at, limit=PAGE + 1)
        tokens, past = [read_shown(r, at) for r in listed[:PAGE]], len(listed) > PAGE
        held = self.store.sso(seat.tenant)   # ADR-0022: its state for every role; never its secret
        shown = shown or {}
        sso_why = (words.SSO_NO_KEY if self.sealer is None else words.SSO_NO_ORIGIN if self.sso_origin() is None
                   else None)
        return self.page("settings.html", seat, "settings", status, message=message, tone=tone, may_time=may,
                         sections=words.SETTINGS_SECTIONS, refused_act=act if status != 200 else None,   # AA-4
                         standing=settings_standing(held, sso_why, past),
                         read_good=words.read_good(sum(1 for r in tokens if r["state"] == "live"),
                                                   PAGE if past else None),
                         sso=dict(held, secret=None) if held else None, may_sso=seat.role in CAN["sso_set"],
                         sso_why=sso_why, sso_found=shown.get("found"), sso_confirm=shown.get("confirm"),
                         sso_form=shown.get("form") or sso_form_of(held), scopes_ticked=sso.SCOPES_TICKED,
                         sso_roles_text=sso.roles_text(held["roles"]) if held else "",
                         time=self.store.tenant_time(seat.tenant), weekdays=store.WEEKDAYS,
                         required=bool(self.store.tenant(seat.tenant)["factor"]),
                         sealed=self.sealer is not None, output=self.store.output(seat.tenant) is not None,
                         groups=len(self.store.group_list(seat.tenant)),
                         alone=seat.operator is None and self.plain(),   # ADR-0013 decision 1: whose they are
                         # ADR-0020 decision 18: the reading tokens - made by an administrator (no operator), each seen
                         read_tokens=tokens,
                         read_more=words.read_more_tokens(PAGE) if past else None,   # A-9 (F-10)
                         read_kinds=reading.KINDS, read_days=store.READ_DAYS, read_days_most=store.READ_DAYS_MOST,
                         read_quiet_most=store.READ_QUIET_MOST, read_made=made,
                         may_read=seat.role in CAN["read_make"] and seat.operator is None,
                         may_end=seat.role in CAN["read_end"])

    def sso_act(self, request, form, seat, act):
        """ADR-0022 decisions 2, 3, 4, 8, 11, 13: the organisation's single sign-on, by its administrator (an operator
        only while entered as one), each a guarded act. sso_discover: the issuer's discovery document fetched once (ten
        an hour), judged, and what it names shown, with a value sealed by the console that carries it to the act that
        keeps it - a line of the record either way, no body shown. sso_set: the setting, the client secret sealed at
        once (asked again where the issuer, the trust or an address changes), the addresses kept as confirmed; turning
        it on asks a break-glass administrator and the console's https address; turning it off is a break-glass
        administrator's. sso_roles: the role table. (message, tone, status, shown: {found, confirm, form})."""
        if seat.role not in CAN["sso_set"]:
            raise HTTPException(403)
        typed = sso_form_of(None, form)
        held = self.store.sso(seat.tenant)
        shown = None   # ADR-0029 X-1: refused, the setting's form is the page's own, afresh
        if self.sealer is None:
            return words.SSO_NO_KEY, "alarm", 403, shown
        refused = self.guarded(request, seat, form)
        if refused:
            return refused[0], "alarm", refused[1], shown
        at = now()
        private_ok = self.sso_private_ok(seat.tenant)
        if act == "sso_roles":
            if held is None:
                return words.SSO_DISCOVER_FIRST, "alarm", 400, None
            try:
                rows = sso.roles_judged(field(form, "roles", 64 * 1024))
            except sso.SettingRefused as exc:
                return exc.args[0], "alarm", 400, None
            settings = dict({k: held[k] for k in ("issuer", "client_id", "trust", "name_claim", "group_claim",
                                                  "scopes")}, enabled=bool(held["enabled"]), secret=None, found=None,
                            roles=rows)
            self.store.sso_set(seat.tenant, settings, at, (seat.account, words.record_sso([words.sso_roles_said(rows)])),
                               alarm=lambda changes: words.sso_alarm(changes, held["issuer"]))   # A-13: each row
            return words.SSO_ROLES_DONE, "calm", 200, None
        try:
            issuer = sso.issuer_judged(typed["issuer"], private_ok)
            trust = output.trust_judged(typed["trust"])
        except (sso.SettingRefused, output.Refused) as exc:
            return exc.args[0], "alarm", 400, shown
        if act == "sso_discover":
            if not self.sso_road.page_fetch_allowed(seat.tenant):
                return words.SSO_FETCHES_SPENT, "alarm", 429, shown
            try:
                found = self.sso_road.discover(seat.tenant, issuer, trust, private_ok)
            except sso.CallFailed as exc:
                self.store.record_add(seat.tenant, seat.account, words.sso_fetch_failed_record(issuer, exc.words()), at)
                return exc.words(), "alarm", 400, shown
            except sso.SettingRefused as exc:
                self.store.record_add(seat.tenant, seat.account, words.sso_fetch_failed_record(issuer, exc.args[0]), at)
                return exc.args[0], "alarm", 400, shown
            self.store.record_add(seat.tenant, seat.account, words.sso_found_record(issuer, found), at)
            return words.SSO_FOUND_SAYS, "calm", 200, dict(form=typed, found=found, confirm=self.sso_seal(
                seat, issuer, trust, found))
        try:
            client = sso.client_judged(typed["client_id"])
            name_claim = sso.claim_judged(typed["name_claim"])   # A-8: no default - the administrator names it
            if name_claim is None:
                raise sso.SettingRefused(words.SSO_NAME_CLAIM_NEEDED)
            group_claim = sso.claim_judged(typed["group_claim"])
            scopes = sso.scopes_judged(typed["scopes"], typed["scope_more"])
            secret_typed = field(form, "secret", 300)
            sealed = self.seal_as([seat.tenant, SSO_OWNER], sso.secret_judged(secret_typed)) if secret_typed else None
        except sso.SettingRefused as exc:
            return exc.args[0], "alarm", 400, shown
        found = None
        if field(form, "confirmed", 8192):
            found = self.sso_unsealed(seat, issuer, trust, field(form, "confirmed", 8192))
            if found is None:
                return words.SSO_CONFIRM_STALE, "alarm", 400, shown
        elif held is None or (held["issuer"], held["trust"]) != (issuer, trust):
            return words.SSO_DISCOVER_FIRST, "alarm", 400, shown
        enabled = typed["enabled"]
        if enabled and self.sso_origin() is None:
            return words.SSO_NO_ORIGIN, "alarm", 400, shown
        if held is not None and held["enabled"] and (not enabled or held["issuer"] != issuer) and not self.glass_seat(
                seat, held):   # A-10: a break-glass administrator's, in a session made at /sign-in/local since it was on
            return words.SSO_OFF_BY_GLASS, "alarm", 403, shown
        settings = {"issuer": issuer, "client_id": client, "secret": sealed, "trust": trust, "name_claim": name_claim,
                    "group_claim": group_claim, "scopes": scopes, "enabled": enabled, "found": found, "roles": None}
        try:
            self.store.sso_set(seat.tenant, settings, at, (seat.account, words.record_sso(sso_changes(held, settings))),
                               alarm=lambda changes: words.sso_alarm(changes, issuer), keep=seat.digest)
        except store.SecretNeeded:
            return words.SSO_SECRET_AGAIN, "alarm", 400, shown
        except store.BreakGlass:
            return words.SSO_BREAK_GLASS_NEEDED, "alarm", 400, shown
        except store.StoreError as exc:
            return not_known(exc, words.SSO_SECRET_NEEDED if held is None else words.SSO_DISCOVER_FIRST), (
                "alarm"), 400, shown
        self.sso_road.forget(seat.tenant)   # its keys fetched anew from the addresses kept now
        return words.SSO_SET_DONE, "calm", 200, None

    def glass_seat(self, seat, held):
        """Amendment A-10: whether a seat may turn single sign-on off or change its issuer while it is on - a
        break-glass administrator (the store's one test) in a session made at /sign-in/local since it was turned on:
        never a provider's person, a local session opened before, or an entered operator."""
        if seat.operator is not None or seat.provider or seat.made is None or not held.get("on_since"):
            return False
        return seconds(seat.made) >= seconds(held["on_since"]) and self.store.account_break_glass(seat.tenant,
                                                                                                  seat.account)

    def sso_seal(self, seat, issuer, trust, found):
        """Decision 4: what discovery found, carried to the act that keeps it - its JSON, and a value sealed by the
        console over it, the issuer and the trust, the organisation and the session (confirm_value: fifteen minutes,
        good once)."""
        text = json.dumps(found, sort_keys=True)
        value = self.confirm_value(seat, "sso", [issuer, trust or "", text], 0)
        return base64.urlsafe_b64encode(text.encode("utf-8")).decode("ascii") + "." + value

    def sso_unsealed(self, seat, issuer, trust, carried):
        """The addresses a person confirmed, where the value carried is the console's own for this issuer and trust,
        within its time, once; else None."""
        head, _dot, value = carried.partition(".")
        try:
            text = base64.urlsafe_b64decode(head.encode("ascii")).decode("utf-8")
            found = json.loads(text)
        except (ValueError, UnicodeError):
            return None
        if not isinstance(found, dict) or not self.confirmed({"confirm": value}, seat, "sso",
                                                             [issuer, trust or "", text], 0):
            return None
        return found

    def read_act(self, request, form, seat, act):
        """ADR-0020 decisions 1, 3, 5, 15, 18: a reading token made - by an organisation's administrator alone (never an
        operator, decision 2), a guarded act (the password again, and the code where the second factor is on): its
        name, its end in days, its kinds, and its longest quiet in hours or the stated choice that no reader is
        expected at set times (one of the two, rule 4) - shown once; or one ended, at once (not guarded: ending makes
        nothing weaker). Each a line of the record, written by the store in the act's own write. (message, tone,
        status, the token made or None)."""
        at = now()
        if act == "read_end":
            if seat.role not in CAN["read_end"]:
                raise HTTPException(403)
            id = field(form, "token", 32)
            held = self.store.read_token(seat.tenant, id) if store.READ_ID.match(id) else None
            try:
                if held is None:
                    raise store.Unknown("no such reading token")
                self.store.read_token_end(seat.tenant, id, at, (seat.account, lambda name, hours: (
                    words.record_read_ended(name, id, hours))))
            except store.Unknown:
                return words.READ_NOT_HELD, "alarm", 400, None
            return words.READ_ENDED_NOW, "calm", 200, None
        if seat.role not in CAN["read_make"]:
            raise HTTPException(403)
        if seat.operator is not None:   # decision 2: an operator, entered as an administrator, makes none
            return words.READ_OPERATOR_REFUSED, "alarm", 403, None
        name, days = field(form, "name", 80), field(form, "days", 8).strip() or str(store.READ_DAYS)
        kinds = [k for k in reading.KINDS if field(form, "kind_" + k, 8) == "yes"]
        quiet, unset = field(form, "quiet", 8).strip(), field(form, "unset", 8) == "yes"
        if not store.READ_NAME.match(name):
            return words.READ_NAME_WRONG, "alarm", 400, None
        if not (SEQ.match(days) and 1 <= int(days) <= store.READ_DAYS_MOST):
            return words.READ_DAYS_WRONG, "alarm", 400, None
        if not kinds:
            return words.READ_KINDS_WRONG, "alarm", 400, None
        if (bool(quiet) == unset) or (quiet and not (SEQ.match(quiet) and 1 <= int(quiet) <= store.READ_QUIET_MOST)):
            return words.READ_QUIET_WRONG, "alarm", 400, None
        refused = self.guarded(request, seat, form)
        if refused:
            return refused[0], "alarm", refused[1], None
        token, id, digest = reading.made_token(seat.tenant)
        ends = written(seconds(at) + int(days) * 86400)
        hours = int(quiet) if quiet else None
        try:
            self.store.read_token_add(seat.tenant, id, digest, name, seat.account, at, ends, kinds, hours, (
                seat.account, words.record_read_made(name, id, ends, kinds, hours)))
        except store.Bound:
            return words.READ_TOO_MANY, "alarm", 400, None
        except store.Enrolled:
            return words.READ_NAME_HELD, "alarm", 400, None
        return words.READ_MADE, "calm", 200, token

    # ADR-0013: the installation's settings on the console

    INSTALLATION_ACTS = ("request", "certificate", "pair", "back", "address", "trust", "restart",
                         "letgo")   # ADR-0014 B-0 (P4.4): a trust kept, let go
    CONFIRM_MOST = 15 * 60   # A-1: the seconds a confirmation's value is good for, from the refusal that made it

    def facts_read(self):
        """ADR-0007 A-1 and ADR-0013 decision 6, A-3: what the console knows of the certificate it serves, read from
        its file, with the trust handed to new machines that was set on the console (way), where it holds for that
        certificate: its own certificate is handed only where it was made for itself; the organisation's authority
        (its certificates with it) where one is set."""
        facts = machine.certificate_facts(self.cert) if self.cert else None
        if facts is not None:
            if self.trust == "store" or (self.trust == "self" and facts["self_issued"]):
                facts["way"] = self.trust
            elif self.trust == "authority" and self.authority and self.authority_covers():
                facts["way"], facts["authority"] = "authority", self.authority
        self.facts = facts

    def authority_covers(self):
        """ADR-0013 C-4: whether the organisation's authority set covers the certificate served now (a start that fell
        back to the unit's own may serve one it did not sign): only then is it offered to new machines."""
        try:
            with open(self.cert, "rb") as handle:
                chain = installation.chain_read(handle.read(installation.PEM_MOST + 1))
            names = installation.names_read(chain[0])
            return bool(names) and installation.covered("authority", self.authority, chain, names[0],
                                                        seconds(now()))[0]
        except (OSError, ValueError, installation.Refused):
            return False

    def whose(self, seat):
        """Decision 1: "provider" where the installation has one - its operators', on a page of theirs; "organisation"
        where it holds one organisation alone - its people's to read, its administrators' to set; else None (the
        page is not found: a provider's customer neither sees nor sets them)."""
        if self.store.provider() is not None:
            return "provider" if seat.operator is not None else None
        alone = self.store.tenant_signing(None)
        if seat.operator is None and alone is not None and seat.tenant == alone:
            return "organisation"
        return None

    def installation_line(self, who, what, at):
        """Decision 1: a line in the installation's own record where it has a provider; else in the one
        organisation's."""
        if self.store.provider() is not None:
            self.store.installation_record_add(who, what, at)
            return
        alone = self.store.tenant_signing(None)
        if alone is not None:
            self.store.record_add(alone, who, what, at)

    def installation_alarm(self, said, at, kind=None):
        """Decisions 5, 7 and A-4: a line with an alarm - a start that fell back, or a pair in force that has ended or
        ends soon (kind store.CONSOLE_ENDING): a line of the log, and a finding with an alarm of the one
        organisation's; with a provider, a line of the installation's own record marked as an alarm, shown to its
        operators (A-8: it has no findings of its own; no customer sees anything of it, rule 11)."""
        kind = kind or store.CONSOLE
        LOG.error(words.LOG_START_FELL if kind == store.CONSOLE else words.LOG_PAIR_ENDING, said)
        if self.store.provider() is not None:
            self.store.installation_record_add(words.SERVER_START, words.record_start_alarm(said) if (
                kind == store.CONSOLE) else words.record_alarm(said), at)
            return
        alone = self.store.tenant_signing(None)
        if alone is not None:
            self.store.console_finding(alone, said, at, kind=kind)

    def start_said(self):
        """Decisions 5, 7 and 8, when it starts to serve: each setting of the console that rules over the unit's
        arguments, said in the log; each fall-back, a line with an alarm; a forgetting by the server's command, a line
        of the record; the pairs' folders no setting named, removed (A-7), said; a pair in force that has ended or ends
        soon, said (A-4)."""
        if self.started is None:
            return
        at = now()
        for line in self.started.rules:
            LOG.info(words.LOG_START_RULES, line)
        if self.started.swept:
            LOG.info(words.LOG_SWEPT, self.started.swept)
        for line in self.started.fell:
            self.installation_alarm(line, at)
        if self.state:
            for name, when in installation.forgotten_unsaid(self.state):
                self.installation_line(words.SERVER_COMMAND, words.record_forgotten(when), at)
                installation.forgotten_said(self.state, name)
        self.pair_ending(at)

    def pair_ending(self, at, daily=False):
        """A-4: the pair in force, where it has ended or ends within installation.ENDING_DAYS, said as a line with an
        alarm - at a start, and while the console runs once a day at most (daily: the server's timer asks at each
        tick). It is still served: no other is better. True where it was said."""
        if not self.cert:
            return False
        t = seconds(at)
        if daily and self.ending_said is not None and t - self.ending_said < 86400:
            return False
        facts = installation.facts_of(self.cert)
        if facts is None or facts["ends"] - t > installation.ENDING_DAYS * 86400:
            return False
        self.ending_said = t
        self.installation_alarm(words.pair_ending(facts["fingerprint"], facts["not_after"], facts["ends"] <= t), at,
                                kind=store.CONSOLE_ENDING)
        return True

    def endpoints_counted(self, at):
        """Decision 6: the endpoints enrolled in every organisation of the installation - organisation by
        organisation, each through its own calls (D-10)."""
        if self.store.provider() is None:
            alone = self.store.tenant_signing(None)
            return self.store.alarms(alone, at)["endpoints"] if alone is not None else 0
        count, after = 0, None
        while True:
            listed = self.store.directory(after=after, limit=store.BATCH)
            for entry in listed:
                customer = entry["tenant"]
                count += self.store.alarms(customer, at)["endpoints"]
            if len(listed) < store.BATCH:
                return count
            after = listed[-1]["name"]

    def endpoints_once(self, memo):
        """A-9: the endpoints counted once for a page - memo is the request's own."""
        if "count" not in memo:
            memo["count"] = self.endpoints_counted(now())
        return memo["count"]

    def listen_now(self):
        """The address and the port it listens on now, as ADDRESS:PORT (the unit's where it was not said)."""
        return installation.listen_text(*self.listen) if self.listen else self.unit["listen"]

    def reached_host(self, request):
        """Decision 3: the host the administrator's own browser reached the console by - behind a proxy, the
        proxy's."""
        if self.origin is not None:
            return urllib.parse.urlsplit(self.origin).hostname or ""
        return request.url.hostname or ""

    def end_self(self):
        """Decision 7: the service ends itself (code installation.END), for its unit to start it again."""
        self.end_asked = True
        LOG.info(words.LOG_END_ASKED, installation.END)
        if self.ending is not None:
            self.ending()

    # A-1: the second confirmation, as the answer to the refusal that said its words

    def confirm_value(self, seat, act, what, count, at=None):
        """A value made from the act a refusal refused (act, and what it was judged on), the count of endpoints its
        words spoke of (C-2), the organisation's (ADR-0014 I-7) and the session's, and the time; sealed by a key of this
        process's own."""
        stamp = int(seconds(at or now()))
        said = json.dumps([seat.tenant, seat.digest, act, what, count, stamp], sort_keys=True).encode("utf-8")
        return "%d.%s" % (stamp, hmac.new(self.confirm_key, said, hashlib.sha256).hexdigest())

    def confirmed(self, form, seat, act, what, count):
        """Whether the form carries back the value the refusal of this very act made, for the same count of endpoints,
        within CONFIRM_MOST - and only once (C-2): a value taken is spent."""
        value = field(form, "confirm", 128)
        stamp, dot, _mac = value.partition(".")
        if not dot or not SEQ.match(stamp) or not 0 <= seconds(now()) - int(stamp) <= self.CONFIRM_MOST:
            return False
        if not same(value, self.confirm_value(seat, act, what, count, written(int(stamp)))):
            return False
        horizon = seconds(now()) - self.CONFIRM_MOST
        with self.confirm_lock:
            self.confirms_spent = {v: t for v, t in self.confirms_spent.items() if t >= horizon}   # bounded by time
            if value in self.confirms_spent:
                return False
            self.confirms_spent[value] = int(stamp)
        return True

    def ask(self, seat, act, what, said, count, **kept):
        """The refusal that asks the confirmation: its words, and the value the act must bring back (A-1, C-2)."""
        refused = installation.Refused(said)
        refused.status, refused.confirm = 409, dict(kept, act=act, value=self.confirm_value(seat, act, what, count))
        return refused

    # A-2: every trust handed since the first endpoint

    def trust_entry(self):
        """The trust handed to new machines now, as an entry (public things alone); None where no certificate is
        served (none is handed)."""
        if not self.facts:
            return None
        way = machine.way_of(self.facts)
        pem = self.facts.get("pem") if way == "self" else self.authority if way == "authority" else None
        return installation.entry(way, pem, now())

    def trusts_handed(self, settings, count):
        """A-2: the trusts the installation has handed to machines - those kept; where none is kept and endpoints are
        enrolled (an installation made before this number), the unit's own certificate, as its way asks - and the one
        handed now; each once. Empty where no endpoint is enrolled, or where none is kept and none handed now."""
        if not count:
            return []
        entries = list(settings["handed"])
        if not entries and self.unit["cert"]:
            facts = installation.facts_of(self.unit["cert"])
            if facts is not None:
                entries.append(installation.entry("self" if facts["self_issued"] else "store", facts["pem"],
                                                  words.HANDED_UNIT))
        now_ = self.trust_entry()
        if now_ is not None and (now_["way"], now_["pem"]) not in [(e["way"], e["pem"]) for e in entries]:
            entries.append(now_)
        return entries   # C-3: none dropped; a change that would keep more than HANDED_MOST is refused (handed_kept)

    def handed_kept(self, settings, count):
        """ADR-0013 C-3: the trusts handed, to be kept with a change; past HANDED_MOST the change is refused and said,
        and none is dropped."""
        entries = self.trusts_handed(settings, count)
        if len(entries) > installation.HANDED_MOST:
            raise installation.Refused(words.trusts_past_bound(installation.HANDED_MOST))
        return entries

    def installation_page(self, request, form, seat):
        """ADR-0013: the installation's settings - whose (decision 1), the certificate both ways (2), judged (3), kept
        in the closed folder of the state (4), tried and put in force with a way back (5), what the endpoints trust
        (6), the address, the port and the proxy at the next start, which the page offers (7), and the shell's way
        back named (8). Every act a guarded one, a line in the record, one at a time."""
        whose = self.whose(seat)
        if whose is None:
            raise HTTPException(404)
        may = whose == "provider" or seat.role in CAN["installation_set"]
        message, tone, status, confirm, memo, act = None, "calm", 200, None, {}, None
        if request.method == "POST":
            self.check_post(request, form, seat.form)
            if not may:
                raise HTTPException(403)
            act = field(form, "act", store.WORD)
            if act not in self.INSTALLATION_ACTS:
                raise HTTPException(400)
            if self.state is None:
                message, tone, status = words.INSTALLATION_NO_STATE, "alarm", 409
            else:
                refused = self.guarded(request, seat, form)
                if refused:
                    message, tone, status = refused[0], "alarm", refused[1]
                else:
                    with self.installation_lock:
                        try:
                            message = self.installation_act(request, form, seat, act, memo)
                        except installation.Refused as exc:   # its words alone: never a key, never a library's
                            message = exc.args[0] if exc.args else ""   # ADR-0025 A-1: a time in them shown
                            tone, status = "alarm", getattr(exc, "status", 400)
                            confirm = getattr(exc, "confirm", None)
                        except OSError as exc:
                            message, tone, status = words.installation_fault(type(exc).__name__), "alarm", 500
                        except store.StoreError as exc:   # each act but the restart is done first and its line written
                            # after: that line was not written, or (ADR-0024 D-2) is not known to be - said as which
                            message, tone, status = not_known(exc, words.INSTALLATION_UNRECORDED,
                                                              words.INSTALLATION_LINE_NOT_KNOWN), "alarm", 500
        return self.page("installation.html", seat, "installation", status, message=message, tone=tone,
                         confirm=confirm, refused_act=act if status != 200 and not confirm else None,
                         sections=words.INSTALLATION_SECTIONS, **self.installation_shown(whose, may, memo))

    def installation_settings(self):
        """The settings kept (installation.DEFAULT where none is); Refused where they cannot be believed."""
        return installation.settings_read(self.state) or dict(installation.DEFAULT, handed=[])

    def installation_act(self, request, form, seat, act, memo):
        """One act of the page, its guard passed: the words of success; installation.Refused otherwise."""
        settings = self.installation_settings()
        at = now()
        if act == "request":   # decision 2, the first way: a key made here, and a request; A-7: one at a time
            names = installation.names_of(field(form, "names", 8192))
            kind = field(form, "kind", store.WORD)
            key, text = installation.request_made(names, kind)
            pid, folder = installation.pair_new(self.state)
            try:
                installation.write(os.path.join(folder, installation.KEY), installation.key_pem(key))
                installation.write(os.path.join(folder, installation.REQUEST), text.encode("ascii"))
                installation.settings_write(self.state, dict(settings, pending=pid, names=names))
            except BaseException:
                installation.pair_removed(self.state, pid)
                raise
            installation.pairs_swept(self.state, {settings["pair"], settings["before"], pid})
            self.installation_line(seat.account, words.record_request(names, installation.KINDS[kind]), at)
            return words.REQUEST_MADE + (" " + words.REQUEST_BEFORE_REMOVED if settings["pending"] else "")
        if act == "certificate":   # the first way's certificate, for the key made here
            pid = settings["pending"]
            if pid is None:
                raise installation.Refused(words.REQUEST_NONE_PENDING)
            key = installation.request_key(self.state, pid)
            return self.pair_put(request, form, seat, settings, pid, pem_field(form, "certificate"), key, "kept",
                                 "the first way: a key made here", memo, act)
        if act == "pair":   # the second way: a certificate, its chain and its key, given
            key = installation.key_read(pem_field(form, "key"))
            return self.pair_put(request, form, seat, settings, None, pem_field(form, "certificate"), key, "new",
                                 "the second way: given on the page", memo, act)
        if act == "back":   # decision 5's way back: the one before in force again
            before = settings["before"]
            if before is None:
                raise installation.Refused(words.PAIR_BACK_NONE)
            if before == installation.UNIT:
                if not self.unit["cert"]:
                    raise installation.Refused(words.PAIR_BACK_NONE)
                cert_path, key_path = self.unit["cert"], self.unit["key"]
            else:
                cert_path, key_path = installation.pair_paths(self.state, before)
            try:
                with open(cert_path, "rb") as handle:
                    chain_data = handle.read(installation.PEM_MOST + 1)
                with open(key_path, "rb") as handle:
                    key = installation.key_read(handle.read(installation.KEY_PEM_MOST + 1))
            except OSError as exc:
                raise installation.Refused(words.pair_not_loaded(type(exc).__name__)) from None
            return self.pair_put(request, form, seat, settings, before, chain_data, key, "back", "the way back", memo,
                                 act)
        if act == "address":   # decision 7: at the next start, judged as `server run` judges; A-5
            address, port = installation.listen_of(field(form, "listen", 64).strip())
            typed = field(form, "origin", 300).strip()
            origin = installation.origin_of(typed) if typed else ""
            cert_next = bool(settings["pair"]) or bool(self.unit["cert"])
            why = installation.combination(address, cert_next, origin or None)
            if why is not None:
                raise installation.Refused(why)
            text = installation.listen_text(address, port)
            now_text = self.listen_now()
            before = now_text if text != now_text else settings["listen_before"]
            installation.settings_write(self.state, dict(settings, listen=text, listen_before=before, origin=origin))
            self.installation_line(seat.account, words.record_address(text, origin, now_text), at)
            return words.ADDRESS_DONE
        if act == "trust":   # decision 6, A-2, A-3: what new machines are given
            return self.trust_set(form, seat, settings, at, memo)
        if act == "letgo":   # ADR-0014 B-0 (P4.4): one trust kept let go
            return self.trust_let_go(form, seat, settings, at, memo)
        if not self.restarts or self.ending is None:   # decision 7: the start offered
            raise installation.Refused(words.RESTART_NOT_HERE)
        self.installation_line(seat.account, words.RECORD_RESTART, at)
        self.end_self()
        return words.RESTART_DONE

    def trust_set(self, form, seat, settings, at, memo):
        """Decision 6, A-2, A-3: what new machines are given to trust the console by - set on the page. Its own
        certificate only for one made for itself; the organisation's own authority (its certificates given here,
        judged) only where the console's certificate - served, and in force at the next start - is one it signed.
        With endpoints enrolled a change asks the confirmation, with their count; the trust handed before is kept."""
        way = field(form, "trust", store.WORD)
        if way not in installation.TRUSTS + ("",):
            raise HTTPException(400)
        certs = [p for p in [self.cert] + ([installation.pair_paths(self.state, settings["pair"])[0]] if (
            settings["pair"]) else []) if p]
        authority = None
        if way == "self":
            if any((installation.facts_of(p) or {}).get("self_issued") is not True for p in certs) or not certs:
                raise installation.Refused(words.TRUST_SELF_NOT_ITS_OWN)
        if way == "authority":
            _given, authority = installation.authority_read(pem_field(form, "authority"), seconds(at))
            if not certs:
                raise installation.Refused(words.AUTHORITY_NO_CERTIFICATE)
            for path in certs:
                try:
                    with open(path, "rb") as handle:
                        chain = installation.chain_read(handle.read(installation.PEM_MOST + 1))
                except OSError as exc:
                    raise installation.Refused(words.pair_not_loaded(type(exc).__name__)) from None
                names = installation.names_read(chain[0])
                if not names or not installation.covered("authority", authority, chain, names[0], seconds(at))[0]:
                    raise installation.Refused(words.AUTHORITY_NOT_SIGNED)
        count = self.endpoints_once(memo)
        kept = dict(settings, trust=way or None, authority=authority)
        if count:   # A-2: endpoints enrolled - asked, with their count; what was handed before is kept
            kept["handed"] = self.handed_kept(settings, count)   # C-3: refused before anything is asked
            what = ["trust", way, installation.fingerprints(authority)]
            if not self.confirmed(form, seat, "trust", what, count):
                raise self.ask(seat, "trust", what, words.trust_change_asks(count, way or None), count, trust=way,
                               authority=authority or "")
        installation.settings_write(self.state, kept)
        self.trust, self.authority = kept["trust"], kept["authority"]
        self.facts_read()
        self.installation_line(seat.account, words.record_trust(way or None), at)
        return words.TRUST_SET_DONE

    def trust_let_go(self, form, seat, settings, at, memo):
        """ADR-0014 B-0 (P4.4; ADR-0013 A-2, C-3): one trust kept let go - named by its id on the page (trust_kept_id)
        - so that the endpoints enrolled under it are no longer counted when a new certificate is judged, and past the
        sixteen kept the page can change a certificate or a trust again. Never the trust handed to new machines now,
        nor the last one kept (with none kept the unit's own would be counted in its place). P4.4b (I-7): with
        endpoints enrolled, it asks the confirmation setting a trust asks, with their count (ADR-0013 A-1, A-2). A line
        in the record."""
        chosen = field(form, "kept", 64)
        entry = next((e for e in settings["handed"] if trust_kept_id(e) == chosen), None)
        if entry is None:
            raise installation.Refused(words.TRUST_NOT_KEPT)
        now_ = self.trust_entry()
        if now_ is not None and (now_["way"], now_["pem"]) == (entry["way"], entry["pem"]):
            raise installation.Refused(words.TRUST_IN_FORCE)
        left = [e for e in settings["handed"] if e is not entry]
        if not left:
            raise installation.Refused(words.TRUST_LAST)
        count = self.endpoints_once(memo)
        what = ["letgo", chosen]
        if count and not self.confirmed(form, seat, "letgo", what, count):
            raise self.ask(seat, "letgo", what, words.trust_let_go_asks(count), count, kept=chosen)
        installation.settings_write(self.state, dict(settings, handed=left))
        self.installation_line(seat.account, words.record_trust_let_go(
            entry["way"], entry["since"], installation.entry_shown(entry)["marks"]), at)
        return words.TRUST_LET_GONE

    def pair_put(self, request, form, seat, settings, pid, chain_data, key, how, said, memo, act):
        """Decisions 3 to 6: a pair - judged by cryptography; its files written whole in its closed folder (how: "new",
        a folder made for it and removed where it is refused; "kept", the certificate written beside the key made
        here, and taken away again where it is refused; "back", the one before, written already, or the unit's own);
        tried by a handshake of the console with itself, by the name it is reached by; under the organisation's
        authority, where that is the trust handed, one it signed (A-3); judged by every trust handed since the first
        endpoint (A-2), the second confirmation asked where one does not cover it and taken only as the answer to
        that refusal (A-1); and only then kept - the one in force before kept, one back - and put in force: now, for
        new connections, where the console serves TLS; else at the next start. The words of success;
        installation.Refused otherwise (.status 409, with .confirm, where the confirmation is asked). act: the page's own
        word for the act (certificate, pair, back), which the confirmation carries back (ADR-0013 C-1)."""
        at = seconds(now())
        facts = installation.judged(chain_data, key, at)
        chain = installation.chain_read(chain_data)
        written_ = None
        if how == "new":
            pid, folder = installation.pair_new(self.state)
            written_ = ("folder", pid)
        try:
            if how == "back" and pid == installation.UNIT:
                cert_path, key_path = self.unit["cert"], self.unit["key"]
            else:
                cert_path, key_path = installation.pair_paths(self.state, pid)
            if how == "new":
                installation.write(key_path, installation.key_pem(key))
            if how in ("new", "kept"):
                installation.write(cert_path, installation.chain_pem(chain))
                written_ = written_ or ("cert", cert_path)
            made, name = self.pair_tried(request, form, cert_path, key_path, chain)
            if settings["trust"] == "authority" and not installation.covered(
                    "authority", settings["authority"], chain, name, at)[0]:
                raise installation.Refused(words.PAIR_NOT_UNDER_AUTHORITY)
            count = self.endpoints_once(memo)
            handed = self.handed_kept(settings, count) if count else None   # C-3: refused before anything is asked
            silence = self.pair_trusted(form, seat, act, chain, name, at, settings, count)
            in_force = settings["pair"] or (installation.UNIT if self.unit["cert"] else None)
            kept = dict(settings, pair=None if pid == installation.UNIT else pid,
                        before=in_force if in_force != pid else settings["before"],
                        pending=None if settings["pending"] == pid else settings["pending"])
            if count:   # A-2: what was handed until now is kept, to judge every certificate after; C-3: none dropped
                kept["handed"] = handed
            cleared = kept["trust"] == "self" and not facts["self_issued"]
            if cleared:
                kept["trust"] = None
            installation.settings_write(self.state, kept)
        except BaseException:
            if written_ is not None and written_[0] == "folder":
                installation.pair_removed(self.state, written_[1])
            elif written_ is not None:
                try:
                    os.unlink(written_[1])
                except OSError:
                    pass
            raise
        installation.pairs_swept(self.state, {kept["pair"], kept["before"], kept["pending"]})
        self.trust = kept["trust"]
        now_ = self.serving is not None and self.origin is None
        if now_:   # decision 5: for new connections, those open keeping theirs
            self.serving.put(made)
            self.cert, self.key = cert_path, key_path
        self.facts_read()
        self.installation_line(seat.account, words.record_pair(
            said, facts["fingerprint"], facts["names"], (in_force or "none")[:12],
            "now, for new connections" if now_ else "at the next start", silence), now())
        return (words.PAIR_NOW if now_ else words.PAIR_NEXT) + (" " + words.TRUST_SELF_CLEARED if cleared else "")

    def pair_tried(self, request, form, cert_path, key_path, chain):
        """Decision 5 and decision 3's rule of the name: the pair loaded from its files and tried by a handshake with
        itself by the host the browser reached the console by; where the certificate does not name it (or the
        library takes it as no server's name), by the name the administrator said in words - one that can be reached
        (A-5). (the context, the name it was tried by)."""
        made = installation.context(cert_path, key_path)
        anchor = installation.chain_pem(chain[-1:]).decode("ascii")
        host = self.reached_host(request)
        reached = field(form, "reached", 253).strip().lower()
        try:
            installation.tried(made, anchor, host)
            return made, host
        except installation.Refused as exc:
            if getattr(exc, "kind", None) not in ("name", "badname"):
                raise
            if not reached:
                raise installation.Refused(words.pair_names_not_host(host, installation.names_read(chain[0]))) from None
        installation.reachable(reached)
        try:
            installation.tried(made, anchor, reached)
        except installation.Refused as exc:
            if getattr(exc, "kind", None) == "name":
                raise installation.Refused(words.pair_reached_not_named(reached)) from None
            raise
        return made, reached

    def pair_trusted(self, form, seat, act, chain, name, at, settings, count):
        """Decision 6, A-1, A-2, A-8: whether every trust handed since the first endpoint covers the new certificate,
        and it names every name the certificate served now names; where not - or where the console serves no
        certificate now (behind its proxy, or on loopback alone), said as what is true there - the second confirmation
        is asked, in words, by a refusal whose value the act must bring back. With no endpoint enrolled nothing is
        asked. Returns whether it was confirmed."""
        if not count:
            return False
        uncovered = []
        for handed in self.trusts_handed(settings, count):
            ok, judged_ = installation.covered(handed["way"], handed["pem"], chain, name, at)
            if not ok and judged_ not in uncovered:
                uncovered.append(judged_)
        held = {n.lower() for n in installation.names_read(chain[0])}
        dropped = [n for n in (self.facts or {}).get("names", []) if n.lower() not in held]
        behind = self.serving is None or self.origin is not None
        if not uncovered and not dropped and not behind:
            return False
        what = [installation.fingerprint(chain[0]), name, uncovered, dropped, behind]
        if self.confirmed(form, seat, act, what, count):
            return True
        said = (words.pair_silence_behind(count, self.origin is not None) if behind else
                words.pair_silence(count, "; ".join(uncovered) or words.TRUST_COVERED, dropped))
        raise self.ask(seat, act, what, said, count, certificate=installation.chain_pem(chain).decode("ascii"),
                       reached=name)

    def installation_shown(self, whose, may, memo):
        """What the page shows: whose, the certificate served now and where it comes from, the one before, a request
        waiting for its certificate, what rules at the next start, the address, the proxy, the trust handed out now
        and before with the endpoints' count (decision 6, before any act; counted once, A-9), and what this start
        fell back from."""
        settings, unread = None, None
        if self.state is not None:
            try:
                settings = self.installation_settings()
            except (installation.Refused, OSError) as exc:
                unread = str(exc) if isinstance(exc, installation.Refused) else type(exc).__name__
        s = settings or dict(installation.DEFAULT, handed=[])
        pending = None
        if s["pending"]:
            try:
                text = installation.read(os.path.join(installation.pair_folder(self.state, s["pending"]),
                                                      installation.REQUEST)).decode("ascii")
            except (installation.Refused, OSError, UnicodeDecodeError):
                text = None
            pending = {"names": s["names"] or [], "text": text}
        before = None
        if s["before"] == installation.UNIT:
            before = installation.facts_of(self.unit["cert"]) if self.unit["cert"] else None
        elif s["before"]:
            before = installation.facts_of(installation.pair_paths(self.state, s["before"])[0])
        served = installation.facts_of(self.cert) if self.cert else None
        next_pair = None
        if s["pair"] and (not self.cert or installation.pair_paths(self.state, s["pair"])[0] != self.cert):
            next_pair = installation.facts_of(installation.pair_paths(self.state, s["pair"])[0])
        way = machine.way_of(self.facts) if self.facts else None
        count = self.endpoints_once(memo)
        handed = [installation.entry_shown(e) for e in self.trusts_handed(s, count)]
        now_ = self.trust_entry()   # ADR-0014 B-0 (P4.4): the trusts kept, each with what it stood on and since when
        kept = [dict(installation.entry_shown(e), id=trust_kept_id(e), in_force=now_ is not None and (
            now_["way"], now_["pem"]) == (e["way"], e["pem"])) for e in s["handed"]]
        # ADR-0029 AA-7, AB-3: the one next step - to who may act on it, a request that waits for its certificate.
        # What is kept and is not in force is said in its own section alone: a start may not bring it
        step = (words.INSTALLATION_STEP_REQUEST, "authority") if pending and may else None
        fell = self.started.fell if self.started else []
        found = ((self.state is None, words.INSTALLATION_STANDING_STATE, "authority"),
                 (unread, words.INSTALLATION_STANDING_UNREAD, "restart"),
                 (fell, words.INSTALLATION_STANDING_FELL, "restart"))
        return {"whose": whose, "may": may, "state": self.state is not None, "restarts": self.restarts,
                "step": step, "tls": bool(self.cert),
                "standing": [(line, section) for stands, line, section in found if stands],
                "served": served, "source": "console" if self.cert and self.cert != self.unit["cert"] else "unit",
                "before": before, "has_before": s["before"] is not None, "pending": pending, "next_pair": next_pair,
                "listen_now": self.listen_now(), "listen_set": s["listen"],
                "origin_now": self.origin, "origin_set": s["origin"], "unit": self.unit, "trust": s["trust"],
                "way": way, "count": count, "unread": unread, "handed": handed, "kept": kept,
                "fell": fell, "rules": self.started.rules if self.started else [],
                "kinds": installation.KINDS, "trusts": installation.TRUSTS}

    @staticmethod
    def code_ends(at):
        return written(seconds(at) + store.CODE_DAYS * 86400)

PROVIDER_MAKER = store.PROVIDER_SUFFIX   # A-6: the provider's own makings, apart from every organisation's


class Makings:
    """ADR-0018 decision 3, A-6: the reports being made - at most each at once of each organisation (by its tenant's
    id) and of the provider, and at most most on the whole server; a refusal of the server's own says it is busy and
    nothing of whom. start() is None where the making may go on (stop() after it), else the page's words."""

    def __init__(self, each, most):
        self.lock, self.held, self.each, self.most = threading.Lock(), {}, each, most

    def start(self, owner):
        with self.lock:
            if self.held.get(owner, 0) >= self.each:
                return words.report_busy(self.each)
            if sum(self.held.values()) >= self.most:
                return words.REPORT_SERVER_BUSY
            self.held[owner] = self.held.get(owner, 0) + 1
            return None

    def stop(self, owner):
        with self.lock:
            self.held[owner] -= 1
            if not self.held[owner]:
                del self.held[owner]


def trust_kept_id(entry):
    """ADR-0014 B-0 (P4.4): a trust kept, as the page names it in its form - the first 32 hexadecimal digits of the
    SHA-256 of its way, its certificates and since when (public things alone)."""
    said = json.dumps([entry["way"], entry["pem"], entry["since"]], sort_keys=True).encode("ascii")
    return hashlib.sha256(said).hexdigest()[:32]


class _Held:
    """N-8: an open folder whose lock is held - let go when the console is gone (its process's end, or its object's)."""

    def __init__(self, fd):
        self.fd = fd

    def __del__(self):
        _fd_let_go(self.fd)


def _fd_let_go(fd):
    """N-8: an open folder let go (its lock with it); a failure here is nothing to say."""
    os.closerange(fd, fd + 1)


class Asked(policy.Refused):
    """ADR-0014 G-5 (P4.4): a group's act refused for a confirmation it asks in words - confirm: the value the act
    must bring back (ADR-0013 A-1), with what the page gives back beside it."""
    confirm = None


NAMED_KEPT_MOST = 512   # the groups' policies' places kept read, at most (a word names the very bytes: never stale)


def place_key(place):
    """A place as a page names it in a form: its system and its label (a label holds no colon, G-8)."""
    return "%s:%s" % (place["system"], place["label"])


MARKS_TAKEN = (0, 19, 0, 5)   # ADR-0014 I-6: the engine that takes a label holding a mark - 0.19.0+r2.5
ENGINE_WORD = re.compile(r"([0-9]{1,4})\.([0-9]{1,4})\.([0-9]{1,4})\+r2\.([0-9]{1,6})\Z")


def takes_marks(engine):
    """ADR-0014 I-6 (P4.4b): whether an endpoint's engine, as it said its version, takes a label that holds a mark that
    joins a letter: this repository's count of 0.19.0 from r2.5. Any other word - an earlier count, the base alone, one
    not of that form - is counted as one that does not (it refuses the policy whole)."""
    found = ENGINE_WORD.match(engine or "")
    return found is not None and tuple(int(x) for x in found.groups()) >= MARKS_TAKEN and found.group(1, 2, 3) == (
        "0", "19", "0")


def places_seen(said, named, system, more=0, other=0, held=None, in_force=None, refused=None):
    """ADR-0014 E-4 (P4.4; rule 4): what a page shows of an endpoint's protected places - from what it said, never
    from what the console sent. said: what it last said ([{label, state, why, cut}]), or None where it never said them;
    named: {system: [place]} of its group's policy in force; system: the one it said of itself (None: it never said it
    - every system's places are its). P4.4b (I-4): held - the word of the policy it says it holds - and in_force - its
    group's: a place the policy in force names is watched there only where it holds that very policy and says the
    place watched; holding another, or having refused it (refused: the word it refused), each such place is not watched
    there, with that as the reason. (I-5): a system it said that no place can be named for (macOS: D-18) - its places
    passed over, counted apart (apart: that system), never among those not watched. {said, unwatched: each place its
    group's policy names for its system that it does not say watched under that policy, {label, path, why, cut},
    count: its places not watched - said NOT protected, or not watched there - named, more, other, system, apart}."""
    apart = system if system and system not in policy.SYSTEMS else None
    if apart is not None:
        mine = []
    else:
        mine = list(named.get(system, ())) if system in policy.SYSTEMS else [p for ps in named.values() for p in ps]
    holds = not mine or in_force is None or held == in_force
    watched = {e["label"] for e in said or () if e.get("state") == "watched"} if holds else set()
    not_protected = {e["label"]: e for e in said or () if e.get("state") != "watched"}
    if holds:
        whys = {}
    elif refused is not None and refused == in_force:
        whys = {p["label"]: words.place_under_refused(in_force) for p in mine}
    else:
        whys = {p["label"]: words.place_under_other(held, in_force) for p in mine}
    unwatched = [{"label": p["label"], "path": p["path"], "why": whys.get(p["label"]) or (
        not_protected[p["label"]]["why"] if p["label"] in not_protected else words.PLACE_NOT_SAID_WHY),
        "cut": p["label"] not in whys and bool(not_protected.get(p["label"], {}).get("cut"))}   # ADR-0029 R-6
        for p in mine if p["label"] not in watched]
    count = 0 if apart is not None else len(set(not_protected) | {u["label"] for u in unwatched})
    return {"said": said, "unwatched": unwatched, "count": count, "named": len(mine), "more": more, "other": other,
            "system": system if system in policy.SYSTEMS else None, "apart": apart}


def sso_form_of(held, form=None):
    """ADR-0022: the single sign-on form's values as typed (form), or as held - never the secret."""
    if form is not None:
        return {"issuer": field(form, "issuer", sso.ADDRESS_MOST + 8).strip(),
                "client_id": field(form, "client_id", store.NAME).strip(),
                "trust": field(form, "trust", store.TRUST_MOST), "name_claim": field(form, "name_claim", 200).strip(),
                "group_claim": field(form, "group_claim", 200).strip(),
                "scopes": [sc for sc in sso.SCOPES_TICKED if field(form, "scope_" + sc, 8) == "on"],
                "scope_more": field(form, "scope_more", 64).strip(), "enabled": field(form, "enabled", 8) == "on"}
    if held is None:
        return {"issuer": "", "client_id": "", "trust": "", "name_claim": "", "group_claim": "",
                "scopes": [], "scope_more": "", "enabled": False}
    scopes = held["scopes"].split(" ")
    more = [sc for sc in scopes if sc != "openid" and sc not in sso.SCOPES_TICKED]
    return {"issuer": held["issuer"], "client_id": held["client_id"], "trust": held["trust"] or "",
            "name_claim": held["name_claim"], "group_claim": held["group_claim"] or "",
            "scopes": [sc for sc in sso.SCOPES_TICKED if sc in scopes], "scope_more": more[0] if more else "",
            "enabled": bool(held["enabled"])}


def sso_changes(held, settings):
    """ADR-0022 decision 2: a change of the setting, as the record says it - never the secret."""
    said = []
    for key, word in (("issuer", "issuer"), ("client_id", "client id"), ("name_claim", "name claim"),
                      ("group_claim", "roles claim"), ("scopes", "scopes")):
        if held is None or held[key] != settings[key]:
            said.append("%s %s" % (word, settings[key] or "none"))
    if held is None or held["trust"] != settings["trust"]:
        said.append("the trust %s" % ("the system's store" if settings["trust"] is None else "the authority given"))
    if settings["found"] is not None:
        said.append("the addresses confirmed: %s, %s, %s" % (settings["found"]["authorization"],
                                                            settings["found"]["token"], settings["found"]["keys"]))
    if settings["secret"] is not None:
        said.append("the client secret set anew")
    if held is None or bool(held["enabled"]) != settings["enabled"]:
        said.append("turned on" if settings["enabled"] else "turned off")
    return said or ["nothing changed"]


def pem_field(form, name):
    """ADR-0013: a PEM text of the page, as bytes, at most installation.PEM_MOST + 1 bytes kept (judged after)."""
    return field(form, name, installation.PEM_MOST).encode("utf-8", "replace")


def whole(form, name, bound, said):
    """ADR-0012 A-5: a field of a form whole - "" where it is not given; refused (policy.Refused, in words naming
    it) where it is longer than its bound, never cut."""
    value = form.get(name) if form is not None else None
    if not isinstance(value, str):
        return ""
    if len(value) > bound:
        raise policy.Refused([words.field_too_long(said, bound)])
    return value


def reason_of(form):
    """ADR-0012 decision 5: the reason given in words - (None, None) where none is given; (the reason, None); or
    (None, the words of its refusal) where it is longer than a reason is kept or holds a control character."""
    reason = field(form, "reason", store.REASON + 1).strip()
    if not reason:
        return None, None
    if len(reason.encode("utf-8", "surrogatepass")) > store.REASON or any(ord(ch) < 32 or ord(ch) == 127
                                                                           for ch in reason):
        return None, words.REASON_WRONG
    return reason, None


def policy_shown(state):
    """ADR-0012 decision 6: what an endpoint is shown to judge with - what it said, never what the server believes
    it sent: held (the word of its group's policy), behind (another word: both, and since when), refused (its
    engine's reason), taking none (its agent says nothing of policies), or lost (A-6: its group is not kept, and it
    is given no policy); with the time of the last beat that said it, and whether it said a list of rules off.
    ADR-0029 AR-1: or not_policy, before any of these - it says that the rules in force are not its policy's,
    whatever word it holds and whether or not its group is kept (kept says that); since is then of that word."""
    if state is None:
        return {"state": "none", "group": None, "href": None, "word": store.NO_POLICY, "held": None, "since": None,
                "refused": None, "off": [], "off_said": False, "more": 0, "at": None, "kept": True,
                "not_policy": None}
    said = state["said"]
    out = {"group": state["group_name"], "kept": state["kept"],
           "href": "/group?" + urllib.parse.urlencode({"id": state["group"]}) if state["kept"] else None,
           "word": state["word"], "held": None, "since": None, "refused": None, "off": [], "off_said": False,
           "more": 0, "at": None}
    out["not_policy"] = None
    if said is not None and said["takes"]:
        out.update(held=said["word"], off=said["off"] or [], off_said=said["off"] is not None, more=said["more"],
                   at=said["at"])
        if said["refused_word"] is not None and store.not_the_policys(said["refused"]):   # ADR-0014 B-0: its own
            out["not_policy"] = {"word": said["refused_word"], "why": said["refused"], "cut": said["refused_cut"]}
        elif said["refused_word"] is not None:
            out["refused"] = {"word": said["refused_word"], "why": said["refused"], "cut": said["refused_cut"]}
    if out["not_policy"] is not None:
        return dict(out, state="not_policy", since=said["since"])
    if not state["kept"]:   # A-6: its group is not kept: shown so, and given no policy
        return dict(out, state="lost")
    if said is None or not said["takes"]:
        return dict(out, state=policy_stands(None, None, state["word"]))
    stands = policy_stands(said["word"], said["refused_word"], state["word"])
    since = said["since"] if stands == "held" else None
    if stands == "behind":
        since = max([t for t in (state["made"], state["moved"]) if t] or [said["since"]])
    return dict(out, state=stands, since=since)


def policy_stands(held, refused, word):
    """ADR-0012 decision 6: how an endpoint stands with its group's policy (word; None: its group is not kept):
    held, the word it says it holds (None: it says nothing of policies); refused, the word it says it refused,
    or None. Never asked of one that says the rules in force are not its policy's (AR-1: policy_shown)."""
    if word is None:
        return "lost"
    if held is None:
        return "none"
    return "held" if held == word else "refused" if refused == word else "behind"


def document_shown(doc, offs):
    """ADR-0012 decision 6: a group's policy as its page shows it, beside the engine's catalog: each catalog rule -
    on, off by the policy (with the reason given) or by its YAML, and its thresholds; the rules added; the beat."""
    rows = []
    for rule in policy.catalog():
        entry = doc["overlay"].get(rule["id"], {})
        given = entry.get("thresholds", {})
        rows.append({"id": rule["id"], "severity": rule["severity"], "kind": rule["kind"],
                     "off": entry.get("status") == "off", "yaml_off": rule["status"] == "off",
                     "reason": offs.get(rule["id"]) if entry.get("status") == "off" else None,
                     "thresholds": [dict(t, set=given.get(t["name"])) for t in rule["thresholds"]],
                     "fixed": rule["fixed"]})
    known = {r["id"] for r in rows}
    added = [dict(a, off=doc["overlay"].get(a["id"], {}).get("status") == "off",
                  reason=offs.get(a["id"])) for a in doc["added"]]
    strange = sorted(set(doc["overlay"]) - known - {a["id"] for a in doc["added"]})
    return {"catalog": rows, "added": added, "beat": doc["agent"].get("beat"), "strange": strange,
            "off": [r for r in rows if r["off"]] + [a for a in added if a["off"]]}


def output_changes(held, settings):
    """ADR-0011 decision 1: what a setting of the output changed, in the record's words - never the token."""
    held = held or {}
    changes = []
    for word, name, column in (("address", "address", "address"), ("index", "index", "target_index"),
                               ("source", "source", "source"), ("source type", "sourcetype", "sourcetype")):
        if settings[name] != held.get(column):
            changes.append("%s %s" % (word, settings[name] if settings[name] is not None else "none"))
    for word, name in (("form", "form"), ("kind of destination", "kind"), ("path", "path")):   # ADR-0019
        if settings[name] != held.get(name, {"form": store.FORM_PRESENT, "kind": store.KIND_COLLECTOR}.get(name)):
            changes.append("%s %s" % (word, settings[name] if settings[name] is not None else "none"))
    if settings["token"] is not None:
        changes.append("the token set anew")
    if settings["trust"] != held.get("trust"):
        changes.append("trust: %s" % (words.OUTPUT_TRUST_GIVEN if settings["trust"] else words.OUTPUT_TRUST_SYSTEM))
    if settings["enabled"] and not held.get("enabled"):
        changes.append("turned on, from %s" % ("the beginning" if settings["beginning"] else "now"))
    elif not settings["enabled"] and held.get("enabled"):
        changes.append("turned off")
    return changes or ["set again, unchanged"]


def output_shown(row):
    """What the output's page shows of it (ADR-0011): never the token, only when one was set."""
    if row is None:
        return None
    return {"enabled": bool(row["enabled"]), "address": row["address"], "token_at": row["token_at"],
            "trial_asked": row["trial_asked"], "trial_at": row["trial_at"], "trial_answer": row["trial_answer"] or "",
            "index": row["target_index"] or "", "source": row["source"] or "", "sourcetype": row["sourcetype"] or "",
            "trust": row["trust"] or "", "set_at": row["set_at"], "set_by": row["set_by"],
            "sent_at": row["sent_at"], "failures": row["failures"], "failure": row["failure"] or "",
            "failed_at": row["failed_at"], "failing_since": row["failing_since"],
            "next_try": written(row["next_try"] / 1000.0) if row["next_try"] else None,
            "holds": bool(row["token"]),   # AB-4: whether a token is held, and never the token
            "waiting": words.output_waiting(row["waiting"]["events"], row["waiting"]["findings"],
                                            row["waiting"]["record"]) if row["waiting"] else words.OUTPUT_WAITING_OFF,
            "from": words.output_from(row["events_mark"], row["findings_mark"], row["record_mark"]),
            # ADR-0019: its form, kind and path; a change waiting to be told; the counts of what was sent
            "form": row["form"], "kind": row["kind"], "path": row["path"] or "",
            "form_said": words.FORM_WORDS[row["form"]], "kind_said": words.KIND_WORDS[row["kind"]],
            "told_seq": row["told_seq"], "told_at": row["told_at"], "told_answer": row["told_answer"] or "",
            "counted": Told(words.output_counted, *(row[k] for k in store.OUTPUT_COUNTS), Kept(
                row["counted_since"]) if row["counted_since"] else None)}


def finding_shown(row):
    """What a page shows of one of the server's own findings (ADR-0004 decision 5): the page escapes it."""
    state = {"silent": "silent", "heard again": "active"}.get(row["kind"], "alarm" if row["alarm"] else "active")
    return {"seq": row["seq"], "at": row["at"], "kind": words.finding_kind(row["kind"]), "state": state,
            "endpoint": row["endpoint"] or "",
            "href": "/endpoint?" + urllib.parse.urlencode({"name": row["endpoint"]}) if row["endpoint"] else None,
            "heard": row["heard"] or "", "beat": words.beat(row["beat"]) if row["beat"] else "",
            "detail": row["detail"] or ""}


# --- ADR-0029 Amendment D: the Overview's parts, each made of what its page read ------------------------------
NEEDS_MOST = 8     # D-3: the rows of what needs attention, at most
ALARMS_MOST = 5    # E-3: of them alarms, at most: three are left to the endpoints not heard, if so many are not
RECENT = 24 * 3600   # E-3: an alarm, or a hole in capture, stands in a row for so long after its receipt
LATEST_MOST = 5    # D-5
SAID_MOST = 240    # the characters of a line's summary, or of its subject, one row shows (chosen)
KINDS_MOST = 8     # D-6: the kinds the endpoints name themselves that are shown, at most (chosen)
# D-3: the highest level first. What carries an alarm and holds no level this console knows - the server's own
# findings among it - stands after the high ones: not judged low where nothing says it is
LEVEL_ORDER = {"high": 0, "medium": 2, "low": 3, "info": 4}
# D-6: the kind of a thing an endpoint names that it cannot see: its words up to what differs from one to
# another - a detail after a colon, since when, a process's number
UNSEEN_KIND = re.compile(r"(.+?)(?:: | since [0-9]{4}-[0-9]{2}-[0-9]{2}T| \(pid [0-9]+\)).*\Z", re.S)


def cut_to(text, most):
    """A text of a line in a row's few words: whole within most characters, else cut there and marked as cut."""
    return text if len(text) <= most else text[:most - 3].rstrip() + "..."


LINES_AT, RUNS_AT = "lines", "runs"   # ADR-0029 R-4: two of the sections of an endpoint's page (words.SECTIONS)


def endpoint_at(name, section=None, **place):
    """The address of an endpoint's page, of a place in its lines or its runs, and - R-5 - with a section's mark
    at its end, by which the browser opens the page there."""
    return "/endpoint?" + urllib.parse.urlencode(dict({"name": name}, **place)) + (
        "#" + section if section else "")


ALARMS = "alarms"   # ADR-0029 P-3: the whole list of the endpoints' alarms, by the address their counts lead to


def findings_at(show=None, **place):
    """ADR-0029 O-5: the address of the Alerts page under a filter of the endpoints' list, and of a place in
    it."""
    asked = dict({"show": show} if show else {}, **place)
    return "/findings" + ("?" + urllib.parse.urlencode(asked) if asked else "")


SHOWS_NOTHING = ("Zs", "Zl", "Zp", "Cc", "Cf")   # a space of any kind, and a character of no form of its own
# ADR-0029 R-1: and those Unicode counts as a letter, a symbol, a mark or none, which show nothing all the same:
# the joiner of graphemes; the fillers of Hangul, of Khmer and of Khitan; the blanks of Braille, of the
# hieroglyphs and of music; the variation selectors; and the places it keeps for more that show nothing
BLANKS = frozenset((0x034F, 0x115F, 0x1160, 0x17B4, 0x17B5, 0x2065, 0x2800, 0x3164, 0xFFA0, 0x13441, 0x13442,
                    0x16FE4, 0x1D159, *range(0x180B, 0x1810), *range(0xFE00, 0xFE10), *range(0xFFF0, 0xFFF9),
                    *range(0xE0000, 0xE1000)))


# ADR-0029 U-6: and those it counts as marks of format which show all the same, each drawn about the figures or
# the letters after it: the signs of a number, a year, a page and a verse's end of Arabic, Syriac's sign of an
# abbreviation, Arabic's signs of a pound and a piastre, and Kaithi's two of a number
FORMAT_SHOWN = frozenset((*range(0x0600, 0x0606), 0x06DD, 0x070F, 0x0890, 0x0891, 0x08E2, 0x110BD, 0x110CD))


def shows(ch):
    """R-1: whether a character of a text can be seen."""
    return ord(ch) in FORMAT_SHOWN or unicodedata.category(ch) not in SHOWS_NOTHING and ord(ch) not in BLANKS


# U-6: the kinds of character that can move what stands beside them on a line: those read from the right to the
# left, and the marks of direction themselves
TURNS = frozenset(("R", "AL", "RLE", "LRE", "RLO", "LRO", "PDF", "RLI", "LRI", "FSI", "PDI"))


def sent_shown(text):
    """ADR-0029 U-6, a page's filter: a text an endpoint sent, where a character of it can move what stands
    beside it, in an element of its own that the stylesheet sets as a line of its own (class sent): what it
    holds, a mark that ends another's part among it, moves nothing outside it. The text itself is as it came,
    and any other text is given back as it is."""
    if not isinstance(text, str) or not any(unicodedata.bidirectional(ch) in TURNS for ch in text):
        return text
    return Html('<bdi class="sent">%s</bdi>' % escape(text))


def summary_of(got):
    """ADR-0029 P-5: the summary of a line (shown()), or "": one of characters that show nothing is none."""
    return got["summary"] if any(map(shows, got["summary"])) else ""


def label_of(text):
    """R-1: a text in a row's few words, or in a label's: its spaces one each, and cut; "" where nothing of it
    shows. U-6: where nothing of what is left once it is cut shows, it begins at the first character that does:
    a label says that there is none only where none is in sight."""
    text = " ".join(text.split())
    kept_ = text if len(text) <= SAID_MOST else text[:SAID_MOST - 3]
    if not any(map(shows, kept_)):
        text = text[next((n for n, ch in enumerate(text) if shows(ch)), len(text)):]
    return cut_to(text, SAID_MOST)


def severity_said(got):
    """R-1: the severity of a line (shown()) as its row's "More" gives it: the text as it came; between marks,
    with why, where it holds a space at an end, two together or any character that shows nothing, so that the
    eye sees that it is not the word it looks like; None where the line gave none."""
    text = got["severity"]
    if not got["graded"]:
        return None
    why = words.SEVERITY_EMPTY if not any(map(shows, text)) else words.SEVERITY_UNSEEN if (
        text != " ".join(text.split()) or not all(ch == " " or shows(ch) for ch in text)) else None
    if why is None:
        return text
    kept_ = sent_shown(text)   # U-6: the marks and the reason stay where they are, whatever stands between them
    return words.severity_marked(text, why) if kept_ is text else Html(
        escape(words.severity_marked("\0", why)).replace("\0", kept_))


def alert_shown(row, t):
    """ADR-0029 O-3: what the Alerts list shows of an endpoint's line that carries an alarm - shown(), and with
    it: whether it is a hole in capture; word, High, Medium or Low where its level, as it was read from the
    line, is the one that word's filter finds (P-1), else None, and then whether its severity is another
    (other), as any is but a hole's own; what happened, in the words of its summary, else that it gives none and
    how a line of a kind not known begins; the same in few words; how long ago the server received it; and open,
    its endpoint's page at its lines, from this very line on (O-6, R-5), by the address that page's own "Older"
    leads by. R-5: an endpoint's page shows its lines so too, those that carry no alarm among them: a line that
    came as its digest alone says so in place of what happened, and its kind stands in few words (kind_said)."""
    got = shown(row)
    word, other = severity_word(got)
    happened = summary_of(got) or (got["line"] if got["line"] and not row["line"] else
                                   cut_to(words.no_summary(got["line"]), SAID_MOST))
    return dict(got, hole=got["kind"] == "hole", happened=happened, brief=label_of(happened) or words.no_summary(),
                word=word, other=other, said_severity=severity_said(got),
                kind_said=label_of(got["kind"]) or words.KIND_NONE,
                ago=ago_of(row["received"], t) or "",   # AD-4: a time that is none is shown as it is kept
                open=endpoint_at(row["endpoint"], LINES_AT, before=row["seq"] + 1))


def severity_word(got):
    """P-1, Q-2: a line's severity (shown()) in the one word the Alerts list and the Overview give it: (High,
    Medium or Low where its level is the one that word's filter finds, else None; whether it is another, as any
    is but a hole's own)."""
    level = got["level"]
    word = words.ALERTS_SHOWN[level][0] if level in words.ALERTS_SHOWN else None
    return word, word is None and not (got["kind"] == "hole" and level == "hole")


def standing(file, said, places, alarmed=0, notices=None):
    """ADR-0029 R-2: each alarm that stands for an endpoint now, [(one line, the section that says it whole)]:
    what its agent said of the engine's file (file, or None); what it said of its policy (policy_shown); and its
    protected places (places_seen). U-6: before them, how many alarms its newest lines hold (alarmed); and with
    them the places it says are not protected, and the findings nobody at the machine was told of (notices, as
    the store holds them, or None). [] where none stands, and then nothing is said of it: no word of calm."""
    bare = sum(1 for place in places["said"] or () if place["state"] != "watched")
    nobody = notices["nobody"] if notices is not None else 0
    found = ((alarmed, words.standing_lines(alarmed), LINES_AT),
             (file, words.STANDING_FILE, "machine"), (said["not_policy"], words.NOT_POLICY_SHOWN, "policy"),
             (places["said"] is None, words.STANDING_PLACES, "cannot-see"),
             (bare, words.standing_unprotected(bare), "cannot-see"),
             (not said["kept"], words.STANDING_LOST, "policy"),   # AR-1: by what is kept, whatever its state
             (said["refused"], said["refused"] and words.refused_shown(said["refused"]["word"]), "policy"),
             (nobody, words.standing_nobody(nobody), "machine"))
    return [(line, section) for stands, line, section in found if stands]


def ago_of(at, t):
    """ADR-0029 AA-5, AA-6: how long ago a kept time was, by the page's own clock (t, in seconds); None where
    none is kept, or what is kept is no time (a row changed at the database: the page still shows it, as it
    is)."""
    try:
        return made_ago(at, t)
    except (store.StoreError, ValueError):
        return None


def output_standing(row, sealed, unopened):
    """ADR-0029 AA-5: each alarm that stands for the organisation's output now, [(one line, the section that
    says it whole)]: the server's key not given (sealed), its token that does not open (token_unopened) or is
    not held (AB-4), and its failures in a row. [] where none stands, and then nothing is said of it: no word of
    calm (Amendment G)."""
    failures = row["failures"] if row is not None else 0
    found = ((not sealed, words.OUTPUT_STANDING_KEY),
             (unopened, words.OUTPUT_STANDING_TOKEN if row and row["token"] else words.OUTPUT_STANDING_NO_TOKEN),
             (failures, words.output_standing_failures(failures)))
    return [(line, "output") for stands, line in found if stands]


def settings_standing(held, why, more):
    """ADR-0029 AA-4: each alarm that stands for the Settings page now, [(one line, the section that says it
    whole)]: the provider's addresses changed (held: single sign-on as the store holds it, or None), why it
    cannot be set or turned on here (the section's own sentence, or None) - only where it is set (AB-5) - and
    more reading tokens held than are listed. [] where none stands, and then nothing is said of it: no word of
    calm (Amendment G)."""
    found = ((held and held["differs"], words.SSO_DIFFERS, "sso"),
             (held and why, why, "sso"),
             (more, words.READ_STANDING_MORE, "reading"))
    return [(line, section) for stands, line, section in found if stands]


def fleet_at(show=None, group=None, text=None, **place):
    """ADR-0029 L-3, L-4: the address of the Endpoints list under a filter, a group and what was typed, and of a
    place in it."""
    asked = {key: value for key, value in dict(show=show, group=group, q=text, **place).items() if value}
    return "/fleet" + ("?" + urllib.parse.urlencode(asked) if asked else "")


def group_at(gid, section=None, **place):
    """ADR-0029 U-5: the address of a group's page, of a place in its endpoints or its history, of a section."""
    return "/group?" + urllib.parse.urlencode(dict({"id": gid}, **place)) + ("#" + section if section else "")


def made_ago(made, t):
    """How long ago a group's policy in force was made; None where none was."""
    return words.since_ago(words.ago_short(t - seconds(made))) if made else None


def group_says(gid, policies):
    """U-4: what a group's endpoints say of its policy (places_counted), a state each that holds one - V-4:
    first those that say the rules in force are not the policy's: [(the state, its words with how many, the
    address of the Endpoints list it counts, or None: no filter holds)]."""
    held = policies.get(gid, {})
    return [(state, words.group_said(state, held[state]),
             fleet_at(state, gid) if state in ("not_policy", "behind") else None)   # AR-3: and its own list
            for state in ("not_policy", "refused", "behind", "none", "held") if held.get(state)]


def group_standing(counts, seen, strange):
    """U-5: each alarm that stands for a group now, [(the state whose mark it wears, one line, the section that
    says it whole)]: of its endpoints those silent and those of a broken record (counts), those that refused a
    policy or whose protected places are not all watched (places_counted); and the entries of its policy that
    name no rule. [] where none stands, and then nothing is said of it: no word of calm (Amendment G)."""
    found = (("alarm", seen["refusals"], words.group_refused, "endpoints"),
             ("alarm", len(strange), words.group_strange, "policy"),
             ("silent", counts["silent"], words.group_silent, "endpoints"),
             ("break", counts["broken"], words.group_broken, "endpoints"),
             ("unwatched", seen["count"], lambda n: words.group_unwatched(n, seen["total"]), "endpoints"))
    return [(state, said(n), section) for state, n, said, section in found if n]


# M-3, AR-3: a counted state, and the filter of the list it counts
LISTED = {"silent": "silent", "break": "broken", "not_policy": "not_policy"}


def listed_at(state):
    """M-3: the address of the list a count of endpoints counts, by the state it counts."""
    return fleet_at(LISTED.get(state))


def unwatched_of(places):
    """M-5: how many protected places of an endpoint are not watched (places_seen), as its "More" counts them; 0
    where its system has none, or it was not read."""
    return places["count"] if places is not None and not places["apart"] else 0


def unsaid_of(places):
    """ADR-0029 V-7 (rule 4), as M-5: whether an endpoint has not said its protected places (places_seen), as
    its own page says it of any (standing); False where it was not read."""
    return places is not None and places["said"] is None


def find_typed(text):
    """ADR-0029 M-4: what was typed in the list's Find: (the text to look for, or None: nothing to; the text as
    its field shows it again, a control character in its mark's place; why it is refused, in words, or None).
    The bound is one, the store's own of a name, counted here alone: the field itself cuts nothing."""
    text = text.strip()
    if not text or name_problem(text) is None:
        return text or None, text, None
    size = len(text.encode("utf-8", "surrogatepass"))
    return None, "".join("\ufffd" if ord(ch) < 32 or ord(ch) == 127 else ch for ch in text), (
        words.find_too_long(size, store.NAME) if size > store.NAME else words.FIND_NOT_TEXT)


def server_marked(row):
    """E-4: whether one of the server's own findings wears a mark: an alarm, a silence and its end do; any other
    is a note, and wears none - the seen mark says that a thing was seen whole."""
    return finding_shown(row)["state"] in ("alarm", "silent") or row["kind"] == "heard again"


def server_shown(row, t):
    """ADR-0029 O-4: what the Alerts list shows of one of the server's own findings: finding_shown(), its kind
    in a plain word, whether it wears a mark, how long ago, and how often its endpoint reports."""
    return dict(finding_shown(row), plain=words.server_plain(row["kind"]), marked=server_marked(row),
                ago=ago_of(row["at"], t) or "",
                every=words.beat_said(row["beat"]) if row["beat"] else "")


def server_alarm(row):
    """Whether one of the server's own findings is an alarm as Findings marks it (finding_shown): a silence is
    said as silence, by its endpoint's own state."""
    return finding_shown(row)["state"] == "alarm"


def alarms_among(alerts):
    """D-8: how many alarms stand among the newest alerts (alerts_page): each of the endpoints' lines there
    carries one - a finding, or a hole in capture - and those of the server's own findings that are alarms."""
    return len(alerts["rows"]) + sum(1 for r in alerts["server"] if server_alarm(r))


def counts_read(alarms, alerts):
    """G-1: what the part of what needs attention says where it shows no row - counts alone, as they were read:
    [(words, link)], the link None where a count was not read, which its words say. alerts: alerts_page(), or
    None; alarms: the counts over every endpoint, or None."""
    n = alarms_among(alerts) if alerts is not None else None
    out = [(words.COUNT_ALARMS_UNREAD, None) if n is None else (words.strip_alarms(n), findings_at(ALARMS))]
    if alarms is None:
        return out + [(words.GLANCE_COUNTS_UNREAD, None), (words.COUNT_BROKEN_UNREAD, None)]
    return out + [(words.strip_said(state, count), listed_at(state)) for state, count in (
        ("active", alarms["endpoints"] - alarms["silent"]), ("silent", alarms["silent"]),
        ("break", alarms["broken"]))]


def alert_row(r, t):
    """An endpoint's line that carries an alarm (shown()), as a row of the Overview, its severity in the Alerts
    list's own word (Q-2). R-5: Open leads to the line itself, on its endpoint's page, as that list's does."""
    hole, (word, other) = r["kind"] == "hole", severity_word(r)
    return {"mark": "alarm", "exact": words.STATES["alarm"],   # E-4
            "tone": "alarm" if hole else "other" if other else r["level"],
            "word": words.ATTENTION_HOLE if hole else word or words.OTHER_SEVERITY,
            "said": next(filter(None, map(label_of, (r["summary"], r["line"], r["kind"]))), words.no_summary()),
            "lead": False,   # P-5, R-1
            "subject": cut_to(r["subject"], SAID_MOST),
            "name": r["endpoint"], "href": r["href"], "at": r["received"],
            "sub": words.since_ago(words.ago(t - seconds(r["received"]))),
            "open": endpoint_at(r["endpoint"], LINES_AT, before=r["seq"] + 1)}


def server_row(row, t):
    """One of the server's own findings, as a row of the Overview: it holds no level, and its word says what
    it is."""
    state, known = finding_shown(row)["state"], server_marked(row)
    return {"mark": words.MARKS[state] if known else None, "exact": words.STATES[state], "tone": "other",
            "word": words.PLAIN[state] if known else words.NOTE, "said": words.server_short(row["kind"]),
            "lead": False, "subject": "", "name": row["endpoint"] or None,
            "href": endpoint_at(row["endpoint"]) if row["endpoint"] else None, "at": row["at"],
            "sub": words.since_ago(words.ago(t - seconds(row["at"]))),
            "open": "/findings?" + urllib.parse.urlencode({"server_before": row["seq"] + 1})}


def endpoint_row(e, t, state, said, sub):
    """An endpoint that is silent, or whose record is broken, as a row of what needs attention. R-5: Open leads to
    its lines where a line of it breaks its record; a silence is of no line, and its page's head says it."""
    return {"mark": words.MARKS[state], "exact": words.STATES[state], "tone": "hole",
            "word": words.PLAIN[state], "said": said, "lead": True, "subject": "", "name": e["name"],
            "href": endpoint_at(e["name"]), "at": e["heard"], "sub": sub,
            "open": endpoint_at(e["name"], LINES_AT if state == "break" else None)}


def attention(alarms, lines, server, silent, broken, t, past):
    """D-3, E-3: what needs attention, the most pressing first - the alarms among the newest alerts (lines:
    shown(); server: the server's findings) received in the last RECENT seconds by the server's clock, the
    highest level first and the newest first in each, ALARMS_MOST at most; the silent endpoints; the broken
    records; the holes in capture of the same time: NEEDS_MOST rows in all. silent, broken (M-2): the first of
    the Endpoints page's own list of each, in its order, or None: not read; alarms: the counts over every
    endpoint, or None; past: how many alarms stand past the newest alerts, or None. {rows, beneath: [(words,
    link)], what the rows do not show, a line for each kind there is of it - none where nothing is}."""
    def recent(at):
        return t - seconds(at) <= RECENT
    raised = [(LEVEL_ORDER.get(r["severity"], 1), alert_row(r, t)) for r in lines if r["kind"] != "hole"]
    raised += [(1, server_row(r, t)) for r in server if server_alarm(r)]
    raised.sort(key=lambda pair: pair[1]["at"], reverse=True)
    raised.sort(key=lambda pair: pair[0])
    holes = [alert_row(r, t) for r in lines if r["kind"] == "hole"]
    of_day = [row for _level, row in raised if recent(row["at"])]
    holes_of_day = [row for row in holes if recent(row["at"])]
    silent, broken = silent or (), broken or ()
    counted = alarms or {"silent": 0, "broken": 0}   # over every endpoint, past those read

    def of_read(said, read):   # F-2: counted from the endpoints read alone, and said so
        return said if alarms is not None else lambda count, shown_: said(count, shown_, read=len(read))
    kinds = (
        (of_day, len(of_day), words.attention_alarms, findings_at(ALARMS)),   # O-9
        ([endpoint_row(e, t, "silent", words.attention_silent(words.ago(t - seconds(e["heard"]))),
                       words.attention_silent_sub(e["beat"])) for e in silent],
         max(len(silent), counted["silent"]), of_read(words.attention_silents, silent), listed_at("silent")),
        ([endpoint_row(e, t, "break", words.ATTENTION_BROKEN, "%s; %s" % (
            words.attention_broken_sub(e["breaks"]), words.heard_ago(words.ago(t - seconds(e["heard"])))))
          for e in broken], max(len(broken), counted["broken"]), of_read(words.attention_brokens, broken),
         listed_at("break")),
        (holes_of_day, len(holes_of_day), words.attention_holes, findings_at("holes")))   # P-4
    rows, beneath = [], []
    for of_kind, total, said, to in kinds:
        taken = of_kind[:min(NEEDS_MOST - len(rows), ALARMS_MOST if of_kind is of_day else NEEDS_MOST)]
        rows += taken
        if total > len(taken):
            beneath.append((said(total - len(taken), len(taken)), to))
    old = len(raised) + len(holes) - len(of_day) - len(holes_of_day)
    if old:
        beneath.append((words.attention_day_old(old), findings_at(ALARMS)))
    if past:
        beneath.append((words.attention_past(past, PAGE), findings_at(ALARMS)))
    return {"rows": rows, "beneath": beneath}


def latest(lines, server, t):
    """D-5: the newest of Findings' two lists together, by the server's clock."""
    rows = [alert_row(r, t) for r in lines[:LATEST_MOST]] + [server_row(r, t) for r in server[:LATEST_MOST]]
    return sorted(rows, key=lambda r: r["at"], reverse=True)[:LATEST_MOST]


def policies_counted(held, states):
    """D-4: of the endpoints read, how many stand in each state of their group's policy (policy_shown), the
    first four always and a missing group's where there is one: [(state, count)]. W-3 (rule 4): those that say
    the rules in force are not the policy's stand first, where there is one - a state of its own (AR-1)."""
    counts = dict.fromkeys(("not_policy", "held", "behind", "refused", "none", "lost"), 0)
    for e in held:
        counts[policy_shown(states.get(e["name"]))["state"]] += 1
    return [(state, n) for state, n in counts.items() if n or state not in ("not_policy", "lost")]


def unseen_kinds(held, places, lines):
    """D-6: what cannot be seen, by its kind, each with how many endpoints hold it and a link to where it is
    said in full - the endpoint's own page where it is one alone: {rows: [{mark, count, said, more, to}],
    left: the kinds the endpoints name that are not shown}. places: places_counted(), or None: not read, and
    said apart."""
    def fleet_kind(names, said, more=None):
        return {"mark": "unseen", "count": words.endpoints_said(len(names)), "said": said, "more": more,
                "to": endpoint_at(names[0]) if len(names) == 1 else "/fleet"}
    named = {}
    for e in held:
        for text in e["blind"]:
            text = str(text)
            kind = UNSEEN_KIND.match(text)
            kind = words.UNSEEN_LEFT_OUT if LEFT_OUT.match(text) else kind.group(1) if kind else text
            of_kind = named.setdefault(kind, {"names": [], "texts": set()})
            of_kind["texts"].add(text)
            if e["name"] not in of_kind["names"][-1:]:
                of_kind["names"].append(e["name"])
    ordered = sorted(named.items(), key=lambda pair: (-len(pair[1]["names"]), pair[0]))
    rows = []
    if places is not None:
        by_name = sorted(places["rows"].items())   # as places_cell says each, on the Fleet
        apart_ = [n for n, p in by_name if p["apart"]]
        unwatched = [n for n, p in by_name if p["count"] and not p["apart"]]
        unsaid = [n for n, p in by_name if p["said"] is None and not (p["count"] or p["apart"])]
        rows += [fleet_kind(names, said(len(names))) for names, said in (
            (unwatched, words.unseen_unwatched), (unsaid, words.unseen_places_unsaid),
            (apart_, words.unseen_apart)) if names]
    for kind, got in ordered[:KINDS_MOST]:
        one = len(got["texts"]) == 1 and kind != words.UNSEEN_LEFT_OUT   # said alike by each: whole
        rows.append(fleet_kind(got["names"], words.unseen_named(next(iter(got["texts"])) if one else kind),
                               None if one else words.unseen_ways(len(got["texts"]))))
    unnamed = [e["name"] for e in held if not e["host"] or not e["os"]]
    unplaced = [e["name"] for e in held if not e["address"]]
    for names, said in ((unnamed, words.unseen_machine_unsaid), (unplaced, words.unseen_address_unknown)):
        if names:
            rows.append(fleet_kind(names, said(len(names))))
    holes = [r for r in lines if r["kind"] == "hole"]
    if holes:
        on = len({r["endpoint"] for r in holes})
        rows.append({"mark": "alarm", "count": None, "said": words.unseen_holes(len(holes), on), "more": None,
                     "to": findings_at("holes")})   # P-4
    return {"rows": rows, "left": max(0, len(ordered) - KINDS_MOST)}


def read_shown(row, at):
    """ADR-0020 decision 18: a reading token as the Settings page shows it - never its digest, never from where."""
    t = seconds(at)
    if row["ended"] is not None:
        state = {store.READ_BY_DATE: "date", store.READ_BY_COPY: "copy"}.get(row["end_how"], "ended")
    else:
        state = "past" if seconds(row["ends"]) <= t else "live"
    since = row["used"] or row["made"]
    unused = state == "live" and t - seconds(since) > store.READ_UNUSED_DAYS * 86400
    return {"id": row["id"], "name": row["name"], "maker": row["maker"], "made": row["made"], "ends": row["ends"],
            "kinds": row["kinds"].split(","), "quiet": words.read_quiet_said(row["quiet"]),
            "used": row["used"], "unused": words.READ_UNUSED if unused else None,
            "hour": hour_told(row["hour"]), "failures": row["failures"] if row["failed_hour"] == written(
                t // 3600 * 3600) else 0, "state": state, "ended": row["ended"], "ender": row["ender"]}


def hour_told(hour):
    """ADR-0025 A-1: the words of a reading token's last hour, the hour in them in the page's zone."""
    if hour is None:
        return words.read_hour_said(None)
    return Told(lambda at: words.read_hour_said(dict(hour, hour=at)), Kept(hour["hour"]))


# --- ADR-0016: an endpoint's timeline, the search ----------------------------------------------------------------

def time_param(text):
    """A-2: a time typed, taken only where it is the one written form in ASCII digits and a real instant; else
    None. (The API's and the kept lines' own reading: unchanged by ADR-0025, decision 1.)"""
    return text if store.TIME_FORM.match(text) and event.instant(text) else None


def typed_time(text):
    """ADR-0025 decision 6: a time a person types in a page's form - the one written form of UTC, as before
    (time_param); or a time that carries its own offset (2026-11-28T14:00:00+04:00, its milliseconds given or not),
    turned to the instant it names, in the one written form. Else None: a time with no zone and no Z is refused,
    never read as the organisation's (a span read an hour wrong hides evidence); so is -00:00, an offset RFC 3339
    says is not known."""
    if not isinstance(text, str):
        return None
    if store.TIME_FORM.match(text):
        return time_param(text)
    given = TYPED_OFFSET.match(text)
    if given is None:
        return None
    stamp, part, sign, hours, minutes = given.groups()
    if int(hours) > 23 or int(minutes) > 59 or (sign == "-" and hours == minutes == "00"):
        return None
    try:
        moment = datetime.datetime.strptime(stamp + (part or ".000"), "%Y-%m-%dT%H:%M:%S.%f")
        moment -= (1 if sign == "+" else -1) * datetime.timedelta(hours=int(hours), minutes=int(minutes))
    except (ValueError, OverflowError):
        return None
    at = "%04d-%02d-%02dT%02d:%02d:%02d.%03dZ" % (moment.year, moment.month, moment.day, moment.hour, moment.minute,
                                                  moment.second, moment.microsecond // 1000)
    return at if store.TIME_FORM.match(at) and event.instant(at) else None


def span_of(params, offered, days):
    """ADR-0016 decisions 2 and 3, A-2, A-10: (since, until, hours, problem) of a request's params - by its start and
    its end (since, until: each a time of UTC in the one written form of ASCII digits, no space before or after; the
    end not taken), or by the hours before now (hours: one of offered; SPAN_DEFAULT where neither is given); at most
    days long. problem: the page's words where it does not fit, which never say back what was given."""
    since_text, until_text = field(params, "since", TIME_MOST), field(params, "until", TIME_MOST)
    if since_text or until_text:
        since, until = typed_time(since_text), typed_time(until_text)
        if since is None or until is None:
            return None, None, None, words.SPAN_TIME_WRONG
        if not store.millis(since) < store.millis(until):
            return None, None, None, words.SPAN_ORDER
        if store.millis(until) - store.millis(since) > days * store.DAY:
            return None, None, None, words.span_too_long(days)
        return since, until, None, None
    text = field(params, "hours", 8)
    hours = SPAN_DEFAULT if not text else next((h for h in offered if str(h) == text), None)
    if hours is None:
        return None, None, None, words.SPAN_TIME_WRONG
    until = now()
    return written(seconds(until) - hours * 3600), until, hours, None


def not_known(exc, said, unknown=words.STORE_ACT_NOT_KNOWN):
    """ADR-0024 C-5: the words of an act the store refused (said, which say that nothing was changed) - or, where the
    store failed at the commit itself (exc.unsure), the words that it is not known whether the act was done (unknown:
    Amendment D's own, where the page's are other than most pages')."""
    return unknown if exc.unsure else said


def span_typed(params, hours, problem):
    """ADR-0025 B-4: {since, until} as the form gives them back in its fields - each time as it was typed, its offset
    with it, where span_of() read both; empty where the span is the hours' or was refused (never said back)."""
    return {k: "" if hours is not None or problem else field(params, k, TIME_MOST) for k in ("since", "until")}


def text_fits(text, bound):
    """A text of 1 to bound bytes of UTF-8 with no control character."""
    try:
        size = len(text.encode("utf-8"))
    except UnicodeEncodeError:
        return False
    return 0 < size <= bound and not any(ord(ch) < 32 or ord(ch) == 127 for ch in text)


SEARCH_FITS = {   # ADR-0016 decision 3: each field's form - a fixed list, an exact form, or a bounded text
    "endpoint": lambda v: name_problem(v) is None,
    "kind": lambda v: v in store.LINE_KINDS + store.FINDING_KINDS,
    "rule": lambda v: len(v) <= store.RULE_MOST and store.RULE_FORM.match(v) is not None,
    "technique": lambda v: store.TECHNIQUE.match(v) is not None,
    "level": lambda v: v in store.LEVELS,
    "broken": lambda v: v in ("yes", "no"),
    "program": lambda v: text_fits(v, store.NAME),
    "words": lambda v: text_fits(v, store.SEARCH_WORDS),
    "unread": lambda v: v in store.FIELDS}


# ADR-0029 AD-2: the filters that stand in the search's one closed part, open where any of them is set or refused
SEARCH_MORE = ("rule", "technique", "broken", "program", "unread")


def search_asked(kept_):
    """ADR-0029 AD-2: the filters in force of a search, [(its field's name, what was asked of it)]: a choice of a
    fixed list in that list's words, any other as the form gives it back in its field (search_values: only what fits
    it). The page escapes them."""
    said = {"kind": lambda v: words.finding_kind(v) if v in store.FINDING_KINDS else v,
            "broken": words.SEARCH_BROKEN.get, "unread": words.UNREAD_FIELDS.get}
    return [(words.SEARCH_FIELDS[k], said.get(k, str)(kept_[k])) for k in SEARCH_PARAMS if k in kept_]


def search_values(q):
    """ADR-0016 decision 3: the search's fields of a posted form (A-8: never of an address) - (the values for the
    store, those shown again in the form, the names of the fields refused). A value that does not fit its field, or
    holds a space at an end, is refused by the field's name alone: never said back, never shown again, never
    altered (A-10)."""
    values, kept, wrong = {}, {}, []
    for name in SEARCH_PARAMS:
        value = field(q, name, 4 * store.NAME)
        if not value:
            continue
        if value == value.strip() and SEARCH_FITS[name](value):   # A-10: a space at an end refused, not altered
            kept[name] = value
            values[name] = (value == "yes") if name == "broken" else value
        else:
            wrong.append(name)
    return values, kept, wrong


LISTED_OF_A_CASE = ("number", "name", "state", "made", "maker", "lines", "findings", "runs", "size", "notes")   # A-4
RUN_REF = re.compile(r"[0-9a-f]{64} [A-Za-z0-9_-]{1,64}\Z")   # ADR-0017: a run's item's ref, a case's next page


def line_text(raw):
    """ADR-0021 decision 18: a collected line as text - its bytes read as ASCII, each other byte and each control
    character written as an escape, so that nothing of it is followed or rendered (the page escapes it again)."""
    return "".join(ch if 32 <= ord(ch) < 127 and ch != "\\" else "\\\\" if ch == "\\" else "\\x%02x" % ord(ch)
                   for ch in raw.decode("latin-1"))   # A-13: a backslash is itself escaped


COLLECT_TIMES = ("first", "from", "to", "before", "after")   # the times an entry of a collection's words may hold


def collect_told(entry):
    """ADR-0025 A-1: one word of what a collection was not given (words.collect_said), each time in it in the page's
    zone; an export's and an answer's words are made by case.py and reading.py, as before."""
    held = [k for k in COLLECT_TIMES if isinstance(entry.get(k), str) and entry[k]]
    return Told(lambda *times: words.collect_said(dict(entry, **dict(zip(held, times)))), *[Kept(entry[k])
                                                                                            for k in held])


def collection_shown(row):
    """ADR-0021 decisions 1, 13: a collection as its case's page shows it - its request, state, counts, proof and the
    words of what was not given, each its own; never a line."""
    return dict(row, state_said=words.COLLECT_STATE_SAID[row["state"]], said_words=[
        collect_told(w) for w in row["said"]], proof_said=words.COLLECT_PROOF.get(row["proof"]) if row[
        "proof"] else None, open=row["state"] in store.COLLECT_OPEN)


def collected_shown(row):
    return {"place": row["place"], "text": line_text(row["line"]), "digest": row["digest"],
            "time": row["engine_time"], "kind": row["kind"], "counted": bool(row["counted"])}


def shown_(row, t):
    """ADR-0017: a kept line of a case as a page shows it - ADR-0029 AD-4: as the Alerts list does (alert_shown())
    - with who added it and when."""
    return dict(alert_shown(row, t), added=row["added"], adder=row["adder"])


def line_shown(row, t):
    """ADR-0016 decisions 1 and 6: a kept line as the timeline and the search show it - its fields read from the line
    at the view, and beside them the five things kept of it (read False: none is held for it, said so). ADR-0029
    AD-2, AD-6: as the Alerts list shows a line (alert_shown())."""
    out = alert_shown(row, t)
    out.update({"read": row["read"], "read_rule": row["rule_id"], "read_level": row["level"],
                "read_techniques": store.techniques_of(row["techniques"]), "read_time": row["engine_time"],
                "read_program": row["program"], "jump": None,
                "timeline": "/timeline?" + urllib.parse.urlencode({"name": row["endpoint"]})})
    return out


def timeline_rows(got, since, t=None):
    """ADR-0016 decision 2: one list, newest first, of what store.timeline() read - each source kept in its own order
    (the kept lines in the order the server received them) and merged by the server's time: the kept lines, an
    engine's own time that ran back inside its run said as a jump of the endpoint's clock; the server's findings of
    the endpoint; its absences; each run as begun; and the times the endpoint was not heard, rows of their own.
    ADR-0029 AD-6: each with how long ago it was (t: the page's own clock, in seconds)."""
    t = seconds(now()) if t is None else t
    lines = [dict(line_shown(r, t), source="line", at=r["received"]) for r in got["lines"]]
    last = {}
    for row, raw in zip(reversed(lines), reversed(got["lines"])):   # in the order received, by instants (A-2)
        when = raw["engine_time"]
        if raw["run_key"] is None or not raw["read"] or when is None or not (
                isinstance(when, str) and store.TIME_FORM.match(when) and event.instant(when)):   # the kept form alone
            continue
        held = last.get(raw["run_key"])
        if held is not None and store.millis(when) < store.millis(held):
            row["jump"] = Told(words.clock_jumped, Kept(held))
        last[raw["run_key"]] = when
    findings = [dict(server_shown(r, t), source="finding", at=r["at"]) for r in got["findings"]]
    absences = [dict(finding_shown(r), source="absence", at=r["at"]) for r in got["absences"]]
    runs = []
    for r in got["runs"]:
        run = run_shown(r)
        runs.append(dict(run, source="run", at=run["begun"], said=words.run_begun(r["run"], r["count"],
                                                                                 run["counted"])))
    # A-10: where the server's findings met their bound, the oldest of the span were not read: a silence open before
    # the span may have been closed among them - said as not known
    cut = got["bounded"]["findings"]
    silences, open_ = [], got["silent_before"]
    for f in sorted((f for f in got["findings"] if f["kind"] in (store.SILENT, store.HEARD_AGAIN)),
                    key=lambda f: f["seq"]):
        if f["kind"] == store.SILENT:
            if open_ is not None:   # placed at the earlier silence's own start, within the span
                silences.append({"source": "silence", "at": open_["at"] if open_["at"] >= since else since,
                                 "said": Told(words.silent_unknown, Kept(
                    open_["heard"] or open_["at"])) if cut and open_ is got["silent_before"] else Told(
                    words.silent_again, Kept(open_["heard"] or open_["at"]), Kept(f["at"]))})
            open_ = f
        else:
            silences.append({"source": "silence", "at": f["at"], "said": Told(
                words.silent_between, Kept(f["heard"] or f["at"]), Kept(f["at"]))})
            open_ = None
    if open_ is not None:
        unknown = cut and open_ is got["silent_before"]
        silences.append({"source": "silence", "at": open_["at"] if open_["at"] >= since else since,
                         "said": Told(words.silent_unknown if unknown else words.silent_open,
                                      Kept(open_["heard"] or open_["at"]))})
    silences.sort(key=lambda r: r["at"], reverse=True)
    return [dict(r, ago=ago_of(r["at"], t) or "") for r in heapq.merge(
        lines, findings, absences, runs, silences, key=lambda r: r["at"], reverse=True)]


class Guard:
    """Decision 7, round the whole app: HEADERS on every answer (and HSTS under a certificate or an origin); a
    fault answered by the error page alone, or by its number where even that failed, and logged by its kind
    alone; one log line for each request: its method, the route's fixed path (or words for a path no route has)
    and its status."""

    def __init__(self, inner, console, api=None, reading_=None):
        self.inner = inner
        self.console = console
        self.api = api
        self.reading = reading_   # ADR-0020: the reading API, under reading.ROOT, ahead of the endpoints' /api/

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.inner(scope, receive, send)
            return
        https = scope.get("scheme") == "https" or self.console.origin is not None
        said = {}

        async def sending(message):
            if message["type"] == "http.response.start":
                headers = MutableHeaders(scope=message)
                for name, value in HEADERS + ((HSTS,) if https else ()):
                    headers[name] = value
                said["status"] = message["status"]
            await send(message)

        path = str(scope.get("path", ""))
        path = machine.SCRIPT_PATH.rstrip("/") if path.startswith(machine.SCRIPT_PATH) else path   # no key logged
        where = "%s %s" % (scope.get("method") if scope.get("method") in METHODS else "-",
                           path if path in PATHS else words.OTHER_PATH)
        inner = self.api if self.api is not None and str(scope.get("path", "")).startswith("/api/") else self.inner
        if self.reading is not None and str(scope.get("path", "")).startswith(reading.ROOT):
            inner = self.reading
        try:
            await inner(scope, receive, sending)
        except Exception as exc:
            LOG.error(words.LOG_FAULT, where, type(exc).__name__)
            if "status" not in said:
                await Response(b"500", status_code=500, media_type="text/plain")(scope, receive, sending)
            return
        LOG.info(words.LOG_ANSWER, where, said.get("status", 0))


def app(s, origin=None, cert=None, listen=None, bundles=None, factor_key=None, key=None, state=None, unit=None,
        started=None, restarts=False, keys=None):
    """The console over the store s, as an ASGI app (the console itself is its .console). cert: the certificate it
    serves (key: its key); listen: (address, port) it listens on; bundles: the folder of the endpoint's bundle
    (ADR-0007). ADR-0013: state, the state's folder its settings are kept in; unit, the unit's own arguments
    ({listen, cert, key, origin}); started, what `server run` composed at the start (installation.Started); restarts,
    whether its unit starts it again when it ends itself."""
    from raqib2.server import api
    console = Console(s, origin, cert=cert, listen=listen, bundles=bundles, factor_key=factor_key, key=key,
                      state=state, unit=unit, started=started, restarts=restarts, keys=keys)
    console.served_said(now())   # ADR-0023 decision 4, E: a customer not served said at the start, with an alarm
    console.keys_checked()   # ADR-0023 A-9: every customer's key read at the start; each one in trouble said
    console.unopened = console.keys_unopened()   # C-1: said at the start, and on the operators' and accounts' pages
    if console.unopened:
        LOG.error(words.FACTOR_KEYS_UNOPENED)
    for title, differs in console.bundles_differ():   # ADR-0029 J-2: read at the start alone, said there once
        if differs:
            LOG.error(words.LOG_BUNDLE_DIFFERS, title)

    @contextlib.asynccontextmanager
    async def lifespan(_app):
        """A-6: the server's timer starts with the app - a first pass at once - and stops with it."""
        console.timer = api.Timer(s, console)
        await run_in_threadpool(console.timer.start)
        try:
            yield
        finally:
            console.timer.stop.set()
            console.outputs.stop.set()   # ADR-0011 A-7: the passes end with the server, waited for within a bound
            await run_in_threadpool(console.outputs.wait, output.STOP_SECONDS)

    inner = Starlette(routes=console.routes(), exception_handlers={HTTPException: console.error,
                                                                   store.NotServed: console.not_served_page,
                                                                   store.Busy: console.busy_page,   # A-4
                                                                   KeyMissing: console.key_missing_page,   # A-9
                                                                   Exception: console.fault},
                      max_body_size=BODY_MOST, lifespan=lifespan)
    console.reading = reading.Reading(s, console)   # ADR-0020: a program reads the console
    return Guard(inner, console, api.app(s, console), console.reading)


def console_log(stream=None):
    """B-6: the console's logger given a handler of its own (info and above, to the standard error), once."""
    for handler in LOG.handlers:
        if getattr(handler, "raqib2", False):
            return handler
    handler = logging.StreamHandler(stream if stream is not None else sys.stderr)
    handler.raqib2 = True
    handler.setFormatter(logging.Formatter("%(asctime)s raqib2 %(levelname)s %(message)s"))
    LOG.addHandler(handler)
    LOG.setLevel(logging.INFO)
    return handler


# ADR-0005 B-1: the last line an endpoint sends where the beat's bound cut its list (the agent's LEFT_OUT)
LEFT_OUT = re.compile(r"([0-9]{1,9}) more named, left out of the beat by its bound of [0-9]{1,4} lines\Z")
BLIND_MOST = 64   # the lines of a beat's blind (api.LIST_MOST; a test holds them equal)


def blind_named(blind):
    """B-1: how many things an endpoint names that it cannot see: its list, and those its bound left out."""
    blind = list(blind)
    cut = LEFT_OUT.match(blind[-1]) if len(blind) == BLIND_MOST and isinstance(blind[-1], str) else None
    if cut:
        return words.blind_count(len(blind) - 1 + int(cut.group(1)), int(cut.group(1)))
    return words.blind_count(len(blind))


def serve(application, host, port, cert=None, key=None, origin=None, sock=None, serving=None):
    """Serve the app with uvicorn; it refuses an address beyond loopback without a certificate, and behind an
    origin any but loopback (B-3, B-10). The console's logger has its handler; uvicorn's access log and server
    header are off, and no forwarded header is trusted by uvicorn itself.

    ADR-0013: sock, the socket `server run` bound (None: uvicorn binds the address and the port); serving, what serves
    TLS (installation.Serving: made here from cert and key where it is not given) - given to uvicorn by its public
    ssl_context_factory, so that a pair put in force on the page serves new connections without a restart. What the
    start composed is said (Console.start_said), and the service's own end is given to the console (should_exit, the
    server's own word to end)."""
    loopback = ipaddress.ip_address(host).is_loopback
    if (cert is None or origin is not None) and not loopback:
        raise ValueError("the console listens beyond loopback only under a certificate of its own, and behind an "
                         "origin on loopback alone")
    console_log()
    if not modes_judged():   # ADR-0028 C-1
        LOG.warning(words.NOT_MADE_FOR_THIS_SYSTEM)
    console = getattr(application, "console", None)
    if cert is not None and serving is None:
        serving = installation.Serving(installation.context(cert, key))
    config = uvicorn.Config(application, host=host, port=port, access_log=False, server_header=False,
                            proxy_headers=False, log_level="info", lifespan="on",
                            ssl_context_factory=(lambda _config, _default: serving.front) if serving is not None
                            else None)
    server = uvicorn.Server(config)
    if console is not None:
        console.serving = serving
        console.ending = lambda: setattr(server, "should_exit", True)
        try:   # ADR-0013: what the start says never keeps the console from serving; a fault of it, by its kind
            console.start_said()
        except Exception as exc:
            LOG.error(words.LOG_START_UNSAID, type(exc).__name__)
    server.run(sockets=[sock] if sock is not None else None)
