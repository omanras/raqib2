"""The store's URL given on the input already open (ADR-0005 A-2), as the install gives it.

Measured on Ubuntu 26.04 (2026-11-28): the install ran `server init --db-file /dev/stdin` as the service's own user,
and opening that path again was refused - "Permission denied" - so no store was made and no unit written. The input
is read as a stream, no fact of POSIX: these tests run on every system (ADR-0001 E-4), their child given what its
system needs to start a program.
"""

import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
# ADR-0001 E-4: what a system needs to start a program, carried into the child where this system has it - on Windows
# its root (without SYSTEMROOT a Python cannot get the random numbers it starts with), its drive and its folders of
# temporary files; on Linux none of them is set
STARTS = ("SYSTEMROOT", "SYSTEMDRIVE", "WINDIR", "TEMP", "TMP", "PATHEXT", "COMSPEC")


def child_env(environ=None):
    """The child's environment: PATH, PYTHONPATH (the tree and its engine), and of STARTS those this system has."""
    environ = os.environ if environ is None else environ
    env = {"PATH": environ.get("PATH", ""), "PYTHONPATH": os.pathsep.join([ROOT, os.path.join(ROOT, "engine")])}
    env.update((name, environ[name]) for name in STARTS if name in environ)
    return env


def init(tmp_path, *how, given=None):
    return subprocess.run([sys.executable, "-m", "raqib2.cli", "server", "init", "--unless-made",
                           "--organisation", "Example organisation", *how], input=given, capture_output=True,
                          cwd=ROOT, env=child_env(), timeout=120)


def test_the_url_is_read_from_the_input_already_open(tmp_path):
    url = "sqlite:///%s" % (tmp_path / "console.db")
    done = init(tmp_path, "--db-file", "-", given=(url + "\n").encode())
    assert done.returncode == 0, done.stderr.decode()
    assert (tmp_path / "console.db").exists()
    assert url not in done.stdout.decode() + done.stderr.decode()


def test_an_empty_input_is_refused_in_words(tmp_path):
    done = init(tmp_path, "--db-file", "-", given=b"")
    assert done.returncode == 2 and b"refused" in done.stderr, done.stderr.decode()


def test_the_child_is_given_what_each_system_needs_to_start_a_program():
    windows = {"PATH": "C:\\a", "SYSTEMROOT": "C:\\b", "TEMP": "C:\\c", "OTHER": "not carried"}
    env = child_env(windows)
    assert env["SYSTEMROOT"] == "C:\\b" and env["TEMP"] == "C:\\c" and "OTHER" not in env
    assert set(child_env({"PATH": "/usr/bin", "HOME": "/home/user"})) == {"PATH", "PYTHONPATH"}


def test_the_install_gives_the_url_on_the_open_input_and_names_no_path_of_it():
    text = open(os.path.join(ROOT, "packaging", "linux", "install-server.sh"), encoding="ascii").read()
    assert "--db-file -" in text and "/dev/stdin" not in text
