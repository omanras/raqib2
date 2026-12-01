"""The rig (ADR-0010 decision 8, Amendments A-5 and C-6), run by the workflow's Windows job after the gate and
after `tools/build.sh --windows --fetch`: python tests/windows_rig.py. Not a test file: the gate's tests hold its
pure parts (tests/test_workflow.py); the run is read on GitHub's Windows machine.

In order, each said in a line, and the run ends 1 where an answer is not the one expected:
1. the bundle (dist/raqib2-<version>-windows-agent-x64.zip) unpacked into a temporary folder, its files held
   against its own SHA256SUMS;
2. its own Python (python\\python.exe, python.org's as it comes) given the folder app: `app --version` says the
   agent's version; `app agent status --home <a folder in the temporary one>` judges the bundle's own unpacked
   folders whole (app and python, ADR-0010 B-3, B-7) and says it is not enrolled (2);
3. a folder made, cut by icacls to the system and administrators alone and given to administrators (as the probe
   did), read and judged by the bundle's own Python - `app agent judge FOLDER [--secret]`, the one function the
   agent judges by (B-5): accepted, as a place and as a secret's;
4. a folder made that lets the ordinary users modify it (icacls's M), judged the same way: refused, in the judge's
   words, naming them and their right to write.
No host or user name is printed: the temporary folder, a user's folder, the machine's part of a SID and the names
the environment gives are masked, as the probe masked them.

The rig's second part (ADR-0010 C-6), from the bundle the first part unpacked, through its own Python:
5. `app agent install --later`; the service read by the installed code's `agent service status` - running,
   automatic, the system's account, our command and our mark, as made by the install;
6. the engine's events file under the state's home seen to be there and to grow, its size said twice;
7. `agent status --home <the state>` read through the installed code (not enrolled: 2);
8. the engine's watch found as the service's child (the system's processes read by PowerShell's Get-CimInstance as
   JSON), ended by `taskkill /PID <its pid> /F`, and a new child seen within CHILD_BOUND seconds;
9. the service stopped by sc.exe and read as stopped, and no process whose program is under the code's folder left;
10. `app agent uninstall`; the name asked again and answered as not there (1060); `app agent uninstall --purge` and
   the state's folder gone. Where anything before failed, an uninstall with --purge is still attempted at the end, so
   that the machine is left clean. Each bound is said; the whole is within about four minutes."""

import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CUT = ["/inheritance:r", "/grant:r", "*S-1-5-18:(OI)(CI)F", "*S-1-5-32-544:(OI)(CI)F"]
SET_OWNER = ["/setowner", "*S-1-5-32-544"]
USERS_MODIFY = ["/grant", "*S-1-5-32-545:(OI)(CI)M"]
USERS_SAID = ("BU (the ordinary users (S-1-5-32-545)) write data or add a file", "(A;OICI;0x1301bf;;;BU)")
MACHINE_SID = re.compile(r"S-1-5-21-[0-9]+-[0-9]+-[0-9]+")
USERS_FOLDER = re.compile(r"(?i)([A-Za-z]:[\\/]+users[\\/]+)[^\\/\s'\"]+")
NAMES = ("USERNAME", "COMPUTERNAME", "USERDOMAIN", "USERDOMAIN_ROAMINGPROFILE")


SERVICE_READ = "raqib2 agent service status: read "
EVENTS = ("engine", ".raqib", "host", "events.jsonl")   # the engine's events file under the state's home
EVENTS_BOUND, CHILD_BOUND, STOP_BOUND = 60, 120, 60     # seconds each is waited for at most
WATCH = " engine watch "                               # the child's command, as the service gives it


def reading(out):
    """The service as `agent service status` read it: its last line's JSON, or None."""
    for line in reversed(out.splitlines()):
        if line.startswith(SERVICE_READ):
            try:
                got = json.loads(line[len(SERVICE_READ):])
            except ValueError:
                return None
            return got if isinstance(got, dict) else None
    return None


def service_as_made(code, out, program):
    """Running, a process of its own, automatic, the system's account, our command and our mark, as made."""
    got = reading(out) or {}
    command = '"%s\\python\\python.exe" "%s\\app" agent service run' % (program, program)
    return (code == 0 and got.get("state") == 4 and got.get("type") == 16 and got.get("start") == 2
            and str(got.get("account")).lower() == "localsystem" and got.get("command") == command
            and str(got.get("description") or "").startswith("raqib2-agent/1 ")
            and "raqib2 agent service status: as made by the install: yes" in out.splitlines())


def processes(text):
    """The system's processes as PowerShell's ConvertTo-Json gave them: [dict]."""
    try:
        rows = json.loads(text)
    except ValueError:
        return []
    rows = [rows] if isinstance(rows, dict) else rows if isinstance(rows, list) else []
    return [row for row in rows if isinstance(row, dict)]


def children(rows, pid):
    """The engine's watch among the children of the process pid."""
    return [row for row in rows if row.get("ParentProcessId") == pid and WATCH in " %s " % (
        row.get("CommandLine") or "")]


def under(rows, folder):
    """The processes whose program is under folder."""
    head = folder.rstrip("\\").lower() + "\\"
    return [row for row in rows if str(row.get("ExecutablePath") or "").lower().startswith(head)]


def mask(text, places=(), environ=None):
    """The words as printed: the rig's folders, a user's folder's name, the machine's part of a SID and the names
    the environment gives, masked."""
    environ = os.environ if environ is None else environ
    for place in sorted({p for p in places if p} | {p.replace("\\", "/") for p in places if p}, key=len,
                        reverse=True):
        text = text.replace(place, "<the rig's folder>")
    text = MACHINE_SID.sub("S-1-5-21-<a machine>", text)
    text = USERS_FOLDER.sub(lambda m: m.group(1) + "<a user>", text)
    for key in NAMES:
        name = environ.get(key, "")
        if len(name) >= 3:
            text = re.sub(re.escape(name), "<a name>", text, flags=re.I)
    return text


def version_said(code, out, version):
    return code == 0 and out.strip() == "raqib2 %s" % version


def status_said(code, out, home, served=False):
    """`agent status` of a home not enrolled: its first line, word for word. served (read on GitHub's Windows): under
    the service that line goes on to say that the service runs and waits, and the lines after say the engine's watch."""
    lines = out.splitlines()
    first = "raqib2 agent status: not enrolled (no state file in %s)" % home
    if not served:
        return code == 2 and bool(lines) and lines[0] == first
    return (code == 2 and bool(lines) and lines[0] == first + ": the service runs and waits to be enrolled"
            and any("the engine's watch is running (pid " in line for line in lines[1:]))


def cut_judged(place, secret):
    """`agent judge` of the cut folder, as a place and as a secret's: (exit, its words) each; accepted both."""
    return (place[0] == 0 and place[1].splitlines()[-1:] != [] and place[1].splitlines()[-1].endswith(": accepted")
            and secret[0] == 0 and secret[1].splitlines()[-1].endswith(": accepted as a secret's"))


def users_judged(place, _secret=None):
    """`agent judge` of the folder ordinary users may modify: refused, in the judge's words."""
    last = place[1].splitlines()[-1] if place[1].splitlines() else ""
    return place[0] == 2 and last.endswith(": refused") and all(words in last for words in USERS_SAID)


def sums_held(top):
    """The bundle's files against its own SHA256SUMS: [what differs], empty where every file is its line."""
    with open(os.path.join(top, "SHA256SUMS"), encoding="ascii") as handle:
        lines = handle.read().splitlines()
    listed, wrong = {line[66:]: line[:64] for line in lines}, []
    for base, _folders, names in os.walk(top):
        for name in names:
            rel = os.path.relpath(os.path.join(base, name), top).replace(os.sep, "/")
            if rel != "SHA256SUMS" and rel not in listed:
                wrong.append("not listed: %s" % rel)
    for rel, digest in sorted(listed.items()):
        try:
            with open(os.path.join(top, *rel.split("/")), "rb") as handle:
                if hashlib.sha256(handle.read()).hexdigest() != digest:
                    wrong.append("differs: %s" % rel)
        except OSError:
            wrong.append("not there: %s" % rel)
    return wrong


def main():
    sys.path.insert(0, ROOT)
    from raqib2 import bundle
    version = bundle.version_of(ROOT)
    path = os.path.join(ROOT, "dist", bundle.windows_name(version) + ".zip")
    place = tempfile.mkdtemp(prefix="raqib2-rig-")
    places = (place, os.path.realpath(place), ROOT)
    failed = []

    def say(step, words, good):
        print("%s | %s | %s" % ("ok" if good else "NOT AS EXPECTED", step, mask(words, places)), flush=True)
        if not good:
            failed.append(step)

    def run(args, cwd, timeout=120):
        try:
            done = subprocess.run(args, cwd=cwd, capture_output=True, text=True, timeout=timeout)
        except (OSError, subprocess.SubprocessError) as exc:
            return -1, "", "%s" % type(exc).__name__
        return done.returncode, done.stdout, done.stderr

    with zipfile.ZipFile(path) as archive:
        archive.extractall(place)
    top = os.path.join(place, bundle.windows_name(version))
    wrong = sums_held(top)
    say("the bundle unpacked, its files against its SHA256SUMS", "; ".join(wrong) or "every file its line", not wrong)
    python = os.path.join(top, "python", "python.exe")
    code, out, err = run([python, "app", "--version"], top)
    say("its own Python: app --version", "exit %d: %s %s" % (code, out.strip(), err.strip()),
        version_said(code, out, version))
    home = os.path.join(place, "home")
    code, out, err = run([python, "app", "agent", "status", "--home", home], top)
    say("its own Python: app agent status", "exit %d: %s %s" % (code, " ; ".join(out.splitlines()), err.strip()),
        status_said(code, out, home))
    for name, steps, judged in (("cut", (CUT, SET_OWNER), cut_judged), ("users-modify", (USERS_MODIFY,),
                                                                         users_judged)):
        folder = os.path.join(place, name)
        os.mkdir(folder)
        for grants in steps:
            code, out, err = run(["icacls", folder] + grants, place)
            say("icacls %s %s" % (name, " ".join(grants)), "exit %d: %s %s" % (
                code, " ; ".join(out.splitlines()), err.strip()), code == 0)
        answers = []
        for secret in ([], ["--secret"]):
            code, out, err = run([python, "app", "agent", "judge", folder] + secret, top)
            answers.append((code, out))
            say("the folder %s, judged by the bundle's own Python: app agent judge %s" % (name, " ".join(secret)),
                "exit %d: %s %s" % (code, " ; ".join(out.splitlines()), err.strip()), True)
        good = judged(*answers)
        say("the folder %s: %s" % (name, "the answers expected" if good else "NOT the answers expected"),
            "accepted both ways" if judged is cut_judged else "refused, naming BU and its right to write", good)
    print("the rig's first part: %s" % ("as expected" if not failed else "NOT as expected: " + "; ".join(failed)))
    first = len(failed)
    second_part(top, say, run)
    print("the rig's second part: %s" % ("as expected" if len(failed) == first else "NOT as expected: " + "; ".join(
        failed[first:])))
    return 1 if failed else 0


def second_part(top, say, run):
    """ADR-0010 C-6: installed with --later from the unpacked bundle, read, its child ended and started again,
    stopped, uninstalled, asked again, purged; an uninstall with --purge always attempted at the end."""
    root = os.environ.get("SystemRoot", "")
    system = os.path.join(root, "System32")
    python = os.path.join(top, "python", "python.exe")
    program = os.path.join(os.environ.get("ProgramFiles", ""), "Raqib2")
    state = os.path.join(os.environ.get("ProgramData", ""), "Raqib2")
    installed = [os.path.join(program, "python", "python.exe"), os.path.join(program, "app")]
    shell = [os.path.join(system, "WindowsPowerShell", "v1.0", "powershell.exe"), "-NoProfile", "-NonInteractive",
             "-Command", "Get-CimInstance Win32_Process | Select-Object ProcessId,ParentProcessId,ExecutablePath,"
             "CommandLine | ConvertTo-Json -Compress"]
    purged = False

    def words(code, out, err):
        return "exit %d: %s %s" % (code, " ; ".join(out.splitlines()), err.strip())

    def table():
        return processes(run(shell, top, 60)[1])

    def waited(ask, bound, every=1.0):
        end = time.monotonic() + bound
        while True:
            got = ask()
            if got or time.monotonic() >= end:
                return got
            time.sleep(every)

    def size(path):
        try:
            return os.stat(path).st_size
        except OSError:
            return None
    try:
        done = run([python, "app", "agent", "install", "--later"], top, 240)
        say("install --later, by the bundle's own Python", words(*done), done[0] == 0)
        if done[0] != 0:
            return
        done = run(installed + ["agent", "service", "status"], top)
        say("the service read by the installed code: running, automatic, the system's account, our command and "
            "mark", words(*done), service_as_made(done[0], done[1], program))
        pid = (reading(done[1]) or {}).get("pid")
        events = os.path.join(state, *EVENTS)
        first = waited(lambda: size(events), EVENTS_BOUND)
        say("the engine's events file under the state's home, within %d s" % EVENTS_BOUND,
            "%s bytes" % first if first is not None else "not there", first is not None)
        second = waited(lambda: (size(events) or 0) > (first or 0) and size(events), EVENTS_BOUND)
        say("the engine's events file seen to grow, within %d s" % EVENTS_BOUND, "%s bytes, then %s bytes" % (
            first, second if second else size(events)), bool(second))
        done = run(installed + ["agent", "status", "--home", state], top)
        say("agent status, through the installed code", words(*done), status_said(done[0], done[1], state, True))
        kids = children(table(), pid) if isinstance(pid, int) and pid else []
        say("the engine's watch found as the service's child (the service's pid %s)" % pid,
            "; ".join("pid %s: %s" % (row.get("ProcessId"), row.get("CommandLine")) for row in kids) or "none",
            len(kids) == 1)
        if len(kids) == 1:
            kid = kids[0].get("ProcessId")
            done = run([os.path.join(system, "taskkill.exe"), "/PID", str(kid), "/F"], top)
            say("taskkill /PID <its pid> /F", words(*done), done[0] == 0)
            began = time.monotonic()
            again = waited(lambda: [row for row in children(table(), pid) if row.get("ProcessId") != kid],
                           CHILD_BOUND, 3.0)
            say("a new child seen, within %d s" % CHILD_BOUND, "pid %s, after %.0f s" % (
                again[0].get("ProcessId"), time.monotonic() - began) if again else "none", bool(again))
        done = run([os.path.join(system, "sc.exe"), "stop", "Raqib2Agent"], top)
        say("the service's stop asked by sc.exe", words(*done), done[0] == 0)
        stopped = waited(lambda: (reading(run(installed + ["agent", "service", "status"], top)[1]) or {}).get(
            "state") == 1, STOP_BOUND)
        say("the service read as stopped, within %d s" % STOP_BOUND, "stopped" if stopped else "not stopped", stopped)
        left = waited(lambda: not under(table(), program), 30, 2.0)
        say("no process whose program is under the code's folder", "none" if left else "; ".join(
            "pid %s: %s" % (row.get("ProcessId"), row.get("ExecutablePath")) for row in under(table(), program)), left)
        done = run([python, "app", "agent", "uninstall"], top, 240)
        say("uninstall, by the bundle's own Python", words(*done), done[0] == 0 and os.path.isdir(state))
        done = run([python, "app", "agent", "service", "status"], top)
        say("the name asked again", words(*done), done[0] == 3 and "not there (1060)" in done[1])
        done = run([python, "app", "agent", "uninstall", "--purge"], top, 240)
        purged = done[0] == 0
        say("uninstall --purge, the state's folder gone", words(*done), purged and not os.path.lexists(state))
    finally:
        if not purged:
            done = run([python, "app", "agent", "uninstall", "--purge"], top, 240)
            say("at the end, after a failure: uninstall --purge, so that the machine is left clean", words(*done),
                done[0] == 0)


if __name__ == "__main__":
    sys.exit(main())
