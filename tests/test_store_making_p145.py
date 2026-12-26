"""ADR-0028 Amendment D (P14.5): a making connects by the address given now, whole, and the address a row kept
tells the place alone (D-1); a store that is whole is read through a link by `server init --unless-made` (D-3);
the words of a making (D-4); and the narrow roads, where another run takes a making's place or finishes it while
it runs (D-5) - by the real removal, on SQLite too. On SQLite and on each database RAQIB2_TEST_DATABASES names;
two makings truly at once are not made here: the second runs whole between two steps of the first."""

import contextlib
import os

import pytest

import server_fixtures as fx
from raqib2 import cli
from raqib2.server import store, web, words
from test_server_provider import act, provider_installation
from test_server_web import NOTICE, clock, escaped  # noqa: F401
from test_store_making_p144 import AT, EARLIER, ENDS, INIT, LATER, LEFT_SAID, MADE_ALREADY, aged, stores_file
from test_store_move_p141 import failing  # noqa: F401

ALPHA, BETA = "Alpha organisation", "Beta organisation"
ADD = ["server", "customer-add", "--organisation", BETA]


@pytest.fixture(params=fx.PARAMS, ids=fx.IDS)
def url(request, tmp_path):
    yield from fx.database(request.param, tmp_path)


def on_sqlite(url_):
    """Whether no address is given there (D-1 speaks of a database server alone)."""
    return store.kind(url_) == "sqlite"


def line_of(url_, tmp_path, name):
    """The stores' file that names a database for the organisation of that name; none on SQLite."""
    if on_sqlite(url_):
        return []
    return stores_file(tmp_path, name + "-organisation", store.TESTS_MADE(None, name))


def commanded(what, url_, tmp_path):
    """(the command of that making, its organisation's name, its suffix); the installation is made before an
    adding."""
    if what == "init":
        return INIT + ["--db", url_], ALPHA, "alpha-organisation"
    assert cli.main(INIT + ["--provider", "--db", url_] + line_of(url_, tmp_path, "alpha")) == 0
    return ADD + ["--db", url_], BETA, "beta-organisation"


@pytest.fixture
def reached(monkeypatch):
    """Every address the store connects to from now on, word for word, in order; refused: a function of an
    address, true where the server of the test does not take it."""
    seen, real = [], store._engine

    def engine(address, *given, **more):
        seen.append(address)
        if engine.refused is not None and engine.refused(address):
            raise store.Unreachable("cannot use the database of the kind postgresql: its first connection "
                                    "failed (OperationalError)")
        return real(address, *given, **more)
    engine.refused, engine.seen = None, seen
    monkeypatch.setattr(store, "_engine", engine)
    return engine


def of_database(seen, address):
    """Those of the addresses seen that name the database of address."""
    return {one for one in seen if store._url(one).database == store._url(address).database}


def opened_by(url_, name, printed):
    """The code printed last opens the first run of the customer of that name, served."""
    tenant, code = printed.splitlines()[-1].split(".", 1)
    with store.open(url_) as s:
        assert s.tenant_named(name) == tenant and s.not_served() == {}
        assert s.first_run_open(store.digest_of(code), web.now(), tenant=tenant)
        return fx.store_url(s, tenant)


# --- D-1: the address given now, whole ------------------------------------------------------------------------

@pytest.mark.parametrize("wrong", ["a wrong user", "a missing option"])
@pytest.mark.parametrize("what", ["init", "customer-add"])
def test_a_line_corrected_in_its_user_or_its_options_alone_ends_the_making(
        url, tmp_path, capsys, reached, what, wrong):
    """The reviewer's MUST 1: the place is the same, and the making went back to the address the row kept, for
    good. The option is one the test's own server asks for: an address without it is refused."""
    if on_sqlite(url):
        return
    command, name, suffix = commanded(what, url, tmp_path)
    right = store.TESTS_MADE(None, "right")
    if wrong == "a wrong user":
        first = store._url(right).set(username="nobody_of_that_name").render_as_string(hide_password=False)
    else:
        first, right = right, right + "?application_name=given_now"
        reached.refused = lambda address: address == first
    assert first != right and store._same_place(first, right)
    for _run in (1, 2):
        capsys.readouterr()
        assert cli.main(command + stores_file(tmp_path, suffix, first)) == 2
        err = capsys.readouterr().err
        assert "refused: %s: cannot use the database" % store.named(right) in err, (_run, err)
        assert "nobody_of_that_name" not in err and "left as it is" not in err, err
        aged(url, stores=False)
    del reached.seen[:]
    assert cli.main(command + stores_file(tmp_path, suffix, right)) == 0
    out = capsys.readouterr().out
    assert of_database(reached.seen, right) == {right} and "left as it is" not in out
    assert opened_by(url, name, out) == right   # and served by it from now on


@pytest.mark.parametrize("holds", ["CREATE TABLE raqib2_events", "UPDATE raqib2_schema"],
                         ids=["half made", "whole, its mark on"])
@pytest.mark.parametrize("what", ["init", "customer-add"])
def test_a_making_begun_at_that_place_is_removed_or_finished_by_the_address_given_now(
        url, tmp_path, capsys, failing, reached, what, holds):  # noqa: F811
    """The older address does answer: an adding finished there was kept, and served, by the older one's user."""
    if on_sqlite(url):
        return
    command, name, suffix = commanded(what, url, tmp_path)
    older = store.TESTS_MADE(None, "one")
    now = older + "?application_name=given_now"
    failing.arm(1, holds=holds)
    assert cli.main(command + stores_file(tmp_path, suffix, older)) == 2 and failing.failed is not None
    failing.arm()
    aged(url)
    capsys.readouterr()
    del reached.seen[:]
    assert cli.main(command + stores_file(tmp_path, suffix, now)) == 0
    out = capsys.readouterr().out
    assert of_database(reached.seen, now) == {now} and "left as it is" not in out
    assert opened_by(url, name, out) == now


# --- D-3: a link to a store that is whole ---------------------------------------------------------------------

def test_unless_made_reads_a_whole_store_of_an_older_form_through_a_link_and_a_making_is_refused_there(
        tmp_path, capsys):
    """As before C-5: "made already", whatever its form; without --unless-made the link is refused as it was."""
    (tmp_path / "elsewhere").mkdir()
    there, link = tmp_path / "elsewhere" / "raqib2.db", tmp_path / "raqib2.db"
    assert cli.main(INIT + ["--db", "sqlite:///" + str(there)]) == 0
    os.symlink(str(there), str(link))
    command = INIT + ["--db", "sqlite:///" + str(link)]
    capsys.readouterr()
    assert cli.main(command + ["--unless-made"]) == 0 and capsys.readouterr().out == MADE_ALREADY
    engine = store._engine("sqlite:///" + str(there))
    with engine.begin() as c:
        c.execute(store.update(store.DIRECTORY).values(version=store.DIRECTORY_VERSION - 1))
    engine.dispose()
    before = there.read_bytes()
    assert cli.main(command + ["--unless-made"]) == 0
    assert "the store is made already, of an older form" in capsys.readouterr().out
    assert cli.main(command) == 2 and "%s is a link: it is not read" % link in capsys.readouterr().err
    assert there.read_bytes() == before and os.readlink(str(link)) == str(there)


# --- D-4: the words -------------------------------------------------------------------------------------------

def test_a_suffix_sought_in_the_stores_file_and_not_found_is_named(url, tmp_path, capsys, monkeypatch):
    """SHOULD 6: by init, first and again, and by customer-add - run again with no --suffix it seeks the one the
    adding before was given, and says so."""
    if on_sqlite(url):
        return
    wrong = store._url(url).set(database=fx.MADE_PREFIX + "not_there").render_as_string(hide_password=False)
    alpha, beta = store.TESTS_MADE(None, "alpha"), store.TESTS_MADE(None, "beta")
    monkeypatch.setattr(store, "TESTS_MADE", None)   # as the product is

    def refused(command, sought):
        capsys.readouterr()
        assert cli.main(command) == 2
        got = capsys.readouterr()
        said = "refused: no database is named for the suffix %s: a customer's database on a server" % sought
        assert said in got.err, got.err
        assert got.out == ""
    init = INIT + ["--db", url]
    refused(init + stores_file(tmp_path, "alpha", alpha), "alpha-organisation")
    aged(url)
    refused(init + ["--suffix", "al"] + stores_file(tmp_path, "alpha", alpha), "al")
    aged(url)
    assert cli.main(init + stores_file(tmp_path, "alpha-organisation", wrong)) == 2
    aged(url, stores=False)
    refused(init + stores_file(tmp_path, "alpha", alpha), "alpha-organisation")   # its row is there
    assert cli.main(init + stores_file(tmp_path, "alpha-organisation", alpha)) == 0
    add = ADD + ["--db", url]
    refused(add + stores_file(tmp_path, "alpha-organisation", alpha), "beta-organisation")
    assert cli.main(add + ["--suffix", "betta"] + stores_file(tmp_path, "betta", wrong)) == 2
    aged(url, stores=False)
    refused(add + stores_file(tmp_path, "beta-organisation", beta), "betta")
    capsys.readouterr()
    given = stores_file(tmp_path, "beta-organisation", beta)
    assert cli.main(add + ["--suffix", "beta-organisation"] + given) == 0
    assert opened_by(url, BETA, capsys.readouterr().out) == beta


@pytest.mark.parametrize("what", ["init", "customer-add"])
def test_nothing_is_said_to_be_made_where_the_address_given_now_fails_too(url, tmp_path, capsys, what):
    """SHOULD 3: "it is made at the address given now" was said before the making, and before its refusal."""
    if on_sqlite(url):
        return
    command, _name, suffix = commanded(what, url, tmp_path)
    wrong = [store._url(url).set(database=fx.MADE_PREFIX + "not_there_%d" % n).render_as_string(
        hide_password=False) for n in (1, 2)]
    assert cli.main(command + stores_file(tmp_path, suffix, wrong[0])) == 2
    aged(url, stores=False)
    capsys.readouterr()
    assert cli.main(command + stores_file(tmp_path, suffix, wrong[1])) == 2
    got = capsys.readouterr()
    assert got.out == "raqib2 server %s: what was begun before at %s %s\n" % (
        what, store.named(wrong[0]), LEFT_SAID)
    assert "refused: %s: " % store.named(wrong[1]) in got.err and "is made" not in got.out + got.err


def test_the_master_page_says_the_true_wait_of_an_adding_whose_time_is_ahead(
        tmp_path, clock, capsys, failing):  # noqa: F811
    p = provider_installation(fx.sqlite_url(tmp_path), clock, capsys)
    s, op, key = p["store"], p["op"], p["key"]

    def added():
        got = act(op, clock, "/provider", key, act="customer", name=BETA, suffix="")
        assert got.status_code == 400
        return NOTICE.search(got.text).group(1)
    try:
        failing.arm(1, holds="CREATE TABLE raqib2_schema")
        added()
        failing.arm()
        assert added() == escaped(words.CUSTOMER_BEING_MADE)
        ahead = web.written(clock.t + 90)   # of the clock now, by less than two minutes when it is met
        with s._directory._engine.begin() as c:
            c.execute(store.update(store.CUSTOMERS).where(store.CUSTOMERS.c.name == BETA).values(made=ahead))
        assert added() == escaped(words.CUSTOMER_BEING_MADE_AHEAD)
        assert store.millis(ahead) > store.millis(web.now())
    finally:
        s.close()


# --- D-5: another run beside it -------------------------------------------------------------------------------

@contextlib.contextmanager
def past_the_two_minutes(monkeypatch):
    """For the other run the first was begun long ago; nothing the first wrote is changed for it."""
    with monkeypatch.context() as m:
        m.setattr(store, "MAKING_SECONDS", 0)
        yield m


def beside(monkeypatch, name, other):
    """other() run once, whole, just before the first call of store's name: another run between two steps."""
    real, done = getattr(store, name), []

    def stepped(*given, **more):
        if not done:
            done.append(True)
            other()
        return real(*given, **more)
    monkeypatch.setattr(store, name, stepped)
    return done


def test_an_init_whose_place_another_took_shows_no_code_and_says_that_another_took_it(
        url, tmp_path, capsys, monkeypatch):
    """SHOULD 7: the other init runs whole: on SQLite it removes the first's file and makes its own there, and
    the library's word of it - a database that may only be read - was the first's only word."""
    command, printed = INIT + ["--db", url] + line_of(url, tmp_path, "alpha"), []

    def other():
        capsys.readouterr()
        with past_the_two_minutes(monkeypatch):
            assert cli.main(command) == 0
        printed.append(capsys.readouterr().out)
    done = beside(monkeypatch, "made_whole", other)
    assert cli.main(command) == 2 and done
    got = capsys.readouterr()
    assert got.out == "" and got.err == "raqib2 server init: refused: %s\n" % store.DIRECTORY_TAKEN, got
    assert "another took its place" in got.err and "none is shown" in got.err
    opened_by(url, ALPHA, printed[0])


@pytest.mark.parametrize("ends", ["removes it and makes its own", "finishes it"])
def test_an_adding_whose_place_another_took_or_that_another_finished_shows_no_code_and_says_so(
        url, tmp_path, capsys, monkeypatch, ends):
    """SHOULD 1: the first ended well and printed a code that the second's had replaced. By the removal too: on
    SQLite the first's file is removed with its folder, and the other's is under an id of its own."""
    command, name, _suffix = commanded("customer-add", url, tmp_path)
    command, printed = command + line_of(url, tmp_path, "beta"), []

    def other():
        capsys.readouterr()
        with past_the_two_minutes(monkeypatch) as m:
            if ends != "finishes it":   # as where its store could not be read at that moment
                m.setattr(store.Stores, "_made_finished", lambda *_a, **_k: False)
            assert cli.main(command) == 0
        printed.append(capsys.readouterr().out)
    done = beside(monkeypatch, "_unmarked", other)
    assert cli.main(command) == 2 and done
    got = capsys.readouterr()
    assert got.out == "" and got.err == "raqib2 server customer-add: refused: %s\n" % store.ANOTHER_MAKING, got
    opened_by(url, name, printed[0])
    assert store.stores_unnamed(url) == []


def test_an_adding_that_ends_while_another_looks_at_it_keeps_its_row_and_its_code_and_the_other_is_refused(
        url, monkeypatch):
    """SHOULD 2: the row was read as being made, and is serving when the other writes. Its code was voided, and
    it was said to be left as it is."""
    places = [None, None] if on_sqlite(url) else [store.TESTS_MADE(None, name) for name in ("one", "two")]
    with store.open(url) as s:
        directory = s._directory
        for name, where in ((ALPHA, places[0]), (BETA, places[1])):   # Beta's at another place than the row's
            first = places[0] if name == ALPHA else None if on_sqlite(url) else store.TESTS_MADE(None, "three")
            with monkeypatch.context() as m, pytest.raises(store.StoreError, match="a death"):
                m.setattr(store, "_unmarked", lambda _s: (_ for _ in ()).throw(store.StoreError("a death")))
                s.customer_add(store.new_tenant_id(), name, None, EARLIER, store.digest_of("one"), ENDS,
                               where=first)
            tenant = directory.customer_named(name)["tenant"]

            def ended(real):
                def write(self, *given, **more):
                    if directory.customer_row(tenant)["state"] == store.BEING_MADE:   # the first, at its end
                        engine = directory._engine
                        with engine.begin() as c:
                            c.execute(store.update(store.CUSTOMERS).where(store.CUSTOMERS.c.tenant == tenant)
                                      .values(state=store.SERVING))
                    return real(self, *given, **more)
                return write
            left = []
            aged(url)
            with monkeypatch.context() as m:
                for method in ("customer_state", "customer_gone"):
                    m.setattr(store.Directory, method, ended(getattr(store.Directory, method)))
                with pytest.raises(store.Taken) as got:
                    s.customer_add(store.new_tenant_id(), name, None, LATER, store.digest_of("two"), ENDS,
                                   where=where, left=left)
            assert str(got.value) == store.BEGUN_ENDED and left == []
            row = directory.customer_row(tenant)
            assert row["state"] == store.SERVING and row["store"] == directory.customer_named(name)["store"]
            assert first is None or row["store"] == first
            assert directory.first_run_open(store.digest_of("one"), AT, tenant=tenant)
            assert not directory.first_run_open(store.digest_of("two"), AT, tenant=tenant)


def test_the_row_of_a_customer_is_taken_away_only_while_it_is_being_made_and_its_code_with_it_alone(url):
    where = None if on_sqlite(url) else store.TESTS_MADE(None, "alpha")
    with store.open(url) as s:
        tenant = store.new_tenant_id()
        s.customer_add(tenant, ALPHA, None, AT, store.digest_of("one"), ENDS, where=where)
        directory = s._directory
        assert directory.customer_gone(tenant) == 0
        assert directory.customer_row(tenant)["state"] == store.SERVING
        assert directory.first_run_open(store.digest_of("one"), AT, tenant=tenant)
        assert not directory.customer_state(tenant, store.SERVING, giving=(store.digest_of("two"), AT, ENDS))
        assert not directory.customer_state(tenant, "not served", "unreadable", code=store.digest_of("two"))
        assert directory.customer_row(tenant)["state"] == store.SERVING
        assert directory.first_run_open(store.digest_of("one"), AT, tenant=tenant)
        directory.customer_state(tenant, store.BEING_MADE)
        assert directory.customer_gone(tenant) == 1 and directory.customer_row(tenant) is None
        assert not directory.first_run_open(store.digest_of("one"), AT, tenant=tenant)
        assert directory.customer_gone(tenant) == 0
