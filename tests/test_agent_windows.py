"""ADR-0010 decision 3, Amendment A-2: on Windows the agent judges its home, its state file, its credential and its
code's folder by their owner and list, and refuses to load as on Linux. Windows is set as the agent reads its system
(agent.SYSTEM) and the lists it reads are given (agent.READ_LIST) - the texts GitHub's Windows machine printed, and
one written here - so that every system's run reads this road; Windows' own reading is read by the other tests on
Windows (tests/test_winlist.py, and every test of the agent there)."""

import os
import stat

import pytest

from raqib2 import agent, cli
from test_ingest import alpha, clock, enrolled, make_token   # noqa: F401
from test_winlist import CUT, CUT_FILE_AFTER, PROGRAM_DATA, PROGRAM_FILES, USERS_MODIFY, filled

USERS_READ = USERS_MODIFY.replace("0x1301bf", "FR")   # the ordinary users may read, and no more
USERS_OWN = filled(CUT).replace("O:BA", "O:BU")


@pytest.fixture
def lists(monkeypatch):
    """Windows as the agent reads it; every path's list a cut folder's, but those a test names."""
    given = {}
    monkeypatch.setattr(agent, "SYSTEM", "nt")
    monkeypatch.setattr(agent, "READ_LIST", lambda path: (given.get(path, filled(CUT)), None))
    return given


def test_on_windows_the_agent_loads_where_its_lists_are_the_system_s_and_administrators_alone(alpha, clock, lists,
                                                                                            capsys):
    _g, token = make_token(alpha["client"])
    one, _events = enrolled(alpha["tmp"], alpha["app"], token)
    assert one.unjudged == [] and one.credential_judged is True
    lists[agent.CODE] = PROGRAM_FILES   # the folder for programs: others read and execute its code, no more
    lists[one.path(agent.STATE)] = filled(CUT_FILE_AFTER)
    again = agent.Agent(one.home)
    assert again.state["enrolled"] is True and again.unjudged == []
    code, said = again.status()
    assert not [line for line in said if agent.PROTECTION_NOT_JUDGED in line]
    assert agent.PROTECTION_NOT_JUDGED not in " ".join(agent.identity(unjudged=again.unjudged)["not read"])


@pytest.mark.parametrize("which, text, secret_alone", [
    ("home", USERS_MODIFY, False), ("home", USERS_READ, True), ("home", PROGRAM_DATA, False),
    ("home", USERS_OWN, False), ("state", USERS_READ, True), ("state", USERS_MODIFY, False),
    ("credential", USERS_READ, True), ("service", USERS_MODIFY, False), ("code", USERS_MODIFY, False),
    ("code", PROGRAM_DATA, False), ("home", "O:BAG:SYD:P(XA;;FA;;;BU)", False),
])
def test_on_windows_a_home_a_file_or_the_code_s_folder_others_may_write_or_read_is_refused_in_words(
        alpha, clock, lists, capsys, which, text, secret_alone):
    _g, token = make_token(alpha["client"])
    one, _events = enrolled(alpha["tmp"], alpha["app"], token)
    with open(one.path(agent.SERVICE), "w", encoding="ascii") as handle:
        handle.write("{}")
    path = {"home": one.home, "state": one.path(agent.STATE), "credential": one.path(agent.CREDENTIAL),
            "service": one.path(agent.SERVICE), "code": agent.CODE}[which]
    lists[path] = text
    words = agent.winlist.judge(text, secret=which != "code")   # the code's folder: no secret, others may read it
    assert words is not None and (agent.winlist.judge(text) is None) is secret_alone
    with pytest.raises(agent.Fault) as raised:
        agent.Agent(one.home)
    assert str(raised.value) == "%s is not protected as the agent's own: %s: refused" % (path, words)
    capsys.readouterr()
    assert cli.main(["agent", "status", "--home", one.home]) == 2
    assert capsys.readouterr().err == "raqib2 agent status: refused: %s\n" % raised.value


def test_on_windows_the_code_s_folder_may_be_read_by_others_and_a_secret_may_not(alpha, clock, lists):
    _g, token = make_token(alpha["client"])
    one, _events = enrolled(alpha["tmp"], alpha["app"], token)
    lists[agent.CODE] = USERS_READ
    assert agent.Agent(one.home).unjudged == []
    lists[one.home] = USERS_READ
    with pytest.raises(agent.Fault, match="BU \\(the ordinary users \\(S-1-5-32-545\\)\\) read data"):
        agent.Agent(one.home)


def test_on_windows_enrolment_refuses_a_home_others_may_write_before_any_credential_is_kept(lists, capsys,
                                                                                         tmp_path):
    home = str(tmp_path / "home-of-others")
    os.makedirs(home)
    lists[home] = PROGRAM_DATA   # A-3: the folder for programs' data as it is, taken as a home
    assert cli.main(["agent", "enrol", "--server", "https://console.example", "--token", "t", "--home", home]) == 2
    assert "is not protected as the agent's own: its list lets BU" in capsys.readouterr().err
    assert os.listdir(home) == []


def test_on_windows_a_link_or_any_point_of_reparse_is_refused(alpha, clock, lists, monkeypatch, tmp_path):
    _g, token = make_token(alpha["client"])
    one, _events = enrolled(alpha["tmp"], alpha["app"], token)
    linked = str(tmp_path / "linked")
    os.symlink(one.home, linked, target_is_directory=True)
    with pytest.raises(agent.Fault, match="is a link: refused"):
        agent.Agent(linked)
    real = os.lstat

    class Junction:   # what the system says of a junction or another point of reparse: its attribute
        def __init__(self, st):
            self.st_mode, self.st_file_attributes = st.st_mode, stat.FILE_ATTRIBUTE_REPARSE_POINT
    monkeypatch.setattr(os, "lstat", lambda path: Junction(real(path)) if path == one.home else real(path))
    with pytest.raises(agent.Fault, match="^%s is a link: refused$" % one.home.replace("\\", "\\\\")):
        agent.Agent(one.home)
