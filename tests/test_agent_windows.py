"""ADR-0010 decision 3, Amendments A-2 and B: on Windows the agent judges its home, its state file, its credential
and its code by their owner and list, and refuses to load as on Linux; a list that cannot be read is a refusal
(B-1); the account it runs as is trusted, compared whole (B-2); its code and the interpreter are judged whole at
`status` and at the service's start (B-3); a home it makes is given a list of its own, cut, before the server is
asked, and the credential is born inside it, judged, and removed where refused (B-4). Windows is set as the agent
reads its system and the lists it reads are given (tests/test_winlist.py's windows_seams) - the texts GitHub's
Windows machine printed, and some written here - so that every system's run reads this road; Windows' own reading
is read by the other tests on Windows (tests/test_winlist.py, and every test of the agent there)."""

import io
import os
import stat
import subprocess
import sys

import pytest

from raqib2 import agent, cli, service
from test_ingest import SERVER, alpha, clock, enrolled, make_token, wire   # noqa: F401
from test_winlist import (CUT, CUT_FILE_AFTER, MADE, OWN_SID, PROGRAM_DATA, PROGRAM_FILES, USERS_MODIFY, filled,
                          windows_seams)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
USERS_READ = USERS_MODIFY.replace("0x1301bf", "FR")   # the ordinary users may read, and no more
USERS_OWN = filled(CUT).replace("O:BA", "O:BU")
BENEATH = USERS_MODIFY.replace("(A;OICI;0x1301bf;;;BU)", "(A;OICIIO;0x1301bf;;;BU)")   # inherit-only, for beneath
FAULT = ("GetNamedSecurityInfoW answered 5",)


def fault(words=FAULT[0]):
    return (None, None, words)


def test_on_windows_the_agent_loads_where_its_lists_are_trusted_and_the_account_it_runs_as_is_one(
        alpha, clock, monkeypatch):
    cuts = []
    lists = windows_seams(monkeypatch, cuts=cuts)
    _g, token = make_token(alpha["client"])
    one, _events = enrolled(alpha["tmp"], alpha["app"], token)
    assert cuts == [(one.home, ("S-1-5-18", "S-1-5-32-544", OWN_SID))]   # B-4: made with a list of its own
    lists[one.path(agent.STATE)] = filled(CUT_FILE_AFTER)
    lists[one.home] = filled(CUT).replace("O:BA", "O:" + OWN_SID)   # B-2: its own account's
    again = agent.Agent(one.home)
    assert again.state["enrolled"] is True
    _code, said = again.status()
    assert not [line for line in said if agent.PROTECTION_NOT_JUDGED in line]
    assert agent.PROTECTION_NOT_JUDGED not in " ".join(agent.identity()["not read"])


@pytest.mark.parametrize("which, text", [
    ("home", USERS_MODIFY), ("home", USERS_READ), ("home", PROGRAM_DATA), ("home", USERS_OWN), ("home", MADE),
    ("home", BENEATH), ("home", BENEATH.replace("0x1301bf", "FR")), ("state", USERS_READ), ("state", USERS_MODIFY),
    ("credential", USERS_READ), ("service", USERS_MODIFY), ("home", "O:BAG:SYD:P(XA;;FA;;;BU)"),
    ("home", fault()), ("state", fault()), ("credential", fault("GetNamedSecurityInfoW answered 1314")),
])
def test_on_windows_a_home_or_a_file_others_may_write_or_read_or_whose_list_is_not_read_is_refused_in_words(
        alpha, clock, monkeypatch, capsys, which, text):
    lists = windows_seams(monkeypatch)
    _g, token = make_token(alpha["client"])
    one, _events = enrolled(alpha["tmp"], alpha["app"], token)
    with open(one.path(agent.SERVICE), "w", encoding="ascii") as handle:
        handle.write("{}")
    path = {"home": one.home, "state": one.path(agent.STATE), "credential": one.path(agent.CREDENTIAL),
            "service": one.path(agent.SERVICE)}[which]
    lists[path] = text if isinstance(text, tuple) else filled(text)
    if isinstance(text, tuple):   # B-1: a list that cannot be read is a refusal, with the system's code
        words = "could not have its owner and list read (%s)" % text[2]
    else:
        words = "is not protected: %s" % agent.winlist.judge(filled(text), secret=True, own=OWN_SID,
                                                             ours=which == "home", cut=which == "home")
    with pytest.raises(agent.Fault) as raised:
        agent.Agent(one.home)
    assert str(raised.value) == "%s %s: refused" % (path, words)
    capsys.readouterr()
    assert cli.main(["agent", "status", "--home", one.home]) == 2
    said = capsys.readouterr()
    assert said.err == "raqib2 agent status: refused: %s\n" % raised.value and said.out == ""


def test_on_windows_the_code_and_the_interpreter_are_judged_whole_at_status_and_not_at_every_load(
        alpha, clock, monkeypatch, tmp_path, capsys):
    lists = windows_seams(monkeypatch)
    _g, token = make_token(alpha["client"])
    one, _events = enrolled(alpha["tmp"], alpha["app"], token)
    top = tmp_path / "bundle"
    for rel in ("app/raqib2/agent.py", "app/__main__.py", "python/python.exe", "python/python313._pth"):
        (top / rel).parent.mkdir(parents=True, exist_ok=True)
        (top / rel).write_bytes(b"x")
    code = str(top / "app")
    monkeypatch.setattr(agent, "CODE", code)
    assert agent.code_folders() == [code, str(top / "python")]
    assert agent.code_judged() == 2 + 3 + 2   # the two folders and the five things beneath them
    lists[code] = PROGRAM_FILES   # the folder for programs: others read and execute our code, and no more
    assert agent.code_judged() == 7
    for rel, text in (("app/raqib2/agent.py", USERS_MODIFY), ("app/raqib2", BENEATH), ("python/python.exe",
                                                                                        USERS_MODIFY),
                      ("python", BENEATH), ("app", USERS_MODIFY)):
        path = str(top / rel)
        lists[path] = text
        agent.Agent(one.home)   # a load does not judge the code (B-3: at the service's start and at status)
        with pytest.raises(agent.Fault, match="^%s is not protected: its list lets BU" % path.replace("\\", "\\\\")):
            agent.Agent(one.home).status()
        capsys.readouterr()
        assert cli.main(["agent", "status", "--home", one.home]) == 2
        assert "raqib2 agent status: refused: %s is not protected" % path in capsys.readouterr().err
        lists[path] = filled(CUT)
    lists[str(top / "python" / "python.exe")] = fault()
    with pytest.raises(agent.Fault, match="could not have its owner and list read"):
        agent.code_judged()


def test_on_windows_the_home_is_made_cut_and_judged_before_the_server_is_asked(alpha, clock, monkeypatch, tmp_path):
    cuts = []
    windows_seams(monkeypatch, cuts=cuts)
    _g, token = make_token(alpha["client"])
    home = str(tmp_path / "a-home")
    asked = []
    inner = wire(alpha["app"])

    def checking(method, url, headers, body):
        asked.append(os.path.isdir(home) and cuts == [(home, ("S-1-5-18", "S-1-5-32-544", OWN_SID))])
        return inner(method, url, headers, body)
    one = agent.Agent(home, transport=checking)
    one.enrol(SERVER, token, name="alpha-laptop.example", events=str(tmp_path / "events.jsonl"))
    assert asked and all(asked)
    windows_seams(monkeypatch, own=None)   # B-2: the account it runs as not read: nothing is made
    other = str(tmp_path / "another-home")
    with pytest.raises(agent.Fault, match="the account this runs as could not be read \\(OpenProcessToken answered "
                                          "5\\): not made: refused"):
        agent.Agent(other, transport=checking).enrol(SERVER, token, name="beta.example")
    assert not os.path.lexists(other)
    windows_seams(monkeypatch)
    monkeypatch.setattr(agent, "MAKE_HOME", lambda path, accounts: "CreateDirectoryW answered 5")
    with pytest.raises(agent.Fault, match="could not be made with its list closed \\(CreateDirectoryW answered 5\\): "
                                          "nothing is made: refused"):
        agent.Agent(other, transport=checking).enrol(SERVER, token, name="beta.example")
    assert not os.path.lexists(other)   # D-11: made in the one call, or not at all


def test_on_windows_a_credential_refused_once_written_is_removed_and_its_withdrawal_said(alpha, clock, monkeypatch,
                                                                                      tmp_path):
    lists = windows_seams(monkeypatch)
    _g, token = make_token(alpha["client"])
    home = str(tmp_path / "a-home")
    lists[os.path.join(home, agent.CREDENTIAL)] = USERS_READ
    one = agent.Agent(home, transport=wire(alpha["app"]))
    with pytest.raises(agent.Fault) as raised:
        one.enrol(SERVER, token, name="alpha-laptop.example")
    assert str(raised.value).endswith("is not protected: %s: refused; %s" % (
        agent.winlist.judge(USERS_READ, secret=True, own=OWN_SID), agent.WITHDRAW))
    assert not os.path.lexists(os.path.join(home, agent.CREDENTIAL))
    assert not os.path.lexists(os.path.join(home, agent.STATE))


def test_on_windows_enrolment_refuses_a_home_others_may_write_before_any_credential_is_kept(monkeypatch, capsys,
                                                                                         tmp_path):
    home = str(tmp_path / "home-of-others")
    os.makedirs(home)
    windows_seams(monkeypatch, {home: PROGRAM_DATA})   # A-3: the folder for programs' data as it is, as a home
    assert cli.main(["agent", "enrol", "--server", "https://console.example", "--token", "t", "--home", home]) == 2
    assert "is not protected: its list lets BU" in capsys.readouterr().err
    assert os.listdir(home) == []


def test_on_windows_a_link_or_any_point_of_reparse_is_refused(alpha, clock, monkeypatch, tmp_path):
    windows_seams(monkeypatch)
    _g, token = make_token(alpha["client"])
    one, _events = enrolled(alpha["tmp"], alpha["app"], token)
    linked = str(tmp_path / "linked")
    os.symlink(one.home, linked, target_is_directory=True)
    with pytest.raises(agent.Fault, match="is a link or a point of reparse: refused"):
        agent.Agent(linked)
    real = os.lstat

    class Junction:   # what the system says of a junction or another point of reparse: its attribute
        def __init__(self, st):
            self.st_mode, self.st_file_attributes = st.st_mode, stat.FILE_ATTRIBUTE_REPARSE_POINT
    monkeypatch.setattr(os, "lstat", lambda path: Junction(real(path)) if path == one.home else real(path))
    with pytest.raises(agent.Fault, match="^%s is a link or a point of reparse: refused$" % one.home.replace(
            "\\", "\\\\")):
        agent.Agent(one.home)


def test_on_windows_the_service_s_start_judges_its_code_and_makes_and_judges_its_homes_and_refuses_a_list_unread(
        monkeypatch, tmp_path):
    cuts = []
    lists = windows_seams(monkeypatch, cuts=cuts)
    home = str(tmp_path / "service-home")
    service.Supervisor(home, out=io.StringIO()).prepare()
    assert cuts == [(folder, ("S-1-5-18", "S-1-5-32-544", OWN_SID)) for folder in (home, service.engine_home(home))]
    lists[service.engine_home(home)] = fault()   # B-1: the engine's home, whose list is not read: refused
    with pytest.raises(agent.Fault, match="could not have its owner and list read \\(GetNamedSecurityInfoW answered "
                                          "5\\): refused"):
        service.Supervisor(home, out=io.StringIO()).prepare()
    lists[service.engine_home(home)] = filled(CUT)
    lists[agent.CODE] = USERS_MODIFY   # B-3: the code, judged at the service's start
    with pytest.raises(agent.Fault, match="is not protected: its list lets BU"):
        service.Supervisor(home, out=io.StringIO()).prepare()


def test_agent_judge_says_a_thing_s_owner_and_list_and_its_answer(monkeypatch, capsys, tmp_path):
    there = str(tmp_path)
    lists = windows_seams(monkeypatch)
    assert cli.main(["agent", "judge", there, "--secret"]) == 0
    assert capsys.readouterr().out.splitlines() == [
        "raqib2 agent judge: the account this runs as: %s" % OWN_SID,
        "raqib2 agent judge: %s: its owner None, its owner and list as read: %s" % (there, filled(CUT)),
        "raqib2 agent judge: %s: accepted as a secret's" % there]
    lists[there] = USERS_READ
    assert cli.main(["agent", "judge", there]) == 0
    assert cli.main(["agent", "judge", there, "--secret"]) == 2
    assert capsys.readouterr().out.splitlines()[-1] == "raqib2 agent judge: %s is not protected: %s: refused" % (
        there, agent.winlist.judge(USERS_READ, secret=True, ours=True, own=OWN_SID))
    lists[there] = fault()
    windows_seams(monkeypatch, lists, own=None)
    assert cli.main(["agent", "judge", there]) == 2
    out = capsys.readouterr().out.splitlines()
    assert out[0] == ("raqib2 agent judge: the account this runs as: not read (OpenProcessToken answered 5): nothing "
                      "is widened for it")
    assert out[-1] == "raqib2 agent judge: %s could not have its owner and list read (%s): refused" % (there, FAULT[0])
    monkeypatch.setattr(agent, "SYSTEM", "posix")
    assert cli.main(["agent", "judge", there]) == 2
    assert "a thing's list is judged on Windows alone" in capsys.readouterr().err


def test_the_code_s_folder_is_the_folder_the_agent_is_imported_from_with_no_seam():
    # B-7: read by a child, where no test's seam reaches
    done = subprocess.run([sys.executable, "-c", "import raqib2, raqib2.agent as a; print(a.CODE); "
                                                 "print(raqib2.__file__)"], cwd=ROOT, capture_output=True, text=True,
                          timeout=60)
    assert done.returncode == 0 and done.stdout, done.stderr
    code, init = done.stdout.splitlines()
    assert code == os.path.dirname(os.path.dirname(os.path.abspath(init)))
    assert os.path.isfile(os.path.join(code, "raqib2", "agent.py"))


# --- ADR-0010 Amendment D (D-1, D-11) ---------------------------------------------------------------------------------

def test_on_windows_an_enrolment_that_fails_after_the_credential_was_issued_says_its_withdrawal_truly(
        alpha, clock, monkeypatch, tmp_path):
    # D-11: an OSError after the server issued the credential ends with the words of its withdrawal, never a traceback
    windows_seams(monkeypatch)
    _g, token = make_token(alpha["client"])
    home = str(tmp_path / "a-home")
    real = agent.write_private

    def failing(path, data):
        if path.endswith(agent.STATE):
            raise OSError(28, "no room")
        return real(path, data)
    monkeypatch.setattr(agent, "write_private", failing)
    with pytest.raises(agent.Fault) as raised:
        agent.Agent(home, transport=wire(alpha["app"])).enrol(SERVER, token, name="alpha-laptop.example")
    assert str(raised.value) == "the enrolment could not be kept (OSError); %s" % agent.WITHDRAW
    assert not os.path.lexists(os.path.join(home, agent.CREDENTIAL))
    monkeypatch.setattr(agent.os, "unlink", lambda path: (_ for _ in ()).throw(PermissionError(5, "no")))
    _g, token = make_token(alpha["client"])
    with pytest.raises(agent.Fault) as raised:
        agent.Agent(str(tmp_path / "b-home"), transport=wire(alpha["app"])).enrol(SERVER, token, name="b.example")
    assert agent.WITHDRAW_KEPT % (os.path.join(str(tmp_path / "b-home"), agent.CREDENTIAL), "PermissionError") in str(
        raised.value)


def test_any_fault_after_the_credential_was_issued_says_its_withdrawal_true_of_the_file(
        alpha, clock, monkeypatch, tmp_path):
    # G-8: not only Fault and OSError; and the words say whether the credential's file was ever written
    windows_seams(monkeypatch)
    _g, token = make_token(alpha["client"])
    real = agent.write_private

    def failing(path, data):
        if path.endswith(agent.CREDENTIAL):
            raise ValueError("a value not taken")
        return real(path, data)
    monkeypatch.setattr(agent, "write_private", failing)
    with pytest.raises(agent.Fault) as raised:
        agent.Agent(str(tmp_path / "c-home"), transport=wire(alpha["app"])).enrol(SERVER, token, name="c.example")
    assert str(raised.value) == "the enrolment could not be kept (ValueError); %s" % agent.WITHDRAW_UNWRITTEN


def test_on_windows_the_certificates_a_state_names_are_judged_at_every_load_and_never_relative(monkeypatch,
                                                                                             tmp_path):
    # D-1: whoever may write that file decides which console is trusted
    lists = windows_seams(monkeypatch)
    home, ca = str(tmp_path / "home"), str(tmp_path / "home" / "console-ca.pem")
    agent.home_made(home)
    with open(ca, "w") as handle:
        handle.write("-----BEGIN CERTIFICATE-----\n")
    state = {"server": SERVER, "name": "x.example", "ca": ca, "enrolled": True, "gaps": [], "cursor": None}
    agent.write_private(os.path.join(home, agent.STATE), __import__("json").dumps(state).encode("ascii"))
    assert agent.Agent(home).state["ca"] == ca
    lists[ca] = USERS_MODIFY
    with pytest.raises(agent.Fault, match="console-ca.pem is not protected: its list lets BU"):
        agent.Agent(home)
    lists.pop(ca)
    state["ca"] = "console-ca.pem"
    agent.write_private(os.path.join(home, agent.STATE), __import__("json").dumps(state).encode("ascii"))
    monkeypatch.chdir(home)
    with pytest.raises(agent.Fault, match="named by a path that is not whole"):
        agent.Agent(home)


def test_on_windows_a_code_folder_not_listed_is_refused_and_another_interpreter_said(monkeypatch, tmp_path):
    windows_seams(monkeypatch)
    folder = tmp_path / "app"
    folder.mkdir()

    def walk(top, onerror=None):
        onerror(PermissionError(5, "denied", str(folder / "beneath")))
        return iter(())
    monkeypatch.setattr(agent.os, "walk", walk)
    with pytest.raises(agent.Fault, match="beneath could not be listed \\(PermissionError\\): what is beneath it is "
                                          "not judged: refused"):
        agent.code_judged([str(folder)])
    monkeypatch.undo()
    monkeypatch.setattr(agent, "CODE", str(folder))
    monkeypatch.setattr(sys, "executable", str(tmp_path / "python" / "python.exe"))
    assert agent.interpreter_words() is None
    monkeypatch.setattr(sys, "executable", str(tmp_path / "elsewhere" / "python.exe"))
    assert agent.interpreter_words().startswith("the interpreter that runs this code (%s) is not the bundle's own"
                                                % sys.executable)


def test_a_home_whose_parent_is_not_there_is_refused_and_nothing_made(monkeypatch, tmp_path):
    # G-8: never a parent made with an inherited list
    windows_seams(monkeypatch)
    home = tmp_path / "missing" / "home"
    with pytest.raises(agent.Fault, match="the folder above it, .* is not there: nothing is made: refused"):
        agent.home_made(str(home))
    assert not (tmp_path / "missing").exists()
