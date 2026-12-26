"""ADR-0017 A-1 (A-0, G-1, G-2, F-1): a store is moved forward by one command of its own and by nothing else. The
server's run, the server's own commands and a copy refuse a store of an older form in words that name that command;
`server init --unless-made` takes it as made; `server upgrade-store` names the database, says that the move cannot be
undone and each step, and refuses what it must; --check reads the form and changes nothing. On SQLite and on each
database RAQIB2_TEST_DATABASES names; none skips. The older store is this number's with the later steps' tables
taken away and its form written back (server_fixtures.older): not a store truly made by an older number's code."""

import re

import pytest

import server_fixtures as fx
from raqib2 import cli
from raqib2.server import copy, store, web
from test_investigation import organisation, when


@pytest.fixture(params=fx.PARAMS, ids=fx.IDS)
def url(request, tmp_path):
    yield from fx.database(request.param, tmp_path)


def initialised(url, tmp_path, capsys):
    """ADR-0023: a store held before the split, as P9.1b's `server init` made it - the store these moves are of (a
    directory's own stores are moved through it: tests/test_stores.py)."""
    with fx.single(url) as s:
        s.tenant_add(store.new_tenant_id(), "Alpha organisation", web.now(), code=store.digest_of("a-made-up-code"))
        organisation(s, tmp_path, "alpha", tenant=s.tenant_named("Alpha organisation"))
        held = fx.everything(s, s.tenant_named("Alpha organisation"))
    capsys.readouterr()
    return held


def test_the_server_s_run_never_moves_a_store_and_names_the_one_command_that_does(url, tmp_path, capsys,
                                                                                monkeypatch):
    served = []
    monkeypatch.setattr(web, "serve", lambda *a, **k: served.append(a))
    initialised(url, tmp_path, capsys)
    fx.older(url, 6)
    assert cli.main(["server", "run", "--db", url]) == 2
    said = capsys.readouterr().err
    assert "raqib2 server run: refused: the database holds a store of the form held before ADR-0023" in said
    assert "raqib2 server split-store --cannot-be-undone" in said   # ADR-0023: refused before its form is read
    assert served == [] and store.form_of(url) == 6 and "raqib2_event_fields" not in fx.held_tables(url)
    for command in (["server", "operator-code", "--db", url], ["server", "factor-reset", "--db", url, "--account",
                                                               "x"]):
        assert cli.main(command) == 2 and "raqib2 server split-store" in capsys.readouterr().err
    lines = []
    assert copy.copy(url, fx.sqlite_url(tmp_path, "target.db"), say=lines.append) == copy.REFUSED
    assert "raqib2 server split-store" in lines[-1] and store.form_of(url) == 6
    assert cli.main(["server", "upgrade-store", "--db", url, cli.UNDONE]) == 0
    assert "it is split by raqib2 server split-store" in capsys.readouterr().out
    assert cli.main(["server", "run", "--db", url]) == 2 and served == []   # ADR-0023: split first
    places = {}
    if store.kind(url) != "sqlite":
        places = {"directory": store.TESTS_MADE(None, "directory"), "alpha-organisation": store.TESTS_MADE(
            None, "alpha-organisation")}
    assert copy.split(url, lambda line: None, True, places=places) == copy.AGREE
    assert cli.main(["server", "run", "--db", url if not places else places["directory"]]) == 0 and len(served) == 1


def test_the_move_names_the_database_says_it_cannot_be_undone_and_each_step_and_nothing_held_changes(url, tmp_path,
                                                                                                   capsys):
    held = initialised(url, tmp_path, capsys)
    fx.older(url, 6)
    assert cli.main(["server", "upgrade-store", "--db", url, "--check"]) == cli.CHECK_SPLIT   # ADR-0023
    checked = capsys.readouterr().out
    assert "holds a store of the form 6, older than this number's (13), held before the split: it is to be moved " \
           "forward by raqib2 server upgrade-store and then split" in checked and store.form_of(url) == 6
    assert cli.main(["server", "upgrade-store", "--db", url, cli.UNDONE]) == 0
    said = capsys.readouterr().out.splitlines()
    assert said[0].startswith("raqib2 server upgrade-store: %s holds a store of the form 6; this number (raqib2 "
                              % store.named(url))
    assert "The move cannot be undone: raqib2 of the number before will not open the store again, and a backup of " \
           "the database taken before it is the only way back" in said[0]
    assert re.fullmatch(r"raqib2 server upgrade-store: the form 6 to 7: the table of the five things read from each "
                        r"kept line, filled, and the indexes of the timeline and the search \(ADR-0016\); 6 lines held "
                        r"before were read and filled, in [0-9]+\.[0-9] s", said[1]), said[1]
    assert re.fullmatch(r"raqib2 server upgrade-store: the form 7 to 8: the tables of cases, their items, notes and "
                        r"acts \(ADR-0017\), in [0-9]+\.[0-9] s", said[2]), said[2]
    assert re.fullmatch(r"raqib2 server upgrade-store: the form 8 to 9: the indexes of the reports by time, and the "
                        r"tables of each organisation's own time and the provider's \(ADR-0018\), in [0-9]+\.[0-9] s",
                        said[3]), said[3]
    assert re.fullmatch(r"raqib2 server upgrade-store: the form 9 to 10: the table of the output's form, its kind of "
                        r"destination, its path and the record's mark, an output held before keeping the present form, "
                        r"its record sent from now \(ADR-0019\), in [0-9]+\.[0-9] s", said[4]), said[4]
    assert re.fullmatch(r"raqib2 server upgrade-store: the form 10 to 11: the tables of the reading tokens and their "
                        r"hours' counts, a store held before holding none \(ADR-0020\), in [0-9]+\.[0-9] s", said[5]), said[5]
    assert re.fullmatch(r"raqib2 server upgrade-store: the form 11 to 12: the tables of collections and their lines, "
                        r"of the marks of runs' folds and of what an endpoint said of collections; marks begin at the "
                        r"move, and what was counted before has none \(ADR-0021\), in [0-9]+\.[0-9] s", said[6]), said[6]
    assert re.fullmatch(r"raqib2 server upgrade-store: the form 12 to 13: the tables of single sign-on - the setting, "
                        r"its role table, the provider's allowance, the accounts' ways, the pending starts and the "
                        r"fresh marks; every account held before signs in as before, and no organisation's single "
                        r"sign-on is on \(ADR-0022\), in [0-9]+\.[0-9] s", said[7]), said[7]
    assert said[8] == "raqib2 server upgrade-store: the database was asked to read its statistics"   # ADR-0020 A-11
    assert said[9].endswith("held before the split: it is split by raqib2 server split-store --cannot-be-undone, "
                            "with the console stopped, before the console may start") and len(said) == 10
    assert "password" not in "\n".join(said) and "secret" not in "\n".join(said)
    with store.open_single(url) as s:
        after = fx.everything(s, s.tenant_named("Alpha organisation"))
    assert {k: v for k, v in after.items() if k not in ("counts", "rows")} == {
        k: v for k, v in held.items() if k not in ("counts", "rows")}
    assert cli.main(["server", "upgrade-store", "--db", url]) == cli.CHECK_SPLIT   # ADR-0023: to be split
    assert "nothing was changed" in capsys.readouterr().out
    assert cli.main(["server", "upgrade-store", "--db", url, "--check"]) == cli.CHECK_SPLIT


def test_the_move_refuses_a_newer_store_a_copy_s_mark_and_a_database_that_holds_none(url, tmp_path, capsys):
    assert cli.main(["server", "upgrade-store", "--db", url, "--check"]) == cli.CHECK_NONE
    assert cli.main(["server", "upgrade-store", "--db", url]) == 2
    assert re.search(r"refused: (the database holds no store|no database is at the source \(a SQLite file that is not "
                     r"there is not made\)) \(a store is made there by raqib2 server init\)", capsys.readouterr().err)
    nowhere = fx.sqlite_url(tmp_path, "not-there.db")
    assert cli.main(["server", "upgrade-store", "--db", nowhere, "--check"]) == cli.CHECK_NONE
    assert not (tmp_path / "not-there.db").exists()
    store.open_empty(url).close()   # a copy's mark
    assert cli.main(["server", "upgrade-store", "--db", url]) == 2
    assert "marked as being copied" in capsys.readouterr().err
    fx.drop(url)
    initialised(url, tmp_path, capsys)
    fx.tamper(url, lambda st: st.update(st.SCHEMA).values(version=store.VERSION + 1))
    for more in ([], ["--check"]):
        assert cli.main(["server", "upgrade-store", "--db", url] + more) == 2
        assert "newer than this store knows" in capsys.readouterr().err


def test_init_unless_made_takes_a_store_of_an_older_form_as_made_and_prints_no_code(url, tmp_path, capsys):
    initialised(url, tmp_path, capsys)
    fx.older(url, 7)
    assert cli.main(["server", "init", "--db", url, "--organisation", "Alpha organisation", "--unless-made"]) == 0
    said = capsys.readouterr().out
    assert "the store is made already, of the form held before the split" in said   # ADR-0023
    assert "raqib2 server split-store" in said and not re.search(r"^[A-Za-z0-9_.-]{32,}$", said, re.M)
    assert store.form_of(url) == 7


def test_the_move_changes_a_store_only_with_its_flag_and_without_it_says_what_it_would_do(url, tmp_path, capsys):
    """ADR-0017 B-3: run by hand, the move rests on a flag that says it cannot be undone, never on words read too
    late; without the flag it says each step it would make and changes nothing (CHECK_OLDER)."""
    held = initialised(url, tmp_path, capsys)
    fx.older(url, 7)
    tables = sorted(fx.held_tables(url))
    assert cli.main(["server", "upgrade-store", "--db", url]) == cli.CHECK_OLDER
    said = capsys.readouterr().out.splitlines()
    assert said[0].startswith("raqib2 server upgrade-store: %s holds a store of the form 7" % store.named(url))
    assert said[1] == ("raqib2 server upgrade-store: would move the form 7 to 8: the tables of cases, their items, "
                       "notes and acts (ADR-0017)")
    assert said[2].startswith("raqib2 server upgrade-store: would move the form 8 to 9: the indexes of the reports")
    assert said[3].startswith("raqib2 server upgrade-store: would move the form 9 to 10: the table of the output's form")
    assert said[4].startswith("raqib2 server upgrade-store: would move the form 10 to 11: the tables of the reading")
    assert said[5].startswith("raqib2 server upgrade-store: would move the form 11 to 12: the tables of collections")
    assert said[6].startswith("raqib2 server upgrade-store: would move the form 12 to 13: the tables of single sign-on")
    assert "nothing was changed. The move cannot be undone" in said[7] and "--cannot-be-undone" in said[7]
    assert store.form_of(url) == 7 and sorted(fx.held_tables(url)) == tables
    assert cli.main(["server", "upgrade-store", "--db", url, "--cannot-be-undone"]) == 0
    assert store.form_of(url) == store.VERSION == 13
    assert "raqib2_tenant_time" in fx.held_tables(url) and "raqib2_provider_time" in fx.held_tables(url)
    with store.open_single(url) as s:
        tenant = s.tenant_named("Alpha organisation")
        assert s.tenant_time(tenant) == {"zone": "UTC", "week": 0, "at": None, "by": None}   # held before: UTC, Monday
        after = fx.everything(s, tenant)
    assert {k: v for k, v in after.items() if k not in ("counts", "rows")} == {
        k: v for k, v in held.items() if k not in ("counts", "rows")}
