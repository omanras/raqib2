"""ADR-0029 Amendment A (P15.1): the frame every page of the console stands in. The places by their plain names
and in their groups (A-1, A-2); the person's menu (A-3); the head and the zone's short mark (A-4); the strip of
a customer's endpoints, by the Endpoints page's own read, bound to that customer, a read that fails said (A-5,
rules 4 and 11); "About this page", which takes each page's fixed opening paragraphs word for word (A-6); the
named colours and the three marks (A-7); the glossary (A-8). On SQLite and on each database that
RAQIB2_TEST_DATABASES names where a store is read by more than one tenant. How the pages look is not judged
here: no test reads a picture."""

import ast
import html
import logging
import re
import urllib.parse

import pytest

import needs
import server_fixtures as fx
import test_output
from raqib2.server import store, web, words
from test_server_provider import provider_installation, turn_on
from test_server_web import (PAGES, PASSWORD, STYLESHEET, WEB_PY, add_account, alpha, client,  # noqa: F401
                             clock, escaped, fast_digests, first_run, form_of, made, sign_in)

TAG = re.compile(r"<[^>]*>")
HEADING = re.compile(r'<h1 id="title">([^<]*)</h1>')
ITEM = re.compile(r'<a href="([^"]*)" class="item ([^"]*)"><span class="mark ([a-z]+)"([^>]*)></span> ([^<]*)'
                  r'</a>')
PLACES = {"/overview": "Overview", "/fleet": "Endpoints",
          "/findings": "Alerts", "/search": "Search", "/cases": "Cases",
          "/reports": "Reports", "/enrolment": "Add machines", "/groups": "Groups and policies",
          "/output": "Outputs", "/accounts": "Accounts", "/settings": "Settings", "/record": "Activity record"}
GROUPS = [("Watch", ["/overview", "/fleet", "/findings"]), ("Investigate", ["/search", "/cases", "/reports"]),
          ("Set up", ["/enrolment", "/groups", "/output"]),
          ("Administration", ["/accounts", "/settings", "/record"])]
OWN = ("/second-factor", "/password", "/glossary")   # the person's own, in the menu at their name


@pytest.fixture(params=fx.PARAMS, ids=fx.IDS)
def url(request, tmp_path):
    yield from fx.database(request.param, tmp_path)


def between(text, start, end):
    assert text.count(start) == 1, start
    return text.split(start, 1)[1].split(end, 1)[0]


def side(text):
    return between(text, '<nav class="side"', "</nav>")


def head(text):
    return between(text, '<header class="top">', "</header>")


def menu(text):
    return between(head(text), '<details class="person">', "</details>")


def about(text):
    """The words of "About this page": one part, closed, at the page's foot - the last thing in it."""
    part = between(text, '<details class="about-page">', "</details>")
    assert between(part, "<summary>", "</summary>") == words.ABOUT_PAGE
    assert text.split(part, 1)[1].startswith("</details>\n</main>")
    return part


def body(text):
    return between(text, '<main aria-labelledby="title">', '<details class="about-page">')


def listed(text):
    """The side list as it stands: (a group's heading, the places' addresses under it)."""
    return [(html.unescape(name), re.findall(r'<a href="([^"]*)"', rest)) for name, rest in re.findall(
        r'<section class="group">\s*<h2>([^<]*)</h2>(.*?)</section>', side(text), re.S)]


def strip(text):
    """The strip's items: (its words, its mark, the mark's title, where it leads)."""
    if '<nav class="strip"' not in text:
        return None
    found = ITEM.findall(between(text, '<nav class="strip"', "</nav>"))
    assert all(kinds.split()[0] == mark for _to, kinds, mark, _more, _said in found)
    return [(html.unescape(said), mark, (re.findall(r'title="([^"]*)"', more) or [None])[0], to)
            for to, _kinds, mark, more, said in found]


def counts(silent, active, alarms=0, broken=0):
    """D-8: the alarms among the newest alerts first; E-4: the broken records after the silent endpoints; B-1:
    none is said never to have reported. ADR-0029 M-3, O-9: each opens the list it counts."""
    return [(words.strip_alarms(alarms), "alarm", "ALARM", "/findings?show=alarms"),
            (words.strip_said("silent", silent), "unseen", "SILENT", "/fleet?show=silent"),
            (words.strip_said("break", broken), "unseen", "BREAK", "/fleet?show=broken"),
            (words.strip_said("active", active), "seen", "ACTIVE", "/fleet")]


def heard(s, tenant, name, at, beat=60):
    s.endpoint_heard(tenant, name, fx.ENGINE_VERSION, "p-1", [], at, beat=beat)


# --- A-1, A-2: the places' names and their groups ---

def test_the_places_stand_in_their_groups_and_each_page_s_head_is_its_place_s_plain_name(alpha):
    c = alpha["client"]
    for path, name in PLACES.items():
        page = c.get(path)   # no address changed
        assert page.status_code == 200 and HEADING.findall(page.text) == [name], path
        assert listed(page.text) == GROUPS, path
        found = re.findall(r'<a href="([^"]*)"( class="here" aria-current="page")?>([^<]*)</a>',
                           side(page.text))
        assert [(to, said) for to, _here, said in found] == [
            (to, PLACES[to]) for _group, places in GROUPS for to in places]
        assert [to for to, here, _said in found if here] == [path]
        for old in ("Fleet", "Findings", "Enrolment", "Record", "Output", "Groups"):
            assert ">%s<" % old not in side(page.text) and HEADING.findall(page.text) != [old], (path, old)
    settings = c.get("/settings").text   # and a page that leads to a place names it as the list does
    assert '<a href="/enrolment">Add machines</a>' in body(settings)
    assert ">Fleet" not in settings and ">Enrolment<" not in settings


def test_the_provider_s_three_places_are_a_group_of_their_own_for_an_operator_alone(url, clock, capsys):
    p = provider_installation(url, clock, capsys)
    try:
        ours = ("Provider", ["/provider", "/provider/reports", "/installation"])
        for path in ("/provider", "/provider/record", "/provider/reports", "/installation", "/glossary"):
            assert listed(p["op"].get(path).text) == [ours], path   # not entered: no customer's place
        form = form_of(p["op"].get("/provider"))
        tenant = p["store"].tenant_named("Alpha organisation")
        assert p["op"].post("/provider", data={"form": form, "act": "enter", "role": "auditor",
                                               "tenant": tenant, "reason": "a ticket"}).status_code == 303
        for path in ("/fleet", "/provider"):
            assert listed(p["op"].get(path).text) == GROUPS + [ours], path
        assert sign_in(p["admin"], "Alpha organisation", "alpha-admin").status_code == 303
        assert listed(p["admin"].get("/fleet").text) == GROUPS
    finally:
        p["store"].close()


# --- A-3: the person's menu ---

def test_the_person_s_menu_holds_their_own_places_and_signing_out_the_side_list_none(alpha):
    c = alpha["client"]
    heard(alpha["store"], alpha["tenant"], "alpha-endpoint.example", alpha["clock"]())
    for path in PAGES + OWN:
        text = c.get(path).text
        shown = menu(text)
        summary = between(shown, "<summary>", "</summary>")
        assert "alpha-admin" in summary and words.ROLES["administrator"] in summary, path
        assert re.findall(r'<a href="([^"]*)"[^>]*>([^<]*)</a>', shown) == [
            ("/password", "Password"), ("/second-factor", "Second factor"), ("/glossary", "Glossary")], path
        assert shown.count('<form method="post" action="/sign-out"') == 1 == text.count('action="/sign-out"')
        assert not [to for to in OWN + ("/sign-out",) if '"%s"' % to in side(text)], path
        assert '<details class="person">' in text   # closed until it is opened
    page = c.get("/fleet")
    assert c.post("/sign-out", data={"form": form_of(page)}).headers["location"] == "/sign-in"
    assert c.get("/fleet").headers["location"] == "/sign-in"


def test_an_operator_s_menu_offers_no_password_page_which_is_not_theirs_today(url, clock, capsys):
    p = provider_installation(url, clock, capsys)
    try:
        shown = menu(p["op"].get("/provider").text)
        assert '"/password"' not in shown and '"/second-factor"' in shown and '"/glossary"' in shown
        assert "op-one" in between(shown, "<summary>", "</summary>")
    finally:
        p["store"].close()


# --- A-4: the head, and the zone's sentence one step away ---

@needs.zones
def test_the_head_says_the_zone_as_a_short_mark_and_its_sentence_stands_in_about_this_page(alpha):
    s, tenant = alpha["store"], alpha["tenant"]
    heard(s, tenant, "alpha-endpoint.example", alpha["clock"]())
    s.tenant_time_set(tenant, "Asia/Muscat", 0, web.now(), ("alpha-admin", lambda before: "time set"))
    for path in PAGES + OWN + ("/output", "/cases", "/reports"):
        text = alpha["client"].get(path).text
        shown = head(text)
        assert '<span class="zone">Asia/Muscat +04:00</span>' in shown, path
        assert "Alpha organisation" in shown and '<span class="label">Server time</span> <time' in shown, path
        sentence = escaped(words.times_shown("Asia/Muscat", "+04:00"))
        assert sentence in about(text) and text.count(sentence) == 1, path


def test_a_zone_not_read_is_said_open_beneath_the_head_and_never_in_the_closed_part(alpha, monkeypatch):
    def unread(*given, **named):
        raise store.StoreError("the zone not read")
    monkeypatch.setattr(store.Store, "tenant_time", unread)
    text = alpha["client"].get("/record").text
    said = escaped(words.TIME_ZONE_UNREAD)
    assert text.count(said) == 1 and said not in about(text) and said in between(text, "</header>", "<main")
    assert '<span class="zone unseen">UTC +00:00</span>' in head(text)


# --- A-5: the strip; rules 4 and 11 ---

def test_every_page_of_a_customer_says_how_many_endpoints_are_silent_and_reporting(alpha):
    s, tenant, at = alpha["store"], alpha["tenant"], alpha["clock"]
    paths = [p for p in PAGES if not p.startswith(("/endpoint", "/timeline"))] + list(OWN) + [
        "/output", "/cases", "/reports", "/installation"]
    for path in paths:
        assert strip(alpha["client"].get(path).text) == counts(0, 0), path
    assert 'class="item seen nought"' in alpha["client"].get("/record").text   # a nought: no ground of its own
    heard(s, tenant, "a-steady.example", at(), beat=3600)
    heard(s, tenant, "b-steady.example", at(), beat=3600)
    heard(s, tenant, "alpha-endpoint.example", at(), beat=20)
    at.t += 3 * 20
    assert strip(alpha["client"].get("/record").text) == counts(0, 3)   # at the edge: not silent yet
    at.t += 1
    for path in list(PAGES) + paths:
        text = alpha["client"].get(path).text
        assert strip(text) == counts(1, 2), path
        assert text.index("</header>") < text.index('<nav class="strip"') < text.index("<main"), path
    assert [said for said, *_ in counts(1, 2)] == [
        "0 alarms among the newest alerts", "1 endpoint silent", "0 records broken", "2 endpoints reporting"]
    assert escaped(words.fleet_silent(1, 3)) in body(alpha["client"].get("/fleet").text)   # the same count


def test_the_store_holds_no_endpoint_it_never_heard_which_is_what_the_strip_says_of_them():
    """What the strip's silence of them rests on (ADR-0029 B-1: an item always nought says nothing), and the
    glossary's sentence: were the store ever to hold one, this fails and the strip must count it."""
    assert store.ENDPOINTS.c.heard.nullable is False
    assert web.state_of(None, 0, 0) == "never" and web.state_of(web.now(), 0, 1) == "silent"


def test_a_strip_not_read_is_said_on_the_page_and_once_in_the_journal_never_nought(alpha, monkeypatch, caplog):
    caplog.set_level(logging.INFO, logger="raqib2.server.web")
    heard(alpha["store"], alpha["tenant"], "a-steady.example", alpha["clock"]())

    def unread(self, tenant, at):
        raise store.StoreError("a detail of the store of " + tenant)
    monkeypatch.setattr(store.Store, "alarms", unread)
    for path in ("/record", "/accounts", "/findings"):
        page = alpha["client"].get(path)
        assert page.status_code == 200, path   # the page itself stands
        assert strip(page.text) == counts(0, 0)[:1] + [
            (words.STRIP_UNREAD, "unseen", None, "/fleet")], path   # D-8: the alarms are read apart, and stand
        assert "reporting" not in between(page.text, '<nav class="strip"', "</nav>"), path
        assert "a detail of the store" not in page.text, path
    lines = [r.getMessage() for r in caplog.records]
    assert lines.count(words.LOG_STRIP_UNREAD % "StoreError") == 1
    assert not [line for line in lines if alpha["tenant"] in line or "a detail" in line]


def test_each_customer_s_strip_is_read_for_that_customer_alone(url, clock, monkeypatch):
    s, code, application = made(url)
    try:
        a = client(application)
        assert first_run(a, code).status_code == 200
        assert sign_in(a, "Alpha organisation", "alpha-admin").status_code == 303
        one, two = s.tenant_named("Alpha organisation"), store.new_tenant_id()
        s.tenant_add(two, "Beta organisation", clock())
        add_account(s, two, "beta-admin", "administrator")
        b = client(application)
        assert sign_in(b, "Beta organisation", "beta-admin").status_code == 303
        for n in range(3):
            heard(s, one, "alpha-%d.example" % n, clock(), beat=20 if n else 3600)
        heard(s, two, "beta-0.example", clock(), beat=3600)
        clock.t += 61
        asked = []
        for cls in [k for k in (store.Store, store.Stores) if "alarms" in vars(k)]:
            method = vars(cls)["alarms"]
            monkeypatch.setattr(cls, "alarms", lambda self, tenant, at, _m=method: asked.append(tenant) or _m(
                self, tenant, at))
        for path in ("/fleet", "/record", "/glossary", "/accounts", "/second-factor"):
            del asked[:]
            assert strip(a.get(path).text) == counts(2, 1) and set(asked) == {one}, path
            del asked[:]
            assert strip(b.get(path).text) == counts(0, 1) and set(asked) == {two}, path
    finally:
        s.close()


def test_a_person_who_must_still_turn_a_second_factor_on_is_shown_no_strip_and_none_is_read(
        url, clock, monkeypatch):
    """ADR-0029 C-1: the guard's own words are "nothing else first"; the strip comes with the factor."""
    s, code, application = made(url)
    try:
        c = client(application)
        assert first_run(c, code).status_code == 200
        assert sign_in(c, "Alpha organisation", "alpha-admin").status_code == 303
        tenant = s.tenant_named("Alpha organisation")
        heard(s, tenant, "a-steady.example", clock(), beat=3600)
        shown = c.get("/second-factor").text
        assert strip(shown) == counts(0, 1)   # not required: a page of the customer's as any other
        s.tenant_factor(tenant, True, web.now(), ("alpha-admin", "a second factor required"))
        asked = []
        real = web.Console.strip
        monkeypatch.setattr(web.Console, "strip", lambda self, *given: asked.append(given) or real(
            self, *given))
        page = c.get("/second-factor")
        assert strip(page.text) is None and escaped(words.FACTOR_MUST) in page.text
        assert "a-steady.example" not in page.text and words.STRIP_UNREAD not in page.text
        begun = c.post("/second-factor", data={"form": form_of(page), "act": "begin", "mine": "not it"})
        assert strip(begun.text) is None and asked == []   # nor on the answer of an act there
        assert c.get("/record").headers["location"] == "/second-factor"
        answers, post = [], c.post
        monkeypatch.setattr(c, "post", lambda *given, **more: answers.append(post(*given, **more)) or (
            answers[-1]))
        turn_on(c, clock)
        assert strip(answers[0].text) is None and escaped(words.FACTOR_CONFIRMED) not in answers[0].text
        assert strip(answers[-1].text) == counts(0, 1)
        assert escaped(words.FACTOR_CONFIRMED) in answers[-1].text
        assert len(answers) == 2 and len(asked) == 1   # ADR-0028 F-2: in the very answer that says it is on
        for path in ("/second-factor", "/record"):
            assert strip(c.get(path).text) == counts(0, 1), path
    finally:
        s.close()


def test_the_provider_s_own_pages_show_no_strip_and_an_entered_customer_s_pages_its_own(url, clock, capsys):
    p = provider_installation(url, clock, capsys)
    s, op = p["store"], p["op"]
    try:
        tenant = s.tenant_named("Alpha organisation")
        heard(s, tenant, "a-steady.example", clock(), beat=3600)
        own_pages = ("/provider", "/provider/record", "/provider/reports", "/installation")
        for path in own_pages + ("/glossary", "/second-factor"):
            assert strip(op.get(path).text) is None, path
        form = form_of(op.get("/provider"))
        assert op.post("/provider", data={"form": form, "act": "enter", "role": "auditor", "tenant": tenant,
                                          "reason": "a ticket"}).status_code == 303
        for path in own_pages:
            assert strip(op.get(path).text) is None, path
        for path in ("/fleet", "/record", "/glossary"):
            assert strip(op.get(path).text) == counts(0, 1), path
    finally:
        s.close()


def test_the_alarms_of_the_frame_stand_above_the_head_as_before(alpha, monkeypatch):
    monkeypatch.setattr(web.Console, "own_findings", lambda self, seat: ["a finding of the installation"])
    text = alpha["client"].get("/record").text
    assert text.index("a finding of the installation") < text.index('<header class="top">')
    assert escaped(words.installation_findings(1)) in text.split('<header class="top">', 1)[0]


def test_each_form_of_each_page_goes_where_a_browser_sends_it_to_an_address_that_takes_it(alpha):
    """P15.6: the frame's own name for the place a page is reached from was the pages' name for the address of
    their forms (`here`), so an endpoint's two acts and each act on a group's page went to a list, which takes
    none of them. A form's address is read as a browser reads it, from the page it stands on."""
    s, tenant, c = alpha["store"], alpha["tenant"], alpha["client"]
    heard(s, tenant, "alpha-endpoint.example", alpha["clock"]())
    s.case_make(tenant, "A case", web.now(), "alpha-admin", lambda n: words.record_case_made(n, "A case"))
    own = ("/endpoint?name=alpha-endpoint.example", "/group?id=" + store.ALL, "/case?n=1")
    taken = {route.path for route in alpha["app"].console.routes() if "POST" in (route.methods or ())}
    seen = set()
    for path in PAGES + own + OWN + ("/search", "/cases", "/reports", "/overview", "/installation"):
        for to in re.findall(r'<form method="post" action="([^"]*)"', c.get(path).text):
            to = urllib.parse.urljoin("https://console.example" + path, html.unescape(to))
            assert urllib.parse.urlsplit(to).path in taken, (path, to)
            seen.add((path, to.replace("https://console.example", "")))
    for path in own[:2]:   # the two whose acts are of the one thing the page shows
        assert {to for one, to in seen if one == path} == {path, "/sign-out"}, path


# --- A-6: "About this page" ---

MOVED = {   # each page's fixed opening paragraphs, whole, as words.py holds them
    "/overview": ("OVERVIEW_INTRO", "OVERVIEW_ALARMS", "FLEET_INTRO", "POLICY_STATES_SAID", "PLACES_COUNTS_SAID",
                  "READ_NOT_RECORDED"),
    "/fleet": ("FLEET_INTRO", "POLICY_STATES_SAID", "PLACES_COUNTS_SAID"),
    "/findings": ("READ_NOT_RECORDED", "TECHNIQUES_SAID"),
    "/endpoint?name=alpha-endpoint.example": ("READ_NOT_RECORDED", "TECHNIQUES_SAID"),
    "/timeline?name=alpha-endpoint.example": ("TIMELINE_ON_THE_ENDPOINT", "TIMELINE_RECORD_ALONE",
                                              "TIMELINE_PERSON", "TECHNIQUES_SAID"),
    "/search": ("SEARCH_INTRO", "SEARCH_ONE_SOURCE", "TECHNIQUES_SAID"),
    "/cases": ("CASES_INTRO", "CASES_LIST_UNRECORDED", "CASE_BOUNDS"),
    "/case?n=1": ("CASE_READ", "CASE_CHOSEN", "CASE_BOUNDS"),
    "/reports": ("REPORTS_INTRO", "REPORT_OTHER_PAGES", "REPORTS_WHAT_NOT", "REPORTS_RECORDED", "REPORT_PERSON",
                 "REPORT_NOT_SENT"),
    "/enrolment": ("ENROLMENT_INTRO",), "/groups": ("GROUPS_INTRO",), "/accounts": ("ACCOUNTS_INTRO",),
    "/output": ("OUTPUT_INTRO", "OUTPUT_FROM_SERVER", "OUTPUT_NOT_MEASURED", "OUTPUT_TWICE", "OUTPUT_DOWN",
                "OUTPUT_KEY_SAID", "OUTPUT_RECORD_SAID"),
    "/settings": ("SETTINGS_INTRO",), "/record": ("RECORD_INTRO",), "/installation": ("INSTALLATION_INTRO",),
    "/second-factor": ("FACTOR_INTRO",), "/password": ("PASSWORD_INTRO",)}
AS_WELL = set()   # ADR-0029 AD-4: what an archive does not hold, a case's own sentence among it, stands there too
IN_SIGHT = {   # ADR-0029 C-2: what an act does, in sight: the words brought back, and the act they stand before
    "/password": ("PASSWORD_ENDS", '<form method="post" action="/password"'),
    "/installation": ("INSTALLATION_LOCKS", '<form method="post" action="/installation"'),
    "/output": ("OUTPUT_WHAT_LEAVES", '<form method="post" action="/output"')}


def test_each_page_s_fixed_opening_paragraphs_stand_word_for_word_in_about_this_page(alpha):
    s, tenant, c = alpha["store"], alpha["tenant"], alpha["client"]
    heard(s, tenant, "alpha-endpoint.example", alpha["clock"]())
    s.case_make(tenant, "A case", web.now(), "alpha-admin", lambda n: words.record_case_made(n, "A case"))
    for path, names in MOVED.items():
        text = c.get(path).text
        for name in names:
            said = escaped(getattr(words, name))
            assert said in about(text), (path, name)
            assert (said in body(text)) is ((path, name) in AS_WELL), (path, name)
    assert escaped(words.findings_intro(web.ALARM_KINDS)) in about(c.get("/findings").text)
    output = c.get("/output").text
    for said in list(words.OUTPUT_FORMS_SAID.values()) + list(words.OUTPUT_KINDS_SAID.values()):
        assert escaped(said) in about(output)


def test_what_an_act_does_stands_in_sight_before_its_act_and_not_in_the_closed_part(alpha, monkeypatch):
    """ADR-0029 C-2: the three sentences, word for word as the pages held them."""
    assert words.PASSWORD_INTRO + " " + words.PASSWORD_ENDS == (
        "Change your own password: give the one you have (and your code, where your second factor is on) and "
        "the new one twice. Every other session of your account is ended; this one is kept.")
    assert words.INSTALLATION_INTRO + " " + words.INSTALLATION_LOCKS == (
        "The installation's own settings: the console's certificate and its key, its address and its port, the "
        "proxy it stands behind, and what new machines are given to trust it by. Each can lock everybody out: "
        "each is judged before it is kept and tried before it takes force, and each has a way back that needs "
        "no page.")
    monkeypatch.setattr(alpha["app"].console, "state", str(alpha["tmp"]))   # the installation's acts are shown
    for path, (name, act_) in IN_SIGHT.items():
        text, said = alpha["client"].get(path).text, escaped(getattr(words, name))
        assert said in body(text) and said not in about(text), path
        if path != "/output":
            assert body(text).count(said) == 1 and body(text).index(said) < body(text).index(act_), path


def test_what_leaves_stands_in_sight_for_every_role_the_output_on_or_off_and_with_no_key(url, clock):
    """ADR-0029 C-2, AA-5: in the notice it had, whole and in sight, beneath the page's head and its links
    alone - before every act of the page and in no closed part; and in the form that turns it on, as before."""
    said = '<p class="notice alarm">%s</p>' % escaped(words.OUTPUT_WHAT_LEAVES)

    def in_sight(text):
        before = body(text).split(said, 1)[0]
        return re.findall(r'<section class="([a-z-]+)"', before) == ["at-once", "part"] and not re.search(
            r"<details|<form|<h2(?! id=\"leaves-head\")", before)
    s, tenant, application, c = test_output.console(url)
    try:
        for role in ("analyst", "auditor"):
            add_account(s, tenant, "alpha-" + role, role)
        readers = {"administrator": c}
        for role in ("analyst", "auditor"):
            readers[role] = client(application)
            assert sign_in(readers[role], "Alpha organisation", "alpha-" + role).status_code == 303
        for on in (False, True):
            if on:
                assert test_output.set_output(c, clock).status_code == 200 and s.output(tenant)["enabled"] == 1
            for role, reader in readers.items():
                text = reader.get("/output").text
                assert in_sight(text) and said not in about(text), (role, on)
                assert text.count(escaped(words.OUTPUT_WHAT_LEAVES)) == (2 if role == "administrator" else 1)
        monkey = web.app(s, factor_key=None)   # the server's key not given
        keyless = client(monkey)
        assert sign_in(keyless, "Alpha organisation", "alpha-auditor").status_code == 303
        text = keyless.get("/output").text
        assert in_sight(text) and escaped(words.OUTPUT_NO_KEY) in body(text)
    finally:
        s.close()


def test_what_a_page_says_of_the_customer_s_own_state_stays_in_its_body(alpha):
    s, tenant, c = alpha["store"], alpha["tenant"], alpha["client"]
    for path, said in (("/fleet", words.FLEET_EMPTY), ("/fleet", words.TIMER_NEVER),
                       ("/findings", words.server_findings_count(0, 0)), ("/findings", words.FINDINGS_NONE),
                       ("/record", words.record_whole(1, 2)), ("/accounts", words.REQUIRED_OFF),
                       ("/output", words.OUTPUT_NONE), ("/enrolment", words.TOKENS_NONE),
                       ("/cases", words.CASES_NONE), ("/second-factor", words.FACTOR_OFF),
                       ("/reports", "The zone UTC; a week begins on "),
                       ("/installation", words.INSTALLATION_WHOSE_ORGANISATION)):
        text = c.get(path).text
        assert escaped(said) in body(text) and escaped(said) not in about(text), (path, said)
    heard(s, tenant, "alpha-endpoint.example", alpha["clock"]())
    assert escaped(words.timeline_intro("alpha-endpoint.example")) in body(
        c.get("/timeline?name=alpha-endpoint.example").text)   # it names the endpoint


def test_the_provider_s_pages_move_theirs_too_and_keep_their_links_at_hand(url, clock, capsys):
    p = provider_installation(url, clock, capsys)
    try:
        for path, names in (("/provider", ("PROVIDER_INTRO",)), ("/provider/record", ("RECORD_INTRO",)),
                            ("/provider/reports", ("PROVIDER_REPORT_INTRO", "PROVIDER_REPORT_SAID",
                                                   "PROVIDER_READ_APART", "REPORT_NOT_SENT")),
                            ("/installation", ("INSTALLATION_INTRO",))):
            text = p["op"].get(path).text
            for said in [escaped(getattr(words, name)) for name in names]:
                assert said in about(text) and said not in body(text), path
        assert '<a href="/provider/record">' in body(p["op"].get("/provider").text)
    finally:
        p["store"].close()


# --- A-8: the glossary ---

# each state's sentence and the words of the pages it is taken from
TAKEN = {"active": ("heard within three of its own beats", words.fleet_heard(1)),
         "silent": ("not heard for more than three of its own beats", words.FLEET_INTRO),
         "never": ("never heard it", words.MEANINGS["never"]),   # B-1: its own, no longer the empty list's
         "break": ("does not follow the last line held of its run", words.BREAKS["names"]),
         "whole": ("their link to the entry before them, is whole", words.record_whole(1, 2)),
         "alarm": ("carry an alarm - the engine's findings and holes in its capture alike",
                   words.findings_intro(())),
         "held": ("the word of its group's policy", words.POLICY_STATES_SAID),
         "behind": ("another word", words.POLICY_STATES_SAID),
         "refused": ("its engine refused its group's policy and holds the one before",
                     words.POLICY_STATES_SAID),
         "not_policy": ("it says that the rules in force are not its policy's, whatever word it holds",
                        words.POLICY_STATES_SAID),   # ADR-0029 AR-2
         "none": ("its agent says nothing of policies", words.POLICY_STATES_SAID),
         "lost": ("Its group is not one this console keeps: it is given no policy, and no group's policy is "
                  "taken for it.", words.POLICY_LOST),
         "unwatched": ("a protected place not watched - said NOT protected, or not said watched",
                       words.fleet_unwatched(1, 1)),   # ADR-0029 M-6
         "unsaid": (words.PLACES_NOT_SAID, words.PLACES_NOT_SAID)}
OF_A_PLACE = {   # ADR-0029 U-6: the three words of one protected place: its exact word, and what is said of it
    "Watched": ("watched", "nothing is prevented"),
    "Not protected": ("unprotected", "is not protected, and why"),
    "Not watched there": ("unwatched", "its group's policy names this place for its system")}


def test_the_glossary_gives_each_plain_word_its_exact_one_and_a_sentence_taken_from_the_pages(alpha):
    page = alpha["client"].get("/glossary")
    assert page.status_code == 200 and HEADING.findall(page.text) == ["Glossary"]
    found = re.findall(r'<tr><th scope="row">(?:<span class="mark [a-z]+" aria-hidden="true"></span> )?([^<]*)'
                       r'</th><td>([^<]*)</td><td>([^<]*)</td></tr>', page.text)
    rows = {html.unescape(plain): (html.unescape(exact), html.unescape(meaning)) for plain, exact, meaning in found}
    ruled = {"active": "Reporting", "silent": "Silent", "never": "Never reported", "break": "Record broken",
             "whole": "Record intact", "alarm": "Alarm", "held": "Up to date", "behind": "Out of date",
             "refused": "Policy refused", "none": "No policy", "lost": "Group missing",   # A-9
             "unwatched": "Places not watched", "unsaid": "Not said",   # M-6
             "not_policy": "Rules not the policy's"}   # AR-2
    assert words.PLAIN == ruled and set(TAKEN) == set(ruled)
    for key, plain in ruled.items():
        exact, meaning = rows.pop(plain)
        said, held = TAKEN[key]
        assert exact == words.STATES[key] and said in held, key
        assert said.replace("carry an", "carries an").lower() in meaning.lower(), key
    assert set(OF_A_PLACE) == set(words.PLACE_PLAIN.values())
    for plain, (key, said) in OF_A_PLACE.items():
        exact, meaning = rows.pop(plain)
        assert exact == words.STATES[key] and words.PLACE_PLAIN[key] == plain and said in meaning.lower(), key
    renamed = {"Endpoints": ("Fleet", words.FLEET_INTRO),
               "Alerts": ("Findings", words.findings_intro(web.ALARM_KINDS)),
               "Add machines": ("Enrolment", words.ENROLMENT_INTRO),
               "Groups and policies": ("Groups", words.GROUPS_INTRO),
               "Outputs": ("Output; Output to Splunk", words.OUTPUT_INTRO),
               "Activity record": ("Record", words.RECORD_INTRO)}   # A-1
    assert set(rows) == set(renamed)
    for plain, (exact, held) in renamed.items():
        assert rows[plain][0] == exact and rows[plain][1] in held and len(rows[plain][1]) > 40, plain


def test_the_glossary_is_any_signed_in_person_s_and_reads_no_store_itself(url, clock, capsys):
    with open(WEB_PY, encoding="ascii") as handle:
        tree = ast.parse(handle.read())
    made_by = [n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == "glossary"]
    assert len(made_by) == 1 and "store" not in ast.unparse(made_by[0].body[1:])   # past its own words
    p = provider_installation(url, clock, capsys)
    s = p["store"]
    try:
        assert client(p["app"]).get("/glossary").headers["location"] == "/sign-in"
        assert p["op"].get("/glossary").status_code == 200   # an operator entered nowhere
        tenant = s.tenant_named("Alpha organisation")
        for role in ("analyst", "auditor"):
            add_account(s, tenant, "alpha-" + role, role)
            c = client(p["app"])
            assert sign_in(c, "Alpha organisation", "alpha-" + role).status_code == 303
            assert c.get("/glossary").status_code == 200, role
            assert c.post("/glossary", data={}).status_code == 405, role
        s.tenant_factor(tenant, True, web.now(), ("alpha-admin", "a second factor required"))
        assert c.get("/glossary").headers["location"] == "/second-factor"   # required and not on: nothing first
    finally:
        s.close()


# --- A-7: the named colours, the marks, the narrow layout ---

def css():
    with open(STYLESHEET, encoding="ascii") as handle:
        return handle.read()


def named(block):
    return dict(re.findall(r"--([a-z-]+): (#[0-9a-f]{6});", block))


def contrast(one, other):
    """WCAG 2's ratio of two colours, by its own formula."""
    def light(colour):
        parts = [int(colour[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        r, g, b = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in parts]
        return 0.2126 * r + 0.7152 * g + 0.0722 * b
    low, high = sorted((light(one), light(other)))
    return (high + 0.05) / (low + 0.05)


def test_the_colours_are_named_once_as_ruled_and_every_word_holds_its_contrast_in_both_sets():
    text = css()
    first, dark = [m.group(1) for m in re.finditer(r":root \{(.*?)\}", text, re.S)]
    light_set, dark_set = named(first), named(dark)
    ruled = {"ground": "#f3f4f1", "surface": "#ffffff", "ink": "#17211e", "quiet": "#5b6864", "line": "#d9ddd8",
             "seen": "#0b6e5b", "unseen": "#8a5a00", "alarm": "#b3261e"}
    assert {k: light_set[k] for k in ruled} == ruled and set(dark_set) == set(light_set)
    rest = text.replace(first, "").replace(dark, "")
    assert not re.search(r"#[0-9a-fA-F]{3,8}\b(?=[;, )])", rest) and "rgb" not in rest   # elsewhere by its name
    assert set(re.findall(r"var\(--([a-z-]+)\)", rest)) <= set(re.findall(r"--([a-z-]+):", first))
    for colours in (light_set, dark_set):
        for behind in ("ground", "surface", "rail"):
            for word in ("ink", "quiet", "seen", "unseen", "alarm"):
                assert contrast(colours[word], colours[behind]) >= 4.5, (word, behind)
        for mark in ("seen", "unseen", "alarm"):
            assert contrast(colours[mark], colours[mark + "-ground"]) >= 4.5, mark
            assert contrast(colours["ink"], colours[mark + "-ground"]) >= 4.5, mark
        assert contrast(colours["on-accent"], colours["seen"]) >= 4.5
        assert contrast(colours["edge"], colours["surface"]) >= 3   # a field's own edge


def test_the_three_marks_are_of_three_shapes_by_the_stylesheet_alone_and_always_beside_a_word(alpha):
    text = css()
    rules = {}
    for chosen, rule in re.findall(r"([^{}]*)\{([^{}]*)\}", re.sub(r"/\*.*?\*/", "", text, flags=re.S)):
        for one in chosen.split(","):
            rules.setdefault(one.strip(), []).append(rule)
    seen, unseen, alarm = (" ".join(rules[".mark." + m]) for m in ("seen", "unseen", "alarm"))
    assert "border-radius: 50%" in seen and "gradient" not in seen and "clip-path" not in seen
    assert "border-radius: 50%" in unseen and "var(--unseen) 50%, transparent 50%" in unseen
    assert "clip-path: polygon" in alarm and "border-radius" not in alarm
    for state, mark in words.MARKS.items():   # a state's own word wears the mark the glossary gives it
        drawn = words.DRAWN_AS.get(state, state)   # AR-2: as a state of the same mark, where it has no class
        assert set(rules[".mark." + mark]) <= set(rules[".state-%s:before" % drawn]), state
    assert words.DRAWN_AS == {"not_policy": "alarm"}
    heard(alpha["store"], alpha["tenant"], "a-steady.example", alpha["clock"]())
    for path in PAGES[:4] + ("/glossary",):
        for after in re.findall(r'<span class="mark [^>]*></span>([^<]*)<', alpha["client"].get(path).text):
            assert re.search(r"[A-Za-z]{4}", after), path


def test_the_stylesheet_shows_the_focus_stands_the_list_above_when_narrow_and_writes_no_label_in_capitals():
    text = css()
    assert "text-transform" not in text and "font-variant-numeric: tabular-nums" in text
    focus = text.split("a:focus-visible", 1)[1].split("}", 1)[0]
    assert "summary:focus-visible" in focus and "outline: 2px solid var(--seen)" in focus
    narrow = text.split("@media (max-width: 799px)", 1)[1]
    assert ".frame { grid-template-columns: minmax(0, 1fr);" in narrow and "position: static" in narrow


def test_on_paper_the_signed_in_name_stands_and_about_this_page_is_open():
    """ADR-0029 C-3, by the stylesheet's own words; the paper itself is read by no test."""
    text = css()
    assert text.count("@media print") == 1
    paper = text.split("@media print", 1)[1]
    hidden = [one.strip() for chosen in re.findall(r"([^{}]*)\{ display: none; \}", paper)
              for one in chosen.split(",")]
    assert hidden == [".side", ".menu", ".out"]   # the places and the acts: never the name, nor the closed part
    opened = re.search(r"\.about-page::details-content \{([^}]*)\}", paper).group(1)
    assert "content-visibility: visible" in opened and "display: block" in opened
    assert "::details-content" not in text.split("@media print", 1)[0]   # on a screen it is closed


def test_the_pages_before_a_session_and_a_refusal_wear_the_same_stylesheet_and_no_frame(alpha):
    c = client(alpha["app"])
    for path in ("/sign-in", "/sign-in/local", "/first-run", "/no-such-page"):
        text = c.get(path).text
        assert '<link rel="stylesheet" href="/static/console.css">' in text, path
        assert '<body class="door">' in text, path
        assert 'class="side"' not in text and 'class="strip"' not in text and "about-page" not in text, path
        assert not TAG.sub("", text).count("Glossary"), path
