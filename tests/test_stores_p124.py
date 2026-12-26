"""ADR-0024 D-3 and ADR-0023 Amendment R (P12.4), at the machine. Where the commit of a detach's or an attach's row was
not answered, the failed line of both records and the terminal say that it is not known whether the row changed and how
to see it, never that nothing else was changed (D-3), on SQLite and on each database RAQIB2_TEST_DATABASES names; and a
look at the store's path that fails otherwise than "not there" is a refusal of the run in words, its closing line
written where its begun line was, never a traceback (R-1), on SQLite alone: on a database server no path is looked at.
The look's failure is a true one - a part of the path that is no folder; a folder no longer entered is NOT measured (the
tests may run as root, whom no folder refuses). R-1's two tests are in tests/test_stores_posix.py: a path
under a file is "not a directory" on a POSIX system alone (ADR-0028 C-2)."""

import os

import pytest

import server_fixtures as fx
from raqib2.server import removal, store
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


def test_readme_says_the_looks_of_a_destroy_once():
    """R-2 (W-3): one sentence of the looks, and none beside it that counts them as two."""
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    with open(os.path.join(root, "README.md"), encoding="utf-8") as handle:
        readme = " ".join(handle.read().split())
    assert "The file is looked at twice" not in readme and readme.count("has a look of its own") == 1
    assert "a look that fails otherwise than" in readme
