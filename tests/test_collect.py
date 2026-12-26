"""ADR-0021 (P8.1): the collection on request - asked from a case's page by an administrator's guarded act, the record
first, the endpoint's agent told in its beat's answer, the person told before a line leaves, given in parts on the road
the lines go, held in its case apart from every other read, proved against the server's marks, exported and verified
offline. On SQLite and on each database RAQIB2_TEST_DATABASES names; the agent is given a transport that calls the app
in process."""

import base64
import hashlib
import html
import io
import json
import logging
import os
import re
import zipfile

import pytest
from raqib import event, eventlog

import server_fixtures as fx
from raqib2 import agent, collection, notice, service, verify
from raqib2.server import api, case, store, web, words
from test_ingest import (PASSWORD, add_account, clock, console_of, enrolled, fast_digests, form_of,  # noqa: F401
                         make_token, page_client, raw, sign_in)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ADMIN = "alpha-admin"
STOPPED = {"word": "alarms unchecked", "why": ["stopped"]}   # ADR-0022 A-17: a stopped collection's word
MARK = "SECRET-MARK-of-the-tests"   # a line's bytes looked for where none may be


@pytest.fixture(params=fx.PARAMS, ids=fx.IDS)
def url(request, tmp_path):
    yield from fx.database(request.param, tmp_path)


def said_(kind, name, row):
    return words.record_collection(kind, name, row)


def engine_file(path, wanted, run="alpha-run", host="alpha-host.example", beat=60.0):
    """Lines of one run of the engine, written by its own writer, appended to path: wanted is [(kind, time)] - watch,
    beat (a heartbeat), hole, or finding (its summary holds MARK). Returns each line's bytes."""
    facts = event.facts({"run": run, "mode": "host", "platform": "linux"}, host=host, beat=beat)
    scratch = str(path) + ".writing"
    log = eventlog.EventLog(scratch, facts, {})
    for i, (kind, time) in enumerate(wanted, 1):
        if kind == "watch":
            about, build = "watch", (lambda n, rev, t=time: event.watch_start({}, log.facts, t, n, rev=rev))
        elif kind == "beat":
            about, build = "beat", (lambda n, rev, t=time: event.heartbeat({"band": "WATCHING", "code_so_far": 0, "host": {"rounds": 1}},
                                                                          log.facts, t, n, rev=rev))
        elif kind == "hole":
            about = "hole:%d" % i
            build = (lambda n, rev, t=time, a=about: event.hole({"kind": "capture", "detail": "a hole"}, log.facts, t,
                                                               n, a, rev=rev))
        else:
            about = "finding:%d" % i
            build = (lambda n, rev, t=time, a=about, i=i: event.finding(
                {"severity": "high", "summary": "%s %d" % (MARK, i), "rule_id": "RULE-%d" % i, "path": "/srv/x",
                 "round": i}, log.facts, t, n, a, rev=rev, rule={"attack": ["T1059"]}))
        got = log.say(about, build, force=True)
        assert got[0] == "written", got
    with open(scratch, "rb") as handle:
        lines = handle.read().splitlines()
    os.remove(scratch)
    with open(str(path), "ab") as handle:
        handle.write(b"".join(line + b"\n" for line in lines))
    return lines


def road(url_, tmp_path, clock_):
    """A console with its administrator signed in, an endpoint enrolled by its agent, and an open case 1."""
    s, tenant, application, c = console_of(url_)
    _got, token = make_token(c)
    one, events = enrolled(tmp_path, application, token)
    c.post("/cases", data={"form": form_of(c.get("/cases")), "name": "a case"})
    return s, tenant, application, c, one, events


def given(one, told):
    """One pass of the endpoint's service: collects said, the person told by told (a list of (entry, the requests
    sent before it))."""
    def tell(entry):
        told.append((entry, len(one.transport.said)))
        return True
    return one.step(said={"collects": 1}, tell=tell)


def ask(c, endpoint, since, until, reason="a reason of the tests", password=PASSWORD, number=1, who=ADMIN):
    sign_in(c, "Alpha organisation", who)   # the clock moved past a session's idle time: signed in again
    return c.post("/case", data={"form": form_of(c.get("/cases")), "case": str(number), "act": "collect",
                                 "endpoint": endpoint, "since": since, "until": until, "reason": reason,
                                 "mine": password, "code": ""})


def two_hours(one, events, clock_, told, collects=True):
    """Lines received in two clock hours of the server: four at 10:00 (marked at their first), three at 11:00 (the
    first of them marked); then the clock at 12:00. collects: the endpoint's service sends them (else `agent run`)."""
    first = engine_file(events, [("watch", clock_()), ("finding", clock_()), ("beat", clock_()), ("hole", clock_())])
    assert (given(one, told) if collects else one.step()) == ("sent", 0)
    clock_.t += 3600
    second = engine_file(events, [("beat", clock_()), ("finding", clock_()), ("beat", clock_())], run="alpha-run-2")
    assert (given(one, told) if collects else one.step()) == ("sent", 0)
    clock_.t += 3600
    return first, second


# --- the whole road ----------------------------------------------------------------------------------------------

def test_the_whole_road_asked_recorded_told_given_held_proved_exported_and_verified(url, tmp_path, clock, caplog):
    caplog.set_level(logging.DEBUG)
    s, tenant, application, c, one, events = road(url, tmp_path, clock)
    told = []
    first, second = two_hours(one, events, clock, told)
    page = ask(c, "alpha-laptop.example", "2026-11-28T10:00:00.000Z", "2026-11-28T10:59:59.000Z")
    assert page.status_code == 200 and words.COLLECT_ASKED_DONE in html.unescape(page.text)
    (k,) = s.collections(tenant, 1)
    assert k["state"] == store.COLLECT_WAITING and (k["place_from"], k["place_to"], k["backlog"]) == (0, 5, 0)
    assert k["reason_size"] == len("a reason of the tests") and k["mark_fold"] is not None
    asked = [r["what"] for r in s.record(tenant, limit=store.BATCH_MOST) if r["what"].startswith("asked collection")]
    assert len(asked) == 1 and hashlib.sha256(b"a reason of the tests").hexdigest() in asked[0]
    assert "a reason of the tests" not in "".join(r["what"] for r in s.record(tenant, limit=store.BATCH_MOST))
    assert [n["text"] for n in s.case_part(tenant, 1, "notes")] == ["a reason of the tests"]
    clock.t += 61
    assert given(one, told) == ("sent", 0)   # the beat carries it; the person told; the first part given
    sent = [x[0] for x in one.transport.said]
    assert sent.count("collected") == 1 and len(told) >= 1 and {e["id"] for e, _n in told} == {k["id"]}
    entry, before_ = told[0]
    assert "collected" not in sent[:before_] and sent[before_] == "collected"   # told before a line left
    assert set(entry) == {"id", "since", "until", "asked", "lines", "at", "done"}   # never the case, reason or asker
    clock.t += 2
    assert given(one, told) == ("sent", 0)   # its end
    (k,) = s.collections(tenant, 1)
    assert k["state"] == store.COLLECT_WHOLE and k["proof"] == store.PROVED and k["lines"] == 5, k
    held = s.collected(tenant, 1, 1)
    assert [r["line"] for r in held] == (first + second)[:5] and all(r["counted"] for r in held)
    assert [w["word"] for w in k["said"]] == ["holes"]
    assert one.state["collect"] is None and one.state["told"][0]["lines"] == 5 and one.state["told"][0]["done"]
    page = sign_in(c, "Alpha organisation", ADMIN).get("/case?n=1&collection=1")
    assert words.COLLECT_PROOF[store.PROVED] in html.unescape(page.text) and MARK in page.text
    assert words.collect_said({"word": "holes", "count": 1}) in html.unescape(page.text)
    # the export: every new file under the manifest; the verifier folds it as the console did
    sign_in(c, "Alpha organisation", ADMIN)
    got = c.post("/case/export", data={"form": form_of(c.get("/cases")), "case": "1", "mine": PASSWORD})
    assert got.status_code == 200, got.text
    z = zipfile.ZipFile(io.BytesIO(got.content))
    names = {i.filename.partition("/")[2] for i in z.infolist()}
    assert {"collections.jsonl", "collected/1/proof.jsonl", "collected/1/lines"} <= names   # A-14: two files
    manifest = z.read("raqib2-case-1/MANIFEST.sha256").decode("ascii")
    assert all(("  %s\n" % n) in manifest for n in names if n != "MANIFEST.sha256")
    assert z.read("raqib2-case-1/collected/1/lines") == b"".join(x + b"\n" for x in (first + second)[:5])
    about = z.read("raqib2-case-1/ABOUT.txt").decode("ascii")
    assert all(said in about for said in words.COLLECT_ABOUT)
    path = tmp_path / "export.zip"
    path.write_bytes(got.content)
    said = []
    assert verify.verify(str(path), say=said.append) == verify.AGREES_ALONE, said
    assert "collection 1: proved - these are the lines the server counted at these places" in said
    # no log line, record line, error or finding holds a collected line's bytes
    assert MARK not in caplog.text
    assert MARK not in json.dumps([r["what"] for r in s.record(tenant, limit=store.BATCH_MOST)])
    assert MARK not in json.dumps([f["line"] for f in s.findings(tenant, limit=store.BATCH_MOST)])


def test_the_verifier_s_words_and_fold_are_the_console_s(tmp_path):
    assert (verify.PROVED, verify.NOT_AGREE, verify.NOT_PROVED) == (store.PROVED, store.NOT_AGREE, store.NOT_PROVED)
    lines = engine_file_lines(str(tmp_path / "lines.jsonl"))   # A-15: never a file in the repository's root
    for line in lines + [b"not an event", b'{"kind":"note"}', lines[0] + b"\r"]:
        assert verify.folded(line) == store.folded_digest(line) == agent.Agent.collect_digest(line)
    assert verify.chain_value("first", "ab" * 32) == store.chain_value("first", "ab" * 32) == collection.fold(
        "first", "ab" * 32)


def engine_file_lines(path):
    try:
        return engine_file(path, [("watch", fx.at(0)), ("beat", fx.at(1)), ("finding", fx.at(2)), ("hole", fx.at(3))])
    finally:
        if os.path.exists(path):
            os.remove(path)


# --- decision 3: who asks; the record first ----------------------------------------------------------------------

def test_an_analyst_an_auditor_and_a_wrong_password_ask_nothing(url, tmp_path, clock):
    s, tenant, application, c, one, events = road(url, tmp_path, clock)
    two_hours(one, events, clock, [])
    span = ("2026-11-28T10:00:00.000Z", "2026-11-28T10:59:59.000Z")
    for role in ("analyst", "auditor"):
        add_account(s, tenant, "a-" + role, role)
        other = sign_in(page_client(application), "Alpha organisation", "a-" + role)
        assert ask(other, "alpha-laptop.example", *span, who="a-" + role).status_code == 403
        assert 'name="act" value="collect"' not in other.get("/case?n=1").text
    got = ask(c, "alpha-laptop.example", *span, password="not the password at all")
    assert got.status_code == 403 and words.OWN_PASSWORD_WRONG in html.unescape(got.text)
    assert s.collections(tenant, 1) == [] and len(s.case_part(tenant, 1, "notes")) == 0
    assert not any(r["what"].startswith("asked collection") for r in s.record(tenant, limit=store.BATCH_MOST))
    assert "collect" not in " ".join(store.READ_KINDS)   # a reading token reads; it asks nothing


def test_a_record_that_cannot_be_written_refuses_the_asking_and_nothing_reaches_the_endpoint(url, tmp_path, clock,
                                                                                           monkeypatch):
    s, tenant, application, c, one, events = road(url, tmp_path, clock)
    two_hours(one, events, clock, [])
    real = store.Store._record_entry

    def failing(c_, tenant_, who, what, at):
        if what.startswith("asked collection"):
            raise store.OperationalError("INSERT", {}, Exception("the record cannot be written"))
        return real(c_, tenant_, who, what, at)
    monkeypatch.setattr(store.Store, "_record_entry", staticmethod(failing))
    with pytest.raises(store.Conflict):
        s.collection_ask(tenant, 1, "alpha-laptop.example", "2026-11-28T10:00:00.000Z", "2026-11-28T10:59:59.000Z",
                         web.now(), ADMIN, "a reason of the tests", "ee" * 16, said_)
    assert s.collections(tenant, 1) == [] and s.case_part(tenant, 1, "notes") == []
    clock.t += 61
    given(one, [])
    assert not any("collect" in json.loads(text) for path, _g, _st, text in one.transport.said if path == "beat")


def test_a_span_past_its_bounds_is_refused_in_words_and_nothing_is_written(url, tmp_path, clock):
    s, tenant, application, c, one, events = road(url, tmp_path, clock)
    two_hours(one, events, clock, [])   # now 12:00 of 2026-11-28
    for since, until in (("2026-11-28T10:00:00.000Z", "2026-11-29T10:00:01.000Z"),   # past 24 hours
                         ("2026-11-28T11:00:00.000Z", "2026-11-28T12:30:00.000Z"),   # ending after the asking
                         ("2026-10-28T11:00:00.000Z", "2026-10-28T12:00:00.000Z"),   # beginning > 30 days before
                         ("2026-11-28T11:00:00.000Z", "2026-11-28T10:00:00.000Z"), ("not a time", "nor this")):
        got = ask(c, "alpha-laptop.example", since, until)
        assert got.status_code == 400 and words.COLLECT_SPAN_WRONG in html.unescape(got.text), (since, until)
    for reason in ("short", "x" * 501, "a reason \u202e reordered"):
        got = ask(c, "alpha-laptop.example", "2026-11-28T10:00:00.000Z", "2026-11-28T11:00:00.000Z", reason=reason)
        assert got.status_code == 400 and words.COLLECT_REASON_WRONG in html.unescape(got.text)
    assert s.collections(tenant, 1) == []
    assert not any(r["what"].startswith("asked collection") for r in s.record(tenant, limit=store.BATCH_MOST))


# --- decision 5: the waiting bounds -------------------------------------------------------------------------------

def store_road(s, word="alpha", endpoints=1, at=None):
    """A tenant of the store, its endpoints each with a run counted and saying it collects, and an open case 1."""
    tenant = store.new_tenant_id()
    at = at or fx.at(0)
    s.tenant_add(tenant, "%s organisation" % word, at)
    names = []
    for e in range(endpoints):
        name = "%s-%d.example" % (word, e)
        s.endpoint_heard(tenant, name, fx.ENGINE_VERSION, "p-1", [], at)
        s.take_run(tenant, name, "r-%d" % e, 0, b"not an event %d" % e, at)
        s.collection_heard(tenant, name, True, at, said_)
        names.append(name)
    s.case_make(tenant, "a case", at, ADMIN, lambda n: "made")
    return tenant, names


SINCE, UNTIL = "2026-11-28T09:00:00.000Z", "2026-11-28T10:00:30.000Z"
KNOWN = "2026-11-28T09:59:59.000Z"   # a span's end before the run's first mark: its places known, nothing past them


def test_the_third_waiting_of_an_endpoint_the_21st_of_a_tenant_and_the_51st_in_a_day_are_refused(url):
    with store.open(url) as s:
        tenant, names = store_road(s, endpoints=11)
        ask_ = (lambda n, e, i: s.collection_ask(tenant, n, e, SINCE, KNOWN, fx.at(40), ADMIN, "a reason here",
                                                 "%032x" % i, said_))

        def held():   # A-16: nothing written at a refusal - the tables of collections, notes, acts and the record
            return [s.copy_rows(tenant, t, limit=store.BATCH_MOST) for t in ("collections", "case_notes",
                                                                             "case_acts", "record")]
        ask_(1, names[0], 1), ask_(1, names[0], 2)
        before = held()
        with pytest.raises(store.Bound) as got:
            ask_(1, names[0], 3)
        assert (got.value.what, got.value.most) == ("waiting of the endpoint", 2) and held() == before
        for i in range(1, 10):
            ask_(1, names[i], 10 + 2 * i), ask_(1, names[i], 11 + 2 * i)
        s.case_make(tenant, "another case", fx.at(40), ADMIN, lambda n: "made")
        before = held()
        with pytest.raises(store.Bound) as got:
            ask_(2, names[10], 99)
        assert (got.value.what, got.value.most) == ("waiting of the organisation", 20) and held() == before
        assert len(s.collections(tenant, 1)) == 20 and s.collections(tenant, 2) == []
        for k in s.collections(tenant, 1):
            s.collection_withdraw(tenant, 1, k["number"], fx.at(41), ADMIN, said_)
        for n in (2, 3):
            s.case_make(tenant, "case %d" % n, fx.at(40), ADMIN, lambda m: "made") if n == 3 else None
            for i in range(15):
                ask_(n, names[10], 1000 * n + i)
                (k,) = [x for x in s.collections(tenant, n) if x["state"] == store.COLLECT_WAITING]
                s.collection_withdraw(tenant, n, k["number"], fx.at(41), ADMIN, said_)
        before = held()
        with pytest.raises(store.Bound) as got:
            ask_(2, names[10], 5000)
        assert (got.value.what, got.value.most) == ("asked in 24 hours", 50) and held() == before
        with pytest.raises(store.Bound) as got:   # a case's own bound of collections
            ask_(1, names[10], 5001)
        assert (got.value.what, got.value.most) == ("collections", 20)


# --- decisions 10, 14: who is asked -------------------------------------------------------------------------------

def test_a_beat_without_collects_is_never_answered_and_agent_run_alone_never_says_it(url, tmp_path, clock):
    s, tenant, application, c, one, events = road(url, tmp_path, clock)
    two_hours(one, events, clock, [], collects=False)
    ask(c, "alpha-laptop.example", "2026-11-28T10:00:00.000Z", "2026-11-28T10:59:59.000Z")
    (k,) = s.collections(tenant, 1)
    assert k["state"] == store.COLLECT_NONE and k["said"] == [{"word": "not taking"}, STOPPED]   # its agent never said it
    # (ADR-0022 A-17: a stopped one says its alarm lines were not checked)
    assert [w for w in words.COLLECT_FIXED.values() if w == words.COLLECT_NOT_TAKING]
    s.collection_heard(tenant, "alpha-laptop.example", True, web.now(), said_)
    assert ask(c, "alpha-laptop.example", "2026-11-28T10:00:00.000Z", "2026-11-28T10:59:59.000Z").status_code == 200
    clock.t += 61
    assert one.step() == ("sent", 0)   # `agent run` alone: no collects said, never asked, never gives
    beats = [json.loads(text) for path, _g, _st, text in one.transport.said if path == "beat"]
    asked = [g for path, g, _st, _t in one.transport.said if path == "beat"]
    assert all("collects" not in g for g in asked) and all("collect" not in b for b in beats)
    assert "collected" not in [x[0] for x in one.transport.said]
    (_first, second) = s.collections(tenant, 1)
    assert second["state"] == store.COLLECT_WAITING   # A-12: a beat without it (a blink, a stop) ends nothing at once
    clock.t += 23 * 3600
    api.Timer(s).tick()
    assert s.collections(tenant, 1)[1]["state"] == store.COLLECT_WAITING
    clock.t += 3601
    api.Timer(s).tick()
    second = s.collections(tenant, 1)[1]
    assert second["state"] == store.COLLECT_NONE and second["said"] == [{"word": "stopped taking"}, STOPPED]


def test_an_older_server_answering_a_new_agent_s_beat_never_makes_it_give(tmp_path, clock, monkeypatch):
    s, tenant, application, c = console_of(fx.sqlite_url(tmp_path))
    _got, token = make_token(c)
    one, events = enrolled(tmp_path, application, token)
    engine_file(events, [("watch", clock())])
    monkeypatch.setattr(store.Store, "collection_heard", lambda *a, **k: None)   # passes over the key it does not know
    told = []
    assert given(one, told) == ("sent", 0)
    assert told == [] and "collected" not in [x[0] for x in one.transport.said] and one.state.get("collect") is None


# --- decision 9: the person told -----------------------------------------------------------------------------------

class Road:
    failed = None


def test_the_person_is_told_before_whatever_the_policy_shows_and_never_the_case_reason_or_asker(tmp_path):
    sup = service.Supervisor(str(tmp_path / "home"))
    entry = {"id": "ab" * 16, "since": fx.at(0), "until": fx.at(30), "asked": fx.at(40), "lines": 0,
             "at": agent.written(agent.now()), "done": False}
    assert sup.collection_tell(dict(entry)) is False   # no road stands: nothing is given
    sup.road = Road()
    assert sup.road_stands() and sup.collection_tell(dict(entry)) is True
    none = {"level": "none", "places_always": False}
    for request in (("state",), ("notices", 0)):
        for setting in (none, dict(notice.DEFAULT)):
            got = sup.maker.answer("uid:1000", request, setting, {"watch": "running"})
            (line,) = got["collected"]
            assert line == ("COLLECTED: the organisation collected this machine's watcher's lines from %s to %s, asked "
                            "at %s: 0 lines given (being given)" % (fx.at(0), fx.at(30), fx.at(40)))
            assert line in notice.state_lines(got)
    sup.maker.collections_set([dict(entry, lines=7, done=True)])
    assert sup.maker.answer(None, ("state",), none, {})["collected"][0].endswith(": 7 lines given")
    sup.maker.collections_set([dict(entry, id="cd" * 16, at="2026-01-01T00:00:00.000Z")])   # past 30 days: not said
    assert len(sup.maker.answer(None, ("state",), none, {})["collected"]) == 1


# --- decision 12: one tenant, once ------------------------------------------------------------------------------------

def test_an_answer_to_no_request_is_one_answer_a_bounded_finding_and_nothing_else_written(url, tmp_path, clock,
                                                                                        monkeypatch):
    s, tenant, application, c, one, events = road(url, tmp_path, clock)
    two_hours(one, events, clock, [])
    _got, token = make_token(sign_in(c, "Alpha organisation", ADMIN))
    other, _events = enrolled(tmp_path, application, token, name="beta-laptop.example")
    beta = store.new_tenant_id()   # another tenant of the same names, its own collection
    s.tenant_add(beta, "Beta organisation", web.now())
    s.endpoint_heard(beta, "alpha-laptop.example", fx.ENGINE_VERSION, "p-1", [], web.now())
    s.take_run(beta, "alpha-laptop.example", "r", 0, b"not an event", web.now())
    s.collection_heard(beta, "alpha-laptop.example", True, web.now(), said_)
    s.case_make(beta, "a case", web.now(), "beta-admin", lambda n: "made")
    s.collection_ask(beta, 1, "alpha-laptop.example", "2026-11-28T09:00:00.000Z", "2026-11-28T11:00:00.000Z",
                     web.now(), "beta-admin", "beta's own reason", "bb" * 16, said_)
    s.collection_heard(tenant, "alpha-laptop.example", True, web.now(), said_)
    s.collection_heard(tenant, "beta-laptop.example", True, web.now(), said_)
    k = s.collection_ask(tenant, 1, "alpha-laptop.example", "2026-11-28T10:00:00.000Z", "2026-11-28T10:59:59.000Z",
                         web.now(), ADMIN, "a reason of the tests", "aa" * 16, said_)
    part = {"id": "aa" * 16, "part": 1, "kind": "lines", "place": 0, "before": "first",
            "lines": [base64.b64encode(b"a line").decode("ascii")]}
    mine, theirs = one.credential(), other.credential()

    def counts():
        return [s.copy_count(t, x) for t in (tenant, beta) for x in ("collections", "collected", "case_acts")]
    held = counts()
    answers = [raw(application, "collected", dict(part, id="bb" * 16), credential=mine),   # another tenant's
               raw(application, "collected", part, credential=theirs),                    # another endpoint's
               raw(application, "collected", dict(part, part=2), credential=mine),         # out of order
               raw(application, "collected", dict(part, id="cc" * 16), credential=mine)]   # not held
    assert {(a.status_code, a.text) for a in answers} == {(404, json.dumps({"word": api.COLLECT_NONE}).replace(
        " ", ""))} or {(a.status_code, a.json()["word"]) for a in answers} == {(404, api.COLLECT_NONE)}
    assert counts() == held
    strays = [f for f in s.findings(tenant, limit=store.BATCH_MOST) if f["kind"] == store.COLLECT_STRAY]
    assert [f["endpoint"] for f in strays] == ["alpha-laptop.example", "beta-laptop.example", "alpha-laptop.example",
                                               "alpha-laptop.example"] and all(f["alarm"] for f in strays)
    assert not [f for f in s.findings(beta) if f["kind"] == store.COLLECT_STRAY]
    assert raw(application, "collected", part, credential=mine).json() == {"word": "collected", "ended": False}
    taken = counts()
    assert raw(application, "collected", part, credential=mine).json() == {"word": "collected", "ended": False}
    assert counts() == taken   # A-9: a repeat of the last part taken, its answer lost: taken, nothing written
    other_part = dict(part, lines=[base64.b64encode(b"another line").decode("ascii")])
    assert raw(application, "collected", other_part, credential=mine).status_code == 404   # a part twice
    s.collection_withdraw(tenant, 1, k["number"], web.now(), ADMIN, said_)
    assert raw(application, "collected", dict(part, part=2, place=1), credential=mine).status_code == 404   # ended
    monkeypatch.setattr(store, "COLLECT_STRAY_AN_HOUR", 6)   # the first endpoint holds five of them
    for _ in range(3):
        raw(application, "collected", dict(part, id="cc" * 16), credential=mine)
    strays = [f for f in s.findings(tenant, limit=store.BATCH_MOST) if f["kind"] == store.COLLECT_STRAY]
    assert len(strays) == 7   # one more of the first endpoint's; past the hour's bound, two counted, not written
    clock.t += 3600
    raw(application, "collected", dict(part, id="cc" * 16), credential=mine)
    last = [f for f in s.findings(tenant, limit=store.BATCH_MOST) if f["kind"] == store.COLLECT_STRAY][-1]
    assert last["detail"].startswith("2 answers to no request were not written before this one, past 6 in an hour")
    assert "cc" * 16 not in json.dumps(s.findings(tenant, limit=store.BATCH_MOST))   # no value sent is said back


# --- decision 2: no other read holds a collected line -------------------------------------------------------------

def test_no_read_of_the_timeline_search_reports_output_or_reading_api_changes_when_a_collection_is_held(url):
    with store.open(url) as s:
        tenant, (name,) = store_road(s)
        span = (fx.at(0), fx.at(59, 59))

        def reads():   # the record leaves by the output too: it gains the collection's lines of counts and digests
            return json.dumps([s.timeline(tenant, name, *span), s.search_fleet(tenant, *span),
                               s.search_fleet(tenant, *span, words=MARK), s.events(tenant),
                               s.output_events(tenant), s.output_findings(tenant),
                               {k: v for k, v in s.report_measure(tenant, store.millis(span[0]), store.millis(
                                   span[1]), {"lines": 9, "findings": 9, "record": 9}).items() if k != "record"},
                               s.findings_read(tenant, *span), s.alarm_one(tenant, 1)],
                              default=repr, sort_keys=True)
        before = reads()
        k = s.collection_ask(tenant, 1, name, SINCE, UNTIL, fx.at(40), ADMIN, "a reason here", "aa" * 16, said_)
        s.collection_part(tenant, name, "aa" * 16, 1, {"kind": 0, "place": 0, "before": "first",
                                                       "lines": [MARK.encode("ascii")]}, fx.at(41), said_)
        s.collection_part(tenant, name, "aa" * 16, 2, {"kind": 3, "said": []}, fx.at(42), said_)
        assert s.collected(tenant, 1, k["number"])[0]["line"] == MARK.encode("ascii")
        assert reads() == before
        assert s.collections_counted(tenant, [1]) == {1: [{"number": 1, "state": store.COLLECT_WHOLE, "lines": 1,
                                                           "not_counted": 0, "bytes": len(MARK),
                                                           "proof": store.NOT_AGREE,   # not the line counted
                                                           "alarms_unchecked": store.unchecked_of(  # ADR-0022 A-17
                                                               s.collections(tenant, 1)[0]["said"]) or []}]}
        held = [t for t in store.ORDER if t != "collected"]
        assert MARK not in json.dumps([s.copy_rows(tenant, t, limit=store.BATCH_MOST) for t in held], default=repr)


# --- decision 7: the proof -----------------------------------------------------------------------------------------

def proof_road(s, lines, word="alpha"):
    tenant, (name,) = store_road(s, word)
    for i, line in enumerate(lines, 1):
        s.take_run(tenant, name, "r-0", i, line, fx.at(10))
    return tenant, name


def give(s, tenant, name, id, parts, at=None):
    for n, part in enumerate(parts, 1):
        got = s.collection_part(tenant, name, id, n, part, at or fx.at(50), said_)
        assert got is not None, (n, part)
    return [k for k in s.collections(tenant, 1) if k["id"] == id][0]


def test_lines_counted_fold_to_the_mark_one_changed_or_the_value_before_changed_does_not_agree(url, tmp_path):
    lines = [b"line %d of the run" % i for i in range(6)]
    with store.open(url) as s:
        tenant, name = proof_road(s, lines[1:])
        all_ = [b"not an event 0"] + lines[1:]
        ask_ = (lambda i: s.collection_ask(tenant, 1, name, SINCE, UNTIL, fx.at(40), ADMIN, "a reason here",
                                           "%032x" % i, said_))
        ask_(1)
        k = give(s, tenant, name, "%032x" % 1, [{"kind": 0, "place": 0, "before": "first", "lines": all_[:4]},
                                                {"kind": 1, "place": 4, "digests": [event.digest(x) for x in all_[4:]]},
                                                {"kind": 3, "said": []}])
        assert (k["proof"], k["state"], k["lines"], k["digests"]) == (store.PROVED, store.COLLECT_PART, 4, 2)
        assert {"word": "places", "digests": 2, "not_given": 0} in k["said"]   # A-2: two places as digests alone
        ask_(2)
        k = give(s, tenant, name, "%032x" % 2, [{"kind": 0, "place": 0, "before": "first",
                                                 "lines": all_[:2] + [b"a line changed"] + all_[3:]},
                                                {"kind": 3, "said": []}])
        assert k["proof"] == store.NOT_AGREE and {"word": "fold"} in k["said"]
        ask_(3)
        fold = store.chain_value("first", event.digest(all_[0]))
        k = give(s, tenant, name, "%032x" % 3, [{"kind": 0, "place": 1, "before": fold, "lines": all_[1:]},
                                                {"kind": 3, "said": []}])
        assert k["proof"] == store.PROVED and k["given_from"] == 1 and k["state"] == store.COLLECT_PART   # A-2
        assert {"word": "places", "digests": 0, "not_given": 1} in k["said"]
        ask_(4)
        k = give(s, tenant, name, "%032x" % 4, [{"kind": 0, "place": 1, "before": "ab" * 32, "lines": all_[1:]},
                                                {"kind": 3, "said": []}])
        assert k["proof"] == store.NOT_AGREE and {"word": "before"} in k["said"]   # the value before changed alone
        ask_(5)
        k = give(s, tenant, name, "%032x" % 5, [{"kind": 0, "place": 0, "before": "first", "lines": all_[:2]},
                                                {"kind": 3, "said": [{"word": "digests"}]}])
        assert k["proof"] == store.NOT_PROVED and words.collect_said({"word": "digests"}) == words.COLLECT_FIXED[
            "digests"]
        got = case.made(s, tenant, 1, ADMIN, fx.at(59))   # the verifier folds each as the console did, offline
        path = tmp_path / "proof.zip"
        path.write_bytes(got["data"])
        said = []
        assert verify.verify(str(path), say=said.append) == verify.AGREES_ALONE, said
        why = {k["number"]: verify.unchecked_of(k["said"]) for k in s.collections(tenant, 1)}
        unchecked = "; the alarm lines the server holds of these places were NOT checked (%s) - the console's word, " \
                    "taken and not judged here"   # ADR-0022 A-17: said beside the proof wherever it is not checked
        assert [line for line in said if line.startswith("collection ")] == [
            "collection %d: %s%s" % (n, word, "" if why[n] is None else unchecked % ", ".join(why[n])) for n, word in (
                (1, "proved - these are the lines the server counted at these places"), (2, "does not agree"),
                (3, "proved - these are the lines the server counted at these places"), (4, "does not agree"),
                (5, "not proved"))]


def test_a_line_not_counted_when_asked_is_said_so_and_never_proved(url):
    with store.open(url) as s:
        tenant, name = proof_road(s, [b"line one"])
        k = s.collection_ask(tenant, 1, name, SINCE, UNTIL, fx.at(40), ADMIN, "a reason here", "aa" * 16, said_)
        assert k["backlog"] == 1 and k["place_to"] == 2
        k = give(s, tenant, name, "aa" * 16, [{"kind": 0, "place": 0, "before": "first",
                                               "lines": [b"not an event 0", b"line one"]},
                                              {"kind": 2, "places": [2, 5], "lines": [b"later 2", b"later 5"]},
                                              {"kind": 3, "said": []}])
        assert k["proof"] == store.PROVED and {"word": "backlog", "count": 2} in k["said"]
        assert [(r["place"], r["counted"]) for r in s.collected(tenant, 1, 1)] == [(0, 1), (1, 1), (2, 0), (5, 0)]
        assert "never proved" in words.collect_said({"word": "backlog", "count": 2})


# --- decision 13: the fixed words ------------------------------------------------------------------------------------

def test_a_span_before_the_file_a_gap_and_a_silence_are_each_said_and_an_empty_span_says_what_was_around_it(
        url, tmp_path, clock):
    s, tenant, application, c, one, events = road(url, tmp_path, clock)
    lines = engine_file(events, [("watch", clock()), ("beat", clock()), ("beat", "2026-11-28T10:20:00.000Z"),
                                 ("finding", "2026-11-28T10:21:00.000Z")])
    told = []
    given(one, told)
    s.gap_add(tenant, "alpha-laptop.example", "a gap said by the agent", "2026-11-28T10:30:00.000Z")
    clock.t += 7200
    s.collection_heard(tenant, "alpha-laptop.example", True, web.now(), said_)
    assert ask(c, "alpha-laptop.example", "2026-11-28T09:00:00.000Z", "2026-11-28T11:00:00.000Z").status_code == 200
    for _ in range(4):
        clock.t += 61
        given(one, told)
    (k,) = s.collections(tenant, 1)
    words_ = {w["word"]: w for w in k["said"]}
    assert words_["older"] == {"word": "older", "first": "2026-11-28T10:00:00.000Z"}
    assert words_["gaps"]["count"] == 1 and words_["silence"]["count"] == 3   # A-6: both edges, and between two
    assert (words_["silence"]["from"], words_["silence"]["to"]) == ("2026-11-28T09:00:00.000Z",
                                                                     "2026-11-28T10:00:00.000Z")
    assert all(words.collect_said(w) for w in k["said"]) and k["lines"] == len(lines)
    # an empty span, the places chosen by the endpoint's clock (no mark reaches its start): the lines around it said
    engine_ = store._engine(fx.stores_of(url)[0])   # the run's lines counted before the twelfth form: it holds no mark of them
    try:
        with engine_.begin() as conn:
            for table in (store.RUN_MARKS, store.RUN_LAST):
                conn.execute(store.delete(table).where(table.c.tenant == tenant))
    finally:
        engine_.dispose()
    k = s.collection_ask(tenant, 1, "alpha-laptop.example", "2026-11-28T10:05:00.000Z", "2026-11-28T10:10:00.000Z",
                         web.now(), ADMIN, "an empty span here", "ee" * 16, said_)
    assert k["place_from"] is None   # chosen by the endpoint's clock
    for _ in range(4):
        clock.t += 61
        given(one, told)
    (k,) = [x for x in s.collections(tenant, 1) if x["id"] == "ee" * 16]
    words_ = {w["word"]: w for w in k["said"]}
    assert k["state"] == store.COLLECT_WHOLE and k["lines"] == 0 and "clock" in words_
    assert words_["empty"] == {"word": "empty", "before": "2026-11-28T10:00:00.000Z",
                               "after": "2026-11-28T10:20:00.000Z"}


def test_a_collection_at_its_line_byte_or_case_bound_is_cut_and_says_which(url, monkeypatch):
    lines = [b"line %d of the run" % i for i in range(1, 6)]
    with store.open(url) as s:
        tenant, name = proof_road(s, lines)
        all_ = [b"not an event 0"] + lines
        monkeypatch.setattr(store, "COLLECT_LINES_MOST", 3)
        s.collection_ask(tenant, 1, name, SINCE, UNTIL, fx.at(40), ADMIN, "a reason here", "01" * 16, said_)
        k = give(s, tenant, name, "01" * 16, [{"kind": 0, "place": 0, "before": "first", "lines": all_}])
        assert k["state"] == store.COLLECT_PART and {"word": "cut", "bound": "lines"} in k["said"] and k["lines"] == 3
        monkeypatch.setattr(store, "COLLECT_LINES_MOST", 20000)
        monkeypatch.setattr(store, "COLLECT_BYTES_MOST", 40)
        s.collection_ask(tenant, 1, name, SINCE, UNTIL, fx.at(40), ADMIN, "a reason here", "02" * 16, said_)
        k = give(s, tenant, name, "02" * 16, [{"kind": 0, "place": 0, "before": "first", "lines": all_}])
        assert {"word": "cut", "bound": "bytes"} in k["said"] and k["size"] <= 40
        monkeypatch.setattr(store, "COLLECT_BYTES_MOST", 8 * 1024 * 1024)
        s.collection_ask(tenant, 1, name, SINCE, UNTIL, fx.at(40), ADMIN, "a reason here", "03" * 16, said_)
        monkeypatch.setattr(store, "CASE_BYTES_MOST", s.case(tenant, 1)["size"] + 70)   # met after the asking
        k = give(s, tenant, name, "03" * 16, [{"kind": 0, "place": 0, "before": "first", "lines": all_}])
        assert {"word": "cut", "bound": "case"} in k["said"]
        assert all(w in words.collect_said({"word": "cut", "bound": b}) for b, w in words.COLLECT_BOUND_SAID.items())


def test_a_request_not_begun_in_72_hours_ends_by_the_timer_and_a_case_closed_ends_its_waiting(url, tmp_path, clock):
    s, tenant, application, c, one, events = road(url, tmp_path, clock)
    two_hours(one, events, clock, [])
    s.collection_heard(tenant, "alpha-laptop.example", True, web.now(), said_)
    ask(c, "alpha-laptop.example", "2026-11-28T10:00:00.000Z", "2026-11-28T10:59:59.000Z")
    timer = api.Timer(s)
    clock.t += 71 * 3600
    timer.tick()
    assert s.collections(tenant, 1)[0]["state"] == store.COLLECT_WAITING
    clock.t += 3601
    timer.tick()
    (k,) = s.collections(tenant, 1)
    assert k["state"] == store.COLLECT_NONE and k["said"] == [{"word": "unanswered"}, STOPPED] and (
        k["proof"] == store.NOT_PROVED)   # ADR-0022 A-17: and its alarm lines not checked
    s.collection_ask(tenant, 1, "alpha-laptop.example", "2026-11-28T10:00:00.000Z", "2026-11-28T10:59:59.000Z",
                     web.now(), ADMIN, "a reason of the tests", "dd" * 16, said_)
    with pytest.raises(store.StoreError):   # the words of its end are needed where one is in hand
        s.case_close(tenant, 1, web.now(), ADMIN, "closed")
    s.case_close(tenant, 1, web.now(), ADMIN, "closed", said=said_)
    (k,) = [x for x in s.collections(tenant, 1) if x["id"] == "dd" * 16]
    assert k["state"] == store.COLLECT_NONE and k["said"] == [{"word": "closed"}, STOPPED]


def test_a_part_not_of_its_form_is_not_understood_and_a_request_not_of_its_form_is_refused_whole():
    good = {"id": "aa" * 16, "part": 1, "kind": "lines", "place": 0, "before": "first", "lines": ["YQ=="]}
    assert api.part_of(good)["lines"] == [b"a"]
    for bad in (dict(good, kind="other"), dict(good, said=[]), dict(good, lines=["not base64!"]),
                dict(good, id="AA" * 16), dict(good, part=0), {"id": "aa" * 16, "part": 1, "kind": "end", "said": [
                    {"word": "refused", "refused": "a word of its own"}]},
                {"id": "aa" * 16, "part": 1, "kind": "end", "said": [{"word": "older", "first": MARK}]},
                dict(good, kind="digests", digests=["x"])):
        assert api.part_of(bad) is None, bad
    request = {"id": "aa" * 16, "run": "r", "from": 0, "to": 3, "since": fx.at(0), "until": fx.at(1),
               "backlog": False, "most": dict.fromkeys(collection.MOST_KEYS, 5), "part": 1, "ends": fx.at(2),
               "asked": fx.at(3)}
    arrival = collection.seconds(fx.at(3))   # ADR-0022 A-18: the agent's own clock when it came
    assert collection.judged(request, arrival) == request
    for bad in (dict(request, run="a run/../x"), dict(request, extra=1), dict(request, to=-1),
                dict(request, since=fx.at(5))):
        assert collection.judged(bad, arrival) is None
    held = agent.Agent.__new__(agent.Agent)
    held.state = {}
    held.collect_taken(dict(request, run=None))
    assert held.state["collect"]["said"] == [{"word": "refused", "refused": collection.REFUSED_FORM}]
    assert set(agent.COLLECT_REFUSALS) == {collection.REFUSED_FORM, collection.NOT_TOLD}


# --- decision 5: README's table of bounds ---------------------------------------------------------------------------

def test_readme_s_table_of_a_collection_s_bounds_equals_the_code_s_one_list():
    text = open(os.path.join(ROOT, "README.md"), encoding="utf-8").read()
    part = text.split("#### A collection's bounds", 1)[1].split("\n\n", 2)[1]
    rows = []
    for line in part.splitlines():
        cells = [x.strip() for x in line.strip().strip("|").split("|")]
        if len(cells) == 3 and cells[0] != "bound" and not set(cells[0]) <= set("-: "):
            rows.append((cells[0].strip("`"), int(cells[1].replace(",", "")), cells[2]))
    assert rows == list(store.COLLECT_BOUNDS)
    named = {n for n in dir(store) if n.startswith(("COLLECT_", "COLLECTIONS_")) and isinstance(
        getattr(store, n), int) and not isinstance(getattr(store, n), bool)}
    assert named <= {n for n, _v, _w in store.COLLECT_BOUNDS}
