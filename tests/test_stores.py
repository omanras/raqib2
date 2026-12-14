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
from raqib2.server import api, case, copy, report, store, web, words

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


def test_adding_a_customer_makes_its_store_marked_first_and_a_failure_leaves_a_marked_store_no_directory_names(
        url, monkeypatch, capsys):
    with store.open(url) as s:
        back = failing(monkeypatch, store.Directory, "customer_put")
        lost = store.new_tenant_id()
        with pytest.raises(store.StoreError):
            s.customer_add(lost, "Lost organisation", None, AT, "33" * 32, fx.at(0, 59))
        back()
        assert s.directory() == [] and s.tenant(lost) is None   # no directory names it
        a = tenant_of(s, "Alpha organisation")
        assert [e["tenant"] for e in s.directory()] == [a] and s.not_served() == {}
    if store.kind(url) == "sqlite":
        left = store.stores_unnamed(url)
        assert [(os.path.basename(p), m) for p, m in left] == [(lost, store.MADE_MARK)]
        assert cli.main(["server", "stores", "--check", "--db", url]) == 1
        said = capsys.readouterr().out
        assert "alpha-organisation: its store is of the form %d" % store.VERSION in said
        assert "no directory names" in said and store.MADE_MARK in said
        with pytest.raises(store.StoreError, match="marked"):
            store._customer_open("sqlite:///" + os.path.join(left[0][0], "raqib2.db"), lost)


def test_a_first_administrator_by_code_voids_the_code_first_and_a_failure_leaves_no_account_and_another_code_is_made(
        url, monkeypatch):
    with store.open(url) as s:
        a = store.new_tenant_id()
        s.customer_add(a, "Alpha organisation", None, AT, "33" * 32, fx.at(0, 59))
        back = failing(monkeypatch, store.CustomerStore, "account_add", a)
        take = lambda: s.first_run_take("33" * 32, "alpha-admin", fx.KDF, fx.SALT, fx.SECRET, fx.at(1),
                                        ("alpha-admin", "first run"), tenant=a)
        with pytest.raises(store.StoreError):
            take()
        back()
        assert s.accounts(a) == [] and s.customer_code(a)["used"] == fx.at(1)   # a void code, no account
        with pytest.raises(store.StoreError, match="its first administrator was made"):
            s.customer_code_make(a, "34" * 32, fx.at(2), fx.at(0, 59), ("op", "made"))
        assert store.StoreError   # the code is used: the operator's new code is refused by the store's rule (A-6)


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
    assert (store.POOL, store.POOL_MORE, store.POOL_WAIT, store.IDLE_MOST, store.CONNECTIONS_MOST) == (2, 2, 1, 600, 60)


def test_a_store_whose_connections_are_all_held_is_answered_busy_within_a_second(url, monkeypatch):
    """Decision 5: a customer's engine holds two connections and two more; on a database server the installation's
    count bounds every customer's connection (set to 1 here) - past either, a second's wait, then busy."""
    monkeypatch.setattr(store, "CONNECTIONS_MOST", 1)
    with store.open(url) as s:
        a, b = tenant_of(s, "Alpha organisation"), tenant_of(s, "Beta organisation")
        own = s._store_of(a)
        held = []
        try:
            if store.kind(url) == "sqlite":   # the pool's bound
                for _ in range(store.POOL + store.POOL_MORE):
                    held.append(own._engine.connect())
                with pytest.raises(store.Busy):
                    s.record(a)
                assert s.record(b) == []   # another customer does not wait
            else:   # the installation's count, held by one call of A's
                context = own._read()
                held.append(context)
                context.__enter__()
                for t in (a, b):
                    with pytest.raises(store.Busy):
                        s.record(t)
        finally:
            for c in held:
                c.__exit__(None, None, None) if hasattr(c, "gen") else c.close()
        assert s.record(a) == []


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
    assert cli.main(["server", "upgrade-store", "--db", url, cli.UNDONE]) == 1
    out = capsys.readouterr()
    assert "beta-organisation: the form %d to %d" % (store.VERSION - 1, store.VERSION) in out.out
    assert "gamma-organisation" in out.err and "the others are moved" in out.err
    assert store.form_of(urls[b]) == store.VERSION
    with store.open(url) as s:
        assert s.not_served() == {c: "missing"}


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
