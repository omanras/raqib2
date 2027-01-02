"""ADR-0029 Amendment U (P15.7), U-1: every form of the console, read as a browser reads it and sent as a
browser sends it. From 0.24.0 to 0.27.0 no form of an endpoint's or of a group's page did anything from a
browser, and every test was green: each sent its act to the address the test itself knew. Here nothing is sent
but what a page says: a form's method; its address, resolved against the page's own, the page's where it names
none; every field that is sent - the hidden ones and the token among them, a box only where it is ticked, a
list's chosen value, the button that is pressed - and what a person types is held to what the field takes. The
console must answer as that act answers, in that act's own words. Each `<form` of the templates is counted, and
one that no state here reaches turns the test red. On the way each guarded form is held to U-2 - its own fields,
then the one block that asks who it is, what the act changes, and its button - and is sent once with a password
that is not right, whose answer is held to U-3. Each form of an act is sent once more with a text of its own in
every field, refused, and none of them may stand in the page that answers (X-5). A form that is only read is not
held as sent (V-6), and the block is read as the person it is shown to (V-5). No browser runs here: what one
does is written in Browser and Form, from the rules of HTML. On SQLite alone: a form is the same whatever
database is beneath."""

import html
import html.parser
import itertools
import os
import re
import time
import urllib.parse

import pytest
from cryptography import x509
from cryptography.hazmat.primitives import hashes
from cryptography.x509.oid import ExtendedKeyUsageOID

import server_fixtures as fx
import sso_stand as stand
from raqib2.server import installation, store, web, words
from test_alarms_stored import chained, send
from test_installation import HOST, Made, console, moment, page_of
from test_server_provider import KEY, MADE, code_now, provider_installation, source, turn_on, typed as signed
from test_server_web import (FACTOR_KEY, HTTP, PASSWORD, add_account, client, clock, escaped,  # noqa: F401
                             fast_digests, fill, first_run, made, sign_in)
from test_sso_console import ORIGIN, lifted, person  # noqa: F401
from test_sso_console import installation as signed_on, signed as by_provider
from test_windows_console import CONSOLE, console_with_windows

DAY = "2026-11-28"   # the tests' day, by their clock
LAB, BARE, HELD = "ab" * 16, "cd" * 16, "ef" * 16
WHO = ("alpha-admin", "an act")
WHY = "a reason of the tests"
NEW = "another long password of the tests"


# --- the templates, each of their forms marked with its own number ---

def templates():
    for name in sorted(os.listdir(web.TEMPLATES)):
        with open(os.path.join(web.TEMPLATES, name), encoding="utf-8") as handle:
            yield name, handle.read()


def marked(name, text):
    """A template's text with each of its forms saying which of them it is; nothing else of it is touched."""
    number = itertools.count(1)
    return re.sub(r"<form\b", lambda found: '%s data-form="%s %d"' % (found.group(0), name, next(number)), text)


class Marked(web.FileSystemLoader):
    """The console's templates as they stand, through marked()."""

    def get_source(self, environment, template):
        text, filename, uptodate = super().get_source(environment, template)
        return marked(template, text), filename, uptodate


@pytest.fixture
def marks(monkeypatch):
    """Every console made in the test reads its templates through Marked."""
    monkeypatch.setattr(web, "FileSystemLoader", Marked)


# --- a page, as a browser reads it ---

class Form:
    """A form of a page: the attributes it has, and its fields in their order."""

    def __init__(self, attrs, closed):
        self.mark, self.method = attrs.get("data-form"), (attrs.get("method") or "get").lower()
        self.action, self.closed = attrs.get("action") or "", closed
        self.enctype, self.fields = attrs.get("enctype"), []
        self.order = []   # what a person meets in it, in its order: (its tag, its words or a field's name)

    @property
    def template(self):
        return self.mark.split(" ")[0]

    def field(self, name):
        return next((f for f in self.fields if f["name"] == name), None)

    def held(self, name):
        """The value of a hidden field, or of the form's one button of that name; "" where there is none."""
        return next((f["value"] for f in self.fields if f["name"] == name and
                     f["kind"] in ("hidden", "submit")), "")

    @property
    def guarded(self):
        """Whether it asks the person's own password again (web.guarded)."""
        return self.field("mine") is not None

    @property
    def buttons(self):
        return [f for f in self.fields if f["kind"] == "submit"]


class Reader(html.parser.HTMLParser):
    """The forms of a page: what stands in it as it was written, character references read as a browser does."""

    def __init__(self, text):
        super().__init__(convert_charrefs=True)
        self.forms, self.form, self.closed = [], None, []
        self.choice = self.option = self.text = self.words = None
        self.feed(text), self.close()
        assert self.form is None and not self.closed, "a form or a closed part that does not end"

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "details":
            self.closed.append("open" not in attrs)
        elif tag == "form":
            assert self.form is None, "a form in a form: a browser reads one"
            self.form = Form(attrs, any(self.closed))
            self.forms.append(self.form)
        if self.form is None:
            return
        given = {"name": attrs.get("name"), "value": attrs.get("value") or "", "required": "required" in attrs,
                 "least": int(attrs.get("minlength") or 0), "most": int(attrs.get("maxlength") or 0) or None,
                 "off": "disabled" in attrs}
        if tag == "input":
            kind = (attrs.get("type") or "text").lower()
            if kind in ("checkbox", "radio"):
                given.update(value=attrs.get("value", "on"), ticked="checked" in attrs)
            if kind == "number":
                given.update(low=int(attrs["min"]), high=int(attrs["max"]))
            self.form.fields.append(dict(given, kind=kind))
        elif tag == "select":
            self.choice = dict(given, kind="select", options=[], chosen=None)
            self.form.fields.append(self.choice)
        elif tag == "option":
            self.option, self.text = attrs, ""
        elif tag == "textarea":
            self.option, self.text = dict(given, kind="textarea", hidden="hidden" in attrs), ""
        elif tag == "button" and (attrs.get("type") or "submit") == "submit":
            self.option, self.text = dict(given, kind="submit"), ""
        elif tag in ("legend", "p"):
            self.words = ""
        if tag in ("input", "select", "textarea") and self.form.fields[-1:] and attrs.get("type") != "hidden":
            self.form.order.append((tag, attrs.get("name")))

    def handle_data(self, data):
        if self.words is not None:
            self.words += data
        if self.text is not None:
            self.text += data

    def handle_endtag(self, tag):
        if tag == "details":
            self.closed.pop()
        elif tag == "form":
            self.form = None
        elif self.form is not None and tag == "option":
            value = self.option.get("value", self.text.strip())
            self.choice["options"].append(value)
            if "selected" in self.option or self.choice["chosen"] is None:
                self.choice["chosen"] = value
            self.option = self.text = None
        elif self.form is not None and tag == "textarea":
            text = self.text[1:] if self.text[:1] == "\n" else self.text
            self.form.fields.append(dict(self.option, value=text))
            self.option = self.text = None
        elif self.form is not None and tag in ("legend", "p"):
            self.form.order.append((tag, " ".join(self.words.split())))
            self.words = None
        elif self.form is not None and tag == "button" and self.text is not None:
            self.form.order.append((tag, " ".join(self.text.split())))
            self.form.fields.append(dict(self.option, said=" ".join(self.text.split())))
            self.option = self.text = None


class Page:
    """A page a browser shows: its address, its text, and its forms."""

    def __init__(self, answer):
        self.url, self.text, self.status = str(answer.url), answer.text, answer.status_code
        self.forms = Reader(answer.text).forms

    def form(self, act, **held):
        """The one form of the page that does that act, and holds those hidden values."""
        (one,) = [f for f in self.forms if which(f) == act and all(f.held(k) == v for k, v in held.items())]
        return one


def shaped(form, says=words.CONFIRM_YOU_SAYS):
    """U-2, U-3, V-5 (says: the block's sentence, to the person who reads it): what of a guarded form is not as
    each is: its own fields first; then once, and last, the block that asks who it is - its head, its one
    sentence, the password and the code; then what the act changes, and the button that does it, named for
    it."""
    order = form.order
    if [said for kind, said in order if kind == "legend"].count(words.CONFIRM_YOU) != 1:
        return ["the block stands not once"]
    at = order.index(("legend", words.CONFIRM_YOU))
    asks = [part for part in order[at + 1:] if part[0] == "input"]
    whole = [("input", "mine"), ("input", "code")]
    wrong = [] if asks in (whole, whole[:1]) else ["it asks %s" % asks]
    if order[at + 1] != ("p", says) or order[at + 2:at + 2 + len(asks)] != asks:
        wrong.append("the block is not whole: %s" % order[at:])
    ends = order[at + 2 + len(asks):]
    kinds, said = [kind for kind, _said in ends], [text for _kind, text in ends]
    pairs = len(form.buttons)
    if kinds != ["p", "button"] * pairs or not 0 < pairs < 3 or not all(said):
        wrong.append("it does not end with what it changes and its button: %s" % ends)
    if any(kind == "button" or name in ("mine", "code") for kind, name in order[:at]):
        wrong.append("not its own fields alone before the block: %s" % order[:at])
    return wrong + ["a button that does not say what it does: %r" % text for text in said[1::2]
                    if " " not in text]


def is_page(answer):
    return answer.headers.get("content-type", "").startswith("text/html")


class Browser:
    """One person at a browser: their client, their password, and their second factor's key where it is on."""

    def __init__(self, c, clock, name=None, key=None):  # noqa: F811
        self.c, self.clock, self.name, self.key, self.password = c, clock, name, key, PASSWORD
        self.pending = None
        self.frame, self.last = {}, {}   # the frame's own forms: what each asks, and where it stood last

    def open(self, path, status=200):
        got = self.c.get(path)
        assert got.status_code == status, (path, got.status_code, got.headers.get("location"))
        return Page(got)

    def own(self, form):
        """What this person types wherever it is asked: their password again, and their second factor's code."""
        given = {}
        if form.field("mine") is not None:
            given["mine"] = self.password
        code = form.field("code")
        if code is not None and code["kind"] != "hidden" and form.mark.split(" ")[0] != "first_run.html":
            key = self.pending if which(form) == "confirm" else self.key
            if key:
                given["code"] = code_now(key)
        return given

    def entries(self, form, given, button):
        """Every field the form sends as it stands and as it is filled: (name, value), in the page's order."""
        given, sent = dict(given), []
        for f in form.fields:
            name, kind = f["name"], f["kind"]
            if f["off"] or not name or (kind == "submit" and f is not button):
                continue
            if kind in ("hidden", "submit") or f.get("hidden"):
                assert name not in given or any(o["name"] == name and o is not f for o in form.fields), (
                    form.mark, name, "no person types in a hidden field")
                sent.append((name, f["value"]))
            elif kind in ("checkbox", "radio"):
                ticked = given.pop(name, f["ticked"])
                assert ticked or not f["required"], (form.mark, name)
                sent += [(name, f["value"])] if ticked else []
            elif kind == "select":
                value = given.pop(name, f["chosen"])
                assert value in f["options"], (form.mark, name, value, f["options"])
                assert value or not f["required"], (form.mark, name, "none of its choices is made")
                sent.append((name, value))
            else:
                value = given.pop(name, f["value"])   # what a browser would refuse to send is not sent here
                assert value or not f["required"], (form.mark, name, "a field that must be filled is not")
                assert not value or f["least"] <= len(value) <= (f["most"] or len(value)), (form.mark, name)
                assert kind != "number" or not value or f["low"] <= int(value) <= f["high"], (form.mark, name)
                sent.append((name, value))
        assert not given, (form.mark, "it has no such field: %s" % sorted(given))
        return [(name, re.sub(r"\r\n|\r|\n", "\r\n", value)) for name, value in sent]

    @staticmethod
    def address(page, form):
        """Where a form of the page goes: its address resolved against the page's own, the page's where it has
        none."""
        to = urllib.parse.urljoin(page.url, form.action) if form.action else page.url
        return urllib.parse.urldefrag(to).url

    def asked(self, page, form, given=None, button=None):
        """What the browser asks when the form is sent: (method, address, fields)."""
        assert form.enctype in (None, "application/x-www-form-urlencoded"), form.mark
        assert form.method in ("get", "post"), form.mark
        assert form.buttons, (form.mark, "no button to press")
        to = self.address(page, form)
        entries = self.entries(form, dict(self.own(form), **(given or {})), button or form.buttons[0])
        if form.method == "get":   # the fields take the place of what the address asked
            query = urllib.parse.urlencode(entries)
            to = urllib.parse.urlunsplit(urllib.parse.urlsplit(to)._replace(query=query))
            entries = []
        return form.method, to, entries

    def send(self, page, form, given=None, button=None, step=True):
        """The form filled as given, sent; the console's answer, as it stands (no redirect followed). step: the
        clock goes on after it, so that the next code of the second factor is another."""
        method, to, entries = self.asked(page, form, given, button)
        parts = urllib.parse.urlsplit(page.url)
        headers = {"sec-fetch-site": "same-origin", "referer": page.url}
        if method == "post":
            headers.update({"origin": parts.scheme + "://" + parts.netloc,
                            "content-type": "application/x-www-form-urlencoded"})
        body = urllib.parse.urlencode(entries).encode("ascii") if method == "post" else None
        got = self.c.request(method, to, headers=headers, content=body)
        self.clock.t += web.STEP if step else 0   # a code of the second factor is taken once
        return got


# --- which act a form does, what is typed in it, and what that act answers ---

def which(form):
    """The act a form asks, by its own words: its `act`; else, where it names none, what it goes by."""
    act = form.held("act")
    if act or form.method == "post":
        return act or ("next" if form.field("before") is not None else "")
    return "asks"


class Act:
    """What a person types in a form of an act, and what the console answers when it is done: said - words, or
    what makes them of (the walk, the form, what was typed) - at the page's head; or shows, a part of the page
    that answers a form that only asks; leads: the address it leads to; gives: how the name of the file it gives
    ends. asks: the act may first ask a confirmation, by a refusal whose page holds the form that gives it.
    after: what the person knows from then on."""

    def __init__(self, said=None, leads=None, gives=None, shows=None, asks=False, after=None, **given):
        self.said, self.leads, self.gives, self.shows = said, leads, gives, shows
        self.asks, self.after, self.given = asks, after, given


NOTICE = re.compile(r'<p class="notice [a-z ]*" role="status">(.*?)</p>', re.S)


def head_of(text):
    """What the page's head says of an act: its one notice there, as text."""
    found = NOTICE.search(text)
    before = text[:found.start()] if found else ""
    assert before.count("<details") == before.count("</details>"), "it is said in a closed part (J-2)"
    return html.unescape(re.sub(r"<[^>]*>", "", found.group(1))).strip() if found else None


def policy_said(walk, form, _given):
    """An act of a group's page that made a policy: of the group, or of the one it was copied to."""
    gid = _given["group"] if which(form) == "copy" else walk.gid
    group = next(g for g in walk.s.group_list(walk.tenant) if g["id"] == gid)
    return words.policy_made(group["name"], group["word"])


def policy(**given):
    return Act(policy_said, asks=True, reason=WHY, **given)


def case_said(walk, form, _given):
    return words.case_made(walk.s.cases(walk.tenant, limit=1)[0]["number"])


def key_shown(b, answer):
    b.pending = KEY.search(answer.text).group(1)


def key_taken(b, _answer):
    b.key, b.pending = b.pending, None


def key_gone(b, _answer):
    b.key = None


def password_new(b, _answer):
    b.password = NEW


def certificate(walk, form):
    """The certificate the tests' authority gives for the request the page shows."""
    text = re.search(r'<pre class="mono script">(.*?)</pre>', walk.page.text, re.S).group(1)
    asked = x509.load_pem_x509_csr(html.unescape(text).encode("ascii"))
    issued = (x509.CertificateBuilder().subject_name(asked.subject).issuer_name(walk.authority.cert.subject)
              .public_key(asked.public_key()).serial_number(x509.random_serial_number())
              .not_valid_before(moment(minutes=-5)).not_valid_after(moment(days=90))
              .add_extension(asked.extensions.get_extension_for_class(x509.SubjectAlternativeName).value,
                             critical=False)
              .add_extension(x509.ExtendedKeyUsage([ExtendedKeyUsageOID.SERVER_AUTH]), critical=False)
              .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
              .sign(walk.authority.key, hashes.SHA256()))
    return installation.chain_pem([issued, walk.authority.cert]).decode("ascii")


def pair_said(walk, _form, _given):
    return words.PAIR_NOW


def pem(walk, form):
    return walk.pair.pem().decode("ascii")


def pem_key(walk, form):
    return walk.pair.key_pem().decode("ascii")


TIMES = {"zone": "UTC", "week": "monday"}
SPAN = {"since": lambda walk, f: web.written(web.seconds(web.now()) - 4 * 3600),
        "until": lambda walk, f: web.now()}
# (the template, the act): what is typed, and what is answered. One line for each act of each page: an act that
# is not here is red, and so is one that no state below sends
ACTS = {
    ("base.html", ""): Act(leads="/sign-in"), ("base.html", "leave"): Act(leads="/provider"),
    ("error.html", "leave"): Act(leads="/provider"),
    # before a session
    ("first_run.html", ""): Act(lambda walk, f, g: "%s %s" % (words.first_run_done(g["name"]),
                                                             words.FIRST_RUN_NEXT),
                                code=lambda walk, f: walk.code, name="alpha-admin", password=PASSWORD,
                                again=PASSWORD),
    ("sign_in.html", ""): Act(shows='action="/sign-in/local"', name=lambda walk, f: walk.typed),
    ("sign_in_local.html", ""): Act(leads=lambda walk, f: walk.lands, name=lambda walk, f: walk.typed,
                                    password=PASSWORD),
    ("sign_in_code.html", ""): Act(leads=web.LANDING),
    # the lists
    ("fleet.html", "asks"): Act(shows='value="alpha"', q="alpha"),
    ("timeline.html", "asks"): Act(shows=words.TIMELINE_HELD, hours="24"),
    ("search.html", ""): Act(shows=words.SEARCH_LINES, endpoint="alpha-endpoint.example"),
    ("search.html", "next"): Act(shows=words.SEARCH_LINES),
    ("reports.html", "asks"): Act(shows=words.REPORT_FILE, kind="alarms", first=DAY, last=DAY),
    ("reports.html", ""): Act(gives=".csv"),
    # cases
    ("parts.html", ""): Act(words.case_added(dict(lines=0, findings=0, runs=0, again=0)).split("0")[0]),
    ("cases.html", ""): Act(case_said, name="A new case"),
    ("case.html", "note"): Act(words.CASE_NOTED, note="a note\nof two lines"),
    ("case.html", "close"): Act(words.CASE_CLOSED_SAID, asks=True),
    ("case.html", "anew"): Act(lambda walk, f, g: words.case_anew_made(
        walk.s.cases(walk.tenant, limit=1)[0]["number"]), name="A case made from it"),
    ("case.html", ""): Act(gives=".zip"),
    ("case.html", "collect"): Act(words.COLLECT_ASKED_DONE, endpoint="alpha-endpoint.example", reason=WHY,
                                  **SPAN),
    ("case.html", "withdraw"): Act(words.COLLECT_WITHDRAWN_DONE),
    # an endpoint, the groups and their policies
    ("endpoint.html", ""): Act(words.CREDENTIAL_WITHDRAWN),
    ("endpoint.html", "move"): Act(words.moved("lab"), group=LAB, reason=WHY),
    ("groups.html", "make"): Act(lambda walk, f, g: words.group_made(g["name"]),
                                 name=lambda walk, f: "a new group, %d" % len(walk.s.group_list(walk.tenant))),
    ("group.html", "place-add"): policy(label="contracts", path="/srv/contracts"),
    ("group.html", "place-change"): policy(path="/srv/changed"),
    ("group.html", "place-remove"): policy(),
    ("group.html", "switch"): policy(rule="NET-TOOL", status="off"),
    ("group.html", "threshold"): policy(rule="HOST-RHYTHM", name="k", value="4"),
    ("group.html", "add"): policy(id="MY-NEW", when="program", values="terraform", severity="high",
                                  fires="terraform", quiet="ls"),
    ("group.html", "remove-rule"): policy(), ("group.html", "notices"): policy(level="high"),
    ("group.html", "beat"): policy(beat="90"), ("group.html", "back"): policy(number="1"),
    ("group.html", "copy"): policy(group=BARE),
    ("group.html", "rename"): Act(lambda walk, f, g: words.group_renamed(g["name"]),
                                  name=lambda walk, f: "%s anew" % f.field("name")["value"]),
    ("group.html", "remove"): Act(words.group_removed("lab anew"), reason=WHY),
    # the accounts, a person's own
    ("accounts.html", "end"): Act(words.SESSIONS_ENDED),
    ("accounts.html", ""): Act(words.ACCOUNT_ADDED, name="alpha-new", role="administrator", password=NEW, again=NEW),
    ("accounts.html", "provider"): Act(words.ACCOUNT_PROVIDER_ADDED, name="alpha-by-provider", role="administrator",
                                       provider_name="person@sign-in.example"),
    ("accounts.html", "unbind"): Act(words.ACCOUNT_UNBOUND, name="alpha-by-provider"),
    ("accounts.html", "way"): Act(words.BREAK_GLASS_DONE, name="alpha-second", glass=True),
    ("accounts.html", "role"): Act(words.ROLE_CHANGED, name="alpha-changed", role="analyst"),
    ("accounts.html", "remove"): Act(lambda walk, f, g: words.removed_said(dict(
        sessions=0, enrolment=0, reading=0, reading_live=0)), name="alpha-removed", again_name="alpha-removed"),
    ("accounts.html", "require"): Act(words.REQUIRED_SET, required=False),
    ("accounts.html", "reset"): Act(words.FACTOR_RESET, name="alpha-third"),
    ("password.html", ""): Act(words.PASSWORD_CHANGED, password=NEW, again=NEW, after=password_new),
    ("second_factor.html", "begin"): Act(words.FACTOR_KEY_SAYS, after=key_shown),
    ("second_factor.html", "confirm"): Act(words.FACTOR_CONFIRMED, after=key_taken),
    ("second_factor.html", "off"): Act(words.FACTOR_TURNED_OFF, after=key_gone),
    # settings, outputs, adding machines
    ("settings.html", "time"): Act(words.TIME_SET, **TIMES),
    ("settings.html", "sso_discover"): Act(words.SSO_FOUND_SAYS, issuer=lambda walk, f: walk.provider.issuer,
                                           trust=lambda walk, f: walk.provider.trust, client_id=stand.CLIENT),
    ("settings.html", "sso_set"): Act(words.SSO_SET_DONE, secret=stand.SECRET, enabled=True, scope_email=True,
                                      name_claim="preferred_username"),
    ("settings.html", "sso_roles"): Act(words.SSO_ROLES_DONE,
                                        roles="analyst the-analysts\nauditor the-auditors"),
    ("settings.html", "read_make"): Act(words.READ_MADE, name="a-reader", kind_alarms=True, quiet="24"),
    ("settings.html", "read_end"): Act(words.READ_ENDED_NOW),
    ("output.html", "set"): Act(words.OUTPUT_SET, address="https://collector.example:8088",
                                token="a-made-up-token"),
    ("output.html", "trial"): Act(words.OUTPUT_TRIAL_ASKED),
    ("enrolment.html", "make"): Act(words.TOKEN_MADE),
    ("enrolment.html", "withdraw"): Act(words.TOKEN_WITHDRAWN),
    ("enrolment.html", "machine"): Act(words.MACHINE_MADE), ("enrolment.html", ""): Act(gives=".cmd"),
    ("enrolment.html", "machines"): Act(words.many_made(12, 7), machines="12", days="7"),   # ADR-0030
    # the installation
    ("installation.html", "request"): Act(words.REQUEST_MADE, names=HOST),
    ("installation.html", "certificate"): Act(pair_said, asks=True, certificate=certificate),
    ("installation.html", "pair"): Act(pair_said, asks=True, certificate=pem, key=pem_key),
    ("installation.html", "back"): Act(pair_said, asks=True),
    ("installation.html", "address"): Act(words.ADDRESS_DONE, listen="127.0.0.1:9443"),
    ("installation.html", "trust"): Act(words.TRUST_SET_DONE, asks=True, trust="store"),
    ("installation.html", "letgo"): Act(words.TRUST_LET_GONE, asks=True),
    ("installation.html", "restart"): Act(words.RESTART_DONE),
    # the provider's own pages
    ("provider.html", "asks"): Act(shows='value="beta"', q="beta"),
    ("provider.html", "code"): Act(lambda walk, f, g: words.customer_code_made(walk.s.tenant(f.held("tenant"))[
        "suffix"])),
    ("provider.html", "withdraw"): Act(words.CODE_WITHDRAWN),
    ("provider.html", "enter"): Act(leads=web.LANDING, reason=WHY),
    ("provider.html", "private"): Act(words.PRIVATE_SET, allowed=True),
    ("provider.html", "sso_private"): Act(words.SSO_PRIVATE_SET, allowed=True),
    ("provider.html", "customer"): Act(words.customer_added("delta"), name="Delta organisation",
                                       suffix="delta"),
    ("provider.html", "operator"): Act(words.OPERATOR_CODE_MADE),
    ("provider.html", "operator-withdraw"): Act(words.CODE_WITHDRAWN),
    ("provider.html", "remove"): Act(words.OPERATOR_REMOVED, name="op-two"),
    ("provider.html", "reset"): Act(words.FACTOR_RESET, name="op-three"),
    ("provider_reports.html", "asks"): Act(shows=words.REPORT_FILE, span="day", on=DAY),
    ("provider_reports.html", ""): Act(gives=".csv"),
    ("provider_reports.html", "time"): Act(words.PROVIDER_TIME_SET, **TIMES)}


def secret(form, field):
    """X-5: whether a field asks for a secret or stands for one: what is typed there is on no page again."""
    return field["kind"] == "password" or field["name"] in (
        "code", "key", "certificate", "authority", "token", "secret") or (form.template, field["name"]) in (
        ("output.html", "address"), ("output.html", "trust"), ("settings.html", "trust"))


def made_up(word):
    """A certificate's block and a key's in one text, as some files hold them: letters of the tests between the
    two lines of each, no one's and no key; the lines are put together here, so that no file of the tree holds
    them. (the text, its parts that no page has a reason to hold)."""
    dashes, lines, inside = "-" * 5, [], [word + letter * 20 for letter in "xy"]
    named = "PRIVATE" + " " + "KEY"
    for what, held in zip(("CERTIFICATE", named), inside):
        lines += [dashes + "BEGIN " + what + dashes, held, dashes + "END " + what + dashes]
    return "\n".join(lines), inside + [dashes + "BEGIN " + named + dashes, dashes + "END " + named + dashes]


# the one text a refusal has always shown again: the name, in the second page of a sign-in, which the first one
# hands it (ADR-0022 decision 12)
SHOWN_AGAIN = {("sign_in_local.html", "name")}


class Walk:
    """The pages of one console, each of their forms sent: what was sent, and what was not answered as its
    act."""

    def __init__(self, reached, wrong, **state):
        self.reached, self.wrong, self.page = reached, wrong, None
        self.sendings, self.secrets = 0, set()   # X-5: how many texts were typed; the secrets' fields of them
        for name, value in state.items():
            setattr(self, name, value)

    def typed_in(self, form, more):
        """What a person types in the form, of what its act says: those of its fields that this form has."""
        given = dict(ACTS[form.template, which(form)].given, **more)
        given = {k: v(self, form) if callable(v) else v for k, v in given.items()}
        given = {k: v for k, v in given.items() if form.field(k) is not None and not (
            form.field(k)["kind"] == "hidden" or form.field(k).get("hidden"))}
        if form.held("confirm") or form.held("confirmed"):   # what it holds already stands; a key is asked anew
            given = {k: v for k, v in given.items() if not form.field(k)["value"]}
        return given

    def visit(self, b, page, skip=(), only=None, **more):
        """Every form of the page sent - of those alike in each way but a hidden value (a row's own), one - and
        of each page that answers one, every form that was not on the pages before it. skip, only: the acts that
        are left to another visit, and those alone that this one is for."""
        self.told(b, page, {}, lambda act: act in skip or only is not None and act not in only, more)

    def told(self, b, page, seen, left, more):
        for form in page.forms:
            if form.guarded:
                self.wrong += [(page.url, form.mark, which(form), why) for why in shaped(form)]
            if (form.template, which(form)) not in ACTS:
                self.wrong.append((page.url, form.mark, which(form), "no act of the console's is known by it"))
                continue
            for button in form.buttons:
                act = button["value"] if button["name"] == "act" else which(form)
                alike = (form.mark, act, form.held("system"), tuple(f["name"] for f in form.fields))
                if form.template == "base.html":
                    asked = b.asked(page, form)
                    assert b.frame.setdefault(alike, asked) == asked, (page.url, form.mark)
                    b.last[alike] = (page, form)
                elif alike in seen:   # the same act on the page that answers one: sent where it was sent
                    if b.address(page, form) != seen[alike]:
                        self.wrong.append((page.url, form.mark, act, "it goes elsewhere than before"))
                elif not left(act) and not (act == "end" and form.held("name") == b.name):
                    seen[alike] = b.address(page, form)
                    answer = self.sent(b, page, form, button, act, more.get(act, {}))
                    if is_page(answer) and answer.status_code < 500 and answer.status_code not in (404, 405):
                        self.told(b, Page(answer), seen, left, more)

    def sent(self, b, page, form, button, act, more):
        """One form sent, and its answer judged by its act's own."""
        self.page, one = page, ACTS[form.template, act]
        if act != which(form):   # a form of two buttons: each its own act
            given = {k: v(self, form) if callable(v) else v for k, v in dict(one.given, **more).items()}
            given = {k: v for k, v in given.items() if form.field(k) is not None}
        else:
            given = self.typed_in(form, more)
        if form.guarded:
            self.refused(b, page, form, button, act, dict(given, mine="not the password at all"))
        if form.method == "post" and one.shows is None:   # an act: not a form that only asks for a page
            self.nothing_back(b, page, form, button, act, given)
        got = b.send(page, form, given, button)
        self.reached.setdefault(form.mark, set()).add(act)   # V-6: sent, and here alone
        why = self.judged(one, form, dict({f["name"]: f["value"] for f in form.fields}, **given), got)
        if why:
            self.wrong.append((page.url, form.mark, act, b.address(page, form), got.status_code, why))
        elif one.after:
            one.after(b, got)
        return got

    def refused(self, b, page, form, button, act, given):
        """U-3: the same with a password that is not right: said at the head, in sight, and the form at hand."""
        got = b.send(page, form, given, button)
        said = head_of(got.text)
        if got.status_code != 403 or said not in (words.OWN_PASSWORD_WRONG, words.ENTER_REFUSED):
            self.wrong.append((page.url, form.mark, act, got.status_code, "refused, it says %r" % said))
        again = [f for f in Page(got).forms if (f.mark, which(f)) == (form.mark, which(form)) and (
            f.held("system"), f.held("confirm"), f.held("tenant")) == (
                form.held("system"), form.held("confirm"), form.held("tenant"))]
        if not form.held("confirm") and (not again or again[0].closed):
            self.wrong.append((page.url, form.mark, act, "refused, its form is not in sight again"))

    def nothing_back(self, b, page, form, button, act, given):
        """X-1, X-5: a text of this one sending alone in every field a person types in, refused; and, where one
        of them asks for a secret or stands for one, the act as it is done, but for a text in that field that is
        none: refused for what it is. No part of any stands anywhere in the page that answers."""
        typed, parts = {}, {}
        for f in form.fields:
            name, kind = f["name"], f["kind"]
            if f.get("hidden") or kind in ("hidden", "submit"):
                continue
            if kind == "select":
                typed[name] = f["options"][-1]
            elif kind == "checkbox":
                typed[name] = not f["ticked"]
            elif kind == "number":
                typed[name] = str(f["high"])
            else:
                typed[name], parts[name] = self.mark(f, "" if form.guarded else " \x07")
                if secret(form, f):
                    self.secrets.add((form.template, name))
        if not parts:
            return   # a button alone: nothing is typed
        got = b.send(page, form, typed, button, step=False)   # no code that is one was sent
        self.held_back(page, form, act, parts, got)
        for f in form.fields:
            name = f["name"]
            if not (form.guarded and secret(form, f)) or f.get("hidden") or name in ("mine", "code") or (
                    act, name) == ("sso_discover", "secret"):   # which the fetch does not read
                continue
            text, held = self.mark(f, "no such: ")
            more = {"trust": "authority"} if name == "authority" else {}   # read for that choice alone
            got = b.send(page, form, dict(given, **more, **{name: text}), button, step=bool(b.key))
            self.held_back(page, form, act, {name: held}, got)

    def mark(self, f, before):
        """A text of one sending alone for that field: (the text, its parts)."""
        self.sendings += 1
        word = "madeUp%sNotReal%d" % (f["name"].replace("_", ""), self.sendings)
        if f["kind"] == "textarea" and (f["most"] is None or f["most"] > 400):
            text, held = made_up(word)
            return text + before, held
        text = (before + word + "x" * max(0, f["least"] - len(word)))
        return (text, [word]) if f["most"] is None or len(text) <= f["most"] else (
            text[-f["most"]:], [text[-f["most"]:]])

    def held_back(self, page, form, act, parts, got):
        if got.status_code < 400:
            self.wrong.append((page.url, form.mark, act, got.status_code, "it took what no act takes",
                               list(parts)))
        for name, held in parts.items():
            if (form.template, name) not in SHOWN_AGAIN and [
                    part for part in held for text in (got.text, html.unescape(got.text)) if part in text]:
                self.wrong.append((page.url, form.mark, act, name, "what was typed in it is on the page again"))

    def judged(self, one, form, given, got):
        """None where the console answered as the act answers; else what it said instead."""
        if one.asks and got.status_code == 409 and not form.held("confirm"):
            again = [f for f in Page(got).forms if f.held("confirm")]
            return None if len(again) == 1 and which(again[0]) == which(form) and not again[0].closed else (
                "it asks, and holds no way to say it")
        said = head_of(got.text) if is_page(got) else None
        if got.status_code != (200 if one.leads is None else 303):
            return "it says %r, %s" % (said, re.findall(r'<ul class="engine-said">(.*?)</ul>', got.text, re.S))
        if one.leads is not None:
            to = one.leads(self, form) if callable(one.leads) else one.leads
            return None if got.headers.get("location") == to else "it leads to %s" % got.headers.get("location")
        if one.gives is not None:
            name = got.headers.get("content-disposition", "")
            return None if re.fullmatch(r'attachment; filename="[^"]+%s"' % re.escape(one.gives), name) else (
                "no file: %r" % said)
        if one.shows is not None:
            return None if one.shows in got.text or escaped(one.shows) in got.text else "it says %r" % said
        wanted = one.said(self, form, given) if callable(one.said) else one.said
        return None if said is not None and said.startswith(wanted) else "it says %r, not %r" % (said, wanted)

    def whole(self):
        assert not self.wrong, "\n".join(map(repr, self.wrong))

    def finished(self, b):
        """The frame's own forms, last: a customer left, and the person signed out."""
        for (mark, act, *_rest), (page, form) in sorted(b.last.items(), key=lambda kept: kept[0][1] != "leave"):
            self.sent(b, page, form, form.buttons[0], act, {})
        b.last = {}


# --- the console in each state that shows a form ---

def lately(s, tenant, at, name, **given):
    s.endpoint_heard(tenant, name, fx.ENGINE_VERSION, "none", [], at, beat=3600, **given)


def doors(walk, application, now):
    """The first run, and on from the page that answers it: the name, the password; then the code."""
    b = Browser(client(application), now)
    page = b.open("/first-run")
    walk.visit(b, page)   # the page that answers holds the next form, and so to the session's making
    walk.tenant = walk.s.tenant_named("Alpha organisation")
    b = Browser(client(application), now, name="alpha-admin")
    walk.visit(b, b.open("/sign-in/local"))
    assert b.open(web.LANDING)
    key, _spare = turn_on(b.c, now)
    b = Browser(client(application), now, name="alpha-admin", key=key)
    walk.lands = "/sign-in/code"
    walk.visit(b, b.open("/sign-in/local"))
    walk.visit(b, b.open("/sign-in/code"))
    assert b.open(web.LANDING)
    walk.lands = web.LANDING
    return b


def filled(walk, tmp_path, now):
    """What an organisation holds: two endpoints, one enrolled; two groups; accounts, two of them with a second
    factor; a case with rows, one without and one closed; an enrolment token, and a collection asked."""
    s, tenant, at = walk.s, walk.tenant, now
    fill(s, tenant, tmp_path, "alpha", at())
    send(s, tenant, "alpha-endpoint.example", "sent-1", chained("run-1", ["watch", "finding", "hole"]))
    for name in ("alpha-second", "alpha-third"):
        add_account(s, tenant, name, "administrator")
        s.factor_begin(tenant, name, fx.SEALED_KEY, at())
        s.factor_confirm(tenant, name, 1, ["%064x" % n for n in range(store.SPARE_CODES)], at(), (name, "on"))
    for name, role in (("alpha-changed", "auditor"), ("alpha-removed", "auditor"), ("alpha-analyst", "analyst"),
                       ("alpha-auditor", "auditor")):
        add_account(s, tenant, name, role)
    s.group_add(tenant, LAB, "lab", at(), WHO)
    s.group_add(tenant, BARE, "bare", at(), WHO)
    walk.b_token = store.digest_of("a made-up token")
    s.token_add(tenant, walk.b_token, web.written(now.t + 7 * 24 * 3600), 5, at(), WHO)
    s.enrol(tenant, walk.b_token, "b-enrolled.example", "linux", fx.ENGINE_VERSION, "ef" * 16, "ef" * 32, at(),
            WHO)
    for number, name in ((1, "Of rows"), (2, "Of none"), (3, "Closed")):
        assert s.case_make(tenant, name, at(), "alpha-admin", lambda n: "a case made") == number
    s.case_add(tenant, 1, at(), "alpha-admin", lambda got: "added", lines=[1, 2])
    s.case_close(tenant, 3, at(), "alpha-admin", "closed", said=words.record_collection)
    s.collection_heard(tenant, "alpha-endpoint.example", True, at(), words.record_collection)   # its agent can
    s.collection_ask(tenant, 1, "alpha-endpoint.example", web.written(now.t - 3600), at(), at(),
                     "alpha-admin", WHY, "%032x" % 1, words.record_collection)


def documents(s, tenant, gid, at):
    """A group's policy with a rule it adds and a place it protects, the second of two."""
    from raqib2.server import policy as document
    doc = document.place_put(document.empty(), {"label": "deeds", "names_leave": False, "path": "/srv/deeds",
                                                "system": "linux"})
    s.policy_add(tenant, gid, 1, document.canonical(document.form(doc)), at, WHO)
    doc = document.added(doc, {"id": "MY-OLD", "title": "", "when": "program", "values": ["vagrant"],
                               "severity": "high", "fires": "vagrant", "quiet": "ls"})
    s.policy_add(tenant, gid, 2, document.canonical(document.form(doc)), at, WHO)


READS = ("/overview", "/findings", "/record", "/glossary")   # no form of their own: the frame's alone
LISTS = ("/fleet", "/timeline?name=alpha-endpoint.example", "/search", "/reports")


def as_analyst_and_auditor(walk, application, now, monkeypatch):
    """The two roles that change little: every page they may open, each form it shows them sent."""
    for role in ("auditor", "analyst"):
        b = Browser(client(application), now, name="alpha-" + role)
        assert sign_in(b.c, "Alpha organisation", b.name).status_code == 303
        for path in READS + LISTS + (
                "/endpoint?name=b-enrolled.example", "/groups", "/group?id=" + LAB, "/enrolment", "/output",
                "/accounts", "/settings", "/installation", "/cases", "/case?n=3", "/case?n=2",
                "/second-factor"):
            walk.visit(b, b.open(path), skip=() if path.startswith("/case?") else ("close",))
        walk.visit(b, b.open("/password"))
        walk.finished(b)
        assert b.c.get("/fleet").headers["location"] == "/sign-in"


LATER = ("back", "copy", "rename", "remove")   # of a group's acts: those that rest on what the others made


def as_administrator(walk, b, now, monkeypatch):
    """The administrator, their second factor on: every page of the organisation, before a policy and after."""
    s, tenant = walk.s, walk.tenant
    for path in READS:
        walk.visit(b, b.open(path))
    with monkeypatch.context() as few:
        few.setattr(web, "PAGE", 2)   # so that a search has a next page
        for path in LISTS:
            walk.visit(b, b.open(path), skip=("close",))   # what is added to a case is answered by its page
    walk.visit(b, b.open("/endpoint?name=alpha-endpoint.example"))   # heard, and never enrolled
    walk.visit(b, b.open("/endpoint?name=b-enrolled.example"))
    walk.whole()
    s.group_add(tenant, HELD, "held", now(), WHO)
    documents(s, tenant, HELD, now())
    for name in ("alpha-endpoint.example", "b-enrolled.example"):   # moved by their own page's form; back
        s.endpoint_move(tenant, name, store.ALL, now(), WHO)
    # one with endpoints, asked before its first place; one with a policy, a place and a rule; one with nothing
    for beat, walk.gid in enumerate((store.ALL, HELD, LAB), 90):
        here = "/group?id=" + walk.gid
        walk.visit(b, b.open(here), skip=LATER, beat={"beat": str(beat)})
        walk.visit(b, b.open(here), only=LATER[:2])
        if walk.gid != store.ALL:
            walk.visit(b, b.open(here), only=("rename",))
        if walk.gid == LAB:
            walk.visit(b, b.open(here), only=("remove", "make"))   # and the list of groups, which answers
            assert LAB not in [g["id"] for g in s.group_list(tenant)]
    walk.visit(b, b.open("/groups"))
    for n in (1, 2, 3):
        walk.visit(b, b.open("/case?n=%d" % n))
    for path in ("/cases", "/output", "/enrolment", "/accounts"):
        walk.visit(b, b.open(path))
    walk.visit(b, b.open("/output"), only=("set",), **{"set": {"token": ""}})   # set already: its token kept
    walk.visit(b, b.open("/settings"), skip=("sso_discover", "sso_set"))   # these with a provider, below
    walk.visit(b, b.open("/second-factor"))
    walk.visit(b, b.open("/password"))
    walk.finished(b)


def as_machines_are_added(walk, tmp_path, now):
    """A console that can make both scripts: each system's, and the one that is given as a file."""
    folder = tmp_path / "machines"
    folder.mkdir()
    s, code, _application = made(fx.sqlite_url(folder))
    application = console_with_windows(s, folder)
    c = web_client(application, CONSOLE)
    assert first_run(c, code).status_code == 200
    assert sign_in(c, "Alpha organisation", "alpha-admin").status_code == 303
    walk.s, walk.tenant = s, s.tenant_named("Alpha organisation")
    b = Browser(c, now, name="alpha-admin")
    walk.visit(b, b.open("/enrolment"))
    s.close()


def web_client(application, base):
    from starlette.testclient import TestClient
    return TestClient(application, base_url=base, follow_redirects=False)


def as_installation(walk, tmp_path, now):
    """The installation's own settings, with endpoints enrolled: a pair each way and back, the address, what new
    machines are given, a trust let go, the service begun again - each confirmation by the page's own form."""
    at, now.t = now.t, time.time()   # its certificates are made by the real clock's time
    s = store.make(fx.sqlite_url(tmp_path, "installed.db"))
    tenant = store.new_tenant_id()
    s.tenant_add(tenant, "Alpha organisation", web.now())
    add_account(s, tenant, "alpha-admin", "administrator")
    for n in range(2):
        lately(s, tenant, web.now(), "ep%d.example" % n)
    application = console(tmp_path, s, Made(), restarts=True)
    application.console.ending = lambda: walk.ended.append(True)
    walk.s, walk.tenant, walk.ended, walk.pair = s, tenant, [], Made()
    walk.authority = Made(names=(), ca=True, cn="Made-up authority", days=365)
    pems = [Made(names=(), ca=True, cn="Authority %d" % n).pem().decode("ascii") for n in (1, 2, 3)]
    handed = [installation.entry("authority", text, "2026-11-0%dT00:00:00.000Z" % n)
              for n, text in enumerate(pems, 1)]
    installation.settings_write(str(tmp_path / "state"), dict(installation.DEFAULT, handed=handed))
    b = Browser(page_of(application), now, name="alpha-admin")
    assert sign_in(b.c, "Alpha organisation", "alpha-admin").status_code == 303
    walk.visit(b, b.open("/installation"))
    assert walk.ended   # the service was asked to end, by its own form
    s.close()
    now.t = at


def as_signed_on(walk, tmp_path, now, provider):
    """Single sign-on set from the page alone: the addresses fetched, confirmed, and the roles' table."""
    s = store.make(fx.sqlite_url(tmp_path, "signed-on.db"))
    tenant = store.new_tenant_id()
    s.tenant_add(tenant, "Alpha organisation", web.now())
    add_account(s, tenant, "alpha-admin", "administrator")
    application = web.app(s, origin=ORIGIN, factor_key=FACTOR_KEY)
    c = client(application, https=True)
    assert sign_in(c, "Alpha organisation", "alpha-admin").status_code == 303
    key, _spare = turn_on(c, now)
    s.account_way_set(tenant, "alpha-admin", "break-glass", now(), WHO)
    walk.s, walk.tenant, walk.provider = s, tenant, provider
    b = Browser(c, now, name="alpha-admin", key=key)
    walk.visit(b, b.open("/settings"), skip=("sso_set",))   # the addresses first: they are what is set
    page = b.open("/settings")
    page = Page(b.send(page, page.form("sso_discover"), {"issuer": provider.issuer, "trust": provider.trust,
                                                         "client_id": stand.CLIENT}))
    assert head_of(page.text) == words.SSO_FOUND_SAYS and any(f.held("confirmed") for f in page.forms)
    walk.visit(b, page, skip=("sso_discover", "time", "read_make", "read_end"))
    assert s.sso(tenant)["enabled"]
    s.close()


def as_provider(walk, tmp_path, now, capsys):
    """The provider's operator: their pages, before a customer is entered; entered as each role; the page of an
    error; and the installation, which is theirs where there is a provider."""
    p = provider_installation(fx.sqlite_url(tmp_path, "provided.db"), now, capsys)
    s, application = p["store"], p["app"]
    walk.s, walk.tenant = s, s.tenant_named("Alpha organisation")
    b = Browser(p["op"], now, key=p["key"])
    for name, suffix in (("Beta organisation", "beta"), ("Gamma organisation", "gamma")):
        customer = s.customer_add(store.new_tenant_id(), name, suffix, now(),
                                  store.digest_of("a code of " + name), web.written(now.t + 7 * 24 * 3600))
        assert customer == suffix
    s.customer_code_withdraw(s.tenant_signing("gamma"), now(), WHO)
    for name in ("op-two", "op-three"):
        page = b.open("/provider")
        code = MADE.search(b.send(page, page.form("operator")).text).group(1)
        assert first_run(client(application), code, name=name).status_code == 200
    turning = client(application, **source(51))
    assert signed(turning, "op-three@provider").status_code == 303
    turn_on(turning, now)
    page = b.open("/provider")
    assert b.send(page, page.form("operator")).status_code == 200   # one open, for the page to withdraw
    application.console.state = str(tmp_path / "their-state")
    os.mkdir(application.console.state, 0o700)
    for path in ("/provider/record", "/provider/reports", "/second-factor", "/glossary"):
        walk.visit(b, b.open(path), skip=("off",))
    walk.visit(b, b.open("/installation"), skip=("certificate", "pair", "back", "restart"))
    walk.visit(b, b.open("/provider"))
    filled(walk, tmp_path, now)
    walk.gid = store.ALL
    for role in ("auditor", "administrator"):
        page = b.open("/provider")
        (form,) = [f for f in page.forms if which(f) == "enter" and f.held("role") == role and
                   f.held("tenant") == walk.tenant]
        went = b.send(page, form, {"reason": WHY} if role == "administrator" else {})
        assert went.status_code == 303 and went.headers["location"] == web.LANDING
        for path in READS + LISTS + ("/provider", "/endpoint?name=alpha-endpoint.example", "/groups",
                                     "/settings",
                                     "/group?id=" + store.ALL, "/case?n=1", "/cases", "/accounts", "/output",
                                     "/enrolment"):
            page = b.open(path)
            walk.visit(b, page, skip=("sso_discover", "sso_set", "remove", "end", "back", "close") + (
                () if path != "/provider" else PROVIDER_ACTS))
            assert [f.held("act") for f in page.forms if f.template == "base.html"] == ["leave", ""], path
        lost = b.open("/endpoint?name=not-held.example", 404)   # the page of an error, with the way out on it
        assert [f.template for f in lost.forms] == ["error.html"]
        if role == "auditor":
            walk.visit(b, lost)
            assert b.c.get("/fleet").headers["location"] == "/provider"
            b.last = {k: v for k, v in b.last.items() if k[1] != "leave"}   # left already
    walk.finished(b)
    s.close()


PROVIDER_ACTS = ("asks", "code", "withdraw", "enter", "private", "sso_private", "customer", "operator",
                 "operator-withdraw", "remove", "reset")   # the provider's page, once: they are done already


def test_every_form_of_the_console_sent_as_a_browser_sends_it_is_answered_as_its_own_act(
        marks, lifted, tmp_path, clock, capsys, monkeypatch):  # noqa: F811
    monkeypatch.setattr(web, "FREE_ATTEMPTS", 10 ** 6)   # refused on purpose: held is the refusal, not its wait
    reached, wrong = {}, []
    provider = stand.Provider(tmp_path)
    provider.now = lambda: web.seconds(web.now())
    try:
        s, code, application = made(fx.sqlite_url(tmp_path))
        walk = Walk(reached, wrong, s=s, code=code, tenant=None, typed="alpha-admin", lands=web.LANDING)
        admin = doors(walk, application, clock)
        filled(walk, tmp_path, clock)
        as_analyst_and_auditor(walk, application, clock, monkeypatch)
        as_administrator(walk, admin, clock, monkeypatch)
        s.close()
        as_machines_are_added(walk, tmp_path, clock)
        as_installation(walk, tmp_path, clock)
        as_signed_on(walk, tmp_path, clock, provider)
        as_provider(walk, tmp_path, clock, capsys)
    finally:
        provider.close()
    assert not wrong, "\n".join(map(repr, wrong))
    held = {mark for name, text in templates() for mark in re.findall(r'data-form="([^"]*)"',
                                                                      marked(name, text))}
    assert len(held) == sum(text.count("<form") for _name, text in templates())
    assert held == set(reached), sorted(held ^ set(reached))   # each form of the templates, and none unknown
    done = {(mark.split(" ")[0], act) for mark, acts in reached.items() for act in acts}
    assert set(ACTS) <= done, sorted(set(ACTS) - done)
    assert walk.secrets >= {   # X-5: each field of a secret was typed in
        ("accounts.html", "password"), ("accounts.html", "again"), ("accounts.html", "mine"),
        ("accounts.html", "code"),
        ("password.html", "password"), ("password.html", "again"), ("password.html", "mine"),
        ("second_factor.html", "code"), ("sign_in_local.html", "password"), ("sign_in_code.html", "code"),
        ("first_run.html", "code"), ("first_run.html", "password"), ("installation.html", "certificate"),
        ("installation.html", "key"), ("installation.html", "authority"), ("output.html", "address"),
        ("output.html", "trust"), ("output.html", "token"), ("settings.html", "trust"),
        ("settings.html", "secret"),
        ("group.html", "mine"), ("provider.html", "mine"), ("case.html", "mine"), ("enrolment.html", "mine")}


def test_a_form_that_is_only_read_is_not_held_as_sent(marks, tmp_path, clock):  # noqa: F811
    """V-6: a walk that leaves an act out has not reached its form, and the walk's own account says so."""
    s, code, application = made(fx.sqlite_url(tmp_path))
    c = client(application)
    assert first_run(c, code).status_code == 200
    assert sign_in(c, "Alpha organisation", "alpha-admin").status_code == 303
    b, reached = Browser(c, clock, name="alpha-admin"), {}
    walk = Walk(reached, [], s=s, tenant=s.tenant_named("Alpha organisation"))
    walk.visit(b, b.open("/groups"), skip=("make",))
    assert reached == {}   # its form was read, and the frame's too: none was sent
    walk.visit(b, b.open("/groups"))
    walk.whole()
    assert {mark.split(" ")[0]: done for mark, done in reached.items()} == {"groups.html": {"make"}}
    s.close()


def test_the_block_tells_a_person_who_comes_by_the_provider_what_is_asked_of_them(
        marks, lifted, tmp_path, clock, monkeypatch):  # noqa: F811
    """V-5: their own pages, each guarded form read: no word of a password they do not have, the way that is
    asked in its place - which stands at the page's head, for each act of the page - and the fields as they
    were; beside them, on the same console, one who signs in by a password reads the sentence of a password."""
    monkeypatch.setattr(web, "FREE_ATTEMPTS", 10 ** 6)
    p = stand.Provider(tmp_path)
    p.now = lambda: web.seconds(web.now())
    try:
        got = signed_on(fx.sqlite_url(tmp_path), clock, p)
        s, tenant = got["store"], got["tenant"]
        person(s, tenant, role="administrator")
        for number, name in ((1, "Open"),):
            assert s.case_make(tenant, name, clock(), "alpha-admin", lambda n: "a case made") == number
        s.group_add(tenant, LAB, "lab", clock(), WHO)
        lately(s, tenant, clock(), "alpha-endpoint.example")
        c, _answer = by_provider(got["app"], p)
        read = 0
        page = Page(c.get("/second-factor"))
        for form in [f for f in page.forms if f.guarded]:
            assert shaped(form, words.CONFIRM_YOU_PROVIDER) == [], form.mark
            read += 1
        s.factor_begin(tenant, "person", fx.SEALED_KEY, clock())
        s.factor_confirm(tenant, "person", 1, ["%064x" % n for n in range(store.SPARE_CODES)], clock(), (
            "person", "on"))
        for path in ("/second-factor", "/accounts", "/output", "/settings", "/groups", "/group?id=" + LAB,
                     "/endpoint?name=alpha-endpoint.example", "/case?n=1", "/enrolment", "/installation"):
            theirs, own = Page(c.get(path)), Page(got["admin"].get(path))
            assert (theirs.status, own.status) == (200, 200), path
            links = set(re.findall(r'href="/sign-in/oidc/start\?fresh=([a-z_.-]+)"', theirs.text))
            for form in [f for f in theirs.forms if f.guarded]:
                assert shaped(form, words.CONFIRM_YOU_PROVIDER) == [], (path, form.mark, shaped(form))
                acts = {b_["value"] for b_ in form.buttons if b_["name"] == "act"} or {which(form)}
                assert all(any(link.endswith("." + (act or "add")) or act == "" and link.endswith(".export")
                               for link in links) for act in acts), (path, form.mark, acts, links)
                read += 1
            assert escaped(words.CONFIRM_YOU_SAYS) not in theirs.text, path
            for form in [f for f in own.forms if f.guarded]:
                assert shaped(form) == [], (path, form.mark)
            assert escaped(words.CONFIRM_YOU_PROVIDER) not in own.text, path
        assert read >= 25
        s.close()
    finally:
        p.close()


# --- V-1, V-5: what the sentences beside the acts name ---

def test_each_sentence_names_the_effects_a_person_would_want_to_know_before_pressing():
    """The effects the review found left out, and what endpoints are asked, never what they will do. That each
    act does so is held by the tests of its own; the lines each sentence rests on are in the task's paper."""
    says = words.DOES
    for act_, parts in {
            "accounts.unbind": ("Every session of the account is ended",),
            "accounts.role": ("every session of it is ended", "break-glass mark goes"),
            "accounts.remove": ("enrolment tokens", "reading tokens"),
            "accounts.reset": ("spare codes", "break-glass mark", "not ended"),
            "second-factor.off": ("spare codes", "break-glass mark"),
            "settings.sso_set": ("Turning it on ends every session of the organisation but this one",
                                 "changing its issuer, ends every session",
                                 "only the break-glass accounts, those kept for an emergency, then sign in by",
                                 "an account bound to the one before is refused until it is unbound"),
            "settings.sso_roles": ("in the place of the one before", "their sessions are ended"),
            "provider.code": ("the one before no longer opens anything",),
            "provider.enter": ("a customer you are in now is left first",),
            "installation.request": ("in the place of a request that waits",)}.items():
        for part in parts:
            assert part in says[act_], (act_, part)
    asked = [says[a] for a in ("group.place-add", "group.place-remove", "group.beat", "group.notices",
                               "endpoint.move", "case.collect")]
    assert all(re.search(r"\b(?:asks?|asked|offered)\b", one) for one in asked)
    assert not re.search(r"endpoints? [a-z ]*(?:watch it and tell|takes that|take it)", " ".join(asked))
    assert "that takes it" not in words.GROUP_CHANGE_SAYS and "offered" in words.GROUP_CHANGE_SAYS
    assert "password" not in words.CASE_EXPORT_SAID   # V-5: the block says it, as it is true of the reader
