"""ADR-0016 (P5.1): investigation, first - the store's seventh form, an endpoint's timeline, the search across a
fleet, ATT&CK as the endpoint's engine declared it. On SQLite and on each database RAQIB2_TEST_DATABASES names; none
skips. Two tenants hold the same names, rules and words (decision 4)."""

import ast
import datetime
import html
import json
import re

import pytest
from raqib import event, ruleform
from raqib.rules import engine as rules_engine

import server_fixtures as fx
from raqib2 import cli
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
    other = "".join(chr(0x660 + int(d)) if d.isdigit() else d for d in "2026-11-28T10:00:00.000Z")
    assert store.taken(finding_line(time=other))["time"] is None   # A-2: an engine's time of ASCII digits alone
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


def downgraded(url):
    """The store as version 6 left it: no table of version 7, none of its indexes, its number 6."""
    made = store._engine(url)
    with made.begin() as c:
        for index in store.SEVENTH_INDEXES:
            index.drop(c)
        store.EVENT_FIELDS.drop(c)
        c.execute(store.update(store.SCHEMA).values(version=6, copying=None))
    made.dispose()


def test_lines_held_before_are_filled_at_the_step_in_bounded_batches_tenant_by_tenant(url, tmp_path, monkeypatch):
    """A-6 (F-13): the batches counted, the tenants paged under a lowered bound; A-9: the count said at the opening."""
    with store.open(url) as s:
        filled = [organisation(s, tmp_path, word) for word in ("alpha", "beta", "gamma")]
        tenants = sorted(f["tenant"] for f in filled)
        before = {t: s.copy_rows(t, "event_fields") for t in tenants}
        events = {t: s.events(t) for t in tenants}
        assert s.filled is None   # made at the seventh form: no step ran
    downgraded(url)
    assert "raqib2_event_fields" not in fx.held_tables(url)
    with pytest.raises(store.Older, match="older than this store's"):
        store.open_source(url)
    monkeypatch.setattr(store, "FILL_BATCH", 4)    # six lines a tenant: a batch of four, one of two
    monkeypatch.setattr(store, "FILL_TENANTS", 2)  # three tenants: a read of two, then one of one
    batches, real = [], store._fill_batch
    monkeypatch.setattr(store, "_fill_batch", lambda c, tenant, after, batch: (
        batches.append((tenant, after, batch)), real(c, tenant, after, batch))[1])
    with store.open(url) as s:
        assert s.version == store.VERSION == 8 and s.filled == 18
        for t in tenants:
            assert s.copy_rows(t, "event_fields") == before[t] and s.events(t) == events[t]
    assert [(t, b) for t, _a, b in batches] == [(t, 4) for t in tenants for _ in range(2)]
    assert [a for _t, a, _b in batches] == [0, 4] * 3   # each from where its last ended
    engine = store._engine(url)
    try:
        held = {i["name"] for name in ("raqib2_events", "raqib2_findings", "raqib2_runs", "raqib2_event_fields",
                                       "raqib2_record") for i in store.inspect(engine).get_indexes(name)}
    finally:
        engine.dispose()
    assert {"raqib2_events_endpoint", "raqib2_events_received", "raqib2_findings_moment", "raqib2_runs_made",
            "raqib2_event_fields_rule", "raqib2_event_fields_program", "raqib2_record_who"} <= held
    with store.open(url) as s:
        assert s.filled is None   # moved once


def test_the_server_s_opening_says_how_many_lines_the_step_filled_and_how_long_it_took(tmp_path, capsys,
                                                                                       monkeypatch):
    """A-9 (F-9): `raqib2 server run` moves a store of the sixth form forward and says the fill in a line."""
    monkeypatch.setattr(web, "serve", lambda *a, **k: None)
    at = fx.sqlite_url(tmp_path)
    assert cli.main(["server", "init", "--db", at, "--organisation", "Alpha organisation"]) == 0
    with store.open(at) as s:
        organisation(s, tmp_path, "alpha", tenant=s.tenant_named("Alpha organisation"))
    downgraded(at)
    capsys.readouterr()
    assert cli.main(["server", "run", "--db", at]) == 0
    said = capsys.readouterr().out.splitlines()
    assert re.match(r"raqib2 server run: the store was moved to its seventh form: 6 lines held before were read "
                    r"and filled, in [0-9]+\.[0-9] s, before the console started\Z", said[0]), said
    assert cli.main(["server", "run", "--db", at]) == 0
    assert "seventh form" not in capsys.readouterr().out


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
        day = when(3 * 24 * 60 + 7)   # a time unlike the example the refusal gives
        other = "".join(chr(0x660 + int(d)) if d.isdigit() else d for d in day)   # A-2: another script's digits
        for since in (other, " " + day, day[:10], day[:19] + "Z"):
            for read in (lambda: s.search_fleet(t, since, when(3 * 24 * 60 + 60)), lambda: s.timeline(
                    t, a["endpoint"], since, when(3 * 24 * 60 + 60))):
                with pytest.raises(store.StoreError, match="ASCII digits") as refused:
                    read()
                assert since not in str(refused.value)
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


def searched(c, **fields):
    """A-8: a search is a posted form - its words in the body, never in an address."""
    value = form_of(c.get("/search"))
    return c.post("/search", data=dict({"form": value, "hours": "24"}, **fields))


def next_page(c, page):
    """A-8: a search's next page is a posted form of hidden fields - its seal, its fields - never an address."""
    block = page.text.split('<form method="post" action="/search" class="pager">', 1)[1].split("</form>", 1)[0]
    return c.post("/search", data={k: html.unescape(v) for k, v in re.findall(r'name="([^"]+)" value="([^"]*)"',
                                                                             block)})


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
        for said in ("T1059.001, T1003", "T1059", words.TECHNIQUES_NONE, words.LINE_NOT_READ, words.TECHNIQUES_SAID,
                     words.STATES["silent"], words.STATES["absent"], words.STATES["jump"], words.clock_jumped(when(9)),
                     words.SIGHT, "same-program", "SAME-RULE", words.silent_between(when(20), when(30)),
                     words.TIMELINE_RECORD_ALONE, words.TIMELINE_PERSON, words.ABSENCE_SAID,
                     words.TIMELINE_JUMPS_READ):
            assert escaped(said) in page.text, said
        assert page.text.index("same gap detail") < page.text.index("Same Words in a summary")   # newest first
        assert page.text.count(escaped(words.clock_jumped(when(9)))) == 1
        rows = 8 + 3 + 1 + 1   # the kept lines, the endpoint's findings, the absence, the silence
        assert recorded(s, tenant) == held + [words.record_timeline(name, when(60 - 24 * 60), when(60), rows)]
        assert "Same Words" not in recorded(s, tenant)[-1]   # never the rows
        assert c.get("/timeline?name=no-such.example").status_code == 404
        arabic = "".join(chr(0x660 + int(d)) if d.isdigit() else d for d in when(10))   # another script's digits
        for query in ("&since=not-a-time-value&until=" + when(12), "&hours=25", "&since=%s&until=%s" % (
                when(-8 * 24 * 60), when(0)), "&since=%s&until=%s" % (when(30), when(0)),
                "&since=2026-11-28&until=2026-11-29", "&since=2026-11-28T10:10&until=2026-11-28T10:12",
                "&since=%s&until=%s" % (arabic, when(12)), "&since=%%20%s&until=%s" % (when(10), when(12))):
            refused = c.get("/timeline?name=" + name + query)
            assert refused.status_code == 400 and "not-a-time-value" not in refused.text, query
            assert arabic not in refused.text
        assert recorded(s, tenant) == held + [words.record_timeline(name, when(60 - 24 * 60), when(60), rows)]
        narrow = c.get("/timeline?name=%s&since=%s&until=%s" % (name, when(10), when(12)))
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


def test_a_blind_time_is_never_shown_as_a_quiet_one(url, tmp_path, clock):
    """A-1 (F-1): an absence written after the span whose blind time touches it is a row of it; the timer's own word
    where the span reaches past its last pass or it never passed; the quiet word only over a span judged through."""
    s, tenant, application, c = console(url, clock)
    try:
        name = "quiet-endpoint.example"
        s.endpoint_heard(tenant, name, fx.ENGINE_VERSION, "p-1", [], when(0))
        span = "/timeline?name=%s&since=%s&until=%s" % (name, when(5), when(6))
        never = c.get(span).text
        assert escaped(words.TIMER_NEVER) in never and escaped(words.TIMELINE_QUIET) not in never
        s.endpoint_heard(tenant, name, fx.ENGINE_VERSION, "p-1", [], when(1))
        assert s.silences(tenant, when(1)) == 0   # the timer's first pass, at one minute
        assert s.silences(tenant, when(50)) == 0   # its next, at fifty: an absence, written after the span
        assert [f["kind"] for f in s.findings(tenant)][-1] == store.ABSENT
        blind = c.get(span).text
        assert escaped(words.ABSENCE_SAID) in blind and escaped(words.TIMELINE_QUIET) not in blind
        assert blind.count('class="state state-absent"') == 1
        later = "/timeline?name=%s&since=%s&until=%s" % (name, when(51), when(52))
        stalled = c.get(later).text   # the timer's last pass at fifty, the span to fifty-two: past its allowance
        assert escaped(words.timer_old(when(50), words.ago(10 * 60))) in stalled
        assert escaped(words.TIMELINE_QUIET) not in stalled
        s.endpoint_heard(tenant, name, fx.ENGINE_VERSION, "p-1", [], when(50, 10), beat=3600)
        for k in range(1, 20):   # the timer passing every half minute, to the span's end
            assert s.silences(tenant, when(50, 30 * k)) == 0
        quiet = c.get("/timeline?name=%s&since=%s&until=%s" % (name, when(55), when(60))).text
        assert escaped(words.TIMELINE_QUIET) in quiet and escaped(words.ABSENCE_SAID) not in quiet
        assert escaped(words.TIMER_NEVER) not in quiet and "timer last finished" not in quiet
    finally:
        s.close()


def test_a_silence_at_the_findings_bound_says_what_is_not_known(url, tmp_path, clock, monkeypatch):
    """A-10 (F-10): where the server's findings met their bound, a silence open before the span is said as not known
    to have ended; a silence judged again with no hearing read between is said so."""
    s, tenant, application, c = console(url, clock)
    try:
        name = "silent-endpoint.example"
        s.endpoint_heard(tenant, name, fx.ENGINE_VERSION, "p-1", [], when(0))
        assert s.silences(tenant, when(4)) == 1   # silent before the span
        for minute in (21, 22, 23):
            s.gap_add(tenant, name, "gap %d" % minute, when(minute))   # each hears it: the first ends the silence
        monkeypatch.setattr(store, "TIMELINE_MOST", 2)
        page = c.get("/timeline?name=%s&since=%s&until=%s" % (name, when(10), when(30))).text
        assert escaped(words.timeline_bounded("findings", 2)) in page
        assert escaped(words.silent_unknown(when(0))) in page   # its hearing again is among the findings not read
        assert escaped(words.silent_open(when(0))) not in page
        rows = web.timeline_rows({"lines": [], "absences": [], "runs": [], "findings": [
            {"seq": 2, "kind": store.SILENT, "at": when(20), "heard": when(17), "alarm": 1, "endpoint": name,
             "beat": 60, "detail": None}], "silent_before": {"seq": 1, "kind": store.SILENT, "at": when(4),
                                                              "heard": when(0)},
            "bounded": {"lines": False, "findings": False, "absences": False, "runs": False}}, when(10))
        said = [r["said"] for r in rows if r["source"] == "silence"]
        assert said == [words.silent_open(when(17)), words.silent_again(when(0), when(20))]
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
        addressed = c.get("/search?hours=24&words=SAME+words")   # A-8: an address searches nothing
        assert "Same Words in a summary" not in addressed.text and len(recorded(s, tenant)) == held
        got = searched(c, rule="SAME-RULE", technique="T1059", words="SAME words")
        assert got.status_code == 200 and "Same Words in a summary" in got.text and "OTHER-RULE" not in got.text
        assert 'href="/timeline?name=same-endpoint.example"' in got.text and escaped(words.SEARCH_ONE_SOURCE) in got.text
        assert recorded(s, tenant)[held:] == [words.record_search(
            "lines", [("rule", "SAME-RULE"), ("technique", "T1059")], when(60 - 24 * 60), when(60), 1, True)]
        assert "same words" not in recorded(s, tenant)[-1].lower() and "pages after it" in recorded(s, tenant)[-1]
        assert c.post("/search", data={"hours": "24", "words": "x"}).status_code == 403   # its form's value first
        refused = searched(c, rule="not-a-rule-value", technique="T12", words="w" * 201, program=" same-program")
        assert refused.status_code == 400 and "not-a-rule-value" not in refused.text and "w" * 201 not in refused.text
        assert escaped(words.search_wrong(["rule", "technique", "program", "words"])) in refused.text
        assert len(recorded(s, tenant)) == held + 1   # refused: nothing read, nothing written
        mixed = searched(c, kind="gap", rule="SAME-RULE")
        assert mixed.status_code == 400 and escaped(words.SEARCH_REFUSED) in mixed.text
        found = searched(c, kind="gap")
        assert "same gap detail" in found.text and escaped(words.SEARCH_FINDINGS) in found.text
        assert recorded(s, tenant)[-1].startswith("searched the server's own findings by kind gap")
        monkeypatch.setattr(web, "PAGE", 2)
        first = searched(c, broken="no", words="a")
        assert first.text.count('<tr class=') == 2 and 'href="/search?' not in first.text
        pager = first.text.split('class="pager">', 1)[1].split("</form>", 1)[0]
        assert 'name="words" value="a"' in pager and 'name="seal"' in pager   # in the body that is posted
        count = len(recorded(s, tenant))
        second = next_page(c, first)
        assert second.status_code == 200 and second.text.count('<tr class=') == 1 and len(recorded(s, tenant)) == count
        forged = first.text.replace('name="seal" value="', 'name="seal" value="0')
        assert next_page(c, type("Page", (), {"text": forged})()).status_code == 200
        assert len(recorded(s, tenant)) == count + 1   # unsealed: written
        moved = first.text.replace('name="broken" value="no"', 'name="broken" value="yes"')
        assert next_page(c, type("Page", (), {"text": moved})()).status_code == 200
        assert len(recorded(s, tenant)) == count + 2   # another search's seal: written
        monkeypatch.setattr(store, "SEARCH_ASKED", 2)
        met = searched(c, words="summary").text   # A-4: met its bound, nothing found among the rows read
        assert escaped(words.search_bounded(2, when(14))) in met and escaped(words.search_rows_none_read(2)) in met
        assert escaped(words.SEARCH_ROWS_NONE) not in met
        for role in ("analyst", "auditor"):
            add_account(s, tenant, "alpha-" + role, role, "alpha-admin")
            other = client(application)
            assert sign_in(other, "Alpha organisation", "alpha-" + role).status_code == 303
            assert searched(other, level="low").status_code == 200
            assert s.record(tenant, newest=True, limit=1)[0]["who"] == "alpha-" + role
    finally:
        s.close()


def test_each_account_writes_a_bounded_number_of_readings_an_hour_and_past_it_is_refused(url, tmp_path, clock,
                                                                                          monkeypatch):
    """A-7 (F-7): a reading not recorded is worse than one refused - past the bound of an hour each timeline and
    search is refused in words, the refusal one line of that hour; the hour turned, it is taken again."""
    s, tenant, application, c = console(url, clock)
    try:
        organisation(s, tmp_path, "alpha", tenant=tenant)
        monkeypatch.setattr(web, "READINGS_AN_HOUR", 2)
        assert c.get("/timeline?name=same-endpoint.example").status_code == 200
        assert searched(c).status_code == 200
        held = recorded(s, tenant)
        for refused in (c.get("/timeline?name=same-endpoint.example"), searched(c, rule="SAME-RULE")):
            assert refused.status_code == 429 and escaped(words.reading_refused(2, when(120))) in refused.text
            assert "Same Words in a summary" not in refused.text
        assert recorded(s, tenant) == held + [words.record_reading_refused(2, when(120))]   # one line of the hour
        add_account(s, tenant, "alpha-analyst", "analyst", "alpha-admin")
        other = client(application)
        assert sign_in(other, "Alpha organisation", "alpha-analyst").status_code == 303
        assert searched(other).status_code == 200   # each account its own bound
        clock.t = web.seconds(when(120))
        assert sign_in(c, "Alpha organisation", "alpha-admin").status_code == 303
        assert c.get("/timeline?name=same-endpoint.example").status_code == 200   # the hour turned
    finally:
        s.close()


def test_every_page_that_shows_techniques_says_decision_6_and_a_technique_not_read_as_not_read(url, tmp_path, clock):
    """A-5 (F-5); A-3 (F-3): the Endpoint's and the Fleet's own words stay theirs."""
    s, tenant, application, c = console(url, clock)
    try:
        organisation(s, tmp_path, "alpha", tenant=tenant)
        for path in ("/endpoint?name=same-endpoint.example", "/findings", "/timeline?name=same-endpoint.example"):
            text = c.get(path).text
            assert escaped(words.TECHNIQUES_SAID) in text and "T1059.001, T1003" in text, path
            assert escaped(words.LINE_NOT_READ) in text, path   # the hole's techniques
        assert "T1059.001, T1003" in searched(c).text and escaped(words.TECHNIQUES_SAID) in searched(c).text
        assert words.NOT_READ == "not read"   # the Endpoint page's own word (tests/test_identity.py holds it there)
        fleet = c.get("/fleet?q=no-such-thing").text
        assert words.SEARCH_NONE == "No endpoint of this organisation is found by that." and words.SEARCH_NONE in fleet
        assert escaped(words.SEARCH_ROWS_NONE) not in fleet and escaped(words.LINE_NOT_READ) not in fleet
    finally:
        s.close()


def test_no_word_of_the_console_is_named_twice():
    """A-3 (F-3): a name of words.py is given once - a new word takes a name of its own."""
    with open(words.__file__, encoding="ascii") as handle:
        tree = ast.parse(handle.read())
    named = [t.id for node in tree.body if isinstance(node, ast.Assign) for t in node.targets
             if isinstance(t, ast.Name)] + [node.name for node in tree.body if isinstance(node, ast.FunctionDef)]
    assert sorted(n for n in set(named) if named.count(n) > 1) == []


def test_an_operator_searches_inside_the_one_customer_entered_and_its_record_says_so(url, tmp_path, clock, capsys):
    clock.t = web.seconds(when(60))
    p = provider_installation(url, clock, capsys)
    s, op = p["store"], p["op"]
    try:
        alpha = s.tenant_named("Alpha organisation")
        organisation(s, tmp_path, "alpha", tenant=alpha)
        assert op.get("/search").headers["location"] == "/provider"   # not entered: no search
        assert op.post("/search", data={"hours": "24"}).headers["location"] == "/provider"
        assert op.get("/timeline?name=same-endpoint.example").headers["location"] == "/provider"
        assert "/search" not in op.get("/provider").text
        form = form_of(op.get("/provider"))
        assert op.post("/provider", data={"form": form, "act": "enter", "role": "auditor", "tenant": alpha}).headers[
            "location"] == "/fleet"
        assert searched(op, rule="SAME-RULE").status_code == 200
        assert op.get("/timeline?name=same-endpoint.example").status_code == 200
        lines = s.record(alpha, newest=True, limit=2)
        assert [r["who"] for r in lines] == ["op-one@provider"] * 2
        assert lines[1]["what"].startswith("searched the kept lines by rule SAME-RULE")
    finally:
        s.close()


def both(s, tmp_path, tenant, word, more):
    """A-6 (F-6): a tenant's endpoint of the same name as the other's - runs with their values, a silence and a
    hearing before the span and inside it, and an absence; more: how many runs and gaps beyond the other's."""
    name = "same-endpoint.example"
    organisation(s, tmp_path, word, tenant=tenant)
    s.endpoint_heard(tenant, name, fx.ENGINE_VERSION, "p-1", [], when(0, 30))

    def passes(first, last):   # the timer, every half minute
        for second in range(first, last + 1, 30):
            s.silences(tenant, when(0, second))

    passes(30, 270)                    # silent at 4:00 (heard at 0:30, a beat of 60 s)
    s.heard(tenant, name, when(5))     # heard again before the span
    passes(300, 540)                   # silent again at 8:30: the span begins at ten
    s.heard(tenant, name, when(12))    # heard again inside it
    passes(570, 750)
    s.silences(tenant, when(20))       # an absence: no pass from 12:30 to 20
    for r in range(1 + more):
        for n, (digest, prev) in enumerate((("ab" * 31 + "%02d" % r, event.FIRST),)):
            s.take_run(tenant, name, "%s-sending-%d" % (word, r), n, None, when(21), counted={
                "sha256": digest, "prev": prev, "host": "h", "run": "r%d" % r, "n": 1})
        s.gap_add(tenant, name, "%s gap %d" % (word, r), when(22))
    return name


def test_two_tenants_of_the_same_endpoint_s_name_each_count_their_own_runs_silences_and_absences(url, tmp_path,
                                                                                                  clock):
    s, alpha, application, c = console(url, clock)
    try:
        beta = store.new_tenant_id()
        s.tenant_add(beta, "Beta organisation", when(0))
        add_account(s, beta, "alpha-admin", "administrator")   # the same name of an account, in the other
        name = both(s, tmp_path, alpha, "alpha", 0)
        both(s, tmp_path, beta, "beta", 2)
        again = fx.engine_lines(tmp_path / "again.jsonl", "same-run-2", "same-host.example", 60.0, [
            ("finding", when(8), {"summary": "same words again", "path": "/srv/same", "rule": "SAME-RULE"})])
        s.take(beta, name, again[0], when(18))
        for tenant, runs, gaps, lines in ((alpha, 1, 1, 6), (beta, 3, 3, 7)):
            got = s.timeline(tenant, name, when(10), when(30))
            assert len(got["runs"]) == runs and [r["whole"] for r in got["runs"]] == [0] * runs
            assert sum(f["kind"] == store.GAP for f in got["findings"]) == gaps and len(got["lines"]) == lines
            assert [f["kind"] for f in got["findings"] if f["kind"] in (store.SILENT, store.HEARD_AGAIN)] == [
                store.HEARD_AGAIN]
            assert got["silent_before"]["at"] == when(8, 30) and len(got["absences"]) == 1
            assert [r["count"] for r in s.runs(tenant, name)] == [1] * runs
        b = client(application)
        assert sign_in(b, "Beta organisation", "alpha-admin").status_code == 303
        for who, word, runs, other in ((c, "alpha", 1, "beta"), (b, "beta", 3, "alpha")):
            page = who.get("/timeline?name=%s&since=%s&until=%s" % (name, when(10), when(30))).text
            assert [escaped(words.run_begun("%s-sending-%d" % (word, r), 1, 1)) in page for r in range(4)] == [
                r < runs for r in range(4)]
            assert "%s-sending-" % other not in page and page.count("%s gap " % word) == runs
            assert "%s gap" % other not in page
            assert page.count('class="state state-absent"') == 1
            assert page.count(escaped(words.silent_between(when(5), when(12)))) == 1
        for who, rows in ((c, 1), (b, 2)):
            assert searched(who, rule="SAME-RULE", words="same words").text.count("<tr class=") == rows
        assert "alpha gap" in searched(c, kind="gap").text and "alpha gap" not in searched(b, kind="gap").text
        assert "same words again" in b.get("/timeline?name=" + name).text
        assert "same words again" not in c.get("/timeline?name=" + name).text
        assert sum(w.startswith(words.READING_SEARCH) for w in recorded(s, alpha)) == 2
        assert sum(w.startswith(words.READING_SEARCH) for w in recorded(s, beta)) == 2
        assert sum(w.startswith(words.READING_TIMELINE) for w in recorded(s, alpha)) == 2
        assert sum(w.startswith(words.READING_TIMELINE) for w in recorded(s, beta)) == 2
    finally:
        s.close()
