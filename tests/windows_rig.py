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
   D-5: then the service's text file (its end, masked) and the kinds of the engine's events lines written after the
   child was ended (kinds and counts alone); D-2: the service's own process ended by `taskkill /PID <its pid> /F`, its
   child seen gone with it (the job of the system's), the service read as running again with another pid (the
   failure action, 5 s) and a new child of it;
9. the service stopped by sc.exe and read as stopped, and no process whose program is under the code's folder left
   (a reading of the processes that failed is never read as none: D-5);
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
GONE_BOUND, AGAIN_BOUND = 30, 60                        # D-2: the child gone with the service; the service again
TEXT_SAID = 3000                                        # D-5: characters of the service's text file said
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


def service_as_made(code, out, program, state):
    """Running, a process of its own, automatic, the system's account, our command (its home in it) and our mark."""
    got = reading(out) or {}
    command = '"%s\\python\\python.exe" "%s\\app" agent service run --home "%s"' % (program, program, state)
    return (code == 0 and got.get("state") == 4 and got.get("type") == 16 and got.get("start") == 2
            and str(got.get("account")).lower() == "localsystem" and got.get("command") == command
            and str(got.get("description") or "").startswith("raqib2-agent/1 ")
            and "raqib2 agent service status: as made by the install: yes" in out.splitlines())


def processes(text):
    """The system's processes as PowerShell's ConvertTo-Json gave them: [dict], or None where nothing was read
    (D-5: a reading that failed is never read as none)."""
    try:
        rows = json.loads(text)
    except (ValueError, TypeError):
        return None
    rows = [rows] if isinstance(rows, dict) else rows if isinstance(rows, list) else None
    found = None if rows is None else [row for row in rows if isinstance(row, dict)]
    return found or None   # a whole machine with no process is no reading


def children(rows, pid):
    """The engine's watch among the children of the process pid; None where the processes were not read."""
    if rows is None:
        return None
    return [row for row in rows if row.get("ParentProcessId") == pid and WATCH in " %s " % (
        row.get("CommandLine") or "")]


def under(rows, folder):
    """The processes whose program is under folder; None where the processes were not read."""
    if rows is None:
        return None
    head = folder.rstrip("\\").lower() + "\\"
    return [row for row in rows if str(row.get("ExecutablePath") or "").lower().startswith(head)]


def kinds(data):
    """The kinds of the engine's event lines in data, with their counts: kinds and counts alone (D-5)."""
    counted = {}
    for line in data.splitlines():
        try:
            kind = json.loads(line).get("kind")
            kind = kind if isinstance(kind, str) and kind.replace("-", "").isalpha() and len(kind) < 40 else "another"
        except (ValueError, AttributeError):
            kind = "a line not read"
        counted[kind] = counted.get(kind, 0) + 1
    return ", ".join("%s %d" % (kind, counted[kind]) for kind in sorted(counted)) or "no line"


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
    """ADR-0010 C-6, D-2, D-5: installed with --later from the unpacked bundle, read, its child ended and started
    again and what its text and the engine's next run say of the cut run, the service's own process ended from
    outside and the service started again by the system with a new child, stopped, uninstalled, asked again,
    purged; an uninstall with --purge always attempted at the end. A reading that failed is never read as none."""
    root = os.environ.get("SystemRoot", "")
    system = os.path.join(root, "System32")
    python = os.path.join(top, "python", "python.exe")
    program = os.path.join(os.environ.get("ProgramFiles", ""), "Raqib2")
    state = os.path.join(os.environ.get("ProgramData", ""), "Raqib2")
    installed = [os.path.join(program, "python", "python.exe"), os.path.join(program, "app")]
    shell = [os.path.join(system, "WindowsPowerShell", "v1.0", "powershell.exe"), "-NoProfile", "-NonInteractive",
             "-Command", "Get-CimInstance Win32_Process | Select-Object ProcessId,ParentProcessId,ExecutablePath,"
             "CommandLine | ConvertTo-Json -Compress"]
    taskkill = os.path.join(system, "taskkill.exe")
    purged = False

    def words(code, out, err):
        return "exit %d: %s %s" % (code, " ; ".join(out.splitlines()), err.strip())

    def table():
        code, out, _err = run(shell, top, 60)
        return processes(out) if code == 0 else None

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

    def status():
        done = run(installed + ["agent", "service", "status"], top)
        return done, reading(done[1]) or {}

    def said_rows(rows):
        if rows is None:
            return "NOT read: the processes could not be read"
        return "; ".join("pid %s: %s" % (row.get("ProcessId"), row.get("CommandLine") or row.get("ExecutablePath"))
                         for row in rows) or "none"

    def one_child(pid):
        rows = children(table(), pid)
        return rows[0].get("ProcessId") if rows is not None and len(rows) == 1 else None

    try:
        done = run([python, "app", "agent", "install", "--later"], top, 240)
        say("install --later, by the bundle's own Python", words(*done), done[0] == 0)
        if done[0] != 0:
            return
        done, got = status()
        say("the service read by the installed code: running, automatic, the system's account, our command (its "
            "home in it) and mark", words(*done), service_as_made(done[0], done[1], program, state))
        pid = got.get("pid")
        events = os.path.join(state, *EVENTS)
        first = waited(lambda: size(events), EVENTS_BOUND)
        say("the engine's events file under the state's home, within %d s" % EVENTS_BOUND,
            "%s bytes" % first if first is not None else "not there", first is not None)
        second = waited(lambda: (size(events) or 0) > (first or 0) and size(events), EVENTS_BOUND)
        say("the engine's events file seen to grow, within %d s" % EVENTS_BOUND, "%s bytes, then %s bytes" % (
            first, second if second else size(events)), bool(second))
        done = run(installed + ["agent", "status", "--home", state], top)
        say("agent status, through the installed code", words(*done), status_said(done[0], done[1], state, True))
        rows = table()
        kids = children(rows, pid) if isinstance(pid, int) and pid else None
        say("the engine's watch found as the service's child (the service's pid %s)" % pid,
            said_rows(kids), kids is not None and len(kids) == 1)
        kid = kids[0].get("ProcessId") if kids is not None and len(kids) == 1 else None
        cut_at = size(events) or 0
        if kid is None:
            say("taskkill /PID <its pid> /F", "not run: the child was not found once", False)
            say("a new child seen, within %d s" % CHILD_BOUND, "not looked for: no child was ended", False)
        else:
            done = run([taskkill, "/PID", str(kid), "/F"], top)
            say("taskkill /PID <its pid> /F", words(*done), done[0] == 0)
            began = time.monotonic()
            again = waited(lambda: [row for row in (children(table(), pid) or []) if row.get("ProcessId") != kid],
                           CHILD_BOUND, 3.0)
            say("a new child seen, within %d s" % CHILD_BOUND, "pid %s, after %.0f s" % (
                again[0].get("ProcessId"), time.monotonic() - began) if again else "none", bool(again))
        try:   # D-5, C-5: what the service's text and the engine's next run say of the run that was cut
            with open(os.path.join(state, "service.txt"), "rb") as handle:
                text = handle.read()[-TEXT_SAID:].decode("ascii", "replace")
            say("the service's text file, its last %d characters" % TEXT_SAID, " | ".join(
                line for line in text.splitlines() if line.strip()), bool(text.strip()))
        except OSError as exc:
            say("the service's text file", "NOT read (%s)" % type(exc).__name__, False)
        try:
            with open(events, "rb") as handle:
                handle.seek(cut_at)
                after = handle.read(1 << 20).decode("utf-8", "replace")
            say("the kinds of the engine's events lines written after the child was ended", kinds(after), True)
        except OSError as exc:
            say("the engine's events lines after the child was ended", "NOT read (%s)" % type(exc).__name__, False)
        # D-2: the service's own process ended from outside; its child ends with it; the system starts it again
        done, got = status()
        service_pid, child = got.get("pid"), one_child(got.get("pid")) if got.get("pid") else None
        if not service_pid or child is None:
            say("the service's own process ended from outside", "not run: the service's pid %s, its child %s" % (
                service_pid, child), False)
        else:
            done = run([taskkill, "/PID", str(service_pid), "/F"], top)
            say("the service's own process ended from outside: taskkill /PID <its pid> /F", words(*done),
                done[0] == 0)
            gone = waited(lambda: (lambda rows: rows is not None and not [
                row for row in rows if row.get("ProcessId") == child])(table()), GONE_BOUND, 1.0)
            say("its child seen gone with it (the job), within %d s" % GONE_BOUND, "gone" if gone else
                "NOT seen gone", bool(gone))
            again = waited(lambda: (lambda got: got.get("state") == 4 and got.get("pid") not in (None, 0, service_pid)
                                    and got)(status()[1]), AGAIN_BOUND, 2.0)
            say("the service started again by the system, within %d s" % AGAIN_BOUND, "running, pid %s" % (
                again.get("pid") if again else "none"), bool(again))
            new = waited(lambda: one_child(again.get("pid")) if again else None, CHILD_BOUND, 3.0)
            say("a new child of the service started again, within %d s" % CHILD_BOUND, "pid %s" % new, bool(new))
        done = run([os.path.join(system, "sc.exe"), "stop", "Raqib2Agent"], top)
        say("the service's stop asked by sc.exe", words(*done), done[0] == 0)
        stopped = waited(lambda: status()[1].get("state") == 1, STOP_BOUND)
        say("the service read as stopped, within %d s" % STOP_BOUND, "stopped" if stopped else "not stopped", stopped)
        left = waited(lambda: under(table(), program) == [], 30, 2.0)
        say("no process whose program is under the code's folder", "none" if left else said_rows(
            under(table(), program)), left)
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
