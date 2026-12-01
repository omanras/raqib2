"""The server's tests that hold a fact of POSIX (ADR-0001 D-6): collected on Linux alone, by the gate's list
(tools/gate.py, LINUX_ALONE), which says so in its own line on any other system. The server is not built for
Windows (ADR-0005). The server's key a file of its own, 0600 (ADR-0008): a key open wider is refused. (The tests of
`--db-file -` read a stream, no fact of POSIX: tests/test_cli_db_input.py, on every system - ADR-0001 E-4.)"""

import os
import stat

from raqib2 import cli
from test_server_web import clock, made, url   # noqa: F401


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
