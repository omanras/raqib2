"""ADR-0007: a machine's identity on the console (decisions 1 to 3), and installing an endpoint from the console's
page (decisions 4 and 5) - the parts that run on any system, in process, with no port. The script itself, run whole
by sh against a console in process, is in test_install_linux.py (Linux alone)."""

import hashlib
import html
import json
import re
import secrets
import subprocess
import tarfile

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


def said(host="alpha-host.example", macs=("00:00:5e:00:53:01",), v4=("192.0.2.10",), v6=("2001:db8::10",), nots=()):
    return {"host": host, "system": "linux", "version": "Ubuntu 26.04 LTS (kernel 7.0.0)", "not read": list(nots),
            "interfaces": [{"name": "eth%d" % i, "mac": mac, "ipv4": list(v4) if i == 0 else [],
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


def beat(app, credential, identity):
    body = {"beat": 60, "engine": "0.19.0", "policy": "p-1"}
    if identity is not None:
        body["identity"] = identity
    return client(app).post("/api/v1/beat", json=body, headers={"authorization": "Bearer " + credential})


def names_on(page):
    return sorted(re.findall(r'<a href="/endpoint\?name=([^"&]+)">', page.text))


# --- E1, decision 1: what an endpoint says of itself ---------------------------------------------------------------

def fake_net(tmp_path, interfaces):
    net = tmp_path / "net"
    for name, flags, mac, index in interfaces:
        folder = net / name
        folder.mkdir(parents=True)
        (folder / "flags").write_text(flags + "\n")
        (folder / "address").write_text(mac + "\n")
        (folder / "ifindex").write_text("%d\n" % index)
    return net


def test_the_endpoint_says_its_host_its_system_and_each_interface_up_that_is_not_the_loopback(tmp_path):
    net = fake_net(tmp_path, [("eth0", "0x1003", "00:00:5E:00:53:01", 2), ("lo", "0x9", "00:00:00:00:00:00", 1),
                              ("eth1", "0x1002", "00:00:5e:00:53:02", 3), ("wg0", "0x91", "", 4)])
    inet6 = tmp_path / "if_inet6"
    inet6.write_text("20010db8000000000000000000000010 02 40 00 80     eth0\n"
                     "00000000000000000000000000000001 01 80 10 80       lo\n")
    release = tmp_path / "os-release"
    release.write_text('NAME="Ubuntu"\nPRETTY_NAME="Ubuntu 26.04 LTS"\n')
    got = agent.identity(str(net), str(inet6), str(release), ipv4=lambda: {2: ["192.0.2.10"], 1: ["127.0.0.1"],
                                                                         4: ["198.51.100.4"]}, system_name="linux")
    assert got["system"] == "linux" and got["version"].startswith("Ubuntu 26.04 LTS (kernel ")
    assert got["interfaces"] == [
        {"name": "eth0", "mac": "00:00:5e:00:53:01", "ipv4": ["192.0.2.10"], "ipv6": ["2001:db8::10"]},
        {"name": "wg0", "mac": None, "ipv4": ["198.51.100.4"], "ipv6": []}]
    assert got["not read"] == ["the interface wg0: no hardware address is given by the system"]
    assert api.identity_of(json.loads(json.dumps(got))) == got   # the server takes it whole, as it was said


def test_what_the_endpoint_says_of_itself_is_bounded_and_what_was_cut_is_said(tmp_path):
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
    assert api.identity_of(json.loads(json.dumps(got))) is not None


def test_what_cannot_be_read_is_said_as_not_read_never_left_out(tmp_path):
    def broken():
        raise OSError("no netlink here")
    got = agent.identity(str(tmp_path / "no-net"), str(tmp_path / "none"), str(tmp_path / "none"), ipv4=broken,
                         system_name="linux")
    assert got["interfaces"] == [] and any("its interfaces:" in line and "could not be read" in line
                                           for line in got["not read"])
    net = fake_net(tmp_path, [("eth0", "0x1003", "00:00:5e:00:53:01", 2)])
    got = agent.identity(str(net), str(tmp_path / "none"), str(tmp_path / "none"), ipv4=broken, system_name="linux")
    assert got["interfaces"] == [{"name": "eth0", "mac": "00:00:5e:00:53:01", "ipv4": [], "ipv6": []}]
    assert [line.split(":")[0] for line in got["not read"]] == ["its IPv4 addresses", "its IPv6 addresses"]
    other = agent.identity(system_name="windows")
    assert other["interfaces"] == [] and "its interfaces: not read on windows (a later task reads them)" in other[
        "not read"]


def test_on_this_machine_it_is_read_by_the_standard_library_running_no_command(monkeypatch):
    def no_command(*args, **kwargs):
        raise AssertionError("a command was run")
    monkeypatch.setattr(subprocess, "Popen", no_command)
    monkeypatch.setattr("os.system", no_command)
    got = agent.identity()
    assert api.identity_of(json.loads(json.dumps(got))) is not None   # its shape, whatever this machine holds
    assert len(json.dumps(got)) < api.SMALL_MOST


# --- E1, E2, decisions 1 and 2: the API takes it, the store keeps it, the pages show it ---------------------------

@pytest.mark.parametrize("change", [
    lambda d: dict(d, more=1),
    lambda d: dict(d, interfaces=[{"name": "eth0", "mac": "00:00:5E:00:53:01", "ipv4": [], "ipv6": []}]),
    lambda d: dict(d, interfaces=[{"name": "eth0", "mac": None, "ipv4": ["2001:db8::1"], "ipv6": []}]),
    lambda d: dict(d, interfaces=[{"name": "eth%d" % i, "mac": None, "ipv4": [], "ipv6": []} for i in range(17)]),
    lambda d: dict(d, interfaces=[{"name": "eth0", "mac": None, "ipv4": ["192.0.2.%d" % i for i in range(9)],
                                   "ipv6": []}]),
    lambda d: dict(d, host="alpha\nhost.example"),
    lambda d: dict(d, host="h" * 201),
    lambda d: dict(d, **{"not read": ["a line"] * 33}),
], ids=["a word not its own", "a hardware address not of its form", "an address of the other family",
        "seventeen interfaces", "nine addresses", "a control character", "a host name too long", "too many lines"])
def test_an_identity_not_of_its_shape_is_refused_whole_and_nothing_is_written(alpha, change):
    s, tenant = alpha["store"], alpha["tenant"]
    got = enrol(alpha["app"], s, tenant, identity=change(said()))
    assert got.status_code == 400 and s.endpoint(tenant, "alpha-1.example") is None


def test_the_store_keeps_the_last_said_with_its_time_and_apart_where_the_console_heard_it_from(alpha):
    s, tenant, app = alpha["store"], alpha["tenant"], alpha["app"]
    credential = enrol(app, s, tenant, identity=said()).json()["credential"]
    held = s.endpoint(tenant, "alpha-1.example")
    assert json.loads(held["identity"]) == said() and held["identity_at"] == START
    assert (held["host"], held["address"], held["os"], held["origin"]) == (
        "alpha-host.example", "192.0.2.10", "linux", "testclient")
    alpha["clock"].t += 60
    assert beat(app, credential, said(v4=(), v6=("2001:db8::20",))).status_code == 200
    held = s.endpoint(tenant, "alpha-1.example")
    assert held["address"] == "2001:db8::20" and held["identity_at"] == web.written(web.seconds(START) + 60)
    assert beat(app, credential, None).status_code == 200   # an agent before 0.7.0 says none: the last is kept
    assert json.loads(s.endpoint(tenant, "alpha-1.example")["identity"])["interfaces"][0]["ipv6"] == ["2001:db8::20"]


def test_the_fleet_shows_and_finds_a_machine_by_what_it_says_within_the_tenant_alone(alpha):
    s, tenant, app, c = alpha["store"], alpha["tenant"], alpha["app"], alpha["client"]
    enrol(app, s, tenant, "alpha-1.example", said())
    enrol(app, s, tenant, "alpha-2.example", said(host="alpha-other.example", macs=("00:00:5e:00:53:02",),
                                                  v4=("192.0.2.11",), v6=()))
    s.endpoint_heard(tenant, "alpha-3.example", "0.19.0", "p", [], web.now())   # said nothing of itself
    beta = store.new_tenant_id()
    s.tenant_add(beta, "Beta organisation", web.now())
    s.endpoint_heard(beta, "beta-1.example", "0.19.0", "p", [], web.now(), origin="198.51.100.70", identity=said(
        host="beta-host.example", macs=("00:00:5e:00:53:63",), v4=("198.51.100.7",), v6=()))
    page = c.get("/fleet")
    for text in (words.HOST, words.ADDRESS, words.OS, "alpha-host.example", "192.0.2.10", ">linux<", words.NOT_SAID):
        assert text in page.text
    for q, found in (("ALPHA-HOST", ["alpha-1.example"]), ("00:00:5e:00:53:02", ["alpha-2.example"]),
                     ("2001:db8::10", ["alpha-1.example"]), ("192.0.2.1", ["alpha-1.example", "alpha-2.example"]),
                     ("testclient", ["alpha-1.example", "alpha-2.example"]), ("alpha-3", ["alpha-3.example"]),
                     ("beta", []), ("198.51.100.7", []), ("00:00:5e:00:53:63", []), ("%", []), ("_", [])):
        page = c.get("/fleet", params={"q": q})
        assert names_on(page) == found, q
        assert (words.SEARCH_NONE in page.text) == (not found)
    assert [e["name"] for e in s.endpoints(beta, search="alpha")] == []
    assert [e["name"] for e in s.endpoints(beta, search="198.51.100.70")] == ["beta-1.example"]


def test_the_endpoint_s_page_shows_all_it_says_under_two_headings(alpha):
    s, tenant, app, c = alpha["store"], alpha["tenant"], alpha["app"], alpha["client"]
    enrol(app, s, tenant, identity=said(nots=["the interface wg0: no hardware address is given by the system"],
                                        macs=("00:00:5e:00:53:01", None)))
    page = html.unescape(c.get("/endpoint", params={"name": "alpha-1.example"}).text)
    for text in (words.IDENTITY, words.HEARD_FROM, words.HEARD_FROM_SAYS, "alpha-host.example", "00:00:5e:00:53:01",
                 "192.0.2.10", "2001:db8::10", "Ubuntu 26.04 LTS (kernel 7.0.0)", "testclient", words.NOT_READ_SAID,
                 "the interface wg0: no hardware address is given by the system", words.NOT_READ):
        assert text in page
    assert page.index(words.IDENTITY) < page.index("alpha-host.example") < page.index(words.HEARD_FROM) < page.index(
        "testclient")
    s.endpoint_heard(tenant, "alpha-3.example", "0.19.0", "p", [], web.now())
    page = html.unescape(c.get("/endpoint", params={"name": "alpha-3.example"}).text)
    assert words.IDENTITY_NONE in page and words.ORIGIN_NONE in page


# --- E3, decision 3: a change of identity is said ------------------------------------------------------------------

def test_a_changed_host_or_address_is_a_finding_with_no_alarm_and_other_hardware_one_with_an_alarm(alpha):
    s, tenant, app, clock_ = alpha["store"], alpha["tenant"], alpha["app"], alpha["clock"]
    credential = enrol(app, s, tenant, identity=said()).json()["credential"]
    assert beat(app, credential, said()).status_code == 200
    clock_.t += 60
    beat(app, credential, said(host="alpha-host-2.example"))
    clock_.t += 60
    beat(app, credential, said(host="alpha-host-2.example", v4=("192.0.2.20",)))
    clock_.t += 60
    beat(app, credential, said(host="alpha-host-2.example", v4=("192.0.2.20",), macs=("00:00:5e:00:53:01",
                                                                                      "00:00:5e:00:53:05")))
    clock_.t += 60
    beat(app, credential, said(host="beta-host.example", macs=("00:00:5e:00:53:99",)))
    rows = [r for r in s.findings(tenant) if r["kind"] in IDENTITY_KINDS]
    assert [(r["kind"], r["alarm"], r["at"]) for r in rows] == [
        (store.IDENTITY_CHANGED, 0, web.written(web.seconds(START) + 60)),
        (store.IDENTITY_CHANGED, 0, web.written(web.seconds(START) + 120)),
        (store.OTHER_MACHINE, 1, web.written(web.seconds(START) + 240))]
    assert rows[0]["detail"] == "its host name was alpha-host.example; now alpha-host-2.example"
    assert rows[1]["detail"] == "its addresses were 192.0.2.10, 2001:db8::10; now 192.0.2.20, 2001:db8::10"
    assert "00:00:5e:00:53:01, 00:00:5e:00:53:05" in rows[2]["detail"] and "none the same" in rows[2]["detail"]
    page = html.unescape(alpha["client"].get("/findings").text)
    assert words.FINDING_KINDS[store.OTHER_MACHINE] in page and words.FINDING_KINDS[store.IDENTITY_CHANGED] in page


def test_hardware_addresses_not_read_before_or_now_are_no_other_machine(alpha):
    s, tenant, app = alpha["store"], alpha["tenant"], alpha["app"]
    credential = enrol(app, s, tenant, identity=said(macs=(None,))).json()["credential"]
    beat(app, credential, said(macs=("00:00:5e:00:53:07",)))
    beat(app, credential, said(macs=(None,)))
    assert [r for r in s.findings(tenant) if r["kind"] in IDENTITY_KINDS] == []


def test_a_second_tenant_neither_reads_nor_changes_the_first_s_identity_nor_finds_it(url):
    with store.open_empty(url) as s:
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
        assert [e["name"] for e in s.endpoints(second, search="00:00:5e:00:53:63")] == ["ep.example"]
        for tenant in (first, second):
            assert [r for r in s.findings(tenant) if r["kind"] in IDENTITY_KINDS] == []


# --- E4, E5, decisions 4 and 5: "Add a machine" on the Enrolment page ---------------------------------------------

@pytest.fixture
def reachable(tmp_path, clock):
    cert = tmp_path / "console.crt"
    cert.write_text(SELF)
    folder = tmp_path / "bundles"
    folder.mkdir()
    name = machine.bundle_name()
    (folder / (name + ".tar")).write_bytes(BUNDLE_BYTES)
    (folder / (name + ".tar.sha256")).write_text("%s  %s.tar\n" % (hashlib.sha256(BUNDLE_BYTES).hexdigest(), name))
    s, code, _ = made(fx.sqlite_url(tmp_path))
    application = web.app(s, cert=str(cert), listen=("0.0.0.0", 8443), bundles=str(folder))
    c = TestClient(application, base_url=CONSOLE, follow_redirects=False)
    assert first_run(c, code).status_code == 200
    assert sign_in(c, "Alpha organisation", "alpha-admin").status_code == 303
    yield {"store": s, "client": c, "app": application, "tenant": s.tenant_named("Alpha organisation"),
           "cert": str(cert), "bundles": folder, "clock": clock}
    s.close()


def ask_machine(c, **data):
    page = c.get("/enrolment")
    return c.post("/enrolment", data=dict({"form": form_of(page), "act": "machine", "system": "linux",
                                           "mine": PASSWORD}, **data))


def test_an_administrator_is_given_a_token_for_one_use_and_one_hour_and_a_script_made_for_this_console(reachable):
    s, tenant, c = reachable["store"], reachable["tenant"], reachable["client"]
    page = html.unescape(c.get("/enrolment").text)
    assert words.ADD_MACHINE in page and SELF_FINGERPRINT in page and words.MACHINE_WINDOWS in page
    got = ask_machine(c)
    page = html.unescape(got.text)
    assert got.status_code == 200 and words.MACHINE_MADE in page
    (token,) = re.findall(r'<code class="mono">([0-9a-f]{32}\.[A-Za-z0-9_-]{32,})</code>', got.text)
    (held,) = s.tokens(tenant)
    assert (held["uses"], held["used"], held["ends"]) == (1, 0, web.written(web.seconds(START) + 3600))
    assert held["digest"] == store.digest_of(token.partition(".")[2])
    assert "made to add one machine (linux): one use, one hour" in s.record(tenant, newest=True, limit=1)[0]["what"]
    facts = machine.certificate_facts(reachable["cert"])
    bundle_ = machine.endpoint_bundle(str(reachable["bundles"]))
    script = machine.make("console.example", 8443, facts, bundle_)
    assert machine.command(script) in page and token not in script
    for line in ("SERVER='https://console.example:8443'", "FINGERPRINT='%s'" % facts["fingerprint"],
                 "DIGEST='%s'" % hashlib.sha256(BUNDLE_BYTES).hexdigest(), "GIVE_CA='yes'"):
        assert line in script
    assert words.machine_checks(SELF_FINGERPRINT, bundle_["digest"], True) in page
    download = c.get("/enrolment/add-machine.sh")
    assert download.status_code == 200 and download.text == script
    assert download.headers["content-disposition"] == "attachment; filename=raqib2-add-machine.sh"
    assert script.isascii() and "<script" not in got.text.lower()


def test_a_wrong_password_a_system_not_built_and_a_role_not_an_administrator_make_nothing(reachable):
    s, tenant, c, app = reachable["store"], reachable["tenant"], reachable["client"], reachable["app"]
    assert ask_machine(c, mine="not the password").status_code == 403
    got = ask_machine(c, system="windows")
    assert got.status_code == 400 and words.MACHINE_SYSTEM_WRONG in html.unescape(got.text)
    add_account(s, tenant, "alpha-analyst", "analyst")
    other = TestClient(app, base_url=CONSOLE, follow_redirects=False)
    assert sign_in(other, "Alpha organisation", "alpha-analyst").status_code == 303
    assert ask_machine(other).status_code == 403 and other.get("/enrolment/add-machine.sh").status_code == 403
    assert s.tokens(tenant) == []


@pytest.mark.parametrize("how, said", [
    ("loopback", "LOOPBACK_ALONE"), ("no certificate", "LOOPBACK_ALONE"), ("origin", "BEHIND_ORIGIN"),
    ("no bundle", "NO_BUNDLE"), ("bundle differs", "BUNDLE_DIFFERS"), ("reached by loopback", "REACHED_BY_LOOPBACK"),
    ("certificate not read", "CERTIFICATE_NOT_READ")])
def test_where_no_script_can_be_made_the_page_says_why_and_what_makes_one_and_nothing_is_made(reachable, how, said):
    s, tenant = reachable["store"], reachable["tenant"]
    kwargs = {"cert": reachable["cert"], "listen": ("0.0.0.0", 8443), "bundles": str(reachable["bundles"])}
    base = CONSOLE
    if how == "loopback":
        kwargs["listen"] = ("127.0.0.1", 8443)
    elif how == "no certificate":
        kwargs = {}
    elif how == "origin":
        kwargs = {"origin": "https://console.example"}
    elif how == "no bundle":
        kwargs["bundles"] = None
    elif how == "bundle differs":
        (reachable["bundles"] / (machine.bundle_name() + ".tar")).write_bytes(b"another")
    elif how == "reached by loopback":
        base = "https://127.0.0.1:8443"
    else:
        (reachable["bundles"] / "garbage.crt").write_text("not a certificate")
        kwargs["cert"] = str(reachable["bundles"] / "garbage.crt")
    c = TestClient(web.app(s, **kwargs), base_url=base, follow_redirects=False)
    assert sign_in(c, "Alpha organisation", "alpha-admin").status_code == 303
    assert getattr(words, said) in html.unescape(c.get("/enrolment").text)
    got = ask_machine(c)
    assert got.status_code == 400 and getattr(words, said) in html.unescape(got.text)
    assert c.get("/enrolment/add-machine.sh").status_code == 404 and s.tokens(tenant) == []


def test_the_bundle_is_served_to_a_good_token_alone_and_a_bad_one_gets_the_one_answer_slowed(reachable):
    s, tenant, app = reachable["store"], reachable["tenant"], reachable["app"]
    c = TestClient(app, base_url=CONSOLE)
    none_ = TestClient(web.app(s, cert=reachable["cert"], listen=("0.0.0.0", 8443)), base_url=CONSOLE)
    bad = {"authorization": "Bearer %s.%s" % (tenant, "x" * 43)}
    answers = [c.get("/api/v1/bundle"), c.get("/api/v1/bundle", headers=bad), none_.get("/api/v1/bundle", headers=bad)]
    assert [(a.status_code, a.json()) for a in answers] == [(401, {"word": "refused"})] * 3
    good = token_of(s, tenant, uses=1)
    got = c.get("/api/v1/bundle", headers={"authorization": "Bearer " + good})
    assert got.status_code == 200 and got.content == BUNDLE_BYTES
    assert none_.get("/api/v1/bundle", headers={"authorization": "Bearer " + good}).json() == {"word": "no bundle"}
    statuses = [c.get("/api/v1/bundle", headers=bad).status_code for _ in range(4)]
    assert 429 in statuses and set(statuses) <= {401, 429}   # A-1: past the free attempts, the source waits
    assert c.get("/api/v1/bundle", headers={"authorization": "Bearer " + good}).status_code == 200   # read first
    assert s.tokens(tenant)[0]["used"] == 0   # fetching the bundle uses nothing: the enrolment uses the token
    assert enrol(app, s, tenant, identity=said()).status_code == 200


def test_the_console_reads_its_certificate_s_fingerprint_and_whether_it_is_self_issued(tmp_path):
    (tmp_path / "self.crt").write_text("some words before\n" + SELF + LEAF)
    (tmp_path / "leaf.crt").write_text(LEAF)
    (tmp_path / "none.crt").write_text("-----BEGIN CERTIFICATE-----\nAAAA\n-----END CERTIFICATE-----\n")
    facts = machine.certificate_facts(str(tmp_path / "self.crt"))
    assert facts["self_issued"] is True and machine.colons(facts["fingerprint"]) == SELF_FINGERPRINT
    assert machine.certificate_facts(str(tmp_path / "leaf.crt"))["self_issued"] is False
    assert machine.certificate_facts(str(tmp_path / "none.crt")) is None
    assert machine.certificate_facts(str(tmp_path / "missing.crt")) is None
    leaf = machine.certificate_facts(str(tmp_path / "leaf.crt"))
    bundle_ = {"name": machine.bundle_name(), "digest": "ab" * 32}
    assert "GIVE_CA='no'" in machine.make("192.0.2.10", 8443, leaf, bundle_)
    assert "SERVER='https://[2001:db8::10]:8443'" in machine.make("2001:db8::10", 8443, leaf, bundle_)
    for host in ("console.example;", "a b", "", "-console.example"):
        with pytest.raises(machine.Refused):
            machine.make(host, 8443, leaf, bundle_)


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
    assert (tmp_path / "one" / bundle.ENDPOINT / (path.name + ".sha256")).read_text() == "%s  %s\n" % (
        digests[0], path.name)
    with tarfile.open(str(path)) as tar:
        members = tar.getmembers()
    assert [m.name for m in members] == ["raqib2-9.9.9-linux-agent", "raqib2-9.9.9-linux-agent/SHA256SUMS",
                                         "raqib2-9.9.9-linux-agent/install-agent.sh",
                                         "raqib2-9.9.9-linux-agent/wheels",
                                         "raqib2-9.9.9-linux-agent/wheels/a-made-up.whl"]
    assert {(m.uid, m.gid, m.mtime) for m in members} == {(0, 0, 315532800)}
    assert [m.mode for m in members if m.name.endswith(".sh")] == [0o755]
