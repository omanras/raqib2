"""Raqib 2, ADR-0014 decisions 3 and 7 (task P4.1): the real helper of the protected places (raqib/protected.py),
measured on the machine the tests run on, as root: fanotify through the C library, folder by folder. A child of the
test - this test's own Python, which only reads, writes, makes, renames and removes files in a temporary folder of
the test's - acts in a place and in a folder inside it, and the helper's lines must tell each act with the child's
number, the place's label and the path. Skipped, with the reason said, where the tests do not run as root on Linux,
or where the kernel refuses fanotify (the helper's own first line says why) - but where RAQIB_ROOT_TESTS=required is
in the environment (GitHub's Linux job, which runs them as root: ADR-0014 A-11, ADR-0006 E-4) a skip is a failure.
Every wait is bounded."""
import json
import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from raqib import procevents, protected  # noqa: E402

WAIT = 10.0   # seconds the test waits for the helper at most, each time

REQUIRED = "RAQIB_ROOT_TESTS"   # =required: these tests are asked as root, and a skip is a failure (A-11)


def skip(why):
    if os.environ.get(REQUIRED) == "required":
        pytest.fail("%s=required, and this test would be skipped: %s" % (REQUIRED, why))
    pytest.skip(why)


@pytest.fixture
def root():
    """Linux and root, or a skip with its reason (a failure where they are required)."""
    if not sys.platform.startswith("linux"):
        skip("the real helper of the protected places needs Linux: not run on %s" % sys.platform)
    elif os.geteuid() != 0:
        skip("the real helper of the protected places needs root (fanotify is the root's): not run here, so nothing"
             " of it is measured on this machine")


def client(places):
    line, kept, left = protected.places_line(places)
    assert not left
    c = protected.Client(line, argv=protected.command(path=[str(ROOT)] + sys.path))
    assert c.start() is None
    deadline = time.monotonic() + WAIT
    while True:
        got, why = c.ask(1.0)
        if why != procevents.STARTING and why != procevents.LATE or time.monotonic() > deadline:
            break
    if why == procevents.REFUSED:
        c.stop()
        skip("the kernel refused the helper here: %s" % c.refused)
    assert why is None, (why, c.ended_why)
    return c, got


def child(code, *args):
    """This test's own Python, run once to its end (bounded): its pid."""
    done = subprocess.run([sys.executable, "-I", "-c", code] + [str(a) for a in args], capture_output=True, text=True,
                          timeout=WAIT)
    assert done.returncode == 0, done.stderr
    return int(done.stdout.strip())


def gather(c, until, reaches):
    """Asks the helper until `until(reaches, answer)` holds or WAIT passes; the last answer."""
    deadline = time.monotonic() + WAIT
    got = None
    while time.monotonic() < deadline:
        got, why = c.ask(1.0)
        assert why in (None, procevents.LATE), why
        if got is not None:
            reaches += got["reaches"]
            if until(reaches, got):
                return got
        time.sleep(0.1)
    return got


def done(reaches, pid, path):
    return {d for r in reaches if r["pid"] == pid and r["path"] == path for d in r["done"]}


ACTS = """
import os, sys
place = sys.argv[1]
with open(os.path.join(place, "f.txt")) as f:
    f.read()
with open(os.path.join(place, "f.txt"), "a") as f:
    f.write("more")
open(os.path.join(place, "new.txt"), "w").close()
os.rename(os.path.join(place, "new.txt"), os.path.join(place, "kept.txt"))
os.remove(os.path.join(place, "kept.txt"))
with open(os.path.join(place, "inner", "g.txt"), "w") as f:
    f.write("inner")
with open(os.path.join(place, "inner", "g.txt")) as f:
    f.read()
os.rename(os.path.join(place, "inner", "g.txt"), os.path.join(place, "inner", "h.txt"))
os.remove(os.path.join(place, "inner", "h.txt"))
os.mkdir(os.path.join(place, "made"))
print(os.getpid())
"""
INSIDE = """
import os, sys
with open(os.path.join(sys.argv[1], "made", "deep.txt"), "w") as f:
    f.write("x")
print(os.getpid())
"""
OUTSIDE = """
import os, sys
with open(os.path.join(sys.argv[1], "other.txt"), "w") as f:
    f.write("x")
print(os.getpid())
"""


def test_e6_a_child_that_reads_writes_makes_renames_removes_in_a_place_and_a_folder_inside_is_told(tmp_path, root):
    place = tmp_path / "place"
    (place / "inner").mkdir(parents=True)
    (place / "f.txt").write_text("x", encoding="ascii")
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    c, first = client([{"label": "the place", "path": str(place)}])
    try:
        assert first["places"][0]["state"] == "watched" and first["places"][0]["folders"] == 2
        said = first["counts"]["said"]   # A-5: the helper raised its own limit of descriptors where it may
        assert len(said) == 1 and said[0].startswith("the limit of descriptors"), said
        limits = open("/proc/%d/limits" % c.proc.pid, encoding="ascii").read()
        line = [x for x in limits.splitlines() if x.startswith("Max open files")][0].split()
        assert line[3] == line[4], line   # soft == hard
        pid = child(ACTS, place)
        other = child(OUTSIDE, elsewhere)
        reaches = []
        p = str(place)

        def seen(rs, got):
            return {"made"} <= done(rs, pid, p + "/made") and got["counts"]["folders"] == 3
        got = gather(c, seen, reaches)
        assert {"opened", "read"} <= done(reaches, pid, p + "/f.txt")
        assert {"written", "closed after writing"} <= done(reaches, pid, p + "/f.txt")
        assert {"made", "renamed away"} <= done(reaches, pid, p + "/new.txt")
        assert {"renamed here", "removed"} <= done(reaches, pid, p + "/kept.txt")
        assert {"made", "renamed away"} <= done(reaches, pid, p + "/inner/g.txt")
        assert {"renamed here", "removed"} <= done(reaches, pid, p + "/inner/h.txt")
        assert {"made"} <= done(reaches, pid, p + "/made") and got["counts"]["folders"] == 3
        assert all(r["label"] == "the place" for r in reaches)
        assert not [r for r in reaches if r["pid"] == other or not r["path"].startswith(p)]   # nothing outside
        deep = child(INSIDE, place)   # in the folder made, once its mark is set (decision 3)
        gather(c, lambda rs, got: {"made", "written"} <= done(rs, deep, p + "/made/deep.txt"), reaches)
        assert {"made", "written"} <= done(reaches, deep, p + "/made/deep.txt")
        got, why = c.ask(WAIT)
        counts = got["counts"]
        assert counts["closed"] == counts["events"]["reads"] and counts["unread"] == {}   # every descriptor closed
        assert counts["lost"]["count"] == 0 and counts["beyond"] == {}
        fds = os.listdir("/proc/%d/fd" % c.proc.pid)
        assert len(fds) <= 8, fds   # its input, its output, its error, the two groups: no descriptor kept
    finally:
        assert c.stop() == []
    assert c.proc.poll() is not None   # stopping the watch's client stops the helper


RENAME = """
import os, sys
with open(sys.argv[1]) as f:
    f.read()
os.rename(sys.argv[1], sys.argv[1] + ".moved")
print(os.getpid())
"""


def test_e7_a_file_place_renamed_loses_its_marks_is_said_and_is_marked_again_when_it_is_back(tmp_path, root):
    lone = tmp_path / "lone.key"
    lone.write_text("secret", encoding="ascii")
    c, first = client([{"label": "a key", "path": str(lone)}, {"label": "not there", "path": str(tmp_path / "no")}])
    try:
        states = {p["label"]: p for p in first["places"]}
        assert states["a key"]["state"] == "watched" and states["a key"]["file"] is True
        assert states["not there"]["state"] == "not protected" and states["not there"]["why"] == "not there (ENOENT)"
        pid = child(RENAME, lone)
        reaches = []
        got = gather(c, lambda rs, got: any("renamed away" in r["done"] for r in rs), reaches)
        assert {"opened", "read"} <= {d for r in reaches if r["pid"] == pid for d in r["done"]}
        assert [r["path"] for r in reaches if "renamed away" in r["done"]] == [str(lone)]
        states = {p["label"]: p for p in got["places"]}
        assert states["a key"]["state"] == "not protected" and (states["a key"]["why"].startswith(
            "not there") or states["a key"]["why"].startswith("its marks were lost: it was renamed"))
        lone.write_text("again", encoding="ascii")
        got = gather(c, lambda rs, got: {p["label"]: p for p in got["places"]}["a key"]["state"] == "watched", [])
        assert {p["label"]: p for p in got["places"]}["a key"]["state"] == "watched"
    finally:
        assert c.stop() == []


WRITE = """
import os, sys
with open(sys.argv[1], "a") as f:
    f.write("x")
print(os.getpid())
"""


def test_e2_a3_a_place_through_a_link_is_not_protected_and_one_whose_folder_above_is_renamed_is_said(tmp_path, root):
    real = tmp_path / "real"
    real.mkdir()
    (tmp_path / "link").symlink_to(real)
    place = tmp_path / "above" / "place"
    place.mkdir(parents=True)
    (place / "f.txt").write_text("x", encoding="ascii")
    c, first = client([{"label": "through a link", "path": str(tmp_path / "link")},
                       {"label": "inside a link", "path": str(tmp_path / "link" / "x")},
                       {"label": "moved", "path": str(place)}])
    try:
        for p in first["places"][:2]:
            assert p["state"] == "not protected" and "link" in p["why"], p
        assert first["places"][2]["state"] == "watched" and first["counts"]["folders"] == 1
        # A-3: a folder above a place renamed - no mark lies above it, so nothing tells it - is said at the next asking
        (tmp_path / "above").rename(tmp_path / "away")
        got, why = c.ask(WAIT)
        state = got["places"][2]
        assert why is None and state["state"] == "not protected" and state["why"].startswith(protected.MOVED), state
        pid = child(WRITE, tmp_path / "away" / "place" / "f.txt")   # in the folder that moved out: no line of it
        seen = []
        got = gather(c, lambda rs, got: got["counts"]["not_seen"].get("moved", 0) + got["counts"]["outside"] > 0, seen)
        assert got["counts"]["not_seen"].get("moved", 0) + got["counts"]["outside"] > 0, got["counts"]
        assert not [r for r in seen if r["pid"] == pid]   # counted, never told
        place.mkdir(parents=True)   # its path leads to a folder again: marked at the next asking
        got, why = c.ask(WAIT)
        assert got["places"][2]["state"] == "watched" and got["places"][2]["folders"] == 1
    finally:
        assert c.stop() == []


def test_the_helpers_lines_are_its_protocols_and_a_bad_first_line_is_said(tmp_path):
    done_ = subprocess.run(protected.command(path=[str(ROOT)] + sys.path), input="read 1\n", capture_output=True,
                           text=True, timeout=WAIT)
    assert done_.returncode == 0
    assert json.loads(done_.stdout) == {"ready": protected.PREFIX + "the helper's first line was not its places",
                                        "v": 1}



# --- P13.4 (ADR-0027): refusing an agent's opening, the kernel's permission events asked for real -------------------
# The rails (decision 10; ADR-0026 decision 3), before any test: each such test watches only folders it made under its
# own temporary folder; the record it hands names children of its own alone, so every event of another process is let
# go; the helper and its listener run in a process group of their own, which a guard apart - a process that shares no
# code with the product - ends at its bound, or at once where this test's process is gone, and is armed before the
# helper is told of any place; a timer of the kernel's own ends the helper a moment later were the guard gone, and the
# listener ends with the helper (and by the product's own timer). Root alone; skipped, and counted, where it is not
# given.

RAIL_SECONDS = 25.0
OUR_GUARD = """
import os, select, signal, sys
group, seconds = int(sys.argv[1]), float(sys.argv[2])
held = os.pidfd_open(group)
sys.stdout.write("armed\\n")
sys.stdout.flush()
if select.select([sys.stdin], [], [], seconds)[0] and sys.stdin.readline() == "done\\n":
    sys.exit(0)
try:
    os.killpg(group, signal.SIGKILL)
except ProcessLookupError:
    pass
sys.exit(3)
"""
TIMED = "import signal; signal.setitimer(signal.ITIMER_REAL, %r); " % (RAIL_SECONDS + 1.0)
# P13.5 (A-3): the listener's guard is a process of a session of its own: the kernel's timer is on it too. It ends with
# the helper, which the test's guard ends, and ends the listener with it
GUARDED = protected.PATH_PROGRAM + "; import raqib.protected as p; p.GUARD_PROGRAM = %r + p.GUARD_PROGRAM; " % TIMED
MARKED = {"image": "claude", "exe": "/usr/local/bin/claude", "class": "candidate", "named": True, "benign": False,
          "named_by": "image claude is the catalog's claude", "claude_code": True}   # A-1: known by its mark


class Railed:
    """A real helper told of places refused, under the rails; finish() ends it and says how the guard ended."""

    def __init__(self, places, refused, prelude=""):
        self.guard = None
        line, _, left = protected.places_line(places, refused=refused)
        assert not left and line.startswith("refusing ")
        program = GUARDED + prelude + TIMED + protected.SERVE_PROGRAM
        argv = protected.command(path=[str(ROOT)] + sys.path)
        argv[argv.index("-c") + 1] = program
        self.c = protected.Client(line, argv=argv, popen=self.started)
        try:
            assert self.c.start() is None
        except BaseException:
            self.finish()
            raise

    def started(self, argv, **kw):
        proc = subprocess.Popen(argv, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                close_fds=True, start_new_session=True, **kw)
        self.guard = subprocess.Popen([sys.executable, "-I", "-c", OUR_GUARD, str(proc.pid), str(RAIL_SECONDS)],
                                      stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, start_new_session=True)
        if self.guard.stdout.readline() != "armed\n":   # no guard: nothing is asked of the kernel
            proc.kill()
            proc.wait()
            raise AssertionError("the test's guard was not armed")
        return proc

    def ask(self):
        got, why = self.c.ask(2.0)
        assert why in (None, procevents.STARTING, procevents.LATE), (why, self.c.refused, self.c.ended_why)
        return got

    def until(self, wanted, reaches=None):
        """Asks until wanted(the answer) holds; the answer. An assertion where WAIT passes first."""
        deadline, got = time.monotonic() + WAIT, None
        while time.monotonic() < deadline:
            got = self.ask()
            if got is not None:
                if reaches is not None:
                    reaches += got["reaches"]
                if wanted(got):
                    return got
            time.sleep(0.05)
        raise AssertionError("not within %g s: %r" % (WAIT, got))

    def refusing(self, held=()):
        """The place refused, whole, and the children given held by the listener: the answer that says so."""
        got = self.until(lambda got: got["places"][0].get("refusing") is not protected.NOT_YET)
        if got["places"][0]["refusing"] == protected.NOT_YET:
            got = self.until(lambda got: got["places"][0]["refusing"] != protected.NOT_YET)
        why = got["places"][0]["refusing"]
        if why is not True and why.startswith(protected.NOT_ASKED.partition("%s")[0]):
            skip("the kernel gives no permission events here: %s" % why)
        assert why is True, why
        self.hand(held)
        return self.until(lambda got: got["counts"]["refusing"]["held"] == len(held))

    def hand(self, children):
        key = (os.getpid(), "the test", "boot+1")
        members = {child.pid: [(key, child.start, 1, "python3")] for child in children}
        own = {os.getpid(), self.c.proc.pid}
        held, unsure = protected.held_now(members, {}, {}, own=own, trees={key: MARKED})
        assert set(held) == set(members) and not unsure
        assert self.c.hand(protected.held_line(held, own=own, left=RAIL_SECONDS))

    def finish(self):
        problems = self.c.stop() if hasattr(self, "c") else []
        ended = None
        if self.guard is not None:
            try:
                ended = self.guard.communicate("done\n", timeout=WAIT) and self.guard.returncode
            except (BrokenPipeError, subprocess.TimeoutExpired):
                ended = self.guard.poll()
        return problems, ended


CHILD = """
import os, subprocess, sys, time
for line in sys.stdin:
    what, path = line.rstrip("\\n").split(" ", 1)
    begun, said = time.monotonic(), "done"
    try:
        if what == "read":
            with open(path, "rb") as f:
                said = f.read().decode("ascii")
        elif what == "new":
            os.close(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL))
        elif what == "list":
            said = ",".join(sorted(os.listdir(path)))
        elif what == "fifo":
            os.close(os.open(path, os.O_RDONLY | os.O_NONBLOCK))
        elif what == "born":
            said = subprocess.run(["/bin/cat", path], capture_output=True, text=True).stdout or "nothing"
        elif what == "deep":
            said = subprocess.run(["/bin/sh", "-c", 'x=$(/bin/cat "$0"); echo "got $x"', path],
                                  capture_output=True, text=True).stdout.strip()
        elif what == "orphan":
            started = subprocess.run(["/bin/sh", "-c", '(sleep 0.3; /bin/cat "$0") & ', path], stdout=subprocess.PIPE,
                                     stderr=subprocess.DEVNULL, text=True)
            said = started.stdout or "nothing"
    except OSError as failed:
        said = "errno %d" % failed.errno
    print("%.6f %s" % (time.monotonic() - begun, said), flush=True)
"""


class Child:
    """A child of the test's own that opens what it is told to; each answer waited for within the test's bound."""

    def __init__(self):
        self.proc = subprocess.Popen([sys.executable, "-I", "-c", CHILD], stdin=subprocess.PIPE,
                                     stdout=subprocess.PIPE, bufsize=0)
        self.pid = self.proc.pid
        with open("/proc/%d/stat" % self.pid, "rb") as f:
            self.start = "boot+%s" % f.read().rpartition(b")")[2].split()[19].decode("ascii")

    def tell(self, what, path):
        self.proc.stdin.write(("%s %s\n" % (what, path)).encode("ascii"))

    def answer(self):
        """(what the child said, the seconds its act took)"""
        import select
        assert select.select([self.proc.stdout], [], [], WAIT)[0], "the child did not answer in time"
        took, _, said = self.proc.stdout.readline().decode("ascii").rstrip("\n").partition(" ")
        return said, float(took)

    def do(self, what, path):
        self.tell(what, path)
        return self.answer()[0]

    def waits(self, seconds):
        import select
        return not select.select([self.proc.stdout], [], [], seconds)[0]

    def end(self):
        self.proc.stdin.close()
        try:
            self.proc.wait(WAIT)
        except subprocess.TimeoutExpired:
            self.proc.kill()
            self.proc.wait()
        self.proc.stdout.close()


@pytest.fixture
def railed(root):
    """railed(places, refused, prelude="") -> a Railed; children() -> n children; each ended at the test's end, the
    helper first, and the test's guard found to have had nothing to do."""
    made, children = [], []

    class Rails:
        @staticmethod
        def helper(places, refused, prelude=""):
            made.append(Railed(places, refused, prelude))
            return made[-1]

        @staticmethod
        def children(n):
            children.extend(Child() for _ in range(n))
            return children[-n:]
    try:
        yield Rails
    finally:
        ends = [one.finish() for one in made]
        for child in children:
            child.end()
    assert ends == [([], 0)] * len(ends)   # ended by themselves, never by the rails


def make_place(tmp_path):
    place = tmp_path / "place"
    (place / "inner").mkdir(parents=True)
    (place / "f.txt").write_text("content", encoding="ascii")
    (place / "inner" / "g.txt").write_text("deeper", encoding="ascii")
    return place


def refusals(reaches):
    return [(r["pid"], r["path"]) for r in reaches if r["done"] == [protected.OPENING_REFUSED]]


EPERM = "errno 1"


def settled(h):
    """The listener's counts once two beats have passed: what was asked before is in them."""
    time.sleep(3 * protected.BEAT_SECONDS)
    return h.ask()["counts"]["refusing"]


def test_p134_an_agents_opening_is_refused_and_told_and_another_process_s_is_let_go(tmp_path, railed):
    """The smallest case, run first: one folder, one file, one child in the record and one that is not."""
    place = tmp_path / "place"
    place.mkdir()
    (place / "f.txt").write_text("content", encoding="ascii")
    agent, person = railed.children(2)
    h = railed.helper([{"label": "the place", "path": str(place)}], {"the place"})
    h.refusing([agent])
    assert agent.do("read", place / "f.txt") == EPERM and person.do("read", place / "f.txt") == "content"
    reaches = []
    got = h.until(lambda got: refusals(reaches) and got["counts"]["refusing"]["asked"] >= 2, reaches)
    (line,) = [r for r in reaches if "refused" in r]
    assert (line["pid"], line["label"], line["path"], line["kind"]) == (agent.pid, "the place", str(place / "f.txt"),
                                                                       "file")
    assert line["refused"] == {"tree": [os.getpid(), "the test", "boot+1"], "image": "python3", "depth": 1}
    assert protected.reach_ok(line) and line["program"] == protected.PROGRAM_OUTSIDE
    counts = got["counts"]["refusing"]
    assert (counts["refused"], counts["late"], counts["overflow"], counts["ended"], counts["unread"]) == (
        1, 0, 0, None, 0)
    # the one that watches told the person's child's reading, and none of the one refused: it never opened
    assert {"opened", "read"} <= done(reaches, person.pid, str(place / "f.txt"))
    assert not done(reaches, agent.pid, str(place / "f.txt")) - {protected.OPENING_REFUSED}
    h.hand([])   # the watch holds it no more: let go
    h.until(lambda got: got["counts"]["refusing"]["held"] == 0)
    assert agent.do("read", place / "f.txt") == "content"


def test_p134_what_is_refused_and_what_is_not_in_a_place_with_folders_inside(tmp_path, railed):
    place = make_place(tmp_path)
    os.mkfifo(place / "pipe")
    agent, person = railed.children(2)
    h = railed.helper([{"label": "the place", "path": str(place)}], {"the place"})
    h.refusing([agent])
    assert agent.do("read", place / "inner" / "g.txt") == EPERM
    assert agent.do("new", place / "new.txt") == EPERM and (place / "new.txt").stat().st_size == 0   # left: decision 4
    assert agent.do("list", place) == "f.txt,inner,new.txt,pipe"   # a listing is no file's opening: not asked
    # P13.5 (A-6): what the agent began since the record was handed is refused by its parents, read at the event; the
    # same program begun by the person is let go; one whose parent ended before it opened is not placed, and let go
    assert agent.do("born", place / "f.txt") == "nothing" and agent.do("deep", place / "f.txt") == "got"
    assert person.do("born", place / "f.txt") == "content" and person.do("deep", place / "f.txt") == "got content"
    assert agent.do("orphan", place / "f.txt") == "content"
    reaches = []
    h.until(lambda got: len([r for r in reaches if "refused" in r]) >= 4, reaches)
    born = [r for r in reaches if "refused" in r and r["pid"] != agent.pid]
    assert [r["refused"]["image"] for r in born] == ["cat", "cat"], born
    assert born[0]["refused"]["depth"] == 2 and born[1]["refused"]["depth"] in (3, 4), born   # a shell between, or two
    assert settled(h)["read"] >= 5
    # A-4: a folder removed from the place; a file made after it is refused as any other (that the file system gives it
    # the folder's number is not seen here: that is by the stand-in, tests/test_protected.py)
    (place / "short").mkdir()
    h.until(lambda got: got["places"][0]["folders"] == 3)
    (place / "short").rmdir()
    h.until(lambda got: got["places"][0]["folders"] == 2)
    (place / "later").write_text("later", encoding="ascii")
    assert agent.do("read", place / "later") == EPERM and person.do("read", place / "later") == "later"
    (place / "later").unlink()
    # a pipe with no writer: were the listener's own handle of it to wait, every opener would wait with it. This kernel
    # asks nothing about a pipe's opening, so an agent's is not refused; the count says that nobody was asked
    before = settled(h)["asked"]
    assert person.do("fifo", place / "pipe") == "done" and agent.do("fifo", place / "pipe") == "done"
    assert settled(h)["asked"] == before
    (place / "made").mkdir()
    h.until(lambda got: got["places"][0]["folders"] == 3)
    (place / "made" / "h.txt").write_text("made", encoding="ascii")
    deadline = time.monotonic() + WAIT
    while agent.do("read", place / "made" / "h.txt") != EPERM:   # once its mark is set
        assert time.monotonic() < deadline
        time.sleep(0.02)
    (place / "inner").rename(tmp_path / "out")   # moved out of the place: its mark stays with the kernel
    h.until(lambda got: got["places"][0]["folders"] == 2)
    while agent.do("read", tmp_path / "out" / "g.txt") != "deeper":
        assert time.monotonic() < deadline
        time.sleep(0.02)
    h.until(lambda got: got["counts"]["refusing"]["out"] == 1)   # P13.5 (A-4): held as out, and forgotten once removed
    (tmp_path / "out" / "g.txt").unlink()
    (tmp_path / "out").rmdir()
    got = h.until(lambda got: got["counts"]["refusing"]["out"] == 0)
    assert person.do("read", place / "f.txt") == "content" and got["counts"]["refusing"]["unread"] == 0
    assert got["places"][0]["refusing"] is True and got["counts"]["refusing"]["late"] == 0


def test_p134_d7_a_place_that_is_a_file_is_refused_and_the_helper_s_own_holding_of_it_asks_nothing(tmp_path, railed):
    lone = tmp_path / "lone.key"
    lone.write_text("secret", encoding="ascii")
    (tmp_path / "beside.txt").write_text("beside", encoding="ascii")
    (agent,) = railed.children(1)
    h = railed.helper([{"label": "a key", "path": str(lone)}], {"a key"})
    before = h.refusing([agent])["counts"]["refusing"]["asked"]
    for _ in range(5):   # each asking holds the place's path to its marked file (ADR-0014 A-3)
        got = h.ask()
    assert got["counts"]["refusing"]["asked"] == before == 0   # none of the helper's own came back to its listener
    assert agent.do("read", lone) == EPERM and agent.do("read", tmp_path / "beside.txt") == "beside"


def test_p134_a_listener_that_is_stuck_is_ended_by_the_guard_the_opener_goes_on_and_the_place_stays_watched(tmp_path,
                                                                                                          railed):
    import signal
    place = make_place(tmp_path)
    agent, person = railed.children(2)
    h = railed.helper([{"label": "the place", "path": str(place)}], {"the place"})
    listener = h.refusing([agent])["counts"]["refusing"]["listener"]
    assert listener not in (None, h.c.proc.pid) and agent.do("read", place / "f.txt") == EPERM
    os.kill(listener, signal.SIGSTOP)   # the helper's own listener, started by this test's helper: it answers no more
    begun = time.monotonic()
    person.tell("read", place / "f.txt")
    said, took = person.answer()
    assert said == "content" and time.monotonic() - begun < 3.0
    guard = protected.GUARD_LOOKS * protected.LOOK_SECONDS
    assert took < guard + 1.0, took   # held for the guard's bound at most, and a little of the machine's
    reaches = []
    got = h.until(lambda got: got["places"][0]["refusing"] is not True, reaches)
    assert got["places"][0]["refusing"] == protected.STOPPED_ANSWERING and got["places"][0]["state"] == "watched"
    assert got["counts"]["refusing"]["ended"] == protected.STOPPED_ANSWERING
    assert not os.path.exists("/proc/%d" % listener)
    assert agent.do("read", place / "f.txt") == "content"   # nobody is asked any more
    h.until(lambda got: {"opened", "read"} <= done(reaches, agent.pid, str(place / "f.txt")), reaches)   # it is told
    # P13.5 (A-3): the helper's own looks put off for good, so that the guard alone is left, in a session of its own,
    # which the watch's group's stopping does not reach: it ends a listener truly stopped all the same
    alone = railed.helper([{"label": "the place", "path": str(place)}], {"the place"},
                          prelude=protected.PATH_PROGRAM + "; import raqib.protected as p; p.GUARD_LOOKS = 10 ** 9; ")
    counts = alone.refusing([agent])["counts"]["refusing"]
    listener, guard_pid = counts["listener"], counts["guard"]
    assert os.getsid(guard_pid) == os.getsid(listener) == guard_pid != os.getsid(alone.c.proc.pid)
    assert agent.do("read", place / "f.txt") == EPERM
    os.kill(listener, signal.SIGSTOP)
    begun = time.monotonic()
    person.tell("read", place / "f.txt")
    said, took = person.answer()
    assert said == "content" and took < guard + 1.0 and time.monotonic() - begun < 3.0, took
    got = alone.until(lambda got: got["places"][0]["refusing"] is not True)
    assert got["places"][0]["refusing"] == protected.STOPPED_ANSWERING and got["places"][0]["state"] == "watched"
    deadline = time.monotonic() + WAIT
    while os.path.exists("/proc/%d" % listener):
        assert time.monotonic() < deadline
        time.sleep(0.02)


STUCK = ("; import time; from raqib import protected as p; p.Answerer._whose = lambda *a: time.sleep(60); "
         "sys.exit(p.main(['--answer']))")
# P13.5 (A-3): the guard is a process of its own: it, and the helper's own looks, are both put off for good
UNGUARDED = ("; import raqib.protected as p; p.GUARD_LOOKS = 10 ** 9; p.GUARD_PROGRAM = %r + p.PATH_PROGRAM + %r; " % (
    TIMED, "; from raqib import protected as p; p.GUARD_LOOKS = 10 ** 9; p.ANSWER_PROGRAM = p.PATH_PROGRAM + %r; "
    "sys.exit(p.main(['--guard']))" % STUCK))


def test_p134_with_the_guard_gone_the_kernel_s_timer_ends_a_listener_that_is_stuck(tmp_path, railed):
    place = make_place(tmp_path)
    (person,) = railed.children(1)
    h = railed.helper([{"label": "the place", "path": str(place)}], {"the place"},
                      prelude=protected.PATH_PROGRAM + UNGUARDED)
    h.refusing()
    said, took = (person.tell("read", place / "f.txt"), person.answer())[1]
    assert said == "content" and protected.ANSWER_SECONDS < took < protected.TIMER_SECONDS + 1.0, took
    got = h.until(lambda got: got["places"][0]["refusing"] is not True)
    assert got["places"][0]["refusing"] == protected.LISTENER_ENDED % protected.BY_TIMER


def test_p134_a_helper_ended_takes_its_listener_with_it_and_every_opening_goes_on(tmp_path, railed):
    place = make_place(tmp_path)
    (agent,) = railed.children(1)
    h = railed.helper([{"label": "the place", "path": str(place)}], {"the place"})
    listener = h.refusing([agent])["counts"]["refusing"]["listener"]
    assert agent.do("read", place / "f.txt") == EPERM
    h.c.proc.kill()   # this test's own helper, ended as no program can meet
    h.c.proc.wait(WAIT)
    deadline = time.monotonic() + WAIT
    while os.path.exists("/proc/%d" % listener):
        assert time.monotonic() < deadline
        time.sleep(0.02)
    assert agent.do("read", place / "f.txt") == "content"
