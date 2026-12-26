"""ADR-0028 decisions 4 and 5 (P14.1): a step of the store's move, or of the split, that the database fails is
said with the database's own words beside the kind of the failure - on the terminal alone, never in a record, a
journal or the error's own words, and never with the statement or what it was given; and a step that failed at
any statement that writes is taken up by the next run, which leaves what a step that never failed leaves. The
failure is the database's own, made at the statement wanted by giving it, in that statement's place, one that
names a table that is not there. On SQLite and on each database RAQIB2_TEST_DATABASES names.
Amendment A-4 (P14.2): the split writes its mark first, so that a split failed at any statement that writes is
removed by its mark at the next run and begins again; what holds no mark is still not touched."""

import logging
import os
import shutil

import pytest

import server_fixtures as fx
from raqib2 import cli
from raqib2.server import copy, removal, store, web
from test_investigation import organisation
from test_stores_p102 import tenant_of
from test_stores_p103 import keys, said  # noqa: F401

NOT_THERE = "raqib2_no_such_table_of_a_test"
WRITES = ("CREATE", "INSERT", "UPDATE", "DELETE", "ALTER", "DROP")
TAKEN = ("the database did not take the write now (OperationalError): another wrote at the same moment, or it was "
         "busy; nothing of it was written - ask again")   # a write's own words of that kind, as before
NEVER = ("INSERT INTO", "VALUES", "[SQL", "parameters", "sqlalche.me")   # the statement, what it was given, a link


@pytest.fixture(params=fx.PARAMS, ids=fx.IDS)
def url(request, tmp_path):
    yield from fx.database(request.param, tmp_path)


class Failing:
    """Every engine the store makes, its statements that write counted from arm() on: the one of the number
    given - of those that hold the text of `holds` - is given to the database as a statement it fails; no other
    is. where: a part of the engine's URL (None: any). drops False: a table dropped is not counted (what a run
    removes of the one before it). said: each statement counted, its first three words."""

    def __init__(self, monkeypatch):
        self.arm()
        real = store.create_engine

        def making(*args, **kwargs):
            engine = real(*args, **kwargs)

            def before(_conn, _cursor, statement, parameters, _context, executemany):
                if statement.lstrip().upper().startswith(WRITES) and self.holds in statement and (
                        self.where is None or self.where in str(engine.url)) and (
                        self.drops or not statement.lstrip().upper().startswith("DROP")):
                    self.count += 1
                    self.said.append(" ".join(statement.split()[:3]))
                    if self.count == self.at:
                        self.failed = statement
                        return "INSERT INTO %s VALUES (1)" % NOT_THERE, [()] if executemany else ()
                return statement, parameters
            store.sa_event.listen(engine, "before_cursor_execute", before, retval=True)
            return engine
        monkeypatch.setattr(store, "create_engine", making)

    def arm(self, at=None, where=None, holds="", drops=True):
        self.at, self.where, self.holds, self.count, self.failed = at, where, holds, 0, None
        self.drops, self.said = drops, []


@pytest.fixture
def failing(monkeypatch):
    return Failing(monkeypatch)


def words_of(url_):
    """What the database of the URL's kind says of a statement that names a table that is not there."""
    if store.kind(url_) == "sqlite":
        return ('the database failed (OperationalError); the database\'s own words: "no such table: %s '
                '(SQLITE_ERROR)"' % NOT_THERE)
    return ('the database failed (ProgrammingError); the database\'s own words: "relation "%s" does not exist '
            '(42P01)"' % NOT_THERE)


def held(url_):
    """Every table of the store with its columns, its keys and its indexes, and every row it holds."""
    engine = store._engine(url_)
    try:
        look = store.inspect(engine)
        shape, rows = {}, {}
        with engine.connect() as c:
            for name in sorted(n for n in look.get_table_names() if n.startswith("raqib2_")):
                shape[name] = ([(x["name"], str(x["type"]), x["nullable"]) for x in look.get_columns(name)],
                               look.get_pk_constraint(name)["constrained_columns"],
                               sorted((i["name"], tuple(i["column_names"]), bool(i["unique"]))
                                      for i in look.get_indexes(name)))
                table = store.metadata.tables.get(name)
                if table is None:
                    table = store.directory_metadata.tables[name]
                if name != store.SCHEMA.name:
                    rows[name] = sorted(repr(tuple(r)) for r in c.execute(store.select(table)))
        return shape, rows
    finally:
        engine.dispose()


def filled(url_, tmp_path, output=True):
    """A store held before the split, with lines to be read by step 6 and an output to be given its form by step
    9 (its token is a sealed field, for which the split asks the keys: none where a split is the test's)."""
    with fx.single(url_) as s:
        s.tenant_add(store.new_tenant_id(), "Alpha organisation", web.now(), code=store.digest_of("made-up"))
        tenant = s.tenant_named("Alpha organisation")
        organisation(s, tmp_path, "alpha", tenant=tenant)
        if output:
            s.output_set(tenant, fx.output_settings(), fx.at(50), ("alpha-admin", "alpha act output"))
    return tenant


# --- decision 5: each step, failed at each statement that writes, and run again -------------------------------

# F-1: of each step, on SQLite, at how many of its statements at least a failure leaves something made; and at
# how many of those a table without its own indexes. Together more than 20, and 5 at least, as one test held of
# all (tests/test_store_making_p143.py holds the sums)
LEFT = {12: (9, 3), 11: (10, 4), 10: (2, 0), 9: (2, 0), 8: (7, 0), 7: (6, 2), 6: (9, 2), 5: (1, 0), 4: (1, 0),
        3: (6, 2), 2: (2, 0), 1: (3, 1)}


@pytest.mark.parametrize("step", tuple(sorted(store.STEPS, reverse=True)))
def test_each_step_failed_at_any_statement_that_writes_is_taken_up_whole_by_the_next_run(
        url, tmp_path, monkeypatch, failing, step):
    """Each step (F-1: in a test of its own): the step run to its end leaves what a run again must leave. Then,
    for each statement of it that writes, the step fails there: the store keeps the form before and every row it
    held; what the failure left is taken up by the next run, whose store has the same tables, columns, keys,
    indexes and rows as the step's that never failed. On SQLite what a failed step made is left; on a database
    server nothing is."""
    filled(url, tmp_path)
    sqlite, left_somewhere, between = store.kind(url) == "sqlite", 0, 0
    fx.older(url, step)   # every later step's own taken away first
    monkeypatch.setattr(store, "VERSION", step + 1)   # this step alone
    fx.older(url, step)
    shape_before, rows_before = held(url)
    failing.arm()
    assert fx.moved(url)[0][:2] == (step, step + 1)
    statements, (shape, rows) = failing.count, held(url)
    assert statements >= 2 and set(shape_before) <= set(shape), step
    for at in range(1, statements + 1):
        fx.older(url, step)
        assert held(url) == (shape_before, rows_before), (step, at)
        failing.arm(at)
        with pytest.raises(store.StoreError) as refused:
            store.move(url, lambda *a: None)
        assert failing.failed is not None and store.told(refused.value) == words_of(url), (step, at)
        assert store.form_of(url) == step
        failing.arm()
        shape_left, rows_left = held(url)
        assert {n: rows_left[n] for n in rows_before} == rows_before, (step, at, failing.failed)
        if sqlite:
            left_somewhere += shape_left != shape_before
            between += any(shape_left[n][2] != shape[n][2] for n in shape_left if n not in shape_before)
        else:
            assert shape_left == shape_before, (step, at)
        assert fx.moved(url)[0][:2] == (step, step + 1)
        assert held(url) == (shape, rows), (step, at)
    # a table left without its own indexes among them
    assert not sqlite or (left_somewhere >= LEFT[step][0] and between >= LEFT[step][1]), (
        left_somewhere, between)


def test_the_directory_s_step_failed_at_any_statement_is_taken_up_by_the_next_run(url, capsys, failing):
    """The directory's own step (ADR-0023 A-9), by the command: the failure said with the database's words, no
    customer's store moved; run again, the directory is of this number's form and holds its table."""
    with store.open(url) as s:
        tenant_of(s, "Alpha organisation")
    shape, _rows = held(url)

    def back():
        engine = store._engine(url)
        try:
            with engine.begin() as c:
                store.CUSTOMER_KEYS.drop(c, checkfirst=True)
                c.execute(store.update(store.DIRECTORY).values(version=1))
        finally:
            engine.dispose()
    for at in (1, 2):
        back()
        capsys.readouterr()
        failing.arm(at)
        assert cli.main(["server", "upgrade-store", "--db", url, cli.UNDONE]) == 1
        err = capsys.readouterr().err
        assert "the directory: FAILED: %s; no customer's store was moved" % words_of(url) in err, err
        failing.arm()
        assert store.held_form(url) == ("directory", 1)
        assert cli.main(["server", "upgrade-store", "--db", url, cli.UNDONE]) == 0
        assert store.held_form(url) == ("directory", store.DIRECTORY_VERSION) and held(url)[0] == shape


# --- decision 4: the database's own words, on the terminal alone ----------------------------------------------

def test_a_step_the_database_fails_is_said_with_its_own_words_and_run_again_it_ends(url, tmp_path, capsys, failing):
    """The command says the kind of the failure, as before, and beside it what the database said; never the
    statement or what it was given. The steps before are kept, and the command run again ends."""
    filled(url, tmp_path)
    fx.older(url, 8)
    failing.arm(3)
    assert cli.main(["server", "upgrade-store", "--db", url, cli.UNDONE]) == 1
    err = capsys.readouterr().err
    assert "raqib2 server upgrade-store: FAILED: %s; the steps said above were made" % words_of(url) in err, err
    assert "the store is of the form 8 now" in err and not any(word in err for word in NEVER), err
    failing.arm()
    assert cli.main(["server", "upgrade-store", "--db", url, cli.UNDONE]) == 0
    out = capsys.readouterr()
    assert "the form 8 to 9" in out.out and out.err == "" and "own words" not in out.out
    assert store.form_of(url) == store.VERSION


def test_a_store_another_holds_is_said_to_be_locked(tmp_path, capsys, monkeypatch):
    """SQLite, whose file another connection holds: the words name the cause, where the kind alone did not."""
    at = fx.sqlite_url(tmp_path)
    filled(at, tmp_path)
    fx.older(at, 8)
    monkeypatch.setitem(store.CONNECT, "sqlite", {"timeout": 0})   # the driver's own wait, not the test's subject
    engine = store._engine(at)
    try:
        with engine.connect() as other:
            other.exec_driver_sql("BEGIN IMMEDIATE")   # it is read as before; nothing else writes
            assert cli.main(["server", "upgrade-store", "--db", at, cli.UNDONE]) == 1
    finally:
        engine.dispose()
    err = capsys.readouterr().err
    assert 'FAILED: the database failed (OperationalError); the database\'s own words: "database is locked ' \
           '(SQLITE_BUSY)"' in err, err
    assert cli.main(["server", "upgrade-store", "--db", at, cli.UNDONE]) == 0


def test_the_database_s_words_are_in_no_record_no_journal_and_not_in_the_error_s_own(
        url, keys, capsys, caplog, failing):  # noqa: F811
    """A detached customer's store moved when named writes its lines in the installation's record: the failure's
    line says that it failed, and none of the database's words; nor does the journal, nor the error itself where
    it is kept as words (str)."""
    caplog.set_level(logging.DEBUG)
    with store.open(url) as s:
        a = tenant_of(s, "Alpha organisation")
        tenant_of(s, "Beta organisation")
        own = fx.store_url(s, a)
    assert removal.detach(url, "alpha-organisation", said(), keys=keys) == removal.DONE
    fx.older(own, store.VERSION - 1)
    failing.arm(1, where=str(store._url(own)))
    assert cli.main(["server", "upgrade-store", "--db", url, "--detached", "alpha-organisation",
                     cli.UNDONE]) == cli.PARTLY   # the other customer's store is of this form, and served
    err = capsys.readouterr().err
    assert "alpha-organisation: FAILED: %s" % words_of(url) in err, err
    failing.arm()
    lines, _held = store.directory_record(url, 50)
    text = "\n".join(str(line) for line in lines)
    assert "the move forward of its detached store failed" in text
    assert NOT_THERE not in text and "own words" not in text and NOT_THERE not in caplog.text
    failing.arm(1, where=str(store._url(own)))
    with pytest.raises(store.StoreError) as refused:
        store.move(own, lambda *a: None)
    assert NOT_THERE not in str(refused.value) and NOT_THERE not in repr(refused.value)
    assert NOT_THERE in refused.value.database_words


class Diag:
    message_primary = "duplicate key value violates unique constraint"
    message_detail = "Key (name)=(a customer's own value) already exists."


class Said(Exception):
    """A driver's own failure, its message as given: SQLite's, by its module (B-5: whose words are said)."""
    __module__ = "sqlite3"


class ServerSaid(Exception):
    __module__ = "psycopg.errors"
    diag, sqlstate = Diag(), "23505"

    def __str__(self):
        return "%s\nDETAIL:  %s" % (Diag.message_primary, Diag.message_detail)


@pytest.mark.parametrize("orig,words", [
    (Said("disk I/O error"), "disk I/O error"),
    (ServerSaid(), "duplicate key value violates unique constraint (23505)"),   # never its detail: a row's values
    (Said("two\nlines\x1b[31m and\ta tab"), "two lines [31m and a tab"),   # one printable line
    (Said("x" * 5000), "x" * store.DATABASE_WORDS_MOST),
    (Said(""), None)], ids=["plain", "a server's detail", "control characters", "long", "none"])
def test_the_words_are_the_driver_s_message_in_one_bounded_line_and_never_what_was_given(orig, words):
    def work():
        raise store.OperationalError("INSERT INTO t VALUES (?)", ("a customer's own value",), orig)
    with pytest.raises(store.StoreError) as refused:
        store._guard(work)
    assert refused.value.database_words == words and str(refused.value) == "the database failed (OperationalError)"
    assert "a customer's own value" not in store.told(refused.value) and "INSERT" not in store.told(refused.value)
    assert (store.told(refused.value) == str(refused.value)) is (words is None)


def test_a_failure_that_is_not_the_database_s_is_told_in_the_error_s_words_alone():
    def work():
        raise store.SQLAlchemyError("the library's own fault, of a value given")
    with pytest.raises(store.StoreError) as refused:
        store._guard(work)
    assert store.told(refused.value) == str(refused.value) == "the database failed (SQLAlchemyError)"
    assert store.told(store.StoreError("no step moves it")) == "no step moves it"


# --- decision 4: the split's steps ----------------------------------------------------------------------------

def splitting(url_, failing_, places):
    """split(at, holds): the split of the store at url_, a statement of it failed as arm() says; (its ending,
    what it said)."""
    def split(at=None, holds="", drops=True):
        lines = []
        failing_.arm(at, holds=holds, drops=drops)
        return copy.split(url_, lines.append, True, places=places), lines
    return split


def split_places(url_):
    if store.kind(url_) == "sqlite":
        return {}
    return {name: store.TESTS_MADE(None, name) for name in ("directory", "alpha-organisation")}


def test_a_step_of_the_split_the_database_fails_is_said_with_its_own_words_and_run_again_it_ends(url, tmp_path,
                                                                                                failing):
    """While the rows are put, and at its last write (its finish): the words of the database beside the kind,
    the old store untouched, and the split run again agrees."""
    tenant = filled(url, tmp_path, output=False)
    places = split_places(url)
    split = splitting(url, failing, places)
    with store.open_single(url) as s:
        before = fx.everything(s, tenant)
    got, lines = split(1, "INSERT INTO raqib2_events ")
    assert got == copy.REFUSED and failing.failed is not None, lines
    assert lines[-1].startswith("FAILED: %s; the old store is untouched, and what was made stays marked" % (
        words_of(url).replace("the database failed (OperationalError)", TAKEN))), lines[-1]
    assert not any(word in lines[-1] for word in NEVER), lines[-1]
    with store.open_single(url) as s:
        assert fx.everything(s, tenant) == before
    got, lines = split()
    assert got == copy.AGREE and not any("own words" in line for line in lines), lines
    engine = store._engine(places.get("directory", url))   # its finish: the directory marked again as agreed
    try:
        with engine.begin() as c:
            c.execute(store.update(store.DIRECTORY).values(mark=store.SPLIT_DONE))
    finally:
        engine.dispose()
    got, lines = split(1, "UPDATE raqib2_directory ")
    assert got == copy.UNFINISHED and failing.failed is not None, lines
    assert "its finish did not end (%s)" % words_of(url) in lines[-1], lines
    got, lines = split()
    assert got == copy.AGREE, lines


def test_a_split_failed_at_its_first_write_says_the_database_s_words_and_the_old_store_is_untouched(
        url, tmp_path, failing):
    tenant = filled(url, tmp_path, output=False)
    with store.open_single(url) as s:
        before = fx.everything(s, tenant)
    got, lines = splitting(url, failing, split_places(url))(1)
    assert got == copy.REFUSED and failing.failed.lstrip().startswith("CREATE TABLE"), lines
    assert lines[-1] == "REFUSED: %s; the old store is untouched" % words_of(url), lines
    with store.open_single(url) as s:
        assert fx.everything(s, tenant) == before


def split_stores(url_, places, tenant):
    """Where the split of the store at url_ makes its directory, and its one customer's store."""
    if places:
        return places["directory"], places["alpha-organisation"]
    path = store._url(url_).database
    return ("sqlite:///" + path + copy.SPLIT_NEW,
            "sqlite:///" + os.path.join(store.stores_folder(path), tenant, store.STORE_FILE))


@pytest.mark.parametrize("part", fx.PARTS, ids=fx.PART_IDS)
def test_a_split_failed_at_each_statement_that_writes_begins_again_at_the_next_run_and_ends(
        url, tmp_path, failing, part):
    """Amendment A-4 (P14.1's q-6). A split that never fails says how many statements write. Then the split is
    run again and again, each run failed at the statement after the one before: it reaches that statement only
    where what the last run left was taken away and the split began again - before the mark was written first,
    SQLite's was refused from the first failure on, until a person removed the file. Until it agrees the old
    store is untouched; the last run ends it, and what it made is what the split that never failed made. F-1:
    each part begins with what the run failed at the statement before its first leaves."""
    sqlite, clean = store.kind(url) == "sqlite", tmp_path / "clean"
    tenant = filled(url, tmp_path, output=False)
    with store.open_single(url) as s:
        before = fx.everything(s, tenant)
    clean.mkdir()
    if sqlite:
        path = store._url(url).database
        shutil.copy(path, str(clean / "store.db"))
        with open(path, "rb") as handle:
            old_bytes = handle.read()
    other, places = split_places(url), split_places(url)
    never = fx.sqlite_url(clean) if sqlite else url
    got, lines = splitting(never, failing, other)(drops=False)
    assert got == copy.AGREE, lines
    ended = split_stores(never, other, tenant)
    wanted, shapes = failing.said, [held(u)[0] for u in ((never, ended[1]) if sqlite else ended)]
    agreed = len(wanted) - 2   # the directory's mark changed (split_agreed); then its finish, tested above
    assert wanted[-3:] == ["UPDATE raqib2_%s SET" % name for name in ("directory", "schema", "directory")]
    assert wanted[:3] == ["CREATE TABLE raqib2_directory", "INSERT INTO raqib2_directory",
                          "CREATE TABLE raqib2_operators"] and agreed > 90
    form = wanted.index("CREATE TABLE raqib2_schema")   # a customer's store: its mark first too
    assert wanted[form + 1] == "INSERT INTO raqib2_schema" and wanted[form + 2].startswith("CREATE TABLE ")
    split = splitting(url, failing, places)
    directory, own = split_stores(url, places, tenant)
    mine = fx.share(agreed, part)
    if mine[0] > 1:
        assert split(mine[0] - 1, drops=False)[0] == copy.REFUSED and failing.said == wanted[:mine[0] - 1]
    for at in mine:
        got, lines = split(at, drops=False)
        assert got == copy.REFUSED and failing.failed is not None, (at, wanted[at - 1], lines)
        assert failing.said == wanted[:at], at   # it began again, and came as far as this statement
        assert "own words" in lines[-1] and "the old store is untouched" in lines[-1], (at, lines)
        assert any("by its own mark, is removed" in line for line in lines) is (at > 3), (at, lines)
        if at in (1, 2) and sqlite:   # nothing was written: no file of no mark is left
            assert not os.path.lexists(store._url(directory).database)
        if at == 3:   # the mark alone, in the one table that carries it
            assert fx.held_tables(directory) == [store.DIRECTORY.name]
            assert store.directory_mark(directory) == store.SPLIT_MARK
        if at == form + 3:
            assert fx.held_tables(own) == [store.SCHEMA.name] and store.split_leftover(own) == "store"
        if sqlite:
            with open(path, "rb") as handle:
                assert handle.read() == old_bytes, at
    if not sqlite:
        with store.open_single(url) as s:
            assert fx.everything(s, tenant) == before
    got, lines = split()
    assert got == copy.AGREE and any("by its own mark, is removed" in line for line in lines), lines
    made = url if sqlite else directory
    assert [held(u)[0] for u in (made, own)] == shapes
    with store.open(made) as s:
        assert fx.everything(s, tenant) == before and s.not_served() == {}


@pytest.mark.parametrize("what", ["another's table", "a directory with no mark"])
@pytest.mark.parametrize("where", ["directory", "store"])
def test_a_file_that_holds_no_mark_is_still_not_touched_by_the_split(tmp_path, what, where):
    """Amendment A-4: at the places the split takes on SQLite, a file it did not mark is refused in words, run
    after run, and left byte for byte as it was. (Amendment B-4: a file of no byte is one not yet made, and is
    taken up: tests/test_store_making_p143.py.)"""
    at = fx.sqlite_url(tmp_path)
    tenant = filled(at, tmp_path, output=False)
    file_ = store._url(split_stores(at, {}, tenant)[where == "store"]).database
    os.makedirs(os.path.dirname(file_), exist_ok=True)
    if what == "a directory with no mark":
        store.make("sqlite:///" + file_).close()
    else:
        engine = store._engine("sqlite:///" + file_)
        with engine.begin() as c:
            c.exec_driver_sql("CREATE TABLE another_s (a INTEGER)")
        engine.dispose()
    with open(file_, "rb") as handle:
        there = handle.read()
    for _run in (1, 2):
        lines = []
        assert copy.split(at, lines.append, True) == copy.REFUSED
        assert any(word in lines[-1] for word in ("is there and is no split's: not touched",
                                                  "holds what no split marked: it is not touched",
                                                  "a store is there already for that id; nothing was written",
                                                  "the database holds another's tables, and no store")), lines
        with open(file_, "rb") as handle:
            assert handle.read() == there
        assert store.held_form(at)[0] == "single"


def test_a_first_read_of_the_split_that_fails_is_refused_in_words_and_never_a_trace(url, tmp_path, monkeypatch):
    filled(url, tmp_path, output=False)

    def work():
        raise store.OperationalError("SELECT 1", (), Said("disk I/O error"))
    monkeypatch.setattr(store.Store, "provider_tenants", lambda self: store._guard(work))
    places = {"directory": "postgresql+psycopg:///none?host=db.example"} if store.kind(url) != "sqlite" else {}
    monkeypatch.setattr(copy, "_split_finished", lambda *a: None)
    lines = []
    assert copy.split(url, lines.append, True, places=places) == copy.REFUSED
    assert lines == ["REFUSED: the store held before could not be read: the database failed (OperationalError); "
                     "the database's own words: \"disk I/O error\"; nothing was changed"]
