"""ADR-0024 Amendment G-2 (P13.5): the command that prints the installation's record says that it does not check the
record's chain. Its lines and its words about them are held by tests/test_stores_p133.py."""

import pytest

from raqib2 import cli


def test_the_command_says_that_it_does_not_check_the_chain_of_the_record_it_prints(capsys):
    with pytest.raises(SystemExit) as ended:
        cli.main(["server", "installation-record", "--help"])
    said = " ".join(capsys.readouterr().out.split())
    assert ended.value.code == 0 and "does NOT check the record's chain" in said, said
