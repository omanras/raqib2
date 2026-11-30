"""A stand-in for the system's python3 under a root of a test (ADR-0007 decision 4): it runs the script's fetch with
this tree's console in the same process, over a socket pair - no port is opened. The console is the app over the
test's own store, serving the certificate and key the test made; each request the fetch sends reaches the app
whole, by the starlette test client.

    python -I machine_console.py TREE STORE_URL CERT KEY BUNDLES LOG -I -c CODE ARGS...

It writes to LOG the arguments it was given (all but the code) and the paths the console was asked."""

import os
import socket
import ssl
import sys
import threading

tree, store_url, cert, key, bundles, log = sys.argv[1:7]
given = sys.argv[7:]
sys.path[:0] = [tree, os.path.join(tree, "engine")]
with open(log, "a", encoding="utf-8") as handle:
    handle.write("argv %s\n" % " ".join(given[:2] + given[3:]))
if given[:2] != ["-I", "-c"]:
    sys.exit(9)

from starlette.testclient import TestClient  # noqa: E402

from raqib2.server import store, web  # noqa: E402

served = []
s = store.open(store_url)
console = TestClient(web.app(s, cert=cert, listen=("0.0.0.0", 8443), bundles=bundles),
                     base_url="https://console.example:8443")


class Pair(socket.socket):
    """One end of the socket pair, which takes the TCP options http.client sets and has no use for."""

    def setsockopt(self, *args):
        return None


def serve(end):
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain(cert, key)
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
    got = console.request(method, path, headers={k: v for k, v in headers.items() if k.lower() == "authorization"})
    tls.sendall(b"HTTP/1.1 %d X\r\nContent-Length: %d\r\nConnection: close\r\n\r\n" % (got.status_code,
                                                                                    len(got.content)) + got.content)
    tls.close()


def create_connection(address, *args, **kwargs):
    mine, theirs = socket.socketpair()
    threading.Thread(target=serve, args=(theirs,), daemon=True).start()
    return Pair(fileno=mine.detach())


socket.create_connection = create_connection
sys.argv = ["-c"] + given[3:]
try:
    exec(compile(given[2], "<the script's fetch>", "exec"), {"__name__": "__main__"})
finally:
    with open(log, "a", encoding="utf-8") as handle:
        handle.write("served %s\n" % ",".join(served))
