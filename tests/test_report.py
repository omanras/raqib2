"""ADR-0018 (P6.1): general reports, with statistics - an organisation's own time (D-21), the six reports, the file, the
provider's report across customers (D-22), their record lines and the store's ninth form. On SQLite and on each database
RAQIB2_TEST_DATABASES names; none skips but where the machine holds no zones (tests/needs.py). Two tenants hold the
same names, rules, programs and case numbers (decision 5).
A test that a cell cannot begin a formula uses a plain cell that begins with one of the marks."""

import ast
import csv
import datetime
import inspect
import io
import os

import pytest

import needs
import server_fixtures as fx
from raqib2 import cli
from raqib2.server import report, store, web, words
from test_investigation import console, organisation, recorded, when
from test_server_provider import provider_installation
from test_server_web import client, clock, escaped, fast_digests, form_of  # noqa: F401

REPORT_PY = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "raqib2", "server", "report.py")
NOW = when(30, 30)
DAY = "2026-11-28"


@pytest.fixture(params=fx.PARAMS, ids=fx.IDS)
def url(request, tmp_path):
    yield from fx.database(request.param, tmp_path)


def sighted(s, tenant, endpoint):
    """Silent from 10:00 to 10:20 (judged at 10:05, heard again at 10:20); the server absent from 10:05 to 10:30 and
    its hold to 10:36; its timer's last pass at 10:30."""
    s.endpoint_heard(tenant, endpoint, fx.ENGINE_VERSION, "p-1", [], when(0))
    s.silences(tenant, when(5))
    s.heard(tenant, endpoint, when(20))
    s.silences(tenant, when(30))


def span(grain="day", first=DAY, last=DAY, zone="Asia/Muscat", week=6, now=NOW):
    return report.Span(grain, datetime.date.fromisoformat(first), datetime.date.fromisoformat(last), zone, week,
                       store.millis(now))


def table(got, title):
    return next(t for t in got["tables"] if t["title"] == title)


def rows_of(t):
    return {r[0]: r[1] for r in t["rows"]}


# --- decision 11 (D-21): the organisation's own time -------------------------------------------------------------

@needs.zones
def test_days_weeks_and_months_are_the_organisation_s_own_and_a_day_the_clocks_change_is_said():
    muscat = span("day", "2026-11-27", "2026-11-28")
    assert [(p["first"], store._instant_text(p["low"]), store._instant_text(p["high"])) for p in muscat.pieces] == [
        ("2026-11-27", "2026-11-26T20:00:00.000Z", "2026-11-27T20:00:00.000Z"),
        ("2026-11-28", "2026-11-27T20:00:00.000Z", "2026-11-28T20:00:00.000Z")]
    assert [p["over"] for p in muscat.pieces] == [True, False]   # a day not over is marked so
    weeks = span("week", "2026-11-25", "2026-12-08", week=6)   # Sunday: 29 November, 6 December
    assert [(p["first"], p["last"]) for p in weeks.pieces] == [("2026-11-25", "2026-11-28"), ("2026-11-29", "2026-12-05"),
                                                                 ("2026-12-06", "2026-12-08")]
    months = span("month", "2026-01-15", "2026-03-02", zone="UTC", week=0)
    assert [(p["first"], p["last"], p["days"]) for p in months.pieces] == [
        ("2026-01-15", "2026-01-31", 17), ("2026-02-01", "2026-02-28", 28), ("2026-03-01", "2026-03-02", 2)]
    london = span("day", "2026-03-28", "2026-03-30", zone="Europe/London", week=0)
    assert [(p["hours"], p["changed"]) for p in london.pieces] == [(24.0, False), (23.0, True), (24.0, False)]
    autumn = span("period", "2026-10-25", "2026-10-25", zone="Europe/London", week=0)
    assert autumn.pieces[0]["hours"] == 25.0 and words.report_clocks(25.0, 1) == (
        "the clocks changed: 25 hours, not 24")
    whole = span("period", "2026-01-01", "2026-12-31", zone="UTC", week=0)
    assert len(whole.pieces) == 1 and whole.pieces[0]["days"] == 365


@needs.zones
def test_a_zone_whose_midnight_is_skipped_or_comes_twice_cuts_its_days_where_they_begin():
    """A-9 (F-13): a midnight the clocks skip begins its day where the clock jumps; a midnight that comes twice begins
    its day the first time; each such day says its hours."""
    havana = span("day", "2026-03-07", "2026-03-09", zone="America/Havana", week=0)
    assert [(p["first"], store._instant_text(p["low"]), p["hours"], p["changed"]) for p in havana.pieces] == [
        ("2026-03-07", "2026-03-07T05:00:00.000Z", 24.0, False), ("2026-03-08", "2026-03-08T05:00:00.000Z", 23.0, True),
        ("2026-03-09", "2026-03-09T04:00:00.000Z", 24.0, False)]
    azores = span("day", "2026-10-24", "2026-10-26", zone="Atlantic/Azores", week=0)
    assert [(p["first"], store._instant_text(p["low"]), p["hours"], p["changed"]) for p in azores.pieces] == [
        ("2026-10-24", "2026-10-24T00:00:00.000Z", 24.0, False), ("2026-10-25", "2026-10-25T00:00:00.000Z", 25.0, True),
        ("2026-10-26", "2026-10-26T01:00:00.000Z", 24.0, False)]
    for got in (havana, azores):
        assert all(a["high"] == b["low"] for a, b in zip(got.pieces, got.pieces[1:]))


@needs.zones
def test_two_tenants_in_different_zones_each_cut_their_own_days(url, tmp_path):
    """A-9 (F-13): one instant of receipt is a day of each organisation's own: a line received at 21:00 UTC on the 27th
    is the 28th's in Muscat and the 27th's in Honolulu."""
    with store.open(url) as s:
        got = {}
        for word, zone in (("muscat", "Asia/Muscat"), ("honolulu", "Pacific/Honolulu")):
            tenant = store.new_tenant_id()
            s.tenant_add(tenant, "Same organisation %s" % word, "2026-11-26T00:00:00.000Z")
            s.tenant_time_set(tenant, zone, 0, "2026-11-26T00:00:00.000Z", ("w", lambda before: "time set"))
            s.endpoint_heard(tenant, "same-endpoint.example", fx.ENGINE_VERSION, "p-1", [], "2026-11-27T21:00:00.000Z")
            line = fx.engine_lines(tmp_path / ("%s.jsonl" % word), "r", "h.example", 60.0, [
                ("finding", "2026-11-27T21:00:00.000Z", {"summary": "s", "path": "/srv/x", "rule": "SAME-RULE"})])[0]
            s.take(tenant, "same-endpoint.example", line, "2026-11-27T21:00:00.000Z")
            held = s.tenant_time(tenant)
            cut = report.span_of("day", "2026-11-27", "2026-11-28", held["zone"], held["week"], store.millis(NOW))
            made = report.made(s, tenant, "alarms", cut, store.millis(NOW), "o", "w", NOW)
            got[word] = [r[2] for r in table(made, words.REPORT_BY_TIME)["rows"]]
        assert got == {"muscat": [0, 1], "honolulu": [1, 0]}


def test_a_silence_begun_in_the_span_and_judged_after_it_and_an_absence_judged_after_it_are_its_sight(url):
    """A-4 (F-5): a silence is read by whether its not-heard time touches the span, whenever it was judged; A-3 (F-4): an
    absence judged after the span whose blind time began in it is read by a bounded read, as before."""
    with store.open(url) as s:
        silent = store.new_tenant_id()
        s.tenant_add(silent, "Silent organisation", "2026-11-27T00:00:00.000Z")
        s.endpoint_heard(silent, "late.example", fx.ENGINE_VERSION, "p-1", [], "2026-11-28T23:58:00.000Z")
        s.silences(silent, "2026-11-29T00:02:30.000Z")   # judged after the span's end
        day = span("day", DAY, DAY, zone="UTC", week=0, now="2026-11-29T01:00:00.000Z")
        seen = report.Sight(s, silent, day, store.millis("2026-11-29T01:00:00.000Z")).of(day.low, day.high)
        assert seen["silent"] == 1 and seen["silent_minutes"] == 2
        blind = store.new_tenant_id()
        s.tenant_add(blind, "Blind organisation", "2026-11-27T00:00:00.000Z")
        s.silences(blind, "2026-11-28T23:00:00.000Z")
        s.silences(blind, "2026-11-29T02:00:00.000Z")   # an absence judged after the span, blind from 23:00 in it
        seen = report.Sight(s, blind, day, store.millis("2026-11-29T03:00:00.000Z")).of(day.low, day.high)
        assert seen["blind"] == 60 and seen["past"] == 0


def test_a_silence_heard_again_inside_the_span_ends_there_whenever_it_was_judged(url):
    """ADR-0019 A-10 (G-4): a silence judged before the span and one judged inside it, each heard again inside the
    span, end at the hearing; neither is said to run to the span's end."""
    day = span("day", DAY, DAY, zone="UTC", week=0, now="2026-11-29T01:00:00.000Z")
    with store.open(url) as s:
        for heard, judged, again, minutes_ in (("2026-11-27T23:00:00.000Z", "2026-11-27T23:10:00.000Z",
                                                "2026-11-28T00:30:00.000Z", 30),
                                               ("2026-11-28T10:00:00.000Z", "2026-11-28T10:10:00.000Z",
                                                "2026-11-28T11:00:00.000Z", 60)):
            tenant = store.new_tenant_id()
            s.tenant_add(tenant, "Organisation heard %s" % heard[:13], "2026-11-27T00:00:00.000Z")
            s.endpoint_heard(tenant, "quiet.example", fx.ENGINE_VERSION, "p-1", [], heard)
            s.silences(tenant, judged)
            assert [f["kind"] for f in s.findings(tenant) if f["kind"] == store.SILENT]
            s.endpoint_heard(tenant, "quiet.example", fx.ENGINE_VERSION, "p-1", [], again)
            assert [f for f in s.findings(tenant) if f["kind"] == store.HEARD_AGAIN]
            seen = report.Sight(s, tenant, day, store.millis("2026-11-29T01:00:00.000Z")).of(day.low, day.high)
            assert seen["silent"] == 1 and seen["silent_minutes"] == minutes_, (heard, seen)


@needs.zones
def test_a_refusal_at_the_bound_reads_the_same_whatever_the_second_tenant_holds(url, tmp_path, monkeypatch):
    """A-9 (F-13), decision 5: the words of a span past its bound are the first's own, the same before and after the
    second is filled past the bound many times over."""
    monkeypatch.setattr(report, "LINES_MOST", 3)
    with store.open(url) as s:
        a = organisation(s, tmp_path, "alpha")
        with pytest.raises(report.Past) as before:
            report.made(s, a["tenant"], "alarms", span(), store.millis(NOW), "o", "w", NOW)
        for word in ("beta", "gamma", "delta"):
            organisation(s, tmp_path, word, tenant=None)
        with pytest.raises(report.Past) as after:
            report.made(s, a["tenant"], "alarms", span(), store.millis(NOW), "o", "w", NOW)
        assert before.value.args == after.value.args == (words.report_past("lines", 3),)


@needs.zones
def test_a_span_is_bounded_and_a_day_given_of_no_form_is_refused_without_being_said_back():
    now = store.millis(NOW)
    with pytest.raises(report.Refused, match="by day a span is at most 92 days"):
        report.span_of("day", "2026-01-01", "2026-04-03", "UTC", 0, now)   # 93 days
    assert len(report.span_of("day", "2026-01-01", "2026-04-02", "UTC", 0, now).pieces) == 92
    weeks = report.span_of("week", "2026-01-01", "2027-01-01", "UTC", 0, now).pieces   # 366 days, Mondays first
    assert len(weeks) == 53 and weeks[0]["days"] == 4 and weeks[-1]["days"] == 5
    with pytest.raises(report.Refused, match="at most 366 days"):
        report.span_of("month", "2026-01-01", "2027-01-02", "UTC", 0, now)
    for first in ("2026-02-30", "2026-1-01", " 2026-01-01", "2026-01-01 ", "\uff12026-01-01", "x" * 9):
        with pytest.raises(report.Refused) as refused:
            report.span_of("day", first, "2026-01-02", "UTC", 0, now)
        assert first not in refused.value.args[0] and refused.value.args[0] == words.REPORT_DAY_WRONG
    with pytest.raises(report.Refused, match="comes on or after"):
        report.span_of("day", "2026-01-02", "2026-01-01", "UTC", 0, now)
    with pytest.raises(report.Refused):
        report.span_of("hour", "2026-01-01", "2026-01-01", "UTC", 0, now)
    default = report.span_of("", "", "", "Asia/Muscat", 6, now)   # none given: the last seven days, by day
    assert default.grain == "day" and [p["first"] for p in default.pieces][-1] == DAY and len(default.pieces) == 7


@needs.zones
def test_a_zone_the_server_does_not_know_is_refused_in_words():
    assert report.zone_problem("Asia/Muscat") is None and report.zone_problem("UTC") is None
    for zone in ("Not/A_Zone", "../etc/passwd", "/usr/share/zoneinfo/UTC", "Asia/Muscat ", "", "a" * 80):
        assert report.zone_problem(zone) == words.ZONE_NOT_KNOWN   # fixed words: nothing given is said back


def test_where_the_server_holds_no_data_of_zones_only_utc_is_taken(monkeypatch):
    monkeypatch.setattr(store, "_ZONES", [frozenset()])   # a system with no data of zones
    assert report.zone_problem("Asia/Muscat") == words.ZONE_NO_DATA and report.zone_problem("UTC") is None
    with pytest.raises(report.Refused):
        report.tz_of("Asia/Muscat")
    assert report.span_of("day", DAY, DAY, "UTC", 0, store.millis(NOW)).pieces[0]["hours"] == 24.0


@needs.zones
def test_init_takes_the_zone_and_the_week_and_refuses_a_zone_not_known_before_anything_is_made(tmp_path, capsys):
    at = fx.sqlite_url(tmp_path)
    assert cli.main(["server", "init", "--db", at, "--organisation", "Alpha organisation", "--zone", "Not/Known"]) == 2
    assert "zone:" in capsys.readouterr().err and not (tmp_path / "store.db").exists()
    assert cli.main(["server", "init", "--db", at, "--organisation", "Alpha organisation", "--zone", "Asia/Muscat",
                     "--week-start", "sunday", "--provider"]) == 0
    assert "the zone Asia/Muscat, its week beginning on sunday" in capsys.readouterr().out
    with store.open(at) as s:
        tenant = s.tenant_named("Alpha organisation")
        assert {k: v for k, v in s.tenant_time(tenant).items() if k != "at"} == {
            "zone": "Asia/Muscat", "week": 6, "by": words.SERVER_COMMAND}
        assert s.provider_time()["zone"] == "Asia/Muscat"
        assert report.act_kind(s.record(tenant)[-1]["what"]) == "the organisation's own time"
    assert cli.main(["server", "init", "--db", at, "--organisation", "Alpha organisation", "--unless-made",
                     "--zone", "UTC"]) == 0
    assert "--zone and --week-start are taken only when the store is made" in capsys.readouterr().out


# --- decisions 2 and 4: the six reports, sight beside every count --------------------------------------------------

@needs.zones
def test_the_fleet_s_sight_says_blind_minutes_with_the_hold_silent_endpoints_and_that_no_heartbeat_is_kept(url,
                                                                                                         tmp_path):
    with store.open(url) as s:
        a = organisation(s, tmp_path, "alpha")
        sighted(s, a["tenant"], a["endpoint"])
        s.gap_add(a["tenant"], a["endpoint"], "a gap", when(21))
        got = report.made(s, a["tenant"], "sight", span(), store.millis(NOW), "Same organisation alpha", "who",
                          NOW)
        by_time = table(got, words.REPORT_BY_TIME)
        row = dict(zip(by_time["columns"], by_time["rows"][0]))
        assert row[words.REPORT_COUNTS["enrolled"]] == 0   # enrolled by a credential, which this one never had
        assert row[words.REPORT_SIGHT_COLUMNS[0]] == 26   # 10:05 to 10:30:30 of the 10:36 its hold reaches, up
        assert row[words.REPORT_SIGHT_COLUMNS[1]] == 0 and row[words.REPORT_SIGHT_COLUMNS[2]] == 1
        assert row[words.REPORT_SIGHT_COLUMNS[3]] == 20   # not heard from 10:00 to 10:20
        assert row[words.REPORT_COUNTS["gaps"]] == 1 and row[words.REPORT_COUNTS["breaks"]] == 1
        assert row[words.REPORT_COUNTS["holes"]] == 1 and row[words.REPORT_SAID] == words.REPORT_NOT_OVER
        assert words.REPORT_NO_HEARTBEAT in got["said"] and got["timer"] is None
        assert got["sight"] == words.report_sight_said({"blind": 26, "past": 0, "silent": 1, "silent_minutes": 20})
        assert words.report_blind_now(0, 1) in got["said"]
        later = report.made(s, a["tenant"], "sight", span(), store.millis(when(45)), "o", "who", when(45))
        assert later["timer"] == words.timer_old(when(30), words.ago(15 * 60))   # the timer's own word


@needs.zones
def test_a_row_that_counts_nothing_over_a_time_not_wholly_seen_says_so_never_nothing_alone(url, tmp_path):
    with store.open(url) as s:
        tenant = store.new_tenant_id()
        s.tenant_add(tenant, "Quiet organisation", when(0))
        sighted(s, tenant, "quiet-endpoint.example")
        got = report.made(s, tenant, "alarms", span("day", "2026-11-26", DAY), store.millis(NOW), "o", "w", NOW)
        rows = table(got, words.REPORT_BY_TIME)["rows"]
        assert rows[0][-1] == words.REPORT_BEFORE_MADE and rows[1][-1] == words.REPORT_BEFORE_MADE
        assert rows[2][2] == 0 and rows[2][-1] == words.REPORT_NOT_OVER + "; " + words.report_none_unseen(
            {"blind": 26, "past": 0, "silent": 1, "silent_minutes": 20})
        assert "none kept, not seen for so long: the server blind for 26 min, 1 endpoint silent for 20 min" in (
            rows[2][-1])
        for kind in report.KINDS:   # every report's time carries its sight
            got = report.made(s, tenant, kind, span(), store.millis(NOW), "o", "w", NOW)
            assert table(got, words.REPORT_BY_TIME)["columns"][-5:-1] == list(words.REPORT_SIGHT_COLUMNS), kind


@needs.zones
def test_alarms_by_rule_level_technique_as_declared_and_program_with_rows_for_declared_none_and_not_read(url,
                                                                                                          tmp_path):
    with store.open(url) as s:
        a = organisation(s, tmp_path, "alpha")
        got = report.made(s, a["tenant"], "alarms", span(), store.millis(NOW), "o", "w", NOW)
        assert table(got, words.REPORT_BY_TIME)["rows"][0][2] == 4
        assert rows_of(table(got, words.REPORT_BY_RULE)) == {"SAME-RULE": 1, "OTHER-RULE": 1, "MY-RULE": 1,
                                                             words.LINE_NOT_READ: 1}
        assert rows_of(table(got, words.REPORT_BY_LEVEL)) == {"high": 2, "low": 1, "hole": 1}
        assert rows_of(table(got, words.REPORT_BY_TECHNIQUE)) == {"T1059.001": 1, "T1003": 1, "T1059": 1,
                                                                  words.TECHNIQUES_NONE: 1, words.LINE_NOT_READ: 1}
        assert rows_of(table(got, words.REPORT_BY_PROGRAM)) == {"same-program": 1, "other-program": 1,
                                                                words.LINE_NOT_READ: 2}
        assert words.REPORT_PERSON in got["said"] and words.TECHNIQUES_SAID in got["said"]
        names = [r[0] for r in table(got, words.REPORT_BY_RULE)["rows"]]
        assert names == sorted(names, key=lambda n: n.encode("utf-8"))   # by count, then name's bytes


def test_a_table_shows_its_most_rows_by_count_then_name_and_one_row_of_the_others_so_totals_add_up(monkeypatch):
    rows = [("b", 3), ("a", 3), ("c", 1), ("d", 1), ("e", 2)]
    shown, others = report.ranked(rows, most=2)
    assert shown == [("a", 3), ("b", 3)] and others == (3, 4) and sum(c for _n, c in shown) + others[1] == 10
    monkeypatch.setattr(report, "ROWS_MOST", 2)
    t = report.ranked_table("t", "name", [r + (False,) for r in rows] + [(words.LINE_NOT_READ, 7, True)], "count")
    assert t["others"] == [words.report_others(3), 4, words.REPORT_ROW_FIXED]
    assert t["rows"] == [["a", 3, words.REPORT_ROW_NAMED], ["b", 3, words.REPORT_ROW_NAMED],
                         [words.LINE_NOT_READ, 7, words.REPORT_ROW_FIXED]]   # A-5: the fixed row apart, not ranked
    assert sum(r[1] for r in t["rows"]) + t["others"][1] == 17
    refused = report.ranked_table("t", "name", None, "count")
    assert refused["rows"] == [] and refused["refused"] == words.report_groups_past(store.REPORT_GROUPS_MOST)


@needs.zones
def test_endpoints_and_groups_as_now_places_by_state_never_a_label_acts_by_kind_and_cases_and_notices(url, tmp_path):
    with store.open(url) as s:
        a = organisation(s, tmp_path, "alpha")
        tenant, endpoint = a["tenant"], a["endpoint"]
        s.group_add(tenant, "a1" * 16, "same-group", when(1), ("w", "group made: same-group"))
        s.endpoint_move(tenant, endpoint, "a1" * 16, when(2), ("w", "endpoint moved"))
        s.endpoint_heard(tenant, endpoint, fx.ENGINE_VERSION, "p-1", [], when(3), places={
            "places": [{"label": "secret-label-of-a-person", "state": "watched", "why": None, "cut": False},
                       {"label": "another-label", "state": "not protected", "why": "x", "cut": False}],
            "more": 0, "other": 0}, notices={"made": 5, "policy": 2, "nobody": 1, "since": when(0), "before": 0,
                                             "road": dict(answered=1, refused=0, busy=0, slow=0, gone=0, fault=0)})
        s.record_add(tenant, "w", "an act of no known form", when(4))
        number = s.case_make(tenant, "same case", when(5), "w", lambda n: words.record_case_made(n, "same case"))
        s.case_close(tenant, number, when(6), "w", words.record_case_closed(number, "same case"))
        s.case_anew(tenant, number, "same anew", when(7), "w", lambda n: words.record_case_anew(n, "a", number, "b"))
        s.case_refused(tenant, 2, when(8), "w", words.record_case_refused(2, "a", "busy", 2))
        got = report.made(s, tenant, "endpoints", span(), store.millis(NOW), "o", "w", NOW)
        assert rows_of(table(got, words.REPORT_BY_ENDPOINT)) == {endpoint: 4}
        assert rows_of(table(got, words.REPORT_BY_GROUP)) == {"same-group": 4} and words.REPORT_GROUP_NOW in got[
            "said"]
        places = report.made(s, tenant, "places", span(), store.millis(NOW), "o", "w", NOW)
        assert rows_of(table(places, words.REPORT_PLACES_NOW)) == {
            "places watched": 1, "places not protected": 1, words.REPORT_ENDPOINTS_SAID: 1,
            words.REPORT_ENDPOINTS_UNSAID: 0}
        data, _name = report.file_of(places)
        assert b"secret-label" not in data and b"another-label" not in data   # never a label (T-15)
        acts = report.made(s, tenant, "acts", span(), store.millis(NOW), "o", "w", NOW)
        kinds = rows_of(table(acts, words.REPORT_ACTS_BY_KIND))
        assert kinds == {"groups, policies and an endpoint's group": 2, "cases": 4, words.RECORD_OTHER: 1}
        assert sum(kinds.values()) == table(acts, words.REPORT_BY_TIME)["rows"][0][2] == len(recorded(s, tenant))
        assert words.report_chain(7, []) in acts["said"]
        cases = report.made(s, tenant, "cases", span(), store.millis(NOW), "o", "w", NOW)
        row = dict(zip(*[table(cases, words.REPORT_BY_TIME)[k] for k in ("columns",)] + [
            table(cases, words.REPORT_BY_TIME)["rows"][0]]))
        assert [row[words.REPORT_COUNTS[k]] for k in ("made", "anew", "closed", "exported", "refused")] == [
            1, 1, 1, 0, 1]
        assert rows_of(table(cases, words.REPORT_NOTICES_TITLE))["notices made for a person"] == 5
        assert words.REPORT_NOTICES_SAID in cases["said"]


@needs.zones
def test_the_record_s_chain_over_the_span_is_checked_and_a_line_changed_is_said(url, tmp_path):
    with store.open(url) as s:
        tenant = store.new_tenant_id()
        s.tenant_add(tenant, "Chained organisation", when(0))
        for i in range(3):
            s.record_add(tenant, "w", "signed in", when(i))
    fx.tamper(url, lambda st: st.update(st.RECORD).where(st.RECORD.c.seq == 2).values(what="signed out"))
    with store.open(url) as s:
        got = report.made(s, tenant, "acts", span(), store.millis(NOW), "o", "w", NOW)
        said = [x for x in got["said"] if x.startswith("The record's chain")][0]
        assert said.startswith("The record's chain over the span is NOT whole: ")


@needs.zones
def test_the_record_s_chain_is_checked_whole_in_the_store_s_batches_and_a_change_past_the_first_is_found(
        url, monkeypatch):
    """A-2 (F-2): a span of more record lines than one of the store's batches is checked whole, batch by batch, each
    held to the one before it; a line changed in a later batch is found."""
    monkeypatch.setattr(store, "BATCH_MOST", 4)
    with store.open(url) as s:
        tenant = store.new_tenant_id()
        s.tenant_add(tenant, "Chained organisation", when(0))
        for i in range(11):
            s.record_add(tenant, "w", "signed in", when(i))
        got = report.made(s, tenant, "acts", span(), store.millis(NOW), "o", "w", NOW)
        assert words.report_chain(11, []) in got["said"]
    fx.tamper(url, lambda st: st.update(st.RECORD).where(st.RECORD.c.seq == 10).values(what="signed out"))
    with store.open(url) as s:
        got = report.made(s, tenant, "acts", span(), store.millis(NOW), "o", "w", NOW)
        said = [x for x in got["said"] if x.startswith("The record's chain")][0]
        assert said.startswith("The record's chain over the span is NOT whole: ") and "entry 10" in said


@needs.zones
def test_a_span_past_its_bound_is_refused_in_words_never_counted_in_part(url, tmp_path, monkeypatch):
    with store.open(url) as s:
        a = organisation(s, tmp_path, "alpha")
        monkeypatch.setattr(report, "LINES_MOST", 3)
        with pytest.raises(report.Past) as past:
            report.made(s, a["tenant"], "alarms", span(), store.millis(NOW), "o", "w", NOW)
        assert past.value.args[0] == words.report_past("lines", 3)
        monkeypatch.setattr(report, "LINES_MOST", 100)
        monkeypatch.setattr(report, "RECORD_MOST", 0)
        s.record_add(a["tenant"], "w", "signed in", when(1))
        with pytest.raises(report.Past, match="lines of the record"):
            report.made(s, a["tenant"], "acts", span(), store.millis(NOW), "o", "w", NOW)
        assert s.report_grouped(a["tenant"], "rule", span().low, span().high, most=2) is None   # never cut


@needs.zones
def test_counts_cut_by_day_are_the_same_on_every_database_at_the_ends_of_a_day(url, tmp_path):
    """Decision 3: the cutting is the report's, by instants the store compares; a line at a day's first millisecond
    is that day's, at its last the day before's - held the same on every database the tests are given."""
    with store.open(url) as s:
        tenant = store.new_tenant_id()
        s.tenant_add(tenant, "Edge organisation", "2026-11-25T00:00:00.000Z")
        edges = ["2026-11-26T19:59:59.999Z", "2026-11-26T20:00:00.000Z", "2026-11-27T19:59:59.999Z",
                 "2026-11-27T20:00:00.000Z"]
        for i, at in enumerate(edges):
            s.record_add(tenant, "w", "signed in", at)
        cut = s.report_cut(tenant, "record", span("day", "2026-11-26", DAY).cuts)
        assert cut == [1, 2, 1]
        assert s.report_measure(tenant, *span("period", "2026-11-27", "2026-11-27").cuts, report.bounds()) == {
            "lines": 0, "findings": 0, "record": 2}
        assert s.report_measure(tenant, *span("period", "2026-11-26", DAY).cuts, {
            "lines": 0, "findings": 0, "record": 1}) == {"lines": 0, "findings": 0, "record": 2}   # A-3: one past


# --- decisions 1 and 5: the file, and one tenant ------------------------------------------------------------------

@needs.zones
def test_the_file_is_quoted_utf_8_with_its_head_and_a_cell_that_would_begin_a_formula_is_marked(url, tmp_path):
    with store.open(url) as s:
        tenant = store.new_tenant_id()
        s.tenant_add(tenant, "Marked organisation", when(0))
        s.endpoint_heard(tenant, "plain.example", fx.ENGINE_VERSION, "p-1", [], when(0))
        lines = fx.engine_lines(tmp_path / "marked.jsonl", "r", "h.example", 60.0, [
            ("finding", when(1), {"summary": "s", "path": "/srv/x", "rule": "PLAIN-RULE", "image": "=plain cell"}),
            ("finding", when(2), {"summary": "s", "path": "/srv/x", "rule": "PLAIN-RULE",
                                  "image": "plain\u202ecell"})])
        for line in lines:
            s.take(tenant, "plain.example", line, when(3))
        got = report.made(s, tenant, "alarms", span(), store.millis(NOW), "Marked organisation", "a-who", NOW)
        data, name = report.file_of(got)
        assert name == "raqib2-report-alarms-2026-11-28-to-2026-11-28.csv"
        text = data.decode("utf-8")
        rows = list(csv.reader(io.StringIO(text, newline="")))
        assert all(line.startswith('"') and line.endswith('"') for line in text.split("\r\n") if line)
        assert rows[0] == [words.FILE_REPORT, words.REPORT_KINDS["alarms"]]
        assert [words.FILE_ORGANISATION, "Marked organisation"] in rows and [words.FILE_BY, "a-who"] in rows
        assert [words.FILE_ZONE, words.file_zone("Asia/Muscat", 6)] in rows
        assert [words.FILE_CELLS, words.file_cells(1, 1, "'")] in rows
        cells = [c for r in rows for c in r]
        assert "'=plain cell" in cells and "=plain cell" not in cells and "plain\ufffdcell" in cells
        assert not any(c.startswith(SIGNS) for c in cells)   # the forms themselves (A-1), not the code's list
        again, _ = report.file_of(report.made(s, tenant, "alarms", span(), store.millis(NOW), "Marked organisation",
                                              "another-who", when(30, 40)))
        differ = [(x, y) for x, y in zip(text.split("\r\n"), again.decode("utf-8").split("\r\n")) if x != y]
        assert [x.split('","')[0] for x, _y in differ] == ['"%s' % words.FILE_MADE, '"%s' % words.FILE_BY]


# ADR-0018 A-1 (F-1): the forms a cell may open with, written here as themselves - never read from the code's own list
SIGNS = ("=", "+", "-", "@", "\uff1d", "\uff0b", "\uff0d", "\uff20", "\ufe66", "\ufe62", "\ufe63", "\ufe6b",
         "\u2212")
BLANKS = ("", " ", "  ", "\u00a0", "\u3000", "\u2003", "\u2009", "\u200b", "\ufeff", "\u2060", " \u00a0\u3000",
          "\x1c", "\x1d", "\x1e", "\x1f",   # ADR-0019 A-10 (G-1): the separators, the soft hyphen, the old vowel
          "\u00ad", "\u180e", "\x1f\u00ad\u180e ")   # separator, each alone and together
OPENINGS = ("\t", "\r", "\n", "\r\n", "\u2028", "\u2029", "\u0085", "\x0b", "\x0c")


def test_no_cell_opens_with_a_sign_after_any_leading_blank_or_in_a_wide_form_and_each_is_counted():
    """A-1: every sign, its wide and small forms, after every kind of leading blank, and a cell that opens with a tab or
    a line's end - each marked, and each counted in the head; a plain cell is not."""
    tried = 0
    for blank in BLANKS:
        for sign in SIGNS:
            said = {"replaced": 0, "marked": 0}
            got = report.cleaned(blank + sign + "plain cell", said)
            assert got.startswith(report.MARK) and said["marked"] == 1, (blank, sign)
            tried += 1
        for opening in OPENINGS:
            said = {"replaced": 0, "marked": 0}
            got = report.cleaned(blank + opening + "plain cell", said)
            assert got.startswith(report.MARK) and said["marked"] == 1 and "\t" not in got and "\n" not in got, (
                blank, opening)
            tried += 1
    assert tried == len(BLANKS) * (len(SIGNS) + len(OPENINGS))
    for plain in ("plain cell", "a = b", "x-1", "", "'quoted", "\u00e9t\u00e9", "12", "T1059.001"):
        said = {"replaced": 0, "marked": 0}
        assert report.cleaned(plain, said) == plain and said == {"replaced": 0, "marked": 0}, plain
    made = {"kind": "alarms", "title": "t", "organisation": "o", "span": "s", "first": DAY, "last": DAY, "zone": "UTC",
            "week": 0, "said": [], "sight": None, "timer": None, "made": NOW, "by": "w", "tables": [report.table(
                "t", ["c"] * len(SIGNS), [[blank + sign + "plain" for sign in SIGNS] for blank in BLANKS])]}
    rows = list(csv.reader(io.StringIO(report.file_of(made)[0].decode("utf-8"), newline="")))
    cells = [c for r in rows[rows.index(["t"]) + 2:] for c in r]
    assert len(cells) == len(SIGNS) * len(BLANKS) and all(c.startswith("'") for c in cells)
    counted = {"replaced": 0, "marked": 0}   # the separators among the blanks are controls: replaced, and counted
    for blank in BLANKS:
        for sign in SIGNS:
            report.cleaned(blank + sign + "plain", counted)
    assert counted["replaced"] == len(SIGNS) * 5 and [words.FILE_CELLS, words.file_cells(
        len(cells), counted["replaced"], "'")] in rows


@needs.zones
def test_two_tenants_of_the_same_names_rules_programs_and_case_numbers_each_count_their_own(url, tmp_path):
    with store.open(url) as s:
        a = organisation(s, tmp_path, "alpha")
        s.case_make(a["tenant"], "same case", when(5), "w", lambda n: words.record_case_made(n, "same case"))
        made_a = {k: report.file_of(report.made(s, a["tenant"], k, span(), store.millis(NOW), "o", "w", NOW))[0]
                  for k in report.KINDS}
        b = organisation(s, tmp_path, "beta")
        sighted(s, b["tenant"], b["endpoint"])
        s.case_make(b["tenant"], "same case", when(5), "w", lambda n: words.record_case_made(n, "same case"))
        s.record_add(b["tenant"], "w", "an act of no known form", when(6))
        for kind in report.KINDS:
            again = report.file_of(report.made(s, a["tenant"], kind, span(), store.millis(NOW), "o", "w", NOW))[0]
            assert again == made_a[kind], kind   # the first's file the same before and after the second is filled
        beta = report.made(s, b["tenant"], "acts", span(), store.millis(NOW), "o", "w", NOW)
        assert words.RECORD_OTHER in rows_of(table(beta, words.REPORT_ACTS_BY_KIND))


# --- decision 2 (e): the one fixed table of the record's words -----------------------------------------------------

SAMPLES = {   # each of the record's words, as a line of it is written
    # ADR-0022: single sign-on's lines
    "record_sso": (["issuer https://sign-in.example", "turned on"],), "record_sso_refused": ("state",),
    "record_sso_signed_in": ("person@sign-in.example",), "record_sso_bound": ("n", "https://sign-in.example"),
    "record_role_changed": ("n", "auditor", "analyst"), "record_no_role": ("n", False),
    "record_fresh": ("accounts",), "record_sessions_ended": ("n",), "record_way": ("n", "break-glass"),
    "record_provider_account": ("n", "analyst", "n@sign-in.example"), "record_sso_private": (True, "op"),
    "record_sso_private_customer": ("Alpha", True), "record_unbound": ("n",), "record_sso_off": ("Alpha",),
    "record_account_added": ("n", "analyst"), "record_address": ("127.0.0.1:8443", None, "x"),
    "record_alarm": ("s",), "record_bundle_fetched": ("abc",),
    "record_case_added": (3, "n", {"lines": 1, "findings": 0, "runs": 0, "size": 1, "again": 0}),
    "record_case_anew": (4, "n", 3, "o"), "record_case_closed": (3, "n"),
    "record_case_exported": (3, "n", 1, "open", {"lines": 1, "findings": 0, "runs": 0, "size": 1}, 1, "ab" * 32),
    "record_case_made": (3, "n"), "record_case_noted": (3, "n", 1, "ab" * 32), "record_case_opened": (3, "n", 2),
    "record_case_refused": (3, "n", "busy", 2), "record_code_made": ("op",), "record_code_withdrawn": ("op",),
    "record_credential_withdrawn": ("n",), "record_customer_added": ("sf",), "record_customer_code": ("sf", "made"),
    "record_code_stood": ("sf",), "record_code_gave": ("sf",),   # ADR-0024 E-1, F-7
    "record_customer_made": ("op",), "record_not_served": ("alpha", "its store is missing"),
    "record_served_again": ("alpha",), "record_key_trouble": ("alpha", "its key is missing"),
    "record_key_well": ("alpha",), "record_not_passed": ("alpha", "late"), "record_passed_again": ("alpha",), "record_enrolled": ("n", "linux", "abc"), "record_entered": ("op", "auditor", ""),
    "record_factor_required": (True,), "record_factor_reset": ("t", "b"), "record_first_operator": ("n",),
    "record_forgotten": ("w",), "record_group_made": ("n", None), "record_group_removed": ("n", "p1-abc", None),
    "record_group_renamed": ("o", "n", "p1-abc", None), "record_left": ("op", "auditor"),
    "record_left_copied": ("op", "auditor"), "record_machine_token": ("abc", "linux", None),
    "record_many_token": ("abc", "linux", None, 12, 7),   # ADR-0030 decision 2
    "record_moved": ("e", "a", "w", "b", "w2", None), "record_operator_made": ("n", "m"),
    "record_operator_removed": ("n",), "record_output": (["c"],),
    "record_pair": ("h", "f", ["a.example"], "x", False, False),
    "record_policy": ("g", "x", "y", [], ["c"], None, "change"), "record_private": (True, "op"),
    "record_private_customer": ("n", True), "record_reading_refused": (2, "2026-11-28T11:00:00.000Z"),
    "record_request": (["a.example"], "change"), "record_script_fetched": ("abc",),
    "record_search": ("lines", [], "s", "u", 2, False), "record_server_command": ("signed in",),
    "record_start_alarm": ("s",), "record_timeline": ("n", "s", "u", 2), "record_token_made": ("abc", 1, 1),
    "record_token_withdrawn": ("abc",), "record_trial": (True, "s"), "record_trust": ("self",),
    "record_trust_let_go": ("self", "s", []), "record_windows_bundle_fetched": ("abc",),
    "record_windows_script_given": ("abc", None), "record_report": ("alarms", "a span", 3),
    "record_provider_read": ("op", "a span"), "record_provider_report": ("a span", 1, 0),
    "record_time_set": ({"zone": "UTC", "week": 0}, "UTC", 0),
    # ADR-0020 decisions 1, 5, 16: a reading token made, ended, ended by its date, and its hour's line
    "record_read_made": ("puller", "ab" * 16, "2026-12-01T00:00:00.000Z", ["alarms"], 24),
    "record_read_ended": ("puller", "ab" * 16, []), "record_read_hour": ("puller", "ab" * 16, "alarms", []),
    "record_read_by_date": ("puller", "ab" * 16, "2026-12-01T00:00:00.000Z", []),
    "record_read_hours": ("puller", "ab" * 16, [{"hour": "2026-12-01T00:00:00.000Z", "requests": 1, "rows": 2,
                                                 "refusals": 0}]),
    "record_provider_time": ({"zone": "UTC", "week": 0}, "UTC", 0),
    # ADR-0021 decision 4: a collection's lines - at its end (its asking and its answer are held by tests/test_collect.py)
    "record_collection": ("collection ended", "n", {"number": 1, "case_number": 3, "endpoint": "e", "since": "s",
                                                    "until": "u", "state": "given whole", "lines": 1, "size": 2,
                                                    "backlog_lines": 0, "digests": 0, "fold": None, "proof": None}),
    # ADR-0023 decisions 7, 8 and E-5 (P10.3): the acts at the machine, in the customer's record and the installation's
    "record_act": ("detach", "begun", "raqib2 at the machine"),
    "record_left_detached": ("op-one", "auditor"),
    "record_customer_act": ("detached", "alpha", "ab" * 16, "raqib2 at the machine"),
    "record_destroyed": ("raqib2 at the machine", "2026-12-15T10:00:00.000Z", "alpha", "ab" * 16, "sqlite",
                         "its store", "0.0.0", "deleted, not sanitised"),
    # ADR-0024 (P11.1): one's own password, a role changed by an administrator, an account removed
    "record_password_changed": ("n", 1), "record_role_set": ("n", "analyst", "auditor", 2),
    "record_account_removed": ("n", {"role": "analyst", "way": "local", "sessions": 1, "enrolment": 0, "reading": 2,
                                     "reading_live": 0}),
}
NOT_LINES = {"record_whole", "RECORD_BROKEN", "RECORD_INTRO", "RECORD_NONE", "RECORD_ENROLMENT",   # page words, a who
             "RECORD_KINDS", "RECORD_KIND_NAMES", "RECORD_OTHER"}   # the table itself
INSTALLATION_ALONE = {"record_customer_added", "record_customer_code", "record_first_operator", "record_operator_made",
                      "record_code_stood",   # ADR-0024 E-1: a code closed by the console, the installation's own line
                      "record_code_gave",   # F-7: and that the account that stood was made by that code
                      "record_operator_removed", "record_private_customer", "record_provider_report",
                      "record_provider_time", "RECORD_OPERATOR_CODE", "RECORD_OPERATOR_CODE_WITHDRAWN",
                      "record_sso_private_customer",   # ADR-0022: the installation's own line
                      "record_not_served", "record_served_again",   # ADR-0023 decision 4: the installation's own
                      "record_key_trouble", "record_key_well",   # A-9
                      "record_not_passed", "record_passed_again",   # decision 6
                      "record_customer_act", "record_destroyed"}   # decision 7: the installation's own


def test_the_record_s_kinds_are_one_fixed_table_and_every_line_the_console_writes_is_of_a_known_kind():
    named = {n for n in vars(words) if (n.startswith("record_") or n.startswith("RECORD_")) and n not in NOT_LINES}
    assert {n for n in named if n.startswith("record_")} == set(SAMPLES)   # a new line's words need a sample here
    for name in sorted(named - INSTALLATION_ALONE):
        value = getattr(words, name)
        line = value(*SAMPLES[name]) if callable(value) else value
        assert report.act_kind(line) != words.RECORD_OTHER, (name, line)
    assert report.act_kind("a line of no known form") == words.RECORD_OTHER
    assert words.RECORD_KIND_NAMES == tuple(n for n, _b in words.RECORD_KINDS) and len(set(words.RECORD_KIND_NAMES)) == (
        len(words.RECORD_KINDS))


# --- decision 6 (D-22): the provider's report ------------------------------------------------------------------------

def test_the_provider_s_report_is_counts_alone_customer_by_customer_with_a_customer_not_read_said(url, tmp_path,
                                                                                                    monkeypatch):
    with store.open(url) as s:
        a = organisation(s, tmp_path, "alpha")
        b = organisation(s, tmp_path, "beta")
        sighted(s, b["tenant"], b["endpoint"])
        real = store.Store.report_fleet

        def failing(self, tenant):
            if tenant == b["tenant"]:
                raise store.StoreError("could not be read")
            return real(self, tenant)
        monkeypatch.setattr(store.Store, "report_fleet", failing)
        got = report.provider_made(s, report.provider_span("day", DAY, "", "", "UTC", 0, store.millis(NOW)),
                                   store.millis(NOW), "op@provider", NOW)
        rows = got["tables"][0]["rows"]
        assert [r[0] for r in rows] == ["Same organisation alpha", "Same organisation beta"]
        assert rows[1][-1] == words.REPORT_CUSTOMER_UNREAD and rows[1][2:-1] == [""] * len(words.PROVIDER_COLUMNS)
        assert rows[0][2:9] == [0, 2, 0, 1, 0, 1, 0]   # enrolled; high, medium, low, info, hole; level not read
        data, _name = report.file_of(got)
        for content in (a["endpoint"], "same-program", "SAME-RULE", "same-host", "Same Words", "/srv/same"):
            assert content.encode("utf-8") not in data, content   # nothing of a customer's content
        monkeypatch.setattr(report, "CUSTOMERS_MOST", 1)
        fewer = report.provider_made(s, report.provider_span("week", DAY, "", "", "UTC", 0, store.millis(NOW)),
                                     store.millis(NOW), "op@provider", NOW)
        assert len(fewer["tables"][0]["rows"]) == 1 and fewer["tables"][0]["others"][0] == (
            words.report_customers_others(1, 1)) and fewer["read"] == [s.directory()[0]["tenant"]]
        monkeypatch.setattr(report, "DIRECTORY_MOST", 1)   # A-8: a count that stopped at its bound is at least
        assert report.provider_made(s, report.provider_span("week", DAY, "", "", "UTC", 0, store.millis(NOW)),
                                    store.millis(NOW), "op@provider", NOW)["tables"][0]["others"][0] == (
            words.report_customers_others(1, 1, True)) == "at least 1 more customers, not read in this report (the " \
            "first 1 by name are)"


def test_report_py_reads_each_tenant_through_its_own_calls_and_the_directory_only_for_the_provider():
    """Decisions 5 and 6: every store call of report.py takes the tenant it was given first - an organisation's report
    its tenant, the provider's each customer of the directory - and only the provider's walk reads the directory."""
    with open(REPORT_PY, encoding="ascii") as handle:
        tree = ast.parse(handle.read())
    methods = {n for n, v in vars(store.Store).items() if callable(v) and not n.startswith("_")}
    found = []
    for function in [n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)]:
        for node in ast.walk(function):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr in methods:
                found.append((function.name, ast.unparse(node.func.value), node.func.attr,
                              ast.unparse(node.args[0]) if node.args else None))
    assert found and {owner for _f, owner, _m, _a in found} == {"s"}
    for function, _owner, method, first in found:
        if method == "directory":
            assert function == "provider_made", function
        elif function in ("customer_counts",):
            assert first == "customer", (function, method, first)
        else:
            assert first == "tenant", (function, method, first)
    assert {m for _f, _o, m, _a in found} <= {"directory", "report_measure", "report_cut", "report_grouped",
                                               "report_sight", "report_fleet", "report_record", "record_check"}
    text = open(REPORT_PY, encoding="ascii").read()
    assert "open(" not in text and "provider_tenants" not in text and ".write(" not in text.replace(
        "writer.writerows(", "")


# --- decisions 1, 3, 6, 7 and 11 on the console ----------------------------------------------------------------------

def test_the_reports_page_reads_by_the_seat_alone_and_each_opening_and_file_is_one_line_under_the_hour_s_bound(
        url, tmp_path, clock, monkeypatch):
    s, tenant, application, c = console(url, clock)
    try:
        organisation(s, tmp_path, "alpha", tenant=tenant)
        held = recorded(s, tenant)
        page = c.get("/reports")   # the form alone: nothing read, nothing recorded
        assert page.status_code == 200 and recorded(s, tenant) == held
        for said in (words.REPORTS_WHAT_NOT, words.REPORT_NOT_SENT, words.REPORT_PERSON, words.REPORT_OTHER_PAGES):
            assert escaped(said) in page.text, said
        shown = c.get("/reports?kind=alarms&grain=day&first=%s&last=%s" % (DAY, DAY))
        assert shown.status_code == 200 and "SAME-RULE" in shown.text and escaped(words.REPORT_BY_RULE) in shown.text
        line = recorded(s, tenant)[-1]
        assert line.startswith(words.READING_REPORT + words.REPORT_KINDS["alarms"]) and line.endswith("rows")
        assert "SAME-RULE" not in line and report.act_kind(line).startswith("readings")
        taken = c.post("/reports/file", data={"form": form_of(shown), "kind": "alarms", "grain": "day", "first": DAY,
                                              "last": DAY})
        assert taken.status_code == 200 and taken.headers["content-type"] == "text/csv; charset=utf-8"
        assert taken.headers["content-disposition"] == (
            'attachment; filename="raqib2-report-alarms-2026-11-28-to-2026-11-28.csv"')
        assert recorded(s, tenant)[-1].startswith(words.READING_REPORT_FILE)
        assert not [f for f in os.listdir(str(tmp_path)) if f.endswith(".csv")]   # never on the server's disk
        wrong = c.get("/reports?kind=alarms&grain=day&first=2026-13-01&last=%s" % DAY)
        assert wrong.status_code == 400 and "2026-13-01" not in wrong.text.split("<main", 1)[-1].split(
            'name="first"', 1)[0]
        monkeypatch.setattr(report, "LINES_MOST", 1)
        past = c.get("/reports?kind=alarms&grain=day&first=%s&last=%s" % (DAY, DAY))
        assert past.status_code == 413 and recorded(s, tenant)[-1].endswith(words.report_past("lines", 1))
        monkeypatch.setattr(web, "READINGS_AN_HOUR", 1)
        makings = []
        real = report.made
        monkeypatch.setattr(report, "made", lambda *a, **k: makings.append(a) or real(*a, **k))
        refused = c.get("/reports?kind=sight&grain=day&first=%s&last=%s" % (DAY, DAY))
        assert refused.status_code == 429 and words.STATES["silent"] not in refused.text.split("<main", 1)[-1]
        assert recorded(s, tenant)[-1].startswith(words.READING_REFUSED)
        assert makings == []   # A-6: an account at its bound costs no making
        monkeypatch.setattr(web, "READINGS_AN_HOUR", 120)
        monkeypatch.setattr(report, "LINES_MOST", 100)
        makings_ = application.console.makings
        assert makings_.start(tenant) is None and makings_.start(tenant) is None
        try:
            busy = c.get("/reports?kind=sight&grain=day&first=%s&last=%s" % (DAY, DAY))
            assert busy.status_code == 503 and escaped(words.report_busy(report.AT_ONCE)) in busy.text
        finally:
            makings_.stop(tenant)
            makings_.stop(tenant)
        assert makings_.held == {}
    finally:
        s.close()


def test_each_organisation_and_the_provider_have_their_own_makings_and_the_server_a_bound_that_names_nobody():
    """A-6 (F-8): one organisation's makings never refuse another's until the whole server is at its bound, whose words
    say the server is busy and nothing of whom; the provider's are its own."""
    makings = web.Makings(2, 4)
    first, second = "a1" * 16, "b2" * 16
    assert makings.start(first) is None and makings.start(first) is None
    assert makings.start(first) == words.report_busy(2)
    assert makings.start(second) is None and makings.start(web.PROVIDER_MAKER) is None
    assert makings.start(second) == words.REPORT_SERVER_BUSY and first not in words.REPORT_SERVER_BUSY
    assert makings.start(web.PROVIDER_MAKER) == words.REPORT_SERVER_BUSY
    makings.stop(first)
    assert makings.start(web.PROVIDER_MAKER) is None
    for owner in (first, second, web.PROVIDER_MAKER, web.PROVIDER_MAKER):
        makings.stop(owner)
    assert makings.held == {}


def test_no_making_ends_in_a_fault_a_day_out_of_range_and_a_store_s_fault_are_said_and_the_reading_written(
        url, tmp_path, clock, monkeypatch):
    """A-2 (F-10): a day out of the range a report can cut, and a fault of the store's in the making, are said in words
    - never the fault page - and the reading begun is still a line of the record."""
    s, tenant, application, c = console(url, clock)
    try:
        organisation(s, tmp_path, "alpha", tenant=tenant)
        for first, last in (("9999-12-31", "9999-12-31"), ("1969-12-31", "1970-01-01"), ("0001-01-01", "0001-01-02")):
            page = c.get("/reports?kind=alarms&grain=day&first=%s&last=%s" % (first, last))
            assert page.status_code == 400 and escaped(report.day_range()) in page.text, first
        real = store.Store.report_fleet

        def failing(self, tenant_):
            raise store.StoreError("the database failed (OperationalError)")
        monkeypatch.setattr(store.Store, "report_fleet", failing)
        held = len(recorded(s, tenant))
        page = c.get("/reports?kind=alarms&grain=day&first=%s&last=%s" % (DAY, DAY))
        assert page.status_code == 503 and escaped(words.REPORT_FAULT) in page.text
        assert recorded(s, tenant)[held:] == [words.record_report("alarms", span("day", zone="UTC", week=0).said(),
                                                                   0, said=words.REPORT_FAULT)]
        taken = c.post("/reports/file", data={"form": form_of(page), "kind": "alarms", "grain": "day", "first": DAY,
                                              "last": DAY})
        assert taken.status_code == 503 and recorded(s, tenant)[-1].startswith(words.READING_REPORT_FILE)
        monkeypatch.setattr(store.Store, "report_fleet", real)
    finally:
        s.close()


@needs.zones
def test_the_organisation_s_time_is_set_on_settings_by_its_administrator_alone_a_recorded_act(url, clock):
    s, tenant, application, c = console(url, clock)
    try:
        page = c.get("/settings")
        assert escaped(words.SETTINGS_TIME) in page.text and 'name="zone"' in page.text
        value = form_of(page)
        wrong = c.post("/settings", data={"form": value, "act": "time", "zone": "Not/A_Zone", "week": "sunday"})
        assert wrong.status_code == 400 and escaped(words.ZONE_NOT_KNOWN) in wrong.text
        assert s.tenant_time(tenant)["zone"] == "UTC"
        done = c.post("/settings", data={"form": value, "act": "time", "zone": "Asia/Muscat", "week": "sunday"})
        assert done.status_code == 200 and escaped(words.TIME_SET) in done.text
        assert s.tenant_time(tenant)["zone"] == "Asia/Muscat" and s.tenant_time(tenant)["week"] == 6
        assert recorded(s, tenant)[-1] == words.record_time_set({"zone": "UTC", "week": 0}, "Asia/Muscat", 6) == (
            "the organisation's own time set: the zone Asia/Muscat, the week beginning on Sunday; before it the zone "
            "UTC, the week beginning on Monday")   # A-11: before and after
        again = c.post("/settings", data={"form": value, "act": "time", "zone": "Europe/London", "week": "monday"})
        assert again.status_code == 200 and recorded(s, tenant)[-1].endswith(
            "before it the zone Asia/Muscat, the week beginning on Sunday")
        fx_ = __import__("test_server_web")
        fx_.add_account(s, tenant, "alpha-analyst", "analyst")
        analyst = client(application)
        assert fx_.sign_in(analyst, "Alpha organisation", "alpha-analyst").status_code == 303
        assert analyst.get("/reports?kind=sight&grain=week&first=2026-11-01&last=%s" % DAY).status_code == 200
        refused = analyst.post("/settings", data={"form": form_of(analyst.get("/settings")), "act": "time",
                                                  "zone": "UTC", "week": "monday"})
        assert refused.status_code == 403 and s.tenant_time(tenant)["zone"] == "Europe/London"
        assert 'name="zone"' not in analyst.get("/settings").text
    finally:
        s.close()


@needs.zones
def test_the_provider_s_report_is_the_operators_alone_and_writes_its_record_lines_once_a_day_in_each_customer(
        url, clock, capsys, monkeypatch):
    p = provider_installation(url, clock, capsys)
    s, op, admin = p["store"], p["op"], p["admin"]
    try:
        tenant = s.tenant_named("Alpha organisation")
        assert __import__("test_server_web").sign_in(admin, "Alpha organisation", "alpha-admin").status_code == 303
        assert admin.get("/provider/reports").status_code == 404   # an organisation's account: nothing
        assert admin.post("/provider/reports/file", data={"form": form_of(admin.get("/fleet")), "span": "day"}
                          ).status_code == 404
        page = op.get("/provider/reports")
        assert page.status_code == 200 and escaped(words.PROVIDER_REPORT_INTRO) in page.text
        before = len(s.record(tenant, limit=store.BATCH))
        shown = op.get("/provider/reports?span=day&on=%s" % DAY)
        assert shown.status_code == 200 and "Alpha organisation" in shown.text
        again = op.get("/provider/reports?span=week&on=%s" % DAY)
        assert again.status_code == 200
        lines = [r["what"] for r in s.record(tenant, limit=store.BATCH)][before:]
        assert len([x for x in lines if x.startswith(words.PROVIDER_READ)]) == 1   # one line a day of each operator
        made = [r["what"] for r in s.installation_record(limit=store.BATCH) if "the provider's report" in r["what"]]
        assert len(made) == 2 and all(m.startswith(words.READING_PROVIDER_MADE) for m in made)
        taken = op.post("/provider/reports/file", data={"form": form_of(shown), "span": "period", "first": DAY,
                                                         "last": DAY})
        assert taken.status_code == 200 and taken.headers["content-type"] == "text/csv; charset=utf-8"
        monkeypatch.setattr(web, "READINGS_AN_HOUR", 3)   # A-6: the operator's makings are readings, bounded an hour
        makings = []
        real = report.provider_made
        monkeypatch.setattr(report, "provider_made", lambda *a, **k: makings.append(a) or real(*a, **k))
        refused = op.get("/provider/reports?span=day&on=%s" % DAY)
        assert refused.status_code == 429 and makings == []
        assert [r["what"] for r in s.installation_record(newest=True, limit=1)][0].startswith(words.READING_REFUSED)
        assert len([x for x in [r["what"] for r in s.record(tenant, limit=store.BATCH)][before:]
                    if x.startswith(words.PROVIDER_READ)]) == 1
        monkeypatch.setattr(web, "READINGS_AN_HOUR", 120)
        time_set = op.post("/provider/reports", data={"form": form_of(shown), "act": "time", "zone": "Asia/Muscat",
                                                      "week": "saturday"})
        assert time_set.status_code == 200 and s.provider_time()["week"] == 5
        assert [r["what"] for r in s.installation_record(newest=True, limit=1)] == [
            words.record_provider_time({"zone": "UTC", "week": 0}, "Asia/Muscat", 5)]
    finally:
        s.close()


def test_the_page_names_the_report_routes_and_the_pinned_paths_hold_them():
    for path in ("/reports", "/reports/file", "/provider/reports", "/provider/reports/file"):
        assert path in web.PATHS
    assert web.CAN["time_set"] == ("administrator",) and report.KINDS == (
        "sight", "alarms", "endpoints", "places", "acts", "cases")
    assert inspect.signature(store.Store.report_cut).parameters["part"].default is inspect.Parameter.empty


def test_the_provider_s_fault_and_a_fault_partway_through_its_daily_lines_are_said_and_the_rest_written_next(
        url, clock, capsys, monkeypatch):
    """ADR-0019 A-10 (G-2): the provider's report that the store fails while it is made is said in words, the reading
    still in the installation's record; a fault while its daily lines are written in the customers' records is said
    in words, and what was not written is written at the next reading."""
    p = provider_installation(url, clock, capsys)
    s, op = p["store"], p["op"]
    try:
        tenant = s.tenant_named("Alpha organisation")
        real = report.provider_made

        def failing(*a, **k):
            raise store.StoreError("a made-up fault")
        monkeypatch.setattr(report, "provider_made", failing)
        got = op.get("/provider/reports?span=day&on=%s" % DAY)
        assert got.status_code == 503 and escaped(words.REPORT_FAULT) in got.text
        assert words.REPORT_FAULT in s.installation_record(newest=True, limit=1)[0]["what"]
        monkeypatch.setattr(report, "provider_made", real)
        before = len(s.record(tenant, limit=store.BATCH))
        written = s.record_daily
        monkeypatch.setattr(s, "record_daily", lambda *a, **k: failing())
        got = op.get("/provider/reports?span=day&on=%s" % DAY)
        assert got.status_code == 200 and words.REPORT_LINE_UNWRITTEN in got.text.replace("&#39;", "'")   # C-1: a row
        assert not [r for r in s.record(tenant, limit=store.BATCH)[before:] if r["what"].startswith(words.PROVIDER_READ)]
        monkeypatch.setattr(s, "record_daily", written)
        # ADR-0019 B-2 (Q-6): nothing waits in the console's process - a console started anew over the same store, as
        # after a stop of the server, writes the line its customer's own record does not hold, and shows the report
        assert not hasattr(p["app"].console, "provider_unwritten")
        import test_server_provider as provider
        again = client(web.app(s, factor_key=provider.FACTOR_KEY), **provider.source(50))
        again.cookies.update(op.cookies)
        op = again
        got = op.get("/provider/reports?span=day&on=%s" % DAY)
        assert got.status_code == 200 and "Alpha organisation" in got.text
        lines = [r for r in s.record(tenant, limit=store.BATCH)[before:] if r["what"].startswith(words.PROVIDER_READ)]
        assert len(lines) == 1   # judged from the customer's own record; once a day of each operator
        assert op.get("/provider/reports?span=day&on=%s" % DAY).status_code == 200
        assert len([r for r in s.record(tenant, limit=store.BATCH)[before:] if r["what"].startswith(
            words.PROVIDER_READ)]) == 1
    finally:
        s.close()


@needs.zones
def test_a_rule_a_program_and_a_group_named_in_the_console_s_own_words_never_fold_into_its_own_rows(url, tmp_path):
    """ADR-0019 A-10 (G-5), from end to end: a line whose rule and program are named in the console's own words for
    what was not read, and a group named as the console names a group not kept - each named row stays apart from the
    console's own row of the same words."""
    with store.open(url) as s:
        tenant = store.new_tenant_id()
        s.tenant_add(tenant, "Named organisation", when(0))
        s.endpoint_heard(tenant, "named-endpoint.example", fx.ENGINE_VERSION, "p-1", [], when(0))
        lines = fx.engine_lines(tmp_path / "named.jsonl", "named-run", "named-host.example", 60.0, [
            ("finding", when(1), {"summary": "s", "path": "/srv/a", "rule": words.LINE_NOT_READ,
                                  "image": words.LINE_NOT_READ}),
            ("finding", when(2), {"summary": "s", "path": "/srv/b", "rule": "PLAIN-RULE"})])
        for i, line in enumerate(lines):
            s.take(tenant, "named-endpoint.example", line, when(1 + i))
        group = store.new_tenant_id()
        s.group_add(tenant, group, words.GROUP_NOT_KEPT, when(3), ("w", "a group made"))
        s.endpoint_move(tenant, "named-endpoint.example", group, when(3), ("w", "an endpoint moved"))
        got = report.made(s, tenant, "alarms", span(), store.millis(NOW), "o", "w", NOW)
        programs = table(got, words.REPORT_BY_PROGRAM)["rows"]
        assert [words.LINE_NOT_READ, 1, words.REPORT_ROW_NAMED] in programs   # the program named so, as it came
        assert [words.LINE_NOT_READ, 1, words.REPORT_ROW_FIXED] in programs   # the console's own row, apart
        rules = table(got, words.REPORT_BY_RULE)["rows"]
        assert [words.LINE_NOT_READ, 1, words.REPORT_ROW_FIXED] in rules and ["PLAIN-RULE", 1,
                                                                             words.REPORT_ROW_NAMED] in rules
        assert not [r for r in rules if r[0] == words.LINE_NOT_READ and r[2] == words.REPORT_ROW_NAMED]   # a rule
        groups = [t for k in report.KINDS for t in report.made(s, tenant, k, span(), store.millis(NOW), "o", "w",
                                                                 NOW)["tables"] if t["title"] == words.REPORT_BY_GROUP]
        assert groups and [words.GROUP_NOT_KEPT, 2, words.REPORT_ROW_NAMED] in groups[0]["rows"]
        assert not [r for r in groups[0]["rows"] if r[0] == words.GROUP_NOT_KEPT and r[2] == words.REPORT_ROW_FIXED]
