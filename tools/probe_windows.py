"""ADR-0010 decision 6, before it is built: what GitHub's Windows machine's own tools do with a console's
certificate that no authority signed, a bundle's digest, and a zip. A measuring branch's file, never merged. It
reads; what it makes is in a temporary folder of its own and a server on this machine's own loopback, both ended at
the end. It prints no name of the machine or of its user."""
import hashlib
import http.server
import os
import re
import shutil
import socket
import ssl
import subprocess
import sys
import tempfile
import threading
import time
import zipfile

NAMES = sorted({n for n in (socket.gethostname(), os.environ.get("COMPUTERNAME", ""), os.environ.get("USERNAME", ""))
                if len(n) > 2}, key=len, reverse=True)


def mask(text):
    text = str(text)
    text = re.sub(r"[A-Za-z]:\\Users\\[^\\\"' ;]+", r"<a user's folder>", text)
    for name in NAMES:
        text = re.sub(re.escape(name), "<a name>", text, flags=re.IGNORECASE)
    return re.sub(r"S-1-5-21-\d+-\d+-\d+-(\d+)", r"S-1-5-21-<a machine>-\1", text)


def say(what, value=""):
    print(mask("%s | %s" % (what, value)), flush=True)


def run(args, **more):
    began = time.time()
    try:
        done = subprocess.run(args, capture_output=True, text=True, timeout=120, **more)
        return done.returncode, done.stdout, done.stderr, time.time() - began
    except Exception as fault:   # noqa: BLE001 - a probe says every fault
        return None, "", "%s: %s" % (type(fault).__name__, fault), time.time() - began


def main():
    if os.name != "nt":
        print("this probe reads Windows")
        return 1
    system = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32")
    curl, tar, certutil = (os.path.join(system, name) for name in ("curl.exe", "tar.exe", "certutil.exe"))
    for tool in (curl, tar, certutil):
        say("the system's own tool there", "%s: %s" % (os.path.basename(tool), os.path.isfile(tool)))
    code, out, err, _ = run([curl, "--version"])
    say("curl --version", " ; ".join(out.strip().split("\n"))[:400])
    openssl = None
    for place in (r"C:\Program Files\Git\usr\bin\openssl.exe", r"C:\Program Files\Git\mingw64\bin\openssl.exe"):
        if os.path.isfile(place):
            openssl = place
            break
    say("an openssl to make the test's certificate (Git's own)", openssl or "none found")
    work = tempfile.mkdtemp(prefix="raqib2-probe2-")
    server = None
    try:
        if openssl is None:
            return 0
        key, cert = os.path.join(work, "key.pem"), os.path.join(work, "cert.pem")
        code, out, err, _ = run([openssl, "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "2", "-keyout", key,
                                 "-out", cert, "-subj", "/CN=console.example", "-addext",
                                 "subjectAltName=DNS:localhost,DNS:console.example,IP:127.0.0.1"],
                                env=dict(os.environ, MSYS_NO_PATHCONV="1", MSYS2_ARG_CONV_EXCL="*"))
        say("a certificate of the test's own, signed by no authority", "exit %s %s" % (code, err.strip()[-200:] if code else ""))
        if code != 0:
            return 0
        served = os.path.join(work, "served")
        os.makedirs(served)
        with zipfile.ZipFile(os.path.join(served, "bundle.zip"), "w") as archive:
            archive.writestr("top/python/a.txt", "a\n")
            archive.writestr("top/app/b.txt", "b\n")
        digest = hashlib.sha256(open(os.path.join(served, "bundle.zip"), "rb").read()).hexdigest()

        class Quiet(http.server.SimpleHTTPRequestHandler):
            def log_message(self, *args):
                pass
        httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), lambda *a, **k: Quiet(*a, directory=served, **k))
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        context.load_cert_chain(cert, key)
        httpd.socket = context.wrap_socket(httpd.socket, server_side=True)
        port = httpd.server_address[1]
        server = threading.Thread(target=httpd.serve_forever, daemon=True)
        server.start()
        got = os.path.join(work, "got.zip")
        for label, args in (
                ("curl, no certificate named: the system's store alone", [curl, "--silent", "--show-error", "--fail",
                 "--output", got, "https://localhost:%d/bundle.zip" % port]),
                ("curl --cacert the test's certificate", [curl, "--silent", "--show-error", "--fail", "--cacert", cert,
                 "--output", got, "https://localhost:%d/bundle.zip" % port]),
                ("curl --cacert, the name not in the certificate (the loopback's other name)", [
                    curl, "--silent", "--show-error", "--fail", "--cacert", cert, "--output", got,
                    "https://127.0.0.2:%d/bundle.zip" % port]),
                ("curl --cacert --ssl-no-revoke", [curl, "--silent", "--show-error", "--fail", "--cacert", cert,
                 "--ssl-no-revoke", "--output", got, "https://localhost:%d/bundle.zip" % port]),
                ("curl --cacert --proto =https --max-redirs 0 --tlsv1.2", [
                    curl, "--silent", "--show-error", "--fail", "--cacert", cert, "--proto", "=https", "--max-redirs",
                    "0", "--tlsv1.2", "--output", got, "https://localhost:%d/bundle.zip" % port])):
            if os.path.exists(got):
                os.remove(got)
            code, out, err, took = run(args)
            same = os.path.isfile(got) and hashlib.sha256(open(got, "rb").read()).hexdigest() == digest
            say(label, "exit %s in %.2fs; the file fetched whole: %s; its error stream: %s" % (
                code, took, same, err.strip()[-300:] or "nothing"))
        whole = os.path.join(served, "bundle.zip")
        code, out, err, _ = run([certutil, "-hashfile", whole, "SHA256"])
        lines = [line.strip() for line in out.strip().split("\n")]
        say("certutil -hashfile FILE SHA256", "exit %s; %d lines; the second is the digest: %s; the lines' shapes: %s" % (
            code, len(lines), len(lines) > 1 and lines[1].replace(" ", "").lower() == digest,
            " ; ".join(re.sub(r"[0-9a-f]{64}", "<the digest>", line.lower()) for line in lines)[:300]))
        code, out, err, took = run(["powershell", "-NoProfile", "-Command",
                                    "(Get-FileHash -Algorithm SHA256 -LiteralPath '%s').Hash" % whole])
        say("PowerShell Get-FileHash", "exit %s in %.2fs; the digest: %s" % (code, took, out.strip().lower() == digest))
        out_dir = os.path.join(work, "unpacked")
        os.makedirs(out_dir)
        code, out, err, took = run([tar, "-xf", whole, "-C", out_dir])
        found = sorted(os.path.relpath(os.path.join(base, name), out_dir).replace("\\", "/")
                       for base, _dirs, names in os.walk(out_dir) for name in names)
        say("tar -xf a zip -C a folder", "exit %s in %.2fs; %s; %s" % (code, took, found, err.strip()[-200:] or "nothing said"))
        code, out, err, took = run(["powershell", "-NoProfile", "-Command", "$PSVersionTable.PSVersion.ToString()"])
        say("PowerShell's version", "exit %s in %.2fs: %s" % (code, took, out.strip()))
        code, out, err, took = run(["cmd", "/c", "ver"])
        say("ver", out.strip())
    finally:
        shutil.rmtree(work, ignore_errors=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
