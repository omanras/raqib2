"""The store's URL given on the input already open (ADR-0005 A-2), as the install gives it. The tests that read
that input as a file - a fact of POSIX - are in tests/test_server_posix.py, collected on Linux alone (ADR-0001
D-6); this one reads the install script, and runs on every system."""

import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)


def test_the_install_gives_the_url_on_the_open_input_and_names_no_path_of_it():
    text = open(os.path.join(ROOT, "packaging", "linux", "install-server.sh"), encoding="ascii").read()
    assert "--db-file -" in text and "/dev/stdin" not in text
