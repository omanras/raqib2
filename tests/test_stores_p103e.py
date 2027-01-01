"""ADR-0023 Amendment I (P10.3e): the shoulds of P10.3d's review - the count of running calls kept where the console
gives a customer's store (I-1); destroy's order and words (I-2); the page's answer in the race and a store not kept
closed (I-3); the row read again before the removal (I-4); a database not there against a server not reached, the
refusal's words and the five statements by hand (I-5); README (I-6); the tests the packet names (I-7). On SQLite and
on each database RAQIB2_TEST_DATABASES names. None skips."""

import ast
import os

import pytest
from cryptography.fernet import Fernet

import server_fixtures as fx
from raqib2.server import store, web, words, removal
from test_server_web import clock  # noqa: F401 - the console's clock, replaced (a fixture)
from test_stores_p102 import tenant_of
from test_stores_p103 import said
from test_stores_p103b import installation_lines, keyed, own_lines, quiet

AT = "2026-12-15T10:00:00.000Z"
ENDS = "2026-12-16T10:00:00.000Z"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


@pytest.fixture(params=fx.PARAMS, ids=fx.IDS)
def url(request, tmp_path):
    yield from fx.database(request.param, tmp_path)


@pytest.fixture
def keys(tmp_path_factory):
    folder = tmp_path_factory.mktemp("keys")
    os.chmod(str(folder), 0o700)
    return str(folder)


def detached(url, keys, suffix="alpha-organisation"):
    assert removal.detach(url, suffix, said(), keys=keys) == removal.DONE


def text(got):
    return "\n".join(got.lines)


def let_go(s, tenant):
    return store.let_go_at(s._directory.customer_row(tenant)["why"])


def dropped(s, tenant):
    """The console's engine of the customer let go, as an idle sweep lets it go: the next call opens it anew."""
    with s._lock:
        held = s._open.pop(tenant, None)
    if held is not None:
        held.close()


def marks_only_where_none_runs(s, monkeypatch, seen=None):
    """I-1: every let-go mark the directory is asked to write, judged at its write - no engine of that customer kept in
    the console and no call on its store running in it."""
    real = store.Directory.customer_let_go

    def judged(directory, tenant, why, at):
        with s._lock:
            assert tenant not in s._open and not s._running.get(tenant), "the mark written while its store is held"
        if seen is not None:
            seen.append(tenant)
        return real(directory, tenant, why, at)
    monkeypatch.setattr(store.Directory, "customer_let_go", judged)


# --- I-1 (must): the count kept where the console gives a customer's store --------------------------------------------

def test_every_road_that_gives_or_keeps_a_customer_s_store_does_it_inside_the_count(url, monkeypatch):
    """I-1: the opening's walk, its finishing of a making, the adding of a customer (and over a making that did not
    end), the first administrator's making and the timer's second look - each gives or keeps a customer's store only
    while the calls on it are counted. A road outside the count fails here."""
    with store.open(url) as s:
        a = tenant_of(s, "Alpha organisation")
        c = tenant_of(s, "Gamma organisation")
        e = tenant_of(s, "Echo organisation")
        s._directory.customer_state(c, store.BEING_MADE)   # half made: the walk finishes it
    outside = []
    real_store_of, real_kept, real_open = store.Stores._store_of, store.Stores._kept, store._customer_open

    def store_of(self, tenant):
        if not self.running(tenant):
            outside.append(("given", tenant))
        return real_store_of(self, tenant)

    def kept(self, tenant, s_):
        if not self.running(tenant):
            outside.append(("kept", tenant))
        return real_kept(self, tenant, s_)
    monkeypatch.setattr(store.Stores, "_store_of", store_of)
    monkeypatch.setattr(store.Stores, "_kept", kept)
    with store.open(url) as s:   # the walk: each served store looked at once, the half made one finished
        assert s._directory.customer_row(c)["state"] == store.SERVING
        opened = []

        def opening(where, tenant, *args, **kw):
            if not s.running(tenant):
                outside.append(("opened", tenant))
            opened.append(tenant)
            return real_open(where, tenant, *args, **kw)
        monkeypatch.setattr(store, "_customer_open", opening)
        f = store.new_tenant_id()
        s.customer_add(f, "Foxtrot organisation", None, AT, store.digest_of("code-f"), ENDS)   # the adding keeps it
        s._directory.customer_state(e, store.BEING_MADE)
        # ADR-0028 C-4: given the address its row kept; C-6: three minutes after it was begun
        where = fx.store_url(s, e) if store.kind(url) != "sqlite" else None
        dropped(s, e)
        assert s.customer_add(store.new_tenant_id(), "Echo organisation", None, AT.replace("T10:00", "T10:03"),
                              store.digest_of("code-e"), ENDS, where=where) == "echo-organisation"
        assert s.tenant_named("Echo organisation") == e   # over a making that did not end: finished, kept
        dropped(s, f)
        made = s.first_run_take(store.digest_of("code-f"), "fox-admin", fx.KDF, fx.SALT, fx.SECRET, AT,
                                ("fox-admin", words.RECORD_FIRST_RUN), tenant=f)
        assert made["tenant"] == f and f in opened
        s._not_serve(a, "unreadable")   # the timer's second look opens it again and keeps it
        assert s.recheck() == [a] and a in s._open
        assert s.tenant(a) is not None   # a routed call
    assert outside == []


def test_the_let_go_mark_waits_for_a_first_administrator_s_making_and_a_late_second_look_across_a_pass(url,
                                                                                                    monkeypatch):
    """I-1 (S-1, the packet's missing tests): a pass that falls while the first administrator is made on a held store,
    or while the timer's second look opens a store, writes no mark; a later pass writes it, its engine let go."""
    with store.open(url) as s:
        written = []
        marks_only_where_none_runs(s, monkeypatch, written)
        f = store.new_tenant_id()
        s.customer_add(f, "Foxtrot organisation", None, AT, store.digest_of("code-f"), ENDS)
        real_add = store.Store.account_add
        during = []

        def adding(own, tenant, *args, **kw):   # the detach and the console's pass fall while the account is made
            if tenant == f and not during:
                assert s._directory.customer_detach(f, AT)
                s.removed_let_go(web.now())
                during.append(let_go(s, f))
            return real_add(own, tenant, *args, **kw)
        monkeypatch.setattr(store.Store, "account_add", adding)
        s.first_run_take(store.digest_of("code-f"), "fox-admin", fx.KDF, fx.SALT, fx.SECRET, AT,
                         ("fox-admin", words.RECORD_FIRST_RUN), tenant=f)
        assert during == [None]   # no mark while its call ran
        s.removed_let_go(web.now())
        assert let_go(s, f) is not None and f not in s._open   # at a later pass, its engine let go
        g = tenant_of(s, "Golf organisation")
        s._not_serve(g, "unreadable")
        real_open, late = store._customer_open, []

        def opening(where, tenant, *args, **kw):   # the second look runs late, across the detach and a pass
            got = real_open(where, tenant, *args, **kw)
            if tenant == g and not late:
                assert s._directory.customer_detach(g, AT)
                s.removed_let_go(web.now())
                late.append(let_go(s, g))
            return got
        monkeypatch.setattr(store, "_customer_open", opening)
        assert s.recheck() == []
        assert late == [None] and g not in s._open
        s.removed_let_go(web.now())
        assert let_go(s, g) is not None
        assert written == [f, g]


def test_a_store_taken_outside_the_count_is_a_fault_of_the_code_and_refused(tmp_path):
    """I-1: the console's giving of a customer's store itself refuses a taking that is not counted in this thread."""
    url = fx.sqlite_url(tmp_path)
    with store.open(url) as s:
        a = tenant_of(s, "Alpha organisation")
        with pytest.raises(store.Uncounted):
            s._store_of(a)
        with s._calling(a):
            assert s._store_of(a) is s._open[a]
        with s._calling("b" * 32):   # counted for another customer: still outside its own count
            with pytest.raises(store.Uncounted):
                s._store_of(a)
        assert s.running(a) == 0


# --- I-3 (S-6, S-7): a store opened and not kept is closed; the page's answer in the race ----------------------------

def test_a_store_opened_and_not_kept_is_closed_where_the_directory_s_second_read_fails(url, monkeypatch):
    with store.open(url) as s:
        a = tenant_of(s, "Alpha organisation")
        dropped(s, a)
        real_open, real_row, real_state = store._customer_open, store.Directory.customer_row, \
            store.Directory.customer_state
        closed, reads = [], []

        def opening(where, tenant, *args, **kw):
            got = real_open(where, tenant, *args, **kw)
            real_close = got.close
            got.close = lambda: closed.append(tenant) or real_close()
            return got

        def row(directory, tenant):
            reads.append(tenant)
            if tenant == a and len(reads) == 2:   # the second read, after its store was opened
                raise store.StoreError("the directory failed")
            return real_row(directory, tenant)
        monkeypatch.setattr(store, "_customer_open", opening)
        monkeypatch.setattr(store.Directory, "customer_row", row)
        with pytest.raises(store.StoreError):
            s.tenant(a)
        assert closed == [a] and a not in s._open
        monkeypatch.setattr(store.Directory, "customer_row", real_row)

        def state(directory, tenant, value, why=None):
            if tenant == a and value == store.SERVING:
                raise store.StoreError("the directory failed")
            return real_state(directory, tenant, value, why)
        monkeypatch.setattr(store.Directory, "customer_state", state)
        s._not_serve(a, "unreadable")
        closed.clear()
        with pytest.raises(store.StoreError):
            s._looked_again(a)
        assert closed == [a] and a not in s._open


def test_the_store_s_writes_of_the_page_answer_by_the_row_where_no_engine_is_held_in_the_race(url, monkeypatch):
    """I-3 (S-6): a customer detached between the page's read and the act, its engine let go by a pass - a code and
    each private setting are refused as Removed, not as a code taken nor as a fault."""
    with store.open(url) as s:
        b = store.new_tenant_id()
        s.customer_add(b, "Beta organisation", None, AT, store.digest_of("code-b"), ENDS)
        real_judged = store.Stores._judged_serving
        calls = {"code": lambda: s.customer_code_make(b, store.digest_of("code-2"), AT, ENDS, ("op-one@provider", "m")),
                 "private": lambda: s.output_private_set(b, True, AT, ("op-one@provider", "private")),
                 "sso_private": lambda: s.sso_private_set(b, True, AT, ("op-one@provider", "private"))}
        for name, call in calls.items():
            assert s._directory.customer_attach(b) or s._directory.customer_row(b)["state"] == store.SERVING
            s.removed_let_go(web.now())   # K-10 (T-2): a pass after the attach - no longer one named by none
            with s._calling(b):
                s._store_of(b)   # its engine held, as the page's read left it
            assert b in s._open, name   # T-2: held in every case, not the store of no customer
            fired = []

            def judged(self, tenant):   # the detach and the pass fall just after the row was first judged
                real_judged(self, tenant)
                if not fired:
                    fired.append(tenant)
                    assert self._directory.customer_detach(tenant, AT)
                    self.removed_let_go(web.now())
            if name == "code":   # judged by its store alone: the detach and the pass fall before it
                assert s._directory.customer_detach(b, AT)
                s.removed_let_go(web.now())
            else:
                monkeypatch.setattr(store.Stores, "_judged_serving", judged)
            assert b not in s._open or name != "code"
            with pytest.raises(store.Removed):
                call()
            monkeypatch.setattr(store.Stores, "_judged_serving", real_judged)
            assert b not in s._open and (fired or name == "code")


# --- I-2 (S-2 to S-5, Q-9): destroy's order and words -----------------------------------------------------------------

def _destroy_setup(url, keys, factor=None):
    factor = factor or Fernet.generate_key()
    with store.open(url) as s:
        a = tenant_of(s, "Alpha organisation")
        kept = keyed(s, a, keys, factor)   # its key the installation's one key; the counts' key in the folder too
        web.app(s, factor_key=factor, keys=keys)
        where = fx.store_url(s, a)
    detached(url, keys)
    quiet(url, where)
    return a, kept, where


def test_destroy_removes_its_store_then_its_row_then_its_key_then_its_counts(url, keys, monkeypatch):
    a, kept, where = _destroy_setup(url, keys)
    order = []
    real_unlink, real_dropped = os.unlink, store.customer_dropped
    real_row, real_counts = store.Stores.destroyed, store.Stores.attempts_forgotten

    def unlinking(one, *args, **kw):
        if one.endswith(store.STORE_FILE):
            order.append("store")
        elif one.endswith(web.KEY_SUFFIX):
            order.append("key")
        return real_unlink(one, *args, **kw)
    monkeypatch.setattr(os, "unlink", unlinking)
    monkeypatch.setattr(store, "customer_dropped", lambda *a_, **k: order.append("store") or real_dropped(*a_, **k))
    monkeypatch.setattr(store.Stores, "destroyed", lambda self, *a_: order.append("row") or real_row(self, *a_))
    monkeypatch.setattr(store.Stores, "attempts_forgotten", lambda self, *a_: order.append("counts") or real_counts(
        self, *a_))
    assert removal.destroy(url, "alpha-organisation", True, said(), keys=keys, console_stopped=True) == removal.DONE
    assert order == ["store", "row", "key", "counts"]


def test_a_destroy_that_fails_at_its_row_keeps_its_key_and_its_second_run_with_store_gone_ends_it(url, keys,
                                                                                                 monkeypatch):
    """I-2 (S-2 a, Q-9): the installation's one key - the run that removed the store and failed at its row says to
    run again with --store-gone, its key's file still in the folder; that run is tied by it and ends the act."""
    a, kept, where = _destroy_setup(url, keys)

    def refused_row(self, tenant, at):
        raise store.StoreError("the directory refused")
    monkeypatch.setattr(store.Stores, "destroyed", refused_row)
    got = said()
    assert removal.destroy(url, "alpha-organisation", True, got, keys=keys, console_stopped=True) == removal.FAILED
    monkeypatch.undo()
    assert "run it again with --store-gone" in got.lines[-1]
    assert os.path.exists(os.path.join(keys, a + web.KEY_SUFFIX))   # its key kept for that run
    with store.open_acts(url) as s:
        assert "its key" not in installation_lines(s)[-1].split("removed by this run:")[1].split(";")[0]
    quiet(url, where)
    got = said()
    assert removal.destroy(url, "alpha-organisation", True, got, keys=keys, console_stopped=True,
                           store_gone=True) == removal.DONE, text(got)
    assert not os.path.exists(os.path.join(keys, a + web.KEY_SUFFIX))
    assert removal.KEYS_UNTIED_SAID not in text(got) and "--key-lost" not in text(got)


@pytest.mark.parametrize("failed", ["its key", "its sign-in counts"])
def test_a_destroy_that_fails_after_its_row_never_says_to_run_again_and_says_what_is_left(url, keys, monkeypatch,
                                                                                          failed):
    """I-2 (S-2 b): after the row is written destroyed, a failure says what is left and how it ends - the key's file,
    named by its identifier, to be deleted at the machine; the counts, which end by themselves."""
    a, kept, where = _destroy_setup(url, keys)
    real_unlink = os.unlink
    if failed == "its key":
        monkeypatch.setattr(os, "unlink", lambda one, *a_, **k: (_ for _ in ()).throw(OSError("refused")) if one.endswith(
            web.KEY_SUFFIX) else real_unlink(one, *a_, **k))
    else:
        def refused(self, suffix, names):
            raise store.StoreError("the directory refused")
        monkeypatch.setattr(store.Stores, "attempts_forgotten", refused)
    got = said()
    assert removal.destroy(url, "alpha-organisation", True, got, keys=keys, console_stopped=True) == removal.FAILED
    monkeypatch.undo()
    said_ = text(got)
    assert "run it again" not in said_ and "FAILED" in said_ and failed in said_
    with store.open_acts(url) as s:
        assert s._directory.customer_row(a)["state"] == store.DESTROYED
        line = installation_lines(s)[-1]
        assert "run it again" not in line and failed in line and "its row's name" in line
    if failed == "its key":
        assert os.path.exists(os.path.join(keys, a + web.KEY_SUFFIX))
        for one in (said_, line):
            assert "its key's file, of the identifier %s" % kept in one and "to be deleted at the machine" in one
    else:
        assert not os.path.exists(os.path.join(keys, a + web.KEY_SUFFIX))
        for one in (said_, line):
            assert "they end by themselves" in one and "its key's file" in one


def test_a_side_file_left_after_its_store_s_file_is_unlinked_is_named_and_the_store_said_removed(tmp_path, keys,
                                                                                                 monkeypatch):
    """I-2 (S-3): the store's main file written as removed as soon as it is unlinked; a side file left named apart;
    the second run, under --store-gone, names the side file left and removes no store."""
    url = fx.sqlite_url(tmp_path)
    a, kept, where = _destroy_setup(url, keys)
    path = store._url(where).database
    with open(path + "-shm", "wb"):
        pass
    real_unlink = os.unlink

    def unlinking(one, *args, **kw):
        if one == path + "-shm":
            raise OSError("refused")
        return real_unlink(one, *args, **kw)
    monkeypatch.setattr(os, "unlink", unlinking)
    got = said()
    assert removal.destroy(url, "alpha-organisation", True, got, keys=keys, console_stopped=True) == removal.FAILED
    monkeypatch.undo()
    assert not os.path.exists(path) and os.path.exists(path + "-shm")
    with store.open_acts(url) as s:
        line = installation_lines(s)[-1]
    for one in (line, got.lines[-1]):
        assert "removed by this run: its store's file" in one and store.STORE_FILE + "-shm" in one
    assert "run it again with --store-gone" in got.lines[-1]
    got = said()
    assert removal.destroy(url, "alpha-organisation", True, got, keys=keys, console_stopped=True,
                           store_gone=True) == removal.DONE, text(got)
    assert "no store found, none removed" in text(got) and store.STORE_FILE + "-shm" in text(got)
    assert not os.path.exists(path + "-shm") and not os.path.exists(path)   # K-6 (T-8): ended 0 with none left


def test_under_store_gone_the_method_s_words_and_the_folder_s_and_the_database_s_are_true(url, keys, monkeypatch):
    """I-2 (S-4, S-5): no file deleted, no words on deleted blocks in the closing line; the folder said as there or
    not; on a database server the database, holding no store, still named as to be dropped at the machine."""
    with store.open(url) as s:
        a = tenant_of(s, "Alpha organisation")   # no key of its own: nothing of a key is deleted
        where = fx.store_url(s, a)
    detached(url, keys)
    sqlite = store.kind(where) == "sqlite"
    if sqlite:   # a first run removed its store and its folder, and failed at its row
        monkeypatch.setattr(store.Stores, "destroyed", lambda self, tenant, at: (_ for _ in ()).throw(
            store.StoreError("the directory refused")))
        assert removal.destroy(url, "alpha-organisation", True, said(), console_stopped=True) == removal.FAILED
        monkeypatch.undo()
        assert not os.path.exists(os.path.dirname(store._url(where).database))
    else:   # a database that holds no store
        store.customer_dropped(where, a)
    quiet(url, where)
    got = said()
    assert removal.destroy(url, "alpha-organisation", True, got, keys=keys, console_stopped=True,
                           store_gone=True) == removal.DONE, text(got)
    with store.open_acts(url) as s:
        line = installation_lines(s)[-1]
    assert removal.DELETED not in line and removal.DELETED not in text(got)
    if sqlite:
        assert "is not there" in text(got) and "left as it is" not in text(got)
    else:
        named = store.named(where)
        for one in (line, text(got)):
            assert "%s, is to be dropped at the machine" % named in one


def test_destroy_reads_its_row_again_before_the_removal_and_is_refused_there_where_it_is_no_longer_detached(
        url, keys, monkeypatch):
    """I-4 (Q-10): another act at the machine attaches the customer after this run's checks - its store is not
    removed, and the run ends 1 with the words that say so."""
    with store.open(url) as s:
        a = tenant_of(s, "Alpha organisation")
        where = fx.store_url(s, a)
    detached(url, keys)
    quiet(url, where)
    real = removal.Lines.both

    def begun(self, state, detail="", installation_first=False):
        got = real(self, state, detail, installation_first)
        if self.act == "destroy" and state == "begun":
            assert self.s._directory.customer_attach(a)
        return got
    monkeypatch.setattr(removal.Lines, "both", begun)
    got = said()
    assert removal.destroy(url, "alpha-organisation", True, got, keys=keys, console_stopped=True) == removal.FAILED
    monkeypatch.undo()
    assert "no longer detached" in got.lines[-1] and "removed by this run: nothing" in got.lines[-1]
    assert store.customer_holds(where, a) is True
    with store.open_acts(url) as s:
        assert s._directory.customer_row(a)["state"] == store.SERVING
        assert "no longer detached" in installation_lines(s)[-1]


def test_the_row_s_write_holds_only_where_still_detached_and_the_line_says_truly_what_was_removed(url, keys,
                                                                                                 monkeypatch):
    with store.open(url) as s:
        a = tenant_of(s, "Alpha organisation")
        where = fx.store_url(s, a)
    detached(url, keys)
    quiet(url, where)
    real = store.Stores.destroyed

    def attached_first(self, tenant, at):
        assert self._directory.customer_attach(tenant)
        return real(self, tenant, at)
    monkeypatch.setattr(store.Stores, "destroyed", attached_first)
    got = said()
    assert removal.destroy(url, "alpha-organisation", True, got, keys=keys, console_stopped=True) == removal.FAILED
    monkeypatch.undo()
    with store.open_acts(url) as s:
        assert s._directory.customer_row(a)["state"] == store.SERVING
        line = installation_lines(s)[-1]
    for one in (line, got.lines[-1]):
        assert "removed by this run: its store" in one and "no longer detached" in one
    assert "--store-gone" not in got.lines[-1]


def test_the_second_lock_lost_between_the_checks_and_the_removal_ends_1_with_nothing_removed(tmp_path, keys,
                                                                                             monkeypatch):
    """I-7 (S-2): on SQLite the exclusive lock is taken twice - at the last check, then at the removal; lost between,
    the run ends 1 with nothing removed, and says to run it again."""
    url = fx.sqlite_url(tmp_path)
    with store.open(url) as s:
        a = tenant_of(s, "Alpha organisation")
        where = fx.store_url(s, a)
    detached(url, keys)
    real, takes = store.store_locked, []

    def locked(where_, tenant):
        takes.append(tenant)
        if len(takes) == 2:
            raise store.StoreError("its store's exclusive lock cannot be had: another connection holds the file")
        return real(where_, tenant)
    monkeypatch.setattr(store, "store_locked", locked)
    got = said()
    assert removal.destroy(url, "alpha-organisation", True, got, keys=keys, console_stopped=True) == removal.FAILED
    monkeypatch.undo()
    assert len(takes) == 2 and store.customer_holds(where, a) is True
    assert "removed by this run: nothing" in got.lines[-1] and "run it again to finish it" in got.lines[-1]


# --- I-7 (S-8): the four causes of counts not looked for ------------------------------------------------------------

@pytest.mark.parametrize("cause", ["no --keys", "no counts' key", "store gone", "read failed"])
def test_each_cause_of_sign_in_counts_not_looked_for_is_said_never_as_none_removed(tmp_path, keys, monkeypatch, cause):
    url = fx.sqlite_url(tmp_path)
    with store.open(url) as s:
        a = tenant_of(s, "Alpha organisation")
        web.app(s, factor_key=Fernet.generate_key(), keys=keys)   # the installation's counts' key in the folder
        where = fx.store_url(s, a)
    assert os.path.exists(os.path.join(keys, web.COUNTS_KEY))
    detached(url, keys)
    given, wanted = {"keys": keys}, None
    if cause == "no --keys":
        given, wanted = {}, "no --keys DIR was given"
    elif cause == "no counts' key":
        os.remove(os.path.join(keys, web.COUNTS_KEY))
        wanted = "the key folder holds no key of the sign-in counts"
    elif cause == "store gone":
        path = store._url(where).database
        os.rename(path, path + ".aside")
        given["store_gone"], wanted = True, "its store is gone"
    else:
        def unread(s_, row):
            raise store.StoreError("its store failed")
        monkeypatch.setattr(removal, "_account_names", unread)
        wanted = "they could not be read (its store failed)"
    got = said()
    assert removal.destroy(url, "alpha-organisation", True, got, console_stopped=True, **given) == removal.DONE, text(got)
    assert "its sign-in counts were not looked for: " + wanted in text(got)
    assert "sign-in counts kept under its suffix removed" not in text(got)
    with store.open_acts(url) as s:
        assert "its sign-in counts were not looked for: " + wanted in installation_lines(s)[-1]


# --- I-7 (H-1): the refusals of --keys-untied through the acts --------------------------------------------------------

def test_keys_untied_is_refused_through_the_acts_where_the_folder_ties_or_another_key_is_named(url, keys):
    factor = Fernet.generate_key()
    with store.open(url) as s:
        a, b = tenant_of(s, "Alpha organisation"), tenant_of(s, "Beta organisation")
        keyed(s, a, keys, factor)
        s.finding(store.KEY_KIND, a, "key missing", AT)
    got = said()   # the folder ties by its own key: the word is not true
    assert removal.customer_key(url, "alpha-organisation", keys, clear=True, undone=True, say=got,
                                keys_untied=True) == removal.REFUSED
    assert "--keys-untied is given, but the key folder is tied" in got.lines[-1]
    path = os.path.join(keys, a + web.KEY_SUFFIX)
    os.rename(path, path + ".aside")   # its one key lost: --reseal-from without the word is refused as not tied
    got = said()
    assert removal.customer_key(url, "alpha-organisation", keys, reseal_from=path + ".aside",
                                say=got) == removal.REFUSED
    assert removal.NOT_TIED in got.lines[-1] and "names no key" not in text(got)
    with store.open(url) as s:
        keyed(s, b, keys, factor)   # another customer's key named, and its file not in the folder either
    other = os.path.join(keys, b + web.KEY_SUFFIX)
    os.rename(other, other + ".aside")
    got = said()
    assert removal.customer_key(url, "alpha-organisation", keys, clear=True, undone=True, say=got,
                                keys_untied=True) == removal.REFUSED
    assert "holds none of the key files the directory names" in got.lines[-1]
    with store.open_acts(url) as s:
        assert not any(removal.KEYS_UNTIED_SAID in w or "begun" in w for w in installation_lines(s)[-6:])
        assert s.customer_key(a) is not None and not os.path.exists(path)   # nothing made


# --- I-5 (3, 6): a database not there against a server not reached; the sessions' words -------------------------------

def test_a_database_not_there_is_no_store_found_and_one_that_cannot_be_used_stays_refused(url, keys):
    with store.open(url) as s:
        a = tenant_of(s, "Alpha organisation")
        where = fx.store_url(s, a)
    detached(url, keys)
    if store.kind(where) == "sqlite":   # its file not there: no store found (H-2), --store-gone its way
        os.rename(store._url(where).database, store._url(where).database + ".aside")
    else:
        back = fx.stopped(where, url)   # the server answers, its database refuses every connection
        try:
            for gone in (False, True):
                got = said()
                assert removal.destroy(url, "alpha-organisation", True, got, keys=keys, console_stopped=True,
                                       store_gone=gone) == removal.REFUSED
                assert "cannot be used" in got.lines[-1] and "nothing was removed" in got.lines[-1]
                assert "make an empty database of that name at the machine" in got.lines[-1]
        finally:
            back()
        quiet(url, where)
        engine = fx.server_engine(url)   # dropped at the machine: the server answers that it is not there
        try:
            with engine.connect() as c:
                c.exec_driver_sql('DROP DATABASE "%s" WITH (FORCE)' % store._url(where).database)
        finally:
            engine.dispose()
    got = said()
    assert removal.destroy(url, "alpha-organisation", True, got, keys=keys, console_stopped=True) == removal.REFUSED
    assert "no store of it is found" in got.lines[-1] and "nothing was removed" in got.lines[-1]
    if store.kind(where) != "sqlite":
        assert "the database server answers that its database is not there" in got.lines[-1]
    got = said()
    assert removal.destroy(url, "alpha-organisation", True, got, keys=keys, console_stopped=True,
                           store_gone=True) == removal.DONE, text(got)
    if store.kind(where) != "sqlite":
        assert "is not there by its server's answer" in text(got) and "to be dropped" not in text(got)
    with store.open_acts(url) as s:
        assert s._directory.customer_row(a)["state"] == store.DESTROYED


def test_the_sessions_refusal_names_a_command_s_session_still_ending_and_says_to_run_again(url, keys, monkeypatch):
    with store.open(url) as s:
        tenant_of(s, "Alpha organisation")
    detached(url, keys)
    monkeypatch.setattr(store, "sessions_on", lambda where: 1)
    got = said()
    assert removal.destroy(url, "alpha-organisation", True, got, keys=keys, console_stopped=True) == removal.REFUSED
    assert "another session is connected" in got.lines[-1] and "a console that still holds it" in got.lines[-1]
    assert store.SESSION_ENDING in got.lines[-1] and "run it again" in got.lines[-1]


# --- I-7 (S-3, S-6): the master page's answer, by the row, in the race ------------------------------------------------

@pytest.mark.parametrize("act_", ["code", "withdraw", "private", "sso_private"])
def test_the_master_page_answers_409_for_a_customer_detached_after_its_read_engine_held_or_not(url, clock, capsys,
                                                                                               monkeypatch, act_):
    from test_server_provider import PASSWORD, code_now, form_of, provider_installation
    from test_server_web import escaped
    got = provider_installation(url, clock, capsys)
    s, op, key = got["store"], got["op"], got["key"]
    try:
        b = store.new_tenant_id()
        s.customer_add(b, "Beta organisation", None, AT, store.digest_of("code-b"), ENDS)
        real = store.Stores.tenant
        for let_go_ in (False, True):   # its engine still held at the act; let go by a pass before it
            assert s._directory.customer_attach(b) or s._directory.customer_row(b)["state"] == store.SERVING
            page = op.get("/provider")
            armed = []

            def tenant(self, t):   # the page's read of the customer, then the detach (and the pass) before the act
                held = real(self, t)
                if t == b and not armed:
                    armed.append(t)
                    assert self._directory.customer_detach(t, AT)
                    if let_go_:
                        self.removed_let_go(web.now())
                return held
            monkeypatch.setattr(store.Stores, "tenant", tenant)
            before = own_lines(s, b)   # K-10 (T-3): what its own record holds before the act
            data = {"form": form_of(page), "mine": PASSWORD, "code": code_now(key), "act": act_, "tenant": b}
            if act_ in ("private", "sso_private"):
                data["allowed"] = "on"
            answer = op.post("/provider", data=data)
            clock.t += web.STEP
            monkeypatch.setattr(store.Stores, "tenant", real)
            assert armed == [b] and answer.status_code == 409, (let_go_, answer.status_code)
            # ADR-0029 AO-4: a code's refusal is of its own words, for it can follow the line in the record
            assert escaped(words.CODE_REMOVED if act_ == "code" else words.CUSTOMER_REMOVED) in answer.text
            assert own_lines(s, b) == before, (act_, let_go_)   # K-5 (T-3): nothing written in the detached store
            assert (b not in s._open) or not let_go_
    finally:
        s.close()


# --- I-6: README made true to the code ----------------------------------------------------------------------------------

def test_readme_says_the_rulings_of_amendment_i():
    with open(os.path.join(ROOT, "README.md"), encoding="utf-8") as handle:
        flat = " ".join(handle.read().split())
    for words_ in ("exclusive lock twice", "a lock lost between the two takes ends the run 1",
                   "the lock is let go just before the unlink: written for, and NOT measured",
                   "refused in three cases", "where the directory names no key at all",
                   "destroy is refused, `--store-gone` or not", "an empty database of that name made at the machine",
                   "that command's own session is still ending", "say to run it again",
                   "One act at a time on one customer at the machine", "Two acts truly at once are NOT measured",
                   "the store, the row, the key's file, the sign-in counts", "named by its identifier",
                   "which end by themselves", "is still named as to be dropped at the machine",
                   "The count of running calls is kept where the console gives a customer's store",
                   "a failed second read of the directory among them"):
        assert words_ in flat, words_
