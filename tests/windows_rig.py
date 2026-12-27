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
   that the machine is left clean. Each bound is said; the whole is within about four minutes.
   ADR-0015 C-5 (P4.6): after the install, the start at sign-in - the value RUN_NAME under the machine's own Run key -
   read as the system holds it (winreg, its 64-bit view: its data whole and its type), held to the command whole and
   quoted that names the installed interpreter without a console window and the installed app, `status --keep`; read
   again after the uninstall, and gone; and read again on every way out of the part, after its last uninstall.
   P4.6b (D-10): the value's own command run once, as the runner, asking only for its help (`--help` put after it),
   within HELP_BOUND seconds, and its end read (0). That it starts the command and its icon at a real sign-in is not
   read here: no person signs in on the runner (not measured).

The rig's third part (ADR-0010 F-4), after the second, in the same step: the console's command for Windows read on
the machine's own loopback, a stand for the measurement - the server is not built or supported for Windows, and
the rig says so in its first line.
11. a certificate of the rig's own in the shape packaging/linux/install-server.sh --self-signed makes (EC P-256, not
   an authority, serverAuth; G-5), made by Git's openssl for the name localhost alone; the Windows bundle and its
   .sha256 put in a folder of bundles; the system's curl, by that certificate, asked for the same server as
   https://127.0.0.1:<port>/ - a name the certificate does not hold - read as refused;
12. a store (SQLite, in the rig's folder) made by the server's own `server init`, and a console run by `server run`
   on 127.0.0.1 at a free port with that certificate and that folder, each a child of this Python; the console
   read as answering within CONSOLE_BOUND seconds;
13. by the store's own methods, tenant first (said as the way taken - plainer than the pages over TLS with a session
   and the value against forged posts, and it writes what the page writes): the first administrator, from the code
   init printed, and a token for one machine, one use, one hour, made for Windows;
14. the script made by the console's own maker (machine.windows_script) from the certificate and the bundle as the
   console reads them, for the address localhost - which the page does not offer (ADR-0007 A-1: no loopback) -
   written to a file and run by `cmd /c`, at most SCRIPT_BOUND seconds (past it its whole tree of processes ended by
   taskkill /T /F): each of its lines said, and no folder of its name left under the folder for programs, read from
   the disk (G-7);
15. from the store, by its own tenant-first methods: the endpoint enrolled, heard with a beat, its identity's system
   said (windows), its run's lines counted within LINES_MOST, each within HEARD_BOUND seconds; then the bundle's
   `uninstall --purge` (always, at the end), the console ended on every way out, the rig's folder removed.
Where the console cannot be started, the reason is said in a line that is NOT a pass, and a stand of the rig's own
(HTTPS on loopback with the same certificate, serving the bundle alone to the token) serves a script made for it
that installs with --later: the script's own steps are still read.

The rig's fourth part (ADR-0012 decisions 7 and 8, P3.3), where the console ran and the endpoint was read in the
third: the policy taken by the installed service, read from the console's store.
16. a policy made by the console's own code (its Console.policy_made: the engine judges it in a child of the
   console's Python before it is kept) for the group `all`: the catalog rule NET-TOOL switched off, a form rule added
   that names a made-up program, the beat 10 s; then, within POLICY_BOUND seconds, the endpoint read as having said
   that it takes policies, the word it holds as that policy's, and NET-TOOL off by it (its own engine's report); and
   the endpoint's own record (policy-record.jsonl in its state's folder) read for a line of it taken;
17. a policy its engine refuses (an overlay entry for a rule no catalog holds) put in the store by hand, as one who
   holds the database would: within POLICY_BOUND seconds the endpoint read as having said it refused, with its
   engine's reason, and still holding the first; its own record of refusals (policy-refused.jsonl, apart from the
   one of policies taken: ADR-0012 C-6) read for a line of it refused. (C-6: it is judged no sooner than a minute
   after the first was taken, inside the same bound.)

The rig's sixth part (ADR-0014 E-5, P4.4; I-2 and I-8, P4.4b), where the fourth ran, with the service still
installed: a whole watch, as the system's own service (LocalSystem), with a place a policy named.
24. the audit policy read by auditpol just before the part begins (so that no other part's is charged to it); a
   folder made in the rig's folder; its own audit entries read by the engine's calls (LISTS_PROGRAM, a round's look);
   a policy naming it (its names kept) made through the console's own page code (group_act: back to the first policy
   where the fourth part's refused one is in force, then the place added - the confirmation of G-5 given where the
   page asks it, and said); within POLICY_BOUND seconds the endpoint read from the console's store as holding that
   policy and saying the place watched (what the watch as LocalSystem says is a reading, said as it is); the
   endpoint's page itself, as the console renders it to its administrator signed in (the console's own app in this
   process, on its store), read for the place's row WATCHED and none NOT WATCHED THERE; the folder's own entries
   then those of before and the watch's one; the audit's setting read;
25. a policy without the place, by the same code with its reason, its finding carrying an alarm; the endpoint read as
   holding it and saying no place (the service asked its watch to end, I-2: the watch takes its entry back and puts
   the audit back); the watch's entry gone from the folder, its list as before; the audit policy read by auditpol as
   it was just before the part. On every way out of the part (a step that failed, an error) the folder's entry and
   the audit are read and said all the same (I-8).

The rig's seventh part (ADR-0015 decision 9, P4.5), after the sixth, the service still installed and run by the
system (LocalSystem), the rig's own user (the runner's, an administrator) standing for the person:
26. the pipe read by the bundle's own code as that user (OWNER_PROGRAM: notice.WindowsPipes, as the app opens it,
   asking no more than the pipe's list gives and letting the service identify it alone): its owner as the app reads
   it (the system's, S-1-5-18, expected), and the state it answers - the service runs, since when;
27. `app status`, once, through the bundle's own Python: its code (0, answered) and its lines, masked;
28. a stand-in of an AI agent's tree of the runner's own (STAND_IN: the bundle's Python, which talks to a loopback
   listener of the rig's own and starts a child, as an agent's tree does - a plain program, nothing more); within
   NOTICE_BOUND seconds `app status` read again until it says a notice of a rule of a new tree (NEW-AGENT or
   NEW-AGENT-UNKNOWN) for that user, its lines read for no path; and the console's store read for the endpoint's
   counts, at least one notice made. On every way out the stand-in's whole tree is ended (taskkill /T /F) and the
   listener closed, and that is said. Not read here: a second person on Windows, a notice seen on a real desktop, a
   machine with many people signed in.

The rig's fifth part (ADR-0014 decisions 2, 4, 5 and 7 on Windows, P4.2; Amendment C, P4.2b and P4.2c; Amendment F,
P4.2d), after the first part and before the second, through the bundle's own Python (the installed service's) as the
job's administrator: the engine's own Windows feed of the protected places (raqib/winprotected.py), with the real
system, in a child of that Python (PROTECTED_PROGRAM), which ends the feed whatever fails and says what it left.
18. the audit policy's subcategory "File System" read before, by the system's own auditpol (by its GUID, its CSV) and
   by the engine's call; the place's owner, access list and audit list, and a child's (a file in the folder inside,
   made before), read before by the engine's own calls (the audit list through a handle that refuses nobody, as a
   round's look reads it);
19. the place held as the feed holds it (one handle, no link followed, no sharing of delete, and a right of data asked
   so that its sharing is weighed - P4.2c): a child of the bundle's Python asked to rename the place itself (refused,
   as C-1 asks), and a folder above it (what it meets is said: a reading, either answer);
20. a places file naming the place written into a home of the rig's own, the feed's first round read: the place
   watched, the audit's success on, the place's own entries those of before and the watch's one, and the child's
   audit list holding the watch's entry as inherited (a list set through a handle reaches what is inside, C-1);
21. children of that Python's own, one an act, in the place and in the folder inside alike: a read of a file made
   after the entry, of one made before it; a write; a rename; a removal; a listing of the folder - each read back from
   the feed's rounds within ACT_BOUND seconds, and the watch's lines of its reaches (made by the engine's own maker,
   protected.line_pair) read: each of the child's own number, with the place's label, and - the place saying nothing
   of its names, so that they stay on the machine (P4.3, ADR-0014 E-2) - no path in the line; one with the done word
   expected; then a reading said and NOT held (I-9, P4.4b: a pass whatever it reads): a child's open for writing of
   the file made before, closed with nothing written - whether the feed says it written;
22. F-2 (P4.2d): where the watch does not hold the place - between two rounds, and at a round's look (its handle
   open) - a child's rename of the place (put back by the rig) and a child's open of it that shares nothing: NOT
   refused; and what the watch then says of the place (found again by its identity, or NOT protected and marked
   again, A-3: as the watch says it), and the children's reaches it told;
23. the feed closed (in a finally): its entry removed, the audit put back, its own state empty; then the audit policy
   read again by auditpol and by the engine's call, and the place's and the child's owner, access list and audit list
   - whether each has one at all too (F-3) - each as it was before. Where the program did not reach its close, a
   second program ends the feed from its state and the rig says what was left."""

import calendar
import hashlib
import http.server
import json
import os
import re
import secrets
import shutil
import socket
import ssl
import subprocess
import sys
import tempfile
import threading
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

# the third part (ADR-0010 F-4)
OPENSSL = (r"C:\Program Files\Git\usr\bin\openssl.exe", r"C:\Program Files\Git\mingw64\bin\openssl.exe")
MSYS = {"MSYS_NO_PATHCONV": "1", "MSYS2_ARG_CONV_EXCL": "*"}   # as the second probe: no conversion of /CN=...
CONSOLE_BOUND, SCRIPT_BOUND, HEARD_BOUND = 60, 360, 150         # seconds each is waited for at most
LINES_MOST = 5000                                               # the bound the endpoint's lines are counted within
RUN_KEY = r"SOFTWARE\Microsoft\Windows\CurrentVersion\Run"     # ADR-0015 C-5: the machine's own Run key (HKLM)
RUN_NAME = "Raqib2Status"                                       # the value the install writes there (wininstall)
REG_SZ = 1                                                      # the registry's type of a text
HELP_BOUND = 60                                                 # D-10: seconds the value's command is given
ORGANISATION = "Rig organisation"
SCRIPT_SAID = "raqib2 add-machine: "

# the fourth part (ADR-0012, P3.3): a catalog rule switched off, and a form rule naming a made-up program - harmless
POLICY_BOUND = 240                                              # seconds each saying is waited for at most
SWITCHED = "NET-TOOL"
MADE_UP = {"fires": "raqib2-made-up-tool", "id": "MADE-UP-TOOL", "quiet": "ls", "severity": "low", "title": "",
           "values": ["raqib2-made-up-tool"], "when": "program"}
NOT_A_RULE = '{"added":[],"agent":{},"format":1,"overlay":{"NO-SUCH-RULE":{"status":"off"}}}'
RECORD = "policy-record.jsonl"                                  # the endpoint's own record, in its state's folder,
REFUSED_RECORD = "policy-refused.jsonl"                         # of the policies taken, and apart of those refused

# the fifth part (ADR-0014, P4.2, P4.2b, P4.2c, P4.2d): the engine's Windows feed of the protected places, on the real
# system
FILE_SYSTEM = "{0CCE921D-69AE-11D9-BED3-505054503030}"          # the subcategory "File System", by its GUID
LABEL = "rig-place"
ACT_BOUND, FIFTH_BOUND = 20, 600                                # seconds an act's reaches are waited for; the whole
# each act: its name, what the child does to its argument (a path), the argument's name, the done word expected (or
# words, one of them) - P4.4 (ADR-0014 C-9): in the one vocabulary of both systems (an append, told by the system as
# a write and an append, read on GitHub's Windows in P4.2's run, is said as written, once)
ACTS_OF = (("a read of a file made after the entry", "open(p, 'rb').read()", "after", "read"),
           ("a read of the file made before the entry", "open(p, 'rb').read()", "before", "read"),
           ("a write", "open(p, 'ab').write(b'x')", "after", "written"),
           ("a rename", "os.rename(p, p + '.moved')", "after", "removed or renamed away"),
           ("a removal", "os.remove(p + '.moved')", "after", "removed or renamed away"),
           ("a listing of the folder", "os.listdir(p)", "folder", "read"))
# C-8 (F-6): every act in the place and in the folder inside alike
ACTS = tuple(("%s, %s" % (name, where), code, "%s %s" % (key, what), word)
             for key, where in (("place", "in the place"), ("inside", "in the folder inside"))
             for name, code, what, word in ACTS_OF)
# I-9 (P4.4b): what is read and said, and NOT held (a pass whatever it reads): a file opened for writing and closed with
# nothing written - the system tells the access asked at an open, not a write done; whether the feed then says it
# written is read here, of the file made before the entry, after the acts (in the same form as an act)
READINGS = (("an open for writing closed with nothing written, of the file made before the entry, in the place",
             "open(p, 'ab').close()", "place before", "written"),)
# what a child of the bundle's Python is asked while the place is held (C-1): its name, its code, its argument's key
RENAMES = (("a rename of the place itself", "os.rename(p, p + '-renamed')", "place"),
           ("a rename of the folder above it", "os.rename(p, p + '-renamed')", "above"))
# F-2 (P4.2d): what a child is asked of the place where the watch does not hold it - between rounds, and at a round's
# look (its handle open): its name, its code, whether it renames (the rig then puts it back). An open that shares
# nothing: CreateFileW for reading, share 0, of the folder; refused, its exit is 1 with the system's error.
OPEN_ALONE = ("import ctypes; k = ctypes.WinDLL('kernel32', use_last_error=True);"
              " k.CreateFileW.restype = ctypes.c_void_p; k.CreateFileW.argtypes = (ctypes.c_wchar_p, ctypes.c_uint32,"
              " ctypes.c_uint32, ctypes.c_void_p, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_void_p);"
              " h = k.CreateFileW(p, 0x80000000, 0, None, 3, 0x02000000, None); e = ctypes.get_last_error();"
              " sys.exit(0 if h not in (None, ctypes.c_void_p(-1).value) and k.CloseHandle(ctypes.c_void_p(h))"
              " else 'refused: error %d' % e)")
UNHELD = (("a rename of the place itself", "os.rename(p, p + '-renamed')", True),
          ("an open of the place that shares nothing", OPEN_ALONE, False))
WHEN_UNHELD = (("between", "between two rounds"), ("look", "at a round's look, its handle open"))
# run as: python -I -c PROTECTED_PROGRAM <the bundle's app folder> <a home> <the folder> <ACTS and READINGS> <ACT_BOUND>
# <RENAMES> <UNHELD>; each step a JSON line
PROTECTED_PROGRAM = r'''
import json, os, subprocess, sys, time
sys.path.insert(0, sys.argv[1])
from raqib import protected, winprotected as wp
home, folder = sys.argv[2], sys.argv[3]
ACTS, BOUND, RENAMES, UNHELD = json.loads(sys.argv[4]), float(sys.argv[5]), json.loads(sys.argv[6]), json.loads(
    sys.argv[7])
child = os.path.join(folder, "inside", "inside.txt")


class Looked(wp.System):
    # the engine's System; at_look, where given, is done while a round's look holds its handle (F-2)
    at_look = None

    def look(self, path):
        handle = super().look(path)
        todo, self.at_look = self.at_look, None
        if todo is not None:
            todo()
        return handle


def say(**kw):
    print(json.dumps(kw, sort_keys=True), flush=True)


def lists(system, path):
    # [the owner's SID, the access list, the audit list's control's protection, its own entries, those from above]
    got = system.secured(path, os.path.isdir(path))
    handle = system.look(path)   # read as a round reads it: refusing nobody (F-2)
    try:
        control, data = system.held_list(handle)
    finally:
        system.release(handle)
    aces = wp.entries(data)[1]
    return {"owner": wp.sid_text(got["owner"]), "access": (got["list"] or b"").hex(), "had": data is not None,
            "protected": bool(control & wp.SE_SACL_PROTECTED), "own": [a.hex() for a in wp.own_entries(aces)],
            "above": [a.hex() for a in wp.inherited_entries(aces)]}


def tail(path):
    if path.lower().startswith(folder.lower()):
        return path[len(folder):]
    return "(another name: %d characters)" % len(path)


def ran(code, path):
    done = subprocess.Popen([sys.executable, "-I", "-c", "import os, sys; p = sys.argv[1]; " + code, path],
                            stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
    try:
        _, err = done.communicate(timeout=60)
    except subprocess.TimeoutExpired:
        done.kill()
        _, err = done.communicate(timeout=30)
    last = (err.strip().splitlines() or [""])[-1]
    return done.returncode, last[-200:].replace(folder, "<the place>"), done.pid


def tried(code, path):
    return ran(code, path)[:2]


try:
    system = Looked()
    say(step="before", policy=system.audit_policy(), place=lists(system, folder), child=lists(system, child),
        mine=bool(system.own_sid()))
except Exception as exc:
    say(step="before", error="%s: %s" % (type(exc).__name__, " ".join(str(exc).split())))
    sys.exit(2)
handle = system.hold(folder)   # C-1: held as the feed holds it, while a child tries to rename
try:
    met = []
    for name, code, key in RENAMES:
        path = folder if key == "place" else os.path.dirname(folder)
        exit, words = tried(code, path)
        if exit == 0:   # it went through: put back, so the rest reads the place where it was
            os.rename(path + "-renamed", path)
        met.append({"name": name, "exit": exit, "words": words})
    say(step="renames", met=met)
finally:
    system.release(handle)
feed = wp.Feed(os.path.join(home, protected.PLACES_NAME), system=system)
try:
    with open(feed.path, "w", encoding="utf-8") as out:
        json.dump({"v": 1, "places": [{"label": "rig-place", "path": folder}]}, out)
    got = feed.round()
    say(step="set", places=got["places"], holes=got["holes"], said=got["said"], file=got["file"],
        policy=system.audit_policy(), place=lists(system, folder), child=lists(system, child), mark=feed.mark)
    paths = {}
    for key, at in (("place", folder), ("inside", os.path.join(folder, "inside"))):
        paths.update({key + " after": os.path.join(at, "after.txt"), key + " folder": at,
                      key + " before": os.path.join(at, "before.txt" if key == "place" else "inside.txt")})
        with open(paths[key + " after"], "wb") as out:
            out.write(b"made after the entry\r\n")
    held = []
    for name, code, what, _ in ACTS:
        child_ = subprocess.Popen([sys.executable, "-I", "-c", "import os, sys; p = sys.argv[1]; " + code,
                                   paths[what]], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        child_.wait(60)
        end, mine = time.monotonic() + BOUND, []
        while True:
            got = feed.round()
            held += got["reaches"]
            mine = [r for r in held if r["pid"] == child_.pid]
            if mine or time.monotonic() >= end:
                break
            time.sleep(0.5)
        time.sleep(1.0)
        got = feed.round()
        held += got["reaches"]
        mine = [r for r in held if r["pid"] == child_.pid]
        lines = []
        for i, reach in enumerate(mine):   # the lines the watch writes of them, by the engine's own maker
            pre, post = protected.line_pair("host", i + 1, reach, False, unplaced="the rig's child: no agent's")
            # P4.3 (ADR-0014 E-2): the place says nothing of its names, so they stay on the machine: the line holds
            # no path - the path said here is the reach's own, as the watch keeps it in its record
            kept = "path" not in pre["input_meta"] and "path" not in post["input_meta"] and pre["input_meta"].get(
                "names") == protected.NAMES_KEPT and reach.get("leave") is False
            meta = dict(pre["input_meta"], path=tail(reach["path"]), kept=kept)
            lines.append(dict(meta, source=pre["source"], tool=pre["tool"], phases=[pre["phase"], post["phase"]]))
        say(step="act", name=name, pid=child_.pid, code=child_.returncode, holes=got["holes"], lines=lines,
            places=got["places"])
    for when in ("between", "look"):   # F-2 (P4.2d): where the watch does not hold the place
        met = []

        def unheld():
            for name, code, renames in UNHELD:
                exit, words, pid = ran(code, folder)
                back = None
                if renames and exit == 0:   # put back, so the rest of the part still finds it
                    try:
                        os.rename(folder + "-renamed", folder)
                        back = True
                    except OSError as exc:
                        back = "%s: %s" % (type(exc).__name__, exc.strerror or exc)
                met.append({"name": name, "exit": exit, "words": words, "pid": pid, "back": back})
        if when == "between":
            unheld()
        else:
            system.at_look = unheld
        pids, states, holes, mine, end = None, [], [], [], time.monotonic() + BOUND
        while True:
            got = feed.round()
            pids = {m["pid"] for m in met}
            held += got["reaches"]
            holes += got["holes"]
            state = [(p["state"], p["why"]) for p in got["places"] if p["label"] == "rig-place"]
            if state and (not states or states[-1] != list(state[0])):
                states.append(list(state[0]))
            mine = [r for r in held if r["pid"] in pids]
            renamer = {m["pid"] for m in met if m["name"] == UNHELD[0][0]}
            if (states and states[-1][0] == "watched" and any(r["pid"] in renamer for r in mine)) or \
                    time.monotonic() >= end:
                break
            time.sleep(0.5)
        time.sleep(1.0)
        got = feed.round()
        held += got["reaches"]
        holes += got["holes"]
        state = [(p["state"], p["why"]) for p in got["places"] if p["label"] == "rig-place"]
        if state and (not states or states[-1] != list(state[0])):
            states.append(list(state[0]))
        lines = []
        for i, reach in enumerate(r for r in held if r["pid"] in pids):
            pre, post = protected.line_pair("host", i + 1, reach, False, unplaced="the rig's child: no agent's")
            lines.append(dict(pre["input_meta"], path=tail(reach["path"])))
        say(step="unheld", when=when, met=met, states=states, lines=lines, holes=holes)
finally:
    said = feed.close()
    state = None
    try:
        with open(feed.state_path, encoding="utf-8") as out:
            state = json.load(out)
    except (OSError, ValueError) as exc:
        state = "not read: %s" % type(exc).__name__
    try:
        after = {"policy": system.audit_policy(), "place": lists(system, folder), "child": lists(system, child)}
    except Exception as exc:
        after = {"error": "%s: %s" % (type(exc).__name__, " ".join(str(exc).split()))}
    say(step="closed", said=said, holes=feed.close_holes, state=state, counts=feed._counts(), **after)
'''
# the sixth part (ADR-0014 E-5, P4.4): a place a policy names, made by the console's own page code, watched by the
# installed service as the system's own (LocalSystem), then taken away
SIXTH_LABEL = "rig whole watch"
# run as: python -I -c LISTS_PROGRAM <the bundle's app folder> <the folder>: the folder's audit list, read by the
# engine's own calls through a handle that refuses nobody (as a round's look reads it), a JSON line
LISTS_PROGRAM = r'''
import json, sys
sys.path.insert(0, sys.argv[1])
from raqib import winprotected as wp
system = wp.System()
handle = system.look(sys.argv[2])
try:
    control, data = system.held_list(handle)
finally:
    system.release(handle)
aces = wp.entries(data)[1]
print(json.dumps({"had": data is not None, "protected": bool(control & wp.SE_SACL_PROTECTED),
                  "own": [a.hex() for a in wp.own_entries(aces)]}, sort_keys=True), flush=True)
'''
# run as: python -I -c CLEANUP_PROGRAM <the bundle's app folder> <the home>: a feed of no place, from the state the
# program left, ended; its words and the state after it, a JSON line
CLEANUP_PROGRAM = r'''
import json, os, sys
sys.path.insert(0, sys.argv[1])
from raqib import protected, winprotected as wp
home = sys.argv[2]
with open(os.path.join(home, protected.PLACES_NAME), "w", encoding="utf-8") as out:
    json.dump({"v": 1, "places": []}, out)
feed = wp.Feed(os.path.join(home, protected.PLACES_NAME))
got = feed.round()
said = feed.close()
try:
    with open(feed.state_path, encoding="utf-8") as out:
        state = json.load(out)
except (OSError, ValueError) as exc:
    state = "not read: %s" % type(exc).__name__
print(json.dumps({"step": "cleaned", "said": got.get("said", []) + said, "holes": [h[2] for h in got["holes"]]
                  + feed.close_holes, "state": state}, sort_keys=True), flush=True)
'''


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


def run_value(name=RUN_NAME, winreg=None):
    """ADR-0015 C-5: the value under the machine's own Run key as the system holds it - (data, type) read by the
    system's call through the standard library's winreg (its 64-bit view), None where it is not there, or the words
    of why it could not be read (a reading that failed is never read as none)."""
    try:
        if winreg is None:
            import winreg
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, RUN_KEY, 0,
                            winreg.KEY_QUERY_VALUE | winreg.KEY_WOW64_64KEY) as handle:
            return tuple(winreg.QueryValueEx(handle, name))
    except FileNotFoundError:
        return None
    except Exception as exc:   # said, never read as none
        return "NOT read (%s)" % type(exc).__name__


def run_command(program, join=os.path.join):
    """C-5: the command the install writes, whole and quoted: the installed interpreter without a console window and
    the installed app, then `status --keep`."""
    return '"%s" "%s" status --keep' % (join(program, "python", "pythonw.exe"), join(program, "app"))


def run_value_as_written(got, program, isfile=os.path.isfile):
    """C-5: True where the value read is a text (REG_SZ) whose data is the command whole and quoted (case set aside
    in its paths, as Windows sets it aside), its interpreter there as a file. Pure but for isfile."""
    if not (isinstance(got, tuple) and len(got) == 2 and isinstance(got[0], str)):
        return False
    data, kind = got
    want = run_command(program)
    return (kind == REG_SZ and data.lower() == want.lower() and data.startswith('"') and data.count('"') == 4
            and data.endswith('" status --keep') and isfile(os.path.join(program, "python", "pythonw.exe")))


def run_argv(data):
    """P4.6b (D-10): the value's command as the arguments it names - the interpreter, the app, `status --keep` - from
    its data whole and quoted; None where it is not of that form. Pure."""
    match = re.fullmatch(r'"([^"]+)" "([^"]+)" status --keep', data) if isinstance(data, str) else None
    return [match.group(1), match.group(2), "status", "--keep"] if match else None


def value_command_ran(run, got, cwd):
    """D-10: the value's own command run once, asking only for its help: (good, words). run: the rig's run."""
    argv = run_argv(got[0]) if isinstance(got, tuple) and got else None
    if argv is None:
        return False, "not run: the value is not of its form (%s)" % run_value_words(got)
    code, out, err = run(argv + ["--help"], cwd, HELP_BOUND)
    return code == 0, "exit %d (the interpreter without a console window prints nothing)%s" % (
        code, "" if not (out or err).strip() else ": %s" % " ".join((out + " " + err).split())[:300])


def value_read(say, program, when, gone, read=None):
    """C-5: the value read as the system holds it and said - as written (gone False) or not there (gone True); its
    reading returned."""
    got = (read or run_value)()
    if gone:
        say("the start at sign-in, %s, %s: not there" % (RUN_NAME, when), run_value_words(got), got is None)
    else:
        say("the start at sign-in, %s under HKLM\\%s, as the system holds it: whole and quoted, the installed "
            "interpreter without a console window and the installed app, status --keep" % (RUN_NAME, RUN_KEY),
            run_value_words(got), run_value_as_written(got, program))
    return got


def run_value_words(got):
    if got is None:
        return "not there"
    if isinstance(got, str):
        return got
    return "%r (type %s)" % (got[0], got[1])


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
    try:   # ADR-0014 (P4.2): the protected places on the real system, before the service is installed
        fifth_part(top, place, say, run)
    except Exception as exc:   # said, never passed
        say("the rig's fifth part", "NOT run to its end: %s (%s)" % (" ".join(str(exc).split())[:300],
                                                                     type(exc).__name__), False)
    print("the rig's fifth part: %s" % ("as expected" if len(failed) == first else "NOT as expected: " + "; ".join(
        failed[first:])))
    first = len(failed)
    second_part(top, say, run)
    print("the rig's second part: %s" % ("as expected" if len(failed) == first else "NOT as expected: " + "; ".join(
        failed[first:])))
    second = len(failed)
    try:
        third_part(top, place, say, run, version)
    finally:
        print("the rig's third part: %s" % ("as expected" if len(failed) == second else "NOT as expected: " +
                                            "; ".join(failed[second:])))
        shutil.rmtree(place, ignore_errors=True)
        say("the rig's folder removed", "gone" if not os.path.lexists(place) else "NOT gone",
            not os.path.lexists(place))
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
        value = value_read(say, program, "after the install", False)   # ADR-0015 C-5: as the system holds it
        good, said = value_command_ran(run, value, top)   # D-10: its own command, once, for its help
        say("the start at sign-in's own command, run once as the runner with --help, its end read, within %d s" %
            HELP_BOUND, said, good)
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
        value_read(say, program, "read again after the uninstall", True)   # C-5: taken away by the uninstall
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
        value_read(say, program, "at the part's end", True)   # C-5: on every way out, after its last uninstall



# --- the third part (ADR-0010 F-4) ------------------------------------------------------------------------------

CERTIFICATE_CONFIG = ("[req]\ndistinguished_name = dn\nprompt = no\n[dn]\nCN = localhost\n[ext]\n"
                      "basicConstraints = critical,CA:FALSE\nkeyUsage = critical,digitalSignature\n"
                      "extendedKeyUsage = serverAuth\nsubjectAltName = DNS:localhost\nsubjectKeyIdentifier = hash\n"
                      "authorityKeyIdentifier = keyid:always\n")   # G-5: as install-server.sh --self-signed writes it


def certificate_args(openssl, config, key, cert):
    """G-5: Git's openssl, as packaging/linux/install-server.sh --self-signed runs the system's: an EC P-256 key and a
    certificate made for itself, not an authority, for serving, by the configuration above (for two days here)."""
    return [openssl, "req", "-x509", "-new", "-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:prime256v1", "-nodes",
            "-sha256", "-days", "2", "-config", config, "-extensions", "ext", "-keyout", key, "-out", cert]


def code_of(out):
    """The one-time code `server init` printed: its last line, of its form; None where there is none."""
    lines = [line.strip() for line in (out or "").splitlines() if line.strip()]
    return lines[-1] if lines and re.match(r"[0-9a-f]{32}\.[A-Za-z0-9_-]{20,64}\Z", lines[-1]) else None   # TENANT.CODE


def sqlite_url(path):
    return "sqlite:///" + path.replace("\\", "/")


def free_port():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


def script_lines(out):
    """The script's own lines among what `cmd /c` printed: (its steps said, whether it ended installed, whether its
    folder was removed)."""
    lines = [line.strip() for line in (out or "").splitlines()]
    own = [line[len(SCRIPT_SAID):] for line in lines if line.startswith(SCRIPT_SAID)]
    removed = any(line.startswith("8. its folder removed") for line in own) and not any(
        "could NOT be removed" in line for line in own)
    return own, "installed" in own, removed


def endpoint_read(rows, count, since=None):
    """The console's word, from its store, on the one endpoint the script installed: [(what, answer, good)]. since:
    when the console first had it heard (its enrolment, or what came soon after): heard again after it - a beat or
    its lines, sent by the service - not the enrolment alone."""
    rows = rows if isinstance(rows, list) else None
    one = rows[0] if rows is not None and len(rows) == 1 else None
    said = [("the endpoint enrolled", "%s endpoint(s)" % ("NOT read" if rows is None else len(rows)), one is not None)]
    if one is None:
        return said
    beat = one.get("beat")
    heard = one.get("heard")
    said.append(("the endpoint heard again by the service, with its beat", "heard at %s (first at %s), a beat of %s s"
                 % (heard, since, beat), bool(heard) and isinstance(beat, int) and beat > 0 and (
                     since is None or str(heard) > str(since))))
    said.append(("its identity said: its system", "%s" % one.get("os"), one.get("os") == "windows"))
    said.append(("its run's lines counted, within %d" % LINES_MOST, "%s" % count,
                 isinstance(count, int) and 0 < count <= LINES_MOST))
    return said


class Stand(http.server.BaseHTTPRequestHandler):
    """F-4's fallback: the bundle alone, to the token alone, on loopback over TLS; nothing else of the disk."""
    data, token = b"", ""

    def do_GET(self):
        good = (self.path == "/api/v1/bundle?system=windows" and
                self.headers.get("Authorization", "") == "Bearer " + self.token)
        body = self.data if good else b'{"error": "no bundle"}'
        self.send_response(200 if good else 404)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


def stand_started(cert, key, data, token):
    Stand.data, Stand.token = data, token
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Stand)
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain(cert, key)
    server.socket = context.wrap_socket(server.socket, server_side=True)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def answering(port, cert, process=None):
    """The console answers over TLS, verified by its own certificate for localhost; False where its process ended."""
    if process is not None and process.poll() is not None:
        return False
    try:
        context = ssl.create_default_context(cafile=cert)
        with socket.create_connection(("127.0.0.1", port), timeout=5) as raw:
            with context.wrap_socket(raw, server_hostname="localhost"):
                return True
    except (OSError, ssl.SSLError):
        return False


def third_part(top, place, say, run, version):
    """ADR-0010 F-4, G-5, G-7: the console's command for Windows read on the machine's own loopback; an uninstall
    with --purge always at the end, the console ended on every way out, the script's folder looked for on the disk."""
    sys.path[:0] = [p for p in (ROOT, os.path.join(ROOT, "engine")) if p not in sys.path]
    from raqib2.server import machine, store, web, words
    say("the console on Windows", "run here as a stand for the measurement: the server is not built or supported for "
        "Windows (ADR-0010 F-4)", True)
    python = os.path.join(top, "python", "python.exe")
    system = os.path.join(os.environ.get("SystemRoot", ""), "System32")
    programs = os.environ.get("ProgramFiles", "")
    work = os.path.join(place, "console")
    bundles = os.path.join(work, "bundles")
    os.makedirs(bundles)
    openssl = next((path for path in OPENSSL if os.path.isfile(path)), None)
    if openssl is None:
        say("Git's openssl, to make the rig's certificate", "none found: the third part cannot be run", False)
        return
    key, cert, config = (os.path.join(work, name) for name in ("key.pem", "cert.pem", "certificate.cnf"))
    with open(config, "w", encoding="ascii", newline="\n") as handle:
        handle.write(CERTIFICATE_CONFIG)
    done = subprocess.run(certificate_args(openssl, config, key, cert), capture_output=True, text=True, timeout=60,
                          env=dict(os.environ, **MSYS))
    say("a certificate of the rig's own in the shape install-server.sh --self-signed makes (EC P-256, not an "
        "authority, serverAuth) for localhost alone, by Git's openssl", "exit %d %s" % (
            done.returncode, done.stderr.strip()[-200:] if done.returncode else ""), done.returncode == 0)
    if done.returncode != 0:
        return
    name = machine.windows_name(version) + machine.WINDOWS_END
    shutil.copyfile(os.path.join(ROOT, "dist", name), os.path.join(bundles, name))
    with open(os.path.join(bundles, name), "rb") as handle:
        digest = hashlib.sha256(handle.read()).hexdigest()
    with open(os.path.join(bundles, name + ".sha256"), "w", encoding="ascii", newline="\n") as handle:
        handle.write("%s  %s\n" % (digest, name))
    facts = machine.certificate_facts(cert)
    found = machine.windows_bundle(bundles)   # the reading the console makes at its start
    say("the Windows bundle and its digest in the folder of bundles, read as the console reads it",
        "SHA-256 %s, %d bytes" % (found["digest"], len(found["data"])), found["digest"] == digest)
    say("the certificate read as the console reads it: made for itself, its names", "%s, %s" % (
        facts and facts.get("self_issued"), facts and facts.get("names")),
        bool(facts) and facts.get("self_issued") is True and facts.get("names") == ["localhost"])
    env = dict(os.environ, PYTHONPATH=os.pathsep.join([ROOT, os.path.join(ROOT, "engine")]))
    url = sqlite_url(os.path.join(work, "store.db"))
    console, s, token, port, log = None, None, None, free_port(), os.path.join(work, "console.log")
    password = None
    reason, stand = None, None
    try:
        try:
            done = subprocess.run([sys.executable, "-m", "raqib2.cli", "server", "init", "--db", url,
                                   "--organisation", ORGANISATION], capture_output=True, text=True, timeout=120,
                                  env=env, cwd=work)
            code = code_of(done.stdout)
            say("the store made by `server init` (SQLite, in the rig's folder)", "exit %d, a one-time code: %s" % (
                done.returncode, "printed" if code else "NOT printed: " + done.stderr.strip()[-300:]),
                done.returncode == 0 and bool(code))
            if done.returncode != 0 or not code:
                reason = "the store could not be made"
            else:
                s = store.open(url)
                t = web.seconds(web.now())
                password, salt = secrets.token_urlsafe(16), secrets.token_hex(web.SALT_BYTES)
                owner, _dot, secret = code.partition(".")   # ADR-0023 decision 2: TENANT.CODE, as printed
                made = s.first_run_take(store.digest_of(secret), "rig-admin", web.kdf(), salt,
                                        web.password_digest(password, salt), web.written(t),
                                        ("rig-admin", "first run: the first administrator made"), tenant=owner)
                tenant, secret = made["tenant"], secrets.token_urlsafe(32)
                s.token_add(tenant, store.digest_of(secret), web.written(t + 3600), 1, web.written(t),
                            ("rig-admin", words.record_machine_token(store.digest_of(secret)[:web.MARK], "windows",
                                                                      "localhost")), address="localhost")
                token = "%s.%s" % (tenant, secret)
                held = s.windows_token(tenant, store.digest_of(secret), web.written(t))
                say("by the store's own methods, tenant first: the first administrator and a token for one Windows "
                    "machine, one use, one hour", "made; the token held: %s" % bool(held), bool(held))
                with open(log, "wb") as out:
                    console = subprocess.Popen([sys.executable, "-m", "raqib2.cli", "server", "run", "--db", url,
                                                "--listen", "127.0.0.1:%d" % port, "--cert", cert, "--key", key,
                                                "--bundles", bundles], stdout=out, stderr=subprocess.STDOUT,
                                               env=env, cwd=work)
                began = time.monotonic()
                while not answering(port, cert, console) and time.monotonic() - began < CONSOLE_BOUND:
                    if console.poll() is not None:
                        break
                    time.sleep(1)
                if answering(port, cert, console):
                    say("the console run by `server run` on 127.0.0.1 with the rig's certificate, within %d s" %
                        CONSOLE_BOUND, "answering after %.0f s" % (time.monotonic() - began), True)
                else:
                    with open(log, "rb") as handle:
                        said = handle.read()[-600:].decode("ascii", "replace")
                    reason = "the console did not answer within %d s (%s): %s" % (CONSOLE_BOUND, "ended %s" % (
                        console.poll()) if console.poll() is not None else "still running",
                        " ; ".join(said.splitlines()))
        except Exception as exc:   # said, never passed: the stand is used
            reason = "the console could not be started: %s (%s)" % (str(exc)[:300], type(exc).__name__)
        if reason is None:
            script = machine.windows_script("localhost", port, facts, found, token)
        else:
            say("the console on Windows", "NOT started: %s; the rig's own stand serves the bundle instead, and the "
                "script installs with --later" % reason, False)
            token = token or "%s.%s" % ("0" * 32, secrets.token_urlsafe(32))
            stand = stand_started(cert, key, found["data"], token)
            port = stand.server_address[1]
            script = machine.windows_script("localhost", port, facts, found, token, later=True)
        # G-5: the system's curl, by that certificate, asked for the same server by a name it does not hold: refused
        refused = os.path.join(work, "refused.out")
        done = run([os.path.join(system, "curl.exe")] + name_not_held_args(cert, refused, port), work, 60)
        say("the system's curl by the certificate, asked for https://127.0.0.1:<port>/ - a name the certificate does "
            "not hold", "exit %d: %s" % (done[0], " ; ".join(done[2].splitlines())[-300:]), done[0] not in (0, -1))
        path = os.path.join(place, machine.WINDOWS_SCRIPT_NAME)
        with open(path, "wb") as handle:
            handle.write(script.encode("ascii"))
        say("the script made by the console's maker for localhost%s, written to a file" % (
            "" if stand is None else " and the stand"), "%d bytes, SHA-256 %s" % (
            len(script), hashlib.sha256(script.encode("ascii")).hexdigest()), True)
        code, out, err, ended = run_bounded([os.path.join(system, "cmd.exe"), "/c", path], place, SCRIPT_BOUND,
                                            os.path.join(system, "taskkill.exe"))
        own, installed, removed = script_lines(out)
        for line in out.splitlines():
            if line.strip():
                say("  the script said", line.strip(), True)
        if err.strip():
            say("  its error stream", " ; ".join(err.splitlines())[-1500:], True)
        if ended:
            say("the script ended at its bound of %d s" % SCRIPT_BOUND, ended, False)
        left = folders_left(programs)
        say("the script run by cmd /c: installed, its folder removed, and none of its name left under the folder for "
            "programs", "exit %d; %d step(s) said; left: %s" % (code, len(own), left if left is not None else
                                                              "NOT read"),
            code == 0 and installed and removed and left == [])
        if stand is None and s is not None and code == 0:
            def read():
                rows = s.endpoints(tenant, limit=10)
                # read on GitHub's Windows: the server keeps alarms alone (ADR-0009), so the lines it holds are not
                # the lines it counted - a quiet machine's are all counted and none held. The runs' counts are read.
                count = (sum(int(row.get("count") or 0) for row in s.runs(tenant, rows[0]["name"]))
                         if len(rows) == 1 else 0)
                return rows, count
            end, since = time.monotonic() + HEARD_BOUND, None
            while True:
                rows, count = read()
                if since is None and len(rows) == 1:
                    since = rows[0].get("heard")   # the first reading: heard again must come after it
                    rows, count = read()
                said = endpoint_read(rows, count, since)
                if all(good for _what, _answer, good in said) and len(said) == 4 or time.monotonic() >= end:
                    break
                time.sleep(3)
            for what, answer, good in said:
                say("%s, within %d s" % (what, HEARD_BOUND), mask(answer), good)
            if len(rows) == 1:
                fourth_part(s, tenant, rows[0]["name"], say)
                try:   # ADR-0014 E-5 (P4.4): a whole watch, as the system's own service, with a place a policy named
                    sixth_part(s, tenant, rows[0]["name"], top, place, say, run, password)
                except Exception as exc:   # said, never passed
                    say("the rig's sixth part", "NOT run to its end: %s (%s)" % (" ".join(str(exc).split())[:300],
                                                                                type(exc).__name__), False)
                try:   # ADR-0015 (P4.5): the person is told - the pipe, its owner, the state, a notice of one's own
                    seventh_part(s, tenant, rows[0]["name"], top, say, run)
                except Exception as exc:   # said, never passed
                    say("the rig's seventh part", "NOT run to its end: %s (%s)" % (" ".join(str(exc).split())[:300],
                                                                                  type(exc).__name__), False)
            else:
                say("the rig's fourth part (the policy)", "not run: no one endpoint was read", False)
                say("the rig's sixth part (a place a policy names)", "not run: no one endpoint was read", False)
                say("the rig's seventh part (the person is told)", "not run: no one endpoint was read", False)
    finally:
        done = run([python, "app", "agent", "uninstall", "--purge"], top, 240)
        say("at the end, always: uninstall --purge from the unpacked bundle", "exit %d: %s" % (
            done[0], " ; ".join(done[1].splitlines()[-4:])), done[0] == 0)
        value_read(say, os.path.join(os.environ.get("ProgramFiles", ""), "Raqib2"), "after the last uninstall",
                   True)   # ADR-0015 C-5: the script's install wrote it; its last uninstall took it away
        for folder in folders_left(programs) or []:   # an administrator removes what a broken run left (G-3)
            shutil.rmtree(os.path.join(programs, folder), ignore_errors=True)
            say("a folder of the script's name left under the folder for programs, removed by the rig", folder, False)
        if stand is not None:
            stand.shutdown()
            stand.server_close()
        if console is not None:
            words_ = console_ended(console)
            say("the console ended", words_, words_.startswith("ended by its stop"))
        if s is not None:
            s.close()


# --- the fourth part (ADR-0012 decisions 7 and 8, P3.3) --------------------------------------------------------------

def policy_read(said, word, refused=None):
    """The console's word, from its store, on what the endpoint said of its policy (store.policy_states' "said"):
    [(what, answer, good)] - it takes policies, it holds word, it said SWITCHED off by it; where refused is given,
    it said that policy refused with its engine's reason, and still holds word."""
    if not isinstance(said, dict):
        return [("the endpoint said it takes policies", "it said nothing of policies", False)]
    off = said.get("off") if isinstance(said.get("off"), list) else None
    found = [("the endpoint said it takes policies", "takes: %s" % said.get("takes"), said.get("takes") is True),
             ("the endpoint said the word it holds", "%s" % said.get("word"), said.get("word") == word),
             ("the endpoint said %s off, by that policy (its own engine's report)" % SWITCHED,
              "not said" if off is None else "; ".join("%s: %s" % (o.get("rule"), o.get("why")) for o in off) or
              "none", off is not None and any(o.get("rule") == SWITCHED and o.get("why") == "off by the policy %s" %
                                              word for o in off))]
    if refused is not None:
        found.append(("the endpoint said the policy %s refused, with its engine's reason" % refused, "%s: %s" % (
            said.get("refused_word"), said.get("refused")), said.get("refused_word") == refused and
            "NO-SUCH-RULE" in str(said.get("refused"))))
    return found


def record_read(path, word, taken):
    """The endpoint's own record (decision 8): (its lines' words and whether each was taken, and whether a line of
    word is there, taken or not as asked); None where it could not be read."""
    try:
        with open(path, "rb") as handle:
            lines = [json.loads(raw) for raw in handle.read(1 << 20).splitlines() if raw.strip()]
    except (OSError, ValueError):
        return None
    said = "; ".join("%s %s" % (line.get("word"), "taken" if line.get("taken") else "refused") for line in lines
                     if isinstance(line, dict))
    return said or "no line", any(isinstance(line, dict) and line.get("word") == word and line.get("taken") is taken
                                  for line in lines)


def fourth_part(s, tenant, name, say):
    """ADR-0012 decisions 7, 8: a policy made by the console's own code taken by the installed service and said;
    one its engine refuses, put in the store by hand, kept out and said. Read from the console's store."""
    from raqib2.server import policy, store, web
    state = os.path.join(os.environ.get("ProgramData", ""), "Raqib2")

    def waited(word, refused=None):
        end = time.monotonic() + POLICY_BOUND
        while True:
            got = policy_read(s.policy_states(tenant, [name]).get(name, {}).get("said"), word, refused)
            if all(good for _what, _answer, good in got) or time.monotonic() >= end:
                return got
            time.sleep(3)
    try:
        console = web.app(s).console   # the console's own code: the engine judges it in a child, then it is kept
        doc = policy.beat(policy.added(policy.switched(policy.empty(), SWITCHED, "off"), MADE_UP), 10)
        seat = web.Seat(tenant, ORGANISATION, "rig-admin", "administrator", None, None)
        console.policy_made(seat, {"id": store.ALL, "name": "all"}, s.policy(tenant, store.ALL), doc,
                            "the rig: a catalog rule switched off, a rule of a made-up program", "change")
        held = s.policy(tenant, store.ALL)
        word = held["word"]
        say("a policy made by the console's own code for the group all: %s off, a rule of a made-up program, the "
            "beat 10 s" % SWITCHED, "kept as %s" % word, True)
    except Exception as exc:   # said, never passed
        say("a policy made by the console's own code", "NOT made: %s (%s)" % (str(exc)[:300], type(exc).__name__),
            False)
        return
    for what, answer, good in waited(word):
        say("%s, within %d s" % (what, POLICY_BOUND), mask(answer), good)
    got = record_read(os.path.join(state, RECORD), word, True)
    say("the endpoint's own record: a line of %s taken" % word, "NOT read" if got is None else got[0],
        got is not None and got[1])
    try:
        refused = s.policy_add(tenant, store.ALL, held["number"] + 1, NOT_A_RULE, web.now(), (
            "rig-admin", "a policy put in the store by hand, as one who holds the database (the rig)"))["word"]
        say("a policy its engine refuses (NO-SUCH-RULE off), put in the store by hand", "kept as %s" % refused, True)
    except Exception as exc:
        say("a policy put in the store by hand", "NOT put: %s (%s)" % (str(exc)[:300], type(exc).__name__), False)
        return
    for what, answer, good in waited(word, refused):
        say("%s, within %d s" % (what, POLICY_BOUND), mask(answer), good)
    got = record_read(os.path.join(state, REFUSED_RECORD), refused, False)   # C-6: refusals in a record apart
    say("the endpoint's own record: a line of %s refused" % refused, "NOT read" if got is None else got[0],
        got is not None and got[1])


# --- the sixth part (ADR-0014 E-5 and what C-9 carried, P4.4) --------------------------------------------------------

def places_read(got, label, watched=True):
    """The console's word, from its store, on what the endpoint said of its protected places (store.policy_states'
    "places", what it said - never what the console sent): (its words, good) - the place of that label said watched
    (watched), or said no more, no place at all (watched False)."""
    places = got.get("places") if isinstance(got, dict) else None
    listed = places.get("places") if isinstance(places, dict) else None
    if listed is None:
        return "it said nothing of its places", False
    said = "; ".join("[%s] %s%s" % (p.get("label"), p.get("state"), " (%s)" % p.get("why") if p.get("why") else "")
                     for p in listed) or "no place"
    if watched:
        return said, listed == [{"label": label, "state": "watched", "why": None, "cut": False}]
    return said, listed == []


def lists_of(out):
    """LISTS_PROGRAM's JSON line: {had, protected, own}, or None."""
    for line in reversed((out or "").splitlines()):
        try:
            got = json.loads(line)
        except ValueError:
            continue
        if isinstance(got, dict) and isinstance(got.get("own"), list):
            return got
    return None


def entries_said(got):
    return "audit list %s (protected %s), own entries %s" % ("there" if got.get("had") else "none", got.get("protected"),
                                                             ", ".join(got.get("own") or ()) or "none")


def entry_read(before, now, present):
    """Whether a folder's own audit entries are those of before and the watch's one (present), or those of before
    alone, the list there or not as before (the entry gone)."""
    if not isinstance(before, dict) or not isinstance(now, dict):
        return False
    if present:
        return now.get("own") == (before.get("own") or []) + [ACE_HEX] and now.get("had") is True
    return now.get("own") == before.get("own") and now.get("had") == before.get("had") and (
        now.get("protected") == before.get("protected"))


def page_row(page, label, table="places-said"):
    """The endpoint page's own row of the place of that label in one of its tables (places-said: what it said;
    places-unwatched: what its group's policy names that it does not say watched): the cells' texts, the tags taken
    away - or None where there is none."""
    import html as markup
    found = re.search(r'<table class="fleet own %s">(.*?)</table>' % table, page or "", re.S)   # ADR-0029 R-8
    for row in re.findall(r"<tr[^>]*>(.*?)</tr>", found.group(1), re.S) if found else ():
        cells = [markup.unescape(re.sub(r"<[^>]+>", "", c)).strip() for c in re.findall(r"<td[^>]*>(.*?)</td>", row,
                                                                                          re.S)]
        if cells and cells[0] == label:
            return cells
    return None


def endpoint_page(s, tenant, name, password):
    """I-8: the endpoint's page itself, as the console renders it to its administrator signed in - by the console's own
    app in this process, on its store (the rig's first administrator, its password): (the page's text, or None, and
    words of why not)."""
    from starlette.testclient import TestClient
    from raqib2.server import store, web
    if not password:
        return None, "no administrator's password: the page is not read"
    try:
        c = TestClient(web.app(s), base_url="http://console.example", follow_redirects=False)
        page = c.get("/sign-in/local")   # ADR-0022: the password page, the same in every installation
        form = re.search(r'name="form" value="([^"]+)"', page.text).group(1)
        got = c.post("/sign-in/local", data={"form": form, "name": "rig-admin@%s" % store.suffix_of(ORGANISATION),
                                       "password": password})
        if got.status_code != 303:
            return None, "the sign-in answered %d" % got.status_code
        page = c.get("/endpoint?name=" + name)
        return (page.text, None) if page.status_code == 200 else (None, "the page answered %d" % page.status_code)
    except Exception as exc:   # said, never passed
        return None, "%s (%s)" % (" ".join(str(exc).split())[:200], type(exc).__name__)


def sixth_part(s, tenant, name, top, place, say, run, password):
    """ADR-0014 E-5 (P4.4), I-2 and I-8 (P4.4b): a policy with one place - a folder the rig makes - made through the
    console's own page code (its group_act, past the page's guard, judged by the engine in a child of the console's
    Python before it is kept); the installed service takes it, and its engine's watch, as the system's own service
    (LocalSystem), sets its entry and says the place watched; the console's store and the endpoint's page itself show
    it from what the endpoint said; then a policy without the place, by the same code, with its reason: the service
    asks its watch to end, which takes its entry back and puts the audit back; the endpoint says the place no more,
    the entry is gone from the folder, and the audit is as it was just before this part began. On every way out the
    folder's entry and the audit are read and said. What the watch says as LocalSystem is a reading, said as it is."""
    from raqib2.server import store, web
    system = os.path.join(os.environ.get("SystemRoot", ""), "System32")
    python, app = os.path.join(top, "python", "python.exe"), os.path.join(top, "app")
    folder = os.path.realpath(os.path.join(place, "whole", "protected"))   # its long name
    os.makedirs(os.path.join(folder, "inside"))
    with open(os.path.join(folder, "inside", "inside.txt"), "wb") as handle:
        handle.write(b"made before the policy\r\n")

    def lists():
        code, out, err = run([python, "-I", "-c", LISTS_PROGRAM, app, folder], top, 60)
        return (lists_of(out) if code == 0 else None), "exit %d %s %s" % (code, out.strip()[-300:], err.strip()[-300:])

    def said_until(test, bound=POLICY_BOUND):
        end = time.monotonic() + bound
        while True:
            got = s.policy_states(tenant, [name]).get(name) or {}
            words_, good = test(got)
            if good or time.monotonic() >= end:
                return words_, good, got
            time.sleep(3)
    audit_before = auditpol_read(run, system, top)   # I-8: just before this part, so another's is not charged here
    say("the audit policy's subcategory File System just before the sixth part, by auditpol (its GUID)",
        "exit %d: %s" % audit_before, audit_before[0] == 0)
    before, words_ = lists()
    say("the folder's own audit entries before the policy, read by the engine's calls (a round's look)",
        entries_said(before) if before else "NOT read: %s" % words_, before is not None)
    console = web.app(s).console   # the console's own code: a page's act, past its guard
    seat = web.Seat(tenant, ORGANISATION, "rig-admin", "administrator", None, None)
    group = next(g for g in s.group_list(tenant) if g["id"] == store.ALL)
    ended = {"said": False}

    def acted(act, form):
        try:
            return console.group_act(seat, group, act, form)
        except web.Asked as exc:   # G-5, I-6: the confirmation the refusal asked, said
            say("the page asked its confirmation", " ".join(exc.lines), True)
            return console.group_act(seat, group, act, dict(form, confirm=exc.confirm["value"]))

    def at_the_end(where):
        end, now = time.monotonic() + 60, None
        while time.monotonic() < end:
            now, words_ = lists()
            if entry_read(before, now, False):
                break
            time.sleep(3)
        say("%s: the watch's entry gone from the folder - its own entries, and whether it has a list, as before" % where,
            entries_said(now) if now else "NOT read: %s" % words_, entry_read(before, now, False))
        end_audit = auditpol_read(run, system, top)
        say("%s: the audit policy's subcategory File System as it was just before this part, by auditpol (ADR-0014 "
            "I-2: the watch asked to end puts it back)" % where, "exit %d: %s" % end_audit,
            end_audit[0] == 0 and audit_before[0] == 0 and end_audit == audit_before)
        ended["said"] = True
    try:
        try:
            held, first = s.policy(tenant, store.ALL), s.policy(tenant, store.ALL, 1)
            if held and first and held["document"] != first["document"]:   # the fourth part's refused one in force
                acted("back", {"number": "1", "reason": "the rig: back to the policy its endpoint holds"})
            acted("place-add", {"label": SIXTH_LABEL, "system": "windows", "path": folder, "names": "kept"})
            word = s.policy(tenant, store.ALL)["word"]
            say("a policy naming one place (a folder of the rig's, its names kept) made by the group page's own code",
                "kept as %s" % word, True)
        except Exception as exc:   # said, never passed
            say("a policy naming a place, by the page's own code", "NOT made: %s (%s)" % (
                " ".join(str(exc).split())[:300], type(exc).__name__), False)
            return
        words_, good, got = said_until(lambda got: (lambda w: (w[0], w[1] and (got.get("said") or {}).get(
            "word") == word))(places_read(got, SIXTH_LABEL)))
        say("the endpoint said it holds %s and the place watched - read from the console's store, from what the "
            "endpoint said (its watch as LocalSystem: a reading), within %d s" % (word, POLICY_BOUND),
            mask(words_, (place,)), good)
        text, why = endpoint_page(s, tenant, name, password)   # I-8: the endpoint's page itself
        row = page_row(text, SIXTH_LABEL)
        say("the endpoint's page itself, as the console renders it: the place's row among what it said",
            " | ".join(row) if row else "NOT read: %s" % (why or "no row of the place"),
            row is not None and row[1] == "Watched" and page_row(text, SIXTH_LABEL, "places-unwatched") is None)
        now, words_ = lists()
        say("while watched: the folder's own audit entries those of before and the watch's one",
            entries_said(now) if now else "NOT read: %s" % words_, entry_read(before, now, True))
        during = auditpol_read(run, system, top)
        say("while watched: the audit policy's subcategory File System, by auditpol (a reading)",
            "exit %d: %s" % during, during[0] == 0)
        try:
            acted("place-remove", {"place": "windows:" + SIXTH_LABEL, "reason": "the rig: the place taken away"})
            after = s.policy(tenant, store.ALL)["word"]
            last = [f for f in s.findings(tenant) if f["kind"] == store.POLICY][-1]
            say("a policy without the place, by the page's own code, with its reason: its finding carries an alarm",
                "kept as %s; alarm %s" % (after, last["alarm"]), last["alarm"] == 1)
        except Exception as exc:
            say("a policy without the place, by the page's own code", "NOT made: %s (%s)" % (
                " ".join(str(exc).split())[:300], type(exc).__name__), False)
            return
        words_, good, got = said_until(lambda got: (lambda w: (w[0], w[1] and (got.get("said") or {}).get(
            "word") == after))(places_read(got, SIXTH_LABEL, watched=False)), POLICY_BOUND + 60)
        say("the endpoint said it holds %s and the place no more, within %d s (the minute after a policy taken, C-6, "
            "inside it)" % (after, POLICY_BOUND + 60), mask(words_, (place,)), good)
        at_the_end("after the place was taken away")
    finally:
        if not ended["said"]:   # I-8 (F-8): on every way out, what was left is said
            at_the_end("on the part's way out, before its end")


# --- the seventh part (ADR-0015 decision 9, P4.5) -------------------------------------------------------------------

NOTICE_BOUND = 240             # seconds a notice of the stand-in's tree is waited for at most
FIRST_BOUND = 30               # P4.5b (A-8): seconds the stand-in's first line is waited for at most
NEW_TREE_RULES = ("NEW-AGENT", "NEW-AGENT-UNKNOWN")
# run as: python -I -c OWNER_PROGRAM <the bundle's app folder>: the pipe opened as the app opens it, its owner by the
# system's word, and the state it answers - one JSON line
OWNER_PROGRAM = ("import json, sys, time; sys.path.insert(0, sys.argv[1]); from raqib2 import notice\n"
                 "out = {}\n"
                 "try:\n"
                 "    pipes = notice.WindowsPipes()\n"
                 "    pipes.close(pipes.opened(notice.PIPE_NAME, time.monotonic() + 10))\n"   # A-1: opened, closed
                 "    out['gone'] = 'opened and closed once, nothing asked'\n"
                 "    handle = pipes.opened(notice.PIPE_NAME, time.monotonic() + 10)\n"
                 "    try:\n"
                 "        out['owner'] = pipes.owner(handle)\n"
                 "        out['list'] = pipes.list_text(handle)\n"   # A-8: who may do what, as the system says it
                 "    finally:\n"
                 "        pipes.close(handle)\n"
                 "    out['state'] = notice.ask_pipe(b'state\\n')\n"
                 "except Exception as exc:\n"
                 "    out['fault'] = '%s: %s' % (type(exc).__name__, exc)\n"
                 "print(json.dumps(out))\n")
# run as: python -I -c STAND_IN <port>: a plain program standing for an agent's tree - it talks to the rig's own
# listener on loopback and starts a child, then waits; ended whole by the rig
STAND_IN = ("import socket, subprocess, sys, time; c = socket.create_connection(('127.0.0.1', int(sys.argv[1])), 10); "
            "child = subprocess.Popen([sys.executable, '-I', '-c', 'import time; time.sleep(600)']); "
            "print('standing', child.pid, flush=True); time.sleep(600)")


def list_of(out):
    """OWNER_PROGRAM's line: the pipe's descriptor as the system said it, or None."""
    try:
        got = json.loads((out or "").strip().splitlines()[-1])
    except (ValueError, IndexError):
        return None
    return got.get("list") if isinstance(got, dict) else None


def owner_read(out):
    """OWNER_PROGRAM's line: (the owner as the app reads it, the state's words, good) - good where the owner is the
    system's and the state says that the service runs."""
    try:
        got = json.loads((out or "").strip().splitlines()[-1])
    except (ValueError, IndexError):
        return None, "no line of its form: %s" % (out or "nothing").strip()[-200:], False
    if not isinstance(got, dict) or "fault" in got:
        return None, "a fault: %s" % (got.get("fault") if isinstance(got, dict) else got), False
    state = got.get("state") if isinstance(got.get("state"), dict) else {}
    words_ = "the service %s since %s; it last looked at %s" % (state.get("service"), state.get("since"),
                                                                state.get("looked"))
    return got.get("owner"), words_, got.get("owner") == "S-1-5-18" and state.get("service") == "runs"


def pipe_list_read(text):
    """P4.5b (ADR-0015 A-8): the pipe's own descriptor as the system says it (its string form): (words, good) - good
    where its owner is the system's, its list protected, and it holds two entries alone: the system all, and the
    signed-in users 0x0012008b (read, write, read attributes and the list, wait - no instance, no attribute written)."""
    if not isinstance(text, str) or not text:
        return "the list was not read", False
    found = re.match(r"O:([A-Z]{2}|S-[0-9-]+)(?:G:(?:[A-Z]{2}|S-[0-9-]+))?D:([A-Z]*)((?:\([^)]*\))*)\Z", text)
    if found is None:
        return "not of the form read: %s" % text[:200], False
    owner, flags, aces = found.group(1), found.group(2), re.findall(r"\(([^)]*)\)", found.group(3))
    entries = sorted((a.split(";")[0], a.split(";")[2], a.split(";")[5]) for a in aces if a.count(";") == 5)
    good = owner == "SY" and "P" in flags and entries == sorted([("A", "FA", "SY"), ("A", "0x12008b", "AU")])
    return "owner %s; list %s: %s" % (owner, "protected" if "P" in flags else "NOT protected",
                                      "; ".join("%s %s %s" % e for e in entries) or "no entry"), good


def notices_read(out):
    """`app status`'s lines: the notices of a rule of a new tree, and the lines that hold what looks like a path."""
    lines = (out or "").splitlines()
    new = [line for line in lines if re.search(r"notice [0-9]+ at .*\] (%s)\b" % "|".join(NEW_TREE_RULES), line)]
    pathy = [line for line in lines if re.search(r"[A-Za-z]:\\|\\\\|/[A-Za-z]+/", line)]
    return new, pathy


def first_line(stream, bound):
    """P4.5b (A-8): a stream's first line, read within a bound (a thread of its own reads it); "" past the bound."""
    got = []
    reader = threading.Thread(target=lambda: got.append(stream.readline()), daemon=True)
    reader.start()
    reader.join(bound)
    return got[0].strip() if got else ""


WATCH_BOUND = 120              # P4.5c: seconds the watch the service now runs is waited for, before the stand-in
JSON_MOST = 4 << 20            # P4.5c: the bytes of the engine's state, its owners' file and the service's file read


def json_file(path, most=JSON_MOST):
    """A JSON object read from a file within a bound, or None (not there, past its bound, not of its form)."""
    try:
        with open(path, "rb") as handle:
            data = handle.read(most + 1)
        got = json.loads(data.decode("ascii")) if len(data) <= most else None
    except (OSError, ValueError, UnicodeDecodeError, RecursionError):
        return None
    return got if isinstance(got, dict) else None


def instant(text):
    """Seconds of the wall's clock of a time as the engine and the agent write it (ISO UTC, a fraction, Z), or None."""
    found = re.fullmatch(r"(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d)(\.\d{1,6})?Z", text) if isinstance(text, str) else None
    if found is None:
        return None
    return calendar.timegm(time.strptime(found.group(1), "%Y-%m-%dT%H:%M:%S")) + float(found.group(2) or 0)


def watch_ready(state, service_said, said_word, in_force, now, stale=30):
    """P4.5c (HANDOFF item 1): whether the stand-in may be started - (good, words). Good where the engine's own state
    is the watch the service now runs (its pid the service's child's, the service saying it runs), not ended, its
    heartbeat fresh (within the state's own staleness), started before now, a round done since its start; and the
    endpoint's said policy the one in force. Words: what was read, nothing of a path."""
    if not isinstance(state, dict):
        return False, "the engine's state was not read"
    host = state.get("host") if isinstance(state.get("host"), dict) else {}
    pid, child = state.get("pid"), (service_said or {}).get("pid")
    started, beat = instant(state.get("started")), instant(state.get("heartbeat"))
    limit = state.get("stale_after_seconds") if isinstance(state.get("stale_after_seconds"), (int, float)) else stale
    checks = [("the service's own child", isinstance(pid, int) and pid == child
               and (service_said or {}).get("engine") == "running"),
              ("not ended", not state.get("finished")),
              ("its heartbeat fresh", beat is not None and 0 <= now - beat <= limit),
              ("started before now", started is not None and started < now),
              ("a round done since its start", isinstance(host.get("applied"), int) and host["applied"] >= 1),
              ("the endpoint's said policy the one in force", bool(said_word) and said_word == in_force)]
    words = ("the watch pid %s (the service's child: pid %s) of run %s, started %s, rounds done %s, its heartbeat %s; "
             "the endpoint says %s, in force %s: %s" % (
                 pid, child, state.get("run"), state.get("started"), host.get("applied"),
                 "%d s old" % (now - beat) if beat is not None else "not read", said_word, in_force,
                 "; ".join("%s %s" % (what, "yes" if ok else "NO") for what, ok in checks)))
    return all(ok for _what, ok in checks), words


def why_no_notice(state, owners, stand_pid, began, counts):
    """P4.5c (HANDOFF item 2): why no notice came, from the engine's own state, its owners' file and the service's
    counts - the watch's run, start and rounds; its trees and its findings by rule; for the stand-in's process whether
    a tree holds it, as what, whether as history, whether it began before the watch; whether its owner is a person,
    the system's, or unread; the counts made, policy, nobody, before. No path, no account's identifier, no name of a
    machine: a tree's program's name alone, and an owner by its kind."""
    if not isinstance(state, dict):
        return "the engine's state was not read; the service's counts: %s" % counts_said(counts)
    host = state.get("host") if isinstance(state.get("host"), dict) else {}
    trees = [t for t in host.get("trees") or () if isinstance(t, dict)]
    rules = {}
    for f in host.get("findings") or ():
        if isinstance(f, dict):
            rules[str(f.get("rule_id"))] = rules.get(str(f.get("rule_id")), 0) + 1
    mine = [t for t in trees if t.get("pid") == stand_pid]
    started = instant(state.get("started"))
    held = []
    for t in mine:
        held.append("a tree of %s as %s, history %s, first seen in round %s, a candidate from round %s, benign %s" % (
            t.get("image"), t.get("class"), t.get("history"), t.get("first_round"), t.get("candidate_round"),
            t.get("benign")))
    owner = "no entry"
    for word, entry in ((owners or {}).get("trees") or {}).items():
        if isinstance(word, str) and word.startswith("%s:" % stand_pid) and isinstance(entry, dict):
            owner = "a person" if entry.get("owner") else {"system": "the system's", "unread": "unread"}.get(
                entry.get("none"), "not of its form")
    order = ("not known" if started is None or began is None else
             "before the watch's start" if began < started else "after the watch's start")
    return ("the watch of run %s, started %s, rounds done %s; its trees: %d; its findings by rule: %s; the stand-in "
            "(pid %s) began %s; %s; its owner, by the watch's own file: %s; the service's counts: %s" % (
                state.get("run"), state.get("started"), host.get("applied"), len(trees),
                ", ".join("%s %d" % kv for kv in sorted(rules.items())) or "none", stand_pid, order,
                "; ".join(held) or "no tree holds it", owner, counts_said(counts)))


def counts_said(counts):
    if not isinstance(counts, dict):
        return "not said"
    return "made %s, policy %s, nobody %s, before %s" % tuple(counts.get(k) for k in ("made", "policy", "nobody",
                                                                                     "before"))


def seventh_part(s, tenant, name, top, say, run):
    """ADR-0015 decision 9 (P4.5): the service as the system's own, read by the rig's own user standing for the person:
    the pipe and its owner as the app reads it, the state, `app status` once, and a notice of a stand-in tree of that
    user's own - its words without a path - and the endpoint's counts in the console's store. On every way out the
    stand-in's tree is ended and the listener closed, and that is said."""
    python, app = os.path.join(top, "python", "python.exe"), os.path.join(top, "app")
    system = os.path.join(os.environ.get("SystemRoot", ""), "System32")
    code, out, err = run([python, "-I", "-c", OWNER_PROGRAM, app], top, 60)
    owner, words_, good = owner_read(out)
    say("the pipe opened and closed once with nothing asked (A-1), then opened as the app opens it: its owner as the "
        "app reads it, and the state it answers after", "exit %d; owner %s; %s %s" % (code, owner, words_,
                                                                                    err.strip()[-300:]),
        code == 0 and good)
    listed, good = pipe_list_read(list_of(out))
    say("the pipe's own list of who may do what, as the system says it (A-8; that a person who is no administrator "
        "cannot make an instance is not measured: the runner is an administrator)", listed, good)
    code, out, err = run([python, "app", "status"], top, 60)
    say("app status, once, as the runner's own user: answered (0), the state said",
        "exit %d: %s %s" % (code, " ; ".join(out.splitlines()), err.strip()[-300:]),
        code == 0 and "the service runs since" in out)
    from raqib2 import agent, service as endpoint_service
    home = os.path.join(os.environ.get("ProgramData", ""), "Raqib2")   # the installed service's state
    end, ready, words_ = time.monotonic() + WATCH_BOUND, False, ""
    while True:   # P4.5c (item 1): the stand-in only once the watch the service now runs has begun and looked
        said = (s.policy_states(tenant, [name]).get(name) or {})
        ready, words_ = watch_ready(json_file(endpoint_service.engine_state(home)),
                                    json_file(os.path.join(home, agent.SERVICE)),
                                    (said.get("said") or {}).get("word"), said.get("word"), time.time())
        if ready or time.monotonic() >= end:
            break
        time.sleep(2)
    say("before the stand-in, within %d s: the watch the service now runs, not ended, its heartbeat fresh, started "
        "before now, a round done since; the endpoint's said policy the one in force (else said, and the part goes "
        "on)" % WATCH_BOUND, words_, ready)
    listener, stand, talked, stop, began = None, None, [], threading.Event(), None

    def accept():
        while not stop.is_set():
            try:
                conn, _addr = listener.accept()
            except OSError:
                continue
            talked.append(conn)
    try:   # A-8 (F-10): everything the part opens is opened inside, and closed and said on every way out
        listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        listener.bind(("127.0.0.1", 0))
        listener.listen(4)
        listener.settimeout(1)
        threading.Thread(target=accept, daemon=True).start()
        began = time.time()
        stand = subprocess.Popen([python, "-I", "-c", STAND_IN, str(listener.getsockname()[1])], cwd=top,
                                 stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
        first = first_line(stand.stdout, FIRST_BOUND)
        say("a stand-in of an agent's tree of the runner's own: it talks to a loopback listener and has a child (its "
            "first line read within %d s)" % FIRST_BOUND, "%s; pid %s; talked %d" % (
                first or "it said nothing", stand.pid, len(talked)), first.startswith("standing"))
        end, new, pathy, out = time.monotonic() + NOTICE_BOUND, [], [], ""
        while time.monotonic() < end:
            code, out, err = run([python, "app", "status"], top, 60)
            new, pathy = notices_read(out)
            if new:
                break
            time.sleep(5)
        say("within %d s, app status says a notice of a new tree for the runner's own user, and no line holds a path"
            % NOTICE_BOUND, " ; ".join(new) if new else "NONE: %s" % " ; ".join(out.splitlines()[-6:]),
            bool(new) and not pathy)
        if not new:   # P4.5c (item 2): why, from the engine's own state and the service's counts
            say("why no notice came, from the engine's own state, its file of owners and the service's counts",
                why_no_notice(json_file(endpoint_service.engine_state(home)),
                              json_file(endpoint_service.owners_path(home)), stand.pid, began,
                              s.notices_said(tenant, name)), True)   # said; the reading above is the one not met
        end, counts = time.monotonic() + POLICY_BOUND, None
        while time.monotonic() < end:
            counts = s.notices_said(tenant, name)
            if counts and counts["made"] >= 1:
                break
            time.sleep(3)
        say("the console's store: the endpoint's counts of notices and of its road, from its beat (counts alone; "
            "the caller gone or refused above among them)", json.dumps(counts, sort_keys=True),
            bool(counts) and counts["made"] >= 1 and bool(counts.get("road")) and counts["road"]["answered"] >= 1
            and counts["road"]["gone"] + counts["road"]["refused"] >= 1)
    finally:
        done = (run([os.path.join(system, "taskkill.exe"), "/PID", str(stand.pid), "/T", "/F"], top, 60)
                if stand is not None else (0, "", ""))
        if stand is not None:
            try:
                stand.wait(30)
            except subprocess.TimeoutExpired:
                pass
        stop.set()
        if listener is not None:
            listener.close()
        for conn in talked:
            conn.close()
        say("on the part's way out: the stand-in's whole tree ended by taskkill /T /F, the listener closed",
            "the stand-in %s; the listener %s" % (
                "never started" if stand is None else "ended (taskkill exit %d)" % done[0] if stand.poll() is not None
                else "NOT seen ended (taskkill exit %d)" % done[0], "closed" if listener is not None else "never made"),
            stand is None or stand.poll() is not None)


# --- the fifth part (ADR-0014 decisions 2, 4, 5 and 7 on Windows, P4.2) ---------------------------------------------

ACE_HEX = "0243140047000100010100000000000100000000"   # the watch's entry on a folder (winprotected.ACE_FOLDER)


def program_steps(out):
    """The JSON lines of PROTECTED_PROGRAM's output, each a step; what is not one is passed over."""
    steps = []
    for line in (out or "").splitlines():
        try:
            got = json.loads(line)
        except ValueError:
            continue
        if isinstance(got, dict) and isinstance(got.get("step"), str):
            steps.append(got)
    return steps


def act_told(act, word, label=LABEL):
    """An act's step: its child ended well, and the watch's lines of its reaches are there, each of source os, tool
    file, the place's label, the child's own number, a pre and a post, the log's time, and (P4.3, ADR-0014 E-2: the
    place says nothing of its names) no path in the line; one with the done word expected."""
    lines = act.get("lines") if isinstance(act.get("lines"), list) else []
    return (act.get("code") == 0 and bool(lines) and all(
        isinstance(m, dict) and m.get("label") == label and m.get("source") == "os" and m.get("tool") == "file"
        and m.get("pid") == act.get("pid") and m.get("phases") == ["pre", "post"] and m.get("time_from") == "logged"
        and m.get("kept") is True for m in lines)
        and any(set(word.split("|")) & set(str(m.get("done")).split(", ")) for m in lines))


def watch_inherited(hexes):
    """Whether an audit list's entries from above hold the watch's entry as inherited: an audit entry (02) marked
    inherited (0x10), of the watch's mask and SID (everybody): a list set through a handle reached what is inside."""
    return any(h[:2] == "02" and int(h[2:4], 16) & 0x10 and h[8:] == ACE_HEX[8:] for h in hexes or ())


def _lists_said(got):
    if not isinstance(got, dict):
        return "NOT read"
    return "owner %s, access list %d bytes, audit list %s (protected %s), own entries %s, from above %s" % (
        got.get("owner"), len(got.get("access") or "") // 2, "there" if got.get("had") else "none",
        got.get("protected"), ", ".join(got.get("own") or ()) or "none", ", ".join(got.get("above") or ()) or "none")


def _same_but(before, now, own=None, above=None):
    """The owner and the access list as before, and the audit list as before but for what is named."""
    return (isinstance(before, dict) and isinstance(now, dict) and now.get("owner") == before.get("owner")
            and now.get("access") == before.get("access") and now.get("protected") == before.get("protected")
            and now.get("own") == (before.get("own") if own is None else own)
            and (above is None and now.get("above") == before.get("above") or above is not None and above(now)))


def fifth_read(steps):
    """[(what, its words, good)] of PROTECTED_PROGRAM's steps: the reading before, the renames while held, the place
    set, each act's lines, each reading's lines (I-9: said, never held), a rename and an open that shares nothing where the place is not held (F-2) and what the
    watch then says, and the close that leaves the audit, the place's and the child's lists as they were."""
    by = {}
    for step in steps:
        by.setdefault(step["step"], []).append(step)
    said = []
    before = (by.get("before") or [{}])[0]
    good = "error" not in before and isinstance(before.get("policy"), int) and isinstance(before.get("place"), dict)
    said.append(("the engine's reading before: the audit's setting; the place's and a child's owner, access list and"
                 " audit list", "setting %s; the place: %s; the child: %s" % (before.get("policy"), _lists_said(
                     before.get("place")), _lists_said(before.get("child"))) + (
                     "; %s" % before["error"] if "error" in before else ""), good))
    if not good:
        return said
    met = {m.get("name"): m for m in ((by.get("renames") or [{}])[0].get("met") or ()) if isinstance(m, dict)}
    for name, _code, key in RENAMES:
        m = met.get(name) or {}
        said.append(("while the place is held as the feed holds it, %s by a child: %s" % (
            name, "refused, as C-1 asks" if key == "place" else "what it met (a reading)"),
            "exit %s: %s" % (m.get("exit"), m.get("words") or "nothing said"),
            bool(m) and (m.get("exit") not in (0, None) if key == "place" else True)))
    put = (by.get("set") or [{}])[0]
    place, child = put.get("place"), put.get("child")
    said.append(("the place set by the feed's first round: watched, the audit's success on, its own entries those of"
                 " before and the watch's one, its owner and access list as before", "places %s; setting %s; %s;"
                 " holes %s; said %s; file %s" % (put.get("places"), put.get("policy"), _lists_said(place),
                                                  put.get("holes"), put.get("said"), put.get("file")),
                 put.get("places") == [{"label": LABEL, "state": "watched", "why": None}]
                 and isinstance(put.get("policy"), int) and bool(put["policy"] & 1)
                 and _same_but(before.get("place"), place, own=(before["place"].get("own") or []) + [ACE_HEX])))
    said.append(("a child (a file made before, in the folder inside) holds the watch's entry from above: a list set"
                 " through a held handle reaches what is inside (C-1); its own entries, owner and access list as"
                 " before", _lists_said(child), _same_but(before.get("child"), child, above=lambda now: (
                     watch_inherited(now.get("above"))))))
    acts = by.get("act") or []
    for i, (name, _code, _what, word) in enumerate(ACTS):
        act = acts[i] if i < len(acts) and acts[i].get("name") == name else {}
        told = "; ".join("[%s] %s (%s, %s, %s)" % (m.get("label"), m.get("done"), m.get("path"), m.get("kind"),
                                                    m.get("image")) for m in act.get("lines") or ()) or "NOT told"
        said.append(("%s, by a child of the bundle's Python: the watch's lines of it, with the label and %r, within"
                     " %d s" % (name, word, ACT_BOUND), "pid %s, exit %s: %s" % (act.get("pid"), act.get("code"), told),
                     act_told(act, word)))
    for name, _code, _what, word in READINGS:   # I-9 (P4.4b): said as read, never held
        act = next((a for a in acts[len(ACTS):] if a.get("name") == name), {})
        told = "; ".join("[%s] %s (%s, %s, %s)" % (m.get("label"), m.get("done"), m.get("path"), m.get("kind"),
                                                    m.get("image")) for m in act.get("lines") or ()) or "NOT told"
        said.append(("%s, by a child of the bundle's Python: whether the feed says it %s - a reading, said and NOT "
                     "held (I-9)" % (name, word), "pid %s, exit %s: %s; %s" % (
                         act.get("pid"), act.get("code"), told, "it says %s" % word if act_told(act, word) else
                         "it does NOT say %s" % word), True))
    for when, where in WHEN_UNHELD:   # F-2 (P4.2d)
        step = next((u for u in by.get("unheld") or () if u.get("when") == when), {})
        met = {m.get("name"): m for m in step.get("met") or () if isinstance(m, dict)}
        for name, _code, renames in UNHELD:
            m = met.get(name) or {}
            said.append(("%s, %s, by a child: NOT refused - the watch holds a place so at a setting or a taking back"
                         " alone (F-2)%s" % (name, where, ", and put back by the rig" if renames else ""),
                         "exit %s: %s%s" % (m.get("exit"), m.get("words") or "nothing said",
                                           "; put back: %s" % m.get("back") if renames else ""),
                         bool(m) and m.get("exit") == 0 and (m.get("back") is True or not renames)))
        states = step.get("states") or []
        told = "; ".join("[%s] %s (%s, %s, %s)" % (m.get("label"), m.get("done"), m.get("path"), m.get("kind"),
                                                    m.get("pid")) for m in step.get("lines") or ()) or "none told"
        said.append(("what the watch then says of the place, %s: found again by its identity, or NOT protected and"
                     " marked again (A-3) - read as the watch says it - and the children's reaches it told" % where,
                     "%s; reaches: %s; holes %s" % (" then ".join("%s%s" % (st[0], " (%s)" % st[1] if st[1] else "")
                                                                 for st in states) or "nothing said", told,
                                                    step.get("holes")),
                     bool(met) and bool(states) and states[-1][0] == "watched"))
    closed = (by.get("closed") or [{}])[0]
    said.append(("the feed closed (in a finally): its entry removed, the audit's setting as before, the place's and the"
                 " child's owner, access list and audit list as before, its own state empty, no hole",
                 "setting %s; the place: %s; the child: %s; state %s; said %s; holes %s%s" % (
                     closed.get("policy"), _lists_said(closed.get("place")), _lists_said(closed.get("child")),
                     closed.get("state"), closed.get("said"), closed.get("holes"),
                     "; %s" % closed["error"] if "error" in closed else ""),
                 closed.get("policy") == before["policy"] and _same_but(before["place"], closed.get("place"))
                 and (closed.get("place") or {}).get("had") == before["place"].get("had")
                 and _same_but(before.get("child"), closed.get("child"))
                 and (closed.get("child") or {}).get("had") == before["child"].get("had")   # F-3: a list at all
                 and closed.get("state") == {"v": 4, "audit": None, "audits_left": [], "entries": []}
                 and closed.get("holes") == []))
    return said


def auditpol_read(run, system, cwd):
    """(exit, the CSV's last line) of the system's own auditpol for the subcategory, by its GUID: a reading alone."""
    code, out, _err = run([os.path.join(system, "auditpol.exe"), "/get", "/subcategory:" + FILE_SYSTEM, "/r"], cwd, 60)
    lines = [line.strip() for line in (out or "").splitlines() if line.strip()]
    return code, lines[-1] if lines else ""


def fifth_part(top, place, say, run):
    """ADR-0014 on Windows (P4.2, P4.2b): the engine's own feed of the protected places, through the bundle's own
    Python, on the real system - the audit turned on and an entry set on a folder of the rig's own through a held
    handle, a rename tried while it is held, children's reaches told with the label in it and in a folder inside, and
    everything put back as it was, read by auditpol and by the engine's own calls; the feed ended whatever fails, and
    what was left said."""
    system = os.path.join(os.environ.get("SystemRoot", ""), "System32")
    python = os.path.join(top, "python", "python.exe")
    app = os.path.join(top, "app")
    folder = os.path.realpath(os.path.join(place, "above", "protected"))   # its long name
    home = os.path.join(place, "protected-home")
    os.makedirs(os.path.join(folder, "inside"))
    os.makedirs(home)
    for name in ("before.txt", os.path.join("inside", "inside.txt")):
        with open(os.path.join(folder, name), "wb") as handle:
            handle.write(b"made before the entry\r\n")
    before = auditpol_read(run, system, top)
    say("the audit policy's subcategory File System before, read by the system's auditpol (its GUID)",
        "exit %d: %s" % before, before[0] == 0)
    done = run([python, "-I", "-c", PROTECTED_PROGRAM, app, home, folder, json.dumps([list(act) for act in ACTS
                                                                                       + READINGS]),
                str(ACT_BOUND), json.dumps([list(r) for r in RENAMES]), json.dumps([list(u) for u in UNHELD])], top,
               FIFTH_BOUND)
    steps = program_steps(done[1])
    for what, words_, good in fifth_read(steps):
        say(what, words_, good)
    say("the program of the engine's feed ended", "exit %d %s" % (done[0], done[2].strip()[-600:]), done[0] == 0)
    if not [step for step in steps if step["step"] == "closed"]:   # C-8 (F-13): ended whatever failed, and said
        code, out, err = run([python, "-I", "-c", CLEANUP_PROGRAM, app, home], top, 240)
        say("the feed ended by a second program, from the state the first left: what was left", "exit %d: %s %s" % (
            code, out.strip()[-1500:], err.strip()[-300:]), False)
    after = auditpol_read(run, system, top)
    say("the audit policy's subcategory File System after, read by the system's auditpol: as it was before",
        "exit %d: %s" % after, after[0] == 0 and after == before)


def run_bounded(args, cwd, bound, taskkill):
    """G-7: (exit, out, err, None) of a command waited for at most bound seconds; past it its whole tree of processes
    is ended by taskkill /T /F and the fourth part says so."""
    process = subprocess.Popen(args, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    try:
        out, err = process.communicate(timeout=bound)
        return process.returncode, out, err, None
    except subprocess.TimeoutExpired:
        killed = subprocess.run([taskkill, "/PID", str(process.pid), "/T", "/F"], capture_output=True, text=True,
                                timeout=60)
        try:
            out, err = process.communicate(timeout=30)
        except subprocess.TimeoutExpired:
            process.kill()
            out, err = process.communicate(timeout=30)
        return -1, out or "", err or "", "its tree of processes ended by taskkill /T /F (exit %d)" % killed.returncode


def console_ended(console, wait=30):
    """G-7: the console's child ended - by its stop, or, where that was not seen, killed - in words."""
    if console.poll() is not None:
        return "had ended before its stop: %s" % console.returncode
    console.terminate()
    try:
        console.wait(wait)
        return "ended by its stop: %s" % console.returncode
    except subprocess.TimeoutExpired:
        console.kill()
        console.wait(wait)
        return "NOT ended by its stop within %d s: killed, %s" % (wait, console.returncode)


def folders_left(programs, listing=os.listdir):
    """G-7: the folders of the script's name under the folder for programs, read from the disk; None where not read."""
    try:
        return sorted(name for name in listing(programs) if name.lower().startswith("raqib2-add-machine-"))
    except OSError:
        return None


def name_not_held_args(cert, out, port):
    """G-5: the script's own curl arguments, by the certificate, for a name the certificate does not hold."""
    return ["--disable", "--silent", "--show-error", "--fail", "--proto", "=https", "--max-redirs", "0", "--tlsv1.2",
            "--cacert", cert, "--output", out, "https://127.0.0.1:%d/" % port]


if __name__ == "__main__":
    sys.exit(main())
