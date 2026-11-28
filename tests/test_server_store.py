"""ADR-0002, decisions 1, 2, 3, 5, 6 and 7: the server's store, on SQLite and on each database
RAQIB2_TEST_DATABASES names. None skips."""

import ast
import inspect
import os

import pytest
from raqib import event

import server_fixtures as fx
from raqib2.server import store

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STORE_PY = os.path.join(ROOT, "raqib2", "server", "store.py")


@pytest.fixture(params=fx.PARAMS, ids=fx.IDS)
def url(request, tmp_path):
    yield from fx.database(request.param, tmp_path)


def python_files():
    for folder in ("raqib2", "tools", "tests"):
        for base, _dirs, names in os.walk(os.path.join(ROOT, folder)):
            for name in names:
                if name.endswith(".py"):
                    yield os.path.join(base, name)


def imports(path):
    with open(path, "rb") as handle:
        tree = ast.parse(handle.read())
    found = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            found.update(alias.name.partition(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.level == 0:
            found.add(node.module.partition(".")[0])
    return found, tree


# --- decision 1: one layer, and no SQL outside it ----------------------------------------------------------------

def test_only_the_store_imports_the_database_library_and_nothing_imports_a_driver():
    library, drivers = [], []
    for path in python_files():
        names, _tree = imports(path)
        if "sqlalchemy" in names:
            library.append(os.path.relpath(path, ROOT).replace(os.sep, "/"))
        if names & {"psycopg", "psycopg2", "sqlite3", "pymysql", "MySQLdb", "pyodbc", "oracledb"}:
            drivers.append(path)
    assert library == ["raqib2/server/store.py"]
    assert drivers == []


def test_the_store_writes_no_sql_by_hand_and_reads_no_clock():
    names, tree = imports(STORE_PY)
    assert not names & {"time", "datetime", "sqlite3"}
    by_hand = {"text", "literal_column", "literal", "DDL", "column", "table", "exec_driver_sql", "TextClause"}
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            assert not {alias.name for alias in node.names} & by_hand
        if isinstance(node, ast.Attribute):
            assert node.attr not in by_hand | {"now", "utcnow", "today", "monotonic", "perf_counter"}, node.attr
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "execute":
            assert not (node.args and isinstance(node.args[0], ast.Constant)), "SQL by hand"


# --- decision 2 and 7: the lists by name; the databases of a run -------------------------------------------------

def test_supported_and_written_for_are_two_lists_apart_by_name():
    assert store.SUPPORTED == ("sqlite", "postgresql")
    assert store.WRITTEN_FOR == ("mysql", "mariadb", "mssql", "oracle")
    assert not set(store.SUPPORTED) & set(store.WRITTEN_FOR)


def test_the_databases_of_a_run_are_sqlite_and_each_one_given():
    given = os.environ.get("RAQIB2_TEST_DATABASES", "").split()
    assert fx.IDS[0] == "sqlite" and fx.PARAMS == list(range(1 + len(given)))
    assert [store.kind(u) for u in given] == [i.split("-", 1)[1] for i in fx.IDS[1:]]


# --- decision 5: the schema has a number -------------------------------------------------------------------------

def test_a_new_database_gets_the_schema_at_its_version_and_keeps_it(url):
    with store.open(url) as s:
        assert s.version == store.VERSION == 1
    with store.open(url) as s:
        assert s.version == store.VERSION


def test_a_schema_newer_than_the_store_knows_is_refused(url, monkeypatch):
    store.open(url).close()
    monkeypatch.setattr(store, "VERSION", 0)
    for opening in (store.open, store.open_source):
        with pytest.raises(store.StoreError, match="newer than this store knows"):
            opening(url)


def test_an_older_schema_is_moved_forward_step_by_step_and_a_source_is_not(url, monkeypatch):
    store.open(url).close()
    steps = []
    monkeypatch.setattr(store, "VERSION", 3)
    monkeypatch.setattr(store, "STEPS", {2: lambda c: steps.append(2)})
    with pytest.raises(store.StoreError, match="no step moves a schema of version 1"):
        store.open(url)
    monkeypatch.setattr(store, "STEPS", {1: lambda c: steps.append(1), 2: lambda c: steps.append(2)})
    with pytest.raises(store.StoreError, match="older than this store's"):
        store.open_source(url)
    assert steps == []
    with store.open(url) as s:
        assert s.version == 3
    assert steps == [1, 2]
    with store.open(url) as s:
        assert s.version == 3
    assert steps == [1, 2]


# --- decision 6: tenants and endpoints -------------------------------------------------------------------------

def test_a_tenant_is_held_once_under_its_id(url):
    with store.open(url) as s:
        tenant = store.new_tenant_id()
        assert len(tenant) == 32 and tenant != store.new_tenant_id()
        s.tenant_add(tenant, "Alpha organisation", fx.at(0))
        with pytest.raises(store.StoreError, match="held already"):
            s.tenant_add(tenant, "Another name", fx.at(1))
        assert s.tenant(tenant) == {"tenant": tenant, "name": "Alpha organisation", "made": fx.at(0)}
        assert s.provider_tenants() == [tenant]
        with pytest.raises(store.StoreError, match="32 hexadecimal"):
            s.tenant("not an id")


def test_an_endpoint_is_held_with_its_versions_what_it_cannot_see_and_when_it_was_heard(url):
    with store.open(url) as s:
        tenant = store.new_tenant_id()
        with pytest.raises(store.Unknown):
            s.endpoint_heard(tenant, "ep.example", "0.17.0", "p-1", [], fx.at(0))
        s.tenant_add(tenant, "Alpha organisation", fx.at(0))
        s.endpoint_heard(tenant, "ep.example", "0.17.0", "p-1", ["the Windows record"], fx.at(1))
        s.endpoint_heard(tenant, "ep.example", "0.17.0", "p-2", [], fx.at(2))
        s.endpoint_heard(tenant, "another.example", "0.16.0", "p-1", ["a", "b"], fx.at(3))
        assert s.endpoint(tenant, "ep.example") == {"tenant": tenant, "name": "ep.example", "engine": "0.17.0",
                                                    "policy": "p-2", "heard": fx.at(2), "beat": store.BEAT,
                                                    "blind": []}
        assert [e["name"] for e in s.endpoints(tenant)] == ["another.example", "ep.example"]
        assert s.endpoint(tenant, "none.example") is None


# --- decision 6: events, taken once; a break kept and marked; receipt beside -------------------------------------

def held(url, tmp_path, word="alpha"):
    s = store.open(url)
    tenant = store.new_tenant_id()
    s.tenant_add(tenant, "Alpha organisation", fx.at(0))
    s.endpoint_heard(tenant, "ep.example", fx.ENGINE_VERSION, "p-1", [], fx.at(0))
    lines = fx.written_run(tmp_path / ("%s.jsonl" % word), "%s-run" % word, "host.example", 6)
    return s, tenant, lines


def test_a_run_the_engine_wrote_is_taken_whole_line_by_line(url, tmp_path):
    s, tenant, lines = held(url, tmp_path)
    with s:
        got = [s.take(tenant, "ep.example", line, fx.at(10 + i)) for i, line in enumerate(lines)]
        assert [g["answer"] for g in got] == ["taken"] * 6 and [g["broken"] for g in got] == [None] * 6
        assert [g["after"] for g in got] == [None] + [event.digest(x) for x in lines[:-1]]
        rows = s.events(tenant)
        assert [r["line"] for r in rows] == [x.decode("ascii") for x in lines]
        assert [(r["host"], r["run"], r["n"]) for r in rows] == [("host.example", "alpha-run", n) for n in range(1, 7)]
        assert s.heads(tenant) == {("ep.example", "host.example", "alpha-run"): event.digest(lines[-1])}
        assert [c["state"] for c in event.chains(lines)] == [event.WHOLE]


def test_a_line_held_is_answered_as_held_and_taken_once(url, tmp_path):
    s, tenant, lines = held(url, tmp_path)
    with s:
        first = s.take(tenant, "ep.example", lines[0], fx.at(10))
        for again in (lines[0], lines[0] + b"\n", lines[0] + b"\r\n", lines[0].decode("ascii")):
            assert s.take(tenant, "ep.example", again, fx.at(11)) == dict(first, answer="held")
        assert s.count(tenant, "events") == 1
        assert s.events(tenant)[0]["received"] == fx.at(10)


def test_the_time_of_receipt_is_beside_the_line_and_never_in_it(url, tmp_path):
    s, tenant, lines = held(url, tmp_path)
    with s:
        s.take(tenant, "ep.example", lines[0], fx.at(59, 9))
        (row,) = s.events(tenant)
        assert row["received"] == fx.at(59, 9) and row["line"] == lines[0].decode("ascii")
        assert fx.at(59, 9) not in row["line"] and row["digest"] == event.digest(lines[0])
        for bad in ("2026-11-28 10:00:00", "2026-11-28T10:00:00Z", 1764324000, None):
            with pytest.raises(store.StoreError, match="one written form"):
                s.take(tenant, "ep.example", lines[1], bad)
        assert s.count(tenant, "events") == 1


def test_a_line_that_does_not_continue_its_run_is_kept_and_marked_a_break_as_the_engine_finds_it(url, tmp_path):
    s, tenant, lines = held(url, tmp_path)
    with s:
        sent = [lines[0], lines[1], lines[3], lines[4]]   # the third never arrives (a hole the queue left)
        got = [s.take(tenant, "ep.example", line, fx.at(10 + i)) for i, line in enumerate(sent)]
        assert [g["broken"] for g in got] == [None, None, "names", None]
        assert got[2]["after"] == event.digest(lines[1])   # both ends: the line held before it, and the line
        (walk,) = event.chains(sent)
        assert [p["line"] for p in walk["problems"]] == [3] and walk["problems"][0]["why"] == "names"
        late = fx.written_run(tmp_path / "late.jsonl", "late-run", "host.example", 3)[1:]   # begun before
        assert s.take(tenant, "ep.example", late[0], fx.at(20))["broken"] == "names"
        assert s.take(tenant, "ep.example", late[1], fx.at(21))["broken"] is None
        assert s.count(tenant, "events") == 6


def test_a_line_without_prev_or_with_one_not_of_its_shape_or_beginning_again_is_a_break(url, tmp_path):
    s, tenant, lines = held(url, tmp_path)
    with s:
        s.take(tenant, "ep.example", lines[0], fx.at(10))
        s.take(tenant, "ep.example", lines[1], fx.at(11))
        obj = event.chained(event.watch_start({}, event.facts(
            {"run": "alpha-run", "mode": "host"}, host="host.example", beat=60.0), fx.at(3), 3, rev=3), "x")
        bad_prev = event.line(obj)
        no_prev = event.line({k: v for k, v in obj.items() if k != "prev"})
        again = event.line(dict(obj, prev=event.FIRST))
        assert s.take(tenant, "ep.example", bad_prev, fx.at(12))["broken"] == "prev"
        assert s.take(tenant, "ep.example", no_prev, fx.at(13))["broken"] == "none"
        assert s.take(tenant, "ep.example", again, fx.at(14))["broken"] == "names"
        assert s.count(tenant, "events") == 5


def test_a_line_that_is_no_event_is_kept_with_its_reason_and_taken_once(url, tmp_path):
    s, tenant, _lines = held(url, tmp_path)
    with s:
        for raw in (b"not json", b"[1, 2]", b'{"kind": "watch"}', b"caf\xc3\xa9", b"{}\n{}"):
            got = s.take(tenant, "ep.example", raw, fx.at(10))
            assert got["answer"] == "taken" and got["broken"] == store.NOT_AN_EVENT, raw
            assert s.take(tenant, "ep.example", raw, fx.at(11))["answer"] == "held"
        rows = s.events(tenant)
        assert [r["line"] for r in rows] == ["not json", "[1, 2]", '{"kind": "watch"}', "caf\\xc3\\xa9", "{}\n{}"]
        assert {r["run"] for r in rows} == {None} and s.heads(tenant) == {}


def test_a_line_of_an_endpoint_the_tenant_does_not_hold_is_refused_and_runs_are_each_endpoint_s_own(url, tmp_path):
    s, tenant, lines = held(url, tmp_path)
    with s:
        with pytest.raises(store.Unknown, match="no endpoint of that name"):
            s.take(tenant, "other.example", lines[0], fx.at(10))
        s.endpoint_heard(tenant, "other.example", fx.ENGINE_VERSION, "p-1", [], fx.at(10))
        for name in ("ep.example", "other.example"):
            assert s.take(tenant, name, lines[0], fx.at(11)) == {
                "answer": "taken", "seq": s.count(tenant, "events"), "broken": None, "after": None}
        assert len(s.heads(tenant)) == 2


# --- decision 6: the administrators' record ----------------------------------------------------------------------

def test_the_record_is_chained_as_events_are_and_only_added_to(url):
    with store.open(url) as s:
        tenant = store.new_tenant_id()
        with pytest.raises(store.Unknown):
            s.record_add(tenant, "admin", "an act", fx.at(0))
        s.tenant_add(tenant, "Alpha organisation", fx.at(0))
        assert s.record_head(tenant) is None and s.record_check(tenant) == []
        added = [s.record_add(tenant, "admin", "act %d" % i, fx.at(i)) for i in range(1, 4)]
        assert [a["prev"] for a in added] == [event.FIRST] + [a["digest"] for a in added[:-1]]
        assert all(a["digest"] == event.digest(a["line"]) for a in added)
        assert [r["line"] for r in s.record(tenant)] == [a["line"] for a in added]
        assert s.record_head(tenant) == added[-1]["digest"] and s.record_check(tenant) == []
        assert '"tenant":"%s"' % tenant in added[0]["line"]
        public = sorted(n for n, v in vars(store.Store).items() if not n.startswith("_") and callable(v))
        assert [n for n in public if "record" in n] == ["record", "record_add", "record_check", "record_head"]
        with pytest.raises(store.StoreError, match="only into a store opened empty"):
            s.put_rows(tenant, "record", [])


# --- decision 4's source: a store opened to be read writes nothing -----------------------------------------------

def test_a_store_opened_to_be_read_writes_nothing(url, tmp_path):
    with store.open(url) as s:
        filled = fx.fill(s, tmp_path)
        before = fx.everything(s, filled["tenant"])
    tenant, other = filled["tenant"], store.new_tenant_id()
    with store.open_source(url) as r:
        assert r.read_only and not r.copying
        writes = [lambda: r.tenant_add(other, "Beta organisation", fx.at(0)),
                  lambda: r.endpoint_heard(tenant, filled["endpoint"], "9.9.9", "p-9", [], fx.at(0)),
                  lambda: r.take(tenant, filled["endpoint"], filled["lines"][2], fx.at(0)),
                  lambda: r.record_add(tenant, "admin", "an act", fx.at(0)),
                  lambda: r.account_add(tenant, "admin", "auditor", fx.KDF, fx.SALT, fx.SECRET, fx.at(0),
                                        ("admin", "an act")),
                  lambda: r.session_add(tenant, fx.SECRET, "admin", "form", fx.at(0)),
                  lambda: r.session_used(tenant, fx.SECRET, fx.at(0)),
                  lambda: r.session_end(tenant, fx.SECRET),
                  lambda: r.failure_add(tenant, "admin", fx.at(0), fx.at(0)),
                  lambda: r.failures_clear(tenant, "admin"),
                  lambda: r.first_run_take(fx.SECRET, "admin", fx.KDF, fx.SALT, fx.SECRET, fx.at(0),
                                           ("admin", "an act"))]
        for write in writes:
            with pytest.raises(store.StoreError, match="opened to be read"):
                write()
        assert fx.everything(r, tenant) == before and r.provider_tenants() == [tenant]


def test_a_source_that_is_not_there_is_refused_and_not_made(tmp_path):
    with pytest.raises(store.StoreError, match="no database is at the source"):
        store.open_source(fx.sqlite_url(tmp_path, "none.db"))
    assert not (tmp_path / "none.db").exists()
    store.open(fx.sqlite_url(tmp_path, "made.db")).close()
    store.drop(fx.sqlite_url(tmp_path, "made.db"))
    with pytest.raises(store.StoreError, match="holds no store"):
        store.open_source(fx.sqlite_url(tmp_path, "made.db"))


# --- ADR-0003 A-5: the beat an endpoint said; reads with a bound, newest first -----------------------------------

def test_an_endpoint_keeps_the_beat_it_last_said_and_the_default_where_it_never_said_one(url):
    with store.open(url) as s:
        tenant = store.new_tenant_id()
        s.tenant_add(tenant, "Alpha organisation", fx.at(0))
        s.endpoint_heard(tenant, "ep.example", "0.17.0", "p-1", [], fx.at(1))
        assert s.endpoint(tenant, "ep.example")["beat"] == store.BEAT == 60
        s.endpoint_heard(tenant, "ep.example", "0.17.0", "p-1", [], fx.at(2), beat=20.0)
        s.endpoint_heard(tenant, "ep.example", "0.17.0", "p-1", [], fx.at(3))
        assert s.endpoint(tenant, "ep.example")["beat"] == 20
        s.endpoint_heard(tenant, "ep.example", "0.17.0", "p-1", [], fx.at(4), beat=0.5)
        assert s.endpoint(tenant, "ep.example")["beat"] == 1
        for wrong in (0, -1, True, "60", store.BEAT_MOST + 1):
            with pytest.raises(store.StoreError, match="beat"):
                s.endpoint_heard(tenant, "ep.example", "0.17.0", "p-1", [], fx.at(5), beat=wrong)


def test_the_reads_of_the_pages_take_a_bound_and_run_newest_first(url, tmp_path):
    with store.open(url) as s:
        a = fx.fill(s, tmp_path)
        tenant = a["tenant"]
        seqs = [r["seq"] for r in s.events(tenant)]
        assert [r["seq"] for r in s.events(tenant, newest=True, limit=2)] == seqs[::-1][:2]
        assert [r["seq"] for r in s.events(tenant, newest=True, before=seqs[-2], limit=2)] == seqs[::-1][2:4]
        assert [r["kind"] for r in s.events(tenant)] == ["watch"] * 4 + [None]
        assert [r["seq"] for r in s.events(tenant, kinds=["watch"], newest=True)] == seqs[:4][::-1]
        assert s.events(tenant, kinds=["finding", "source-finding"]) == []
        assert [r["seq"] for r in s.record(tenant, newest=True, limit=1)] == [2]
        assert [r["seq"] for r in s.record(tenant, newest=True, before=2)] == [1]
        assert [e["name"] for e in s.endpoints(tenant, limit=1)] == [a["endpoint"]]
        assert s.endpoints(tenant, after=a["endpoint"]) == []
        assert s.record_check(tenant, after=1, limit=1) == [] and s.record_check(tenant, after=9) == [
            "entry 9: not there"]
        for wrong in (lambda: s.events(tenant, limit=0), lambda: s.events(tenant, kinds=[]),
                      lambda: s.events(tenant, before="9"), lambda: s.record(tenant, limit=store.BATCH_MOST + 1)):
            with pytest.raises(store.StoreError):
                wrong()


# --- ADR-0003 decisions 3 and 4, A-2 and A-3: the first run, accounts, sessions, failures -------------------------

def test_the_first_run_is_kept_beside_the_first_tenant_and_taken_once(url):
    with store.make(url) as s:
        assert s.first_run_open() is False
        tenant = store.new_tenant_id()
        s.tenant_add(tenant, "Alpha organisation", fx.at(0), code="11" * 32)
        with pytest.raises(store.StoreError, match="first-run code is kept already"):
            s.tenant_add(store.new_tenant_id(), "Beta organisation", fx.at(1), code="22" * 32)
        with pytest.raises(store.StoreError, match="name is held already"):
            s.tenant_add(store.new_tenant_id(), "Alpha organisation", fx.at(1))
        assert s.tenant_named("Alpha organisation") == tenant and s.tenant_named("Beta organisation") is None
        assert s.first_run_open() is True
        take = lambda code: s.first_run_take(code, "first-admin", fx.KDF, fx.SALT, fx.SECRET, fx.at(2),
                                             ("first-admin", "the first run"))
        with pytest.raises(store.StoreError, match="no first run is open with that code"):
            take("22" * 32)
        assert s.first_run_open() is True and s.accounts(tenant) == []
        assert take("11" * 32) == {"tenant": tenant, "name": "Alpha organisation"}
        assert s.first_run_open() is False
        with pytest.raises(store.StoreError, match="no first run is open with that code"):
            take("11" * 32)
        assert s.accounts(tenant) == [{"name": "first-admin", "role": "administrator", "made": fx.at(2),
                                       "maker": "first-admin"}]
        assert [r["what"] for r in s.record(tenant)] == ["the first run"] and s.record_check(tenant) == []
    with pytest.raises(store.StoreError, match="not empty"):
        store.make(url)


def test_an_account_keeps_a_digest_and_one_role_and_its_making_is_recorded_with_it(url):
    with store.open(url) as s:
        tenant = store.new_tenant_id()
        s.tenant_add(tenant, "Alpha organisation", fx.at(0))
        add = lambda name, role: s.account_add(tenant, name, role, fx.KDF, fx.SALT, fx.SECRET, fx.at(1),
                                                ("maker", "made %s" % name))
        add("one", "analyst")
        with pytest.raises(store.StoreError, match="held in this tenant already"):
            add("one", "auditor")
        with pytest.raises(store.StoreError, match="role: one of administrator, analyst, auditor"):
            add("two", "owner")
        assert s.account(tenant, "one") == {"tenant": tenant, "name": "one", "role": "analyst", "kdf": fx.KDF,
                                            "salt": fx.SALT, "digest": fx.SECRET, "made": fx.at(1), "maker": "maker"}
        assert "digest" not in s.accounts(tenant)[0] and "salt" not in s.accounts(tenant)[0]
        assert [r["what"] for r in s.record(tenant)] == ["made one"]
        assert store.ROLES == ("administrator", "analyst", "auditor")


def test_a_session_is_a_row_named_by_a_digest_and_ends(url):
    with store.open(url) as s:
        tenant = store.new_tenant_id()
        s.tenant_add(tenant, "Alpha organisation", fx.at(0))
        with pytest.raises(store.Unknown):
            s.session_add(tenant, fx.SECRET, "one", "form-value", fx.at(1))
        s.account_add(tenant, "one", "auditor", fx.KDF, fx.SALT, fx.SECRET, fx.at(1), ("maker", "made one"))
        s.session_add(tenant, fx.SECRET, "one", "form-value", fx.at(2))
        s.session_used(tenant, fx.SECRET, fx.at(3))
        assert s.session(tenant, fx.SECRET) == {"account": "one", "role": "auditor", "form": "form-value",
                                                "made": fx.at(2), "used": fx.at(3)}
        assert s.session_end(tenant, fx.SECRET) == 1 and s.session(tenant, fx.SECRET) is None
        assert s.session_end(tenant, fx.SECRET) == 0
        with pytest.raises(store.Unknown):
            s.session_used(tenant, fx.SECRET, fx.at(4))


def test_failed_sign_ins_are_counted_by_tenant_and_account_and_begin_again_after_a_while(url):
    with store.open(url) as s:
        tenant = store.new_tenant_id()
        s.tenant_add(tenant, "Alpha organisation", fx.at(0))
        assert s.failures(tenant, "one") is None
        assert [s.failure_add(tenant, "one", fx.at(i), fx.at(0)) for i in range(3)] == [1, 2, 3]
        assert s.failures(tenant, "one") == {"failed": 3, "last": fx.at(2)}
        assert s.failure_add(tenant, "one", fx.at(30), fx.at(10)) == 1
        assert s.failures_clear(tenant, "one") == 1 and s.failures(tenant, "one") is None
        with pytest.raises(store.Unknown):
            s.failure_add(store.new_tenant_id(), "one", fx.at(1), fx.at(0))


# --- decision 3 and ADR-0003 A-2: tenancy is the store's - the walk of every public method ------------------------

WALK = {
    "provider_tenants": "the installation's (A-2), the provider's own list: both ids and nothing else of either",
    "tenant_add": "the installation's (A-2): the first's id or name given again is refused; the first is unchanged",
    "tenant_named": "the installation's (A-2): a name finds its own tenant's id, and nothing else of any",
    "first_run_open": "the installation's (A-2): a yes or a no",
    "first_run_take": "the installation's (A-2): a code not the one kept is refused; once taken it is void",
    "tenant": "the second's own row only",
    "endpoint_heard": "the second's endpoint of the first's name is its own; the first's is unchanged",
    "endpoint": "the first's endpoint, asked by its name, is not found",
    "endpoints": "none of the first's",
    "take": "the first's line, sent by the second, is the second's own and new (never answered as held)",
    "events": "none of the first's",
    "heads": "none of the first's runs",
    "record_add": "the second's record begins at first, not after the first's",
    "record": "none of the first's entries",
    "record_head": "None, not the first's last value",
    "record_check": "the second's own record",
    "account_add": "the second's account of the first's name is its own; the first's is unchanged",
    "account": "the first's account, asked by its name, is not found",
    "accounts": "none of the first's",
    "session_add": "the second's session of the first's digest is its own; the first's is unchanged",
    "session": "the first's session, asked by its digest, is not found",
    "session_used": "the first's session, marked by the second, is unknown; the first's is unchanged",
    "session_end": "the first's session, ended by the second, ends nothing",
    "failures": "none of the first's",
    "failure_add": "the second's count under the first's account's name begins at one; the first's is unchanged",
    "failures_clear": "the second's own count; the first's stays",
    "count": "the second's own rows",
    "rows": "none of the first's rows",
    "put_rows": "the first's rows put under the second are refused",
}
NOT_DATA = {"close": "lets go of the connections; reads and writes nothing"}


def test_the_installation_s_own_methods_are_a_2_s_list_and_nothing_beside_it():
    assert store.INSTALLATION == ("provider_tenants", "tenant_add", "tenant_named", "first_run_open",
                                  "first_run_take")
    untenanted = {name for name in WALK
                  if list(inspect.signature(getattr(store.Store, name)).parameters)[:2] != ["self", "tenant"]}
    assert untenanted == set(store.INSTALLATION) - {"tenant_add"}


def test_every_public_method_of_the_store_is_named_in_the_walk():
    public = {n for n, v in vars(store.Store).items() if not n.startswith("_") and callable(v)}
    assert public == set(WALK) | set(NOT_DATA)


def test_every_method_but_the_installation_s_takes_the_tenant_first_and_has_no_form_without_it():
    for name in WALK:
        params = inspect.signature(getattr(store.Store, name)).parameters
        if name in store.INSTALLATION:
            continue
        assert list(params)[:2] == ["self", "tenant"], name
        assert params["tenant"].default is inspect.Parameter.empty, name


def test_a_second_tenant_reads_nothing_of_the_first_and_changes_nothing_of_it(url, tmp_path):
    with store.open_empty(url) as s:
        a = fx.fill(s, tmp_path)
        first, line, who, digest = a["tenant"], a["lines"][0], a["who"], "11" * 32
        s.account_add(first, who, "administrator", fx.KDF, fx.SALT, fx.SECRET, fx.at(40), (who, "alpha act account"))
        s.session_add(first, digest, who, "alpha-form-value", fx.at(41))
        s.failure_add(first, who, fx.at(42), fx.at(0))
        gamma, code = store.new_tenant_id(), "22" * 32
        s.tenant_add(gamma, "Gamma organisation", fx.at(43), code=code)
        b = store.new_tenant_id()
        s.tenant_add(b, "Beta organisation", fx.at(0, 5))

        def mine(tenant):
            return (fx.everything(s, tenant), s.accounts(tenant), s.account(tenant, who), s.session(tenant, digest),
                    s.failures(tenant, who))

        before = mine(first)
        marks = fx.marks(a) + ["alpha-form-value", digest]
        walked = set()

        def walk(name, call):
            walked.add(name)
            try:
                got = call()
            except store.StoreError as exc:
                got = exc
            text = repr(got)
            assert [m for m in marks if m in text] == [], (name, text)
            return got

        assert sorted(s.provider_tenants()) == sorted([first, b, gamma])
        walked.add("provider_tenants")
        assert walk("tenant_named", lambda: s.tenant_named("Beta organisation")) == b
        assert walk("tenant_named", lambda: s.tenant_named("None organisation")) is None
        assert walk("first_run_open", lambda: s.first_run_open()) is True
        assert walk("tenant", lambda: s.tenant(b))["name"] == "Beta organisation"
        assert walk("endpoint", lambda: s.endpoint(b, a["endpoint"])) is None
        assert walk("endpoints", lambda: s.endpoints(b)) == []
        assert walk("events", lambda: s.events(b) + s.events(b, endpoint=a["endpoint"]) + s.events(
            b, newest=True, kinds=["watch"])) == []
        assert walk("heads", lambda: s.heads(b)) == {}
        assert walk("record", lambda: s.record(b) + s.record(b, newest=True)) == []
        assert walk("record_head", lambda: s.record_head(b)) is None
        assert walk("record_check", lambda: s.record_check(b)) == []
        assert walk("account", lambda: s.account(b, who)) is None
        assert walk("accounts", lambda: s.accounts(b)) == []
        assert walk("session", lambda: s.session(b, digest)) is None
        assert walk("failures", lambda: s.failures(b, who)) is None
        assert isinstance(walk("session_used", lambda: s.session_used(b, digest, fx.at(1, 5))), store.Unknown)
        assert walk("session_end", lambda: s.session_end(b, digest)) == 0
        assert walk("count", lambda: [s.count(b, t) for t in store.ORDER]) == [1] + [0] * (len(store.ORDER) - 1)
        assert [[r["tenant"] for r in rows] for rows in walk("rows", lambda: [s.rows(b, t) for t in store.ORDER])
                ] == [[b]] + [[]] * (len(store.ORDER) - 1)

        assert isinstance(walk("tenant_add", lambda: s.tenant_add(first, "Beta organisation", fx.at(1, 5))),
                          store.StoreError)
        assert isinstance(walk("tenant_add", lambda: s.tenant_add(store.new_tenant_id(), a["name"], fx.at(1, 5))),
                          store.StoreError)
        take = lambda given: s.first_run_take(given, "gamma-admin", fx.KDF, fx.SALT, fx.SECRET, fx.at(2, 5),
                                              ("gamma-admin", "gamma act first run"))
        assert isinstance(walk("first_run_take", lambda: take(digest)), store.StoreError)
        assert walk("first_run_take", lambda: take(code)) == {"tenant": gamma, "name": "Gamma organisation"}
        assert isinstance(walk("first_run_take", lambda: take(code)), store.StoreError)
        assert s.first_run_open() is False
        assert isinstance(walk("take", lambda: s.take(b, a["endpoint"], line, fx.at(2, 5))), store.Unknown)
        assert walk("endpoint_heard", lambda: s.endpoint_heard(b, a["endpoint"], "9.9.9", "beta-policy",
                                                               ["beta"], fx.at(3, 5), beat=5)) is None
        assert walk("take", lambda: s.take(b, a["endpoint"], line, fx.at(4, 5))) == {
            "answer": "taken", "seq": 1, "broken": None, "after": None}
        assert walk("record_add", lambda: s.record_add(b, "beta-admin", "beta act", fx.at(5, 5)))["prev"] == (
            event.FIRST)
        assert walk("account_add", lambda: s.account_add(b, who, "auditor", fx.KDF, fx.SALT, fx.SECRET,
                                                         fx.at(6, 5), ("beta-admin", "beta act account"))) is None
        assert walk("session_add", lambda: s.session_add(b, digest, who, "beta-form", fx.at(7, 5))) is None
        assert walk("failure_add", lambda: s.failure_add(b, who, fx.at(8, 5), fx.at(0))) == 1
        assert walk("failures_clear", lambda: s.failures_clear(b, who)) == 1
        for table in store.ORDER:
            refused = walk("put_rows", lambda: s.put_rows(b, table, s.rows(first, table)))
            assert isinstance(refused, store.StoreError) and "another tenant" in str(refused)

        assert walked == set(WALK)
        assert mine(first) == before
        assert [r["tenant"] for r in s.events(b)] == [b] and s.record_check(b) == []
        assert s.account(b, who)["role"] == "auditor" and s.session(b, digest)["form"] == "beta-form"
