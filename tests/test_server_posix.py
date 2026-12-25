"""The server's tests that hold a fact of POSIX (ADR-0001 D-6): collected on Linux alone, by the gate's list
(tools/gate.py, LINUX_ALONE), which says so in its own line on any other system. The server is not built for
Windows (ADR-0005). The server's key a file of its own, 0600 (ADR-0008): a key open wider is refused. (The tests of
`--db-file -` read a stream, no fact of POSIX: tests/test_cli_db_input.py, on every system - ADR-0001 E-4.)

ADR-0028 decision 3 (P14.1): the tests that need the lock of the console's judging folder, or its mode, are here, whole
as they were in tests/test_stores_p107.py (M-10), test_stores_p108.py (N-7, N-8), test_stores_p112.py (O-1) and
test_stores_p122.py (P-1): the lock is the module fcntl's, which Windows does not have - its import there kept two
files of tests from being loaded, and without it nothing in that folder is emptied or listed."""

import fcntl
import logging
import os
import stat
import threading
import types

import pytest

import server_fixtures as fx
from raqib2 import cli
from raqib2.server import installation, store, web, words
from test_server_web import clock, made, url   # noqa: F401
from test_stores_p102 import tenant_of
from test_stores_p108 import judging_with_one
from test_stores_p112 import journal, judging_state, not_held


def test_the_server_s_key_is_made_a_file_of_its_own_0600_and_a_key_open_wider_is_refused(url, tmp_path, clock,
                                                                                        capsys):
    s, _code, _application = made(url)
    try:
        path = tmp_path / "factor.key"
        assert cli.main(["server", "factor-key", "--make", str(path)]) == 0
        assert stat.S_IMODE(os.stat(str(path)).st_mode) == 0o600
        os.chmod(str(path), 0o644)
        capsys.readouterr()
        assert cli.main(["server", "run", "--db", url, "--factor-key", str(path)]) == 2
        assert "0600 at most" in capsys.readouterr().err
    finally:
        s.close()


# --- the lock of the judging folder, the system's own ---------------------------------------------------------

def test_the_emptying_holds_the_judging_folder_by_a_lock_kept_while_the_console_runs(tmp_path, caplog):
    """N-8: the lock is free - the folder is emptied, and the lock is kept: another cannot take it while this runs."""
    state, judging = judging_with_one(tmp_path)
    caplog.set_level(logging.INFO, logger="raqib2.server.web")
    with store.open(fx.sqlite_url(tmp_path)) as s:
        console = web.app(s, state=state).console
        assert os.listdir(judging) == [] and words.LOG_JUDGING_EMPTIED % 1 in journal(caplog)
        other = os.open(judging, os.O_RDONLY)
        try:
            with pytest.raises(BlockingIOError):
                fcntl.flock(other, fcntl.LOCK_EX | fcntl.LOCK_NB)
        finally:
            os.close(other)
        assert console is not None


def test_the_emptying_removes_nothing_where_another_console_holds_the_judging_folder(tmp_path, caplog):
    """N-8: another holds the folder's lock - nothing is emptied (its work in hand is left), and the journal says so."""
    state, judging = judging_with_one(tmp_path)
    other = os.open(judging, os.O_RDONLY)
    fcntl.flock(other, fcntl.LOCK_EX | fcntl.LOCK_NB)
    caplog.set_level(logging.INFO, logger="raqib2.server.web")
    try:
        with store.open(fx.sqlite_url(tmp_path)) as s:
            web.app(s, state=state)
    finally:
        os.close(other)
    assert os.listdir(judging) == ["raqib2-policy-in-hand"]
    lines = journal(caplog)
    assert words.LOG_JUDGING_HELD in lines and not any("emptied" in line for line in lines)


def test_the_first_judging_that_makes_the_folder_holds_it_by_its_lock_and_says_nothing(tmp_path, caplog):
    """O-1 (q-1, ruled in): no folder at the start - the first judging on a database server's road makes it and holds
    it by the lock, kept: another cannot take it; nothing is said."""
    state, judging = judging_state(tmp_path, made=False)
    caplog.set_level(logging.INFO, logger="raqib2.server.web")
    with store.open(fx.sqlite_url(tmp_path)) as s:
        a = tenant_of(s, "Alpha organisation")
        console = web.app(s, state=state).console
        assert console.judging_lock is None
        assert console.judging_place(a, None) == judging and console.judging_lock is not None
        other = os.open(judging, os.O_RDONLY)
        try:
            with pytest.raises(BlockingIOError):
                fcntl.flock(other, fcntl.LOCK_EX | fcntl.LOCK_NB)
        finally:
            os.close(other)
    assert not any(line.startswith(not_held("held")[:40]) for line in journal(caplog))


def test_a_judging_folder_another_console_holds_is_said_once_and_every_judging_goes_on(tmp_path, caplog):
    """O-1: another holds the folder's lock - three judgings each go on in it; the journal says so once."""
    state, judging = judging_state(tmp_path)
    other = os.open(judging, os.O_RDONLY)
    fcntl.flock(other, fcntl.LOCK_EX | fcntl.LOCK_NB)
    caplog.set_level(logging.INFO, logger="raqib2.server.web")
    try:
        with store.open(fx.sqlite_url(tmp_path)) as s:
            a = tenant_of(s, "Alpha organisation")
            console = web.app(s, state=state).console
            for _ in range(3):
                assert console.judging_place(a, None) == judging
            assert console.judging_lock is None
    finally:
        os.close(other)
    assert journal(caplog).count(not_held("held")) == 1, journal(caplog)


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


def test_the_console_empties_its_judging_folder_at_its_start_follows_no_link_and_says_how_many(tmp_path, caplog):
    """M-10 (Q-14): the installation's judging folder at the console's start - each real folder of the judge's name
    removed, a link of that name never followed and left, anything else left and named; how many removed is said."""
    state = tmp_path / "state"
    state.mkdir(mode=0o700)
    judging = os.path.join(installation.closed(str(state), make=True), web.Console.JUDGING)
    os.mkdir(judging, 0o700)
    for name in ("raqib2-policy-one", "raqib2-policy-two"):
        os.makedirs(os.path.join(judging, name, ".raqib"))
        with open(os.path.join(judging, name, ".raqib", "rule.yaml"), "wb") as handle:
            handle.write(b"id: MY-TF\n")
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    (elsewhere / "kept.txt").write_bytes(b"kept")
    os.symlink(str(elsewhere), os.path.join(judging, "raqib2-policy-link"))
    with open(os.path.join(judging, "note.txt"), "wb") as handle:
        handle.write(b"not the product's")
    caplog.set_level(logging.INFO, logger="raqib2.server.web")
    with store.open(fx.sqlite_url(tmp_path)) as s:
        tenant_of(s, "Alpha organisation")
        web.app(s, state=str(state))
    assert sorted(os.listdir(judging)) == ["note.txt", "raqib2-policy-link"]
    assert (elsewhere / "kept.txt").read_bytes() == b"kept"
    said_ = [r.getMessage() for r in caplog.records if r.name == "raqib2.server.web"]
    assert words.LOG_JUDGING_EMPTIED % 2 in said_
    assert words.LOG_JUDGING_STRANGER % "note.txt" in said_
    assert words.LOG_JUDGING_STRANGER % "raqib2-policy-link" in said_


def test_the_journal_says_a_folder_that_could_not_be_listed_in_its_own_words(tmp_path, caplog, monkeypatch):
    """N-7: the folder could not be listed - said in those words, never as not the service's alone."""
    state, judging = judging_with_one(tmp_path)
    real = os.listdir
    monkeypatch.setattr(os, "listdir", lambda path=".": (_ for _ in ()).throw(PermissionError("refused")) if
                        os.path.abspath(path) == os.path.abspath(judging) else real(path))
    caplog.set_level(logging.INFO, logger="raqib2.server.web")
    with store.open(fx.sqlite_url(tmp_path)) as s:
        web.app(s, state=state)
    monkeypatch.undo()
    lines = journal(caplog)
    assert words.LOG_JUDGING_UNLISTED % "PermissionError" in lines, lines
    assert not any("not the service's alone" in line for line in lines)
    assert os.listdir(judging) == ["raqib2-policy-in-hand"]


def test_the_journal_says_a_judging_folder_open_to_others_as_not_the_service_s_alone(tmp_path, caplog):
    """N-7: the folder open to others - said as not the service's alone, never as not listed; nothing removed."""
    state, judging = judging_with_one(tmp_path)
    os.chmod(judging, 0o755)
    caplog.set_level(logging.INFO, logger="raqib2.server.web")
    with store.open(fx.sqlite_url(tmp_path)) as s:
        web.app(s, state=state)
    lines = journal(caplog)
    assert words.LOG_JUDGING_UNJUDGED in lines and not any("could not be listed" in line for line in lines)
    assert os.listdir(judging) == ["raqib2-policy-in-hand"]


def test_a_judging_folder_that_could_not_be_opened_for_its_lock_is_said_once(tmp_path, caplog, monkeypatch):
    state, judging = judging_state(tmp_path)
    real = os.open

    def opening(path, flags, *args, **kwargs):
        if os.path.abspath(path) == os.path.abspath(judging) and flags & getattr(os, "O_DIRECTORY", 0):
            raise PermissionError("refused")
        return real(path, flags, *args, **kwargs)
    monkeypatch.setattr(os, "open", opening)
    caplog.set_level(logging.INFO, logger="raqib2.server.web")
    with store.open(fx.sqlite_url(tmp_path)) as s:
        a = tenant_of(s, "Alpha organisation")
        console = web.app(s, state=state).console
        for _ in range(3):
            assert console.judging_place(a, None) == judging
    monkeypatch.undo()
    assert journal(caplog).count(not_held("unopened", "PermissionError")) == 1, journal(caplog)
