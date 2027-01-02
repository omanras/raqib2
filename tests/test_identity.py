"""ADR-0007: a machine's identity on the console (decisions 1 to 3), and installing an endpoint from the console's
page (decisions 4 and 5) - the parts that run on any system, in process, with no port. The script itself, run whole
by sh against a console in process, is in test_install_linux.py (Linux alone)."""

import hashlib
import html
import ipaddress
import json
import re
import secrets
import socket
import ssl
import subprocess
import tarfile
import threading

import pytest
from starlette.testclient import TestClient

import server_fixtures as fx
from raqib2 import agent, bundle
from raqib2.server import api, machine, store, web, words
from test_server_web import (PASSWORD, START, add_account, alpha, client, clock, fast_digests, first_run,  # noqa: F401
                             form_of, made, sign_in, url)

SELF = """-----BEGIN CERTIFICATE-----
MIIBqDCCAU2gAwIBAgIUPOFT3XXUVKd4biGMxH3InyPLrhIwCgYIKoZIzj0EAwIw
GjEYMBYGA1UEAwwPY29uc29sZS5leGFtcGxlMCAXDTI2MTEzMDE5MjUzNloYDzIx
MjYxMTA2MTkyNTM2WjAaMRgwFgYDVQQDDA9jb25zb2xlLmV4YW1wbGUwWTATBgcq
hkjOPQIBBggqhkjOPQMBBwNCAAQiMxKo21gzlGPpwNmEpsb4PdA/zk7ZRGJmd6KD
69I/ENQUZeFbubg2jipKqltbXyJ1IkpGdjxYhOUDisRQZFVlo28wbTAdBgNVHQ4E
FgQUM0ab69awYX77jTHq8shqLeRPN/8wHwYDVR0jBBgwFoAUM0ab69awYX77jTHq
8shqLeRPN/8wDwYDVR0TAQH/BAUwAwEB/zAaBgNVHREEEzARgg9jb25zb2xlLmV4
YW1wbGUwCgYIKoZIzj0EAwIDSQAwRgIhAMWiLcZBcLUYdODzLUVYeo09AmufX9NL
MlhVtuFEaR1MAiEAomZKyk0MfKlxwsD7868ecKscEvncleErUodcGJdau4g=
-----END CERTIFICATE-----
"""
SELF_FINGERPRINT = ("3F:71:64:87:76:89:A2:1A:AC:25:68:E0:00:B8:0E:E9:29:A0:06:A0:57:BC:E0:13:D9:B6:A6:C9:89:2D:34:"
                    "4A")   # as openssl x509 -fingerprint -sha256 said it of this certificate
LEAF = """-----BEGIN CERTIFICATE-----
MIIBMzCB2QIUI7s7u1xPZZSyOTeAfrf788V/5T0wCgYIKoZIzj0EAwIwHDEaMBgG
A1UEAwwRYXV0aG9yaXR5LmV4YW1wbGUwIBcNMjYxMTMwMTkyNTM2WhgPMjEyNjEx
MDYxOTI1MzZaMBoxGDAWBgNVBAMMD2NvbnNvbGUuZXhhbXBsZTBZMBMGByqGSM49
AgEGCCqGSM49AwEHA0IABEs2fqvyrWuvcGASj8b4EE7PTsHOkqNlEe4pENoGSTk9
ZYLk6g3SZSVf9QjjiQdkwCI6Sya5a9xnPtPITH6cnzgwCgYIKoZIzj0EAwIDSQAw
RgIhAKMaasnFlI0/ENpKWaqA+9lYhF3O/ObkP2fCHkf0zeocAiEA34s6/8mPdXH5
ZyuW1+iy/omFh1ViyREjH0UuAevJ1EI=
-----END CERTIFICATE-----
"""   # console.example, issued by authority.example: not self-issued
CONSOLE = "https://console.example:8443"
BUNDLE_BYTES = b"a made-up endpoint's bundle"
IDENTITY_KINDS = (store.OTHER_MACHINE, store.IDENTITY_CHANGED)


def tlv(tag, body):
    """One DER element, built here: a certificate's parts are made from them at run time."""
    if len(body) < 128:
        return bytes([tag, len(body)]) + body
    size = len(body).to_bytes((len(body).bit_length() + 7) // 8, "big")
    return bytes([tag, 0x80 | len(size)]) + size + body


def made_certificate(names=(), ips=(), issuer="console.example"):
    """A certificate's shape, its subjectAltName holding the names and addresses given; issued by itself unless an
    issuer is named. Not signed: the console reads it, and serves none of it here."""
    def name(text):
        return tlv(0x30, tlv(0x31, tlv(0x30, tlv(0x06, b"\x55\x04\x03") + tlv(0x0C, text.encode("ascii")))))
    general = b"".join(tlv(0x82, n.encode("latin-1")) for n in names) + b"".join(
        tlv(0x87, ipaddress.ip_address(i).packed) for i in ips)
    alg = tlv(0x30, tlv(0x06, b"\x2a\x86\x48\xce\x3d\x04\x03\x02"))
    san = tlv(0x30, tlv(0x06, machine.SAN) + tlv(0x04, tlv(0x30, general)))
    tbs = tlv(0x30, tlv(0xA0, tlv(0x02, b"\x02")) + tlv(0x02, b"\x01") + alg + name(issuer)
              + tlv(0x30, tlv(0x17, b"260101000000Z") + tlv(0x17, b"360101000000Z")) + name("console.example")
              + tlv(0x30, tlv(0x30, tlv(0x06, b"\x2a\x86\x48\xce\x3d\x02\x01")) + tlv(0x03, b"\x00\x04"))
              + tlv(0xA3, tlv(0x30, san)))
    return ssl.DER_cert_to_PEM_cert(tlv(0x30, tbs + alg + tlv(0x03, b"\x00")))


OFFERED = ["console.example", "192.0.2.10"]


def said(host="alpha-host.example", macs=("00:00:5e:00:53:01",), v4=("192.0.2.10",), v6=("2001:db8::10",), nots=()):
    return {"host": host, "system": "linux", "version": "Ubuntu 26.04 LTS (kernel 7.0.0)", "not read": list(nots),
            "interfaces": [{"name": "eth%d" % i, "mac": mac, "device": True, "ipv4": list(v4) if i == 0 else [],
                            "ipv6": list(v6) if i == 0 else []} for i, mac in enumerate(macs)]}


def token_of(s, tenant, hours=1, uses=5):
    secret = secrets.token_urlsafe(32)
    s.token_add(tenant, store.digest_of(secret), web.written(web.seconds(web.now()) + hours * 3600), uses, web.now(),
                ("alpha-admin", "a token of the tests"))
    return "%s.%s" % (tenant, secret)


def enrol(app, s, tenant, name="alpha-1.example", identity=None):
    body = {"token": token_of(s, tenant), "name": name, "system": "linux", "engine": "0.19.0"}
    if identity is not None:
        body["identity"] = identity
    return client(app).post("/api/v1/enrol", json=body)


def beat(app, credential, identity, **more):
    body = dict({"beat": 60, "engine": "0.19.0", "policy": "p-1"}, **more)
    if identity is not None:
        body["identity"] = identity
    return client(app).post("/api/v1/beat", json=body, headers={"authorization": "Bearer " + credential})


def names_on(page):
    return sorted(re.findall(r'<a href="/endpoint\?name=([^"&]+)">', page.text))


# --- E1, decision 1, A-4, A-5: what an endpoint says of itself -----------------------------------------------------

def fake_net(tmp_path, interfaces):
    net = tmp_path / "net"
    for name, flags, mac, index, *device in interfaces:
        folder = net / name
        folder.mkdir(parents=True)
        (folder / "flags").write_text(flags + "\n")
        (folder / "address").write_text(mac + "\n")
        (folder / "ifindex").write_text("%d\n" % index)
        if device:
            (folder / "device").mkdir()
    return net


def test_the_endpoint_says_its_interfaces_with_a_device_behind_them_first_and_says_which(tmp_path, monkeypatch):
    monkeypatch.setattr(agent, "SYSTEM", "posix")   # ADR-0001 D-4: this test speaks of Linux's reading; on
    # Windows the line of protection not judged comes first, and the Windows test of the agent holds it
    net = fake_net(tmp_path, [("eth0", "0x1003", "00:00:5E:00:53:01", 2, "device"), ("lo", "0x9", "00:00:00:00:00:00", 1),
                              ("eth1", "0x1002", "00:00:5e:00:53:02", 3), ("wg0", "0x91", "", 4),
                              ("br-0", "0x1003", "02:42:00:00:53:05", 5)])
    inet6 = tmp_path / "if_inet6"
    inet6.write_text("20010db8000000000000000000000010 02 40 00 80     eth0\n"
                     "00000000000000000000000000000001 01 80 10 80       lo\n")
    release = tmp_path / "os-release"
    release.write_text('NAME="Ubuntu"\nPRETTY_NAME="Ubuntu 26.04 LTS"\n')
    got = agent.identity(str(net), str(inet6), str(release), ipv4=lambda: {2: ["192.0.2.10"], 1: ["127.0.0.1"],
                                                                         4: ["198.51.100.4"]}, system_name="linux")
    assert got["system"] == "linux" and got["version"].startswith("Ubuntu 26.04 LTS (kernel ")
    assert got["interfaces"] == [
        {"name": "eth0", "mac": "00:00:5e:00:53:01", "device": True, "ipv4": ["192.0.2.10"], "ipv6": ["2001:db8::10"]},
        {"name": "br-0", "mac": "02:42:00:00:53:05", "device": False, "ipv4": [], "ipv6": []},
        {"name": "wg0", "mac": None, "device": False, "ipv4": ["198.51.100.4"], "ipv6": []}]
    assert got["not read"] == ["the interface wg0: no hardware address is given by the system"]
    assert api.identity_of(json.loads(json.dumps(got))) == (got, [])   # the server takes it whole, as it was said


def test_whatever_a_bound_cuts_is_counted_in_a_line_of_its_own(tmp_path, monkeypatch):
    many = [("eth%02d" % i, "0x1003", "00:00:5e:00:53:%02x" % i, i + 2) for i in range(20)]
    net = fake_net(tmp_path, many)
    inet6 = tmp_path / "if_inet6"
    inet6.write_text("")
    got = agent.identity(str(net), str(inet6), str(tmp_path / "none"), system_name="linux",
                         ipv4=lambda: {2: ["192.0.2.%d" % i for i in range(1, 11)]})
    assert len(got["interfaces"]) == agent.IDENTITY_INTERFACES == 16
    assert got["interfaces"][0]["ipv4"] == ["192.0.2.%d" % i for i in range(1, 9)]
    assert "the interface eth00: 2 addresses more, left out by the bound of 8" in got["not read"]
    assert "4 interfaces more, left out by the bound of 16" in got["not read"]
    assert agent.cut_lines(["a line %d" % i for i in range(40)])[-1] == (
        "8 lines more of what was not read, left out by the bound of 32")
    monkeypatch.setattr(agent, "INET6_MOST", 100)
    inet6.write_text("20010db8000000000000000000000010 02 40 00 80     eth00\n" * 4)
    nots = []
    assert agent.ipv6_of(str(inet6), nots) == {"eth00": ["2001:db8::10"]}
    assert nots == ["its IPv6 addresses: %s is longer than 100 bytes; what is past it is not read" % inet6]
    monkeypatch.setattr(agent, "NET_ENTRIES_MOST", 5)
    got = agent.identity(str(net), str(inet6), str(tmp_path / "none"), system_name="linux", ipv4=lambda: {})
    assert "15 entries more of %s, past the bound of 5: not read" % net in got["not read"]


def test_what_cannot_be_read_is_said_as_not_read_never_left_out(tmp_path, monkeypatch):
    monkeypatch.setattr(agent, "SYSTEM", "posix")   # ADR-0001 D-4: this test speaks of Linux's reading; on
    # Windows the line of protection not judged comes first, and the Windows test of the agent holds it
    def broken():
        raise OSError("no netlink here")
    got = agent.identity(str(tmp_path / "no-net"), str(tmp_path / "none"), str(tmp_path / "none"), ipv4=broken,
                         system_name="linux")
    assert got["interfaces"] == [] and any("its interfaces:" in line and "could not be read" in line
                                           for line in got["not read"])
    net = fake_net(tmp_path, [("eth0", "0x1003", "00:00:5e:00:53:01", 2)])
    got = agent.identity(str(net), str(tmp_path / "none"), str(tmp_path / "none"), ipv4=broken, system_name="linux")
    assert got["interfaces"] == [{"name": "eth0", "mac": "00:00:5e:00:53:01", "device": False, "ipv4": [], "ipv6": []}]
    assert [line.split(":")[0] for line in got["not read"]] == ["its IPv4 addresses", "its IPv6 addresses"]
    other = agent.identity(system_name="darwin")   # a system with no reading of its own (Windows': test_winnet.py)
    assert other["interfaces"] == [] and "its interfaces: not read on darwin" in other["not read"]


def test_on_this_machine_it_is_read_by_the_standard_library_running_no_command(monkeypatch):
    def no_command(*args, **kwargs):
        raise AssertionError("a command was run")
    monkeypatch.setattr(subprocess, "Popen", no_command)
    monkeypatch.setattr("os.system", no_command)
    got = agent.identity()
    assert api.identity_of(json.loads(json.dumps(got)))[1] == []   # its shape, whatever this machine holds
    assert len(json.dumps(got)) < api.IDENTITY_BYTES


def test_the_agent_says_the_address_of_its_own_connection_by_the_socket_s_word(monkeypatch):
    class Pair(socket.socket):
        def getsockname(self):
            return ("192.0.2.33", 50000)

        def setsockopt(self, *args):
            return None

    asked = []

    def answer(end):
        # The request is read whole - its head and the body its Content-Length says - before the answer, and the
        # answer's end is said before the close: on Windows socketpair() is a TCP pair on the loopback, and a
        # socket closed with bytes unread is reset (WinError 10054), not closed.
        data = b""
        while b"\r\n\r\n" not in data:
            more = end.recv(65536)
            if not more:
                break
            data += more
        head, _, body = data.partition(b"\r\n\r\n")
        length = [int(value) for name, _, value in (line.partition(b":") for line in head.split(b"\r\n")[1:])
                  if name.strip().lower() == b"content-length"]
        while length and len(body) < length[0]:
            more = end.recv(65536)
            if not more:
                break
            body += more
        asked.append(body)
        end.sendall(b"HTTP/1.1 200 OK\r\nContent-Length: 2\r\nConnection: close\r\n\r\n{}")
        end.shutdown(socket.SHUT_WR)
        end.close()

    def connection(address, *args, **kwargs):
        mine, theirs = socket.socketpair()
        threading.Thread(target=answer, args=(theirs,), daemon=True).start()
        return Pair(fileno=mine.detach())

    monkeypatch.setattr(socket, "create_connection", connection)
    send = agent.transport_for("http://127.0.0.1:8443")
    assert send("POST", "http://127.0.0.1:8443/api/v1/beat", {}, b"{}") == (200, b"{}")
    assert send.local == "192.0.2.33" and asked == [b"{}"]


def test_the_address_a_request_went_out_from_is_the_request_s_own_never_another_thread_s(monkeypatch):
    """ADR-0012 F-2: two requests at once on one transport, each from an address of its own; the second made, and
    answered, while the first waits for its answer: each thread reads its own request's address after it."""
    addresses = {8441: "192.0.2.41", 8442: "192.0.2.42"}
    first_made, second_done = threading.Event(), threading.Event()

    class Pair(socket.socket):
        said = None

        def getsockname(self):
            return (self.said, 50000)

        def setsockopt(self, *args):
            return None

    def answer(end, first):
        data = b""
        while b"\r\n\r\n" not in data:   # the head, then the body its Content-Length says (as above)
            more = end.recv(65536)
            if not more:
                break
            data += more
        head, _, body = data.partition(b"\r\n\r\n")
        length = [int(value) for name, _, value in (line.partition(b":") for line in head.split(b"\r\n")[1:])
                  if name.strip().lower() == b"content-length"]
        while length and len(body) < length[0]:
            more = end.recv(65536)
            if not more:
                break
            body += more
        if first:
            second_done.wait(fx.HUNG)   # bounded: the first is answered once the second was
        end.sendall(b"HTTP/1.1 200 OK\r\nContent-Length: 2\r\nConnection: close\r\n\r\n{}")
        end.shutdown(socket.SHUT_WR)
        end.close()

    def connection(address, *args, **kwargs):
        mine, theirs = socket.socketpair()
        threading.Thread(target=answer, args=(theirs, address[1] == 8441), daemon=True).start()
        sock = Pair(fileno=mine.detach())
        sock.said = addresses[address[1]]
        if address[1] == 8441:
            first_made.set()
        return sock

    monkeypatch.setattr(socket, "create_connection", connection)
    send = agent.transport_for("http://127.0.0.1:8441")
    read = {}

    def one(port):
        read[port] = (send("POST", "http://127.0.0.1:%d/api/v1/beat" % port, {}, b"{}", seconds=fx.HUNG),
                      send.local)
        if port == 8442:
            second_done.set()
    first = threading.Thread(target=one, args=(8441,))
    first.start()
    try:
        assert first_made.wait(fx.HUNG)   # the first's connection made before the second request begins
        second = threading.Thread(target=one, args=(8442,))
        second.start()
        second.join(fx.HUNG)
    finally:
        second_done.set()
        first.join(fx.HUNG)
    assert not first.is_alive() and not second.is_alive()
    assert read == {8441: ((200, b"{}"), "192.0.2.41"), 8442: ((200, b"{}"), "192.0.2.42")}
    assert send.local is None   # this thread sent none


# --- E1, E2, A-4: the API takes it part by part, the store keeps it, the pages show it ----------------------------

@pytest.mark.parametrize("change, said_", [
    (lambda d: dict(d, more=1), "1 word not of its identity: left out"),
    (lambda d: dict(d, interfaces=[{"name": "eth0", "mac": "00:00:5E:00:53:01", "ipv4": [], "ipv6": []}]),
     "the interface at place 1: its hardware address is not of its form: left out"),
    (lambda d: dict(d, interfaces=[{"name": "eth0", "mac": None, "ipv4": ["2001:db8::1"], "ipv6": []}]),
     "the interface at place 1: 1 address with a zone or not of its form, left out"),
    (lambda d: dict(d, interfaces=[{"name": "eth0", "mac": None, "ipv4": [], "ipv6": ["2001:db8::1%" + "eth0"]}]),
     "the interface at place 1: 1 address with a zone or not of its form, left out"),
    (lambda d: dict(d, interfaces=[{"name": "eth%d" % i, "mac": None, "ipv4": [], "ipv6": []} for i in range(17)]),
     "1 interfaces more, past the bound of 16: left out"),
    (lambda d: dict(d, interfaces=[{"name": "eth0", "mac": None, "ipv4": ["192.0.2.%d" % i for i in range(9)],
                                    "ipv6": []}]), "1 addresses of the interface at place 1 more, past the bound of 8"),
    (lambda d: dict(d, interfaces=[{"name": chr(1) * 3, "mac": None, "ipv4": [], "ipv6": []}]),
     "the interface at place 1 is not of its form: left out"),
    (lambda d: dict(d, host="alpha" + chr(10) + "host.example"), "its host is not of its form: left out"),
    (lambda d: dict(d, host="h" * 201), "its host is not of its form: left out"),
    (lambda d: dict(d, **{"not read": ["a line"] * 34}), "1 lines of what it could not read more, past the bound"),
    (lambda d: ["not", "an", "object"], "what it said of itself is not of its form: left out whole"),
], ids=["a word not its own", "a hardware address not of its form", "an address of the other family",
        "an address with a zone", "seventeen interfaces", "nine addresses", "a name of control characters alone",
        "a control character", "a host name too long", "too many lines", "not an object"])
def test_a_part_not_of_its_form_is_left_out_and_said_with_no_alarm_and_the_rest_is_taken(alpha, change, said_):
    s, tenant, app = alpha["store"], alpha["tenant"], alpha["app"]
    got = enrol(app, s, tenant, identity=change(said()))
    assert got.status_code == 200 and s.endpoint(tenant, "alpha-1.example") is not None
    (left,) = [r for r in s.findings(tenant) if r["kind"] == store.IDENTITY_LEFT]
    assert left["alarm"] == 0 and said_ in left["detail"]
    credential = got.json()["credential"]
    gaps = [{"kind": "gone", "detail": "a gap of the tests"}]
    assert beat(app, credential, change(said()), gaps=gaps).status_code == 200   # the beat and its gaps go on
    assert [r["detail"] for r in s.findings(tenant) if r["kind"] == store.GAP] == ["gone: a gap of the tests"]


def test_a_beat_full_of_gaps_with_an_identity_whole_is_taken(alpha):
    s, tenant, app = alpha["store"], alpha["tenant"], alpha["app"]
    credential = enrol(app, s, tenant, identity=said()).json()["credential"]
    full = dict(said(), interfaces=[{"name": "eth%02d" % i, "mac": "00:00:5e:00:53:%02x" % i, "device": True,
                                     "ipv4": ["192.0.2.%d" % j for j in range(1, 5)],
                                     "ipv6": ["2001:db8::%x:%x" % (i, j) for j in range(4)]} for i in range(16)])
    gaps = [{"kind": "gone", "detail": "g" * 960} for _ in range(api.LIST_MOST)]
    got = beat(app, credential, full, gaps=gaps, blind=["b" * 200] * api.LIST_MOST)
    assert got.status_code == 200 and got.json()["gaps"] == api.LIST_MOST


def test_the_store_keeps_the_last_said_and_apart_where_it_was_heard_from_and_the_address_by_its_socket(alpha):
    s, tenant, app = alpha["store"], alpha["tenant"], alpha["app"]
    credential = enrol(app, s, tenant, identity=said()).json()["credential"]
    held = s.endpoint(tenant, "alpha-1.example")
    assert json.loads(held["identity"]) == said() and held["identity_at"] == START
    assert (held["host"], held["address"], held["os"], held["origin"]) == (
        "alpha-host.example", None, "linux", words.NOT_AN_ADDRESS)   # the test client's source is no address
    alpha["clock"].t += 60
    assert beat(app, credential, said(v4=(), v6=("2001:db8::20",)), local="198.51.100.9").status_code == 200
    held = s.endpoint(tenant, "alpha-1.example")
    assert held["address"] == "198.51.100.9" and held["identity_at"] == web.written(web.seconds(START) + 60)
    assert beat(app, credential, None).status_code == 200   # an agent before 0.7.0 says none: the last is kept
    assert json.loads(s.endpoint(tenant, "alpha-1.example")["identity"])["interfaces"][0]["ipv6"] == ["2001:db8::20"]
    got = beat(app, credential, None, local="2001:db8::1%" + "eth0")
    assert got.status_code == 200 and s.endpoint(tenant, "alpha-1.example")["address"] == "198.51.100.9"
    assert words.LOCAL_NOT_AN_ADDRESS in [r["detail"] for r in s.findings(tenant)
                                          if r["kind"] == store.IDENTITY_LEFT][-1]


def test_the_identity_is_sent_whole_at_enrolment_and_at_a_change_and_otherwise_as_its_digest(alpha, tmp_path,
                                                                                                monkeypatch):
    s, tenant, app = alpha["store"], alpha["tenant"], alpha["app"]
    c, sent, now_ = client(app), [], [1000.0]

    def transport(method, url, headers, body):
        sent.append(json.loads(body))
        got = c.request(method, url[len("http://127.0.0.1:8443"):], headers=headers, content=body)
        return got.status_code, got.content
    current = [said()]
    monkeypatch.setattr(agent, "identity", lambda: current[0])
    monkeypatch.setattr(agent, "now", lambda: now_[0])
    a = agent.Agent(str(tmp_path / "home"), transport)
    a.enrol("http://127.0.0.1:8443", token_of(s, tenant), name="alpha-1.example", events=str(tmp_path / "none"))
    for change in (None, said(host="alpha-host-2.example"), None, "tampered", None):
        if isinstance(change, dict):
            current[0] = change
        elif change == "tampered":
            s.endpoint_heard(tenant, "alpha-1.example", "0.19.0", "p", [], web.now(), identity=said(),
                             identity_digest="ab" * 32)
        now_[0] += 120
        assert a.run(once=True) == 0
    beats = [b for b in sent if "beat" in b]
    assert "identity" in sent[0] and [("identity" in b, "identity_digest" in b) for b in beats] == [
        (False, True), (True, False), (False, True), (False, True), (True, False)]


def test_the_fleet_shows_and_finds_a_machine_by_what_it_says_within_the_tenant_alone(alpha):
    s, tenant, app, c = alpha["store"], alpha["tenant"], alpha["app"], alpha["client"]
    one = enrol(app, s, tenant, "alpha-1.example", said()).json()["credential"]
    beat(app, one, None, local="192.0.2.50")
    enrol(app, s, tenant, "alpha-2.example", said(host="alpha-other.example", macs=("00:00:5e:00:53:02",),
                                                  v4=("192.0.2.11",), v6=()))
    s.endpoint_heard(tenant, "alpha-3.example", "0.19.0", "p", [], web.now())   # said nothing of itself
    beta = store.new_tenant_id()
    s.tenant_add(beta, "Beta organisation", web.now())
    s.endpoint_heard(beta, "beta-1.example", "0.19.0", "p", [], web.now(), origin="198.51.100.70", identity=said(
        host="beta-host.example", macs=("00:00:5e:00:53:63",), v4=("198.51.100.7",), v6=()), local="198.51.100.8")
    page = c.get("/fleet")
    for text in (words.HOST, words.ADDRESS, words.OS, "alpha-host.example", "192.0.2.50", ">linux<", words.NOT_SAID,
                 words.NOT_KNOWN):
        assert text in page.text
    for q, found in (("ALPHA-HOST", ["alpha-1.example"]), ("00:00:5e:00:53:02", ["alpha-2.example"]),
                     ("2001:db8::10", ["alpha-1.example"]), ("192.0.2.1", ["alpha-1.example", "alpha-2.example"]),
                     ("192.0.2.50", ["alpha-1.example"]), ("alpha-3", ["alpha-3.example"]),
                     ("beta", []), ("198.51.100.", []), ("00:00:5e:00:53:63", []), ("%", []), ("_", [])):
        page = c.get("/fleet", params={"q": q})
        assert names_on(page) == found, q
        assert (words.SEARCH_NONE in page.text) == (not found)
    assert words.SEARCH_NONE == "No endpoint of this organisation is found by that."   # ADR-0016 A-3: its own words
    assert [e["name"] for e in s.endpoints(beta, search="alpha")] == []
    assert [e["name"] for e in s.endpoints(beta, search="198.51.100.8")] == ["beta-1.example"]


def test_the_endpoint_s_page_shows_all_it_says_under_two_headings(alpha):
    s, tenant, app, c = alpha["store"], alpha["tenant"], alpha["app"], alpha["client"]
    enrol(app, s, tenant, identity=said(nots=["the interface wg0: no hardware address is given by the system"],
                                        macs=("00:00:5e:00:53:01", None)))
    page = html.unescape(c.get("/endpoint", params={"name": "alpha-1.example"}).text)
    for text in (words.IDENTITY, words.HEARD_FROM, words.HEARD_FROM_SAYS, "alpha-host.example", "00:00:5e:00:53:01",
                 "192.0.2.10", "2001:db8::10", "Ubuntu 26.04 LTS (kernel 7.0.0)", words.NOT_AN_ADDRESS,
                 words.NOT_READ_SAID, "the interface wg0: no hardware address is given by the system", words.NOT_READ,
                 words.DEVICE, words.NOT_KNOWN):
        assert text in page
    assert words.NOT_READ == "not read" and ">not read<" in page   # ADR-0016 A-3: the page's own word, as it was
    assert page.index(words.IDENTITY) < page.index("alpha-host.example") < page.index(words.HEARD_FROM)
    s.endpoint_heard(tenant, "alpha-3.example", "0.19.0", "p", [], web.now())
    page = html.unescape(c.get("/endpoint", params={"name": "alpha-3.example"}).text)
    assert words.IDENTITY_NONE in page and words.ORIGIN_NONE in page


# --- E3, decision 3, A-5: a change of identity is said, and ordinary life raises no alarm -------------------------

def identity_rows(s, tenant):
    return [(r["kind"], r["alarm"]) for r in s.findings(tenant) if r["kind"] in IDENTITY_KINDS]


def test_other_hardware_is_an_alarm_and_a_change_a_finding_with_none_at_most_once_an_hour(alpha):
    s, tenant, app, clock_ = alpha["store"], alpha["tenant"], alpha["app"], alpha["clock"]
    credential = enrol(app, s, tenant, identity=said()).json()["credential"]
    assert beat(app, credential, said()).status_code == 200
    clock_.t += 60
    beat(app, credential, said(host="alpha-host-2.example"))
    clock_.t += 60
    beat(app, credential, said(host="alpha-host-2.example", v4=("192.0.2.20",)))   # within the hour: not said
    clock_.t += 3600
    beat(app, credential, said(host="alpha-host-3.example", v4=("192.0.2.20",)))
    clock_.t += 60
    beat(app, credential, said(host="beta-host.example", macs=("00:00:5e:00:53:99",)))
    rows = [r for r in s.findings(tenant) if r["kind"] in IDENTITY_KINDS]
    assert [(r["kind"], r["alarm"], r["at"]) for r in rows] == [
        (store.IDENTITY_CHANGED, 0, web.written(web.seconds(START) + 60)),
        (store.IDENTITY_CHANGED, 0, web.written(web.seconds(START) + 3720)),
        (store.OTHER_MACHINE, 1, web.written(web.seconds(START) + 3780))]
    assert rows[0]["detail"] == "its host name was alpha-host.example; now alpha-host-2.example"
    assert "00:00:5e:00:53:01" in rows[2]["detail"] and "none the same" in rows[2]["detail"]
    assert sign_in(alpha["client"], "Alpha organisation", "alpha-admin").status_code == 303   # the hour ended it
    page = html.unescape(alpha["client"].get("/findings").text)
    assert words.FINDING_KINDS[store.OTHER_MACHINE] in page and words.FINDING_KINDS[store.IDENTITY_CHANGED] in page


@pytest.mark.parametrize("life", ["a dock", "a bridge", "a randomised address", "an empty beat"])
def test_ordinary_life_raises_no_alarm(alpha, life):
    s, tenant, app = alpha["store"], alpha["tenant"], alpha["app"]
    wifi, dock = "00:00:5e:00:53:01", "00:00:5e:00:53:0d"
    credential = enrol(app, s, tenant, identity=said(macs=(wifi,))).json()["credential"]
    steps = {"a dock": [(wifi, dock), (dock,), (wifi,), (dock,)],
             "a bridge": [(wifi, "02:42:00:00:53:01"), (wifi, "02:42:00:00:53:02"), ("02:42:00:00:53:03",)],
             "a randomised address": [("0a:00:5e:00:53:01",), ("06:00:5e:00:53:02",), ("da:00:5e:00:53:03",)],
             "an empty beat": [(None,), (), (wifi,), (None,), (wifi,)]}[life]
    for macs in steps:
        assert beat(app, credential, said(macs=macs)).status_code == 200
    assert [row for row in identity_rows(s, tenant) if row[1]] == []   # no alarm
    assert s.endpoint(tenant, "alpha-1.example")["hardware"] is not None


def test_identity_findings_have_a_bound_of_their_own_apart_from_the_gaps(alpha):
    s, tenant, app = alpha["store"], alpha["tenant"], alpha["app"]
    credential = enrol(app, s, tenant, identity=said()).json()["credential"]
    for i in range(store.FINDINGS_AN_HOUR):
        s.gap_add(tenant, "alpha-1.example", "a gap of the tests %d" % i, web.now())
    for i in range(store.IDENTITY_AN_HOUR + 2):
        beat(app, credential, said(macs=("00:00:5e:00:53:%02x" % (i + 16),)))
    alarms = [r for r in s.findings(tenant) if r["kind"] == store.OTHER_MACHINE]
    assert len(alarms) == store.IDENTITY_AN_HOUR   # written, though the gaps' bound is reached; past their own, counted
    alpha["clock"].t += 3601
    beat(app, credential, said(macs=("00:00:5e:00:53:7f",)))
    last = [r for r in s.findings(tenant) if r["kind"] == store.OTHER_MACHINE][-1]
    assert last["detail"].startswith("2 findings of its identity were not written before this one, past 10 in an hour")


def test_a_second_tenant_neither_reads_nor_changes_the_first_s_identity_nor_its_tokens(url):
    with store.open(url) as s:
        first, second = store.new_tenant_id(), store.new_tenant_id()
        s.tenant_add(first, "Alpha organisation", fx.at(0))
        s.tenant_add(second, "Beta organisation", fx.at(0))
        s.endpoint_heard(first, "ep.example", "0.19.0", "p", [], fx.at(1), identity=said(), origin="192.0.2.70")
        s.endpoint_heard(second, "ep.example", "0.19.0", "p", [], fx.at(2), origin="198.51.100.70",
                         identity=said(host="beta-host.example", macs=("00:00:5e:00:53:63",)))
        mine = s.endpoint(first, "ep.example")
        assert json.loads(mine["identity"]) == said() and mine["origin"] == "192.0.2.70"
        assert s.endpoints(second, search="alpha-host") == [] and s.endpoints(second, search="192.0.2.70") == []
        assert [e["name"] for e in s.endpoints(first, search="00:00:5E:00:53:01")] == ["ep.example"]
        for tenant in (first, second):
            assert [r for r in s.findings(tenant) if r["kind"] in IDENTITY_KINDS] == []
        digest, fetch = "33" * 32, "44" * 32
        s.token_add(first, digest, fx.at(0, 50), 1, fx.at(0, 1), ("alpha-admin", "a token"), address="console.example",
                    fetch=fetch)
        assert s.machine_token(second, fetch, fx.at(0, 2)) is None
        assert s.machine_token(first, fetch, fx.at(0, 2)) == {"digest": digest, "address": "console.example"}
        with pytest.raises(store.Refused):
            s.token_fetched(second, digest, fx.at(0, 2), ("x", "a fetch"))
        assert s.token_fetched(first, digest, fx.at(0, 2), ("x", "a fetch")) == 1
        assert s.tokens(first)[0]["used"] == 0


def test_the_store_gives_one_machine_s_script_address_to_its_token_s_last_second_and_not_once_it_is_withdrawn(url):
    """ADR-0007 A-6, ADR-0030 C-4: on each database, what /api/v1/script/... is answered by."""
    with store.open(url) as s:
        tenant = store.new_tenant_id()
        s.tenant_add(tenant, "Alpha organisation", fx.at(0))
        for digest, fetch in (("33" * 32, "44" * 32), ("55" * 32, "66" * 32)):
            s.token_add(tenant, digest, fx.at(0, 50), 1, fx.at(0, 1), ("alpha-admin", "a token"),
                        address="console.example", fetch=fetch)
        held = {"digest": "33" * 32, "address": "console.example"}
        assert [s.machine_token(tenant, "44" * 32, at) for at in (fx.at(0, 2), fx.at(59, 49), fx.at(0, 50),
                                                                  fx.at(1, 50))] == [held, held, None, None]
        s.token_withdraw(tenant, "33" * 32, fx.at(0, 3), ("alpha-admin", "withdrawn"))
        assert s.machine_token(tenant, "44" * 32, fx.at(0, 3)) is None   # before its end, and at once
        assert s.machine_token(tenant, "66" * 32, fx.at(0, 3)) == {"digest": "55" * 32, "address": "console.example"}


# --- E4, E5, decisions 4 and 5, A-1, A-3, A-6, A-7, A-9: "Add a machine" on the Enrolment page --------------------

def console_of(s, tmp_path, pem=None, **kwargs):
    cert = tmp_path / "console.crt"
    if not cert.exists() or pem is not None:
        cert.write_text(pem or made_certificate(["console.example", "localhost", "a.localhost"],
                                                ["192.0.2.10", "127.0.0.1", "::1"]))
    folder = tmp_path / "bundles"
    if not folder.exists():
        folder.mkdir()
        name = machine.bundle_name()
        (folder / (name + ".tar")).write_bytes(BUNDLE_BYTES)
        (folder / (name + ".tar.sha256")).write_text("%s  %s.tar\n" % (hashlib.sha256(BUNDLE_BYTES).hexdigest(),
                                                                      name))
    given = dict({"cert": str(cert), "listen": ("0.0.0.0", 8443), "bundles": str(folder)}, **kwargs)
    return web.app(s, **given)


@pytest.fixture
def reachable(tmp_path, clock):
    s, code, _ = made(fx.sqlite_url(tmp_path))
    application = console_of(s, tmp_path)
    c = TestClient(application, base_url=CONSOLE, follow_redirects=False)
    assert first_run(c, code).status_code == 200
    assert sign_in(c, "Alpha organisation", "alpha-admin").status_code == 303
    yield {"store": s, "client": c, "app": application, "tenant": s.tenant_named("Alpha organisation"),
           "cert": str(tmp_path / "console.crt"), "bundles": tmp_path / "bundles", "clock": clock, "tmp": tmp_path}
    s.close()


def ask_machine(c, **data):
    page = c.get("/enrolment")
    return c.post("/enrolment", data=dict({"form": form_of(page), "act": "machine", "system": "linux",
                                           "address": "console.example", "mine": PASSWORD}, **data))


def test_an_administrator_chooses_an_address_the_certificate_names_and_is_given_a_token_and_a_script(reachable):
    s, tenant, c = reachable["store"], reachable["tenant"], reachable["client"]
    page = html.unescape(c.get("/enrolment").text)
    # no loopback name or address is offered: by neither form, one machine's and (ADR-0030) many machines'
    assert [re.findall(r'<option value="([^"]+)">', form) for form in page.split("<form ") if (
        '<select name="address">' in form)] == [OFFERED, OFFERED]
    assert words.machine_way(True) in page and words.MACHINE_WINDOWS in page
    got = ask_machine(c, address="192.0.2.10")
    page = html.unescape(got.text)
    assert got.status_code == 200 and words.MACHINE_MADE in page
    (token,) = re.findall(r'<code class="mono">([0-9a-f]{32}\.[A-Za-z0-9_-]{32,})</code>', got.text)
    (held,) = s.tokens(tenant)
    assert (held["uses"], held["used"], held["ends"]) == (1, 0, web.written(web.seconds(START) + 3600))
    facts = machine.certificate_facts(reachable["cert"])
    script = machine.make("192.0.2.10", 8443, facts, machine.endpoint_bundle(str(reachable["bundles"])))
    for line in ("SERVER='https://192.0.2.10:8443'", "FINGERPRINT='%s'" % facts["fingerprint"], "WAY='self'",
                 "SIZE='%d'" % len(BUNDLE_BYTES), "DIGEST='%s'" % hashlib.sha256(BUNDLE_BYTES).hexdigest()):
        assert line in script
    digest = hashlib.sha256(script.encode("ascii")).hexdigest()
    assert words.machine_digest(digest) in page and token not in script and "<<" not in page
    (command,) = re.findall(r'<pre class="mono script">(.*?)</pre>', page, re.S)
    (key,) = re.findall(r"/api/v1/script/([0-9a-f]{32}\.[A-Za-z0-9_-]+)'", command)
    assert command.startswith("sudo python3 -I -c ") and "'%s'" % digest in command
    assert not set(command.split(" && ")[0][len("sudo python3 -I -c "):].strip('"')) & set("$`!" + chr(34))
    fetched = TestClient(reachable["app"], base_url=CONSOLE).get("/api/v1/script/" + key)
    assert fetched.status_code == 200 and fetched.text == script   # the hour's address serves the very script
    download = c.get("/enrolment/add-machine.sh", params={"address": "192.0.2.10"})
    assert download.status_code == 200 and download.text == script
    assert "made to add one machine (linux) by 192.0.2.10" in s.record(tenant, newest=True, limit=2)[1]["what"]
    assert "the script of the token" in s.record(tenant, newest=True, limit=1)[0]["what"]


def test_one_machine_s_script_address_answers_to_its_token_s_last_second_and_not_at_its_end_nor_once_withdrawn(
        reachable):
    """ADR-0007 A-6, ADR-0030 C-4, by what the console answers: the script itself, or the one answer of a token not
    good."""
    s, tenant, c, clock_ = (reachable[k] for k in ("store", "tenant", "client", "clock"))
    api_ = TestClient(reachable["app"], base_url=CONSOLE)

    def address():
        (path,) = re.findall(r"'(/api/v1/script/[^']+)'", html.unescape(ask_machine(c).text))
        return path
    path = address()
    clock_.t += 3600 - 1
    got = api_.get(path)
    assert got.status_code == 200 and "FINGERPRINT='" in got.text
    clock_.t += 1   # its hour's end
    got = api_.get(path)
    assert got.status_code == 401 and "FINGERPRINT" not in got.text
    assert sign_in(c, "Alpha organisation", "alpha-admin").status_code == 303
    path = address()
    assert api_.get(path).status_code == 200
    gone = c.post("/enrolment", data={"form": form_of(c.get("/enrolment")), "act": "withdraw",
                                      "token": s.tokens(tenant)[0]["digest"]})
    assert gone.status_code == 200 and words.TOKEN_WITHDRAWN in gone.text
    got = api_.get(path)
    assert got.status_code == 401 and "FINGERPRINT" not in got.text
    assert len([line for line in s.record(tenant) if "the script of the token" in line["what"]]) == 2   # the two given


def test_nothing_of_a_request_enters_the_script(reachable):
    s, c = reachable["store"], reachable["client"]
    other = TestClient(reachable["app"], base_url="https://elsewhere.example:9999", follow_redirects=False)
    assert sign_in(other, "Alpha organisation", "alpha-admin").status_code == 303
    page = html.unescape(ask_machine(other).text)
    assert "elsewhere.example" not in page and "'console.example',8443" in page
    for hostile in ("localhost", "127.0.0.1", "elsewhere.example", "console.example" + chr(39),
                    "2001:db8::1%" + "eth0", "console.example" + chr(10)):
        got = ask_machine(c, address=hostile)
        assert got.status_code == 400 and words.ADDRESS_NOT_OFFERED in html.unescape(got.text)
    assert len(s.tokens(reachable["tenant"])) == 1


@pytest.mark.parametrize("hostile", [
    "console.example" + chr(39), "a b.example", "2001:db8::1%" + "eth0", "2001:db8::1%" + chr(39) + ";x", "-console.example",
    "localhost", "a.localhost", "127.0.0.1", "::1", "0.0.0.0", "console.example" + chr(233), "a" * 254, ""],
    ids=["a quote", "a space", "a zone", "a zone of free text", "a hyphen first", "a loopback name",
         "a name under localhost", "a loopback address", "the IPv6 loopback", "no address", "not ASCII",
         "too long", "empty"])
def test_each_form_an_address_is_not_is_refused_and_never_offered(hostile):
    assert machine.address_form(hostile) is None
    assert machine.offered({"names": [hostile, "console.example"]}) == ["console.example"]


def test_every_value_the_script_holds_is_of_its_closed_form(tmp_path):
    (tmp_path / "c.crt").write_text(made_certificate(OFFERED[:1], OFFERED[1:]))
    facts = machine.certificate_facts(str(tmp_path / "c.crt"))
    assert facts["names"] == OFFERED and facts["self_issued"] is True
    good = {"name": machine.bundle_name(), "digest": "ab" * 32, "data": b"x"}
    assert "WAY='self'" in machine.make("console.example", 8443, facts, good)
    for address, port, facts_, bundle_ in (
            ("elsewhere.example", 8443, facts, good), ("console.example", 0, facts, good),
            ("console.example", "8443", facts, good), ("console.example", 8443, dict(facts, fingerprint="AB" * 32),
                                                        good),
            ("console.example", 8443, facts, dict(good, digest="x" * 64)),
            ("console.example", 8443, facts, dict(good, name="raqib2-9.9.9-linux-agent")),
            ("console.example", 8443, facts, dict(good, data=b"")),
            ("console.example", 8443, dict(facts, self_issued="yes"), good)):
        with pytest.raises(machine.Refused):
            machine.make(address, port, facts_, bundle_)
    with pytest.raises(machine.Refused):
        machine.make("console.example", 8443, facts, good, version="1.0" + chr(39))


def test_the_page_says_which_of_the_two_ways_holds(reachable, tmp_path):
    s = reachable["store"]
    c = TestClient(console_of(s, reachable["tmp"], pem=made_certificate(OFFERED[:1], issuer="authority.example")),
                   base_url=CONSOLE, follow_redirects=False)
    assert sign_in(c, "Alpha organisation", "alpha-admin").status_code == 303
    assert words.machine_way(False) in html.unescape(c.get("/enrolment").text)
    script = html.unescape(re.findall(r'<pre class="mono script">(.*?)</pre>', ask_machine(c).text, re.S)[0])
    assert "ssl.create_default_context()" in script and "_create_unverified_context" not in script
    facts = machine.certificate_facts(reachable["cert"])
    made_ = machine.make("console.example", 8443, facts, machine.endpoint_bundle(str(reachable["bundles"])))
    assert "WAY='store'" in made_ and "--system-store" in made_ and "it is checked by this machine's own store" in made_


def test_a_wrong_password_a_system_not_built_and_a_role_not_an_administrator_make_nothing(reachable):
    s, tenant, c, app = reachable["store"], reachable["tenant"], reachable["client"], reachable["app"]
    assert ask_machine(c, mine="not the password").status_code == 403
    got = ask_machine(c, system="macos")
    assert got.status_code == 400 and words.MACHINE_SYSTEM_WRONG in html.unescape(got.text)
    got = ask_machine(c, system="windows")   # ADR-0010 F-3: this console holds no Windows endpoint's bundle
    assert got.status_code == 400 and words.NO_WINDOWS_BUNDLE in html.unescape(got.text)
    add_account(s, tenant, "alpha-analyst", "analyst")
    other = TestClient(app, base_url=CONSOLE, follow_redirects=False)
    assert sign_in(other, "Alpha organisation", "alpha-analyst").status_code == 303
    assert ask_machine(other).status_code == 403
    assert other.get("/enrolment/add-machine.sh", params={"address": "console.example"}).status_code == 403
    assert s.tokens(tenant) == []


@pytest.mark.parametrize("how, said_", [
    ("loopback", "LOOPBACK_ALONE"), ("no certificate", "LOOPBACK_ALONE"), ("origin", "BEHIND_ORIGIN"),
    ("no bundle", "NO_BUNDLE"), ("bundle differs", "BUNDLE_DIFFERS"), ("another number", "NO_BUNDLE"),
    ("no address", "NO_ADDRESS"), ("certificate not read", "CERTIFICATE_NOT_READ")])
def test_where_no_script_can_be_made_the_page_says_why_and_what_makes_one_and_nothing_is_made(reachable, how, said_):
    s, tenant, tmp = reachable["store"], reachable["tenant"], reachable["tmp"]
    kwargs, pem = {}, None
    if how == "loopback":
        kwargs["listen"] = ("127.0.0.1", 8443)
    elif how == "no certificate":
        kwargs = {"cert": None}
    elif how == "origin":
        kwargs = {"origin": "https://console.example", "cert": None}
    elif how == "no bundle":
        kwargs["bundles"] = None
    elif how == "bundle differs":
        (reachable["bundles"] / (machine.bundle_name() + ".tar")).write_bytes(b"another")
    elif how == "another number":   # A-9: a bundle of another number is none of this console's
        name = machine.bundle_name()
        for end in (".tar", ".tar.sha256"):
            (reachable["bundles"] / (name + end)).rename(reachable["bundles"] / ("raqib2-0.0.1-linux-agent" + end))
    elif how == "no address":
        pem = made_certificate(["localhost"], ["127.0.0.1"])
    else:
        pem = "not a certificate"
    c = TestClient(console_of(s, tmp, pem=pem, **kwargs), base_url=CONSOLE, follow_redirects=False)
    assert sign_in(c, "Alpha organisation", "alpha-admin").status_code == 303
    assert getattr(words, said_) in html.unescape(c.get("/enrolment").text)
    got = ask_machine(c)
    assert got.status_code == 400 and getattr(words, said_) in html.unescape(got.text)
    assert c.get("/enrolment/add-machine.sh", params={"address": "console.example"}).status_code == 404
    assert s.tokens(tenant) == []


def test_what_the_console_serves_is_what_it_read_at_its_start(reachable):
    s, tmp = reachable["store"], reachable["tmp"]
    first = machine.certificate_facts(reachable["cert"])["fingerprint"]
    application = console_of(s, tmp)
    (tmp / "console.crt").write_text(made_certificate(["console.example", "renewed.example"]))
    (reachable["bundles"] / (machine.bundle_name() + ".tar")).write_bytes(b"a bundle written after the start")
    c = TestClient(application, base_url=CONSOLE, follow_redirects=False)
    assert sign_in(c, "Alpha organisation", "alpha-admin").status_code == 303
    assert machine.colons(first) in html.unescape(c.get("/enrolment").text)
    good = token_of(s, reachable["tenant"], uses=1)
    got = TestClient(application, base_url=CONSOLE).get("/api/v1/bundle", headers={"authorization": "Bearer " + good})
    assert got.content == BUNDLE_BYTES


def test_the_bundle_is_served_to_a_good_token_alone_five_times_at_most_each_in_the_record(reachable):
    s, tenant, app = reachable["store"], reachable["tenant"], reachable["app"]
    c = TestClient(app, base_url=CONSOLE)
    none_ = TestClient(console_of(s, reachable["tmp"], bundles=None), base_url=CONSOLE)
    bad = {"authorization": "Bearer %s.%s" % (tenant, "x" * 43)}
    answers = [c.get("/api/v1/bundle"), none_.get("/api/v1/bundle", headers=bad),
               c.get("/api/v1/script/%s.%s" % (tenant, "y" * 43))]
    assert [(a.status_code, a.json()) for a in answers] == [(401, {"word": "refused"})] * 3
    good = token_of(s, tenant, uses=1)
    header = {"authorization": "Bearer " + good}
    assert none_.get("/api/v1/bundle", headers=header).json() == {"word": "no bundle"}
    got = [c.get("/api/v1/bundle", headers=header) for _ in range(store.FETCHES_MOST + 1)]
    assert [g.status_code for g in got] == [200] * store.FETCHES_MOST + [403]
    assert got[0].content == BUNDLE_BYTES and got[-1].json() == {"word": "fetches spent"}
    fetches = [r["what"] for r in s.record(tenant) if "bundle fetched" in r["what"]]
    assert len(fetches) == store.FETCHES_MOST and fetches[-1].endswith("(5 of 5)")
    statuses = [c.get("/api/v1/bundle", headers=bad).status_code for _ in range(4)]
    assert 429 in statuses and set(statuses) <= {401, 429}   # A-1: past the free attempts, the source waits
    assert s.tokens(tenant)[0]["used"] == 0   # a fetch is not the token's one use: the enrolment is
    assert enrol(reachable["app"], s, tenant, identity=said()).status_code == 200


def test_the_console_reads_its_certificate_s_fingerprint_its_names_and_whether_it_is_self_issued(tmp_path):
    (tmp_path / "self.crt").write_text("some words before\n" + SELF + LEAF)
    (tmp_path / "leaf.crt").write_text(LEAF)
    (tmp_path / "none.crt").write_text("-----BEGIN CERTIFICATE-----\nAAAA\n-----END CERTIFICATE-----\n")
    facts = machine.certificate_facts(str(tmp_path / "self.crt"))
    assert facts["self_issued"] is True and machine.colons(facts["fingerprint"]) == SELF_FINGERPRINT
    assert facts["names"] == ["console.example"]
    leaf = machine.certificate_facts(str(tmp_path / "leaf.crt"))
    assert leaf["self_issued"] is False and leaf["names"] == []
    assert machine.certificate_facts(str(tmp_path / "none.crt")) is None
    assert machine.certificate_facts(str(tmp_path / "missing.crt")) is None


def test_the_server_s_bundle_carries_the_endpoint_s_whole_with_its_digest_alike_each_time(tmp_path):
    agent_folder = tmp_path / "raqib2-9.9.9-linux-agent"
    (agent_folder / "wheels").mkdir(parents=True)
    (agent_folder / "install-agent.sh").write_text("#!/bin/sh\n")
    (agent_folder / "wheels" / "a-made-up.whl").write_bytes(b"a made-up wheel")
    bundle.write_sums(str(agent_folder))
    digests = []
    for name in ("one", "two"):
        (tmp_path / name).mkdir()
        digests.append(bundle.carry_endpoint(str(agent_folder), agent_folder.name, str(tmp_path / name)))
    path = tmp_path / "one" / bundle.ENDPOINT / (agent_folder.name + ".tar")
    assert digests[0] == digests[1] == hashlib.sha256(path.read_bytes()).hexdigest()
    assert path.read_bytes() == (tmp_path / "two" / bundle.ENDPOINT / path.name).read_bytes()
    with tarfile.open(str(path)) as tar:
        members = tar.getmembers()
    assert [m.name for m in members] == ["raqib2-9.9.9-linux-agent", "raqib2-9.9.9-linux-agent/SHA256SUMS",
                                         "raqib2-9.9.9-linux-agent/install-agent.sh",
                                         "raqib2-9.9.9-linux-agent/wheels",
                                         "raqib2-9.9.9-linux-agent/wheels/a-made-up.whl"]
    assert {(m.uid, m.gid, m.mtime) for m in members} == {(0, 0, 315532800)}
