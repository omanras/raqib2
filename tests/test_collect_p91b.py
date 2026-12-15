"""ADR-0022 Amendment A, part two (P9.1b): the fixes of P8.1b's review - the word beside the proof wherever the proof is
said (A-17), a collected line that cannot break the archive's file (A-19), the word for every reason the alarm lines
were not checked (G-5), a fault of a collection's own work kept from the lines (G-6), tests that can fail (G-7) and
the copy's proof by the one rule (G-9). Each can go red on the code of 454cd31. On SQLite and on each database
RAQIB2_TEST_DATABASES names."""

import base64
import collections as pycollections
import json
import zipfile

import pytest
from raqib import event

import server_fixtures as fx
from raqib2 import agent, collection, notice, verify
from raqib2.server import api, case, copy, reading, store, words
from test_collect import ADMIN, KNOWN, SINCE, UNTIL, give, proof_road, said_, store_road


@pytest.fixture(params=fx.PARAMS, ids=fx.IDS)
def url(request, tmp_path):
    yield from fx.database(request.param, tmp_path)


def verified(s, tenant, tmp_path, number=1, name="case.zip"):
    path = tmp_path / name
    path.write_bytes(case.made(s, tenant, number, ADMIN, fx.at(59))["data"])
    said = []
    got = verify.verify(str(path), say=said.append)
    return got, said, path


# --- A-17 (must): the word that the alarm lines were not checked, beside the proof, wherever it is said -----------------

def test_the_word_that_the_alarm_lines_were_not_checked_goes_with_the_proof_in_the_api_the_archive_and_the_verifier(
        url, tmp_path):
    with store.open(url) as s:
        tenant, name = proof_road(s, [b"line one", b"line two"])
        s.collection_ask(tenant, 1, name, SINCE, UNTIL, fx.at(40), ADMIN, "a reason here", "aa" * 16, said_)
        all_ = [b"not an event 0", b"line one", b"line two"]
        k = give(s, tenant, name, "aa" * 16, [{"kind": 0, "place": 0, "before": "first", "lines": all_[:1]},
                                               {"kind": 1, "place": 1, "digests": [event.digest(x) for x in all_[1:]]},
                                               {"kind": 3, "said": []}])
        why = store.unchecked_of(k["said"])
        assert why and "places" in why and k["proof"] == store.PROVED   # proved, and its alarm lines not checked
        (counted,) = s.collections_counted(tenant, [1])[1]
        assert counted["alarms_unchecked"] == why and "alarms_unchecked" in reading.TYPES["collections"]
        got, said, path = verified(s, tenant, tmp_path)
        assert got == verify.AGREES_ALONE, said
        (line,) = [x for x in said if x.startswith("collection 1: ")]
        assert line.startswith("collection 1: proved") and "were NOT checked (%s)" % ", ".join(why) in line
        assert any("taken from collections.jsonl and not judged here" in x for x in said)   # G-10
        with zipfile.ZipFile(str(path)) as z:
            proof = [n for n in z.namelist() if n.endswith("collected/1/proof.jsonl")][0]
            head = json.loads(z.read(proof).decode("ascii").splitlines()[0])
        assert head["kind"] == "head" and head["alarms_unchecked"] == why
        assert head["alarms_unchecked_said"] == words.collect_unchecked(why)


# --- A-19 (must): a line cannot break the archive's one file of lines --------------------------------------------------

def test_a_collected_line_holding_a_line_feed_is_refused_at_the_part_and_the_case_still_exports_and_verifies(
        url, tmp_path):
    with store.open(url) as s:
        tenant, name = proof_road(s, [b"line one"])
        s.collection_ask(tenant, 1, name, SINCE, UNTIL, fx.at(40), ADMIN, "a reason here", "aa" * 16, said_)
        broken = {"id": "aa" * 16, "part": 1, "kind": "lines", "place": 0, "before": "first",
                  "lines": [base64.b64encode(x).decode("ascii") for x in (b"not an event 0", b"line one\nforged")]}
        assert api.part_of(broken) is not None   # ADR-0023 A-20: judged by the store - the one answer, its finding
        held = len(s.findings(tenant))
        assert s.collection_part(tenant, name, "aa" * 16, 1, {"kind": 0, "place": 0, "before": "first",
                                                              "lines": [b"not an event 0", b"line one\nforged"]},
                                 fx.at(41), said_) is None   # and the store refuses it too
        (finding,) = s.findings(tenant)[held:]
        assert finding["alarm"] == 1
        k = give(s, tenant, name, "aa" * 16, [{"kind": 0, "place": 0, "before": "first",
                                               "lines": [b"not an event 0", b"line one"]}, {"kind": 3, "said": []}])
        assert k["proof"] == store.PROVED
        got, said, _path = verified(s, tenant, tmp_path)
        assert got == verify.AGREES_ALONE and any(x.startswith("collection 1: proved") for x in said), said


# --- A-20 (G-5): the word for every reason the check was not made in full ---------------------------------------------

def test_each_reason_the_alarm_lines_were_not_checked_is_said(url):
    with store.open(url) as s:
        tenant, name = proof_road(s, [b"line one"])
        ask = (lambda i, until=UNTIL: s.collection_ask(tenant, 1, name, SINCE, until, fx.at(40), ADMIN,
                                                        "a reason here", "%032x" % i, said_))
        line0 = [b"not an event 0", b"line one"]
        ask(1)
        k = give(s, tenant, name, "%032x" % 1, [{"kind": 0, "place": 0, "before": "first", "lines": line0[:1]},
                                                {"kind": 3, "said": [{"word": "cut", "bound": "lines"}]}])
        assert "cut" in store.unchecked_of(k["said"])
        ask(2)
        k = give(s, tenant, name, "%032x" % 2, [{"kind": 3, "said": []}])
        assert store.unchecked_of(k["said"]) == ["stopped"]   # an end that gave nothing: stopped, never judged
        ask(3)
        k = give(s, tenant, name, "%032x" % 3, [{"kind": 0, "place": 0, "before": "first", "lines": line0},
                                                {"kind": 3, "said": []}])
        assert store.unchecked_of(k["said"]) is None   # every line from the run's first place: checked whole
    # ADR-0023 A-21 (G-4): each reason below is reached, never accepted as absent. Lines held before the run's first
    # mark (as a run counted before the twelfth form has none of them): its first mark taken away, one below the span
    with store.open(url) as s:
        tenant, (name,) = store_road(s, "delta", at="2026-11-28T07:00:00.000Z")   # place 0 at 07:00, its mark 1
        for place, when in ((1, "08:00:00"), (2, "10:00:10")):   # the first line of each clock hour: marks 2 and 3
            s.take_run(tenant, name, "r-0", place, b"not an event %d" % place, "2026-11-28T%s.000Z" % when)
        fx.tamper(url, lambda st: st.delete(st.RUN_MARKS).where(st.RUN_MARKS.c.tenant == tenant,
                                                                st.RUN_MARKS.c.count == 1))
        s.collection_ask(tenant, 1, name, SINCE, UNTIL, fx.at(40), ADMIN, "a reason here", "dd" * 16, said_)
        (k,) = s.collections(tenant, 1)
        assert (k["place_from"], k["place_to"]) == (2, 3)   # the places known from the mark below the span
        engine = store._engine(fx.store_url(s, tenant))
        try:
            with engine.connect() as c:
                fold = c.execute(store.select(store.RUN_MARKS.c.fold).where(
                    store.RUN_MARKS.c.tenant == tenant, store.RUN_MARKS.c.count == 2)).scalar_one()
        finally:
            engine.dispose()
        k = give(s, tenant, name, "dd" * 16, [{"kind": 0, "place": 2, "before": fold,
                                               "lines": [b"not an event 2"]}, {"kind": 3, "said": []}])
        assert store.unchecked_of(k["said"]) == ["before places"]   # that reason, and no other
    with store.open(url) as s:   # the clock's places: no mark of the run reaches the span's start
        tenant, (name,) = store_road(s, "gamma")
        fx.tamper(url, lambda st: st.delete(st.RUN_MARKS).where(st.RUN_MARKS.c.tenant == tenant))
        s.collection_ask(tenant, 1, name, SINCE, UNTIL, fx.at(40), ADMIN, "a reason here", "cc" * 16, said_)
        (k,) = s.collections(tenant, 1)
        assert k["place_from"] is None   # chosen by the endpoint's clock, always here
        k = give(s, tenant, name, "cc" * 16, [{"kind": 0, "place": 0, "before": "first",
                                               "lines": [b"not an event 0"]}, {"kind": 3, "said": []}])
        assert store.unchecked_of(k["said"]) == ["clock", "before places"]
    for why in ("places", "cut", "before places", "no lines", "clock", "stopped"):
        assert words.COLLECT_UNCHECKED[why] in words.collect_unchecked([why])


# --- A-20 (G-6): no fault of a collection's own work reaches the lines' answer or pacing -------------------------------

def test_a_read_fault_of_the_collection_is_its_own_and_the_lines_answer_as_before(tmp_path, monkeypatch):
    held = agent.Agent.__new__(agent.Agent)
    held.state = {"collect": {"id": "aa" * 16, "stage": "begin", "said": [], "request": {"run": "r"}, "part": 0}}

    def failing(*args, **kwargs):
        raise OSError("a read of the file failed")

    monkeypatch.setattr(agent.Agent, "collect_part", failing)
    held.collect_guarded(None, None, lambda entry: True)   # nothing reaches the caller
    k = held.state["collect"]
    assert k["stage"] == "end" and {"word": "file", "how": "not readable"} in k["said"]
    assert held.state["collect_said"].startswith("a collection's own work failed (OSError)")
    for fault in (IndexError, AttributeError, ZeroDivisionError):   # ADR-0023 A-21 (G-3): any fault of its own work
        held.state["collect"] = {"id": "aa" * 16, "stage": "begin", "said": [], "request": {"run": "r"}, "part": 0}
        monkeypatch.setattr(agent.Agent, "collect_part", lambda *a, f=fault, **k: (_ for _ in ()).throw(f("x")))
        held.collect_guarded(None, None, lambda entry: True)
        assert held.state["collect"]["stage"] == "end"
    for kind in (agent.Unreachable, agent.Wait):   # the road's own faults stay the lines'
        monkeypatch.setattr(agent.Agent, "collect_part", lambda *a, kind=kind, **k: (_ for _ in ()).throw(kind(1)))
        with pytest.raises(kind):
            held.collect_guarded(None, None, lambda entry: True)


# --- A-20 (G-7): the three tests named, made to fail where the product is wrong ----------------------------------------

def test_the_status_says_one_notice_a_collection_by_the_product_s_own_filter_and_its_memory_is_bounded():
    app = notice.App.__new__(notice.App)
    app.collected_seen, app.collected_new = pycollections.OrderedDict(), []
    line = ("COLLECTED: the organisation collected this machine's watcher's lines from %s to %s, asked at %s: %d "
            "lines given (being given)")
    seen = []
    for n in (0, 5, 9):
        seen += app.collected_fresh({"collected": [line % (fx.at(0), fx.at(1), fx.at(2), n)]})
    assert len(seen) == 1   # one notice for the collection, not one for each part's count
    for i in range(notice.COLLECTED_MOST * 6):
        app.collected_fresh({"collected": [line % (fx.at(i % 60, 1), fx.at(1), fx.at(i % 60, 2), 1)]})
    assert len(app.collected_seen) <= notice.COLLECTED_MOST * 4


def test_a_case_of_twenty_collections_each_at_its_bound_of_bytes_leaves_whole_and_verifies(url, tmp_path,
                                                                                           monkeypatch):
    monkeypatch.setattr(store, "COLLECT_BYTES_MOST", 4096)   # each collection at its own bound of bytes, kept small
    with store.open(url) as s:
        tenant, (name,) = store_road(s)
        full = b"x" * 4096
        for i in range(store.COLLECTIONS_MOST):
            s.collection_ask(tenant, 1, name, SINCE, KNOWN, fx.at(40), ADMIN, "a reason here", "%032x" % (i + 1),
                             said_)
            assert s.collection_part(tenant, name, "%032x" % (i + 1), 1, {"kind": 0, "place": 0, "before": "first",
                                                                          "lines": [full]}, fx.at(41), said_)
            s.collection_part(tenant, name, "%032x" % (i + 1), 2, {"kind": 3, "said": []}, fx.at(41), said_)
        assert all(k["size"] == 4096 for k in s.collections(tenant, 1))
        got, said, path = verified(s, tenant, tmp_path, name="twenty.zip")
        assert got == verify.AGREES_ALONE, said
        with zipfile.ZipFile(str(path)) as z:
            names = z.namelist()
        lines_files = [n for n in names if n.endswith("/lines") and "/collected/" in n]
        assert len(lines_files) == store.COLLECTIONS_MOST
        assert len([x for x in said if x.startswith("collection ")]) == store.COLLECTIONS_MOST


def test_each_end_of_a_collection_is_not_proved_alike_by_the_console_and_the_verifier(url, tmp_path):
    ends = ("withdrawn", "refused", "file", "run", "nothing", "unanswered", "closed")
    with store.open(url) as s:
        tenant, name = proof_road(s, [b"line one"])
        line = {"kind": 0, "place": 0, "before": "first", "lines": [b"not an event 0", b"line one"]}
        for i, end in enumerate(ends, 1):
            id_ = "%032x" % i
            s.collection_ask(tenant, 1, name, SINCE, UNTIL, fx.at(40), ADMIN, "a reason here", id_, said_)
            if end != "nothing":
                assert s.collection_part(tenant, name, id_, 1, line, fx.at(41), said_) is not None
            if end == "withdrawn":
                s.collection_withdraw(tenant, 1, i, fx.at(42), ADMIN, said_)
            elif end in ("refused", "file", "run", "nothing"):
                word = {"refused": {"word": "refused", "refused": collection.REFUSED_FORM},
                        "file": {"word": "file", "how": "not readable"}, "run": {"word": "run"}}.get(end)
                s.collection_part(tenant, name, id_, 1 if end == "nothing" else 2, {"kind": 3, "said": [
                    word] if word else []}, fx.at(42), said_)
            elif end == "unanswered":
                k = [x for x in s.collections(tenant, 1) if x["id"] == id_][0]
                s.collections_due(tenant, store._instant_text(k["ends"] + 1000), said_)
            else:
                s.case_close(tenant, 1, fx.at(43), ADMIN, "closed the case 1", said=said_)
        held = {k["number"]: k for k in s.collections(tenant, 1)}
        assert [held[i]["proof"] for i in range(1, len(ends) + 1)] == [store.NOT_PROVED] * len(ends)
        got, said, _path = verified(s, tenant, tmp_path)
        assert got == verify.AGREES_ALONE, said
        for i in range(1, len(ends) + 1):
            assert any(x.startswith("collection %d: not proved" % i) for x in said), (i, said)


# --- A-20 (G-9): the copy ends a collection's proof by the one rule ----------------------------------------------------

def test_a_copy_ends_a_collection_in_hand_by_the_one_rule_of_proof(tmp_path, monkeypatch):
    source_url, target_url = fx.sqlite_url(tmp_path, "source.db"), fx.sqlite_url(tmp_path, "target.db")
    asked = []
    real = verify.proof_word
    monkeypatch.setattr(verify, "proof_word", lambda *a: asked.append(a) or real(*a))
    with store.make(source_url) as s:
        tenant, name = proof_road(s, [b"line one"])
        s.collection_ask(tenant, 1, name, SINCE, UNTIL, fx.at(40), ADMIN, "a reason here", "aa" * 16, said_)
    assert copy.copy(source_url, target_url, say=lambda x: None) == copy.AGREE
    with store.open(target_url) as s:
        (k,) = s.collections(tenant, 1)
        assert k["proof"] == store.NOT_PROVED and {"word": "copy"} in k["said"]
    assert any("copy" in a[0] for a in asked)
