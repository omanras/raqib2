"""The rig's first part (ADR-0010 decision 8, Amendment A-5), run by the workflow's Windows job after the gate and
after `tools/build.sh --windows --fetch`: python tests/windows_rig.py. Not a test file: the gate's tests hold its
pure parts (tests/test_workflow.py); the run is read on GitHub's Windows machine.

In order, each said in a line, and the run ends 1 where an answer is not the one expected:
1. the bundle (dist/raqib2-<version>-windows-agent-x64.zip) unpacked into a temporary folder, its files held
   against its own SHA256SUMS;
2. its own Python (python\\python.exe, python.org's as it comes) given the folder app: `app --version` says the
   agent's version; `app agent status --home <a folder in the temporary one>` says it is not enrolled (2);
3. a folder made and cut by icacls to the system and administrators alone, read and judged by the bundle's own
   Python and its code (raqib2.winlist): accepted, as a place and as a secret's;
4. a folder made that lets the ordinary users modify it (icacls's M), read and judged the same way: refused, in
   the judge's words, naming them and their right to write.
No host or user name is printed: the temporary folder, a user's folder, the machine's part of a SID and the names
the environment gives are masked, as the probe masked them."""

import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CUT = ["/inheritance:r", "/grant:r", "*S-1-5-18:(OI)(CI)F", "*S-1-5-32-544:(OI)(CI)F"]
USERS_MODIFY = ["/grant", "*S-1-5-32-545:(OI)(CI)M"]
USERS_SAID = ("BU (the ordinary users (S-1-5-32-545)) write data or add a file", "(A;OICI;0x1301bf;;;BU)")
# what the bundle's own Python runs to read and judge a folder: its code (app) on its path, nothing else
JUDGE = ("import json, sys; sys.path.insert(0, sys.argv[1]); from raqib2 import winlist; "
         "text, fault = winlist.read(sys.argv[2]); "
         "print(json.dumps({'text': text, 'fault': fault, "
         "'place': None if fault else winlist.judge(text), 'secret': None if fault else winlist.judge(text, True)}))")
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


def cut_judged(got):
    return got.get("fault") is None and got.get("place") is None and got.get("secret") is None


def users_judged(got):
    said = got.get("place")
    return got.get("fault") is None and isinstance(said, str) and all(words in said for words in USERS_SAID)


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
    for name, grants, judged in (("cut", CUT, cut_judged), ("users-modify", USERS_MODIFY, users_judged)):
        folder = os.path.join(place, name)
        os.mkdir(folder)
        code, out, err = run(["icacls", folder] + grants, place)
        say("icacls %s %s" % (name, " ".join(grants)), "exit %d: %s" % (code, " ; ".join(out.splitlines())),
            code == 0)
        code, out, err = run([python, "-I", "-c", JUDGE, os.path.join(top, "app"), folder], top)
        try:
            got = json.loads(out)
        except ValueError:
            got = {"fault": "no answer: exit %d %s" % (code, err.strip()[-300:])}
        say("the folder %s, read and judged by the bundle's own Python" % name, json.dumps(got), judged(got))
    print("the rig's first part: %s" % ("as expected" if not failed else "NOT as expected: " + "; ".join(failed)))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
