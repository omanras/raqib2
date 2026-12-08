"""ADR-0016 (P5.1): investigation, first - the store's seventh form, an endpoint's timeline, the search across a
fleet, ATT&CK as the endpoint's engine declared it. On SQLite and on each database RAQIB2_TEST_DATABASES names; none
skips. Two tenants hold the same names, rules and words (decision 4)."""

import datetime
import json
import re

import pytest
from raqib import event, ruleform
from raqib.rules import engine as rules_engine

import server_fixtures as fx
from raqib2.server import store, web, words
from test_server_provider import provider_installation
from test_server_web import (PASSWORD, add_account, client, clock, escaped, fast_digests,  # noqa: F401
                             first_run, form_of, made, sign_in)

START = datetime.datetime(2026, 11, 28, 10, 0, 0, tzinfo=datetime.timezone.utc)


def when(minutes=0, seconds=0):
    """A time of the one written form, minutes and seconds after the tests' start."""
    moment = START + datetime.timedelta(minutes=minutes, seconds=seconds)
    return moment.strftime("%Y-%m-%dT%H:%M:%S.") + "%03dZ" % (moment.microsecond // 1000)


@pytest.fixture(params=fx.PARAMS, ids=fx.IDS)
def url(request, tmp_path):
    yield from fx.database(request.param, tmp_path)


def organisation(s, tmp_path, word, name="Same organisation", tenant=None):
    """A tenant of the given name - two tenants of a test hold the same names, rules and words, apart by its word
    alone in the tenant's name - with one endpoint and a run the engine wrote: a start, three findings (two rules,
    techniques declared, a program, one of no technique), a hole, and a start never sent, so the last is a break."""
    if tenant is None:
        tenant = store.new_tenant_id()
        s.tenant_add(tenant, "%s %s" % (name, word), when(0))
    endpoint = "same-endpoint.example"
    s.endpoint_heard(tenant, endpoint, fx.ENGINE_VERSION, "p-1", [], when(0))
    lines = fx.engine_lines(tmp_path / ("%s.jsonl" % word), "same-run", "same-host.example", 60.0, [
        ("watch", when(1), None),
        ("finding", when(2), {"summary": "Same Words in a summary", "path": "/srv/same", "rule": "SAME-RULE",
                              "image": "same-program", "attack": ["T1059.001", "T1003"]}),
        ("finding", when(3), {"summary": "other words", "path": "/srv/same", "rule": "OTHER-RULE",
                              "image": "other-program", "attack": ["T1059"], "severity": "low"}),
        ("finding", when(4), {"summary": "a rule of the console's", "path": "/srv/same", "rule": "MY-RULE",
                              "attack": []}),
        ("hole", when(5), "same hole detail"),
        ("watch", when(6), None), ("watch", when(7), None)])
    for i, line in enumerate(lines):
        if i != 5:
            s.take(tenant, endpoint, line, when(10 + i))
    return {"tenant": tenant, "endpoint": endpoint, "lines": lines}


# --- decision 1: what is taken out of a line ---------------------------------------------------------------------

def test_the_forms_read_are_the_engine_s_own():
    assert store.RULE_FORM.pattern == rules_engine.RULE_ID.pattern and store.RULE_MOST == ruleform.ID_MAX
    assert store.LEVELS == event.SEVERITIES + ("info", event.HOLE)
    assert store.TECHNIQUE.pattern.replace("[0-9]", r"\d") == event.ATTACK_ID.pattern
    assert store.FIELDS == ("rule", "level", "techniques", "time", "program") and store.LINE_KINDS == event.KINDS


def finding_line(**changed):
    obj = {"kind": "finding", "severity": "high", "time": "2026-11-28T10:00:00.000Z", "summary": "s",
           "rule": {"id": "SAME-RULE", "attack": ["T1059", "T1059.001"]}, "subject": {"image": "same-program"}}
    for key, value in changed.items():
        part, _, sub = key.partition("__")
        if sub:
            obj[part] = dict(obj[part], **{sub: value})
        else:
            obj[part] = value
    return json.dumps(obj).encode("ascii")


def test_five_things_are_read_by_the_engine_s_form_and_a_thing_not_of_it_is_not_read():
    assert store.taken(finding_line()) == {"rule": "SAME-RULE", "level": "high", "techniques": ",T1059,T1059.001,",
                                           "time": "2026-11-28T10:00:00.000Z", "program": "same-program"}
    assert store.taken(finding_line(rule__attack=[]))["techniques"] == store.DECLARED_NONE
    assert store.techniques_of(store.DECLARED_NONE) == [] and store.techniques_of(None) is None
    assert store.techniques_of(",T1059,T1059.001,") == ["T1059", "T1059.001"]
    wrong = {"rule__id": "lower-case", "severity": "urgent", "rule__attack": ["T1059", "T1059"], "time": "noon",
             "subject__image": "a" + chr(0) + "b"}
    for key, value in wrong.items():
        got = store.taken(finding_line(**{key: value}))
        field = {"rule": "rule", "severity": "level", "time": "time", "subject": "program"}[key.split("__")[0]]
        field = "techniques" if key == "rule__attack" else field
        assert got[field] is None and sum(v is None for v in got.values()) == 1, key
    assert store.taken(finding_line(rule__id="A-" + "B" * 47))["rule"] is None   # past the engine's 48
    assert store.taken(finding_line(subject__image="p" * 201))["program"] is None   # past NAME bytes
    assert store.taken(finding_line(rule__attack=["T1059", "T" + chr(0x661) * 4]))["techniques"] is None
    assert store.taken(finding_line(subject__image="\ud800"))["program"] is None
    for line in (b"", b"no event", b'["a list"]', chr(0x645).encode("utf-8"), b'{"kind": "note"}'):
        assert store.taken(line) == dict.fromkeys(store.FIELDS), line


def test_the_five_things_are_written_in_the_act_that_keeps_the_line_and_a_digest_alone_has_none(url, tmp_path):
    with store.open(url) as s:
        a = organisation(s, tmp_path, "alpha")
        rows = s.copy_rows(a["tenant"], "event_fields")
        held = s.events(a["tenant"])
        assert [r["seq"] for r in rows] == [e["seq"] for e in held] and len(rows) == 6
        assert [store.taken(e["line"]) for e in held] == [
            {"rule": r["rule_id"], "level": r["level"], "techniques": r["techniques"], "time": r["engine_time"],
             "program": r["program"]} for r in rows]
        assert [r["rule_id"] for r in rows] == [None, "SAME-RULE", "OTHER-RULE", "MY-RULE", None, None]
        assert rows[3]["techniques"] == store.DECLARED_NONE and rows[1]["program"] == "same-program"
        s.take_run(a["tenant"], a["endpoint"], "r-1", 0, None, when(30), counted={
            "sha256": "ab" * 32, "prev": "cd" * 32, "host": "same-host.example", "run": "x", "n": 4})
        last = s.copy_rows(a["tenant"], "event_fields")[-1]
        assert s.events(a["tenant"], newest=True, limit=1)[0]["line"] == b"" and all(
            last[k] is None for k in ("rule_id", "level", "techniques", "engine_time", "program"))


def test_lines_held_before_are_filled_at_the_step_in_bounded_batches_tenant_by_tenant(url, tmp_path, monkeypatch):
    with store.open(url) as s:
        a, b = organisation(s, tmp_path, "alpha"), organisation(s, tmp_path, "beta")
        before = {t: s.copy_rows(t, "event_fields") for t in (a["tenant"], b["tenant"])}
        events = {t: s.events(t) for t in (a["tenant"], b["tenant"])}
    made = store._engine(url)   # the store as version 6 left it: no table of version 7, none of its indexes
    with made.begin() as c:
        for index in store.SEVENTH_INDEXES:
            index.drop(c)
        store.EVENT_FIELDS.drop(c)
        c.execute(store.update(store.SCHEMA).values(version=6, copying=None))
    made.dispose()
    assert "raqib2_event_fields" not in fx.held_tables(url)
    with pytest.raises(store.StoreError, match="older than this store's"):
        store.open_source(url)
    monkeypatch.setattr(store, "FILL_BATCH", 2)   # bounded batches: twelve lines of two tenants, two at a time
    with store.open(url) as s:
        assert s.version == store.VERSION == 7
        for t in (a["tenant"], b["tenant"]):
            assert s.copy_rows(t, "event_fields") == before[t] and s.events(t) == events[t]
    engine = store._engine(url)
    try:
        held = {i["name"] for name in ("raqib2_events", "raqib2_findings", "raqib2_runs", "raqib2_event_fields")
                for i in store.inspect(engine).get_indexes(name)}
    finally:
        engine.dispose()
    assert {"raqib2_events_endpoint", "raqib2_events_received", "raqib2_findings_moment", "raqib2_runs_made",
            "raqib2_event_fields_rule", "raqib2_event_fields_program"} <= held


def test_the_fill_reads_each_tenant_apart_and_fills_only_what_has_none(url, tmp_path, monkeypatch):
    with store.open(url) as s:
        a, b = organisation(s, tmp_path, "alpha"), organisation(s, tmp_path, "beta")
        made = store._engine(url)
        with made.begin() as c:
            c.execute(store.delete(store.EVENT_FIELDS).where(store.EVENT_FIELDS.c.tenant == b["tenant"],
                                                             store.EVENT_FIELDS.c.seq > 2))
            monkeypatch.setattr(store, "FILL_BATCH", 2)
            assert store._fill(c) == 4
            assert store._fill(c) == 0
        made.dispose()
        assert len(s.copy_rows(b["tenant"], "event_fields")) == 6 == len(s.copy_rows(a["tenant"], "event_fields"))


# --- decision 2: an endpoint's timeline ----------------------------------------------------------------------------

def test_the_timeline_reads_each_source_bounded_newest_first_and_says_where_it_reached_its_bound(url, tmp_path):
    with store.open(url) as s:
        a = organisation(s, tmp_path, "alpha")
        t, e = a["tenant"], a["endpoint"]
        assert s.timeline(t, "no-such.example", when(0), when(60)) is None
        s.gap_add(t, e, "same gap detail", when(20))
        for n, (digest, prev) in enumerate((("ab" * 32, event.FIRST), ("cd" * 32, "ab" * 32))):   # counted alone
            s.take_run(t, e, "sending-1", n, None, when(21), counted={"sha256": digest, "prev": prev,
                                                                     "host": "h", "run": "r", "n": n + 1})
        assert s.silences(t, when(25)) == 1   # silent: last heard at 20, three beats of 60 s
        assert s.heard(t, e, when(30)) is True
        assert s.silences(t, when(40)) == 0   # a pass ten minutes after the last: the server's absence
        got = s.timeline(t, e, when(0), when(60))
        assert [r["seq"] for r in got["lines"]] == sorted([r["seq"] for r in got["lines"]], reverse=True)
        assert len(got["lines"]) == 6 and got["lines"][0]["broken"] and all(r["read"] for r in got["lines"])
        assert {r["rule_id"] for r in got["lines"]} == {None, "SAME-RULE", "OTHER-RULE", "MY-RULE"}
        assert [f["kind"] for f in got["findings"]] == [store.HEARD_AGAIN, store.SILENT, store.GAP]
        assert [f["kind"] for f in got["absences"]] == [store.ABSENT]
        assert [(r["run"], r["count"], r["whole"]) for r in got["runs"]] == [("sending-1", 2, 0)]
        assert got["silent_before"] is None and got["bounded"] == dict.fromkeys(
            ("lines", "findings", "absences", "runs"), False)
        cut = s.timeline(t, e, when(0), when(60), limit=2)
        assert len(cut["lines"]) == 2 and cut["bounded"]["lines"] and cut["bounded"]["findings"]
        assert not cut["bounded"]["runs"] and cut["lines"] == got["lines"][:2]
        assert s.timeline(t, e, when(26), when(28))["silent_before"]["kind"] == store.SILENT   # silent as it began
        assert s.timeline(t, e, when(31), when(32))["silent_before"] is None
        assert s.timeline(t, e, when(0), when(15))["lines"] == got["lines"][-5:]   # the span's end is not taken
        for since, until in ((when(0), when(0)), (when(10), when(0)), (when(0), when(7 * 24 * 60, 1)), ("x", when(1))):
            with pytest.raises(store.StoreError):
                s.timeline(t, e, since, until)
        with pytest.raises(store.StoreError, match="limit"):
            s.timeline(t, e, when(0), when(1), limit=store.TIMELINE_MOST + 1)


# --- decision 3: the search ----------------------------------------------------------------------------------------

def seqs(got):
    return [r["seq"] for r in got["rows"]]


def test_the_search_finds_by_each_fixed_field_exactly_newest_first(url, tmp_path):
    with store.open(url) as s:
        a = organisation(s, tmp_path, "alpha")
        t, span = a["tenant"], (when(0), when(60))
        every = s.search_fleet(t, *span)
        assert every["source"] == "lines" and len(every["rows"]) == 6 and seqs(every) == sorted(seqs(every))[::-1]
        assert every["more"] is False and every["bounded"] is False and every["next"] is None
        by = lambda **k: [r["rule_id"] for r in s.search_fleet(t, *span, **k)["rows"]]
        assert by(rule="SAME-RULE") == ["SAME-RULE"] and by(rule="SAME-RUL") == []
        assert by(technique="T1059") == ["OTHER-RULE", "SAME-RULE"]   # a parent finds its sub-techniques
        assert by(technique="T1059.001") == ["SAME-RULE"] and by(technique="T1003") == ["SAME-RULE"]
        assert by(technique="T1005") == [] and by(level="low") == ["OTHER-RULE"]
        assert by(program="same-program") == ["SAME-RULE"] and by(program="same") == []
        assert by(kind="hole") == [None] and len(by(kind="watch")) == 2 and by(kind="tree") == []
        assert len(by(broken=True)) == 1 and len(by(broken=False)) == 5
        assert by(endpoint="same-endpoint.example") == by() and by(endpoint="other.example") == []
        assert by(unread="program") == [None, None, "MY-RULE", None]   # the starts, the hole, a rule of no image
        assert by(unread="techniques") == [None, None, None]   # the starts and the hole; MY-RULE declared none
        assert by(words="SAME words") == ["SAME-RULE"] and by(words="same-rule") == []   # the summary alone
        assert by(words="hole detail") == [None] and by(words="%") == [] and by(words="_") == []
        assert by(rule="SAME-RULE", level="low") == [] and by(technique="T1059", program="other-program") == [
            "OTHER-RULE"]
        assert s.search_fleet(t, when(0), when(13))["rows"] == every["rows"][-3:]


def test_the_server_s_own_findings_are_searched_by_their_kind_and_hold_no_rule(url, tmp_path):
    with store.open(url) as s:
        a = organisation(s, tmp_path, "alpha")
        t, e, span = a["tenant"], a["endpoint"], (when(0), when(60))
        s.gap_add(t, e, "Same Gap detail", when(20))
        got = s.search_fleet(t, *span, kind=store.GAP)
        assert got["source"] == "findings" and [r["detail"] for r in got["rows"]] == ["Same Gap detail"]
        assert s.search_fleet(t, *span, kind=store.GAP, words="same gap")["rows"] == got["rows"]
        assert s.search_fleet(t, *span, kind=store.SILENT)["rows"] == []
        with pytest.raises(store.StoreError, match="of the kept lines"):
            s.search_fleet(t, *span, kind=store.GAP, rule="SAME-RULE")


def test_a_search_pages_and_says_how_far_it_read_where_it_met_its_bound(url, tmp_path, monkeypatch):
    with store.open(url) as s:
        a = organisation(s, tmp_path, "alpha")
        t, span = a["tenant"], (when(0), when(60))
        every = seqs(s.search_fleet(t, *span))
        first = s.search_fleet(t, *span, limit=4)
        assert seqs(first) == every[:4] and first["more"] and first["next"] == every[3]
        rest = s.search_fleet(t, *span, limit=4, before=first["next"])
        assert seqs(rest) == every[4:] and not rest["more"] and rest["next"] is None
        monkeypatch.setattr(store, "SEARCH_ASKED", 3)
        met = s.search_fleet(t, *span, words="summary")
        assert met["rows"] == [] and met["bounded"] and met["read"] == 3 and met["next"] == every[2]
        assert met["reached"] == s.events(t, newest=True, limit=3)[-1]["received"]
        on = s.search_fleet(t, *span, words="summary", before=met["next"])
        assert [r["rule_id"] for r in on["rows"]] == ["SAME-RULE"] and on["bounded"]
        monkeypatch.setattr(store, "SEARCH_ASKED", 10)
        found = s.search_fleet(t, *span, words="summary", limit=1)   # a page full before the bound: more, not met
        assert found["more"] is False and found["bounded"] is False and found["read"] == 6


def test_a_value_that_does_not_fit_its_field_is_refused_in_words_that_do_not_say_it_back(url, tmp_path):
    with store.open(url) as s:
        a = organisation(s, tmp_path, "alpha")
        t, span = a["tenant"], (when(0), when(60))
        wrong = {"kind": "wrong-kind-value", "rule": "wrong-rule-value", "technique": "T10590", "level": "wrongish",
                 "broken": "wrong-broken", "program": "wrong" + chr(10) + "program", "words": "w" * 201,
                 "unread": "wrong-unread", "endpoint": "wrong" + chr(9)}
        for field, value in wrong.items():
            with pytest.raises(store.StoreError) as refused:
                s.search_fleet(t, *span, **{field: value})
            assert value not in str(refused.value) and "wrong" not in str(refused.value), field
        with pytest.raises(store.StoreError, match="as read and as not read"):
            s.search_fleet(t, *span, rule="SAME-RULE", unread="rule")
        for since, until in ((when(0), when(31 * 24 * 60, 1)), (when(1), when(0))):
            with pytest.raises(store.StoreError, match="at most 31 days"):
                s.search_fleet(t, since, until)
        assert len(s.search_fleet(t, when(0), when(31 * 24 * 60))["rows"]) == 6


# --- decision 4: one tenant in every read -------------------------------------------------------------------------

def test_two_tenants_of_the_same_names_rules_and_words_each_read_their_own_alone(url, tmp_path):
    with store.open(url) as s:
        a, b = organisation(s, tmp_path, "alpha"), organisation(s, tmp_path, "beta")
        s.gap_add(a["tenant"], a["endpoint"], "same gap detail", when(20))
        again = fx.engine_lines(tmp_path / "again.jsonl", "same-run-2", "same-host.example", 60.0, [
            ("finding", when(8), {"summary": "same words again", "path": "/srv/same", "rule": "SAME-RULE"})])
        s.take(b["tenant"], b["endpoint"], again[0], when(18))   # the second holds one line more of the same
        span = (when(0), when(60))
        assert a["lines"] == b["lines"]   # the same bytes, in both
        for one, count in ((a, 1), (b, 2)):
            mine = s.search_fleet(one["tenant"], *span, rule="SAME-RULE", words="same words")
            assert len(mine["rows"]) == count and mine["rows"][-1]["line"] == one["lines"][1]
            lines = s.timeline(one["tenant"], one["endpoint"], *span)["lines"]
            assert len(lines) == 5 + count and [r["seq"] for r in lines] == list(range(5 + count, 0, -1))
        assert len(s.search_fleet(a["tenant"], *span, kind=store.GAP)["rows"]) == 1
        assert s.search_fleet(b["tenant"], *span, kind=store.GAP)["rows"] == []
        assert len(s.timeline(a["tenant"], a["endpoint"], *span)["findings"]) == 1
        assert s.timeline(b["tenant"], b["endpoint"], *span)["findings"] == []
        alone = store.new_tenant_id()
        s.tenant_add(alone, "Same organisation gamma", when(0))
        assert s.timeline(alone, a["endpoint"], *span) is None
        empty = s.search_fleet(alone, *span, rule="SAME-RULE", words="same words")
        assert empty == {"source": "lines", "rows": [], "more": False, "read": 0, "bounded": False, "reached": None,
                         "next": None}
        assert re.match(r"[0-9a-f]{32}\Z", alone)


# --- decisions 2 to 6 on the console's pages -----------------------------------------------------------------------

def console(url, clock):
    clock.t = web.seconds(when(60))   # the lines of the tests were received before the console's now
    s, code, application = made(url)
    c = client(application)
    assert first_run(c, code).status_code == 200
    assert sign_in(c, "Alpha organisation", "alpha-admin").status_code == 303
    return s, s.tenant_named("Alpha organisation"), application, c


def recorded(s, tenant):
    return [r["what"] for r in s.record(tenant, limit=store.BATCH_MOST)]


def test_the_timeline_page_says_each_source_newest_first_and_its_opening_is_one_line_of_the_record(url, tmp_path,
                                                                                                   clock, monkeypatch):
    s, tenant, application, c = console(url, clock)
    try:
        a = organisation(s, tmp_path, "alpha", tenant=tenant)
        name = a["endpoint"]
        jumped = fx.engine_lines(tmp_path / "jump.jsonl", "jump-run", "same-host.example", 60.0, [
            ("watch", when(9), None), ("watch", when(3), None)])   # its own time runs back inside its run
        for line in jumped:
            s.take(tenant, name, line, when(17))
        s.gap_add(tenant, name, "same gap detail", when(20))
        s.silences(tenant, when(25))
        s.heard(tenant, name, when(30))
        s.silences(tenant, when(40))
        held = recorded(s, tenant)
        page = c.get("/timeline?name=" + name)
        assert page.status_code == 200
        for said in ("T1059.001, T1003", "T1059", words.TECHNIQUES_NONE, words.NOT_READ, words.TECHNIQUES_SAID,
                     words.STATES["silent"], words.STATES["absent"], words.STATES["jump"], words.clock_jumped(when(9)),
                     words.SIGHT, "same-program", "SAME-RULE", words.silent_between(when(20), when(30)),
                     words.TIMELINE_RECORD_ALONE, words.TIMELINE_PERSON, words.ABSENCE_SAID):
            assert escaped(said) in page.text, said
        assert page.text.index("same gap detail") < page.text.index("Same Words in a summary")   # newest first
        assert page.text.count(escaped(words.clock_jumped(when(9)))) == 1
        rows = 8 + 3 + 1 + 1   # the kept lines, the endpoint's findings, the absence, the silence
        assert recorded(s, tenant) == held + [words.record_timeline(name, when(60 - 24 * 60), when(60), rows)]
        assert "Same Words" not in recorded(s, tenant)[-1]   # never the rows
        assert c.get("/timeline?name=no-such.example").status_code == 404
        for query in ("&since=not-a-time-value&until=2026-11-28", "&hours=25", "&since=2026-11-20&until=2026-11-28",
                      "&since=2026-11-28T10:30&until=2026-11-28T10:00"):
            refused = c.get("/timeline?name=" + name + query)
            assert refused.status_code == 400 and "not-a-time-value" not in refused.text, query
        assert recorded(s, tenant) == held + [words.record_timeline(name, when(60 - 24 * 60), when(60), rows)]
        narrow = c.get("/timeline?name=%s&since=2026-11-28T10:10&until=2026-11-28T10:12" % name)
        assert narrow.status_code == 200 and recorded(s, tenant)[-1] == words.record_timeline(
            name, when(10), when(12), 2)
        monkeypatch.setattr(store, "TIMELINE_MOST", 2)
        cut = c.get("/timeline?name=" + name).text
        assert escaped(words.timeline_bounded("lines", 2)) in cut and escaped(words.timeline_bounded("findings", 2)) in cut
        assert escaped(words.timeline_bounded("runs", 2)) not in cut
        assert 'href="/timeline?name=same-endpoint.example"' in c.get("/endpoint?name=" + name).text
        for role in ("analyst", "auditor"):
            add_account(s, tenant, "alpha-" + role, role, "alpha-admin")
            other = client(application)
            assert sign_in(other, "Alpha organisation", "alpha-" + role).status_code == 303
            assert other.get("/timeline?name=" + name).status_code == 200
            assert recorded(s, tenant)[-1].startswith("opened the timeline of the endpoint " + name)
            assert s.record(tenant, newest=True, limit=1)[0]["who"] == "alpha-" + role
    finally:
        s.close()


def test_the_search_page_records_each_search_never_its_words_and_a_sealed_next_page_not_again(url, tmp_path, clock,
                                                                                              monkeypatch):
    s, tenant, application, c = console(url, clock)
    try:
        a = organisation(s, tmp_path, "alpha", tenant=tenant)
        s.gap_add(tenant, a["endpoint"], "same gap detail", when(20))
        held = len(recorded(s, tenant))
        form = c.get("/search")
        assert form.status_code == 200 and len(recorded(s, tenant)) == held   # the form alone: nothing searched
        got = c.get("/search?hours=24&rule=SAME-RULE&technique=T1059&words=SAME+words")
        assert got.status_code == 200 and "Same Words in a summary" in got.text and "OTHER-RULE" not in got.text
        assert 'href="/timeline?name=same-endpoint.example"' in got.text
        assert recorded(s, tenant)[held:] == [words.record_search(
            "lines", [("rule", "SAME-RULE"), ("technique", "T1059")], when(60 - 24 * 60), when(60), 1, True)]
        assert "same words" not in recorded(s, tenant)[-1].lower()
        refused = c.get("/search?hours=24&rule=not-a-rule-value&technique=T12&words=" + "w" * 201)
        assert refused.status_code == 400 and "not-a-rule-value" not in refused.text and "w" * 201 not in refused.text
        assert escaped(words.search_wrong(["rule", "technique", "words"])) in refused.text
        assert len(recorded(s, tenant)) == held + 1   # refused: nothing read, nothing written
        mixed = c.get("/search?hours=24&kind=gap&rule=SAME-RULE")
        assert mixed.status_code == 400 and escaped(words.SEARCH_REFUSED) in mixed.text
        found = c.get("/search?hours=24&kind=gap")
        assert "same gap detail" in found.text and escaped(words.SEARCH_FINDINGS) in found.text
        assert recorded(s, tenant)[-1].startswith("searched the server's own findings by kind gap")
        monkeypatch.setattr(web, "PAGE", 2)
        first = c.get("/search?hours=24&broken=no")
        assert first.text.count('<tr class=') == 2
        later = re.search(r'href="(/search\?[^"]+)"', first.text).group(1).replace("&amp;", "&")
        count = len(recorded(s, tenant))
        second = c.get(later)
        assert second.status_code == 200 and second.text.count('<tr class=') == 2 and len(recorded(s, tenant)) == count
        forged = re.sub(r"seal=[0-9a-f]+", "seal=" + "0" * web.SEAL_DIGITS, later)
        assert c.get(forged).status_code == 200 and len(recorded(s, tenant)) == count + 1   # unsealed: written
        moved = later.replace("broken=no", "broken=yes")
        assert c.get(moved).status_code == 200 and len(recorded(s, tenant)) == count + 2   # another search's seal
        monkeypatch.setattr(store, "SEARCH_ASKED", 2)
        met = c.get("/search?hours=24&words=summary").text
        assert escaped(words.search_bounded(2, when(14))) in met
        for role in ("analyst", "auditor"):
            add_account(s, tenant, "alpha-" + role, role, "alpha-admin")
            other = client(application)
            assert sign_in(other, "Alpha organisation", "alpha-" + role).status_code == 303
            assert other.get("/search?hours=24&level=low").status_code == 200
            assert s.record(tenant, newest=True, limit=1)[0]["who"] == "alpha-" + role
    finally:
        s.close()


def test_an_operator_searches_inside_the_one_customer_entered_and_its_record_says_so(url, tmp_path, clock, capsys):
    clock.t = web.seconds(when(60))
    p = provider_installation(url, clock, capsys)
    s, op = p["store"], p["op"]
    try:
        alpha = s.tenant_named("Alpha organisation")
        organisation(s, tmp_path, "alpha", tenant=alpha)
        assert op.get("/search?hours=24").headers["location"] == "/provider"   # not entered: no search
        assert op.get("/timeline?name=same-endpoint.example").headers["location"] == "/provider"
        assert "/search" not in op.get("/provider").text
        form = form_of(op.get("/provider"))
        assert op.post("/provider", data={"form": form, "act": "enter", "role": "auditor", "tenant": alpha}).headers[
            "location"] == "/fleet"
        assert op.get("/search?hours=24&rule=SAME-RULE").status_code == 200
        assert op.get("/timeline?name=same-endpoint.example").status_code == 200
        lines = s.record(alpha, newest=True, limit=2)
        assert [r["who"] for r in lines] == ["op-one@provider"] * 2
        assert lines[1]["what"].startswith("searched the kept lines by rule SAME-RULE")
    finally:
        s.close()


def test_two_tenants_of_the_same_names_see_their_own_alone_on_the_pages(url, tmp_path, clock):
    s, alpha, application, c = console(url, clock)
    try:
        beta = store.new_tenant_id()
        s.tenant_add(beta, "Beta organisation", when(0))
        add_account(s, beta, "alpha-admin", "administrator")   # the same name of an account, in the other
        organisation(s, tmp_path, "alpha", tenant=alpha)
        organisation(s, tmp_path, "beta", tenant=beta)
        s.gap_add(alpha, "same-endpoint.example", "the first's own gap", when(20))
        again = fx.engine_lines(tmp_path / "again.jsonl", "same-run-2", "same-host.example", 60.0, [
            ("finding", when(8), {"summary": "same words again", "path": "/srv/same", "rule": "SAME-RULE"})])
        s.take(beta, "same-endpoint.example", again[0], when(18))
        b = client(application)
        assert sign_in(b, "Beta organisation", "alpha-admin").status_code == 303
        for who, rows in ((c, 1), (b, 2)):
            page = who.get("/search?hours=24&rule=SAME-RULE&words=same+words").text
            assert page.count("<tr class=") == rows
        assert "the first&#39;s own gap" in c.get("/search?hours=24&kind=gap").text
        assert "the first" not in b.get("/search?hours=24&kind=gap").text
        assert "the first" not in b.get("/timeline?name=same-endpoint.example").text
        assert "same words again" in b.get("/timeline?name=same-endpoint.example").text
        assert "same words again" not in c.get("/timeline?name=same-endpoint.example").text
        assert sum(w.startswith("searched") for w in recorded(s, alpha)) == 2
        assert sum(w.startswith("searched") for w in recorded(s, beta)) == 2
        assert sum(w.startswith("opened the timeline") for w in recorded(s, alpha)) == 1
        assert sum(w.startswith("opened the timeline") for w in recorded(s, beta)) == 2
    finally:
        s.close()
