"""ADR-0024 D-3 and ADR-0023 Amendment R (P12.4), at the machine. Where the commit of a detach's or an attach's row was
not answered, the failed line of both records and the terminal say that it is not known whether the row changed and how
to see it, never that nothing else was changed (D-3), on SQLite and on each database RAQIB2_TEST_DATABASES names; and a
look at the store's path that fails otherwise than "not there" is a refusal of the run in words, its closing line
written where its begun line was, never a traceback (R-1), on SQLite alone: on a database server no path is looked at.
The look's failure is a true one - a part of the path that is no folder; a folder no longer entered is NOT measured (the
tests may run as root, whom no folder refuses)."""

import os

import pytest

import server_fixtures as fx
from raqib2.server import removal, store, web
from test_accounts_p123 import commit_lost
from test_stores_p102 import tenant_of
from test_stores_p103 import AT, keys, own_record, said  # noqa: F401

NOT_SO = ("nothing else was changed", "nothing - its row is as it was", "its row is as it was", "nothing was changed")
DONE = pytest.mark.parametrize("done", [True, False], ids=["the commit done", "the commit not done"])


@pytest.fixture(params=fx.PARAMS, ids=fx.IDS)
def url(request, tmp_path):
    yield from fx.database(request.param, tmp_path)


def acting(monkeypatch, method, done):
    """The commit of that act's write in the directory fails at the commit itself, once: done, or not."""
    real, raised = getattr(store.Stores, method), []

    def lost(self, *args, **kwargs):
        if not raised:
            raised.append(commit_lost(monkeypatch, self._directory, done))
        return real(self, *args, **kwargs)
    monkeypatch.setattr(store.Stores, method, lost)
    return raised


def records(url_, tenant):
    """What the act's lines said, in the customer's own record and in the installation's."""
    with store.open_acts(url_) as s:
        return own_record(s, tenant), [r["what"] for r in s.installation_record(limit=store.BATCH_MOST)]


@DONE
@pytest.mark.parametrize("act", ["detach", "attach"])
def test_an_act_whose_row_s_commit_is_not_answered_says_that_it_is_not_known_and_how_to_see_it(
        url, monkeypatch, keys, act, done):  # noqa: F811
    """D-3 (S-3): the failed line of both records and the terminal; the same act - or the other - run again ends it."""
    with store.open(url) as s:
        a = tenant_of(s, "Alpha organisation")
    if act == "attach":
        assert removal.detach(url, "alpha-organisation", said(), keys=keys) == removal.DONE
    run, out = getattr(removal, act), said()
    with monkeypatch.context() as m:
        lost = acting(m, act, done)
        assert run(url, "alpha-organisation", out, keys=keys) == removal.FAILED and lost
    own, whole = records(url, a)
    for line in (own[-1], whole[-1], " ".join(out.lines)):
        flat = " ".join(line.split())
        assert "failed" in flat.lower() and "it is not known whether its row" in flat, flat
        assert "raqib2 server stores" in flat and not any(n in flat for n in NOT_SO), flat
    with store.open_acts(url) as s:
        detached = s._directory.customer_row(a)["state"] == store.DETACHED
    assert detached is (done if act == "detach" else not done)
    again = said()   # what it says holds: the act run again ends it, or says that it was done
    assert run(url, "alpha-organisation", again, keys=keys) == (removal.REFUSED if done else removal.DONE), again.lines


@pytest.mark.parametrize("act", ["detach", "attach"])
def test_an_act_whose_row_did_not_change_still_says_so(url, monkeypatch, keys, act):  # noqa: F811
    """D-3's other side: a row refused before its commit is as it was, and is said so, word for word as before."""
    with store.open(url) as s:
        a = tenant_of(s, "Alpha organisation")
    if act == "attach":
        assert removal.detach(url, "alpha-organisation", said(), keys=keys) == removal.DONE
    out = said()
    with monkeypatch.context() as m:
        m.setattr(store.Stores, act, lambda self, *args: False)
        assert getattr(removal, act)(url, "alpha-organisation", out, keys=keys) == removal.FAILED
    own, whole = records(url, a)
    kept = {"detach": "at its directory's row (its state changed while the act ran); changed: nothing - its row is as "
                      "it was",
            "attach": "at its directory's row (its state changed while the act ran); nothing else was changed"}[act]
    assert kept in own[-1] and kept in whole[-1]
    assert "its row is as it was" in out.lines[-1] and "not known" not in " ".join(own + whole + out.lines)


@DONE
def test_a_leaving_at_a_detach_not_answered_is_said_as_not_known(url, monkeypatch, keys, done):  # noqa: F811
    """D-3 read of the detach's second step: its row detached, and the leaving of an operator entered in it whose commit
    was not answered is neither said as left nor as still entered."""
    with store.open(url) as s:
        a = tenant_of(s, "Alpha organisation")
        s.provider_add("44" * 32, AT)
        s.provider_take("44" * 32, "op-one", fx.KDF, fx.SALT, fx.SECRET, AT)
        s.operator_session_add("55" * 32, "op-one", "form", AT, AT, AT)
        assert s.operator_enter_one("55" * 32, "op-one", a, "auditor", None, AT, "op-one@provider", "entered",
                                    {"auditor": "left", "administrator": "left"})
    out = said()
    with monkeypatch.context() as m:
        assert acting(m, "operator_leave", done) == []
        assert removal.detach(url, "alpha-organisation", out, keys=keys) == removal.FAILED
    own, whole = records(url, a)
    for line in (own[-1], whole[-1], out.lines[-1]):
        assert "its row detached; 0 operators entered in it left" in line, line
        assert "it is not known whether one more left" in line and "any other still entered" in line, line


# --- R-1: a look that fails otherwise than "not there" ----------------------------------------------------------------

MOMENTS = {   # just after this call of the run a part of the store's path is made no folder
    "before what it holds is read": (store, "sessions_on", removal.REFUSED),
    "before its lock is first tried": (store, "customer_holds", removal.REFUSED),
    "before its begun line": (removal, "who_at_machine", removal.FAILED),
    "before its accounts' names are read": (removal, "_counting", removal.FAILED),
    "before its removal": (store.Stores, "customer", removal.FAILED)}


@pytest.mark.parametrize("moment", sorted(MOMENTS))
def test_a_look_at_the_store_s_path_that_fails_is_said_in_words_and_the_run_is_closed(tmp_path, keys,  # noqa: F811
                                                                                      monkeypatch, moment):
    """R-1 (S-5): the customer's folder made a file under the run - the system's own word of the path is then neither a
    file nor "not there": the run ends in words, removes nothing, and its closing line stands wherever its begun line
    does; with the folder put back a run again ends done."""
    where = fx.sqlite_url(tmp_path)
    with store.open(where) as s:
        a = tenant_of(s, "Alpha organisation")
        own = fx.store_url(s, a)
    assert web.factor_key_make(os.path.join(keys, web.COUNTS_KEY))   # the counts' key: the names are looked for
    assert removal.detach(where, "alpha-organisation", said(), keys=keys) == removal.DONE
    folder = os.path.dirname(store._url(own).database)
    place, name, ends = MOMENTS[moment]
    real, done = getattr(place, name), []

    def then(*args, **kwargs):
        got = real(*args, **kwargs)
        if not done:
            os.rename(folder, folder + ".aside")
            with open(folder, "wb"):
                done.append(True)
        return got
    out = said()
    with monkeypatch.context() as m:
        m.setattr(place, name, then)
        ended = removal.destroy(where, "alpha-organisation", True, out, keys=keys, console_stopped=True)
    assert done and ended == ends, out.lines
    assert any("could not be looked at (NotADirectoryError)" in line for line in out.lines), out.lines
    assert os.path.isfile(os.path.join(folder + ".aside", store.STORE_FILE))   # nothing of it removed
    with store.open_acts(where) as s:
        acts = [r["what"] for r in s.installation_record(limit=store.BATCH_MOST) if ": destroy " in r["what"]]
        assert s._directory.customer_row(a)["state"] == store.DETACHED
    if ends == removal.FAILED:
        assert len(acts) == 2 and "destroy begun" in acts[0] and "destroy failed: at its store" in acts[1], acts
        assert "removed by this run: nothing" in acts[1]
    else:
        assert acts == [] and "nothing was changed" in out.lines[-1]
    os.unlink(folder)
    os.rename(folder + ".aside", folder)
    out = said()
    assert removal.destroy(where, "alpha-organisation", True, out, keys=keys, console_stopped=True) == removal.DONE, (
        out.lines)
    assert not os.path.lexists(folder)


def test_a_look_that_fails_under_store_gone_is_never_read_as_nothing_there(tmp_path, keys, monkeypatch):  # noqa: F811
    """R-1 under --store-gone: at the act, a path that could not be looked at is not a store that is gone: the run fails
    before its row, in words, and its row is not written destroyed."""
    where = fx.sqlite_url(tmp_path)
    with store.open(where) as s:
        a = tenant_of(s, "Alpha organisation")
        path = store._url(fx.store_url(s, a)).database
    assert removal.detach(where, "alpha-organisation", said(), keys=keys) == removal.DONE
    os.unlink(path)
    folder, real, done = os.path.dirname(path), store.Stores.customer, []

    def then(*args, **kwargs):
        got = real(*args, **kwargs)
        if not done:
            os.rename(folder, folder + ".aside")
            with open(folder, "wb"):
                done.append(True)
        return got
    out = said()
    with monkeypatch.context() as m:
        m.setattr(store.Stores, "customer", then)
        assert removal.destroy(where, "alpha-organisation", True, out, keys=keys, console_stopped=True,
                               store_gone=True) == removal.FAILED
    assert done and "could not be looked at (NotADirectoryError)" in out.lines[-1], out.lines
    with store.open_acts(where) as s:
        assert s._directory.customer_row(a)["state"] == store.DETACHED
        assert "destroy failed: at its store" in s.installation_record(limit=store.BATCH_MOST)[-1]["what"]


def test_readme_says_the_looks_of_a_destroy_once():
    """R-2 (W-3): one sentence of the looks, and none beside it that counts them as two."""
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    with open(os.path.join(root, "README.md"), encoding="utf-8") as handle:
        readme = " ".join(handle.read().split())
    assert "The file is looked at twice" not in readme and readme.count("has a look of its own") == 1
    assert "a look that fails otherwise than" in readme
