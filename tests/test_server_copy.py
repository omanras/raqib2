"""ADR-0002, decision 4: `raqib2 db copy --from URL --to URL`, every sentence of it: SQLite to SQLite always, and
SQLite to each database RAQIB2_TEST_DATABASES names and back. None skips."""

import hashlib

import pytest

import server_fixtures as fx
from raqib2 import __version__, cli
from raqib2.server import copy, store


@pytest.fixture(params=fx.PARAMS, ids=fx.IDS)
def url(request, tmp_path):
    yield from fx.database(request.param, tmp_path)


def source(tmp_path, name="source.db"):
    """A SQLite store of two tenants, each with a run holding a break, a line that is no event and a record."""
    at = fx.sqlite_url(tmp_path, name)
    with store.open(at) as s:
        filled = [fx.fill(s, tmp_path, "alpha", 0), fx.fill(s, tmp_path, "beta", 1)]
        s.account_add(filled[0]["tenant"], filled[0]["who"], "administrator", fx.KDF, fx.SALT, fx.SECRET, fx.at(35),
                      (filled[0]["who"], "alpha act account"))
        extra = fx.written_run(tmp_path / "second.jsonl", "alpha-second-run", filled[0]["host"], 4)
        for i, line in enumerate(extra):
            s.take(filled[0]["tenant"], filled[0]["endpoint"], line, fx.at(40 + i))
    return at, filled


def held(at, tenants):
    with store.open_source(at) as s:
        return {t: fx.everything(s, t) for t in tenants}, s.provider_tenants(), s.version


def run(source_url, target_url, **kwargs):
    lines = []
    code = copy.copy(source_url, target_url, say=lines.append, **kwargs)
    return code, lines


def digest_of(path):
    with open(str(path), "rb") as handle:
        return hashlib.sha256(handle.read()).hexdigest()


NOT_COPIED = ("copy: not copied: sessions, sign-in failures, the first-run code (ADR-0003 A-4): the copy's people "
              "sign in anew, and no first run is open in it")
AGREED = [
    NOT_COPIED,
    "tenants: 2 rows copied; the source holds 2, the target 2: the same",
    "endpoints: 2 rows copied; the source holds 2, the target 2: the same",
    "events: 14 rows copied; the source holds 14, the target 14: the same",
    "record: 5 rows copied; the source holds 5, the target 5: the same",
    "accounts: 1 rows copied; the source holds 1, the target 1: the same",
    "chains: 3 runs; the last chain value the same in both: 3; not the same: 0",
    "the administrators' record: 2 tenants; its last chain value the same in both: 2; not the same: 0",
    "copy: every count and every chain agree (exit 0)",
]


# "copies an installation's store into an empty database of any supported kind"

def test_sqlite_to_sqlite_copies_the_whole_store_and_ends_0(tmp_path):
    at, filled = source(tmp_path)
    tenants = [f["tenant"] for f in filled]
    code, lines = run(at, fx.sqlite_url(tmp_path, "target.db"))
    assert code == copy.AGREE
    assert lines[0] == ("copy: from a database of the kind sqlite to one of the kind sqlite; tables in this order: "
                        "tenants, endpoints, events, record, accounts; batches of at most %d rows" % store.BATCH)
    assert lines[1:] == AGREED
    assert held(fx.sqlite_url(tmp_path, "target.db"), tenants) == held(at, tenants)


def test_sqlite_to_each_database_given_and_back_holds_the_same_store(url, tmp_path):
    at, filled = source(tmp_path)
    tenants = [f["tenant"] for f in filled]
    want = held(at, tenants)
    code, lines = run(at, url, batch=3)
    assert code == copy.AGREE and lines[1:] == AGREED, lines
    there = held(url, tenants)
    assert there == want
    back = fx.sqlite_url(tmp_path, "back.db")
    code, lines = run(url, back, batch=3)
    assert code == copy.AGREE and lines[1:] == AGREED, lines
    assert held(url, tenants) == there   # the source of the way back was not written
    assert held(back, tenants) == want


# "table by table in a fixed order, in bounded batches"

def test_it_copies_table_by_table_in_the_fixed_order_in_bounded_batches(tmp_path, monkeypatch):
    at, _filled = source(tmp_path)
    reads, puts = [], []
    rows, put_rows = store.Store.rows, store.Store.put_rows

    def counted_rows(self, tenant, table, after=None, limit=store.BATCH):
        got = rows(self, tenant, table, after=after, limit=limit)
        reads.append((table, limit, len(got)))
        return got

    def counted_put(self, tenant, table, given):
        puts.append(table)
        return put_rows(self, tenant, table, given)

    monkeypatch.setattr(store.Store, "rows", counted_rows)
    monkeypatch.setattr(store.Store, "put_rows", counted_put)
    code, _lines = run(at, fx.sqlite_url(tmp_path, "target.db"), batch=2)
    assert code == copy.AGREE
    assert {limit for _t, limit, _n in reads} == {2} and max(n for _t, _l, n in reads) == 2
    assert [store.ORDER.index(t) for t in puts] == sorted(store.ORDER.index(t) for t in puts)
    assert puts.count("events") == 5 + 3 and set(puts) == set(store.ORDER)   # 9 and 5 events, two at a time
    assert run(at, fx.sqlite_url(tmp_path, "other.db"), batch=0)[0] == copy.REFUSED


# "it never writes to the source"

def test_it_never_writes_to_the_source(tmp_path):
    at, filled = source(tmp_path)
    before = digest_of(tmp_path / "source.db")
    assert run(at, fx.sqlite_url(tmp_path, "target.db"))[0] == copy.AGREE
    assert run(at, fx.sqlite_url(tmp_path, "target.db"))[0] == copy.REFUSED
    assert digest_of(tmp_path / "source.db") == before
    code, lines = run(fx.sqlite_url(tmp_path, "none.db"), fx.sqlite_url(tmp_path, "third.db"))
    assert code == copy.REFUSED and lines == [
        "copy: REFUSED: the source: no database is at the source (a SQLite file that is not there is not made)"]
    assert not (tmp_path / "none.db").exists() and not (tmp_path / "third.db").exists()


# "and refuses a target that is not empty"

def test_it_refuses_a_target_that_is_not_empty_and_changes_nothing_of_it(url, tmp_path):
    at, _filled = source(tmp_path)
    store.open(url).close()   # the store's tables, no row: not an empty database
    code, lines = run(at, url)
    assert code == copy.REFUSED
    assert lines == ["copy: REFUSED: the target: the target is not empty: it holds %d table(s); nothing was written" % len(store.metadata.tables)]
    with store.open(url) as s:
        mine = fx.fill(s, tmp_path, "gamma")
        before = fx.everything(s, mine["tenant"])
    assert run(at, url)[0] == copy.REFUSED
    with store.open_source(url) as s:
        assert s.provider_tenants() == [mine["tenant"]] and fx.everything(s, mine["tenant"]) == before


# "at the end it reads both and says, table by table, the rows copied and whether each run's last chain value and
# the administrators' record's are the same in both" - in counts and words, never a tenant's data (rule 11)

def test_it_says_table_by_table_the_rows_and_whether_the_chains_are_the_same_and_no_tenant_s_data(tmp_path):
    at, filled = source(tmp_path)
    _code, lines = run(at, fx.sqlite_url(tmp_path, "target.db"))
    said = "\n".join(lines)
    assert lines[1] == NOT_COPIED
    assert [line.split(":")[0] for line in lines[2:2 + len(store.ORDER)]] == list(store.ORDER)
    assert [m for f in filled for m in fx.marks(f) if m in said] == []
    assert "sqlite:" not in said and str(tmp_path) not in said


# "It ends 0 only where every count and every chain agree."

def test_a_count_that_does_not_agree_ends_1(tmp_path, monkeypatch):
    at, _filled = source(tmp_path)
    put_rows = store.Store.put_rows

    def loses_one(self, tenant, table, given):
        if table == "endpoints":
            put_rows(self, tenant, table, given[:-1])
            return len(given)
        return put_rows(self, tenant, table, given)

    monkeypatch.setattr(store.Store, "put_rows", loses_one)
    code, lines = run(at, fx.sqlite_url(tmp_path, "target.db"))
    assert code == copy.DIFFER
    assert "endpoints: 2 rows copied; the source holds 2, the target 0: NOT THE SAME" in lines
    assert lines[-1] == "copy: NOT EVERY COUNT AND CHAIN AGREE (exit 1)"


@pytest.mark.parametrize("method, said", [
    ("heads", "chains: 3 runs; the last chain value the same in both: 0; not the same: 3"),
    ("record_head", "the administrators' record: 2 tenants; its last chain value the same in both: 0; not the "
                    "same: 2"),
])
def test_a_chain_that_does_not_agree_ends_1(tmp_path, monkeypatch, method, said):
    at, _filled = source(tmp_path)
    original = getattr(store.Store, method)

    def other_on_the_target(self, tenant):
        got = original(self, tenant)
        if not self.copying:
            return got
        return {k: "0" * 64 for k in got} if isinstance(got, dict) else "0" * 64

    monkeypatch.setattr(store.Store, method, other_on_the_target)
    code, lines = run(at, fx.sqlite_url(tmp_path, "target.db"))
    assert code == copy.DIFFER and said in lines
    assert all(line.endswith(": the same") for line in lines[2:2 + len(store.ORDER)])
    assert lines[-1] == "copy: NOT EVERY COUNT AND CHAIN AGREE (exit 1)"


# the command

def test_raqib2_version(capsys):
    with pytest.raises(SystemExit) as done:
        cli.main(["--version"])
    assert done.value.code == 0 and capsys.readouterr().out == "raqib2 %s\n" % __version__


def test_raqib2_db_copy_from_to(tmp_path, capsys):
    at, _filled = source(tmp_path)
    assert cli.main(["db", "copy", "--from", at, "--to", fx.sqlite_url(tmp_path, "target.db")]) == 0
    assert capsys.readouterr().out.splitlines()[1:] == AGREED
    assert cli.main(["db", "copy", "--from", at, "--to", fx.sqlite_url(tmp_path, "target.db")]) == 2


@pytest.mark.parametrize("argv", [["db", "copy", "--from", "sqlite:///x.db"], ["db", "copy"], ["db", "move"]])
def test_raqib2_db_copy_wants_both_urls(argv, capsys):
    with pytest.raises(SystemExit) as done:
        cli.main(argv)
    assert done.value.code == 2


@pytest.mark.parametrize("argv", [[], ["db"]])
def test_raqib2_without_a_command_says_its_use_and_ends_2(argv, capsys):
    assert cli.main(argv) == 2 and "usage: raqib2" in capsys.readouterr().err
