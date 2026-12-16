"""ADR-0023 Amendment M (P10.7): no destroy ends done with a file at its store's path (M-1); an engine being closed is
counted until its close returned, and one failed close leaves no other unclosed (M-5); a call is given its own engine
again before the table of customers not known (M-6); a policy is judged for no customer whose row is not serving (M-4);
the whole bound read before every begin (M-7); a failure of the database library after the unlink ends FAILED in words
(M-8); the journal names no customer (M-9); the console empties its own judging folder at its start (M-10). On SQLite
and, where the test takes `url`, on each database RAQIB2_TEST_DATABASES names. None skips."""

import itertools
import logging
import os
import threading

import pytest

import server_fixtures as fx
from raqib2.server import apart, installation, policy, removal, store, web, words
from test_stores_p102 import tenant_of
from test_stores_p103 import said
from test_stores_p105 import AT, FAR, detached, given, in_thread, let_go, text

BARE = "its store's file, which held no table"   # M-1: the words at the unlink of a file of no table at its path


@pytest.fixture(params=fx.PARAMS, ids=fx.IDS)
def url(request, tmp_path):
    yield from fx.database(request.param, tmp_path)


@pytest.fixture
def keys(tmp_path_factory):
    folder = tmp_path_factory.mktemp("keys")
    os.chmod(str(folder), 0o700)
    return str(folder)


def judged_nowhere(monkeypatch):
    """The engine's child replaced: the folders it was given, recorded."""
    homes = []

    def run(self, doc, home):
        homes.append(home)
        return doc, {"applied": [], "off": []}
    monkeypatch.setattr(policy.Judge, "run", run)
    return homes


# --- M-1 (must): no destroy ends done with a file at its store's path, under --store-gone too ---------------------------

@pytest.mark.parametrize("held", ["no bytes", "emptied", "not the product's"])
def test_under_store_gone_a_file_at_the_store_s_path_is_removed_where_it_holds_no_table_else_named_and_left(
        tmp_path, keys, held):
    """M-1: a file at the store's own path holding no table (no bytes, or emptied) is the store's own - removed, said
    as removed and as holding no table, and only then the row written; one holding what the product did not write is
    never removed - the run ends before its row, naming it. No run ends DONE with a file at the store's path."""
    url = fx.sqlite_url(tmp_path)
    with store.open(url) as s:
        a = tenant_of(s, "Alpha organisation")
        where = fx.store_url(s, a)
    path = store._url(where).database
    detached(url, keys)
    if held == "emptied":
        store.customer_dropped(where, a)
        assert os.path.getsize(path) > 0 and store.customer_holds(where, a) is None
    else:
        os.remove(path)
        with open(path, "wb") as handle:
            handle.write(b"" if held == "no bytes" else b"a file the product did not write\n" * 64)
    got = said()
    end = removal.destroy(url, "alpha-organisation", True, got, keys=keys, console_stopped=True, store_gone=True)
    with store.open_acts(url) as s:
        state = s._directory.customer_row(a)["state"]
    if held == "not the product's":
        assert os.path.exists(path) and path in text(got) and end != removal.DONE, text(got)
        assert state == store.DETACHED
        with open(path, "rb") as handle:
            assert handle.read().startswith(b"a file the product did not write")
    else:
        assert not os.path.exists(path) and end == removal.DONE, text(got)
        assert BARE in text(got) and removal.DELETED in text(got) and state == store.DESTROYED


def test_under_store_gone_a_file_of_no_table_that_cannot_be_removed_fails_the_run_before_its_row_and_is_named(
        tmp_path, keys, monkeypatch):
    """M-1: where the file of no table cannot be removed, the run fails before its row and names it."""
    url = fx.sqlite_url(tmp_path)
    with store.open(url) as s:
        a = tenant_of(s, "Alpha organisation")
        path = store._url(fx.store_url(s, a)).database
    detached(url, keys)
    os.remove(path)
    open(path, "wb").close()
    real = os.unlink
    monkeypatch.setattr(os, "unlink", lambda one, *a_, **k: (_ for _ in ()).throw(OSError("refused")) if
                        os.path.abspath(one) == os.path.abspath(path) else real(one, *a_, **k))
    got = said()
    end = removal.destroy(url, "alpha-organisation", True, got, keys=keys, console_stopped=True, store_gone=True)
    monkeypatch.undo()
    assert end == removal.FAILED and os.path.exists(path), text(got)
    assert path in got.lines[-1] and "its row is not written destroyed" in got.lines[-1]
    with store.open_acts(url) as s:
        assert s._directory.customer_row(a)["state"] == store.DETACHED


# --- M-5: an engine being closed is counted until closed; one failed close leaves no other ------------------------------

@pytest.mark.parametrize("road", ["sweep", "not served", "eviction"])
def test_an_engine_being_closed_is_counted_until_its_close_returned_and_no_let_go_mark_is_written_meanwhile(url, road):
    """M-5 (S-3): an engine taken out to be closed - by the idle sweep, the row found not serving, the eviction - is
    counted with those taken out until its close has returned; a pass on another thread writes no let-go mark while
    it is closing, and writes it after."""
    with store.open(url) as s:
        a = tenant_of(s, "Alpha organisation")
        b = tenant_of(s, "Beta organisation")
        for t in (a, b):
            with s._lock:
                gone = s._open.pop(t, None)
            if gone is not None:
                gone.close()
        with s._calling(a):
            engine = s._store_of(a)
        real, entered, release = engine.close, threading.Event(), threading.Event()

        def held_close():
            entered.set()
            release.wait(30)
            real()
        engine.close = held_close
        assert s._directory.customer_detach(a, AT)
        if road == "eviction":
            s.open_most(1)
        act = {"sweep": lambda: s.sweep(FAR), "not served": lambda: s._not_serve(a, "unreadable"),
               "eviction": given(s, b)}[road]
        worker = threading.Thread(target=act)
        worker.start()
        try:
            assert entered.wait(30)
            assert a not in s._open and s.parked() == 1   # counted while its close has not returned
            s.removed_let_go(web.now())
            assert let_go(s, a) is None   # no mark while it is closing
        finally:
            release.set()
            worker.join(30)
        assert not worker.is_alive() and s.parked() == 0
        s.removed_let_go(web.now())
        assert let_go(s, a) is not None


@pytest.mark.parametrize("road", ["sweep", "pass", "stop"])
def test_one_close_that_fails_leaves_no_other_engine_unclosed_and_is_said_naming_no_customer(url, road, caplog):
    """M-5 (S-4): the first close in the list fails - every other engine is still closed; the failure is said in the
    journal naming no customer, and the engine is counted as not closed."""
    with store.open(url) as s:
        tenants = [tenant_of(s, n) for n in ("Alpha organisation", "Beta organisation", "Gamma organisation")]
        engines, reals, closed, first = [], {}, [], []
        for t in tenants:
            with s._calling(t):
                e = s._store_of(t)
            reals[id(e)] = e.close

            def close(e=e):
                if not first:
                    first.append(e)
                    raise RuntimeError("refused")
                closed.append(e)
                reals[id(e)]()
            e.close = close
            engines.append(e)
        if road == "pass":
            for t in tenants:
                assert s._directory.customer_detach(t, AT)
        caplog.set_level(logging.ERROR, logger="raqib2.server.store")
        try:
            {"sweep": lambda: s.sweep(FAR), "pass": lambda: s.removed_let_go(web.now()), "stop": s.close}[road]()
            assert len(first) == 1 and len(closed) == 2
            assert {id(e) for e in closed} == {id(e) for e in engines if e is not first[0]}
            assert s.unclosed() == 1 and s.parked() == 0
            lines = [r.getMessage() for r in caplog.records if r.name == "raqib2.server.store"]
            assert lines and all(t not in line for t in tenants for line in lines)
            assert "RuntimeError" in lines[0]
        finally:
            if first:
                reals[id(first[0])]()


# --- M-6: one engine for one call, before the table of customers not known ----------------------------------------------

def test_a_call_that_holds_an_engine_is_given_it_again_before_the_table_of_customers_not_known(url):
    """M-6 (Q-1): the call's engine taken out at a detach's pass; another call made the customer one not known; it is
    attached again and no pass since - the running call asking again is given its own engine, not the store of none."""
    with store.open(url) as s:
        a = tenant_of(s, "Alpha organisation")
        with s._calling(a):
            held = s._store_of(a)
            assert s._directory.customer_detach(a, AT)
            s.removed_let_go(web.now())
            assert s.parked() == 1
            assert in_thread(given(s, a)) is s._nobody and a in s._strangers   # another call: not known now
            assert s._directory.customer_attach(a)   # attached again; no pass since
            assert s._store_of(a) is held
        assert s.parked() == 0


# --- M-4: a policy judged for no customer whose row is not serving ------------------------------------------------------

@pytest.mark.parametrize("with_state", [False, True])
def test_a_policy_change_for_a_customer_detached_with_its_engine_held_is_refused_in_words_true_of_sqlite(
        tmp_path, monkeypatch, with_state):
    """M-4 (S-1): on SQLite, the engine held, the row detached and no pass yet - the change is refused in words that
    say the customer's store is not served now and name no database server; nothing is judged in any place."""
    homes = judged_nowhere(monkeypatch)
    doc = policy.switched(policy.empty(), "NET-TOOL", "off")
    state = None
    if with_state:
        state = tmp_path / "state"
        state.mkdir(mode=0o700)
    with store.open(fx.sqlite_url(tmp_path)) as s:
        a = tenant_of(s, "Alpha organisation")
        console = web.app(s, state=str(state) if state else None).console
        with s._calling(a):
            s._store_of(a)
            assert s._directory.customer_detach(a, AT)
            with pytest.raises(policy.Refused) as refused:
                console.judged(doc, a)
    said_ = " ".join(refused.value.args[0])
    assert homes == [] and "database server" not in said_
    assert words.POLICY_NOT_SERVED in refused.value.args[0]


# --- M-7: the whole bound read before every begin -----------------------------------------------------------------------

def test_the_whole_bound_is_read_before_every_begin_and_a_customer_not_begun_is_cut_never_begun():
    """M-7 (S-5): a clock that passes the whole bound between two begins - the next customer is CUT and never begun."""
    reads, begun, ticks = apart.Apart(), [], itertools.count()
    got = reads.each("page", ["t1", "t2", "t3", "t4"], lambda t: begun.append(t) or t, 30, at_once=4,
                     clock=lambda: next(ticks) * 0.3, whole=1.0)
    assert got["t3"] == (apart.CUT, None) and got["t4"] == (apart.CUT, None)
    assert "t3" not in begun and "t4" not in begun


# --- M-8: a failure after the unlink ends FAILED in words --------------------------------------------------------------

def test_a_failure_of_the_database_library_at_the_lock_s_close_after_the_unlink_ends_failed_naming_store_gone(
        tmp_path, keys, monkeypatch):
    """M-8 (S-6): the database library fails as the store's lock is closed, after its file was unlinked - the run ends
    FAILED in the product's words, which name --store-gone, never in a trace."""
    url = fx.sqlite_url(tmp_path)
    with store.open(url) as s:
        a = tenant_of(s, "Alpha organisation")
        path = store._url(fx.store_url(s, a)).database
    detached(url, keys)
    real, takes = store.store_locked, []

    def locked(where_, tenant):
        held = real(where_, tenant)
        takes.append(tenant)
        if len(takes) == 2:   # the removal's take
            connection = held._connection

            class Failing:
                def close(self):
                    connection.close()
                    raise store.SQLAlchemyError("the library failed")
            held._connection = Failing()
        return held
    monkeypatch.setattr(store, "store_locked", locked)
    got = said()
    end = removal.destroy(url, "alpha-organisation", True, got, keys=keys, console_stopped=True)
    monkeypatch.undo()
    assert end == removal.FAILED and not os.path.exists(path), text(got)
    assert "FAILED" in got.lines[-1] and "run it again with --store-gone" in got.lines[-1]
    with store.open_acts(url) as s:
        assert s._directory.customer_row(a)["state"] == store.DETACHED


# --- M-9: the journal names no customer --------------------------------------------------------------------------------

def test_the_line_on_a_judging_folder_left_gives_its_own_name_and_where_and_no_customer_s_identifier(
        url, tmp_path, monkeypatch, caplog):
    """M-9 (S-7): a judging folder not removed is said by its own name and by where it lies; no path, no customer."""
    homes = judged_nowhere(monkeypatch)
    monkeypatch.setattr(policy, "removed_folder", lambda home: "left")
    state = tmp_path / "state"
    state.mkdir(mode=0o700)
    caplog.set_level(logging.ERROR, logger="raqib2.server.web")
    with store.open(url) as s:
        a = tenant_of(s, "Alpha organisation")
        web.app(s, state=str(state)).console.judged(policy.switched(policy.empty(), "NET-TOOL", "off"), a)
    monkeypatch.undo()
    lines = [r.getMessage() for r in caplog.records if "a policy's judging could not be removed" in r.getMessage()]
    assert len(lines) == 1 and os.path.basename(homes[-1]) in lines[0]
    assert a not in lines[0] and os.sep not in lines[0]
    assert words.JUDGING_UNDER["customer" if s.kind == "sqlite" else "installation"] in lines[0]
    policy.removed_folder(homes[-1])


# --- M-10: the console empties its own judging folder at its start ------------------------------------------------------

def test_the_console_empties_its_judging_folder_at_its_start_follows_no_link_and_says_how_many(tmp_path, caplog):
    """M-10 (Q-14): the installation's judging folder at the console's start - each real folder of the judge's name
    removed, a link of that name never followed and left, anything else left and named; how many removed is said."""
    state = tmp_path / "state"
    state.mkdir(mode=0o700)
    judging = os.path.join(installation.closed(str(state), make=True), web.Console.JUDGING)
    os.mkdir(judging, 0o700)
    for name in ("raqib2-policy-one", "raqib2-policy-two"):
        os.makedirs(os.path.join(judging, name, ".raqib"))
        with open(os.path.join(judging, name, ".raqib", "rule.yaml"), "wb") as handle:
            handle.write(b"id: MY-TF\n")
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    (elsewhere / "kept.txt").write_bytes(b"kept")
    os.symlink(str(elsewhere), os.path.join(judging, "raqib2-policy-link"))
    with open(os.path.join(judging, "note.txt"), "wb") as handle:
        handle.write(b"not the product's")
    caplog.set_level(logging.INFO, logger="raqib2.server.web")
    with store.open(fx.sqlite_url(tmp_path)) as s:
        tenant_of(s, "Alpha organisation")
        web.app(s, state=str(state))
    assert sorted(os.listdir(judging)) == ["note.txt", "raqib2-policy-link"]
    assert (elsewhere / "kept.txt").read_bytes() == b"kept"
    said_ = [r.getMessage() for r in caplog.records if r.name == "raqib2.server.web"]
    assert words.LOG_JUDGING_EMPTIED % 2 in said_
    assert words.LOG_JUDGING_STRANGER % "note.txt" in said_
    assert words.LOG_JUDGING_STRANGER % "raqib2-policy-link" in said_


# --- M-2, M-11, M-14: README's words -------------------------------------------------------------------------------------

def test_readme_says_the_rulings_of_amendment_m():
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    with open(os.path.join(root, "README.md"), encoding="utf-8") as handle:
        flat = " ".join(handle.read().split())
    for words_ in ("the connection's share of a call is inferred by subtraction", "no run ends done with a file at the "
                   "store's path", "Name the host and the port in both addresses", "The three limits, plainly",
                   "cold with stores slow is NOT measured", "a report without its day's lines",
                   "steady ingest past 64 customers in any other order is NOT measured", "says in the journal how many "
                   "it removed, naming no customer", "never in a trace (M-8)", "counted as not closed"):
        assert words_ in flat, words_
    assert "ten or more" not in flat
