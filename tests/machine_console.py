"""A stand-in for the system's python3 under a root of a test (ADR-0007 decision 4, A-6): it runs the fetch it is
given - the script's, or the one command's - with this tree's console in the same process, over a socket pair: no
port is opened. The console is the app over the test's own store, serving the certificate and key the test made;
each request reaches the app whole, by the starlette test client. Every connection opened is counted (A-6: a test
fails where a second is opened).

    python -I machine_console.py CONFIG LOG -I -c CODE ARGS...

CONFIG is a JSON file: {tree, url, cert, key, bundles, refuse}; refuse: the console is not reached. It writes to LOG
the arguments it was given (all but the code), each connection, and the paths the console was asked.

waits (ADR-0030 A-2), where CONFIG names it: [how many, the answer's body] - so many askings, counted in LOG over
every run, are answered 429 with that body before the console itself is asked; and no sleep is slept: each is
written to LOG."""

import json
import os
import socket
import ssl
import sys
import threading
import time

config_path, log = sys.argv[1:3]
given = sys.argv[3:]
with open(config_path, encoding="utf-8") as handle:
    config = json.load(handle)
sys.path[:0] = [config["tree"], os.path.join(config["tree"], "engine")]


def note(text):
    with open(log, "a", encoding="utf-8") as handle:
        handle.write(text + "\n")


note("argv %s" % " ".join(given[:2] + given[3:]))
if given[:2] != ["-I", "-c"]:
    sys.exit(9)

from starlette.testclient import TestClient  # noqa: E402

from raqib2.server import store, web  # noqa: E402

served = []
s = store.open(config["url"])
console = TestClient(web.app(s, cert=config["cert"], listen=("0.0.0.0", 8443), bundles=config["bundles"]),
                     base_url="https://console.example:8443")


class Pair(socket.socket):
    """One end of the socket pair, which takes the TCP options http.client sets and has no use for."""

    def setsockopt(self, *args):
        return None


def serve(end):
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain(config["cert"], config["key"])
    try:
        tls = context.wrap_socket(end, server_side=True)
        data = b""
        while b"\r\n\r\n" not in data:
            part = tls.recv(65536)
            if not part:
                return
            data += part
    except (ssl.SSLError, OSError):
        return
    head = data.split(b"\r\n\r\n")[0].decode("latin-1").split("\r\n")
    method, path, _version = head[0].split(" ")
    headers = dict(line.split(": ", 1) for line in head[1:] if ": " in line)
    served.append(path)
    how_many, body = config.get("waits") or (0, "")
    with open(log, encoding="utf-8") as handle:
        waited = handle.read().splitlines().count("waited")
    if waited < how_many:
        note("waited")
        status, content = 429, body.encode("ascii")
    else:
        got = console.request(method, path, headers={k: v for k, v in headers.items() if k.lower() == "authorization"})
        status, content = got.status_code, got.content
    tls.sendall(b"HTTP/1.1 %d X\r\nContent-Length: %d\r\nConnection: close\r\n\r\n" % (status, len(content)) + content)
    tls.close()


def create_connection(address, *args, **kwargs):
    note("connection %s %s" % address[:2])
    if config.get("refuse"):
        raise ConnectionRefusedError("the console of the test is not reached")
    mine, theirs = socket.socketpair()
    threading.Thread(target=serve, args=(theirs,), daemon=True).start()
    return Pair(fileno=mine.detach())


socket.create_connection = create_connection
if config.get("waits"):
    time.sleep = lambda seconds: note("slept %d" % seconds)
sys.argv = ["-c"] + given[3:]
try:
    exec(compile(given[2], "<the fetch>", "exec"), {"__name__": "__main__"})
finally:
    note("served %s" % ",".join(served))
