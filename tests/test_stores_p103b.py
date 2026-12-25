"""ADR-0023 Amendment F (P10.3b): the review's rulings on P10.3 - an act opens its one customer's store and no other
(F-1); a key folder tied to the installation (F-2); destroy and a key not found (F-3); begun and a closing line (F-4);
refusal by the row's state and the console's word that it let go (F-5); destroyed rows out of the customers (F-6); the
shoulds (F-7); the export a record, never served (F-8); F-9's rulings; T-1 to T-5 (F-10). On SQLite and on each database
RAQIB2_TEST_DATABASES names. None skips."""

import json
import os
import threading
import time

import pytest
from cryptography.fernet import Fernet
from starlette.testclient import TestClient

import needs
import server_fixtures as fx
from raqib2 import cli
from raqib2.server import api, apart, report, store, web, words, removal
from test_server_web import clock  # noqa: F401 - the console's clock, replaced (a fixture)
from test_stores_p102 import PASSWORD, admin, tenant_of
from test_stores_p103 import said
from test_sso_console import lifted, provider  # noqa: F401 - the stand-in provider and the loopback lifted (fixtures)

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


def keyed(s, tenant, keys, factor):
    """The customer's own key made in the folder (its first sealing), its identifier kept."""
    web.app(s, factor_key=factor, keys=keys).console.seal_as([tenant, "x"], "a secret")
    return s.customer_key(tenant)


def own_lines(s, tenant):
    row = s._directory.customer_row(tenant)
    held = s.act_store(row)
    try:
        return [r["what"] for r in held.record(tenant, limit=store.BATCH)]
    finally:
        held.close()


def installation_lines(s):
    return [r["what"] for r in s.installation_record(limit=store.BATCH)]


def quiet(url, where, most=fx.HUNG):
    """G-5's second cause kept out of a test, never out of an act: before a destroy that follows other acts, wait until
    the server lists no backend on the customer's database but its autovacuum workers - read from the directory's
    database, so that the reading session is not one on the customer's. The act itself never waits (H-5)."""
    if store.kind(where) == "sqlite":
        return
    name = store._url(where).database
    engine = store._engine(url)
    try:
        end = time.monotonic() + most
        while True:
            with engine.connect() as c:
                n = c.execute(store.select(store.func.count()).select_from(store.ACTIVITY).where(
                    store.ACTIVITY.c.datname == name,
                    store.ACTIVITY.c.backend_type.is_distinct_from("autovacuum worker"))).scalar()
            if n == 0:
                return
            assert time.monotonic() < end, "a session stayed on the customer's database"
            time.sleep(0.05)
    finally:
        engine.dispose()


def let_go(url):
    """The console's timer's pass over the installation: it lets go of a detached store and says so (F-5)."""
    with store.open(url) as s:
        api.Timer(s).stores_tick(web.now())


# --- F-1: an act opens the directory and its one customer's store, no other ----------------------------------------

def test_an_act_opens_the_directory_and_its_one_customer_s_store_and_no_other(url, monkeypatch, out):
    with store.open(url) as s:
        a, b = tenant_of(s, "Alpha organisation"), tenant_of(s, "Beta organisation")
        b_url = fx.store_url(s, b)
        c = store.new_tenant_id()   # a third whose making did not end: no act of A's finishes it
        kept = ("store.db.stores/%s/raqib2.db" % c) if store.kind(url) == "sqlite" else b_url + "-none"
        s._directory.customer_put(c, "Gamma organisation", "gamma-organisation", kept, AT, state=store.BEING_MADE)
    opened = []
    real = store._engine

    def counted(given, *args, **kw):
        opened.append(str(given))
        return real(given, *args, **kw)
    monkeypatch.setattr(store, "_engine", counted)
    other = b if store.kind(url) == "sqlite" else store._url(b_url).database
    assert removal.detach(url, "alpha-organisation", said()) == removal.DONE if store.kind(url) == "sqlite" else True
    if store.kind(url) != "sqlite":   # on a database server --keys is required; an untied folder of the right owner
        folder = str(out / "k")
        os.mkdir(folder, 0o700)
        assert removal.detach(url, "alpha-organisation", said(), keys=folder) == removal.DONE
    assert removal.export(url, "alpha-organisation", "sqlite:///" + str(out / "a.db"), said(),
                          keys=None if store.kind(url) == "sqlite" else folder) == removal.DONE
    assert removal.attach(url, "alpha-organisation", said(),
                          keys=None if store.kind(url) == "sqlite" else folder) == removal.DONE
    assert opened and not [u for u in opened if other in u]   # B's store never opened by an act on A
    monkeypatch.setattr(store, "_engine", real)
    with store.open_acts(url) as s:
        assert s._directory.customer_row(c)["state"] == store.BEING_MADE   # not finished, nor touched
        assert s._directory.customer_row(b)["state"] == store.SERVING


# --- F-2: a key folder given is tied to the installation ----------------------------------------------------------

def test_a_key_folder_of_the_right_owner_and_mode_is_refused_unless_it_holds_a_key_the_directory_names(
        url, keys, tmp_path_factory):
    factor = Fernet.generate_key()
    stranger = tmp_path_factory.mktemp("not-the-installation-s")
    os.chmod(str(stranger), 0o700)
    with store.open(url) as s:
        a, b = tenant_of(s, "Alpha organisation"), tenant_of(s, "Beta organisation")
        assert removal.tie(s, a, keys) == removal.UNTIED   # no key named at all: by owner and mode alone, said
        keyed(s, b, keys, factor)   # B's key: the directory names one, for another customer than A
        assert removal.tie(s, a, keys) is None
        with pytest.raises(removal.Refusal, match="not the installation's key folder"):
            removal.tie(s, a, str(stranger))
        keyed(s, a, keys, factor)
        with pytest.raises(removal.Refusal, match="this customer"):
            removal.tie(s, a, str(stranger))
    got = said()
    assert removal.detach(url, "alpha-organisation", got, keys=str(stranger)) == removal.REFUSED
    assert "not the installation's key folder" in got.lines[-1]
    assert removal.detach(url, "alpha-organisation", said(), keys=keys) == removal.DONE
    with store.open_acts(url) as s:
        assert s._directory.customer_row(a)["state"] == store.DETACHED


def test_an_untied_key_folder_is_said_in_the_act_s_line(url, keys):
    with store.open(url) as s:
        a = tenant_of(s, "Alpha organisation")
    assert removal.detach(url, "alpha-organisation", said(), keys=keys) == removal.DONE
    with store.open_acts(url) as s:
        assert any(removal.UNTIED in w for w in own_lines(s, a))
        assert any(removal.UNTIED in w for w in installation_lines(s))


# --- F-3: destroy and a key not found -------------------------------------------------------------------------------

def test_destroy_is_refused_where_the_kept_key_s_file_is_not_in_the_folder_and_key_lost_says_so(url, keys):
    factor = Fernet.generate_key()
    with store.open(url) as s:
        a = tenant_of(s, "Alpha organisation")
        keyed(s, a, keys, factor)
        where = fx.store_url(s, a)
    assert removal.detach(url, "alpha-organisation", said(), keys=keys) == removal.DONE
    path = os.path.join(keys, a + web.KEY_SUFFIX)
    os.rename(path, path + ".aside")
    got = said()
    assert removal.destroy(url, "alpha-organisation", True, got, keys=keys, console_stopped=True) == removal.REFUSED
    assert "holds no key file of it" in got.lines[-1] or "this customer" in got.lines[-1]
    assert store.customer_holds(where, a) is True   # nothing removed
    got = said()   # H-1: its one key lost and no other key names the folder: refused, but for --keys-untied
    assert removal.destroy(url, "alpha-organisation", True, got, keys=keys, console_stopped=True,
                           key_lost=True) == removal.REFUSED
    assert "could not be tied to this installation" in got.lines[-1] and "names no key" not in got.lines[-1]
    got = said()
    assert removal.destroy(url, "alpha-organisation", True, got, keys=keys, console_stopped=True,
                           key_lost=True, keys_untied=True) == removal.DONE
    text = "\n".join(got.lines)
    assert removal.KEY_LOST_SAID in text and removal.KEY_SAID not in text
    assert os.path.exists(path + ".aside")   # never looked for, never deleted
    with store.open_acts(url) as s:
        line = installation_lines(s)[-1]
        assert "--key-lost" in line and "its key's file" not in line


# --- F-4: begun, then a closing line; a failed step says what changed -------------------------------------------------

def test_each_act_writes_begun_then_its_closing_line_and_a_failed_step_says_what_changed(url, keys, out,
                                                                                         monkeypatch):
    with store.open(url) as s:
        a = tenant_of(s, "Alpha organisation")
    monkeypatch.setattr(store.Stores, "detach", lambda self, tenant, at: False)   # the row's write fails
    got = said()
    assert removal.detach(url, "alpha-organisation", got, keys=keys) == removal.FAILED
    assert "FAILED at its directory's row" in got.lines[-1]
    monkeypatch.undo()
    with store.open_acts(url) as s:
        mine = own_lines(s, a)
        assert any("detach begun" in w for w in mine) and any(
            "detach failed by" in w and "at its directory's row" in w for w in mine)
        assert not any("detach done" in w for w in mine)
        assert s._directory.customer_row(a)["state"] == store.SERVING
    assert removal.detach(url, "alpha-organisation", said(), keys=keys) == removal.DONE

    def refused_mark(target):
        raise store.StoreError("the mark could not be written")
    monkeypatch.setattr(store, "export_marked", refused_mark)   # the export fails at its mark
    to = out / "failed.db"
    got = said()
    assert removal.export(url, "alpha-organisation", "sqlite:///" + str(to), got, keys=keys) == removal.FAILED
    assert not to.exists() and not os.path.exists(str(to) + removal.MANIFEST_END)
    assert "file and its manifest are removed" in got.lines[-1]
    monkeypatch.undo()
    with store.open_acts(url) as s:
        assert any("export failed by" in w and "at its mark" in w for w in own_lines(s, a))

    def refused_row(self, tenant, at):
        raise store.StoreError("the directory refused")
    monkeypatch.setattr(store.Stores, "destroyed", refused_row)   # the destroy fails at its row, after its store
    got = said()
    assert removal.destroy(url, "alpha-organisation", True, got, keys=keys, console_stopped=True) == removal.FAILED
    monkeypatch.undo()
    with store.open_acts(url) as s:
        line = installation_lines(s)[-1]
        assert "destroy failed: at its directory's row" in line and "removed by this run: its store" in line
        assert "its own record holds no closing line" in line
        assert not any("destroyed by" in w for w in installation_lines(s))   # never said as done
    got = said()   # H-2: the store this run's first removed is not found again: --store-gone, and none said removed
    assert removal.destroy(url, "alpha-organisation", True, got, keys=keys, console_stopped=True) == removal.REFUSED
    assert "no store of it is found" in got.lines[-1]
    got = said()
    assert removal.destroy(url, "alpha-organisation", True, got, keys=keys, console_stopped=True,
                           store_gone=True) == removal.DONE
    assert "its store's file" not in "\n".join(got.lines) and "its store's tables" not in "\n".join(got.lines)


def test_customer_key_judges_the_last_break_glass_before_any_key_is_made_and_refuses_with_nothing_changed(url, keys):
    factor = Fernet.generate_key()
    with store.open(url) as s:
        a = tenant_of(s, "Alpha organisation")
        admin(s, a, "alpha-admin")
    value = Fernet(Fernet.generate_key()).encrypt(json.dumps([[a, "alpha-admin"], "LOST"]).encode()).decode()
    fx.tamper(url, lambda st: st.update(st.ACCOUNTS).where(st.ACCOUNTS.c.tenant == a).values(factor_key=value))
    with store.open(url) as s:
        web.app(s, factor_key=factor, keys=keys)   # a key finding: sealed, no key of its own
    real = store.Store.sealed_put

    def glass(self, tenant, changes, at, entry, judge=False):
        if judge:
            raise store.BreakGlass("single sign-on is on and this would leave no break-glass administrator")
        return real(self, tenant, changes, at, entry, judge)
    store.Store.sealed_put = glass
    try:
        got = said()
        assert removal.customer_key(url, "alpha-organisation", keys, clear=True, undone=True,
                                    say=got) == removal.REFUSED
    finally:
        store.Store.sealed_put = real
    assert "sso-off" in got.lines[-1]
    assert not os.path.exists(os.path.join(keys, a + web.KEY_SUFFIX))   # no key made
    with store.open_acts(url) as s:
        assert s.customer_key(a) is None and not any("cleared" in w for w in own_lines(s, a))


# --- F-5: by the row's state; the console's word that it let go; destroy waits for it -----------------------------------

def test_from_the_detach_every_road_reading_the_row_refuses_and_destroy_waits_for_the_console_s_word(url, keys,
                                                                                                   clock, capsys):
    from test_server_provider import provider_installation
    from test_server_web import escaped
    p = provider_installation(url, clock, capsys)
    s, op = p["store"], p["op"]
    try:
        beta = tenant_of(s, "Beta organisation")
        assert s.tenant(beta) is not None   # the console holds its store open
        assert removal.detach(url, "beta-organisation", said(), keys=keys) == removal.DONE
        form = fx.FORM.search(op.get("/provider").text).group(1)
        refused = op.post("/provider", data={"form": form, "act": "enter", "role": "auditor", "tenant": beta})
        assert refused.status_code == 409 and escaped(words.CUSTOMER_REMOVED) in refused.text   # by the row
        with pytest.raises(store.Removed):
            s._directory.bind(store.digest_of("x"), "op-one", beta, "auditor", None)
        got = said()   # the console has not passed: no word that it let go
        assert removal.destroy(url, "beta-organisation", True, got, keys=keys) == removal.REFUSED
        assert "let go of its store" in got.lines[-1]
        assert cli.main(["server", "stores", "--db", url, "--check"]) == 0
        assert "no console has written that it let go" in capsys.readouterr().out
        api.Timer(s).stores_tick(web.now())   # the slow timer's pass, at last
        assert store.let_go_at(s._directory.customer_row(beta)["why"]) is not None
        assert cli.main(["server", "stores", "--db", url, "--check"]) == 0
        assert "the console let go of it at" in capsys.readouterr().out
        quiet(url, fx.store_url(s, beta))   # H-7: the engines just closed are not a false red (G-5's second cause)
        assert removal.destroy(url, "beta-organisation", True, said(), keys=keys) == removal.DONE
    finally:
        s.close()


def test_destroy_is_refused_while_another_session_is_on_the_customer_s_database(url, keys):
    with store.open(url) as s:
        a = tenant_of(s, "Alpha organisation")
        where = fx.store_url(s, a)
    assert removal.detach(url, "alpha-organisation", said(), keys=keys) == removal.DONE
    let_go(url)
    quiet(url, where)   # H-7: nobody else on it before the one session the test holds
    held = store._engine(where, customer=True) if store.kind(url) != "sqlite" else None
    connection = held.connect() if held is not None else None
    try:
        got = said()
        expected = removal.REFUSED if held is not None else removal.DONE
        assert removal.destroy(url, "alpha-organisation", True, got, keys=keys) == expected
        if held is not None:
            assert "another session" in got.lines[-1]
    finally:
        if connection is not None:
            connection.close()
            held.dispose()
    if held is not None:
        quiet(url, where)   # H-7: the connection just closed is not a false red (G-5's second cause)
        assert removal.destroy(url, "alpha-organisation", True, said(), keys=keys) == removal.DONE


def test_destroy_unbinds_every_operator_s_session_bound_to_the_customer(url, keys):
    with store.open(url) as s:
        a = tenant_of(s, "Alpha organisation")
    assert removal.detach(url, "alpha-organisation", said(), keys=keys) == removal.DONE
    with store.open_acts(url) as s:   # a binding made in the window, before the rule held: written by hand
        s._directory.provider_add(store.digest_of("p"), AT)
    fx.tamper(url, lambda st: st.insert(st.OPERATOR_SESSIONS).values(
        digest=store.digest_of("s"), operator="op-one", operator_key=store.name_key("op-one"), form="f" * 43,
        made=AT, used=AT, pending=0, tenant=a, role="auditor", reason=None))
    assert removal.destroy(url, "alpha-organisation", True, said(), keys=keys, console_stopped=True) == removal.DONE
    with store.open_acts(url) as s:
        assert s._directory.bound_to(store.digest_of("s")) is None


# --- F-6: destroyed rows are no customers ----------------------------------------------------------------------------

def test_destroyed_rows_are_out_of_the_paging_the_report_and_the_plain_count_and_listed_apart(url, clock, capsys):
    from test_server_provider import provider_installation
    p = provider_installation(url, clock, capsys)
    s, op = p["store"], p["op"]
    try:
        beta = tenant_of(s, "Beta organisation")
        delta = tenant_of(s, "Delta organisation")
        assert s.detach(delta, AT)   # a detached row: said, never read, never a nought
        for i in range(web.PROVIDER_PAGE + 1):   # rows alone, made and destroyed in the directory
            t = store.new_tenant_id()
            s._directory.customer_put(t, "Gone %02d" % i, "gone-%02d" % i, "x", AT)
            assert s.detach(t, AT) and s.destroyed(t, AT)
        page = op.get("/provider")
        assert page.status_code == 200 and "Beta organisation" in page.text and "Alpha organisation" in page.text
        assert words.DESTROYED_APART in page.text and 'href="/provider?after=' not in page.text
        assert len(s.directory(limit=store.BATCH)) == 3 and len(s.destroyed_rows()) == web.PROVIDER_PAGE + 1
        now = web.now()
        made = report.provider_made(s, report.provider_span("day", now[:10], "", "", "UTC", 0, store.millis(now)),
                                    store.millis(now), "op-one@provider", now)
        rows = made["tables"][0]["rows"]
        assert beta in made["read"] and delta not in made["read"] and len(rows) == 3 and made["others"] == 0
        assert [r[-1] for r in rows if r[0] == "Delta organisation"] == [words.customer_detached(AT, None)]
    finally:
        s.close()


def test_an_installation_whose_one_organisation_was_destroyed_and_another_added_is_plain_again(url):
    with store.open(url) as s:
        a = tenant_of(s, "Alpha organisation")
        assert s.detach(a, AT) and s.destroyed(a, AT)
        b = tenant_of(s, "Beta organisation")
        console = web.app(s).console
        assert s.tenant_signing(None) == b and console.plain()
        s.finding(store.KEY_KIND, b, "key missing", AT)
        seat = web.Seat(b, "Beta organisation", "beta-admin", "administrator", "f" * 43, "d" * 64,
                        suffix="beta-organisation")
        assert console.own_findings(seat)   # its findings have their reader


# --- F-7: the shoulds --------------------------------------------------------------------------------------------------

def test_destroy_refuses_a_store_that_is_not_this_customer_s_alone_and_names_a_server_s_database(url, keys):
    with store.open(url) as s:
        a, b = tenant_of(s, "Alpha organisation"), tenant_of(s, "Beta organisation")
        a_url, b_url = fx.store_url(s, a), fx.store_url(s, b)
    assert removal.detach(url, "alpha-organisation", said(), keys=keys) == removal.DONE
    if store.kind(url) == "sqlite":   # S-1: B's file in A's place
        a_path, b_path = store._url(a_url).database, store._url(b_url).database
        os.rename(a_path, a_path + ".aside")
        os.link(b_path, a_path)
        got = said()
        assert removal.destroy(url, "alpha-organisation", True, got, keys=keys, console_stopped=True) == removal.REFUSED
        assert "not its own store alone" in got.lines[-1] and os.path.exists(b_path)
        os.unlink(a_path)
        os.rename(a_path + ".aside", a_path)
    got = said()
    assert removal.destroy(url, "alpha-organisation", True, got, keys=keys, console_stopped=True) == removal.DONE
    if store.kind(url) != "sqlite":   # S-2: named, as to be dropped - never as dropped
        named = store.named(a_url)
        assert any(named in line and "is to be dropped at the machine" in line for line in got.lines)
        assert "@" not in named.split(" on ")[-1]
        with store.open_acts(url) as s:
            assert named in installation_lines(s)[-1]


def test_an_export_is_refused_inside_the_state_a_stores_folder_or_the_key_folder(tmp_path, keys):
    url = fx.sqlite_url(tmp_path)
    with store.open(url) as s:
        tenant_of(s, "Alpha organisation")
    for place in (tmp_path / "x.db", tmp_path / "store.db.stores" / "x.db", os.path.join(keys, "x.db")):
        got = said()
        assert removal.export(url, "alpha-organisation", "sqlite:///" + str(place), got, keys=keys) == removal.REFUSED
        assert "inside" in got.lines[-1] and not os.path.exists(str(place))


@needs.owners
def test_the_key_s_command_reads_a_key_given_after_the_owner_check_and_says_its_after_by_kind(tmp_path, keys,
                                                                                            monkeypatch):
    url = fx.sqlite_url(tmp_path)
    with store.open(url) as s:
        tenant_of(s, "Alpha organisation")
    read = []
    real = web.factor_key_read
    monkeypatch.setattr(web, "factor_key_read", lambda path: read.append(path) or real(path))
    me = os.geteuid()
    monkeypatch.setattr(os, "geteuid", lambda: me + 1)
    got = said()
    assert removal.customer_key(url, "alpha-organisation", keys, reseal_from=str(tmp_path / "given.key"),
                                say=got) == removal.REFUSED
    assert read == [] and "owner" in got.lines[-1]


def test_sealed_fields_page_through_every_account(url, monkeypatch):
    monkeypatch.setattr(store, "BATCH", 3)
    with store.open(url) as s:
        a = tenant_of(s, "Alpha organisation")
        for i in range(7):
            admin(s, a, "admin-%d" % i)
    fx.tamper(url, lambda st: st.update(st.ACCOUNTS).where(st.ACCOUNTS.c.tenant == a).values(
        factor_key=fx.SEALED_KEY))
    with store.open(url) as s:
        assert len(s.sealed_fields(a)) == 7
        console = web.app(s, factor_key=Fernet.generate_key()).console
        assert console.sealed_kinds(a, None) == {"f": 7}   # T-3: the console's reading too


def test_stores_check_says_a_destroyed_customer_s_left_folder_and_a_failure_to_read_the_destroyed(tmp_path, capsys,
                                                                                                  monkeypatch):
    url = fx.sqlite_url(tmp_path)
    with store.open(url) as s:
        a = tenant_of(s, "Alpha organisation")
        folder = os.path.dirname(store._url(fx.store_url(s, a)).database)
    assert removal.detach(url, "alpha-organisation", said()) == removal.DONE
    assert removal.destroy(url, "alpha-organisation", True, said(), console_stopped=True) == removal.DONE
    os.mkdir(folder, 0o700)   # a folder left by hand where the destroyed one's was
    assert cli.main(["server", "stores", "--db", url, "--check"]) == 1
    printed = capsys.readouterr().out
    assert "a destroyed customer's folder is left" in printed and "destroyed on " in printed

    def unread(given):
        raise store.StoreError("not read")
    monkeypatch.setattr(store, "directory_destroyed", unread)
    os.rmdir(folder)
    assert cli.main(["server", "stores", "--db", url, "--check"]) == 1
    assert "destroyed customers' rows cannot be read" in capsys.readouterr().err


# --- F-8: the export is a record, never served ------------------------------------------------------------------------

def test_the_export_carries_no_verifier_credential_or_token_digest_and_is_never_served(url, tmp_path, out, keys):
    with store.open(url) as s:
        filled = fx.fill(s, tmp_path, "alpha")
        a = filled["tenant"]
        admin(s, a, "alpha-admin")
        mark = s.tenant(a)["suffix"]
        held = s.account(a, "alpha-admin")
        token, _id = __import__("test_reading").made_token(s, a)
    to = out / "e.db"
    got = said()
    assert removal.export(url, mark, "sqlite:///" + str(to), got, keys=keys) == removal.DONE
    manifest = removal.manifest_of(str(to))
    assert oct(os.stat(str(to) + removal.MANIFEST_END).st_mode & 0o777) == "0o600"
    assert manifest["mark"] == store.EXPORT_MARK
    assert manifest["not_carried"]["verifiers"]["count"] == 1 and manifest["not_carried"]["tokens"]["count"] == 1
    assert manifest["not_carried"]["credentials"]["count"] == 1 and manifest["not_carried"]["read_tokens"]["count"] == 1
    bytes_ = to.read_bytes()
    for secret in (held["digest"], filled["token"], store.digest_of("alpha secret")):
        assert secret.encode("ascii") not in bytes_
    with pytest.raises(store.Marked):   # never opened as a store to serve
        store._customer_open("sqlite:///" + str(to), a)
    copied = store._customer_open("sqlite:///" + str(to), a, marks=(store.EXPORT_MARK,))
    try:
        assert copied.account(a, "alpha-admin")["digest"] == "" and copied.copy_rows(a, "read_tokens")[0]["ended"] is not None
        assert copied.copy_count(a, "tokens") == 0
    finally:
        copied.close()
    manifest_digest = __import__("hashlib").sha256((to.parent / (to.name + removal.MANIFEST_END)).read_bytes()).hexdigest()
    assert any(manifest_digest in line for line in got.lines)   # its own SHA-256 said on the terminal


def test_the_export_carries_sealed_fields_sealed_and_no_key_s_bytes(url, keys, out):
    factor = Fernet.generate_key()
    with store.open(url) as s:
        a = tenant_of(s, "Alpha organisation")
        admin(s, a, "alpha-admin")
        console = web.app(s, factor_key=factor, keys=keys).console
        sealed = console.seal_as([a, "alpha-admin"], "ALPHAKEYBASE32")
    fx.tamper(url, lambda st: st.update(st.ACCOUNTS).where(st.ACCOUNTS.c.tenant == a).values(factor_key=sealed))
    to = out / "k.db"
    assert removal.export(url, "alpha-organisation", "sqlite:///" + str(to), said(), keys=keys) == removal.DONE
    held = to.read_bytes()
    assert sealed.encode("ascii") in held   # still sealed, as held
    for name in os.listdir(keys):
        with open(os.path.join(keys, name), "rb") as handle:
            assert handle.read().strip() not in held   # no key's bytes
    assert b"ALPHAKEYBASE32" not in held


def test_the_key_s_command_refuses_a_foreign_key_file_and_a_part_reseal_keeps_the_finding_open(url, keys, tmp_path):
    factor = Fernet.generate_key()
    given = tmp_path / "given.key"
    given.write_bytes(factor + b"\n")
    os.chmod(str(given), 0o600)
    with store.open(url) as s:
        a = tenant_of(s, "Alpha organisation")
        for name in ("one", "two"):
            admin(s, a, name)
    one = Fernet(factor).encrypt(json.dumps([[a, "one"], "ONE"]).encode()).decode()
    two = Fernet(Fernet.generate_key()).encrypt(json.dumps([[a, "two"], "TWO"]).encode()).decode()
    fx.tamper(url, lambda st: st.update(st.ACCOUNTS).where(st.ACCOUNTS.c.tenant == a, st.ACCOUNTS.c.name == "one")
              .values(factor_key=one))
    fx.tamper(url, lambda st: st.update(st.ACCOUNTS).where(st.ACCOUNTS.c.tenant == a, st.ACCOUNTS.c.name == "two")
              .values(factor_key=two))
    with store.open(url) as s:
        web.app(s, factor_key=factor, keys=keys)   # sealed no key f2
    got = said()
    assert removal.customer_key(url, "alpha-organisation", keys, reseal_from=str(given), say=got) == removal.FAILED
    assert "the finding stays open" in got.lines[-1]
    with store.open(url) as s:
        console = web.app(s, factor_key=factor, keys=keys).console
        assert console.unseal_as([a, "one"], s.account(a, "one")["factor_key"]) == "ONE"   # the part resealed
        assert s.account(a, "two")["factor_key"] == two
        assert [f["why"] for f in s.installation_findings() if f["tenant"] == a] == ["key unopened f1"]
        assert any("resealed from a key given done" in w for w in own_lines(s, a))
    path = os.path.join(keys, a + web.KEY_SUFFIX)
    os.unlink(path)
    web.factor_key_make(path)   # a foreign key in its place
    got = said()
    assert removal.customer_key(url, "alpha-organisation", keys, clear=True, undone=True, say=got) == removal.REFUSED
    assert "another identifier" in got.lines[-1]
    with store.open_acts(url) as s:
        assert two in [f["value"] for f in s.sealed_fields(a)]   # refused: nothing cleared


def test_a_detached_customer_s_enrolment_and_first_run_get_the_one_refusal(url, keys):
    with store.open(url) as s:
        a = tenant_of(s, "Alpha organisation")
        s.token_add(a, store.digest_of("t" * 43), fx.at(59, 59), 1, fx.at(0), ("x", "a token"))
        at = web.now()
        s.customer_code_make(a, store.digest_of("y" * 32), at, web.written(web.seconds(at) + 3600), ("op", "a code"))
    assert removal.detach(url, "alpha-organisation", said(), keys=keys) == removal.DONE
    with store.open(url) as s:
        application = web.app(s, origin="https://console.example")
        c = TestClient(application, base_url="https://console.example", follow_redirects=False,
                       client=("192.0.2.40", 50000))
        body = json.dumps({"name": "a.example", "system": "linux", "engine": fx.ENGINE_VERSION}).encode("ascii")
        held = c.post("/api/v1/enrol", content=body, headers={"authorization": "Bearer %s.%s" % (a, "t" * 43)})
        other = c.post("/api/v1/enrol", content=body, headers={"authorization": "Bearer %s.%s" % (
            store.new_tenant_id(), "t" * 43)})
        assert (held.status_code, held.text) == (other.status_code, other.text) and held.status_code != 200

        def form(path):
            return fx.FORM.search(c.get(path).text).group(1)
        first = c.post("/first-run", data={"form": form("/first-run"), "code": "%s.%s" % (a, "y" * 32),
                                           "name": "someone", "password": PASSWORD, "again": PASSWORD})
        stranger = c.post("/first-run", data={"form": form("/first-run"), "code": "%s.%s" % (
            store.new_tenant_id(), "y" * 32), "name": "someone", "password": PASSWORD, "again": PASSWORD})
        assert first.status_code == stranger.status_code == 403
        assert s.accounts(a) == []


# --- F-9 ----------------------------------------------------------------------------------------------------------------

def test_destroy_removes_the_sign_in_counts_kept_under_its_suffix_and_a_new_customer_takes_it_clean(url, keys):
    with store.open(url) as s:
        a = tenant_of(s, "Alpha organisation")
        admin(s, a, "alpha-admin")
        cred = __import__("test_stores_p103").credential(s, a, "alpha")
        web.app(s, factor_key=Fernet.generate_key(), keys=keys)   # the installation's counts' key, as a console takes it
        judge = lambda side, failed, last: 0   # noqa: E731
        s.attempt("192.0.2.30", "alpha-organisation", "alpha-admin", AT, AT, judge)
        key = s._directory.attempt_keys_of("alpha-organisation", "alpha-admin")[0]
    assert removal.detach(url, "alpha-organisation", said(), keys=keys) == removal.DONE
    assert removal.destroy(url, "alpha-organisation", True, said(), keys=keys, console_stopped=True) == removal.DONE
    with store.open(url) as s:
        engine = s._directory._engine
        with engine.connect() as c:
            assert c.execute(store.select(store.ATTEMPTS.c.key).where(store.ATTEMPTS.c.key == key)).first() is None
        b = tenant_of(s, "Beta organisation", suffix="alpha-organisation")   # the freed suffix taken again
        application = web.app(s, origin="https://console.example")
        c_ = TestClient(application, base_url="https://console.example", client=("192.0.2.31", 50000))
        beat = c_.post("/api/v1/beat", content=b"{}", headers={"authorization": "Bearer " + cred})
        assert beat.status_code not in (200, 400) and s.tenant(b)["suffix"] == "alpha-organisation"


def test_a_detached_customer_s_findings_are_apart_and_upgrade_leaves_its_store_unless_named(tmp_path, capsys):
    url = fx.sqlite_url(tmp_path)
    with store.open(url) as s:
        a = tenant_of(s, "Alpha organisation")
        tenant_of(s, "Beta organisation")
        s.finding(store.KEY_KIND, a, "key missing", AT)
    assert removal.detach(url, "alpha-organisation", said()) == removal.DONE
    assert cli.main(["server", "stores", "--db", url, "--check"]) == 0   # Q-6: not counted while detached
    printed = capsys.readouterr().out
    assert "open findings of detached customers" in printed
    with store.open_acts(url) as s:
        a_url = s.where(s._directory.customer_row(a))
    fx.older(a_url, store.VERSION - 1)
    assert cli.main(["server", "upgrade-store", "--db", url, UNDONE]) == 0
    assert "detached - its store is left as it is" in capsys.readouterr().out
    assert fx.form_of(a_url) == store.VERSION - 1
    got = said()
    assert removal.attach(url, "alpha-organisation", got) == removal.REFUSED
    assert "older form" in got.lines[-1] and "--detached alpha-organisation" in got.lines[-1]
    assert cli.main(["server", "upgrade-store", "--db", url, UNDONE, "--detached", "alpha-organisation"]) == 0
    assert fx.form_of(a_url) == store.VERSION
    with store.open_acts(url) as s:
        assert any("move forward of its detached store begun" in w for w in installation_lines(s))
        assert any("move forward done" in w for w in own_lines(s, a))
    assert removal.attach(url, "alpha-organisation", said()) == removal.DONE
    assert cli.main(["server", "stores", "--db", url, "--check"]) == 1   # attached: its finding counts again


UNDONE = "--cannot-be-undone"


def test_an_agent_of_a_detached_customer_keeps_its_place_and_sends_after_the_attach(url, tmp_path, clock, keys):
    from test_ingest import console_of, enrolled, make_token, write, alarms
    s, tenant, application, c = console_of(url)
    try:
        _got, token = make_token(c)
        one, events = enrolled(tmp_path, application, token)
        first = write(events, clock, "alpha-run")
        assert one.run(once=True) == 0
        assert removal.detach(url, "alpha-organisation", said(), keys=keys) == removal.DONE
        s.removed_let_go(web.now())
        clock.t += 5
        more = write(events, clock, "alpha-run-2")
        one.run(once=True)   # told unknown: its lines kept on the endpoint, its place with them
        assert len(s.events(tenant, endpoint="alpha-laptop.example")) == 0   # read through the store of no tenant
        assert removal.attach(url, "alpha-organisation", said(), keys=keys) == removal.DONE
        s.removed_let_go(web.now())
        assert one.run(once=True) == 0
        kept = [r["line"] for r in s.events(tenant, endpoint="alpha-laptop.example", limit=1000)]
        assert kept == alarms(first + more)
    finally:
        s.close()


# --- F-10 ---------------------------------------------------------------------------------------------------------------

def test_the_provider_s_late_reads_never_keep_the_timer_from_beginning_and_a_pass_not_begun_has_its_word(monkeypatch):
    monkeypatch.setattr(apart, "LATE_MOST", 1)
    reads, clock_, gate = apart.Apart(), fx.own_clock(monkeypatch), fx.Gate()   # S-1: the test's own clock and gate
    assert reads.each("page", ["a" * 32], lambda t: clock_.moved(0.2) or gate.wait(), 0.1)["a" * 32][0] == apart.LATE
    assert reads.each("report", ["b" * 32], lambda t: t, 1)["b" * 32][0] == apart.CROWDED   # the provider's family
    assert reads.each("timer", ["c" * 32], lambda t: t, 1)["c" * 32][0] == apart.DONE   # the timer's: its own count
    gate.set()
    assert store.WHY["not begun"].startswith("the timer's pass of it could not begin")


def test_a_reading_s_line_whose_deadline_fell_before_it_was_kept_is_undone(url, monkeypatch):
    """F-10 (T-1), H-7: the order held without sleeping - the deadline is made to fall just after the line's own
    statement is given, so a check read before the line would pass it and only the check after it undoes it."""
    with store.open(url) as s:
        a = tenant_of(s, "Alpha organisation")
        held = fx.store_of(s, a)
        written = threading.Event()

        def heard(conn, cursor, statement, params, context, many):
            if statement.lstrip().upper().startswith("INSERT") and "record" in statement.lower():
                written.set()
        store.sa_event.listen(held._engine, "before_cursor_execute", heard)
        monkeypatch.setattr(apart, "in_time", lambda: not written.is_set())
        try:
            got = apart.Apart().each("report", [a], lambda t: s.record_daily(
                t, "op-one@provider", words.PROVIDER_READ + " x", web.now(), words.PROVIDER_READ), 60)
        finally:
            store.sa_event.remove(held._engine, "before_cursor_execute", heard)
        assert written.is_set() and got[a][0] == apart.FAULT   # I-7: the one result the code gives (Late)
        assert not [r for r in s.record(a, limit=store.BATCH) if r["what"].startswith(words.PROVIDER_READ)]


def test_readme_says_the_rulings_of_amendment_f():
    with open(os.path.join(ROOT, "README.md"), encoding="utf-8") as handle:
        flat = " ".join(handle.read().split())
    for words_ in ("it does not defend against the database's own administrator", "--key-lost", "--console-stopped",
                   "a count of seconds is not evidence", "keeps its place while the engine's file holds the lines",
                   "upgrade-store --detached SUFFIX", "whole database server stopped is NOT measured",
                   "export is a record, not a store", "password verifiers", "not counted in its ending while it is detached"):
        assert words_ in flat, words_
    with open(os.path.join(ROOT, "packaging", "linux", "uninstall.sh"), encoding="utf-8") as handle:
        assert "each customer's own database" in handle.read()


FORM_VALUE = __import__("re").compile(r'value="[A-Za-z0-9_-]{20,}"')


def same_answer(one, other):
    """Status and body alike, but for the per-request form value a page carries."""
    return one.status_code == other.status_code and FORM_VALUE.sub("", one.text) == FORM_VALUE.sub("", other.text)


@pytest.mark.parametrize("how", ["not served", "busy"])
def test_the_return_road_with_its_binding_and_the_password_road_answer_as_a_suffix_not_held(
        url, clock, provider, lifted, monkeypatch, how):
    """F-10 (T-4): the return is made with its binding cookie, so that it reaches the store; its answer, and the
    password's, are compared - status and body - with the answer a suffix not held gets."""
    from test_sso_console import installation, started, back
    monkeypatch.setattr(web, "FREE_ATTEMPTS", 60)
    p = installation(url, clock, provider)
    s, tenant = p["store"], p["tenant"]
    try:
        c, query = started(p["app"])   # its binding cookie set by the start
        assert c.cookies.get(web.BINDING_COOKIE)
        answer = provider.give(query, preferred_username="person@sign-in.example")
        fault = store.NotServed if how == "not served" else store.Busy
        for name in ("account", "sso", "session", "sso_pending_take", "accounts", "account_by_provider_name"):
            real = getattr(store.Store, name)

            def turned(self, *args, _real=real, **kw):
                if args and args[0] == tenant:
                    raise fault("turned while answered")
                return _real(self, *args, **kw)
            monkeypatch.setattr(store.Store, name, turned)
        returned = back(c, answer)
        stranger = TestClient(p["app"], base_url="https://console.example", follow_redirects=False)
        stranger.cookies.set(web.BINDING_COOKIE, c.cookies.get(web.BINDING_COOKIE), domain="console.example",
                             path=web.BINDING_PATH)
        replayed = back(stranger, dict(answer, state="0" * 43))   # a return no start of a held suffix made
        assert returned.status_code != 503 and same_answer(returned, replayed), (returned.status_code,
                                                                                  replayed.status_code)

        def password(typed):
            fresh = TestClient(p["app"], base_url="https://console.example", follow_redirects=False)
            page = fresh.get("/sign-in/local")
            return fresh.post("/sign-in/local", data={"form": fx.FORM.search(page.text).group(1), "name": typed,
                                                      "password": PASSWORD})
        held, unheld = password("alpha-admin@alpha-organisation"), password("alpha-admin@not-held")
        assert held.status_code == unheld.status_code == 403   # the same page, but for the name typed, given back
        assert FORM_VALUE.sub("", held.text).replace("alpha-admin@alpha-organisation", "NAME") == FORM_VALUE.sub(
            "", unheld.text).replace("alpha-admin@not-held", "NAME")
    finally:
        s.close()
