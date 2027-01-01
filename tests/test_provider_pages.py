"""ADR-0029 Amendment AG (P15.10): the provider's page, the provider's report, Your password and Second factor in the
one shape of the pages before them (AG-1), and nothing that any of them does changed (AG-6). The provider's page: a
head that counts what its read of today gives and no more (AG-2, rule 4); the customers a list, each customer's acts
closed parts beneath its own row, open on the answer that refused that customer's act and on no other (rule 11); no
form with a field inside a table; then the rest in the order of AG-3. Second factor: its alarm in sight, its key and
the key's confirmation in the order a person does them, and turning it off last. On SQLite and on each database that
RAQIB2_TEST_DATABASES names. How the pages look is judged by no test."""

import html
import os
import re
import urllib.parse

import jinja2.meta
import jinja2.nodes
import pytest

import server_fixtures as fx
import sso_stand as stand
from raqib2.server import store, web, words
from test_administration_pages import Closed, at_once, glance, rows_of, section, sections
from test_console_frame import about, body, css
from test_endpoint_page import alpha, url  # noqa: F401
from test_overview import VERDICT, said
from test_refused_page import bare
from test_server_provider import act, code_now, provider_installation, turn_on
from test_server_web import PASSWORD, client, clock, escaped, fast_digests, form_of, sign_in  # noqa: F401
from test_sso_console import installation as signed_on, lifted, person, signed as by_provider  # noqa: F401

YOU = ["mine", "code"]
HEADS = ["Customers", "Add a customer", "The provider's operators", "New operators' codes", "Change an operator"]
ID = "[0-9a-f]{32}"


def customers(text):
    """The customers' parts of the page: {its name: its part}, in their order."""
    found = re.findall(r'<li class="customer">\n.*?\n</li>', section(text, "customers"), re.S)
    return {html.unescape(re.search(r"<h3 [^>]*>([^<]*)</h3>", part).group(1)): part for part in found}


def acts(part):
    """The closed parts of acts: [(its mark, a customer's id left out; whether it is open; its summary; its fields)]."""
    return [(re.sub("-" + ID, "", mark), bool(open_), html.unescape(summary), re.findall(
        r'<(?:input|select)(?! type="hidden")[^>]*? name="([a-z_]+)"', text)) for mark, open_, summary, text in (
            re.findall(r'<details class="opens" id="act-([a-z_0-9-]+)"( open)?>\n<summary[^>]*>([^<]*)</summary>'
                       r'(.*?)</details>', part, re.S))]


def held(text):
    """What every page of these holds, whatever its state."""
    assert Closed(text).found == [], "an alarm in a closed part"
    assert not VERDICT.search(said(text.split("<body>")[1])) and "<script" not in text and " style=" not in text
    for table in re.findall(r"<table.*?</table>", body(text), re.S):   # AG-7
        for form in re.findall(r"<form.*?</form>", table, re.S):
            assert set(re.findall(r'<(?:input|select|textarea)[^>]*? type="([a-z]+)"', form)) == {"hidden"}, form
            assert form.count("<input") == form.count('type="hidden"') and "<select" not in form, form
        if table.startswith('<table class="events report"'):   # the report beneath its form, as it was
            continue
        assert re.match(r'<table class="fleet own [a-z-]+" aria-labelledby="', table), table[:90]
        heads = [html.unescape(h) for h in re.findall(r"<th [^>]*>([^<]*)</th>", table)]
        for row in table.split("<tbody>")[1].split("</tr>")[:-1]:
            assert [html.unescape(h) for h in re.findall(r'<td data-label="([^"]*)"', row)] == heads
    ids = re.findall(r' id="([^"]*)"', text)
    assert len(ids) == len(set(ids)), "a mark that stands twice"
    return text


@pytest.fixture
def provided(url, clock, capsys):  # noqa: F811
    """An installation with a provider and three customers: Alpha, whose first administrator was made; Beta, whose
    code is open, with a silent endpoint and a gap said; and Gamma, whose code was withdrawn."""
    p = provider_installation(url, clock, capsys)
    s = p["store"]
    for name in ("beta", "gamma"):
        s.customer_add(store.new_tenant_id(), name.capitalize() + " organisation", name, clock(),
                       store.digest_of("a code of " + name), web.written(clock.t + 7 * 24 * 3600))
        p[name] = s.tenant_signing(name)
    p["alpha"] = s.tenant_named("Alpha organisation")
    s.customer_code_withdraw(p["gamma"], clock(), ("op-one@provider", "a code withdrawn"))
    s.endpoint_heard(p["beta"], "beta-endpoint.example", fx.ENGINE_VERSION, "none", [], web.written(
        clock.t - 7200), beat=60)
    s.gap_add(p["beta"], "beta-endpoint.example", "a gap of Beta's own", web.written(clock.t - 7200))
    yield p
    s.close()


def post(p, at, right=False, **sent):
    """An act asked of the page, its password not the operator's or (right) all that it asks."""
    mine = {"mine": PASSWORD, "code": code_now(p["key"])} if right else {"mine": "not the password", "code": "000000"}
    got = p["op"].post("/provider", data=dict(sent, form=form_of(p["op"].get("/provider")), **mine))
    at.t += web.STEP
    return got


# --- AG-2, AG-3: the provider's page ---

def test_the_page_opens_on_its_counts_and_its_sections_stand_in_their_order(provided, clock):  # noqa: F811
    p = provided
    post(p, clock, True, act="operator")
    text = held(p["op"].get("/provider").text)
    assert body(text).lstrip().startswith('<section class="at-once"')
    assert glance(text) == {"Customers": "3", "Holding an alarm": "1", "With a silent endpoint": "1"}
    assert [head.replace("&#39;", "'") for _key, head in sections(text)] == HEADS
    assert list(customers(text)) == ["Alpha organisation", "Beta organisation", "Gamma organisation"]
    search = re.search(r'<form method="get" action="/provider" class="search">.*?</form>', text, re.S)
    assert re.findall(r' name="([a-z]+)"', search.group(0)) == ["q"]
    assert search.start() < text.index('<ul class="customer-list">')
    assert '<a href="/provider/record">' in at_once(text) and '<a href="/installation">' in at_once(text)
    for key, wanted in (("add", [("customer", False, "Add a customer", ["name", "suffix"] + YOU)]), ("operators", []),
                        ("codes", [("operator", False, "Make a code for a new operator", YOU)]),
                        ("change", [("reset", False, "Reset another operator's second factor", ["name"] + YOU),
                                    ("remove", False, "Remove another operator", ["name"] + YOU)])):
        assert acts(section(text, key)) == wanted, key
    change = section(text, "change")
    assert change.index('id="act-reset"') < change.index('<div class="acts listed apart">') < change.index(
        'id="act-remove"')
    assert 'class="fleet own operators"' in section(text, "operators")
    codes = section(text, "codes")
    assert codes.index('class="fleet own operator-codes"') < codes.index('value="operator-withdraw"') < codes.index(
        'id="act-operator"')


def test_a_customer_s_row_says_what_it_said_and_its_acts_are_closed_parts_beneath_it(provided):
    p = provided
    private = [("private", False, "Output to a private network's address: not allowed", ["allowed"] + YOU),
               ("sso_private", False, "Its sign-in provider at a private network's address: not allowed",
                ["allowed"] + YOU)]
    enter = [("enter", False, "Enter as administrator", ["reason"] + YOU)]
    code = [("code", False, "Make another code", YOU)]
    held_, parts = s_alarms(p), customers(held(p["op"].get("/provider").text))
    for name, key, row, wanted in (
            ("Alpha organisation", "alpha", ["alpha-organisation", "0", "0", held_["alpha"], "taken"], enter + private),
            ("Beta organisation", "beta", ["beta", "1", "Silent 1", held_["beta"], "open Withdraw"],
             enter + code + private),
            ("Gamma organisation", "gamma", ["gamma", "0", "0", held_["gamma"], "withdrawn"], enter + code + private)):
        part = parts[name]
        above, beneath = part.split('<div class="acts">')
        found = re.findall(r"<div><dt[^>]*>(.*?)</dt><dd>(.*?)</dd></div>", above, re.S)
        assert [said(dt) for dt, _dd in found] == ["Suffix", "Endpoints", "Silent", "Alarms held",
                                                   "First administrator's code"]
        assert [said(dd) for _dt, dd in found] == row, name
        assert acts(beneath) == wanted and acts(above) == [], name
        fields = re.findall(r"<(?:input|select|textarea)[^>]*>", above)   # a button alone: nothing is typed in the row
        assert fields and all('type="hidden"' in field for field in fields)
        assert re.findall(r'name="act" value="([a-z]+)"', above) == (
            ["enter", "withdraw"] if key == "beta" else ["enter"])
        assert 'name="role" value="auditor"' in above and 'name="role" value="administrator"' in beneath


def s_alarms(p):
    return {key: words.customer_alarms(*(p["store"].open_alarms(p[key])[k] for k in ("events", "findings")))
            for key in ("alpha", "beta", "gamma")}


def test_a_permission_allowed_is_said_in_sight_of_its_customer_alone(provided, clock):  # noqa: F811
    p = provided
    assert post(p, clock, True, act="private", tenant=p["beta"], allowed="on").status_code == 200
    parts = customers(held(p["op"].get("/provider").text))
    shown = {name: [summary.rsplit(": ", 1)[1] for act_, _open, summary, _fields in acts(part) if "private" in act_]
             for name, part in parts.items()}
    assert shown == {"Alpha organisation": ["not allowed"] * 2, "Beta organisation": ["allowed", "not allowed"],
                     "Gamma organisation": ["not allowed"] * 2}


def test_a_customer_s_part_holds_that_customer_s_values_alone(provided):
    """Rule 11: no name, suffix or id of one customer in another's part, and no mark that two of them share."""
    p = provided
    parts = customers(held(p["op"].get("/provider").text))
    for name, key in (("Alpha organisation", "alpha"), ("Beta organisation", "beta"), ("Gamma organisation", "gamma")):
        part = parts[name]
        assert set(re.findall(ID, part)) == {p[key]}, name   # the value against forged posts is of another form
        assert set(re.findall(r'name="tenant" value="([^"]*)"', part)) == {p[key]}
        assert part.count("<form") == part.count('name="tenant"')
        words_ = re.sub(r'name="form" value="[^"]*"', "", part).lower()   # a value drawn at random may spell anything
        for other in {"alpha", "beta", "gamma"} - {name.split()[0].lower()}:
            assert other not in words_, (name, other)


@pytest.mark.parametrize("asked", ["enter", "code", "private", "sso_private"])
def test_a_refused_act_of_one_customer_opens_its_part_alone_with_the_refusal_at_the_head(
        provided, clock, asked):  # noqa: F811
    p, typed = provided, "typed by a person"
    sent = {"enter": {"role": "administrator", "reason": typed}, "code": {}}.get(asked, {"allowed": "on"})
    before = p["op"].get("/provider").text
    got = post(p, clock, act=asked, tenant=p["beta"], **sent)
    text = held(got.text)
    assert got.status_code == 403
    wanted = words.ENTER_REFUSED if asked == "enter" else words.OWN_PASSWORD_WRONG
    assert body(text).lstrip().startswith('<p class="notice alarm answer" role="status">%s</p>' % escaped(wanted))
    open_ = {name: [act_ for act_, is_open, _summary, _fields in acts(part) if is_open]
             for name, part in customers(text).items()}
    assert open_ == {"Alpha organisation": [], "Beta organisation": [asked], "Gamma organisation": []}
    assert body(text).count("<details class=\"opens\"") - 1 == len(re.findall(
        r'<details class="opens" id="[^"]*">', body(text)))   # nor any other part of the page
    assert typed not in text and "not the password" not in text and "000000" not in text
    assert bare(text) == bare(before)   # the permission asked is not shown as if it were set


@pytest.mark.parametrize("asked,sent", [
    ("customer", {"name": "Delta", "suffix": "delta"}), ("operator", {}), ("reset", {"name": "op-two"}),
    ("remove", {"name": "op-two"})])
def test_a_refused_act_of_the_provider_s_own_opens_its_part_and_no_customer_s(
        provided, clock, asked, sent):  # noqa: F811
    p = provided
    refused = held(post(p, clock, act=asked, tenant=p["beta"], **sent).text)   # a customer named beside it opens none
    assert [act_ for act_, is_open, *_rest in acts(refused) if is_open] == [asked]
    assert "op-two" not in refused and "Delta" not in refused
    done = post(p, clock, True, act="private", tenant=p["beta"])
    assert done.status_code == 200 and not any(is_open for _act, is_open, *_rest in acts(held(done.text)))


def test_an_auditor_s_entry_refused_opens_nothing_a_busy_customer_s_act_its_own_part_and_one_gone_has_none(
        provided, clock, monkeypatch):  # noqa: F811
    p = provided
    with monkeypatch.context() as other:
        other.setattr(store.Stores, "operator_enter_one", lambda self, *given, **named: False)
        got = post(p, clock, act="enter", role="auditor", tenant=p["beta"])
    assert got.status_code == 409 and escaped(words.ENTER_MOVED) in got.text
    assert not any(is_open for _act, is_open, *_rest in acts(held(got.text)))
    whole = type(p["store"]).tenant

    def busy(self, tenant):   # its store takes no read as the act begins, and is read again as the page is made
        if tenant == p["beta"]:
            raise store.Busy("its store is busy")
        return whole(self, tenant)
    with monkeypatch.context() as other:
        other.setattr(type(p["store"]), "tenant", busy)
        got = post(p, clock, True, act="private", tenant=p["beta"], allowed="on")
    assert got.status_code == 503 and escaped(words.CUSTOMER_BUSY) in got.text
    assert [name for name, part in customers(held(got.text)).items() if 'id="act-private-%s" open' % p["beta"] in part
            ] == ["Beta organisation"]
    p["store"].detach(p["beta"], clock())
    got = post(p, clock, act="private", tenant=p["beta"], allowed="on")
    text = held(got.text)
    assert got.status_code == 409 and escaped(words.CUSTOMER_REMOVED) in text
    part = customers(text)["Beta organisation"]
    assert "detached since" in part and "<form" not in part and "<details" not in part
    assert not any(is_open for _act, is_open, *_rest in acts(text))


def test_a_customer_not_read_is_in_no_count_and_its_row_says_why_in_sight(provided, clock, monkeypatch):  # noqa: F811
    """Rule 4: never a nought, and the head says how many were not read."""
    p, whole = provided, store.Store.open_alarms

    def open_alarms(self, tenant):
        if tenant == p["beta"]:
            raise store.StoreError("its store gives nothing")
        return whole(self, tenant)
    monkeypatch.setattr(store.Store, "open_alarms", open_alarms)
    text = held(p["op"].get("/provider").text)
    assert glance(text) == {"Customers": "3", "Holding an alarm": "0 of the 2 read",
                            "With a silent endpoint": "0 of the 2 read", "Not read": "1, and its row says why"}
    part = customers(text)["Beta organisation"]
    assert "<strong>%s</strong>" % escaped(words.REPORT_CUSTOMER_UNREAD) in part
    assert "<form" not in part and "<details" not in part and words.ENDPOINTS not in part
    got = post(p, clock, act="private", tenant=p["beta"], allowed="on")   # refused, and its row still says why
    assert got.status_code == 403 and not any(is_open for _act, is_open, *_rest in acts(held(got.text)))


def test_the_counts_of_a_page_that_may_not_hold_every_customer_say_so(provided, monkeypatch):
    op, part = provided["op"], " on this page, which may not hold them all"
    found = glance(held(op.get("/provider?q=beta").text))
    assert found == {"Customers": "1" + part, "Holding an alarm": "1" + part, "With a silent endpoint": "1" + part}
    none = held(op.get("/provider?q=nothing-held").text)
    assert glance(none)["Customers"] == "0" + part and words.CUSTOMERS_NONE in section(none, "customers")
    monkeypatch.setattr(web, "PROVIDER_PAGE", 2)
    first = op.get("/provider").text
    assert glance(held(first))["Customers"] == "2" + part
    (onward,) = re.findall(r'<p class="pager"><a href="(/provider\?after=[^"]*)">', first)
    assert glance(held(op.get(html.unescape(onward)).text))["Customers"] == "1" + part
    assert words.customers_among(1, 2, 3, False) == "1 of the 2 read" + part


def test_each_alarm_the_page_holds_stands_in_its_head_or_its_section_and_a_code_made_once_above_all(
        provided, clock, monkeypatch):  # noqa: F811
    p = provided
    monkeypatch.setattr(store.Stores, "owed", lambda self, limit=1: [1, 2])
    monkeypatch.setattr(store.Stores, "installation_findings", lambda self, **given: [
        {"tenant": p["beta"], "why": "its store does not open", "first": clock(), "last": clock(),
         "kind": "store not served"}])

    def unread(self, limit=1):
        raise store.StoreError("not read")
    monkeypatch.setattr(store.Stores, "destroyed_rows", unread)
    got = post(p, clock, True, act="operator")
    text = held(got.text)
    assert escaped(words.owed_lines(2)) in at_once(text) and "1 finding(s) of the installation" in at_once(text)
    assert at_once(text).count('<div class="notice alarm"') == 2
    assert '<p class="notice alarm" role="alert">%s</p>' % words.DESTROYED_UNREAD in section(text, "customers")
    (code,) = re.findall(r'<code class="made">([^<]*)</code>', text)
    before = text.split(code)[0]
    assert before.index(escaped(words.OPERATOR_CODE_MADE)) < before.index('<code class="made">')
    assert 'class="at-once"' not in before and "<details" not in body(text).split(code)[0]
    assert text.count(code) == 1 and code not in p["op"].get("/provider").text


def test_the_page_read_writes_nothing(provided):
    p, s = provided, provided["store"]

    def lines():
        return s.installation_record(newest=True), [s.record(p[key]) for key in ("alpha", "beta", "gamma")]
    before = lines()
    for path in ("/provider", "/provider?q=beta", "/provider?after=Alpha%20organisation", "/provider?codes=1",
                 "/provider/reports", "/second-factor"):
        assert p["op"].get(path).status_code == 200, path
    assert lines() == before


# --- S-1, AB-1: the names a page gives its template ---

def test_no_name_a_page_of_these_gives_its_template_is_one_the_frame_reads_or_sets(
        provided, clock, monkeypatch):  # noqa: F811
    p, given, page = provided, {}, web.Console.page

    def seen(self, name, seat, place, status=200, **values):
        given.setdefault(name, set()).update(values)
        return page(self, name, seat, place, status, **values)
    monkeypatch.setattr(web.Console, "page", seen)
    for c, path in ((p["op"], "/provider"), (p["op"], "/provider/reports"), (p["op"], "/second-factor"),
                    (p["admin"], "/second-factor")):
        c.get(path)
    assert web.Console.page is seen and {"provider.html", "provider_reports.html", "second_factor.html"} <= set(given)
    assert {"sections", "refused_act", "refused_of", "tally", "whole"} <= given["provider.html"]
    folder = os.path.join(os.path.dirname(web.__file__), "templates")
    frame = set()
    for name in ("base.html", "parts.html"):
        with open(os.path.join(folder, name), encoding="utf-8") as f:
            tree = p["app"].console.pages.parse(f.read())
        frame |= jinja2.meta.find_undeclared_variables(tree)
        frame |= {n.name for one in tree.find_all(jinja2.nodes.Assign) for n in one.find_all(jinja2.nodes.Name)
                  if n.ctx == "store"}
    assert {"unopened", "message", "zone", "reached"} <= frame
    for name, values in given.items():
        assert values & frame <= {"message", "tone"} | ({"must"} & values), (name, values & frame)
    for name in given:
        with open(os.path.join(folder, name), encoding="utf-8") as f:
            assert "with context" not in f.read(), name


# --- AG-4: the provider's report ---

def test_the_provider_s_report_says_its_zone_and_shows_its_form_and_sets_the_time_in_a_closed_part(
        provided, clock):  # noqa: F811
    op = provided["op"]
    text = held(op.get("/provider/reports").text)
    assert body(text).lstrip().startswith('<section class="at-once"')
    assert glance(text) == {
        "Its days are cut by": "The zone UTC; a week begins on Monday; as none was given (UTC and Monday)."}
    (form,) = re.findall(r'<form method="get" action="/provider/reports" class="span">.*?</form>', text, re.S)
    assert re.findall(r'name="([a-z]+)"', form) == ["span", "on", "first", "last"]
    assert "<details" not in text.split(form)[0].split("<main")[1]
    assert acts(text.split(form)[1]) == [("time", False, "Set the provider's own time", ["zone", "week"])]
    shown = held(op.get("/provider/reports?span=day&on=2026-11-28").text)
    assert shown.index('class="span"') < shown.index('id="act-time"') < shown.index(
        '<section class="part" id="across-customers"') < shown.index('action="/provider/reports/file"') < (
            shown.index('<table class="events report"'))
    got = op.post("/provider/reports", data={"form": form_of(op.get("/provider/reports")), "act": "time",
                                             "zone": "No/Such zone typed", "week": "friday"})
    refused = held(got.text)
    assert got.status_code == 400 and acts(refused)[0][:2] == ("time", True) and "No/Such" not in refused
    done = op.post("/provider/reports", data={"form": form_of(op.get("/provider/reports")), "act": "time",
                                              "zone": "UTC", "week": "friday"})
    assert done.status_code == 200 and acts(held(done.text))[0][:2] == ("time", False)
    assert "a week begins on Friday; set at " in glance(done.text)["Its days are cut by"]


# --- AG-5: a person's own pages ---

def test_the_second_factor_s_alarm_is_in_sight_its_key_before_its_confirmation_and_turning_it_off_last(
        alpha):  # noqa: F811
    s, tenant, at = alpha["store"], alpha["tenant"], alpha["clock"]
    c = client(web.app(s, factor_key=b"0" * 43 + b"="))
    assert act_signed(c) == 303
    parts = lambda text: re.findall(r'<section class="(part[a-z ]*)" id="([a-z]+)"', text)   # noqa: E731
    alarm = '<p class="notice alarm">%s</p>' % escaped(words.FACTOR_MUST)
    text = held(c.get("/second-factor").text)   # off, and not required
    assert alarm not in text and words.FACTOR_OFF in at_once(text) and parts(text) == [("part", "make")]
    s.tenant_factor(tenant, True, web.now(), ("alpha-admin", "a second factor required"))
    text = held(c.get("/second-factor").text)   # required and off: held here
    assert body(text).lstrip().startswith(alarm) and parts(text) == [("part", "make")]
    assert "<details" not in body(text)   # the one thing to do stands open
    wrong = c.post("/second-factor", data={"form": form_of(c.get("/second-factor")), "act": "begin", "mine": "no"})
    assert wrong.status_code == 403 and alarm in held(wrong.text) and parts(wrong.text) == [("part", "make")]
    begun = held(c.post("/second-factor", data={"form": form_of(c.get("/second-factor")), "act": "begin",
                                                "mine": PASSWORD}).text)
    (key, address) = re.findall(r'<code class="made">([^<]*)</code>', begun)
    assert alarm in begun and parts(begun) == [("part", "confirm")] and key in at_once(begun)
    assert begun.index(key) < begun.index("otpauth://") < begun.index('value="confirm"')
    assert key not in c.get("/second-factor").text   # shown once
    key, spare = turn_on(c, at)
    text = held(c.get("/second-factor").text)
    assert alarm not in text and words.FACTOR_ON in at_once(text) and not [one for one in spare if one in text]
    assert parts(text) == [("part apart", "off")]
    assert acts(text) == [("off", False, "Turn the second factor off", YOU)]
    assert body(text).rstrip().endswith("</details>\n</section>")
    refused = c.post("/second-factor", data={"form": form_of(c.get("/second-factor")), "act": "off", "mine": "no",
                                             "code": "000000"})
    assert refused.status_code == 403 and acts(held(refused.text)) == [
        ("off", True, "Turn the second factor off", YOU)]
    off = act(c, at, "/second-factor", key, act="off")
    assert off.status_code == 200 and alarm in held(off.text) and parts(off.text) == [("part", "make")]


def act_signed(c):
    return sign_in(c, "Alpha organisation", "alpha-admin").status_code


def test_the_second_factor_with_no_key_to_seal_it_says_so_in_sight_and_offers_nothing(alpha):  # noqa: F811
    c = client(web.app(alpha["store"], factor_key=None))   # a console started without the server's key
    assert act_signed(c) == 303
    text = held(c.get("/second-factor").text)
    assert '<p class="notice alarm">%s</p>' % escaped(words.FACTOR_NO_KEY) in at_once(text)
    assert "<form" not in body(text) and "<details" not in body(text)


def test_the_password_s_form_stands_in_sight_and_the_head_says_how_the_account_signs_in(
        url, clock, tmp_path, lifted):  # noqa: F811
    provider = stand.Provider(tmp_path)
    provider.now = lambda: web.seconds(web.now())
    got = signed_on(url, clock, provider)
    try:
        text = held(got["admin"].get("/password").text)
        assert glance(text) == {"Signs in": "by password"}
        assert body(text).index('class="at-once"') < body(text).index(escaped(words.PASSWORD_ENDS)) < body(
            text).index('<form method="post" action="/password"')
        assert "<details" not in body(text) and re.findall(
            r'<input (?!type="hidden")[^>]*?name="([a-z]+)"', body(text)) == ["password", "again"] + YOU
        assert escaped(words.DOES["password"]) in body(text) and escaped(words.PASSWORD_INTRO) in about(text)
        person(got["store"], got["tenant"])
        c, _answer = by_provider(got["app"], provider)
        text = held(c.get("/password").text)
        assert glance(text) == {"Signs in": "by the provider"}
        assert escaped(words.PASSWORD_BY_PROVIDER) in at_once(text) and "<form" not in body(text)
    finally:
        got["store"].close()
        provider.close()


# --- by the stylesheet's own words ---

def test_the_stylesheet_keeps_a_customer_s_row_within_the_page_and_the_two_tables_their_widths():
    text = css()
    for rule in (r"\n\.customer-list \{ list-style: none;", r"\n\.customer-row \{ display: flex; flex-wrap: wrap;",
                 r"\n\.customer-row > h3 \{ min-width: 0; margin: 0; overflow-wrap: anywhere; \}",
                 r"\n\.own-form \{ max-width: 34rem; \}", r"\.own\.operators th:nth-child\(2\) \{ width: 17rem",
                 r"\.own\.operator-codes th:nth-child\(2\), \.own\.operator-codes th:nth-child\(3\) \{ width: 17rem"):
        assert re.search(rule, text), rule


# --- AI-1: an act's answer reads the page the act was sent from ---

PLACED = re.compile(r'<input type="hidden" name="(q|after)" value="([^"]*)">')


def still(text):
    """What a page says, without what a refusal adds to it and without the server's time."""
    return [line for line in bare(text) if '<span class="clock">' not in line]


def sends(p, at, text, act_, customer=None, right=False, **typed):
    """The form of that act on that page, as a browser sends it: its hidden fields as they stand, and what is typed."""
    found = []
    for form in re.findall(r'<form method="post" action="/provider".*?</form>', text, re.S):
        hidden = {name: html.unescape(value) for name, value in re.findall(
            r'<input type="hidden" name="([a-z]+)" value="([^"]*)">', form)}
        if hidden["act"] == act_ and hidden.get("tenant") == customer and (
                act_ != "enter" or hidden["role"] == "administrator"):
            found.append(hidden)
    (hidden,) = found
    mine = {"mine": PASSWORD, "code": code_now(p["key"])} if right else {"mine": "not the password", "code": "000000"}
    got = p["op"].post("/provider", data=dict(hidden, **typed, **mine))
    at.t += web.STEP
    return got


def open_parts(text):
    """The open parts of the page: [the customer's name or None, the act]."""
    of = [(name, act_) for name, part in customers(text).items() for act_, is_open, *_rest in acts(part) if is_open]
    alone = re.sub(r'<ul class="customer-list">.*?\n</ul>', "", text, flags=re.S)
    return of + [(None, act_) for act_, is_open, *_rest in acts(alone) if is_open]


@pytest.mark.parametrize("address,name", [
    ("/provider?after=Beta+organisation", "gamma"), ("/provider?q=organisation&after=Alpha+organisation", "beta"),
    ("/provider?q=gamma", "gamma")])
def test_a_refused_act_is_answered_with_the_page_it_was_sent_from_and_that_customer_s_part_open(
        provided, clock, monkeypatch, address, name):  # noqa: F811
    """With more customers than one page shows: the customer stands on no first page."""
    p, whole = provided, name.capitalize() + " organisation"
    monkeypatch.setattr(web, "PROVIDER_PAGE", 1)
    assert list(customers(p["op"].get("/provider").text)) == ["Alpha organisation"]
    before = held(p["op"].get(address).text)
    assert list(customers(before)) == [whole]
    for asked, sent in (("enter", {"reason": "a reason of the tests"}), ("code", {}), ("private", {"allowed": "on"}),
                        ("sso_private", {"allowed": "on"})):
        got = sends(p, clock, before, asked, p[name], **sent)
        text = held(got.text)
        assert got.status_code == 403 and open_parts(text) == [(whole, asked)], asked
        assert still(text) == still(before)   # the same search, the same rows, the same counts, the same links onward
    for asked, sent in (("customer", {"name": "Delta", "suffix": "delta"}), ("remove", {"name": "op-two"})):
        text = held(sends(p, clock, before, asked, **sent).text)   # the provider's own acts as well
        assert open_parts(text) == [(None, asked)] and still(text) == still(before)
    done = sends(p, clock, before, "private", p[name], True, allowed="on")
    assert done.status_code == 200 and escaped(words.PRIVATE_SET) in done.text and open_parts(done.text) == []
    assert list(customers(held(done.text))) == [whole] and p["store"].output_private(p[name])


@pytest.mark.parametrize("error,status,said_", [
    (store.NotServed, 503, words.CUSTOMER_NOT_SERVED), (store.Busy, 503, words.CUSTOMER_BUSY),
    (None, 409, words.CUSTOMER_REMOVED)])
def test_a_customer_not_served_busy_or_gone_is_answered_with_its_own_page_too(
        provided, clock, monkeypatch, error, status, said_):  # noqa: F811
    """"Its row says why": the row is on the page that says so."""
    p, read = provided, type(provided["store"]).tenant
    monkeypatch.setattr(web, "PROVIDER_PAGE", 2)
    before = p["op"].get("/provider?after=Beta+organisation").text

    def tenant(self, asked):   # as the act begins; read again as the page is made
        if asked == p["gamma"]:
            raise error("its store gives nothing")
        return read(self, asked)
    with monkeypatch.context() as other:
        if error is None:
            p["store"].detach(p["gamma"], clock())
        else:
            other.setattr(type(p["store"]), "tenant", tenant)
        got = sends(p, clock, before, "private", p["gamma"], True, allowed="on")
    assert got.status_code == status and escaped(said_) in got.text
    assert list(customers(held(got.text))) == ["Gamma organisation"]
    assert open_parts(got.text) == ([] if error is None else [("Gamma organisation", "private")])


def test_each_form_of_an_act_carries_the_search_and_the_place_and_nothing_else_of_the_page_does(provided, clock):
    p, sought = provided, '"><b>organisation'
    post(p, clock, True, act="operator")   # a code to withdraw: every form of the page stands
    asked = set()
    for query, q, after in (("", "", ""), ("?q=organisation&after=Alpha+organisation", "organisation",
                                           "Alpha organisation"),
                            ("?q=" + urllib.parse.quote(sought), sought, "")):
        text = held(p["op"].get("/provider" + query).text)
        forms = re.findall(r'<form method="post" action="/provider".*?</form>', body(text), re.S)
        assert len(forms) == body(text).count('action="/provider"') - 1   # all but the search's own
        for form in forms:
            asked |= set(re.findall(r'name="act" value="([a-z_-]+)"', form))
            assert [(name, html.unescape(value)) for name, value in PLACED.findall(form)] == [
                ("q", q), ("after", after)], form
        search = re.search(r'<form method="get" action="/provider" class="search">.*?</form>', text, re.S).group(0)
        assert PLACED.findall(search) == [] and 'name="q" value="%s"' % escaped(q) in search
        assert "<b>organisation" not in text
        beside = PLACED.sub("", text.replace(search, ""))
        assert sought not in beside and escaped(sought) not in beside
    assert asked == {"enter", "code", "private", "sso_private", "withdraw", "customer", "operator", "operator-withdraw",
                     "reset", "remove"}


@pytest.mark.parametrize("unfit", ["typed" * 50, "typed\x07by", "typed\x7fby", "   "])
def test_a_search_or_a_place_that_does_not_pass_is_as_one_not_given_and_is_not_printed(
        provided, clock, monkeypatch, unfit):  # noqa: F811
    p = provided
    monkeypatch.setattr(web, "PROVIDER_PAGE", 2)
    first = p["op"].get("/provider").text
    for more in ({"q": unfit}, {"q": unfit, "after": unfit if unfit.strip() else ""}):
        got = post(p, clock, act="private", tenant=p["beta"], allowed="on", **more)
        text = held(got.text)
        assert got.status_code == 403 and open_parts(text) == [("Beta organisation", "private")]
        assert still(text) == still(first) and "typed" not in text
        read = p["op"].get("/provider?" + urllib.parse.urlencode(more)).text   # as its address's is judged
        assert still(read) == still(first) and "typed" not in read
    spaced = post(p, clock, act="private", tenant=p["beta"], allowed="on", q=" " * 300 + "beta ")
    assert still(spaced.text) == still(p["op"].get("/provider?q=beta").text)   # the spaces about it, as the address's


def test_a_customer_s_part_on_a_later_page_holds_beside_the_provider_s_own_place_its_own_values_alone(
        provided, monkeypatch):
    """Rule 11, AI-7."""
    p = provided
    monkeypatch.setattr(web, "PROVIDER_PAGE", 1)
    (part,) = customers(p["op"].get("/provider?after=Beta+organisation").text).values()
    assert set(re.findall(ID, part)) == {p["gamma"]} and len(PLACED.findall(part)) == 2 * part.count("<form")
    kept = re.sub(r'name="form" value="[^"]*"', "", PLACED.sub("", part)).lower()
    assert "gamma" in kept and "alpha" not in kept and "beta" not in kept


# --- AI-3: the operators' list ---

def test_each_operator_s_row_says_its_own_second_factor_and_a_list_that_may_not_hold_them_all_says_so(
        provided, clock, monkeypatch):  # noqa: F811
    p, s = provided, provided["store"]
    s.operator_add("op-two", fx.KDF, fx.SALT, fx.SECRET, clock(), "op-one")
    text = held(p["op"].get("/provider").text)
    assert {name: row["Second factor"] for name, row in rows_of(text, "operators").items()} == {
        "op-one": "On", "op-two": "Off"}
    assert words.FACTOR_ON not in text and words.FACTOR_OFF not in text
    assert "it may not hold them all" not in text
    for most, names, told in ((3, ["op-one", "op-two"], False), (2, ["op-one", "op-two"], True), (1, ["op-one"], True)):
        monkeypatch.setattr(web, "PAGE", most)
        text = held(p["op"].get("/provider").text)
        part = section(text, "operators")
        assert list(rows_of(text, "operators")) == names
        assert ("These are the first %d operators by name, the most this page shows: it may not hold them all." % most
                in part) is told
