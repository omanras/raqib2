"""ADR-0029 Amendment AA (P15.8): the pages of administration - Accounts, Settings, Outputs, the Activity
record, the installation. One shape for the five (AA-2): a head that says the state, each alarm that stands
from its own cause and nothing where none does, a row of links, the sections in the order they are used, each
act a closed part of its own section with the fields it had, open on the answer that refuses it, and what
cannot be undone last and apart. H-1: the Outputs page and the Overview's step rest on one question, whether
the output's token opens now. No alarm stands inside a closed part, no page gives a verdict of calm, and
nothing of a second customer stands on a page of the first (rule 11). On SQLite and on each database that
RAQIB2_TEST_DATABASES names. How the pages look is judged by no test."""

import html
import html.parser
import re
import time

import pytest

import server_fixtures as fx
import test_overview
from raqib2.server import installation, store, web, words
from test_console_frame import about, between, body, css
from test_endpoint_page import WHO, alpha, heard, url  # noqa: F401
from test_installation import HOST, Made, console, page_of
from test_overview import VERDICT, said
from test_server_provider import provider_installation
from test_server_web import (PASSWORD, add_account, client, clock, escaped, fast_digests,  # noqa: F401
                             form_of, sign_in)

EXACT = "2026-11-28 10:00:00 +00:00"
YOU = ["mine", "code"]   # the block that ends each guarded act's form
KEY = b"0" * 43 + b"="   # made up, of a key's form
PAGES = ("/accounts", "/settings", "/output", "/record", "/installation")
SECTIONS = {
    "/accounts": ["Accounts", "Add an account", "Change an account"],
    "/settings": ["Time", "Single sign-on", "Reading tokens", "What this installation says",
                  "What is always so"],
    "/output": ["What leaves", "The output", "A trial"],
    "/record": ["The chain of its entries", "Entries"],
    "/installation": ["A certificate by your own authority", "A certificate and key you bring", "The way back",
                      "The address", "Trust", "Starting again"]}
FOUND = {"authorization": "https://sign-in.example/a", "token": "https://sign-in.example/t",
         "keys": "https://sign-in.example/k", "iss_sent": True, "auth": "client_secret_post"}


def at_once(text):
    """The page's head, whole."""
    return between(text, '<section class="at-once" aria-label="How it stands now">', "</section>")


def glance(text):
    """What the head says at a glance: {its label: its words}, in their order."""
    return {said(dt): said(dd) for dt, dd in re.findall(
        r"<div><dt[^>]*>(.*?)</dt><dd>(.*?)</dd></div>", at_once(text), re.S)}


def standing(text):
    """The alarms of the head: [(the line, where it leads)]; None where there is no such part."""
    if 'class="standing"' not in text:
        return None
    found = re.findall(r'<li><span title="ALARM"><span class="state state-alarm">Alarm</span></span> '
                       r'<a href="([^"]*)">([^<]*)</a></li>', at_once(text))
    assert found and len(found) == between(text, '<ul class="standing">', "</ul>").count("<li>")
    return [(html.unescape(line), to) for to, line in found]


def sections(text):
    """The sections, in the page's order: [(its mark, its head)] - and the row of links beneath the head leads
    to each of them, by the same words."""
    found = re.findall(r'<section class="part[a-z ]*" id="([a-z]+)" aria-labelledby="\1-head">\n'
                       r'<h2 id="\1-head"[^>]*>([^<]*)</h2>', text)
    links = re.findall(r'<a href="#([a-z]+)">([^<]*)</a>', between(
        text, '<nav class="links" aria-label="The parts of this page">', "</nav>"))
    assert links == found and text.count('<section class="part') == len(found)
    return found


def section(text, key):
    (part,) = re.findall(r'<section class="part[a-z ]*" id="%s" .*?</section>' % key, text, re.S)
    return part


def acts(part):
    """The acts of a part of the page: [(its mark, whether it is open, its head, its fields in their order)]."""
    return [(act, bool(open_), html.unescape(summary), re.findall(
        r'<(?:input|select|textarea|button)[^>]*? name="([a-z_]+)"', text)) for act, open_, summary, text in (
            re.findall(r'<details class="opens" id="act-([a-z_]+)"( open)?>\n<summary[^>]*>([^<]*)</summary>'
                       r'(.*?)</details>', part, re.S))]


class Closed(html.parser.HTMLParser):
    """What stands as an alarm inside a closed part of a page: its notices and its marks (J-2, S-2)."""

    def __init__(self, text):
        super().__init__()
        self.closed, self.found = [], []
        self.feed(text)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        kinds = (attrs.get("class") or "").split()
        if tag == "details":
            self.closed.append("open" not in attrs)
        elif any(self.closed) and ("alarm" in kinds or "state-alarm" in kinds or "standing" in kinds):
            self.found.append((tag, kinds))

    def handle_endtag(self, tag):
        if tag == "details":
            self.closed.pop()


def page(c, path, status=200):
    """A page read, and held to what every page of these holds, whatever its state."""
    got = c.get(path)
    assert got.status_code == status, (path, got.status_code)
    text = got.text
    assert Closed(text).found == [], path
    assert not VERDICT.search(said(text.split("<body>")[1])) and "<script" not in text, path
    for table in re.findall(r"<table.*?</table>", body(text), re.S):   # the lists' own, with each cell named
        assert re.match(r'<table class="fleet own [a-z-]+"', table) and "<th scope=" in table, path
        heads = [html.unescape(h) for h in re.findall(r"<th [^>]*>([^<]*)</th>", table)]
        kept = table.startswith('<table class="fleet own kept"')   # a table at every width: its heads name them
        for row in table.split("<tbody>")[1].split("</tr>")[:-1]:
            assert [html.unescape(h) for h in re.findall(r'<td data-label="([^"]*)"', row)] == (
                [] if kept else heads), path
            assert row.count("<td") == len(heads)
    return text


def refused(c, path, **sent):
    """An act refused for a password that is not right: the page that answers, its one open part."""
    got = c.post(path, data=dict({"form": form_of(c.get(path)), "mine": "not the password at all"}, **sent))
    assert got.status_code == 403 and Closed(got.text).found == []
    assert '<p class="notice alarm answer" role="status">%s</p>' % escaped(words.OWN_PASSWORD_WRONG) in got.text
    return [act for act, open_, _head, _fields in acts(got.text) if open_]


def reader(alpha, role="auditor"):  # noqa: F811
    add_account(alpha["store"], alpha["tenant"], "alpha-" + role, role)
    c = client(alpha["app"])
    assert sign_in(c, "Alpha organisation", "alpha-" + role).status_code == 303
    return c


def keyed(alpha, origin="https://console.example", key=KEY):  # noqa: F811
    """A console over the same store with a key of the server's (None: none given) and an address of its own
    (None: none), its administrator seated."""
    application = web.app(alpha["store"], origin=origin, factor_key=key)
    c = client(application, https=origin is not None)
    assert sign_in(c, "Alpha organisation", "alpha-admin").status_code == 303
    return application.console, c


# --- AA-2: the five pages, one shape ---

def test_each_page_opens_on_its_head_then_its_links_then_its_sections_in_their_order(
        alpha, tmp_path):  # noqa: F811
    s, tenant = alpha["store"], alpha["tenant"]
    made, c = keyed(alpha)
    made.state = str(tmp_path / "state")
    (tmp_path / "state").mkdir(mode=0o700)
    s.output_set(tenant, fx.output_settings("https://collector.example:8088"), alpha["clock"](), WHO)
    for role in ("administrator", "auditor", "analyst"):
        if role != "administrator":
            add_account(s, tenant, "alpha-" + role, role)
            c = client(web_app(made), https=True)
            assert sign_in(c, "Alpha organisation", "alpha-" + role).status_code == 303
        for path in PAGES:
            text = page(c, path)
            assert [head for _key, head in sections(text)] == SECTIONS[path], (path, role)
            whole = body(text).lstrip()
            assert whole.startswith('<section class="at-once"'), (path, role)
            assert whole.index("</section>\n<nav class=") < whole.index('<section class="part'), (path, role)
            for key, _head in sections(text):   # none is empty
                assert len(said(section(text, key)).split()) > 8, (path, key, role)
            if role != "administrator":   # an act is shown to whom it was shown
                assert "<form" not in body(text) and acts(text) == [], (path, role)


def web_app(made):
    """The application of a console made here: its routes, served as web.app serves them."""
    return web.app(made.store, origin=made.origin, factor_key=KEY, state=made.state)


def test_the_stylesheet_holds_the_five_tables_and_what_stands_apart():
    text = css()
    for rule in (r"\.acts\.apart \{ margin-top", r"\.own\.kept \{ display: table; width: 100%; min-width: 0",
                 r"\.own\.accounts th:nth-child\(2\) \{ width: 9rem",
                 r"\.own\.record th:nth-child\(1\) \{ width: 15\.2rem",
                 r"\.own\.read-tokens th:nth-child\(4\), \.own\.read-tokens th:nth-child\(5\) \{ width: 17rem"):
        assert re.search(rule, text), rule


# --- AA-3: Accounts ---

def test_the_head_of_accounts_says_how_many_how_many_administer_and_whether_a_second_factor_is_required(
        alpha, monkeypatch):  # noqa: F811
    s, tenant, c = alpha["store"], alpha["tenant"], alpha["client"]
    assert glance(page(c, "/accounts")) == {"Accounts": "1", "Administrators": "1",
                                            "Second factor": "Not required of every account"}
    for name, role in (("b-analyst", "analyst"), ("c-admin", "administrator"), ("d-auditor", "auditor")):
        add_account(s, tenant, name, role)
    text = page(c, "/accounts")
    assert list(glance(text).values()) == ["4", "2", "Not required of every account"] and standing(text) is None
    assert escaped(words.REQUIRED_OFF) in at_once(text) and escaped(words.REQUIRED_ON) not in text
    monkeypatch.setattr(web, "PAGE", 2)   # rule 4: only the rows read are counted, and the head says so
    for path, admins in (("/accounts", 1), ("/accounts?after=b-analyst", 1)):
        assert list(glance(page(c, path)).values())[:2] == [
            "2 on this page, which does not hold them all",
            "%d on this page, which does not hold them all" % admins], path
    past = page(c, "/accounts?after=zz")
    assert escaped(words.ACCOUNTS_PAST) in section(past, "accounts") and "<table" not in body(past)
    s.tenant_factor(tenant, True, alpha["clock"](), WHO)
    s.factor_begin(tenant, "alpha-admin", fx.SEALED_KEY, alpha["clock"]())
    s.factor_confirm(tenant, "alpha-admin", 1, ["%064x" % n for n in range(store.SPARE_CODES)],
                     alpha["clock"](), WHO)
    text = page(c, "/accounts")
    assert glance(text)["Second factor"] == "Required of every account"
    assert escaped(words.REQUIRED_ON) in at_once(text)


def test_an_account_is_a_row_and_each_act_a_closed_part_with_the_fields_it_had(alpha):  # noqa: F811
    s, tenant, c = alpha["store"], alpha["tenant"], alpha["client"]
    s.account_add_provider(tenant, "by-provider", "analyst", "person@sign-in.example", "k", "0f" * 16,
                           "ab" * 32, alpha["clock"](), ("alpha-admin", "made"))
    text = page(c, "/accounts")
    rows = section(text, "accounts").split("<tbody>")[1].split("</tr>")
    cells = [[said(cell) for cell in re.findall(r"<td [^>]*>(.*?)</td>", row, re.S)] for row in rows[:-1]]
    assert cells == [
        ["alpha-admin More Made (server's clock) %s Made by alpha-admin" % EXACT, "administrator",
         "by password", "End its sessions"],
        ["by-provider More Made (server's clock) %s Made by alpha-admin" % EXACT, "analyst",
         "by the provider as person@sign-in.example (not yet bound)", "End its sessions"]]
    assert acts(section(text, "accounts")) == []   # the row's own button alone
    assert acts(section(text, "add")) == [
        ("add", False, "Add an account that signs in by password",
         ["form", "name", "role", "password", "again"] + YOU),
        ("provider", False, words.ADD_PROVIDER_ACCOUNT, ["form", "act", "name", "provider_name", "role"] + YOU)]
    change = acts(section(text, "change"))
    assert [(act, fields[2:-2]) for act, _open, _head, fields in change] == [
        ("role", ["name", "role"]), ("unbind", ["name"]), ("way", ["name", "glass"]), ("require", ["required"]),
        ("reset", ["name"]), ("remove", ["reading_box", "name", "again_name", "reading"])]
    apart = section(text, "change").split('<div class="acts listed apart">')[1]   # last, and apart
    assert [act for act, _open, _head, _fields in acts(apart)] == ["remove"]
    for word in ("ADD_ACCOUNT", "UNBIND", "BREAK_GLASS_MARK", "CHANGE_ROLE", "REMOVE_ACCOUNT", "REQUIRE",
                 "RESET_FACTOR", "UNBIND_SAYS", "CHANGE_ROLE_SAYS", "REMOVE_ACCOUNT_SAYS", "BREAK_GLASS_SAYS"):
        assert escaped(getattr(words, word)) in body(text), word   # no word is lost
    other = page(reader(alpha), "/accounts")
    assert escaped(words.ACCOUNTS_READ_ONLY) in section(other, "add")
    assert escaped(words.ACCOUNTS_CHANGE_READ_ONLY) in section(other, "change")


def test_a_refused_act_of_each_page_opens_its_own_part_alone(alpha, tmp_path, monkeypatch):  # noqa: F811
    monkeypatch.setattr(web, "FREE_ATTEMPTS", 10 ** 6)
    s, tenant = alpha["store"], alpha["tenant"]
    made, c = keyed(alpha)
    made.state = str(tmp_path / "state")
    (tmp_path / "state").mkdir(mode=0o700)
    s.output_set(tenant, fx.output_settings("https://collector.example:8088"), alpha["clock"](), WHO)
    s.sso_set(tenant, sso_held(), alpha["clock"](), WHO)
    assert refused(c, "/accounts", name="new", role="auditor") == ["add"]
    for act in ("provider", "role", "unbind", "way", "require", "reset", "remove"):
        sent = {"name": "another", "again_name": "another", "role": "auditor"}
        assert refused(c, "/accounts", act=act, **sent) == [act]
    for act, part in (("sso_discover", "sso_set"), ("sso_set", "sso_set"), ("sso_roles", "sso_roles")):
        assert refused(c, "/settings", act=act) == [part]
    assert refused(c, "/settings", act="read_make", name="a", days="1", quiet="1", kind_alarms="yes") == [
        "read_make"]
    for act in ("set", "trial"):
        assert refused(c, "/output", act=act) == [act]
    for act in ("request", "pair", "address", "trust"):
        assert refused(c, "/installation", act=act) == [act]
    ended = c.post("/accounts", data={"form": form_of(c.get("/accounts")), "act": "end", "name": "no such"})
    wrong = c.post("/settings", data={"form": form_of(c.get("/settings")), "act": "time", "zone": "No/Zone",
                                      "week": "friday"})
    assert (ended.status_code, wrong.status_code) == (400, 400)   # a row's own act has no part to open
    assert [act for act, open_, _h, _f in acts(ended.text) if open_] == []
    assert [act for act, open_, _h, _f in acts(wrong.text) if open_] == ["time"]


# --- AA-4: Settings ---

def sso_held(**more):
    return dict({"issuer": "https://sign-in.example", "client_id": "a-client", "secret": fx.SEALED_KEY,
                 "trust": None, "name_claim": "preferred_username", "group_claim": "groups",
                 "scopes": "openid email", "enabled": False, "found": FOUND,
                 "roles": [("the-analysts", "analyst")]}, **more)


def token(c, name, **more):
    """A reading token made on the page; the page that answers."""
    got = c.post("/settings", data=dict({"form": form_of(c.get("/settings")), "act": "read_make", "name": name,
                                         "days": "90", "kind_alarms": "yes", "unset": "yes", "mine": PASSWORD},
                                        **more))
    assert got.status_code == 200, said(body(got.text))[:300]
    return got.text


def test_the_head_of_settings_says_the_time_single_sign_on_and_how_many_tokens_are_good(
        alpha, url, monkeypatch):  # noqa: F811
    s, tenant, at = alpha["store"], alpha["tenant"], alpha["clock"]
    _made, c = keyed(alpha)
    text = page(c, "/settings")
    assert glance(text) == {"Time": "UTC; a week begins on Monday", "Single sign-on": "Not set",
                            "Reading tokens": "0 good"}
    assert standing(text) is None   # the key and an address of its own: no alarm, and no word of it
    s.tenant_time_set(tenant, "UTC", 6, at(), ("alpha-admin", lambda before: "the time set"))
    s.sso_set(tenant, sso_held(), at(), WHO)
    for name, days in (("one", "1"), ("two", "90"), ("three", "90")):
        token(c, name, days=days)
        at.t += 1
    (ended,) = [r["id"] for r in s.read_tokens(tenant, at()) if r["name"] == "three"]
    done = c.post("/settings", data={"form": form_of(c.get("/settings")), "act": "read_end", "token": ended})
    assert done.status_code == 200
    assert glance(page(c, "/settings")) == {"Time": "UTC; a week begins on Sunday", "Single sign-on": "Off",
                                            "Reading tokens": "2 good"}
    fx.tamper(url, lambda st: st.update(st.READ_TOKENS).where(st.READ_TOKENS.c.name == "one").values(
        ends="2026-11-28T09:00:00.000Z"))
    text = page(c, "/settings")
    assert glance(text)["Reading tokens"] == "1 good"
    states = re.findall(r'<td data-label="State"><span title="([^"]*)"><span class="state( active)?">([^<]*)<',
                        text)
    assert sorted(states) == [("ENDED", "", "Ended"), ("LIVE", " active", "Good"),
                              ("PAST ITS END", "", "Past its end")]
    monkeypatch.setattr(web, "PAGE", 2)   # rule 4: more held than were read: said at the head, and as an alarm
    text = page(c, "/settings")
    assert glance(text)["Reading tokens"] == "1 good among the 2 made last"
    assert standing(text) == [(words.READ_STANDING_MORE, "#reading")]
    assert escaped(words.read_more_tokens(2)) in section(text, "reading")


def test_each_alarm_of_settings_stands_from_its_own_cause_and_leads_to_the_words_whole(
        alpha, url):  # noqa: F811
    s, tenant, at = alpha["store"], alpha["tenant"], alpha["clock"]
    _made, c = keyed(alpha, origin=None, key=None)   # a console with neither the key nor an address of its own
    text = page(c, "/settings")
    assert standing(text) == [(words.SSO_STANDING_KEY, "#sso")]
    assert escaped(words.SSO_NO_KEY) in section(text, "sso")
    _made, c = keyed(alpha, origin=None)
    text = page(c, "/settings")
    assert standing(text) == [(words.SSO_STANDING_ORIGIN, "#sso")]
    assert escaped(words.SSO_NO_ORIGIN) in section(text, "sso")
    _made, c = keyed(alpha)
    s.sso_set(tenant, sso_held(), at(), WHO)
    assert standing(page(c, "/settings")) is None
    fx.tamper(url, lambda st: st.update(st.SSO).where(st.SSO.c.tenant == tenant).values(
        differs="its keys <moved>"))
    text = page(c, "/settings")
    assert standing(text) == [(words.SSO_DIFFERS, "#sso")]
    assert '<dd class="notice alarm">its keys &lt;moved&gt;</dd>' in section(text, "sso")


def test_the_sections_of_settings_hold_their_acts_and_a_token_made_stands_first_and_in_sight(
        alpha):  # noqa: F811
    s, tenant = alpha["store"], alpha["tenant"]
    made, c = keyed(alpha)
    text = page(c, "/settings")
    assert [act for act, _open, _head, _fields in acts(text)] == ["time", "sso_set", "read_make"]
    assert acts(section(text, "time")) == [
        ("time", False, words.SETTINGS_TIME_ACT, ["form", "act", "zone", "week"])]
    assert acts(section(text, "sso"))[0][3] == [
        "form", "issuer", "client_id", "secret", "trust", "name_claim", "group_claim"] + [
            "scope_" + one for one in web.sso.SCOPES_TICKED] + ["scope_more", "enabled"] + YOU + ["act", "act"]
    for word in ("SETTINGS_TIME", "SETTINGS_READ", "SSO_NOT_MEASURED", "READ_NONE_HELD", "SETTINGS_ALWAYS_SAID",
                 "SETTINGS_INSTALLATION_SAID", "SETTINGS_REQUIRED", "SETTINGS_SEALED", "SETTINGS_OUTPUT",
                 "SETTINGS_GROUPS"):
        assert escaped(getattr(words, word)) in body(text), word
    for word in ("SETTINGS_INTRO", "SSO_INTRO", "SETTINGS_READ_INTRO"):
        assert escaped(getattr(words, word)) in about(text), word
    assert all(escaped(one) in about(text) for one in words.SSO_SAID)
    text = token(c, "one", quiet="24", unset="")
    first = body(text).split("</p>\n", 1)[1]   # beneath the words of the act, before all else
    assert first.startswith('<section class="asked"') and escaped(words.READ_SHOWN_ONCE) in between(
        first, '<section class="asked"', "</section>")
    (shown,) = re.findall(r'<p class="notice calm" role="status"><code class="mono">([^<]+)</code></p>', first)
    assert shown not in page(c, "/settings") and Closed(text).found == []   # this once
    s.sso_set(tenant, sso_held(), alpha["clock"](), WHO)
    assert [act for act, *_rest in acts(section(page(c, "/settings"), "sso"))] == ["sso_set", "sso_roles"]
    made.sso_road.discover = lambda *_given: dict(FOUND, issuer="https://sign-in.example")
    found = c.post("/settings", data={"form": form_of(c.get("/settings")), "act": "sso_discover",
                                      "mine": PASSWORD, "issuer": "https://sign-in.example"})
    assert found.status_code == 200, said(body(found.text))[:300]
    part = section(found.text, "sso")   # the addresses in sight, and the part that keeps them open beneath them
    assert [one[:2] for one in acts(part)] == [("sso_set", True), ("sso_roles", False)]
    assert part.index('class="facts sso-found"') < part.index('id="act-sso_set"')
    assert page(reader(alpha), "/settings").count(escaped(words.SETTINGS_READ_NOT_YOURS)) == 1


# --- AA-5 and H-1: Outputs ---

def test_the_head_of_outputs_says_whether_it_is_on_where_it_sends_when_it_last_sent_and_what_waits(
        alpha, url):  # noqa: F811
    s, tenant, at = alpha["store"], alpha["tenant"], alpha["clock"]
    made, c = keyed(alpha)
    text = page(c, "/output")
    assert glance(text) == {"Output": "Not set"} and standing(text) is None
    assert escaped(words.OUTPUT_NONE) in section(text, "output")
    assert escaped(words.OUTPUT_TRIAL_NONE) in section(text, "trial")
    assert [act for act, *_rest in acts(text)] == ["set"]
    sealed = made.seal_as([tenant, web.output.OWNER], "a-made-up-token")
    s.output_set(tenant, fx.output_settings("https://collector.example:8088", token=sealed), at(), WHO)
    text = page(c, "/output")
    waits = said(glance(text)["Waiting to be sent"])
    assert glance(text) == {"Output": "On", "Sends to": "https://collector.example:8088", "Last sent": "never",
                            "Waiting to be sent": waits} and "lines of the administrators" in waits
    assert standing(text) is None and words.OUTPUT_TRIAL_NO in section(text, "trial")
    assert [act for act, *_rest in acts(text)] == ["set", "trial"]
    fx.tamper(url, lambda st: st.update(st.OUTPUTS).where(st.OUTPUTS.c.tenant == tenant).values(
        sent_at=at()))
    at.t += 185
    assert glance(page(c, "/output"))["Last sent"] == "3 min ago " + EXACT
    fx.tamper(url, lambda st: st.update(st.OUTPUTS).where(st.OUTPUTS.c.tenant == tenant).values(enabled=0))
    text = page(c, "/output")
    assert glance(text)["Output"] == "Off" and glance(text)["Waiting to be sent"] == words.OUTPUT_WAITING_OFF
    assert [key for key, _head in sections(text)] == ["leaves", "output", "trial"]
    assert text.index(escaped(words.OUTPUT_WHAT_LEAVES)) < text.index('<details class="opens"')   # its promise


def test_each_alarm_of_outputs_stands_from_its_own_cause_and_the_step_of_the_overview_agrees(
        alpha, url):  # noqa: F811
    """AA-5, H-1: one question - whether the token opens now - asked by both pages."""
    s, tenant, at = alpha["store"], alpha["tenant"], alpha["clock"]
    made, c = keyed(alpha)

    def step(seat):
        return test_overview.steps(seat.get("/overview").text)[1]

    def told(**values):
        fx.tamper(url, lambda st: st.update(st.OUTPUTS).where(st.OUTPUTS.c.tenant == tenant).values(
            **values))
    _made, bare = keyed(alpha, key=None)   # a console that was given no key
    keyless = page(bare, "/output")
    assert standing(keyless) == [(words.OUTPUT_STANDING_KEY, "#output")] and "set" not in [
        act for act, *_rest in acts(keyless)]
    assert escaped(words.OUTPUT_NO_KEY) in section(keyless, "output")
    good = made.seal_as([tenant, web.output.OWNER], "a-made-up-token")
    s.output_set(tenant, fx.output_settings("https://collector.example:8088", token=good), at(), WHO)
    assert standing(page(c, "/output")) is None and step(c)[:2] == ("done", words.STARTED_OUTPUT[0])
    keyless = page(bare, "/output")
    unopened = (words.OUTPUT_STANDING_TOKEN, "#output")
    assert standing(keyless) == [(words.OUTPUT_STANDING_KEY, "#output"), unopened]
    assert escaped(words.STARTED_OUTPUT_KEYLESS) in section(keyless, "output")
    assert step(bare) == ("not-here", words.STARTED_OUTPUT_KEYLESS, [])
    for sealed in (fx.SEALED_KEY, "", made.seal_as(["cd" * 16, web.output.OWNER], "a-made-up-token")):
        told(token=sealed)   # sealed by another key; none; and one sealed for another customer
        text = page(c, "/output")
        assert standing(text) == [unopened]
        assert escaped(words.STARTED_OUTPUT_TOKEN) in section(text, "output") and "a-made-up-token" not in text
        assert step(c) == ("to-do", "%s %s" % (words.STARTED_OUTPUT_TOKEN, words.STARTED_OUTPUT_TOKEN_DO),
                           ["/output"])
        assert standing(page(seated_reader(alpha, made), "/output")) == [unopened]
    told(token=good, failures=1, failure="the collector answered 503", failed_at=at(), failing_since=at())
    assert standing(page(c, "/output")) == [("The last try to send failed", "#output")]
    told(failures=3)
    text = page(c, "/output")
    assert standing(text) == [("The last 3 tries to send failed", "#output")]
    assert "the collector answered 503" in section(text, "output")
    told(failures=0)
    assert standing(page(c, "/output")) is None   # what is over is said in its section, and is no alarm


def seated_reader(alpha, made):  # noqa: F811
    """An auditor of the organisation at that console: what a page says of its state, each role reads."""
    if alpha["store"].account(alpha["tenant"], "alpha-auditor") is None:
        add_account(alpha["store"], alpha["tenant"], "alpha-auditor", "auditor")
    c = client(web_app(made), https=True)
    assert sign_in(c, "Alpha organisation", "alpha-auditor").status_code == 303
    return c


# --- AA-6: the Activity record ---

def entries(text):
    """The rows: [(their cells in sight by the column's head, what stands in "More")]."""
    rows = []
    for row in section(text, "entries").split("<tbody>")[1].split("</tr>")[:-1]:
        shown = re.sub(r"<details.*?</details>", "", row, flags=re.S)
        rows.append(([said(cell) for cell in re.findall(r"<td [^>]*>(.*?)</td>", shown, re.S)], {
            said(dt): said(dd) for dt, dd in re.findall(r"<dt[^>]*>(.*?)</dt><dd[^>]*>(.*?)</dd>", row, re.S)}))
    return rows


def test_an_entry_reads_when_who_and_what_with_its_order_and_its_digests_one_step_away(
        alpha, monkeypatch):  # noqa: F811
    s, tenant, at, c = alpha["store"], alpha["tenant"], alpha["clock"], alpha["client"]
    s.record_add(tenant, "a-person", "an act <b> of the tests", at())
    at.t += 185
    text = page(c, "/record")
    held = s.record(tenant, newest=True)
    rows = entries(text)
    assert rows[0] == (["3 min ago " + EXACT, "a-person", "an act <b> of the tests"], {
        "Number": str(held[0]["seq"]), "Its digest": held[0]["digest"],
        "The digest of the entry before it": held[1]["digest"]})
    assert [more["Number"] for _cells, more in rows] == [str(r["seq"]) for r in held]
    assert [cells[2] for cells, _more in rows] == [r["what"] for r in held]   # in the record's own words
    assert glance(text) == {"Newest entry shown": "3 min ago " + EXACT, "Their chain": "Intact",
                            "Entries shown": "1 to %d" % len(held)} and standing(text) is None
    assert words.record_whole(1, len(held)) in section(text, "chain")
    monkeypatch.setattr(web, "PAGE", 1)
    text = page(c, "/record?before=2")
    assert glance(text)["Entries shown"] == "1" and words.NEWER in text and words.OLDER not in text
    past = page(c, "/record?before=1")   # the record holds entries: it is not said to hold none
    assert escaped(words.ACTIVITY_PAST) in at_once(past) and words.RECORD_NONE not in past


def test_a_break_of_the_record_stands_in_sight_as_an_alarm_and_a_time_that_is_none_is_shown_as_kept(
        alpha, url):  # noqa: F811
    s, tenant, at, c = alpha["store"], alpha["tenant"], alpha["clock"], alpha["client"]
    for n in range(3):
        s.record_add(tenant, "a-person", "act %d" % n, at())
    seq = s.record(tenant, newest=True)[1]["seq"]
    fx.tamper(url, lambda st: st.update(st.RECORD).where(
        st.RECORD.c.tenant == tenant, st.RECORD.c.seq == seq).values(what="changed <by hand>", at="no time"))
    text = page(c, "/record")
    assert standing(text) == [(words.ACTIVITY_STANDING, "#chain")] and glance(text)["Their chain"] == "Broken"
    part = section(text, "chain")
    assert '<div class="notice alarm" role="alert"><span title="ALARM"><span class="state state-alarm">' in part
    assert escaped(words.RECORD_BROKEN) in part and "entry %d: its line is not its row" % seq in said(part)
    (cells,) = [cells for cells, _more in entries(text) if cells[2] == "changed <by hand>"]
    assert cells[0] == "no time (%s)" % words.TIME_AS_KEPT
    assert words.record_whole(1, seq + 1) not in text


# --- AA-7: the installation ---

def installed(url_, tmp_path, clock, **more):  # noqa: F811
    """A console that serves a certificate of the tests' own, with two endpoints: (the store, its application,
    its administrator's browser). Its certificates are made by the real clock's time."""
    clock.t = time.time()
    s = store.make(url_)
    tenant = store.new_tenant_id()
    s.tenant_add(tenant, "Alpha organisation", web.now())
    add_account(s, tenant, "alpha-admin", "administrator")
    for n in range(2):
        s.endpoint_heard(tenant, "ep%d.example" % n, fx.ENGINE_VERSION, "none", [], web.now(), beat=3600)
    application = console(tmp_path, s, Made(), **more)
    c = page_of(application)
    assert sign_in(c, "Alpha organisation", "alpha-admin").status_code == 303
    return s, application, c


def done(c, **sent):
    return c.post("/installation", data=dict({"form": form_of(c.get("/installation")), "mine": PASSWORD},
                                             **sent))


def test_the_head_of_the_installation_says_how_it_is_served_and_the_one_next_step(
        url, tmp_path, clock):  # noqa: F811
    s, application, c = installed(url, tmp_path, clock, restarts=True)
    try:
        text = page(c, "/installation")
        first = glance(text)
        assert (first["Served now"], first["Endpoints enrolled"]) == (words.INSTALLATION_HTTPS_UNIT, "2")
        assert list(first) == ["Served now", "Address", "It holds until", "Endpoints enrolled"]
        assert words.INSTALLATION_STEP + ":" not in said(at_once(text)) and standing(text) is None
        assert escaped(words.INSTALLATION_LOCKS) in at_once(text)
        assert done(c, act="request", names=HOST, kind="ec-p256").status_code == 200
        text = page(c, "/installation")
        step = re.compile(r'<p>Next step: <a href="#([a-z]+)">([^<]*)</a></p>')
        assert step.findall(at_once(text)) == [("authority", escaped(words.INSTALLATION_STEP_REQUEST))]
        assert "-----BEGIN CERTIFICATE REQUEST-----" in section(text, "authority").split("<details")[0]
        assert [act for act, *_rest in acts(section(text, "authority"))] == ["certificate", "request"]
        assert done(c, act="address", listen="127.0.0.1:9443").status_code == 200
        text = page(c, "/installation")   # one step: what waits for the next start alone
        assert step.findall(at_once(text)) == [("restart", escaped(words.INSTALLATION_STEP_START))]
        assert "127.0.0.1:9443" in section(text, "address")
        add_account(s, s.tenant_named("Alpha organisation"), "alpha-auditor", "auditor")
        other = page_of(application)
        assert sign_in(other, "Alpha organisation", "alpha-auditor").status_code == 303
        text = page(other, "/installation")
        assert "BEGIN CERTIFICATE" not in text
        assert escaped(words.INSTALLATION_READ_ONLY) in section(text, "pair")
        pair = Made()
        got = done(c, act="pair", certificate=pair.pem().decode("ascii"), key=pair.key_pem().decode("ascii"))
        assert got.status_code == 409   # it asks: before all else, in sight, and no part of the page is open
        first = body(got.text).lstrip().split("</p>\n", 1)[1].lstrip()
        assert first.startswith('<section class="asked">\n<h2>%s</h2>' % words.CONFIRM_GO)
        assert [act for act, open_, _h, _f in acts(got.text) if open_] == [] and Closed(got.text).found == []
        application.console.cert = str(tmp_path / "gone.pem")   # served, and its file cannot be read now
        text = page(c, "/installation")
        assert glance(text)["Served now"] == words.INSTALLATION_HTTPS_CONSOLE
        assert "It holds until" not in glance(text) and words.INSTALLATION_SERVED_UNREAD in at_once(text)
        assert escaped(words.INSTALLATION_SERVED_NONE) not in text
        application.console.cert = None
        text = page(c, "/installation")
        assert glance(text)["Served now"] == "Plain HTTP"
        assert escaped(words.INSTALLATION_SERVED_NONE) in at_once(text)
    finally:
        s.close()


def test_each_alarm_of_the_installation_stands_from_its_own_cause(
        url, tmp_path, clock, monkeypatch):  # noqa: F811
    s, application, c = installed(url, tmp_path, clock)
    try:
        assert standing(page(c, "/installation")) is None
        assert escaped(words.INSTALLATION_NO_RESTART) in section(page(c, "/installation"), "restart")

        class Started:
            fell, rules, swept = ["the pair could not be loaded"], ["the address set here"], 0
        application.console.started = Started
        text = page(c, "/installation")
        assert standing(text) == [(words.INSTALLATION_STANDING_FELL, "#restart")]
        assert "the pair could not be loaded" in section(text, "restart") and "the address set here" in section(
            text, "restart")
        application.console.started = None

        def unread(self):
            raise installation.Refused("the settings cannot be believed: a made-up why")
        with monkeypatch.context() as other:
            other.setattr(web.Console, "installation_settings", unread)
            text = page(c, "/installation")
        assert standing(text) == [(words.INSTALLATION_STANDING_UNREAD, "#restart")]
        assert "cannot be believed: a made-up why" in section(text, "restart")
        application.console.state = None
        text = page(c, "/installation")
        assert standing(text) == [(words.INSTALLATION_STANDING_STATE, "#authority")]
        assert "<form" not in body(text)
        assert escaped(words.INSTALLATION_NO_STATE) in section(text, "authority")
        assert escaped(words.INSTALLATION_STANDING_STATE) in section(text, "pair")
    finally:
        s.close()


def test_the_acts_of_the_installation_stand_in_their_sections_and_the_restart_last_and_apart(
        url, tmp_path, clock):  # noqa: F811
    pems = [Made(names=(), ca=True, cn="Authority %d" % n).pem().decode("ascii") for n in (1, 2)]
    s, _application, c = installed(url, tmp_path, clock, restarts=True)
    try:
        handed = [installation.entry("authority", text, "2026-11-0%dT00:00:00.000Z" % n)
                  for n, text in enumerate(pems, 1)]
        installation.settings_write(str(tmp_path / "state"), dict(installation.DEFAULT, handed=handed))
        text = page(c, "/installation")
        assert [(key, [(act, fields[2:-2]) for act, _open, _head, fields in acts(section(text, key))])
                for key, _head in sections(text)] == [
            ("authority", [("request", ["names", "kind"])]),
            ("pair", [("pair", ["certificate", "key", "reached"])]),
            ("back", []), ("address", [("address", ["listen", "origin"])]),
            ("trust", [("trust", ["trust", "authority"]), ("letgo", ["kept"])]), ("restart", [("restart", [])])]
        assert text.index('id="act-restart"') > text.index('class="part apart" id="restart"')
        assert "letgo" in section(text, "trust").split('<div class="acts listed apart">')[1]
        silence = words.silence_before(2, words.TRUST_SELF_JUDGED)   # S-2: in sight, outside the closed part
        assert escaped(silence) in section(text, "pair").split("<details")[0]
        assert escaped(words.address_held(2)) in section(text, "address").split("<details")[0]
        below = text.index(escaped(words.INSTALLATION_SHELL_WAY))   # which two sentences of the page name so
        assert max(text.index(escaped(words.PAIR_BACK_NONE)), text.index(escaped(words.ADDRESS_BEFORE))) < below
        for word in ("INSTALLATION_FIRST_WAY", "INSTALLATION_SECOND_WAY", "PAIR_BACK", "ADDRESS_SET",
                     "TRUST_SET", "TRUST_LET_GO", "TRUSTS_KEPT", "RESTART", "RESTART_SAID",
                     "TRUST_LET_GO_SAYS"):
            assert escaped(getattr(words, word)) in body(text), word
        assert escaped(words.INSTALLATION_MEASURED) in about(text)
    finally:
        s.close()


# --- rule 11: a second customer ---

def test_nothing_of_a_second_customer_stands_on_a_page_of_the_first(url, clock, capsys):  # noqa: F811
    p = provider_installation(url, clock, capsys)
    s, admin, op = p["store"], p["admin"], p["op"]
    try:
        s.customer_add(store.new_tenant_id(), "Beta organisation", "beta", clock(), store.digest_of("a code"),
                       web.written(clock.t + 3600))
        beta = s.tenant_signing("beta")
        add_account(s, beta, "beta-only-admin", "administrator")
        s.tenant_time_set(beta, "UTC", 2, clock(), ("beta-only-admin", lambda before: "beta-only-time"))
        s.output_set(beta, fx.output_settings("https://beta-only.example:8088"), clock(),
                     ("beta-only-admin", "beta-only-output"))
        s.sso_set(beta, sso_held(issuer="https://beta-only.example"), clock(),
                  ("beta-only-admin", "beta-only-sso"))
        s.read_token_add(beta, "ab" * 16, "cd" * 32, "beta-only-token", "beta-only-admin", clock(),
                         web.written(clock.t + 86400), ["alarms"], None, ("beta-only-admin", "beta-only-made"))
        fx.tamper(url, lambda st: st.update(st.OUTPUTS).where(st.OUTPUTS.c.tenant == beta).values(failures=7))
        assert sign_in(admin, "Alpha organisation", "alpha-admin").status_code == 303
        for path in ("/accounts", "/settings", "/output", "/record"):
            text = page(admin, path)
            assert "beta-only" not in text and "Beta organisation" not in text, path
        assert glance(page(admin, "/accounts"))["Accounts"] == "1"
        assert glance(page(admin, "/settings")) == {
            "Time": "UTC; a week begins on Monday", "Single sign-on": "Not set", "Reading tokens": "0 good"}
        text = page(admin, "/output")
        assert glance(text) == {"Output": "Not set"} and standing(text) is None
        for path in ("/installation", "/provider/record"):   # the provider's: its operators' alone
            assert admin.get(path).status_code == 404, path
        text = page(op, "/provider/record")   # the installation's own record, in the same shape
        assert [head for _key, head in sections(text)] == SECTIONS["/record"] and "beta-only" not in text
        assert [head for _key, head in sections(page(op, "/installation"))] == SECTIONS["/installation"]
    finally:
        s.close()
