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

