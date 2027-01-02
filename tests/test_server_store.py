"""ADR-0002 with its Amendment A, and ADR-0003's store: the server's store, on SQLite and on each database
RAQIB2_TEST_DATABASES names. None skips."""

import ast
import inspect
import os
import re
import threading

import pytest
from raqib import event

import needs
import server_fixtures as fx
from raqib2 import cli
from raqib2.server import store

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STORE_PY = os.path.join(ROOT, "raqib2", "server", "store.py")
ARABIC = "".join(chr(c) for c in (0x0645, 0x0646, 0x0638, 0x0645, 0x0629))   # a word of five letters, two bytes each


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


def tenant_of(s, name="Alpha organisation", at=None):
    tenant = store.new_tenant_id()
    s.tenant_add(tenant, name, at or fx.at(0))
    return tenant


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


BY_HAND = {"STATISTICS": {"sqlite": "ANALYZE", "postgresql": "ANALYZE"},   # ADR-0020 A-11
           "DEADLINE": {"postgresql": "SET LOCAL statement_timeout = %d"},   # ADR-0023 C-6
           "HELD": {"sqlite": "BEGIN", "postgresql": "LOCK TABLE %s IN SHARE MODE"},   # ADR-0023 A-11
           "PRAGMAS": {"sqlite": ("PRAGMA temp_store = MEMORY",)},   # ADR-0023 decision 3
           "LOCKED": {"sqlite": "BEGIN EXCLUSIVE"}}   # ADR-0023 H-3 (S-2)
DRIVER = {"exec_driver_sql", "cursor", "connection", "dbapi_connection", "driver_connection", "executescript",
          "executemany"}   # every road by which a statement could reach the driver below SQLAlchemy's constructs


def test_the_store_writes_no_sql_by_hand_but_its_five_and_reads_no_clock():
    """ADR-0002 decision 1 and ADR-0023 I-5 (7): the statements written by hand are five, named in one place (BY_HAND),
    held here exact; each reaches the driver by _by_hand alone - by the connection's exec_driver_sql or by the driver's
    own cursor - and no other line of the store reaches the driver at all."""
    names, tree = imports(STORE_PY)
    assert not names & {"time", "datetime", "sqlite3"}
    by_hand = {"text", "literal_column", "literal", "DDL", "column", "table", "exec_driver_sql", "TextClause"}
    road = [node for node in ast.walk(tree) if isinstance(node, ast.FunctionDef) and node.name == "_by_hand"]
    assert len(road) == 1
    inside = {id(node) for node in ast.walk(road[0])}
    reached, called = [], []
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            assert not {alias.name for alias in node.names} & by_hand
        if isinstance(node, ast.Attribute) and node.attr in DRIVER:
            if id(node) in inside:
                reached.append(node.attr)
                continue
            raise AssertionError("the driver reached outside _by_hand: %s at line %d" % (node.attr, node.lineno))
        if isinstance(node, ast.Attribute):
            assert node.attr not in by_hand | {"now", "utcnow", "today", "monotonic", "perf_counter"}, node.attr
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "execute":
            assert not (node.args and isinstance(node.args[0], (ast.Constant, ast.JoinedStr, ast.BinOp))), \
                "SQL by hand"
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "_by_hand":
            assert isinstance(node.args[1], ast.Constant) and node.args[1].value in BY_HAND, node.lineno
            called.append(node.args[1].value)
    assert sorted(reached) == ["connection", "cursor", "exec_driver_sql"]   # the two roads, in the one function
    assert set(called) == set(BY_HAND)   # each of the five given by name, and no other
    assert store.BY_HAND == BY_HAND
    assert (store.STATISTICS, store.DEADLINE, store.HELD, store.PRAGMAS, store.LOCKED) == tuple(BY_HAND.values())
    with pytest.raises(store.StoreError, match="no statement by hand"):
        store._by_hand(None, "VACUUM", "sqlite")
    with pytest.raises(store.StoreError, match="no statement by hand"):
        store._by_hand(None, "LOCKED", "postgresql")


def test_millis_is_the_civil_calendar_worked_by_hand():
    assert store.millis("1970-01-01T00:00:00.000Z") == 0
    assert store.millis("2026-11-28T10:00:00.250Z") == 1795860000250
    assert store.millis("2000-03-01T00:00:00.000Z") - store.millis("2000-02-28T00:00:00.000Z") == 2 * 86400000


# --- decision 2 and 7: the lists by name; the databases of a run (A-6) -------------------------------------------

def test_supported_and_written_for_are_two_lists_apart_by_name():
    assert store.SUPPORTED == ("sqlite", "postgresql")
    assert store.WRITTEN_FOR == ("mysql", "mariadb", "mssql", "oracle")
    assert not set(store.SUPPORTED) & set(store.WRITTEN_FOR)


def test_the_databases_of_a_run_are_sqlite_and_each_one_given():
    given = os.environ.get("RAQIB2_TEST_DATABASES", "").split()
    assert fx.IDS[0] == "sqlite" and fx.PARAMS == list(range(1 + len(given)))
    assert [store.kind(u) for u in given] == [i.split("-", 1)[1] for i in fx.IDS[1:]]


def test_a_database_given_that_holds_a_table_is_refused_and_untouched(tmp_path):
    at = fx.sqlite_url(tmp_path)
    store.make(at).close()
    before = fx.held_tables(at)
    with pytest.raises(fx.GivenNotEmpty, match="holds %d table" % len(before)):
        fx.refuse_held(at)
    assert fx.held_tables(at) == before
    assert not hasattr(store, "drop")   # A-5: drop left the product; the tests keep their own


# --- decision 5: the schema has a number, in one row under its key ------------------------------------------------

def customer_store(url):
    """ADR-0023: an installation at url holding one customer; (the URL of that customer's own store, its tenant)."""
    with store.open(url) as s:
        tenant = tenant_of(s)
        return fx.store_url(s, tenant), tenant


def test_a_new_database_gets_the_schema_at_its_version_and_keeps_it(url):
    with store.open(url) as s:   # ADR-0023: a directory of its own form, and a store for each customer at VERSION
        assert s.directory_version == store.DIRECTORY_VERSION == 2 and s.version == store.VERSION
        tenant = tenant_of(s)
        assert fx.store_of(s, tenant).version == store.VERSION == 13   # 13: ADR-0022
    with store.open(url) as s:
        assert s.directory_version == store.DIRECTORY_VERSION and fx.store_of(s, tenant).version == store.VERSION
    assert store.form_of(fx.store_url(store.open(url), tenant)) == store.VERSION
    assert [c.name for c in store.SCHEMA.primary_key.columns] == ["one"]
    assert [c.name for c in store.DIRECTORY.primary_key.columns] == ["one"]


def test_a_schema_newer_than_the_store_knows_is_refused(url, monkeypatch):
    curl, tenant = customer_store(url)
    monkeypatch.setattr(store, "VERSION", 0)
    with pytest.raises(store.StoreError, match="newer than this store knows"):
        store.form_of(curl)
    with store.open(url) as s:   # ADR-0023 decision 4: that customer is not served; the directory opens
        assert s.not_served() == {tenant: "unreadable"}
    monkeypatch.setattr(store, "DIRECTORY_VERSION", 0)
    for opening in (store.open, store.open_source):
        with pytest.raises(store.StoreError, match="newer than this code knows"):
            opening(url)


def test_an_older_schema_is_moved_forward_step_by_step_by_its_one_road_and_no_opening_moves_it(url, monkeypatch):
    """ADR-0017 A-1: move() alone moves a store, step by step, each said; every opening refuses an older store (ADR-0023:
    the customer whose store is older is not served)."""
    curl, tenant = customer_store(url)
    steps, now = [], store.VERSION   # the database is made at this store's version (8: ADR-0017)
    monkeypatch.setattr(store, "VERSION", now + 2)
    monkeypatch.setattr(store, "STEPS", {now + 1: lambda c: steps.append(now + 1)})
    with pytest.raises(store.StoreError, match="no step moves a schema of version %d" % now):
        store.move(curl, lambda *a: None)
    monkeypatch.setattr(store, "STEPS", {now: lambda c: steps.append(now), now + 1: lambda c: steps.append(now + 1)})
    for opening in (store.open_source, store.open):
        with opening(url) as s:
            assert s.not_served() == {tenant: "older"}
            with pytest.raises(store.NotServed, match="its store is of an older form"):
                s.tenant(tenant)
    with pytest.raises(store.Older, match="older than this number's .* moved forward by `raqib2 server "
                                          "upgrade-store` alone"):
        store._customer_open(curl, tenant)
    assert steps == [] and store.form_of(curl) == now
    said = []
    assert store.move(curl, lambda *a: said.append(a)) == (now, now + 2)
    assert steps == [now, now + 1] and said == [(now, now + 1, None), (now + 1, now + 2, None)]
    with store.open(url) as s:
        assert s.not_served() == {} and fx.store_of(s, tenant).version == now + 2
    assert store.move(curl, lambda *a: said.append(a)) == (now + 2, now + 2) and steps == [now, now + 1]


def test_a_step_that_fails_leaves_nothing_of_itself_and_the_steps_before_it_are_kept(url, monkeypatch):
    curl, _tenant = customer_store(url)
    now = store.VERSION
    monkeypatch.setattr(store, "VERSION", now + 2)

    def failing(c):
        c.execute(store.insert(store.TENANTS).values(tenant="ab" * 16, key="k", name="n", made=fx.at(0),
                                                       suffix="s", factor=0))
        raise store.StoreError("a made-up step that fails")
    monkeypatch.setattr(store, "STEPS", {now: lambda c: None, now + 1: failing})
    with pytest.raises(store.StoreError, match="a made-up step that fails"):
        store.move(curl, lambda *a: None)
    assert store.form_of(curl) == now + 1   # the step before it is kept
    engine = store._engine(curl)
    try:
        with engine.connect() as c:   # the failed step left nothing of itself
            assert c.execute(store.select(store.func.count()).select_from(store.TENANTS)).scalar_one() == 1
    finally:
        engine.dispose()


def test_a_step_that_fails_after_making_tables_keeps_the_form_before_and_what_is_left_is_said(url, monkeypatch,
                                                                                            capsys):
    """ADR-0018 A-10 (G-2), measured: a step that fails after it made its tables and indexes leaves the store at the
    form before it; on PostgreSQL nothing of it is left, on SQLite its tables and indexes may be, and the move's words
    say which; running the move again is harmless. ADR-0023 decision 4: upgrade-store moves each customer's store
    through the directory, said by its suffix."""
    curl, _tenant = customer_store(url)
    fx.older(curl, store.VERSION - 1)
    real = store.STEPS[store.VERSION - 1]

    def failing(c):
        real(c)
        raise store.StoreError("a made-up step that fails after its tables")
    monkeypatch.setitem(store.STEPS, store.VERSION - 1, failing)
    assert cli.main(["server", "upgrade-store", "--db", url, cli.UNDONE]) == 1
    said = capsys.readouterr().err
    assert store.form_of(curl) == store.VERSION - 1 and "alpha-organisation: FAILED" in said
    left = "raqib2_sso" in fx.held_tables(curl)   # the last step's own table (ADR-0022 decision 20)
    if store.kind(url) == "sqlite":
        assert left and "may have left tables or indexes it had made" in said   # as measured
    else:
        assert not left and "the one that failed left nothing" in said
    monkeypatch.setitem(store.STEPS, store.VERSION - 1, real)
    assert fx.moved(curl) == [(store.VERSION - 1, store.VERSION, None)] and store.form_of(curl) == store.VERSION


def test_a_database_with_no_store_another_s_tables_or_a_copy_s_mark_is_not_moved(url, tmp_path):
    with pytest.raises(store.Empty):
        store.form_of(fx.sqlite_url(tmp_path, "not-there.db"))
    assert not (tmp_path / "not-there.db").exists()
    with pytest.raises(store.Empty):
        store.move(url, lambda *a: None)
    store.open_empty(url).close()   # a copy's mark
    for opening in (store.open, store.open_source):
        with pytest.raises(store.StoreError, match="marked as being copied"):
            opening(url)
    with pytest.raises(store.StoreError, match="marked as being copied"):
        store.held_form(url)
    with pytest.raises(store.StoreError, match="an installation's directory, not a store"):
        store.move(url, lambda *a: None)
    assert "SQLite file" in store.named(fx.sqlite_url(tmp_path, "x.db"))
    said = store.named("postgresql+psycopg:///raqib2?host=db.example&user=made-up-user&password=a-made-up-secret")
    assert said == "the postgresql database raqib2 on db.example" and "secret" not in said and "user" not in said


# --- A-2: a database the store cannot use ------------------------------------------------------------------------

class Failing:
    """A stand-in engine whose first connection fails as a driver can, outside the library's own errors."""

    dialect = type("Dialect", (), {"name": "sqlite"})()

    def connect(self):
        raise TypeError("a driver's own failure, with a value in it")

    def dispose(self):
        pass


def test_a_first_connection_that_fails_is_said_in_the_store_s_words_and_every_command_ends_2(tmp_path, monkeypatch,
                                                                                            capsys):
    monkeypatch.setattr(store, "create_engine", lambda *a, **k: Failing())
    monkeypatch.setattr(store, "sa_event", type("Events", (), {"listen": staticmethod(lambda *a: None)}))
    at = fx.sqlite_url(tmp_path)
    for opening in (store.open, store.open_source, store.open_empty, store.make):
        with pytest.raises(store.StoreError) as got:
            opening(at)
        assert "value in it" not in str(got.value)
        assert str(got.value) in ("cannot use the database of the kind sqlite: its first connection failed "
                                  "(TypeError)", "no database is at the source (a SQLite file that is not there is "
                                                 "not made)")
    for argv in (["db", "copy", "--from", at, "--to", fx.sqlite_url(tmp_path, "t.db")],
                 ["server", "init", "--db", at, "--organisation", "Alpha organisation"],
                 ["server", "run", "--db", at]):
        assert cli.main(argv) == 2, argv
    assert "Traceback" not in capsys.readouterr().err


def test_a_database_that_keeps_text_in_another_encoding_is_refused_in_plain_words(tmp_path, monkeypatch):
    real = store.func.lower
    monkeypatch.setattr(store, "ENCODING", {"sqlite": ("SQL_ASCII", ("UTF8",))})
    monkeypatch.setattr(store, "func", type("Func", (), {"current_setting": staticmethod(real),
                                                         "count": store.func.count, "max": store.func.max})())
    with pytest.raises(store.StoreError, match="keeps its text in the encoding sql_ascii; the store needs UTF8"):
        store.open(fx.sqlite_url(tmp_path))
    assert store.CONNECT["postgresql"] == {"client_encoding": "UTF8", "connect_timeout": 2}   # ADR-0023 A-2


# --- decision 6 and A-3: tenants, endpoints, names compared exactly, bounds in bytes -----------------------------

def test_a_tenant_is_held_once_under_its_id_and_its_name_once_exactly(url):
    with store.open(url) as s:
        tenant = store.new_tenant_id()
        assert len(tenant) == 32 and tenant != store.new_tenant_id()
        s.tenant_add(tenant, "Alpha organisation", fx.at(0))
        with pytest.raises(store.StoreError, match="id is held already"):
            s.tenant_add(tenant, "Another name", fx.at(1))
        with pytest.raises(store.StoreError, match="name is held already"):
            s.tenant_add(store.new_tenant_id(), "Alpha organisation", fx.at(1))
        others = ["alpha organisation", "Alpha organisation ", ARABIC + " organisation"]
        for name in others:
            s.tenant_add(store.new_tenant_id(), name, fx.at(2))
        assert len({s.tenant_named(n) for n in ["Alpha organisation"] + others}) == 4
        assert s.tenant(tenant) == {"tenant": tenant, "name": "Alpha organisation", "made": fx.at(0),
                                    "suffix": "alpha-organisation", "factor": 0}
        assert s.tenant(s.tenant_named(others[2]))["name"] == others[2]
        with pytest.raises(store.StoreError, match="32 hexadecimal"):
            s.tenant("not an id")


def test_an_endpoint_is_held_with_its_versions_what_it_cannot_see_and_when_it_was_heard(url):
    with store.open(url) as s:
        tenant = store.new_tenant_id()
        with pytest.raises(store.Unknown):
            s.endpoint_heard(tenant, "ep.example", "0.17.0", "p-1", [], fx.at(0))
        s.tenant_add(tenant, "Alpha organisation", fx.at(0))
        s.endpoint_heard(tenant, "ep.example", "0.17.0", "p-1", ["the Windows record"], fx.at(1))
        s.endpoint_heard(tenant, "ep.example", "0.17.0", "p-2", [ARABIC], fx.at(2))
        s.endpoint_heard(tenant, "another.example", "0.16.0", "p-1", ["a", "b"], fx.at(3))
        assert s.endpoint(tenant, "ep.example") == {
            "tenant": tenant, "key": store.name_key("ep.example"), "name": "ep.example", "engine": "0.17.0",
            "policy": "p-2", "heard": fx.at(2), "beat": store.BEAT, "breaks": 0, "blind": [ARABIC],
            "quiet": store.millis(fx.at(2)) + 3 * store.BEAT * 1000, "silent": 0, "waiting": 0, "more": 0,
            "file": None, "unwritten": 0, "identity": None, "identity_at": None, "host": None, "address": None,
            "os": None, "origin": None, "origin_at": None, "said": None, "identity_digest": None, "hardware": None,
            "identity_unwritten": 0}   # ADR-0007: nothing said of itself
        assert [e["name"] for e in s.endpoints(tenant)] == ["another.example", "ep.example"]
        assert s.endpoint(tenant, "none.example") is None


def test_names_that_differ_only_by_case_or_a_space_at_the_end_are_apart_on_every_product(url):
    with store.open(url) as s:
        tenant = tenant_of(s)
        names = ["ep.example", "EP.example", "ep.example ", ARABIC + ".example"]
        for i, name in enumerate(names):
            s.endpoint_heard(tenant, name, "0.17.0", "p-%d" % i, [], fx.at(i))
        assert sorted(e["name"] for e in s.endpoints(tenant)) == sorted(names)
        assert [s.endpoint(tenant, n)["policy"] for n in names] == ["p-0", "p-1", "p-2", "p-3"]
        seen, after = [], None
        while True:
            page = s.endpoints(tenant, after=after, limit=1)
            if not page:
                break
            seen.append(page[0]["name"])
            after = page[0]["name"]
        assert sorted(seen) == sorted(names) and len(seen) == 4
        for name in ("one", "ONE", "one "):
            s.account_add(tenant, name, "auditor", fx.KDF, fx.SALT, fx.SECRET, fx.at(9), ("maker", "made"))
        assert sorted(a["name"] for a in s.accounts(tenant)) == sorted(["one", "ONE", "one "])


def test_bounds_are_counted_in_bytes_of_utf8(url):
    with store.open(url) as s:
        tenant = tenant_of(s)
        fits, too_long = ARABIC * 20, ARABIC * 20 + chr(0x0645)   # 200 bytes, and 202
        s.endpoint_heard(tenant, fits, "0.17.0", "p-1", [], fx.at(1))
        assert s.endpoint(tenant, fits)["name"] == fits
        with pytest.raises(store.StoreError, match="1 to 200 bytes of UTF-8"):
            s.endpoint_heard(tenant, too_long, "0.17.0", "p-1", [], fx.at(1))
        s.record_add(tenant, ARABIC, ARABIC * 400, fx.at(2))
        assert s.record(tenant)[0]["what"] == ARABIC * 400 and s.record_check(tenant) == []


def test_an_endpoint_keeps_the_beat_it_last_said_and_the_default_where_it_never_said_one(url):
    with store.open(url) as s:
        tenant = tenant_of(s)
        s.endpoint_heard(tenant, "ep.example", "0.17.0", "p-1", [], fx.at(1))
        assert s.endpoint(tenant, "ep.example")["beat"] == store.BEAT == 60
        s.endpoint_heard(tenant, "ep.example", "0.17.0", "p-1", [], fx.at(2), beat=20.0)
        s.endpoint_heard(tenant, "ep.example", "0.17.0", "p-1", [], fx.at(3))
        held = s.endpoint(tenant, "ep.example")
        assert held["beat"] == 20 and held["quiet"] == store.millis(fx.at(3)) + 60000
        s.endpoint_heard(tenant, "ep.example", "0.17.0", "p-1", [], fx.at(4), beat=0.5)
        assert s.endpoint(tenant, "ep.example")["beat"] == 1
        for wrong in (0, -1, True, "60", store.BEAT_MOST + 1):
            with pytest.raises(store.StoreError, match="beat"):
                s.endpoint_heard(tenant, "ep.example", "0.17.0", "p-1", [], fx.at(5), beat=wrong)


def test_the_alarms_are_counts_of_their_own(url, tmp_path):
    with store.open(url) as s:
        a = fx.fill(s, tmp_path)
        tenant = a["tenant"]
        s.endpoint_heard(tenant, "quiet.example", "0.17.0", "p-1", [], fx.at(0), beat=10)
        assert s.alarms(tenant, fx.at(30)) == {"endpoints": 2, "silent": 0, "broken": 1}
        assert s.alarms(tenant, fx.at(31)) == {"endpoints": 2, "silent": 1, "broken": 1}
        assert s.alarms(tenant, fx.at(0, 9)) == {"endpoints": 2, "silent": 2, "broken": 1}
        assert s.endpoint(tenant, a["endpoint"])["breaks"] == 2   # the fourth line, and the line that is no event


# --- decision 6 and A-3: events, kept as their bytes, taken once; a break kept with its reason ----------------

def held(url, tmp_path, word="alpha"):
    s = store.open(url)
    tenant = tenant_of(s)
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
        assert [r["line"] for r in rows] == lines and all(isinstance(r["line"], bytes) for r in rows)
        assert [(r["host"], r["run"], r["n"], r["kind"]) for r in rows] == [
            ("host.example", "alpha-run", n, "watch") for n in range(1, 7)]
        key = (store.name_key("ep.example"), store.run_key("host.example", "alpha-run"))
        assert s.copy_heads(tenant) == {key: {"held": event.digest(lines[-1]), "worked": event.digest(lines[-1])}}
        assert [c["state"] for c in event.chains(lines)] == [event.WHOLE]


def test_a_line_held_is_answered_as_held_and_taken_once(url, tmp_path):
    s, tenant, lines = held(url, tmp_path)
    with s:
        first = s.take(tenant, "ep.example", lines[0], fx.at(10))
        for again in (lines[0], lines[0] + b"\n", lines[0] + b"\r\n", lines[0].decode("ascii")):
            assert s.take(tenant, "ep.example", again, fx.at(11)) == dict(first, answer="held")
        assert s.copy_count(tenant, "events") == 1
        assert s.events(tenant)[0]["received"] == fx.at(10)


def test_the_time_of_receipt_is_beside_the_line_and_never_in_it(url, tmp_path):
    s, tenant, lines = held(url, tmp_path)
    with s:
        s.take(tenant, "ep.example", lines[0], fx.at(59, 9))
        (row,) = s.events(tenant)
        assert row["received"] == fx.at(59, 9) and row["line"] == lines[0]
        assert fx.at(59, 9).encode("ascii") not in row["line"] and row["digest"] == event.digest(lines[0])
        for bad in ("2026-11-28 10:00:00", "2026-11-28T10:00:00Z", 1764324000, None):
            with pytest.raises(store.StoreError, match="one written form"):
                s.take(tenant, "ep.example", lines[1], bad)
        assert s.copy_count(tenant, "events") == 1


def test_a_line_that_does_not_continue_its_run_is_kept_and_marked_a_break_as_the_engine_finds_it(url, tmp_path):
    s, tenant, lines = held(url, tmp_path)
    with s:
        sent = [lines[0], lines[1], lines[3], lines[4]]   # the third never arrives (a hole the queue left)
        got = [s.take(tenant, "ep.example", line, fx.at(10 + i)) for i, line in enumerate(sent)]
        assert [g["broken"] for g in got] == [None, None, "names", None]
        assert got[2]["after"] == event.digest(lines[1])
        (walk,) = event.chains(sent)
        assert [p["line"] for p in walk["problems"]] == [3] and walk["problems"][0]["why"] == "names"
        assert [r["reason"] for r in s.events(tenant)] == [None, None, "names", None]
        late = fx.written_run(tmp_path / "late.jsonl", "late-run", "host.example", 3)[1:]   # begun before
        assert s.take(tenant, "ep.example", late[0], fx.at(20))["broken"] == "names"
        assert s.take(tenant, "ep.example", late[1], fx.at(21))["broken"] is None
        assert s.copy_count(tenant, "events") == 6 and s.endpoint(tenant, "ep.example")["breaks"] == 2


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
        assert s.copy_count(tenant, "events") == 5
        reasons = [r["reason"] for r in s.events(tenant)]
        assert reasons[2] == "prev" and reasons[3] in (event.UNCHAINED, event.TAKEN, "no prev")


def test_the_samples_that_differ_by_product_are_kept_the_same_on_this_one(url, tmp_path):
    s, tenant, _lines = held(url, tmp_path)
    with s:
        long_line = b'{"kind":"note","pad":"' + b"x" * 200000 + b'"}'
        samples = [(b"not json", "not a JSON object"), (b"[1, 2]", "not a JSON object"),
                   (b"caf\xc3\xa9", "not ASCII"), (b"{}\n{}", "not one line"), (b"", "empty"),
                   (b'{"a":1}\x00', "not a JSON object"), (b"\x00", "not a JSON object"),
                   (long_line, None), (b'{"kind": "watch"}', None)]
        for raw, reason in samples:
            got = s.take(tenant, "ep.example", raw, fx.at(10))
            assert got["answer"] == "taken" and got["broken"] == store.NOT_AN_EVENT, raw[:20]
            assert s.take(tenant, "ep.example", raw, fx.at(11))["answer"] == "held"
        rows = s.events(tenant)
        assert [r["line"] for r in rows] == [raw for raw, _r in samples]
        assert [r["digest"] for r in rows] == [event.digest(raw) for raw, _r in samples]
        assert [r["reason"] for r in rows][:7] == [r for _raw, r in samples][:7]
        assert rows[7]["reason"].startswith("schema: must be raqib-event/1")   # the engine's own words
        assert rows[8]["reason"].startswith("schema: must be raqib-event/1")
        assert {r["run"] for r in rows} == {None} and s.copy_heads(tenant) == {}


def test_a_line_of_an_endpoint_the_tenant_does_not_hold_is_refused_and_runs_are_each_endpoint_s_own(url, tmp_path):
    s, tenant, lines = held(url, tmp_path)
    with s:
        with pytest.raises(store.Unknown, match="no endpoint of that name"):
            s.take(tenant, "other.example", lines[0], fx.at(10))
        s.endpoint_heard(tenant, "other.example", fx.ENGINE_VERSION, "p-1", [], fx.at(10))
        for name in ("ep.example", "other.example"):
            assert s.take(tenant, name, lines[0], fx.at(11)) == {
                "answer": "taken", "seq": s.copy_count(tenant, "events"), "broken": None, "after": None}
        assert len(s.copy_heads(tenant)) == 2


# --- A-1: one writer of a tenant at a time -----------------------------------------------------------------------

def asking_again(call):
    while True:
        try:
            return call()
        except store.Conflict:
            continue


def test_writers_at_once_are_one_after_another_and_no_line_is_judged_against_a_stale_head(url, tmp_path):
    with store.open(url) as s:
        tenant = tenant_of(s)
        runs = {}
        for i in range(3):
            name = "ep%d.example" % i
            s.endpoint_heard(tenant, name, fx.ENGINE_VERSION, "p-1", [], fx.at(0))
            runs[name] = fx.written_run(tmp_path / ("r%d.jsonl" % i), "run-%d" % i, "host%d.example" % i, 8)
        answers, failures = [], []

        def send(name, lines):
            try:
                for line in lines:
                    answers.append(asking_again(lambda: s.take(tenant, name, line, fx.at(5)))["answer"])
            except Exception as exc:   # a failure of a thread is the test's failure
                failures.append(repr(exc))

        def act():
            try:
                for i in range(8):
                    asking_again(lambda: s.record_add(tenant, "admin", "act %d" % i, fx.at(6)))
                    asking_again(lambda: s.endpoint_heard(tenant, "ep0.example", fx.ENGINE_VERSION, "p-%d" % i, [],
                                                          fx.at(7)))
            except Exception as exc:
                failures.append(repr(exc))

        same = runs["ep1.example"][0]
        threads = [threading.Thread(target=send, args=item) for item in runs.items()]
        threads += [threading.Thread(target=act)]
        threads += [threading.Thread(target=send, args=("ep1.example", [same])) for _ in range(4)]
        for t in threads:
            t.start()
        for t in threads:
            t.join(120)
        assert failures == []
        rows = s.events(tenant)
        assert [r["seq"] for r in rows] == list(range(1, 25))
        assert answers.count("taken") == 24 and answers.count("held") == 4
        by_run = {}
        for r in rows:
            by_run.setdefault(r["endpoint"], []).append(r)
        for name, held_rows in by_run.items():
            sent = [r for r in held_rows]
            assert [r["line"] for r in sent] == runs[name], name
        assert [r for r in rows if r["broken"] is not None] == []   # no line judged against a stale head
        assert s.record_check(tenant) == [] and len(s.record(tenant)) == 8
        assert s.endpoint(tenant, "ep0.example")["policy"] == "p-7"


def test_a_take_ends_taken_held_or_a_conflict_and_twice_is_said_of_a_held_line_alone(url, tmp_path, monkeypatch):
    s, tenant, lines = held(url, tmp_path)
    with s:
        real = store.Store._lock

        def busy(c, t):
            raise store.OperationalError("statement", {}, Exception("the database is locked"))

        monkeypatch.setattr(store.Store, "_lock", staticmethod(busy))
        with pytest.raises(store.Conflict, match="ask again") as got:
            s.take(tenant, "ep.example", lines[0], fx.at(1))
        assert "twice" not in str(got.value) and "locked" not in str(got.value)
        monkeypatch.setattr(store.Store, "_lock", staticmethod(real))
        assert s.take(tenant, "ep.example", lines[0], fx.at(2))["answer"] == "taken"
        assert s.events(tenant)[0]["received"] == fx.at(2)


# --- decision 6: the administrators' record ----------------------------------------------------------------------

def test_the_record_is_chained_as_events_are_and_only_added_to(url):
    with store.open(url) as s:
        tenant = store.new_tenant_id()
        with pytest.raises(store.Unknown):
            s.record_add(tenant, "admin", "an act", fx.at(0))
        s.tenant_add(tenant, "Alpha organisation", fx.at(0))
        assert s.record_check(tenant) == []
        added = [s.record_add(tenant, "admin", "act %d" % i, fx.at(i)) for i in range(1, 4)]
        assert [a["prev"] for a in added] == [event.FIRST] + [a["digest"] for a in added[:-1]]
        assert all(a["digest"] == event.digest(a["line"]) for a in added)
        assert [r["line"] for r in s.record(tenant)] == [a["line"] for a in added]
        assert s.record_check(tenant) == [] and s.record_check(tenant, after=1, limit=2) == []
        assert '"tenant":"%s"' % tenant in added[0]["line"]
        public = sorted(n for n, v in vars(store.Store).items() if not n.startswith("_") and callable(v))
        assert [n for n in public if "record" in n] == ["installation_record", "installation_record_add",
                                                        "installation_record_check",
                                                        "installation_record_reading",   # ADR-0018 A-6
                                                        "output_record",   # ADR-0019 decision 6: read, to be sent
                                                        "record", "record_add",
                                                        "record_check",   # ADR-0008 A-7: the installation's own
                                                        "record_daily",   # ADR-0018 decision 6: once a day
                                                        "record_reading",   # ADR-0016 A-7: added to, bounded
                                                        "report_record"]   # ADR-0018 decision 2 (e): read
        with pytest.raises(store.StoreError, match="only into a store opened empty"):
            s.copy_put(tenant, "record", [])


def test_an_entry_changed_in_the_database_or_a_gap_in_its_numbers_is_a_problem_of_the_record(url):
    with store.open(url) as s:
        tenant = tenant_of(s)
        for i in range(1, 6):
            s.record_add(tenant, "admin", "act %d" % i, fx.at(i))
    with store.open(url) as s:
        own = fx.store_url(s, tenant)   # ADR-0023: the customer's own store
    fx.tamper(own, lambda st: st.update(st.RECORD).where(st.RECORD.c.tenant == tenant, st.RECORD.c.seq == 3)
              .values(what="act changed"))
    fx.tamper(own, lambda st: st.delete(st.RECORD).where(st.RECORD.c.tenant == tenant, st.RECORD.c.seq == 4))
    with store.open(url) as s:
        problems = s.record_check(tenant)
        assert "entry 3: its line is not its row's" in problems and "entry 4: numbered 5" in problems
        assert s.record_check(tenant, after=4, limit=1) == ["entry 4: not there"]
        assert s.record_check(tenant, after=1, limit=1) == []


# --- decision 4's source: a store opened to be read refuses every writer (A-5) -----------------------------------

def writers(r, tenant, filled, other):
    """A call of every writing method of the store, and of every module function that writes, on a Source."""
    judge = lambda side, failed, last: 0
    return {
        "tenant_add": lambda: r.tenant_add(other, "Beta organisation", fx.at(0)),
        "first_run_take": lambda: r.first_run_take(fx.SECRET, "admin", fx.KDF, fx.SALT, fx.SECRET, fx.at(0),
                                                   ("admin", "an act")),
        "attempt": lambda: r.attempt("192.0.2.10", "Alpha organisation", "admin", fx.at(0), fx.at(0), judge),
        "attempt_passed": lambda: r.attempt_passed("192.0.2.10", "Alpha organisation", "admin"),
        "endpoint_heard": lambda: r.endpoint_heard(tenant, filled["endpoint"], "9.9.9", "p-9", [], fx.at(0)),
        "take": lambda: r.take(tenant, filled["endpoint"], filled["lines"][2], fx.at(0)),
        "record_add": lambda: r.record_add(tenant, "admin", "an act", fx.at(0)),
        "account_add": lambda: r.account_add(tenant, "admin", "auditor", fx.KDF, fx.SALT, fx.SECRET, fx.at(0),
                                             ("admin", "an act")),
        "session_add": lambda: r.session_add(tenant, fx.SECRET, "admin", "form", fx.at(0), fx.at(0), fx.at(0)),
        "session_used": lambda: r.session_used(tenant, fx.SECRET, fx.at(0)),
        "session_end": lambda: r.session_end(tenant, fx.SECRET),
        "copy_put": lambda: r.copy_put(tenant, "record", []),
        "heard": lambda: r.heard(tenant, filled["endpoint"], fx.at(0)),
        "silences": lambda: r.silences(tenant, fx.at(0)),
        "gap_add": lambda: r.gap_add(tenant, filled["endpoint"], "a gap", fx.at(0)),
        "token_add": lambda: r.token_add(tenant, fx.SECRET, fx.at(1), 1, fx.at(0), ("admin", "an act")),
        "token_withdraw": lambda: r.token_withdraw(tenant, filled["token"], fx.at(0), ("admin", "an act")),
        "token_fetched": lambda: r.token_fetched(tenant, filled["token"], fx.at(0), ("admin", "a fetch")),
        "enrol": lambda: r.enrol(tenant, filled["token"], "new.example", "linux", "0.17.0", fx.SALT, fx.SECRET,
                                 fx.at(0), ("enrolment", "an act")),
        "credential_withdraw": lambda: r.credential_withdraw(tenant, filled["endpoint"], fx.at(0), ("admin", "act")),
        "take_run": lambda: r.take_run(tenant, filled["endpoint"], "run-1", 0, filled["lines"][2], fx.at(0)),
        # ADR-0008
        "customer_add": lambda: r.customer_add(other, "Other organisation", None, fx.at(0), "33" * 32, fx.at(1)),
        "provider_add": lambda: r.provider_add("44" * 32, fx.at(0)),
        "provider_take": lambda: r.provider_take("44" * 32, "op", fx.KDF, fx.SALT, fx.SECRET, fx.at(0)),
        "operator_add": lambda: r.operator_add("op", fx.KDF, fx.SALT, fx.SECRET, fx.at(0), "op"),
        "operator_session_add": lambda: r.operator_session_add(fx.SECRET, "op", "form", fx.at(0), fx.at(0), fx.at(0)),
        "operator_session_used": lambda: r.operator_session_used(fx.SECRET, fx.at(0)),
        "operator_session_end": lambda: r.operator_session_end(fx.SECRET),
        "operator_enter": lambda: r.operator_enter(fx.SECRET, None, tenant, "auditor"),
        "operator_factor_begin": lambda: r.operator_factor_begin("op", fx.SEALED_KEY, fx.at(0)),
        "operator_factor_confirm": lambda: r.operator_factor_confirm("op", 1, ["66" * 32] * 10, fx.at(0)),
        "operator_factor_use": lambda: r.operator_factor_use("op", step=1),
        "tenant_factor": lambda: r.tenant_factor(tenant, True, fx.at(0), ("admin", "an act")),
        "output_set": lambda: r.output_set(tenant, fx.output_settings(), fx.at(0), ("admin", "an act")),   # ADR-0011
        "output_sent": lambda: r.output_sent(tenant, (0, 0, 0), (1, 1, 1), fx.at(0), 1),
        "output_told": lambda: r.output_told(tenant, 1, fx.at(0), "told", True),   # ADR-0019 decision 6
        "output_failed": lambda: r.output_failed(tenant, "refused", fx.at(0)),
        "output_failing": lambda: r.output_failing(tenant, fx.at(0)),   # ADR-0011 A-2, A-4, A-6
        "output_trial_ask": lambda: r.output_trial_ask(tenant, fx.at(0), ("admin", "an act")),
        "output_trial_done": lambda: r.output_trial_done(tenant, fx.at(0), "answered", fx.at(0), "an act"),
        "output_private_set": lambda: r.output_private_set(tenant, True, fx.at(0), ("op", "an act")),
        "factor_begin": lambda: r.factor_begin(tenant, "admin", fx.SEALED_KEY, fx.at(0)),
        "factor_confirm": lambda: r.factor_confirm(tenant, "admin", 1, ["66" * 32] * 10, fx.at(0), ("admin", "act")),
        "factor_use": lambda: r.factor_use(tenant, "admin", step=1),
        "copy_own_put": lambda: r.copy_own_put("provider", []),
        # ADR-0008 Amendment A
        "customer_code_make": lambda: r.customer_code_make(tenant, "33" * 32, fx.at(0), fx.at(1), ("admin", "act")),
        "customer_code_withdraw": lambda: r.customer_code_withdraw(tenant, fx.at(0), ("admin", "act")),
        "factor_off": lambda: r.factor_off(tenant, "admin", fx.at(0), ("admin", "act")),
        "factor_pending_clear": lambda: r.factor_pending_clear(tenant, fx.at(0)),
        "operator_remove": lambda: r.operator_remove("op", "op-two"),
        "operator_factor_off": lambda: r.operator_factor_off("op"),
        "operator_factor_pending_clear": lambda: r.operator_factor_pending_clear(fx.at(0)),
        "operator_code_add": lambda: r.operator_code_add("55" * 32, fx.at(0), fx.at(1), "op"),
        "operator_code_take": lambda: r.operator_code_take("55" * 32, "op", fx.KDF, fx.SALT, fx.SECRET, fx.at(0)),
        "installation_record_add": lambda: r.installation_record_add("op", "act", fx.at(0)),
        "operator_leave": lambda: r.operator_leave("55" * 32, fx.at(0), "op", {}),
        "operator_enter_one": lambda: r.operator_enter_one("55" * 32, "op", store.new_tenant_id(), "auditor", None,
                                                           fx.at(0), "op", "act", {}),
        # ADR-0012
        "group_add": lambda: r.group_add(tenant, "12" * 16, "lab", fx.at(0), ("admin", "act")),
        "group_rename": lambda: r.group_rename(tenant, "12" * 16, "lab two", fx.at(0), ("admin", "act")),
        "group_remove": lambda: r.group_remove(tenant, "12" * 16, fx.at(0), ("admin", "act")),
        "endpoint_move": lambda: r.endpoint_move(tenant, filled["endpoint"], "12" * 16, fx.at(0), ("admin", "act")),
        "policy_add": lambda: r.policy_add(tenant, store.ALL, 1, DOCUMENT, fx.at(0), ("admin", "act")),
        "judging_ended": lambda: r.judging_ended(tenant, "ended", fx.at(0)),   # ADR-0012 A-1
        "console_finding": lambda: r.console_finding(tenant, "fell back", fx.at(0)),   # ADR-0013 decisions 5, 7
        "output_aside": lambda: r.output_aside(tenant, 1, "set aside", fx.at(0)),   # ADR-0011 C-1
        "record_reading": lambda: r.record_reading(tenant, "admin", "a reading", fx.at(0), ("a reading",), 1,
                                                   lambda until: "refused", "refused"),   # ADR-0016 A-7
        # ADR-0017 decision 1: a case's acts
        "case_make": lambda: r.case_make(tenant, "a case", fx.at(0), "admin", lambda n: "made"),
        "case_add": lambda: r.case_add(tenant, 1, fx.at(0), "admin", lambda g: "added", lines=[1]),
        "case_note": lambda: r.case_note(tenant, 1, "a note", fx.at(0), "admin", lambda n, d: "noted"),
        "case_close": lambda: r.case_close(tenant, 1, fx.at(0), "admin", "closed"),
        "case_anew": lambda: r.case_anew(tenant, 1, "anew", fx.at(0), "admin", lambda n: "anew"),
        "case_exported": lambda: r.case_exported(tenant, 1, 1, fx.at(0), "admin", "exported", "exported", "ab" * 32,
                                                 1),
        "case_refused": lambda: r.case_refused(tenant, 1, fx.at(0), "admin", "refused"),
        # ADR-0018 decisions 6 and 11
        "tenant_time_set": lambda: r.tenant_time_set(tenant, "UTC", 0, fx.at(0), ("admin", "act")),
        "provider_time_set": lambda: r.provider_time_set("UTC", 0, fx.at(0), "op", "act"),
        "record_daily": lambda: r.record_daily(tenant, "op", "act read", fx.at(0), "act"),
        "installation_record_reading": lambda: r.installation_record_reading("op", "a reading", fx.at(0), (
            "a reading",), 1, lambda until: "refused", "refused"),   # ADR-0018 A-6
        # ADR-0020: a reading token made, ended, its hour, its counts, a failure, and the timer's ends and quiets
        "read_token_add": lambda: r.read_token_add(tenant, "c7" * 16, "c8" * 32, "reader", "admin", fx.at(0),
                                                   fx.at(0, 5), ["alarms"], None, ("admin", "act")),
        "read_token_end": lambda: r.read_token_end(tenant, "c7" * 16, fx.at(0), ("admin", lambda n, h: "act")),
        "read_hour": lambda: r.read_hour(tenant, "c7" * 16, fx.at(0), "alarms", lambda n, b: ("admin", "act")),
        "read_counted": lambda: r.read_counted(tenant, "c7" * 16, fx.at(0), rows=1),
        "read_token_failed": lambda: r.read_token_failed(tenant, "c7" * 16, fx.at(0), lambda n, i: "act"),
        "read_tokens_due": lambda: r.read_tokens_due(tenant, fx.at(0), lambda n, i, e, h: ("a", "b"),
                                                     lambda n, since, h: "c", lambda n, i, h: ("a", "d")),
        # ADR-0021: a collection asked, withdrawn, a beat's word of it, a part, and the timer's ends
        "collection_ask": lambda: r.collection_ask(tenant, 1, filled["endpoint"], fx.at(0), fx.at(1), fx.at(2),
                                                   "admin", "a reason given", "c9" * 16, COLLECT_SAID),
        "collection_withdraw": lambda: r.collection_withdraw(tenant, 1, 1, fx.at(0), "admin", COLLECT_SAID),
        "collection_heard": lambda: r.collection_heard(tenant, filled["endpoint"], True, fx.at(0), COLLECT_SAID),
        "collection_part": lambda: r.collection_part(tenant, filled["endpoint"], "c9" * 16, 1, PART, fx.at(0),
                                                     COLLECT_SAID),
        "collections_due": lambda: r.collections_due(tenant, fx.at(0), COLLECT_SAID),
        # ADR-0022: single sign-on - its setting, the daily fetch, the allowance, the accounts' ways, starts, marks
        "sso_set": lambda: r.sso_set(tenant, SSO_SETTING, fx.at(0), ("admin", "act")),
        "sso_checked": lambda: r.sso_checked(tenant, fx.at(0), None),
        "sso_private_set": lambda: r.sso_private_set(tenant, True, fx.at(0), ("op", "act")),
        "account_add_provider": lambda: r.account_add_provider(tenant, "p", "analyst", "p@sign-in.example", fx.KDF,
                                                               fx.SALT, fx.SECRET, fx.at(0), ("admin", "act")),
        "account_way_set": lambda: r.account_way_set(tenant, "admin", "break-glass", fx.at(0), ("admin", "act")),
        "account_role_set": lambda: r.account_role_set(tenant, "admin", "auditor", fx.at(0), ("admin", "act")),
        "account_bind": lambda: r.account_bind(tenant, "p", "https://sign-in.example", "s", fx.at(0), ("p", "act")),
        "sessions_end": lambda: r.sessions_end(tenant, "admin"),
        "sso_pending_add": lambda: r.sso_pending_add(tenant, "d1" * 32, "sign-in", "d2" * 32, "d3" * 32, fx.at(0)),
        "sso_pending_take": lambda: r.sso_pending_take(tenant, "d1" * 32, fx.at(0)),
        "sso_swept": lambda: r.sso_swept(tenant, fx.at(0)),
        "sso_fresh_add": lambda: r.sso_fresh_add(tenant, "d4" * 32, "accounts", fx.at(0), ("admin", "act")),
        "sso_fresh_spend": lambda: r.sso_fresh_spend(tenant, "d4" * 32, "accounts", fx.at(0)),
        # ADR-0022 Amendment A: the server's sso-off, the unbinding, a daily fetch's failure
        "sso_off": lambda: r.sso_off(tenant, fx.at(0), ("server", "off"), "off"),
        "account_unbind": lambda: r.account_unbind(tenant, "p", fx.at(0), ("admin", "act")),
        "sso_check_failed": lambda: r.sso_check_failed(tenant, fx.at(0), "failed", "alarm"),
        # ADR-0023 E-5 (P10.3): the key's command's one write of sealed fields
        "sealed_put": lambda: r.sealed_put(tenant, [], fx.at(0), ("server", "act")),
        # ADR-0024 (P11.1): one's own password, an account removed
        "account_password_set": lambda: r.account_password_set(tenant, "admin", fx.KDF, fx.SALT, fx.SECRET, "d4" * 32,
                                                               fx.at(0), ("admin", lambda n: "act")),
        "account_remove": lambda: r.account_remove(tenant, "admin", fx.at(0), ("admin", lambda said: "act")),
    }


SSO_SETTING = {"issuer": "https://sign-in.example/realm", "client_id": "console", "secret": fx.SEALED_KEY,
               "trust": None, "name_claim": "preferred_username", "group_claim": None, "scopes": "openid",
               "enabled": False, "roles": [], "found": {"authorization": "https://sign-in.example/realm/authorize",
                                                        "token": "https://sign-in.example/realm/token",
                                                        "keys": "https://sign-in.example/realm/keys",
                                                        "iss_sent": True, "auth": "client_secret_basic"}}


def COLLECT_SAID(kind, name, row):   # ADR-0021: the words of a collection's line of the record, as a test gives them
    return "%s %d" % (kind, row["number"])


PART = {"kind": 0, "place": 0, "before": "first", "lines": [b"a line given"]}   # ADR-0021: a part, judged


DOCUMENT = '{"added":[],"agent":{},"format":1,"overlay":{}}'   # ADR-0012: a policy's document, in its fixed order


def test_a_store_opened_to_be_read_refuses_every_writer_and_the_module_s_writers_refuse_it(url, tmp_path):
    with store.open(url) as s:
        filled = fx.fill(s, tmp_path)
        before = fx.everything(s, filled["tenant"])
    tenant, other = filled["tenant"], store.new_tenant_id()
    with store.open_source(url) as r:
        assert r.read_only and not r.copying and isinstance(r, store.Stores)   # ADR-0023: the directory and stores
        calls = writers(r, tenant, filled, other)
        public = {n for n, v in vars(store.Store).items() if not n.startswith("_") and callable(v)}
        assert set(calls) == {n for n in public if getattr(getattr(store.Store, n), "writes", False)}
        for name, write in calls.items():
            with pytest.raises(store.StoreError, match="opened to be read|opened empty for a copy"):
                write()
        with pytest.raises(store.StoreError, match="only a copy's target"):
            store.copied(r)
        for opening in (store.make, store.open_empty):
            with pytest.raises(store.StoreError, match="not empty"):
                opening(url)
        assert fx.everything(r, tenant) == before and r.provider_tenants() == [tenant]


def test_a_source_that_is_not_there_is_refused_and_not_made(tmp_path):
    with pytest.raises(store.StoreError, match="no database is at the source"):
        store.open_source(fx.sqlite_url(tmp_path, "none.db"))
    assert not (tmp_path / "none.db").exists()


def test_a_copy_s_target_is_refused_by_every_other_opening_until_its_mark_is_taken_away(url):
    target = store.open_empty(url)
    try:
        assert target.copying
        for opening in (store.open, store.open_source):
            with pytest.raises(store.StoreError, match="marked as being copied"):
                opening(url)
        store.copied(target)
    finally:
        target.close()
    store.open(url).close()


# --- ADR-0003: the first run, accounts, sessions, attempts (A-2, A-3, B-1, B-10) ----------------------------------

def test_the_first_run_is_kept_beside_the_first_tenant_and_taken_once(url):
    with store.make(url) as s:
        assert s.first_run_open() is False
        tenant = store.new_tenant_id()
        s.tenant_add(tenant, "Alpha organisation", fx.at(0), code="11" * 32)
        with pytest.raises(store.StoreError, match="first-run code is kept already"):
            s.tenant_add(store.new_tenant_id(), "Beta organisation", fx.at(1), code="22" * 32)
        assert s.tenant_named("Alpha organisation") == tenant and s.tenant_named("Beta organisation") is None
        assert s.first_run_open() is True and s.first_run_open("11" * 32, tenant=tenant) is True
        assert s.first_run_open("22" * 32, tenant=tenant) is False
        assert s.first_run_open("11" * 32) is False   # ADR-0023 decision 2: found from its tenant first, never alone
        assert s.first_run_open("11" * 32, tenant=store.new_tenant_id()) is False
        take = lambda code: s.first_run_take(code, "first-admin", fx.KDF, fx.SALT, fx.SECRET, fx.at(2),
                                             ("first-admin", "the first run"), tenant=tenant)
        with pytest.raises(store.StoreError, match="no first run is open with that code"):
            take("22" * 32)
        assert s.first_run_open() is True and s.accounts(tenant) == []
        assert take("11" * 32) == {"tenant": tenant, "name": "Alpha organisation", "suffix": "alpha-organisation"}
        assert s.first_run_open() is False and s.first_run_open("11" * 32, tenant=tenant) is False
        with pytest.raises(store.StoreError, match="no first run is open with that code"):
            take("11" * 32)
        assert s.accounts(tenant) == [{"name": "first-admin", "role": "administrator", "made": fx.at(2),
                                       "maker": "first-admin", "factor": False}]
        assert [r["what"] for r in s.record(tenant)] == ["the first run"] and s.record_check(tenant) == []
    with pytest.raises(store.StoreError, match="not empty"):
        store.make(url)


def test_two_takers_of_the_first_run_at_once_make_one_administrator(url):
    with store.make(url) as s:
        tenant = store.new_tenant_id()
        s.tenant_add(tenant, "Alpha organisation", fx.at(0), code="11" * 32)
        got = []

        def take(i):
            try:
                got.append(s.first_run_take("11" * 32, "admin-%d" % i, fx.KDF, fx.SALT, fx.SECRET, fx.at(1),
                                            ("admin-%d" % i, "the first run"), tenant=tenant)["tenant"])
            except store.StoreError as exc:
                got.append(type(exc).__name__)

        threads = [threading.Thread(target=take, args=(i,)) for i in range(6)]
        for t in threads:
            t.start()
        for t in threads:
            t.join(120)
        assert got.count(tenant) == 1 and len(got) == 6
        assert len(s.accounts(tenant)) == 1
        # ADR-0024 G-1: a taker that loses may find the account made and close the code before the winner takes it: that
        # closing is a line of the customer's own record too (F-6), beside the one making's. Both are true
        closing = (s.CODE_STOOD[0], s.CODE_STOOD[2])
        lines = [(r["who"], r["what"]) for r in s.record(tenant)]
        assert [what for who, what in lines if (who, what) != closing] == ["the first run"], lines
        assert lines.count(closing) <= 1, lines


def test_an_account_keeps_a_digest_and_one_role_and_its_making_is_recorded_with_it(url):
    with store.open(url) as s:
        tenant = tenant_of(s)
        add = lambda name, role: s.account_add(tenant, name, role, fx.KDF, fx.SALT, fx.SECRET, fx.at(1),
                                                ("maker", "made %s" % name))
        add("one", "analyst")
        with pytest.raises(store.StoreError, match="held in this tenant already"):
            add("one", "auditor")
        with pytest.raises(store.StoreError, match="role: one of administrator, analyst, auditor"):
            add("two", "owner")
        assert s.account(tenant, "one") == {"tenant": tenant, "name": "one", "role": "analyst", "kdf": fx.KDF,
                                            "salt": fx.SALT, "digest": fx.SECRET, "made": fx.at(1), "maker": "maker",
                                            "factor_key": None, "factor_pending": None, "factor_pending_at": None}
        read = {"name": "one", "role": "analyst", "made": fx.at(1), "maker": "maker"}
        assert s.accounts(tenant) == [dict(read, factor=False)]
        s.factor_begin(tenant, "one", fx.SEALED_KEY, fx.at(2))   # ADR-0029 AI-2: a key made and not confirmed is none
        assert s.accounts(tenant) == [dict(read, factor=False)]
        s.factor_confirm(tenant, "one", 1, ["%064x" % n for n in range(store.SPARE_CODES)], fx.at(3), ("one", "on"))
        assert s.accounts(tenant) == [dict(read, factor=True)]   # a yes, and no key, salt, digest or spare code
        s.factor_off(tenant, "one", fx.at(4), ("one", "off"))
        assert s.accounts(tenant) == [dict(read, factor=False)]
        assert [r["what"] for r in s.record(tenant)] == ["made one", "on", "off"]
        assert store.ROLES == ("administrator", "analyst", "auditor")


def test_a_session_is_a_row_named_by_a_digest_swept_and_bounded(url):
    with store.open(url) as s:
        tenant = tenant_of(s)
        with pytest.raises(store.Unknown):
            s.session_add(tenant, fx.SECRET, "one", "form-value", fx.at(1), fx.at(0), fx.at(0))
        s.account_add(tenant, "one", "auditor", fx.KDF, fx.SALT, fx.SECRET, fx.at(1), ("maker", "made one"))
        s.session_add(tenant, fx.SECRET, "one", "form-value", fx.at(2), fx.at(0), fx.at(0))
        s.session_used(tenant, fx.SECRET, fx.at(3))
        assert s.session(tenant, fx.SECRET) == {"account": "one", "role": "auditor", "form": "form-value",
                                                "made": fx.at(2), "used": fx.at(3), "pending": 0, "factor": False,
                                                "way": "local"}   # ADR-0022: no row of its way
        assert s.session_end(tenant, fx.SECRET) == 1 and s.session(tenant, fx.SECRET) is None
        assert s.session_end(tenant, fx.SECRET) == 0
        with pytest.raises(store.Unknown):
            s.session_used(tenant, fx.SECRET, fx.at(4))
        digests = ["%064x" % i for i in range(1, 14)]
        for i, digest in enumerate(digests):
            s.session_add(tenant, digest, "one", "f", fx.at(10 + i), fx.at(0), fx.at(0))
        alive = [d for d in digests if s.session(tenant, d) is not None]
        assert alive == digests[-store.SESSIONS_MOST:]
        s.session_add(tenant, "%064x" % 99, "one", "f", fx.at(50), fx.at(20), fx.at(0))   # used before 20: swept
        assert [d for d in digests if s.session(tenant, d) is not None] == digests[10:]


def attempts(s):
    with s._directory._engine.connect() as c:   # ADR-0023 decision 2: the counts are the directory's
        return c.execute(store.select(store.ATTEMPTS)).fetchall()


def judging(waits):
    return lambda side, failed, last: waits.get(side, lambda f: 0)(failed)


def test_an_attempt_is_counted_in_the_step_that_reads_its_wait_by_digests_alone(url):
    with store.open(url) as s:
        slow = judging({"source": lambda f: 9 if f >= 3 else 0})
        for i in range(3):
            assert s.attempt("192.0.2.10", "Alpha organisation", "name-%d" % i, fx.at(i), fx.at(0), slow) == {
                "source": 0, "account": 0}
        assert s.attempt("192.0.2.10", "Alpha organisation", "name-x", fx.at(5), fx.at(0), slow) == {
            "source": 9, "account": 0}
        s.attempt_passed("192.0.2.10", "Alpha organisation", "name-0")
        assert s.attempt("192.0.2.10", "Alpha organisation", "name-x", fx.at(6), fx.at(0), slow)["source"] == 0
        rows = attempts(s)
        assert rows and all(len(row[0]) == 64 for row in rows)
        assert not [row for row in rows if "192.0.2.10" in repr(row) or "Alpha" in repr(row)]
        # ADR-0023 (ruled, D): the digest of the names typed is made with the installation's key - no plain digest of
        # the name is held, and another key makes another digest
        typed = store.json.dumps(["Alpha organisation", "name-x"], ensure_ascii=True)
        assert store.digest_of("account\0" + typed) not in {row[0] for row in rows}
        assert store.hmac.new(s._directory.count_key, ("account\0" + typed).encode("utf-8"),
                              store.hashlib.sha256).hexdigest() in {row[0] for row in rows}
        s.counting(b"k" * store.COUNT_KEY_BYTES)
        s.attempt("198.51.100.9", "Alpha organisation", "name-x", fx.at(7), fx.at(0), slow)
        assert len(attempts(s)) == len(rows) + 2   # its source's count, and the names' under the other key
        s.attempt("198.51.100.7", "Other", "x", fx.at(0, 30), fx.at(0, 20), slow)   # sweeps all before 10:20
        assert len(attempts(s)) == 2


def test_attempts_at_once_cannot_all_pass(url):
    with store.open(url) as s:
        slow = judging({"account": lambda f: 5 if f >= 3 else 0})
        waits = []

        def attempt():
            waits.append(asking_again(lambda: s.attempt("192.0.2.10", "Alpha organisation", "admin", fx.at(1),
                                                        fx.at(0), slow))["account"])

        threads = [threading.Thread(target=attempt) for _ in range(10)]
        for t in threads:
            t.start()
        for t in threads:
            t.join(120)
        assert waits.count(0) == 3 and waits.count(5) == 7


# --- A-5: every table carries its tenant first in its key; the copy's methods named -------------------------------

def test_every_table_but_the_schema_s_and_the_installation_s_count_carries_its_tenant_first_in_its_key():
    for table in store.metadata.sorted_tables:
        if table.name in store.UNTENANTED:
            continue
        assert [c.name for c in table.primary_key.columns][0] == "tenant", table.name
    assert set(store.UNTENANTED) == {"raqib2_schema"}   # ADR-0023: a customer's store holds its tenant's tables alone
    assert {t.name for t in store.directory_metadata.sorted_tables} == set(store.DIRECTORY_TABLES) == {
        "raqib2_directory", "raqib2_customers", "raqib2_owed",   # ADR-0023 decision 2: the directory's own
        "raqib2_installation_findings",   # ADR-0023 A-3: the installation's own findings
        "raqib2_customer_keys",   # ADR-0023 A-9: each customer's key's identifier, never the key
        "raqib2_attempts", "raqib2_operators", "raqib2_operator_sessions", "raqib2_provider", "raqib2_operator_codes",
        "raqib2_installation_record",   # ADR-0008: the installation's
        "raqib2_first_run",   # ADR-0023 decision 2: the first administrators' codes
        "raqib2_provider_time"}   # ADR-0018 decision 6: the provider's own time
    assert not {t.name for t in store.metadata.sorted_tables} & set(store.DIRECTORY_TABLES)
    assert [c.name for c in store.ATTEMPTS.columns] == ["key", "failed", "last"]   # digests alone


def test_the_copy_s_methods_are_named_as_the_copy_s():
    public = {n for n, v in vars(store.Store).items() if not n.startswith("_") and callable(v)}
    assert {n for n in public if n.startswith("copy_")} == set(store.COPY)


# --- decision 3 and ADR-0003 A-2, B-1: tenancy is the store's - the walk of every public method -------------------

def LIST_ASKED(group, name):
    """ADR-0029 L-3, L-4: every way the Endpoints list is asked for, by a group and an endpoint of another's."""
    ways = [{}, {"group": group}, {"group": store.ALL}, {"search": name}, {"after": ("silent", name)},
            {"before": ("rest", name)}] + [{"only": word} for word in store.ENDPOINTS_ONLY]
    return ways + [dict(way, count=True) for way in ways]


WALK = {
    "provider_tenants": "the installation's (A-2), the provider's own list: the ids and nothing else",
    "tenant_add": "the installation's: the first's id or name given again is refused; the first is unchanged",
    "tenant_named": "the installation's: a name finds its own tenant's id, and nothing else of any",
    "first_run_open": "the installation's: a yes or a no",
    "first_run_take": "the installation's: a code not the one kept is refused; once taken it is void",
    "attempt": "the installation's (B-1): waits in seconds, and nothing else",
    "attempt_passed": "the installation's (B-1): nothing returned",
    "tenant": "the second's own row only",
    "endpoint_heard": "the second's endpoint of the first's name is its own; the first's is unchanged",
    "endpoint": "the first's endpoint, asked by its name, is not found; then the second's own",
    "endpoints": "none of the first's; then the second's own - by each filter, place and count (ADR-0029 L-3)",
    "alarms": "the second's own counts",
    "take": "the first's line, sent by the second, is the second's own and new (never answered as held)",
    "events": "none of the first's; then the second's own - by each filter, and its count (ADR-0029 O-5)",
    "record_add": "the second's record begins at first, not after the first's",
    "record": "none of the first's entries; then the second's own",
    "record_check": "the second's own record",
    "account_add": "the second's account of the first's name is its own; the first's is unchanged",
    "account": "the first's account, asked by its name, is not found; then the second's own",
    "accounts": "none of the first's; then the second's own",
    "session_add": "the second's session of the first's digest is its own; the first's is unchanged",
    "session": "the first's session, asked by its digest, is not found; then the second's own",
    "session_used": "the first's session, marked by the second, is unknown; the first's is unchanged",
    "session_end": "the first's session, ended by the second, ends nothing",
    "copy_count": "the second's own rows",
    "copy_rows": "none of the first's rows; then the second's own",
    "copy_heads": "none of the first's runs; then the second's one",
    "chain_heads": "ADR-0023 B-5 (f): the heads of the second's own record and findings",   # P10.3, the export
    "sealed_fields": "ADR-0023 E-5: the second's own sealed fields, never opened",
    "sealed_put": "ADR-0023 E-5: a change of the first's field under the second is a conflict: nothing written",
    "copy_put": "the first's rows put under the second are refused",
    "timer_tenants": "the installation's (ADR-0004 decision 5), the timer's walk: the ids and nothing else",
    "heard": "the first's endpoint, heard under the second, is unknown; then the second's own, heard again",
    "silences": "the second's own endpoints alone get a line of silence",
    "gap_add": "a gap of the first's endpoint said under the second is unknown; then the second's own",
    "findings": "none of the first's; then the second's own",
    "token_add": "the second's own token; the first's is unchanged",
    "tokens": "none of the first's; then the second's own",
    "token_withdraw": "the first's token, withdrawn by the second, is unknown; the first's is unchanged",
    "enrol": "the first's token, given under the second, is refused; then the second's own enrols the second's",
    "credential": "the first's credential, asked by its id, is not found; then the second's own",
    "credential_of": "the first's endpoint's enrolment is not found; then the second's own",
    "enrolled_since": "none of the first's endpoints; then the second's own (ADR-0029 J-1)",
    "credential_withdraw": "the first's endpoint's credential, withdrawn by the second, is unknown",
    "take_run": "the first's endpoint's run, sent by the second, is unknown; then the second's own counted",
    "run_count": "the second's own count",
    "runs": "the second's own runs (ADR-0009): none of the first's, by its name or another",
    "operator_codes": "the installation's (ADR-0008 B-5): the new operators' codes, of no tenant",
    "operator_code_withdraw": "the installation's (ADR-0008 B-5)",
    "operator_leave": "the installation's (ADR-0008 C-2): a leaving, one write, in the customer the session is in",
    "operator_enter_one": "the installation's (ADR-0008 C-2): an entry, one write",
    "passed": "the second's own timer's pass",
    "findings_count": "the second's own counts",
    "alarms_count": "the second's own count (ADR-0029 E-6)",
    "token_good": "the first's token, judged under the second, is not good; then the second's own is",
    "machine_token": "the first's token for a machine, asked under the second by its script's digest, is not found",
    "windows_token": "the first's token for a Windows machine, asked under the second by its digest, is not found",
    "token_fetched": "the first's token, fetched under the second, is refused; the first's count is unchanged",
    # ADR-0008
    "tenant_signing": "the installation's: a suffix finds its own tenant's id, and nothing else of any",
    "customer_add": "the installation's: a new tenant beside the others, with its own first-run code",
    "directory": "the installation's directory: names and suffixes, never a tenant's data",
    "provider": "the installation's: a yes or a no", "provider_add": "the installation's: nothing returned",
    "provider_take": "the installation's: the first operator, of no tenant",
    "operator": "the installation's: an operator, of no tenant", "operator_add": "the installation's",
    "operators": "the installation's: names alone", "operator_session_add": "the installation's",
    "operator_session": "the installation's: the customer it entered, its id alone",
    "operator_session_used": "the installation's", "operator_session_end": "the installation's",
    "operator_enter": "the installation's: bound to the second alone", "operator_factor_begin": "the installation's",
    "operator_factor_confirm": "the installation's", "operator_factor_use": "the installation's: a yes or a no",
    "tenant_factor": "the second's own setting", "open_alarms": "the second's own counts",
    "factor_begin": "the second's account of the first's name is its own", "factor_confirm": "the second's own",
    "factor_use": "the second's own: a yes or a no",
    "copy_own_rows": "the copy's: the installation's own rows", "copy_own_put": "the copy's",
    "copy_entered": "the copy's (ADR-0008 C-4): who is entered where, of no tenant",
    # ADR-0008 Amendment A
    "customer_code": "the second's own code", "customer_code_make": "the second's own code, made anew",
    "customer_code_withdraw": "the second's own code withdrawn", "factor_off": "the second's own account",
    "factor_pending_clear": "the second's own keys waiting", "operator_entries": "the installation's: ids alone",
    "operator_sessions_lapsed": "the installation's: ids alone", "operator_remove": "the installation's",
    "operator_factor_off": "the installation's", "operator_factor_pending_clear": "the installation's",
    "operator_code_add": "the installation's", "operator_code_open": "the installation's: a yes or a no",
    "operator_code_take": "the installation's: the maker's name", "installation_record_add": "the installation's",
    "installation_record": "the installation's own record, never a tenant's",
    "installation_record_check": "the installation's own record",
    # ADR-0011
    "output": "the second's own output, or none: never the first's", "output_set": "the second's own output",
    "output_sent": "the second's own marks", "output_failed": "the second's own state of failures",
    "output_events": "the second's own lines that are sent (A-3)", "output_failing": "the second's own finding (A-6)",
    "output_trial_ask": "the second's own trial (A-2)", "output_trial_done": "the second's own trial's answer",
    "output_private": "the second's own allowance (A-4)", "output_private_set": "the second's own allowance",
    # ADR-0019 decision 6
    "output_record": "the second's own record's lines the output sends: none of the first's",
    "output_told": "the second's own change waiting to be told: the first's is never let go",
    # ADR-0012
    "group_list": "the second's own groups: `all`, never the first's", "group_add": "the second's group of the first's name",
    "group_rename": "the first's group, named under the second, is unknown", "group_remove": "the first's, unknown",
    "endpoint_move": "the first's endpoint, or the first's group, under the second, is unknown",
    "group_endpoints": "the second's own endpoints, none of the first's", "policy_add": "the second's own policy",
    "policies": "the second's own history, none of the first's", "policy": "the second's own policy, or none",
    "policy_states": "the second's own endpoints: the first's name finds nothing",
    "places_overview": "the second's own endpoints and what each said of its places (ADR-0014 E-4, P4.4)",
    "notices_said": "the second's own endpoint's counts: the first's name finds nothing (ADR-0015 decision 7)",
    "notices_unsaid": "the second's own endpoints counted, none of the first's (ADR-0015 decision 2)",
    # ADR-0012 Amendment A, ADR-0011 Amendment C
    "endpoint_policy": "the second's own endpoint alone: the first's name finds nothing",
    "policy_worded": "the second's own policy of a word: the first's word finds nothing",
    "judging_ended": "the second's own finding", "output_findings": "the second's own findings the output sends",
    "console_finding": "the second's own finding of a start that fell back (ADR-0013)",
    "output_aside": "the second's own finding of events set aside",
    # ADR-0016 decisions 2 to 4
    "timeline": "the first's endpoint, asked by its name under the second, is not found; then the second's own",
    "record_reading": "the second's own record: the first's lines of the same account's name are not counted",
    "search_fleet": "none of the first's lines or findings, by its names, rules, techniques, programs or words; "
                    "then the second's own",
    # ADR-0017 decisions 1, 2, 8 and 12: the first's case, by its number under the second, is not held
    "case": "the first's case of the same number, asked under the second, is not held; then the second's own",
    "cases": "the second's own cases, none of the first's",
    "case_part": "no part of the first's case, by its number under the second; then the second's own",
    "case_make": "the second's own case, numbered among its own: the same number as the first's",
    "case_add": "the first's lines, findings and runs, added under the second, are not held: nothing added",
    "case_note": "the first's case, noted under the second, is not held", "case_close": "the first's, not held",
    "case_anew": "the first's case, made anew under the second, is not held",
    "case_exported": "the first's case, under the second, is not held", "case_refused": "the first's, not held",
    "findings_check": "the second's own findings' chain",
    # ADR-0018 decisions 5, 6 and 11: every report's read under the second counts nothing of the first's
    "tenant_time": "the second's own time: UTC and Monday where it set none, whatever the first set",
    "tenant_time_set": "the second's own time, its line in its own record; the first's unchanged",
    "provider_time": "the installation's: the provider's own time, of no customer",
    "provider_time_set": "the installation's: the provider's own time, its line in the installation's record",
    "report_measure": "the second's own lines, findings and record counted: none of the first's",
    "report_cut": "the second's own counts in each piece: none of the first's",
    "report_grouped": "the second's own rules, levels, programs, endpoints: none of the first's names",
    "report_sight": "the second's own silences and absences: none of the first's",
    "report_fleet": "the second's own endpoints, groups, places and notices: none of the first's",
    "report_record": "the second's own record's words: none of the first's lines",
    "record_daily": "the second's own record: the first's line of the same who and kind is not counted",
    "installation_record_reading": "the installation's: an operator's readings in its own record, of no customer",
    # ADR-0020: reading tokens - each the second's own, by its own id; the first's id under the second is not held
    "read_token_add": "the second's own token, of the same name as the first's live one: names are each tenant's",
    "read_token_end": "the first's token, ended under the second, is not held",
    "read_token": "the first's token, by its id under the second, is not held",
    "read_tokens": "the second's own tokens alone",
    "read_hour": "the first's token reads nothing under the second: not held, nothing written",
    "read_counted": "the first's hour, counted under the second, is not changed",
    "read_token_failed": "the first's id under the second counts nothing of the first's",
    "read_tokens_due": "the second's own tokens' ends and quiets alone",
    "alarm_one": "the second's own line of that number, or none",
    "finding_one": "the second's own finding of that number, or none",
    "findings_read": "the second's own findings alone",
    "blind_times": "the second's own absences alone",
    # ADR-0021: collections - the first's endpoint, case and request, under the second, are not held
    "collects_said": "the first's endpoint, by its name under the second, said nothing there",
    "collection_ask": "the first's endpoint, asked under the second, is not held: nothing written",
    "collection_withdraw": "the second's case holds no collection of that number",
    "collection_heard": "the first's endpoint, by its name under the second, is not held",
    "collection_part": "the first's endpoint is not held; the first's id under the second's own endpoint is a finding "
                       "of the second's alone, and takes nothing",
    "collections_due": "the second's own collections alone", "collections": "the second's own case's alone",
    "collections_counted": "the second's own cases' alone", "collected": "the second's own collection's lines alone",
    # ADR-0022 decision 19: single sign-on - the first's setting, accounts, subjects, starts and marks, under the second
    "sso": "the second's own setting, or none", "sso_lead": "the second's own, or none",
    "sso_set": "the second's own, refused without its secret: nothing of the first's",
    "sso_checked": "the second holds none: nothing written", "sso_private": "the second's own word",
    "sso_private_set": "the second's own record", "account_way": "the first's account under the second: local",
    "account_ways": "the second's own accounts alone", "account_add_provider": "the second's own, by its own name",
    "account_way_set": "the first's account under the second is not held",
    "account_role_set": "the first's account under the second is not held",
    "account_by_subject": "the first's subject under the second binds nothing",
    "account_by_provider_name": "the first's provider's name under the second names nothing",
    "account_bind": "the first's account under the second waits for nothing", "sessions_end": "the second's alone",
    "sso_pending_add": "the second's own start", "sso_pending_take": "the first's start under the second is none",
    "sso_swept": "the second's own starts and marks alone",
    "sso_fresh_add": "the first's session under the second is not held",
    "sso_fresh_spend": "the first's session's mark under the second is none",
    # ADR-0022 Amendment A
    "account_break_glass": "the first's account under the second passes no test",
    "sso_off": "the second's own: off already, its own record and finding",
    "account_unbind": "the first's account under the second is not held",
    "sso_check_failed": "the second holds none: nothing written",
    # ADR-0024 (P11.1): the first's account under the second is not held - no password set, nothing removed
    "account_password_set": "the first's account under the second is not held",
    "account_remove": "the first's account under the second is not held",
}
NOT_DATA = {"close": "lets go of the connections; reads and writes nothing",
            "read_only": "a property: what kind of store it is", "copying": "a property: what kind of store it is"}
MODULE = {"open", "open_source", "open_empty", "make", "copied", "kind", "new_tenant_id", "digest_of", "name_key",
          "store_locked", "directory_destroyed_count",   # ADR-0023 H-3 (S-2, S-7): destroy's lock; the count beyond
          "run_key", "millis", "suffix_of", "chain_value", "policy_word", "group_key",
          "changed_by_another",   # ADR-0013 decision 9: words of the agent's, read; no database
          "not_the_policys",   # ADR-0014 B-0 (P4.4): the same, of the rules in force not the policy's
          "taken", "techniques_of",   # ADR-0016 decisions 1 and 6: what a line holds, read; no database
          "move", "form_of", "named",   # ADR-0017 A-1: the one road forward, the form read, the database named
          "statistics",   # ADR-0020 A-11: the database asked to read its statistics
          "reason_fits", "folded_digest"}   # ADR-0021: a reason's form, a line's digest as a fold took it; no database
MODULE |= {"subject_of", "unchecked_of"}   # ADR-0022: the key an account is bound by; A-17: why no check; no database
MODULE |= {"directory_record"}   # ADR-0024 F-4: the installation's record, read at the machine
MODULE |= {"told"}   # ADR-0028 decision 4: a failure's words with the database's own, for the terminal
MODULE |= {"made_whole"}   # ADR-0028 B-4: the end of a first making, its mark taken off its directory
MODULE |= {"link_refused"}   # ADR-0028 C-5: a link at the place of an installation's directory, refused unread
MODULE |= {"open_single", "held_form", "directory_findings", "directory_stores", "directory_stores_marked", "move_directory",
           "stores_unnamed", "directory_mark", "split_agreed", "split_ended", "split_leftover",
           "split_leftover_dropped", "stores_folder",
           "others", "still"}   # ADR-0023 (A-11: the split's source still): the split's opening, the forms over many, the split's marks
MODULE |= {"open_customer_held", "directory_destroyed", "customer_dropped",   # ADR-0023 decisions 7, 8 (P10.3)
           "open_acts", "sessions_on", "customer_holds", "detached_at", "let_go_at", "export_marked"}   # F (P10.3b)


def test_the_installation_s_own_methods_are_a_2_s_and_b_1_s_list_and_nothing_beside_it():
    assert store.INSTALLATION == ("provider_tenants", "tenant_add", "tenant_named", "first_run_open",
                                  "first_run_take", "attempt", "attempt_passed", "timer_tenants",
                                  "tenant_signing", "customer_add", "directory", "provider", "provider_add",
                                  "provider_take", "operator", "operator_add", "operators", "operator_session_add",
                                  "operator_session", "operator_session_used", "operator_session_end",
                                  "operator_enter", "operator_factor_begin", "operator_factor_confirm",
                                  "operator_factor_use", "operator_entries", "operator_sessions_lapsed",
                                  "operator_remove", "operator_factor_off", "operator_factor_pending_clear",
                                  "operator_code_add", "operator_code_open", "operator_code_take",
                                  "installation_record_add", "installation_record", "installation_record_check",
                                  "operator_codes", "operator_code_withdraw", "operator_leave",
                                  "operator_enter_one", "provider_time", "provider_time_set",
                                  "installation_record_reading")
    untenanted = {name for name in WALK
                  if list(inspect.signature(getattr(store.Store, name)).parameters)[:2] != ["self", "tenant"]}
    assert untenanted - {"copy_own_rows", "copy_own_put", "copy_entered"} == set(store.INSTALLATION) - {
        "tenant_add", "customer_add"}


def test_every_public_method_and_function_of_the_store_is_named():
    public = {n for n in vars(store.Store) if not n.startswith("_")}
    assert public == set(WALK) | set(NOT_DATA)
    functions = {n for n, v in vars(store).items() if inspect.isfunction(v) and not n.startswith("_")
                 and v.__module__ == store.__name__}
    assert functions == MODULE


def test_every_method_but_the_installation_s_takes_the_tenant_first_and_has_no_form_without_it():
    for name in WALK:
        params = inspect.signature(getattr(store.Store, name)).parameters
        if name in store.INSTALLATION or name in ("copy_own_rows", "copy_own_put", "copy_entered"):   # the copy's
            continue
        assert list(params)[:2] == ["self", "tenant"], name
        assert params["tenant"].default is inspect.Parameter.empty, name


def test_a_second_tenant_reads_nothing_of_the_first_and_changes_nothing_of_it(url, tmp_path):
    with store.open_empty(url) as s:
        a = fx.fill(s, tmp_path)
        first, line, who, digest = a["tenant"], a["lines"][0], a["who"], "11" * 32
        s.account_add(first, who, "administrator", fx.KDF, fx.SALT, fx.SECRET, fx.at(40), (who, "alpha act account"))
        s.session_add(first, digest, who, "alpha-form-value", fx.at(41), fx.at(0), fx.at(0))
        s.output_set(first, fx.output_settings("https://alpha-collector.example:8088", token=fx.SEALED_OTHER,
                                               index="alpha_index"), fx.at(42), (who, "alpha act output"))
        s.output_private_set(first, False, fx.at(42), ("op", "alpha act private"))   # ADR-0011 A-4
        s.record_add(first, "beta-admin", "beta reading in the first", fx.at(39))   # ADR-0016 A-7: the same account
        # ADR-0012: the first's group, its endpoint moved there, a policy, and what its endpoint said of it
        alpha_group, alpha_doc = "a1" * 16, '{"added":[],"agent":{"beat":77},"format":1,"overlay":{"ALPHA-RULE":{"status":"off"}}}'
        s.group_add(first, alpha_group, "alpha-group", fx.at(44), (who, "alpha act group"))
        s.endpoint_move(first, a["endpoint"], alpha_group, fx.at(44), (who, "alpha act moved"))
        alpha_word = s.policy_add(first, alpha_group, 1, alpha_doc, fx.at(44), (who, "alpha act policy"),
                                  reason="alpha reason", offs={"ALPHA-RULE": "alpha reason"})["word"]
        s.policy_add(first, store.ALL, 1, alpha_doc, fx.at(44), (who, "alpha act all"))
        s.endpoint_heard(first, a["endpoint"], fx.ENGINE_VERSION, alpha_word, [], fx.at(45), said={
            "off": [{"rule": "ALPHA-RULE", "why": "alpha off", "cut": False}], "more": 0,
            "refused": {"policy": "p9-alpha", "why": "alpha no", "cut": False}}, places={   # ADR-0014 E-4
            "places": [{"label": "alpha-place", "state": "not protected", "why": "alpha unwatched", "cut": False}],
            "more": 0, "other": 1}, notices={"made": 7771, "policy": 7772, "nobody": 7773,   # ADR-0015 decision 7
                                             "since": fx.at(45), "before": 7774, "road": dict(   # P4.5b: A-7, A-4
                                                 answered=7775, refused=7776, busy=7777, slow=7778, gone=7779,
                                                 fault=7780)})
        # ADR-0017: the first's case, with its items, a note, closed, made anew and exported
        case_one = s.case_make(first, "alpha case", fx.at(46), who, lambda n: "alpha act case")
        s.case_add(first, case_one, fx.at(46), who, lambda g: "alpha act added", lines=[1, 2], findings=[1],
                   runs=[(a["endpoint"], "alpha-sending")])
        s.case_note(first, case_one, "alpha note", fx.at(46), who, lambda n, d: "alpha act noted")
        s.case_exported(first, case_one, 1, fx.at(46), who, "alpha act exported", "alpha exported", "a1" * 32, 77)
        s.case_close(first, case_one, fx.at(46), who, "alpha act closed")
        s.case_anew(first, case_one, "alpha case anew", fx.at(46), who, lambda n: "alpha act anew")
        # ADR-0021: the first's collection in its new case, one part of it given
        s.collection_heard(first, a["endpoint"], True, fx.at(46), COLLECT_SAID)
        asked = s.collection_ask(first, 2, a["endpoint"], fx.at(0), fx.at(45), fx.at(46), who,
                                 "alpha reason of a collection", "a9" * 16, COLLECT_SAID)
        assert asked["state"] == store.COLLECT_WAITING and asked["place_from"] == 0 and asked["place_to"] == 1
        assert s.collection_part(first, a["endpoint"], "a9" * 16, 1, dict(PART, lines=[b"alpha collected line"]),
                                 fx.at(47), COLLECT_SAID) == {"ended": False}
        # ADR-0018 decision 11
        s.tenant_time_set(first, needs.known("Asia/Muscat"), 6, fx.at(46), (who, "alpha act time"))
        s.silences(first, fx.at(47))   # ADR-0018 A-9: the first's absence, by a pass long after its last
        s.silences(first, fx.at(48, 20))
        s.record_add(first, "op@provider", "the provider read alpha", fx.at(46))   # ADR-0018 decision 6
        gamma, code = store.new_tenant_id(), "22" * 32
        s.tenant_add(gamma, "Gamma organisation", fx.at(43), code=code)
        b = store.new_tenant_id()
        s.tenant_add(b, "Beta organisation", fx.at(0, 5))

        def mine(tenant):
            return (fx.everything(s, tenant), s.account(tenant, who), s.session(tenant, digest),
                    s.endpoint(tenant, a["endpoint"]))

        alpha_read = "a7" * 16   # ADR-0020: the first's reading token, an hour of it, and a failure of its id
        s.read_token_add(first, alpha_read, "a8" * 32, "same reader", who, fx.at(46), fx.at(0, 50), ["alarms"], 1,
                         (who, "alpha act read made"))
        alpha_hour = s.read_hour(first, alpha_read, fx.at(47), "alarms", lambda n, h: (who, "alpha act read hour"))
        s.read_counted(first, alpha_read, alpha_hour, rows=3)
        s.read_token_failed(first, alpha_read, fx.at(47), lambda n, i: "alpha failed")
        alpha_issuer = "https://alpha-sign-in.example/realm"   # ADR-0022: the first's single sign-on, all of it
        s.account_add_provider(first, "alpha-person", "analyst", "alpha-person@sign-in.example", fx.KDF, fx.SALT,
                               fx.SECRET, fx.at(46), (who, "alpha act provider account"))
        s.account_bind(first, "alpha-person", alpha_issuer, "alpha-sub-0001", fx.at(46), (who, "alpha act bound"))
        s.sso_private_set(first, True, fx.at(46), ("op@provider", "alpha act sso private"))
        s.sso_set(first, dict(SSO_SETTING, issuer=alpha_issuer, client_id="alpha-client", roles=[(
            "alpha-group-value", "analyst")]), fx.at(46), (who, "alpha act sso"))
        s.sso_pending_add(first, "a3" * 32, "sign-in", "a4" * 32, "a5" * 32, fx.at(59, 50))
        s.sso_fresh_add(first, digest, "accounts", fx.at(0, 58), (who, "alpha act fresh"))
        # ADR-0029 P-5: it holds an alarm of each level and a hole, so that a filter not bound would find them
        for line in fx.engine_lines(tmp_path / "alpha-alarms.jsonl", "alpha-alarms", a["host"], 60, [
                ("finding", fx.at(47), {"summary": "alpha alarm " + level, "severity": level, "path": "/srv/x"})
                for level in ("high", "medium", "low")] + [("hole", fx.at(47), "alpha alarm hole")]):
            s.take(first, a["endpoint"], line, fx.at(47))
        assert [s.events(first, only=only, count=True) for only in store.ALARMS_ONLY] == [4, 1, 1, 1, 1]
        before = mine(first)
        marks = fx.marks(a) + ["alpha-form-value", digest, alpha_read, "a8" * 32, "alpha-collector.example", "alpha_index", fx.SEALED_OTHER,
                               alpha_group, "alpha-group", "ALPHA-RULE", "alpha reason", "alpha off", "p9-alpha",
                               "alpha no", alpha_word, alpha_doc, "alpha-place", "alpha unwatched", "alpha case",
                               "alpha note", "a1" * 32, "alpha exported", "alpha collected line",
                               "alpha reason of a collection", "a9" * 16, "alpha-sign-in", "alpha-sub-0001",
                               "alpha-person", "alpha-client", "alpha-group-value", "a3" * 32, "a4" * 32,
                               "a5" * 32, "alpha alarm"]
        # ADR-0016 A-6 (P4.6b Q-8, P5.1 F-14): the first's counts are refused as numbers - as an integer anywhere in
        # an answer, and in its text where neither side of the digits is a character of any generator's alphabet
        # (hexadecimal, base32, base64 and its url form: A-Z a-z 0-9 + / = _ -). A value made at random is longer
        # than four characters, so four digits of it always stand beside a character of its own alphabet, or beside
        # its quote on one side and such a character on the other: no generator can make the mark
        numbers = (7771, 7772, 7773, 7774, 7775, 7780)
        counts = [re.compile(r"(?<![A-Za-z0-9+/=_-])%d(?![A-Za-z0-9+/=_-])" % n) for n in numbers]
        walked = set()

        def integers(got):
            if isinstance(got, dict):
                return [n for v in list(got.keys()) + list(got.values()) for n in integers(v)]
            if isinstance(got, (list, tuple, set)):
                return [n for v in got for n in integers(v)]
            return [got] if isinstance(got, int) and not isinstance(got, bool) else []

        def walk(name, call):
            walked.add(name)
            try:
                got = call()
            except store.StoreError as exc:
                got = exc
            text = repr(got)
            assert [m for m in marks if m in text] == [], (name, text)
            assert [c.pattern for c in counts if c.search(text)] == [], (name, text)
            assert [n for n in integers(got) if n in numbers] == [], (name, text)
            return got

        def reads():
            """Every read of the second, whatever it holds: nothing of the first in any answer."""
            got = {"tenant": walk("tenant", lambda: s.tenant(b)),
                   "endpoint": walk("endpoint", lambda: s.endpoint(b, "beta-endpoint.example")),
                   "endpoints": walk("endpoints", lambda: s.endpoints(b) + s.endpoints(b, after="z")),
                   # ADR-0029 L-3, L-4: in the order of who needs someone, by each filter, the first's group and
                   # its endpoint's place among them, and the count of each
                   "endpoints_first": [walk("endpoints", lambda: s.endpoints(b, at=fx.at(0, 30), **given))
                                       for given in LIST_ASKED(alpha_group, a["endpoint"])],
                   "alarms": walk("alarms", lambda: s.alarms(b, fx.at(0, 30))),
                   "events": walk("events", lambda: s.events(b) + s.events(b, newest=True, alarmed=True)),
                   # ADR-0029 O-5: by each filter, and the count of each
                   "events_only": [walk("events", lambda: s.events(b, only=only, count=count)) for only in (
                       store.ALARMS_ONLY) for count in (False, True)],
                   "record": walk("record", lambda: s.record(b) + s.record(b, newest=True)),
                   "record_check": walk("record_check", lambda: s.record_check(b)),
                   "account": walk("account", lambda: s.account(b, "beta-admin")),
                   "accounts": walk("accounts", lambda: s.accounts(b)),
                   "session": walk("session", lambda: s.session(b, "33" * 32)),
                   "copy_count": walk("copy_count", lambda: [s.copy_count(b, t) for t in store.ORDER]),
                   "copy_rows": walk("copy_rows", lambda: [s.copy_rows(b, t) for t in store.ORDER]),
                   "copy_heads": walk("copy_heads", lambda: s.copy_heads(b)),
                   "findings": walk("findings", lambda: s.findings(b) + s.findings(b, endpoint=a["endpoint"]) +
                                    s.findings(b, newest=True)),
                   "tokens": walk("tokens", lambda: s.tokens(b)),
                   "credential_of": walk("credential_of", lambda: s.credential_of(b, "beta-endpoint.example")),
                   "enrolled_since": walk("enrolled_since", lambda: s.enrolled_since(b, fx.at(0))),
                   "run_count": walk("run_count", lambda: s.run_count(b, "beta-endpoint.example", "run-1")),
                   "runs": walk("runs", lambda: s.runs(b, a["endpoint"]) + s.runs(b, "beta-endpoint.example")),
                   # ADR-0012: the first's group asked by its id under the second finds nothing
                   "group_list": walk("group_list", lambda: s.group_list(b)),
                   "group_endpoints": walk("group_endpoints", lambda: s.group_endpoints(b, store.ALL) +
                                           s.group_endpoints(b, alpha_group)),
                   "policies": walk("policies", lambda: s.policies(b, store.ALL) + s.policies(b, alpha_group)),
                   "policy": walk("policy", lambda: [s.policy(b, store.ALL), s.policy(b, alpha_group, 1)]),
                   "policy_states": walk("policy_states", lambda: s.policy_states(b, [a["endpoint"],
                                                                                     "beta-endpoint.example"])),
                   "endpoint_policy": walk("endpoint_policy", lambda: [s.endpoint_policy(b, a["endpoint"]),
                                                                       s.endpoint_policy(b, "beta-endpoint.example")]),
                   "policy_worded": walk("policy_worded", lambda: s.policy_worded(b, alpha_word)),
                   "places_overview": walk("places_overview", lambda: s.places_overview(b) + s.places_overview(
                       b, group=alpha_group) + s.places_overview(b, group=store.ALL)),
                   "notices_said": walk("notices_said", lambda: [s.notices_said(b, a["endpoint"]), s.notices_said(
                       b, "beta-endpoint.example")]),
                   "notices_unsaid": walk("notices_unsaid", lambda: [s.notices_unsaid(b, store.ALL), s.notices_unsaid(
                       b, alpha_group)]),
                   "output_findings": walk("output_findings", lambda: s.output_findings(b)),
                   # ADR-0016 decision 4: the first's endpoint by its name, its words, the server's kinds
                   "timeline": walk("timeline", lambda: [s.timeline(b, a["endpoint"], fx.at(0), fx.at(59, 59)),
                                                         s.timeline(b, "beta-endpoint.example", fx.at(0),
                                                                    fx.at(59, 59))]),
                   "search_fleet": walk("search_fleet", lambda: [
                       s.search_fleet(b, fx.at(0), fx.at(59, 59)),
                       s.search_fleet(b, fx.at(0), fx.at(59, 59), endpoint=a["endpoint"]),
                       s.search_fleet(b, fx.at(0), fx.at(59, 59), kind=store.GAP),
                       s.search_fleet(b, fx.at(0), fx.at(59, 59), words="alpha"),
                       s.search_fleet(b, fx.at(0), fx.at(59, 59), unread="rule")]),
                   # ADR-0017 decision 8: the first's cases by their numbers
                   "case": walk("case", lambda: [s.case(b, 1), s.case(b, 2)]),
                   "cases": walk("cases", lambda: s.cases(b) + s.cases(b, state="closed")),
                   "case_part": walk("case_part", lambda: [s.case_part(b, number, part) for number in (1, 2)
                                                           for part in store.CASE_PARTS]),
                   "findings_check": walk("findings_check", lambda: s.findings_check(b))}
            assert got["timeline"][0] is None and all(r["rows"] == [] for r in got["search_fleet"][1:2])
            assert got["notices_said"][0] is None
            assert got["endpoint_policy"][0] is None and got["policy_worded"] is None
            assert got["group_list"][0]["id"] == store.ALL and [g["name"] for g in got["group_list"]] == ["all"]
            assert got["policy"][1] is None and a["endpoint"] not in got["policy_states"]
            assert walk("credential", lambda: s.credential(b, a["id"])) is None
            assert walk("credential_of", lambda: s.credential_of(b, a["endpoint"])) is None
            assert walk("runs", lambda: s.runs(b, a["endpoint"])) == []   # ADR-0009: the first's runs, by its name
            assert walk("endpoint", lambda: s.endpoint(b, a["endpoint"])) is None
            assert walk("account", lambda: s.account(b, who)) is None
            assert walk("session", lambda: s.session(b, digest)) is None
            return got

        assert sorted(s.provider_tenants()) == sorted([first, b, gamma])
        walked.add("provider_tenants")
        assert walk("tenant_named", lambda: s.tenant_named("Beta organisation")) == b
        assert walk("first_run_open", lambda: s.first_run_open()) is True
        assert sorted(s.timer_tenants()) == sorted([first, b, gamma]) and len(s.timer_tenants(limit=1)) == 1
        assert s.timer_tenants(after=max([first, b, gamma])) == []
        walked.add("timer_tenants")
        assert walk("operator_codes", lambda: s.operator_codes()) == []   # ADR-0008 B-5: the installation's, of no tenant
        assert isinstance(walk("operator_code_withdraw", lambda: s.operator_code_withdraw("66" * 32, fx.at(1, 5))),
                          store.Unknown)
        empty = reads()
        assert empty["tenant"]["name"] == "Beta organisation" and empty["endpoints"] == [] and empty["events"] == []
        assert empty["enrolled_since"] == {"rows": [], "more": False}
        assert empty["endpoints_first"] == [[]] * 10 + [0] * 10   # ADR-0029 AR-3: one filter more
        assert [e["name"] for e in s.enrolled_since(first, fx.at(0))["rows"]] == [a["endpoint"]]   # its own
        assert empty["copy_count"] == [1] + [0] * (len(store.ORDER) - 1) and empty["copy_heads"] == {}
        assert isinstance(walk("session_used", lambda: s.session_used(b, digest, fx.at(1, 5))), store.Unknown)
        assert walk("session_end", lambda: s.session_end(b, digest)) == 0

        assert isinstance(walk("tenant_add", lambda: s.tenant_add(first, "Beta organisation", fx.at(1, 5))),
                          store.StoreError)
        assert isinstance(walk("tenant_add", lambda: s.tenant_add(store.new_tenant_id(), a["name"], fx.at(1, 5))),
                          store.StoreError)
        take = lambda given: s.first_run_take(given, "gamma-admin", fx.KDF, fx.SALT, fx.SECRET, fx.at(2, 5),
                                              ("gamma-admin", "gamma act first run"), tenant=gamma)
        assert isinstance(walk("first_run_take", lambda: take(digest)), store.StoreError)
        assert walk("first_run_take", lambda: take(code)) == {"tenant": gamma, "name": "Gamma organisation",
                                                              "suffix": "gamma-organisation"}
        assert walk("attempt", lambda: s.attempt("192.0.2.10", "Beta organisation", "beta-admin", fx.at(2, 5),
                                                 fx.at(0, 5), lambda *x: 0)) == {"source": 0, "account": 0}
        assert walk("attempt_passed", lambda: s.attempt_passed("192.0.2.10", "Beta organisation", "beta-admin")) is None
        assert isinstance(walk("take", lambda: s.take(b, a["endpoint"], line, fx.at(2, 5))), store.Unknown)
        s.endpoint_heard(b, "beta-endpoint.example", "9.9.9", "beta-policy", ["beta"], fx.at(3, 5))
        assert walk("endpoint_heard", lambda: s.endpoint_heard(b, "beta-endpoint.example", "9.9.9", "beta-policy",
                                                               ["beta"], fx.at(3, 5), beat=5)) is None
        beta_line = fx.written_run(tmp_path / "beta.jsonl", "beta-run", "beta-host.example", 1)[0]
        assert walk("take", lambda: s.take(b, "beta-endpoint.example", beta_line, fx.at(4, 5))) == {
            "answer": "taken", "seq": 1, "broken": None, "after": None}
        assert walk("record_add", lambda: s.record_add(b, "beta-admin", "beta act", fx.at(5, 5)))["prev"] == (
            event.FIRST)
        assert walk("record_reading", lambda: s.record_reading(   # A-7: the first's line of that name not counted
            b, "beta-admin", "beta reading", fx.at(5, 5), ("beta reading",), 1, lambda until: "beta refused",
            "beta refused")) == {"written": True, "refused": False, "until": "2026-11-28T11:00:00.000Z"}
        assert walk("account_add", lambda: s.account_add(b, "beta-admin", "auditor", fx.KDF, fx.SALT, fx.SECRET,
                                                         fx.at(6, 5), ("beta-admin", "beta act account"))) is None
        assert walk("session_add", lambda: s.session_add(b, "33" * 32, "beta-admin", "beta-form", fx.at(7, 5),
                                                         fx.at(0), fx.at(0))) is None
        for table in store.ORDER:
            rows = s.copy_rows(first, table) or [dict.fromkeys(store.TABLES[table].c.keys(), None, ) | {
                "tenant": first}]   # a table the first holds no row of: a row of its own made up (ADR-0021 A-4)
            refused = walk("copy_put", lambda: s.copy_put(b, table, rows))
            assert isinstance(refused, store.StoreError) and "another tenant" in str(refused)
        at9 = fx.at(9, 5)
        assert isinstance(walk("heard", lambda: s.heard(b, a["endpoint"], at9)), store.Unknown)
        assert isinstance(walk("gap_add", lambda: s.gap_add(b, a["endpoint"], "beta gap", at9)), store.Unknown)
        assert isinstance(walk("take_run", lambda: s.take_run(b, a["endpoint"], "run-1", 0, line, at9)), store.Unknown)
        assert isinstance(walk("token_withdraw", lambda: s.token_withdraw(b, a["token"], at9, ("beta-admin", "beta act"))),
                          store.Unknown)
        enrol = lambda token: s.enrol(b, token, "beta-endpoint.example", "linux", "0.17.0", "44" * 16, "55" * 32,
                                      at9, ("enrolment", "beta act enrolled"))
        assert isinstance(walk("enrol", lambda: enrol(a["token"])), store.Refused)
        assert isinstance(walk("credential_withdraw", lambda: s.credential_withdraw(
            b, a["endpoint"], at9, ("beta-admin", "beta act withdrawn"))), store.Unknown)
        assert walk("token_add", lambda: s.token_add(b, "66" * 32, fx.at(0, 59), 1, at9,
                                                     ("beta-admin", "beta act token"))) is None
        assert walk("enrol", lambda: enrol("66" * 32)) == {"endpoint": "beta-endpoint.example",
                                                                         "id": "44" * 16}
        assert walk("credential", lambda: s.credential(b, "44" * 16))["endpoint"] == "beta-endpoint.example"
        assert walk("token_good", lambda: s.token_good(b, a["token"], at9)) is False
        assert walk("token_good", lambda: s.token_good(b, "66" * 32, fx.at(0, 50))) is False   # used once: spent
        # ADR-0007 A-6, A-7: the first's token, asked or fetched under the second, is not found and not counted
        assert walk("machine_token", lambda: s.machine_token(b, a["token"], at9)) is None
        assert walk("windows_token", lambda: s.windows_token(b, a["token"], at9)) is None   # ADR-0010 F-2
        assert isinstance(walk("token_fetched", lambda: s.token_fetched(b, a["token"], at9, ("x", "a fetch"))),
                          store.Refused)
        assert walk("passed", lambda: s.passed(b)) is None
        assert walk("findings_count", lambda: s.findings_count(b)) == {"findings": 0, "alarms": 0}
        assert walk("alarms_count", lambda: (s.alarms_count(b), s.alarms_count(b, newest=5))) == (0, 0)
        got = walk("take_run", lambda: s.take_run(b, "beta-endpoint.example", "run-1", 0, beta_line, at9))
        assert got["answer"] == "held" and got["count"] == 1
        assert walk("gap_add", lambda: s.gap_add(b, "beta-endpoint.example", "beta gap", at9)) == 1
        assert walk("silences", lambda: s.silences(b, fx.at(0, 59))) == 1
        assert walk("silences", lambda: s.silences(b, fx.at(0, 59))) == 0
        assert walk("heard", lambda: s.heard(b, "beta-endpoint.example", fx.at(1, 59))) is True
        assert walk("credential_withdraw", lambda: s.credential_withdraw(
            b, "beta-endpoint.example", fx.at(2, 59), ("beta-admin", "beta act withdrawn"))) is None

        full = reads()   # every read again, now the second holds rows of the same shape as the first's
        assert [e["tenant"] for e in full["endpoints"]] == [b] and full["endpoint"]["policy"] == "beta-policy"
        listed = full["endpoints_first"]   # its own one, reporting and whole, and by the first's group nothing
        assert [[r["tenant"] for r in rows] for rows in listed[:10]] == [[b], [], [b], [], [b], [], [], [], [], []]
        assert listed[10:] == [len(rows) for rows in listed[:10]]
        assert [r["tenant"] for r in full["events"]] == [b] and full["events"][0]["line"] == beta_line
        assert full["events_only"] == [[], 0] * len(store.ALARMS_ONLY)   # its one line is no alarm
        assert [r["what"] for r in full["record"]][:3] == ["beta act", "beta reading", "beta act account"]
        assert full["record_check"] == [] and full["accounts"][0]["maker"] == "beta-admin"
        assert full["session"]["form"] == "beta-form" and full["alarms"] == {"endpoints": 1, "silent": 0,
                                                                             "broken": 0}
        assert full["copy_count"] == [1, 1, 1, 6, 1, 1, 3, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0,
                                      0, 0, 1, 0, 0, 0, 0] and (
            full["run_count"] == 1)
        # runs, values, heads; ADR-0012: no group of its own made yet, no policy, nothing said of one
        assert [g["name"] for g in full["group_list"]] == ["all"] and full["policy"] == [None, None]
        assert [f["kind"] for f in full["findings"][:3]] == [store.GAP, store.SILENT, store.HEARD_AGAIN]
        assert all(f["tenant"] == b for f in full["findings"]) and len(full["tokens"]) == 1
        assert full["credential_of"]["withdrawn"] == fx.at(2, 59)
        assert full["enrolled_since"] == {"more": False, "rows": [
            {"name": "beta-endpoint.example", "heard": fx.at(1, 59), "quiet": full["endpoint"]["quiet"],
             "made": at9, "withdrawn": fx.at(2, 59)}]}
        assert all(r["tenant"] == b for rows in full["copy_rows"] for r in rows)
        assert list(full["copy_heads"].values()) == [{"held": event.digest(beta_line),
                                                      "worked": event.digest(beta_line)}]
        # ADR-0008: the new methods, each walked under the second; nothing of the first in any answer
        assert walk("tenant_signing", lambda: s.tenant_signing(s.tenant(b)["suffix"])) == b
        assert walk("tenant_signing", lambda: s.tenant_signing("no-such-suffix")) is None
        assert [r["tenant"] for r in walk("directory", lambda: s.directory(search="beta"))] == [b]
        assert walk("open_alarms", lambda: s.open_alarms(b))["events"] >= 0
        walk("tenant_factor", lambda: s.tenant_factor(b, True, fx.at(50), ("beta-admin", "required")))
        assert s.tenant(b)["factor"] == 1 and s.tenant(first)["factor"] == 0
        delta = store.new_tenant_id()
        walk("customer_add", lambda: s.customer_add(delta, "Delta organisation", "delta", fx.at(50), "33" * 32,
                                                    fx.at(59)))
        assert walk("customer_code", lambda: s.customer_code(b)) is None and s.customer_code(delta)["used"] is None
        assert s.first_run_open("33" * 32, fx.at(51), tenant=delta) and not s.first_run_open("33" * 32, fx.at(59),
                                                                                            tenant=delta)   # A-6
        walk("customer_code_withdraw", lambda: s.customer_code_withdraw(delta, fx.at(52), ("op", "withdrawn")))
        assert not s.first_run_open("33" * 32, fx.at(53), tenant=delta)
        walk("customer_code_make", lambda: s.customer_code_make(delta, "34" * 32, fx.at(53), fx.at(59), ("op", "made")))
        assert s.first_run_open("34" * 32, fx.at(54), tenant=delta) and s.customer_code(delta)["withdrawn"] is None
        assert walk("provider", lambda: s.provider()) is None
        walk("provider_add", lambda: s.provider_add("44" * 32, fx.at(50)))
        assert s.provider("44" * 32) == {"open": True, "same": True}
        walk("provider_take", lambda: s.provider_take("44" * 32, "op-one", fx.KDF, fx.SALT, fx.SECRET, fx.at(51)))
        assert s.provider("44" * 32) == {"open": False, "same": False}
        walk("operator_add", lambda: s.operator_add("op-two", fx.KDF, fx.SALT, fx.SECRET, fx.at(51), "op-one"))
        assert walk("operator", lambda: s.operator("op-one") is not None)
        assert [o["name"] for o in walk("operators", lambda: s.operators())] == ["op-one", "op-two"]
        walk("operator_session_add", lambda: s.operator_session_add("55" * 32, "op-one", "op-form", fx.at(52),
                                                                    fx.at(0), fx.at(0)))
        walk("operator_session_used", lambda: s.operator_session_used("55" * 32, fx.at(53)))
        assert walk("operator_enter", lambda: s.operator_enter("55" * 32, None, b, "auditor")) is True
        assert s.operator_enter("55" * 32, first, None) is False   # A-1: a move names the customer it expects
        assert walk("operator_session", lambda: s.operator_session("55" * 32))["tenant"] == b
        assert walk("operator_entries", lambda: s.operator_entries("op-one")) == [
            {"digest": "55" * 32, "tenant": b, "role": "auditor"}]
        assert walk("operator_sessions_lapsed", lambda: s.operator_sessions_lapsed(fx.at(59), fx.at(0))) == [
            {"digest": "55" * 32, "operator": "op-one", "tenant": b, "role": "auditor"}]
        assert s.operator_session_end("55" * 32) == 0   # A-1: a session in a customer is left first
        assert s.operator_enter("55" * 32, b, None) is True
        assert walk("operator_session_end", lambda: s.operator_session_end("55" * 32)) == 1
        assert walk("operator_leave", lambda: s.operator_leave("57" * 32, fx.at(1, 5), "op", {})) is None   # C-2
        assert walk("operator_enter_one", lambda: s.operator_enter_one("57" * 32, "op-one", b, "auditor", None,
                                                                       fx.at(1, 5), "op", "act", {})) is False
        assert walk("copy_entered", lambda: s.copy_entered()) == []   # C-4: no session entered now
        walk("operator_factor_begin", lambda: s.operator_factor_begin("op-one", fx.SEALED_KEY, fx.at(55)))
        walk("operator_factor_confirm", lambda: s.operator_factor_confirm("op-one", 5, ["66" * 32] * 10, fx.at(55)))
        assert walk("operator_factor_use", lambda: s.operator_factor_use("op-one", step=5)) is False   # never twice
        assert s.operator_factor_use("op-one", step=6) is True and s.operator_factor_use("op-one", spare="66" * 32)
        s.account_add(b, "beta-factor", "analyst", fx.KDF, fx.SALT, fx.SECRET, fx.at(54), ("beta-admin", "made"))
        walk("factor_begin", lambda: s.factor_begin(b, "beta-factor", fx.SEALED_KEY, fx.at(54)))
        walk("factor_confirm", lambda: s.factor_confirm(b, "beta-factor", 7, ["77" * 32] * 10, fx.at(54),
                                                        ("beta-admin", "factor on")))
        assert walk("factor_use", lambda: s.factor_use(b, "beta-factor", step=8)) is True
        assert walk("factor_use", lambda: s.factor_use(b, "beta-factor", step=8)) is False   # never twice
        assert s.account(first, who)["factor_key"] is None and s.factor_use(first, who, step=9) is False
        assert walk("factor_off", lambda: s.factor_off(b, "beta-factor", fx.at(56), ("beta-admin", "off"))) is True
        assert s.account(b, "beta-factor")["factor_key"] is None and s.factor_use(b, "beta-factor", step=99) is False
        s.factor_begin(b, "beta-factor", fx.SEALED_KEY, fx.at(56))
        assert walk("factor_pending_clear", lambda: s.factor_pending_clear(b, fx.at(57))) == 1
        assert walk("operator_factor_off", lambda: s.operator_factor_off("op-one")) is True
        assert walk("operator_factor_pending_clear", lambda: s.operator_factor_pending_clear(fx.at(57))) == 0
        walk("operator_code_add", lambda: s.operator_code_add("88" * 32, fx.at(57), fx.at(59), "op-one"))
        assert walk("operator_code_open", lambda: s.operator_code_open("88" * 32, fx.at(58))) is True
        assert walk("operator_code_take", lambda: s.operator_code_take("88" * 32, "op-three", fx.KDF, fx.SALT, fx.SECRET,
                                                                        fx.at(58))) == "op-one"
        assert not s.operator_code_open("88" * 32, fx.at(58))
        assert isinstance(walk("operator_remove", lambda: s.operator_remove("op-one", "op-one")), store.StoreError)
        walk("operator_remove", lambda: s.operator_remove("op-three", "op-one"))
        assert [o["name"] for o in s.operators()] == ["op-one", "op-two"]
        walk("installation_record_add", lambda: s.installation_record_add("op-one@provider", "an act", fx.at(58)))
        assert [r["what"] for r in walk("installation_record", lambda: s.installation_record())] == ["an act"]
        assert walk("installation_record_check", lambda: s.installation_record_check()) == []
        assert walk("copy_own_rows", lambda: len(s.copy_own_rows("operators"))) == 2
        assert walk("copy_own_put", lambda: s.copy_own_put("provider", [])) == 0
        # ADR-0011: the output, each method walked under the second; the first's untouched
        assert walk("output", lambda: s.output(b)) is None
        assert isinstance(walk("output_failed", lambda: s.output_failed(b, "beta refused", fx.at(58))) or
                          store.StoreError(), store.StoreError)   # none set: nothing counted
        got = walk("output_set", lambda: s.output_set(b, fx.output_settings("https://beta-collector.example:8088"),
                                                      fx.at(58), ("beta-admin", "beta output set")))
        held = (got["events_mark"], got["findings_mark"], got["record_mark"])
        assert got["tenant"] == b and held[:2] == (s.events(b, newest=True, limit=1)[0]["seq"],
                                                   s.findings(b, newest=True, limit=1)[0]["seq"])   # from now
        sent = walk("output_record", lambda: s.output_record(b, after=held[2]))   # ADR-0019: the act's own line
        assert [r["what"] for r in sent] == ["beta output set"] and set(sent[0]) == {"seq", "at", "who", "what",
                                                                                   "digest", "prev"}
        to = held[:2] + (sent[0]["seq"],)
        assert walk("output_told", lambda: s.output_told(b, sent[0]["seq"], fx.at(59), "told", False)) is False
        assert walk("output_failed", lambda: s.output_failed(b, "beta refused", fx.at(59)))["failures"] == 1
        assert walk("output_sent", lambda: s.output_sent(b, held, to, fx.at(59), got["settings"])) is True
        assert walk("output", lambda: s.output(b))["waiting"] == {"events": 0, "findings": 0, "record": 0}
        assert walk("output_events", lambda: s.output_events(b)) == [] and len(s.events(b)) == 1   # A-3: its one
        # line is the watch's own, of no alarm: not sent; the first's, held too, are never the second's
        assert walk("output_failing", lambda: s.output_failing(b, fx.at(59))) is False
        assert walk("output_trial_ask", lambda: s.output_trial_ask(b, fx.at(59), ("beta-admin", "beta trial")))
        assert walk("output_trial_done", lambda: s.output_trial_done(b, fx.at(59), "beta answered", fx.at(59),
                                                                     "beta trial done")) is True
        assert walk("output_private", lambda: s.output_private(b)) is False
        walk("output_private_set", lambda: s.output_private_set(b, True, fx.at(59), ("op", "beta allowed")))
        assert s.output_private(b) is True and s.output_private(first) is False
        assert s.output(first)["trial_asked"] is None
        assert s.output(first)["address"] == "https://alpha-collector.example:8088"
        # ADR-0012: the first's group and endpoint, named under the second, are unknown; the second's own act
        assert isinstance(walk("group_rename", lambda: s.group_rename(b, alpha_group, "x", fx.at(59, 59), ("b", "beta act"))),
                          store.Unknown)
        assert isinstance(walk("group_remove", lambda: s.group_remove(b, alpha_group, fx.at(59, 59), ("b", "beta act"))),
                          store.Unknown)
        assert isinstance(walk("endpoint_move", lambda: s.endpoint_move(b, a["endpoint"], store.ALL, fx.at(59, 59), (
            "b", "beta act"))), store.Unknown)
        assert walk("group_add", lambda: s.group_add(b, "b1" * 16, "alpha-group", fx.at(59, 59), ("b", "beta act group"))) is None
        assert walk("policy_add", lambda: s.policy_add(b, "b1" * 16, 1, DOCUMENT, fx.at(59, 59), ("b", "beta act policy")))[
            "number"] == 1
        assert isinstance(walk("policy_add", lambda: s.policy_add(b, alpha_group, 2, DOCUMENT, fx.at(59, 59), ("b", "act"))),
                          store.Unknown)
        assert [g["name"] for g in s.group_list(b)] == ["all", "alpha-group"] and s.policy(b, "b1" * 16)["number"] == 1
        assert s.group_endpoints(b, "b1" * 16) == [] and s.policies(first, alpha_group)[0]["word"] == alpha_word
        assert walk("judging_ended", lambda: s.judging_ended(b, "beta judging ended", fx.at(59, 59))) >= 1
        assert walk("console_finding", lambda: s.console_finding(b, "beta fell back", fx.at(59, 59))) >= 1
        assert walk("output_aside", lambda: s.output_aside(b, 1, "beta set aside", fx.at(59, 59))) >= 1
        assert s.policy_worded(first, alpha_word, group=alpha_group)["offs"] == {"ALPHA-RULE": "alpha reason"}
        # ADR-0017: the first's case, named by its number under the second, is not held; the second's own of the same
        assert walk("case", lambda: s.case(b, 1)) is None and walk("case_part", lambda: s.case_part(b, 1, "acts")) == []
        for name, act in (("case_add", lambda: s.case_add(b, 1, fx.at(59, 59), "b", lambda g: "beta act", lines=[1])),
                          ("case_note", lambda: s.case_note(b, 1, "beta note", fx.at(59, 59), "b", lambda n, d: "x")),
                          ("case_close", lambda: s.case_close(b, 1, fx.at(59, 59), "b", "beta act")),
                          ("case_anew", lambda: s.case_anew(b, 1, "beta anew", fx.at(59, 59), "b", lambda n: "x")),
                          ("case_exported", lambda: s.case_exported(b, 1, 1, fx.at(59, 59), "b", "beta act", "beta",
                                                                    "b1" * 32, 1)),
                          ("case_refused", lambda: s.case_refused(b, 1, fx.at(59, 59), "b", "beta act"))):
            assert isinstance(walk(name, act), store.Unknown), name
        assert walk("case_make", lambda: s.case_make(b, "beta case", fx.at(59, 59), "b", lambda n: "beta made")) == 1
        assert isinstance(walk("case_add", lambda: s.case_add(b, 1, fx.at(59, 59), "b", lambda g: "beta act", lines=[
            2], findings=[1], runs=[(a["endpoint"], "alpha-sending")])), store.Unknown)   # the first's, by its keys
        assert walk("case_add", lambda: s.case_add(b, 1, fx.at(59, 59), "b", lambda g: "beta added", lines=[1])) == {
            "lines": 1, "findings": 0, "runs": 0, "again": 0, "size": len(beta_line)}
        assert walk("case_note", lambda: s.case_note(b, 1, "beta note", fx.at(59, 59), "b", lambda n, d: "beta")) == 1
        assert [r["line"] for r in walk("case_part", lambda: s.case_part(b, 1, "lines"))] == [beta_line]
        walk("case_refused", lambda: s.case_refused(b, 1, fx.at(59, 59), "b", "beta refused"))
        walk("case_exported", lambda: s.case_exported(b, 1, 1, fx.at(59, 59), "b", "beta exported", "beta exported",
                                                      "b1" * 32, 5))
        walk("case_close", lambda: s.case_close(b, 1, fx.at(59, 59), "b", "beta closed"))
        assert walk("case_anew", lambda: s.case_anew(b, 1, "beta anew", fx.at(59, 59), "b", lambda n: "beta anew")) == 2
        assert walk("findings_check", lambda: s.findings_check(b)) == []
        assert [c["number"] for c in walk("cases", lambda: s.cases(b))] == [2, 1]
        # ADR-0018: every report's read under the second - nothing of the first's, by its names or its counts
        assert walk("tenant_time", lambda: s.tenant_time(b)) == {"zone": "UTC", "week": 0, "at": None, "by": None}
        low, high = store.millis(fx.at(0, 0)) - store.DAY, store.millis(fx.at(0, 0)) + store.DAY
        measured = walk("report_measure", lambda: s.report_measure(b, low, high, {"lines": 99, "findings": 99,
                                                                                  "record": 99}))
        assert measured["lines"] == len(s.events(b)) and measured["record"] == len(s.record(b, limit=store.BATCH))
        assert walk("report_cut", lambda: s.report_cut(b, "breaks", [low, high])) == [0]
        assert walk("report_cut", lambda: s.report_cut(b, "acts", [low, high], kind="made")) == [1]
        assert {k for k, _n, _c in walk("report_grouped", lambda: s.report_grouped(b, "endpoint", low, high))} <= {
            store.name_key("beta-endpoint.example")}
        assert walk("report_grouped", lambda: s.report_grouped(b, "program", low, high)) is not None
        sight = walk("report_sight", lambda: s.report_sight(b, low, high))
        assert all(r["endpoint_key"] != store.name_key(a["endpoint"]) for r in sight["silences"])
        mine_absent = [(f["moment"], f["heard"]) for f in s.findings(first) if f["kind"] == store.ABSENT]
        theirs = [(f["moment"], f["heard"]) for f in s.findings(b) if f["kind"] == store.ABSENT]
        assert mine_absent and not set(mine_absent) & {(r["moment"], r["heard"]) for r in sight["absences"]}
        assert {(r["moment"], r["heard"]) for r in sight["absences"]} <= set(theirs)   # A-9: the second's alone
        assert set(sight["after"]) <= {store.name_key("beta-endpoint.example")}
        fleet = walk("report_fleet", lambda: s.report_fleet(b))
        assert [e["name"] for e in fleet["endpoints"]] == ["beta-endpoint.example"] and fleet["places"] == {}
        assert [r["what"] for r in walk("report_record", lambda: s.report_record(b, low, high))][:2] == [
            "beta act", "beta reading"]
        assert walk("record_daily", lambda: s.record_daily(b, "op@provider", "the provider read beta", fx.at(59, 59),
                                                           "the provider read ")) is True
        assert s.record_daily(b, "op@provider", "the provider read beta", fx.at(59, 59), "the provider read ") is False
        walk("tenant_time_set", lambda: s.tenant_time_set(b, needs.known("Europe/London"), 6, fx.at(59, 59),
                                                         ("b", "beta time")))
        assert s.tenant_time(first)["zone"] == needs.known("Asia/Muscat") and s.tenant_time(b)["week"] == 6
        walk("provider_time_set", lambda: s.provider_time_set(needs.known("Europe/London"), 2, fx.at(59, 59), "op",
                                                             "time set"))
        assert walk("provider_time", lambda: s.provider_time())["week"] == 2
        assert walk("installation_record_reading", lambda: s.installation_record_reading(
            "op", "beta reading", fx.at(59, 59), ("beta reading",), 1, lambda until: "refused", "refused",
            probe=True)) == {"written": False, "refused": False, "until": "2026-11-28T11:00:00.000Z"}
        # ADR-0020: the second's reads and writes of reading tokens - nothing of the first's
        since, until = store._instant_text(low), store._instant_text(high)
        later = store._instant_text(store.millis(fx.at(59, 59)) + store.DAY)
        assert walk("read_token", lambda: s.read_token(b, alpha_read)) is None
        assert isinstance(walk("read_token_end", lambda: s.read_token_end(b, alpha_read, fx.at(59, 59), (
            "b", lambda n, h: "beta ended"))), store.Unknown)
        assert walk("read_token_failed", lambda: s.read_token_failed(b, alpha_read, fx.at(59, 59),
                                                                     lambda n, i: "beta failed")) is False
        assert walk("read_hour", lambda: s.read_hour(b, alpha_read, fx.at(59, 59), "alarms",
                                                     lambda n, h: ("b", "beta hour"))) is None
        assert walk("read_counted", lambda: s.read_counted(b, alpha_read, alpha_hour, rows=1)) is None
        walk("read_token_add", lambda: s.read_token_add(b, "b7" * 16, "b8" * 32, "same reader", "b", fx.at(59, 59),
                                                        later, ["findings"], None, ("b", "beta read made")))
        assert [t["id"] for t in walk("read_tokens", lambda: s.read_tokens(b, fx.at(59, 59)))] == ["b7" * 16]
        assert walk("read_tokens_due", lambda: s.read_tokens_due(b, later, lambda n, i, e, h: ("b", "beta ended"),
                                                                 lambda n, since_, h: "beta quiet",
                                                                 lambda n, i, h: ("b", "beta hours"))) == 1
        walk("alarm_one", lambda: s.alarm_one(b, 1))
        walk("finding_one", lambda: s.finding_one(b, 1))
        assert all(f["tenant"] == b for f in walk("findings_read", lambda: s.findings_read(b, since, until))["rows"])
        assert all(f["tenant"] == b for f in walk("blind_times", lambda: s.blind_times(b, since, until))["rows"])
        # ADR-0021: the first's endpoint, case and request, named under the second, are not held; the second's own
        assert walk("collects_said", lambda: s.collects_said(b, a["endpoint"])) is None
        for name, act in (
                ("collection_ask", lambda: s.collection_ask(b, 2, a["endpoint"], fx.at(0), fx.at(45), fx.at(59, 59),
                                                            "b", "beta reason given", "b9" * 16, COLLECT_SAID)),
                ("collection_withdraw", lambda: s.collection_withdraw(b, 2, 1, fx.at(59, 59), "b", COLLECT_SAID)),
                ("collection_heard", lambda: s.collection_heard(b, a["endpoint"], True, fx.at(59, 59), COLLECT_SAID)),
                ("collection_part", lambda: s.collection_part(b, a["endpoint"], "a9" * 16, 2, PART, fx.at(59, 59),
                                                              COLLECT_SAID))):
            assert isinstance(walk(name, act), store.Unknown), name
        assert walk("collection_part", lambda: s.collection_part(b, "beta-endpoint.example", "a9" * 16, 2, PART,
                                                                 fx.at(59, 59), COLLECT_SAID)) is None
        assert walk("collections_due", lambda: s.collections_due(b, fx.at(59, 59), COLLECT_SAID)) == 0
        assert walk("collections", lambda: s.collections(b, 2)) == []
        assert walk("collections_counted", lambda: s.collections_counted(b, [1, 2])) == {1: [], 2: []}
        assert walk("collected", lambda: s.collected(b, 2, 1)) == []
        # ADR-0022 decision 19: the first's single sign-on, named under the second, is not held; the second's own
        t = fx.at(59, 59)
        assert walk("sso", lambda: s.sso(b)) is None and walk("sso_lead", lambda: s.sso_lead(b)) is None
        assert isinstance(walk("sso_set", lambda: s.sso_set(b, dict(SSO_SETTING, secret=None), t, ("b", "x"))),
                          store.StoreError) and s.sso(b) is None
        assert walk("sso_checked", lambda: s.sso_checked(b, t, "beta differs")) is False
        assert walk("sso_private", lambda: s.sso_private(b)) is False
        assert walk("sso_private_set", lambda: s.sso_private_set(b, False, t, ("op@provider", "beta private"))) is None
        assert walk("account_way", lambda: s.account_way(b, "alpha-person"))["way"] == "local"
        assert walk("account_ways", lambda: s.account_ways(b, ["alpha-person", who])) == {}
        assert walk("account_add_provider", lambda: s.account_add_provider(
            b, "beta-person", "analyst", "beta-person@sign-in.example", fx.KDF, fx.SALT, fx.SECRET, t,
            ("b", "beta act"))) is None
        for name, act in (("account_way_set", lambda: s.account_way_set(b, "alpha-person", "break-glass", t, ("b", "x"))),
                          ("account_role_set", lambda: s.account_role_set(b, "alpha-person", "auditor", t, ("b", "x")))):
            assert isinstance(walk(name, act), store.Unknown), name
        assert walk("account_by_subject", lambda: s.account_by_subject(b, alpha_issuer, "alpha-sub-0001")) is None
        assert walk("account_by_provider_name", lambda: s.account_by_provider_name(
            b, "alpha-person@sign-in.example")) is None
        assert isinstance(walk("account_bind", lambda: s.account_bind(b, "alpha-person", alpha_issuer, "alpha-sub-0001",
                                                                      t, ("b", "x"))), store.StoreError)
        assert walk("sessions_end", lambda: s.sessions_end(b, who)) == 0
        assert walk("sso_pending_add", lambda: s.sso_pending_add(b, "b3" * 32, "sign-in", "b4" * 32, "b5" * 32,
                                                                 t)) is None
        assert walk("sso_pending_take", lambda: s.sso_pending_take(b, "a3" * 32, t)) is None
        assert walk("sso_swept", lambda: s.sso_swept(b, t)) == 0
        assert isinstance(walk("sso_fresh_add", lambda: s.sso_fresh_add(b, digest, "accounts", t, ("b", "x"))),
                          store.Unknown)
        assert walk("sso_fresh_spend", lambda: s.sso_fresh_spend(b, digest, "accounts", t)) is False
        assert walk("account_break_glass", lambda: s.account_break_glass(b, who)) is False
        assert isinstance(walk("account_unbind", lambda: s.account_unbind(b, "alpha-person", t, ("b", "x"))),
                          store.Unknown)
        assert walk("sso_check_failed", lambda: s.sso_check_failed(b, t, "beta failed", "beta alarm")) == 0
        for name, act in (   # ADR-0024: the first's account, named under the second, is not held; nothing written
                ("account_role_set", lambda: s.account_role_set(b, who, "auditor", t, (
                    "b", lambda before, ended: "x"), by_hand=True)),
                ("account_password_set", lambda: s.account_password_set(b, who, fx.KDF, fx.SALT, fx.SECRET, digest, t,
                                                                        ("b", lambda ended: "x"))),
                ("account_remove", lambda: s.account_remove(b, who, t, ("b", lambda said: "x")))):
            assert isinstance(walk(name, act), store.Unknown), name
        assert walk("sso_off", lambda: s.sso_off(b, t, ("server", "beta off"), "beta off")) is False
        walk("chain_heads", lambda: s.chain_heads(b))   # ADR-0023 (P10.3): the export's and the key's command's
        walk("sealed_fields", lambda: s.sealed_fields(b))
        assert isinstance(walk("sealed_put", lambda: s.sealed_put(b, [{
            "table": "accounts", "key": store.name_key(who), "field": "factor_key", "old": fx.SEALED_KEY,
            "new": fx.SEALED_OTHER}], t, ("b", "x"))), store.StoreError)
        assert s.sso_pending_take(first, "a3" * 32, t)["state"] == "a4" * 32   # the first's own, untouched
        assert s.sso_fresh_spend(first, digest, "accounts", t) is True
        assert walked == set(WALK)
        assert mine(first) == before
