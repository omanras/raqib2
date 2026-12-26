"""ADR-0025 Amendment A (P12.2): every page the tests can make, read under a zone that is not UTC with the states that
show a time in words made in code (A-3) - the timer late, a search at its bound, a collection of each outcome, a token
used, a certificate refused, a customer detached, an operator entered on each of the provider's pages: no time stands
in its kept form as text a person reads, outside the kept words (A-5), and each shown time is held by a form made here,
never by the product's own function (A-6). Then each group of A-1's words, the file that leaves the same bytes; A-2,
whose zone; A-4, the journal; A-5, the page's words; A-6, what leaves and what is chained under two zones truly set, a
collection's span typed, and the walk of the templates. On SQLite and on each database RAQIB2_TEST_DATABASES names."""

import datetime
import hashlib
import html
import io
import json
import logging
import os
import re
import zipfile

import pytest

import needs
import server_fixtures as fx
from raqib2.server import api, case, installation, output, removal, store, web, words
from test_installation import Made
from test_investigation import console, organisation, recorded, searched, when
from test_reading import api_client, asked
from test_server_provider import code_now, provider_installation
from test_server_web import PASSWORD, clock, escaped, fast_digests, form_of  # noqa: F401
from test_shown_time import (BERLIN, KEPT, MUSCAT, NOT_KEPT, TAG, TIME_NAMES, TIMED, UTC, expected, made_token,
                             printed, said_once, seeded, whats, zone_set)
from test_stores_p102 import tenant_of
from test_stores_p103 import keys, said  # noqa: F401

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DAY = "2026-11-28"
ENDPOINT = "same-endpoint.example"
EXAMPLES = ("as " + words.TIME_EXAMPLE,)   # a form's own example is no kept time


@pytest.fixture(params=fx.PARAMS, ids=fx.IDS)
def url(request, tmp_path):
    yield from fx.database(request.param, tmp_path)


def spoken(tz, said_, *given):
    """The words said_ of the times given as a page shows them, worked here: each kept time in the time element, its
    shown form by expected(), never by the console's own function."""
    marks = ["@%d@" % n if isinstance(g, str) and KEPT.fullmatch(g) else g for n, g in enumerate(given)]
    text = escaped(said_(*marks))
    for n, g in enumerate(given):
        if isinstance(g, str) and KEPT.fullmatch(g):
            text = text.replace("@%d@" % n, '<time datetime="%s">%s</time>' % (g, expected(g, tz)))
    return text


def left_in(path, text, tz, verbatim=()):
    """What of the page is not as it must be: a shown time not of tz, or a time standing in its kept form as text a
    person reads - the forms' own examples and the kept words (verbatim) aside."""
    wrong = [(path, kept, shown) for kept, shown in TIMED.findall(text)
             if html.unescape(shown) != expected(html.unescape(kept), tz)]
    seen = html.unescape(TAG.sub(" ", text))
    for what in sorted(EXAMPLES + tuple(v for v in verbatim if v), key=len, reverse=True):
        seen = seen.replace(what, " ")
    return wrong + [(path, " ".join(seen[max(0, f.start() - 70):f.end() + 10].split())) for f in KEPT.finditer(seen)]


def kept_words(s, tenant):
    """A-5: the words kept - the record's lines, the findings' details - which a page shows as they were written."""
    return whats(s, tenant) + [f["detail"] for f in s.findings(tenant, limit=store.BATCH_MOST)] if tenant else whats(s)


# --- A-3: every page, with the states that show A-1's words ---------------------------------------------------------

OUTCOMES = [   # a collection's words of what was not given, each once: those that hold a time first
    {"word": "older", "first": when(1)}, {"word": "silence", "count": 2, "from": when(3), "to": when(4)},
    {"word": "empty", "before": when(1), "after": when(9)}, {"word": "empty", "before": None, "after": None},
    {"word": "gaps", "count": 1}, {"word": "holes", "count": 1}, {"word": "prev", "count": 1},
    {"word": "cut", "bound": "lines"}, {"word": "backlog", "count": 2}, {"word": "file", "how": "not there"},
    {"word": "refused", "refused": "off"}, {"word": "fault", "kind": "OSError"}, {"word": "alarm missing", "count": 1},
    {"word": "places", "digests": 3, "not_given": 2}, {"word": "long", "count": 1, "place": 4},
    {"word": "alarms unchecked", "why": ["cut"]}] + [{"word": w} for w in sorted(words.COLLECT_FIXED)]


def collections_made(url_, s, tenant, number=1):
    """A collection of each state on the case, the first holding every outcome's word, and one line collected."""
    s.endpoint_heard(tenant, ENDPOINT, fx.ENGINE_VERSION, "p-1", [], when(12))
    for n, state in enumerate((store.COLLECT_PART, store.COLLECT_WHOLE, store.COLLECT_NONE, store.COLLECT_GIVING,
                               store.COLLECT_WAITING), 1):
        row = s.collection_ask(tenant, number, ENDPOINT, when(2), when(8), when(50), "alpha-admin", "a reason to read",
                               "%032x" % n, words.record_collection)
        said_ = json.dumps(OUTCOMES if state == store.COLLECT_PART else [])
        fx.tamper(url_, lambda st: st.update(st.COLLECTIONS).where(
            st.COLLECTIONS.c.tenant == tenant, st.COLLECTIONS.c.number == row["number"]).values(
            state=state, said=said_, proof=store.NOT_PROVED if state in (store.COLLECT_PART, store.COLLECT_WHOLE) else
            None))
    line = b'{"kind": "watch", "time": "%s"}' % when(3).encode("ascii")
    fx.tamper(url_, lambda st: st.insert(st.COLLECTED).values(
        tenant=tenant, case_number=number, collection=1, place=1, line=line, digest=hashlib.sha256(line).hexdigest(),
        engine_time=when(3), kind="watch", counted=1))
    return line.decode("ascii")


def dated(starts, ends, **given):
    """A certificate of the test's that holds from starts to ends, two moments of the test's own clock."""
    real = datetime.datetime.now(UTC)
    at = [datetime.datetime.strptime(t, "%Y-%m-%dT%H:%M:%S.%fZ").replace(tzinfo=UTC) for t in (starts, ends)]
    return Made(starts=(at[0] - real).total_seconds() / 60, days=(at[1] - real).total_seconds() / 86400, **given)


def stamp(moment):
    return moment.strftime("%Y-%m-%dT%H:%M:%SZ")


def refused_certificates():
    """(what the page is given, its words, the time in them): a pair ended, a pair not yet good, an authority ended."""
    ended = dated("2026-11-01T00:00:00.000Z", "2026-11-28T12:00:00.000Z")
    later = dated("2026-12-01T00:00:00.000Z", "2027-02-01T00:00:00.000Z")
    past = dated("2026-10-01T00:00:00.000Z", "2026-11-20T00:00:00.000Z", names=(), ca=True, cn="Made-up authority")
    pair = lambda made: {"act": "pair", "certificate": made.pem().decode("ascii"),  # noqa: E731
                         "key": made.key_pem().decode("ascii")}
    return [(pair(ended), words.pair_ends, stamp(ended.cert.not_valid_after_utc)),
            (pair(later), words.pair_not_yet, stamp(later.cert.not_valid_before_utc)),
            ({"act": "trust", "trust": "authority", "authority": past.pem().decode("ascii")}, words.authority_not_now,
             stamp(past.cert.not_valid_after_utc))]


def state_given(application, tmp_path):
    folder = tmp_path / "state"
    folder.mkdir(mode=0o700)
    application.console.state = str(folder)


ORGANISATION = ("/overview", "/fleet", "/endpoint?name=" + ENDPOINT, "/enrolment", "/findings",
                "/timeline?name=" + ENDPOINT,
                "/timeline?name=%s&since=%s&until=%s" % (ENDPOINT, when(0), when(59)), "/search", "/cases",
                "/case?n=1", "/case?n=1&collection=1", "/reports",
                "/reports?kind=sight&grain=day&first=%s&last=%s" % (DAY, DAY),
                "/reports?kind=alarms&grain=day&first=%s&last=%s" % (DAY, DAY), "/record", "/accounts", "/password",
                "/output", "/groups", "/group?id=" + store.ALL, "/settings", "/second-factor", "/glossary")
PROVIDER = ("/provider", "/provider/record", "/provider/reports", "/provider/reports?span=day&on=" + DAY,
            "/installation")
NO_PAGE = {   # a route read with GET that is no page of a seat, and why
    "/": "it leads on", "/first-run": "no seat", "/sign-in": "no seat", "/sign-in/code": "no seat",
    "/sign-in/local": "no seat", "/sign-in/oidc/start": "no seat", web.BACK_PATH: "no seat",
    "/enrolment/add-machine.sh": "a file that leaves", web.STYLESHEET_PATH: "no time in it"}


def states(url_, s, tenant, application, c, tmp_path, monkeypatch):
    """The organisation in the states A-3 names; the kept words of its pages."""
    seeded(s, tenant, tmp_path)
    for minutes in (20, 45):   # two whole passes, the second late: silence not judged between, said and kept
        s.silences(tenant, when(minutes))
    s.token_add(tenant, store.digest_of("a token"), when(90), 1, when(30), ("alpha-admin", "a token made"))
    s.token_add(tenant, store.digest_of("another"), when(90), 1, when(30), ("alpha-admin", "a token made"))
    s.token_withdraw(tenant, store.digest_of("another"), when(31), ("alpha-admin", "a token withdrawn"))
    token, _id = made_token(s, tenant, name="used-token")
    assert asked(api_client(application), token, "alarms").status_code == 200   # its hour's counts
    line = collections_made(url_, s, tenant)
    monkeypatch.setattr(store, "SEARCH_ASKED", 2)
    return line


@needs.zones
def test_no_page_of_an_organisation_shows_a_time_but_in_its_zone(url, tmp_path, clock, monkeypatch):
    """A-3, the organisation's pages under Asia/Muscat, its administrator seated; no provider: the installation's
    finding stands at the head of each page."""
    s, tenant, application, c = console(url, clock)
    try:
        zone_set(s, tenant, "Asia/Muscat", at=when(40))
        line = states(url, s, tenant, application, c, tmp_path, monkeypatch)
        s.finding(store.PASS_KIND, tenant, "fault", when(33))
        state_given(application, tmp_path)
        wrong, read = [], []

        def judged(path, page, status=200):
            assert page.status_code == status, (path, page.status_code)
            read.append(page.text)
            wrong.extend(left_in(path, page.text, MUSCAT, kept_words(s, tenant) + [line]))
            said_once(page.text, "Asia/Muscat", "+04:00")
        for path in ORGANISATION + ("/installation",):
            judged(path, c.get(path))
        judged("a search at its bound", searched(c, words="Same"))
        judged("a search refused", searched(c, since="2026-11-28T14:00:00", until="x"), 400)
        judged("a span refused", c.get("/timeline?name=%s&since=x&until=y" % ENDPOINT), 400)
        value = form_of(c.get("/cases"))
        judged("a collection refused", c.post("/case", data={
            "form": value, "case": "1", "act": "collect", "endpoint": ENDPOINT, "since": "x", "until": "y",
            "reason": "a reason to read", "mine": PASSWORD}), 400)
        for given, said_, _at in refused_certificates():
            judged(said_.__name__, c.post("/installation", data=dict(
                given, form=form_of(c.get("/installation")), mine=PASSWORD)), 400)
        monkeypatch.setattr(web, "READINGS_AN_HOUR", 1)   # the hour's bound met: each reading refused until its end
        for path in ("/timeline?name=" + ENDPOINT, "/case?n=1",
                     "/reports?kind=sight&grain=day&first=%s&last=%s" % (DAY, DAY)):
            judged("refused: " + path, c.get(path), 429)
        everything = "\n".join(read)   # the states were there: each group's words stood on some page
        for word in ("silence is not being judged", "last seen", "The search met its bound", "a silence inside the",
                     "no line in the span", "its first line&#39;s time", "asked, ", "does not hold yet", "ends at",
                     "does not hold now"):
            assert word in everything, word
        assert not wrong, "\n".join(map(repr, wrong))
    finally:
        s.close()


def detached(url_, s, name, keys_):
    """A customer of the name, detached at the machine, and let go of by the console's timer; its row's why."""
    tenant = tenant_of(s, name)
    assert removal.detach(url_, name.lower().replace(" ", "-"), said(), keys=keys_) == removal.DONE
    api.Timer(s).stores_tick(web.now())
    return tenant, s._directory.customer_row(tenant)["why"]


@needs.zones
def test_the_provider_s_own_pages_are_in_its_time_whoever_is_seated_and_every_other_in_the_customer_s(
        url, tmp_path, clock, capsys, monkeypatch, keys):  # noqa: F811
    """A-2 and A-3: the operator on each of the provider's pages, not entered and then entered into a customer of
    another zone - Europe/Berlin both times, named as the provider's own; the customer's pages in Asia/Muscat."""
    clock.t = web.seconds(when(60))
    p = provider_installation(url, clock, capsys)
    s, op, key, application = p["store"], p["op"], p["key"], p["app"]
    try:
        alpha = s.tenant_named("Alpha organisation")
        zone_set(s, alpha, "Asia/Muscat")
        s.provider_time_set("Europe/Berlin", 0, web.now(), "op-one", lambda before: "time set")
        _beta, why = detached(url, s, "Beta organisation", keys)
        states(url, s, alpha, application, op, tmp_path, monkeypatch)
        s.finding(store.PASS_KIND, alpha, "fault", when(33))
        state_given(application, tmp_path)
        wrong, offset = [], expected(web.now(), BERLIN)[-6:]

        def judged(path, page, status=200):
            assert page.status_code == status, (path, page.status_code)
            wrong.extend(left_in(path, page.text, BERLIN, kept_words(s, None)))
            if page.text.count(escaped(words.times_shown("Europe/Berlin", offset, True))) != 1:
                wrong.append((path, "its zone's line is not the provider's"))
        for entered in (False, True):
            for path in PROVIDER:
                judged(("entered: " if entered else "") + path, op.get(path))
            for given, said_, _at in refused_certificates():
                judged(said_.__name__, op.post("/installation", data=dict(given, form=form_of(op.get(
                    "/installation")), mine=PASSWORD, code=code_now(key))), 400)
                clock.t += web.STEP   # the next code is of a step not taken
            report_ = op.get("/provider/reports?span=day&on=" + DAY).text
            if spoken(BERLIN, words.customer_detached, store.detached_at(why), store.let_go_at(why)) not in report_:
                wrong.append(("the provider's report", "its detached row"))
            if not entered:
                form = form_of(op.get("/provider"))
                assert op.post("/provider", data={"form": form, "act": "enter", "role": "auditor", "tenant": alpha,
                                                  "reason": "a ticket"}).headers["location"] == "/overview"
        for path in ORGANISATION:
            page = op.get(path)
            assert page.status_code == (404 if path == "/password" else 200), path   # an operator has none there
            if page.status_code == 404:
                continue
            wrong += left_in(path, page.text, MUSCAT, kept_words(s, alpha) + [
                '{"kind": "watch", "time": "%s"}' % when(3)])
            said_once(page.text, "Asia/Muscat", "+04:00")
        assert not wrong, "\n".join(map(repr, wrong))
    finally:
        s.close()


def test_every_page_of_the_console_is_among_those_read(tmp_path):
    """A-3: a page added to the console and not read by the two tests above fails here."""
    with store.make(fx.sqlite_url(tmp_path)) as s:
        routes = {r.path for r in web.app(s).console.routes() if "GET" in r.methods}
    read = {path.partition("?")[0] for path in ORGANISATION + PROVIDER}
    assert routes - set(NO_PAGE) == read and set(NO_PAGE) <= routes


# --- A-1: each group's words, by a form made here; the file that leaves the same ------------------------------------------

@needs.zones
def test_the_timer_s_words_are_in_the_zone_on_each_page_and_in_utc_in_the_report_s_file(url, tmp_path, clock):
    s, tenant, application, c = console(url, clock)
    try:
        organisation(s, tmp_path, "alpha", tenant=tenant)
        s.silences(tenant, when(45))
        zone_set(s, tenant, "Asia/Muscat")
        old = (words.timer_old, when(45), words.ago(15 * 60))
        asked_ = {"kind": "sight", "grain": "day", "first": DAY, "last": DAY}
        for path in ("/fleet", "/findings", "/timeline?name=" + ENDPOINT,
                     "/reports?" + "&".join("%s=%s" % kv for kv in asked_.items())):
            assert spoken(MUSCAT, *old) in c.get(path).text, path
        given = c.post("/reports/file", data=dict(asked_, form=form_of(c.get("/reports"))))
        assert given.status_code == 200 and given.headers["content-type"].startswith("text/csv")
        text = given.content.decode("utf-8")
        assert words.timer_old(*old[1:]) in text and "+04:00" not in text   # decision 8: the file as before
    finally:
        s.close()


@needs.zones
def test_an_installation_s_finding_at_a_page_s_head_and_a_search_at_its_bound_are_in_the_zone(url, tmp_path, clock,
                                                                                              monkeypatch):
    s, tenant, application, c = console(url, clock)
    try:
        organisation(s, tmp_path, "alpha", tenant=tenant)
        zone_set(s, tenant, "Asia/Muscat")
        s.finding(store.PASS_KIND, tenant, "fault", when(33))
        assert spoken(MUSCAT, words.installation_finding, "alpha-organisation", store.WHY["fault"], when(33), when(33),
                      store.PASS_KIND) in c.get("/fleet").text
        monkeypatch.setattr(store, "SEARCH_ASKED", 2)
        assert spoken(MUSCAT, words.search_bounded, 2, when(14)) in searched(c, words="summary").text
    finally:
        s.close()


@needs.zones
def test_a_collection_s_words_are_in_the_zone_on_its_case_s_page_and_as_before_in_the_export(url, tmp_path, clock):
    """A-1: silence, empty, older - under a span shown in the zone; the export's collections hold the words as they
    were, in UTC."""
    s, tenant, application, c = console(url, clock)
    try:
        seeded(s, tenant, tmp_path)
        collections_made(url, s, tenant)
        zone_set(s, tenant, "Asia/Muscat")
        page = c.get("/case?n=1").text
        silence, empty, older = OUTCOMES[1], OUTCOMES[2], OUTCOMES[0]
        assert spoken(MUSCAT, lambda a, b: words.collect_said(dict(silence, **{"from": a, "to": b})), when(3),
                      when(4)) in page
        assert spoken(MUSCAT, lambda a, b: words.collect_said(dict(empty, before=a, after=b)), when(1),
                      when(9)) in page
        assert spoken(MUSCAT, lambda a: words.collect_said(dict(older, first=a)), when(1)) in page
        for entry in OUTCOMES[3:]:   # the others as they were
            assert escaped(words.collect_said(entry)) in page, entry
        data = case.made(s, tenant, 1, "alpha-admin", web.now())["data"]
        given = zipfile.ZipFile(io.BytesIO(data)).read("raqib2-case-1/collections.jsonl").decode("ascii")
        assert [json.loads(row)["said_words"] for row in given.splitlines()][0] == [
            words.collect_said(entry) for entry in OUTCOMES]
    finally:
        s.close()


@needs.zones
def test_a_reading_token_s_hour_and_a_certificate_refused_are_in_the_zone(url, tmp_path, clock):
    s, tenant, application, c = console(url, clock)
    try:
        organisation(s, tmp_path, "alpha", tenant=tenant)
        zone_set(s, tenant, "Asia/Muscat")
        token, _id = made_token(s, tenant)
        assert asked(api_client(application), token, "alarms").status_code == 200
        hour = s.read_tokens(tenant, web.now())[0]["hour"]
        assert spoken(MUSCAT, lambda at: words.read_hour_said(dict(hour, hour=at)), hour["hour"]) in c.get(
            "/settings").text
        state_given(application, tmp_path)
        for given, said_, at in refused_certificates():
            got = c.post("/installation", data=dict(given, form=form_of(c.get("/installation")), mine=PASSWORD))
            assert got.status_code == 400 and spoken(MUSCAT, said_, 1, at) in got.text, said_.__name__
            with pytest.raises(installation.Refused) as refused:   # at the machine, the words as before
                if given["act"] == "pair":
                    installation.judged(given["certificate"].encode("ascii"), installation.key_read(
                        given["key"].encode("ascii")), web.seconds(web.now()))
                else:
                    installation.authority_read(given["authority"].encode("ascii"), web.seconds(web.now()))
            assert str(refused.value) == said_(1, at)
    finally:
        s.close()


@needs.zones
def test_the_provider_s_file_holds_the_detached_row_s_words_as_before(url, tmp_path, clock, capsys, keys):  # noqa: F811
    clock.t = web.seconds(when(60))
    p = provider_installation(url, clock, capsys)
    s, op = p["store"], p["op"]
    try:
        s.provider_time_set("Europe/Berlin", 0, web.now(), "op-one", lambda before: "time set")
        _beta, why = detached(url, s, "Beta organisation", keys)
        given = op.post("/provider/reports/file", data={"form": form_of(op.get("/provider/reports")), "span": "day",
                                                        "on": DAY})
        assert given.status_code == 200
        assert words.customer_detached(store.detached_at(why), store.let_go_at(why)) in given.content.decode("utf-8")
        assert spoken(BERLIN, words.customer_detached, store.detached_at(why), store.let_go_at(why)) in op.get(
            "/provider/reports?span=day&on=" + DAY).text
    finally:
        s.close()


# --- A-4: a zone not read, said in the journal once for each kind of failure -----------------------------------------------

@needs.zones
def test_a_zone_that_could_not_be_read_is_said_in_the_journal_once_for_each_kind_and_names_no_customer(
        url, clock, caplog, monkeypatch):
    s, tenant, application, c = console(url, clock)
    try:
        zone_set(s, tenant, "Asia/Muscat")
        caplog.set_level(logging.INFO, logger="raqib2.server.web")
        faults = {"StoreError": store.StoreError("not read for Alpha organisation"), "KeyError": KeyError(tenant)}
        for kind in ("StoreError", "KeyError", "StoreError"):
            def unread(self, _tenant, exc=faults[kind]):
                raise exc
            monkeypatch.setattr(type(s), "tenant_time", unread)
            for path in ("/record", "/fleet"):
                assert escaped(words.TIME_ZONE_UNREAD) in c.get(path).text
        lines = [r.getMessage() for r in caplog.records if r.name == "raqib2.server.web"]
        for kind in faults:
            assert lines.count(words.LOG_ZONE_UNREAD % kind) == 1, lines
        assert not any(tenant in line or "Alpha" in line or "Muscat" in line for line in lines), lines
    finally:
        s.close()


# --- A-5: the page's line, the reports' words and README's list are true ----------------------------------------------------

def test_the_page_s_line_says_what_is_shown_and_that_a_kept_line_s_time_stands_in_utc():
    for provider in (False, True):
        line = words.times_shown("Asia/Muscat", "+04:00", provider)
        assert "beside" not in line and "each with its offset" in line and "kept and sent in UTC" in line
        assert "stands as it was written, in UTC" in line and "Asia/Muscat (+04:00 now)" in line
        assert ("the provider's own" in line) == provider and ("the organisation's own" in line) != provider
    assert "stands as it was written, in UTC" in words.TIME_ZONE_UNREAD
    assert "every page shows its times in that zone too" not in words.REPORT_OTHER_PAGES
    assert "but its days" in words.REPORT_OTHER_PAGES


def test_readme_says_what_is_shown_and_what_stands_in_utc():
    with open(os.path.join(ROOT, "README.md"), encoding="utf-8") as handle:
        readme = " ".join(handle.read().split())
    assert "Not yet in the zone, and still written in UTC with their Z" not in readme
    for said_ in ("whoever is seated, an operator entered into a customer too",
                  "a collection's words of what was not given", "the row of a customer detached on the provider's report",
                  "one line for each kind of failure for the life of the console"):
        assert said_ in readme, said_


# --- A-6: what leaves, what is chained, a span typed, and the walk ----------------------------------------------------------

def leaving(s, tenant):
    """Every line an output would send of what the store holds now, in each form and to each kind of place, by the
    output's own making (output.made) of the store's own rows."""
    row = s.output(tenant)
    lines = []
    for which, rows in enumerate((s.output_events(tenant), s.output_findings(tenant), s.output_record(tenant))):
        assert rows, which
        for one in rows:
            for form in (store.FORM_PRESENT, store.FORM_OCSF, "cef"):
                for kind in ("collector", store.KIND_RECEIVER):
                    if which == 2 and form != store.FORM_PRESENT:
                        continue
                    made = output.made(which, one, "same-host.example", dict(row, form=form, kind=kind))[0]
                    lines.append(made if isinstance(made, bytes) else json.dumps(made, sort_keys=True).encode())
    return lines


@needs.zones
def test_what_leaves_by_an_output_is_the_same_bytes_under_two_zones_truly_set(url, tmp_path, clock):
    """A-6 (T-3): the organisation's zone set in its store to one and then the other, its page read in that zone each
    time, and the lines the output makes of its rows compared: the same bytes."""
    s, tenant, application, c = console(url, clock)
    try:
        seeded(s, tenant, tmp_path)
        s.silences(tenant, when(20)), s.silences(tenant, when(45))
        s.output_set(tenant, fx.output_settings(beginning=True), when(50), ("alpha-admin", "output set"))
        zone_set(s, tenant, "UTC", at=when(51))
        got = {}
        for zone, tz in (("UTC", UTC), ("Asia/Muscat", MUSCAT)):
            fx.tamper(url, lambda st: st.update(st.TENANT_TIME).where(st.TENANT_TIME.c.tenant == tenant).values(
                zone=zone))
            assert left_in("/record", c.get("/record").text, tz, kept_words(s, tenant)) == []
            assert expected(when(50), tz) in c.get("/record").text
            got[zone] = leaving(s, tenant)
        assert got["UTC"] == got["Asia/Muscat"] and len(got["UTC"]) > 30
        assert not any(b"+04:00" in line for line in got["Asia/Muscat"])
    finally:
        s.close()


@needs.zones
def test_a_line_of_the_record_written_while_a_zone_is_set_holds_the_utc_form_and_its_digest(url, tmp_path, clock):
    """A-6 (T-4): a timeline opened by a span typed with its offset, the zone set - its line holds the span in the one
    UTC form, its digest is its own bytes', and the record agrees with itself."""
    s, tenant, application, c = console(url, clock)
    try:
        organisation(s, tmp_path, "alpha", tenant=tenant)
        zone_set(s, tenant, "Asia/Muscat")
        page = c.get("/timeline?name=%s&since=2026-11-28T14:00:00%%2B04:00&until=2026-11-28T15:00:00%%2B04:00" % ENDPOINT)
        assert page.status_code == 200
        entry = s.record(tenant, newest=True, limit=1)[0]
        assert "from 2026-11-28T10:00:00.000Z to 2026-11-28T11:00:00.000Z" in entry["what"]
        assert "+04:00" not in entry["line"] and KEPT.fullmatch(entry["at"])
        assert hashlib.sha256(entry["line"].encode("utf-8")).hexdigest() == entry["digest"]
        assert json.loads(entry["line"])["what"] == entry["what"] and s.record_check(tenant) == []
        assert entry["what"] in html.unescape(c.get("/record").text)   # shown as it was written
    finally:
        s.close()


@needs.zones
def test_a_collection_s_span_is_typed_with_its_offset_or_in_utc_and_with_neither_is_refused(url, tmp_path, clock):
    """A-6 (T-5): the collection's form says both ways by the organisation's present offset; a span with an offset and
    one of UTC name the same instants in the kept row; one with neither is refused, nothing asked."""
    s, tenant, application, c = console(url, clock)
    try:
        seeded(s, tenant, tmp_path)
        zone_set(s, tenant, "Asia/Muscat")
        page = c.get("/case?n=1")
        assert "UTC, as 2026-11-28T10:00:00.000Z, or a time with its own offset, as 2026-11-28T14:00:00+04:00" in (
            html.unescape(page.text))

        def ask(since, until):
            return c.post("/case", data={"form": form_of(c.get("/cases")), "case": "1", "act": "collect",
                                         "endpoint": ENDPOINT, "since": since, "until": until,
                                         "reason": "a reason to read", "mine": PASSWORD})
        for wrong in (("2026-11-28T14:00:00", "2026-11-28T14:30:00"), ("2026-11-28 14:00:00 +04:00", when(30))):
            refused = ask(*wrong)
            assert refused.status_code == 400 and escaped(words.COLLECT_SPAN_WRONG) in refused.text, wrong
            assert s.collections(tenant, 1) == []
        for span in (("2026-11-28T14:00:00+04:00", "2026-11-28T14:30:00.000+04:00"), (when(0), when(30))):
            assert ask(*span).status_code == 200, span
        assert [(r["since"], r["until"]) for r in s.collections(tenant, 1)] == [(when(0), when(30))] * 2
        lines = [r for r in recorded(s, tenant) if "collection" in r]
        assert lines and not any("+04:00" in line for line in lines)
    finally:
        s.close()


OWN_NAMES = {   # a time of the store's own columns printed under its name by words, and why it is not outside the way
    ("accounts.html", "r.bound"): "given to words that say whether it is bound, never when",
    ("settings.html", "r.hour"): "words that hold the hour, made by the one way (web.read_shown)"}


def outside_told(expression):
    """An expression with each call of told(...) taken out whole, its parentheses balanced."""
    out, rest = "", expression
    while "told(" in rest:
        head, _call, rest = rest.partition("told(")
        out, depth = out + head, 1
        for n, ch in enumerate(rest):
            depth += {"(": 1, ")": -1}.get(ch, 0)
            if depth == 0:
                rest = rest[n + 1:]
                break
    return out + rest


def walked(expressions):
    """The expressions that print a kept time outside the one way: marked (kept) but given to no words (told), or by a
    name of a time - the list's, or one of the store's own columns of a time - through neither filter."""
    names = set(TIME_NAMES) | {c.name for t in store.metadata.sorted_tables + store.directory_metadata.sorted_tables
                               for c in t.columns if getattr(c.type, "length", None) == store.TIME}
    wrong = []
    for name, expression in expressions:
        plain = re.sub(r"\"[^\"]*\"|'[^']*'", "", expression)
        bare = outside_told(plain)
        if re.search(r"\|\s*kept\b", bare):
            wrong.append((name, expression.strip()))
        plain = re.sub(r"[A-Za-z_][A-Za-z_0-9.]*\|(?:when|kept)\b(?:\([^()]*\))?", "", plain)
        for dotted in re.findall(r"[A-Za-z_][A-Za-z_0-9]*(?:\.[A-Za-z_][A-Za-z_0-9]*)*", plain):
            if dotted.split(".")[-1] in names and not dotted.startswith("w.") and (
                    name, dotted) not in NOT_KEPT and (name, dotted) not in OWN_NAMES:
                wrong.append((name, expression.strip()))
    return wrong


def test_the_walk_refuses_a_kept_time_marked_and_told_to_no_words_and_knows_the_store_s_own_names():
    """A-6 (T-6): the walk refuses `|kept` outside told(), which would show the time raw, and knows a time by the names
    of the store's own columns beside the list's; each exemption is named and is still a place of the templates."""
    assert walked(printed()) == []
    for planted in ("r.made|kept", 'r.made|kept("-")', "told(w.silent_since, r.made|kept) ~ r.made|kept", "r.made",
                    "r.engine_time", "f(r.passed)"):
        assert walked([("planted.html", planted)]) == [("planted.html", planted)], planted
    for right in ("r.made|when", 'r.made|when("")', "told(w.notices_made, r.count, r.since|kept(\"-\"))", "r.name"):
        assert walked([("planted.html", right)]) == [], right
    used = {(n, d) for n, e in printed() for d in re.findall(r"[A-Za-z_][A-Za-z_0-9.]*", e)}
    assert set(OWN_NAMES) <= used
