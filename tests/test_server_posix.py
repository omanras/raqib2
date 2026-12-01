"""The server's tests that hold a fact of POSIX (ADR-0001 D-6): collected on Linux alone, by the gate's list
(tools/gate.py, LINUX_ALONE), which says so in its own line on any other system. The server is not built for
Windows (ADR-0005).

The store's URL given on the input already open (ADR-0005 A-2), as the install gives it - measured on Ubuntu 26.04
(2026-11-28): the install ran `server init --db-file /dev/stdin` as the service's own user, and opening that path
again was refused ("Permission denied"), so no store was made and no unit written. The server's key a file of its
own, 0600 (ADR-0008): a key open wider is refused."""

import os
import stat
import subprocess
import sys

from raqib2 import cli
from test_server_web import clock, made, url   # noqa: F401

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
