"""ADR-0026 decision 3: the rails of the measure of a refused open (tests/measure_refusal.py), held without rights.
Nothing here opens a listener: the two calls of the interface are stood in for, and what reaches them is read. The
measure itself is run by a person as root, never by the gate. On a system that is not Linux the script refuses each
watch and each run in words, and that is what these tests read there. Amendment A (A-2 to A-5, P13.2): the rails the
review named as loosenable are held here too, and the ends by the guard and by the kernel's timer rest on events: what
is ended never ends by itself, and HUNG alone is a number of seconds that fails a test."""

import contextlib
import json
import os
import select
import signal
import socket
import subprocess
import sys
import tempfile
import time
import types

import pytest

import measure_refusal as mr
from conftest import ROOT, git_env

LINUX = sys.platform.startswith("linux")
HUNG = 120   # ADR-0023 S-1: seconds after which a wait for an event that never came fails its test, and nothing else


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


def for_ever(_line):
    """Work that does not end by itself within any wait of these tests, whatever the line says: the guard, or the
    kernel's timer, ends it, or its test is red."""
    time.sleep(2 * HUNG)


def not_linux():
    with pytest.raises(mr.Refused):
        mr.guarded(for_ever, 0.3)


def test_the_guard_ends_what_does_not_end_itself(monkeypatch):
    """A-5: the timer's margin put past every wait here, so that the guard alone can end it, however slow the machine is
    to run it; never before its bound."""
    if not LINUX:
        return not_linux()
    monkeypatch.setattr(mr, "MARGIN", 10.0 * HUNG)
    begun = time.monotonic()
    held = mr.guarded(for_ever, 0.3)
    assert held.finish() == mr.BY_THE_GUARD
    assert 0.3 <= time.monotonic() - begun < HUNG


def test_the_kernels_timer_ends_it_where_the_guard_is_gone(monkeypatch):
    """A-5: the guard, whose own bound is a minute here, is ended by the test; the timer falls all the same."""
    if not LINUX:
        return not_linux()
    monkeypatch.setattr(mr, "MARGIN", 0.5 - mr.LISTEN_MOST)
    held = mr.guarded(for_ever, mr.LISTEN_MOST)
    os.kill(held.guard, signal.SIGKILL)
    begun = time.monotonic()
    assert held.finish() == mr.BY_ITS_TIMER
    assert time.monotonic() - begun < HUNG


def test_the_kernels_timer_is_set_a_moment_after_the_guards_bound_before_the_work_begins(monkeypatch):
    if not LINUX:
        return not_linux()
    order = []
    monkeypatch.setattr(mr.signal, "setitimer", lambda which, seconds: order.append([which, seconds]))
    held = mr.guarded(lambda line: line.send(json.dumps(order).encode("ascii")), 20.0)
    assert json.loads(held.line.recv(4096)) == [[signal.ITIMER_REAL, 20.0 + mr.MARGIN]] and 0 < mr.MARGIN <= 0.25
    assert held.finish() == mr.BY_ITSELF


def test_nothing_is_listened_to_where_the_guard_is_not_armed(monkeypatch, tmp_path):
    """A-5 (T-4): the guard is armed before the listening begins - one that ends without its word leaves the work never
    begun, both processes ended."""
    if not LINUX:
        return not_linux()
    mark = tmp_path / "begun"
    monkeypatch.setattr(mr, "_guard", lambda process, seconds, armed: os._exit(0))
    with pytest.raises(mr.Fault, match="the guard was not armed"):
        mr.guarded(lambda line: mark.write_text("listened"), 20.0)
    assert not mark.exists() and mr.OURS == []


def test_what_ends_itself_is_not_ended_by_the_guard():
    if not LINUX:
        return not_linux()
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


def test_elsewhere_than_on_linux_it_runs_nothing():
    """What each test of a process of the script's own reads elsewhere than on Linux: main() refuses, in words."""
    if not LINUX:
        assert mr.main(["all"]) == 2


class Reading:
    """A listener whose handle is a pipe's end: what it answers is read at the other, and nothing is listened to."""

    def __init__(self, monkeypatch, act, **plan):
        self.reads, writes = os.pipe()
        monkeypatch.setattr(mr, "_init", lambda flags: writes)
        self.listener = mr.Listener(None, dict(plan, act=act, children=[5000], folders=[], mask=mr.OPENING),
                                    types.SimpleNamespace(send=lambda data: None))

    def meets(self, mask, pid):
        event = mr.Event(mask, os.open(os.devnull, os.O_RDONLY), pid, None)
        self.listener.meet(event)
        return event

    def answered(self):
        os.set_blocking(self.reads, False)
        try:
            data = os.read(self.reads, 4096)
        except BlockingIOError:
            return []
        return [mr.RESPONSE.unpack_from(data, at) for at in range(0, len(data), mr.RESPONSE.size)]


ACTS = {"allow": {}, "deny": {"denied": [5000, 4000]}, "look": {}, "close": {}, "never": {},
        "hold": {"holding": 1, "stuck": 1.0}}


@pytest.mark.parametrize("act", sorted(ACTS))
@pytest.mark.parametrize("mask", [mr.OPENING, mr.READING], ids=["opening", "reading"])
def test_a_listener_lets_a_stranger_go_at_once_whatever_is_measured(monkeypatch, act, mask):
    """A-5 (T-4): Listener.meet itself, in every measure's own way: a stranger's event - one the plan would refuse too -
    is allowed there and then; nothing waits; and each event that waits went through settle."""
    if not LINUX:
        return test_elsewhere_than_on_linux_it_runs_nothing()
    settled, real = [], mr.settle
    monkeypatch.setattr(mr, "settle", lambda event, *rest: settled.append(event.pid) or real(event, *rest))
    one = Reading(monkeypatch, act, **ACTS[act])
    stranger = one.meets(mask, 4000)
    assert one.answered() == [(stranger.handle, mr.ALLOW)] and one.listener.waiting == []
    with pytest.raises(OSError):
        os.fstat(stranger.handle)                           # its handle closed with the answer
    child = one.meets(mask, 5000)
    assert settled == [4000, 5000]
    if act in ("never", "hold"):
        assert one.answered() == [] and one.listener.waiting == [child]
        again = one.meets(mask, 4000)                       # let go at once beside a child that waits
        assert one.answered() == [(again.handle, mr.ALLOW)] and one.listener.waiting == [child]
        os.close(child.handle)


def test_another_file_system_inside_its_own_folder_is_not_watched(own, marks, monkeypatch):
    """A-5 (T-4): a folder of another device inside the script's own - a mount made there - is refused."""
    inside = own.folder("inside", "deeper")
    number, real = os.lstat(own.folder("inside")).st_ino, os.fstat

    def elsewhere(handle):
        held = real(handle)
        return types.SimpleNamespace(st_dev=held.st_dev + 1, st_ino=held.st_ino) if held.st_ino == number else held
    with monkeypatch.context() as m:
        m.setattr(mr.os, "fstat", elsewhere)
        with pytest.raises(mr.Refused, match="another file system" if LINUX else "Linux"):
            mr.watch(own, -1, inside, mr.OPENING)
    assert marks == []


class Asked(Exception):
    """A listening was asked for: how long it would last is what the test reads; none is begun."""


@pytest.fixture
def script(monkeypatch):
    """A script of its smallest numbers, whose listenings are asked for and never begun (elsewhere than on Linux None:
    main() refuses there before a script is made)."""
    if not LINUX:
        yield None
        return
    made = mr.Script(mr.arguments(["all", "--times", "1", "--stuck", "0.5", "--seconds", "60", "--queue", "3",
                                   "--watches", "4"]))

    def guarded(_work, seconds):
        raise Asked(seconds)
    monkeypatch.setattr(mr, "guarded", guarded)
    yield made
    with contextlib.redirect_stdout(open(os.devnull, "w", encoding="ascii")):
        made.close()


def test_where_a_child_is_left_waiting_the_bound_is_the_short_one(script, monkeypatch):
    """A-5 (T-4): each road that leaves a child waiting gives the listening --stuck and the guard's margin, never
    --seconds; and a listening of such a kind asked for longer is refused before anything is begun."""
    if not LINUX:
        return test_elsewhere_than_on_linux_it_runs_nothing()
    path = script.own.file(script.own.folder("one"), "one")
    for act in ("never", "close"):
        for kind, mask in mr.KINDS:
            with pytest.raises(Asked) as asked:
                mr.one_waits(script, kind, mask, act, path, script.own.folder("one"))
            assert asked.value.args == (0.5 + mr.MARGIN,), (act, kind)
    monkeypatch.setattr(mr, "first", lambda *given: None)
    with pytest.raises(Asked) as asked:
        mr.waiting(script)
    assert asked.value.args == (0.5 + mr.MARGIN,)
    for act, more in (("never", {}), ("hold", {"holding": 1, "stuck": 0.5})):
        for seconds in (None, 60.0, 0.5 + mr.MARGIN + 0.01):
            with pytest.raises(mr.Refused):
                mr.Listening(script, [], mr.OPENING, [], act=act, seconds=seconds, **more)
    with pytest.raises(Asked) as asked:
        mr.Listening(script, [], mr.OPENING, [])            # where none is left waiting, --seconds
    assert asked.value.args == (60.0,)


class Queue:
    """Stands in for a listening of `bounds`: what it is asked, in order; `full` is whether its queue says so."""

    def __init__(self, script, folders, mask, children, full=True, **more):
        self.log.append(("begun", mask, len(folders)))
        self.script, self.full, self.begun, self.reads = script, full, {"listening": len(folders)}, 0

    def ask(self, do, **more):
        self.log.append((do,) + tuple(more[key] for key in ("mask", "on") if key in more))
        self.reads += do == "queued"
        return {"queued": (2 if self.full else 3) if self.reads == 1 else 0}

    def counts(self):
        return mr.collections.Counter({"told child": 2, "overflow": 1})

    def __enter__(self):
        return self

    def __exit__(self, *_failed):
        pass


@pytest.mark.parametrize("full", [True, False], ids=["the queue full", "the queue not full"])
def test_no_opening_is_watched_for_before_the_queue_is_known_to_be_full(script, monkeypatch, capsys, full):
    """A-5 (T-4): the queue is filled with events nobody waits on; the watch that asks is begun only after the queue
    said that it is full, and never where it did not."""
    if not LINUX:
        return test_elsewhere_than_on_linux_it_runs_nothing()
    log = []
    monkeypatch.setattr(Queue, "log", log, raising=False)
    monkeypatch.setattr(mr, "Listening", lambda *given, **more: Queue(*given, full=full, **more))
    monkeypatch.setattr(mr, "Child", lambda script: types.SimpleNamespace(
        pid=5000, must=lambda *given: log.append(("child", given[0])), tell=lambda *given: log.append(("opens",)),
        heard=lambda *given: {"told": "done", "ms": 0.1}, do=lambda *given: {"told": "done", "ms": 0.1},
        end=lambda: None))
    mr.bounds(script)
    assert log[:4] == [("begun", mr.CLOSED, 1), ("pause", True), ("child", "each_once"), ("queued",)], log
    watched = [at for at, each in enumerate(log) if each == ("watch", mr.OPENING)]
    assert watched == ([4] if full else []) and (("opens",) in log) is full, log
    assert ("was not reached, NOT measured" in capsys.readouterr().out) is not full


def test_the_systems_settings_are_read_and_said_as_read_and_no_bound_of_the_watches_is_reached(script, monkeypatch,
                                                                                               capsys):
    """A-4: the three settings printed, said as read and not measured, naming no place; the watches asked for are a
    tenth of what they say at most - what other listeners of the machine may need is not taken - and few where they
    cannot be read."""
    monkeypatch.setattr(mr, "settings", lambda: {"max_queued_events": 16384, "max_user_groups": 128,
                                                 "max_user_marks": None})
    mr.settings_said()
    said = capsys.readouterr().out
    assert "read and not measured" in said and "max_queued_events 16384" in said and "max_user_groups 128" in said
    assert "max_user_marks not read" in said and os.sep not in said
    assert [mr.watches_most(asked, marks) for asked, marks in (
        (1000, 68109), (10000, 68109), (1000, 8192), (1000, None), (50, None), (1000, 5))] == [
            1000, 6810, 819, 100, 50, 1]


@pytest.mark.parametrize("refused", [None, "ENOSPC"], ids=["none refused", "one refused"])
def test_where_a_watch_is_refused_no_more_is_asked_for_and_the_bound_is_not_said_to_be_unreached(script, monkeypatch,
                                                                                                capsys, refused):
    """Amendment B-3 (Q-1, W-3): other listeners of the user's may hold what is left of the bound: a watch refused is
    said as that, nothing is said of a bound never reached, and no watch is asked for after it - by the listener, which
    stops at the first, nor by any measure that would come after."""
    if not LINUX:
        return test_elsewhere_than_on_linux_it_runs_nothing()
    log = []

    class Refusing(Queue):
        def __init__(self, script, folders, mask, children, may_be_refused=False, **more):
            super().__init__(script, folders, mask, children, full=False, **more)
            if may_be_refused and refused:
                self.begun = {"listening": 3, "refused": refused}
    monkeypatch.setattr(Queue, "log", log, raising=False)
    monkeypatch.setattr(mr, "Listening", Refusing)
    monkeypatch.setattr(mr, "Child", lambda script: types.SimpleNamespace(pid=5000, must=lambda *given: None,
                                                                         end=lambda: None))
    monkeypatch.setattr(mr, "settings", lambda: {"max_user_marks": 40})
    if refused:
        with pytest.raises(mr.Fault, match="no more is asked for"):
            mr.bounds(script)
    else:
        mr.bounds(script)
    said = capsys.readouterr().out
    assert log[-1][0] == "begun" and "watches asked for by one listener: 4; held: %d; refused: %s." % (
        (3, "ENOSPC, and no more was asked for") if refused else (4, "none")) in said, said
    assert ("never reached" in said) is (refused is None), said
    assert ("whether that was the bound of a user's watches is not known" in said) is (refused is not None), said


def test_a_listener_stops_asking_at_the_first_watch_that_is_refused(own, monkeypatch):
    """B-3, in the listener itself: what it says it holds, and that no folder after the refused one was asked for."""
    asked, said = [], []
    monkeypatch.setattr(mr, "_init", lambda _flags: None)

    def watch(_own, _listener, path, _mask):
        asked.append(path)
        if len(asked) == 3:
            raise OSError(28, "a made-up refusal")
    monkeypatch.setattr(mr, "watch", watch)
    one = mr.Listener(own, {"act": "allow", "children": [], "folders": list("abcde"), "mask": mr.OPENING}, None)
    one.tell = lambda **given: said.append(given)
    one.run()
    assert asked == ["a", "b", "c"] and said == [{"listening": 2, "refused": "ENOSPC"}]


def test_the_settings_are_the_systems_own_three():
    held = mr.settings()
    assert sorted(held) == ["max_queued_events", "max_user_groups", "max_user_marks"]
    assert all(value is None or value > 0 for value in held.values())


def test_a_refused_open_s_content_is_read_whole_after_each_open_and_counted(script, monkeypatch, capsys):
    """A-3 (S-7): the content itself, at each open: where the third of four opens was let through and emptied the file,
    three were kept, and not four."""
    if not LINUX:
        return test_elsewhere_than_on_linux_it_runs_nothing()
    script.bounds.times = 4
    monkeypatch.setattr(mr, "KINDS", ())
    done = []

    class Child:
        pid = 5000

        def __init__(self, _script):
            pass

        def do(self, name, path, keep, flags):
            done.append(path)
            if flags & os.O_TRUNC:
                if sum(1 for each in done if each == path) == 3:
                    held = open(path, "rb").read()
                    with open(path, "wb"):
                        pass
                    kept.append(held)
                elif kept and os.path.getsize(path) == 0:
                    with open(path, "wb") as handle:        # as it was, so that each open is counted for itself
                        handle.write(kept[0])
            else:
                open(path, "xb").close()
            return {"told": "EPERM", "ms": 0.1}

        def end(self):
            pass
    kept, plans = [], []

    @contextlib.contextmanager
    def listening(_script, _folders, _mask, children, **more):
        plans.append(more)
        yield None
    monkeypatch.setattr(mr, "Child", Child), monkeypatch.setattr(mr, "Listening", listening)
    mr.refused(script)
    said = capsys.readouterr().out
    assert "content, read whole after each, is as it was: seen (3 of 4)" in said, said
    assert plans == [dict(act="deny", denied=[5000], free=[os.getpid()])]   # the script's own reading is no stranger's


def test_the_check_before_all_else_takes_a_reading_as_well_as_an_opening(script, monkeypatch, capsys):
    """A-3 (S-8): one of each, at each of the listener's two ends, before anything else is run."""
    if not LINUX:
        return test_elsewhere_than_on_linux_it_runs_nothing()
    asked = []

    def one_waits(_script, kind, _mask, act, _path, _folder):
        asked.append((kind, act))
        return {"told": "done", "ms": 1.0}, {"told": "done", "ms": 0.0}, mr.BY_ITSELF if act == "close" else (
            mr.BY_THE_GUARD)
    monkeypatch.setattr(mr, "one_waits", one_waits)
    mr.first(script)
    assert asked == [("opening", "close"), ("opening", "never"), ("reading", "close"), ("reading", "never")]


RUN = """
import os, sys
sys.path.insert(0, sys.argv[1])
import measure_refusal as mr
os.geteuid = lambda: 0

def standing(script, *given):
    mr.Child(script)
    script.own.file(script.own.folder("inside"), "one")
    os.write(2, b"ready")
    while True:
        mr.awaited(None, 600)
mr.first = standing
sys.exit(mr.main(["first"]))
"""


def read_whole(handle, seconds=HUNG, most=None):
    """Amendment C-1: what comes of a script's output until its end, or `most` bytes, within a bound of its own."""
    said, until = b"", time.monotonic() + seconds
    while most is None or len(said) < most:
        if not select.select([handle], [], [], max(0.0, until - time.monotonic()))[0]:
            pytest.fail("the script's output did not end within %d s; read: %r" % (seconds, said[-2000:]))
        part = os.read(handle.fileno(), 65536 if most is None else most - len(said))
        if not part:
            break
        said += part
    return said


@pytest.mark.parametrize("heard", [True, False], ids=["its output heard", "its output gone"])
@pytest.mark.parametrize("name", ["SIGHUP", "SIGTERM", "SIGINT", "SIGQUIT", "SIGUSR1", "SIGUSR2", "SIGALRM", "SIGXCPU"])
def test_a_signal_that_ends_it_leaves_nothing_behind_and_what_was_removed_is_said(tmp_path, name, heard):
    """A-2 (S-6): a hang-up as the others - given to its whole group, as a terminal that goes away gives it: the folder
    is removed with what is in it, though nobody is left to hear it said. The measure is stood in for: nothing is
    watched. Amendment B-2: the terminal's quit too, and every other signal that a program can meet."""
    if not LINUX:
        return test_elsewhere_than_on_linux_it_runs_nothing()
    number = getattr(signal, name)
    run = subprocess.Popen([sys.executable, "-c", RUN, os.path.dirname(mr.__file__)], stdout=subprocess.PIPE,
                           stderr=subprocess.PIPE, env=dict(os.environ, TMPDIR=str(tmp_path)),
                           start_new_session=True)
    try:
        assert read_whole(run.stderr, most=5) == b"ready"
        assert [each for each in os.listdir(str(tmp_path)) if each.startswith(mr.PREFIX)] != []
        if not heard:
            run.stdout.close()
        os.killpg(run.pid, number)
        os.killpg(run.pid, number)                          # and again, while it removes
        said = read_whole(run.stdout).decode("ascii") if heard else None
        code = run.wait(HUNG)
        left = os.listdir(str(tmp_path))
    finally:
        with contextlib.suppress(ProcessLookupError):
            os.killpg(run.pid, signal.SIGKILL)
        run.stderr.close()
        if heard:
            run.stdout.close()
    assert left == [] and code != 0, (left, code)
    if heard:
        assert "removed: the script's own folder, 1 folders and 1 files in it; still there: no" in said, said
        assert "STOPPED: by the signal %d" % number in said and code == 128 + number
        assert str(tmp_path) not in said


def test_c1_a_signal_that_came_just_before_a_wait_ends_that_wait_at_once(monkeypatch):
    """Amendment C-1 (S-9): what the system's own handler writes the moment a signal comes is there before the wait
    begins, and each of the script's waits waits for it too: for a child's word, a listening's word, a process's end, a
    guard's arming, and for nothing at all."""
    if not LINUX:
        return test_elsewhere_than_on_linux_it_runs_nothing()
    before = {number: signal.getsignal(number) for number in mr.ENDS}
    waits, real = [], select.select

    def selecting(reads, writes, others, left=None):
        got = real(reads, writes, others, 0 if mr.WOKEN[0] in reads else left)   # what is there as the wait begins
        waits.append((list(reads), got[0]))
        if got[0] == [mr.WOKEN[0]]:
            raise InterruptedError("the wait ended at once")
        return got
    ours, theirs = socket.socketpair(socket.AF_UNIX, socket.SOCK_SEQPACKET)
    child = types.SimpleNamespace(line=ours)
    process = subprocess.Popen([sys.executable, "-c", "import sys; sys.stdin.read()"], stdin=subprocess.PIPE)
    try:
        mr.met()
        signal.signal(signal.SIGUSR1, lambda *_given: None)     # met, and it ends nothing: what it wrote is left
        os.kill(os.getpid(), signal.SIGUSR1)
        monkeypatch.setattr(mr.select, "select", selecting)
        for wait in (lambda: mr.awaited(None, HUNG), lambda: mr.Child.heard(child), lambda: mr.ended(process.pid),
                     lambda: mr.Listening.hear(types.SimpleNamespace(held=child)), lambda: mr.awaited(ours)):
            with pytest.raises(InterruptedError):
                wait()
        assert len(waits) == 5 and all(mr.WOKEN[0] in reads for reads, _ready in waits)
        monkeypatch.setattr(mr.select, "select", real)
        begun = time.monotonic()
        assert mr.awaited(None, 0.05) is False and time.monotonic() - begun < HUNG   # it is taken, and the wait goes on
        theirs.send(b"word")
        assert mr.awaited(ours, HUNG) is True
    finally:
        for number, handler in before.items():
            signal.signal(number, handler)
        signal.set_wakeup_fd(-1)
        ours.close(), theirs.close()
        process.stdin.close()
        process.wait(HUNG)


def test_a_hang_up_a_person_set_aside_stays_set_aside_and_a_second_signal_cuts_nothing_short():
    """A-2's other side: started so that a hang-up is not heard (nohup), the run goes on to its own end; and once one
    signal was met no other is, so that the removal is whole."""
    if not LINUX:
        return test_elsewhere_than_on_linux_it_runs_nothing()
    before = signal.signal(signal.SIGHUP, signal.SIG_IGN)
    others = {number: signal.getsignal(number) for number in mr.ENDS if number != signal.SIGHUP}   # B-2: each it meets
    try:
        mr.met()
        assert signal.getsignal(signal.SIGHUP) is signal.SIG_IGN
        assert all(signal.getsignal(number) not in (signal.SIG_IGN, held) for number, held in others.items())
        with pytest.raises(SystemExit) as ended:
            signal.getsignal(signal.SIGTERM)(signal.SIGTERM, None)
        assert ended.value.code == 128 + signal.SIGTERM
        assert all(signal.getsignal(number) is signal.SIG_IGN for number in mr.ENDS)
    finally:
        signal.signal(signal.SIGHUP, before)
        for number, held in others.items():
            signal.signal(number, held)


STEPS = """
import contextlib, io, os, signal, sys
sys.path.insert(0, sys.argv[1])
import measure_refusal as mr
os.geteuid = lambda: 0
mr.machine = mr.settings_said = lambda: None

def first(script):          # a child ended and one left, a process under its guard ended: what the measures are made of
    script.own.file(script.own.folder("inside"), "one")
    mr.Child(script).end()
    mr.guarded(lambda line: line.recv(16), 60).finish()
    mr.Child(script)
mr.first, mr.MEASURES = first, {}
own = {code: name for name, code in (("main", mr.main.__code__), ("taken", mr.taken.__code__),
                                     ("Child.end", mr.Child.end.__code__), ("Held.finish", mr.Held.finish.__code__))}
usual = {number: signal.getsignal(number) for number in mr.ENDS}

def run(step):
    at, given = [0], []
    def trace(frame, event, _argument):
        if frame.f_code not in own:
            return None
        if event == "line" and not given and callable(signal.getsignal(signal.SIGTERM)):
            at[0] += 1
            if at[0] == step:
                given.append("%s, line %d" % (own[frame.f_code], frame.f_lineno))
                os.kill(os.getpid(), signal.SIGTERM)
        return trace
    said = io.StringIO()
    with contextlib.redirect_stdout(said):
        sys.settrace(trace)
        try:
            code = mr.main(["first"])
        except SystemExit as ended:
            code = ended.code
        finally:
            sys.settrace(None)
    for number, handler in usual.items():
        signal.signal(number, handler)
    return given, code, said.getvalue()

step = 0
while True:
    step += 1
    given, code, said = run(step)
    if not given:
        break
    left = [each for each in os.listdir(os.environ["TMPDIR"]) if each.startswith(mr.PREFIX)]
    with contextlib.suppress(ChildProcessError):
        left.append("a process: %s" % (os.waitpid(-1, os.WNOHANG),))
    if any(os.waitstatus_to_exitcode(status) == -signal.SIGKILL for status in mr.TAKEN.values()):
        left.append("a process waited for until its guard ended it")
    mr.TAKEN.clear()
    whole = "removed: the script's own folder" in said and "listenings ended: " in said
    if left or code != 143 or "STOPPED: by the signal 15" not in said or not (whole or "removed" not in said):
        print("at %s: code %s, left %s, said %r" % (given[0], code, left, said))
    elif whole:
        print("whole")
print("steps %d" % (step - 1))
"""


def test_a_signal_met_at_any_step_of_its_end_removes_the_folder_and_says_so(tmp_path):
    """Amendment B-2 (S-6): the two narrow moments - between the end of the measures and the end's own road, and between
    a child's end taken and its being known as taken - and every other step of main() and of a child's end: a signal
    given there, one run for each. The folder is removed, no process is left, and the words are whole. No listener is
    opened: the measure is stood in for, by what every measure is made of."""
    if not LINUX:
        return test_elsewhere_than_on_linux_it_runs_nothing()
    run = subprocess.run([sys.executable, "-c", STEPS, os.path.dirname(mr.__file__)], capture_output=True,
                         env=dict(os.environ, TMPDIR=str(tmp_path)), timeout=HUNG * 4)
    said = run.stdout.decode("ascii").splitlines()
    assert run.returncode == 0 and said, run.stderr.decode("utf-8", "replace")[-2000:]
    wrong = [line for line in said[:-1] if line != "whole"]
    assert wrong == [], "\n".join(wrong)
    assert said.count("whole") > 30 and said[-1].startswith("steps "), said[-1]   # each of them seen, and not a few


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
