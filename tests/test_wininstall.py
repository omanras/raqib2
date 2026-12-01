"""ADR-0010 decision 5, Amendments A-3 and C-4: `raqib2 agent install` and `raqib2 agent uninstall [--purge]` on
Windows, each step said in a line, what was made removed at the first that fails. Every system's run reads this road
with stand-ins: a made-up machine (its folders are the tests' own, its service manager tests/test_winsvc.py's), and
Windows as the agent reads its lists (tests/test_winlist.py's windows_seams)."""

import argparse
import os
import subprocess

import pytest

from raqib2 import bundle, cli, wininstall, winsvc
from test_winlist import OWN_SID, USERS_MODIFY, windows_seams
from test_winsvc import CLOSED, COMMAND, Manager, not_ours, services


class Machine:
    """A made-up Windows for the install: its folders for programs and their data are the test's own."""

    def __init__(self, tmp, manager=None, admin=True, machine="AMD64", system="nt", enrol=0):
        self.tmp, self.manager = tmp, manager or Manager()
        self.env = {"ProgramFiles": str(tmp / "pf"), "ProgramData": str(tmp / "pd")}
        for name in ("pf", "pd"):
            os.mkdir(str(tmp / name))
        self.admin_, self.machine_, self.system_, self.enrol = admin, machine, system, enrol
        self.top, self.made, self.runs, self.procs, self.shown = str(tmp / "bundle"), [], [], [], None
        for rel, data in (("python/python.exe", b"MZ"), ("python/python313._pth", b"python313.zip\n.\n"),
                          ("app/__main__.py", b"# entry\n"), ("app/raqib2/agent.py", b"# agent\n"),
                          ("README", b"readme\n")):
            path = os.path.join(self.top, *rel.split("/"))
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "wb") as handle:
                handle.write(data)
        bundle.write_sums(self.top)
        os.makedirs(os.path.join(self.top, "app", "raqib2", "__pycache__"))
        with open(os.path.join(self.top, "app", "raqib2", "__pycache__", "agent.pyc"), "wb") as handle:
            handle.write(b"cache")   # the interpreter's own cache: not listed, not copied

    def system(self):
        return self.system_

    def machine(self):
        return self.machine_

    def admin(self):
        return self.admin_

    def getenv(self, name):
        return self.env.get(name)

    def whole(self, text):
        return text if text and os.path.isabs(text) else None

    def command(self, code):
        return winsvc.command_for(self.shown or "C:\\Program Files\\Raqib2")

    def bundle(self):
        return self.top

    def make_closed(self, path):
        self.made.append(path)
        if os.path.lexists(path):
            return wininstall.ALREADY_EXISTS
        os.mkdir(path)
        return 0

    def services(self):
        return services(self.manager)

    def run(self, argv, timeout):
        self.runs.append(argv)
        return subprocess.CompletedProcess(argv, self.enrol, b"raqib2 agent enrol: enrolled as one", b"")

    def pause(self, seconds):
        pass

    def processes(self):
        return list(self.procs)


def args(*given):
    return cli.parser().parse_args(["agent"] + list(given))


def install(m, *given):
    said = []
    return wininstall.install(args("install", *given), m, said.append), said


def places(m):
    return os.path.join(m.env["ProgramFiles"], "Raqib2"), os.path.join(m.env["ProgramData"], "Raqib2")


def test_install_later_says_each_step_in_order_and_runs_the_service(monkeypatch, tmp_path):
    windows_seams(monkeypatch)
    m = Machine(tmp_path)
    code, said = install(m, "--later")
    program, state = places(m)
    assert code == 0, said
    assert [line.split(" ", 1)[0] for line in said] == ["1.", "2.", "3.", "4.", "5.", "5.", "5.", "5.", "5.", "6.",
                                                        "7.", "installed:"]
    assert said[1] == ("2. the places: the code %s (made); the state %s, made with its list closed (the system and "
                       "administrators alone) in the one call that made it" % (program, state))
    assert said[2] == ("3. the code: 4 files of the bundle's python/ and app/ copied under %s, each held to its "
                       "SHA256SUMS before and after; 1 files there that it does not name (the interpreter's caches) "
                       "are not copied" % program)
    assert said[3] == "4. the code judged whole from its new place: 7 things, none that another may write"
    assert said[9].startswith("6. the enrolment: not made (--later)")
    assert said[10] == ("7. the service started and read: running (pid 4242), a process of its own, automatic, the "
                        "account LocalSystem, ours yes")
    assert m.made == [state] and m.runs == []
    copied = sorted(os.path.relpath(os.path.join(b, n), program).replace(os.sep, "/") for b, _f, ns in
                    os.walk(program) for n in ns)
    assert copied == sorted(["app/__main__.py", "app/raqib2/agent.py", "python/python.exe", "python/python313._pth"])
    assert m.manager.service["command"] == COMMAND and m.manager.service["state"] == winsvc.RUNNING


def test_install_enrols_by_the_installed_agent_s_own_code_its_home_the_state(monkeypatch, tmp_path):
    windows_seams(monkeypatch)
    m = Machine(tmp_path)
    code, said = install(m, "--server", "https://console.example", "--token-file", "token", "--ca", "ca.pem")
    program, state = places(m)
    assert code == 0 and m.runs == [[os.path.join(program, "python", "python.exe"), os.path.join(program, "app"),
                                     "agent", "enrol", "--server", "https://console.example", "--token-file",
                                     "token", "--home", state, "--ca", "ca.pem"]]
    assert "6. the enrolment, by the installed agent's own code: raqib2 agent enrol: enrolled as one" in said


@pytest.mark.parametrize("given, words", [
    ((), "--server URL with --token-file FILE, or --later"),
    (("--later", "--ca", "x"), "--later enrols nothing"),
    (("--server", "https://console.example"), "--server with --token-file FILE"),
    (("--server", "https://console.example", "--token-file", "t", "--ca", "c", "--system-store"), "not both")])
def test_install_refuses_its_arguments_before_anything(given, words, monkeypatch, tmp_path):
    windows_seams(monkeypatch)
    m = Machine(tmp_path)
    code, said = install(m, *given)
    assert code == 2 and said[0].startswith("refused: ") and words in said[0] and said[-1] == "not installed"
    assert m.made == [] and m.manager.calls == []


@pytest.mark.parametrize("change, words", [
    ({"admin_": False}, "not run by an administrator"), ({"machine_": "ARM64"}, "this bundle is for x64"),
    ({"system_": "posix"}, "Windows alone"), ({"env": {"ProgramFiles": "/x"}}, "names ProgramData is not there"),
    ({"shown": "C:\\Program Files%PATH%\\Raqib2"}, "the service's command is refused")])
def test_install_refuses_the_system_the_rights_and_the_places_before_anything_is_made(change, words, monkeypatch,
                                                                                    tmp_path):
    windows_seams(monkeypatch)
    m = Machine(tmp_path)
    for key, value in change.items():
        setattr(m, key, value)
    code, said = install(m, "--later")
    assert code == 2 and words in said[-2] and said[-1] == "not installed"
    assert m.made == [] and m.manager.calls == [] and os.listdir(str(tmp_path / "pf")) == []


def test_a_state_s_folder_there_and_not_ours_is_refused_and_nothing_made(monkeypatch, tmp_path):
    lists = windows_seams(monkeypatch)
    m = Machine(tmp_path)
    program, state = places(m)
    os.mkdir(state)
    lists[state] = USERS_MODIFY
    code, said = install(m, "--later")
    assert code == 2 and said[-2].startswith("refused: %s is there already and is not ours (A-3): it is not "
                                             "protected" % state)
    assert os.path.isdir(state) and not os.path.lexists(program) and m.manager.calls == []
    lists[state] = CLOSED.replace("O:BA", "O:" + OWN_SID)   # nothing widened for the account the install runs as
    assert install(m, "--later")[0] == 2


def test_a_state_s_folder_judged_ours_is_taken_and_never_removed_at_a_later_failure(monkeypatch, tmp_path):
    lists = windows_seams(monkeypatch)
    m = Machine(tmp_path, enrol=1)
    program, state = places(m)
    os.mkdir(state)
    lists[state] = CLOSED
    code, said = install(m, "--server", "https://console.example", "--token-file", "t")
    assert code == 2 and "there already, judged ours (the system's and administrators' alone, cut): taken" in said[1]
    assert "refused: the installed agent's enrolment answered 1: raqib2 agent enrol: enrolled as one" in said
    assert os.path.isdir(state) and not os.path.lexists(program) and m.manager.service is None
    assert "undone: the service Raqib2Agent" in said and "undone: the code's folder %s" % program in said


def test_a_second_install_says_to_uninstall_first(monkeypatch, tmp_path):
    windows_seams(monkeypatch)
    m = Machine(tmp_path)
    assert install(m, "--later")[0] == 0
    code, said = install(m, "--later")
    assert code == 2 and said[-2] == "refused: %s is there already: uninstall first (`agent uninstall`)" % places(m)[0]


@pytest.mark.parametrize("step", ["a file differs", "the code refused", "read back differs", "not running"])
def test_at_the_first_step_that_fails_what_was_made_is_removed_and_said(step, monkeypatch, tmp_path):
    lists = windows_seams(monkeypatch)
    m = Machine(tmp_path)
    program, state = places(m)
    if step == "a file differs":
        with open(os.path.join(m.top, "app", "__main__.py"), "ab") as handle:
            handle.write(b"# changed\n")
    elif step == "the code refused":
        lists[os.path.join(program, "app", "raqib2", "agent.py")] = USERS_MODIFY
    elif step == "read back differs":
        m.manager.differ["account"] = "NT AUTHORITY\\LocalService"
    else:
        m.manager.starts = winsvc.START_PENDING
    code, said = install(m, "--later")
    assert code == 2 and said[-1] == "not installed"
    refused = [line for line in said if line.startswith("refused: ")]
    assert len(refused) == 1 and said.index(refused[0]) > 1
    assert refused[0].startswith({"a file differs": "refused: the bundle's app/__main__.py is not the file its "
                                                    "SHA256SUMS names",
                                  "the code refused": "refused: the code copied was refused by its judging",
                                  "read back differs": "refused: the service Raqib2Agent, read back, is not as asked",
                                  "not running": "refused: the service Raqib2Agent was not read as running"}[step])
    assert not os.path.lexists(program) and not os.path.lexists(state) and m.manager.service is None
    assert said[-2] == "undone: the state's folder %s" % state


def test_a_service_of_the_name_without_our_mark_stops_the_install_and_is_untouched(monkeypatch, tmp_path):
    windows_seams(monkeypatch)
    m = Machine(tmp_path, manager=Manager(there=not_ours()))
    code, said = install(m, "--later")
    assert code == 2 and "nothing of it is touched" in said[-2] and m.manager.calls == [] and m.made == []


def uninstall(m, *given):
    said = []
    return wininstall.uninstall(args("uninstall", *given), m, said.append), said


def test_uninstall_removes_the_service_and_the_code_and_leaves_the_state_then_purge_removes_it(monkeypatch,
                                                                                              tmp_path):
    lists = windows_seams(monkeypatch)
    m = Machine(tmp_path)
    program, state = places(m)
    assert install(m, "--later")[0] == 0
    lists[state] = CLOSED
    code, said = uninstall(m)
    assert code == 0 and said == [
        "1. the system: Windows, x64, run by an administrator", "2. the service Raqib2Agent: stopped",
        "2. the service Raqib2Agent: removed, and asked again: not there (1060)",
        "3. no process of ours is left running", "4. the code's folder %s: removed" % program,
        "5. the state's folder %s: left (its credential and the engine's record; --purge removes it)" % state,
        "uninstalled"]
    assert [call[1] for call in m.manager.calls][-2:] == ["stop", "delete"] and os.path.isdir(state)
    code, said = uninstall(m, "--purge")
    assert code == 0 and said[1:5] == [
        "2. the service Raqib2Agent: not there (1060)", "3. no process of ours is left running",
        "4. the code's folder %s: not there" % program, "5. the state's folder %s: removed (--purge)" % state]
    assert not os.path.lexists(state)


def test_uninstall_touches_nothing_of_a_service_not_ours_nor_removes_code_under_a_process_of_ours(monkeypatch,
                                                                                                 tmp_path):
    lists = windows_seams(monkeypatch)
    m = Machine(tmp_path)
    program, state = places(m)
    assert install(m, "--later")[0] == 0
    m.procs = [(77, os.path.join(program, "python", "python.exe")), (5, os.path.join(str(tmp_path), "other.exe"))]
    code, said = uninstall(m)
    assert code == 2 and said[-2] == "refused: processes of ours still run (pid 77): the code's folder is not removed"
    assert os.path.isdir(program)
    m.procs = []
    m.manager.service = not_ours()
    calls = len(m.manager.calls)
    code, said = uninstall(m, "--purge")
    assert code == 2 and "is not ours" in said[-2] and len(m.manager.calls) == calls and os.path.isdir(program)
    m.manager.service = None
    lists[state] = USERS_MODIFY
    code, said = uninstall(m, "--purge")
    assert code == 2 and said[-2].startswith("refused: %s is not judged ours" % state) and os.path.isdir(state)
    assert not os.path.lexists(program)


def test_the_bundle_s_two_commands_call_its_own_interpreter_and_hold_no_logic():
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    for name, word in (("install.cmd", "install"), ("uninstall.cmd", "uninstall")):
        with open(os.path.join(root, "packaging", "windows", name), "rb") as handle:
            assert handle.read() == b'@"%%~dp0python\\python.exe" "%%~dp0app" agent %s %%*\r\n' % word.encode()
    assert bundle.WINDOWS_COMMANDS == ("install.cmd", "uninstall.cmd")
    parsed = cli.parser().parse_args(["agent", "uninstall", "--purge"])
    assert isinstance(parsed, argparse.Namespace) and parsed.purge
