"""ADR-0026 decision 3: the rails of the measure of a refused open (tests/measure_refusal.py), held without rights.
Nothing here opens a listener: the two calls of the interface are stood in for, and what reaches them is read. The
measure itself is run by a person as root, never by the gate. On a system that is not Linux the script refuses each
watch and each run in words, and that is what these tests read there."""

import os
import subprocess
import sys
import tempfile
import time

import pytest

import measure_refusal as mr
from conftest import ROOT, git_env

LINUX = sys.platform.startswith("linux")


@pytest.fixture
def own():
    folder = mr.OwnFolder()
    yield folder
    if os.path.isdir(folder.path):
        folder.remove()


@pytest.fixture
def marks(monkeypatch):
    """What reaches the interface's own call of a watch: (flags, mask, the folder's identity), nothing marked."""
    reached = []

    def stand_in(listener, flags, mask, handle):
        held = os.fstat(handle)
        reached.append((flags, mask, (held.st_dev, held.st_ino)))
    monkeypatch.setattr(mr, "_mark", stand_in)
    return reached


def link(target, path):
    """A link, on Linux; elsewhere every watch is refused before the path is looked at."""
    if LINUX:
        os.symlink(target, path)


def refused(own, path, marks):
    with pytest.raises(mr.Refused):
        mr.watch(own, -1, path, mr.OPENING)
    assert marks == []


def test_a_path_outside_its_own_folder_is_not_watched(own, marks, tmp_path):
    beside = own.path + "-beside"
    os.mkdir(beside)
    try:
        for path in (os.sep, os.path.dirname(own.path), str(tmp_path), beside, ROOT, "", ".",
                     os.path.join(own.path, os.pardir), os.path.join(own.path, "not-made")):
            refused(own, path, marks)
    finally:
        os.rmdir(beside)


def test_a_link_is_not_watched_wherever_it_leads(own, marks, tmp_path):
    inside = own.folder("inside")
    os.mkdir(os.path.join(str(tmp_path), "deeper"))
    for name, target in (("out", str(tmp_path)), ("root", os.sep), ("in", inside)):
        link(target, os.path.join(own.path, name))
        refused(own, os.path.join(own.path, name), marks)
    refused(own, os.path.join(own.path, "out", "deeper"), marks)


def test_its_own_folder_put_in_anothers_place_is_not_watched(own, marks):
    inside = own.folder("inside")
    moved = own.path + "-moved"
    os.rename(own.path, moved)
    try:
        os.makedirs(inside)
        refused(own, inside, marks)
        with pytest.raises(mr.Refused):
            own.remove()                    # nor is what it did not make removed
        assert os.path.isdir(inside)
        os.rmdir(inside)
        os.rmdir(own.path)
    finally:
        os.rename(moved, own.path)


def test_a_file_is_not_watched_and_no_other_event_is_asked_for(own, marks):
    path = own.file(own.folder("inside"), "one")
    refused(own, path, marks)
    for mask in (0, 0x40000000, mr.OPENING | 0x2):
        with pytest.raises(mr.Refused):
            mr.watch(own, -1, own.folder("inside"), mask)
    assert marks == []


def test_a_folder_it_made_is_watched_as_a_folder_and_never_as_a_mount_or_a_file_system(own, marks):
    inside = own.folder("inside")
    if not LINUX:
        return refused(own, inside, marks)
    mr.watch(own, -1, inside, mr.OPENING | mr.READING)
    (flags, mask, identity), = marks
    held = os.lstat(inside)
    assert identity == (held.st_dev, held.st_ino)
    assert flags == 0x1 | 0x8                               # added, and a folder alone
    assert flags & (0x10 | 0x100) == 0                      # no mount, no whole file system
    assert mask == mr.OPENING | mr.READING | 0x08000000     # with the events of what is in the folder


def test_the_bounds_are_as_ruled_and_a_number_past_them_is_refused():
    plain = mr.arguments(["first"])
    assert (plain.seconds, plain.stuck) == (mr.LISTEN_DEFAULT, mr.STUCK_DEFAULT) == (20.0, 1.0)
    assert mr.LISTEN_MOST == 60.0
    assert mr.STUCK_MOST + 2 * mr.MARGIN <= 2.0             # the guard's and the kernel's timer's own margins in it
    for words in (["--seconds", "60.1"], ["--seconds", "0"], ["--seconds", "-1"], ["--seconds", "nan"],
                  ["--stuck", "1.6"], ["--stuck", "0"], ["--stuck", "inf"], ["--opens", "0"], ["--opens", "100001"],
                  ["--queue", "100001"], ["--watches", "10001"], ["--forks", "100001"]):
        with pytest.raises(SystemExit) as stopped:
            mr.arguments(["first"] + words)
        assert stopped.value.code == 2
    assert mr.arguments(["first", "--seconds", "1", "--stuck", "0.1", "--opens", "1"]).opens == 1


def test_a_listening_past_the_bound_is_refused_before_anything_is_started(monkeypatch):
    monkeypatch.setattr(os, "fork", lambda: pytest.fail("a process was started"), raising=False)
    for seconds in (60.1, 0, -1, float("nan"), float("inf")):
        with pytest.raises(mr.Refused):
            mr.guarded(lambda line: None, seconds)


def test_the_guard_ends_what_does_not_end_itself():
    if not LINUX:
        with pytest.raises(mr.Refused):
            mr.guarded(lambda line: None, 0.3)
        return
    begun = time.monotonic()
    held = mr.guarded(lambda line: time.sleep(60), 0.3)
    assert held.finish() == mr.BY_THE_GUARD
    assert 0.25 <= time.monotonic() - begun < 10


def test_the_kernels_timer_ends_it_where_the_guard_is_gone():
    if not LINUX:
        return test_the_guard_ends_what_does_not_end_itself()
    begun = time.monotonic()
    held = mr.guarded(lambda line: time.sleep(60), 0.3)
    os.kill(held.guard, 9)
    assert held.finish() == mr.BY_ITS_TIMER
    assert 0.5 <= time.monotonic() - begun < 4


def test_what_ends_itself_is_not_ended_by_the_guard():
    if not LINUX:
        return test_the_guard_ends_what_does_not_end_itself()
    held = mr.guarded(lambda line: line.send(b"said"), 20.0)
    assert held.line.recv(16) == b"said"
    assert held.finish() == mr.BY_ITSELF


def test_an_event_that_is_not_of_its_own_children_is_let_go_at_once():
    answers, acted = [], []
    stranger, child = mr.Event(mr.OPENING, 9, 4000, None), mr.Event(mr.OPENING, 8, 5000, None)
    for own_children in ((), (5000,)):
        assert not mr.settle(stranger, own_children, acted.append, lambda event, word: answers.append((event, word)))
    assert (answers, acted) == ([(stranger, mr.ALLOW)] * 2, [])
    assert mr.settle(child, (5000,), acted.append, lambda event, word: answers.append((event, word)))
    assert acted == [child] and len(answers) == 2


def test_no_measure_starts_without_the_right_or_on_another_system(monkeypatch, capsys):
    monkeypatch.setattr(mr, "OwnFolder", lambda: pytest.fail("a folder was made"))
    monkeypatch.setattr(sys, "platform", "linux")
    monkeypatch.setattr(os, "geteuid", lambda: 1000, raising=False)
    assert mr.main(["all"]) == 2
    assert "root" in capsys.readouterr().err
    monkeypatch.setattr(os, "geteuid", lambda: 0, raising=False)
    monkeypatch.setattr(sys, "platform", "darwin")
    assert mr.main(["all"]) == 2
    assert "Linux" in capsys.readouterr().err


def test_its_folder_is_removed_whole_and_said(own, capsys):
    own.file(own.folder("inside"), "one")
    own.file(own.folder("inside"), "two")
    own.remove()
    said = capsys.readouterr().out
    assert "removed: the script's own folder, 1 folders and 2 files in it; still there: no" in said
    assert not os.path.exists(own.path) and tempfile.gettempdir() not in said


def test_nothing_else_of_the_tree_imports_or_runs_it():
    tracked = subprocess.run(["git", "-C", ROOT, "ls-files", "-z"], check=True, capture_output=True, env=git_env(),
                             timeout=300).stdout.decode("utf-8").split("\0")
    held = []
    for path in tracked:
        if not path or path.startswith("docs/") or path.endswith(".md") or not os.path.isfile(os.path.join(ROOT, path)):
            continue
        with open(os.path.join(ROOT, path), "rb") as handle:
            if b"measure_refusal" in handle.read():
                held.append(path)
    assert sorted(held) in (["tests/measure_refusal.py", "tests/test_measure_refusal.py"], [])   # []: not yet added
    assert not os.path.basename(mr.__file__).startswith("test_")                       # nor is it collected by name
