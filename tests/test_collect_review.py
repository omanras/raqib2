"""ADR-0021 Amendment A (P8.1b): the fixes of P8.1's review - each test can go red on the code of 4f58894. On SQLite
and on each database RAQIB2_TEST_DATABASES names; the agent is given a transport that calls the app in process."""

import base64
import collections as pycollections
import json
import os
import threading

import pytest
from raqib import event

import server_fixtures as fx
from raqib2 import agent, collection, notice, verify
from raqib2.server import api, case, copy, reading, store, web, words
from test_collect import (ADMIN, KNOWN, MARK, SINCE, UNTIL, ask, engine_file, give, given, proof_road, road,
                          said_, store_road, two_hours)
from test_ingest import PASSWORD, clock, fast_digests, form_of, make_token, raw, sign_in  # noqa: F401
from test_server_provider import provider_installation, turn_on, wrong_code


@pytest.fixture(params=fx.PARAMS, ids=fx.IDS)
def url(request, tmp_path):
    yield from fx.database(request.param, tmp_path)


def request_of(**changed):
    got = {"id": "aa" * 16, "run": "r", "from": 0, "to": 3, "since": fx.at(0), "until": fx.at(1), "backlog": False,
           "most": dict.fromkeys(collection.MOST_KEYS, 5), "part": 1, "ends": fx.at(2), "asked": fx.at(3)}
    got.update(changed)
    return got


# --- A-1 (must): the endpoint holds the bounds itself -----------------------------------------------------------------

def test_the_agent_refuses_a_span_past_its_own_bounds_and_takes_the_smaller_of_each(tmp_path):
    assert collection.judged(request_of()) is not None
    assert collection.judged(request_of(since="2026-11-27T09:59:59.000Z", until="2026-11-28T10:00:00.000Z",
                                        asked="2026-11-28T10:00:00.000Z")) is None   # past 24 hours
    assert collection.judged(request_of(since="2026-10-28T09:00:00.000Z", until="2026-10-28T10:00:00.000Z",
                                        asked="2026-11-28T10:00:00.000Z")) is None   # beginning past 30 days
    assert collection.judged(request_of(until="2026-11-28T11:00:00.000Z", asked=fx.at(3))) is None   # after asking
    held = agent.Agent.__new__(agent.Agent)
    held.state = {}
    held.collect_taken(request_of(most=dict.fromkeys(collection.MOST_KEYS, 2 ** 61)))
    most = held.state["collect"]["most"]
    assert (most["lines"], most["bytes"], most["digests"]) == (20000, 8 * 1024 * 1024, 100000)
    assert collection.OWN == {"lines": store.COLLECT_LINES_MOST, "bytes": store.COLLECT_BYTES_MOST,
                              "digests": store.COLLECT_DIGESTS_MOST}   # the endpoint's copy is the server's
    assert (collection.SPAN_HOURS, collection.BACK_DAYS) == (store.COLLECT_SPAN_HOURS, store.COLLECT_BACK_DAYS)
    held.state = {}
    held.collect_taken(request_of(since="2026-11-27T09:00:00.000Z"))
    assert held.state["collect"]["said"] == [{"word": "refused", "refused": collection.REFUSED_FORM}]


# --- A-2 (must): whole means whole ----------------------------------------------------------------------------------

def test_given_whole_is_every_place_as_a_line_empty_only_where_so_and_the_value_before_checked(url):
    lines = [b"line %d of the run" % i for i in range(1, 4)]
    with store.open(url) as s:
        tenant, name = proof_road(s, lines)
        all_ = [b"not an event 0"] + lines
        asks = (lambda i: s.collection_ask(tenant, 1, name, SINCE, UNTIL, fx.at(40), ADMIN, "a reason here",
                                           "%032x" % i, said_))
        asks(1)
        k = give(s, tenant, name, "%032x" % 1, [{"kind": 0, "place": 0, "before": "first", "lines": all_},
                                                {"kind": 3, "said": [{"word": "empty", "before": None,
                                                                      "after": None}]}])
        assert k["state"] == store.COLLECT_WHOLE and k["proof"] == store.PROVED
        assert not [w for w in k["said"] if w["word"] in ("empty", "places")]   # the endpoint's empty not taken
        asks(2)   # the first place skipped: given in part, whatever the fold says
        fold = store.chain_value("first", event.digest(all_[0]))
        k = give(s, tenant, name, "%032x" % 2, [{"kind": 0, "place": 1, "before": fold, "lines": all_[1:]},
                                                {"kind": 3, "said": []}])
        assert k["state"] == store.COLLECT_PART and k["proof"] == store.PROVED
        assert {"word": "places", "digests": 0, "not_given": 1} in k["said"]
        asks(3)   # every place as digests alone: given in part, never empty
        k = give(s, tenant, name, "%032x" % 3, [{"kind": 1, "place": 0, "before": "first",
                                                 "digests": [event.digest(x) for x in all_]}, {"kind": 3, "said": []}])
        assert k["state"] == store.COLLECT_NONE and not [w for w in k["said"] if w["word"] == "empty"]
        assert {"word": "places", "digests": 4, "not_given": 0} in k["said"]   # no line given: not given, said why
        asks(4)   # a value before not the server's mark at the first place
        k = give(s, tenant, name, "%032x" % 4, [{"kind": 0, "place": 1, "before": "cd" * 32, "lines": all_[1:]},
                                                {"kind": 1, "place": 4, "digests": []} if False else
                                                {"kind": 3, "said": []}])
        assert k["proof"] == store.NOT_AGREE and {"word": "before"} in k["said"]


# --- A-3 (must): the proof's word in the reading API; every seated answer counted -------------------------------------

def test_the_reading_api_reads_cases_with_a_collection_waiting_and_in_hand_and_counts_a_fault(url, monkeypatch):
    import test_reading as tr
    with store.open(url) as s:
        tenant, (name,) = store_road(s)
        s.collection_ask(tenant, 1, name, SINCE, KNOWN, fx.at(40), ADMIN, "a reason here", "aa" * 16, said_)
        application = web.app(s, factor_key=tr.FACTOR_KEY)
        c = tr.api_client(application)
        token, _id = tr.made_token(s, tenant)
        for state in ("waiting", "in hand"):
            listed = tr.asked(c, token, "cases")
            one = c.get(reading.PREFIX + "cases/1", headers=tr.bearer(token))
            assert listed.status_code == one.status_code == 200, (state, listed.text)
            (k,) = listed.json()["rows"][0]["collections"]
            assert k["proof"] == words.READ_UNSAID["proof"] and one.json()["row"]["collections"] == [k]
            s.collection_part(tenant, name, "aa" * 16, 1, {"kind": 0, "place": 0, "before": "first",
                                                           "lines": [b"not an event 0"]}, fx.at(41), said_)
        counted = []
        real = store.Store.read_counted
        monkeypatch.setattr(store.Store, "read_counted", lambda self, *a, **k: (counted.append(a), real(
            self, *a, **k))[1])
        asked_by_token = c.post("/case", headers=tr.bearer(token), data={"case": "1", "act": "collect"})
        assert asked_by_token.status_code in (302, 303, 403) and len(s.collections(tenant, 1)) == 1   # A-16: a token
        monkeypatch.setattr(reading.Reading, "listed", lambda *a, **k: 1 // 0)   # a fault of the code itself
        got = tr.asked(c, token, "cases")
        assert got.status_code == 500 and got.json()["error"] == "failed" and len(counted) == 1


# --- A-4 (must): the held alarm lines, by run and place -----------------------------------------------------------------

def alarm_line(i):
    return event.line({"kind": "finding", "alarm": True, "n": i, "time": fx.at(10), "summary": "%s %d" % (MARK, i),
                       "watch": {"host": "h.example", "run": "w"}}).encode("ascii")


def test_each_held_alarm_line_is_found_by_its_place_and_a_check_not_made_says_why(url):
    with store.open(url) as s:
        tenant, name = proof_road(s, [b"a quiet line", alarm_line(2), b"another"])
        all_ = [b"not an event 0", b"a quiet line", alarm_line(2), b"another"]
        held = s.events(tenant)
        assert any(r["alarm"] == 1 for r in held)
        asks = (lambda i: s.collection_ask(tenant, 1, name, SINCE, UNTIL, fx.at(40), ADMIN, "a reason here",
                                           "%032x" % i, said_))
        asks(1)
        k = give(s, tenant, name, "%032x" % 1, [{"kind": 0, "place": 0, "before": "first", "lines": all_},
                                                {"kind": 3, "said": []}])
        assert k["proof"] == store.PROVED and not [w for w in k["said"] if w["word"].startswith("alarm")]
        asks(2)   # the alarm line's place given as another line: among them no more
        k = give(s, tenant, name, "%032x" % 2, [{"kind": 0, "place": 0, "before": "first",
                                                 "lines": all_[:2] + [alarm_line(9)] + all_[3:]},
                                                {"kind": 3, "said": []}])
        assert {"word": "alarm missing", "count": 1} in k["said"] and k["proof"] == store.NOT_AGREE
        asks(3)   # its place as a digest alone: the check not made, and why
        k = give(s, tenant, name, "%032x" % 3, [{"kind": 0, "place": 0, "before": "first", "lines": all_[:2]},
                                                {"kind": 1, "place": 2, "digests": [event.digest(x) for x in all_[2:]]},
                                                {"kind": 3, "said": []}])
        unchecked = [w for w in k["said"] if w["word"] == "alarms unchecked"]
        assert unchecked and "places" in unchecked[0]["why"]
        assert "NOT checked" in words.collect_said(unchecked[0])


# --- A-5 (must): no cut in silence at the endpoint ------------------------------------------------------------------

def test_the_agent_says_each_of_its_cuts_and_a_line_too_long_and_a_full_part_goes_on(url, tmp_path, clock,
                                                                                    monkeypatch):
    s, tenant, application, c, one, events = road(url, tmp_path, clock)
    engine_file(events, [("watch", clock()), ("beat", clock())])
    told = []
    given(one, told)
    clock.t += 7200
    monkeypatch.setattr(store, "COLLECT_PART_LINES", 1)   # a part of one line: a full part goes on in the next
    monkeypatch.setattr(store, "COLLECT_PART_BYTES", 700)   # and of 700 bytes: a longer line cannot be given
    assert ask(c, "alpha-laptop.example", "2026-11-28T10:00:00.000Z", "2026-11-28T11:30:00.000Z").status_code == 200
    (k,) = s.collections(tenant, 1)
    assert k["backlog"] == 1
    # lines not counted when asked, of the span's time: three that fit, one too long to read, then the agent's own
    # bound of lines met
    engine_file(events, [("finding", "2026-11-28T11:00:00.000Z"), ("beat", "2026-11-28T11:01:00.000Z")],
                run="later-run")
    with open(str(events), "ab") as handle:
        handle.write(b'{"time":"2026-11-28T11:02:00.000Z","x":"' + b"y" * 900 + b'"}\n')
    engine_file(events, [("beat", "2026-11-28T11:03:00.000Z"), ("beat", "2026-11-28T11:04:00.000Z")],
                run="later-run-2")
    monkeypatch.setattr(collection, "OWN", dict(collection.OWN, lines=5))
    for _ in range(12):
        clock.t += 61
        one.step(said={"collects": 1}, tell=lambda entry: True)
    (k,) = s.collections(tenant, 1)
    assert k["state"] != store.COLLECT_WAITING and k["parts"] > 3, k
    words_ = {w["word"]: w for w in k["said"]}
    assert words_["cut"] == {"word": "cut", "bound": "lines"} and words_["long"]["count"] == 1
    assert k["lines"] + k["backlog_lines"] == 5


# --- A-6 (must): a silence at the span's edges, or throughout ---------------------------------------------------------

def test_no_heartbeat_at_all_or_none_near_an_edge_is_a_silence(url):
    with store.open(url) as s:
        tenant, name = proof_road(s, [b"a line with no beat"])
        s.collection_ask(tenant, 1, name, SINCE, UNTIL, fx.at(40), ADMIN, "a reason here", "aa" * 16, said_)
        k = give(s, tenant, name, "aa" * 16, [{"kind": 0, "place": 0, "before": "first",
                                               "lines": [b"not an event 0", b"a line with no beat"]},
                                              {"kind": 3, "said": []}])
        (silence,) = [w for w in k["said"] if w["word"] == "silence"]
        assert (silence["from"], silence["to"], silence["count"]) == (SINCE, UNTIL, 1)


# --- A-17 G-1 (must): a held id's wrong tries, their writes bounded, no lock of the tenant ----------------------------

def test_a_held_id_s_wrong_tries_are_counted_written_at_the_first_the_bound_and_the_hour_s_end_without_the_lock(
        url, clock, monkeypatch):
    import test_reading as tr
    s = store.make(url)
    try:
        tenant = store.new_tenant_id()
        s.tenant_add(tenant, "Alpha organisation", web.now())
        application = web.app(s, origin=tr.HTTPS, factor_key=tr.FACTOR_KEY)   # behind a proxy: its sources vary
        c = tr.api_client(application)
        token, id = tr.made_token(s, tenant)
        wrong = token[:-6] + ("ZZZZZZ" if not token.endswith("ZZZZZZ") else "YYYYYY")
        writes, locks = [], []
        real, lock = store.Store.read_token_failed, store.Store._lock
        monkeypatch.setattr(store.Store, "read_token_failed", lambda self, *a, **k: (writes.append(k.get("count")),
                                                                                    real(self, *a, **k))[1])
        monkeypatch.setattr(store.Store, "_lock", staticmethod(lambda c_, t: (locks.append(t), lock(c_, t))[1]))
        for i in range(store.READ_FAILURES_MOST + 10):
            assert c.post(reading.PREFIX + "alarms", content="{}", headers=dict(
                tr.bearer(wrong), **{"x-forwarded-for": "198.51.100.%d" % (i + 1)})).status_code == 401
        assert writes == [1, store.READ_FAILURES_MOST + 1] and len(locks) == 1   # the finding's lock alone
        assert s.read_token(tenant, id)["failures"] == store.READ_FAILURES_MOST + 1
        clock.t += 3600
        api.Timer(s, application.console).tick()   # the timer writes the hour that is over
        assert s.read_token(tenant, id)["failures"] == store.READ_FAILURES_MOST + 10
        assert len([f for f in s.findings(tenant) if f["kind"] == store.READ_FAILED]) == 1
    finally:
        s.close()


def test_tries_at_the_same_time_from_one_source_are_counted_under_one_hold_of_the_lock(tmp_path, clock):
    """ADR-0020 A-3: the source's count read and written under one hold of the lock - tries at the same time are
    neither lost nor let past the free ones."""
    import test_reading as tr
    s = store.make(fx.sqlite_url(tmp_path))
    try:
        application = web.app(s, factor_key=tr.FACTOR_KEY)
        answers, start = [], threading.Barrier(16)
        not_held = "%s.%s.%s.%s" % (reading.TOKEN_WORD, "ab" * 16, "cd" * 16, "x" * 43)

        def one():
            c = tr.api_client(application)
            start.wait()
            answers.append(c.post(reading.PREFIX + "alarms", content="{}", headers=tr.bearer(not_held)).json()[
                "error"])
        threads = [threading.Thread(target=one) for _ in range(16)]
        for t in threads:
            t.start()
        for t in threads:
            t.join(30)
        assert sorted(answers).count("token") == web.FREE_ATTEMPTS and len(answers) == 16
        assert pycollections.Counter(answers)["wait"] == 16 - web.FREE_ATTEMPTS
    finally:
        s.close()


# --- A-7, A-8: told lastingly first; the fold bounded; a part's failure never the lines' ------------------------------

def test_told_is_in_the_state_file_before_the_first_part_and_a_failed_part_never_holds_back_the_lines(
        url, tmp_path, clock, monkeypatch):
    s, tenant, application, c, one, events = road(url, tmp_path, clock)
    two_hours(one, events, clock, [])
    ask(c, "alpha-laptop.example", "2026-11-28T10:00:00.000Z", "2026-11-28T10:59:59.000Z")
    monkeypatch.setattr(collection, "FOLD_PASS", 2)   # the fold from the file's start, two lines a pass
    real = one.transport
    seen = {"told": None, "fail": 2}

    def send(method, address, headers, body, **bound):
        if address.endswith("/collected"):
            with open(os.path.join(one.home, agent.STATE), "rb") as handle:
                seen["told"] = seen["told"] or json.loads(handle.read()).get("told")
            if seen["fail"]:
                seen["fail"] -= 1
                return 500, b'{"word":"failed"}'
        return real(method, address, headers, body, **bound)
    send.said = real.said
    one.transport = send
    passes = []
    for _ in range(8):
        clock.t += 61
        engine_file(events, [("beat", clock())], run="run-%d" % len(passes))
        passes.append(one.step(said={"collects": 1}, tell=lambda entry: True))
    assert set(passes) == {("sent", 0)}   # a part failed twice; the lines went on each pass
    assert seen["told"] and seen["told"][0]["id"] == s.collections(tenant, 1)[0]["id"]
    (k,) = s.collections(tenant, 1)
    assert k["state"] == store.COLLECT_WHOLE and k["proof"] == store.PROVED


def test_a_part_refused_ends_the_collection_at_the_agent_and_five_failures_end_it(url, tmp_path, clock):
    s, tenant, application, c, one, events = road(url, tmp_path, clock)
    two_hours(one, events, clock, [])
    ask(c, "alpha-laptop.example", "2026-11-28T10:00:00.000Z", "2026-11-28T10:59:59.000Z")
    real = one.transport

    def send(method, address, headers, body, **bound):
        if address.endswith("/collected"):
            raise ConnectionResetError("a part lost on its way (a test)")
        return real(method, address, headers, body, **bound)
    send.said = real.said
    one.transport = send
    for _ in range(collection.TRIES + 1):
        clock.t += 61
        assert one.step(said={"collects": 1}, tell=lambda entry: True) == ("sent", 0)
    assert one.state["collect"] is None and "not taken in 5 tries" in one.state["collect_said"]


# --- A-9: an answer lost; the findings' alarms; an end of nothing; the timer's count ---------------------------------

def test_a_part_whose_answer_was_lost_is_taken_once_and_an_ended_one_of_its_own_is_a_finding_without_alarm(
        url, tmp_path, clock):
    s, tenant, application, c, one, events = road(url, tmp_path, clock)
    two_hours(one, events, clock, [])
    ask(c, "alpha-laptop.example", "2026-11-28T10:00:00.000Z", "2026-11-28T10:59:59.000Z")
    real, lost = one.transport, [1]

    def send(method, address, headers, body, **bound):
        got = real(method, address, headers, body, **bound)
        if address.endswith("/collected") and lost:
            lost.pop()
            raise ConnectionResetError("the answer lost (a test)")
        return got
    send.said = real.said
    one.transport = send
    for _ in range(4):
        clock.t += 61
        given(one, [])
    (k,) = s.collections(tenant, 1)
    assert k["state"] == store.COLLECT_WHOLE and k["lines"] == 5 and not [
        f for f in s.findings(tenant) if f["kind"] == store.COLLECT_STRAY]
    mine = one.credential()
    again = {"id": k["id"], "part": 9, "kind": "lines", "place": 9, "before": "first",
             "lines": [base64.b64encode(b"x").decode("ascii")]}
    assert raw(application, "collected", again, credential=mine).status_code == 404
    (stray,) = [f for f in s.findings(tenant) if f["kind"] == store.COLLECT_STRAY]
    assert stray["alarm"] == 0   # a part of its own collection that ended: no alarm
    assert raw(application, "collected", dict(again, id="ee" * 16), credential=mine).status_code == 404
    assert [f["alarm"] for f in s.findings(tenant) if f["kind"] == store.COLLECT_STRAY] == [0, 1]


def test_an_empty_part_out_of_place_backlog_and_an_end_of_nothing_are_refused_or_said(url, monkeypatch):
    with store.open(url) as s:
        tenant, name = proof_road(s, [b"line one"])
        s.collection_ask(tenant, 1, name, SINCE, UNTIL, fx.at(40), ADMIN, "a reason here", "aa" * 16, said_)
        part = (lambda n, given: s.collection_part(tenant, name, "aa" * 16, n, given, fx.at(50), said_))
        assert part(1, {"kind": 0, "place": 0, "before": "first", "lines": []}) is None   # no line, no digest
        assert part(1, {"kind": 2, "places": [5], "lines": [b"later"]}) == {"ended": False}
        assert part(2, {"kind": 2, "places": [5], "lines": [b"again"]}) is None   # not after the last place taken
        assert part(2, {"kind": 2, "places": [3], "lines": [b"before it"]}) is None
        s.collection_ask(tenant, 1, name, SINCE, UNTIL, fx.at(40), ADMIN, "a reason here", "bb" * 16, said_)
        assert s.collection_part(tenant, name, "bb" * 16, 1, {"kind": 3, "said": []}, fx.at(50), said_) == {
            "ended": True}
        (k,) = [x for x in s.collections(tenant, 1) if x["id"] == "bb" * 16]
        assert {"word": "nothing"} in k["said"] and k["state"] == store.COLLECT_NONE
        monkeypatch.setattr(store, "COLLECT_STRAY_AN_HOUR", 1)
        for _ in range(3):
            s.collection_part(tenant, name, "cc" * 16, 1, {"kind": 3, "said": []}, fx.at(51), said_)
        s.collections_due(tenant, store._instant_text(store.millis(fx.at(51)) + store.HOUR + 1000), said_)
        said_by_timer = [f for f in s.findings(tenant) if f["kind"] == store.UNWRITTEN]
        assert said_by_timer and said_by_timer[-1]["detail"].startswith("3 answers to no request")


# --- A-10: one rule of proof ------------------------------------------------------------------------------------------

def test_a_collection_stopped_after_its_parts_is_not_proved_by_the_console_and_by_the_verifier(url, tmp_path):
    with store.open(url) as s:
        tenant, name = proof_road(s, [b"line one"])
        s.collection_ask(tenant, 1, name, SINCE, UNTIL, fx.at(40), ADMIN, "a reason here", "aa" * 16, said_)
        s.collection_part(tenant, name, "aa" * 16, 1, {"kind": 0, "place": 0, "before": "first",
                                                       "lines": [b"not an event 0", b"line one"]}, fx.at(41), said_)
        for word, end in (("withdrawn", lambda: s.collection_withdraw(tenant, 1, 1, fx.at(42), ADMIN, said_)),):
            end()
            (k,) = s.collections(tenant, 1)
            assert k["proof"] == store.NOT_PROVED and verify.proof_word(
                [w["word"] for w in k["said"]], k["given_from"], k["lines"] + k["digests"], k["place_to"], k["fold"],
                k["mark_fold"]) == store.NOT_PROVED
        path = tmp_path / "a.zip"
        path.write_bytes(case.made(s, tenant, 1, ADMIN, fx.at(59))["data"])
        said = []
        assert verify.verify(str(path), say=said.append) == verify.AGREES_ALONE, said
        assert "collection 1: not proved" in said
    for word in verify.PROOF_STOPS:
        assert verify.proof_word([word], 0, 1, 1, "ab", "ab") == store.NOT_PROVED, word


# --- A-11: a beat reads first -------------------------------------------------------------------------------------------

def test_a_beat_with_nothing_changed_and_nothing_in_hand_writes_nothing_and_takes_no_lock(url, monkeypatch):
    with store.open(url) as s:
        tenant, (name,) = store_road(s)
        locks = []
        lock = store.Store._lock
        monkeypatch.setattr(store.Store, "_lock", staticmethod(lambda c_, t: (locks.append(t), lock(c_, t))[1]))
        assert s.collection_heard(tenant, name, True, fx.at(41), said_) is None and locks == []
        s.collection_ask(tenant, 1, name, SINCE, KNOWN, fx.at(42), ADMIN, "a reason here", "aa" * 16, said_)
        locks[:] = []
        assert s.collection_heard(tenant, name, True, fx.at(43), said_)["id"] == "aa" * 16 and locks == [tenant]


# --- A-13, A-15 ---------------------------------------------------------------------------------------------------------

def test_a_backslash_is_escaped_and_a_line_s_digest_is_of_its_bytes_alike_everywhere():
    assert web.line_text(b"\\x0a") != web.line_text(b"\n") and web.line_text(b"a\\b") == "a\\\\b"
    surrogate = event.line({"kind": "note", "prev": "first", "watch": {"host": "\ud800", "run": "r"}}).encode(
        "ascii") + b"\r"
    for line in (surrogate, b'{"kind":"note"}\r', b"plain"):
        assert verify.folded(line) == store.folded_digest(line) == agent.Agent.collect_digest(line)


def test_the_status_says_one_notice_a_collection_and_keeps_a_bounded_memory_of_them():
    app = notice.App.__new__(notice.App)
    app.collected_seen, app.collected_new = pycollections.OrderedDict(), []
    lines = ["COLLECTED: the organisation collected this machine's watcher's lines from %s to %s, asked at %s: %d "
             "lines given (being given)" % (fx.at(0), fx.at(1), fx.at(2), n) for n in (0, 5, 9)]
    seen = []
    for line in lines:
        fresh = [x for x in [line] if x.rsplit(":", 1)[0] not in app.collected_seen]
        for x in fresh:
            app.collected_seen[x.rsplit(":", 1)[0]] = True
        seen += fresh
    assert len(seen) == 1   # one notice for the collection, not one for each part's count


# --- A-14: a case that can always leave -------------------------------------------------------------------------------

def test_a_case_of_twenty_collections_leaves_whole_and_an_asking_that_would_pass_its_bound_is_refused(url, tmp_path):
    with store.open(url) as s:
        tenant, (name, second, third) = store_road(s, endpoints=3)
        for i in range(store.COLLECTIONS_MOST):
            s.collection_ask(tenant, 1, name, SINCE, KNOWN, fx.at(40), ADMIN, "a reason here", "%032x" % (i + 1),
                             said_)
            s.collection_part(tenant, name, "%032x" % (i + 1), 1, {"kind": 0, "place": 0, "before": "first",
                                                                  "lines": [b"not an event 0"]}, fx.at(41), said_)
            s.collection_part(tenant, name, "%032x" % (i + 1), 2, {"kind": 3, "said": []}, fx.at(41), said_)
        got = case.made(s, tenant, 1, ADMIN, fx.at(59))
        names = {n for n in got["data"] and []}
        path = tmp_path / "twenty.zip"
        path.write_bytes(got["data"])
        assert verify.verify(str(path), say=lambda x: None) == verify.AGREES_ALONE and not names
        s.case_make(tenant, "another case", fx.at(40), ADMIN, lambda n: "made")
        s.collection_ask(tenant, 2, name, SINCE, UNTIL, fx.at(40), ADMIN, "a reason here", "ab" * 16, said_)
        s.collection_ask(tenant, 2, name, SINCE, UNTIL, fx.at(40), ADMIN, "a reason here", "ac" * 16, said_)
        s.collection_withdraw(tenant, 2, 1, fx.at(40), ADMIN, said_)
        s.collection_withdraw(tenant, 2, 2, fx.at(40), ADMIN, said_)
        for i, endpoint in enumerate((name, second)):   # two of the whole bounds at once fit; a third would pass it
            s.collection_ask(tenant, 2, endpoint, SINCE, UNTIL, fx.at(40), ADMIN, "a reason here", "b%031x" % i, said_)
        with pytest.raises(store.Bound) as refused:
            s.collection_ask(tenant, 2, third, SINCE, UNTIL, fx.at(40), ADMIN, "a reason here", "c" * 32, said_)
        assert refused.value.most == store.CASE_BYTES_MOST


# --- A-16: the claims that had no test --------------------------------------------------------------------------------

def test_an_operator_not_entered_as_administrator_and_a_wrong_second_factor_code_ask_nothing(url, tmp_path, clock,
                                                                                            capsys):
    p = provider_installation(url, clock, capsys)
    s, op, admin = p["store"], p["op"], p["admin"]
    try:
        alpha = s.tenant_named("Alpha organisation")
        s.endpoint_heard(alpha, "alpha-laptop.example", fx.ENGINE_VERSION, "p-1", [], web.now())
        s.collection_heard(alpha, "alpha-laptop.example", True, web.now(), said_)
        s.case_make(alpha, "a case", web.now(), ADMIN, lambda n: "made")
        span = {"endpoint": "alpha-laptop.example", "since": web.written(web.seconds(web.now()) - 600),
                "until": web.now(), "reason": "a reason of the tests", "case": "1", "act": "collect"}
        not_in = op.post("/case", data=dict(span, form=form_of(op.get("/provider")), mine=PASSWORD))
        assert not_in.status_code in (302, 303) and s.collections(alpha, 1) == []   # not entered: no case at all
        form = form_of(op.get("/provider"))
        assert op.post("/provider", data={"form": form, "act": "enter", "role": "auditor", "tenant": alpha}).headers[
            "location"] == "/fleet"
        assert op.post("/case", data=dict(span, form=form_of(op.get("/fleet")), mine=PASSWORD)).status_code == 403
        assert s.collections(alpha, 1) == []
        assert not any(r["what"].startswith("asked collection") for r in s.record(alpha, limit=store.BATCH_MOST))
    finally:
        s.close()


def test_a_wrong_code_of_the_second_factor_asks_nothing(url, tmp_path, clock):
    import test_ingest as ti
    import test_server_web as tw
    s = store.make(url)
    tenant = store.new_tenant_id()
    s.tenant_add(tenant, "Alpha organisation", web.now())
    ti.add_account(s, tenant, ADMIN, "administrator")
    s.endpoint_heard(tenant, "alpha-laptop.example", fx.ENGINE_VERSION, "p-1", [], web.now())
    s.take_run(tenant, "alpha-laptop.example", "r", 0, b"not an event", web.now())
    s.collection_heard(tenant, "alpha-laptop.example", True, web.now(), said_)
    s.case_make(tenant, "a case", web.now(), ADMIN, lambda n: "made")
    c = sign_in(ti.page_client(web.app(s, factor_key=tw.FACTOR_KEY)), "Alpha organisation", ADMIN)
    key, _spare = turn_on(c, clock)
    got = c.post("/case", data={"form": form_of(c.get("/cases")), "case": "1", "act": "collect",
                                "endpoint": "alpha-laptop.example", "since": "2026-11-28T10:00:00.000Z",
                                "until": "2026-11-28T10:30:00.000Z", "reason": "a reason of the tests",
                                "mine": PASSWORD, "code": wrong_code(key)})
    assert got.status_code == 403 and s.collections(tenant, 1) == []
    assert not any(r["what"].startswith("asked collection") for r in s.record(tenant, limit=store.BATCH_MOST))
    s.close()


def test_no_line_s_bytes_in_a_finding_an_error_answer_the_agent_s_state_or_the_service_s_words(url, tmp_path, clock,
                                                                                               caplog):
    s, tenant, application, c, one, events = road(url, tmp_path, clock)
    two_hours(one, events, clock, [])
    ask(c, "alpha-laptop.example", "2026-11-28T10:00:00.000Z", "2026-11-28T10:59:59.000Z")
    for _ in range(3):
        clock.t += 61
        given(one, [])
    mine = one.credential()
    bad = raw(application, "collected", {"id": "ee" * 16, "part": 1, "kind": "lines", "place": 0, "before": "first",
                                         "lines": [base64.b64encode(MARK.encode("ascii")).decode("ascii")]},
              credential=mine)
    assert bad.status_code == 404 and MARK not in bad.text
    assert MARK not in json.dumps([f["detail"] for f in s.findings(tenant, limit=store.BATCH_MOST)])
    with open(os.path.join(one.home, agent.STATE), "rb") as handle:
        assert MARK.encode("ascii") not in handle.read()
    assert MARK not in caplog.text


class Counting:
    """A store's transaction whose statements are seen by their kind (the store alone imports the library)."""

    def __init__(self, held, seen):
        self.held, self.seen = held, seen

    def __enter__(self):
        self.c = self.held.__enter__()
        return self

    def __exit__(self, *exc):
        return self.held.__exit__(*exc)

    def execute(self, statement, *a, **k):
        self.seen.append(type(statement).__name__)
        return self.c.execute(statement, *a, **k)


def test_the_same_reads_for_each_answer_to_no_request(url, monkeypatch):
    with store.open(url) as s:
        tenant, (name,) = store_road(s)
        other = "other-endpoint.example"
        s.endpoint_heard(tenant, other, fx.ENGINE_VERSION, "p-1", [], fx.at(0))
        s.collection_ask(tenant, 1, name, SINCE, KNOWN, fx.at(40), ADMIN, "a reason here", "aa" * 16, said_)
        statements = []
        monkeypatch.setattr(store.Store, "_write", lambda self: Counting(self._engine.begin(), statements))
        shapes = []
        for endpoint, id, n in ((name, "cc" * 16, 1), (other, "aa" * 16, 1), (name, "aa" * 16, 2)):
            statements[:] = []
            assert s.collection_part(tenant, endpoint, id, n, {"kind": 3, "said": []}, fx.at(50), said_) is None
            shapes.append([t for t in statements if t == "Select"])
        assert shapes[0] == shapes[1] == shapes[2] and shapes[0]


def test_a_waiting_request_is_copied_as_ended_and_the_reading_api_answers_the_same_with_a_collection_held(
        url, tmp_path):
    import test_reading as tr
    src = fx.sqlite_url(tmp_path, "src.db")
    with store.make(src) as s:
        tenant, (name,) = store_road(s)
        application = web.app(s, factor_key=tr.FACTOR_KEY)
        c = tr.api_client(application)
        token, _id = tr.made_token(s, tenant)
        span = {"since": fx.at(0), "until": fx.at(59, 59)}

        def reads():
            return [tr.asked(c, token, kind, dict(span, **more)).json() for kind, more in (
                ("alarms", {}), ("findings", {}), ("endpoints", {}), ("timeline", {"endpoint": name}))]
        before = reads()
        s.collection_ask(tenant, 1, name, SINCE, KNOWN, fx.at(40), ADMIN, "a reason here", "aa" * 16, said_)
        s.collection_part(tenant, name, "aa" * 16, 1, {"kind": 0, "place": 0, "before": "first",
                                                       "lines": [MARK.encode("ascii")]}, fx.at(41), said_)
        s.collection_ask(tenant, 1, name, SINCE, KNOWN, fx.at(40), ADMIN, "a reason here", "bb" * 16, said_)
        assert reads() == before
    lines = []
    assert copy.copy(src, url, say=lines.append) == copy.AGREE
    with store.open_source(url) as t:
        held = {k["id"]: k for k in t.collections(tenant, 1)}
        assert held["bb" * 16]["state"] == store.COLLECT_NONE and held["bb" * 16]["said"] == [{"word": "copy"}]
        assert held["aa" * 16]["state"] == store.COLLECT_PART
        assert len([r for r in t.record(tenant, limit=store.BATCH_MOST) if r["who"] == copy.COPY_WHO]) == 2


# --- A-17: counts at an hour's edge -----------------------------------------------------------------------------------

def test_counts_that_land_on_an_hour_already_said_are_kept_and_said_in_a_line_of_their_own(url, clock):
    import test_reading as tr
    s = store.make(url)
    try:
        tenant = store.new_tenant_id()
        s.tenant_add(tenant, "Alpha organisation", web.now())
        _token, id = tr.made_token(s, tenant)
        hour = s.read_hour(tenant, id, web.now(), "alarms", lambda n, h: ("a", "first reading"))
        clock.t += 3600
        s.read_hour(tenant, id, web.now(), "alarms", lambda n, h: ("a", "the hour before said: %d" % len(h)))
        s.read_counted(tenant, id, hour, rows=7)   # an answer in flight across the hour's edge
        late = [h for h in s.copy_rows(tenant, "read_hours") if h["said"] == 0 and h["hour"] != hour and h["rows"] == 7]
        assert len(late) == 1 and late[0]["hour"] > hour and late[0]["requests"] == 0
        clock.t += 3600
        s.read_hour(tenant, id, web.now(), "alarms", lambda n, h: ("a", "said: %s" % [x["rows"] for x in h]))
        assert any(r["what"].startswith("said: [7,") for r in s.record(tenant, limit=store.BATCH_MOST))   # its own row
    finally:
        s.close()


def test_a_secret_said_as_given_and_with_its_escapes_together_is_taken_out_in_both_forms():
    from raqib2.server import output
    secret = "Secret/Token+Value-of-the-tests"
    escaped = secret.replace("/", "\\/").replace("+", "\\u002b")
    text = "the collector said %s and again %s" % (secret, escaped)
    got = output.unsaid(text, secret)
    assert secret not in got and secret not in output.unescaped(got) and escaped not in got
    assert got.count(words.OUTPUT_TOKEN_WORD) == 2
