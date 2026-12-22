"""ADR-0023 Amendment O (P11.2): the leavings of the review of P10.8. The lock taken at the first judging that finds
or makes the installation's judging folder, and what it finds said in the journal once for the life of the console
(O-1); a destroy without --store-gone never follows a link at the store's path (O-2); the wider reading of "empty" on
the roads of an opening and an attach, by a view and, on a database server, by a sequence (O-3); an engine opened and
not kept closed through the one counting road (O-4); N-9 on the branch production takes (O-5); README's and the
paper's words (O-6). On SQLite and, where the test takes `url`, on each database RAQIB2_TEST_DATABASES names. The lock
on a folder is held by these tests on the rig's Linux alone: NOT measured on a machine of an installation."""

import logging
import os
import time

import pytest

import server_fixtures as fx
from raqib2.server import apart, installation, removal, store, web, words
from test_stores_p102 import tenant_of
from test_stores_p103 import said
from test_stores_p105 import AT, given, let_go, text
from test_stores_p108 import spied

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


@pytest.fixture(params=fx.PARAMS, ids=fx.IDS)
def url(request, tmp_path):
    yield from fx.database(request.param, tmp_path)


@pytest.fixture
def keys(tmp_path_factory):
    folder = tmp_path_factory.mktemp("keys")
    os.chmod(str(folder), 0o700)
    return str(folder)


def journal(caplog, name="raqib2.server.web"):
    return [r.getMessage() for r in caplog.records if r.name == name]


# --- O-1 (S-3, q-1, T-7): the lock at the first judging, and what it finds said once ------------------------------------

def judging_state(tmp_path, made=True):
    state = tmp_path / "state"
    state.mkdir(mode=0o700)
    judging = os.path.join(installation.closed(str(state), make=True), web.Console.JUDGING)
    if made:
        os.mkdir(judging, 0o700)
    return str(state), judging


def not_held(why, kind=None):
    reason = words.JUDGING_NOT_HELD[why] % kind if kind is not None else words.JUDGING_NOT_HELD[why]
    return words.LOG_JUDGING_NOT_HELD % reason


def test_the_first_judging_that_makes_the_folder_holds_it_by_its_lock_and_says_nothing(tmp_path, caplog):
    """O-1 (q-1, ruled in): no folder at the start - the first judging on a database server's road makes it and holds
    it by the lock, kept: another cannot take it; nothing is said."""
    import fcntl
    state, judging = judging_state(tmp_path, made=False)
    caplog.set_level(logging.INFO, logger="raqib2.server.web")
    with store.open(fx.sqlite_url(tmp_path)) as s:
        a = tenant_of(s, "Alpha organisation")
        console = web.app(s, state=state).console
        assert console.judging_lock is None
        assert console.judging_place(a, None) == judging and console.judging_lock is not None
        other = os.open(judging, os.O_RDONLY)
        try:
            with pytest.raises(BlockingIOError):
                fcntl.flock(other, fcntl.LOCK_EX | fcntl.LOCK_NB)
        finally:
            os.close(other)
    assert not any(line.startswith(not_held("held")[:40]) for line in journal(caplog))


def test_a_judging_folder_another_console_holds_is_said_once_and_every_judging_goes_on(tmp_path, caplog):
    """O-1: another holds the folder's lock - three judgings each go on in it; the journal says so once."""
    import fcntl
    state, judging = judging_state(tmp_path)
    other = os.open(judging, os.O_RDONLY)
    fcntl.flock(other, fcntl.LOCK_EX | fcntl.LOCK_NB)
    caplog.set_level(logging.INFO, logger="raqib2.server.web")
    try:
        with store.open(fx.sqlite_url(tmp_path)) as s:
            a = tenant_of(s, "Alpha organisation")
            console = web.app(s, state=state).console
            for _ in range(3):
                assert console.judging_place(a, None) == judging
            assert console.judging_lock is None
    finally:
        os.close(other)
    assert journal(caplog).count(not_held("held")) == 1, journal(caplog)


def test_a_system_that_gives_no_such_lock_is_said_once_at_the_judgings(tmp_path, caplog, monkeypatch):
    state, judging = judging_state(tmp_path)
    monkeypatch.setattr(web, "fcntl", None)
    caplog.set_level(logging.INFO, logger="raqib2.server.web")
    with store.open(fx.sqlite_url(tmp_path)) as s:
        a = tenant_of(s, "Alpha organisation")
        console = web.app(s, state=state).console
        for _ in range(3):
            assert console.judging_place(a, None) == judging
    assert journal(caplog).count(not_held("unlocked")) == 1, journal(caplog)


def test_a_judging_folder_that_could_not_be_opened_for_its_lock_is_said_once(tmp_path, caplog, monkeypatch):
    state, judging = judging_state(tmp_path)
    real = os.open

    def opening(path, flags, *args, **kwargs):
        if os.path.abspath(path) == os.path.abspath(judging) and flags & getattr(os, "O_DIRECTORY", 0):
            raise PermissionError("refused")
        return real(path, flags, *args, **kwargs)
    monkeypatch.setattr(os, "open", opening)
    caplog.set_level(logging.INFO, logger="raqib2.server.web")
    with store.open(fx.sqlite_url(tmp_path)) as s:
        a = tenant_of(s, "Alpha organisation")
        console = web.app(s, state=state).console
        for _ in range(3):
            assert console.judging_place(a, None) == judging
    monkeypatch.undo()
    assert journal(caplog).count(not_held("unopened", "PermissionError")) == 1, journal(caplog)


# --- O-2 (S-4, q-7): a destroy without --store-gone never follows a link ------------------------------------------------

def detached_store(tmp_path, keys):
    url = fx.sqlite_url(tmp_path)
    with store.open(url) as s:
        a = tenant_of(s, "Alpha organisation")
        path = store._url(fx.store_url(s, a)).database
    assert removal.detach(url, "alpha-organisation", said(), keys=keys) == removal.DONE
    return url, a, path


@pytest.mark.parametrize("what", ["a link", "a folder"])
def test_a_destroy_without_store_gone_refuses_a_link_or_a_folder_at_the_store_s_path_and_never_follows_it(
        tmp_path, keys, monkeypatch, what):
    """O-2: the customer's store moved to a file of the test's own folder and a link to it put at its path (or a
    folder in its place) - the destroy is refused before anything is begun, the path named; nothing reads at that path,
    the link and the file it names are left, and nothing is said as removed."""
    url, a, path = detached_store(tmp_path, keys)
    elsewhere = str(tmp_path / "elsewhere.db")
    os.rename(path, elsewhere)
    if what == "a link":
        os.symlink(elsewhere, path)
    else:
        os.mkdir(path)
    read = []
    for name in ("customer_holds", "store_locked"):
        real = getattr(store, name)
        monkeypatch.setattr(store, name, lambda where, tenant, real=real: read.append(where) or real(where, tenant))
    got = said()
    end = removal.destroy(url, "alpha-organisation", True, got, keys=keys, console_stopped=True)
    assert end == removal.REFUSED and path in text(got), text(got)
    assert "not a real file" in text(got) and removal.STORE_FILE_SAID not in text(got)
    assert not any(store._url(where).database == path for where in read)
    assert os.path.lexists(path) and os.path.exists(elsewhere)
    with store.open_acts(url) as s:
        assert s._directory.customer_row(a)["state"] == store.DETACHED


def test_the_store_s_file_is_said_removed_only_where_a_real_file_was_unlinked(tmp_path, monkeypatch):
    """O-2: at the removal itself (the second look), a link found at the store's path is not unlinked and never said
    as its store's file removed: the run fails there, nothing removed."""
    folder = tmp_path / "customer"
    folder.mkdir()
    target = tmp_path / "elsewhere.db"
    open(str(target), "wb").close()
    main = folder / store.STORE_FILE
    os.symlink(str(target), str(main))

    class Held:
        def close(self):
            return None
    monkeypatch.setattr(store, "store_locked", lambda where, tenant: Held())
    removed, left = [], []
    with pytest.raises(store.StoreError):
        removal._store_file_removed("sqlite:///" + str(main), "t" * 32, removed, left)
    assert removed == [] and os.path.islink(str(main)) and target.exists()


# --- O-3 (S-5, q-5, T-8): a view, and on a server a sequence, in a database of no table is another's -------------------

def objects_of(url_):
    return ["view"] + (["sequence"] if store.kind(url_) == "postgresql" else [])


def put(url_, what):
    """A view or a sequence put in the default schema of the database at url_ (the test's own database alone)."""
    engine = store._engine(url_)
    try:
        with engine.begin() as c:
            c.exec_driver_sql("CREATE VIEW kept AS SELECT 1 AS one" if what == "view" else
                              "CREATE SEQUENCE kept_sequence")
    finally:
        engine.dispose()


def emptied_with(s, tenant, what):
    """The customer's own store emptied of the store's tables, and what put in its place."""
    own = fx.store_url(s, tenant)
    fx.drop(own)
    put(own, what)
    return own


def test_an_installation_s_opening_refuses_a_database_of_no_table_that_holds_a_view_or_a_sequence(url, tmp_path):
    """O-3: the installation's opening of a database that holds no table but a view (on a server, or a sequence) - refused
    as another's, nothing made."""
    for n, what in enumerate(objects_of(url)):
        made = (fx.sqlite_url(tmp_path, "other-%d.db" % n) if store.kind(url) == "sqlite" else
                store.TESTS_MADE("t" * 32, "other-%d" % n))
        put(made, what)
        with pytest.raises(store.StoreError) as refused:
            store.open(made)
        assert "another's schema" in str(refused.value), what
        assert fx.held_tables(made) == []


def test_a_customer_s_opening_refuses_its_store_emptied_that_holds_a_view_or_a_sequence(url):
    """O-3: a customer's database that holds no table but a view (on a server, or a sequence) - not served, as a store
    that cannot be read, never as missing; nothing in it removed."""
    with store.open(url) as s:
        held = {what: tenant_of(s, "Organisation %d" % n) for n, what in enumerate(objects_of(url))}
        urls = {}
    with store.open_acts(url) as s:
        for what, tenant in held.items():
            urls[what] = emptied_with(s, tenant, what)
    with store.open(url) as s:
        for what, tenant in held.items():
            assert s.not_served().get(tenant) == "unreadable", (what, s.not_served())
    for what, own in urls.items():
        engine = store._engine(own)
        try:
            seen = store.inspect(engine)
            assert (seen.get_view_names() if what == "view" else seen.get_sequence_names()) != [], what
        finally:
            engine.dispose()


def test_an_attach_refuses_a_store_emptied_that_holds_a_view_or_a_sequence(url, keys):
    """O-3: the attach of a customer whose database holds no table but a view (on a server, or a sequence) - refused,
    said as another's schema; its row stays detached."""
    with store.open(url) as s:
        held = {what: tenant_of(s, "Organisation %d" % n) for n, what in enumerate(objects_of(url))}
        suffixes = {what: s.customer(tenant)["suffix"] for what, tenant in held.items()}
    for what in held:
        assert removal.detach(url, suffixes[what], said(), keys=keys) == removal.DONE
    with store.open_acts(url) as s:
        for what, tenant in held.items():
            emptied_with(s, tenant, what)
    for what, tenant in held.items():
        got = said()
        assert removal.attach(url, suffixes[what], got, keys=keys) == removal.REFUSED, text(got)
        assert "another's schema" in text(got), text(got)
        with store.open_acts(url) as s:
            assert s._directory.customer_row(tenant)["state"] == store.DETACHED


def test_a_customer_s_store_is_never_made_beside_a_view_or_a_sequence_of_the_database_given(url, tmp_path, monkeypatch):
    """O-3, the careful side of "every road" (P11.2 q-5): the making of a customer's store reads "empty" as the other
    roads read it - a database given that holds a view (on a server, or a sequence) of the default schema is refused,
    nothing written; on a server the customer added then is not served, and that is said."""
    for n, what in enumerate(objects_of(url)):
        given_ = (fx.sqlite_url(tmp_path, "given-%d.db" % n) if store.kind(url) == "sqlite" else
                  store.TESTS_MADE("t" * 32, "given-%d" % n))
        put(given_, what)
        with pytest.raises(store.StoreError) as refused:
            store._customer_made(given_, "a" * 32, "Given organisation", "given", AT, store.MADE_MARK)
        assert "not empty" in str(refused.value), what
        assert fx.held_tables(given_) == [], what
    if store.kind(url) != "postgresql":
        return
    real = store.TESTS_MADE

    def made_with(tenant, suffix):
        made = real(tenant, suffix)
        put(made, "sequence")
        return made
    monkeypatch.setattr(store, "TESTS_MADE", made_with)
    with store.open(url) as s:
        tenant = store.new_tenant_id()
        with pytest.raises(store.StoreError):
            s.tenant_add(tenant, "Sequenced organisation", AT)
    monkeypatch.setattr(store, "TESTS_MADE", real)
    with store.open(url) as s:
        assert tenant in s.not_served(), s.not_served()


# --- O-4 (Q-21): an engine opened and not kept closed through the one counting road ------------------------------------

def test_a_store_opened_and_found_detached_whose_close_fails_is_counted_and_holds_back_its_let_go_mark(
        url, caplog, monkeypatch):
    """O-4: a customer detached while its store was opened (the store still serving read: H-3) - its close fails;
    said in the journal naming no customer, counted as not closed, and no let-go mark is written for it."""
    with store.open(url) as s:
        a = tenant_of(s, "Alpha organisation")
        b = tenant_of(s, "Beta organisation")
        with s._lock:
            gone = s._out(a, s._open.pop(a, None))
        s._close_each(gone)
        real_open, failing, closed = store._customer_open, [], []

        def opened(where, tenant, *args, **kwargs):
            engine = real_open(where, tenant, *args, **kwargs)
            if tenant == a and not failing:
                failing.append((engine, spied(engine, closed, fails=True)))
                assert s._directory.customer_detach(a, AT)
            return engine
        monkeypatch.setattr(store, "_customer_open", opened)
        caplog.set_level(logging.ERROR, logger="raqib2.server.store")
        try:
            assert given(s, a)() is s._nobody_store()   # answered as one named by none, as built
            assert closed == [failing[0][0]] and s.unclosed() == 1 and s.parked() == 0
            lines = journal(caplog, "raqib2.server.store")
            assert store.LOG_UNCLOSED % "RuntimeError" in lines and not any(a in line for line in lines)
            assert s._directory.customer_detach(b, AT)
            s.removed_let_go(web.now())
            assert let_go(s, a) is None and let_go(s, b) is not None
        finally:
            for _engine, real in failing:
                real()


def test_a_store_not_kept_outside_the_count_is_closed_through_the_counting_road(url, caplog):
    """O-4: the refusal of a keeping outside the count (I-1) closes the store it was given through the counting road:
    a close that fails is counted against its customer, and the refusal goes on."""
    with store.open(url) as s:
        a = tenant_of(s, "Alpha organisation")
        own = store._customer_open(fx.store_url(s, a), a)
        closed = []
        real = spied(own, closed, fails=True)
        caplog.set_level(logging.ERROR, logger="raqib2.server.store")
        try:
            with pytest.raises(store.Uncounted):
                s._kept(a, own)
            assert closed == [own] and s.unclosed() == 1 and s._unclosed_of.get(a) == 1
            assert store.LOG_UNCLOSED % "RuntimeError" in journal(caplog, "raqib2.server.store")
        finally:
            real()


# --- O-5 (T-6): N-9 on the branch production takes ---------------------------------------------------------------------

class Sleeping:
    """Apart's lock, at whose first taking the seconds given pass - on the real clock, or by passing - a wait for the
    lock, as another read held it."""

    def __init__(self, lock, seconds, passing=time.sleep):
        self._lock, self._seconds, self._passing = lock, seconds, passing

    def acquire(self, *args, **kwargs):
        got = self._lock.acquire(*args, **kwargs)
        if self._seconds:
            self._passing(self._seconds)
            self._seconds = 0
        return got

    def release(self):
        self._lock.release()

    def __enter__(self):
        self.acquire()
        return self

    def __exit__(self, *_exc):
        self.release()


def test_on_the_thread_s_own_clock_no_read_begins_after_the_whole_bound_fell_while_its_begin_waited():
    """O-5: no clock given (time.monotonic, as production) - the whole bound falls while a begin waits for the lock:
    CUT, never begun."""
    reads, begun = apart.Apart(), []
    reads._lock = Sleeping(reads._lock, 0.5)
    got = reads.each("page", ["t1"], lambda t: begun.append(t) or t, 5, whole=0.2)
    assert got == {"t1": (apart.CUT, None)} and begun == []


def test_on_the_thread_s_own_clock_no_read_s_deadline_is_later_than_the_whole_bound(monkeypatch):
    """O-5: no clock given - a second of the bound's second and a half passes while a begin waits for the lock: the
    read's own deadline is what is left of the bound (half a second), not its own five. P-5: on the branch production
    takes (the clock each() takes is the one the read's thread reads), that clock the test's own, moved by the wait
    alone - so that what is left is told exactly, and a thread slow to start is not a read past its bound."""
    clock = fx.own_clock(monkeypatch)
    reads, left = apart.Apart(), []
    reads._lock = Sleeping(reads._lock, 1.0, passing=clock.moved)
    got = reads.each("page", ["t1"], lambda t: left.append(apart.remaining_ms()) or t, 5, whole=1.5)
    assert left == [500] and clock() == 1.0, left
    assert got == {"t1": (apart.DONE, "t1")}
    assert reads.running_late() == [] and reads._running == set()   # nothing of it runs on


# --- O-3, O-6: README's and the paper's words ---------------------------------------------------------------------------

def test_readme_and_the_paper_say_the_rulings_of_amendment_o():
    with open(os.path.join(ROOT, "README.md"), encoding="utf-8") as handle:
        readme = " ".join(handle.read().split())
    for said_ in ("made empty, from a template that puts nothing in the default schema",
                  "a real extension's objects are NOT measured",
                  "held by tests on the rig's Linux alone and NOT measured on any machine of an installation, on "
                  "macOS or on a network file system",
                  "once for the life of the console",
                  "the paper's read of the directory beside a call",
                  "a change of policy with its read is NOT measured as a judging",
                  "wrote or found a day's line"):
        assert said_ in readme, said_
    assert "beside a judging of half a second" not in readme
    assert "the lock on a folder is NOT measured on macOS" not in readme
    with open(os.path.join(ROOT, "docs", "measurements", "2026-12-15-stores.md"), encoding="utf-8") as handle:
        paper = " ".join(handle.read().split())
    assert "the read of the directory beside a call" in paper
