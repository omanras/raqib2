"""ADR-0023 Amendment H (P10.3d): the review's rulings on P10.3b and P10.3c - the untied road only where the directory
names no key (H-1); destroy where no store is found (H-2); the sessions' count on the engine's first connection (H-5);
the shoulds S-2 to S-11 (H-3); README's words and the cold case of c-5 (H-6); the tests the packet names (H-7). On
SQLite and on each database RAQIB2_TEST_DATABASES names. None skips."""

import json
import os

import pytest
from cryptography.fernet import Fernet
from starlette.testclient import TestClient

import server_fixtures as fx
from raqib2.server import api, store, web, words, removal
from test_server_web import clock  # noqa: F401 - the console's clock, replaced (a fixture)
from test_sso_console import lifted, provider  # noqa: F401 - the stand-in provider and the loopback lifted (fixtures)
from test_stores_p102 import admin, tenant_of
from test_stores_p103 import said
from test_stores_p103b import installation_lines, keyed, own_lines, quiet, same_answer

AT = "2026-12-15T10:00:00.000Z"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


@pytest.fixture(params=fx.PARAMS, ids=fx.IDS)
def url(request, tmp_path):
    yield from fx.database(request.param, tmp_path)


@pytest.fixture
def keys(tmp_path_factory):
    folder = tmp_path_factory.mktemp("keys")
    os.chmod(str(folder), 0o700)
    return str(folder)


@pytest.fixture
def out(tmp_path_factory):
    return tmp_path_factory.mktemp("out")


def detached(url, keys, suffix="alpha-organisation"):
    assert removal.detach(url, suffix, said(), keys=keys) == removal.DONE


def text(got):
    return "\n".join(got.lines)


# --- H-1 (must): the untied road only where the directory names no key for any customer -------------------------

def test_customer_key_clear_is_refused_where_its_one_key_is_lost_and_goes_on_with_keys_untied_alone(url, keys):
    factor = Fernet.generate_key()
    with store.open(url) as s:
        a = tenant_of(s, "Alpha organisation")
        kept = keyed(s, a, keys, factor)   # the installation's one key, named by the directory
        s.finding(store.KEY_KIND, a, "key missing", AT)
    path = os.path.join(keys, a + web.KEY_SUFFIX)
    os.rename(path, path + ".aside")   # its file lost; no other customer's key names the folder
    got = said()
    assert removal.customer_key(url, "alpha-organisation", keys, clear=True, undone=True, say=got) == removal.REFUSED
    assert "could not be tied to this installation" in got.lines[-1] and "names no key" not in text(got)
    assert "--keys-untied" in got.lines[-1]
    assert not os.path.exists(path)   # no key made
    with store.open_acts(url) as s:
        assert s.customer_key(a) == kept   # the identifier as it was
        assert not any("begun" in w for w in installation_lines(s))   # nothing written
    reseal = os.path.join(keys, "..", "given.key")
    got = said()
    assert removal.customer_key(url, "alpha-organisation", keys, reseal_from=reseal, say=got,
                                keys_untied=True) == removal.REFUSED
    assert "--clear alone" in got.lines[-1]
    got = said()
    assert removal.customer_key(url, "alpha-organisation", keys, clear=True, undone=True, say=got,
                                keys_untied=True) == removal.DONE
    with store.open_acts(url) as s:
        assert any("begun" in w and removal.KEYS_UNTIED_SAID in w for w in installation_lines(s))
        assert any("begun" in w and removal.KEYS_UNTIED_SAID in w for w in own_lines(s, a))
        assert not any(removal.UNTIED in w for w in installation_lines(s))   # never "the directory names no key"


def test_destroy_key_lost_is_refused_where_its_one_key_is_lost_and_untied_and_keys_untied_is_its_word(url, keys):
    factor = Fernet.generate_key()
    with store.open(url) as s:
        a = tenant_of(s, "Alpha organisation")
        keyed(s, a, keys, factor)
        where = fx.store_url(s, a)
    detached(url, keys)
    path = os.path.join(keys, a + web.KEY_SUFFIX)
    got = said()   # the folder ties (its own key is there): the word is not given where it is not true
    assert removal.destroy(url, "alpha-organisation", True, got, keys=keys, console_stopped=True, key_lost=True,
                           keys_untied=True) == removal.REFUSED
    assert "is in the key folder" in got.lines[-1] or "is tied" in got.lines[-1]
    os.rename(path, path + ".aside")
    quiet(url, where)
    got = said()
    assert removal.destroy(url, "alpha-organisation", True, got, keys=keys, console_stopped=True,
                           key_lost=True) == removal.REFUSED
    assert "could not be tied to this installation" in got.lines[-1] and "names no key" not in text(got)
    assert store.customer_holds(where, a) is True   # nothing removed
    got = said()
    assert removal.destroy(url, "alpha-organisation", True, got, keys=keys, console_stopped=True,
                           keys_untied=True) == removal.REFUSED   # asked by --key-lost alone
    assert "--key-lost alone" in got.lines[-1]
    quiet(url, where)
    got = said()
    assert removal.destroy(url, "alpha-organisation", True, got, keys=keys, console_stopped=True, key_lost=True,
                           keys_untied=True) == removal.DONE
    with store.open_acts(url) as s:
        assert any("destroy begun" in w and removal.KEYS_UNTIED_SAID in w for w in installation_lines(s))
        assert removal.KEYS_UNTIED_SAID in installation_lines(s)[-1]


def test_the_untied_road_stays_where_the_directory_names_no_key_for_any_customer(url, keys):
    with store.open(url) as s:
        a = tenant_of(s, "Alpha organisation")
        assert removal.tie(s, a, keys) == removal.UNTIED
        assert removal.tie(s, a, keys, lost=True) == removal.UNTIED
        with pytest.raises(removal.Refusal, match="--keys-untied is given"):
            removal.tie(s, a, keys, lost=True, untied=True)


# --- H-2 (must): destroy where no store is found ----------------------------------------------------------------------

def gone_store(url, where, tenant):
    """Its store not found where the directory says: on SQLite its file moved aside (a volume not mounted looks so);
    on a database server its tables dropped (a database that holds no store)."""
    if store.kind(where) == "sqlite":
        path = store._url(where).database
        os.rename(path, path + ".aside")
        return path + ".aside"
    store.customer_dropped(where, tenant)
    return None


def test_destroy_is_refused_where_no_store_is_found_and_store_gone_removes_none_and_leaves_its_folder(url, keys):
    factor = Fernet.generate_key()
    with store.open(url) as s:
        a = tenant_of(s, "Alpha organisation")
        keyed(s, a, keys, factor)
        where = fx.store_url(s, a)
    detached(url, keys)
    aside = gone_store(url, where, a)
    quiet(url, where)
    got = said()
    assert removal.destroy(url, "alpha-organisation", True, got, keys=keys, console_stopped=True) == removal.REFUSED
    assert "nothing was removed" in got.lines[-1] and "volume not mounted" in got.lines[-1]
    assert os.path.exists(os.path.join(keys, a + web.KEY_SUFFIX))   # its key kept
    with store.open_acts(url) as s:
        assert s._directory.customer_row(a)["state"] == store.DETACHED
        assert not any("destroy begun" in w for w in installation_lines(s))
    quiet(url, where)
    got = said()
    assert removal.destroy(url, "alpha-organisation", True, got, keys=keys, console_stopped=True,
                           store_gone=True) == removal.DONE
    said_ = text(got)
    assert "its store's file" not in said_ and "its store's tables" not in said_
    if aside is None:   # I-2 (S-4): on a database server the database, holding no store, is still to be dropped
        assert "is to be dropped at the machine" in said_ and "its tables alone were dropped" not in said_
    assert "none removed (--store-gone)" in said_
    if aside is not None:
        folder = os.path.dirname(aside)
        assert os.path.exists(aside) and os.path.isdir(folder)   # left as it is
        assert "left as it is (it may be a mount point)" in said_
    assert not os.path.exists(os.path.join(keys, a + web.KEY_SUFFIX))   # its key deleted by this run
    with store.open_acts(url) as s:
        line = installation_lines(s)[-1]
        assert "--store-gone" in line and "its store's file" not in line and "its store's tables" not in line
        assert "its key's file" in line


def test_a_destroy_that_removed_the_store_and_failed_says_store_gone_and_the_second_run_removed_no_store(
        url, keys, monkeypatch):
    with store.open(url) as s:
        a = tenant_of(s, "Alpha organisation")
        where = fx.store_url(s, a)
    detached(url, keys)
    got = said()   # the word is not true where the store is found
    assert removal.destroy(url, "alpha-organisation", True, got, keys=keys, console_stopped=True,
                           store_gone=True) == removal.REFUSED
    assert "--store-gone is given, but its store is found" in got.lines[-1]

    def refused_row(self, tenant, at):
        raise store.StoreError("the directory refused")
    monkeypatch.setattr(store.Stores, "destroyed", refused_row)
    quiet(url, where)
    got = said()
    assert removal.destroy(url, "alpha-organisation", True, got, keys=keys, console_stopped=True) == removal.FAILED
    assert "run it again with --store-gone" in got.lines[-1]
    monkeypatch.undo()
    with store.open_acts(url) as s:
        line = installation_lines(s)[-1]
        assert "removed by this run: its store" in line
    quiet(url, where)
    got = said()
    assert removal.destroy(url, "alpha-organisation", True, got, keys=keys, console_stopped=True) == removal.REFUSED
    assert "no store of it is found" in got.lines[-1]
    quiet(url, where)
    got = said()
    assert removal.destroy(url, "alpha-organisation", True, got, keys=keys, console_stopped=True,
                           store_gone=True) == removal.DONE
    said_ = text(got)
    assert "its store's file" not in said_ and "its store's tables" not in said_
    assert "no store found, none removed" in said_


# --- H-5: the sessions' count on the engine's first connection ----------------------------------------------------------

def test_the_sessions_count_is_read_on_the_engine_s_first_connection_and_no_other(url, monkeypatch):
    with store.open(url) as s:
        a = tenant_of(s, "Alpha organisation")
        where = fx.store_url(s, a)
    quiet(url, where)
    made, connects, statements = [], [], []
    real = store.create_engine

    def counted(*args, **kw):
        engine = real(*args, **kw)
        made.append(engine)
        store.sa_event.listen(engine, "connect", lambda dbapi, record: connects.append(id(dbapi)))
        store.sa_event.listen(engine, "before_cursor_execute", lambda conn, cursor, statement, *rest: statements.append(
            id(conn.connection.dbapi_connection)))
        return engine
    monkeypatch.setattr(store, "create_engine", counted)
    assert store.sessions_on(where) == 0
    if store.kind(where) == "sqlite":
        assert made == []   # SQLite keeps no list: nothing opened
    else:
        assert len(made) == 1 and len(connects) == 1   # one connection, the first: no session of its own ending
        assert set(statements) == set(connects)   # the encoding's read and the count, on it


# --- H-3 (S-2): no engine kept for a row not serving; the mark only where no call runs; SQLite's lock ---------------------

def test_a_store_opened_across_the_detach_and_the_pass_is_not_kept_and_the_mark_waits_for_its_call(url, monkeypatch):
    with store.open(url) as s:
        a = tenant_of(s, "Alpha organisation")
        with s._lock:
            held = s._open.pop(a, None)
        if held is not None:
            held.close()
        real, seen = store._customer_open, []

        def opening(where, tenant, *args, **kw):
            got = real(where, tenant, *args, **kw)
            if tenant == a and not seen:   # the detach and the pass fall while this request opens its store
                seen.append(True)
                assert s._directory.customer_detach(a, AT)
                s.removed_let_go(web.now())
            return got
        monkeypatch.setattr(store, "_customer_open", opening)
        assert s.tenant(a) is None   # answered as a customer no directory names
        assert seen and a not in s._open   # its engine never kept
        assert store.let_go_at(s._directory.customer_row(a)["why"]) is None   # the pass waited for the call
        s.removed_let_go(web.now())
        assert store.let_go_at(s._directory.customer_row(a)["why"]) is not None   # at a later pass
        b = tenant_of(s, "Beta organisation")
        assert s.detach(b, AT)
        with s._calling(b):   # a call on its store running in this console (a late read)
            s.removed_let_go(web.now())
            assert store.let_go_at(s._directory.customer_row(b)["why"]) is None
        s.removed_let_go(web.now())
        assert store.let_go_at(s._directory.customer_row(b)["why"]) is not None


def test_destroy_on_sqlite_holds_its_store_s_exclusive_lock_to_the_removal_and_is_refused_where_it_cannot_be_had(
        tmp_path, keys, monkeypatch):
    url = fx.sqlite_url(tmp_path)
    with store.open(url) as s:
        a = tenant_of(s, "Alpha organisation")
        path = store._url(fx.store_url(s, a)).database
    detached(url, keys)
    engine = store._engine("sqlite:///" + path)
    reader = engine.connect()
    store._by_hand(reader, "HELD", "sqlite")   # a read held: its shared lock
    reader.execute(store.select(store.TENANTS.c.tenant)).all()
    try:
        got = said()
        assert removal.destroy(url, "alpha-organisation", True, got, keys=keys, console_stopped=True) == removal.REFUSED
        assert "exclusive lock cannot be had" in got.lines[-1] and os.path.exists(path)
        with store.open_acts(url) as s:
            assert not any("destroy begun" in w for w in installation_lines(s))
    finally:
        reader.close()
        engine.dispose()
    real, locked = os.unlink, []

    def unlinking(one, *args, **kw):
        if one == path:   # at the removal, no other connection can read it
            other = store._engine("sqlite:///" + path, wait=0)
            try:
                with other.connect() as c:
                    c.execute(store.select(store.TENANTS.c.tenant)).all()
                locked.append(False)
            except Exception:
                locked.append(True)
            finally:
                other.dispose()
        return real(one, *args, **kw)
    monkeypatch.setattr(os, "unlink", unlinking)
    assert removal.destroy(url, "alpha-organisation", True, said(), keys=keys, console_stopped=True) == removal.DONE
    assert locked == [True] and not os.path.exists(path)


# --- H-3 (S-3): the row first; a code, a withdrawal and the page's writes judged by the row ---------------------------------

def test_detach_writes_the_row_first_so_an_entry_made_before_it_is_left_and_none_after_is_bound(url, keys,
                                                                                               monkeypatch):
    with store.open(url) as s:
        a = tenant_of(s, "Alpha organisation")
    with store.open_acts(url) as s:
        s._directory.provider_add(store.digest_of("p"), AT)
    fx.tamper(url, lambda st: st.insert(st.OPERATOR_SESSIONS).values(
        digest=store.digest_of("s"), operator="op-one", operator_key=store.name_key("op-one"), form="f" * 43,
        made=AT, used=AT, pending=0, tenant=None, role=None, reason=None))
    real = store.Stores.detach

    def entered_between(self, tenant, at):   # an operator enters while the act runs, before the row's write
        assert self._directory.bind(store.digest_of("s"), "op-one", tenant, "auditor", None)
        return real(self, tenant, at)
    monkeypatch.setattr(store.Stores, "detach", entered_between)
    assert removal.detach(url, "alpha-organisation", said(), keys=keys) == removal.DONE
    monkeypatch.undo()
    with store.open_acts(url) as s:
        assert s._directory.bound_to(store.digest_of("s")) is None   # left by the act, after the row
        with pytest.raises(store.Removed):
            s._directory.bind(store.digest_of("s"), "op-one", a, "auditor", None)


def test_a_code_a_withdrawal_and_the_page_s_writes_judge_the_row_s_state_in_the_write(url):
    with store.open(url) as s:
        a = tenant_of(s, "Alpha organisation")
        ends = "2026-12-16T10:00:00.000Z"
        s._directory.code_put(a, store.digest_of("c1"), AT, ends)   # served: taken
        assert s._directory.customer_detach(a, AT)   # detached between the page's read and the write
        with pytest.raises(store.Removed):
            s._directory.code_put(a, store.digest_of("c2"), AT, ends)
        with pytest.raises(store.Removed):
            s._directory.code_withdraw(a, AT, "op-one@provider", "withdrawn")
        with pytest.raises(store.Removed):
            s.output_private_set(a, True, AT, ("op-one@provider", "private"))
        with pytest.raises(store.Removed):
            s.sso_private_set(a, True, AT, ("op-one@provider", "private"))


# --- H-3 (S-4, S-5, S-6, S-8): the words true -----------------------------------------------------------------------------

def test_key_lost_given_where_the_key_s_file_is_found_is_refused_before_anything_is_removed(url, keys):
    factor = Fernet.generate_key()
    with store.open(url) as s:
        a = tenant_of(s, "Alpha organisation")
        keyed(s, a, keys, factor)
        where = fx.store_url(s, a)
    detached(url, keys)
    quiet(url, where)
    got = said()
    assert removal.destroy(url, "alpha-organisation", True, got, keys=keys, console_stopped=True,
                           key_lost=True) == removal.REFUSED
    assert "its key's file is in the key folder" in got.lines[-1]
    assert os.path.exists(os.path.join(keys, a + web.KEY_SUFFIX)) and store.customer_holds(where, a) is True
    with store.open_acts(url) as s:
        assert not any(removal.KEY_LOST_SAID in w for w in installation_lines(s))


def test_an_act_that_fails_before_its_begun_lines_ends_2_and_one_that_fails_after_ends_1(url, keys, monkeypatch):
    with store.open(url) as s:
        a = tenant_of(s, "Alpha organisation")
        admin(s, a, "alpha-admin")
        s.finding(store.KEY_KIND, a, "key missing", AT)
    detached(url, keys)

    def unreachable(where):
        raise store.Unreachable("cannot use the database: its first connection failed (OperationalError)")
    monkeypatch.setattr(store, "sessions_on", unreachable)
    got = said()
    assert removal.destroy(url, "alpha-organisation", True, got, keys=keys, console_stopped=True) == removal.REFUSED
    assert "nothing was changed" in got.lines[-1]
    monkeypatch.undo()

    def conflict(self, tenant, changes, at, entry, judge=False):
        raise store.Conflict("changed while judged")
    monkeypatch.setattr(store.Store, "sealed_put", conflict)
    got = said()
    assert removal.customer_key(url, "alpha-organisation", keys, clear=True, undone=True, say=got) == removal.REFUSED
    assert "nothing was changed" in got.lines[-1]
    monkeypatch.undo()
    with store.open_acts(url) as s:
        assert not any("destroy begun" in w or "cleared begun" in w for w in installation_lines(s))


def test_a_closing_line_not_written_is_said_with_what_changed_and_the_export_writes_the_installation_s_first(
        url, keys, out, monkeypatch):
    with store.open(url) as s:
        tenant_of(s, "Alpha organisation")
    order = []
    real_own, real_installation = removal.Lines.own, removal.Lines.installation

    def own(self, state, detail=""):
        order.append(("own", state))
        return real_own(self, state, detail)

    def installation(self, state, detail=""):
        order.append(("installation", state))
        return real_installation(self, state, detail)
    monkeypatch.setattr(removal.Lines, "own", own)
    monkeypatch.setattr(removal.Lines, "installation", installation)
    assert removal.export(url, "alpha-organisation", "sqlite:///" + str(out / "a.db"), said(), keys=keys) == \
        removal.DONE
    assert order.index(("installation", "done")) < order.index(("own", "done"))
    monkeypatch.undo()

    def refused_done(self, state, detail=""):
        if state == "done":
            raise store.StoreError("the record refused")
        return real_installation(self, state, detail)
    monkeypatch.setattr(removal.Lines, "installation", refused_done)
    got = said()
    assert removal.detach(url, "alpha-organisation", got, keys=keys) == removal.FAILED
    assert "its closing line 'done' could not be written" in text(got) and "Changed: its row detached" in text(got)
    monkeypatch.undo()
    with store.open_acts(url) as s:
        assert s._directory.customer_row(tenant_of_suffix(s, "alpha-organisation"))["state"] == store.DETACHED


def tenant_of_suffix(s, suffix):
    return s.act_row(suffix)["tenant"]


def test_sign_in_counts_not_looked_for_are_said_with_their_cause_never_as_none_removed(tmp_path):
    url = fx.sqlite_url(tmp_path)
    with store.open(url) as s:
        tenant_of(s, "Alpha organisation")
    assert removal.detach(url, "alpha-organisation", said()) == removal.DONE
    got = said()
    assert removal.destroy(url, "alpha-organisation", True, got, console_stopped=True) == removal.DONE
    assert "its sign-in counts were not looked for: no --keys DIR was given" in text(got)
    assert "0 sign-in counts" not in text(got)


# --- H-3 (S-7, S-9, S-10, S-11) ---------------------------------------------------------------------------------------------

def test_destroyed_rows_beyond_the_bound_are_counted_and_said_on_the_page_and_by_stores_check(url, clock, capsys,
                                                                                               monkeypatch):
    from test_server_provider import provider_installation
    from test_server_web import escaped
    from raqib2 import cli
    p = provider_installation(url, clock, capsys)
    s, op = p["store"], p["op"]
    try:
        monkeypatch.setattr(web, "PAGE", 2)   # the page's bound, made small: three rows destroyed
        for i in range(3):
            t = store.new_tenant_id()
            s._directory.customer_put(t, "Gone %02d" % i, "gone-%02d" % i, "x", AT)
            assert s.detach(t, AT) and s.destroyed(t, AT)
        page = op.get("/provider")
        assert page.status_code == 200 and escaped(words.destroyed_beyond(1)) in page.text
        real = store.directory_destroyed
        monkeypatch.setattr(store, "directory_destroyed", lambda u: real(u)[:2])   # BATCH_MOST's bound, made small
        capsys.readouterr()
        cli.main(["server", "stores", "--db", url, "--check"])
        printed = capsys.readouterr().out
        assert "1 more destroyed rows are kept and not listed here" in printed and "; 3 destroyed" in printed
    finally:
        s.close()


def test_an_export_into_a_customer_s_folder_that_is_a_link_is_judged_by_its_real_path(tmp_path, tmp_path_factory,
                                                                                      keys):
    url = fx.sqlite_url(tmp_path)
    with store.open(url) as s:
        a, b = tenant_of(s, "Alpha organisation"), tenant_of(s, "Beta organisation")
        folder = os.path.dirname(store._url(fx.store_url(s, b)).database)
    volume = os.path.join(str(tmp_path_factory.mktemp("volume")), "beta")
    os.rename(folder, volume)
    os.symlink(volume, folder)   # B's folder a link to its own volume
    got = said()
    assert removal.export(url, "alpha-organisation", "sqlite:///" + os.path.join(volume, "a.db"), got,
                          keys=keys) == removal.REFUSED
    assert "inside a customer's folder" in got.lines[-1] and "beta" not in got.lines[-1]
    assert not os.path.exists(os.path.join(volume, "a.db"))
    assert a


def test_the_bound_s_words_count_the_lapses_or_say_they_do_not_and_detach_s_first_line_is_true(url, keys):
    assert "lapses" in removal.PASS_SAID and "not counted" in removal.PASS_SAID
    with store.open(url) as s:
        tenant_of(s, "Alpha organisation")
    got = said()
    assert removal.detach(url, "alpha-organisation", got, keys=keys) == removal.DONE
    first = got.lines[0] if "begun" not in got.lines[0] else got.lines[1]
    assert "refused at once, by its row" in first and "from the console's next pass" in first


# --- H-6: README's words; the cold case of c-5 --------------------------------------------------------------------------

def test_readme_says_the_rulings_of_amendment_h():
    with open(os.path.join(ROOT, "README.md"), encoding="utf-8") as handle:
        flat = " ".join(handle.read().split())
    for words_ in ("PostgreSQL 10 is the least for it", "leaves out the server's own autovacuum workers",
                   "PostgreSQL 16 alone was measured", "One console serves one directory",
                   "destroy then goes by `--console-stopped` alone", "more than one console is NOT measured",
                   "has `customer-key --clear` first", "Only `stores --check` reads the findings",
                   "`--keys-untied`", "`--store-gone`", "a volume not mounted is one cause",
                   "each machine's own clock", "not counted in this bound", "from the console's next pass",
                   "only the key folder is judged", "idle and takes no lock"):
        assert words_ in flat, words_


def test_a_right_and_a_wrong_password_each_tried_first_from_a_cold_state_cost_alike(url, clock, provider, lifted,
                                                                                   monkeypatch):
    """H-6 (c-5): beside the warm test, the cold case - a right password and a wrong one, each the first try of its own
    name from a cold state (no try of that name before), compared: the same writes, the same methods, the same
    statements at each engine."""
    import types
    from test_server_web import PASSWORD, add_account
    from test_sso_console import installation, local, notice
    from test_sso_review import writes
    got = installation(url, clock, provider)
    s, tenant, application = got["store"], got["tenant"], got["app"]
    add_account(s, tenant, "cold-one", "administrator")
    add_account(s, tenant, "cold-two", "administrator")
    from test_server_web import client
    called = writes(monkeypatch)
    every, said_ = [], []
    for cls in (store.Store, store.Directory):
        for name, method in list(vars(cls).items()):
            if isinstance(method, types.FunctionType) and not name.startswith("__"):
                monkeypatch.setattr(cls, name, lambda self, *a, _m=method, _n=name, **k: every.append(_n) or _m(
                    self, *a, **k))
    engines = [(s._directory._engine, "directory"), (fx.store_of(s, tenant)._engine, "store")]
    heard = [(engine, lambda conn, cursor, statement, params, context, many, _r=role: said_.append((_r, statement)))
             for engine, role in engines]
    for engine, fn in heard:
        store.sa_event.listen(engine, "before_cursor_execute", fn)
    try:
        runs = []
        for name, password in (("cold-one", PASSWORD), ("cold-two", "not the password at all")):
            for held in (called, every, said_):
                held.clear()
            answer = local(client(application, https=True), name + "@alpha-organisation", password)
            runs.append((answer.status_code, notice(answer), list(called), list(every), list(said_)))
    finally:
        for engine, fn in heard:
            store.sa_event.remove(engine, "before_cursor_execute", fn)
    right, wrong = runs
    assert right[:2] == wrong[:2] == (403, words.SIGN_IN_REFUSED)
    assert right[2] == wrong[2] == ["attempt"]   # I-7: the warm test's guards - one counted try, no other write
    assert right[3] == wrong[3] and "account" in right[3] and "sso_lead" in right[3]   # the password was read for
    assert right[4] == wrong[4] and {r for r, _ in right[4]} == {"directory", "store"}
    got["store"].close()


# --- H-7: the tests the packet names -----------------------------------------------------------------------------------

def test_every_act_destroy_and_the_key_s_among_them_opens_no_other_store_and_finishes_no_making(url, keys, out,
                                                                                               monkeypatch):
    """F-1, H-7: each act - detach, export, attach, the key's command, destroy - counted; the third customer truly half
    made (its store whole, its row as being made: a walk would finish it, no act does)."""
    factor = Fernet.generate_key()
    with store.open(url) as s:
        a, b, c = (tenant_of(s, n) for n in ("Alpha organisation", "Beta organisation", "Gamma organisation"))
        keyed(s, a, keys, factor)
        s.finding(store.KEY_KIND, a, "key unopened", AT)
        others, mine = [fx.store_url(s, b), fx.store_url(s, c)], fx.store_url(s, a)
        s._directory.customer_state(c, store.BEING_MADE)
    opened = []
    real = store._engine

    def counted(given, *args, **kw):
        opened.append(str(given))
        return real(given, *args, **kw)
    monkeypatch.setattr(store, "_engine", counted)
    assert removal.detach(url, "alpha-organisation", said(), keys=keys) == removal.DONE
    assert removal.export(url, "alpha-organisation", "sqlite:///" + str(out / "a.db"), said(), keys=keys) == removal.DONE
    assert removal.attach(url, "alpha-organisation", said(), keys=keys) == removal.DONE
    assert removal.customer_key(url, "alpha-organisation", keys, clear=True, undone=True, say=said()) == removal.DONE
    assert removal.detach(url, "alpha-organisation", said(), keys=keys) == removal.DONE
    monkeypatch.setattr(store, "_engine", real)
    quiet(url, mine)
    monkeypatch.setattr(store, "_engine", counted)
    assert removal.destroy(url, "alpha-organisation", True, said(), keys=keys, console_stopped=True) == removal.DONE
    monkeypatch.setattr(store, "_engine", real)
    assert opened
    for other in others:
        if store.kind(url) == "sqlite":
            mark = os.path.basename(os.path.dirname(store._url(other).database))
            assert not [u for u in opened if mark in u]
        else:
            assert store._url(other).database not in {store._url(u).database for u in opened}
    with store.open_acts(url) as s:
        assert s._directory.customer_row(c)["state"] == store.BEING_MADE   # not finished by any act
        assert s._directory.customer_row(b)["state"] == store.SERVING
    with store.open(url) as s:   # truly half made: the walk of an opening finishes it
        assert s._directory.customer_row(c)["state"] == store.SERVING


def _fails(monkeypatch, target, name, raised=None, value=None, when=None):
    real = getattr(target, name)

    def failing(*args, **kw):
        if when is None or when(*args, **kw):
            if raised is not None:
                raise raised
            return value
        return real(*args, **kw)
    monkeypatch.setattr(target, name, failing)


STEPS = ["detach:the leaving", "attach:its directory's row", "export:the store's own digest before",
         "export:the store's one read", "export:the export's file", "export:the walk", "export:the compare",
         "export:its mark", "export:the store's own digest after", "export:the export's file's digest",
         "export:the manifest", "export:the closing lines", "destroy:its store", "destroy:its directory's row",
         "destroy:its key", "destroy:its sign-in counts", "key:its key", "key:its key's identifier", "key:the fields",
         "key:the read again", "key:its finding"]
DIGESTS = ("the store's own digest before", "the store's own digest after")   # a detached store on SQLite alone


def _changed(step, sqlite):
    """I-7: what the step's failure leaves changed, as the closing line must say it - (words it holds, words it
    must not hold)."""
    act, part = step.split(":", 1)
    if act == "detach":
        return ["changed: its row detached; 0 operators entered in it left"], []
    if act == "attach":
        return ["nothing else was changed"], ["served again"]
    if act == "export":
        if part in ("the store's own digest before", "the store's one read", "the export's file"):
            return ["no file was made"], ["are removed"]
        return ["the export's file and its manifest are removed"], ["no file was made"]
    if act == "destroy":
        store_ = "its store's file, its folder" if sqlite else "its store's tables"
        return {"its store": (["removed by this run: nothing;", "its row is not written destroyed"], ["its key"]),
                "its directory's row": (["removed by this run: %s;" % store_, "its row is not written destroyed"],
                                        ["its key's file,"]),
                "its key": (["failed at its key", store_ + ", its row's name",
                             "left: its key's file, of the identifier"], ["run it again"]),
                "its sign-in counts": (["failed at its sign-in counts", "(the day kept), its key's file",
                                        "left: its sign-in counts"], ["run it again"])}[part]
    return {"its key": (["changed: nothing but these lines"], ["new key"]),
            "its key's identifier": (["changed: a new key made"], ["identifier kept", "fields written"]),
            "the fields": (["changed: a new key made; its identifier kept"], ["fields written"]),
            "the read again": (["changed: a new key made; its identifier kept; 0 fields written"], []),
            "its finding": (["at its finding", "changed: 0 fields changed"], [])}[part]


@pytest.mark.parametrize("step", STEPS)
def test_each_step_of_each_act_failed_in_turn_ends_1_and_its_closing_line_says_the_step_and_what_changed(
        url, keys, out, monkeypatch, step):
    """F-4, H-7, I-7: every step of every act failed in its turn - the act ends 1, its terminal and its closing line in
    the installation's record name the step, and say what that step's failure left changed, compared with it."""
    act, part = step.split(":", 1)
    factor = Fernet.generate_key()
    with store.open(url) as s:
        a = tenant_of(s, "Alpha organisation")
        where = fx.store_url(s, a)
        if act != "key":
            keyed(s, a, keys, factor)   # its key, and the installation's counts' key, in the folder
            web.app(s, factor_key=factor, keys=keys)
        else:
            s.finding(store.KEY_KIND, a, "key missing", AT)   # no key held: one is made
    sqlite = store.kind(where) == "sqlite"
    if act in ("attach", "destroy") or part in DIGESTS:
        detached(url, keys)
    err = store.StoreError("failed here")
    target = str(out / "a.db")
    source = store._url(where).database if sqlite else None
    if part == "the leaving":
        _fails(monkeypatch, store.Stores, "bound_sessions", err)
    elif act == "attach":
        _fails(monkeypatch, store.Stores, "attach", err)
    elif part == "the store's own digest before":
        _fails(monkeypatch, removal, "file_digest", OSError("unreadable"), when=lambda one: one == source)
    elif part == "the store's one read":
        _fails(monkeypatch, store, "open_customer_held", err)
    elif part == "the export's file":
        _fails(monkeypatch, os, "open", OSError("refused"), when=lambda one, *a_, **k: one == target)
    elif part == "the walk":
        _fails(monkeypatch, removal, "exported_row", err)
    elif part == "the compare":
        _fails(monkeypatch, removal, "_export_same", value=False)
    elif part == "its mark":
        _fails(monkeypatch, store, "export_marked", err)
    elif part == "the store's own digest after":
        calls = []
        _fails(monkeypatch, removal, "file_digest", OSError("unreadable"),
               when=lambda one: one == source and (calls.append(1) or len(calls) > 1))
    elif part == "the export's file's digest":
        _fails(monkeypatch, removal, "file_digest", OSError("unreadable"), when=lambda one: one == target)
    elif part == "the manifest":
        _fails(monkeypatch, os, "link", OSError("refused"))
    elif part == "the closing lines":
        _fails(monkeypatch, removal.Lines, "installation", err, when=lambda self, state, detail="": state == "done")
    elif part == "its store":
        if sqlite:
            _fails(monkeypatch, os, "unlink", OSError("refused"), when=lambda one, *a_, **k: one.endswith(
                store.STORE_FILE))
        else:
            _fails(monkeypatch, store, "customer_dropped", err)
    elif part == "its key" and act == "destroy":
        _fails(monkeypatch, os, "unlink", OSError("refused"), when=lambda one, *a_, **k: one.endswith(web.KEY_SUFFIX))
    elif part == "its directory's row":
        _fails(monkeypatch, store.Stores, "destroyed", err)
    elif part == "its sign-in counts":
        _fails(monkeypatch, store.Stores, "attempts_forgotten", err)
    elif part == "its key":
        _fails(monkeypatch, web, "factor_key_make", value=False)
    elif part == "its key's identifier":
        _fails(monkeypatch, store.Stores, "key_replace", err)
    elif part == "the fields":
        _fails(monkeypatch, store.Store, "sealed_put", err, when=lambda *a_, **k: not k.get("judge"))
    elif part == "the read again":
        calls = []
        _fails(monkeypatch, store.Store, "sealed_fields", err, when=lambda *a_, **k: calls.append(1) or len(calls) > 1)
    elif part == "its finding":
        _fails(monkeypatch, store.Stores, "finding_ended", err)
    if act == "destroy":
        quiet(url, where)
    got = said()
    if act == "detach":
        ended = removal.detach(url, "alpha-organisation", got, keys=keys)
    elif act == "attach":
        ended = removal.attach(url, "alpha-organisation", got, keys=keys)
    elif act == "export":
        ended = removal.export(url, "alpha-organisation", "sqlite:///" + target, got, keys=keys)
    elif act == "destroy":
        ended = removal.destroy(url, "alpha-organisation", True, got, keys=keys, console_stopped=True)
    else:
        ended = removal.customer_key(url, "alpha-organisation", keys, clear=True, undone=True, say=got)
    monkeypatch.undo()
    if part in DIGESTS and not sqlite:   # on a database server the export is one read: no digest of the source
        assert ended == removal.DONE and "source's digest is not said" not in text(got)
        assert removal.manifest_of(target)["source_sha256"] is None
        return
    assert ended == removal.FAILED, text(got)
    assert "FAILED" in text(got) and part in text(got)
    with store.open_acts(url) as s:
        lines = [w for w in installation_lines(s) if " failed" in w]
        assert lines and part in lines[-1], installation_lines(s)[-3:]
    holds, holds_not = _changed(step, sqlite)
    for words_ in holds:
        assert words_ in lines[-1], (words_, lines[-1])
    for words_ in holds_not:
        assert words_ not in lines[-1], (words_, lines[-1])
    if act == "export":
        assert not os.path.exists(target) and not os.path.exists(target + removal.MANIFEST_END)


def test_customer_key_reaches_the_real_one_administrator_rule_and_refuses_with_nothing_changed(url, clock, provider,
                                                                                             lifted, keys):
    """F-4, H-7: the judge reaches the store's own rule - single sign-on on, its one break-glass administrator's factor
    sealed by a key nobody holds: clearing it would leave none, refused before any key is made, nothing changed."""
    from test_sso_console import installation
    got = installation(url, clock, provider)
    s, tenant = got["store"], got["tenant"]
    value = Fernet(Fernet.generate_key()).encrypt(json.dumps([[tenant, "alpha-admin"], "LOST"]).encode()).decode()
    s.close()
    fx.tamper(url, lambda st: st.update(st.ACCOUNTS).where(st.ACCOUNTS.c.tenant == tenant).values(factor_key=value))
    with store.open(url) as s:
        s.finding(store.KEY_KIND, tenant, "key unopened", AT)
    out = said()
    assert removal.customer_key(url, "alpha-organisation", keys, clear=True, undone=True, say=out) == removal.REFUSED
    assert "sso-off" in out.lines[-1] and "break-glass" in out.lines[-1]
    assert not os.path.exists(os.path.join(keys, tenant + web.KEY_SUFFIX))   # no key made
    with store.open_acts(url) as s:
        assert s.customer_key(tenant) is None and not any("cleared begun" in w for w in installation_lines(s))
        held = s.act_store(s._directory.customer_row(tenant))
        try:
            assert [f["value"] for f in held.sealed_fields(tenant) if f["kind"] == "f"] == [value]   # unchanged
        finally:
            held.close()


def test_a_detached_customer_s_single_sign_on_return_and_second_factor_code_page_answer_as_one_named_by_none(
        url, clock, provider, lifted, keys):
    """H-7 (named in the P10.3 packet): after the detach and the console's pass, the return of a sign-on begun before
    it, and the second-factor code page of a password sign-in begun before it, are answered as a customer no
    directory names is - compared with a return no start made and a code page of a session not held."""
    from test_server_web import PASSWORD
    from test_sso_console import back, installation, local, started
    p = installation(url, clock, provider)
    s, application = p["store"], p["app"]
    try:
        c, query = started(application)
        answer = provider.give(query, preferred_username="person@sign-in.example")
        coded = TestClient(application, base_url="https://console.example", follow_redirects=False)
        assert local(coded, "alpha-admin@alpha-organisation", PASSWORD).headers["location"] == "/sign-in/code"
        detached(url, keys)
        api.Timer(s).stores_tick(web.now())   # the console's pass: it lets go
        returned = back(c, answer)
        stranger = TestClient(application, base_url="https://console.example", follow_redirects=False)
        stranger.cookies.set(web.BINDING_COOKIE, c.cookies.get(web.BINDING_COOKIE), domain="console.example",
                             path=web.BINDING_PATH)
        replayed = back(stranger, dict(answer, state="0" * 43))
        assert same_answer(returned, replayed), (returned.status_code, replayed.status_code)
        page = coded.get("/sign-in/code")
        unheld = TestClient(application, base_url="https://console.example", follow_redirects=False)
        unheld.cookies.set(web.SESSION_COOKIE, "0" * 43, domain="console.example")
        other = unheld.get("/sign-in/code")
        assert same_answer(page, other), (page.status_code, other.status_code)
        assert page.status_code != 200 or "alpha" not in page.text.lower()
    finally:
        s.close()
