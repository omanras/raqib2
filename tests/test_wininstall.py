"""ADR-0010 decision 5, Amendments A-3, C-4 and D: `raqib2 agent install` and `raqib2 agent uninstall [--purge]` on
Windows, each step said in a line, what was made removed at the first that fails or at any end part way. Every
system's run reads this road with stand-ins: a made-up machine (its folders are the tests' own, its service manager
tests/test_winsvc.py's), and Windows as the agent reads its lists (tests/test_winlist.py's windows_seams)."""

import argparse
import json
import os
import subprocess

import pytest

from raqib2 import bundle, cli, service, wininstall, winsvc
from test_winlist import OWN_SID, USERS_MODIFY, windows_seams
from test_winsvc import CLOSED, COMMAND, Manager, not_ours, services

PEM = b"-----BEGIN CERTIFICATE-----\nMIIB\n-----END CERTIFICATE-----\n"
STATE_WINDOWS = "C:\\ProgramData\\Raqib2"


class Machine:
    """A made-up Windows for the install: its folders for programs and their data are the test's own."""

    def __init__(self, tmp, manager=None, admin=True, machine="AMD64", system="nt", enrol=0):
        self.tmp, self.manager = tmp, manager or Manager()
        self.env = {"ProgramFiles": str(tmp / "pf"), "ProgramData": str(tmp / "pd")}
        for name in ("pf", "pd"):
            os.mkdir(str(tmp / name))
        self.admin_, self.machine_, self.system_, self.enrol = admin, machine, system, enrol
        self.top, self.made, self.runs, self.procs, self.unread, self.shown = str(tmp / "bundle"), [], [], [], 0, None
        self.on_run, self.code_ = None, None
        self.run_values, self.run_calls = {}, []   # ADR-0015 C-3: the machine's Run key, as the system holds it
        for rel, data in (("python/python.exe", b"MZ"), ("python/pythonw.exe", b"MZ"),
                          ("python/python313._pth", b"python313.zip\n.\n"),
                          ("app/__main__.py", b"# entry\n"), ("app/raqib2/agent.py", b"# agent\n"),
                          ("README", b"readme\n")):
            path = os.path.join(self.top, *rel.split("/"))
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "wb") as handle:
                handle.write(data)
        bundle.write_sums(self.top)
        os.makedirs(os.path.join(self.top, "app", "raqib2", "__pycache__"))
        with open(os.path.join(self.top, "app", "raqib2", "__pycache__", "agent.pyc"), "wb") as handle:
            handle.write(b"cache")   # not listed: not copied

    def system(self):
        return self.system_

    def machine(self):
        return self.machine_

    def admin(self):
        return self.admin_

    def getenv(self, name):
        return self.env.get(name)

    def registry(self, key, value):   # G-4: the system's registry names what the environment names, unless told
        name = {"ProgramFilesDir": "ProgramFiles", "ProgramData": "ProgramData"}[value]
        given = getattr(self, "registry_", {}).get(name)
        return given if given is not None else (self.env.get(name), wininstall.REG_SZ)

    def system_drive(self):   # ADR-0010 I-2: the drive of the system's own folder, by the system's call
        if getattr(self, "drive_", None) is not None:
            raise OSError(self.drive_)
        return str(self.tmp)

    def ours(self, path):
        return getattr(self, "ours_", None)

    def whole(self, text):
        return text if text and os.path.isabs(text) else None

    def command(self, code, state):
        return winsvc.command_for(self.shown or "C:\\Program Files\\Raqib2", STATE_WINDOWS)

    def status(self, code):   # ADR-0015 C-3: the command as the machine's own folders make it
        return wininstall.status_command(self.shown or "C:\\Program Files\\Raqib2")

    def run_value(self, name):
        self.run_calls.append(("read", name))
        return self.run_values.get(name)

    def run_value_set(self, name, data):
        self.run_calls.append(("set", name))
        if getattr(self, "set_differs", None) is not None:
            data = self.set_differs
        self.run_values[name] = (data, wininstall.REG_SZ)

    def run_value_removed(self, name):
        self.run_calls.append(("remove", name))
        if getattr(self, "remove_fails", False):
            return
        if name not in self.run_values:
            raise FileNotFoundError(name)
        del self.run_values[name]

    def bundle(self):
        return self.top

    def code(self):
        return self.code_ or os.path.join(self.top, "app")

    def pid(self):
        return 1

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
        if self.on_run:
            self.on_run()
        return subprocess.CompletedProcess(argv, self.enrol, b"raqib2 agent enrol: enrolled as one", b"")

    def pause(self, seconds):
        pass

    def processes(self):
        return list(self.procs), self.unread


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
                                                        "7.", "8.", "installed:"]
    assert said[1] == ("2. the places: the code %s (made); the state %s, made with its list closed (the system and "
                       "administrators alone) in the one call that made it" % (program, state))
    assert said[2] == ("3. the code: 5 files of the bundle's python/ and app/ copied under %s, each held to its "
                       "SHA256SUMS before and after; 1 files there that the bundle's list does not name are not "
                       "copied; the install's mark written (raqib2-install.txt)" % program)
    assert said[3] == ("4. the code judged whole from its new place, as the service will - the system and "
                       "administrators alone: 8 things, none that another may write")
    assert said[9].startswith("6. the enrolment: not made (--later)") and "--events " in said[9]
    assert said[10] == ("7. the service started and read: running (pid 4242), a process of its own, automatic, the "
                        "account LocalSystem, ours yes")
    assert m.made == [state] and m.runs == []
    copied = sorted(os.path.relpath(os.path.join(b, n), program).replace(os.sep, "/") for b, _f, ns in
                    os.walk(program) for n in ns)
    assert copied == sorted(["app/__main__.py", "app/raqib2/agent.py", "python/python.exe", "python/python313._pth",
                             "python/pythonw.exe", "raqib2-install.txt"])
    with open(os.path.join(program, "raqib2-install.txt"), encoding="ascii") as handle:
        assert handle.read().startswith("raqib2-agent/1 Raqib2Agent installed by raqib2 ")
    assert m.manager.service["command"] == COMMAND and m.manager.service["state"] == winsvc.RUNNING
    assert COMMAND.endswith(' agent service run --home "C:\\ProgramData\\Raqib2"')   # D-8: its home in its command


def test_install_enrols_with_a_copy_of_the_console_s_certificates_in_the_state(monkeypatch, tmp_path):
    # D-1: the copy, named by its whole path, never the path given; the events file the service's own; the name whole
    windows_seams(monkeypatch)
    m = Machine(tmp_path)
    given = tmp_path / "given-ca.pem"
    given.write_bytes(PEM)
    code, said = install(m, "--server", "https://console.example", "--token-file", "token", "--ca", str(given),
                         "--name=-a-name")
    program, state = places(m)
    copy = os.path.join(state, "console-ca.pem")
    assert code == 0, said
    assert m.runs == [[os.path.join(program, "python", "python.exe"), os.path.join(program, "app"), "agent", "enrol",
                       "--server", "https://console.example", "--token-file", "token", "--home", state, "--events",
                       service.engine_events(state), "--ca", copy, "--name=-a-name"]]
    with open(copy, "rb") as handle:
        assert handle.read() == PEM
    assert ("6. the console's certificates copied into the state's folder, as %s, judged written by ours alone"
            % copy) in said
    m2 = Machine(tmp_path / "two" if os.mkdir(str(tmp_path / "two")) is None else None)
    code, said = install(m2, "--server", "https://console.example", "--token-file", "token", "--system-store")
    assert code == 0 and "--ca" not in m2.runs[0] and said[9].startswith("6. --system-store: the console is verified "
                                                                       "by this machine's own store alone")


def test_a_certificates_copy_another_may_write_or_a_file_not_of_certificates_is_refused(monkeypatch, tmp_path):
    lists = windows_seams(monkeypatch)
    m = Machine(tmp_path)
    program, state = places(m)
    given = tmp_path / "given-ca.pem"
    given.write_bytes(b"not certificates")
    code, said = install(m, "--server", "https://console.example", "--token-file", "t", "--ca", str(given))
    assert code == 2 and "is not a file of certificates (PEM)" in [l for l in said if l.startswith("refused")][0]
    assert not os.path.lexists(state) and not os.path.lexists(program) and m.runs == []
    given.write_bytes(PEM)
    lists[os.path.join(state, "console-ca.pem")] = USERS_MODIFY
    code, said = install(m, "--server", "https://console.example", "--token-file", "t", "--ca", str(given))
    assert code == 2 and "the copy %s is not protected: its list lets BU" % os.path.join(state, "console-ca.pem") in (
        [l for l in said if l.startswith("refused")][0])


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
    ({"system_": "posix"}, "Windows alone"), ({"env": {"ProgramFiles": "/x"}}, "the folder of ProgramData"),
    # G-4: the folders are the registry's; the environment naming another is refused; a value not a text refused
    ({"registry_": {"ProgramFiles": ("/elsewhere", 1)}}, "not the folder the system's registry names"),
    ({"registry_": {"ProgramData": ("/x", 7)}}, "as a value of type 7, not a text"),
    ({"registry_": {"ProgramData": ("%SystemDrive%/other", 2)}}, "not the folder the system's registry names"),
    # ADR-0010 I-2: %SystemDrive% alone is filled in, from the system's own folder; anything else refused
    ({"registry_": {"ProgramData": ("%ProgramRoot%/pd", 2)}}, "which refers to %ProgramRoot%"),
    ({"registry_": {"ProgramData": ("%SystemDrive%/pd%", 2)}}, "which refers to a lone %"),
    ({"registry_": {"ProgramData": ("%SystemDrive%/pd", 2)}, "drive_": "no answer"},
     "the drive of the system's own folder could not be read"),
    ({"shown": "C:\\Program Files%PATH%\\Raqib2"}, "the service's command is refused"),
    ({"shown": "C:\\Program Files \\Raqib2"}, "the service's command is refused")])
def test_install_refuses_the_system_the_rights_and_the_places_before_anything_is_made(change, words, monkeypatch,
                                                                                    tmp_path):
    windows_seams(monkeypatch)
    m = Machine(tmp_path)
    for key, value in change.items():
        setattr(m, key, value)
    code, said = install(m, "--later")
    assert code == 2 and words in said[-2] and said[-1] == "not installed"
    assert m.made == [] and m.manager.calls == [] and os.listdir(str(tmp_path / "pf")) == []


@pytest.mark.parametrize("how, words", [
    ("users", "is not protected: its list lets BU"), ("a file", "is not a folder (a file, a link or a point of reparse)"),
    ("its own account", "its owner is"), ("the machine's administrator", "is owned by LA"),
    ("beneath readable", "is not protected"), ("beneath owned", "its owner is")])
def test_a_state_s_folder_there_and_not_ours_whole_is_refused_and_nothing_made(how, words, monkeypatch, tmp_path):
    # D-7: a folder, owned by the system or administrators alone, closed and cut, and all beneath it the same
    lists = windows_seams(monkeypatch)
    m = Machine(tmp_path)
    program, state = places(m)
    if how == "a file":
        open(state, "w").close()
    else:
        os.mkdir(state)
        os.mkdir(os.path.join(state, "engine"))
        lists[state] = {"users": USERS_MODIFY, "its own account": CLOSED.replace("O:BA", "O:" + OWN_SID),
                        "the machine's administrator": CLOSED.replace("O:BA", "O:LA")}.get(how, CLOSED)
        lists[os.path.join(state, "engine")] = {
            "beneath readable": "O:SYG:SYD:AI(A;ID;FA;;;SY)(A;ID;FA;;;BA)(A;ID;FR;;;BU)",
            "beneath owned": "O:%sG:SYD:AI(A;ID;FA;;;SY)(A;ID;FA;;;BA)" % OWN_SID}.get(
                how, "O:SYG:SYD:AI(A;ID;FA;;;SY)(A;ID;FA;;;BA)")
    code, said = install(m, "--later")
    assert code == 2 and said[-2].startswith("refused: %s is there already and is not ours (D-7): it " % state)
    assert words in said[-2] and os.path.lexists(state) and not os.path.lexists(program) and m.manager.calls == []


def test_a_state_s_folder_judged_ours_whole_is_taken_and_never_removed_at_a_later_failure(monkeypatch, tmp_path):
    lists = windows_seams(monkeypatch)
    m = Machine(tmp_path, enrol=1)
    program, state = places(m)
    os.mkdir(state)
    os.mkdir(os.path.join(state, "engine"))
    lists[state] = CLOSED
    lists[os.path.join(state, "engine")] = "O:SYG:SYD:AI(A;ID;FA;;;SY)(A;ID;FA;;;BA)"
    code, said = install(m, "--server", "https://console.example", "--token-file", "t")
    assert code == 2 and "there already, judged ours whole" in said[1]
    assert "refused: the installed agent's enrolment answered 1: raqib2 agent enrol: enrolled as one" in said
    assert os.path.isdir(state) and not os.path.lexists(program) and m.manager.service is None
    assert "undone: the service Raqib2Agent removed" in said and "undone: the code's folder %s removed" % program in said
    assert not [line for line in said if "credential" in line]   # D-9: the enrolment failed: nothing of it said done


def test_a_second_install_says_to_uninstall_first(monkeypatch, tmp_path):
    windows_seams(monkeypatch)
    m = Machine(tmp_path)
    assert install(m, "--later")[0] == 0
    code, said = install(m, "--later")
    assert code == 2 and said[-2] == "refused: %s is there already: uninstall first (`agent uninstall`)" % places(m)[0]


@pytest.mark.parametrize("step", ["a file differs", "the list not ASCII", "the code refused", "read back differs"])
def test_at_the_first_step_that_fails_what_was_made_is_removed_and_said(step, monkeypatch, tmp_path):
    lists = windows_seams(monkeypatch)
    m = Machine(tmp_path)
    program, state = places(m)
    if step == "a file differs":
        with open(os.path.join(m.top, "app", "__main__.py"), "ab") as handle:
            handle.write(b"# changed\n")
    elif step == "the list not ASCII":   # D-4: a ValueError is undone as any fault is
        with open(os.path.join(m.top, "SHA256SUMS"), "ab") as handle:
            handle.write(b"\xe9\n")
    elif step == "the code refused":
        lists[os.path.join(program, "app", "raqib2", "agent.py")] = USERS_MODIFY
    else:
        m.manager.differ["account"] = "NT AUTHORITY\\LocalService"
    if step == "the list not ASCII":   # P4.6b (D-4): with the start at sign-in it is read before anything is made
        code, said = install(m, "--later")
        assert code == 2 and said[-2] == "refused: the bundle's SHA256SUMS holds a byte that is not ASCII"
        assert m.made == [] and not os.path.lexists(program) and not [l for l in said if l.startswith("undone")]
    code, said = install(m, "--later", *(["--no-autostart"] if step == "the list not ASCII" else []))
    assert code == 2 and said[-1] == "not installed"
    refused = [line for line in said if line.startswith("refused: ")]
    assert len(refused) == 1 and refused[0].startswith({
        "a file differs": "refused: the bundle's app/__main__.py is not the file its SHA256SUMS names",
        "the list not ASCII": "refused: the bundle's SHA256SUMS holds a byte that is not ASCII",
        "the code refused": "refused: the code copied was refused by its judging",
        "read back differs": "refused: the service Raqib2Agent, read back, is not as asked"}[step])
    assert not os.path.lexists(program) and not os.path.lexists(state) and m.manager.service is None
    assert said[-2] == "undone: the state's folder %s removed" % state


def test_a_start_not_read_as_running_says_its_number_its_words_and_its_text_before_the_undo(monkeypatch, tmp_path):
    # D-3: said where a person reads it, before the state (and the text with it) is removed
    windows_seams(monkeypatch)
    m = Machine(tmp_path, manager=Manager(starts=winsvc.STOPPED, differ={"exit": 1066, "own": winsvc.EXIT_CODE}))
    program, state = places(m)

    def text_written(calls=m.manager.calls):
        if calls and calls[-1][1] == "start":
            with open(os.path.join(state, winsvc.TEXT_NAME), "w") as handle:
                handle.write("raqib2 agent service run: its code: a refusal in words; nothing runs\n")
    real = m.manager.run
    m.manager.run = lambda argv, **kw: (real(argv, **kw), text_written())[0]
    code, said = install(m, "--later")
    assert code == 2
    first_undo = [i for i, line in enumerate(said) if line.startswith("undone: ")][0]
    holds = [i for i, line in enumerate(said) if "its own number %d" % winsvc.EXIT_CODE in line and
             "the code it runs was refused by its judging" in line]
    text = [i for i, line in enumerate(said) if "its code: a refusal in words; nothing runs" in line]
    assert holds and text and max(holds + text) < first_undo
    assert not os.path.lexists(state) and m.manager.service is None


def test_an_interrupt_part_way_removes_what_was_made_and_is_raised_again(monkeypatch, tmp_path):
    # D-4: whatever ends it part way
    windows_seams(monkeypatch)
    m = Machine(tmp_path)
    program, state = places(m)
    given = tmp_path / "token"

    def interrupted():
        raise KeyboardInterrupt
    m.on_run = interrupted
    said = []
    with pytest.raises(KeyboardInterrupt):
        wininstall.install(args("install", "--server", "https://console.example", "--token-file", str(given)), m,
                           said.append)
    assert "ended part way by KeyboardInterrupt: what was made is removed" in said and said[-1] == "not installed"
    assert not os.path.lexists(program) and not os.path.lexists(state) and m.manager.service is None


def test_a_service_of_the_name_without_our_mark_stops_the_install_and_is_untouched(monkeypatch, tmp_path):
    windows_seams(monkeypatch)
    m = Machine(tmp_path, manager=Manager(there=not_ours()))
    code, said = install(m, "--later")
    assert code == 2 and "nothing of it is touched" in said[-2] and m.manager.calls == [] and m.made == []


def uninstall(m, *given):
    said = []
    return wininstall.uninstall(args("uninstall", *given), m, said.append), said


def test_uninstall_stops_waits_then_removes_the_service_and_the_code_and_leaves_the_state_then_purge(monkeypatch,
                                                                                                   tmp_path):
    lists = windows_seams(monkeypatch)
    m = Machine(tmp_path)
    program, state = places(m)
    assert install(m, "--later")[0] == 0
    lists[state] = CLOSED
    m.unread = 3
    code, said = uninstall(m)
    assert code == 0 and said == [
        "1. the system: Windows, x64, run by an administrator", "2. the service Raqib2Agent: stopped",
        "2. the engine's watch left nothing of the protected places: its feed kept no state",   # ADR-0014 I-2
        "2. the start at sign-in, Raqib2Status under %s: taken away, and read again: not there - nothing starts `raqib2 "
        "status --keep` at the next sign-in; a status command a person runs now goes on until it is ended or its "
        "person signs out" % wininstall.RUN_SAID,
        "3. no process of ours is left running (3 processes could not be read by this one, and are not counted)",
        "4. the service Raqib2Agent: stopped",
        "4. the service Raqib2Agent: removed, and asked again: not there (1060)",
        "5. the code's folder %s: removed" % program,
        "6. the state's folder %s: left (its credential and the engine's record; --purge removes it)" % state,
        "uninstalled"]
    assert [call[1] for call in m.manager.calls][-2:] == ["stop", "delete"] and os.path.isdir(state)
    m.unread = 0
    code, said = uninstall(m, "--purge")
    assert code == 0 and said[1:7] == [
        "2. the engine's watch left nothing of the protected places: its feed kept no state",
        "2. the start at sign-in, Raqib2Status under %s: not there (nothing to take away)" % wininstall.RUN_SAID,
        "3. no process of ours is left running", "4. the service Raqib2Agent: not there (1060)",
        "5. the code's folder %s: not there" % program, "6. the state's folder %s: removed (--purge)" % state]
    assert not os.path.lexists(state)


def test_uninstall_refuses_from_the_installed_copy_a_process_left_a_code_folder_unmarked_and_a_service_not_ours(
        monkeypatch, tmp_path):
    lists = windows_seams(monkeypatch)
    m = Machine(tmp_path)
    program, state = places(m)
    assert install(m, "--later")[0] == 0
    m.code_ = os.path.join(program, "app")   # D-9: run from the installed copy
    code, said = uninstall(m)
    assert code == 2 and "run uninstall from the unpacked bundle" in said[-2] and m.manager.service is not None
    m.code_ = None
    m.procs = [(77, os.path.join(program, "python", "python.exe")), (1, os.path.join(program, "python", "x.exe")),
               (5, os.path.join(str(tmp_path), "other.exe"))]
    code, said = uninstall(m)
    assert code == 2 and said[-2] == "refused: processes of ours still run (pid 77): nothing more is removed"
    assert os.path.isdir(program) and m.manager.service is not None and m.manager.service["state"] == 1
    m.procs = []
    os.unlink(os.path.join(program, wininstall.MARK_NAME))
    code, said = uninstall(m)
    assert code == 2 and "holds no mark of this install (raqib2-install.txt): it is not removed" in said[-2]
    assert os.path.isdir(program) and m.manager.service is None
    m.manager.service = not_ours()
    calls = len(m.manager.calls)
    code, said = uninstall(m, "--purge")
    assert code == 2 and "is not ours" in said[-2] and len(m.manager.calls) == calls and os.path.isdir(program)
    m.manager.service = None
    with open(os.path.join(program, wininstall.MARK_NAME), "w") as handle:   # the install's mark, as it wrote it
        handle.write("raqib2-agent/1 Raqib2Agent installed by raqib2 0\n")
    lists[state] = USERS_MODIFY
    code, said = uninstall(m, "--purge")
    assert code == 2 and "is not judged ours" in said[-2] and os.path.isdir(state)


def test_the_bundle_s_two_commands_call_its_own_interpreter_and_hold_no_logic():
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    for name, word in (("install.cmd", "install"), ("uninstall.cmd", "uninstall")):
        with open(os.path.join(root, "packaging", "windows", name), "rb") as handle:
            assert handle.read() == b'@"%%~dp0python\\python.exe" "%%~dp0app" agent %s %%*\r\n' % word.encode()
    assert bundle.WINDOWS_COMMANDS == ("install.cmd", "uninstall.cmd")
    parsed = cli.parser().parse_args(["agent", "uninstall", "--purge"])
    assert isinstance(parsed, argparse.Namespace) and parsed.purge


def test_a_state_s_owner_is_the_system_administrators_or_the_machine_s_built_in_administrator_alone():
    # D-7 as amended (E-1), read on GitHub's Windows: there the built-in administrator owns what it makes
    built_in = OWN_SID.rsplit("-", 1)[0] + "-500"   # the made-up machine's own
    assert wininstall.owner_trusted("SY", "S-1-5-18") and wininstall.owner_trusted("BA", "S-1-5-32-544")
    assert wininstall.owner_trusted("BA", None)
    assert wininstall.owner_trusted("LA", built_in)
    assert not wininstall.owner_trusted("LA", None) and not wininstall.owner_trusted("LA", OWN_SID)
    assert not wininstall.owner_trusted(OWN_SID, OWN_SID)
    assert not wininstall.owner_trusted("SY", built_in)   # the word and the whole SID must agree
    assert not wininstall.owner_trusted(None, "S-1-5-18")


# --- ADR-0010 Amendment G: G-4 and G-8 ---------------------------------------------------------------------------

PEM_ONE = ("-----BEGIN CERTIFICATE-----\nMIIBqDCCAU2gAwIBAgIUPOFT3XXUVKd4biGMxH3InyPLrhIwCgYIKoZIzj0EAwIw\n"
           "GjEYMBYGA1UEAwwPY29uc29sZS5leGFtcGxl\n-----END CERTIFICATE-----\n")


def test_the_certificates_copy_holds_certificates_alone_a_bounded_number():
    assert wininstall.ca_text_judged(PEM_ONE.encode("ascii")) is None
    assert wininstall.ca_text_judged((PEM_ONE + "\n" + PEM_ONE).replace("\n", "\r\n").encode("ascii")) is None
    for data, said in ((PEM_ONE * 17, "more than 16"), ("a word\n" + PEM_ONE, "not of a certificate"),
                       (PEM_ONE.replace("MIIB", "MI%B"), "not plain base64"),
                       (PEM_ONE.replace("-----END CERTIFICATE-----\n", ""), "no end"),
                       ("-----BEGIN CERTIFICATE-----\n-----END CERTIFICATE-----\n", "no body"),
                       (PEM_ONE.replace("MIIB", "Proc-Type: 4,ENCRYPTED\nMIIB"), "not plain base64"),
                       ("", "no certificate"), ("\u00e9", "not ASCII")):
        assert said in wininstall.ca_text_judged(data.encode("utf-8")), data


def test_a_kept_state_s_certificates_copy_that_differs_is_never_replaced(tmp_path):
    given = tmp_path / "given.pem"
    given.write_text(PEM_ONE)
    state = tmp_path / "state"
    state.mkdir()
    (state / wininstall.CA_NAME).write_text(PEM_ONE.replace("MIIB", "MIIC"))
    with pytest.raises(wininstall.Fault, match="differs from --ca .*a kept enrolment names it, so nothing is replaced"):
        wininstall.ca_copied(str(given), str(state), kept=True)
    assert (state / wininstall.CA_NAME).read_text() == PEM_ONE.replace("MIIB", "MIIC")
    bad = tmp_path / "bad.pem"
    bad.write_text(PEM_ONE + "an extra line\n")
    with pytest.raises(wininstall.Fault, match="only certificates"):
        wininstall.ca_copied(str(bad), str(state))


def test_the_uninstall_knows_its_own_folder_by_what_it_is_and_the_code_s_owner_and_list(tmp_path, monkeypatch):
    # G-4: another spelling of the same folder (here a link to it) is the same folder
    real = tmp_path / "real"
    real.mkdir()
    os.symlink(str(real), str(tmp_path / "spelled"))
    assert wininstall.same_folder(str(tmp_path / "spelled"), str(real))
    assert not wininstall.same_folder(str(real), str(tmp_path / "not-there"))
    (tmp_path / "u").mkdir()
    m = Machine(tmp_path / "u")
    code = os.path.join(m.env["ProgramFiles"], wininstall.PLACE)
    os.mkdir(code)
    with open(os.path.join(code, wininstall.MARK_NAME), "w") as handle:
        handle.write("%s %s made\n" % (wininstall.winsvc.MARK, wininstall.winsvc.NAME))
    m.ours_ = "is owned by S-1-5-21-1000000001-1000000002-1000000003-1001, not by the system, administrators or the machine's built-in administrator"
    said = []
    assert wininstall.uninstall(argparse.Namespace(purge=False), m, said.append) == 2
    assert os.path.isdir(code) and [line for line in said if "is owned by S-1-5-21-1000000001-1000000002-1000000003-1001" in line]



def test_the_folder_for_programs_data_is_filled_in_from_the_system_s_own_folder_not_the_environment(tmp_path):
    """ADR-0010 I-2: %SystemDrive% is the system's folder's drive, whatever the prompt's SystemDrive says."""
    m = Machine(tmp_path)
    m.env["SystemDrive"] = "/a-drive-the-prompt-named"
    m.registry_ = {"ProgramData": ("%SystemDrive%/pd", wininstall.REG_EXPAND_SZ)}
    assert wininstall.filled(m, "ProgramData", "%SystemDrive%/pd") == str(tmp_path) + "/pd"
    # the value's own stroke is kept as the registry gave it (read red on GitHub's Windows, where the two differ)
    assert wininstall.places(m)[1] == os.path.join(str(tmp_path) + "/pd", "Raqib2")
    assert wininstall.filled(m, "ProgramData", "/plain") == "/plain"


def test_the_system_s_drive_is_read_by_the_system_s_call(monkeypatch):
    for folder, fault, want in (("C:\\Windows\\System32", None, "C:"), (None, "no answer", OSError),
                                ("\\\\server\\share\\System32", None, OSError)):
        monkeypatch.setattr(wininstall.winlist, "system_folder", lambda f=folder, x=fault: (f, x))
        if want is OSError:
            with pytest.raises(OSError):
                wininstall.Machine.system_drive(None)
        else:
            assert wininstall.Machine.system_drive(None) == want



def test_i2_uninstall_says_each_place_whose_entry_a_watch_that_could_not_close_may_leave_and_the_audit(tmp_path):
    """ADR-0014 I-2 (P4.4b): after the service's stop - which asks its watch to end - what the Windows feed's own state
    still names is said, by label and path, before anything of the state is removed; --purge says it removes it."""
    state = str(tmp_path / "Raqib2")
    host = os.path.join(service.engine_home(state), ".raqib", "host")
    os.makedirs(host)
    assert wininstall.watch_left(state, False) == [
        "the engine's watch left nothing of the protected places: its feed kept no state"]
    with open(os.path.join(host, service.WINDOWS_STATE_NAME), "w", encoding="ascii") as out:
        json.dump({"v": 4, "audit": None, "audits_left": [], "entries": []}, out)
    assert wininstall.watch_left(state, True) == [
        "the engine's watch left nothing of the protected places: its feed's state names none"]
    with open(os.path.join(host, service.WINDOWS_STATE_NAME), "w", encoding="ascii") as out:
        json.dump({"v": 4, "audit": None, "audits_left": [{"before": 0, "set": 1, "at": "x"}], "entries": [
            {"path": "C:\\Data\\Keys", "label": "keys"}]}, out)
    assert wininstall.watch_left(state, True) == [
        "the watch's audit entry may be left on the protected place \"keys\" (C:\\Data\\Keys): its watch did not take "
        "it back",
        "the audit of the file system may be left on: a watch that did not close is never undone (ADR-0014 C-3)",
        "--purge removes the feed's state that names them: no later watch takes them back"]
    with open(os.path.join(host, service.WINDOWS_STATE_NAME), "w", encoding="ascii") as out:
        out.write("{")
    assert "is NOT known" in wininstall.watch_left(state, False)[0]


STATUS = '"C:\\Program Files\\Raqib2\\python\\pythonw.exe" "C:\\Program Files\\Raqib2\\app" status --keep'


def test_c3_the_install_writes_the_start_at_sign_in_whole_and_quoted_and_the_uninstall_takes_it_away(monkeypatch,
                                                                                                    tmp_path):
    """ADR-0015 C-3: one value under the machine's own Run key, its command whole and quoted, naming the bundle's own
    interpreter without a console window and the bundle's app; read back as written; said. The uninstall takes it
    away and reads it again; one not there is said so. The value as the system holds it is read by the rig (C-5)."""
    windows_seams(monkeypatch)
    m = Machine(tmp_path)
    code, said = install(m, "--later")
    assert code == 0, said
    assert wininstall.status_command("C:\\Program Files\\Raqib2") == (STATUS, None)
    assert m.run_values == {"Raqib2Status": (STATUS, wininstall.REG_SZ)}
    assert wininstall.RUN_SAID == "HKEY_LOCAL_MACHINE\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\Run"
    (line,) = [l for l in said if l.startswith("8. ")]
    assert line.startswith("8. the start at sign-in: the value Raqib2Status under %s, read back as written: %s - " % (
        wininstall.RUN_SAID, STATUS))
    for words in ("with no console window", "a person can end it, and nothing brings it back before their next "
                  "sign-in", "--no-autostart leaves it out"):
        assert words in line, words
    assert cli.parser().parse_args(STATUS.split('" ', 2)[2].split()).keep   # `app status --keep`: the app's words
    code, said = uninstall(m)
    assert code == 0 and m.run_values == {} and m.run_calls[-2:] == [("remove", "Raqib2Status"),
                                                                     ("read", "Raqib2Status")]
    assert [l for l in said if "the start at sign-in" in l][0].endswith(
        ": taken away, and read again: not there - nothing starts `raqib2 status --keep` at the next sign-in; a status "
        "command a person runs now goes on until it is ended or its person signs out")


def test_c3_no_autostart_writes_no_value_and_says_so(monkeypatch, tmp_path):
    windows_seams(monkeypatch)
    m = Machine(tmp_path)
    code, said = install(m, "--later", "--no-autostart")
    assert code == 0 and m.run_values == {} and ("set", "Raqib2Status") not in m.run_calls
    assert ("8. the start at sign-in: left out (--no-autostart): nothing starts `raqib2 status --keep` at sign-in; a "
            "person may run it: %s" % STATUS) in said


@pytest.mark.parametrize("how, words", [
    ("there before", "a value named Raqib2Status is there already under"),
    ("not as written", "read back, is not as written"),
    ("no windowless", "python\\pythonw.exe, the interpreter without a console window, is not in its SHA256SUMS"),
    ("not plain", "the start at sign-in is refused")])
def test_c3_a_value_there_before_or_not_read_back_as_written_is_refused_and_everything_undone(how, words, monkeypatch,
                                                                                             tmp_path):
    windows_seams(monkeypatch)
    m = Machine(tmp_path)
    program, state = places(m)
    if how == "there before":
        m.run_values["Raqib2Status"] = ("someone else's command", wininstall.REG_SZ)
    elif how == "not as written":
        m.set_differs = "%SystemRoot%\\elsewhere.exe"
    elif how == "no windowless":
        os.unlink(os.path.join(m.top, "python", "pythonw.exe"))
        bundle.write_sums(m.top)
    else:
        m.status = lambda code: wininstall.status_command("C:\\Program Files%PATH%\\Raqib2")
    code, said = install(m, "--later")
    assert code == 2 and said[-1] == "not installed"
    assert words in [l for l in said if l.startswith("refused: ")][0], said
    assert not os.path.lexists(program) and not os.path.lexists(state) and m.manager.service is None
    if how in ("there before", "no windowless"):   # P4.6b (D-4): refused before anything is made
        assert m.made == [] and m.manager.calls == [] and not [l for l in said if l.startswith("undone")]
    if how == "there before":
        assert m.run_values == {"Raqib2Status": ("someone else's command", wininstall.REG_SZ)}   # never replaced
    elif how == "not as written":
        assert m.run_values == {"Raqib2Status": ("%SystemRoot%\\elsewhere.exe", wininstall.REG_SZ)}   # not the one
        assert "undone: the start at sign-in Raqib2Status: NOT removed (it is not the one written: left)" in said
    else:
        assert m.run_values == {}


def test_c3_the_uninstall_leaves_a_value_not_its_own_and_says_one_it_could_not_take_away(monkeypatch, tmp_path):
    lists = windows_seams(monkeypatch)
    m = Machine(tmp_path)
    program, state = places(m)
    assert install(m, "--later")[0] == 0
    lists[state] = CLOSED
    m.run_values["Raqib2Status"] = ("C:\\elsewhere\\other.exe", wininstall.REG_SZ)
    code, said = uninstall(m)
    assert code == 0 and m.run_values == {"Raqib2Status": ("C:\\elsewhere\\other.exe", wininstall.REG_SZ)}
    assert [l for l in said if "the start at sign-in" in l] == [
        "2. the start at sign-in, Raqib2Status under %s, is NOT this install's (its command is %s): it is left as it is"
        % (wininstall.RUN_SAID, wininstall.run_value_said(m.run_values["Raqib2Status"]))]
    m2 = Machine(tmp_path / "two" if os.mkdir(str(tmp_path / "two")) is None else None)
    assert install(m2, "--later")[0] == 0
    m2.remove_fails = True
    code, said = uninstall(m2)
    assert code == 2 and "the start at sign-in, Raqib2Status under %s, was NOT taken away" % wininstall.RUN_SAID in \
        said[-2]


def test_c3_a_person_s_status_command_left_running_is_named_in_the_refusal(monkeypatch, tmp_path):
    windows_seams(monkeypatch)
    m = Machine(tmp_path)
    program, state = places(m)
    assert install(m, "--later")[0] == 0
    m.procs = [(88, os.path.join(program, "python", "pythonw.exe"))]
    code, said = uninstall(m)
    assert code == 2 and said[-2] == (
        "refused: processes of ours still run (pid 88): nothing more is removed; pid 88 run the interpreter without a "
        "console window - a person's status command (`raqib2 status --keep`). The service is left stopped, and the "
        "start at sign-in is gone: nothing starts the command again. To finish: that person ends it from its icon's "
        "menu, or signs out; then run uninstall again. This uninstall ends nothing in a person's session (ADR-0015 "
        "D-13)")
    assert m.run_values == {}   # the start at sign-in was taken away before: nothing starts it again
    # ADR-0016 A-11 (P4.6b G-6): the refusal says what its own step found - not there, or not this install's
    code, said = uninstall(m)
    assert code == 2 and "The service is left stopped, and %s." % wininstall.START_FOUND["absent"] in said[-2]
    m.run_values["Raqib2Status"] = ("C:\\elsewhere\\other.exe", wininstall.REG_SZ)
    code, said = uninstall(m)
    assert code == 2 and "The service is left stopped, and %s." % wininstall.START_FOUND["not ours"] in said[-2]
    assert "is gone" not in said[-2] and m.run_values["Raqib2Status"][0] == "C:\\elsewhere\\other.exe"


def test_p46b_d4_a_value_byte_equal_to_its_own_there_before_is_refused_and_never_taken_away_by_an_undo(monkeypatch,
                                                                                                    tmp_path):
    """ADR-0015 D-4: an undo takes away only what its own run wrote; a value that appears after the first look, just
    before it is written, is refused there and left."""
    windows_seams(monkeypatch)
    m = Machine(tmp_path)
    program, state = places(m)
    m.run_values["Raqib2Status"] = (STATUS, wininstall.REG_SZ)   # the very command, written by another hand
    code, said = install(m, "--later")
    assert code == 2 and m.run_values == {"Raqib2Status": (STATUS, wininstall.REG_SZ)} and m.made == []
    assert ("set", "Raqib2Status") not in m.run_calls and ("remove", "Raqib2Status") not in m.run_calls
    m2 = Machine(tmp_path / "two" if os.mkdir(str(tmp_path / "two")) is None else None)
    looks = []

    def run_value(name):   # not there at the first look; there (another's) just before it is written
        looks.append(name)
        return None if len(looks) == 1 else (STATUS, wininstall.REG_SZ)
    m2.run_value = run_value
    m2.run_value_set = lambda name, data: pytest.fail("never written over a value there")
    m2.run_value_removed = lambda name: pytest.fail("an undo never takes what its run did not write")
    code, said = install(m2, "--later")
    assert code == 2 and len(looks) == 2 and "a value named Raqib2Status is there already" in [
        l for l in said if l.startswith("refused: ")][0]
    assert not [l for l in said if "start at sign-in" in l and l.startswith("undone")]
