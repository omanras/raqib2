"""ADR-0028 Amendment C (P14.4): a making run again is true to its words. C-4: it goes to the address given
now - where the one before was given another, nothing is read or removed there, and that is said. C-5: a link
at the place of an installation's directory is refused, never read through, removed or written through. C-6: a
making begun less than two minutes ago may still be running: nothing of it is removed; and a making whose
place another took is refused, so that no code of it is shown. C-7: a refusal says what was refused. C-1: the
console on a system whose files have no modes says so first. On SQLite and on each database
RAQIB2_TEST_DATABASES names; two makings truly at once are not made here."""

import io
import logging
import os
import re

import pytest

import server_fixtures as fx
from raqib2 import cli
from raqib2.server import store, web, words
from test_server_provider import act, provider_installation
from test_server_web import NOTICE, clock, escaped, made  # noqa: F401
from test_store_making_p143 import own_file, put
from test_store_move_p141 import failing  # noqa: F401
from test_stores_p102 import tenant_of

AT, LATER, ENDS = fx.at(0), fx.at(0, 3), fx.at(0, 59)
EARLIER = "2026-01-01T00:00:00.000Z"
INIT = ["server", "init", "--organisation", "Alpha organisation"]
LEFT_SAID = "is left as it is: that address is not the one given now, and nothing there was read or removed"
MADE_ALREADY = ("raqib2 server init: the store is made already; nothing is made and no one-time code is "
                "printed (it was printed once, when the store was made)\n")


@pytest.fixture(params=fx.PARAMS, ids=fx.IDS)
def url(request, tmp_path):
    yield from fx.database(request.param, tmp_path)


def marks(url_):
    """The mark of the directory at url_, as it is written, and that of each customer's store it names."""
    out = []
    for one, table in [(url_, store.DIRECTORY.c.mark)] + [(row["url"], store.SCHEMA.c.copying)
                                                          for row in store.directory_stores_marked(url_)]:
        engine = store._engine(one)
        try:
            with engine.connect() as c:
                out.append(c.execute(store.select(table)).scalar())
        finally:
            engine.dispose()
    return out


def aged(url_, stores=True):
    """What a making left is given an older time, as if it had been begun long ago: the directory's mark, each
    row being made, and (stores) the mark of each such customer's store that can be reached."""
    def older(one, table, column):
        engine = store._engine(one)
        try:
            with engine.begin() as c:
                if store._mark_kind(c.execute(store.select(column)).scalar()) == store.MADE_MARK:
                    c.execute(store.update(table).values({column.name: "%s %s" % (store.MADE_MARK, EARLIER)}))
                if table is store.DIRECTORY and store.CUSTOMERS.name in store.inspect(engine).get_table_names():
                    c.execute(store.update(store.CUSTOMERS).where(store.CUSTOMERS.c.state == store.BEING_MADE)
                              .values(made=EARLIER))
        finally:
            engine.dispose()
    older(url_, store.DIRECTORY, store.DIRECTORY.c.mark)
    named = stores and store.CUSTOMERS.name in fx.held_tables(url_)
    for row in store.directory_stores_marked(url_) if named else []:
        try:
            older(row["url"], store.SCHEMA, store.SCHEMA.c.copying)
        except store.StoreError:   # not reached, or none is there
            pass


def everything_at(url_):
    """Each table of a database with its rows: to be read the same before and after."""
    engine = store._engine(url_)
    try:
        with engine.connect() as c:
            return {name: sorted(map(repr, c.exec_driver_sql('SELECT * FROM "%s"' % name)))
                    for name in store.inspect(engine).get_table_names()}
    finally:
        engine.dispose()


# --- C-4: the address given now -------------------------------------------------------------------------------

def stores_file(tmp_path, suffix, address):
    path = tmp_path / "stores"
    path.write_text("%s %s\n" % (suffix, address))
    os.chmod(str(path), 0o600)
    return ["--stores-file", str(path)]


def wrong_addresses(url_):
    """Addresses given by a mistake: a database that is not there, and one that holds another's table."""
    there = store.TESTS_MADE(None, "wrong")
    engine = store._engine(there)
    with engine.begin() as c:
        c.exec_driver_sql("CREATE TABLE another_s (a INTEGER)")
        c.exec_driver_sql("INSERT INTO another_s VALUES (7)")
    engine.dispose()
    none = store._url(url_).set(database=fx.MADE_PREFIX + "not_there").render_as_string(hide_password=False)
    return {"not there": none, "another's": there}


@pytest.mark.parametrize("what", ["init", "customer-add"])
def test_a_making_that_failed_at_a_wrong_address_ends_at_the_address_given_now_and_leaves_the_older_as_it_is(
        url, tmp_path, capsys, failing, what):  # noqa: F811
    """The reviewer's MUST 1: the first connection failed, or another's database was named. Run again with the
    same line it is refused again; each time that place is named (ADR-0028 D-4: at the first run too), and
    never as what to empty; with the line corrected it goes there no more, says that it is left as it is, and
    ends at the address given now, with a code that opens the first run. On SQLite no address is given: what
    was begun is removed by its mark, and nothing is said as left."""
    sqlite, who = store.kind(url) == "sqlite", "Alpha organisation" if what == "init" else "Beta organisation"
    suffix = store.suffix_of(who)
    command = INIT if what == "init" else ["server", "customer-add", "--organisation", who]
    if what != "init":
        given = [] if sqlite else stores_file(tmp_path, "alpha-organisation", store.TESTS_MADE(None, "alpha"))
        assert cli.main(INIT + ["--provider", "--db", url] + given) == 0
    if sqlite:
        failing.arm(1, holds="CREATE TABLE raqib2_events")
        assert cli.main(command + ["--db", url]) == 2 and failing.failed is not None
        failing.arm()
        aged(url)
        right = []
    else:
        wrong, right = wrong_addresses(url), store.TESTS_MADE(None, "right")
        held = everything_at(wrong["another's"])
        for name in ("not there", "another's"):   # each given twice; the next line is another
            for _run in (1, 2):
                capsys.readouterr()
                assert cli.main(command + ["--db", url] + stores_file(tmp_path, suffix, wrong[name])) == 2, name
                err = capsys.readouterr().err
                assert "refused: " in err and "empty database" not in err and "empty it" not in err, err
                assert store.named(wrong[name]) in err, (_run, err)
                aged(url, stores=False)
        right = stores_file(tmp_path, suffix, right)
    capsys.readouterr()
    assert cli.main(command + ["--db", url] + right) == 0
    out = capsys.readouterr().out
    if sqlite:
        assert "left as it is" not in out
    else:
        assert "raqib2 server %s: what was begun before at %s %s" % (what, store.named(wrong["another's"]),
                                                                     LEFT_SAID) in out
        assert everything_at(wrong["another's"]) == held and "raqib2@" not in out
    tenant, code = out.splitlines()[-1].split(".", 1)
    with store.open(url) as s:
        assert s.tenant_named(who) == tenant and s.not_served() == {}
        assert s.first_run_open(store.digest_of(code), web.now(), tenant=tenant)
        with_line = None if sqlite else (tmp_path / "stores").read_text().split()[1]
        assert sqlite or fx.store_url(s, tenant) == with_line   # D-1: the address given now, whole


@pytest.mark.parametrize("what", ["init", "customer-add"])
def test_a_store_half_made_at_an_older_address_is_left_with_its_mark(
        url, tmp_path, capsys, failing, what):  # noqa: F811
    """C-4: that address was reached, and holds what the making before had begun: it is not read, removed or
    finished by a run given another. (Given the same address again, it goes on as built:
    tests/test_store_making_p143.py.)"""
    if store.kind(url) == "sqlite":   # no address is given there
        assert store._same_place("sqlite:///a.db", "sqlite:///a.db")
        return
    who = "Alpha organisation" if what == "init" else "Beta organisation"
    suffix = store.suffix_of(who)
    command = INIT if what == "init" else ["server", "customer-add", "--organisation", who]
    if what != "init":
        assert cli.main(INIT + ["--provider", "--db", url] + stores_file(
            tmp_path, "alpha-organisation", store.TESTS_MADE(None, "alpha"))) == 0
    addresses = [store.TESTS_MADE(None, name) for name in ("older", "now")]
    failing.arm(1, holds="UPDATE raqib2_schema")   # its store whole, its mark not taken off
    assert cli.main(command + ["--db", url] + stores_file(tmp_path, suffix, addresses[0])) == 2
    failing.arm()
    aged(url)
    before = everything_at(addresses[0])
    capsys.readouterr()
    assert cli.main(command + ["--db", url] + stores_file(tmp_path, suffix, addresses[1])) == 0
    assert "at %s %s" % (store.named(addresses[0]), LEFT_SAID) in capsys.readouterr().out
    assert everything_at(addresses[0]) == before
    with store.open(url) as s:
        assert fx.store_url(s, s.tenant_named(who)) == addresses[1] and s.not_served() == {}


def test_two_addresses_name_one_place_by_host_port_and_database_whatever_their_user_and_options():
    """ADR-0028 D-1 (the opposite was held here): the user and the options are no part of the place, and the
    place is all that a kept address tells; which address is connected to is held by
    tests/test_store_making_p145.py."""
    base = "postgresql+psycopg://" + "raqib2@db.example:5432/one"   # made up, built from parts
    for other, same in ((base, True), (base.replace("raqib2@", ""), True), (base.replace("db.", "DB."), True),
                        (base.replace("raqib2@", "another@"), True), (base + "?sslmode=require", True),
                        (base.replace("+psycopg", ""), True), (base.replace(":5432", ""), False),
                        (base.replace("one", "two"), False), (base.replace("5432", "5433"), False),
                        (base.replace("db.example", "other.example"), False), (base[:-4], False),
                        (base + "?dbname=two", False), (base + "?hostaddr=192.0.2.7", False),
                        ("postgresql+psycopg:///one?host=db.example", False)):   # not known to be one: another
        assert store._same_place(base, other) is same is store._same_place(other, base), other
    bare = base.replace(":5432", "")   # no port in either: one place, by the one default
    assert store._same_place(bare, bare.replace("raqib2@", "another@") + "?sslmode=require")
    assert not store._same_place(bare, bare.replace("one", "two"))


def test_an_address_with_a_password_or_none_at_all_is_refused_before_anything_of_the_one_before_is_touched(
        url, failing, monkeypatch):  # noqa: F811
    if store.kind(url) == "sqlite":
        return
    kept = store.TESTS_MADE(None, "kept")
    failing.arm(1, holds="UPDATE raqib2_schema")
    with pytest.raises(store.StoreError):
        with store.make(url, made=lambda *_a: kept, whole=False) as s:
            s.tenant_add(store.new_tenant_id(), "Alpha organisation", AT)
    failing.arm()
    aged(url)
    before = everything_at(url), everything_at(kept)
    with pytest.raises(store.StoreError, match="holds no password"):
        store.make(url, address="postgresql+psycopg://" + "a:b@db.example/one")   # made up, built from parts
    monkeypatch.setattr(store, "TESTS_MADE", None)   # as the product is
    with pytest.raises(store.NeedsDatabase):
        store.make(url)
    assert (everything_at(url), everything_at(kept)) == before


# --- C-5: a link at the directory's own place -----------------------------------------------------------------

@pytest.mark.parametrize("unless", [[], ["--unless-made"]], ids=["init", "as the installer runs it"])
@pytest.mark.parametrize("what", ["a making that did not end", "a file of no byte", "nothing", "a whole store"])
def test_a_link_at_the_directory_s_place_is_refused_and_named_and_what_it_leads_to_is_left(
        tmp_path, capsys, failing, what, unless):  # noqa: F811
    """The reviewer's MUST 2. Never read through (no engine is made), never removed, never written through.
    ADR-0028 D-3: with --unless-made it is read first, and where it leads to a store that is whole the run ends
    well, as before C-5: made already, nothing made; every other link is refused there as without it."""
    whole = bool(unless) and what == "a whole store"
    there, link = tmp_path / "elsewhere" / "raqib2.db", tmp_path / "raqib2.db"
    there.parent.mkdir()
    if what == "a file of no byte":
        there.touch()
    elif what != "nothing":
        failing.arm(1 if what != "a whole store" else None, holds="CREATE TABLE raqib2_events")
        assert cli.main(INIT + ["--db", "sqlite:///" + str(there)]) == (2 if failing.failed else 0)
        failing.arm()
        if what != "a whole store":
            aged("sqlite:///" + str(there))
    os.symlink(str(there), str(link))
    seen = lambda: (os.readlink(str(link)), there.read_bytes() if there.exists() else None,
                    sorted(os.listdir(str(there.parent))), sorted(os.listdir(str(tmp_path))))
    before = seen()
    capsys.readouterr()
    opened, real = [], store.create_engine
    try:
        store.create_engine = lambda *a, **k: opened.append(a) or real(*a, **k)
        for _run in (1, 2):
            assert cli.main(INIT + unless + ["--db", "sqlite:///" + str(link)]) == (0 if whole else 2)
            got, said = capsys.readouterr(), "refused: the SQLite file %s is a link: it is not read, "
            if whole:
                assert got.err == "" and got.out == MADE_ALREADY, got
                continue
            assert got.out == "" and said % link in got.err, got.err
        with pytest.raises(store.StoreError, match="is a link"):
            store.make("sqlite:///" + str(link))
    finally:
        store.create_engine = real
    assert (opened == [] or unless) and seen() == before


# --- C-6: a making that may still be running ------------------------------------------------------------------

def test_a_mark_holds_when_it_was_begun_by_the_database_s_clock_and_an_end_leaves_no_word_of_it(url):
    s = store.make(url, whole=False)
    try:
        (mark,) = marks(url)
        assert re.fullmatch(r"being made [0-9T:.-]{23}Z", mark) and mark == s.making
        engine = store._engine(url)
        with engine.connect() as c:
            assert 0 <= store._mark_age(c, mark) < fx.HUNG and store._mark_age(c, store.MADE_MARK) is None
        engine.dispose()
        assert store.directory_mark(url) == store.MADE_MARK
        with pytest.raises(store.StoreError, match="marked as being made, and"):
            store.open(url)
        s.tenant_add(store.new_tenant_id(), "Alpha organisation", AT)
        store.made_whole(s)
        assert marks(url) == [None, None]
    finally:
        s.close()


@pytest.mark.parametrize("age, refused", [(0, True), (119, True), (120, False), (5000, False), (-119, True),
                                          (-1, True),
                                          (-120, False), (None, False)])
def test_a_mark_younger_than_two_minutes_is_refused_with_when_to_run_again(age, refused):
    """A clock set back by less among them: its time is said as ahead, and the wait is the true one (D-4: a run
    after it is not refused again); a mark that holds no time, an older number's, is taken as left."""
    assert store.MAKING_SECONDS == 120
    if not refused:
        assert store._young_refused(age) is None
        return
    with pytest.raises(store.BeingMade) as got:
        store._young_refused(age)
    wait = 120 - age
    how = "was begun there %d seconds ago" % age if age >= 0 else (
        "there holds a time %d seconds ahead of the clock it is read by" % -age)
    assert got.value.seconds == wait and str(got.value) == (
        "a making %s and may still be running: nothing was removed or made; run this again in %d seconds, when "
        "it is taken as left" % (how, wait))
    assert store._young_refused(age + wait) is None   # when it says so, and not a second sooner
    with pytest.raises(store.BeingMade):
        store._young_refused(age + wait - 1)


@pytest.mark.parametrize("holds", ["CREATE TABLE raqib2_operators", "CREATE TABLE raqib2_events",
                                   "UPDATE raqib2_customers"])
def test_an_init_met_by_another_within_two_minutes_is_left_whole_and_later_is_begun_again(
        url, tmp_path, capsys, failing, holds):  # noqa: F811
    """P14.3's q-2: the second run removes nothing of the first's, which may still be running; past the two
    minutes it takes it as left, and ends."""
    given = [] if store.kind(url) == "sqlite" else stores_file(tmp_path, "alpha-organisation",
                                                               store.TESTS_MADE(None, "alpha"))
    failing.arm(1, holds=holds)
    assert cli.main(INIT + ["--db", url] + given) == 2 and failing.failed is not None
    failing.arm()
    before = everything_at(url), marks(url) if "customers" in holds else None
    for again in ([], ["--unless-made"]):
        capsys.readouterr()
        assert cli.main(INIT + again + ["--db", url] + given) == 2
        err = capsys.readouterr().err
        assert re.search(r"a making was begun there [0-9]+ seconds ago and may still be running: nothing was "
                         r"removed or made; run this again in [0-9]+ seconds", err), err
    assert (everything_at(url), marks(url) if "customers" in holds else None) == before
    aged(url)
    assert cli.main(INIT + ["--db", url] + given) == 0


def test_an_adding_met_by_another_within_two_minutes_is_left_by_its_row_s_time_and_by_its_store_s_mark(
        url, failing):  # noqa: F811
    """By its row where its store is not begun yet; by its store's mark where the row's time is older (two
    machines whose clocks differ). Nothing of it is changed: its code is still the one it was begun with."""
    places = {}
    where = None if store.kind(url) == "sqlite" else (
        lambda tenant, suffix: places.setdefault(suffix, store.TESTS_MADE(tenant, suffix)))
    with store.open(url, made=where) as s:
        add = lambda at, code: s.customer_add(store.new_tenant_id(), "Alpha organisation", None, at,
                                              store.digest_of(code), ENDS)
        failing.arm(1, holds="CREATE TABLE raqib2_events")
        with pytest.raises(store.StoreError):
            add(AT, "one")
        failing.arm()
        row = s._directory.customer_named("Alpha organisation")
        for at in (AT, fx.at(59, 1), LATER):   # the last by its store's mark alone
            with pytest.raises(store.BeingMade):
                add(at, "two")
            assert s._directory.customer_named("Alpha organisation") == row
            assert s._directory.first_run_open(store.digest_of("one"), AT, tenant=row["tenant"])
            assert store._mark_kind(marks(url)[1]) == store.MADE_MARK
        aged(url)
        assert add(LATER, "three") == "alpha-organisation" and s.not_served() == {}


def test_a_making_whose_place_another_took_is_refused_and_takes_off_no_other_s_mark(url, monkeypatch):
    """A making still running past the two minutes, met by another: it does not end over the other's work."""
    s = store.make(url, whole=False)
    try:
        engine = store._engine(url)
        other = "%s %s" % (store.MADE_MARK, EARLIER)
        with engine.begin() as c:
            c.execute(store.update(store.DIRECTORY).values(mark=other))
        engine.dispose()
        with pytest.raises(store.StoreError, match="another took its place"):
            store.made_whole(s)
        assert marks(url) == [other]
    finally:
        s.close()
    fx.drop(url) if store.kind(url) != "sqlite" else os.unlink(store._url(url).database)
    with store.open(url) as s:
        real = store._unmarked

        def row_gone(made_):
            real(made_)
            s._directory.customer_gone(s._directory.customer_named("Alpha organisation")["tenant"])

        def mark_changed(made_):
            with made_._engine.begin() as c:
                c.execute(store.update(store.SCHEMA).values(copying=other))
            real(made_)
        for name, taken in (("Alpha organisation", row_gone), ("Beta organisation", mark_changed)):
            with monkeypatch.context() as m:
                m.setattr(store, "_unmarked", taken)
                with pytest.raises(store.StoreError, match="another making of it took the place of this one"):
                    s.customer_add(store.new_tenant_id(), name, None, AT, store.digest_of("one"), ENDS)

        def finished(made_):   # a console's start took its mark off meanwhile: it is this making's still
            with made_._engine.begin() as c:
                c.execute(store.update(store.SCHEMA).values(copying=None))
            real(made_)
        monkeypatch.setattr(store, "_unmarked", finished)
        assert s.customer_add(store.new_tenant_id(), "Gamma organisation", None, AT, store.digest_of("one"),
                              ENDS) == "gamma-organisation"


# --- C-7: what was refused ------------------------------------------------------------------------------------

def test_an_init_on_a_file_that_is_no_database_names_the_file_and_leaves_it(tmp_path, capsys):
    at = fx.sqlite_url(tmp_path)
    path = store._url(at).database
    with open(path, "wb") as handle:
        handle.write(b"no database at all " * 200)
    assert cli.main(INIT + ["--db", at]) == 2
    err = capsys.readouterr().err
    assert "raqib2 server init: refused: the SQLite file %s: " % path in err and "(DatabaseError)" in err, err
    with open(path, "rb") as handle:
        assert handle.read() == b"no database at all " * 200


def test_the_master_page_says_what_an_adding_was_refused_for_and_held_already_only_of_a_name_held(
        tmp_path, clock, capsys, failing, monkeypatch):  # noqa: F811
    at = fx.sqlite_url(tmp_path)
    p = provider_installation(at, clock, capsys)
    s, op, key = p["store"], p["op"], p["key"]

    def added(name):
        got = act(op, clock, "/provider", key, act="customer", name=name, suffix="")
        assert got.status_code == 400
        return NOTICE.search(got.text).group(1)
    try:
        tenant_of(s, "Gamma organisation")
        assert added("Gamma organisation") == escaped(words.CUSTOMER_HELD)
        failing.arm(1, holds="CREATE TABLE raqib2_schema")
        added("Beta organisation")
        failing.arm()
        assert added("Beta organisation") == escaped(words.CUSTOMER_BEING_MADE)
        monkeypatch.setattr(store, "MAKING_SECONDS", 0)
        path, place = own_file(at, s._directory.customer_named("Beta organisation")["tenant"])
        seen = put("one byte", path, tmp_path)
        there = seen()
        assert added("Beta organisation") == escaped(words.CUSTOMER_AT_ITS_PLACE) and seen() == there
        assert place not in op.get("/provider").text   # the page names no file: the command at the machine does
    finally:
        s.close()


# --- C-1: the console on a system whose files have no modes
# ----------------------------------------------------

@pytest.mark.parametrize("judged", [True, False])
def test_the_console_s_run_says_first_that_it_is_not_made_for_a_system_with_no_modes(
        tmp_path, capsys, monkeypatch, judged):
    assert cli.modes_judged() is web.modes_judged() is (os.name != "nt")
    for module in (cli, web):
        monkeypatch.setattr(module, "modes_judged", lambda: judged)
    said = "raqib2 server run: " + words.NOT_MADE_FOR_THIS_SYSTEM
    for argv in ([], ["--listen", "nowhere"], ["--listen", "192.0.2.10:443"]):   # no store there; refusals
        assert cli.main(["server", "run", "--db", fx.sqlite_url(tmp_path, "none.db")] + argv) == 2
        err = capsys.readouterr().err.splitlines()
        assert (err[0] == said) is (said in err) is not judged, err
    s, _code, application = made(fx.sqlite_url(tmp_path))
    monkeypatch.setattr(web.uvicorn.Server, "run", lambda server, sockets=None: None)
    handler = web.console_log()
    was, written = handler.stream, io.StringIO()
    try:
        handler.setStream(written)
        web.serve(application, "127.0.0.1", 8443)   # served all the same: a test and a developer run it
        assert (words.NOT_MADE_FOR_THIS_SYSTEM in written.getvalue()) is not judged
        assert web.LOG.getEffectiveLevel() <= logging.WARNING
    finally:
        handler.setStream(was)
        web.LOG.removeHandler(handler)
        s.close()
