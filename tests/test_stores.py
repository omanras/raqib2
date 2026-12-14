"""ADR-0023 (D-10), P10.1: each customer's store its own - the directory, the router and a store's one tenant; the
temporary tables in memory and the marker test; the acts across two stores, each failed between its writes; the
engines' bounds; the split, the move over many, a store not served; and of P9.1b (ADR-0022 B-2, Q-9) a provider's
silence, a finding of a kind of its own. On SQLite and on each database RAQIB2_TEST_DATABASES names (a database
for each customer, made by the tests on its server). None skips."""

import base64
import json
import os
import shutil
import threading

import pytest
from cryptography.fernet import Fernet
from starlette.testclient import TestClient

import server_fixtures as fx
import test_sso_store
from raqib2 import cli
from raqib2.server import api, case, copy, reading, report, store, web, words

AT = "2026-11-28T10:00:00.000Z"


@pytest.fixture(params=fx.PARAMS, ids=fx.IDS)
def url(request, tmp_path):
    yield from fx.database(request.param, tmp_path)


def tenant_of(s, name, at=AT, **kw):
    tenant = store.new_tenant_id()
    s.tenant_add(tenant, name, at, **kw)
    return tenant


def held_in(url_, text):
    """Whether any row of any table the database at url_ holds carries text (read by the tests' own engine)."""
    engine = store._engine(url_)
    try:
        with engine.connect() as c:
            for name in store.inspect(engine).get_table_names():
                table = store.Table(name, store.MetaData(), autoload_with=c)
                for row in c.execute(store.select(table)):
                    for value in row:
                        if isinstance(value, (bytes, memoryview)):
                            value = bytes(value).decode("utf-8", "replace")
                        if isinstance(value, str) and text in value:
                            return True
    finally:
        engine.dispose()
    return False


# --- 1. the directory, the router, a store's one tenant (decisions 1, 2, 5, 9) -----------------------------------

def test_a_customer_s_store_refuses_every_call_of_another_tenant_every_public_method_walked(url):
    """Decision 5 (T-6): every public method of a tenant, made of A's own store with B's tenant, is refused before
    anything is read or written; every method of the installation's is refused by a customer's store, and every
    method of a tenant's by the directory. Every public method of the store is one of the three lists."""
    with store.open(url) as s:
        a, b = tenant_of(s, "Alpha organisation"), tenant_of(s, "Beta organisation")
        s.record_add(a, "alpha-admin", "alpha act", AT)
        own, before = s._store_of(a), s.record(a)
        for name in store.TENANT_FIRST:
            with pytest.raises(store.Elsewhere, match="another organisation"):
                getattr(own, name)(b)
            with pytest.raises(store.Elsewhere):
                getattr(own, name)(tenant=b)
        for name in store.INSTALLATION + store.COPY_OWN + store.DIRECTORY_SIDE:
            with pytest.raises(store.Elsewhere, match="installation's"):
                getattr(own, name)()
        for name in store.TENANT_FIRST:
            with pytest.raises(store.Elsewhere, match="directory"):
                getattr(s._directory, name)(a)
        assert s.record(a) == before and s.record(b) == []
        public = {n for n, v in vars(store.Store).items() if callable(v) and not n.startswith("_")} - {"close"}
        assert public == set(store.TENANT_FIRST) | set(store.INSTALLATION) | set(store.COPY_OWN) | set(
            store.DIRECTORY_SIDE)
        assert not set(store.TENANT_FIRST) & set(store.INSTALLATION)
        for name in store.TENANT_FIRST + store.INSTALLATION + store.DIRECTORY_SIDE + store.COPY_OWN:
            assert callable(getattr(s, name)), name   # the router answers every one


def test_every_call_goes_to_its_customer_s_own_store_and_a_tenant_not_named_finds_nothing(url, tmp_path):
    with store.open(url) as s:
        a = fx.fill(s, tmp_path, "alpha")
        b = fx.fill(s, tmp_path, "beta", minute=1)
        urls = {t["tenant"]: fx.store_url(s, t["tenant"]) for t in (a, b)}
        assert len(set(urls.values()) | {url}) == 3   # a store of each one's own, and the directory apart
        if store.kind(url) == "sqlite":
            for t in (a, b):
                assert urls[t["tenant"]] == "sqlite:///" + str(tmp_path / "store.db.stores" / t["tenant"] / "raqib2.db")
                assert oct(os.stat(str(tmp_path / "store.db.stores" / t["tenant"])).st_mode & 0o777) == "0o700"
        stranger = store.new_tenant_id()   # named by no directory: answered as before, nothing made for it
        assert s.account(stranger, "alpha-admin") is None and s.tenant(stranger) is None and s.endpoints(stranger) == []
        with pytest.raises(store.Unknown):
            s.record_add(stranger, "who", "nothing", AT)
        with pytest.raises(store.StoreError):
            s.record("not a tenant")
    for mine, other in ((a, b), (b, a)):
        own = urls[mine["tenant"]]
        assert held_in(own, "%s act one" % mine["word"]) and not held_in(own, "%s act" % other["word"])
        assert not held_in(own, other["tenant"])
        assert set(fx.held_tables(own)) == {t.name for t in store.metadata.sorted_tables}
    assert not held_in(url, "alpha act") and not held_in(url, "beta act")
    assert set(fx.held_tables(url)) == set(store.DIRECTORY_TABLES)
    if store.kind(url) == "sqlite":
        assert sorted(os.listdir(str(tmp_path / "store.db.stores"))) == sorted([a["tenant"], b["tenant"]])
        assert store.stores_folder(str(tmp_path / "raqib2.db")) == str(tmp_path / "stores")   # the installer's


def test_one_form_init_makes_the_directory_and_the_organisation_s_store_and_its_code_names_its_tenant(tmp_path,
                                                                                                    capsys):
    """Decision 9: every installation is a directory and a store per organisation - a single one too; its first
    administrator's code is TENANT.CODE (decision 2), kept as the digest of its secret part."""
    at = fx.sqlite_url(tmp_path, "raqib2.db")
    assert cli.main(["server", "init", "--db", at, "--organisation", "Alpha organisation"]) == 0
    code = capsys.readouterr().out.splitlines()[-1]
    tenant, dot, secret = code.partition(".")
    assert dot and store.TENANT_ID.match(tenant) and web.TOKEN.match(secret)
    assert sorted(os.listdir(str(tmp_path / "stores"))) == [tenant]
    with store.open(at) as s:
        assert s.tenant_signing(None) == tenant and s.first_run_open()
        assert s.first_run_open(store.digest_of(secret), AT, tenant=tenant)
        assert not s.first_run_open(store.digest_of(code), AT, tenant=tenant)
        assert not s.first_run_open(store.digest_of(secret), AT)   # never by its digest alone
    with open(str(tmp_path / "raqib2.db"), "rb") as handle:
        held = handle.read()
    assert secret.encode("ascii") not in held and store.digest_of(secret).encode("ascii") in held
    application = web.app(store.open(at))
    c = TestClient(application, base_url="http://console.example", follow_redirects=False)
    page = c.get("/first-run")
    form = fx.FORM.search(page.text).group(1)
    for given, status in ((secret, 403), (store.new_tenant_id() + "." + secret, 403), (code, 200)):
        got = c.post("/first-run", data={"form": form, "code": given, "name": "alpha-admin",
                                         "password": "a-long-made-up-password", "again": "a-long-made-up-password"})
        assert got.status_code == status, given
    application.console.store.close()


def test_a_customer_s_fields_are_sealed_by_its_own_key_in_the_installation_s_key_folder(url, tmp_path):
    """Ruled, A: a key for each customer in the installation's key folder (0600), never in its store; one key opens one
    customer; a field sealed before by the installation's key is read as before."""
    keys = tmp_path / "keys"
    keys.mkdir(mode=0o700)
    factor = Fernet.generate_key()
    with store.open(url) as s:
        a, b = tenant_of(s, "Alpha organisation"), tenant_of(s, "Beta organisation")
        console = web.app(s, factor_key=factor, keys=str(keys)).console
        sealed = console.seal_as([a, "alpha-admin"], "alpha secret")
        assert console.unseal_as([a, "alpha-admin"], sealed) == "alpha secret"
        assert console.unseal_as([b, "alpha-admin"], sealed) is None
        with pytest.raises(Exception):
            Fernet(factor).decrypt(sealed.encode("ascii"))   # the installation's key does not open it
        held = sorted(os.listdir(str(keys)))
        assert held == sorted([a + ".key", web.COUNTS_KEY])
        assert oct(os.stat(str(keys / (a + ".key"))).st_mode & 0o777) == "0o600"
        mine = Fernet(web.factor_key_read(str(keys / (a + ".key"))))
        assert json.loads(mine.decrypt(sealed.encode("ascii"))) == [[a, "alpha-admin"], "alpha secret"]
        before = Fernet(factor).encrypt(json.dumps([[b, "beta-admin"], "beta secret"]).encode("ascii")).decode("ascii")
        assert console.unseal_as([b, "beta-admin"], before) == "beta secret"   # sealed before: read as before
        assert console.seal_as([store.PROVIDER_SUFFIX, "op"], "x") and sorted(os.listdir(str(keys))) == held
        assert s._directory.count_key == base64.urlsafe_b64decode(web.factor_key_read(str(keys / web.COUNTS_KEY)))
        for t in (a, b):
            assert not held_in(fx.store_url(s, t), open(str(keys / (a + ".key"))).read().strip())


# --- 2. the temporary tables in memory, and the marker test (decision 3) ------------------------------------------

def test_every_sqlite_connection_keeps_its_temporary_tables_and_sorts_in_memory(tmp_path):
    with store.open(fx.sqlite_url(tmp_path)) as s:
        tenant = tenant_of(s, "Alpha organisation")
        for engine in (s._directory._engine, s._store_of(tenant)._engine):
            with engine.connect() as c:
                assert c.exec_driver_sql("PRAGMA temp_store").scalar() == 2   # 2: MEMORY
    assert store.PRAGMAS == {"sqlite": ("PRAGMA temp_store = MEMORY",)}


def filled_with_markers(s, tenant, word, tmp_path):
    """A customer filled through the console's own calls with markers of its own in every text a customer can put;
    then a report, an export, a timeline and a search run."""
    mark = "%s-marker" % word
    endpoint = "%s-endpoint.example" % mark
    who = "%s-admin" % mark
    s.endpoint_heard(tenant, endpoint, fx.ENGINE_VERSION, "%s-policy" % mark, ["%s blind" % mark], AT)
    lines = fx.written_run(tmp_path / ("%s.jsonl" % word), "%s-run" % mark, "%s-host.example" % mark, 3)
    for i, line in enumerate(lines):
        s.take(tenant, endpoint, line, fx.at(10 + i))
    s.account_add(tenant, who, "administrator", fx.KDF, fx.SALT, fx.SECRET, AT, (who, "%s account made" % mark))
    group = store.new_tenant_id()
    s.group_add(tenant, group, "%s-group" % mark, AT, (who, "%s group made" % mark))
    s.policy_add(tenant, group, 1, json.dumps({"added": [], "agent": {"beat": 60}, "format": 1, "overlay": {
        "%s-RULE" % word.upper(): {"status": "off"}}}, sort_keys=True, separators=(",", ":")), AT, (who, "%s policy" % mark), reason="%s reason" % mark,
        offs={"%s-RULE" % word.upper(): "%s reason" % mark})
    s.output_set(tenant, fx.output_settings("https://%s-collector.example:8088" % mark, token=fx.SEALED_OTHER), AT,
                 (who, "%s output" % mark))
    number = s.case_make(tenant, "%s case" % mark, AT, who, lambda n: "%s case %d made" % (mark, n))
    s.case_note(tenant, number, "%s note" % mark, AT, who, lambda n, d: "%s note %d" % (mark, n))
    s.case_add(tenant, number, AT, who, lambda counts: "%s added" % mark, lines=[1])
    s.record_add(tenant, who, "%s reason of an act" % mark, AT)
    now = store.millis(fx.at(0, 30))
    span = report.span_of("period", "2026-11-27", "2026-11-28", "UTC", 0, now)
    for kind in report.KINDS:
        report.file_of(report.made(s, tenant, kind, span, now, word, who, fx.at(0, 30)))
    case.made(s, tenant, number, who, fx.at(0, 31))
    s.timeline(tenant, endpoint, fx.at(0), fx.at(0, 50))
    s.search_fleet(tenant, fx.at(0), fx.at(0, 50), words="%s" % mark)
    return [mark]


def test_a_customer_s_markers_are_in_no_file_or_database_but_its_own_and_the_temporary_folder_is_empty(
        url, tmp_path, monkeypatch):
    """Decision 3: on SQLite every byte written for a customer lies under its own folder, and nothing in the
    temporary folder given to the process; on a database server, every table of B's database is read for A's
    markers (a database for each customer: its WAL is the server's and NOT read - said in README)."""
    temp = tmp_path / "temporary"
    temp.mkdir()
    monkeypatch.setenv("TMPDIR", str(temp))
    monkeypatch.setattr(__import__("tempfile"), "tempdir", None)
    state = tmp_path / "state"
    state.mkdir()
    at = "sqlite:///" + str(state / "raqib2.db") if store.kind(url) == "sqlite" else url
    with store.open(at) as s:
        a, b = tenant_of(s, "Alpha organisation"), tenant_of(s, "Beta organisation")
        marks = {a: filled_with_markers(s, a, "alpha", tmp_path), b: filled_with_markers(s, b, "beta", tmp_path)}
        urls = {t: fx.store_url(s, t) for t in (a, b)}
    assert os.listdir(str(temp)) == []
    if store.kind(url) == "sqlite":
        files = [os.path.join(base, n) for base, _d, names in os.walk(str(state)) for n in names]
        assert files
        for path in files:
            with open(path, "rb") as handle:
                data = handle.read()
            for t in (a, b):
                inside = path.startswith(str(state / "stores" / t) + os.sep)
                for mark in marks[t]:
                    assert (mark.encode("utf-8") in data) <= inside, (path, mark)
    for t, other in ((a, b), (b, a)):
        assert held_in(urls[t], marks[t][0]) and not held_in(urls[t], marks[other][0])
    for mark in marks[a] + marks[b]:
        assert not held_in(at, mark)


# --- 3. the acts across two stores, each in decision 5's order, failed between its writes ------------------------

def failing(monkeypatch, cls, name, tenant=None):
    real = getattr(cls, name)

    def fails(self, *args, **kwargs):
        if tenant is None or (args and args[0] == tenant):
            raise store.StoreError("a made-up failure between the writes")
        return real(self, *args, **kwargs)
    monkeypatch.setattr(cls, name, fails)
    return lambda: monkeypatch.setattr(cls, name, real)


def operator_with_session(s, digest="ab" * 32):
    s.provider_add("44" * 32, AT)
    s.provider_take("44" * 32, "op-one", fx.KDF, fx.SALT, fx.SECRET, AT)
    s.operator_session_add(digest, "op-one", "form", AT, AT, AT)
    return digest


def test_entering_writes_the_customer_s_line_first_then_the_binding_and_is_refused_where_it_cannot_be_written(
        url, monkeypatch):
    with store.open(url) as s:
        a = tenant_of(s, "Alpha organisation")
        digest = operator_with_session(s)
        whats = {"auditor": "left as auditor", "administrator": "left as administrator"}
        back = failing(monkeypatch, store.CustomerStore, "record_add", a)
        with pytest.raises(store.StoreError):
            s.operator_enter_one(digest, "op-one", a, "auditor", None, AT, "op-one@provider", "entered", whats)
        assert s.operator_session(digest)["tenant"] is None and s.record(a) == []   # refused: nothing of it
        back()
        back = failing(monkeypatch, store.Directory, "bind")
        with pytest.raises(store.StoreError):
            s.operator_enter_one(digest, "op-one", a, "auditor", None, AT, "op-one@provider", "entered", whats)
        assert [r["what"] for r in s.record(a)] == ["entered"]   # a line with no entry: too much, never too little
        assert s.operator_session(digest)["tenant"] is None
        back()
        assert s.operator_enter_one(digest, "op-one", a, "auditor", None, AT, "op-one@provider", "entered", whats)
        assert s.operator_session(digest)["tenant"] == a


def test_leaving_takes_the_binding_away_first_with_an_owed_line_written_by_the_timer_s_next_pass(url, monkeypatch):
    with store.open(url) as s:
        a = tenant_of(s, "Alpha organisation")
        digest = operator_with_session(s)
        whats = {"auditor": "left as auditor", "administrator": "left as administrator"}
        assert s.operator_enter_one(digest, "op-one", a, "auditor", None, AT, "op-one@provider", "entered", whats)
        back = failing(monkeypatch, store.CustomerStore, "record_add", a)
        assert s.operator_leave(digest, fx.at(5), "op-one@provider", whats) == {"tenant": a, "role": "auditor"}
        assert s.operator_session(digest)["tenant"] is None   # never a binding without its line: the line is owed
        owed = s.owed()
        assert [(o["tenant"], o["what"]) for o in owed] == [(a, "left as auditor")]
        assert [r["what"] for r in s.record(a)] == ["entered"]
        assert s.owed_write() == 0 and len(s.owed()) == 1   # still failing: it waits
        back()
        assert s.owed_write() == 1 and s.owed() == []
        assert [(r["what"], r["at"]) for r in s.record(a)] == [("entered", AT), ("left as auditor", fx.at(5))]
        assert s.record_check(a) == []


def test_adding_a_customer_failed_between_each_two_steps_is_finished_or_removed_and_begun_again(url, monkeypatch):
    """Amendment A-7: the directory's row `being made`; the store made, marked; the mark taken off; the row serving. A
    death between any two steps: a start finishes it where its store is whole, else it is a finding of the
    installation; `customer-add` run again finishes it or removes what this act marked and begins again."""
    with store.open(url) as s:
        for step, cls, name in ((1, store, "_customer_made"), (2, store, "_unmarked"),
                                (3, store.Directory, "customer_state")):
            real = getattr(cls, name)
            monkeypatch.setattr(cls, name, lambda *a, **k: (_ for _ in ()).throw(store.StoreError("made-up death")))
            with pytest.raises(store.StoreError, match="made-up death"):
                s.customer_add(store.new_tenant_id(), "Organisation %d" % step, None, AT, "33" * 32, fx.at(0, 59))
            monkeypatch.setattr(cls, name, real)
        rows = {"Organisation %d" % n: s._directory.customer_named("Organisation %d" % n) for n in (1, 2, 3)}
        assert {n: r["state"] for n, r in rows.items()} == dict.fromkeys(rows, store.BEING_MADE)
    with store.open(url) as s:   # a start: the second and the third have whole stores - finished; the first not
        held = {n: s._directory.customer_named(n) for n in rows}
        assert held["Organisation 2"]["state"] == held["Organisation 3"]["state"] == store.SERVING
        assert held["Organisation 1"]["state"] == store.BEING_MADE
        assert s.not_served() == {rows["Organisation 1"]["tenant"]: store.BEING_MADE}
        said = s.changes(AT)
        assert [(k, w) for k, _t, _s, w, _f in said] == [("not served", store.BEING_MADE)]
        assert [f["why"] for f in s.installation_findings()] == [store.BEING_MADE]
        assert s.record(rows["Organisation 2"]["tenant"]) == []   # served, its store its own
        suffix = s.customer_add(store.new_tenant_id(), "Organisation 1", None, AT, "34" * 32, fx.at(0, 59))
        again = s._directory.customer_named("Organisation 1")   # removed by its own mark, and begun again
        assert again["state"] == store.SERVING and again["tenant"] != rows["Organisation 1"]["tenant"]
        assert suffix == "organisation-1" and s.tenant(again["tenant"])["name"] == "Organisation 1"


def test_a_first_administrator_s_code_is_voided_only_after_its_store_is_served_and_another_is_made_without_account(
        url, monkeypatch, tmp_path, capsys):
    """Amendment A-1: a store not served or busy leaves the code as it was; a death between the voiding and the
    account leaves no account and lets another code be made (judged by the accounts), which then enters; where the
    installation has no provider, the machine's command makes it."""
    with store.open(url) as s:
        a = store.new_tenant_id()
        s.customer_add(a, "Alpha organisation", None, AT, "33" * 32, fx.at(0, 59))
        take = lambda code: s.first_run_take(code, "alpha-admin", fx.KDF, fx.SALT, fx.SECRET, fx.at(1),
                                             ("alpha-admin", "first run"), tenant=a)
        for fault in (store.NotServed("made-up"), store.Busy(store.BUSY_SAID)):
            monkeypatch.setattr(store.Stores, "_store_of", lambda self, t, _e=fault: (_ for _ in ()).throw(_e))
            with pytest.raises(type(fault)):
                take("33" * 32)
            monkeypatch.undo()
            assert s.customer_code(a)["used"] is None   # the code as it was
        back = failing(monkeypatch, store.CustomerStore, "account_add", a)
        with pytest.raises(store.StoreError):
            take("33" * 32)
        back()
        assert s.accounts(a) == [] and s.customer_code(a)["used"] == fx.at(1)
        s.customer_code_make(a, "34" * 32, fx.at(2), fx.at(0, 59), ("op", "made"))   # no account: another code
        assert take("34" * 32)["tenant"] == a and [x["name"] for x in s.accounts(a)] == ["alpha-admin"]
        with pytest.raises(store.StoreError, match="it holds accounts"):
            s.customer_code_make(a, "35" * 32, fx.at(3), fx.at(0, 59), ("op", "made"))
    alone = fx.sqlite_url(tmp_path, "alone.db")   # an installation of one organisation and no provider
    assert cli.main(["server", "init", "--db", alone, "--organisation", "Beta organisation"]) == 0
    first = capsys.readouterr().out.splitlines()[-1]
    with store.open(alone) as s:
        b = s.tenant_signing(None)
        monkeypatch.setattr(store.CustomerStore, "account_add", lambda *a_, **k: (_ for _ in ()).throw(
            store.StoreError("made-up death")))
        with pytest.raises(store.StoreError):
            s.first_run_take(store.digest_of(first.partition(".")[2]), "beta-admin", fx.KDF, fx.SALT, fx.SECRET,
                             fx.at(1), ("beta-admin", "first run"), tenant=b)
        monkeypatch.undo()
    assert cli.main(["server", "operator-code", "--db", alone]) == 0
    code = capsys.readouterr().out.splitlines()[-1]
    application = web.app(store.open(alone))
    c = TestClient(application, base_url="http://console.example", follow_redirects=False)
    form = fx.FORM.search(c.get("/first-run").text).group(1)
    for given, status in ((first, 403), (code, 200)):   # the old code void; the new one enters
        assert c.post("/first-run", data={"form": form, "code": given, "name": "beta-admin", "password":
                                          "a-long-made-up-password", "again": "a-long-made-up-password"}
                      ).status_code == status, given
    assert cli.main(["server", "operator-code", "--db", alone]) == 2   # it holds an account now
    application.console.store.close()


def test_a_code_made_writes_its_line_first_and_one_withdrawn_is_voided_first_with_an_owed_line(url, monkeypatch):
    with store.open(url) as s:
        a = store.new_tenant_id()
        s.customer_add(a, "Alpha organisation", None, AT, "33" * 32, fx.at(0, 59))
        back = failing(monkeypatch, store.Directory, "code_put")
        with pytest.raises(store.StoreError):
            s.customer_code_make(a, "34" * 32, fx.at(1), fx.at(0, 59), ("op", "code made"))
        back()
        assert [r["what"] for r in s.record(a)] == ["code made"] and s.customer_code(a)["made"] == AT   # no new code
        back = failing(monkeypatch, store.CustomerStore, "record_add", a)
        s.customer_code_withdraw(a, fx.at(2), ("op", "code withdrawn"))
        assert s.customer_code(a)["withdrawn"] == fx.at(2) and [o["what"] for o in s.owed()] == ["code withdrawn"]
        back()
        assert s.owed_write() == 1 and [r["what"] for r in s.record(a)] == ["code made", "code withdrawn"]


# --- 3. the engines' bounded table and the connections' bound (decision 5) -----------------------------------------

def test_the_open_engines_are_bounded_the_least_used_closed_first_and_the_idle_closed_at_the_sweep(url, monkeypatch):
    monkeypatch.setattr(store, "OPEN_MOST", 2)
    with store.open(url) as s:
        tenants = [tenant_of(s, "Organisation %d" % i) for i in range(3)]
        assert s.opened() == 2 and set(s._open) == set(tenants[1:])
        s.record_add(tenants[0], "who", "act", AT)   # opened again, the least used closed
        assert s.opened() == 2 and set(s._open) == {tenants[0], tenants[2]}
        s.sweep(fx.at(0))
        s.record(tenants[0]), s.record(tenants[2])   # each used at the sweep's time
        assert s.sweep("2026-11-28T10:09:00.000Z") == 0 and s.opened() == 2
        assert s.sweep("2026-11-28T10:20:00.000Z") == 2 and s.opened() == 0
        assert [r["what"] for r in s.record(tenants[0])] == ["act"] and s.opened() == 1
        assert s.open_most(1) == 1   # A-4: lowered at the start by the process's open files
    assert (store.POOL, store.POOL_MORE, store.POOL_WAIT, store.IDLE_MOST, store.CONNECTIONS_MOST,
            store.DIRECTORY_POOL) == (2, 8, 2, 600, 60, 5)   # Amendment A-2, A-4: chosen, not measured


def server_connections(url):
    """The connections the database server itself holds to the tests' customers' databases, read by the server."""
    engine = fx.server_engine(url)
    try:
        with engine.connect() as c:
            return c.exec_driver_sql("SELECT count(*) FROM pg_stat_activity WHERE datname LIKE 'raqib2t_%%'").scalar()
    finally:
        engine.dispose()


def test_the_connections_open_are_bounded_none_idle_on_a_database_server_and_a_failure_to_connect_is_busy(
        url, monkeypatch):
    """Amendment A-2: on a database server no customer's connection is kept idle, and every one open - its form's
    reading too - is counted against the one bound (set to 3 here), the count read at the server itself while many
    customers are called at once; on SQLite each store's pool bounds it (ten). A failure to connect is busy, and
    not served (unreachable) only after two of the timer's passes in a row."""
    monkeypatch.setattr(store, "CONNECTIONS_MOST", 3)
    with store.open(url) as s:
        tenants = [tenant_of(s, "Organisation %d" % i) for i in range(6)]
        seen, faults = [], []

        def calls(t):
            for i in range(5):
                try:
                    s.record_add(t, "who", "act %d" % i, AT)
                    s.record(t)
                except store.Busy:
                    pass
                except Exception as exc:
                    faults.append(type(exc).__name__)
        threads = [threading.Thread(target=calls, args=(t,)) for t in tenants]
        for t in threads:
            t.start()
        while any(t.is_alive() for t in threads):
            if store.kind(url) != "sqlite":
                seen.append(server_connections(url))
        for t in threads:
            t.join(60)
        assert faults == []
        if store.kind(url) != "sqlite":
            assert max(seen) <= 3 and server_connections(url) == 0   # bounded, and none kept idle
        down = tenants[0]
        real = store._customer_open
        monkeypatch.setattr(store, "_customer_open", lambda url_, tenant, **k: (_ for _ in ()).throw(
            store.Unreachable("made-up")) if tenant == down else real(url_, tenant, **k))
        with s._lock:
            gone = s._open.pop(down)
        gone.close()
        with pytest.raises(store.Busy):
            s.record(down)
        assert s.not_served() == {}
        s.recheck()
        assert s.not_served() == {}   # one pass: still busy alone
        s.recheck()
        assert s.not_served() == {down: "unreachable"}   # two passes in a row: not served
        assert [(k, w) for k, _t, _s, w, _f in s.changes(AT)] == [("not served", "unreachable")]
        monkeypatch.setattr(store, "_customer_open", real)
        assert s.recheck() == [down] and s.record(down)


# --- 4. the split, the move over many, a store not served (decisions 4, 9, E) -------------------------------------

def single_with(url, tmp_path, words_=("alpha", "beta", "gamma")):
    """A store held before the split, of three organisations, an operator and a reading token and a waiting token."""
    with fx.single(url) as old:
        filled = [fx.fill(old, tmp_path, w, minute=i) for i, w in enumerate(words_)]
        old.provider_add("44" * 32, AT)
        old.provider_take("44" * 32, "op-one", fx.KDF, fx.SALT, fx.SECRET, AT)
        old.installation_record_add("op-one@provider", "an act of the installation", AT)
        old.read_token_add(filled[0]["tenant"], "aa" * 16, "bb" * 32, "alpha-reader", "alpha-admin", AT,
                           fx.at(0, 59), ["alarms"], 24, ("alpha-admin", "made a reading token"))
        return filled


def places_for(url, filled):
    """On a database server: the split's databases, each made beforehand (by the tests' maker), in a file 0600."""
    if store.kind(url) == "sqlite":
        return {}
    places = {"directory": store.TESTS_MADE(None, "directory")}
    for f in filled:
        places[store.suffix_of(f["name"])] = store.TESTS_MADE(f["tenant"], store.suffix_of(f["name"]))
    return places


def test_a_split_moves_each_organisation_into_its_own_store_keeps_the_old_one_untouched_and_carries_tokens_live(
        url, tmp_path, monkeypatch):
    filled = single_with(url, tmp_path)
    with store.open_single(url) as old:
        before = {f["tenant"]: fx.everything(old, f["tenant"]) for f in filled}
        tokens = {f["tenant"]: old.tokens(f["tenant"]) for f in filled}
    if store.kind(url) == "sqlite":
        with open(str(tmp_path / "store.db"), "rb") as handle:
            old_bytes = handle.read()
    with pytest.raises(store.Unsplit, match="split-store"):
        store.open(url)
    assert cli.main(["server", "run", "--db", url]) == 2   # the console refuses a store held before
    places = places_for(url, filled)
    said = []
    assert copy.split(url, said.append, False, places=places) == copy.REFUSED and "nothing was changed" in said[-1]
    said = []
    assert copy.split(url, said.append, True, places=places) == copy.AGREE, said
    assert sum(line.endswith(": the same") for line in said) == 3 + len(store.SPLIT_OWN)
    directory = url if store.kind(url) == "sqlite" else places["directory"]
    with store.open(directory) as s:
        assert sorted(s.provider_tenants()) == sorted(f["tenant"] for f in filled) and s.not_served() == {}
        for f in filled:
            assert fx.everything(s, f["tenant"]) == before[f["tenant"]]
        assert s.read_token(filled[0]["tenant"], "aa" * 16)["digest"] == "bb" * 32   # carried live (ruled C)
        assert {f["tenant"]: s.tokens(f["tenant"]) for f in filled} == tokens and tokens[filled[0]["tenant"]]
        assert s.operator("op-one") is not None and s.installation_record_check() == []
    if store.kind(url) == "sqlite":
        with open(str(tmp_path / "store.db.before-split"), "rb") as handle:
            assert handle.read() == old_bytes   # the old store is not written or changed: kept, renamed
        said = []
        assert copy.end_before(url, said.append, False) == copy.REFUSED and (tmp_path / "store.db.before-split").exists()
        assert cli.main(["server", "split-store", "--db", url, "--end-before", cli.UNDONE]) == 0
        assert not (tmp_path / "store.db.before-split").exists()
    else:
        assert store.held_form(url)[0] == "single"   # left as it is, and named in the words


def test_a_split_whose_third_store_fails_leaves_the_old_store_untouched_the_console_refusing_and_runs_again(
        url, tmp_path, monkeypatch, capsys):
    filled = single_with(url, tmp_path)
    if store.kind(url) == "sqlite":
        with open(str(tmp_path / "store.db"), "rb") as handle:
            old_bytes = handle.read()
    third = sorted(f["tenant"] for f in filled)[2]
    real = store.Stores.copy_put

    def fails(self, tenant, table, rows, whole=False):
        if tenant == third and table == "events":
            raise store.StoreError("a made-up failure of the third store")
        return real(self, tenant, table, rows, whole)
    monkeypatch.setattr(store.Stores, "copy_put", fails)
    places = places_for(url, filled)
    said = []
    assert copy.split(url, said.append, True, places=places) == copy.REFUSED
    assert "the old store is untouched" in said[-1]
    assert store.held_form(url)[0] == "single"
    if store.kind(url) == "sqlite":
        with open(str(tmp_path / "store.db"), "rb") as handle:
            assert handle.read() == old_bytes
        made = store.directory_stores_marked(fx.sqlite_url(tmp_path, "store.db.split-new"))
        assert len(made) == 3 and {store._mark_of(m["url"]) for m in made} == {store.SPLIT_MARK}
    assert cli.main(["server", "run", "--db", url]) == 2 and "split-store" in capsys.readouterr().err
    monkeypatch.setattr(store.Stores, "copy_put", real)
    said = []
    assert copy.split(url, said.append, True, places=places) == copy.AGREE, said
    assert any("by its own mark, is removed" in line for line in said)
    with store.open(url if store.kind(url) == "sqlite" else places["directory"]) as s:
        assert len(s.provider_tenants()) == 3 and s.not_served() == {}


def test_upgrade_store_moves_the_directory_then_each_store_says_each_by_suffix_and_a_store_that_fails_ends_1(
        url, tmp_path, capsys):
    with store.open(url) as s:
        a, b, c = (tenant_of(s, n) for n in ("Alpha organisation", "Beta organisation", "Gamma organisation"))
        urls = {t: fx.store_url(s, t) for t in (a, b, c)}
    fx.older(urls[b], store.VERSION - 1)
    fx.drop(urls[c])   # its store's tables gone: not there
    assert cli.main(["server", "upgrade-store", "--db", url, "--check"]) == cli.CHECK_OLDER
    out = capsys.readouterr()
    assert "beta-organisation: its store is of the form %d, older" % (store.VERSION - 1) in out.out
    assert "gamma-organisation: its store cannot be read" in out.err
    assert cli.main(["server", "upgrade-store", "--db", url, cli.UNDONE]) == cli.PARTLY   # A-13: its own ending
    out = capsys.readouterr()
    assert "beta-organisation: the form %d to %d" % (store.VERSION - 1, store.VERSION) in out.out
    assert "gamma-organisation" in out.err and "the others are moved" in out.err
    assert store.form_of(urls[b]) == store.VERSION
    with store.open(url) as s:
        assert s.not_served() == {c: "missing"}
    assert cli.main(["server", "upgrade-store", "--db", url, "--check"]) == cli.PARTLY   # nothing older, one unread
    for t in (a, b):
        fx.drop(urls[t])
    assert cli.main(["server", "upgrade-store", "--db", url, "--check"]) == 1   # nothing can be used


def test_a_store_not_served_is_an_alarm_its_endpoints_are_answered_busy_and_no_other_customer_waits(url, tmp_path):
    with store.open(url) as s:
        a, b = fx.fill(s, tmp_path, "alpha"), fx.fill(s, tmp_path, "beta", minute=1)
        for f in (a, b):
            s.token_add(f["tenant"], store.digest_of(f["word"] + " api"), fx.at(59, 59), 1, fx.at(36),
                        ("who", "token"))
            s.enrol(f["tenant"], store.digest_of(f["word"] + " api"), f["word"] + "-api.example", "linux",
                    fx.ENGINE_VERSION, "%032x" % (1 if f is a else 2), store.digest_of(f["word"] * 8),
                    fx.at(37), ("enrolment", "enrolled"))
        own = fx.store_url(s, a["tenant"])
    fx.older(own, store.VERSION - 1)
    s = store.open(url)
    application = web.app(s)
    try:
        assert s.not_served() == {a["tenant"]: "older"}
        lines = [r["what"] for r in s.installation_record()]
        assert words.record_not_served("alpha-organisation", store.WHY["older"]) in lines
        c = TestClient(application, base_url="http://console.example", follow_redirects=False)
        for f, n, status in ((a, 1, 429), (b, 2, 200)):
            got = c.post("/api/v1/beat", json={"beat": 60, "engine": fx.ENGINE_VERSION, "policy": "p", "blind": []},
                         headers={"authorization": "Bearer %s.%032x.%s" % (f["tenant"], n, f["word"] * 8)})
            assert got.status_code == status, f["word"]
        assert c.post("/api/v1/beat", json={}, headers={"authorization": "Bearer %s.%032x.%s" % (
            a["tenant"], 1, "alpha" * 8)}).json() == {"word": "busy", "seconds": api.NOT_SERVED_WAIT}
        timer = api.Timer(s, application.console)
        timer.tick()
        assert timer.faults == 0 and s.timer_tenants() == [b["tenant"]]   # the timer passes the other
        fx.moved(own)
        timer.tick()
        assert s.not_served() == {} and words.record_served_again("alpha-organisation") in [
            r["what"] for r in s.installation_record()]
    finally:
        s.close()


def enrolled(s, f, n):
    """An enrolled credential of the filled organisation f, numbered n: its bearer value."""
    s.token_add(f["tenant"], store.digest_of(f["word"] + " api"), fx.at(59, 59), 1, fx.at(36), ("who", "token"))
    s.enrol(f["tenant"], store.digest_of(f["word"] + " api"), f["word"] + "-api.example", "linux", fx.ENGINE_VERSION,
            "%032x" % n, store.digest_of(f["word"] * 8), fx.at(37), ("enrolment", "enrolled"))
    return "Bearer %s.%032x.%s" % (f["tenant"], n, f["word"] * 8)


@pytest.mark.parametrize("how", ["older", "removed"])
def test_a_store_turning_not_served_while_the_console_runs_is_a_finding_and_served_again_writes_the_absence(
        url, tmp_path, monkeypatch, caplog, how):
    """Amendment A-3: a store made older, or removed, after the console's start: a line of the installation's record,
    a log line naming no customer, a finding of the installation with an alarm kept in the directory (one open row),
    the customer's state and reason in the directory; served again, the finding ended, its line, and the span written
    in the customer's own store as the server's absence - not as its endpoints' silence."""
    clock = [store.millis(fx.at(0, 40))]
    monkeypatch.setattr(web, "now", lambda: store._instant_text(clock[0]))
    with store.open(url) as s:
        a, b = fx.fill(s, tmp_path, "alpha"), fx.fill(s, tmp_path, "beta", minute=1)
        own = fx.store_url(s, a["tenant"])
    s = store.open(url)
    application = web.app(s)
    try:
        timer = api.Timer(s, application.console)
        timer.tick()
        assert s.not_served() == {}
        before = len(s.findings(a["tenant"]))   # its endpoints' silence, judged before
        with s._lock:
            s._open.pop(a["tenant"]).close()
        if how == "older":
            fx.older(own, store.VERSION - 1)
            why = "older"
        else:
            fx.tamper(own, lambda st: st.update(st.SCHEMA).values(copying=st.MADE_MARK))   # its store not whole
            why = "marked"
        with pytest.raises(store.NotServed):
            s.endpoints(a["tenant"])
        clock[0] += 60 * 1000
        caplog.clear()
        timer.tick()
        assert words.record_not_served("alpha-organisation", store.WHY[why]) in [
            r["what"] for r in s.installation_record()]
        assert any("not served" in r.getMessage() for r in caplog.records)
        assert not any(a["tenant"] in r.getMessage() or "alpha" in r.getMessage() for r in caplog.records)
        (finding,) = s.installation_findings()
        assert (finding["tenant"], finding["why"], finding["ended"]) == (a["tenant"], why, None)
        assert s.customer(a["tenant"])["state"] == "not served" and s._directory.customer_row(a["tenant"])["why"] == why
        with store.open(url) as again:   # a start reads the state kept
            assert again.not_served() == {a["tenant"]: why}
        if how == "older":
            fx.moved(own)
        else:
            fx.tamper(own, lambda st: st.update(st.SCHEMA).values(copying=None))
        clock[0] += 10 * 60 * 1000   # past the silence of every endpoint: the span is the server's absence
        timer.tick()
        timer.tick()
        assert s.not_served() == {} and s.installation_findings() == []
        assert s.installation_findings(open_only=False)[0]["ended"] is not None
        assert words.record_served_again("alpha-organisation") in [r["what"] for r in s.installation_record()]
        kinds = [f["kind"] for f in s.findings(a["tenant"])[before:]]
        assert store.ABSENT in kinds and store.SILENT not in kinds   # the server's absence, not its endpoints' silence
    finally:
        s.close()


def test_busy_is_answered_busy_by_the_api_the_pages_and_the_reading_api_with_no_fault_line(url, tmp_path, caplog):
    """Amendment A-4: with the customer's ten connections held, the API answers 429 busy, a page 503, the reading API
    busy - no fault, no fault line; another customer is served."""
    with store.open(url) as s:
        a, b = fx.fill(s, tmp_path, "alpha"), fx.fill(s, tmp_path, "beta", minute=1)
        bearer = {f["word"]: enrolled(s, f, n) for n, f in ((1, a), (2, b))}
    s = store.open(url)
    application = web.app(s)
    try:
        c = TestClient(application, base_url="http://console.example", follow_redirects=False)
        own = s._store_of(a["tenant"])
        for _ in range(store.POOL_MOST):
            assert own._own.acquire(timeout=1)
        caplog.clear()
        beat = {"beat": 60, "engine": fx.ENGINE_VERSION, "policy": "p", "blind": []}
        got = c.post("/api/v1/beat", json=beat, headers={"authorization": bearer["alpha"]})
        assert (got.status_code, got.json()["word"]) == (429, "busy")
        assert c.post("/api/v1/beat", json=beat, headers={"authorization": bearer["beta"]}).status_code == 200
        c.cookies.set(web.SESSION_COOKIE, "%s.%s" % (a["tenant"], "x" * 43))
        assert c.get("/fleet").status_code == 503
        c.cookies.clear()
        read = c.post("/api/read/v1/alarms", json={}, headers={"authorization": "Bearer raqib2-read.%s.%s.%s" % (
            a["tenant"], "ab" * 16, "y" * 43)})
        assert read.status_code == 503 and read.json()["error"] == "busy"
        assert [r for r in caplog.records if r.levelname == "ERROR" and "fault" in r.getMessage()] == []
        for _ in range(store.POOL_MOST):
            own._own.release()
    finally:
        s.close()


def test_a_collected_line_holding_a_line_feed_over_the_api_gets_the_one_answer_and_its_finding(url, monkeypatch):
    """Amendment A-20 (ADR-0022 A-19): over HTTP, the one answer (404, the same words) and a finding with an alarm,
    never a 400 of its own."""
    from test_collect import ADMIN, SINCE, UNTIL, said_
    monkeypatch.setattr(web, "now", lambda: fx.at(41))
    with store.open(url) as s:
        f = {"tenant": tenant_of(s, "Alpha organisation"), "word": "alpha"}
        bearer = enrolled(s, f, 1)
        name = "alpha-api.example"
        s.take_run(f["tenant"], name, "r-0", 0, b"not an event 0", fx.at(10))
        s.take_run(f["tenant"], name, "r-0", 1, b"line one", fx.at(10))
        s.collection_heard(f["tenant"], name, True, fx.at(10), said_)
        s.case_make(f["tenant"], "a case", fx.at(10), ADMIN, lambda n: "made")
        s.collection_ask(f["tenant"], 1, name, SINCE, UNTIL, fx.at(40), ADMIN, "a reason here", "aa" * 16, said_)
    s = store.open(url)
    application = web.app(s)
    try:
        c = TestClient(application, base_url="http://console.example", follow_redirects=False)
        held = len(s.findings(f["tenant"]))
        got = c.post("/api/v1/collected", headers={"authorization": bearer}, json={
            "id": "aa" * 16, "part": 1, "kind": "lines", "place": 0, "before": "first",
            "lines": [base64.b64encode(x).decode("ascii") for x in (b"not an event 0", b"line one\nforged")]})
        assert got.status_code == 404 and got.json()["word"] == api.COLLECT_NONE
        (finding,) = s.findings(f["tenant"])[held:]
        assert finding["kind"] == store.COLLECT_STRAY and finding["alarm"] == 1
    finally:
        s.close()


# --- 5. of P9.1b (ADR-0022 B-2, Q-9): a provider's silence -------------------------------------------------------

def test_a_provider_s_silence_is_a_finding_of_a_kind_of_its_own_never_of_a_change(url):
    with store.open(url) as s:
        a = tenant_of(s, "Alpha organisation")
        s.sso_set(a, test_sso_store.setting(), AT, ("who", "set"))
        for n in range(store.SSO_CHECK_ALARM + 1):
            s.sso_check_failed(a, fx.at(n + 1), "failed", "the provider's discovery could not be fetched")
        kinds = [f["kind"] for f in s.findings(a)]
        assert kinds.count(store.SSO_SILENT) == 1 and store.SSO_CHANGED not in kinds
        assert store.SSO_SILENT in store.FINDING_KINDS and store.SSO_SILENT in words.FINDING_KINDS


# --- Amendment A-11, A-12, A-17, A-18: the split's reading, flag and finish; no password; the owner -----------------

def test_the_split_reads_the_old_store_alone_asks_its_flag_first_and_says_a_finish_that_failed(url, tmp_path,
                                                                                               monkeypatch, capsys):
    filled = single_with(url, tmp_path)
    places = places_for(url, filled)
    if store.kind(url) == "sqlite":   # A-11: a journal beside it at the start - refused, nothing read or changed
        journal = tmp_path / "store.db-journal"
        journal.write_bytes(b"")
        said = []
        assert copy.split(url, said.append, True, places=places) == copy.REFUSED and "journal" in said[-1]
        journal.unlink()   # the test's own
        with store.open_single(url) as old:   # opened read-only by the driver: a write is refused by it too
            with pytest.raises(store.OperationalError, match="readonly"):
                with old._engine.begin() as c:
                    c.execute(store.update(store.SCHEMA).values(version=store.VERSION))
    real = copy._split_finish
    monkeypatch.setattr(copy, "_split_finish", lambda *a, **k: (_ for _ in ()).throw(OSError("made-up")))
    said = []
    assert copy.split(url, said.append, True, places=places) == copy.UNFINISHED   # A-12: caught, said in words
    assert "its finish did not end" in said[-1]
    monkeypatch.setattr(copy, "_split_finish", real)
    if store.kind(url) == "sqlite":
        assert cli.main(["server", "upgrade-store", "--db", url, "--check"]) == cli.CHECK_SPLIT
    said = []
    assert copy.split(url, said.append, False, places=places) == copy.REFUSED   # no flag: no finish either
    assert "nothing was changed" in said[-1]
    assert copy.split(url, said.append, True, places=places) == copy.AGREE   # run again, with it: finished
    with store.open(url if store.kind(url) == "sqlite" else places["directory"]) as s:
        assert len(s.provider_tenants()) == 3 and s.not_served() == {}


def test_a_customer_s_database_address_holds_no_password_and_a_store_is_made_by_its_directory_s_owner(
        url, tmp_path, capsys):
    """A-17: an address with a password refused, in words naming the password file; the stores' file's owner checked.
    A-18: on SQLite a command that makes a store refuses where it is not run as the directory's file's owner."""
    with store.open(url) as s:
        with pytest.raises(store.StoreError, match="holds no password"):
            s.customer_add(store.new_tenant_id(), "Alpha organisation", None, AT, "33" * 32, fx.at(0, 59),
                           where="postgresql+psycopg:///one?host=db.example&password=made-up-secret")
        assert s.directory() == []
    if store.kind(url) != "sqlite":
        return
    places = tmp_path / "stores.txt"
    places.write_text("alpha postgresql+psycopg:///one?host=db.example\n")
    os.chmod(str(places), 0o600)
    os.chown(str(places), 65534, 65534)   # another user's file (the test runs as root on Linux: the gate's)
    assert cli.main(["server", "customer-add", "--db", url, "--organisation", "Alpha organisation", "--stores-file",
                     str(places)]) == 2
    assert "neither the user's who runs the command nor root's" in capsys.readouterr().err
    os.chown(str(tmp_path / "store.db"), 65534, 65534)
    assert cli.main(["server", "customer-add", "--db", url, "--organisation", "Alpha organisation"]) == 2
    assert "run the command as that user" in capsys.readouterr().err
    os.chown(str(tmp_path / "store.db"), 0, 0)
    assert cli.main(["server", "customer-add", "--db", url, "--organisation", "Alpha organisation"]) == 0
    code = capsys.readouterr().out.splitlines()[-1]
    assert store.TENANT_ID.match(code.partition(".")[0])
    for folder in (tmp_path / "store.db.stores", tmp_path / "store.db.stores" / code.partition(".")[0]):
        assert oct(os.stat(str(folder)).st_mode & 0o777) == "0o700"


def test_every_sqlite_engine_the_code_makes_keeps_its_temporary_tables_in_memory_the_split_s_the_copy_s_and_the_move_s(
        tmp_path, monkeypatch):
    """Amendment A-14: the pragma read on every engine the code makes - by one hook at the making - through an
    installation's making, a customer's adding, a copy, a move and a split. SQLite's own temporary files cannot be
    seen once made (unlinked at their opening): the pragma's read is their proof."""
    made, real = [], store.create_engine

    def making(*args, **kwargs):
        engine = real(*args, **kwargs)
        made.append(engine)
        return engine
    monkeypatch.setattr(store, "create_engine", making)
    at = fx.sqlite_url(tmp_path, "one.db")
    with store.open(at) as s:
        tenant = tenant_of(s, "Alpha organisation")
        s.account(store.new_tenant_id(), "nobody")   # the store of no tenant
        own = fx.store_url(s, tenant)
    assert copy.copy(at, fx.sqlite_url(tmp_path, "two.db"), say=lambda line: None) == copy.AGREE
    fx.older(own, store.VERSION - 1)
    fx.moved(own)
    single = fx.sqlite_url(tmp_path, "old.db")
    with fx.single(single) as old:
        fx.fill(old, tmp_path, "gamma")
    assert copy.split(single, lambda line: None, True) == copy.AGREE
    sqlite = [e for e in made if e.dialect.name == "sqlite"]
    assert len(sqlite) > 10
    for engine in sqlite:
        with engine.connect() as c:
            assert c.exec_driver_sql("PRAGMA temp_store").scalar() == 2, engine.url
        engine.dispose()
