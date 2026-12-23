"""ADR-0010 Amendment C-2, C-3 and C-5: the Windows service's process (a runner of ours over the engine's measured calls,
in their measured shape), its making, reading and removal by the system's sc.exe read back by the engine's reading,
and the child's hard end at a Stop. Every system's run reads this road with stand-ins: a made-up service manager
answers sc.exe's calls and the engine's reading, and a made-up System answers the runner's calls of the system (the
interrupt is the real one: signal.raise_signal, as the engine's System raises it)."""

import json
import io
import os
import signal
import subprocess
import sys
import threading
import time

import pytest

from raqib import winservice

from raqib2 import agent, cli, service, winsvc
from test_winlist import OWN_SID, USERS_MODIFY, windows_seams

HUNG = 120   # ADR-0023 S-1: seconds after which a wait for an event that never came fails its test, and nothing else
CODE = "C:\\Program Files\\Raqib2"
STATE = "C:\\ProgramData\\Raqib2"
COMMAND = ('"C:\\Program Files\\Raqib2\\python\\python.exe" "C:\\Program Files\\Raqib2\\app" agent service run '
           '--home "C:\\ProgramData\\Raqib2"')
SC = "C:\\Windows\\System32\\sc.exe"
SY = "S-1-5-18"
CLOSED = "O:BAG:SYD:PAI(A;OICI;FA;;;SY)(A;OICI;FA;;;BA)"   # the install's state, made with the engine's text


class Manager:
    """A made-up service manager: sc.exe's calls recorded and acted on, and the engine's reading answered from what
    they made (differ: what the reading gives otherwise)."""

    def __init__(self, there=None, refuse=None, differ=None, starts=winsvc.RUNNING):
        self.service, self.refuse, self.differ, self.starts, self.calls = there, refuse or {}, differ or {}, starts, []

    def run(self, argv, capture_output=False, timeout=None, shell=None):
        assert isinstance(argv, list) and capture_output and shell is False and timeout
        self.calls.append(argv)
        verb = argv[1]
        if verb in self.refuse:
            return subprocess.CompletedProcess(argv, self.refuse[verb][0], self.refuse[verb][1].encode(), b"")
        assert argv[2] == "Raqib2Agent"
        pairs = dict(zip(argv[3::2], argv[4::2]))
        if verb == "create":
            self.service = {"state": 1, "pid": 0, "exit": 1077, "own": 0, "type": {"own": 0x10}[pairs["type="]],
                            "start": {"auto": 2}[pairs["start="]], "command": pairs["binPath="],
                            "account": pairs["obj="], "description": None, "reset": 0, "actions": [], "flag": 0}
        elif verb == "description":
            self.service["description"] = argv[3]
        elif verb == "failure":
            parts = pairs["actions="].split("/")
            self.service["reset"] = int(pairs["reset="])
            self.service["actions"] = [({"restart": 1}[parts[i]], int(parts[i + 1])) for i in range(0, len(parts), 2)]
        elif verb == "failureflag":
            self.service["flag"] = int(argv[3])
        elif verb == "start":
            self.service.update(state=self.starts, pid=4242)
        elif verb == "stop":
            self.service.update(state=1, pid=0)
        elif verb == "delete":
            self.service = None
        return subprocess.CompletedProcess(argv, 0, b"[SC] SUCCESS", b"")

    def get(self, key):
        return self.differ.get(key, self.service[key])

    def connect(self):
        return "manager", 0

    def open(self, manager, name):
        assert manager == "manager" and name == "Raqib2Agent"
        return ("service", 0) if self.service is not None else (None, 1060)

    def state(self, handle):
        return {k: self.get(k) for k in ("type", "state", "exit", "own", "pid")}, 0

    def making(self, handle):
        return {k: self.get(k) for k in ("type", "start", "command", "account")}, 0

    def description(self, handle):
        return self.get("description"), 0

    def actions(self, handle):
        return {"reset": self.get("reset"), "message": None, "command": None, "actions": self.get("actions")}, 0

    def flag(self, handle):
        return self.get("flag"), 0

    def close(self, handle):
        return True, 0


def services(manager):
    ticks = [0.0]
    return winsvc.Services(run=manager.run, reader=manager, folder="C:\\Windows\\System32", clock=lambda: ticks[0],
                           pause=lambda s: ticks.__setitem__(0, ticks[0] + s))


def not_ours():
    return {"state": 4, "pid": 7, "exit": 0, "own": 0, "type": 0x10, "start": 2, "command": "x", "account":
            "LocalSystem", "description": "another's service", "reset": 0, "actions": [], "flag": 0}


# --- C-3: the command, made, read back, removed ----------------------------------------------------------------------

def test_the_command_is_the_bundle_s_interpreter_and_our_code_each_quoted_and_refused_where_a_path_is_not_plain():
    assert winsvc.command_for(CODE, STATE) == (COMMAND, None)
    for bad in ('C:\\Pro"gram', "C:\\Pro%x%", "C:\\Pro\x07gram", "C:\\Pro\tgram", "relative\\x", "\\\\host\\share",
                "C:\\a\\..\\b", "C:/a", "C:\\a\\\\b", "C:\\" + "a" * 240,
                # D-8: a part ending in a space or a dot, a colon past the drive's, the characters the system keeps
                "C:\\Program Files \\x", "C:\\Program Files.\\x", "C:\\a:b", "C:\\a*", "C:\\a?", "C:\\a<b", "C:\\a>b",
                "C:\\a|b"):
        for command, why in (winsvc.command_for(bad, STATE), winsvc.command_for(CODE, bad)):
            assert command is None and why.endswith("the service's command is refused"), bad
    assert winsvc.drive_path("C:\\ProgramData\\") == "C:\\ProgramData" and winsvc.drive_path(None) is None
    assert winsvc.state_home({"ProgramData": "C:\\ProgramData"}.get) == "C:\\ProgramData\\Raqib2"
    assert winsvc.state_home({}.get) is None and winsvc.state_home({"ProgramData": "%X%"}.get) is None
    assert winsvc.MARK == "raqib2-agent/1" and winsvc.DESCRIPTION.startswith(winsvc.MARK + " ")
    assert all(c.isascii() and c.isprintable() for c in winsvc.DESCRIPTION + winsvc.DISPLAY)


def test_it_is_made_by_sc_exe_by_its_whole_path_each_argument_an_item_and_read_back_as_asked():
    manager, said = Manager(), []
    got = services(manager).make(COMMAND, said.append)
    name = "Raqib2Agent"
    assert manager.calls == [
        [SC, "create", name, "binPath=", COMMAND, "type=", "own", "start=", "auto", "obj=", "LocalSystem",
         "DisplayName=", "Raqib 2 agent"],
        [SC, "description", name, winsvc.DESCRIPTION],
        [SC, "failure", name, "reset=", "3600", "actions=", "restart/5000/restart/30000/restart/300000"],
        [SC, "failureflag", name, "1"]]
    assert winsvc.Services.held(got, COMMAND) == [] and winsvc.Services.ours(got)
    assert said[-1] == ("the service Raqib2Agent, read back by the engine's reading: stopped, a process of its own, "
                        "automatic, the account LocalSystem, ours yes")


@pytest.mark.parametrize("key, value, words", [
    ("account", "NT AUTHORITY\\LocalService", "its account is"), ("start", 3, "its start is 3, not 2"),
    ("command", COMMAND + " x", "its command is"), ("flag", 0, "its failure flag is 0, not 1"),
    ("actions", [(1, 5000)], "its failure actions is"),
    ("description", "raqib2-agent/1 other words", "its description is")])
def test_a_reading_that_differs_from_what_was_asked_is_said_and_the_service_undone(key, value, words):
    manager, said = Manager(differ={key: value}), []
    with pytest.raises(winsvc.Fault, match="read back, is not as asked: .*%s" % words.replace("(", "\\(")):
        services(manager).make(COMMAND, said.append)
    assert manager.calls[-1] == [SC, "delete", "Raqib2Agent"] and manager.service is None
    assert said[-1] == "the service Raqib2Agent made here is removed: done"


def test_sc_exe_s_refusal_is_said_in_its_own_words_bounded_and_nothing_made_is_left():
    manager = Manager(refuse={"create": (5, "[SC] OpenSCManager FAILED 5:\r\n\r\nAccess is denied.\x1b" + "x" * 900)})
    with pytest.raises(winsvc.Fault) as caught:
        services(manager).make(COMMAND, print)
    words = str(caught.value)
    assert words.startswith("sc.exe create answered 5: [SC] OpenSCManager FAILED 5: Access is denied. xxx")
    assert len(words) < 450 and words.endswith("...") and words.isascii() and words.isprintable()
    assert [call[1] for call in manager.calls] == ["create"]   # not made: nothing to undo
    manager = Manager(refuse={"failure": (87, "[SC] ChangeServiceConfig2 FAILED 87")})
    with pytest.raises(winsvc.Fault, match="sc.exe failure answered 87"):
        services(manager).make(COMMAND, print)
    assert [call[1] for call in manager.calls] == ["create", "description", "failure", "delete"]


def test_a_service_of_the_name_without_our_mark_is_never_touched():
    manager = Manager(there=not_ours())
    for act in (lambda s: s.make(COMMAND, print), lambda s: s.remove(5, print), lambda s: s.stop(5)):
        with pytest.raises(winsvc.Fault, match="not ours"):
            act(services(manager))
    assert manager.calls == [] and manager.service == not_ours()


def test_ours_is_started_read_as_running_then_stopped_removed_and_asked_again_not_there():
    manager, said = Manager(), []
    made = services(manager)
    made.make(COMMAND, said.append)
    assert made.start(30)["state"] == winsvc.RUNNING and made.read()["pid"] == 4242
    assert made.remove(30, said.append) is True and manager.service is None
    assert said[-2:] == ["the service Raqib2Agent: stopped",
                         "the service Raqib2Agent: removed, and asked again: not there (1060)"]
    assert [call[1] for call in manager.calls][-3:] == ["start", "stop", "delete"]
    assert made.remove(30, said.append) is False and said[-1] == "the service Raqib2Agent: not there (1060)"
    stuck = Manager(starts=winsvc.START_PENDING)
    services(stuck).make(COMMAND, print)
    with pytest.raises(winsvc.Fault, match="was not read as running within 30 s: starting"):
        services(stuck).start(30)


def test_sc_exe_is_not_run_where_the_system_s_folder_cannot_be_read(monkeypatch):
    # read on GitHub's Windows: there the folder is read, so the case is made on every system
    monkeypatch.setattr(winsvc.winlist, "system_folder", lambda: (None, "GetSystemDirectoryW answered 5"))
    manager = Manager()
    with pytest.raises(winsvc.Fault, match="the system's folder could not be read"):
        winsvc.Services(run=manager.run, reader=manager).make(COMMAND, print)
    assert manager.calls == []


def test_status_says_the_reading_and_ends_0_ours_3_not_there_2_not_ours(capsys):
    manager = Manager()
    services(manager).make(COMMAND, print)
    services(manager).start(5)
    out = io.StringIO()
    env = {"ProgramFiles": "C:\\Program Files", "ProgramData": "C:\\ProgramData"}.get
    assert winsvc.status_main(services(manager), env, out) == 0
    lines = out.getvalue().splitlines()
    assert lines[0] == ("raqib2 agent service status: Raqib2Agent: running (pid 4242), a process of its own, "
                        "automatic, the account LocalSystem, ours yes")
    assert lines[2] == "raqib2 agent service status: as made by the install: yes"
    assert lines[3].startswith('raqib2 agent service status: read {"account": "LocalSystem", "actions": [[1, 5000]')
    assert winsvc.status_main(services(Manager()), env, io.StringIO()) == 3
    assert winsvc.status_main(services(Manager(there=not_ours())), env, io.StringIO()) == 2
    refused = Manager(differ={"exit": 1066, "own": winsvc.EXIT_CODE})   # D-3: the number, with its words
    services(refused).make(COMMAND, print)
    out = io.StringIO()
    assert winsvc.status_main(services(refused), env, out) == 0
    assert out.getvalue().splitlines()[0].endswith(
        "ours yes; its exit 1066, its own number %d (0x%08X): the code it runs was refused by its judging at this "
        "start (ADR-0010 B-3)" % (winsvc.EXIT_CODE, winsvc.EXIT_CODE))


# --- C-2: the service's process ---------------------------------------------------------------------------------------

class System:
    """A made-up Windows for the runner: the dispatcher calls the service's main in a thread of its own, as the
    system does; statuses recorded; the interrupt is the engine's real one."""

    def __init__(self, manager=True, connects=True, register_error=None, env=None, interrupt_error=None):
        self.manager, self.connects, self.register_error = manager, connects, register_error
        self.interrupt_error, self.points = interrupt_error, []
        self.env, self.log, self.handler, self.release = env or {}, [], None, threading.Event()

    def getenv(self, name):
        return self.env.get(name)

    def dispatch(self, name, main):
        self.log.append(("dispatch", name))
        if not self.manager:
            return winsvc.NOT_BY_THE_MANAGER
        if not self.connects:
            self.release.wait(HUNG)
            return 0
        thread = threading.Thread(target=main)
        thread.start()
        thread.join(HUNG)
        return 0

    def register(self, name, handler):
        if self.register_error:
            raise self.register_error
        self.handler = handler
        return "handle"

    def set_status(self, handle, state, accepted, win32_exit, specific_exit, wait_hint, check_point=0):
        assert handle == "handle"
        self.points.append((state, check_point, wait_hint))
        if check_point:   # D-6: still starting, said with a moving check-point while it judges
            return True
        self.log.append(("status", state, accepted, win32_exit, specific_exit))
        return True

    def raise_interrupt(self):
        self.log.append("interrupt")
        if self.interrupt_error:
            raise self.interrupt_error
        winservice.System().raise_interrupt()   # the real call: signal.raise_signal(signal.SIGINT)

    def begin_text(self, path, before):
        return winservice.System().begin_text(path, before)   # the engine's own: the one before kept, then "xb"

    def statuses(self):
        return [entry[1:] for entry in self.log if entry[0] == "status"]

    def stop_when_running(self, control=1):
        def stopper():
            end = time.monotonic() + HUNG
            while time.monotonic() < end and (winsvc.RUNNING, 5, 0, 0) not in self.statuses():
                time.sleep(0.01)
            self.handler(control)
        threading.Thread(target=stopper, daemon=True).start()


class Supervisor:
    """A stand-in for raqib2/service.py's: it runs until its stop is set, or ends as told."""

    def __init__(self, ends=None):
        self.stopping, self.ends, self.ran = False, ends, False

    def run(self):
        self.ran = True
        end = time.monotonic() + HUNG
        while not self.stopping and time.monotonic() < end and self.ends is None:
            time.sleep(0.01)
        if self.ends == "raises":
            raise RuntimeError("a fault of the supervisor's")
        return 0


def runner(system, home, supervisor=None, **kwargs):
    built = []

    def build(place, out, **given):
        built.append((place, out, given))
        return supervisor or Supervisor()
    run = winsvc.Runner(system, home=home, build=build, connect_wait=kwargs.pop("connect_wait", HUNG), end_wait=HUNG,
                        **kwargs)
    run.raise_every = 60   # no check-point raised here, but where a test asks it
    run.whole = lambda place: place   # the test's own folders stand for whole paths of a drive
    return run, built


def text(home):
    with open(os.path.join(home, winsvc.TEXT_NAME), encoding="ascii") as handle:
        return handle.read()


@pytest.mark.parametrize("control", [1, 5])
def test_the_road_starting_judged_running_then_a_stop_is_the_interrupt_and_the_ordinary_stop(control, monkeypatch,
                                                                                            tmp_path):
    cuts = []
    windows_seams(monkeypatch, own=SY, cuts=cuts)
    home, system = str(tmp_path / "Raqib2"), System()
    system.stop_when_running(control)
    run, built = runner(system, home)
    before = signal.getsignal(signal.SIGINT)
    assert run.run() == 0 and run.code == 0
    assert signal.getsignal(signal.SIGINT) is before   # its handler was its own while it ran, and is given back
    assert system.log[0] == ("dispatch", "Raqib2Agent")
    assert system.statuses() == [(winsvc.START_PENDING, 0, 0, 0), (winsvc.RUNNING, 5, 0, 0),
                                 (winsvc.STOP_PENDING, 0, 0, 0), (winsvc.STOPPED, 0, 0, 0)]
    assert "interrupt" in system.log and run.interrupts >= 1 and run.supervisor.stopping
    assert cuts == [(place, (SY, "S-1-5-32-544", SY)) for place in (home, service.engine_home(home),
                                                                    service.engine_temp(home))]
    assert (winsvc.STOP_PENDING, 0, 60000) in system.points   # D-6: the stop's wait told truly
    assert built == [(home, run.text, {"beat": agent.BEAT, "policy": "none", "blind": ()})]
    said = text(home)
    assert "raqib2 agent service run: begins: its home %s, judged; the account it runs as %s" % (home, SY) in said
    assert "RUNNING said (Stop and Shutdown accepted)" in said and ("engine's watch is asked to end, and ended by the "
                                                                    "system's hard end only past 25 s") in said
    assert ("%s asked: STOP_PENDING said" % ("a Stop" if control == 1 else "a Shutdown")) in said
    assert said.endswith("raqib2 agent service run: the supervisor stopped as asked; STOPPED with exit 0\n")


def test_a_start_not_made_by_the_service_manager_is_said_and_nothing_runs(capsys, monkeypatch, tmp_path):
    windows_seams(monkeypatch, own=SY)
    for system, words in ((System(manager=False), "not started by the service manager (error 1063): this command is "
                                                  "run by Windows as the service Raqib2Agent; nothing runs"),
                          (System(register_error=OSError(5, "no")), "the service's handler was not registered "
                                                                    "(OSError); nothing runs")):
        run, built = runner(system, str(tmp_path / "Raqib2"))
        assert run.run() == 2 and built == [] and system.statuses() == []
        assert capsys.readouterr().err == "raqib2 agent service run: %s\n" % words
    system = System(connects=False)
    run, built = runner(system, str(tmp_path / "Raqib2"), connect_wait=0.2)
    assert run.run() == 2 and built == []
    system.release.set()
    assert "did not answer in 0 s; nothing runs" in capsys.readouterr().err
    assert not os.path.exists(str(tmp_path / "Raqib2"))


def test_its_code_refused_at_its_start_is_stopped_with_a_number_of_its_own_and_its_words_in_the_text(monkeypatch,
                                                                                                    tmp_path):
    lists = windows_seams(monkeypatch, own=SY)
    lists[agent.CODE] = USERS_MODIFY
    home, system = str(tmp_path / "Raqib2"), System()
    run, built = runner(system, home)
    assert run.run() == 2 and built == []
    assert system.statuses() == [(winsvc.START_PENDING, 0, 0, 0), (winsvc.STOPPED, 0, 1066, winsvc.EXIT_CODE)]
    said = text(home)
    assert "raqib2 agent service run: its code: %s is not protected: its list lets BU" % agent.CODE in said
    assert said.endswith("; nothing runs; STOPPED with 1066 and its own number %d (0x%08X: the code it runs was "
                         "refused by its judging at this start (ADR-0010 B-3))\n" % (winsvc.EXIT_CODE,
                                                                                    winsvc.EXIT_CODE))


def test_a_home_refused_is_said_on_the_error_stream_and_nothing_is_written_in_it(capsys, monkeypatch, tmp_path):
    home = str(tmp_path / "Raqib2")
    os.mkdir(home)
    lists = windows_seams(monkeypatch, own=SY)
    lists[home] = USERS_MODIFY
    system = System()
    run, built = runner(system, home)
    assert run.run() == 2 and built == [] and os.listdir(home) == []
    assert system.statuses()[-1] == (winsvc.STOPPED, 0, 1066, winsvc.EXIT_HOME)
    assert "its home %s: %s is not protected" % (home, home) in capsys.readouterr().err
    run, built = runner(System(env={}), None)
    assert run.run() == 2 and run.code == winsvc.EXIT_PLACE


@pytest.mark.parametrize("ends", ["raises", "by itself"])
def test_the_supervisor_ending_by_itself_is_stopped_with_a_failure_so_that_the_system_starts_it_again(
        ends, monkeypatch, tmp_path):
    windows_seams(monkeypatch, own=SY)
    home, system = str(tmp_path / "Raqib2"), System()
    run, _built = runner(system, home, supervisor=Supervisor(ends=ends))
    assert run.run() == 2
    assert system.statuses()[-1] == (winsvc.STOPPED, 0, 1066, winsvc.EXIT_ENDED)
    said = text(home)
    assert ("RuntimeError: a fault of the supervisor's" in said) == (ends == "raises")
    assert "STOPPED with 1066 and its own number %d" % winsvc.EXIT_ENDED in said


def test_a_stop_before_running_starts_nothing_and_is_stopped_with_exit_0(monkeypatch, tmp_path):
    windows_seams(monkeypatch, own=SY)
    home, system = str(tmp_path / "Raqib2"), System()
    supervisor = Supervisor()

    def build(place, out, **given):
        system.handler(1)   # the Stop comes while it is still starting
        return supervisor
    run = winsvc.Runner(system, home=home, build=build, end_wait=HUNG, whole=lambda place: place)
    assert run.run() == 0 and not supervisor.ran
    assert system.statuses() == [(winsvc.START_PENDING, 0, 0, 0), (winsvc.STOP_PENDING, 0, 0, 0),
                                 (winsvc.STOPPED, 0, 0, 0)]
    assert "a Stop came before it ran: nothing was started; STOPPED with exit 0" in text(home)


def test_the_text_is_bounded_ascii_and_ends_at_a_write_that_fails(tmp_path):
    raw = io.BytesIO()
    said = winsvc.Text(raw, most=200)
    said.write("caf\u00e9\n")
    said.write("x" * 300)
    said.write("more\n")
    assert raw.getvalue().startswith(b"caf\\xe9\n") and raw.getvalue().endswith(b"of 200 bytes; nothing more is "
                                                                                 b"written to it\n")
    assert len(raw.getvalue()) <= 200
    raw = io.BytesIO()
    raw.close()
    broken = winsvc.Text(raw)
    broken.write("a line\n")
    assert broken.failed == "ValueError"


def test_the_service_accepts_a_home_the_install_made_closed_when_it_runs_as_the_system(monkeypatch, tmp_path):
    home = str(tmp_path / "Raqib2")
    os.mkdir(home)
    cuts = []
    lists = windows_seams(monkeypatch, own=SY, cuts=cuts)
    lists[home] = CLOSED
    agent.home_made(home)
    agent.judged(home, 0o700, cut=True)
    agent.home_made(service.engine_home(home))
    assert cuts == [(service.engine_home(home), (SY, "S-1-5-32-544", SY))]
    lists[home] = CLOSED.replace("O:BA", "O:" + OWN_SID)   # a home owned by another account: refused as the system
    with pytest.raises(agent.Fault, match="its owner is"):
        agent.home_made(home)


def test_the_supervisor_is_built_as_linux_s_entry_builds_it_its_child_windows_own(monkeypatch, tmp_path):
    windows_seams(monkeypatch, own=SY)
    out = io.StringIO()
    supervisor = winsvc.build_supervisor(str(tmp_path), out)
    command, environ = service.windows_engine(str(tmp_path))
    assert supervisor.command == command and supervisor.environ == environ and supervisor.out is out
    assert supervisor.output == subprocess.DEVNULL and supervisor.beat == agent.BEAT
    with pytest.raises(agent.Fault):
        winsvc.build_supervisor(str(tmp_path), out, beat=5)


def test_on_windows_the_engine_s_watch_is_the_bundle_s_interpreter_given_our_code_and_the_word_engine():
    command, env = service.windows_engine("C:\\ProgramData\\Raqib2", code="C:\\Program Files\\Raqib2\\app",
                                          executable="C:\\Program Files\\Raqib2\\python\\python.exe",
                                          environ={"SystemRoot": "C:\\Windows", "PATH": "C:\\elsewhere"})
    assert command == ["C:\\Program Files\\Raqib2\\python\\python.exe", "-I", "-B", "C:\\Program Files\\Raqib2\\app",
                       "engine", "watch", "--host", "--no-page", "--no-notify", "--record-most", str(32 << 20)]
    place = os.path.join("C:\\ProgramData\\Raqib2", service.ENGINE_DIR)
    temp = os.path.join(place, service.TEMP_DIR)
    assert env == {"HOME": place, "USERPROFILE": place, "LANG": "C.UTF-8", "SystemRoot": "C:\\Windows",
                   "PATH": "C:\\Windows\\System32;C:\\Windows", "TEMP": temp, "TMP": temp}
    _command, env = service.windows_engine("C:\\x", environ={
        "SystemRoot": "C:\\%PATH%", "SYSTEMDRIVE": "C:", "ProgramData": "C:\\ProgramData", "windir": "C:\\Windows",
        "ComSpec": "C:\\Windows\\system32\\cmd.exe", "PATHEXT": ".COM;.EXE;.BAT", "TEMP": "C:\\Users\\user\\Temp"})
    assert "SystemRoot" not in env and "PATH" not in env   # D-10: each only where it is a whole path, a plain value
    assert (env["SystemDrive"], env["ProgramData"], env["windir"], env["PATHEXT"]) == (
        "C:", "C:\\ProgramData", "C:\\Windows", ".COM;.EXE;.BAT") and env["TEMP"] == env["TMP"] != "C:\\Users\\user\\Temp"
    _command, env = service.windows_engine("C:\\x", environ={"ComSpec": "C:\\a|b", "PATHEXT": ".EXE %x%"})
    assert "ComSpec" not in env and "PATHEXT" not in env
    with open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "packaging", "windows",
                           "__main__.py"), encoding="ascii") as handle:
        assert 'if argv[:1] == ["engine"]:' in handle.read()   # the word the bundle's entry dispatches


def test_at_a_stop_on_windows_the_child_is_asked_first_and_ended_hard_only_past_its_bound(monkeypatch, tmp_path):
    """ADR-0014 I-2 (P4.4b): ADR-0010 C-5's hard end is the last resort - a child that does not take the asking within
    ASK_WAIT is ended hard, and that is said with what it may leave; nothing is sent to it but the asking."""
    monkeypatch.setattr(service, "HARD_END", True)
    ticks = [0.0]
    supervisor = service.Supervisor(str(tmp_path), out=io.StringIO(), mono=lambda: ticks[0],
                                    sleep=lambda s: ticks.__setitem__(0, ticks[0] + s) or time.sleep(0.01))
    supervisor.child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(600)"])
    pid = supervisor.child.pid
    asked = []
    real = service.asked_end
    monkeypatch.setattr(service, "asked_end", lambda home, p: asked.append(p) or real(home, p))
    words = supervisor.end_child()
    assert asked == [pid] and ticks[0] >= service.ASK_WAIT   # asked, and waited for within its bound
    assert words == ("the engine's watch was asked to end and did NOT end within %d s: it was ended by the system's "
                     "hard end (TerminateProcess), its run cut, not closed: nothing of the protected places is left "
                     "on the machine by its feed's own state (none there)" % service.ASK_WAIT)
    assert not os.path.lexists(service.ask_path(str(tmp_path)))   # the asking not taken is not left for the next
    readme = open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "packaging", "windows",
                               "README"), encoding="ascii").read()
    assert "by the system's hard end (TerminateProcess): the engine's run is\ncut, not closed" in readme   # its last resort


def test_at_a_stop_on_windows_a_child_that_takes_the_asking_ends_closed_and_nothing_is_ended_hard(monkeypatch,
                                                                                                tmp_path):
    monkeypatch.setattr(service, "HARD_END", True)
    ticks = [0.0]
    supervisor = service.Supervisor(str(tmp_path), out=io.StringIO(), mono=lambda: ticks[0],
                                    sleep=lambda s: ticks.__setitem__(0, ticks[0] + s))

    class Asked(Child):   # it ends, closed, once it finds the asking naming it in its home
        def poll(self):
            path = service.ask_path(str(tmp_path))
            if self.code is None and os.path.exists(path):
                with open(path, encoding="ascii") as handle:
                    asked = json.load(handle)
                if asked == {"v": 1, "pid": self.pid}:   # removed once closed: Windows refuses it of an open file
                    os.remove(path)
                    self.code = self.returncode = 0
            return self.code

        def terminate(self):
            raise AssertionError("ended hard, though it took the asking")
    supervisor.child = Asked()
    words = supervisor.end_child()
    assert words == ("the engine's watch was asked to end and ended within %d s, its feeds closed as at a person's "
                     "interrupt: it ended with code 0" % service.ASK_WAIT)
    assert ticks[0] < 1 and not supervisor.unended


def test_what_a_watch_ended_hard_on_windows_may_leave_is_said_by_the_labels_of_its_feed_s_own_state(tmp_path):
    host = os.path.join(service.engine_home(str(tmp_path)), ".raqib", "host")
    os.makedirs(host)
    state = os.path.join(host, service.WINDOWS_STATE_NAME)
    with open(state, "w", encoding="ascii") as out:
        json.dump({"v": 4, "audit": {"before": 0, "set": 1, "at": "x"}, "audits_left": [], "entries": [
            {"path": "C:\\Data\\Keys", "label": "keys"}, {"path": "C:\\Data\\Docs", "label": "docs"}]}, out)
    said = service.left_on_windows(str(tmp_path))
    assert said == ('the watch\'s audit entry may be left on the protected place(s) "docs", "keys" (the next watch '
                    'takes back those no longer named); the audit of the file system may be left on: a watch that did '
                    'not close is never undone (ADR-0014 C-3)')
    assert "Data" not in said   # by the labels alone
    with open(state, "w", encoding="ascii") as out:
        json.dump({"v": 4, "audit": None, "audits_left": [], "entries": []}, out)
    assert service.left_on_windows(str(tmp_path)) == ("nothing of the protected places is left on the machine by its "
                                                      "feed's own state")
    with open(state, "w", encoding="ascii") as out:
        out.write("not json")
    assert "is not known: its feed's state could not be read (JSONDecodeError)" in service.left_on_windows(
        str(tmp_path))
    from raqib import host as engine_host, winprotected
    assert service.ASK_NAME == engine_host.STOP_ASKED_NAME and service.WINDOWS_STATE_NAME == winprotected.STATE_NAME


def test_the_command_line_has_run_and_status_on_windows_alone_and_linux_s_service_as_it_was(capsys):
    assert cli.main(["agent", "service", "run"]) == 2
    said = capsys.readouterr().err
    if os.name == "nt":   # read on GitHub's Windows: run from a console, the service manager did not start it
        assert "not started by the service manager (error 1063)" in said and said.rstrip().endswith("nothing runs")
    else:
        assert "Windows alone" in said
    args = cli.parser().parse_args(["agent", "service", "--home", "x", "--beat", "60"])
    assert args.action is None and args.home == "x"
    assert cli.parser().parse_args(["agent", "service", "run"]).action == "run"


# --- ADR-0010 Amendment D: the stop, the job, the child's words, the numbers ------------------------------------------

def test_a_stop_sets_the_supervisor_s_stop_itself_where_the_interrupt_fails(monkeypatch, tmp_path):
    # D-6: a failing raise_interrupt must not leave STOP_PENDING for ever
    windows_seams(monkeypatch, own=SY)
    home, system = str(tmp_path / "Raqib2"), System(interrupt_error=OSError(5, "no"))
    system.stop_when_running()
    run, _built = runner(system, home)
    assert run.run() == 0 and run.supervisor.stopping and run.interrupts == 0
    assert system.statuses()[-1] == (winsvc.STOPPED, 0, 0, 0)
    assert "the control 1 could not be acted on: OSError" in text(home)


def test_while_it_judges_it_says_it_is_still_starting_with_a_moving_check_point(monkeypatch, tmp_path):
    windows_seams(monkeypatch, own=SY)
    judged = agent.code_judged
    home, system = str(tmp_path / "Raqib2"), System()

    def judging(**kw):   # S-1: it judges until three check-points were said, however slow the machine is to say them
        end = time.monotonic() + HUNG
        while len([p for p in list(system.points) if p[0] == winsvc.START_PENDING and p[1]]) < 3 and (
                time.monotonic() < end):
            time.sleep(0.01)
        return judged(**kw)
    monkeypatch.setattr(agent, "code_judged", judging)
    system.stop_when_running()
    run, _built = runner(system, home)
    run.raise_every = 0.05
    assert run.run() == 0
    points = [point for state, point, hint in system.points if state == winsvc.START_PENDING and point]
    assert len(points) >= 3 and points == list(range(1, len(points) + 1))
    assert all(hint == winsvc.START_WAIT_HINT for state, point, hint in system.points if point)
    assert not [p for p in system.points[system.points.index((winsvc.RUNNING, 0, 0)):] if p[1]]   # none after


@pytest.mark.parametrize("how, number", [("unended", winsvc.EXIT_NOT_ENDED), ("rejudged", winsvc.EXIT_REJUDGED),
                                         ("text ended", winsvc.EXIT_TEXT_ENDED)])
def test_a_hard_end_not_seen_a_judging_refused_after_running_and_a_text_ended_each_have_a_number(how, number,
                                                                                               monkeypatch, tmp_path):
    windows_seams(monkeypatch, own=SY)
    home, system = str(tmp_path / "Raqib2"), System()

    class Ending(Supervisor):
        def run(self):
            if how == "rejudged":
                raise agent.Fault("%s is not protected: its list lets BU write" % agent.CODE)
            if how == "unended":
                self.unended = True
            else:
                runner_.text.failed = "OSError"
            return super().run()
    system.stop_when_running()
    runner_, _built = runner(system, home, supervisor=Ending())
    assert runner_.run() == 2
    assert system.statuses()[-1] == (winsvc.STOPPED, 0, 1066, number)
    assert number in winsvc.EXIT_WORDS and winsvc.told(number).startswith("STOPPED with 1066 and its own number")


class Child:
    """A stand-in for a child: it lives until it is ended (or never, where it does not end)."""

    def __init__(self, ends=True):
        self.code, self.ends, self.pid, self._handle, self.stderr = None, ends, 99, 7, None

    def poll(self):
        return self.code

    def terminate(self):
        if self.ends:
            self.code = 1

    kill = terminate

    def wait(self, timeout=None):
        return self.code


class Job:
    def __init__(self, fault=None):
        self.fault, self.held = fault, []

    def hold(self, child):
        self.held.append(child.pid)
        return self.fault


def test_on_windows_the_child_is_held_in_a_job_and_ended_at_once_where_it_cannot_be(monkeypatch, tmp_path):
    # D-2: no child outside a job of the system's that ends it with the service
    children = []
    monkeypatch.setattr(service.subprocess, "Popen", lambda *a, **k: children.append(Child()) or children[-1])
    out = io.StringIO()
    held = service.Supervisor(str(tmp_path), out=out, job=Job(), version=lambda: service.carried.VERSION)
    held.start()
    assert held.child is children[0] and held.job.held == [99] and children[0].code is None
    refused = service.Supervisor(str(tmp_path), out=out, job=Job("AssignProcessToJobObject answered 5"),
                                 version=lambda: service.carried.VERSION)
    refused.start()
    assert refused.child is None and children[1].code == 1 and refused.deaths == 1
    assert ("it could not be held in a job of the system's that ends it with the service: AssignProcessToJobObject "
            "answered 5; it was seen ended") in out.getvalue()
    assert not refused.unended and not refused.stopping
    assert service.Supervisor(str(tmp_path)).job is None or service.HARD_END   # Linux: the unit's cgroup ends it
    # G-8: a child not seen ended is said as that, and the service stops with a failure (EXIT_NOT_ENDED)
    monkeypatch.setattr(service.subprocess, "Popen", lambda *a, **k: children.append(Child(ends=False)) or children[-1])
    stubborn = service.Supervisor(str(tmp_path), out=out, job=Job("AssignProcessToJobObject answered 5"),
                                  version=lambda: service.carried.VERSION)
    stubborn.start()
    assert stubborn.child is None and stubborn.unended and stubborn.stopping and children[2].code is None
    assert "it was NOT seen ended in %d s: the service stops, with a failure" % service.STOP_WAIT in out.getvalue()


def test_at_a_stop_a_hard_end_not_seen_is_said_and_kept(monkeypatch, tmp_path):
    monkeypatch.setattr(service, "HARD_END", True)
    ticks = [0.0]
    supervisor = service.Supervisor(str(tmp_path), out=io.StringIO(), job=Job(), mono=lambda: ticks[0],
                                    sleep=lambda s: ticks.__setitem__(0, ticks[0] + s))
    supervisor.child = Child(ends=False)
    assert supervisor.end_child().endswith("; it was NOT seen ended in %d s" % service.STOP_WAIT)
    assert supervisor.unended and ticks[0] >= service.ASK_WAIT + service.STOP_WAIT


def test_the_first_start_looks_whether_a_watch_holds_the_home_and_a_stop_before_starts_nothing(monkeypatch,
                                                                                              tmp_path):
    # D-2, D-6: the first start is looked at as later ones are; the stop is looked at before judging and starting
    started = []
    monkeypatch.setattr(agent, "code_judged", lambda **kw: 0)   # the checkout's own code is not this test's
    monkeypatch.setattr(service.Supervisor, "start", lambda self: started.append(1))
    monkeypatch.setattr(service.Supervisor, "send", lambda self, force=False, last=None: None)
    monkeypatch.setattr(service, "heartbeat", lambda path, wall: (4242, True, "pid 4242, 3 s ago"))
    out = io.StringIO()
    supervisor = service.Supervisor(str(tmp_path / "home"), out=out, job=Job(), sleep=lambda s: None)
    assert supervisor.run(ticks=1) == 0 and started == []
    assert "a watch still holds this home (pid 4242, 3 s ago; the engine refuses a second watch" in out.getvalue()
    monkeypatch.setattr(service, "heartbeat", lambda path, wall: (None, False, "none"))
    stopped = service.Supervisor(str(tmp_path / "other"), out=io.StringIO(), job=Job(), sleep=lambda s: None)
    stopped.stopping = True
    assert stopped.run(ticks=1) == 0 and started == [] and not os.path.exists(str(tmp_path / "other"))
    fresh = service.Supervisor(str(tmp_path / "third"), out=io.StringIO(), job=Job(), sleep=lambda s: None)
    assert fresh.run(ticks=1) == 0 and started == [1]


def test_the_child_s_error_stream_is_kept_bounded_in_the_engine_s_home(monkeypatch, tmp_path):
    # D-10: kept, the one before kept once, bounded with its last line
    monkeypatch.setattr(service, "ERRORS_MOST", 300)
    home = str(tmp_path)
    os.makedirs(service.engine_home(home))
    errors = os.path.join(service.engine_home(home), service.ERRORS_NAME)
    with open(errors, "w") as handle:
        handle.write("the run before\n")
    supervisor = service.Supervisor(home, out=io.StringIO(), job=Job(), version=lambda: service.carried.VERSION,
                                    command=[sys.executable, "-c", "import sys; sys.stderr.write('x' * 5000)"],
                                    errors=errors)
    supervisor.start()
    supervisor.child.wait(30)
    end = time.monotonic() + HUNG
    while time.monotonic() < end and not open(errors, "rb").read().endswith(b"is not kept\n"):
        time.sleep(0.05)
    with open(errors, "rb") as handle:
        kept = handle.read()
    assert kept.startswith(b"xxx") and kept.endswith(b"the engine's error stream reached its bound of 300 bytes; "
                                                     b"the rest is not kept\n") and len(kept) <= 300
    with open(os.path.join(service.engine_home(home), service.ERRORS_BEFORE)) as handle:
        assert handle.read() == "the run before\n"


def test_the_runner_takes_its_home_from_its_command_alone(monkeypatch, tmp_path, capsys):
    # D-8: never from an environment; a home not a whole path of a drive refused
    windows_seams(monkeypatch, own=SY)
    for home in (None, "relative\\Raqib2", "C:\\ProgramData\\Raqib2 "):
        run = winsvc.Runner(System(env={"ProgramData": "C:\\ProgramData"}), home=home, build=lambda *a, **k: None,
                            end_wait=HUNG)
        assert run.run() == 2 and run.code == winsvc.EXIT_PLACE
        assert "its home was not given by --home in its command" in capsys.readouterr().err
    args = cli.parser().parse_args(["agent", "service", "run", "--home", STATE])
    assert args.action == "run" and args.home == STATE



@pytest.mark.parametrize("path", ["C:\\NUL", "C:\\a\\con.txt", "C:\\COM1", "C:\\x\\lpt9.log", "C:\\Aux", "C:\\prn.a.b"])
def test_a_part_that_is_one_of_the_system_s_device_names_is_refused(path):
    # G-8
    assert winsvc.drive_path(path) is None


@pytest.mark.parametrize("path", ["C:\\console", "C:\\COM10", "C:\\nully", "C:\\Program Files\\Raqib2"])
def test_a_name_that_only_begins_as_a_device_s_is_taken(path):
    assert winsvc.drive_path(path) == path


def test_the_whole_of_a_stop_s_asking_stays_inside_the_wait_the_service_tells_the_system():
    """ADR-0014 I-2 (P4.4b): the asking, the hard end only past it, and the sender's last pass - each bounded - together
    inside the STOP_PENDING wait the runner tells the system; and the uninstall's own wait for the stop past them."""
    from raqib2 import wininstall
    whole = service.ASK_WAIT + service.STOP_WAIT + service.PASS_MOST
    assert (service.ASK_WAIT, service.STOP_WAIT, service.PASS_MOST, whole) == (25, 20, 10, 55)
    assert whole * 1000 <= winsvc.STOP_WAIT_HINT == 60000 and wininstall.STOP_BOUND > whole
