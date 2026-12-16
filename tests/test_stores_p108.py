"""ADR-0023 Amendment N (P10.8): an engine taken out is closed whatever fails after it, and the stop closes those closing
(N-1); a change of policy reads the customer's row once before anything is judged or written, on a database server too
(N-2); no let-go mark while this console counts an engine of that customer as not closed (N-3); the whole bound judged
on a clock read after the lock is held (N-9); M-1's words and reach - not read is not another's, a schema with no table,
never a link (N-6); the emptying only under a lock held without waiting, and its journal's lines each in its own words
(N-8, N-7); README's words (N-4, N-5). On SQLite and, where the test takes `url`, on each database
RAQIB2_TEST_DATABASES names. None skips on Linux."""

import logging
import os
import threading

import pytest

import server_fixtures as fx
from raqib2.server import apart, installation, policy, removal, store, web, words
from test_stores_p102 import tenant_of
from test_stores_p103 import said
from test_stores_p105 import AT, given, let_go, text
from test_stores_p107 import judged_nowhere

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


@pytest.fixture(params=fx.PARAMS, ids=fx.IDS)
def url(request, tmp_path):
    yield from fx.database(request.param, tmp_path)


@pytest.fixture
def keys(tmp_path_factory):
    folder = tmp_path_factory.mktemp("keys")
    os.chmod(str(folder), 0o700)
    return str(folder)


def held_engine(s, tenant):
    """The customer's engine, opened and kept in the table (a call that ended at once)."""
    engine = given(s, tenant)()
    assert engine is s._open.get(tenant)
    return engine


def spied(engine, closed, fails=False):
    """engine.close recorded in closed - raising where fails (its real close kept, returned for the test's own end)."""
    real = engine.close

    def close():
        closed.append(engine)
        if fails:
            raise RuntimeError("refused")
        real()
    engine.close = close
    return real


# --- N-1 (S-1): an engine taken out is closed though a later read of the directory fails; the stop closes those closing --

def test_an_engine_taken_out_at_a_pass_is_closed_though_a_later_read_of_the_directory_fails(url, monkeypatch):
    """N-1: the pass takes out the engine of a detached customer in its first batch; the directory's read of the next
    batch fails - that engine is closed all the same, and none stays counted as closing."""
    with store.open(url) as s:
        for name in ("Alpha organisation", "Beta organisation"):
            tenant_of(s, name)
        first = s._directory.customer_rows(limit=2)[0]["tenant"]
        engine = held_engine(s, first)
        closed = []
        spied(engine, closed)
        assert s._directory.customer_detach(first, AT)
        monkeypatch.setattr(store, "BATCH", 1)
        real, calls = s._directory.customer_rows, []

        def rows(after=None, limit=store.BATCH):
            calls.append(after)
            if len(calls) == 2:
                raise store.StoreError("the directory's read failed")
            return real(after=after, limit=limit)
        s._directory.customer_rows = rows
        with pytest.raises(store.StoreError):
            s.removed_let_go(web.now())
        assert len(calls) == 2 and closed == [engine]
        assert first not in s._open and s.parked() == 0 and s.unclosed() == 0


def test_the_stop_closes_an_engine_taken_out_and_counted_as_closing(url):
    """N-1: an engine taken out of the table and counted as closing, whose close has not come - the stop closes it."""
    with store.open(url) as s:
        a = tenant_of(s, "Alpha organisation")
        engine = held_engine(s, a)
        closed = []
        spied(engine, closed)
        with s._lock:
            s._to_close(a, [s._open.pop(a)])
        assert s.parked() == 1
        s.close()
        assert closed == [engine] and s.parked() == 0


# --- N-3 (Q-2): no let-go mark while an engine of the customer is counted as not closed -----------------------------------

def test_no_let_go_mark_is_written_for_a_customer_while_the_console_counts_its_engine_as_not_closed(url, caplog):
    """N-3: the close of a detached customer's engine fails - no let-go mark is written for it at that pass nor at the
    next (the others' marks are written); the journal names no customer; the act that waits for the mark says that the
    console is to be started again."""
    with store.open(url) as s:
        a = tenant_of(s, "Alpha organisation")
        b = tenant_of(s, "Beta organisation")
        failing, closed = held_engine(s, a), []
        real = spied(failing, closed, fails=True)
        held_engine(s, b)
        caplog.set_level(logging.ERROR, logger="raqib2.server.store")
        try:
            for t in (a, b):
                assert s._directory.customer_detach(t, AT)
            s.removed_let_go(web.now())
            s.removed_let_go(web.now())
            assert closed == [failing] and s.unclosed() == 1 and s.parked() == 0
            assert let_go(s, a) is None and let_go(s, b) is not None
            lines = [r.getMessage() for r in caplog.records if r.name == "raqib2.server.store"]
            assert lines and all(t not in line for t in (a, b) for line in lines)
        finally:
            real()
    assert store.UNCLOSED_SAID in removal.PASS_SAID
    got = said()   # the act's refusal at the machine (on a database server an act asks more first: SQLite's road here)
    if store.kind(url) == "sqlite":
        assert removal.destroy(url, "alpha-organisation", True, got) == removal.REFUSED
        assert store.UNCLOSED_SAID in text(got), text(got)


# --- N-2 (Q-1): a change of policy reads the customer's row once, on a database server too --------------------------------

def test_a_policy_change_for_a_customer_detached_with_its_engine_held_is_refused_on_both_kinds(
        url, tmp_path, monkeypatch):
    """N-2: the engine held, the row detached and no pass yet, a state given - the change is refused in M-4's words and
    nothing is judged in any place, on a database server too."""
    homes = judged_nowhere(monkeypatch)
    state = tmp_path / "state"
    state.mkdir(mode=0o700)
    with store.open(url) as s:
        a = tenant_of(s, "Alpha organisation")
        console = web.app(s, state=str(state)).console
        with s._calling(a):
            s._store_of(a)
            assert s._directory.customer_detach(a, AT)
            with pytest.raises(policy.Refused) as refused:
                console.judged(policy.switched(policy.empty(), "NET-TOOL", "off"), a)
    assert homes == [] and words.POLICY_NOT_SERVED in refused.value.args[0]
    assert "database server" not in " ".join(refused.value.args[0])


@pytest.mark.parametrize("judge", ["the engine's", "given"])
def test_a_policy_change_reads_the_customer_s_row_once_before_it_is_judged(url, tmp_path, monkeypatch, judge):
    """N-2: a change of policy for a customer served reads its row in the directory once, before the judging - whatever
    the kind of database, and whatever judge the console was given."""
    homes = judged_nowhere(monkeypatch)
    state = tmp_path / "state"
    state.mkdir(mode=0o700)
    with store.open(url) as s:
        a = tenant_of(s, "Alpha organisation")
        console = web.app(s, state=str(state)).console
        reads, real = [], s._directory.customer_row

        def row(tenant):
            reads.append((tenant, len(homes)))
            return real(tenant)
        s._directory.customer_row = row
        if judge == "given":
            console.judge = lambda doc: (homes.append(None), (doc, {"applied": [], "off": []}))[1]
        console.judged(policy.switched(policy.empty(), "NET-TOOL", "off"), a)
        s._directory.customer_row = real
    assert reads == [(a, 0)] and len(homes) == 1


# --- N-9 (Q-10): the whole bound judged on a clock read after the lock is held --------------------------------------------

class Slowed:
    """Apart's lock, whose taking moves the clock on by the time given - a wait for the lock, as another read held it."""

    def __init__(self, lock, now, by):
        self._lock, self._now, self._by = lock, now, by

    def acquire(self, *args, **kwargs):
        got = self._lock.acquire(*args, **kwargs)
        if self._by:
            self._now[0] += self._by
            self._by = 0
        return got

    def release(self):
        self._lock.release()

    def __enter__(self):
        self.acquire()
        return self

    def __exit__(self, *_exc):
        self.release()


def test_no_read_begins_after_the_whole_bound_fell_while_its_begin_waited_for_the_lock():
    """N-9: the whole bound falls while a begin waits for the lock - the customer is CUT and never begun."""
    reads, begun, now = apart.Apart(), [], [0.0]
    reads._lock = Slowed(reads._lock, now, 20.0)
    got = reads.each("page", ["t1"], lambda t: begun.append(t) or t, 5, clock=lambda: now[0], whole=10.0)
    assert got == {"t1": (apart.CUT, None)} and begun == []


def test_no_read_s_own_deadline_is_later_than_the_whole_bound_after_a_wait_for_the_lock():
    """N-9: eight of the bound's ten seconds pass while a begin waits for the lock - the read's own deadline is the two
    left, not its own five."""
    reads, left, now = apart.Apart(), [], [0.0]
    reads._lock = Slowed(reads._lock, now, 8.0)
    got = reads.each("page", ["t1"], lambda t: left.append(apart.remaining_ms()) or t, 5, clock=lambda: now[0],
                     whole=10.0)
    assert left and left[0] <= 2000, left
    assert got["t1"] == (apart.DONE, "t1")


# --- N-6 (S-6, Q-11): M-1's words and reach ------------------------------------------------------------------------------

def store_gone_with(tmp_path, keys, make):
    """A customer detached, its store's file replaced by make(path); destroy run with --store-gone. (end, got, path)."""
    url = fx.sqlite_url(tmp_path)
    with store.open(url) as s:
        a = tenant_of(s, "Alpha organisation")
        path = store._url(fx.store_url(s, a)).database
    removal.detach(url, "alpha-organisation", said(), keys=keys)
    os.remove(path)
    make(path)
    got = said()
    end = removal.destroy(url, "alpha-organisation", True, got, keys=keys, console_stopped=True, store_gone=True)
    with store.open_acts(url) as s:
        assert s._directory.customer_row(a)["state"] == store.DETACHED
    return end, got, path


def unreadable(path):
    with open(path, "wb") as handle:
        handle.write(b"a file the database library cannot read as a database\n" * 64)


def test_a_file_at_the_store_s_path_the_library_cannot_read_is_named_as_not_read_never_as_another_s(tmp_path, keys):
    """N-6: a file the database library cannot read - named as not read, with the kind of the failure; never said as
    written by another; not removed. At the act too (the second of M-1's two moments)."""
    end, got, path = store_gone_with(tmp_path, keys, unreadable)
    assert end != removal.DONE and os.path.exists(path) and path in text(got), text(got)
    assert "could not be read" in text(got) and "did not write" not in text(got), text(got)
    with pytest.raises(store.StoreError) as failed:
        removal._store_gone_main("sqlite:///" + path, "t" * 32, [])
    assert "could not be read" in str(failed.value) and "did not write" not in str(failed.value)
    assert os.path.exists(path)


def test_a_file_of_no_table_that_holds_a_view_is_never_removed(tmp_path, keys):
    """N-6 (Q-11): a file at the store's path with no table but another schema (a view) is not a file of no table: the
    run ends before its row and the file is left."""
    def viewed(path):   # through the library, as the fixtures make a database (no driver imported here)
        made = store._engine("sqlite:///" + path)
        try:
            with made.begin() as c:
                c.exec_driver_sql("CREATE VIEW kept AS SELECT 1 AS one")
        finally:
            made.dispose()
    end, got, path = store_gone_with(tmp_path, keys, viewed)
    assert end != removal.DONE and os.path.exists(path), text(got)
    assert removal.BARE_SAID not in text(got)
    made = store._engine("sqlite:///" + path)
    try:
        with made.connect() as c:
            assert c.exec_driver_sql("SELECT one FROM kept").fetchall() == [(1,)]
    finally:
        made.dispose()


@pytest.mark.parametrize("what", ["a link", "a folder"])
def test_what_lies_at_the_store_s_path_is_told_a_real_file_before_it_is_read_and_a_link_is_never_followed(
        tmp_path, keys, monkeypatch, what):
    """N-6 (Q-11): a link or a folder at the store's path - refused before anything is begun, named; the database
    library never reads at that path (a link never followed)."""
    target = tmp_path / "elsewhere.db"
    open(str(target), "wb").close()
    real, read = store.customer_holds, []
    monkeypatch.setattr(store, "customer_holds", lambda where, tenant: read.append(where) or real(where, tenant))
    end, got, path = store_gone_with(tmp_path, keys, lambda path: os.symlink(str(target), path) if what == "a link"
                                     else os.mkdir(path))
    assert end == removal.REFUSED and path in text(got), text(got)
    assert not any(store._url(where).database == path for where in read)
    assert os.path.lexists(path) and target.exists()


# --- N-8, N-7 (Q-9, S-7): the emptying only under a lock held without waiting; its lines in their own words -------------

def judging_with_one(tmp_path):
    state = tmp_path / "state"
    state.mkdir(mode=0o700)
    judging = os.path.join(installation.closed(str(state), make=True), web.Console.JUDGING)
    os.mkdir(judging, 0o700)
    os.mkdir(os.path.join(judging, "raqib2-policy-in-hand"), 0o700)
    return str(state), judging


def journal(caplog):
    return [r.getMessage() for r in caplog.records if r.name == "raqib2.server.web"]


def test_the_emptying_holds_the_judging_folder_by_a_lock_kept_while_the_console_runs(tmp_path, caplog):
    """N-8: the lock is free - the folder is emptied, and the lock is kept: another cannot take it while this runs."""
    import fcntl
    state, judging = judging_with_one(tmp_path)
    caplog.set_level(logging.INFO, logger="raqib2.server.web")
    with store.open(fx.sqlite_url(tmp_path)) as s:
        console = web.app(s, state=state).console
        assert os.listdir(judging) == [] and words.LOG_JUDGING_EMPTIED % 1 in journal(caplog)
        other = os.open(judging, os.O_RDONLY)
        try:
            with pytest.raises(BlockingIOError):
                fcntl.flock(other, fcntl.LOCK_EX | fcntl.LOCK_NB)
        finally:
            os.close(other)
        assert console is not None


def test_the_emptying_removes_nothing_where_another_console_holds_the_judging_folder(tmp_path, caplog):
    """N-8: another holds the folder's lock - nothing is emptied (its work in hand is left), and the journal says so."""
    import fcntl
    state, judging = judging_with_one(tmp_path)
    other = os.open(judging, os.O_RDONLY)
    fcntl.flock(other, fcntl.LOCK_EX | fcntl.LOCK_NB)
    caplog.set_level(logging.INFO, logger="raqib2.server.web")
    try:
        with store.open(fx.sqlite_url(tmp_path)) as s:
            web.app(s, state=state)
    finally:
        os.close(other)
    assert os.listdir(judging) == ["raqib2-policy-in-hand"]
    lines = journal(caplog)
    assert words.LOG_JUDGING_HELD in lines and not any("emptied" in line for line in lines)


def test_the_emptying_removes_nothing_where_the_system_gives_no_such_lock(tmp_path, caplog, monkeypatch):
    """N-8: no lock of that kind on the system - nothing is emptied, and that is said."""
    state, judging = judging_with_one(tmp_path)
    monkeypatch.setattr(web, "fcntl", None)
    caplog.set_level(logging.INFO, logger="raqib2.server.web")
    with store.open(fx.sqlite_url(tmp_path)) as s:
        web.app(s, state=state)
    assert os.listdir(judging) == ["raqib2-policy-in-hand"]
    assert words.LOG_JUDGING_UNLOCKED in journal(caplog)


def test_the_journal_says_a_folder_that_could_not_be_listed_in_its_own_words(tmp_path, caplog, monkeypatch):
    """N-7: the folder could not be listed - said in those words, never as not the service's alone."""
    state, judging = judging_with_one(tmp_path)
    real = os.listdir
    monkeypatch.setattr(os, "listdir", lambda path=".": (_ for _ in ()).throw(PermissionError("refused")) if
                        os.path.abspath(path) == os.path.abspath(judging) else real(path))
    caplog.set_level(logging.INFO, logger="raqib2.server.web")
    with store.open(fx.sqlite_url(tmp_path)) as s:
        web.app(s, state=state)
    monkeypatch.undo()
    lines = journal(caplog)
    assert words.LOG_JUDGING_UNLISTED % "PermissionError" in lines, lines
    assert not any("not the service's alone" in line for line in lines)
    assert os.listdir(judging) == ["raqib2-policy-in-hand"]


def test_the_journal_says_a_judging_folder_open_to_others_as_not_the_service_s_alone(tmp_path, caplog):
    """N-7: the folder open to others - said as not the service's alone, never as not listed; nothing removed."""
    state, judging = judging_with_one(tmp_path)
    os.chmod(judging, 0o755)
    caplog.set_level(logging.INFO, logger="raqib2.server.web")
    with store.open(fx.sqlite_url(tmp_path)) as s:
        web.app(s, state=state)
    lines = journal(caplog)
    assert words.LOG_JUDGING_UNJUDGED in lines and not any("could not be listed" in line for line in lines)
    assert os.listdir(judging) == ["raqib2-policy-in-hand"]


# --- N-4, N-5: README's words ------------------------------------------------------------------------------------------

def test_readme_says_the_rulings_of_amendment_n():
    with open(os.path.join(ROOT, "README.md"), encoding="utf-8") as handle:
        text_ = handle.read()
    flat = " ".join(text_.split())
    for words_ in ("the line stands in that customer's own record for a reading whose counts the operator was not shown",
                   "the next report of that day finds it and writes no second",
                   "five of fifty read with ten or twenty slow and four with fifty",
                   "report through the console's own page is NOT measured",
                   "tests/measure_report.py was not run again", "no customer's console was read by it",
                   "the console is to be started again", "a lock taken without waiting"):
        assert words_ in flat, words_
    assert "is undone as a late one's is" not in flat
    assert "cut at five of fifty then" not in flat
