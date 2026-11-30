"""The store's URL given on the input already open (ADR-0005 A-2), as the install gives it.

Measured on Ubuntu 26.04 (2026-11-28): the install ran `server init --db-file /dev/stdin` as the service's own
user, and opening that path again was refused - "Permission denied" - so no store was made and no unit written.
"""

import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)


def init(tmp_path, *how, given=None):
    return subprocess.run([sys.executable, "-m", "raqib2.cli", "server", "init", "--unless-made",
                           "--organisation", "Example organisation", *how], input=given, capture_output=True,
                          cwd=ROOT, env={"PATH": os.environ.get("PATH", ""), "PYTHONPATH": os.pathsep.join([ROOT, os.path.join(ROOT, "engine")])}, timeout=120)


def test_the_url_is_read_from_the_input_already_open(tmp_path):
    url = "sqlite:///%s" % (tmp_path / "console.db")
    done = init(tmp_path, "--db-file", "-", given=(url + "\n").encode())
    assert done.returncode == 0, done.stderr.decode()
    assert (tmp_path / "console.db").exists()
    assert url not in done.stdout.decode() + done.stderr.decode()


def test_an_empty_input_is_refused_in_words(tmp_path):
    done = init(tmp_path, "--db-file", "-", given=b"")
    assert done.returncode == 2 and b"refused" in done.stderr


def test_the_install_gives_the_url_on_the_open_input_and_names_no_path_of_it():
    text = open(os.path.join(ROOT, "packaging", "linux", "install-server.sh"), encoding="ascii").read()
    assert "--db-file -" in text and "/dev/stdin" not in text
