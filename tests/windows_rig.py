"""The rig's first part (ADR-0010 decision 8, Amendment A-5), run by the workflow's Windows job after the gate and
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
the environment gives are masked, as the probe masked them."""

import hashlib
import os
import re
import subprocess
import sys
import tempfile
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CUT = ["/inheritance:r", "/grant:r", "*S-1-5-18:(OI)(CI)F", "*S-1-5-32-544:(OI)(CI)F"]
SET_OWNER = ["/setowner", "*S-1-5-32-544"]
USERS_MODIFY = ["/grant", "*S-1-5-32-545:(OI)(CI)M"]
USERS_SAID = ("BU (the ordinary users (S-1-5-32-545)) write data or add a file", "(A;OICI;0x1301bf;;;BU)")
MACHINE_SID = re.compile(r"S-1-5-21-[0-9]+-[0-9]+-[0-9]+")
USERS_FOLDER = re.compile(r"(?i)([A-Za-z]:[\\/]+users[\\/]+)[^\\/\s'\"]+")
NAMES = ("USERNAME", "COMPUTERNAME", "USERDOMAIN", "USERDOMAIN_ROAMINGPROFILE")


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


def status_said(code, out, home):
    lines = out.splitlines()
    return code == 2 and bool(lines) and lines[0] == "raqib2 agent status: not enrolled (no state file in %s)" % home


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

    def run(args, cwd):
        try:
            done = subprocess.run(args, cwd=cwd, capture_output=True, text=True, timeout=120)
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
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
