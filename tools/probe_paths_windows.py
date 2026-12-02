"""A measuring probe, never merged: what Windows' file auditing tells an administrator's service about who
reaches a path.

For docs/specs/PROTECTED-PATHS.md (the layer "watched"). Run as an administrator on a throwaway machine. It turns
on the audit of the file system, sets an audit entry on a temporary folder of its own, has children reach files
there, and reads the Security log for what it says of them. It prints paths relative to its folder, a program by
its file's name alone, and no name of the machine or of a user. It removes its folder and turns the audit off.
"""
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile
import time

FILE_SYSTEM = "{0CCE921D-69AE-11D9-BED3-505054503030}"   # the audit policy's subcategory "File System"
EVERYONE = "S-1-1-0"                                      # the well-known group of all, in every Windows
ACCESS = {"%%4416": "read-data", "%%4417": "write-data", "%%4418": "append-data", "%%1537": "delete",
          "%%4423": "read-attributes", "%%4419": "read-ea", "%%1538": "read-control", "%%4424": "write-attributes"}


def say(part, what, read):
    print("%s | %s | %s" % (part, what, read), flush=True)


def run(command, seconds=60, env=None):
    done = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=seconds, env=env)
    return done.returncode, done.stdout.decode("utf-8", "replace")


def powershell(script):
    # the system's own PowerShell, without the module path a newer shell above it may have set (it cannot load
    # its own security module under that path: read on GitHub's machine, 2026-12-02)
    env = dict((k, v) for k, v in os.environ.items() if k.upper() != "PSMODULEPATH")
    return run(["powershell", "-NoProfile", "-NonInteractive", "-Command", script], env=env)


def field(event, name):
    found = re.search(r"<Data Name='%s'>(.*?)</Data>" % name, event, re.S)
    return found.group(1).strip() if found else ""


def log(mark):
    """The Security log's newest file events that name the probe's folder: (pid, program, path, accesses, id)."""
    code, text = run(["wevtutil", "qe", "Security", "/q:*[System[(EventID=4663 or EventID=4660)]]", "/c:400",
                      "/rd:true", "/f:xml"])
    if code != 0:
        return None, 0
    out, others = [], 0
    for event in text.split("</Event>"):
        number = re.search(r"<EventID[^>]*>(\d+)</EventID>", event)
        if not number:
            continue
        name = field(event, "ObjectName")
        if mark.lower() not in name.lower():
            others += 1
            continue
        try:
            pid = int(field(event, "ProcessId"), 16)
        except ValueError:
            pid = -1
        record = re.search(r"<EventRecordID>(\d+)</EventRecordID>", event)
        out.append((pid, field(event, "ProcessName").rsplit("\\", 1)[-1], name.lower().split(mark.lower(), 1)[1],
                    "+".join(ACCESS.get(w, w) for w in field(event, "AccessList").split()),
                    int(record.group(1)) if record else 0))
    return out, others


def reach(part, what, mark, command, seen):
    """Run the command, then read the log until it names the child, at most fifteen seconds."""
    begun = time.monotonic()
    process = subprocess.Popen(command, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    process.wait(timeout=30)
    ended = time.monotonic()
    while True:
        found, _ = log(mark)
        new = [e for e in (found or []) if e[4] not in seen]
        mine = [e for e in new if e[0] == process.pid]
        if mine or time.monotonic() - ended > 15:
            break
        time.sleep(0.5)
    for e in new:
        seen.add(e[4])
    say(part, what, "%d events name the child's pid, read %.1f s after it ended: %s; %d events of other pids: %s" % (
        len(mine), time.monotonic() - ended, sorted(set("%s %s by %s" % (e[3], e[2], e[1]) for e in mine)),
        len(new) - len(mine), sorted(set("%s %s by %s" % (e[3], e[2], e[1]) for e in new if e[0] != process.pid))))
    return begun


def main():
    say("0", "the system", "%s %s" % (platform.system(), platform.version()))
    code, text = run(["auditpol", "/get", "/subcategory:" + FILE_SYSTEM, "/r"])
    say("0", "the audit of the file system, before", "exit %d: %s" % (code, text.strip().splitlines()[-1].split(",")[-2:]
                                                                    if text.strip() else ""))
    code, text = run(["auditpol", "/set", "/subcategory:" + FILE_SYSTEM, "/success:enable", "/failure:enable"])
    say("0", "the audit of the file system turned on", "exit %d" % code)
    base = tempfile.mkdtemp(prefix="raqib2-probe-")
    mark = os.path.basename(base)
    seen = set()
    try:
        before = os.path.join(base, "before.txt")
        with open(before, "wb") as handle:
            handle.write(b"probe\r\n")
        code, text = powershell(
            "$p = '%s'; $acl = Get-Acl -LiteralPath $p -Audit; "
            "$sid = New-Object System.Security.Principal.SecurityIdentifier('%s'); "
            "$rule = New-Object System.Security.AccessControl.FileSystemAuditRule($sid, "
            "'ReadData, WriteData, AppendData, Delete, DeleteSubdirectoriesAndFiles', "
            "'ContainerInherit, ObjectInherit', 'None', 'Success'); "
            "$acl.AddAuditRule($rule); Set-Acl -LiteralPath $p -AclObject $acl" % (base.replace("'", "''"), EVERYONE))
        say("1", "an audit entry on the folder, for all, inherited by what is in it", "exit %d %s" % (
            code, " ".join(text.split())[:160].replace(base, "<the folder>") if code else ""))
        os.mkdir(os.path.join(base, "sub"))
        a, b = os.path.join(base, "a.txt"), os.path.join(base, "sub", "b.txt")
        for path in (a, b):
            with open(path, "wb") as handle:
                handle.write(b"probe\r\n")
        time.sleep(2)
        found, _ = log(mark)
        for e in found or []:
            seen.add(e[4])
        say("1", "the log read", "FAILED" if found is None else "%d events of the probe's own making of files" % len(found))
        py = [sys.executable, "-I", "-c"]
        reach("2", "a child read a file made after the entry", mark, py + ["import sys; open(sys.argv[1],'rb').read()", a],
              seen)
        reach("2", "a child read a file that was there before the entry", mark,
              py + ["import sys; open(sys.argv[1],'rb').read()", before], seen)
        reach("2", "a child read a file of a folder inside it", mark,
              py + ["import sys; open(sys.argv[1],'rb').read()", b], seen)
        reach("2", "a child wrote a file", mark, py + ["import sys; open(sys.argv[1],'ab').write(b'x')", a], seen)
        reach("2", "a child renamed a file and removed it", mark,
              py + ["import os, sys; os.rename(sys.argv[1], sys.argv[1] + '.moved'); os.remove(sys.argv[1] + '.moved')",
                    a], seen)
        reach("2", "a short program of the system read a file and ended", mark,
              [os.path.join(os.environ.get("SystemRoot", "C:\\Windows"), "System32", "cmd.exe"), "/d", "/c", "type", b],
              seen)
        reach("2", "a child only listed the folder", mark, py + ["import os, sys; os.listdir(sys.argv[1])", base], seen)
        found, others = log(mark)
        say("3", "of the log's newest four hundred file events", "%s name the probe's folder, %d name another place" % (
            "?" if found is None else len(found), others))
    finally:
        shutil.rmtree(base, ignore_errors=True)
        code, _ = run(["auditpol", "/set", "/subcategory:" + FILE_SYSTEM, "/success:disable", "/failure:disable"])
        say("4", "the audit of the file system turned off again", "exit %d" % code)
    return 0


if __name__ == "__main__":
    sys.exit(main())
