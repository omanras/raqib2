"""ADR-0023 Amendment K (P10.5): no engine closed under a running call, on any road (K-2); nothing written into a
store not serving (K-5); destroy under --store-gone with a side file, and its three words (K-6, K-4); the same server
told by one host and one port in the address alone (K-3); the bound on the whole page and report, and where a policy
is judged (K-8 q-1, q-2); the tests the packet names (K-10: T-1 to T-8). On SQLite and on each database
RAQIB2_TEST_DATABASES names. None skips."""

import ast
import os
import threading

import pytest
from cryptography.fernet import Fernet

import server_fixtures as fx
from raqib2.server import apart, copy, policy, removal, report, store, web, words
from test_server_web import clock  # noqa: F401 - the console's clock, replaced (a fixture)
from test_stores_p102 import tenant_of
from test_stores_p103 import said
from test_stores_p103b import installation_lines, keyed, own_lines, quiet

AT = "2026-12-16T10:00:00.000Z"
ENDS = "2026-12-17T10:00:00.000Z"
FAR = "2026-12-30T10:00:00.000Z"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENTRY = ("op-one@provider", "made")


@pytest.fixture(params=fx.PARAMS, ids=fx.IDS)
def url(request, tmp_path):
    yield from fx.database(request.param, tmp_path)


@pytest.fixture
def keys(tmp_path_factory):
    folder = tmp_path_factory.mktemp("keys")
    os.chmod(str(folder), 0o700)
    return str(folder)


def watched(engine, closed):
    """engine's close recorded in closed (then done as it is)."""
    real = engine.close
    engine.close = lambda: closed.append(engine) or real()
    return engine


def let_go(s, tenant):
    return store.let_go_at(s._directory.customer_row(tenant)["why"])


def text(got):
    return "\n".join(got.lines)


def in_thread(fn):
    """fn run in a thread of its own (another call), its value or its exception returned."""
    box = []

    def run():
        try:
            box.append(fn())
        except Exception as exc:   # returned, judged by the test
            box.append(exc)
    t = threading.Thread(target=run)
    t.start()
    t.join(30)
    assert not t.is_alive()
    return box[0]


def given(s, tenant):
    """A new call's engine of the customer, given in a call that ends at once (the nobody store where none)."""
    def one():
        with s._calling(tenant):
            return s._store_of(tenant)
    return one


# --- K-2 (must): no engine closed under a running call, on any road (T-1) ---------------------------------------------

def test_an_engine_taken_out_at_the_detach_s_pass_is_given_to_no_call_and_closed_at_its_call_s_end(url):
    """K-2, T-1: the pass takes it out while a call runs on it - not closed under that call, given to no other call
    (neither while detached nor once attached again), counted and said apart (parked), closed at the call's end; the
    let-go mark is written only after it is closed."""
    with store.open(url) as s:
        a = tenant_of(s, "Alpha organisation")
        closed = []
        with s._calling(a):
            held = watched(s._store_of(a), closed)
            assert s._directory.customer_detach(a, AT)
            s.removed_let_go(web.now())
            assert a not in s._open and s.parked() == 1 and s.opened() == 0 and closed == []
            assert let_go(s, a) is None   # nothing let go while it is held
            assert in_thread(given(s, a)) is s._nobody   # a new call is given nothing of it
            assert held.tenant(a) is not None   # the running call still reads on its engine
            assert s._directory.customer_attach(a)
            s.removed_let_go(web.now())
            other = in_thread(given(s, a))   # attached again: a new call opens an engine of its own
            assert other is not held and other is s._open[a] and closed == [] and s.parked() == 1
            assert s._store_of(a) is held   # the running call keeps its own (the row serving), one engine a call
        assert closed == [held] and s.parked() == 0   # closed at its call's end
        assert s._directory.customer_detach(a, AT)
        with s._calling(a):
            s._store_of(a)
            s.removed_let_go(web.now())
            assert let_go(s, a) is None
        s.removed_let_go(web.now())
        assert let_go(s, a) is not None and s.parked() == 0 and a not in s._open


def test_a_pass_closes_an_engine_taken_out_with_no_call_left_whatever_the_row_says_attached_again_too(url):
    """K-2, T-1: an engine taken out and with no call left on it is closed by the next pass - the detach's or the
    timer's sweep - though its customer is attached again; the console's stop closes those still held."""
    with store.open(url) as s:
        a = tenant_of(s, "Alpha organisation")
        for pass_ in ("removed_let_go", "sweep"):
            closed = []
            with s._calling(a):
                engine = watched(s._store_of(a), closed)
            with s._lock:   # taken out by a pass and left with no call (as a fault between would leave it)
                assert s._open.pop(a) is engine
                s._parked.setdefault(a, []).append(engine)
            assert s.parked() == 1
            assert s._directory.customer_detach(a, AT) and s._directory.customer_attach(a)   # attached again
            getattr(s, pass_)(web.now())
            assert closed == [engine] and s.parked() == 0
        closed = []
        with s._calling(a):
            engine = watched(s._store_of(a), closed)
            s._not_serve(a, "unreadable")
            assert closed == [] and s.parked() == 1
            s.close()   # the console's stop
            assert closed == [engine]


@pytest.mark.parametrize("road", ["not served", "idle sweep"])
def test_the_road_of_not_served_and_the_idle_sweep_take_out_and_never_close_under_a_running_call(url, road):
    """K-2 (S-2): the row found not serving and the idle sweep - each takes the engine out while a call runs on it,
    gives it to no new call, and it is closed at that call's end."""
    with store.open(url) as s:
        a = tenant_of(s, "Alpha organisation")
        closed = []
        with s._calling(a):
            held = watched(s._store_of(a), closed)
            if road == "not served":
                s._not_serve(a, "unreadable")
                assert isinstance(in_thread(given(s, a)), store.NotServed)
            else:
                assert s.sweep(FAR) == 0   # unused long enough, but a call runs on it: none closed
                assert in_thread(given(s, a)) is not held
            assert a not in s._open or s._open[a] is not held
            assert closed == [] and s.parked() == 1
            assert held.tenant(a) is not None
        assert closed == [held] and s.parked() == 0


def test_the_eviction_takes_the_least_used_with_no_call_and_where_each_has_one_the_least_used_waits(url):
    """K-2 (S-2): past the table's bound, the least used engine with no call running is closed; where every one has a
    call, the least used is taken out, given to no new call, and closed at its last call's end."""
    with store.open(url) as s:
        a, b, c = (tenant_of(s, n) for n in ("Alpha organisation", "Beta organisation", "Gamma organisation"))
        for t in (a, b, c):
            with s._lock:
                gone = s._open.pop(t, None)
            if gone is not None:
                gone.close()
        s.open_most(2)
        closed = []
        with s._calling(a):
            ea = watched(s._store_of(a), closed)   # a runs, the least used
            eb = watched(in_thread(given(s, b)), closed)   # b used after, no call on it
            ec = in_thread(given(s, c))   # c: the least used with no call is b's, closed; a's kept
            assert closed == [eb] and set(s._open) == {a, c} and s._open[a] is ea and s.parked() == 0
            with s._calling(c):
                watched(s._store_of(c), closed)
                with s._calling(b):   # every one has a call: the least used (a's) taken out, not closed
                    eb2 = watched(s._store_of(b), closed)
                    assert closed == [eb] and a not in s._open and s.parked() == 1
                    assert in_thread(given(s, a)) is not ea   # given to no new call
                    assert s._store_of(a) is ea or a in s._open   # a's own running call keeps its engine
                assert eb2 in closed or b in s._open
            assert ec is not None
        assert ea in closed and s.parked() == 0


# --- K-5: nothing written into a store not serving, the row judged before an act's first write (T-3) -------------------

def test_an_act_on_a_detached_customer_whose_engine_is_held_writes_nothing_in_its_store(url):
    """K-5 (S-7, T-3): detached at the machine and no pass since - the console still holds its engine - a code, each
    private setting, a first administrator's code and an owed line write nothing in its record: each is refused
    before its first write, or waits."""
    with store.open(url) as s:
        b = store.new_tenant_id()
        s.customer_add(b, "Beta organisation", None, AT, store.digest_of("code-b"), ENDS)
        with s._calling(b):
            s._store_of(b)
        assert b in s._open   # its engine held, as the page's read left it
        before = own_lines(s, b)
        assert s._directory.customer_detach(b, AT)   # no pass since
        for act in (lambda: s.customer_code_make(b, store.digest_of("code-2"), AT, ENDS, ENTRY),
                    lambda: s.output_private_set(b, True, AT, ENTRY), lambda: s.sso_private_set(b, True, AT, ENTRY)):
            with pytest.raises(store.Removed):
                act()
        with pytest.raises(store.StoreError, match="no first run is open"):
            s.first_run_take(store.digest_of("code-b"), "beta-admin", fx.KDF, fx.SALT, fx.SECRET, AT,
                             ("beta-admin", words.RECORD_FIRST_RUN), tenant=b)
        s.owe(b, "op-one@provider", "a line owed", AT)
        assert s.owed_write() == 0   # it waits, owed
        assert b in s._open   # still held: the refusals came from the row alone
        assert own_lines(s, b) == before
        assert s._directory.customer_row(b)["state"] == store.DETACHED


# --- K-10 (T-4): every road reaches the store inside this thread's own count -------------------------------------------

def test_the_roads_not_exercised_before_each_take_the_store_inside_this_thread_s_own_count(tmp_path, monkeypatch):
    """T-4: the copy's (copy_put, copied), a making removed (_made_removed), the second try (_tried_again), a line paid
    (_pay) and the owed lines (_owed_one), an operator's entry and a code made - each gives or keeps a customer's store
    only where this thread counts a call on it (not any thread's)."""
    url = fx.sqlite_url(tmp_path)
    seen = []
    real_of, real_kept, real_dropped = store.Stores._store_of, store.Stores._kept, store.Stores._made_dropped

    def judged(road, tenant, self):
        seen.append((road, bool(self._mine().get(tenant))))

    monkeypatch.setattr(store.Stores, "_store_of", lambda self, t: judged("given", t, self) or real_of(self, t))
    monkeypatch.setattr(store.Stores, "_kept", lambda self, t, s_: judged("kept", t, self) or real_kept(self, t, s_))
    monkeypatch.setattr(store.Stores, "_made_dropped", lambda self, row: judged("dropped", row["tenant"], self) or
                        real_dropped(self, row))

    def road(fn):
        seen.clear()
        fn()
        assert seen and all(counted for _road, counted in seen), seen

    with store.open(url) as s:
        a = tenant_of(s, "Alpha organisation")
        road(lambda: s.customer_code_make(a, store.digest_of("code-2"), AT, ENDS, ENTRY))   # customer_code_make
        road(lambda: s.customer_code_withdraw(a, AT, ENTRY))   # _pay
        s.owe(a, "op-one@provider", "a line owed", AT)
        road(lambda: s.owed_write())   # _owed_one
        with s._lock:
            s._unreachable[a] = 0
        road(lambda: s.recheck())   # _tried_again
        monkeypatch.setattr(store.Directory, "confirmed", lambda self, digest, operator: True)
        monkeypatch.setattr(store.Directory, "operator_entries", lambda self, operator: [])
        monkeypatch.setattr(store.Directory, "bound_to", lambda self, digest: None)
        monkeypatch.setattr(store.Directory, "bind", lambda self, *args: True)
        road(lambda: s.operator_enter_one("ab" * 32, "op-one", a, "auditor", None, AT, "op-one@provider", "entered",
                                          ("left",)))   # operator_enter_one
        e = tenant_of(s, "Echo organisation")
        where = fx.store_url(s, e)
        with s._lock:
            held = s._open.pop(e)
        held.close()
        s._directory.customer_state(e, store.BEING_MADE)
        os.unlink(store._url(where).database)   # its making did not end: its store not whole
        road(lambda: s.customer_add(store.new_tenant_id(), "Echo organisation", None, AT, store.digest_of("code-e"),
                                    ENDS))   # _made_removed, then the adding
        assert ("dropped", True) in seen
    target = fx.sqlite_url(tmp_path, "copy.db")
    seen.clear()
    code = copy.copy(url, target, say=lambda line: None)   # copy_put and copied
    assert code == 0 and seen and all(counted for _road, counted in seen), seen


# --- K-3 (T-5): the same server told by one host and one port in the address alone ------------------------------------

@pytest.mark.parametrize("given_,told", [
    ("postgresql+psycopg://db.example:5432/one", ("db.example", 5432)),
    ("postgresql+psycopg://DB.example:5432/one", ("db.example", 5432)),
    ("postgresql+psycopg://db.example/one", None),   # no port in the address
    ("postgresql+psycopg:///one", None),   # no host at all
    ("postgresql+psycopg:///one?service=stores", None),   # a service's name
    ("postgresql+psycopg://db.example:5432/one?hostaddr=192.0.2.10", None),   # an address of a host apart
    ("postgresql+psycopg:///one?host=db.example&port=5432", None),   # in its query
    ("postgresql+psycopg:///one?host=db1.example&host=db2.example", None),   # a list of hosts
    ("postgresql+psycopg:///one?host=/run/postgresql", None)])   # a socket's folder
def test_a_server_is_told_only_by_one_host_and_one_port_named_in_the_address_itself(given_, told):
    assert store._server(store._url(given_)) == told


def test_a_database_on_a_server_that_cannot_be_told_is_never_read_as_not_there_and_destroy_stays_refused(url, keys,
                                                                                                        monkeypatch):
    """K-3 (S-3, T-5): another port, another host, no host, a service's name - the server cannot be told, so the
    database is never read as not there, and destroy stays refused under --store-gone too."""
    with store.open(url) as s:
        a = tenant_of(s, "Alpha organisation")
        where = fx.store_url(s, a)
        mine = store._url(s._url)
        if s.kind != "postgresql":
            assert s.database_absent(where) is None
            return
        assert mine.host and mine.port, "the tests' directory names one host and one port"
        name = store._url(where).database
        bare = "%s:///%s" % (mine.drivername, name)   # no host at all (URL.set keeps a host)
        others = [mine.set(port=mine.port + 1, database=name).render_as_string(hide_password=False),
                  mine.set(host="db.example", database=name).render_as_string(hide_password=False),
                  bare, bare + "?service=stores", bare + "?host=%s&port=%d" % (mine.host, mine.port)]
        for other in others:
            assert s.database_absent(other) is None, other
        assert s.database_absent(mine.set(database="raqib2t_none_there").render_as_string(
            hide_password=False)) is True   # the same server, by its own address: told
    detached(url, keys)
    elsewhere = mine.set(port=mine.port + 1, database=name).render_as_string(hide_password=False)
    monkeypatch.setattr(store.Stores, "where", lambda self, row: elsewhere)
    monkeypatch.setattr(store, "sessions_on", lambda where_: (_ for _ in ()).throw(store.Unreachable("not reached")))
    for gone in (False, True):
        got = said()
        assert removal.destroy(url, "alpha-organisation", True, got, keys=keys, console_stopped=True,
                               store_gone=gone) == removal.REFUSED
        assert "cannot be used" in got.lines[-1] and "nothing was removed" in got.lines[-1]
    monkeypatch.undo()
    with store.open_acts(url) as s:
        assert s._directory.customer_row(a)["state"] == store.DETACHED


def detached(url, keys, suffix="alpha-organisation"):
    assert removal.detach(url, suffix, said(), keys=keys) == removal.DONE


# --- K-10 (T-6): no statement by hand from any module of the product but the store's five -------------------------------

DRIVER = {"exec_driver_sql", "cursor", "connection", "dbapi_connection", "driver_connection", "executescript",
          "executemany", "_by_hand", "BY_HAND"}   # SQLAlchemy's text() and its kin come by its import alone, judged too
FILE_CURSOR = ("raqib2/notice.py", "cursor")   # the watch's place in a file it reads (self.cursor), no database's


def test_no_module_of_the_product_but_the_store_reaches_the_driver_or_writes_a_statement_by_hand():
    """K-10 (T-6): the store's rule on statements by hand read in every module of the product, not the store alone -
    an engine the store hands out reaches the driver from nowhere else; the one name of a file's place is said."""
    found = []
    for base, folders, names in os.walk(os.path.join(ROOT, "raqib2")):
        folders[:] = [f for f in folders if f != "__pycache__"]
        for name in names:
            if not name.endswith(".py"):
                continue
            path = os.path.join(base, name)
            relative = os.path.relpath(path, ROOT).replace(os.sep, "/")
            if relative == "raqib2/server/store.py":
                continue
            with open(path, "rb") as handle:
                tree = ast.parse(handle.read())
            for node in ast.walk(tree):
                if isinstance(node, ast.Attribute) and node.attr in DRIVER:
                    if (relative, node.attr) == FILE_CURSOR and isinstance(node.value, ast.Name) and \
                            node.value.id == "self":
                        continue
                    found.append((relative, node.lineno, node.attr))
                if isinstance(node, ast.Name) and node.id in {"_by_hand", "BY_HAND", "exec_driver_sql"}:
                    found.append((relative, node.lineno, node.id))
                if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and \
                        node.func.attr == "execute" and node.args and \
                        isinstance(node.args[0], (ast.Constant, ast.JoinedStr, ast.BinOp)):
                    found.append((relative, node.lineno, "execute by hand"))
                if isinstance(node, (ast.Import, ast.ImportFrom)):
                    names_ = [alias.name for alias in node.names] + [getattr(node, "module", None) or ""]
                    if any(n.partition(".")[0] in ("sqlalchemy", "psycopg", "psycopg2", "sqlite3") for n in names_):
                        found.append((relative, node.lineno, "a database library imported"))
    assert found == []


# --- K-4, K-6 (T-7, T-8): destroy's words and a side file under --store-gone ------------------------------------------

def _keyed_setup(url, keys, identifier=True):
    with store.open(url) as s:
        a = tenant_of(s, "Alpha organisation")
        if identifier:
            keyed(s, a, keys, Fernet.generate_key())
        else:   # a key's file in the folder, and no identifier of it in the directory
            path = os.path.join(keys, a + web.KEY_SUFFIX)
            with open(path, "wb") as handle:
                handle.write(b"x" * 44)
            os.chmod(path, 0o600)
        where = fx.store_url(s, a)
        kept = s.customer_key(a)
    detached(url, keys)
    quiet(url, where)
    return a, kept, where


@pytest.mark.parametrize("identifier", [True, False])
def test_a_run_that_fails_after_its_row_names_no_identifier_none_and_says_the_database_to_drop(url, keys, monkeypatch,
                                                                                               identifier):
    """K-4 (S-4, S-5; T-7): its key's file not deleted after the row - named by its identifier where the directory keeps
    one, and where it keeps none the words say so and name no identifier; on a database server the terminal says the
    database is to be dropped at the machine."""
    a, kept, where = _keyed_setup(url, keys, identifier)
    assert (kept is not None) is identifier
    real_unlink = os.unlink
    monkeypatch.setattr(os, "unlink", lambda one, *a_, **k: (_ for _ in ()).throw(OSError("refused")) if one.endswith(
        web.KEY_SUFFIX) else real_unlink(one, *a_, **k))
    got = said()
    assert removal.destroy(url, "alpha-organisation", True, got, keys=keys, console_stopped=True,
                           key_lost=False) == removal.FAILED, text(got)
    monkeypatch.undo()
    said_ = text(got)
    assert "identifier None" not in said_ and "after its row was written destroyed" in said_
    if identifier:
        assert "its key's file, of the identifier %s" % kept in said_
    else:
        assert "the directory keeps no identifier of it" in said_ and a + web.KEY_SUFFIX in said_
    with store.open_acts(url) as s:
        assert "identifier None" not in installation_lines(s)[-1]
    if store.kind(where) != "sqlite":
        assert "its database, %s, is to be dropped at the machine" % store.named(where) in got.lines[-1]
    else:
        assert "to be dropped" not in said_


def _side_left(tmp_path, keys, monkeypatch):
    """A first run that unlinked its store's file and could not unlink its -shm: failed before its row."""
    url = fx.sqlite_url(tmp_path)
    with store.open(url) as s:
        a = tenant_of(s, "Alpha organisation")
        where = fx.store_url(s, a)
    detached(url, keys)
    path = store._url(where).database
    with open(path + "-shm", "wb"):
        pass
    real_unlink = os.unlink
    monkeypatch.setattr(os, "unlink", lambda one, *a_, **k: (_ for _ in ()).throw(OSError("refused")) if
                        one == path + "-shm" else real_unlink(one, *a_, **k))
    assert removal.destroy(url, "alpha-organisation", True, said(), keys=keys, console_stopped=True) == removal.FAILED
    assert not os.path.exists(path) and os.path.exists(path + "-shm")
    return url, a, path


def test_under_store_gone_a_side_file_found_is_removed_as_the_store_s_own_and_the_run_ends_0_with_none_left(
        tmp_path, keys, monkeypatch):
    """K-6 (Q-1, T-8): the second run, under --store-gone, removes the side file the first left - said at its own
    removal, with the words on deleted blocks - and ends 0 with no file of the store on disk."""
    url, a, path = _side_left(tmp_path, keys, monkeypatch)
    monkeypatch.undo()
    got = said()
    assert removal.destroy(url, "alpha-organisation", True, got, keys=keys, console_stopped=True,
                           store_gone=True) == removal.DONE, text(got)
    assert not os.path.exists(path + "-shm") and not os.path.exists(path)
    assert "its store's side file %s" % (store.STORE_FILE + "-shm") in text(got) and removal.DELETED in text(got)
    with store.open_acts(url) as s:
        assert s._directory.customer_row(a)["state"] == store.DESTROYED


def test_under_store_gone_a_side_file_that_cannot_be_removed_fails_the_run_before_its_row_and_is_named(
        tmp_path, keys, monkeypatch):
    """K-6 (Q-1, T-8): no row is written destroyed while a file of the store is known to remain - under --store-gone
    too: the run fails before its row, names the file, and says to run it again with --store-gone."""
    url, a, path = _side_left(tmp_path, keys, monkeypatch)
    got = said()
    assert removal.destroy(url, "alpha-organisation", True, got, keys=keys, console_stopped=True,
                           store_gone=True) == removal.FAILED, text(got)
    monkeypatch.undo()
    assert os.path.exists(path + "-shm")
    assert store.STORE_FILE + "-shm" in got.lines[-1] and "its row is not written destroyed" in got.lines[-1]
    assert "run it again with --store-gone" in got.lines[-1]
    with store.open_acts(url) as s:
        assert s._directory.customer_row(a)["state"] == store.DETACHED


def test_the_main_file_is_known_as_removed_at_its_unlink_whatever_fails_after_it(tmp_path, keys, monkeypatch):
    """K-4 (S-6): the lock's close fails after the store's file was unlinked - the run still says to run it again with
    --store-gone, never without it."""
    url = fx.sqlite_url(tmp_path)
    with store.open(url) as s:
        a = tenant_of(s, "Alpha organisation")
        where = fx.store_url(s, a)
    detached(url, keys)
    real, takes = store.store_locked, []

    def locked(where_, tenant):
        held = real(where_, tenant)
        takes.append(tenant)
        if len(takes) == 2:   # the removal's take: its close fails after the unlink
            real_close = held.close

            def failing():
                real_close()
                raise store.StoreError("the lock's close failed")
            held.close = failing
        return held
    monkeypatch.setattr(store, "store_locked", locked)
    got = said()
    assert removal.destroy(url, "alpha-organisation", True, got, keys=keys, console_stopped=True) == removal.FAILED
    monkeypatch.undo()
    assert not os.path.exists(store._url(where).database)
    assert "removed by this run: its store's file" in got.lines[-1]
    assert "run it again with --store-gone" in got.lines[-1]


# --- K-8 q-1: the bound on the whole page and on the provider's report ------------------------------------------------

def test_the_whole_bound_cuts_every_read_not_begun_and_every_read_not_ended_and_says_each_never_left_out(monkeypatch):
    """K-8 q-1: none begun once the whole bound fell (CUT), none waited for past it (CUT_BEGUN, its own deadline
    shortened to it), a read whose own deadline fell first still LATE - every tenant given in the answer. ADR-0023 S-1:
    on the test's own clock, moved by each read as it begins; none of them ends before the answer is given. T-1: each
    is waited for still a second before its bound - the first's own, six; the second's, three left of the whole ten."""
    clock_ = fx.own_clock(monkeypatch)
    reads, release, begun = apart.Apart(), fx.Gate(), []

    def held(tenant):
        begun.append(tenant)
        bound, late = {"t1": (6, []), "t2": (3, ["t1"])}[tenant]
        fx.past(clock_, bound, lambda: reads.running_late() == late)
        return release.wait() and tenant
    try:
        got = reads.each("page", ["t1", "t2", "t3", "t4"], held, 6, at_once=1, whole=10)
        assert got == {"t1": (apart.LATE, None), "t2": (apart.CUT_BEGUN, None), "t3": (apart.CUT, None),
                       "t4": (apart.CUT, None)}
        assert begun == ["t1", "t2"] and clock_.at == 11 and clock_.kept == [6, 3]
        assert reads.running_late() == ["t1", "t2"]   # answered while both ran: neither was waited for
        assert reads.each("page", ["t5"], lambda t: t, 1, whole=1.0) == {"t5": (apart.DONE, "t5")}
    finally:
        release.set()


def test_the_master_page_and_the_report_give_the_whole_bound_and_say_each_customer_it_cut_in_its_row(
        url, clock, capsys, monkeypatch):
    from test_server_provider import provider_installation
    from test_server_web import escaped
    got = provider_installation(url, clock, capsys)
    # ADR-0023 S-1: of the test's own clock, moved past the whole bound by the read it cuts; that read ends at its gate
    monkeypatch.setattr(apart, "WHOLE_SECONDS", 60)
    monkeypatch.setattr(apart, "PAGE_SECONDS", 120), monkeypatch.setattr(apart, "REPORT_SECONDS", 120)
    reads = fx.own_clock(monkeypatch)
    s, op = got["store"], got["op"]
    try:
        alpha = s.tenant_named("Alpha organisation")
        gate, came = fx.held_at(monkeypatch, "alarms", alpha, lambda: fx.past(   # T-1: waited for until that bound,
            reads, 60, lambda: apart.SHARED.running_late("page") == []))          # and its read not past it
        page = op.get("/provider")
        assert page.status_code == 200 and came and not fx.ended_of(apart.SHARED, "page", alpha) and reads.kept == [60]
        assert escaped(words.customer_cut(60, True)) in page.text
        gate.set()
        own = apart.Apart()
        gate, came = fx.held_at(monkeypatch, "report_measure", alpha, lambda: fx.past(
            reads, 60, lambda: own.running_late("report") == []))
        now = store.millis("2026-12-16T12:00:00.000Z")
        span = report.span_of("period", "2026-12-15", "2026-12-16", "UTC", 0, now)
        made = report.provider_made(s, span, now, "op-one", AT, reads=own)
        rows = made["tables"][0]["rows"]
        assert came and not fx.ended_of(own, "report", alpha) and reads.kept == [60, 60]
        assert alpha not in made["read"] and words.customer_cut(60, True, "report") in [r[-1] for r in rows]
        gate.set()
    finally:
        s.close()


# --- K-8 q-2: where a policy is judged ----------------------------------------------------------------------------------

def test_a_policy_is_judged_under_the_customer_s_own_store_or_the_installation_s_private_folder_never_the_temporary(
        url, tmp_path, monkeypatch):
    """K-8 q-2: the act's folder made in the folder of the customer's own store where that store is a file; on a
    database server in the state's closed folder (0700), and refused in words where the console has no state - never
    in the system's temporary folder; removed after."""
    temp = tmp_path / "temporary"
    temp.mkdir()
    monkeypatch.setenv("TMPDIR", str(temp))
    import tempfile
    monkeypatch.setattr(tempfile, "tempdir", None)
    homes = []

    def run(self, doc, home):
        homes.append(home)
        assert os.path.isdir(home)
        return doc, {"applied": [], "off": []}
    monkeypatch.setattr(policy.Judge, "run", run)
    doc = policy.switched(policy.empty(), "NET-TOOL", "off")
    with store.open(url) as s:
        a = tenant_of(s, "Alpha organisation")
        console = web.app(s).console
        if s.kind == "sqlite":
            console.judged(doc, a)
            assert os.path.dirname(homes[-1]) == os.path.dirname(store._url(fx.store_url(s, a)).database)
        else:
            with pytest.raises(policy.Refused) as refused:
                console.judged(doc, a)
            assert words.POLICY_NO_PLACE in refused.value.args[0] and homes == []
            state = tmp_path / "state"
            state.mkdir(mode=0o700)
            console = web.app(s, state=str(state)).console
            console.judged(doc, a)
            folder = os.path.dirname(homes[-1])
            assert folder.startswith(str(state) + os.sep) and os.stat(folder).st_mode & 0o077 == 0
        assert not os.path.exists(homes[-1]) and os.listdir(str(temp)) == []


# --- K-3, K-5, K-7, K-8: README's words ----------------------------------------------------------------------------------

def test_readme_says_the_rulings_of_amendment_k():
    with open(os.path.join(ROOT, "README.md"), encoding="utf-8") as handle:
        flat = " ".join(handle.read().split())
    for words_ in ("never closed under a call that runs on it", "closed at the end of the last call running on it",
                   "counted apart", "one host and one port named in the address itself",
                   "`--store-gone` is not for such an installation", "judges the row before its first write",
                   "whether or not the console holds its engine", "BY_HAND is the whole list of statements given by hand",
                   "a setting and not a statement", "the bound of ten seconds on the whole page",
                   "which customers are read first when it cuts is not ruled", "in a folder under the customer's own store",
                   "never in the system's temporary folder", "enforced by nothing"):
        assert words_ in flat, words_
