"""ADR-0024 F-4 and F-5 (P13.3), at the machine. The installation's record is read where no provider is: a command
prints its last lines as they are kept, to whoever holds the directory, writing nothing and opening no customer's store;
and the words that send a person to see a line name what is there in that installation (F-4). A destroy whose row may
have been taken with its answer lost names all that may be left and how each is seen, and a later run that finds no such
customer says the same of what it finds (F-5). On SQLite and on each database RAQIB2_TEST_DATABASES names. A commit
whose answer is lost is the driver's own commit made to fail, done or not."""

import json
import os

import pytest

import needs
import server_fixtures as fx
from raqib import event
from raqib2 import cli
from raqib2.server import removal, store, web, words
from test_stores_p102 import tenant_of
from test_stores_p103 import keys, said  # noqa: F401
from test_stores_p103e import _destroy_setup, quiet
from test_stores_p124 import DONE, acting
from test_stores_p132 import line_lost

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ME = "raqib2 server installation-record: "


@pytest.fixture(params=fx.PARAMS, ids=fx.IDS)
def url(request, tmp_path):
    yield from fx.database(request.param, tmp_path)


def asked(url_, keys_, *more):
    """The command's words on the command line; on a database server it is given the key folder, as the acts are."""
    given = ["server", "installation-record", "--db", url_]
    return cli.main(given + ([] if store.kind(url_) == "sqlite" else ["--keys", keys_]) + list(more))


def filled(url_, count=3):
    """An installation of one organisation and no provider, its record holding count lines."""
    with store.open(url_) as s:
        tenant = tenant_of(s, "Alpha organisation")
        for n in range(count):
            s.installation_record_add(words.SERVER_COMMAND, "a line of the installation's record, %d" % n, fx.at(n))
        return tenant, [r["line"] for r in s.installation_record(limit=store.BATCH_MOST)]


# --- F-4: the installation's record, read at the machine -------------------------------------------------------------

def test_the_command_prints_the_last_lines_as_they_are_kept_writes_nothing_and_opens_no_customer_s_store(
        url, keys, capsys, monkeypatch):  # noqa: F811
    """F-4: byte for byte, the oldest of the last first, the lines alone on the output, so that their chain is checked
    by whoever reads them; nothing of the directory changes, and no customer's store is opened."""
    _tenant, lines = filled(url, count=5)
    path = store._url(url).database if store.kind(url) == "sqlite" else None
    before = open(path, "rb").read() if path else None
    opened, real = [], store._engine
    monkeypatch.setattr(store, "_engine", lambda u, *a, **k: opened.append((str(u), k)) or real(u, *a, **k))
    for more, kept in (((), lines), (("--last", "2"), lines[-2:]), (("--last", "5"), lines)):
        assert asked(url, keys, *more) == 0
        out, err = capsys.readouterr()
        assert out.splitlines() == kept and out == "".join(line + "\n" for line in kept)
        assert err == ME + ("%d of the 5 lines the installation's record holds, the last ones, the oldest of them "
                            "first\n" % len(kept))
    assert [json.loads(line)["prev"] for line in lines[1:]] == [event.digest(line) for line in lines[:-1]]
    assert len(opened) == 3 and all(k == {"read_only": True} for _u, k in opened)   # the directory's, to be read, alone
    if path:
        assert open(path, "rb").read() == before and all("mode=ro" in u for u, _k in opened)
        assert sorted(n for n in os.listdir(os.path.dirname(path)) if n.startswith("store.db")) == [
            "store.db", "store.db.stores"]
    with store.open(url) as s:
        assert [r["line"] for r in s.installation_record(limit=store.BATCH_MOST)] == lines


def test_a_record_that_holds_no_line_is_said_and_a_file_and_the_variable_name_the_directory(
        url, keys, capsys, tmp_path, monkeypatch):  # noqa: F811
    """F-4: found as the other commands find it (--db, --db-file, the variable); silence is said (rule 4)."""
    with store.open(url) as s:
        tenant_of(s, "Alpha organisation")
        held = len(s.installation_record())
    assert held == 0
    assert asked(url, keys) == 0 and capsys.readouterr() == ("", ME + "the installation's record holds no line\n")
    named = tmp_path / "the-database"
    named.write_text(url + "\n")
    os.chmod(str(named), 0o600)
    more = [] if store.kind(url) == "sqlite" else ["--keys", keys]
    assert cli.main(["server", "installation-record", "--db-file", str(named)] + more) == 0
    monkeypatch.setenv(cli.DB_VARIABLE, url)
    assert cli.main(["server", "installation-record"] + more) == 0
    assert capsys.readouterr()[1].count("holds no line") == 2


def refused(capsys, code, *parts):
    out, err = capsys.readouterr()
    assert code == 2 and out == "" and err.startswith(ME[:-1] + " refused: "), (code, out, err)
    assert all(p in err for p in parts) and "Traceback" not in err, err


@pytest.mark.parametrize("what", ["no database named", "two ways to name it", "nothing there", "an empty database",
                                  "one customer's store", "a store held before the split", "a directory being copied",
                                  "a newer directory", "no number of lines", "too many lines"])
def test_each_refusal_of_the_command_is_in_words_and_prints_no_line(
        url, keys, capsys, tmp_path, monkeypatch, what):  # noqa: F811
    """F-4: one of each: nothing on the output, 2 at the end."""
    monkeypatch.delenv(cli.DB_VARIABLE, raising=False)
    more = [] if store.kind(url) == "sqlite" else ["--keys", keys]
    run = lambda *words_: cli.main(["server", "installation-record"] + list(words_) + more)   # noqa: E731
    if what == "no database named":
        return refused(capsys, run(), "--db URL, --db-file FILE or the variable")
    if what == "two ways to name it":
        return refused(capsys, run("--db", url, "--db-file", "-"), "not both")
    if what == "nothing there":
        there = fx.sqlite_url(tmp_path, "not-there.db")
        refused(capsys, cli.main(["server", "installation-record", "--db", there]), "nothing was changed")
        assert not os.path.exists(str(tmp_path / "not-there.db"))   # and none is made
        return None
    if what == "an empty database":
        if store.kind(url) == "sqlite":
            open(store._url(url).database, "wb").close()
        return refused(capsys, run("--db", url), "holds no")
    if what == "a store held before the split":
        fx.single(url).close()
        return refused(capsys, run("--db", url), "split-store")
    tenant, _lines = filled(url)
    if what == "one customer's store":
        with store.open(url) as s:
            where = fx.store_url(s, tenant)
        return refused(capsys, run("--db", where), "one customer's store")
    if what == "a directory being copied":
        fx.tamper(url, lambda st: st.update(st.DIRECTORY).values(mark=store.MARK))
        return refused(capsys, run("--db", url), "marked")
    if what == "a newer directory":
        fx.tamper(url, lambda st: st.update(st.DIRECTORY).values(version=store.DIRECTORY_VERSION + 1))
        return refused(capsys, run("--db", url), "newer")
    last = "0" if what == "no number of lines" else str(store.BATCH_MOST + 1)
    return refused(capsys, run("--db", url, "--last", last), "from 1 to %d" % store.BATCH_MOST)


@needs.owners
def test_the_command_is_refused_to_whoever_does_not_hold_the_directory(url, keys, capsys, monkeypatch):  # noqa: F811
    """F-4: by the judgement of the acts at the machine: on SQLite the directory's file's owner; on a database server
    the owner of the installation's key folder, which is asked for."""
    filled(url)
    if store.kind(url) != "sqlite":
        refused(capsys, cli.main(["server", "installation-record", "--db", url]), "give --keys DIR")
        os.chmod(keys, 0o755)
        return refused(capsys, asked(url, keys), "--keys: ")
    mine = os.geteuid()
    monkeypatch.setattr(os, "geteuid", lambda: mine + 1)
    return refused(capsys, asked(url, keys), "is not the user's who runs the command")


@DONE
@pytest.mark.parametrize("provider", [False, True], ids=["no provider", "a provider"])
def test_a_closing_line_not_known_is_sent_to_where_this_installation_shows_it(
        url, monkeypatch, keys, capsys, provider, done):  # noqa: F811
    """F-4 (S-4, q-11), T-5: E-3's words of a destroy's and of a detach's closing line: the provider's page where there
    is one, the command where there is none - and what they name shows the line, or that it is not there."""
    _a, _kept, _where = _destroy_setup(url, keys)
    with store.open(url) as s:
        s.tenant_add(store.new_tenant_id(), "Beta organisation", web.now(), suffix="beta")
        if provider:
            s.provider_add(store.digest_of("the provider's code"), web.now())
    out = said()
    with monkeypatch.context() as m:
        line_lost(m, done, " destroyed by ")
        assert removal.destroy(url, "alpha-organisation", True, out, keys=keys, console_stopped=True) == removal.FAILED
    with monkeypatch.context() as m:
        line_lost(m, done, "detach done")
        assert removal.detach(url, "beta", out, keys=keys) == removal.FAILED
    told = [line for line in out.lines if "it is not known whether its closing line" in line]
    assert len(told) == 2, out.lines
    for line in told:
        assert ("the provider's record on the console shows it" in line) is provider, line
        assert ("raqib2 server installation-record, at the machine, shows it" in line) is not provider, line
    capsys.readouterr()
    assert asked(url, keys) == 0
    printed = capsys.readouterr()[0].splitlines()
    assert any(" destroyed by " in line for line in printed) is done
    assert any("the customer beta (" in line and "detach done" in line for line in printed) is done


def test_where_whether_a_provider_is_cannot_be_read_both_are_named(url, monkeypatch, keys):  # noqa: F811
    with store.open(url) as s:
        tenant_of(s, "Alpha organisation")
    out = said()
    with monkeypatch.context() as m:
        line_lost(m, True, "detach done")

        def down(*_args, **_kwargs):
            raise store.StoreError("the database failed (a made-up fault)")
        m.setattr(store.Stores, "provider", down)
        assert removal.detach(url, "alpha-organisation", out, keys=keys) == removal.FAILED
    (line,) = [one for one in out.lines if "it is not known whether its closing line" in one]
    assert "raqib2 server installation-record" in line and "the provider's record on the console" in line, line


def test_readme_and_the_command_s_help_name_it(capsys):
    with open(os.path.join(ROOT, "README.md"), encoding="utf-8") as handle:
        assert "raqib2 server installation-record" in handle.read()
    with pytest.raises(SystemExit) as ended:
        cli.main(["server", "installation-record", "--help"])
    told = " ".join(capsys.readouterr()[0].split())
    assert ended.value.code == 0 and "writes nothing and opens no customer's store" in told


# --- F-5: what may be left where a destroy's row was taken and its answer lost ----------------------------------------

@DONE
def test_a_destroy_whose_row_may_have_been_taken_names_all_that_may_be_left_and_a_later_run_what_it_finds(
        url, monkeypatch, keys, done):  # noqa: F811
    """F-5 (S-5): the key's file, the sign-in counts under the freed suffix and, on a database server, the database to
    be dropped - each with how it is seen; the later run says the same of what it finds, and stops saying it of what is
    gone."""
    a, _kept, where = _destroy_setup(url, keys)
    out, key, server = said(), a + web.KEY_SUFFIX, store.kind(url) != "sqlite"
    with monkeypatch.context() as m:
        assert acting(m, "destroyed", done) == []
        assert removal.destroy(url, "alpha-organisation", True, out, keys=keys, console_stopped=True) == removal.FAILED
    told = out.lines[-1]
    assert "run it again with --store-gone" in told and "where it is not, may be left: " in told, told
    assert removal.KEY_MAY_BE_LEFT % key in told and removal.COUNTS_LEFT in told
    assert (removal.DATABASE_LEFT % store.named(where) in told) is server, told
    quiet(url, where)
    again = said()
    ended = removal.destroy(url, "alpha-organisation", True, again, keys=keys, console_stopped=True, store_gone=True)
    if not done:   # it was held still: the run ends the act, and nothing is said of what "may" be left
        assert ended == removal.DONE and not any("may be left" in line for line in again.lines), again.lines
        return
    assert ended == removal.REFUSED and "no customer of that suffix" in again.lines[0]
    assert again.lines[-1].endswith(removal.KEY_LEFT % key)
    rest = [removal.COUNTS_LEFT] + ([removal.DATABASE_LEFT % store.named(where)] if server else [])
    assert again.lines[1:-1] == ["raqib2 server store-destroy: " + removal.LEFT_BY_A_DESTROY % "; ".join(rest)]
    os.unlink(os.path.join(keys, key))
    if server:   # dropped at the machine, as it says: then nothing more is said of it
        name = store._url(where).database
        assert name.startswith(fx.MADE_PREFIX)
        fx.databases_dropped(url, [name])
    third = said()
    assert removal.destroy(url, "alpha-organisation", True, third, keys=keys) == removal.REFUSED
    assert third.lines[1:] == ["raqib2 server store-destroy: " + removal.LEFT_BY_A_DESTROY % removal.COUNTS_LEFT]


def test_a_later_run_says_nothing_of_a_destroy_that_ended_but_the_database_its_server_lists_still(
        url, keys):  # noqa: F811
    """F-5: a run that ended said its counts itself; a database not dropped yet is there, and is said while it is."""
    _a, _kept, where = _destroy_setup(url, keys)
    assert removal.destroy(url, "alpha-organisation", True, said(), keys=keys, console_stopped=True) == removal.DONE
    out = said()
    assert removal.destroy(url, "alpha-organisation", True, out, keys=keys) == removal.REFUSED
    if store.kind(url) == "sqlite":
        assert len(out.lines) == 1, out.lines
    else:
        assert out.lines[1:] == ["raqib2 server store-destroy: " + removal.LEFT_BY_A_DESTROY % (
            removal.DATABASE_LEFT % store.named(where))]
    for suffix in ("never-held", "alpha", "organisation"):   # rule 11: of the one suffix asked, and no other
        other = said()
        assert removal.destroy(url, suffix, True, other, keys=keys) == removal.REFUSED and len(other.lines) == 1


def test_what_a_destroy_s_begun_line_names_is_read_back_and_a_suffix_given_again_hears_nothing(url, keys,  # noqa: F811
                                                                                              monkeypatch):
    """F-5 beside rule 11: read from the very line destroy() writes, with a store gone and with a word given; and the
    suffix held again by another customer is told nothing of the one before."""
    for what, named in (("its store (%s) and its key", "the postgresql database raqib2_a on db.example:5432"),
                        ("its store (%s)", "the postgresql database raqib2_a on the local host"),
                        ("no store (%s: none found) and its key; --store-gone: the word (given)",
                         "the SQLite file a (b).db")):
        line = words.record_server_command(words.record_customer_act(
            "destroy begun: to remove " + what % named, "alpha", "ab" * 16, "raqib2 at the machine"))
        got = removal.BEGUN.match(line, len(words.customer_said("alpha", "ab" * 16)))
        assert got is not None and (got.group(1) or got.group(2)) == named, line
    a, _kept, where = _destroy_setup(url, keys)
    with monkeypatch.context() as m:
        acting(m, "destroyed", True)
        assert removal.destroy(url, "alpha-organisation", True, said(), keys=keys, console_stopped=True) == (
            removal.FAILED)
    quiet(url, where)
    with store.open(url) as s:
        s.tenant_add(store.new_tenant_id(), "Alpha organisation", web.now(), suffix="alpha-organisation")
    out = said()
    assert removal.destroy(url, "alpha-organisation", True, out, keys=keys) == removal.REFUSED
    assert not any("may be left" in line or a in line for line in out.lines), out.lines
