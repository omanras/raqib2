"""`raqib2 agent install` and `raqib2 agent uninstall [--purge]` on Windows (ADR-0010 decision 5, Amendments A-3 and
C-4): in Python, run by the bundle's own interpreter from the unpacked bundle - packaging/windows/install.cmd and
uninstall.cmd only call it with the arguments given - by an administrator.

install takes what Linux's install-agent takes: `--server URL` with `--token-file FILE` or `--later`, `--ca FILE` or
`--system-store`, `--name NAME`. In order, each said in one line, and at the first that fails what was made is removed
and that is said:
1. the system: Windows, x64 (AMD64), run by an administrator (shell32's IsUserAnAdmin);
2. the places: the code's folder PLACE under the folder the environment names ProgramFiles, and the state's folder
   PLACE under the one it names ProgramData - each name read from the environment and refused where absent or not a
   whole path of a drive; the service's command made and refused where a path holds a double quote, a percent sign
   or a character not printable (winsvc.command_for); the code's folder must not be there (a second install says to
   uninstall first), nor a service of the name; the state's folder made with the closed list - the system and
   administrators alone, the engine's measured text (raqib.winservice.MADE_WITH) - in the one call that makes it
   (the engine's System.make_closed), and where a thing of that name is there already it is taken only where it is
   judged ours (winlist.judge_path: a secret's, cut, nothing widened for the account this runs as) and otherwise
   refused, nothing made (A-3);
3. the bundle's python/ and app/ copied under the code's folder, each file held to the bundle's SHA256SUMS before and
   after its copy; a file under them that the list does not name (the interpreter's caches) is not copied, and said;
4. the code judged whole from its new place (agent.code_judged's road, on the folders copied);
5. the service made, read back and held (winsvc.Services.make);
6. the enrolment by the installed agent's own code, its home the state's folder - or `--later`, said;
7. the service started and its state read until running or START_BOUND seconds, said either way.
uninstall: the service stopped and removed where it is ours (nothing of a service of the name without our mark is
touched, and nothing more is done); no process of ours left running, said (one running is a refusal: the code is
not removed under it); the code's folder removed; the state left, and said - with `--purge` removed too, only where
it is judged ours. Every call of the system is a seam (Machine): a test hands its own."""

import hashlib
import os
import platform
import shutil
import stat
import subprocess

from raqib import winservice

from raqib2 import agent, winlist, winsvc

PLACE = winsvc.PLACE
SUMS = "SHA256SUMS"
PARTS = ("python", "app")       # the bundle's folders copied
START_BOUND = 60                # seconds the service is read for, until running
STOP_BOUND = 60                 # seconds the service is read for, until stopped and until removed
GONE_BOUND = 30                 # seconds a process of ours is looked for, until none is left
ALREADY_EXISTS = winservice.ALREADY_EXISTS   # 183
ENROL_WAIT = 120                # seconds the installed agent's enrolment is given
SAID_MOST = 2000


class Machine:
    """Every call the install and the uninstall make of the system, here alone (a test hands an object of its own)."""

    def system(self):
        return agent.SYSTEM

    def machine(self):
        return platform.machine()

    def admin(self):
        import ctypes
        return bool(ctypes.WinDLL("shell32").IsUserAnAdmin())

    def getenv(self, name):
        return os.environ.get(name)

    def whole(self, text):
        return winsvc.drive_path(text)

    def command(self, code):
        return winsvc.command_for(code)

    def bundle(self):
        """The unpacked bundle this runs from: the folder above the folder of our code."""
        return os.path.dirname(agent.CODE)

    def make_closed(self, path):
        return winservice.System().make_closed(path, winservice.MADE_WITH)

    def services(self):
        return winsvc.Services()

    def run(self, argv, timeout):
        return subprocess.run(argv, capture_output=True, timeout=timeout, shell=False)

    def pause(self, seconds):
        import time
        time.sleep(seconds)

    def processes(self):
        """[(pid, the whole path of its program)] of the processes this one may ask, by the system's calls."""
        import ctypes
        from ctypes import wintypes
        k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        k32.K32EnumProcesses.argtypes = [ctypes.POINTER(wintypes.DWORD), wintypes.DWORD,
                                         ctypes.POINTER(wintypes.DWORD)]
        k32.OpenProcess.restype = wintypes.HANDLE
        k32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
        k32.QueryFullProcessImageNameW.argtypes = [wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR,
                                                   ctypes.POINTER(wintypes.DWORD)]
        k32.CloseHandle.argtypes = [wintypes.HANDLE]
        pids, used = (wintypes.DWORD * 8192)(), wintypes.DWORD(0)
        if not k32.K32EnumProcesses(pids, ctypes.sizeof(pids), ctypes.byref(used)):
            raise OSError(ctypes.get_last_error(), "the processes were not listed")
        found = []
        for pid in list(pids)[:used.value // ctypes.sizeof(wintypes.DWORD)]:
            handle = k32.OpenProcess(0x1000, False, pid)   # PROCESS_QUERY_LIMITED_INFORMATION
            if not handle:
                continue
            try:
                name, size = ctypes.create_unicode_buffer(1024), wintypes.DWORD(1024)
                if k32.QueryFullProcessImageNameW(handle, 0, name, ctypes.byref(size)):
                    found.append((pid, name.value))
            finally:
                k32.CloseHandle(handle)
        return found


class Fault(Exception):
    """A refusal, in words."""


def digest(path):
    with open(path, "rb") as handle:
        return hashlib.sha256(handle.read()).hexdigest()


def listed(top):
    """The bundle's SHA256SUMS: {name relative, with /: its sha256} of the files under PARTS."""
    with open(os.path.join(top, SUMS), encoding="ascii") as handle:
        lines = handle.read().splitlines()
    found = {}
    for line in lines:
        rel, value = line[66:], line[:64]
        if len(line) < 67 or line[64:66] != "  " or len(value.strip("0123456789abcdef")) or rel in found:
            raise Fault("the bundle's %s has a line that is not one it reads: %r" % (SUMS, line[:120]))
        if any(part in ("", ".", "..") for part in rel.split("/")) or "\\" in rel or ":" in rel:
            raise Fault("the bundle's %s names %r, not a plain relative name" % (SUMS, rel[:120]))
        if rel.split("/")[0] in PARTS:
            found[rel] = value
    return found


def places(m):
    """(the code's folder, the state's folder) from the environment, or Fault."""
    got = []
    for name in ("ProgramFiles", "ProgramData"):
        base = m.whole(m.getenv(name))
        if base is None:
            raise Fault("the folder the environment names %s is not there, or is not a whole path of a drive" % name)
        got.append(os.path.join(base, PLACE))
    return tuple(got)


def system_checked(m, say):
    if m.system() != "nt":
        raise Fault("Windows alone (on Linux the endpoint is installed by install-agent.sh)")
    if str(m.machine()).upper() != "AMD64":
        raise Fault("this bundle is for x64 (AMD64); this machine is %s" % bounded(m.machine()))
    try:
        admin = m.admin()
    except Exception as exc:
        raise Fault("whether this runs as an administrator could not be read (%s)" % type(exc).__name__)
    if not admin:
        raise Fault("not run by an administrator: open the shell as an administrator")
    say("1. the system: Windows, x64, run by an administrator")


def bounded(value, most=SAID_MOST):
    return winsvc.bounded(value, most)


def ours(path, m):
    """A-3: None where the thing at path is judged ours as the state's folder (a secret's, cut, nothing widened for
    the account this runs as), else the refusal's words."""
    answer, _text, _owner = winlist.judge_path(path, secret=True, own=None, cut=True, reader=agent.READ_LIST)
    return answer


def removed(path):
    """A folder of ours removed, a link or a point of reparse refused; None, or the fault in words."""
    try:
        st = os.lstat(path)
    except FileNotFoundError:
        return None
    if stat.S_ISLNK(st.st_mode) or getattr(st, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
        return "%s is a link or a point of reparse: not removed" % path
    try:
        shutil.rmtree(path)
    except OSError as exc:
        return "%s was not removed whole (%s)" % (path, type(exc).__name__)
    return None


def copied(top, code, say):
    """C-4: the bundle's PARTS copied under code, each file held to the list before and after its copy."""
    names = listed(top)
    if not [rel for rel in names if rel.startswith("python/")] or not [rel for rel in names if rel.startswith("app/")]:
        raise Fault("the bundle's %s names no file of python/ or of app/" % SUMS)
    left = 0
    for part in PARTS:
        for base, folders, files in os.walk(os.path.join(top, part)):
            folders.sort()
            for name in files:
                rel = os.path.relpath(os.path.join(base, name), top).replace(os.sep, "/")
                if rel not in names:
                    left += 1
    for rel in sorted(names):
        source, target = os.path.join(top, *rel.split("/")), os.path.join(code, *rel.split("/"))
        if os.path.islink(source) or not os.path.isfile(source) or digest(source) != names[rel]:
            raise Fault("the bundle's %s is not the file its %s names: nothing of it is copied" % (rel, SUMS))
        os.makedirs(os.path.dirname(target), exist_ok=True)
        with open(source, "rb") as given, open(target, "xb") as made:
            shutil.copyfileobj(given, made)
        if digest(target) != names[rel]:
            raise Fault("%s, copied, is not the file the bundle's %s names" % (target, SUMS))
    say("3. the code: %d files of the bundle's python/ and app/ copied under %s, each held to its %s before and "
        "after%s" % (len(names), code, SUMS, "; %d files there that it does not name (the interpreter's caches) are "
                     "not copied" % left if left else ""))


def install(args, m=None, say=print):
    """C-4: 0 where installed and read as running; 2 where refused, what was made removed and said."""
    m = m or Machine()
    made = []   # (what, how it is undone), in the order made

    def undo():
        for what, how in reversed(made):
            try:
                fault = how()
            except Exception as exc:
                fault = "%s" % type(exc).__name__
            say("undone: %s%s" % (what, "" if not fault else ": NOT removed (%s)" % fault))
    try:
        if args.server is None and not args.later:
            raise Fault("--server URL with --token-file FILE, or --later")
        if args.later and (args.server or args.token_file or args.ca or args.system_store or args.name):
            raise Fault("--later enrols nothing: no --server, --token-file, --ca, --system-store or --name with it")
        if args.server is not None and not args.token_file:
            raise Fault("--server with --token-file FILE (the enrolment token)")
        if args.ca and args.system_store:
            raise Fault("--ca FILE or --system-store, not both")
        system_checked(m, say)
        code, state = places(m)
        command, why = m.command(code)
        if command is None:
            raise Fault(why)
        if os.path.lexists(code):
            raise Fault("%s is there already: uninstall first (`agent uninstall`)" % code)
        services = m.services()
        if services.read() is not None:
            raise Fault("a service named %s is there already: uninstall first, or, where it is not ours, nothing of "
                        "it is touched" % winsvc.NAME)
        got = m.make_closed(state)
        if got == 0:
            made.append(("the state's folder %s" % state, lambda: removed(state)))
            said = "made with its list closed (the system and administrators alone) in the one call that made it"
        elif got == ALREADY_EXISTS:
            answer = ours(state, m)
            if answer is not None:
                raise Fault("%s is there already and is not ours (A-3): it %s; nothing is made" % (state, answer))
            said = "there already, judged ours (the system's and administrators' alone, cut): taken"
        else:
            raise Fault("%s could not be made (the system's error %s)" % (state, got))
        os.mkdir(code)
        made.append(("the code's folder %s" % code, lambda: removed(code)))
        say("2. the places: the code %s (made); the state %s, %s" % (code, state, said))
        copied(m.bundle(), code, say)
        try:
            count = agent.code_judged([os.path.join(code, "app"), os.path.join(code, "python")])
        except agent.Fault as exc:
            raise Fault("the code copied was refused by its judging: %s" % exc)
        say("4. the code judged whole from its new place: %d things, none that another may write" % count)
        try:
            services.make(command, lambda words: say("5. " + words))
        except winsvc.Fault as exc:
            raise Fault(str(exc))
        made.append(("the service %s" % winsvc.NAME, lambda: removed_service(services)))
        python, app = os.path.join(code, "python", "python.exe"), os.path.join(code, "app")
        if args.later:
            say("6. the enrolment: not made (--later); enrol with `%s %s agent enrol --server URL --token-file FILE "
                "--home %s` as an administrator" % (python, app, state))
        else:
            argv = [python, app, "agent", "enrol", "--server", args.server, "--token-file", args.token_file,
                    "--home", state] + (["--ca", args.ca] if args.ca else []) + (
                        ["--name", args.name] if args.name else [])
            try:
                done = m.run(argv, ENROL_WAIT)
            except Exception as exc:
                raise Fault("the installed agent's enrolment could not be run (%s)" % type(exc).__name__)
            words = bounded((done.stdout or b"") + b" " + (done.stderr or b""))
            if done.returncode != 0:
                raise Fault("the installed agent's enrolment answered %d: %s" % (done.returncode, words))
            made.append(("the enrolment (%s)" % agent.WITHDRAW, lambda: None))
            say("6. the enrolment, by the installed agent's own code: %s" % words)
        try:
            got = services.start(START_BOUND)
        except winsvc.Fault as exc:
            raise Fault(str(exc))
        say("7. the service started and read: %s" % winsvc.summary(got))
    except (Fault, agent.Fault, winsvc.Fault, OSError) as exc:
        say("refused: %s" % (exc if not isinstance(exc, OSError) else "%s (%s)" % (exc, type(exc).__name__)))
        undo()
        say("not installed")
        return 2
    say("installed: the service %s runs the agent from %s; its state is %s" % (winsvc.NAME, code, state))
    return 0


def removed_service(services):
    try:
        services.remove(STOP_BOUND, lambda _words: None)
    except winsvc.Fault as exc:
        return str(exc)
    return None


def under(path, folder):
    return os.path.normcase(path).startswith(os.path.normcase(folder.rstrip("\\/")) + os.path.normcase(os.sep))


def uninstall(args, m=None, say=print):
    """C-4: 0 where the service and the code are removed (and with --purge the state); 2 where refused."""
    m = m or Machine()
    try:
        system_checked(m, say)
        code, state = places(m)
        services = m.services()
        try:
            services.remove(STOP_BOUND, lambda words: say("2. " + words))
        except winsvc.Fault as exc:
            raise Fault(str(exc))
        end = 0
        left = []
        while True:
            try:
                left = [(pid, path) for pid, path in m.processes() if under(path, code)]
            except OSError as exc:
                raise Fault("the processes could not be listed (%s): the code is not removed" % type(exc).__name__)
            if not left or end >= GONE_BOUND:
                break
            m.pause(1)
            end += 1
        if left:
            raise Fault("processes of ours still run (%s): the code's folder is not removed" % ", ".join(
                "pid %d" % pid for pid, _path in left))
        say("3. no process of ours is left running")
        if os.path.lexists(code):
            fault = removed(code)
            if fault is not None:
                raise Fault(fault)
            say("4. the code's folder %s: removed" % code)
        else:
            say("4. the code's folder %s: not there" % code)
        if not os.path.lexists(state):
            say("5. the state's folder %s: not there" % state)
        elif not args.purge:
            say("5. the state's folder %s: left (its credential and the engine's record; --purge removes it)" % state)
        else:
            answer = ours(state, m)
            if answer is not None:
                raise Fault("%s is not judged ours: it %s; it is not removed" % (state, answer))
            fault = removed(state)
            if fault is not None:
                raise Fault(fault)
            say("5. the state's folder %s: removed (--purge)" % state)
    except (Fault, winsvc.Fault, OSError) as exc:
        say("refused: %s" % exc)
        say("not uninstalled whole")
        return 2
    say("uninstalled")
    return 0


def main(args):
    """`raqib2 agent install ...` and `raqib2 agent uninstall [--purge]`."""
    words = "raqib2 agent %s: " % args.agent_command
    say = lambda text: print(words + text, flush=True)   # noqa: E731
    return install(args, say=say) if args.agent_command == "install" else uninstall(args, say=say)
