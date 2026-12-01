"""ADR-0010 decision 8: what GitHub's Windows machine gives, read and printed. A measuring branch's file, never
merged. It reads; the only things it makes are in a temporary folder of its own, removed at the end. It prints no
name of the machine or of its user: those are masked, and a user's SID is printed with its machine's part masked."""
import ctypes
import hashlib
import json
import os
import platform
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
import zipfile

NAMES = sorted({n for n in (socket.gethostname(), os.environ.get("COMPUTERNAME", ""), os.environ.get("USERNAME", ""))
                if len(n) > 2}, key=len, reverse=True)


def mask(text):
    text = str(text)
    for name in NAMES:
        text = re.sub(re.escape(name), "<a name>", text, flags=re.IGNORECASE)
    text = re.sub(r"S-1-5-21-\d+-\d+-\d+-(\d+)", r"S-1-5-21-<a machine>-\1", text)
    text = re.sub(r"\b([0-9A-Fa-f]{2}[-:]){5}[0-9A-Fa-f]{2}\b", "<a hardware address>", text)
    return text


def say(part, what, value=""):
    print(mask("%s | %s | %s" % (part, what, value)), flush=True)


def run(args, **more):
    began = time.time()
    try:
        done = subprocess.run(args, capture_output=True, text=True, timeout=120, **more)
        return done.returncode, done.stdout, done.stderr, time.time() - began
    except Exception as fault:   # noqa: BLE001 - a probe says every fault
        return None, "", "%s: %s" % (type(fault).__name__, fault), time.time() - began


def part_a(work):
    """The package for embedding, as it comes: does it run a folder with a __main__ and find the code beside it?"""
    found = None
    for minor in (13,):
        for patch in range(30, -1, -1):
            version = "3.%d.%d" % (minor, patch)
            url = "https://www.python.org/ftp/python/%s/python-%s-embed-amd64.zip" % (version, version)
            try:
                with urllib.request.urlopen(urllib.request.Request(url, method="HEAD"), timeout=30) as answer:
                    if answer.status == 200:
                        found = (version, url)
                        break
            except (urllib.error.URLError, OSError):
                continue
        if found:
            break
    if not found:
        say("A", "the package for embedding", "NOT FOUND at python.org for 3.13")
        return
    version, url = found
    path = os.path.join(work, "embed.zip")
    with urllib.request.urlopen(url, timeout=120) as answer, open(path, "wb") as out:
        shutil.copyfileobj(answer, out)
    data = open(path, "rb").read()
    say("A", "the package", "%s, %d bytes, sha256 %s" % (url, len(data), hashlib.sha256(data).hexdigest()))
    home = os.path.join(work, "py")
    with zipfile.ZipFile(path) as archive:
        archive.extractall(home)
    names = sorted(os.listdir(home))
    say("A", "its files (%d)" % len(names), ", ".join(names))
    for name in names:
        if name.endswith("._pth"):
            say("A", "%s as it comes" % name, repr(open(os.path.join(home, name), encoding="utf-8").read()))
    app = os.path.join(work, "app")
    os.makedirs(os.path.join(app, "beside"))
    with open(os.path.join(app, "beside", "__init__.py"), "w", encoding="utf-8") as out:
        out.write("VALUE = 'the code beside it was found'\n")
    with open(os.path.join(app, "__main__.py"), "w", encoding="utf-8") as out:
        out.write('''import json, os, subprocess, sys
said = {"version": sys.version, "argv": sys.argv[1:], "executable": sys.executable, "path": sys.path,
        "flags": {name: getattr(sys.flags, name) for name in ("isolated", "ignore_environment", "no_user_site",
                                                             "safe_path", "no_site", "dont_write_bytecode")},
        "prefix": sys.prefix, "cwd": os.getcwd()}
try:
    import beside
    said["beside"] = beside.VALUE
except Exception as fault:
    said["beside"] = "NOT FOUND: %r" % (fault,)
for name in ("ctypes", "ctypes.wintypes", "ssl", "socket", "hashlib", "json", "urllib.request", "http.client",
             "subprocess", "threading", "sqlite3", "zipfile", "logging", "winreg", "msvcrt", "_overlapped", "asyncio",
             "venv", "ensurepip", "pip"):
    try:
        __import__(name)
        said["import " + name] = "ok"
    except Exception as fault:
        said["import " + name] = "NO: %r" % (fault,)
try:
    import ssl
    context = ssl.create_default_context()
    said["ssl"] = {"library": ssl.OPENSSL_VERSION, "the system's store": context.cert_store_stats(),
                   "minimum": str(context.minimum_version)}
except Exception as fault:
    said["ssl"] = "NO: %r" % (fault,)
if sys.argv[1:2] == ["parent"]:
    child = subprocess.run([sys.executable, os.path.dirname(os.path.abspath(__file__)), "child"],
                           capture_output=True, text=True, timeout=60)
    said["a child run by sys.executable"] = {"code": child.returncode, "said argv": json.loads(child.stdout)["argv"]
                                              if child.returncode == 0 else child.stderr[-300:]}
print(json.dumps(said))
''')
    exe = os.path.join(home, "python.exe")
    env = dict(os.environ, PYTHONPATH=os.path.join(work, "a-path-named-in-the-environment"),
               PYTHONHOME=os.path.join(work, "a-home-named-in-the-environment"))
    for label, args, given in (("the folder, the environment naming another path and home", [exe, app, "parent"], env),
                               ("the folder with -I", [exe, "-I", app, "one"], env)):
        code, out, err, took = run(args, env=given, cwd=work)
        say("A", "run: %s" % label, "exit %s in %.2fs" % (code, took))
        if code == 0:
            for key, value in json.loads(out).items():
                say("A", "  " + key, json.dumps(value))
        else:
            say("A", "  its error stream", err[-800:])
    code, out, err, took = run(["powershell", "-NoProfile", "-Command",
                                "(Get-AuthenticodeSignature -LiteralPath '%s').Status; "
                                "(Get-AuthenticodeSignature -LiteralPath '%s').SignerCertificate.Subject" % (exe, exe)])
    say("A", "python.exe's signature, as the system reads it", "exit %s: %s %s" % (code, out.strip().replace("\n", " ; "),
                                                                                err.strip()[-200:]))


def sddl_of(path):
    """(the security descriptor as text, or None; the fault) - owner, group and list, by the system's own calls."""
    advapi = ctypes.WinDLL("advapi32", use_last_error=True)
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    descriptor, text = ctypes.c_void_p(), ctypes.c_wchar_p()
    advapi.GetNamedSecurityInfoW.argtypes = [ctypes.c_wchar_p, ctypes.c_int, ctypes.c_ulong, ctypes.c_void_p,
                                             ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
                                             ctypes.POINTER(ctypes.c_void_p)]
    advapi.GetNamedSecurityInfoW.restype = ctypes.c_ulong
    code = advapi.GetNamedSecurityInfoW(path, 1, 1 | 2 | 4, None, None, None, None, ctypes.byref(descriptor))
    if code != 0:
        return None, "GetNamedSecurityInfoW answered %d" % code
    advapi.ConvertSecurityDescriptorToStringSecurityDescriptorW.argtypes = [
        ctypes.c_void_p, ctypes.c_ulong, ctypes.c_ulong, ctypes.POINTER(ctypes.c_wchar_p), ctypes.c_void_p]
    advapi.ConvertSecurityDescriptorToStringSecurityDescriptorW.restype = ctypes.c_int
    kernel.LocalFree.argtypes = [ctypes.c_void_p]
    try:
        if not advapi.ConvertSecurityDescriptorToStringSecurityDescriptorW(descriptor, 1, 1 | 2 | 4,
                                                                           ctypes.byref(text), None):
            return None, "the conversion answered error %d" % ctypes.get_last_error()
        return text.value, None
    finally:
        kernel.LocalFree(descriptor)


def part_b(work):
    """A folder's owner and list read by the system's calls; a list set by icacls and read again."""
    say("B", "this process is an administrator", bool(ctypes.windll.shell32.IsUserAnAdmin()))
    place = os.path.join(work, "place")
    os.makedirs(place)
    inside = os.path.join(place, "a-file")
    open(inside, "w").close()
    say("B", "a new folder, as made", sddl_of(place))
    say("B", "a file in it, as made", sddl_of(inside))
    code, out, err, took = run(["icacls", place, "/inheritance:r", "/grant:r", "*S-1-5-18:(OI)(CI)F",
                                "*S-1-5-32-544:(OI)(CI)F"])
    say("B", "icacls: inheritance cut, the system and administrators alone", "exit %s in %.2fs: %s %s" % (
        code, took, " ; ".join(out.split("\n"))[:300], err.strip()[:200]))
    code, out, err, took = run(["icacls", place, "/setowner", "*S-1-5-32-544", "/T"])
    say("B", "icacls: the owner set to administrators", "exit %s: %s %s" % (code, " ; ".join(out.split("\n"))[:300],
                                                                            err.strip()[:200]))
    say("B", "the folder after", sddl_of(place))
    say("B", "the file made before, after", sddl_of(inside))
    later = os.path.join(place, "a-later-file")
    open(later, "w").close()
    say("B", "a file made after", sddl_of(later))
    for name in ("ProgramData", "ProgramFiles", "SystemRoot"):
        say("B", "the folder the environment names %s" % name, sddl_of(os.environ.get(name, "")))
    say("B", "a path that is not there", sddl_of(os.path.join(work, "not-there")))


def part_c():
    """The machine's identity: the system, and its interfaces as the system's own tools say them."""
    say("C", "platform", "%s | %s | %s | %s" % (platform.system(), platform.version(), platform.win32_ver(),
                                                platform.win32_edition()))
    say("C", "machine", platform.machine())
    for label, command in (
            ("Get-NetAdapter", "Get-NetAdapter -IncludeHidden | Select-Object Name,InterfaceDescription,Status,"
                               "MacAddress,ifIndex,Virtual,HardwareInterface,MediaType | ConvertTo-Json -Compress"),
            ("Get-NetIPAddress", "Get-NetIPAddress | Select-Object InterfaceIndex,InterfaceAlias,AddressFamily,"
                                 "PrefixLength,PrefixOrigin,SuffixOrigin,AddressState | ConvertTo-Json -Compress")):
        code, out, err, took = run(["powershell", "-NoProfile", "-Command", command])
        say("C", label, "exit %s in %.2fs, %d bytes" % (code, took, len(out)))
        say("C", "  what it printed", out.strip()[:2500] or err.strip()[-300:])
    code, out, err, took = run(["getmac", "/fo", "csv", "/nh", "/v"])
    say("C", "getmac /v", "exit %s in %.2fs: %s" % (code, took, " ; ".join(out.strip().split("\n"))[:800]))
    import uuid
    node = uuid.getnode()
    say("C", "uuid.getnode()", "a number of %d bits; its multicast bit %s" % (node.bit_length(), bool(node >> 40 & 1)))


def main():
    if os.name != "nt":
        print("this probe reads Windows; this system is %s" % os.name)
        return 1
    say("-", "the probe's own Python", sys.version)
    work = tempfile.mkdtemp(prefix="raqib2-probe-")
    try:
        for part in (lambda: part_a(work), lambda: part_b(work), part_c):
            try:
                part()
            except Exception as fault:   # noqa: BLE001 - a probe says every fault and goes on
                say("!", "a part ended by a fault", "%s: %s" % (type(fault).__name__, fault))
    finally:
        shutil.rmtree(work, ignore_errors=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
