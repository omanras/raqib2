"""ADR-0023 Amendment Q (P12.3): on a destroy on SQLite nothing opens the customer's store by its path without its own
look that a real file lies there - its reading of what it holds, its lock's first try, the run's begun line and the
reading of its accounts' names too (Q-2; P-2 made whole). SQLite alone: on a database server no path is opened."""

import os

import pytest

import server_fixtures as fx
from raqib2.server import removal, store, web
from test_stores_p102 import tenant_of
from test_stores_p103 import keys, said  # noqa: F401
from test_stores_p122 import LOOKING, OPENED   # the interpreter's own word of each opening of SQLite's

MOMENTS = {   # just after this call of the run the path is changed: what would open it next, and how the run ends
    "before what it holds is read": (store, "sessions_on", removal.REFUSED),
    "before its lock is first tried": (store, "customer_holds", removal.REFUSED),
    "before its begun line": (removal, "who_at_machine", removal.FAILED),
    "before its accounts' names are read": (removal, "_counting", removal.FAILED)}


@pytest.mark.parametrize("what", ["a link", "a folder"])
@pytest.mark.parametrize("moment", sorted(MOMENTS))
def test_nothing_of_a_destroy_opens_the_store_s_path_without_its_own_look(tmp_path, keys, monkeypatch,  # noqa: F811
                                                                          moment, what):
    """Q-2 (Q-18): a link - to a true store of that very customer, moved elsewhere - or a folder put at the store's path
    in the middle of a run: from that moment the run opens neither the path nor what the link names, says that no real
    file lies there and removes nothing; with the file put back a run again ends done."""
    where = fx.sqlite_url(tmp_path)
    with store.open(where) as s:
        a = tenant_of(s, "Alpha organisation")
        own = fx.store_url(s, a)
    assert web.factor_key_make(os.path.join(keys, web.COUNTS_KEY))   # the counts' key: the names are looked for
    assert removal.detach(where, "alpha-organisation", said(), keys=keys) == removal.DONE
    path, elsewhere = store._url(own).database, str(tmp_path / "elsewhere.db")
    place, name, ends = MOMENTS[moment]
    real, done = getattr(place, name), []

    def then(*args, **kwargs):
        got = real(*args, **kwargs)
        if not done:
            os.rename(path, elsewhere)
            os.mkdir(path) if what == "a folder" else os.symlink(elsewhere, path)
            done.append(True)
            OPENED.clear()
            LOOKING[0] = True
        return got
    out = said()
    with monkeypatch.context() as m:
        m.setattr(place, name, then)
        try:
            ended = removal.destroy(where, "alpha-organisation", True, out, keys=keys, console_stopped=True)
        finally:
            LOOKING[0] = False
    assert done and ended == ends, out.lines
    assert [o for o in OPENED if path in o or elsewhere in o] == []
    assert any("not a real file" in line and (what != "a link" or "never followed" in line) for line in out.lines), (
        out.lines)
    assert os.path.lexists(path) and os.path.isfile(elsewhere)
    if ends == removal.FAILED and moment == "before its begun line":   # the line it could not write there is said
        assert any("own record could not be written" in line and "not a real file" in line for line in out.lines)
    os.rmdir(path) if what == "a folder" else os.unlink(path)
    os.rename(elsewhere, path)
    out = said()
    assert removal.destroy(where, "alpha-organisation", True, out, keys=keys, console_stopped=True) == removal.DONE, (
        out.lines)
    assert not os.path.lexists(path)


def test_a_destroy_undisturbed_opens_the_store_and_reads_its_accounts_names(tmp_path, keys, monkeypatch):  # noqa: F811
    """Q-2's other side: a real file there - the begun line is in its own record and its accounts' names are read, so
    that its sign-in counts are looked for; with its store gone the run says so as before."""
    where = fx.sqlite_url(tmp_path)
    with store.open(where) as s:
        a = tenant_of(s, "Alpha organisation")
        own = fx.store_url(s, a)
        s.account_add(a, "alpha-admin", "administrator", fx.KDF, fx.SALT, fx.SECRET, fx.at(1), ("x", "made"))
    assert web.factor_key_make(os.path.join(keys, web.COUNTS_KEY))
    assert removal.detach(where, "alpha-organisation", said(), keys=keys) == removal.DONE
    read, real = [], removal._account_names
    monkeypatch.setattr(removal, "_account_names", lambda *args: read.append(real(*args)) or read[-1])
    out = said()
    assert removal.destroy(where, "alpha-organisation", True, out, keys=keys, console_stopped=True) == removal.DONE
    assert read == [["alpha-admin"]] and not any("could not be written" in line for line in out.lines)
    with store.open(where) as s:
        b = tenant_of(s, "Beta organisation")
        own = fx.store_url(s, b)
    assert removal.detach(where, "beta-organisation", said(), keys=keys) == removal.DONE
    os.unlink(store._url(own).database)
    out = said()
    assert removal.destroy(where, "beta-organisation", True, out, keys=keys, console_stopped=True,
                           store_gone=True) == removal.DONE
    assert any("own record could not be written" in line and "not a real file" not in line for line in out.lines)
