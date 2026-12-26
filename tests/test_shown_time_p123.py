"""ADR-0025 Amendment B (P12.3): what leaves is text, as before a time was shown in a zone - the reading API's report
asked while the server's timer is late, its answer byte for byte under two zones, and each kind the API has (B-1);
every road that leaves - the API's kinds, an output's forms, a case's export, each report's file - made of text alone,
in the states that show a time in words on a page (B-2); the unit's own certificate, never marked as a time not read
(B-3); a time typed given back in its field as it was typed (B-4); a zone not read said in the journal of the
provider's own and of one this server does not know, and README's list of what leaves (B-5). On SQLite and on each
database RAQIB2_TEST_DATABASES names."""

import contextlib
import csv
import html
import io
import json
import logging
import os
import re

import pytest

import needs
import server_fixtures as fx
from raqib2.server import installation, output, reading, report, shown, store, web, words
from test_installation import Made, acted, confirmed, page_of
from test_installation import console as console_serving
from test_investigation import console, next_page, organisation, searched, when
from test_reading import api_client, asked
from test_server_provider import provider_installation
from test_server_web import PASSWORD, add_account, clock, escaped, fast_digests, form_of, sign_in  # noqa: F401
from test_shown_time import KEPT, MUSCAT, UTC, made_token, shown_in, whats, zone_set
from test_shown_time_p122 import DAY, ENDPOINT, detached, leaving, spoken, states
from test_stores_p103 import keys  # noqa: F401

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LATE = words.timer_old(when(45), words.ago(15 * 60))   # the timer's words as text: its last pass in the kept form


@pytest.fixture(params=fx.PARAMS, ids=fx.IDS)
def url(request, tmp_path):
    yield from fx.database(request.param, tmp_path)


def zoned(url_, tenant, zone):
    """The zone changed in its row alone: no line of the record between two answers compared."""
    fx.tamper(url_, lambda st: st.update(st.TENANT_TIME).where(st.TENANT_TIME.c.tenant == tenant).values(zone=zone))


def late(s, tenant):
    """The server's timer late at the tests' now (when(60)): its last pass at when(45), past its allowance."""
    s.silences(tenant, when(45))


# --- B-1: the reading API's report while the timer is late, as it was before P12 -------------------------------------

@needs.zones
def test_the_api_s_report_while_the_timer_is_late_says_that_silence_is_not_judged_byte_for_byte_under_two_zones(
        url, tmp_path, clock):
    """B-1 (M-1): the whole answer made here from the words alone, its timer's words holding the kept form in UTC,
    and compared by its bytes under two zones truly set: the zone it was cut by is the one thing that differs."""
    s, tenant, application, c = console(url, clock)
    try:
        organisation(s, tmp_path, "alpha", tenant=tenant)
        late(s, tenant)
        token, _id = made_token(s, tenant)
        api = api_client(application)
        zone_set(s, tenant, "UTC")
        for zone in ("UTC", "Asia/Muscat"):
            zoned(url, tenant, zone)
            got = asked(api, token, "reports", {"report": "sight", "grain": "period", "first": DAY, "last": DAY})
            seen = {"blind": 0, "past": 14, "silent": 1, "silent_minutes": 60}   # silent since its one beat, at when(0)
            row = [DAY, DAY, 0, 0, 1, 0, 1, 0, 0, 14, 1, 60, words.REPORT_NOT_OVER]
            columns = [words.REPORT_FROM, words.REPORT_TO] + [words.REPORT_COUNTS[n] for n in (
                "enrolled", "gaps", "holes", "unwritten", "breaks", "digests")] + list(words.REPORT_SIGHT_COLUMNS) + [
                words.REPORT_SAID]
            made = {"kind": "reports", "report": "sight", "zone": zone, "week_begins": store.WEEKDAYS[0],
                    "grain": "period", "first": DAY, "last": DAY,
                    "span": words.report_span_said(DAY, DAY, "period", zone, 0),
                    "said": [words.REPORT_KEPT_STORED, words.REPORT_NOT_SENT, words.REPORT_NO_HEARTBEAT,
                             words.report_blind_now(0, 1)],
                    "sight": words.report_sight_said(seen), "timer": LATE,
                    "tables": [{"title": words.REPORT_BY_TIME, "columns": columns, "rows": [row],
                                "others": words.READ_UNSAID["others"], "note": words.READ_UNSAID["note"],
                                "refused": words.READ_UNSAID["refused"]}]}
            assert got.status_code == 200, got.content
            assert got.content == json.dumps(made, ensure_ascii=True, separators=(",", ":")).encode("ascii"), zone
        assert "silence is not being judged" in LATE and when(45) in LATE
    finally:
        s.close()


def every_answer(api, token):
    """Every kind the API has, asked for its list - each report of the six, and a cut of each grain - and for one of
    each kind that is given by its number: {what was asked: its bytes}, all given (200)."""
    asks = {kind: [{}] for kind in reading.KINDS}
    asks["timeline"] = [{"endpoint": ENDPOINT}]
    asks["reports"] = [{"report": kind, "grain": "period", "first": DAY, "last": DAY} for kind in report.KINDS] + [
        {"report": "alarms", "grain": grain, "first": DAY, "last": DAY} for grain in report.GRAINS] + [
        {"report": "sight"}]   # the default span, which reaches now
    got = {}
    for kind, bodies in asks.items():
        for body in bodies:
            got["%s %s" % (kind, sorted(body.items()))] = asked(api, token, kind, body)
    for kind in reading.ONE:   # one of each, by a number its own list gave
        first = got["%s []" % kind].json()["rows"][0]
        got[kind + "/one"] = asked(api, token, kind, number=first.get("order", first.get("number")))
    assert {w: r.status_code for w, r in got.items()} == dict.fromkeys(got, 200)
    return {w: r.content for w, r in got.items()}


@needs.zones
def test_every_kind_the_api_has_answers_the_same_bytes_under_two_zones_in_the_states_that_show_a_time_in_words(
        url, tmp_path, clock, monkeypatch):
    """B-1: each kind's list and one of each by its number, under two zones truly set, with the timer late, a silence
    not judged before it, a collection of each outcome and a token used: the same bytes - but the name of the zone a
    report was cut by, which it says."""
    s, tenant, application, c = console(url, clock)
    try:
        zone_set(s, tenant, "UTC", at=when(40))
        states(url, s, tenant, application, c, tmp_path, monkeypatch)
        token, _id = made_token(s, tenant, name="two-zones")
        api, got = api_client(application), {}
        for zone, tz in (("UTC", UTC), ("Asia/Muscat", MUSCAT)):
            zoned(url, tenant, zone)
            assert spoken(tz, words.timer_old, when(45), words.ago(15 * 60)) in c.get("/fleet").text   # truly set
            got[zone] = every_answer(api, token)
        assert set(got["UTC"]) == set(got["Asia/Muscat"])
        for what, answer in got["UTC"].items():
            other = got["Asia/Muscat"][what]
            assert b"+04:00" not in other, what
            assert (other.replace(b"Asia/Muscat", b"UTC") if what.startswith("reports") else other) == answer, what
            if what.startswith("reports"):
                assert json.loads(answer)["timer"] == json.loads(other)["timer"] == LATE, what
    finally:
        s.close()


@needs.zones
def test_a_report_made_is_text_and_the_page_alone_asks_the_shown_form(url, tmp_path, clock):
    """B-1: who makes a report is given text, whoever it is; the page's road asks the shown form, and has it."""
    s, tenant, application, c = console(url, clock)
    try:
        organisation(s, tmp_path, "alpha", tenant=tenant)
        late(s, tenant)
        zone_set(s, tenant, "Asia/Muscat")
        t = store.millis(web.now())
        span = report.span_of("day", DAY, DAY, "Asia/Muscat", 0, t)
        got = report.made(s, tenant, "sight", span, t, "", "", web.now())
        assert type(got["timer"]) is str and got["timer"] == LATE
        page = c.get("/reports?kind=sight&grain=day&first=%s&last=%s" % (DAY, DAY))
        assert spoken(MUSCAT, words.timer_old, when(45), words.ago(15 * 60)) in page.text
    finally:
        s.close()


# --- B-2: every road that leaves, made of text alone -----------------------------------------------------------------

PLAIN = (str, bytes, int, float, bool, type(None))   # text, a count, a yes or no: the very types, no kind of them


def not_text(value, where=""):
    """What in a thing given to a maker of what leaves is no plain text, count or word: [(where, its type's name)]."""
    if type(value) is dict:
        return [w for k, v in value.items() for w in not_text(k, where + ".key") + not_text(v, "%s.%s" % (where, k))]
    if type(value) in (list, tuple):
        return [w for n, v in enumerate(value) for w in not_text(v, "%s[%d]" % (where, n))]
    return [] if type(value) in PLAIN else [(where, type(value).__name__)]


class Heard:
    """What a road that leaves gave to the makers of its bytes: how many things, and what of them was not text."""

    def __init__(self):
        self.given, self.wrong = 0, []


def hearing(heard, name, made):
    """ADR-0025 C-2: the making of an object of that class of the showing way heard, and done as before."""
    def new(cls, *args):
        heard.wrong.append((name, "made", "", made.__name__))
        return str.__new__(cls, *args)
    return new


@contextlib.contextmanager
def road(monkeypatch, name):
    """While a road that leaves runs: each thing given to JSON's writer and to CSV's, and each cell given to a report's
    file, judged by its very type; and each object of the showing way made there told as wrong, at its own making
    (ADR-0025 C-2) - Told, Kept and the markup of a time (Html), whether the filters of shown.py made it or it was made
    directly, wherever its class was imported. What it does not hear: an object made before the road ran and only
    carried through it, unless it reaches one of those makers; and words of the showing way already turned into text."""
    heard = Heard()

    def judge(what, value):
        heard.given += 1
        heard.wrong += [(name, what) + w for w in not_text(value)]
    dumps, cleaned, writer = json.dumps, report.cleaned, csv.writer

    def dumped(value, *args, **kwargs):
        judge("json", value)
        return dumps(value, *args, **kwargs)

    def cell(value, said):
        judge("cell", value)
        return cleaned(value, said)

    def writing(handle, *args, **kwargs):
        real = writer(handle, *args, **kwargs)

        class Judged:
            def writerow(self, row):
                judge("csv", list(row))
                return real.writerow(row)

            def writerows(self, rows):
                rows = [list(r) for r in rows]
                judge("csv", rows)
                return real.writerows(rows)
        return Judged()

    def told(self, said, *given):
        heard.wrong.append((name, "made", "", "Told"))
        self.said, self.given = said, given

    def kept(value, otherwise=None):
        heard.wrong.append((name, "made", "", "Kept"))
        return value or otherwise
    with monkeypatch.context() as m:
        m.setattr(json, "dumps", dumped)
        m.setattr(report, "cleaned", cell)
        m.setattr(csv, "writer", writing)
        m.setattr(shown.Told, "__init__", told)
        for made in (shown.Kept, shown.Html):   # C-2: a text's own kind is made by its class's __new__, and no function
            m.setattr(made, "__new__", hearing(heard, name, made), raising=False)
        for where in (shown, web, report, installation):
            if hasattr(where, "kept"):
                m.setattr(where, "kept", kept)
        yield heard
    assert heard.given, "nothing was given to a maker of what leaves: " + name


def test_the_judge_of_what_leaves_tells_an_object_of_the_showing_way_from_text():
    """The judge itself: a time given to words, and words that hold one, are not text, wherever they stand."""
    for wrong in (web.Kept(when(1)), web.Told(words.silent_since, web.Kept(when(1))), web.time_markup(when(1))):
        assert not_text({"a": [1, "b", {"c": wrong}]}) == [(".a[2].c", type(wrong).__name__)]
    assert not_text({"a": [1, 2.5, True, None, "b", ("c", b"d")]}) == []


MAKINGS = {"told in words": lambda: web.Told(words.silent_since, "a time"), "a time given to words": lambda: web.Kept(
    when(1)), "a time given by shown.py's own name": lambda: shown.Kept(when(1)), "by the filter": lambda: web.kept(
    when(1)), "the markup of a time": lambda: web.time_markup(when(1)), "markup itself": lambda: shown.Html("made")}


@pytest.mark.parametrize("how", sorted(MAKINGS))
def test_the_guard_of_a_road_that_leaves_hears_every_making_of_an_object_of_the_showing_way(monkeypatch, how):
    """ADR-0025 C-2 (T-1): each making, the one made directly too, though nothing of it is given to a maker of what
    leaves; and once the road has ended the classes make as before."""
    with road(monkeypatch, "a made-up road") as heard:
        json.dumps({"a": 1})
        assert heard.wrong == []
        MAKINGS[how]()
    assert heard.wrong and all(w[:2] == ("a made-up road", "made") for w in heard.wrong)
    assert str(shown.Kept(when(1))) == when(1) and str(MAKINGS[how]()) and len(heard.wrong) <= 2


@needs.zones
def test_every_road_that_leaves_an_organisation_is_made_of_text_alone(url, tmp_path, clock, monkeypatch):
    """B-2: each kind of the API, each form of the output (its trial too), a case's export and each report's file, by
    the road that gives it, in the states that show a time in words on a page."""
    s, tenant, application, c = console(url, clock)
    try:
        zone_set(s, tenant, "Asia/Muscat", at=when(40))
        states(url, s, tenant, application, c, tmp_path, monkeypatch)
        s.output_set(tenant, fx.output_settings(beginning=True), when(50), ("alpha-admin", "output set"))
        token, _id = made_token(s, tenant, name="leaving")
        api, wrong = api_client(application), []
        with road(monkeypatch, "the API") as heard:
            answers = every_answer(api, token)
        wrong += heard.wrong
        assert any(LATE.encode("ascii") in a for a in answers.values())
        with road(monkeypatch, "the output") as heard:
            lines = leaving(s, tenant)
            row = s.output(tenant)
            for form in store.OUTPUT_FORMS:
                for kind in (store.KIND_COLLECTOR, store.KIND_RECEIVER):
                    lines.append(output.trial_made(web.now(), dict(row, form=form, kind=kind)))
        wrong += heard.wrong
        assert lines and all(type(line) is bytes for line in lines)
        form = {"form": form_of(c.get("/case?n=1")), "case": "1", "mine": PASSWORD}
        with road(monkeypatch, "a case's export") as heard:
            given = c.post("/case/export", data=form)
        wrong += heard.wrong
        assert given.status_code == 200 and given.headers["content-type"] == "application/zip"
        for kind in report.KINDS:
            asked_ = {"kind": kind, "grain": "day", "first": DAY, "last": DAY}
            value = form_of(c.get("/reports"))
            with road(monkeypatch, "the file of " + kind) as heard:
                file = c.post("/reports/file", data=dict(asked_, form=value))
            wrong += heard.wrong
            assert file.status_code == 200 and file.headers["content-type"].startswith("text/csv"), kind
            head = dict(r for r in csv.reader(io.StringIO(file.content.decode("utf-8"))) if len(r) == 2)
            assert head[words.FILE_TIMER] == LATE and "+04:00" not in file.content.decode("utf-8"), kind
        assert wrong == []
    finally:
        s.close()


@needs.zones
def test_the_provider_s_file_is_made_of_text_alone_its_detached_row_too(url, tmp_path, clock, capsys, monkeypatch,
                                                                        keys):  # noqa: F811
    clock.t = web.seconds(when(60))
    p = provider_installation(url, clock, capsys)
    s, op = p["store"], p["op"]
    try:
        s.provider_time_set("Europe/Berlin", 0, web.now(), "op-one", lambda before: "time set")
        _beta, why = detached(url, s, "Beta organisation", keys)
        value = form_of(op.get("/provider/reports"))
        with road(monkeypatch, "the provider's file") as heard:
            given = op.post("/provider/reports/file", data={"form": value, "span": "day", "on": DAY})
        assert given.status_code == 200 and heard.wrong == []
        assert words.customer_detached(store.detached_at(why), store.let_go_at(why)) in given.content.decode("utf-8")
    finally:
        s.close()


# --- B-3: a value that is no kept time is shown as today -------------------------------------------------------------

@needs.zones
def test_the_unit_s_own_certificate_is_never_marked_as_a_time_not_read(url, tmp_path, clock, monkeypatch):
    """B-3 (Q-12): endpoints enrolled, a certificate of the unit's own and no trust kept - and, after a change, the same
    word kept: shown as today in what was handed, in the table of the trusts kept and in the list to let one go."""
    monkeypatch.setattr(installation, "anchors_of_server", lambda: [])
    own = Made()
    s = store.make(url)
    try:
        tenant = store.new_tenant_id()
        s.tenant_add(tenant, "Alpha organisation", web.now())
        add_account(s, tenant, "alpha-admin", "administrator")
        for n in range(3):
            s.endpoint_heard(tenant, "ep%d.example" % n, fx.ENGINE_VERSION, "none", [], web.now())
        zone_set(s, tenant, "Asia/Muscat")
        c = page_of(console_serving(tmp_path, s, own))
        assert sign_in(c, "Alpha organisation", "alpha-admin").status_code == 303
        unit, marked = escaped(words.HANDED_UNIT), escaped(words.TIME_AS_KEPT)
        ways = {way: escaped(said) for way, said in words.TRUST_WAYS.items()}
        page = c.get("/installation").text
        assert marked not in page and "<li>%s - %s" % (ways["self"], unit) in page
        change = acted(c, act="trust", trust="store")
        assert confirmed(c, change, act="trust", trust="store").status_code == 200
        kept = installation.settings_read(str(tmp_path / "state"))["handed"]
        assert [e["since"] for e in kept] == [words.HANDED_UNIT]   # kept as today
        page = c.get("/installation").text
        assert marked not in page
        assert "<li>%s - %s" % (ways["self"], unit) in page and '<td class="time">%s</td>' % unit in page
        assert re.search(r"<option value=\"[0-9a-f]{32}\">[^<]* - %s</option>" % re.escape(unit), page)
        assert "<li>%s - <time datetime=" % ways["store"] in page   # the one handed now, by its time, in the zone
        shown_in(page, MUSCAT, whats(s, tenant))
    finally:
        s.close()


# --- B-4: a time typed is given back in its field as it was typed ----------------------------------------------------

def fields_of(page):
    """The span's two fields as the page gives them back."""
    return tuple(html.unescape(re.search(r'<input name="%s" value="([^"]*)"' % n, page.text).group(1))
                 for n in ("since", "until"))


@needs.zones
def test_a_typed_span_is_given_back_in_its_fields_as_it_was_typed_its_offset_with_it(url, tmp_path, clock,
                                                                                     monkeypatch):
    """B-4 (Q-17): on the timeline and the search, by an offset or in UTC - on a page refused past the hour's bound too,
    and on a search's next page, which is still the sealed page of that search (no line of the record)."""
    s, tenant, application, c = console(url, clock)
    try:
        a = organisation(s, tmp_path, "alpha", tenant=tenant)
        zone_set(s, tenant, "Asia/Muscat")
        typed = ("2026-11-28T14:00:00+04:00", "2026-11-28T15:00:00.000+04:00")
        path = "/timeline?name=%s&since=%%s&until=%%s" % a["endpoint"]
        for given in (typed, (when(0), when(60)), ("2026-11-28T06:30:00-03:30", when(60))):
            page = c.get(path % tuple(t.replace("+", "%2B") for t in given))
            assert page.status_code == 200 and fields_of(page) == given, given
            page = searched(c, since=given[0], until=given[1], words="summary")
            assert page.status_code == 200 and fields_of(page) == given, given
        monkeypatch.setattr(web, "PAGE", 1)
        first = searched(c, since=typed[0], until=typed[1], words="Same")
        first = first if 'class="pager"' in first.text else searched(c, since=typed[0], until=typed[1])
        length = len(whats(s, tenant))
        second = next_page(c, first)
        assert second.status_code == 200 and fields_of(second) == typed
        assert len(whats(s, tenant)) == length   # the seal is of the instants: the same search, written once
        with monkeypatch.context() as m:
            m.setattr(web, "READINGS_AN_HOUR", 1)
            page = c.get(path % tuple(t.replace("+", "%2B") for t in typed))
            assert page.status_code == 429 and fields_of(page) == typed
        assert fields_of(c.get("/timeline?name=" + a["endpoint"])) == ("", "")   # by the hours: nothing was typed
        refused = c.get(path % ("2026-11-28T14:00:00", typed[1].replace("+", "%2B")))
        assert refused.status_code == 400 and fields_of(refused) == ("", "")   # refused: never said back, as before
    finally:
        s.close()


# --- B-5: a zone not read, on the provider's own and one not known here; README's list -------------------------------

def zone_lines(caplog):
    said = words.LOG_ZONE_UNREAD.split("%s")[0]
    return [r.getMessage() for r in caplog.records if r.name == "raqib2.server.web" and r.getMessage().startswith(said)]


@needs.zones
def test_a_zone_this_server_does_not_know_is_said_in_the_journal_once_and_names_neither(url, clock, caplog,
                                                                                        monkeypatch):
    s, tenant, application, c = console(url, clock)
    try:
        zone_set(s, tenant, "Asia/Muscat")
        caplog.set_level(logging.INFO, logger="raqib2.server.web")
        assert "+04:00" in c.get("/record").text and zone_lines(caplog) == []
        monkeypatch.setattr(store, "_zones", lambda: frozenset())   # the server's list of zones lost
        for path in ("/record", "/fleet", "/record"):
            page = c.get(path).text
            assert page.count(escaped(words.TIME_ZONE_UNREAD)) == 1 and "+04:00" not in page, path
        assert zone_lines(caplog) == [words.LOG_ZONE_UNREAD % "Refused"]
        assert not any(w in line for line in zone_lines(caplog) for w in (tenant, "Alpha", "Muscat"))
    finally:
        s.close()


@needs.zones
@pytest.mark.parametrize("how", ["not read", "not known here"])
def test_the_provider_s_own_zone_not_read_is_said_on_its_pages_and_in_the_journal_once(url, clock, caplog, capsys,
                                                                                       monkeypatch, how):
    p = provider_installation(url, clock, capsys)
    s, op = p["store"], p["op"]
    try:
        s.provider_time_set("Europe/Berlin", 0, web.now(), "op-one", lambda before: "time set")
        caplog.set_level(logging.INFO, logger="raqib2.server.web")
        assert "Europe/Berlin" in op.get("/provider").text
        if how == "not read":
            real, seen = type(s).provider_time, []

            def unread(self, *args):
                if not seen:   # the page's own read of its zone alone
                    raise store.StoreError("not read")
                return real(self, *args)
            monkeypatch.setattr(type(s), "provider_time", unread)
        else:
            monkeypatch.setattr(store, "_zones", lambda: frozenset())
        for path in ("/provider", "/provider/record", "/provider"):
            page = op.get(path)
            assert page.status_code == 200 and page.text.count(escaped(words.TIME_ZONE_UNREAD)) == 1, path
            shown_in(page.text, UTC, whats(s))
        assert zone_lines(caplog) == [words.LOG_ZONE_UNREAD % ("StoreError" if how == "not read" else "Refused")]
        assert not any("Berlin" in line or "organisation" in line for line in zone_lines(caplog))
    finally:
        s.close()


def test_readme_names_the_reading_api_among_what_leaves_and_the_typed_span_given_back():
    with open(os.path.join(ROOT, "README.md"), encoding="utf-8") as handle:
        readme = " ".join(handle.read().split())
    for said_ in ("the reading API's answers, a report's words in them too", "a report's file, a case's export",
                  "given back in its field as it was typed, its offset with it",
                  "a span as a person typed it, given back in its field",
                  "is never marked as a time not read"):
        assert said_ in readme, said_
    assert KEPT.search(readme)
