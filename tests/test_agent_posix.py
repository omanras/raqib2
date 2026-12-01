"""The agent's judging of its folder and files by their POSIX owner, modes and links (ADR-0004 A-4) - a fact of
POSIX, collected on Linux alone by the gate's list (tools/gate.py, LINUX_ALONE; ADR-0001 D-6), which says so in its
own line on any other system. On Windows the agent judges them by their lists (ADR-0010 decision 3):
tests/test_agent_windows.py holds that, on every system, with the system set as the agent reads it (agent.SYSTEM)."""

import os

import pytest

from raqib2 import agent, cli
from test_ingest import alpha, clock, enrolled, make_token   # noqa: F401


def stat_mode(path):
    return os.stat(path).st_mode & 0o777


def test_the_agent_judges_its_home_and_files_by_owner_mode_and_link_at_every_load(alpha, clock, monkeypatch,
                                                                                 tmp_path):
    monkeypatch.setattr(agent, "SYSTEM", "posix")   # the system said, as the agent reads it (ADR-0001 D-6)
    assert agent.protection_judged() is True
    _g, token = make_token(alpha["client"])
    one, _events = enrolled(alpha["tmp"], alpha["app"], token)
    home = one.home
    for path, mode, widest in ((home, 0o750, "700"), (one.path(agent.STATE), 0o644, "600"),
                               (one.path(agent.CREDENTIAL), 0o640, "600")):
        good = os.stat(path).st_mode & 0o777
        os.chmod(path, mode)
        with pytest.raises(agent.Fault, match="open wider than %s" % widest):
            agent.Agent(home)
        assert cli.main(["agent", "status", "--home", home]) == 2
        os.chmod(path, good)
    linked = str(tmp_path / "linked")
    os.symlink(home, linked)
    with pytest.raises(agent.Fault, match="is a link"):
        agent.Agent(linked)
    real_uid = os.getuid()
    monkeypatch.setattr(os, "getuid", lambda: real_uid + 1)
    with pytest.raises(agent.Fault, match="not this user's own"):
        agent.Agent(home)
    monkeypatch.setattr(os, "getuid", lambda: real_uid)
    # a temporary file is made new and alone (ADR-0001 E-5): its name made known for this test, a link planted
    # there to a file elsewhere - an open that followed it, or took a file there, would write elsewhere
    elsewhere = tmp_path / "elsewhere"
    with open(one.path(agent.STATE), "rb") as handle:
        before = handle.read()
    monkeypatch.setattr(agent.secrets, "token_hex", lambda size: "ab" * size)
    planted = "%s.%s.new" % (one.path(agent.STATE), "ab" * 8)
    os.symlink(str(elsewhere), planted)
    with pytest.raises(FileExistsError):
        agent.Agent(home).save()
    assert not elsewhere.exists() and os.path.islink(planted)
    with open(one.path(agent.STATE), "rb") as handle:
        assert handle.read() == before   # the state file is whole, as it was
    os.unlink(planted)
    agent.Agent(home).save()
    assert not os.path.lexists(planted) and stat_mode(one.path(agent.STATE)) == 0o600
    for name in (agent.CREDENTIAL, agent.STATE):
        assert stat_mode(one.path(name)) == 0o600, name
    _code, said = agent.Agent(home).status()   # judged: nothing is said of a protection not judged
    assert agent.PROTECTION_NOT_JUDGED not in said
    assert agent.PROTECTION_NOT_JUDGED not in agent.identity()["not read"]
