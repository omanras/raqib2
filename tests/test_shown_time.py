"""ADR-0025 (P12.1): a time shown in the organisation's own time. One function makes the shown form of a kept time
(the day, the time to the second, the zone's offset, always), the kept form beside it in the time element's datetime
(decision 2); the zone of a request - the organisation's, the provider's, UTC with no seat, UTC said where it cannot be
read (decision 3); every kept time a template prints through one filter, walked (decision 4); the zone said once on
each page (decision 5); a typed time with its own offset (decision 6); the clocks' change (decision 7); and what
leaves, the same bytes under two zones (decisions 1, 8, 9). On SQLite and on each database RAQIB2_TEST_DATABASES
names; none skips but where the machine holds no zones (tests/needs.py)."""

import datetime
import html
import os
import re

import pytest

import needs
import server_fixtures as fx
from raqib2.server import case, output, store, web, words
from test_forms import FINDINGS, PLAIN, ROWS
from test_investigation import console, organisation, searched, when
from test_reading import api_client, asked, made_token
from test_server_provider import provider_installation
from test_server_web import add_account, client, clock, escaped, fast_digests, form_of, sign_in  # noqa: F401

TEMPLATES = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "raqib2", "server", "templates")
UTC = datetime.timezone.utc
MUSCAT, BERLIN, HONOLULU = (needs.zone(z) for z in ("Asia/Muscat", "Europe/Berlin", "Pacific/Honolulu"))
KEPT = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}(:[0-9]{2}(\.[0-9]+)?)?Z")
TIMED = re.compile(r'<time datetime="([^"]*)">([^<]*)</time>')
TAG = re.compile(r"<[^>]*>")
TENANT_PAGES = ("/overview", "/fleet", "/endpoint?name=same-endpoint.example", "/enrolment", "/findings",
                "/timeline?name=same-endpoint.example", "/cases", "/case?n=1", "/reports", "/record", "/accounts",
                "/output", "/groups", "/settings", "/second-factor", "/password")
PROVIDER_PAGES = ("/provider", "/provider/record", "/provider/reports", "/installation")


@pytest.fixture(params=fx.PARAMS, ids=fx.IDS)
def url(request, tmp_path):
    yield from fx.database(request.param, tmp_path)


def expected(kept, tz):
    """The shown form, worked here apart from the console's own function: the day, the time to the second, the
    offset."""
    moment = datetime.datetime.strptime(kept[:19], "%Y-%m-%dT%H:%M:%S").replace(tzinfo=UTC).astimezone(tz)
    minutes = int(moment.utcoffset().total_seconds()) // 60
    return "%s %s%02d:%02d" % (moment.strftime("%Y-%m-%d %H:%M:%S"), "-" if minutes < 0 else "+",
                               abs(minutes) // 60, abs(minutes) % 60)


def shown_in(text, tz, verbatim=()):
    """Every time of the page shown in tz with its offset, its kept form beside it; none shown in its kept form
    alone - the form's own example aside, and the words of a record's entries (verbatim), which the page shows as
    they are kept and chained. The pairs (kept, shown)."""
    pairs = [(html.unescape(k), html.unescape(v)) for k, v in TIMED.findall(text)]
    assert pairs, "no time shown"
    for kept, shown in pairs:
        assert shown == expected(kept, tz), (kept, shown)
    seen = html.unescape(TAG.sub(" ", text)).replace("as " + words.TIME_EXAMPLE, "")
    for what in verbatim:
        seen = seen.replace(what, "")
    found = KEPT.search(seen)
    assert found is None, seen[max(0, found.start() - 80):found.end() + 20]
    return pairs


def whats(s, tenant=None):
    """The words of each entry of a record: an organisation's, or the installation's own."""
    rows = s.record(tenant, limit=store.BATCH_MOST) if tenant else s.installation_record(limit=store.BATCH_MOST)
    return sorted((r["what"] for r in rows), key=len, reverse=True)


def said_once(text, zone, offset, provider=False):
    assert text.count('class="zones"') == 1
    assert text.count(escaped(words.times_shown(zone, offset, provider))) == 1


def seeded(s, tenant, tmp_path):
    """The organisation's endpoint and its lines, a case holding two of them, a reading token."""
    a = organisation(s, tmp_path, "alpha", tenant=tenant)
    number = s.case_make(tenant, "Same case", when(20), "alpha-admin", lambda n: words.record_case_made(n, "Same case"))
    s.case_add(tenant, number, when(21), "alpha-admin", lambda g: "added", lines=[1, 2])
    made_token(s, tenant)
    return a


def zone_set(s, tenant, zone, at=None):
    s.tenant_time_set(tenant, zone, 0, at or web.now(), ("alpha-admin", lambda before: "time set"))


# --- decision 2: one way of showing; decision 7: the clocks' change ----------------------------------------------

@needs.zones
def test_one_function_shows_a_kept_time_in_a_zone_to_the_second_and_always_with_its_offset():
    assert web.time_shown("2026-11-28T10:00:00.000Z", MUSCAT) == "2026-11-28 14:00:00 +04:00"
    assert web.time_shown("2026-11-28T10:00:00.999Z", UTC) == "2026-11-28 10:00:00 +00:00"   # cut, never rounded
    assert web.time_shown("2026-11-28T10:00:00.000Z", needs.zone("America/St_Johns")) == (
        "2026-11-28 06:30:00 -03:30")
    assert web.time_shown("2026-11-28T22:30:00.000Z", MUSCAT) == "2026-11-29 02:30:00 +04:00"   # the zone's own day
    assert web.time_shown("2026-11-28T10:00:00Z", MUSCAT) == "2026-11-28 14:00:00 +04:00"   # a certificate's form
    for wrong in ("2026-02-30T10:00:00.000Z", "2026-11-28T10:00:00.000", "2026-11-28 10:00:00.000Z",
                  "2026-11-28T10:00:00+04:00", "2026-11-28T10:00:00.00Z", "", None, 5, "never"):
        assert web.time_shown(wrong, MUSCAT) is None, wrong


@needs.zones
def test_two_instants_an_hour_apart_on_the_day_the_clocks_go_back_never_show_as_the_same_text():
    one, two = (web.time_shown(t, BERLIN) for t in ("2026-10-25T00:30:00.000Z", "2026-10-25T01:30:00.000Z"))
    assert one == "2026-10-25 02:30:00 +02:00" and two == "2026-10-25 02:30:00 +01:00" and one != two


@needs.zones
def test_the_shown_form_holds_the_kept_form_beside_it_and_what_is_not_a_kept_time_is_shown_as_today():
    kept = "2026-11-28T10:00:00.000Z"
    assert str(web.time_markup(kept)) == '<time datetime="%s">2026-11-28 10:00:00 +00:00</time>' % kept   # no page
    with web.shown_in(MUSCAT, "Asia/Muscat"):
        assert str(web.time_markup(kept)) == '<time datetime="%s">2026-11-28 14:00:00 +04:00</time>' % kept
        assert web.time_markup(None) is None and web.time_markup("") == "" and web.time_markup(42) == 42
        unread = str(web.time_markup("2026-11-28T10:00"))   # a kept time that cannot be read: as kept, marked
        assert "2026-11-28T10:00" in unread and escaped(words.TIME_AS_KEPT) in unread and "<time" not in unread
        hostile = str(web.time_markup('<b>"x'))
        assert "<b>" not in hostile and "&lt;b&gt;" in hostile and escaped(words.TIME_AS_KEPT) in hostile
        told = web.Told(words.silent_since, web.Kept(kept))
        assert told.__html__() == "silent since " + str(web.time_markup(kept))
        assert str(told) == words.silent_since(kept)   # as text, the kept form: nothing guessed
        both = web.Told(words.span_said, web.Kept(kept), web.Kept("2026-11-28T11:00:00.000Z")).__html__()
        assert [v for _, v in TIMED.findall(both)] == ["2026-11-28 14:00:00 +04:00", "2026-11-28 15:00:00 +04:00"]
    assert str(web.time_markup(kept)).endswith("+00:00</time>")   # the page's zone ends with its page


# --- decision 4: every kept time a template prints, by one filter ---------------------------------------------------

TIME_NAMES = frozenset((   # the names under which the pages are given a kept time
    "at", "made", "ends", "ended", "closed", "heard", "received", "begun", "asked", "used", "sent_at", "failed_at",
    "failing_since", "next_try", "told_at", "trial_at", "trial_asked", "secret_at", "checked", "confirmed",
    "identity_at", "origin_at", "not_after", "time", "read_time", "withdrawn", "token_at", "policy_made", "since",
    "until", "first", "last"))
NOT_KEPT = {   # a name of the list that is not a kept time where it is printed, and why
    ("endpoint.html", "about.since"): "an ago, in words",
    ("parts.html", "r.since"): "an ago, in words",   # ADR-0029 U-5: the Endpoints list's row stands there now
    ("enrolment.html", "made"): "a code made, its own text",
    ("provider.html", "made"): "a code made, its own text",
    ("parts.html", "since"): "a typed span, given back in its input",
    ("parts.html", "until"): "a typed span, given back in its input",
    ("reports.html", "first"): "a day typed, given back in its input",
    ("reports.html", "last"): "a day typed, given back in its input",
    ("reports.html", "got.first"): "a day of the organisation's own calendar",
    ("reports.html", "got.last"): "a day of the organisation's own calendar",
    ("provider_reports.html", "first"): "a day typed, given back in its input",
    ("provider_reports.html", "last"): "a day typed, given back in its input",
    ("provider_reports.html", "got.first"): "a day of the provider's own calendar",
    ("provider_reports.html", "got.last"): "a day of the provider's own calendar",
    ("search.html", "since"): "a typed span, given to its form",
    ("search.html", "until"): "a typed span, given to its form",
    ("timeline.html", "since"): "a typed span, given to its form",
    ("timeline.html", "until"): "a typed span, given to its form",
    ("endpoint.html", "notices.made"): "a count of notices"}


def printed():
    for name in sorted(os.listdir(TEMPLATES)):
        with open(os.path.join(TEMPLATES, name), encoding="utf-8") as handle:
            text = handle.read()
        for expression in re.findall(r"{{(.*?)}}", text, re.S):
            yield name, expression


def test_a_walk_of_the_templates_finds_no_kept_time_printed_but_through_the_one_way():
    wrong, through = [], 0
    for name, expression in printed():
        bare = re.sub(r"\"[^\"]*\"|'[^']*'", "", expression)
        bare, n = re.subn(r"[A-Za-z_][A-Za-z_0-9.]*\|(?:when|kept)\b(?:\([^()]*\))?", "", bare)
        through += n
        for dotted in re.findall(r"[A-Za-z_][A-Za-z_0-9]*(?:\.[A-Za-z_][A-Za-z_0-9]*)*", bare):
            if dotted.split(".")[-1] in TIME_NAMES and (name, dotted) not in NOT_KEPT and not dotted.startswith("w."):
                wrong.append((name, expression.strip()))
    assert wrong == []
    assert through >= 40   # some forty places (the ADR's context): each through the one way
    used = {(n, d) for n, e in printed() for d in re.findall(r"[A-Za-z_][A-Za-z_0-9.]*", e)}
    assert set(NOT_KEPT) <= used   # each named exception is still a place of the templates


# --- decisions 3, 5, 9: the zone of a request, said once, on every page ----------------------------------------------

@needs.zones
def test_each_page_shows_its_times_in_the_organisation_s_zone_and_a_zone_changed_in_settings_shows_next(
        url, tmp_path, clock):
    s, tenant, application, c = console(url, clock)
    try:
        seeded(s, tenant, tmp_path)
        for path in TENANT_PAGES:   # none set: UTC, said
            page = c.get(path)
            assert page.status_code == 200, path
            shown_in(page.text, UTC, whats(s, tenant))
            said_once(page.text, "UTC", "+00:00")
        value = form_of(c.get("/settings"))
        done = c.post("/settings", data={"form": value, "act": "time", "zone": "Asia/Muscat", "week": "sunday"})
        assert done.status_code == 200
        shown_in(done.text, MUSCAT, whats(s, tenant))   # the page of the change is itself shown in the zone set
        kept = set()
        for path in TENANT_PAGES:
            page = c.get(path)
            kept |= {k for k, _ in shown_in(page.text, MUSCAT, whats(s, tenant))}
            said_once(page.text, "Asia/Muscat", "+04:00")
            assert "+00:00" not in TAG.sub(" ", page.text), path
        assert {when(2), when(11), when(20), when(60)} <= kept   # the engine's time, the receipt, a case, the clock
        found = searched(c, words="Same")
        assert found.status_code == 200
        assert when(11) in {k for k, _ in shown_in(found.text, MUSCAT, whats(s, tenant))}
    finally:
        s.close()


@needs.zones
def test_two_organisations_of_two_zones_each_see_their_own(url, tmp_path, clock):
    s, alpha, application, c = console(url, clock)
    try:
        organisation(s, tmp_path, "alpha", tenant=alpha)
        beta = store.new_tenant_id()
        s.tenant_add(beta, "Beta organisation", web.now())
        add_account(s, beta, "beta-admin", "administrator")
        organisation(s, tmp_path, "beta", tenant=beta)
        b = client(application)
        assert sign_in(b, "Beta organisation", "beta-admin").status_code == 303
        zone_set(s, alpha, "Asia/Muscat")
        zone_set(s, beta, "Pacific/Honolulu")
        for path in ("/record", "/fleet", "/findings", "/timeline?name=same-endpoint.example"):
            one, other = c.get(path).text, b.get(path).text
            shown_in(one, MUSCAT, whats(s, alpha)), shown_in(other, HONOLULU, whats(s, beta))
            said_once(one, "Asia/Muscat", "+04:00"), said_once(other, "Pacific/Honolulu", "-10:00")
            assert "Pacific/Honolulu" not in one and "-10:00" not in one, path
            assert "Asia/Muscat" not in other and "+04:00" not in other, path
    finally:
        s.close()


@needs.zones
def test_the_provider_s_pages_are_in_its_own_time_and_an_operator_entered_sees_the_organisation_s(url, clock,
                                                                                                 capsys):
    p = provider_installation(url, clock, capsys)
    s, op = p["store"], p["op"]
    try:
        alpha = s.tenant_named("Alpha organisation")
        zone_set(s, alpha, "Asia/Muscat")
        s.provider_time_set("Europe/Berlin", 0, web.now(), "op-one", lambda before: "time set")
        offset = expected(web.now(), BERLIN)[-6:]
        for path in PROVIDER_PAGES:
            page = op.get(path)
            assert page.status_code == 200, path
            shown_in(page.text, BERLIN, whats(s))
            said_once(page.text, "Europe/Berlin", offset, provider=True)
        form = form_of(op.get("/provider"))
        assert op.post("/provider", data={"form": form, "act": "enter", "role": "auditor", "tenant": alpha}).headers[
            "location"] == "/overview"
        for path in ("/fleet", "/record", "/findings"):
            page = op.get(path)
            assert page.status_code == 200, path
            shown_in(page.text, MUSCAT, whats(s, alpha))
            said_once(page.text, "Asia/Muscat", "+04:00")
    finally:
        s.close()


@needs.zones
def test_a_page_with_no_seat_is_in_utc_and_holds_no_organisation_s_zone(url, clock):
    s, tenant, application, c = console(url, clock)
    try:
        zone_set(s, tenant, "Asia/Muscat")
        assert "+04:00" in c.get("/record").text
        for path in ("/sign-in", "/first-run", "/no-such-page"):
            page = client(application).get(path)
            assert "+04:00" not in page.text and "Asia/Muscat" not in page.text, path
            assert not KEPT.search(html.unescape(TAG.sub(" ", page.text))), path
    finally:
        s.close()


@needs.zones
def test_a_zone_not_known_here_or_not_read_shows_the_page_in_utc_and_says_so(url, tmp_path, clock, monkeypatch):
    s, tenant, application, c = console(url, clock)
    try:
        organisation(s, tmp_path, "alpha", tenant=tenant)
        zone_set(s, tenant, "Asia/Muscat")
        assert "+04:00" in c.get("/record").text
        zones = store._zones
        monkeypatch.setattr(store, "_zones", lambda: frozenset())   # the server's list of zones lost
        for path in ("/record", "/fleet"):
            page = c.get(path).text
            shown_in(page, UTC, whats(s, tenant))
            assert page.count(escaped(words.TIME_ZONE_UNREAD)) == 1 and page.count('class="zones"') == 1
            assert "+04:00" not in page and "Asia/Muscat" not in page, path
        monkeypatch.setattr(store, "_zones", zones)

        def unread(*given, **named):
            raise store.StoreError("the zone not read")
        monkeypatch.setattr(type(s), "tenant_time", unread)
        page = c.get("/record").text
        shown_in(page, UTC, whats(s, tenant))
        assert page.count(escaped(words.TIME_ZONE_UNREAD)) == 1 and "+04:00" not in page
    finally:
        s.close()


@needs.zones
def test_on_the_day_the_clocks_go_back_a_page_shows_two_instants_an_hour_apart_apart(url, clock):
    s, tenant, application, c = console(url, clock)
    try:
        for at in ("2026-10-25T00:30:00.000Z", "2026-10-25T01:30:00.000Z"):
            zone_set(s, tenant, "Europe/Berlin", at)
        shown = dict(TIMED.findall(c.get("/record").text))
        assert shown["2026-10-25T00:30:00.000Z"] == "2026-10-25 02:30:00 +02:00"
        assert shown["2026-10-25T01:30:00.000Z"] == "2026-10-25 02:30:00 +01:00"
    finally:
        s.close()


# --- decision 6: a time a person types ------------------------------------------------------------------------------

def test_a_typed_time_is_read_as_utc_or_by_its_own_offset_and_one_with_neither_is_refused():
    assert web.typed_time("2026-11-28T10:00:00.000Z") == "2026-11-28T10:00:00.000Z"
    assert web.typed_time("2026-11-28T14:00:00+04:00") == "2026-11-28T10:00:00.000Z"
    assert web.typed_time("2026-11-28T14:00:00.250+04:00") == "2026-11-28T10:00:00.250Z"
    assert web.typed_time("2026-11-28T06:30:00-03:30") == "2026-11-28T10:00:00.000Z"
    assert web.typed_time("2026-11-28T10:00:00+00:00") == "2026-11-28T10:00:00.000Z"
    assert web.typed_time("2026-11-29T01:30:00+04:00") == "2026-11-28T21:30:00.000Z"   # the day before, in UTC
    for wrong in ("2026-11-28T14:00:00", "2026-11-28T14:00:00.000", "2026-11-28 14:00:00+04:00",
                  "2026-11-28T14:00:00+0400", "2026-11-28T14:00:00+04", "2026-11-28T14:00:00-00:00",
                  "2026-11-28T14:00:00+24:00", "2026-11-28T14:00:00+04:60", "0001-01-01T00:00:00+04:00",
                  "9999-12-31T23:00:00-04:00", "2026-02-30T10:00:00+04:00", " 2026-11-28T14:00:00+04:00",
                  "2026-11-28T14:00:00+04:00 ", "2026-11-28T14:00:00.25+04:00", "2026-11-28T14:00:00Z",
                  "\uff12026-11-28T14:00:00+04:00", "2026-11-28T14:00:00Asia/Muscat", ""):
        assert web.typed_time(wrong) is None, wrong
    assert web.time_param("2026-11-28T14:00:00+04:00") is None   # decision 1: the API's own reading, unchanged


@needs.zones
def test_a_span_typed_with_its_own_offset_names_its_instant_and_one_with_no_zone_is_refused(url, tmp_path, clock):
    s, tenant, application, c = console(url, clock)
    try:
        a = organisation(s, tmp_path, "alpha", tenant=tenant)
        zone_set(s, tenant, "Asia/Muscat")
        base = "/timeline?name=" + a["endpoint"]
        page = c.get(base)
        assert escaped(words.span_since("+04:00")) in page.text   # both ways, the present offset as an example
        assert escaped(words.span_since("+04:00")) in searched(c).text
        utc = c.get(base + "&since=2026-11-28T10:00:00.000Z&until=2026-11-28T11:00:00.000Z")
        offset = c.get(base + "&since=2026-11-28T14:00:00%2B04:00&until=2026-11-28T15:00:00%2B04:00")
        assert utc.status_code == offset.status_code == 200 and escaped(words.SPAN_TIME_WRONG) not in offset.text
        assert TIMED.findall(utc.text) == TIMED.findall(offset.text) and when(11) in dict(TIMED.findall(offset.text))
        neither = c.get(base + "&since=2026-11-28T14:00:00&until=2026-11-28T15:00:00")
        assert escaped(words.SPAN_TIME_WRONG) in neither.text and when(11) not in neither.text
        found = searched(c, since="2026-11-28T14:00:00+04:00", until="2026-11-28T15:00:00+04:00", words="Same")
        assert found.status_code == 200 and when(11) in dict(TIMED.findall(found.text))
        refused = searched(c, since="2026-11-28T14:00:00", until="2026-11-28T15:00:00", words="Same")
        assert escaped(words.SPAN_TIME_WRONG) in refused.text and when(11) not in refused.text
    finally:
        s.close()


# --- decisions 1, 8, 9: what leaves is the same bytes under two zones ------------------------------------------------

def test_an_output_s_line_in_each_form_is_the_same_bytes_under_two_zones():
    made = {}
    for tz, zone in ((UTC, "UTC"), (MUSCAT, "Asia/Muscat")):
        with web.shown_in(tz, zone):
            made[zone] = [output.made(which, one, "alpha-host.example" if which == 0 or one["endpoint"] else None,
                                      dict(PLAIN, form=form, kind=kind))[0]
                          for form in (store.FORM_PRESENT, store.FORM_OCSF, "cef")
                          for kind in ("collector", store.KIND_RECEIVER)
                          for which, rows in ((0, ROWS), (1, [dict({"alarm": False, "digest": "0" * 64}, **f) for f in FINDINGS]))
                          for one in rows]
    assert made["UTC"] == made["Asia/Muscat"] and len(made["UTC"]) == 6 * (len(ROWS) + len(FINDINGS))


@needs.zones
def test_an_api_answer_a_case_s_export_and_the_record_s_digests_are_the_same_bytes_under_two_zones(url, tmp_path,
                                                                                                  clock):
    s, tenant, application, c = console(url, clock)
    try:
        seeded(s, tenant, tmp_path)
        token, _ = made_token(s, tenant, name="two-zones")
        api = api_client(application)
        zone_set(s, tenant, "UTC")
        before = [dict(r) for r in s.record(tenant, limit=store.BATCH_MOST)]
        zones = (("UTC", UTC), ("Asia/Muscat", MUSCAT))

        def zoned(zone):   # changed by hand: no line of the record between the two
            fx.tamper(url, lambda st: st.update(st.TENANT_TIME).where(st.TENANT_TIME.c.tenant == tenant).values(
                zone=zone))
            assert s.tenant_time(tenant)["zone"] == zone
        exports, answers = {}, {}
        for zone, tz in zones:
            zoned(zone)
            exports[zone] = case.made(s, tenant, 1, "alpha-admin", web.now())["data"]
        for zone, tz in zones:
            zoned(zone)
            answers[zone] = [asked(api, token, kind).content for kind in ("alarms", "findings", "endpoints", "cases")]
            assert all(a.startswith(b"{") for a in answers[zone])
        for zone, tz in zones:   # and each page read in its zone
            zoned(zone)
            shown_in(c.get("/case?n=1").text, tz, whats(s, tenant))
        assert exports["UTC"] == exports["Asia/Muscat"] and answers["UTC"] == answers["Asia/Muscat"]
        assert [dict(r) for r in s.record(tenant, limit=store.BATCH_MOST)][:len(before)] == before
    finally:
        s.close()
