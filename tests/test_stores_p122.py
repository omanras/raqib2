"""ADR-0023 Amendment P (P12.2): the leavings of the review of Amendment O's building. Two judgings at once in one
console never say that another console holds the judging folder (P-1); at a destroy's act on SQLite too, the store's
path is told a real file before anything opens it (P-2); a customer's opening whose form is refused, a making that
fails and a making dropped close their engine through the one counting road (P-3); README's words of a making refused
(P-4). On SQLite and, where the test takes `url`, on each database RAQIB2_TEST_DATABASES names."""

import fcntl
import logging
import os
import sys
import threading
import types

import pytest

import server_fixtures as fx
from raqib2.server import removal, store, web, words
from test_stores_p102 import tenant_of
from test_stores_p105 import AT, given
from test_stores_p112 import journal, judging_state

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


@pytest.fixture(params=fx.PARAMS, ids=fx.IDS)
def url(request, tmp_path):
    yield from fx.database(request.param, tmp_path)


# --- P-1: the test and the taking of the judging folder's lock, one at a time --------------------------------------------

@pytest.mark.parametrize("made", [True, False], ids=["the folder found", "the folder made"])
def test_two_judgings_at_once_never_say_that_another_console_holds_the_folder(tmp_path, caplog, monkeypatch, made):
    """P-1 (S-1): the first judging held inside its taking of the lock (once taken) until the second has tried for it
    or a second passed - the second waits for the first and finds the lock its own: both go on, nothing is said, and
    the lock is held once. (The second's wait is no margin a pass rests on: with the lock of the console's own it can
    only wait.)"""
    state, judging = judging_state(tmp_path, made=made)
    caplog.set_level(logging.INFO, logger="raqib2.server.web")
    with store.open(fx.sqlite_url(tmp_path)) as s:
        a = tenant_of(s, "Alpha organisation")
        console = web.app(s, state=state).console
        if console.judging_lock is not None:   # the start took it: let go, so that the judgings are the first
            console.judging_lock = None
        inside, tried, taken = threading.Event(), threading.Event(), []

        def flock(fd, how):
            try:
                fcntl.flock(fd, how)
                taken.append(fd)
            finally:
                if inside.is_set():
                    tried.set()   # the second came to the taking while the first was in it
            if not inside.is_set():
                inside.set()
                tried.wait(1)
        monkeypatch.setattr(web, "fcntl", types.SimpleNamespace(flock=flock, LOCK_EX=fcntl.LOCK_EX,
                                                                LOCK_NB=fcntl.LOCK_NB))
        got = []
        threads = [threading.Thread(target=lambda: got.append(console.judging_place(a, None))) for _ in range(2)]
        threads[0].start()
        assert inside.wait(60)
        threads[1].start()
        for t in threads:
            t.join(60)
        assert got == [judging, judging] and console.judging_lock is not None and len(taken) == 1
    said = [line for line in journal(caplog) if line.startswith(words.LOG_JUDGING_NOT_HELD.split("%s")[0])]
    assert said == [], said


# --- P-2: at the act too, a real file before anything opens it -----------------------------------------------------------

OPENED = []       # the databases SQLite was asked to open while a test looks (None: no test looks)
LOOKING = [False]


def heard(event_, args):
    if LOOKING[0] and event_ == "sqlite3.connect":
        OPENED.append(str(args[0]))


sys.addaudithook(heard)   # the interpreter's own word of each opening: nothing that opens is replaced


@pytest.mark.parametrize("what", ["a link", "a link to nothing", "a folder"])
def test_at_the_act_what_lies_at_the_store_s_path_is_told_a_real_file_before_anything_opens_it(tmp_path, what):
    """P-2 (S-4): a link put at the customer's store's path between a destroy's two looks - to a true store of that
    very customer, moved elsewhere, so that what opens it would take it as its own - is refused at the act, named, and
    never opened; so are a link to nothing and a folder. A real file is opened under its lock and removed."""
    where = fx.sqlite_url(tmp_path)
    with store.open(where) as s:
        a = tenant_of(s, "Alpha organisation")
        own = fx.store_url(s, a)
    path, elsewhere = store._url(own).database, str(tmp_path / "elsewhere.db")
    os.rename(path, elsewhere)
    if what == "a folder":
        os.mkdir(path)
    else:
        os.symlink(elsewhere if what == "a link" else elsewhere + ".not-there", path)
    with open(elsewhere, "rb") as handle:
        before = handle.read()

    def acted():
        removed, left = [], []
        OPENED.clear()
        LOOKING[0] = True
        try:
            return removal._store_file_removed(own, a, removed, left), removed, None
        except store.StoreError as exc:
            return False, removed, str(exc)
        finally:
            LOOKING[0] = False
    done, removed, said = acted()
    assert (done, removed) == (False, []) and "not a real file" in said and "never followed" in said, said
    assert OPENED == [], OPENED
    assert os.path.lexists(path) and os.listdir(os.path.dirname(path)) == [os.path.basename(path)]
    with open(elsewhere, "rb") as handle:
        assert handle.read() == before
    os.rmdir(path) if what == "a folder" else os.unlink(path)
    os.rename(elsewhere, path)
    done, removed, said = acted()   # the hook hears an opening: the real file's
    assert (done, removed, said) == (True, [removal.STORE_FILE_SAID], None) and any(path in o for o in OPENED)
    assert not os.path.lexists(path)


# --- P-3: the closes in an opening refused, a making that fails, a making dropped ------------------------------------------

def failing_close(monkeypatch, wanted):
    """The engine made for the URL wanted (once): its close fails after it let go of what it held. The engines so
    made."""
    real, made = store._engine, []

    def engine_of(url_, *args, **kwargs):
        engine = real(url_, *args, **kwargs)
        if kwargs.get("customer") and wanted(url_) and not made:
            made.append(engine)
            dispose = engine.dispose

            def failed(*a, **k):
                dispose(*a, **k)
                raise RuntimeError("refused")
            engine.dispose = failed
        return engine
    monkeypatch.setattr(store, "_engine", engine_of)
    return made


def counted(s, tenant, made, caplog):
    """The close that failed said in the journal, naming no customer, and counted against its customer."""
    lines = journal(caplog, "raqib2.server.store")
    assert len(made) == 1 and s.unclosed() == 1 and s._unclosed_of.get(tenant) == 1, (made, s.unclosed(), lines)
    assert lines.count(store.LOG_UNCLOSED % "RuntimeError") == 1 and not any(tenant in line for line in lines), lines
    assert not s._closing


def test_an_opening_whose_form_is_refused_closes_through_the_counting_road(url, caplog, monkeypatch):
    """P-3 (Q-15): the customer's store marked by an act that did not end - its opening is refused for that, as before
    (not served, the reason said), though its engine's close fails, which is said and counted."""
    with store.open(url) as s:
        a = tenant_of(s, "Alpha organisation")
        own = fx.store_url(s, a)
    engine = store._engine(own)
    try:
        with engine.begin() as c:
            c.execute(store.update(store.SCHEMA).values(copying=store.MARK))
    finally:
        engine.dispose()
    caplog.set_level(logging.ERROR, logger="raqib2.server.store")
    made = failing_close(monkeypatch, lambda u: str(u) == str(own))
    with store.open(url) as s:
        if a not in s.not_served():
            with pytest.raises(store.NotServed):
                given(s, a)()
        assert s.not_served().get(a) == "marked", s.not_served()
        counted(s, a, made, caplog)


def test_a_making_that_fails_and_one_dropped_close_through_the_counting_road(url, caplog, monkeypatch):
    """P-3: the making of a customer's store fails - its own failure is what is raised, and its engine's failed close is
    said and counted; then, on a database server, the making dropped by the adding run again: the same."""
    caplog.set_level(logging.ERROR, logger="raqib2.server.store")
    with store.open(url) as s:
        tenant = store.new_tenant_id()

        def failing(*_a, **_k):
            raise store.StoreError("a made-up failure of the making")
        with monkeypatch.context() as m:
            made = failing_close(m, lambda u: True)
            m.setattr(store.metadata, "create_all", failing)
            with pytest.raises(store.StoreError) as refused:
                s.tenant_add(tenant, "Alpha organisation", AT)
        assert "a made-up failure of the making" in str(refused.value)
        counted(s, tenant, made, caplog)
    if store.kind(url) == "sqlite":
        return   # there a making is dropped by its file's removal: no engine is opened for it
    caplog.clear()
    with store.open(url) as s:
        row = s._directory.customer_row(tenant)
        assert row["state"] == store.BEING_MADE
        with monkeypatch.context() as m:
            made = failing_close(m, lambda u: True)
            s._made_removed(row)
        counted(s, tenant, made, caplog)
        assert s._directory.customer_row(tenant) is None


# --- P-4: README's words -----------------------------------------------------------------------------------------------

def test_readme_says_what_a_making_refused_for_another_s_database_leaves():
    with open(os.path.join(ROOT, "README.md"), encoding="utf-8") as handle:
        readme = " ".join(handle.read().split())
    for said in ("leaves its row as being made", "made again only with a database that is empty"):
        assert said in readme, said
