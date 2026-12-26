"""`raqib2 agent install` and `raqib2 agent uninstall [--purge]` on Windows (ADR-0010 decision 5, Amendments A-3, C-4
and D): in Python, run by the bundle's own interpreter from the unpacked bundle - packaging/windows/install.cmd and
uninstall.cmd only call it with the arguments given - by an administrator.

install takes what Linux's install-agent takes: `--server URL` with `--token-file FILE` or `--later`, `--ca FILE` or
`--system-store`, `--name NAME`. In order, each said in one line, and at the first that fails - or whatever ends it
part way, an interrupt included (D-4) - what was made is removed and that is said, then the fault:
1. the system: Windows, x64 (AMD64), run by an administrator (shell32's IsUserAnAdmin);
2. the places: the code's folder PLACE under the folder the environment names ProgramFiles, and the state's folder
   PLACE under the one it names ProgramData - each name read from the environment and refused where absent or not a
   whole path of a drive (winsvc.drive_path, D-8); the service's command made, naming the state's folder as its home,
   and refused where a path is not plain (winsvc.command_for); the code's folder must not be there (a second install
   says to uninstall first), nor a service of the name; the state's folder made with the closed list - the system and
   administrators alone, the engine's measured text (raqib.winservice.MADE_WITH) - in the one call that makes it (the
   engine's System.make_closed); where a thing of that name is there already it is taken only where it is a folder
   (not a file, a link or a point of reparse), owned by the system or administrators alone, its list closed and cut,
   and everything beneath it judged the same way (D-7); else refused, nothing made;
3. the bundle's python/ and app/ copied under the code's folder, each file held to the bundle's SHA256SUMS before and
   after its copy; a file under them that the list does not name is not copied, and said; the install's mark
   (MARK_NAME) written in the code's folder, without which uninstall removes nothing of it (D-9);
4. the code judged whole from its new place (agent.code_judged's road, on the folders copied);
5. the service made, read back and held (winsvc.Services.make);
6. the enrolment by the installed agent's own code, its home the state's folder, the engine's events file its own,
   its name in the one-item form, and the console's certificates - where given - copied into the state's folder and
   named by the copy's whole path (D-1: whoever may write that file decides which console is trusted); or `--later`;
   `--system-store` said;
7. the service started and its state read until running or START_BOUND seconds; where it is not, the number the
   manager holds with its words and the service's text file, bounded, are said BEFORE anything is undone (D-3);
8. (ADR-0015 C-3) the start at sign-in: one value, RUN_NAME, under the machine's own Run key (HKEY_LOCAL_MACHINE\
   RUN_KEY), its command whole and quoted - the bundle's own interpreter without a console window (pythonw.exe) and
   the bundle's app, then `status --keep` - written as a text (REG_SZ) and read back as written; a value of that name
   there before is refused, never replaced. `--no-autostart` leaves it out, said. A person can end the command, and
   nothing brings it back before the next sign-in: said.
uninstall: refused where it runs from the installed copy (D-9); the service, where it is ours, stopped; the start at
sign-in taken away (ADR-0015 C-3) - the value RUN_NAME, only where its command is this install's own, else left and
said - or said not there, read again after; no process of ours left (its own pid excluded; a process it could not
read counted and said; one left is a refusal and nothing is removed - a person's status command among them, said as
such); only then the service removed (nothing of a service of the name without our mark is touched) and the code's
folder - only where it is a folder, not a link, and holds the install's mark; the state left, and said - with
`--purge` removed too, only where it is judged ours as D-7 judges. Every call of the system is a seam (Machine)."""

import hashlib
import base64
import json
import ntpath
import os
import re
import platform
import shutil
import stat
import subprocess

from raqib import winservice

from raqib2 import __version__, agent, service, winlist, winsvc

PLACE = winsvc.PLACE
SUMS = "SHA256SUMS"
PARTS = ("python", "app")       # the bundle's folders copied
MARK_NAME = "raqib2-install.txt"   # D-9: the install's mark in the code's folder
MARK_LINE = "%s %s installed by raqib2 %s\n"   # the mark, the service's name, the version
CA_NAME = "console-ca.pem"      # D-1: the console's certificates, copied into the state's folder
CA_MOST = 1 << 20               # bytes of that file read at most
TEXT_SAID = 3000                # D-3: characters of the service's text file said where its start failed
START_BOUND = 60                # seconds the service is read for, until running
STOP_BOUND = 90                 # seconds the service is read for, until stopped and until removed (ADR-0014 I-2:
#                                 past the 55 s at most its Stop asks its watch, ends it hard and sends, winsvc)
GONE_BOUND = 30                 # seconds a process of ours is looked for, until none is left
ALREADY_EXISTS = winservice.ALREADY_EXISTS   # 183
ENROL_WAIT = 120                # seconds the installed agent's enrolment is given
SAID_MOST = 2000
OWNERS = ("SY", "BA", winlist.SYSTEM_SID, winlist.ADMINISTRATORS_SID)   # D-7: the state's owners, alone
RUN_KEY = r"SOFTWARE\Microsoft\Windows\CurrentVersion\Run"   # ADR-0015 C-3: the machine's own, under HKEY_LOCAL_MACHINE
RUN_NAME = "Raqib2Status"       # C-3: the value that starts `raqib2 status --keep` at each person's sign-in
RUN_SAID = "HKEY_LOCAL_MACHINE\\%s" % RUN_KEY
WINDOWLESS = "pythonw.exe"      # C-3: the bundle's own interpreter without a console window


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

    def registry(self, key, value):
        """G-4: (data, type) of a value under HKEY_LOCAL_MACHINE, read by the standard library's winreg."""
        import winreg
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, key) as handle:
            return winreg.QueryValueEx(handle, value)

    def system_drive(self):
        """ADR-0010 I-2: the drive of the system's own folder, read by the system's call (winlist.system_folder),
        never from the environment. OSError where it cannot be read."""
        folder, fault = winlist.system_folder()
        drive = ntpath.splitdrive(folder)[0] if folder else ""
        if not re.fullmatch(r"[A-Za-z]:", drive):
            raise OSError(fault or "no drive in the system's folder")
        return drive

    def ours(self, path):
        """G-4: None where the folder's owner and list are ours - the system's and administrators' alone (winlist,
        own=None, and owner_trusted) - else the words."""
        answer, text, owner = winlist.judge_path(path, secret=False, own=None, reader=agent.READ_LIST)
        if answer is not None:
            return answer
        try:
            short = winlist.parse(text)["owner"]
        except Exception:
            short = None
        if not owner_trusted(short, owner):
            return "is owned by %s, not by the system, administrators or the machine's built-in administrator" % (
                owner or short)
        return None

    def whole(self, text):
        return winsvc.drive_path(text)

    def command(self, code, state):
        return winsvc.command_for(code, state)

    def status(self, code):
        return status_command(code)   # ADR-0015 C-3

    def bundle(self):
        """The unpacked bundle this runs from: the folder above the folder of our code."""
        return os.path.dirname(agent.CODE)

    def code(self):
        return agent.CODE

    def pid(self):
        return os.getpid()

    def make_closed(self, path):
        return winservice.System().make_closed(path, winservice.MADE_WITH)

    def run_value(self, name):
        """ADR-0015 C-3: (data, type) of a value under the machine's own Run key as the system holds it (its 64-bit
        view), read by the standard library's winreg; None where the value is not there."""
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, RUN_KEY, 0,
                                winreg.KEY_QUERY_VALUE | winreg.KEY_WOW64_64KEY) as handle:
                return winreg.QueryValueEx(handle, name)
        except FileNotFoundError:
            return None

    def run_value_set(self, name, data):
        """C-3: the value written as a text (REG_SZ), never one that refers to the environment."""
        import winreg
        with winreg.CreateKeyEx(winreg.HKEY_LOCAL_MACHINE, RUN_KEY, 0,
                                winreg.KEY_SET_VALUE | winreg.KEY_WOW64_64KEY) as handle:
            winreg.SetValueEx(handle, name, 0, winreg.REG_SZ, data)

    def run_value_removed(self, name):
        """C-3: the value taken away; FileNotFoundError where it is not there."""
        import winreg
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, RUN_KEY, 0,
                            winreg.KEY_SET_VALUE | winreg.KEY_WOW64_64KEY) as handle:
            winreg.DeleteValue(handle, name)

    def services(self):
        return winsvc.Services()

    def run(self, argv, timeout):
        return subprocess.run(argv, capture_output=True, timeout=timeout, shell=False)

    def pause(self, seconds):
        import time
        time.sleep(seconds)

    def processes(self):
        """([(pid, the whole path of its program)], the count of processes it could not read), by the system's
        calls; OSError where the processes cannot be listed."""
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
        size = 4096
        while True:
            pids, used = (wintypes.DWORD * size)(), wintypes.DWORD(0)
            if not k32.K32EnumProcesses(pids, ctypes.sizeof(pids), ctypes.byref(used)):
                raise OSError(ctypes.get_last_error(), "the processes were not listed")
            if used.value < ctypes.sizeof(pids) or size >= 1 << 20:
                break
            size *= 4
        found, unread = [], 0
        for pid in list(pids)[:used.value // ctypes.sizeof(wintypes.DWORD)]:
            if pid in (0, 4):   # the system's idle and its own process: no program of a path
                continue
            handle = k32.OpenProcess(0x1000, False, pid)   # PROCESS_QUERY_LIMITED_INFORMATION
            if not handle:
                unread += 1
                continue
            try:
                name, length = ctypes.create_unicode_buffer(32768), wintypes.DWORD(32768)
                if k32.QueryFullProcessImageNameW(handle, 0, name, ctypes.byref(length)):
                    found.append((pid, name.value))
                else:
                    unread += 1
            finally:
                k32.CloseHandle(handle)
        return found, unread


class Fault(Exception):
    """A refusal, in words."""


def status_command(code):
    """ADR-0015 C-3: (the command of the start at sign-in, None) - the bundle's own interpreter without a console
    window and the bundle's app under the code's folder `code`, each quoted, then `status --keep` - or (None, the
    refusal's words) where a path is not plain (winsvc.drive_path, as the service's command is judged)."""
    python, app = ntpath.join(code, "python", WINDOWLESS), ntpath.join(code, "app")
    for path in (python, app):
        if winsvc.drive_path(path) != path:
            return None, ("%r is not a whole path of a drive free of a double quote, a percent sign, the characters the"
                          " system keeps, a part ending in a space or a dot, and any character that is not printable:"
                          " the start at sign-in is refused" % path[:300])
    return '"%s" "%s" status --keep' % (python, app), None


def run_value_ours(got, command):
    """C-3: whether a value read under the Run key is this install's own - a text (REG_SZ) whose data is the command
    whole, as written."""
    return isinstance(got, tuple) and len(got) == 2 and got == (command, REG_SZ)


def run_value_said(got):
    """C-3: a value read, in words, bounded (its data whole where it is a text)."""
    if got is None:
        return "not there"
    data, kind = got if isinstance(got, tuple) and len(got) == 2 else (got, None)
    return "%s (type %s)" % (bounded(repr(data), 600), kind)


def autostart_free(m):
    """P4.6b (ADR-0015 D-4): a value of the name there before is refused, never replaced - known before anything is
    made, and again just before the value is written."""
    got = m.run_value(RUN_NAME)
    if got is not None:
        raise Fault("a value named %s is there already under %s (%s): uninstall first, or, where it is not ours, "
                    "nothing of it is touched" % (RUN_NAME, RUN_SAID, run_value_said(got)))


def autostart_written(m, code, command, say, made=None):
    """C-3: the value written, read back as written; Fault where it is there before, or not read back so. D-4: its
    undo put in made only once this run has written it, so that an undo takes only what its own run wrote."""
    autostart_free(m)
    m.run_value_set(RUN_NAME, command)
    if made is not None:
        made.append(("the start at sign-in %s" % RUN_NAME, lambda: removed_value(m, command)))
    got = m.run_value(RUN_NAME)
    if not run_value_ours(got, command):
        raise Fault("the start at sign-in, %s under %s, read back, is not as written: %s" % (
            RUN_NAME, RUN_SAID, run_value_said(got)))
    say("8. the start at sign-in: the value %s under %s, read back as written: %s - it starts `raqib2 status --keep` "
        "as each person who signs in, with no console window (its icon in the person's tray where the session has "
        "one); a person can end it, and nothing brings it back before their next sign-in; --no-autostart leaves it "
        "out" % (RUN_NAME, RUN_SAID, command))


def autostart_removed(m, command):
    """C-3: the uninstall's taking away of the value - only where its command is this install's own: words."""
    return autostart_taken(m, command)[0]


# ADR-0016 A-11 (P4.6b G-6): what the uninstall's own step found of the value, as its refusal says it
START_FOUND = {"taken": "the start at sign-in is gone: nothing starts the command again",
               "absent": "no start at sign-in of ours was there to take away",
               "not ours": "the start at sign-in that is there is NOT this install's, and was left: it may start a "
                           "command again at the next sign-in"}


def autostart_taken(m, command):
    """C-3, G-6: (words, what was found - "taken", "absent" or "not ours") of the uninstall's taking away of the value,
    only where its command is this install's own."""
    got = m.run_value(RUN_NAME)
    if got is None:
        return "the start at sign-in, %s under %s: not there (nothing to take away)" % (RUN_NAME, RUN_SAID), "absent"
    if not run_value_ours(got, command):
        return ("the start at sign-in, %s under %s, is NOT this install's (its command is %s): it is left as it is" % (
            RUN_NAME, RUN_SAID, run_value_said(got))), "not ours"
    try:
        m.run_value_removed(RUN_NAME)
    except FileNotFoundError:
        pass
    again = m.run_value(RUN_NAME)
    if again is not None:
        raise Fault("the start at sign-in, %s under %s, was NOT taken away: read again, it is %s" % (
            RUN_NAME, RUN_SAID, run_value_said(again)))
    return ("the start at sign-in, %s under %s: taken away, and read again: not there - nothing starts `raqib2 status "
            "--keep` at the next sign-in; a status command a person runs now goes on until it is ended or its person "
            "signs out" % (RUN_NAME, RUN_SAID)), "taken"


def digest(path):
    with open(path, "rb") as handle:
        return hashlib.sha256(handle.read()).hexdigest()


def listed(top):
    """The bundle's SHA256SUMS: {name relative, with /: its sha256} of the files under PARTS."""
    try:
        with open(os.path.join(top, SUMS), encoding="ascii") as handle:
            lines = handle.read().splitlines()
    except ValueError:   # D-4: a byte not ASCII is a refusal in words
        raise Fault("the bundle's %s holds a byte that is not ASCII" % SUMS) from None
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


REG_SZ, REG_EXPAND_SZ = 1, 2   # the registry's types of a text, and of a text with references to expand
REGISTRY = (("ProgramFiles", r"SOFTWARE\Microsoft\Windows\CurrentVersion", "ProgramFilesDir"),
            ("ProgramData", r"SOFTWARE\Microsoft\Windows NT\CurrentVersion\ProfileList", "ProgramData"))


def filled(m, name, text):
    """ADR-0010 I-2: a REG_EXPAND_SZ's references filled in by the install itself, never by the environment: the one
    taken is %SystemDrive%, the drive of the system's own folder as the system's call reads it; any other is
    refused in words."""
    refs = re.findall(r"%[^%]*%", text)
    other = [ref for ref in refs if ref.lower() != "%systemdrive%"]
    if other or text.count("%") != 2 * len(refs):
        raise Fault("the system's registry gives the folder of %s as %r, which refers to %s: only %%SystemDrive%% is "
                    "filled in (from the system's own folder), and nothing else: refused" % (
                        name, bounded(text), bounded(", ".join(other) or "a lone %")))
    if not refs:
        return text
    try:
        drive = m.system_drive()
    except (OSError, ImportError, ValueError) as exc:
        raise Fault("the drive of the system's own folder could not be read, to fill in the folder of %s: %s" % (
            name, type(exc).__name__)) from None
    return re.sub(r"(?i)%systemdrive%", lambda _m: drive, text)


def places(m):
    """(the code's folder, the state's folder), or Fault. G-4: each folder is read from the system's own registry
    (HKEY_LOCAL_MACHINE, REGISTRY: a REG_SZ taken as it is, a REG_EXPAND_SZ filled in by filled() - I-2 - any other
    type refused), and the install refuses where the environment's ProgramFiles or ProgramData names another."""
    got = []
    for name, key, value in REGISTRY:
        try:
            data, kind = m.registry(key, value)
        except (OSError, ImportError, ValueError) as exc:
            raise Fault("the system's registry could not be read for the folder of %s (HKEY_LOCAL_MACHINE\\%s, %s): "
                        "%s" % (name, key, value, type(exc).__name__)) from None
        if kind == REG_EXPAND_SZ and isinstance(data, str):
            data = filled(m, name, data)
        elif kind != REG_SZ or not isinstance(data, str):
            raise Fault("the system's registry gives the folder of %s (HKEY_LOCAL_MACHINE\\%s, %s) as a value of "
                        "type %r, not a text: refused" % (name, key, value, kind))
        base = m.whole(data)
        if base is None:
            raise Fault("the folder the system's registry names for %s, %r, is not a whole path of a drive" % (
                name, bounded(data)))
        said = m.whole(m.getenv(name))
        if said is None or os.path.normcase(said) != os.path.normcase(base):
            raise Fault("the environment names %s %r, not the folder the system's registry names, %r: refused (G-4: "
                        "the folders are the system's, not the environment's)" % (name, bounded(m.getenv(name) or
                                                                                              ""), base))
        got.append(os.path.join(base, PLACE))
    return tuple(got)


def same_folder(one, other):
    """G-4: whether two paths are the same folder by what they are (os.path.samefile), not by their spelling."""
    try:
        return os.path.samefile(one, other)
    except (OSError, ValueError, TypeError):
        return False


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


def link_or_point(st):
    return stat.S_ISLNK(st.st_mode) or bool(getattr(st, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT)


BUILT_IN = re.compile(r"S-1-5-21-\d+-\d+-\d+-500\Z")   # the machine's built-in administrator, by its whole SID


def owner_trusted(short, owner):
    """D-7 as amended (ADR-0010 E-1; read on GitHub's Windows, where that account owns what it makes): the system,
    administrators, or the machine's built-in administrator - an administrator by definition - named by the text's
    short word AND by its whole SID. Never the account this runs as, never the installer service."""
    if short in OWNERS and (owner is None or owner.upper() in OWNERS):
        return True
    return short == winlist.ADMINISTRATOR and owner is not None and BUILT_IN.match(owner.upper()) is not None


def state_judged(state):
    """D-7: None where the state's folder there already is ours - a folder, not a file, a link or a point of reparse,
    owned by the system or administrators alone, its list closed (a secret's) and cut, and everything beneath it
    judged the same way (cut where it is the folder itself) - else the refusal's words. Nothing is widened for the
    account this runs as."""
    try:
        st = os.lstat(state)
    except OSError as exc:
        return "could not be looked at (%s)" % type(exc).__name__
    if link_or_point(st) or not stat.S_ISDIR(st.st_mode):
        return "is not a folder (a file, a link or a point of reparse)"

    def unlisted(exc):
        raise Fault("%s could not be listed (%s)" % (getattr(exc, "filename", None) or state, type(exc).__name__))
    things = [state]
    try:
        for base, folders, names in os.walk(state, onerror=unlisted):
            folders.sort()
            things.extend(os.path.join(base, name) for name in sorted(folders) + sorted(names))
            if len(things) > agent.CODE_MOST:
                return "holds more than %d things, which are not all judged" % agent.CODE_MOST
    except Fault as exc:
        return str(exc)
    for path in things:
        answer, text, owner = winlist.judge_path(path, secret=True, own=None, cut=path == state,
                                                 reader=agent.READ_LIST)
        if answer is not None:
            return "%s %s" % (path, answer) if path != state else answer
        try:
            short = winlist.parse(text)["owner"]
        except Exception:
            short = None
        if not owner_trusted(short, owner):
            return "%s is owned by %s, not by the system, administrators or the machine's built-in administrator" % (
                path, owner or short)
    return None


def removed(path):
    """A folder of ours removed, a link or a point of reparse refused; None, or the fault in words."""
    try:
        st = os.lstat(path)
    except FileNotFoundError:
        return None
    if link_or_point(st):
        return "%s is a link or a point of reparse: not removed" % path
    try:
        shutil.rmtree(path)
    except OSError as exc:
        return "%s was not removed whole (%s)" % (path, type(exc).__name__)
    return None


def ours_running(m, code):
    """([(pid, path)] of processes whose program is under code, but this one), the count it could not read."""
    found, unread = m.processes()
    return [(pid, path) for pid, path in found if under(path, code) and pid != m.pid()], unread


def removed_code(m, code):
    """The install's undo of the code's folder: not under a process of ours (D-9, finding 16)."""
    try:
        left, _unread = ours_running(m, code)
    except OSError as exc:
        return "the processes could not be listed (%s): not removed" % type(exc).__name__
    if left:
        return "processes of ours still run (%s): not removed" % ", ".join("pid %d" % pid for pid, _p in left)
    return removed(code)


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
    with open(os.path.join(code, MARK_NAME), "x", encoding="ascii", newline="\n") as handle:
        handle.write(MARK_LINE % (winsvc.MARK, winsvc.NAME, __version__))
    say("3. the code: %d files of the bundle's python/ and app/ copied under %s, each held to its %s before and "
        "after%s; the install's mark written (%s)" % (
            len(names), code, SUMS, "; %d files there that the bundle's list does not name are not copied" % left
            if left else "", MARK_NAME))


CA_BLOCKS_MOST = 16   # G-8: the certificates a --ca file may hold


def ca_text_judged(data):
    """G-8: None where data is PEM CERTIFICATE blocks alone - each its two marker lines and plain lines of base64
    that decode, at most CA_BLOCKS_MOST, nothing else but empty lines between them - else the words."""
    try:
        lines = data.decode("ascii").replace("\r\n", "\n").split("\n")
    except UnicodeDecodeError:
        return "holds bytes that are not ASCII"
    while lines and not lines[-1].strip():
        lines.pop()
    blocks, body = 0, None
    for line in lines:
        if body is None:
            if line == "-----BEGIN CERTIFICATE-----":
                body = []
            elif line.strip():
                return "holds a line that is not of a certificate"
        elif line == "-----END CERTIFICATE-----":
            try:
                if not body or not base64.b64decode("".join(body), validate=True):
                    return "holds a certificate with no body"
            except ValueError:
                return "holds a certificate whose lines are not plain base64"
            blocks, body = blocks + 1, None
            if blocks > CA_BLOCKS_MOST:
                return "holds more than %d certificates" % CA_BLOCKS_MOST
        elif not re.match(r"[A-Za-z0-9+/]{1,76}={0,2}\Z", line):
            return "holds a line inside a certificate that is not plain base64"
        else:
            body.append(line)
    if body is not None:
        return "holds a certificate with no end"
    return None if blocks else "holds no certificate"


def ca_copied(given, state, kept=False):
    """D-1: the console's certificates copied into the state's folder, judged as written by ours alone: its path.
    G-8: certificates alone, a bounded number; where the state's folder was there before (kept) and holds a copy that
    differs, refused before anything is copied: a kept enrolment names it."""
    try:
        st = os.stat(given)
        if not stat.S_ISREG(st.st_mode):
            raise Fault("--ca %s is not a file" % given)
        with open(given, "rb") as handle:
            data = handle.read(CA_MOST + 1)
    except OSError as exc:
        raise Fault("--ca %s could not be read (%s)" % (given, type(exc).__name__)) from None
    if len(data) > CA_MOST or b"-----BEGIN CERTIFICATE-----" not in data:
        raise Fault("--ca %s is not a file of certificates (PEM) of at most %d bytes" % (given, CA_MOST))
    why = ca_text_judged(data)
    if why is not None:
        raise Fault("--ca %s %s: only certificates (PEM), at most %d, and nothing else: refused" % (
            given, why, CA_BLOCKS_MOST))
    copy = os.path.join(state, CA_NAME)
    if kept and os.path.lexists(copy):
        try:
            with open(copy, "rb") as handle:
                before = handle.read(CA_MOST + 1)
        except OSError as exc:
            raise Fault("the kept %s could not be read (%s): nothing is replaced: refused" % (
                copy, type(exc).__name__)) from None
        if before != data:
            raise Fault("the state's folder was there before and holds %s, which differs from --ca %s: a kept "
                        "enrolment names it, so nothing is replaced: refused (uninstall --purge first, or give the "
                        "same file)" % (copy, given))
    agent.write_private(copy, data)
    answer, _text, _owner = winlist.judge_path(copy, secret=False, own=None, reader=agent.READ_LIST)
    if answer is not None:
        raise Fault("the copy %s %s" % (copy, answer))
    return copy


def start_failed(services, state, exc):
    """D-3: where the start is not read as running, the number the manager holds, its words and the service's own
    text, bounded - said before anything is undone."""
    lines = ["refused: %s" % exc]
    try:
        got = services.read()
        lines.append("the service as the manager holds it: %s" % winsvc.summary(got))
    except winsvc.Fault as fault:
        lines.append("the service could not be read again (%s)" % fault)
    try:
        with open(os.path.join(state, winsvc.TEXT_NAME), "rb") as handle:
            data = handle.read()
        text = data[-TEXT_SAID:].decode("ascii", "replace")
        lines.append("its text file %s (its last %d characters): %s" % (
            os.path.join(state, winsvc.TEXT_NAME), TEXT_SAID, " | ".join(
                bounded(line, 400) for line in text.splitlines() if line.strip())))
    except OSError as fault:
        lines.append("its text file %s could not be read (%s)" % (os.path.join(state, winsvc.TEXT_NAME),
                                                                  type(fault).__name__))
    return lines


def install(args, m=None, say=print):
    """C-4, D: 0 where installed and read as running; 2 where refused, what was made removed and said."""
    m = m or Machine()
    made = []   # (what, how it is undone), in the order made
    enrolled, state_made, state = False, False, None

    def undo():
        faults = {}
        for what, how in reversed(made):
            try:
                fault = how()
            except Exception as exc:
                fault = type(exc).__name__
            faults[what] = fault
            say("undone: %s%s" % (what, " removed" if not fault else ": NOT removed (%s)" % fault))
        state_gone = state_made and not faults.get("the state's folder %s" % state, "not undone")
        if enrolled and state_gone:
            say("the credential the server issued was in the state's folder, removed: withdraw it on this endpoint's "
                "page in the console")
        elif enrolled and state_made:   # G-8: an undo says what it did, never more
            say("the credential the server issued is in the state's folder %s, which was NOT removed: remove it, and "
                "withdraw the credential on this endpoint's page in the console" % state)
        elif enrolled:
            say("the enrolment made here is kept in %s (there before this install, so not removed): its credential "
                "is there; uninstall --purge removes it, and the console withdraws it" % state)
    try:
        try:
            if args.server is None and not args.later:
                raise Fault("--server URL with --token-file FILE, or --later")
            if args.later and (args.server or args.token_file or args.ca or args.system_store or args.name):
                raise Fault("--later enrols nothing: no --server, --token-file, --ca, --system-store or --name with "
                            "it")
            if args.server is not None and not args.token_file:
                raise Fault("--server with --token-file FILE (the enrolment token)")
            if args.ca and args.system_store:
                raise Fault("--ca FILE or --system-store, not both")
            system_checked(m, say)
            code, state = places(m)
            command, why = m.command(code, state)
            if command is None:
                raise Fault(why)
            status, why = m.status(code) if not getattr(args, "no_autostart", False) else (None, None)
            if why is not None:
                raise Fault(why)
            if os.path.lexists(code):
                raise Fault("%s is there already: uninstall first (`agent uninstall`)" % code)
            services = m.services()
            if services.read() is not None:
                raise Fault("a service named %s is there already: uninstall first, or, where it is not ours, "
                            "nothing of it is touched" % winsvc.NAME)
            if status is not None:   # P4.6b (ADR-0015 D-4): what can be known is refused before anything is made
                autostart_free(m)
                if "python/%s" % WINDOWLESS not in listed(m.bundle()):
                    raise Fault("the bundle's python\\%s, the interpreter without a console window, is not in its %s: "
                                "the start at sign-in cannot be written (--no-autostart leaves it out)" % (
                                    WINDOWLESS, SUMS))
            got = m.make_closed(state)
            if got == 0:
                state_made = True
                made.append(("the state's folder %s" % state, lambda: removed(state)))
                said = "made with its list closed (the system and administrators alone) in the one call that made it"
            elif got == ALREADY_EXISTS:
                answer = state_judged(state)
                if answer is not None:
                    raise Fault("%s is there already and is not ours (D-7): it %s; nothing is made" % (state, answer))
                said = ("there already, judged ours whole (a folder of the system's and administrators' alone, cut, "
                        "and all beneath it): taken")
            else:
                raise Fault("%s could not be made (the system's error %s)" % (state, got))
            os.mkdir(code)
            made.append(("the code's folder %s" % code, lambda: removed_code(m, code)))
            say("2. the places: the code %s (made); the state %s, %s" % (code, state, said))
            copied(m.bundle(), code, say)
            try:
                count = agent.code_judged([os.path.join(code, "app"), os.path.join(code, "python")], own=None)
            except agent.Fault as exc:
                raise Fault("the code copied was refused by its judging: %s" % exc)
            say("4. the code judged whole from its new place, as the service will - the system and administrators "
                "alone: %d things, none that another may write" % count)
            services.make(command, lambda words: say("5. " + words))
            made.append(("the service %s" % winsvc.NAME, lambda: removed_service(services)))
            python, app = os.path.join(code, "python", "python.exe"), os.path.join(code, "app")
            if args.later:
                say("6. the enrolment: not made (--later); enrol with `%s %s agent enrol --server URL --token-file "
                    "FILE --home %s --events %s` as an administrator" % (python, app, state,
                                                                       service.engine_events(state)))
            else:
                ca = None
                if args.ca:
                    copy = os.path.join(state, CA_NAME)
                    there = os.path.lexists(copy)
                    ca = ca_copied(args.ca, state, kept=not state_made)
                    if not state_made and not there:   # G-8: a copy kept before (the same bytes) is never undone
                        made.append(("the certificates' copy %s" % copy, lambda: removed_file(copy)))
                    say("6. the console's certificates copied into the state's folder, as %s, judged written by "
                        "ours alone" % ca)
                elif args.system_store:
                    say("6. --system-store: the console is verified by this machine's own store alone; no file of "
                        "certificates is given to the enrolment")
                argv = [python, app, "agent", "enrol", "--server", args.server, "--token-file", args.token_file,
                        "--home", state, "--events", service.engine_events(state)] + (
                            ["--ca", ca] if ca else []) + (["--name=" + args.name] if args.name else [])
                try:
                    done = m.run(argv, ENROL_WAIT)
                except Exception as exc:
                    raise Fault("the installed agent's enrolment could not be run (%s)" % type(exc).__name__)
                words = bounded((done.stdout or b"") + b" " + (done.stderr or b""))
                if done.returncode != 0:
                    raise Fault("the installed agent's enrolment answered %d: %s" % (done.returncode, words))
                enrolled = True
                say("6. the enrolment, by the installed agent's own code: %s" % words)
            try:
                got = services.start(START_BOUND)
            except winsvc.Fault as exc:
                for line in start_failed(services, state, exc):   # D-3: before anything is undone
                    say(line)
                raise Fault("the service was not read as running")
            say("7. the service started and read: %s" % winsvc.summary(got))
            if getattr(args, "no_autostart", False):   # ADR-0015 C-3: the installer's choice in this number
                say("8. the start at sign-in: left out (--no-autostart): nothing starts `raqib2 status --keep` at "
                    "sign-in; a person may run it: %s" % m.status(code)[0])
            else:
                if not os.path.isfile(os.path.join(code, "python", WINDOWLESS)):
                    raise Fault("the bundle's python\\%s, the interpreter without a console window, is not in the "
                                "code copied: the start at sign-in cannot be written" % WINDOWLESS)
                autostart_written(m, code, status, say, made)
        except (Fault, agent.Fault, winsvc.Fault, OSError, ValueError) as exc:
            say("refused: %s" % (exc if isinstance(exc, (Fault, agent.Fault, winsvc.Fault)) else "%s (%s)" % (
                exc, type(exc).__name__)))
            undo()
            say("not installed")
            return 2
    except BaseException as exc:   # D-4: an interrupt, or any other end: what was made is removed, then raised
        say("ended part way by %s: what was made is removed" % type(exc).__name__)
        undo()
        say("not installed")
        raise
    say("installed: the service %s runs the agent from %s; its state is %s" % (winsvc.NAME, code, state))
    return 0


def removed_file(path):
    try:
        os.unlink(path)
    except FileNotFoundError:
        return None
    except OSError as exc:
        return type(exc).__name__
    return None


def removed_value(m, command):
    """C-3: the install's undo of the start at sign-in - only where the value is the one written."""
    got = m.run_value(RUN_NAME)
    if got is None:
        return None
    if not run_value_ours(got, command):
        return "it is not the one written: left"
    try:
        m.run_value_removed(RUN_NAME)
    except OSError as exc:
        return type(exc).__name__
    return None if m.run_value(RUN_NAME) is None else "read again, it is there"


def removed_service(services):
    try:
        services.remove(STOP_BOUND, lambda _words: None)
    except winsvc.Fault as exc:
        return str(exc)
    return None


def under(path, folder):
    return os.path.normcase(path).startswith(os.path.normcase(folder.rstrip("\\/")) + os.path.normcase(os.sep))


def marked(code):
    """D-9: the code's folder is the install's - a folder, not a link, holding the install's mark: None, or words."""
    try:
        st = os.lstat(code)
    except OSError as exc:
        return "could not be looked at (%s)" % type(exc).__name__
    if link_or_point(st) or not stat.S_ISDIR(st.st_mode):
        return "is not a folder (a file, a link or a point of reparse)"
    try:
        with open(os.path.join(code, MARK_NAME), "rb") as handle:
            mark = handle.read(200)
    except OSError:
        return "holds no mark of this install (%s)" % MARK_NAME
    if not mark.startswith(("%s %s " % (winsvc.MARK, winsvc.NAME)).encode("ascii")):
        return "holds a mark that is not this install's (%s)" % MARK_NAME
    return None


def watch_left(state, purge):
    """ADR-0014 I-2 (P4.4b): after the service's stop - which asks its watch to end, so that it takes back each audit
    entry it set and puts the audit back where it is that run's to put back - what the Windows feed's own state still
    names: each place whose entry may be left on it, by its label and its path, and a claim on the audit that may be
    left on (C-3: a watch that did not close is never undone). Lines; one where nothing is named."""
    path = os.path.join(service.engine_home(state), ".raqib", "host", service.WINDOWS_STATE_NAME)
    try:
        with open(path, "rb") as handle:
            doc = json.loads(handle.read(service.STATE_MOST + 1).decode("ascii"))
    except FileNotFoundError:
        return ["the engine's watch left nothing of the protected places: its feed kept no state"]
    except (OSError, ValueError, UnicodeDecodeError, RecursionError) as exc:
        return ["what the engine's watch left of the protected places is NOT known: its feed's state %s could not be "
                "read (%s); an audit entry may be left on a place, and the audit of the file system may be left on"
                % (path, type(exc).__name__)]
    doc = doc if isinstance(doc, dict) else {}
    lines = []
    for entry in doc.get("entries") or ():
        if isinstance(entry, dict):
            lines.append("the watch's audit entry may be left on the protected place \"%s\" (%s): its watch did not "
                         "take it back" % (entry.get("label"), entry.get("path")))
    if doc.get("audit") or doc.get("audits_left"):
        lines.append("the audit of the file system may be left on: a watch that did not close is never undone "
                     "(ADR-0014 C-3)")
    if lines and purge:
        lines.append("--purge removes the feed's state that names them: no later watch takes them back")
    return lines or ["the engine's watch left nothing of the protected places: its feed's state names none"]


def uninstall(args, m=None, say=print):
    """C-4, D-9: 0 where the service and the code are removed (and with --purge the state); 2 where refused."""
    m = m or Machine()
    try:
        system_checked(m, say)
        code, state = places(m)
        if (under(m.code(), code) or os.path.normcase(m.code()) == os.path.normcase(code)
                or same_folder(m.code(), code) or same_folder(os.path.dirname(m.code()), code)):
            raise Fault("this runs from the installed copy (%s): run uninstall from the unpacked bundle" % m.code())
        services = m.services()
        got = services.read()
        if got is not None and not services.ours(got):
            raise Fault("a service named %s is there and is not ours (its description does not begin with %s): "
                        "nothing of it is touched" % (winsvc.NAME, winsvc.MARK))
        if got is not None:
            services.stop(STOP_BOUND)   # ADR-0014 I-2: its Stop asks the watch to end, before anything is removed
            say("2. the service %s: stopped" % winsvc.NAME)
        for line in watch_left(state, args.purge):   # I-2: what a watch that could not close may leave, said
            say("2. " + line)
        status, why = m.status(code)   # ADR-0015 C-3: the start at sign-in taken away, before the processes
        if status is not None:
            words, found = autostart_taken(m, status)
            found = START_FOUND[found]
        else:
            words = "the start at sign-in is not looked at: %s" % why
            found = "the start at sign-in was NOT looked at (%s): it may start the command again" % why
        say("2. " + words)
        waited, left, unread = 0, [], 0
        while True:
            try:
                left, unread = ours_running(m, code)
            except OSError as exc:
                raise Fault("the processes could not be listed (%s): nothing is removed" % type(exc).__name__)
            if not left or waited >= GONE_BOUND:
                break
            m.pause(1)
            waited += 1
        if left:
            windowless = [pid for pid, path in left if ntpath.basename(path).lower() == WINDOWLESS]
            raise Fault("processes of ours still run (%s): nothing more is removed%s" % (", ".join(
                "pid %d" % pid for pid, _path in left), "" if not windowless else (
                "; %s run the interpreter without a console window - a person's status command (`raqib2 status "
                "--keep`). The service is left stopped, and %s. To finish: that person ends it from its icon's menu, "
                "or signs out; then run uninstall again. This uninstall ends nothing in a person's session (ADR-0015 "
                "D-13)" % (", ".join("pid %d" % pid for pid in windowless), found))))
        say("3. no process of ours is left running%s" % (
            " (%d processes could not be read by this one, and are not counted)" % unread if unread else ""))
        if got is not None:
            services.remove(STOP_BOUND, lambda words: say("4. " + words))
        else:
            say("4. the service %s: not there (%d)" % (winsvc.NAME, winsvc.NOT_THERE))
        if os.path.lexists(code):
            fault = marked(code) or m.ours(code)   # G-4: its mark, and its owner and list ours too
            if fault is not None:
                raise Fault("the code's folder %s %s: it is not removed" % (code, fault))
            fault = removed(code)
            if fault is not None:
                raise Fault(fault)
            say("5. the code's folder %s: removed" % code)
        else:
            say("5. the code's folder %s: not there" % code)
        if not os.path.lexists(state):
            say("6. the state's folder %s: not there" % state)
        elif not args.purge:
            say("6. the state's folder %s: left (its credential and the engine's record; --purge removes it)" % state)
        else:
            answer = state_judged(state)
            if answer is not None:
                raise Fault("%s is not judged ours: it %s; it is not removed" % (state, answer))
            fault = removed(state)
            if fault is not None:
                raise Fault(fault)
            say("6. the state's folder %s: removed (--purge)" % state)
    except (Fault, winsvc.Fault, OSError, ValueError) as exc:
        say("refused: %s" % exc)
        say("not uninstalled whole")
        return 2
    except BaseException as exc:   # D-4: said, then raised
        say("ended part way by %s: not uninstalled whole; uninstall again" % type(exc).__name__)
        raise
    say("uninstalled")
    return 0


def main(args):
    """`raqib2 agent install ...` and `raqib2 agent uninstall [--purge]`."""
    words = "raqib2 agent %s: " % args.agent_command
    say = lambda text: print(words + text, flush=True)   # noqa: E731
    return install(args, say=say) if args.agent_command == "install" else uninstall(args, say=say)
