"""ADR-0002, decision 4 with Amendment A-4: `raqib2 db copy --from URL --to URL`, every sentence of it: SQLite to
SQLite always, and SQLite to each database RAQIB2_TEST_DATABASES names and back. None skips."""

import hashlib

import pytest

import needs
import server_fixtures as fx
from raqib2 import __version__, cli
from raqib2.server import copy, store


@pytest.fixture(params=fx.PARAMS, ids=fx.IDS)
def url(request, tmp_path):
    yield from fx.database(request.param, tmp_path)


def source(tmp_path, name="source.db"):
    """A SQLite store of two tenants, each with a run holding a break, a line that is no event and a record; the
    first with an account."""
    at = fx.sqlite_url(tmp_path, name)
    with store.open(at) as s:
        filled = [fx.fill(s, tmp_path, "alpha", 0), fx.fill(s, tmp_path, "beta", 1)]
        s.account_add(filled[0]["tenant"], filled[0]["who"], "administrator", fx.KDF, fx.SALT, fx.SECRET, fx.at(35),
                      (filled[0]["who"], "alpha act account"))
        extra = fx.written_run(tmp_path / "second.jsonl", "alpha-second-run", filled[0]["host"], 4)
        for i, line in enumerate(extra):
            s.take(filled[0]["tenant"], filled[0]["endpoint"], line, fx.at(40 + i))
        s.output_set(filled[0]["tenant"], fx.output_settings("https://alpha-collector.example:8088"), fx.at(45),
                     (filled[0]["who"], "alpha act output"))   # ADR-0011: carried, its token sealed, its marks
        s.output_private_set(filled[0]["tenant"], True, fx.at(46), ("op", "alpha act private"))   # A-4: carried
        # ADR-0012: a group, an endpoint moved to it, its policy, and what the endpoint said of it - carried whole
        tenant, who, group = filled[0]["tenant"], filled[0]["who"], "a1" * 16
        s.group_add(tenant, group, "alpha-group", fx.at(47), (who, "alpha act group"))
        s.endpoint_move(tenant, filled[0]["endpoint"], group, fx.at(47), (who, "alpha act moved"))
        word = s.policy_add(tenant, group, 1, '{"added":[],"agent":{"beat":90},"format":1,"overlay":{}}', fx.at(47),
                            (who, "alpha act policy"))["word"]
        s.endpoint_heard(tenant, filled[0]["endpoint"], fx.ENGINE_VERSION, word, [], fx.at(48),
                         said={"off": [], "more": 0, "refused": None},
                         places={"places": [{"label": "alpha-place", "state": "watched", "why": None, "cut": False}],
                                 "more": 0, "other": 0},   # ADR-0014 E-4: carried whole
                         notices={"made": 3, "policy": 1, "nobody": 2, "since": fx.at(40), "before": 1,
                                  "road": dict(answered=4, refused=1, busy=0, slow=2, gone=1, fault=0)})   # ADR-0015: carried whole
        # ADR-0017: a case with its items, a note and an export's act - carried whole, compared row by row
        number = s.case_make(tenant, "alpha case", fx.at(49), who, lambda n: "alpha act case")
        s.case_add(tenant, number, fx.at(49), who, lambda g: "alpha act added", lines=[1, 2], findings=[1],
                   runs=[(filled[0]["endpoint"], "alpha-sending")])
        s.case_note(tenant, number, "alpha note", fx.at(49), who, lambda n, d: "alpha act noted")
        s.case_exported(tenant, number, 1, fx.at(49), who, "alpha act exported", "alpha exported", "a1" * 32, 99)
        # ADR-0021 decision 16: a collection in hand, one part of it given - carried whole, and ended by the copy
        said = lambda kind, name, row: "alpha act %s" % kind
        s.collection_heard(tenant, filled[0]["endpoint"], True, fx.at(49), said)
        s.collection_ask(tenant, number, filled[0]["endpoint"], fx.at(0), fx.at(30), fx.at(49), who,
                         "alpha reason of a collection", "ab" * 16, said)
        s.collection_part(tenant, filled[0]["endpoint"], "ab" * 16, 1, {"kind": 0, "place": 0, "before": "first",
                                                                        "lines": [b"alpha collected line"]},
                          fx.at(49), said)
        # ADR-0018 decisions 6 and 11: the organisation's own time and the provider's - carried whole
        s.tenant_time_set(tenant, needs.known("Asia/Muscat"), 6, fx.at(50), (who, "alpha act time"))
        s.provider_time_set(needs.known("Europe/London"), 2, fx.at(50), "op", "provider time")
        # ADR-0020 decision 19: a live reading token, an ended one and an hour of reading - each token carried ended,
        # without its digest; its name and id kept, so that the record's lines still name it
        s.read_token_add(tenant, "a7" * 16, "a8" * 32, "alpha reader", who, fx.at(51), fx.at(0, 50), ["alarms"], 2,
                         (who, "alpha act read made"))
        s.read_token_add(tenant, "a9" * 16, "aa" * 32, "alpha ended", who, fx.at(51), fx.at(0, 50), ["cases"], None,
                         (who, "alpha act read made again"))
        s.read_token_end(tenant, "a9" * 16, fx.at(52), (who, lambda n, h: "alpha act read ended"))
        s.read_hour(tenant, "a7" * 16, fx.at(53), "alarms", lambda n, h: ("the reading token alpha reader",
                                                                         "the reading token alpha reads"))
    return at, filled


def held(at, tenants):
    with store.open_source(at) as s:
        got = {t: fx.everything(s, t) for t in tenants}   # the runs too (ADR-0009 C-1)
        at_ = store.ORDER.index("record")
        for t in tenants:   # ADR-0021 A-15: the copy's own line of a collection it ended, in the copy alone
            mine = [r for r in got[t]["rows"][at_] if r["who"] == copy.COPY_WHO]
            got[t]["record"] = [r for r in got[t]["record"] if r["who"] != copy.COPY_WHO]
            got[t]["rows"][at_] = [r for r in got[t]["rows"][at_] if r["who"] != copy.COPY_WHO]
            got[t]["counts"][at_] -= len(mine)
        for table in ("outputs", "output_form", "read_tokens", "collections"):   # ADR-0019, ADR-0020, ADR-0021
            at_ = store.ORDER.index(table)
            for t in tenants:   # ADR-0011 A-7: an output arrives off, its marks at the copy's now: held but for those
                got[t]["rows"][at_] = copy._arrived(table, got[t]["rows"][at_])
        return got, s.provider_tenants(), s.version


def run(source_url, target_url, **kwargs):
    lines = []
    code = copy.copy(source_url, target_url, say=lines.append, **kwargs)
    return code, lines


def digest_of(path):
    with open(str(path), "rb") as handle:
        return hashlib.sha256(handle.read()).hexdigest()


STILL = "copy: the source must be still: nothing may write to it from the copy's start to its end"
NOT_COPIED = ("copy: not copied: sessions, sign-in attempts, the first-run code, enrolment tokens, single sign-on's "
              "pending starts and fresh marks (ADR-0003 A-4): the "
              "copy's people sign in anew, and no first run is open in it. Copied with each endpoint: the counts of "
              "its agent's runs, their chain values and the heads of its engine's runs (ADR-0009 C-1): each agent is "
              "answered its true count, and no line counted is counted again")
READ_ENDED = ("copy: every reading token is carried ended and without its digest (ADR-0020 decision 19): no token "
              "opens the copy, its name and id kept so that the record's lines still name it; a token is made anew there")
COLLECTIONS_ENDED = ("copy: collections, their lines and the marks of runs' folds are carried whole; a collection "
                     "still in hand arrives ended by the copy, not answered, so that two stores never take one answer "
                     "(ADR-0021 decision 16)")
SSO_OFF = ("copy: single sign-on - each organisation's setting with its secret sealed, its role table, the provider's "
           "allowance and the accounts' ways and bindings - is carried and arrives off, its addresses to be confirmed "
           "anew (the copy's console may stand at another address than the one registered at the provider); a "
           "break-glass administrator turns it on again. Its pending starts, fresh marks and keys are not carried "
           "(ADR-0022 decision 21)")
AGREED = [
    NOT_COPIED,
    READ_ENDED,
    COLLECTIONS_ENDED,
    SSO_OFF,
    "tenants: 2 rows copied; the source holds 2, the target 2; every row compared whole: the same",
    "endpoints: 2 rows copied; the source holds 2, the target 2; every row compared whole: the same",
    "events: 14 rows copied; the source holds 14, the target 14; compared by count: the same",
    "record: 25 rows copied; the source holds 25, the target 25; every row compared whole: the same",
    "accounts: 1 rows copied; the source holds 1, the target 1; every row compared whole: the same",
    "credentials: 2 rows copied; the source holds 2, the target 2; every row compared whole: the same",
    "findings: 6 rows copied; the source holds 6, the target 6; every row compared whole: the same",
    "runs: 2 rows copied; the source holds 2, the target 2; every row compared whole: the same",
    "run_values: 2 rows copied; the source holds 2, the target 2; every row compared whole: the same",
    "chains: 2 rows copied; the source holds 2, the target 2; every row compared whole: the same",
    "outputs: 1 rows copied; the source holds 1, the target 1; every row compared whole: the same",
    "output_private: 1 rows copied; the source holds 1, the target 1; every row compared whole: the same",
    "groups: 1 rows copied; the source holds 1, the target 1; every row compared whole: the same",   # ADR-0012
    "members: 1 rows copied; the source holds 1, the target 1; every row compared whole: the same",
    "policies: 1 rows copied; the source holds 1, the target 1; every row compared whole: the same",
    "policy_said: 1 rows copied; the source holds 1, the target 1; every row compared whole: the same",
    "places_said: 1 rows copied; the source holds 1, the target 1; every row compared whole: the same",   # ADR-0014
    "notices_said: 1 rows copied; the source holds 1, the target 1; every row compared whole: the same",   # ADR-0015
    "event_fields: 14 rows copied; the source holds 14, the target 14; compared by count: the same",   # ADR-0016
    "cases: 1 rows copied; the source holds 1, the target 1; every row compared whole: the same",   # ADR-0017
    "case_items: 4 rows copied; the source holds 4, the target 4; every row compared whole: the same",
    "case_notes: 2 rows copied; the source holds 2, the target 2; every row compared whole: the same",
    "case_acts: 6 rows copied; the source holds 6, the target 6; every row compared whole: the same",
    "tenant_time: 1 rows copied; the source holds 1, the target 1; every row compared whole: the same",   # ADR-0018
    "output_form: 1 rows copied; the source holds 1, the target 1; every row compared whole: the same",   # ADR-0019
    "read_tokens: 2 rows copied; the source holds 2, the target 2; every row compared whole: the same",   # ADR-0020
    "read_hours: 1 rows copied; the source holds 1, the target 1; every row compared whole: the same",
    "run_marks: 2 rows copied; the source holds 2, the target 2; every row compared whole: the same",   # ADR-0021
    "collects_said: 1 rows copied; the source holds 1, the target 1; every row compared whole: the same",
    "collections: 1 rows copied; the source holds 1, the target 1; every row compared whole: the same",
    "collected: 1 rows copied; the source holds 1, the target 1; compared by count: the same",
    "event_places: 0 rows copied; the source holds 0, the target 0; compared by count: the same",   # A-4
    "run_last: 2 rows copied; the source holds 2, the target 2; every row compared whole: the same",   # A-11
    "sso: 0 rows copied; the source holds 0, the target 0; every row compared whole: the same",   # ADR-0022
    "sso_roles: 0 rows copied; the source holds 0, the target 0; every row compared whole: the same",
    "sso_private: 0 rows copied; the source holds 0, the target 0; every row compared whole: the same",
    "account_ways: 0 rows copied; the source holds 0, the target 0; every row compared whole: the same",
    "provider (the installation's own): 0 rows copied; the source holds 0, the target 0; every row compared whole: "
    "the same",
    "operators (the installation's own): 0 rows copied; the source holds 0, the target 0; every row compared whole: "
    "the same",
    "installation_record (the installation's own): 1 rows copied; the source holds 1, the target 1; every row "
    "compared whole: the same",
    "provider_time (the installation's own): 1 rows copied; the source holds 1, the target 1; every row compared "
    "whole: the same",
    "outputs: each arrives off, its marks at the copy's now - its record's too, and no change waits to be told - "
    "two consoles never send the same events; it is turned on again on the console that is to send (ADR-0011 "
    "A-7, ADR-0019)",
    "heads: 3 runs; each run's head worked out again from the bytes the target holds is the source's: 3; not: 0",
    "customers whose first administrator's code was open in the source arrive without it: 0",
    "the server's own key that seals second factors is in no copy: the target's console is given the same file "
    "(raqib2 server run --factor-key), kept with the organisation's backups",
    "the installation's own record: its own check run on the target finds it whole",
    "the administrators' record: 2 tenants; its own check run on the target finds it whole: 2; not whole: 0",
    "collections in hand ended by the copy, each its line in its organisation's record here: 1",   # A-15
    "copy: every row of the small tables, the count of the large one, each run's head and each record's own check "
    "agree; the target's mark is taken away (exit 0)",
    "copy: the target was asked to read its statistics",   # ADR-0020 A-11 (Q-13): the putting-in's end
]


# "copies an installation's store into an empty database of any supported kind"

def test_sqlite_to_sqlite_copies_the_whole_store_and_ends_0(tmp_path):
    at, filled = source(tmp_path)
    tenants = [f["tenant"] for f in filled]
    code, lines = run(at, fx.sqlite_url(tmp_path, "target.db"))
    assert code == copy.AGREE
    assert lines[0] == STILL
    assert lines[1] == ("copy: from a database of the kind sqlite to one of the kind sqlite; tables in this order: "
                        "tenants, endpoints, events, record, accounts, credentials, findings, runs, run_values, "
                        "chains, outputs, output_private, groups, members, policies, policy_said, places_said, "
                        "notices_said, event_fields, cases, case_items, case_notes, case_acts, tenant_time, output_form, "
                        "read_tokens, read_hours, run_marks, collects_said, collections, collected, event_places, run_last, "
                        "sso, sso_roles, sso_private, account_ways; batches of at most %d rows" % store.BATCH)
    assert lines[2:] == AGREED
    assert held(fx.sqlite_url(tmp_path, "target.db"), tenants) == held(at, tenants)
    with store.open_source(fx.sqlite_url(tmp_path, "target.db")) as t, store.open_source(at) as f:   # ADR-0021
        (was,), (now_,) = f.collections(filled[0]["tenant"], 1), t.collections(filled[0]["tenant"], 1)
        assert was["state"] == store.COLLECT_GIVING and was["proof"] is None
        assert now_["state"] == store.COLLECT_PART and now_["said"] == [{"word": "copy"}, {"word": "alarms unchecked", "why": ["stopped"]}] and (
            now_["proof"] == store.NOT_PROVED and now_["ended"] is not None)
        assert {k: v for k, v in now_.items() if k not in ("state", "said", "proof", "ended")} == {
            k: v for k, v in was.items() if k not in ("state", "said", "proof", "ended")}
        assert t.collected(filled[0]["tenant"], 1, 1) == f.collected(filled[0]["tenant"], 1, 1)
    with store.open_source(fx.sqlite_url(tmp_path, "target.db")) as t:   # ADR-0020 decision 19
        carried = t.copy_rows(filled[0]["tenant"], "read_tokens")
        assert len(carried) == 2 and all(r["digest"] is None and r["ended"] for r in carried)
        assert {r["end_how"] for r in carried} == {store.READ_ENDED, store.READ_BY_COPY}
    with store.open(fx.sqlite_url(tmp_path, "target.db")) as t:
        assert [t.read_hour(filled[0]["tenant"], r["id"], fx.at(59), "alarms", lambda n, b: ("x", "y"))
                for r in carried] == [None, None]
    with store.open_source(fx.sqlite_url(tmp_path, "target.db")) as t, store.open_source(at) as f:
        (was,) = [f.output(x) for x in tenants if f.output(x)]
        (now,) = [t.output(x) for x in tenants if t.output(x)]
        assert was["enabled"] == 1 and now["enabled"] == 0 and now["token"] == was["token"]   # arrives off
        assert now["events_mark"] == max(e["seq"] for e in t.events(was["tenant"]))   # its marks at the copy's now
        assert now["record_mark"] == max(r["seq"] for r in t.record(was["tenant"]) if r["who"] != copy.COPY_WHO) and (
            now["told"] is None)   # ADR-0021 A-15: the copy's own line after its mark


def test_sqlite_to_each_database_given_and_back_holds_the_same_store(url, tmp_path):
    at, filled = source(tmp_path)
    tenants = [f["tenant"] for f in filled]
    want = held(at, tenants)
    code, lines = run(at, url, batch=3)
    assert code == copy.AGREE and lines[2:] == AGREED, lines
    there = held(url, tenants)
    assert there == want
    back = fx.sqlite_url(tmp_path, "back.db")
    code, lines = run(url, back, batch=3)
    assert code == copy.AGREE and lines[2:] == [   # ADR-0021 A-15: the way there ended the collection, its line kept
        line.replace("record: 25 rows copied; the source holds 25, the target 25", "record: 26 rows copied; the source "
                     "holds 26, the target 26") for line in AGREED if not line.startswith("collections in hand")], lines
    assert held(url, tenants) == there   # the source of the way back was not written
    assert held(back, tenants) == want


def test_a_kind_outside_the_tested_list_is_copied_into_only_by_a_word_of_its_own(tmp_path, monkeypatch):
    at, _filled = source(tmp_path)
    monkeypatch.setattr(store, "SUPPORTED", ("postgresql",))
    code, lines = run(at, fx.sqlite_url(tmp_path, "target.db"))
    assert code == copy.REFUSED and lines[-1] == (
        "copy: REFUSED: the target is a database of the kind sqlite, which is written for and NOT tested; it is "
        "copied into only with --untested")
    assert not (tmp_path / "target.db").exists()
    code, lines = run(at, fx.sqlite_url(tmp_path, "target.db"), untested=True)
    assert code == copy.AGREE and lines[1] == "copy: the target is a database of the kind sqlite: written for and NOT tested"
    assert cli.main(["db", "copy", "--from", at, "--to", fx.sqlite_url(tmp_path, "other.db"), "--untested"]) == 0


# "table by table in a fixed order, in bounded batches"

def test_it_copies_table_by_table_in_the_fixed_order_in_bounded_batches(tmp_path, monkeypatch):
    at, _filled = source(tmp_path)
    reads, puts = [], []
    rows, put = store.Store.copy_rows, store.Store.copy_put

    def counted_rows(self, tenant, table, after=None, limit=store.BATCH):
        got = rows(self, tenant, table, after=after, limit=limit)
        reads.append((table, limit, len(got)))
        return got

    def counted_put(self, tenant, table, given):
        puts.append(table)
        return put(self, tenant, table, given)

    monkeypatch.setattr(store.Store, "copy_rows", counted_rows)
    monkeypatch.setattr(store.Store, "copy_put", counted_put)
    code, _lines = run(at, fx.sqlite_url(tmp_path, "target.db"), batch=2)
    assert code == copy.AGREE
    assert {limit for _t, limit, _n in reads} == {2} and max(n for _t, _l, n in reads) == 2
    assert [store.ORDER.index(t) for t in puts] == sorted(store.ORDER.index(t) for t in puts)
    assert puts.count("events") == 5 + 3 and set(puts) == set(store.ORDER) - {   # 9 and 5 events, two at a time
        "event_places",   # ADR-0021 A-4: the source keeps no line of a run counted since the twelfth form
        "sso", "sso_roles", "sso_private", "account_ways"}   # ADR-0022: none here (tests/test_sso_store.py's own)
    assert run(at, fx.sqlite_url(tmp_path, "other.db"), batch=0)[0] == copy.REFUSED


# "it never writes to the source"; "the source must be still"

def test_it_never_writes_to_the_source(tmp_path):
    at, _filled = source(tmp_path)
    before = digest_of(tmp_path / "source.db")
    assert run(at, fx.sqlite_url(tmp_path, "target.db"))[0] == copy.AGREE
    assert run(at, fx.sqlite_url(tmp_path, "target.db"))[0] == copy.REFUSED
    assert digest_of(tmp_path / "source.db") == before
    code, lines = run(fx.sqlite_url(tmp_path, "none.db"), fx.sqlite_url(tmp_path, "third.db"))
    assert code == copy.REFUSED and lines[-1] == (
        "copy: REFUSED: the source: no database is at the source (a SQLite file that is not there is not made)")
    assert not (tmp_path / "none.db").exists() and not (tmp_path / "third.db").exists()


def test_a_tenant_made_in_the_source_during_the_copy_is_seen_and_the_copy_does_not_agree(tmp_path, monkeypatch):
    at, _filled = source(tmp_path)
    compare = copy._compare

    def written_meanwhile(source_store, target, tenants, copied, say, batch, *more):
        with store.open(at) as s:
            s.tenant_add(store.new_tenant_id(), "Late organisation", fx.at(50))
        return compare(source_store, target, tenants, copied, say, batch, *more)

    monkeypatch.setattr(copy, "_compare", written_meanwhile)
    code, lines = run(at, fx.sqlite_url(tmp_path, "target.db"))
    assert code == copy.DIFFER
    assert ("tenants: the source held 2 at the start and holds 3 now, the target 2: NOT THE SAME LIST - the source "
            "was not still") in lines
    with pytest.raises(store.StoreError, match="marked as being copied"):
        store.open(fx.sqlite_url(tmp_path, "target.db"))


# "and refuses a target that is not empty"; the mark of a copy

def test_it_refuses_a_target_that_is_not_empty_and_changes_nothing_of_it(url, tmp_path):
    at, _filled = source(tmp_path)
    store.open(url).close()   # the store's tables, no row: not an empty database
    code, lines = run(at, url)
    assert code == copy.REFUSED
    assert lines[-1] == ("copy: REFUSED: the target: the target is not empty: it holds %d table(s); nothing was "
                         "written" % len(store.directory_metadata.tables))   # ADR-0023: a directory
    with store.open(url) as s:
        mine = fx.fill(s, tmp_path, "gamma")
        before = fx.everything(s, mine["tenant"])
    assert run(at, url)[0] == copy.REFUSED
    with store.open_source(url) as s:
        assert s.provider_tenants() == [mine["tenant"]] and fx.everything(s, mine["tenant"]) == before


# "at the end it reads both and says what it compared" - in counts and words, never a tenant's data (rule 11)

def test_it_says_what_it_compared_and_no_tenant_s_data(tmp_path):
    at, filled = source(tmp_path)
    _code, lines = run(at, fx.sqlite_url(tmp_path, "target.db"))
    said = "\n".join(lines)
    assert lines[2] == NOT_COPIED and lines[3] == READ_ENDED and lines[4] == COLLECTIONS_ENDED and lines[5] == SSO_OFF
    assert [line.split(":")[0] for line in lines[6:6 + len(store.ORDER)]] == list(store.ORDER)
    assert [m for f in filled for m in fx.marks(f) if m in said] == []
    assert "sqlite:" not in said and str(tmp_path) not in said


# "It ends 0 only where all agree"; "any failure, wherever it falls, ends 2"

def test_a_row_that_does_not_agree_ends_1_and_the_target_stays_marked(tmp_path, monkeypatch):
    at, _filled = source(tmp_path)
    put = store.Store.copy_put

    def changes_one(self, tenant, table, given):
        if table == "endpoints":
            given = [dict(row, policy="another-policy") for row in given]
        return put(self, tenant, table, given)

    monkeypatch.setattr(store.Store, "copy_put", changes_one)
    code, lines = run(at, fx.sqlite_url(tmp_path, "target.db"))
    assert code == copy.DIFFER
    assert ("endpoints: 2 rows copied; the source holds 2, the target 2; every row compared whole: NOT THE SAME"
            in lines)
    assert lines[-1] == "copy: NOT ALL AGREE; the target stays marked as being copied: no opening takes it (exit 1)"


def test_a_head_that_is_not_the_one_the_target_s_bytes_give_ends_1(tmp_path, monkeypatch):
    at, _filled = source(tmp_path)
    put = store.Store.copy_put

    def changes_a_byte(self, tenant, table, given):
        if table == "events":
            given = [dict(row, line=row["line"].replace(b'"watch"', b'"Watch"')) for row in given]
        return put(self, tenant, table, given)

    monkeypatch.setattr(store.Store, "copy_put", changes_a_byte)
    code, lines = run(at, fx.sqlite_url(tmp_path, "target.db"))
    assert code == copy.DIFFER
    assert ("heads: 3 runs; each run's head worked out again from the bytes the target holds is the source's: 0; "
            "not: 3") in lines


def test_a_record_whose_own_check_fails_on_the_target_ends_1(tmp_path, monkeypatch):
    at, _filled = source(tmp_path)
    check = store.Store.record_check
    monkeypatch.setattr(store.Store, "record_check", lambda self, tenant, after=0, limit=None: (
        ["entry 1: its line is not its row's"] if self.copying else check(self, tenant, after, limit)))
    code, lines = run(at, fx.sqlite_url(tmp_path, "target.db"))
    assert code == copy.DIFFER
    assert ("the administrators' record: 2 tenants; its own check run on the target finds it whole: 0; not whole: 2"
            in lines)


@pytest.mark.parametrize("where", ["provider_tenants", "copy_rows", "copy_heads"])
def test_any_failure_wherever_it_falls_ends_2_with_what_the_target_holds(tmp_path, monkeypatch, where):
    at, _filled = source(tmp_path)

    def fails(*_args, **_kwargs):
        raise RuntimeError("a fault with a value in it")

    monkeypatch.setattr(store.Stores if where == "provider_tenants" else store.Store, where, fails)   # ADR-0023
    code, lines = run(at, fx.sqlite_url(tmp_path, "target.db"))
    assert code == copy.REFUSED
    assert lines[-1] == ("copy: FAILED: a fault of the kind RuntimeError; the target holds what was put before it "
                         "and stays marked as being copied: no opening takes it (exit 2)")
    assert "value in it" not in "\n".join(lines)


# the command

def test_raqib2_version(capsys):
    with pytest.raises(SystemExit) as done:
        cli.main(["--version"])
    assert done.value.code == 0 and capsys.readouterr().out == "raqib2 %s\n" % __version__


def test_raqib2_db_copy_from_to(tmp_path, capsys):
    at, _filled = source(tmp_path)
    assert cli.main(["db", "copy", "--from", at, "--to", fx.sqlite_url(tmp_path, "target.db")]) == 0
    assert capsys.readouterr().out.splitlines()[2:] == AGREED
    assert cli.main(["db", "copy", "--from", at, "--to", fx.sqlite_url(tmp_path, "target.db")]) == 2


@pytest.mark.parametrize("argv", [["db", "copy", "--from", "sqlite:///x.db"], ["db", "copy"], ["db", "move"]])
def test_raqib2_db_copy_wants_both_urls(argv, capsys):
    with pytest.raises(SystemExit) as done:
        cli.main(argv)
    assert done.value.code == 2


@pytest.mark.parametrize("argv", [[], ["db"]])
def test_raqib2_without_a_command_says_its_use_and_ends_2(argv, capsys):
    assert cli.main(argv) == 2 and "usage: raqib2" in capsys.readouterr().err


# ADR-0008 A-9: the installation's own tables, held and copied; no open code carried, and the customers that wait
# for theirs named

def test_the_installation_s_own_tables_are_copied_and_no_open_code_with_them(tmp_path):
    at, _filled = source(tmp_path)
    gamma = store.new_tenant_id()
    with store.open(at) as s:
        s.provider_add("44" * 32, fx.at(50))   # the first operator's code, still open
        for name in ("op-one", "op-two"):
            s.operator_add(name, fx.KDF, fx.SALT, fx.SECRET, fx.at(51), "op-one")
        s.installation_record_add("op-one@provider", "an act of the installation", fx.at(52))
        s.customer_add(gamma, "Gamma organisation", "gamma", fx.at(53), "33" * 32, fx.at(59))
    target = fx.sqlite_url(tmp_path, "target.db")
    code, lines = run(at, target)
    assert code == 0, lines
    for table, count in (("provider", 1), ("operators", 2), ("installation_record", 2), ("provider_time", 1)):
        assert ("%s (the installation's own): %d rows copied; the source holds %d, the target %d; every row compared "
                "whole: the same" % (table, count, count, count)) in lines
    assert [line for line in lines if line.startswith("the provider's first operator's code: open in the source, "
                                                      "not carried")]
    assert ("customers whose first administrator's code was open in the source arrive without it: 1 (gamma); an "
            "operator makes each another on the master page") in lines
    with store.open(target) as t:
        assert [o["name"] for o in t.operators()] == ["op-one", "op-two"]
        assert t.provider("44" * 32) == {"open": False, "same": False}
        assert t.customer_code(gamma) is None and t.installation_record_check() == []
        assert [r["what"] for r in t.installation_record()] == ["provider time", "an act of the installation"]


def test_a_key_of_two_columns_is_paged_by_plain_comparisons_and_no_row_value_comparison():
    # ADR-0010 B-10: (a > x) OR (a = x AND b > y), which every database named takes; the store's own library
    meta = store.MetaData()
    table = store.Table("t", meta, store.Column("a", store.Unicode(8)), store.Column("b", store.Integer))
    literal = {"literal_binds": True}
    assert str(store._past([table.c.a, table.c.b], ("x", 2)).compile(compile_kwargs=literal)) == (
        "t.a > 'x' OR t.a = 'x' AND t.b > 2")
    assert str(store._past([table.c.a], ("x",)).compile(compile_kwargs=literal)) == "t.a > 'x'"
    engine = store.create_engine("sqlite://")
    meta.create_all(engine)
    with engine.begin() as c:
        c.execute(store.insert(table), [{"a": a, "b": b} for a, b in (("w", 9), ("x", 1), ("x", 2), ("x", 3),
                                                                      ("y", 0))])
        rows = c.execute(store.select(table.c.a, table.c.b).where(store._past([table.c.a, table.c.b], ("x", 2)))
                         .order_by(table.c.a, table.c.b)).all()
    assert [tuple(r) for r in rows] == [("x", 3), ("y", 0)]
