"""Raqib 2, ADR-0014 I-2 (P4.4b): a stop asked of the host watch by its service - a file in the watch's own home naming
the watch's own process number, looked at between two ticks; where it names this watch, the watch ends as at Ctrl-C
(its feeds closed, its state and its report written); an asking of another, or one that is not of its form, is never
obeyed: it is removed and said."""

import io
import json
import os
import subprocess
import sys
import threading
import time

import pytest

from raqib import host
from test_host import make_host

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def asking(path, pid, **more):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="ascii") as out:
        json.dump(dict({"v": 1, "pid": pid}, **more), out)
    if hasattr(os, "chmod"):
        os.chmod(path, 0o600)


def test_an_asking_of_this_watch_is_obeyed_once_and_removed(tmp_path):
    path = str(tmp_path / host.STOP_ASKED_NAME)
    asked = host.StopAsked(path, pid=4242)
    assert asked.look() is None and asked.said() == []   # none: nothing to obey, nothing said
    asking(path, 4242)
    why = asked.look()
    assert why == "its service asked it to end (%s)" % host.STOP_ASKED_NAME and not os.path.lexists(path)
    assert asked.look() is None and asked.said() == []   # once


@pytest.mark.parametrize("given, said", [
    ({"v": 1, "pid": 99}, "it names another watch (pid 99), not this one (pid 4242): an asking left by an earlier run"),
    ({"v": 2, "pid": 4242}, "it is not of its form"),
    ({"v": 1, "pid": True}, "it is not of its form"),
    ({"v": 1, "pid": 4242, "more": 1}, "it is not of its form"),
    ("not json", "it is not of its form"),
])
def test_an_asking_of_another_or_not_of_its_form_is_never_obeyed_and_is_removed_and_said(tmp_path, given, said):
    path = str(tmp_path / host.STOP_ASKED_NAME)
    with open(path, "w", encoding="ascii") as out:
        out.write(given if isinstance(given, str) else json.dumps(given))
    os.chmod(path, 0o600)
    asked = host.StopAsked(path, pid=4242)
    assert asked.look() is None and not os.path.lexists(path)
    words = asked.said()
    assert len(words) == 1 and said in words[0] and words[0].endswith("removed")


@pytest.mark.skipif(not hasattr(os, "geteuid"), reason="the owner and the modes of POSIX")
def test_on_posix_an_asking_another_may_write_or_a_link_is_never_obeyed(tmp_path):
    path = str(tmp_path / host.STOP_ASKED_NAME)
    asking(path, 4242)
    os.chmod(path, 0o622)
    asked = host.StopAsked(path, pid=4242)
    assert asked.look() is None and "not the watch's user's own alone" in asked.said()[0]
    asking(path, 4242)
    assert host.StopAsked(path, pid=4242, owner=os.geteuid() + 1).look() is None   # another's file
    target = str(tmp_path / "elsewhere.json")
    asking(target, 4242)
    os.symlink(target, path)
    asked = host.StopAsked(path, pid=4242)
    assert asked.look() is None and "cannot be opened" in asked.said()[0]
    assert not os.path.lexists(path) and os.path.exists(target)   # the link removed, never what it leads to


def test_the_loop_ends_at_an_asking_of_this_watch_as_at_ctrl_c_and_says_an_earlier_one(tmp_path, monkeypatch):
    w, clock = make_host(tmp_path, ["linux"] * 50, every=1)
    monkeypatch.setattr(host, "_sleep", lambda s: setattr(clock, "t", clock.t + s))
    path = os.path.join(host.host_dir(str(tmp_path / "home")), host.STOP_ASKED_NAME)
    asked = host.StopAsked(path, pid=4242)
    running = host.Running(w, None, w.notifier, None, True, {}, io.StringIO(), io.StringIO(), no_page=True,
                           asked=asked)
    w.port, w.url = {"warning": None}, None
    asking(path, 99)   # an asking of an earlier run: said, never obeyed
    looked = []

    def sleep(s):
        clock.t += s
        looked.append(clock.t)
        if len(looked) == 6:
            asking(path, 4242)   # this watch's own, while it runs
    monkeypatch.setattr(host, "_sleep", sleep)
    assert host.loop(running) is None
    out = running.out.getvalue()
    assert "an asking left by an earlier run" in out and "removed" in out
    assert out.rstrip().endswith("stopped (its service asked it to end (%s))" % host.STOP_ASKED_NAME)
    assert len(looked) == 6 and not os.path.lexists(path)   # looked at between two ticks, ended at once
    assert any("an asking left by an earlier run" in n for n in w.notes)
    text, _code = w.finish()
    assert "an asking left by an earlier run" in text   # a note of the report


def test_a_real_watch_asked_by_its_file_ends_closed_within_its_bound_and_writes_its_report(tmp_path):
    """The engine's own `watch --host --no-page`, as a service runs it, its home the test's: asked by the file naming
    its process number, it ends as at Ctrl-C, its state finished and its report written - within a bound of seconds,
    every wait bounded. No signal is sent."""
    home = str(tmp_path / "home")
    os.makedirs(home)
    env = dict(os.environ, HOME=home, USERPROFILE=home, LANG="C.UTF-8")
    env.pop("CI", None)
    child = subprocess.Popen([sys.executable, "-I", "-c", "import sys; sys.path[:0] = [sys.argv[1]]; "
                              "from raqib import cli; sys.exit(cli.main(sys.argv[2:]))", ROOT, "watch", "--host",
                              "--no-page", "--no-notify", "--every", "1"], env=env, cwd=home,
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    out = []
    reader = threading.Thread(target=lambda: out.append(child.stdout.read()), daemon=True)
    reader.start()
    try:
        state = os.path.join(host.host_dir(home), "rounds.jsonl.watch.json")
        end = time.monotonic() + 60
        while not os.path.exists(state) and child.poll() is None and time.monotonic() < end:
            time.sleep(0.2)
        assert os.path.exists(state), "the watch did not begin"
        began = time.monotonic()
        asking(os.path.join(host.host_dir(home), host.STOP_ASKED_NAME), child.pid)
        child.wait(30)
        took = time.monotonic() - began
    finally:
        if child.poll() is None:
            child.kill()
            child.wait(30)
    reader.join(30)
    said = out[0].decode("utf-8", "replace") if out else ""
    assert "stopped (its service asked it to end (%s))" % host.STOP_ASKED_NAME in said, said[-2000:]
    assert took < 15, took   # looked at every POLL_SECONDS between ticks: the service's bound (25 s) holds it
    with open(state, encoding="ascii") as handle:
        assert json.load(handle)["status"] == "finished"
    assert not os.path.lexists(os.path.join(host.host_dir(home), host.STOP_ASKED_NAME))


def test_an_asking_that_stays_is_said_once_for_its_reason_its_repeats_counted_and_bounded(tmp_path, monkeypatch):
    """P4.5b (ADR-0015 A-9, G-1): one not obeyed that cannot be removed is said once for that file and reason; each
    time it is found again after that is counted; at most STOP_ASKED_KEPT reasons are kept, the rest counted."""
    path = str(tmp_path / host.STOP_ASKED_NAME)
    asking(path, 99)
    asked = host.StopAsked(path, pid=4242)
    monkeypatch.setattr(asked, "_removed", lambda: "PermissionError")   # a home the watch may no longer write
    for _ in range(50):
        assert asked.look() is None
    words = asked.said()
    assert len(words) == 1 and "it could NOT be removed (PermissionError)" in words[0] and asked.counted() == 49
    assert asked.said() == []
    monkeypatch.setattr(host, "STOP_ASKED_KEPT", 2)
    for reason in ("OSError", "IsADirectoryError", "BlockingIOError"):   # past the bound: counted, not said
        monkeypatch.setattr(asked, "_removed", lambda reason=reason: reason)
        asked.look()
    assert len(asked.said()) == 1 and asked.counted() == 51 and len(asked.stuck) == 2   # 49, and two past it


def test_an_asking_not_obeyed_is_said_by_its_kind_and_never_by_an_owner_s_number(tmp_path):
    """P4.5b (ADR-0015 A-9, G-2): ADR-0015 decision 7 - no account's number leaves the machine."""
    path = str(tmp_path / host.STOP_ASKED_NAME)
    asking(path, 4242)
    asked = host.StopAsked(path, pid=4242, owner=987654)   # the file is not of this owner
    assert asked.look() is None
    words = asked.said()[0]
    assert "(another's)" in words and "987654" not in words and str(os.stat(str(tmp_path)).st_uid) not in words.split(
        "pid")[0]
