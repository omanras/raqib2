"""ADR-0028 Amendment B-4 (P14.3): the adding of a customer and the first making of an installation write
their mark first, so that one the database failed at any statement that writes is finished, or removed by its
mark and begun again, at the next run (ADR-0023 A-7). A file of no byte at a place the same act makes is not
yet made - never a link, never a file that holds a byte - and a refusal of a file names it. B-5 and B-6: whose
words are said. The failures are the database's own, as tests/test_store_move_p141.py makes them. On SQLite
and on each database RAQIB2_TEST_DATABASES names; a process truly killed in the middle of a write is not made
here."""

import os

import pytest

import server_fixtures as fx
import test_store_move_p141
from raqib2 import cli
from raqib2.server import copy, store, web, words
from test_server_provider import MADE, act, client, first_run, provider_installation
from test_server_web import clock  # noqa: F401
from test_store_move_p141 import Failing, failing, filled, held, split_stores  # noqa: F401
from test_stores_p102 import tenant_of

AT, ENDS = fx.at(0), fx.at(0, 59)
MARK = ["CREATE TABLE raqib2_schema", "INSERT INTO raqib2_schema"]   # a customer's store's first two writes
DIRECTORY_MARK = ["CREATE TABLE raqib2_directory", "INSERT INTO raqib2_directory"]   # an installation's


@pytest.fixture(params=fx.PARAMS, ids=fx.IDS)
def url(request, tmp_path):
    yield from fx.database(request.param, tmp_path)


@pytest.fixture(autouse=True)
def left_long_ago(monkeypatch):
    """ADR-0028 C-6: each run again here comes past the two minutes in which the one before may still be
    running (what comes sooner is refused: tests/test_store_making_p144.py)."""
    monkeypatch.setattr(store, "MAKING_SECONDS", 0)


def own_file(url_, tenant):
    """The SQLite file of a customer's store, and its place as the directory keeps it."""
    folder = store.stores_folder(store._url(url_).database)
    return (os.path.join(folder, tenant, store.STORE_FILE),
            "%s/%s/%s" % (os.path.basename(folder), tenant, store.STORE_FILE))


def same_places(url_):
    """made() of an installation's customers: none on SQLite; else one database for each suffix, given again
    to an adding run again, as a stores' file names it."""
    places = {}

    def made(tenant, suffix):
        if suffix not in places:
            places[suffix] = store.TESTS_MADE(tenant, suffix)
        return places[suffix]
    return None if store.kind(url_) == "sqlite" else made


# --- the adding of a customer ---------------------------------------------------------------------------------

@pytest.mark.parametrize("part", fx.PARTS, ids=fx.PART_IDS)
def test_an_adding_failed_at_each_statement_that_writes_ends_when_it_is_run_again(
        url, failing, part):  # noqa: F811
    """P14.2's q-1: from most of these statements an adding failed on SQLite left a store that every next run
    refused, until a person removed its file. Now, for each: the adding fails there and the customer is not
    served; the next adding under the same name ends, its store of the shape one that never failed has,
    served, and opened by the code of the adding that ended and by no other. No other customer is touched, and
    no store is left that the directory does not name."""
    sqlite, places = store.kind(url) == "sqlite", same_places(url)
    with store.open(url, made=places) as s:
        beta = tenant_of(s, "Beta organisation")
        s.record_add(beta, "beta-admin", "beta act", AT)
        before = fx.everything(s, beta)
        clean = store.new_tenant_id()
        if not sqlite:
            places(None, "clean-organisation")
        failing.arm()
        s.customer_add(clean, "Clean organisation", None, AT, store.digest_of("clean"), ENDS)
        wanted, shape = list(failing.said), held(fx.store_url(s, clean))[0]
        first = wanted.index(MARK[0])   # after it the directory's row; its mark is the first thing in the store
        assert wanted[first:first + 2] == MARK and wanted[first + 2] == "CREATE TABLE raqib2_tenants"
        assert len(wanted) > 70 and wanted[-3:] == [
            "UPDATE raqib2_schema SET", "UPDATE raqib2_directory SET", "UPDATE raqib2_customers SET"]
        finished, mine = 0, fx.share(len(wanted), part)   # F-1: this part's own; each has a name of its own
        for at in mine:
            name, one, two = "Organisation %d" % at, store.new_tenant_id(), store.new_tenant_id()
            if not sqlite:   # its database made beforehand, as at the machine
                places(None, "organisation-%d" % at)
            failing.arm(at)
            with pytest.raises(store.StoreError, match="the database (failed|did not take)"):
                s.customer_add(one, name, None, AT, store.digest_of("one"), ENDS)
            assert failing.failed is not None and failing.said == wanted[:at], at
            row = s._directory.customer_named(name)
            assert row is None if at <= first else row["state"] == store.BEING_MADE, at
            if sqlite and first < at <= first + 2:   # the mark's own write: no file is left
                assert not os.path.lexists(own_file(url, one)[0])
            if at == first + 3:   # the mark alone, in the one table that carries it
                assert fx.held_tables(s.where(row)) == [store.SCHEMA.name]
            failing.arm()
            ids = []
            suffix = s.customer_add(two, name, None, AT, store.digest_of("two"), ENDS, ids=ids)
            tenant = s.tenant_named(name)
            assert suffix == "organisation-%d" % at and ids == [tenant] and tenant in (one, two), at
            finished += tenant == one
            assert s._directory.customer_row(tenant)["state"] == store.SERVING
            assert s.tenant(tenant)["name"] == name and s.accounts(tenant) == []
            assert held(fx.store_url(s, tenant))[0] == shape, at
            assert s.first_run_open(store.digest_of("two"), AT, tenant=tenant), at
            assert not s.first_run_open(store.digest_of("one"), AT, tenant=tenant), at
        # its store was whole already: finished, under the id it had - the last three of them all
        assert finished == len([at for at in mine if at > len(wanted) - 3])
        assert fx.everything(s, beta) == before and s.not_served() == {}
        assert len(s.provider_tenants()) == 2 + len(mine)
    assert store.stores_unnamed(url) == []


def test_an_adding_run_again_and_failed_in_its_removing_ends_at_the_run_after(url, failing):  # noqa: F811
    """The next run fails too, at a statement by which it takes the one before away: the run after it ends."""
    sqlite = store.kind(url) == "sqlite"
    with store.open(url, made=same_places(url)) as s:
        for n, holds in enumerate(("UPDATE raqib2_directory", "DELETE FROM raqib2_first_run",
                                   "INSERT INTO raqib2_first_run", "DELETE FROM raqib2_customers")
                                  + (() if sqlite else ("DROP TABLE raqib2_schema",))):
            name = "Organisation %d" % n
            add = lambda code: s.customer_add(store.new_tenant_id(), name, None, AT, store.digest_of(code),
                                              ENDS)
            for at, word in ((1, "CREATE TABLE raqib2_events"), (1, holds)):
                failing.arm(at, holds=word)
                with pytest.raises(store.StoreError):
                    add("one")
                assert failing.failed is not None, (word, holds)
            failing.arm()
            assert add("two") == "organisation-%d" % n
            assert s.first_run_open(store.digest_of("two"), AT, tenant=s.tenant_named(name))
        assert s.not_served() == {}


@pytest.mark.parametrize("holds", ["CREATE TABLE raqib2_schema", "INSERT INTO raqib2_schema",
                                   "CREATE INDEX raqib2_events_run", "INSERT INTO raqib2_tenants",
                                   "UPDATE raqib2_schema", "UPDATE raqib2_customers"])
def test_the_command_s_adding_run_again_ends_with_a_code_that_opens_its_first_run(
        url, capsys, failing, holds):  # noqa: F811
    """`raqib2 server customer-add`, each run a process's own opening: run again after it failed, it ends 0
    and the code it prints is of the customer it made - finished by it or made anew, not refused as a name
    held already."""
    assert cli.main(["server", "init", "--db", url, "--organisation", "Alpha organisation", "--provider"]) == 0
    capsys.readouterr()
    adding = ["server", "customer-add", "--db", url, "--organisation", "Beta organisation"]
    failing.arm(1, holds=holds)
    assert cli.main(adding) == 2 and failing.failed is not None
    got = capsys.readouterr()
    assert got.out == "" and "refused: the database " in got.err, got.err
    failing.arm()
    assert cli.main(adding) == 0
    out = capsys.readouterr().out.splitlines()
    tenant, code = out[-1].split(".", 1)
    with store.open(url) as s:
        assert s.tenant_named("Beta organisation") == tenant and s.not_served() == {}
        assert s.first_run_open(store.digest_of(code), web.now(), tenant=tenant)
        assert [r["what"] for r in s.record(tenant)] == [
            words.record_server_command(words.record_customer_made(words.SERVER_COMMAND))]
    assert cli.main(adding) == 2 and "that name is held already" in capsys.readouterr().err   # made once


@pytest.mark.parametrize("holds", ["CREATE TABLE raqib2_events", "UPDATE raqib2_customers"])
def test_the_master_page_s_adding_done_again_shows_a_code_that_makes_the_first_administrator(
        url, clock, capsys, failing, holds):  # noqa: F811
    p = provider_installation(url, clock, capsys)
    s, op, key = p["store"], p["op"], p["key"]
    try:
        failing.arm(1, holds=holds)
        refused = act(op, clock, "/provider", key, act="customer", name="Beta organisation", suffix="beta")
        assert refused.status_code == 400 and failing.failed is not None and not MADE.search(refused.text)
        failing.arm()
        added = act(op, clock, "/provider", key, act="customer", name="Beta organisation", suffix="beta")
        assert added.status_code == 200
        beta, code = s.tenant_signing("beta"), MADE.search(added.text).group(1)
        assert code.startswith(beta + ".") and [r["what"] for r in s.record(beta)] == [
            words.record_customer_made("op-one")]
        assert first_run(client(p["app"]), code, name="beta-admin").status_code == 200
        assert [a["name"] for a in s.accounts(beta)] == ["beta-admin"]
    finally:
        s.close()


# --- a file at the place of a customer's store ----------------------------------------------------------------

def put(what, path, tmp_path):
    """One thing put at path, which holds nothing: (what was put, read again by the function returned)."""
    if what == "a file of no byte":
        open(path, "wb").close()
    elif what == "a link to a file of no byte":
        open(str(tmp_path / "elsewhere"), "wb").close()
        os.symlink(str(tmp_path / "elsewhere"), path)
    elif what == "a link to nothing":
        os.symlink(str(tmp_path / "nothing"), path)
    elif what == "one byte":
        with open(path, "wb") as handle:
            handle.write(b"\0")
    else:
        engine = store._engine("sqlite:///" + path)
        with engine.begin() as c:
            c.exec_driver_sql("CREATE TABLE another_s (a INTEGER)")
            if what == "a database of no table":
                c.exec_driver_sql("DROP TABLE another_s")
        engine.dispose()

    def seen():
        if os.path.islink(path):
            return os.readlink(path), sorted(os.listdir(str(tmp_path)))
        with open(path, "rb") as handle:
            return handle.read()
    return seen


OTHERS = ["a link to a file of no byte", "a link to nothing", "one byte", "another's table",
          "a database of no table"]


@pytest.mark.parametrize("what", ["a file of no byte"] + OTHERS)
def test_an_adding_run_again_takes_up_a_file_of_no_byte_and_refuses_any_other_it_did_not_mark_naming_it(
        tmp_path, failing, what):  # noqa: F811
    """What a process stopped inside the mark's own write leaves, put there by hand: a file of no byte is not
    yet made, and the adding ends. A link, whatever it leads to, a file that holds a byte or another's tables:
    refused in words that name it, run after run, and left as it was."""
    at = fx.sqlite_url(tmp_path)
    with store.open(at) as s:
        failing.arm(1, holds="CREATE TABLE raqib2_schema")
        one = store.new_tenant_id()
        with pytest.raises(store.StoreError):
            s.customer_add(one, "Alpha organisation", None, AT, store.digest_of("one"), ENDS)
        failing.arm()
        path, place = own_file(at, one)
        assert not os.path.lexists(path)
        seen = put(what, path, tmp_path)
        there = seen()
        add = lambda: s.customer_add(store.new_tenant_id(), "Alpha organisation", None, AT,
                                     store.digest_of("two"), ENDS)
        if what == "a file of no byte":
            assert add() == "alpha-organisation" and s.not_served() == {}
            assert not os.path.lexists(os.path.dirname(path))
            return
        for _run in (1, 2):
            with pytest.raises(store.StoreError) as refused:
                add()
            assert place in str(refused.value), str(refused.value)
            assert seen() == there
            assert s._directory.customer_row(one)["state"] == store.BEING_MADE
        os.unlink(path)   # what the words say to whom reads them: that file, and no other
        assert add() == "alpha-organisation"


# --- the first making of an installation ----------------------------------------------------------------------

def shape_of(url_):
    """The tables of a store by their columns' names, their keys and the store's own indexes: the same on every
    database."""
    own = {index.name for data in (store.metadata, store.directory_metadata) for table in data.sorted_tables
           for index in table.indexes}
    return {name: ([column[0] for column in columns], key, [index for index in indexes if index[0] in own])
            for name, (columns, key, indexes) in held(url_)[0].items()}


INIT = ["server", "init", "--organisation", "Alpha organisation", "--provider", "--zone", "UTC"]


@pytest.mark.parametrize("part", fx.PARTS, ids=fx.PART_IDS)
def test_a_first_making_failed_at_each_statement_that_writes_begins_again_at_the_next_run_and_ends(
        url, tmp_path, capsys, failing, part):  # noqa: F811
    """The reviewer's SHOULD 5, and further: `raqib2 server init` failed while it made the directory's tables
    was refused at every next run, and failed after them it was said to be made already where the installer
    runs it, its code never printed. The whole of it is marked now, from its first statement to its last: run
    again and again, each run failed at the statement after the one before, it reaches that statement, having
    removed what the last run left; the installer's look says that no store is there yet, and no opening takes
    it. The last run ends it. F-1: each part begins with what the run failed at the statement before its first
    leaves, so that each statement is reached over the same leavings as in one row of runs."""
    clean, files = tmp_path / "clean", []
    clean.mkdir()
    if store.kind(url) != "sqlite":   # the organisation's own database, named again at each run
        given = tmp_path / "stores"
        given.write_text("alpha-organisation %s\n" % store.TESTS_MADE(None, "alpha-organisation"))
        os.chmod(str(given), 0o600)
        files = ["--stores-file", str(given)]
    never = fx.sqlite_url(clean)
    failing.arm()
    assert cli.main(INIT + ["--db", never]) == 0
    wanted = list(failing.said)
    assert wanted[:2] == DIRECTORY_MARK and wanted[-1] == "UPDATE raqib2_directory SET" and len(wanted) > 100
    with store.open(never) as s:
        shapes = [shape_of(u) for u in (never, fx.store_url(s, s.tenant_named("Alpha organisation")))]
    mine = fx.share(len(wanted), part)
    if mine[0] > 1:
        failing.arm(mine[0] - 1, drops=False)
        assert cli.main(INIT + files + ["--db", url]) == 2 and failing.said == wanted[:mine[0] - 1]
    capsys.readouterr()
    for at in mine:
        failing.arm(at, drops=False)
        again = ["--unless-made"] if at % 2 else []   # as the installer runs it
        assert cli.main(INIT + again + files + ["--db", url]) == 2 and failing.failed is not None, at
        assert failing.said == wanted[:at], at
        got = capsys.readouterr()
        assert got.out == "" and "raqib2 server init: refused: the database " in got.err, (at, got)
        failing.arm()
        if at % 10 == 3:
            assert cli.main(["server", "upgrade-store", "--check", "--db", url]) == cli.CHECK_NONE, at
            assert "no store: the database holds the making of an installation that did not end" in (
                capsys.readouterr().out)
            for opening in (store.open, store.open_source, store.open_acts):
                with pytest.raises(store.StoreError, match="marked as being made.*server init again"):
                    opening(url)
    assert cli.main(INIT + ["--unless-made"] + files + ["--db", url]) == 0
    out = capsys.readouterr().out.splitlines()
    tenant, code = out[-1].split(".", 1)
    with store.open(url) as s:
        assert s.provider_tenants() == [tenant] and s.tenant(tenant)["name"] == "Alpha organisation"
        assert s.first_run_open(store.digest_of(code), tenant=tenant) and s.provider() is not None
        assert [shape_of(u) for u in (url, fx.store_url(s, tenant))] == shapes
        assert s.not_served() == {} and s.installation_record_check() == [] and s.record_check(tenant) == []
    assert store.stores_unnamed(url) == [] and store.directory_mark(url) is None
    with pytest.raises(store.StoreError, match="the target is not empty: "):   # whole: made once
        store.make(url)
    assert cli.main(INIT + ["--unless-made", "--db", url]) == 0
    assert "the store is made already; nothing is made" in capsys.readouterr().out


def test_the_parts_of_a_test_that_fails_every_statement_are_together_every_statement_and_share_none():
    """F-1: whatever their count, and no part more than one statement longer than another; and each such test
    is run in every part. The move's is shared by its steps, and every step has its line."""
    for count in range(400):
        parts = [list(fx.share(count, part)) for part in fx.PARTS]
        assert [at for one in parts for at in one] == list(range(1, count + 1)), count
        assert max(map(len, parts)) - min(map(len, parts)) <= 1, count
    assert len(fx.PARTS) == len(set(fx.PART_IDS)) == 8
    move = test_store_move_p141
    for test, name, given in (
            (test_an_adding_failed_at_each_statement_that_writes_ends_when_it_is_run_again, "part", fx.PARTS),
            (test_a_first_making_failed_at_each_statement_that_writes_begins_again_at_the_next_run_and_ends,
             "part", fx.PARTS),
            (move.test_a_split_failed_at_each_statement_that_writes_begins_again_at_the_next_run_and_ends,
             "part", fx.PARTS),
            (move.test_each_step_failed_at_any_statement_that_writes_is_taken_up_whole_by_the_next_run,
             "step", tuple(sorted(store.STEPS, reverse=True)))):
        assert [mark.args for mark in test.pytestmark if mark.name == "parametrize"] == [(name, given)], test
    assert set(move.LEFT) == set(store.STEPS)
    assert sum(some for some, _between in move.LEFT.values()) > 20   # as was held of all the steps together
    assert sum(between for _some, between in move.LEFT.values()) >= 5


def test_a_making_that_did_not_end_is_removed_by_its_own_mark_and_its_customer_s_store_judged_first(
        tmp_path, capsys, failing):  # noqa: F811
    """What lies at the place of the customer it names, and is not its making's: the making is refused, naming
    that file, with the directory left - so that the names in it are not lost - and ends once the file is
    taken away."""
    at = fx.sqlite_url(tmp_path)
    failing.arm(1, holds="CREATE TABLE raqib2_tenants")
    assert cli.main(INIT + ["--db", at]) == 2
    failing.arm()
    (row,) = store.directory_stores_marked(at)
    path, place = own_file(at, row["tenant"])
    os.unlink(path)
    seen = put("another's table", path, tmp_path)
    there = seen()
    for _run in (1, 2):
        capsys.readouterr()
        assert cli.main(INIT + ["--db", at]) == 2
        assert "raqib2 server init: refused: %s: " % place in capsys.readouterr().err
        assert seen() == there and store.directory_mark(at) == store.MADE_MARK
    os.unlink(path)
    open(path, "wb").close()   # and one of no byte there is not yet made
    assert cli.main(INIT + ["--db", at]) == 0 and not os.path.lexists(os.path.dirname(path))


def test_a_first_making_names_the_file_it_refuses_and_leaves_it_as_it_was(tmp_path, capsys):
    """Another's tables; a store an older number left without its form's row; a directory that is whole: none
    is of a making's mark, and none is touched."""
    at = fx.sqlite_url(tmp_path)
    path = store._url(at).database
    seen = put("another's table", path, tmp_path)
    there = seen()
    assert cli.main(INIT + ["--db", at]) == 2 and seen() == there
    assert "the target is not empty: the SQLite file %s holds 1 table(s); nothing was written" % path in (
        capsys.readouterr().err)
    os.unlink(path)
    open(path, "wb").close()   # one of no byte: not yet made
    assert cli.main(INIT + ["--db", at]) == 0
    there = seen()
    assert cli.main(INIT + ["--db", at]) == 2 and seen() == there
    assert "the SQLite file %s holds " % path in capsys.readouterr().err


def test_a_first_connection_that_fails_leaves_no_file_of_a_making(tmp_path, monkeypatch):
    """The reviewer's SHOULD 6: the file is made by the first connection, which then fails."""
    at = fx.sqlite_url(tmp_path)
    path, real = store._url(at).database, store._engine

    def fails(url_, *args, **kwargs):
        real(url_, *args, **kwargs).dispose()
        assert os.path.getsize(path) == 0
        raise store.StoreError("a made-up failure of the first connection")
    monkeypatch.setattr(store, "_engine", fails)
    with pytest.raises(store.StoreError, match="made-up failure"):
        store.make(at)
    assert not os.path.lexists(path)
    monkeypatch.undo()
    store.make(at).close()
    with store.open(at) as s:
        assert s.provider_tenants() == []


# --- the split's places ---------------------------------------------------------------------------------------

@pytest.mark.parametrize("where", ["directory", "store"])
@pytest.mark.parametrize("what", ["a file of no byte"] + OTHERS)
def test_the_split_takes_up_a_file_of_no_byte_at_its_own_places_and_names_any_other_it_refuses(tmp_path, what,
                                                                                               where):
    """P14.2's q-2 and the reviewer's SHOULD 2: a file of no byte at the place of the split's directory, or of
    a customer's store, is one not yet made, said, and the split ends. Any other is refused before anything is
    made, in words that name the file, run after run, and left as it was."""
    at = fx.sqlite_url(tmp_path)
    tenant = filled(at, tmp_path, output=False)
    path = store._url(split_stores(at, {}, tenant)[where == "store"]).database
    place = own_file(at, tenant)[1] if where == "store" else os.path.basename(path)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    seen = put(what, path, tmp_path)
    there, lines = seen(), []
    if what == "a file of no byte":
        assert copy.split(at, lines.append, True) == copy.AGREE, lines
        assert copy.NOT_YET % place in lines and not any("by its own mark, is removed" in one for one in lines)
        with store.open(at) as s:
            assert s.provider_tenants() == [tenant] and s.not_served() == {}
        return
    for _run in (1, 2):
        lines = []
        assert copy.split(at, lines.append, True) == copy.REFUSED
        assert lines[-1].startswith("REFUSED: %s" % place) and lines[-1].endswith(
            ("; the old store is untouched", "; nothing was changed")), lines
        assert seen() == there and store.held_form(at)[0] == "single"
        made = store._url(split_stores(at, {}, tenant)[where != "store"]).database
        assert not os.path.lexists(made)   # refused before anything was made


# --- B-5 and B-6: whose words are said ------------------------------------------------------------------------

VALUE = "a customer's own value"


def driver(module, *held_, **attributes):
    """A failure as a driver of that name gives one: what it holds, and its attributes."""
    return type("Failure", (Exception,), dict(attributes, __module__=module))(*held_)


class OracleSays:
    """What oracledb puts first in a failure of its own (made up from its documents)."""
    full_code, code = "ORA-00001", 1

    def __str__(self):
        return "ORA-00001: unique constraint violated on (%s)" % VALUE


@pytest.mark.parametrize("orig, code", [
    (driver("pymysql.err", 1062, "Duplicate entry '%s' for key 'name'" % VALUE), "1062"),
    (driver("mysql.connector.errors", "1062 (23000): Duplicate entry '%s'" % VALUE, errno=1062,
            sqlstate="23000"), "23000"),
    (driver("pyodbc", "23000", "[23000] The duplicate key value is (%s)" % VALUE), "23000"),
    (driver("oracledb.exceptions", OracleSays()), "ORA-00001"),
    (driver("made_up", "Duplicate entry '%s'" % VALUE), None), (driver("made_up"), None),
    (driver("made_up", VALUE, sqlstate=VALUE), None), (driver("made_up", "ALPHA"), None)],
    ids=["a number", "a state", "a state first", "a code of its own", "no code", "nothing", "no code's form",
         "a word of a state's length"])
def test_of_a_database_not_tested_the_code_alone_is_said_and_that_its_words_are_held_back(orig, code):
    """B-5: whose message can quote a row's value. The failures here are made up in the forms of such drivers:
    NOT read from a real one."""
    def work():
        raise store.IntegrityError("INSERT INTO t VALUES (?)", (VALUE,), orig)
    with pytest.raises(store.StoreError) as refused:
        store._guard(work)
    said = store.told(refused.value)
    assert refused.value.database_words is None and str(refused.value) == "the database failed (IntegrityError)"
    assert said == "the database failed (IntegrityError); %sthe database's own words are held back: they are " \
                   "said for SQLite and PostgreSQL alone, the two this number is tested on (ADR-0028 B-5)" % (
                       "its code is %s; " % code if code else "")
    assert VALUE not in said and "uplicate" not in said


def test_the_end_of_the_old_store_says_the_database_s_words_as_the_rest_of_the_split_does(tmp_path):
    """B-6 (SHOULD 4): a directory the database cannot read, at `split-store --end-before`."""
    path = tmp_path / "store.db"
    path.write_bytes(b"not a database at all" * 100)
    lines = []
    assert copy.end_before(fx.sqlite_url(tmp_path), lines.append, True) == copy.REFUSED
    assert lines == ["REFUSED: the database failed (DatabaseError); the database's own words: \"file is not a "
                     "database (SQLITE_NOTADB)\"; nothing was changed"]
