"""ADR-0013: the installation's settings on the console (P3.4) - E1 to E5, and decision 10's tests on a real console
run by `server run` on loopback, every wait bounded. Every key and certificate is made here as the tests run, by
`cryptography`, in the test's own folder, never in the tree. The pages run in process under starlette's test client
too; the store's tests run on SQLite and on each database RAQIB2_TEST_DATABASES names; none skips."""

import datetime
import html
import inspect
import ipaddress
import json
import os
import re
import socket
import ssl
import stat
import subprocess
import sys
import threading
import time

import httpx
import pytest
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec, rsa
from cryptography.x509.oid import ExtendedKeyUsageOID, NameOID
from starlette.testclient import TestClient

import server_fixtures as fx
from raqib2 import cli, service
from raqib2.server import installation, machine, store, web, words
from test_server_provider import code_now, provider_installation
from test_server_web import (FACTOR_KEY, PASSWORD, Clock, add_account, fast_digests, first_run,  # noqa: F401
                             form_of, sign_in, url)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOST = "console.example"
BASE = "https://" + HOST
NOTICE = re.compile(r'<p class="notice[^"]*"[^>]*>(.*?)</p>', re.S)
CONFIRM = re.compile(r'name="confirm" value="([^"]+)"')
LONG = 600   # seconds: no test waits past this, and each of its waits has a bound of its own below it


@pytest.fixture
def clock(monkeypatch):
    """The console's one clock function, replaced - set to the real clock's now, by which the certificates are made
    and the standard library's handshakes judge them."""
    replaced = Clock()
    replaced.t = time.time()
    monkeypatch.setattr(web, "now", replaced)
    return replaced


# --- keys and certificates, made as the tests run -------------------------------------------------------------------

def moment(days=0, minutes=0):
    return datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(days=days, minutes=minutes)


class Made:
    """A key and its certificate, made here: issued by an authority made here, or by itself."""

    def __init__(self, names=(HOST, "127.0.0.1"), issuer=None, key=None, days=30, starts=-5, ca=False,
                 usage=ExtendedKeyUsageOID.SERVER_AUTH, cn=None):
        self.key = key or ec.generate_private_key(ec.SECP256R1())
        signer = issuer.key if issuer is not None else self.key
        subject = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, cn or (names[0] if names else "made"))])
        built = (x509.CertificateBuilder().subject_name(subject)
                 .issuer_name(issuer.cert.subject if issuer is not None else subject)
                 .public_key(self.key.public_key()).serial_number(x509.random_serial_number())
                 .not_valid_before(moment(minutes=starts)).not_valid_after(moment(days=days))
                 .add_extension(x509.BasicConstraints(ca=ca, path_length=None), critical=True)
                 .add_extension(x509.SubjectKeyIdentifier.from_public_key(self.key.public_key()), critical=False)
                 .add_extension(x509.AuthorityKeyIdentifier.from_issuer_public_key(signer.public_key()),
                                critical=False))
        if ca:
            built = built.add_extension(x509.KeyUsage(True, False, False, False, False, True, True, False, False),
                                        critical=True)
        else:
            built = built.add_extension(x509.ExtendedKeyUsage([usage]), critical=False)
        general = []
        for name in names:
            try:
                general.append(x509.IPAddress(ipaddress.ip_address(name)))
            except ValueError:
                general.append(x509.DNSName(name))
        if general:
            built = built.add_extension(x509.SubjectAlternativeName(general), critical=False)
        self.cert = built.sign(signer, hashes.SHA256())
        self.issuer = issuer

    def pem(self, chain=True):
        held = [self.cert] + ([self.issuer.cert] if chain and self.issuer is not None else [])
        return installation.chain_pem(held)

    def key_pem(self, password=None):
        crypt = (serialization.BestAvailableEncryption(password) if password else serialization.NoEncryption())
        return self.key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, crypt)

    def fingerprint(self):
        return self.cert.fingerprint(hashes.SHA256()).hex()

    def files(self, folder, name):
        cert, key = folder / (name + ".crt"), folder / (name + ".key")
        cert.write_bytes(self.pem())
        key.write_bytes(self.key_pem())
        os.chmod(str(key), 0o600)
        return str(cert), str(key)


@pytest.fixture(scope="module")
def authority():
    return Made(names=(), ca=True, cn="Made-up authority", days=365)


def key_text(made):
    """The base64 body of a key's PEM: what must never stand in a page, a log, a record or the database."""
    lines = made.key_pem().decode("ascii").splitlines()
    return "".join(lines[1:-1])


# --- E1, decisions 3 and 2: judged by cryptography; a key and a request made here ----------------------------------

def test_a_pair_is_judged_by_cryptography_and_each_refusal_says_its_reason(authority):
    good = Made(issuer=authority)
    at = time.time()
    facts = installation.judged(good.pem(), good.key, at)
    assert facts["names"] == [HOST, "127.0.0.1"] and facts["fingerprint"] == good.fingerprint()
    assert facts["kind"] == "EC P-256" and facts["chain"] == 2 and facts["self_issued"] is False
    alone = Made()
    assert installation.judged(alone.pem(), alone.key, at)["self_issued"] is True
    other = Made(issuer=authority)
    refusals = [
        (lambda: installation.judged(good.pem(), other.key, at), words.PAIR_NOT_ITS_KEY),
        (lambda: installation.judged(installation.chain_pem([good.cert, Made(names=(), ca=True).cert]), good.key, at),
         words.pair_chain_order(1, 2)),
        (lambda: installation.judged(Made(issuer=authority, days=0.5, key=good.key).pem(), good.key, at),
         "a day more"),
        (lambda: installation.judged(Made(issuer=authority, starts=60, key=good.key).pem(), good.key, at),
         "does not hold yet"),
        (lambda: installation.judged(Made(names=(), issuer=authority, key=good.key).pem(), good.key, at),
         words.PAIR_NO_NAMES),
        (lambda: installation.key_read(good.key_pem(password=b"a password of the tests")), words.PAIR_KEY_PASSWORD),
        (lambda: installation.key_read(b"not a key"), words.PAIR_KEY_NOT_READ),
        (lambda: installation.chain_read(b"not a certificate"), words.PAIR_CERT_NOT_READ),
        (lambda: installation.chain_read(good.pem() * 5), words.pair_chain_most(installation.CHAIN_MOST)),
    ]
    weak = rsa.generate_private_key(public_exponent=65537, key_size=1024)
    refusals.append((lambda: installation.judged(Made(issuer=authority, key=weak).pem(), weak, at), "RSA of 1024"))
    odd = ec.generate_private_key(ec.SECP521R1())
    refusals.append((lambda: installation.judged(Made(issuer=authority, key=odd).pem(), odd, at), "secp521r1"))
    for call, said in refusals:
        with pytest.raises(installation.Refused) as refused:
            call()
        assert said in str(refused.value), said
        assert key_text(good) not in str(refused.value)
    strong = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    assert installation.judged(Made(issuer=authority, key=strong).pem(), strong, at)["kind"] == "RSA 2048"
    p384 = ec.generate_private_key(ec.SECP384R1())
    assert installation.judged(Made(issuer=authority, key=p384).pem(), p384, at)["kind"] == "EC P-384"


def test_a_key_and_a_request_are_made_here_for_the_names_given_and_names_not_of_their_form_are_refused():
    assert installation.names_of("Console.Example, 192.0.2.10 console.example") == [HOST, "192.0.2.10"]
    for typed in ("", "a_b.example", "console.example%1", "x" * 70 + ".example", "-a.example", "2001:db8::1%eth0"):
        with pytest.raises(installation.Refused):
            installation.names_of(typed)
    with pytest.raises(installation.Refused):
        installation.names_of(" ".join("n%d.example" % i for i in range(installation.NAMES_MOST + 1)))
    for kind in ("ec-p256", "ec-p384", "rsa-2048"):
        key, text = installation.request_made([HOST, "192.0.2.10"], kind)
        request = x509.load_pem_x509_csr(text.encode("ascii"))
        assert request.is_signature_valid and request.public_key() == key.public_key()
        san = request.extensions.get_extension_for_class(x509.SubjectAlternativeName).value
        assert san.get_values_for_type(x509.DNSName) == [HOST]
        assert [str(a) for a in san.get_values_for_type(x509.IPAddress)] == ["192.0.2.10"]
        assert installation.key_kind(key) == installation.KINDS[kind]
    with pytest.raises(installation.Refused):
        installation.request_made([HOST], "dsa-1024")


# --- E2, decision 5: tried by a handshake with itself, in process, bounded ------------------------------------------

def test_a_pair_is_tried_by_a_handshake_with_itself_and_one_that_does_not_serve_is_refused(tmp_path, authority):
    good = Made(issuer=authority)
    cert, key = good.files(tmp_path, "good")
    anchor = authority.pem().decode("ascii")
    made = installation.context(cert, key)
    assert installation.tried(made, anchor, HOST) == good.fingerprint()
    assert installation.tried(made, anchor, "127.0.0.1") == good.fingerprint()
    with pytest.raises(installation.Refused) as refused:
        installation.tried(made, anchor, "other.example")
    assert refused.value.kind == "name"
    clients = Made(issuer=authority, usage=ExtendedKeyUsageOID.CLIENT_AUTH)   # a certificate made for clients
    with pytest.raises(installation.Refused) as refused:
        installation.tried(installation.context(*clients.files(tmp_path, "clients")), anchor, HOST)
    assert refused.value.kind == "chain" and "does not serve" in str(refused.value)
    stranger = Made(issuer=Made(names=(), ca=True, cn="Another authority"))
    with pytest.raises(installation.Refused):   # by an authority its own chain does not hold
        installation.tried(installation.context(*stranger.files(tmp_path, "stranger")), anchor, HOST)
    mixed = tmp_path / "mixed.key"
    mixed.write_bytes(Made().key_pem())
    with pytest.raises(installation.Refused) as refused:   # a key not the certificate's: not loaded
        installation.context(cert, str(mixed))
    assert "could not be loaded" in str(refused.value)
    ticks = iter(range(0, 1000, 10))
    with pytest.raises(installation.Refused) as refused:   # its bound: a clock that has passed it
        installation.tried(made, anchor, HOST, seconds=5, mono=lambda: next(ticks))
    assert "did not end within" in str(refused.value)


def test_serving_puts_a_new_pair_in_force_for_new_connections_by_the_sni_callback(tmp_path, authority):
    first, second = Made(issuer=authority), Made(issuer=authority)
    serving = installation.Serving(installation.context(*first.files(tmp_path, "first")))
    anchor = authority.pem().decode("ascii")
    assert installation.tried(serving.front, anchor, "127.0.0.1") == first.fingerprint()   # no name sent: an address
    serving.put(installation.context(*second.files(tmp_path, "second")))
    assert installation.tried(serving.front, anchor, "127.0.0.1") == second.fingerprint()
    assert installation.tried(serving.front, anchor, HOST) == second.fingerprint()


# --- E3, decision 6: the new certificate judged by the trust handed out ---------------------------------------------

def test_the_trust_handed_out_judges_a_new_certificate_by_cryptography(authority):
    at = time.time()
    own = Made()
    other = Made()
    issued = Made(issuer=authority)
    own_pem = own.pem().decode("ascii")
    assert installation.covered("self", own_pem, [own.cert], HOST, at)[0] is True
    assert installation.covered("self", own_pem, [other.cert], HOST, at) == (False, words.TRUST_SELF_JUDGED)
    assert installation.covered("self", None, [own.cert], HOST, at) == (False, words.TRUST_SELF_NONE)
    assert installation.covered("store", None, [issued.cert, authority.cert], HOST, at,
                                anchors=lambda: [authority.cert]) == (True, words.TRUST_STORE_JUDGED)
    assert installation.covered("store", None, [issued.cert], "other.example", at,
                                anchors=lambda: [authority.cert])[0] is False
    assert installation.covered("store", None, [own.cert], HOST, at, anchors=lambda: [authority.cert])[0] is False
    assert installation.covered("store", None, [issued.cert], HOST, at, anchors=lambda: []) == (
        False, words.TRUST_STORE_NONE)
    assert all(isinstance(c, x509.Certificate) for c in installation.anchors_of_server())   # read, bounded


# --- E1, decision 4: the closed folder ------------------------------------------------------------------------------

def test_the_closed_folder_is_the_service_s_alone_and_its_files_are_written_whole(tmp_path):
    state = tmp_path / "state"
    state.mkdir()
    assert installation.settings_read(str(state)) is None and installation.closed(str(state)) is None
    settings = dict(installation.DEFAULT, listen="127.0.0.1:9443")
    installation.settings_write(str(state), settings)
    folder = state / installation.FOLDER
    assert stat.S_IMODE(os.lstat(str(folder)).st_mode) == 0o700
    assert stat.S_IMODE(os.lstat(str(folder / installation.SETTINGS)).st_mode) == 0o600
    assert installation.settings_read(str(state)) == settings
    assert [n for n in os.listdir(str(folder)) if n.endswith(".new")] == []
    with pytest.raises(ValueError):
        installation.settings_write(str(state), dict(settings, listen="console.example:443"))
    (folder / installation.SETTINGS).write_text('{"format": 1}')
    with pytest.raises(installation.Refused, match="not of its form"):
        installation.settings_read(str(state))
    os.chmod(str(folder / installation.SETTINGS), 0o644)
    with pytest.raises(installation.Refused, match="open to others"):
        installation.settings_read(str(state))
    os.chmod(str(folder), 0o755)
    with pytest.raises(installation.Refused, match="open to others"):
        installation.closed(str(state))
    os.chmod(str(folder), 0o700)
    linked = tmp_path / "linked"
    linked.mkdir()
    os.symlink(str(state / installation.FOLDER), str(linked / installation.FOLDER))
    with pytest.raises(installation.Refused, match="not a folder"):
        installation.closed(str(linked))
    pid, path = installation.pair_new(str(state))
    assert stat.S_IMODE(os.lstat(path).st_mode) == 0o700 and installation.PAIR_ID.match(pid)
    installation.pairs_swept(str(state), {None})
    assert not os.path.exists(path)


# --- E2, E4, decisions 5, 7: a start composed, each fall-back said --------------------------------------------------

class Bound:
    """A socket a start bound, stood in by its address: a test's start binds nothing unless it means to."""

    def __init__(self, refused=()):
        self.refused, self.asked = set(refused), []

    def __call__(self, address, port):
        self.asked.append(installation.listen_text(address, port))
        if installation.listen_text(address, port) in self.refused:
            raise OSError(98, "Address already in use")
        return ("bound", installation.listen_text(address, port))


def unit_of(cert=None, key=None, listen="127.0.0.1:8443", origin=None):
    address, port = installation.listen_of(listen)
    return {"address": address, "port": port, "cert": cert, "key": key, "origin": origin}


def kept_pair(state, made):
    pid, folder = installation.pair_new(state)
    installation.write(os.path.join(folder, installation.CERT), made.pem())
    installation.write(os.path.join(folder, installation.KEY), made.key_pem())
    return pid


def test_a_start_takes_the_console_s_settings_over_the_unit_s_and_falls_back_from_what_it_cannot_take(
        tmp_path, authority):
    state = str(tmp_path / "state")
    os.mkdir(state)
    own = Made(issuer=authority)
    unit = unit_of(*own.files(tmp_path, "unit"), listen="0.0.0.0:8443")
    plain = installation.started(state, unit, bind=Bound())
    assert (plain.source, plain.sock, plain.rules, plain.fell) == (installation.UNIT, ("bound", "0.0.0.0:8443"), [],
                                                                    [])
    first, second = Made(issuer=authority), Made(issuer=authority)
    p1, p2 = kept_pair(state, first), kept_pair(state, second)
    installation.settings_write(state, dict(installation.DEFAULT, pair=p2, before=p1, listen="127.0.0.1:9443",
                                            listen_before="127.0.0.1:9444"))
    got = installation.started(state, unit, bind=Bound())
    assert got.source == p2 and got.fell == [] and got.sock == ("bound", "127.0.0.1:9443")
    assert got.rules == [words.start_rules_pair(p2, unit["cert"]), words.start_rules_listen("127.0.0.1:9443",
                                                                                            "0.0.0.0:8443")]
    with open(installation.pair_paths(state, p2)[0], "wb") as handle:   # the pair in force cannot be loaded
        handle.write(b"no certificate")
    binder = Bound(refused=["127.0.0.1:9443"])   # and its address cannot be listened on
    got = installation.started(state, unit, bind=binder)
    assert got.source == p1 and got.sock == ("bound", "127.0.0.1:9444") and binder.asked == ["127.0.0.1:9443",
                                                                                            "127.0.0.1:9444"]
    assert got.fell[0].startswith("the  certificate set on the console (%s) could not be loaded" % p2[:12])
    assert got.fell[1] == words.start_pair_before(p1)
    assert "could not be listened on (Address already in use)" in got.fell[2]
    assert got.fell[3] == words.start_listen_before("127.0.0.1:9444")
    os.unlink(installation.pair_paths(state, p1)[1])   # the one before neither: the unit's own; nor either address
    got = installation.started(state, unit, bind=Bound(refused=["127.0.0.1:9443", "127.0.0.1:9444"]))
    assert got.source == installation.UNIT and got.cert == unit["cert"] and got.sock == ("bound", "0.0.0.0:8443")
    assert words.start_pair_unit(unit["cert"]) in got.fell and words.start_listen_unit("0.0.0.0:8443") in got.fell
    installation.settings_write(state, dict(installation.DEFAULT, listen="192.0.2.10:8443"))   # beyond loopback
    loop = unit_of()                                                                          # with no certificate
    got = installation.started(state, loop, bind=Bound())
    assert got.sock == ("bound", "127.0.0.1:8443") and got.cert is None
    assert words.start_listen_not_allowed("listen", "192.0.2.10:8443", words.INSTALLATION_BEYOND_LOOPBACK) in got.fell
    installation.settings_write(state, dict(installation.DEFAULT, pair=p2, origin="https://proxy.example"))
    got = installation.started(state, unit_of(*own.files(tmp_path, "unit"), listen="127.0.0.1:8443"), bind=Bound())
    assert got.origin == "https://proxy.example" and got.cert is None and words.START_PAIR_BEHIND in got.rules
    got = installation.started(state, unit, bind=Bound())   # behind a proxy on the unit's 0.0.0.0: the unit's whole
    assert got.origin is None and got.source == installation.UNIT and got.sock == ("bound", "0.0.0.0:8443")
    assert any(line.startswith("the console's settings make no whole") for line in got.fell)
    os.chmod(os.path.join(state, installation.FOLDER, installation.SETTINGS), 0o644)   # not believed: the unit's
    got = installation.started(state, unit, bind=Bound())
    assert got.source == installation.UNIT and "cannot be believed" in got.fell[0] and got.rules == []
    with pytest.raises(OSError):   # even the unit's own cannot be listened on: as a console of an earlier number
        installation.started(state, unit, bind=Bound(refused=["0.0.0.0:8443"]))


def test_forget_puts_the_settings_aside_closed_and_the_next_start_writes_it_once(tmp_path):
    state = tmp_path / "state"
    state.mkdir()
    assert cli.main(["server", "forget", "--state", str(state)]) == 0
    installation.settings_write(str(state), dict(installation.DEFAULT, listen="127.0.0.1:9443"))
    assert cli.main(["server", "forget", "--state", str(state)]) == 0
    assert not os.path.exists(str(state / installation.FOLDER))
    (aside,) = [n for n in os.listdir(str(state)) if n.startswith(installation.FORGOTTEN)]
    assert stat.S_IMODE(os.lstat(str(state / aside)).st_mode) == 0o700
    assert installation.forgotten_unsaid(str(state)) == [(aside, aside[len(installation.FORGOTTEN):])]
    installation.forgotten_said(str(state), aside)
    assert installation.forgotten_unsaid(str(state)) == []
    assert installation.started(str(state), unit_of(), bind=Bound()).settings is None


# --- E1, E3, E4: the page, in process -------------------------------------------------------------------------------

def console(tmp_path, s, made=None, state=True, restarts=False, serving=True, origin=None, listen=("0.0.0.0", 8443)):
    """A console over the store s serving made's pair (the unit's own), its state in the test's folder."""
    cert = key = None
    if made is not None:
        cert, key = made.files(tmp_path, "unit")
    folder = None
    if state:
        folder = tmp_path / "state"
        folder.mkdir(exist_ok=True)
        folder = str(folder)
    application = web.app(s, origin=origin, cert=cert, key=key, listen=listen, factor_key=FACTOR_KEY, state=folder,
                          restarts=restarts)
    if serving and cert is not None:
        application.console.serving = installation.Serving(installation.context(cert, key))
    return application


def page_of(application):
    return TestClient(application, base_url=BASE, follow_redirects=False)


@pytest.fixture
def one(tmp_path, clock, authority, monkeypatch):
    """An installation of one organisation, its administrator signed in; the console serves a certificate of the
    tests' authority, which this server's own store - as the tests stand it in - holds."""
    monkeypatch.setattr(installation, "anchors_of_server", lambda: [authority.cert])
    s = store.make(fx.sqlite_url(tmp_path))
    code, tenant = "a-made-up-one-time-code-of-the-tests", store.new_tenant_id()
    s.tenant_add(tenant, "Alpha organisation", web.now(), code=store.digest_of(code))
    code = tenant + "." + code   # ADR-0023 decision 2: TENANT.CODE
    served = Made(issuer=authority)
    application = console(tmp_path, s, served)
    c = page_of(application)
    assert first_run(c, code).status_code == 200
    assert sign_in(c, "Alpha organisation", "alpha-admin").status_code == 303
    yield {"store": s, "app": application, "client": c, "tenant": s.tenant_named("Alpha organisation"),
           "served": served, "tmp": tmp_path, "state": str(tmp_path / "state"), "clock": clock}
    s.close()


def acted(c, **data):
    page = c.get("/installation")
    assert page.status_code == 200
    return c.post("/installation", data=dict({"form": form_of(page), "mine": PASSWORD}, **data))


def notice(page):
    return html.unescape(" ".join(NOTICE.findall(page.text)))


def everything_said(one, caplog):
    """Every place a key must never stand: the pages, the log, the record, the findings, the database's bytes."""
    s, tenant = one["store"], one["tenant"]
    texts = [caplog.text, one["client"].get("/installation").text, one["client"].get("/record").text,
             one["client"].get("/findings").text, json.dumps(s.record(tenant)), json.dumps(s.findings(tenant))]
    with open(str(one["tmp"] / "store.db"), "rb") as handle:
        texts.append(handle.read().decode("latin-1"))
    return "\n".join(texts)


def test_the_second_way_judges_tries_keeps_and_puts_a_pair_in_force_and_the_key_is_never_shown(one, authority, caplog):
    caplog.set_level("INFO", logger="raqib2.server.web")
    c, console_ = one["client"], one["app"].console
    page = html.unescape(c.get("/installation").text)
    assert words.INSTALLATION_WHOSE_ORGANISATION in page and words.address_held(0) in page
    assert words.trust_now("store", True) in page and one["served"].fingerprint() in page
    new = Made(issuer=authority)
    got = acted(c, act="pair", certificate=new.pem().decode("ascii"), key=new.key_pem().decode("ascii"))
    assert got.status_code == 200 and words.PAIR_NOW in notice(got)
    settings = installation.settings_read(one["state"])
    assert settings["before"] == installation.UNIT and installation.PAIR_ID.match(settings["pair"])
    cert, key = installation.pair_paths(one["state"], settings["pair"])
    assert stat.S_IMODE(os.lstat(key).st_mode) == 0o600 and stat.S_IMODE(os.lstat(cert).st_mode) == 0o600
    assert installation.tried(console_.serving.front, authority.pem().decode("ascii"), HOST) == new.fingerprint()
    assert console_.cert == cert and console_.facts["fingerprint"] == new.fingerprint()
    (line,) = [r for r in one["store"].record(one["tenant"]) if "the console's certificate" in r["what"]]
    assert new.fingerprint() in line["what"] and line["who"] == "alpha-admin"
    said = everything_said(one, caplog)
    assert key_text(new) not in said and key_text(one["served"]) not in said
    for marker in ("PRIVATE KEY", "BEGIN EC"):
        assert marker not in said.replace(new.pem().decode("ascii"), "")
    back = acted(c, act="back")   # the way back: the unit's own again, the console's kept one back
    assert back.status_code == 200 and words.PAIR_NOW in notice(back)
    settings = installation.settings_read(one["state"])
    assert settings["pair"] is None and installation.PAIR_ID.match(settings["before"])
    assert installation.tried(console_.serving.front, authority.pem().decode("ascii"), HOST) == (
        one["served"].fingerprint())


def test_what_is_refused_is_said_with_its_reason_and_nothing_is_kept(one, authority):
    c = one["client"]
    new = Made(issuer=authority)
    cases = [
        (dict(certificate=new.pem().decode("ascii"), key=Made().key_pem().decode("ascii")), words.PAIR_NOT_ITS_KEY),
        (dict(certificate=Made(issuer=authority, days=0.5, key=new.key).pem().decode("ascii"),
              key=new.key_pem().decode("ascii")), "a day more"),
        (dict(certificate=new.pem().decode("ascii"), key=new.key_pem(password=b"x" * 12).decode("ascii")),
         words.PAIR_KEY_PASSWORD),
        (dict(certificate=Made(names=("elsewhere.example",), issuer=authority, key=new.key).pem().decode("ascii"),
              key=new.key_pem().decode("ascii")), words.pair_names_not_host(HOST, ["elsewhere.example"])),
        (dict(certificate=Made(issuer=authority, key=new.key, usage=ExtendedKeyUsageOID.CLIENT_AUTH).pem().decode(
            "ascii"), key=new.key_pem().decode("ascii")), "does not serve"),
    ]
    for data, said in cases:
        got = acted(c, act="pair", **data)
        assert got.status_code == 400 and said in notice(got), said
        assert key_text(new) not in got.text
    assert installation.settings_read(one["state"]) is None
    assert os.listdir(os.path.join(one["state"], installation.FOLDER, installation.PAIRS)) == []
    elsewhere = Made(names=("elsewhere.example",), issuer=authority)   # named in words: taken, by that name
    got = acted(c, act="pair", certificate=elsewhere.pem().decode("ascii"), key=elsewhere.key_pem().decode("ascii"),
                reached="elsewhere.example", silence="accepted")
    assert got.status_code == 200 and words.PAIR_NOW in notice(got)
    wrong = acted(c, act="pair", certificate=new.pem().decode("ascii"), key=new.key_pem().decode("ascii"),
                  mine="not the password")
    assert wrong.status_code == 403 and installation.settings_read(one["state"])["pair"] != (
        installation.settings_read(one["state"])["before"])


def test_where_the_trust_handed_out_does_not_cover_it_a_second_confirmation_in_words_is_asked(tmp_path, clock,
                                                                                               authority):
    s = store.make(fx.sqlite_url(tmp_path))
    try:
        tenant = store.new_tenant_id()
        s.tenant_add(tenant, "Alpha organisation", web.now())
        add_account(s, tenant, "alpha-admin", "administrator")
        for n in range(3):
            s.endpoint_heard(tenant, "ep%d.example" % n, fx.ENGINE_VERSION, "none", [], web.now())
        own = Made()   # made for itself: each machine was handed it
        application = console(tmp_path, s, own)
        c = page_of(application)
        assert sign_in(c, "Alpha organisation", "alpha-admin").status_code == 303
        assert words.trust_now("self", True) in html.unescape(c.get("/installation").text)
        new = Made()
        got = acted(c, act="pair", certificate=new.pem().decode("ascii"), key=new.key_pem().decode("ascii"))
        assert got.status_code == 409
        assert words.pair_silence(3, words.TRUST_SELF_JUDGED, []) in notice(got)
        assert installation.settings_read(str(tmp_path / "state")) is None
        narrower = Made(names=("127.0.0.1", HOST)[1:])
        got = acted(c, act="pair", certificate=narrower.pem().decode("ascii"),
                    key=narrower.key_pem().decode("ascii"))
        assert got.status_code == 409 and "It no longer names 127.0.0.1" in notice(got)
        crafted = acted(c, act="pair", certificate=new.pem().decode("ascii"), key=new.key_pem().decode("ascii"),
                        silence="accepted", confirm="1.00")   # A-1: no confirmation but the refusal's own value
        assert crafted.status_code == 409
        value = CONFIRM.search(crafted.text).group(1)
        other = acted(c, act="pair", certificate=narrower.pem().decode("ascii"),
                      key=narrower.key_pem().decode("ascii"), confirm=value)   # a value of another act
        assert other.status_code == 409
        got = acted(c, act="pair", certificate=new.pem().decode("ascii"), key=new.key_pem().decode("ascii"),
                    confirm=value)
        assert got.status_code == 200, notice(got)
        (line,) = [r for r in s.record(tenant) if "the console's certificate" in r["what"]]
        assert "that was confirmed" in line["what"]
    finally:
        s.close()


def test_the_first_way_makes_a_key_here_shows_its_request_and_takes_the_certificate_for_it(one, authority, caplog):
    caplog.set_level("INFO", logger="raqib2.server.web")
    c = one["client"]
    assert acted(c, act="certificate", certificate="x").status_code == 400   # no request waits
    got = acted(c, act="request", names="console.example, 127.0.0.1", kind="ec-p384")
    assert got.status_code == 200 and words.REQUEST_MADE in notice(got)
    (text,) = re.findall(r'<pre class="mono script">(.*?)</pre>', got.text, re.S)
    request = x509.load_pem_x509_csr(html.unescape(text).encode("ascii"))
    settings = installation.settings_read(one["state"])
    pid = settings["pending"]
    assert settings["names"] == [HOST, "127.0.0.1"] and request.is_signature_valid
    key = installation.request_key(one["state"], pid)
    assert key.public_key() == request.public_key() and installation.key_kind(key) == "EC P-384"
    lines = installation.key_pem(key).decode("ascii").splitlines()
    assert "".join(lines[1:-1]) not in everything_said(one, caplog)
    issued = (x509.CertificateBuilder().subject_name(request.subject).issuer_name(authority.cert.subject)
              .public_key(request.public_key()).serial_number(x509.random_serial_number())
              .not_valid_before(moment(minutes=-5)).not_valid_after(moment(days=90))
              .add_extension(request.extensions.get_extension_for_class(x509.SubjectAlternativeName).value,
                             critical=False)
              .add_extension(x509.ExtendedKeyUsage([ExtendedKeyUsageOID.SERVER_AUTH]), critical=False)
              .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
              .add_extension(x509.SubjectKeyIdentifier.from_public_key(request.public_key()), critical=False)
              .add_extension(x509.AuthorityKeyIdentifier.from_issuer_public_key(authority.key.public_key()),
                             critical=False)
              .sign(authority.key, hashes.SHA256()))
    pem = installation.chain_pem([issued, authority.cert]).decode("ascii")
    got = acted(c, act="certificate", certificate=pem)
    assert got.status_code == 200 and words.PAIR_NOW in notice(got)
    settings = installation.settings_read(one["state"])
    assert settings["pair"] == pid and settings["pending"] is None
    assert one["app"].console.facts["fingerprint"] == issued.fingerprint(hashes.SHA256()).hex()


def test_the_address_the_port_and_the_proxy_are_judged_as_server_run_judges_and_take_force_at_the_next_start(one):
    c = one["client"]
    for data, said in ((dict(listen="console.example:443"), words.INSTALLATION_LISTEN_WRONG),
                       (dict(listen="192.0.2.10:443", origin="https://proxy.example"),
                        words.INSTALLATION_ORIGIN_LOOPBACK),
                       (dict(listen="127.0.0.1:8443", origin="http://proxy.example"),
                        words.INSTALLATION_ORIGIN_WRONG)):
        got = acted(c, act="address", **data)
        assert got.status_code == 400 and said in notice(got), data
    got = acted(c, act="address", listen="192.0.2.10:443")
    assert got.status_code == 200 and words.ADDRESS_DONE in notice(got)
    settings = installation.settings_read(one["state"])
    assert (settings["listen"], settings["listen_before"], settings["origin"]) == ("192.0.2.10:443", "0.0.0.0:8443",
                                                                                   "")
    assert any("the address 192.0.2.10:443" in r["what"] for r in one["store"].record(one["tenant"]))
    assert acted(c, act="restart").status_code == 400   # its unit was not said to start it again


def test_beyond_loopback_without_a_certificate_is_refused_and_a_console_with_no_state_says_what_it_cannot_do(
        tmp_path, clock):
    s = store.make(fx.sqlite_url(tmp_path))
    try:
        tenant = store.new_tenant_id()
        s.tenant_add(tenant, "Alpha organisation", web.now())
        add_account(s, tenant, "alpha-admin", "administrator")
        c = page_of(console(tmp_path, s, listen=("127.0.0.1", 8443)))
        assert sign_in(c, "Alpha organisation", "alpha-admin").status_code == 303
        page = html.unescape(c.get("/installation").text)
        assert words.INSTALLATION_SERVED_NONE in page and words.INSTALLATION_NO_RESTART in page
        got = acted(c, act="address", listen="192.0.2.10:443")
        assert got.status_code == 400 and words.INSTALLATION_BEYOND_LOOPBACK in notice(got)
        older = page_of(console(tmp_path / "older" if (tmp_path / "older").mkdir() is None else tmp_path, s,
                                state=False))
        assert sign_in(older, "Alpha organisation", "alpha-admin").status_code == 303
        assert words.INSTALLATION_NO_STATE in html.unescape(older.get("/installation").text)
        got = acted(older, act="address", listen="127.0.0.1:9443")
        assert got.status_code == 409 and words.INSTALLATION_NO_STATE in notice(got)
    finally:
        s.close()


def test_what_new_machines_are_given_is_set_on_the_same_page(one, authority, tmp_path):
    c, console_ = one["client"], one["app"].console
    got = acted(c, act="trust", trust="self")   # an authority's certificate is not handed as the one trusted alone
    assert got.status_code == 400 and words.TRUST_SELF_NOT_ITS_OWN in notice(got)
    assert acted(c, act="trust", trust="store").status_code == 200
    assert installation.settings_read(one["state"])["trust"] == "store" and machine.way_of(console_.facts) == "store"
    assert acted(c, act="trust", trust="").status_code == 200
    assert installation.settings_read(one["state"])["trust"] is None
    own = Made()
    s2 = store.make(fx.sqlite_url(tmp_path, "second.db"))
    try:
        tenant = store.new_tenant_id()
        s2.tenant_add(tenant, "Alpha organisation", web.now())
        add_account(s2, tenant, "alpha-admin", "administrator")
        (tmp_path / "second").mkdir()
        application = console(tmp_path / "second", s2, own)
        c2 = page_of(application)
        assert sign_in(c2, "Alpha organisation", "alpha-admin").status_code == 303
        assert machine.way_of(application.console.facts) == "self"
        assert acted(c2, act="trust", trust="store").status_code == 200   # its own certificate: by each store
        assert machine.way_of(application.console.facts) == "store"
        script = machine.make(HOST, 8443, application.console.facts, {
            "name": machine.bundle_name(), "digest": "0" * 64, "data": b"a bundle"})
        assert "WAY='store'" in script
    finally:
        s2.close()


def test_an_analyst_reads_and_sets_nothing(one):
    s, tenant = one["store"], one["tenant"]
    add_account(s, tenant, "alpha-analyst", "analyst")
    c = page_of(one["app"])
    assert sign_in(c, "Alpha organisation", "alpha-analyst").status_code == 303
    page = c.get("/installation")
    assert page.status_code == 200 and words.INSTALLATION_READ_ONLY in html.unescape(page.text)
    assert 'name="act"' not in page.text
    assert c.post("/installation", data={"form": form_of(page), "act": "address", "listen": "127.0.0.1:1",
                                         "mine": PASSWORD}).status_code == 403
    settings = html.unescape(one["client"].get("/settings").text)
    assert 'href="/installation"' in settings and words.SETTINGS_INSTALLATION[0] in settings


def test_with_a_provider_they_are_its_operators_and_a_customer_neither_sees_nor_sets_them(url, clock, capsys,
                                                                                         tmp_path, authority,
                                                                                         monkeypatch):
    monkeypatch.setattr(installation, "anchors_of_server", lambda: [authority.cert])
    got = provider_installation(url, clock, capsys)
    s, admin, op, key = got["store"], got["admin"], got["op"], got["key"]
    try:
        served = Made(issuer=authority)
        cert, key_file = served.files(tmp_path, "unit")
        (tmp_path / "state").mkdir()
        console_ = got["app"].console
        console_.cert, console_.key, console_.state = cert, key_file, str(tmp_path / "state")
        console_.unit = dict(console_.unit, cert=cert, key=key_file)
        console_.facts_read()
        console_.serving = installation.Serving(installation.context(cert, key_file))
        assert sign_in(admin, "Alpha organisation", "alpha-admin").status_code == 303
        assert admin.get("/installation").status_code == 404   # a customer's administrator: not found
        settings = html.unescape(admin.get("/settings").text)
        assert 'href="/installation"' not in settings and words.SETTINGS_INSTALLATION_PROVIDER in settings
        assert served.fingerprint() not in settings and cert not in settings
        page = op.get("/installation")
        assert page.status_code == 200 and words.INSTALLATION_WHOSE_PROVIDER in html.unescape(page.text)
        new = Made(issuer=authority)
        page = op.get("/installation")
        done = op.post("/installation", data={"form": form_of(page), "mine": PASSWORD, "code": code_now(key),
                                              "act": "pair", "certificate": new.pem().decode("ascii"),
                                              "key": new.key_pem().decode("ascii")})
        assert done.status_code == 200, notice(done)
        tenant = s.tenant_named("Alpha organisation")
        assert any(new.fingerprint() in r["what"] for r in s.installation_record())
        assert not any(new.fingerprint() in r["what"] for r in s.record(tenant))   # rule 11: never the customer's
        assert not any(new.fingerprint() in (f["detail"] or "") for f in s.findings(tenant))
    finally:
        s.close()


def test_a_start_that_fell_back_is_a_finding_with_an_alarm_of_the_one_organisation_or_the_provider_s_record(
        tmp_path, clock, url, capsys):
    s = store.make(fx.sqlite_url(tmp_path, "one.db"))
    try:
        tenant = store.new_tenant_id()
        s.tenant_add(tenant, "Alpha organisation", web.now())
        got = installation.Started()
        got.fell, got.rules = ["the address 127.0.0.1:9443 could not be listened on (in use)"], ["a rule"]
        application = web.app(s, started=got, state=str(tmp_path))
        application.console.start_said()
        (finding,) = s.findings(tenant)
        assert (finding["kind"], finding["alarm"]) == (store.CONSOLE, 1) and "9443" in finding["detail"]
    finally:
        s.close()
    p = provider_installation(url, clock, capsys)
    try:
        got = installation.Started()
        got.fell = ["the pair could not be loaded"]
        p["app"].console.started = got
        p["app"].console.start_said()
        tenant = p["store"].tenant_named("Alpha organisation")
        assert p["store"].findings(tenant) == []   # rule 11: no customer's
        assert any(r["what"] == words.record_start_alarm("the pair could not be loaded")
                   for r in p["store"].installation_record())
        page = html.unescape(p["op"].get("/provider").text)
        assert "the pair could not be loaded" in page and words.INSTALLATION_START_FELL_RECORD in page
    finally:
        p["store"].close()


# --- E5, decision 9: rules changed by another, an alarm once each time it is said; --policy gone --------------------

def another_said(word="p3-0123456789ab", why="its files differ"):
    """The refusal an endpoint's service says when its engine's rules were changed by another (raqib2/service.py
    check_placed and to_catalog, ADR-0012 C-4)."""
    return {"policy": word, "why": "brought to the catalog as it comes: the engine's rules in its home were found other "
                                   "than what was placed of the policy %s: changed by another (%s)" % (word, why),
            "cut": False}


def test_the_words_the_console_reads_are_the_agent_s_own():
    assert '"brought to the catalog as it comes: %s"' in inspect.getsource(service.Supervisor.to_catalog)
    placed = inspect.getsource(service.Supervisor.check_placed)
    assert "changed by another (%s)" in placed and "self.to_catalog(" in placed
    assert store.changed_by_another(another_said()["why"])
    assert not store.changed_by_another("HOST-RHYTHM: changed by another (its engine says no)")
    assert not store.changed_by_another("brought to the catalog as it comes: the file of the policy held could not "
                                        "be believed: x")


def test_an_endpoint_that_says_its_rules_were_changed_by_another_is_an_alarm_once_each_time_it_says_it(url):
    with store.make(url) as s:
        tenant = store.new_tenant_id()
        s.tenant_add(tenant, "Alpha organisation", fx.at(0))
        name = "ep.example"

        def heard(second, refused):
            s.endpoint_heard(tenant, name, fx.ENGINE_VERSION, "none", [], fx.at(second),
                             said={"off": None, "more": 0, "refused": refused})

        def alarms():
            return [f for f in s.findings(tenant) if f["kind"] == store.ANOTHER]
        heard(1, another_said())
        heard(2, another_said())   # the same saying, standing: not again
        heard(3, another_said())
        assert len(alarms()) == 1 and alarms()[0]["alarm"] == 1 and alarms()[0]["endpoint"] == name
        assert "changed by another" in alarms()[0]["detail"]
        heard(4, None)             # taken anew: said no more
        heard(5, another_said())   # a second time
        heard(6, another_said(word="none"))   # a third, of another word
        assert len(alarms()) == 3
        heard(7, {"policy": "p4-0123456789ab", "why": "HOST-RHYTHM: its engine says no", "cut": False})
        s.endpoint_heard(tenant, name, fx.ENGINE_VERSION, "none", [], fx.at(8))   # an agent saying nothing of it
        assert len(alarms()) == 3


def test_the_beat_that_says_it_raises_the_alarm_on_the_findings_page_of_its_own_organisation_alone(url, tmp_path,
                                                                                                  clock):
    import test_ingest
    import test_policy
    s, tenant, application, c = test_ingest.console_of(url)
    try:
        wire = TestClient(application, base_url=test_ingest.SERVER, client=("192.0.2.10", 50000))
        _got, token = test_ingest.make_token(c)
        one_, _events = test_ingest.enrolled(tmp_path, application, token, name="moved.example")
        credential = one_.credential()
        for _ in range(2):
            assert test_policy.beat(wire, credential, takes=True, refused={
                k: v for k, v in another_said().items() if k != "cut"})[0] == 200
        (found,) = [f for f in s.findings(tenant) if f["kind"] == store.ANOTHER]
        assert found["alarm"] == 1 and found["endpoint"] == "moved.example"
        page = html.unescape(c.get("/findings").text)
        assert words.FINDING_KINDS[store.ANOTHER] in page and "changed by another" in page
        beta = store.new_tenant_id()
        s.tenant_add(beta, "Beta organisation", web.now())
        assert s.findings(beta) == []   # rule 11: its own organisation's alone
    finally:
        s.close()


def test_the_agent_s_policy_word_is_out_of_its_command_line(tmp_path, capsys):
    for argv in (["agent", "run", "--policy=p1-0123456789ab"],
                 ["agent", "service", "--home", str(tmp_path / "b"), "--policy=p1-0123456789ab"]):
        with pytest.raises(SystemExit) as ended:
            cli.main(argv)
        assert ended.value.code == 2 and "--policy" in capsys.readouterr().err
    assert "--policy" not in cli.parser().format_help()
    for name in ("run", "service"):
        assert "--policy" not in [a for action in cli.parser()._subparsers._group_actions[0].choices[
            "agent"]._subparsers._group_actions[0].choices[name]._actions for a in action.option_strings]


# --- E2, E4, decision 10: a real console on loopback, every wait bounded --------------------------------------------

def free_port():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


def handshake(port, authority, bound=fx.HUNG):
    """The certificate a new connection to the console is served: its SHA-256, verified by the tests' authority
    (the certificate the test itself made) and by the address. None where it does not answer."""
    trusted = ssl.create_default_context(cadata=authority.pem().decode("ascii"))
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=bound) as raw:
            with trusted.wrap_socket(raw, server_hostname="127.0.0.1") as tls:
                return hashlib_of(tls.getpeercert(binary_form=True))
    except OSError:
        return None


def hashlib_of(der):
    import hashlib
    return hashlib.sha256(der).hexdigest()


def until(test, bound, what):
    bound = max(bound, fx.HUNG)   # S-1: a wait for an event of a real process; its number ends a hang alone
    end = time.monotonic() + bound
    while time.monotonic() < end:
        got = test()
        if got:
            return got
        time.sleep(0.2)
    raise AssertionError("not within %d s: %s" % (bound, what))


class Real:
    """A console run by `server run` in a process of its own, on loopback, over a store the test made; its output
    kept in a file; ended at the end, within a bound."""

    def __init__(self, tmp_path, url, args, name="console"):
        self.log = tmp_path / (name + ".log")
        env = {"PATH": "/usr/bin:/bin", "LANG": "C.UTF-8",
               "PYTHONPATH": os.pathsep.join([ROOT, os.path.join(ROOT, "engine")])}
        with open(str(self.log), "wb") as out:
            self.process = subprocess.Popen([sys.executable, "-m", "raqib2.cli", "server", "run", "--db", url] + args,
                                            stdout=out, stderr=subprocess.STDOUT, env=env, cwd=str(tmp_path))

    def said(self):
        return self.log.read_text(errors="replace")

    def end(self):
        if self.process.poll() is None:
            self.process.terminate()
            try:
                self.process.wait(timeout=30)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait(timeout=30)
        return self.process.returncode


def made_store(url, monkeypatch):
    """A store with its organisation and its administrator, made in process; the administrator's password digest at
    the tests' parameters (its kind kept with it), so that the console's process checks it at the same cost."""
    monkeypatch.setitem(web.SCRYPT, "n", 16)
    s = store.make(url)
    tenant = store.new_tenant_id()
    s.tenant_add(tenant, "Alpha organisation", web.now())
    add_account(s, tenant, "alpha-admin", "administrator")
    return s, tenant


def signed_in(port, authority):
    trusted = ssl.create_default_context(cadata=authority.pem().decode("ascii"))
    c = httpx.Client(base_url="https://127.0.0.1:%d" % port, verify=trusted, timeout=30)
    page = c.get("/sign-in/local")   # ADR-0022: the password page, the same in every installation
    got = c.post("/sign-in/local", data={"form": form_of(page), "name": "alpha-admin", "password": PASSWORD})
    assert got.status_code == 303, got.text[:300]
    return c


def test_a_real_console_on_loopback_changes_its_certificate_while_it_serves_and_refuses_a_pair_that_does_not_serve(
        tmp_path, authority, monkeypatch):
    url = fx.sqlite_url(tmp_path)
    s, tenant = made_store(url, monkeypatch)
    served, new = Made(issuer=authority), Made(issuer=authority)
    cert, key = served.files(tmp_path, "unit")
    (tmp_path / "state").mkdir()
    port = free_port()
    real = Real(tmp_path, url, ["--listen", "127.0.0.1:%d" % port, "--cert", cert, "--key", key, "--state",
                                str(tmp_path / "state")])
    try:
        assert until(lambda: handshake(port, authority), 60, real.said) == served.fingerprint()
        c = signed_in(port, authority)
        page = c.get("/installation")
        assert page.status_code == 200
        clients = Made(issuer=authority, usage=ExtendedKeyUsageOID.CLIENT_AUTH)   # passes cryptography; serves not
        got = c.post("/installation", data={"form": form_of(page), "mine": PASSWORD, "act": "pair",
                                            "certificate": clients.pem().decode("ascii"),
                                            "key": clients.key_pem().decode("ascii"), "silence": "accepted"})
        assert got.status_code == 400 and "does not serve" in html.unescape(got.text)
        assert handshake(port, authority) == served.fingerprint()
        got = c.post("/installation", data={"form": form_of(page), "mine": PASSWORD, "act": "pair",
                                            "certificate": new.pem().decode("ascii"),
                                            "key": new.key_pem().decode("ascii"), "silence": "accepted"})
        assert got.status_code == 200 and words.PAIR_NOW in html.unescape(got.text)
        assert handshake(port, authority) == new.fingerprint()   # the next handshake: the new one, no restart
        assert c.get("/installation").status_code == 200 and real.process.poll() is None
        assert key_text(new) not in real.said() and key_text(served) not in real.said()
        c.close()
    finally:
        assert real.end() is not None
        s.close()


def test_a_real_start_that_cannot_load_its_pair_or_listen_on_its_address_falls_back_and_says_so(
        tmp_path, authority, monkeypatch):
    url = fx.sqlite_url(tmp_path)
    s, tenant = made_store(url, monkeypatch)
    served = Made(issuer=authority)
    cert, key = served.files(tmp_path, "unit")
    state = tmp_path / "state"
    state.mkdir()
    broken = kept_pair(str(state), Made(issuer=authority))
    with open(installation.pair_paths(str(state), broken)[1], "wb") as handle:
        handle.write(b"no key")
    held = socket.socket(socket.AF_INET, socket.SOCK_STREAM)   # an address the console cannot listen on
    held.bind(("127.0.0.1", 0))
    held.listen(1)
    busy, port = held.getsockname()[1], free_port()
    installation.settings_write(str(state), dict(installation.DEFAULT, pair=broken, before=installation.UNIT,
                                                 listen="127.0.0.1:%d" % busy))
    real = Real(tmp_path, url, ["--listen", "127.0.0.1:%d" % port, "--cert", cert, "--key", key, "--state",
                                str(state)])
    try:
        assert until(lambda: handshake(port, authority), 60, real.said) == served.fingerprint()
        said = real.said()
        assert "ALARM: a start that fell back: the  certificate set on the console (%s) could not be loaded" % (
            broken[:12]) in said
        assert "ALARM: a start that fell back: the address 127.0.0.1:%d could not be listened on" % busy in said
        assert words.start_pair_unit(cert) in said and words.start_listen_unit("127.0.0.1:%d" % port) in said
        kinds = [(f["kind"], f["alarm"]) for f in s.findings(tenant)]
        assert kinds.count((store.CONSOLE, 1)) == 4
        assert installation.settings_read(str(state))["pair"] == broken   # nothing is forgotten by falling back
    finally:
        assert real.end() is not None
        held.close()
        s.close()


def test_a_real_console_ends_itself_for_its_unit_and_one_of_an_earlier_unit_starts_and_says_what_it_cannot_do(
        tmp_path, authority, monkeypatch):
    url = fx.sqlite_url(tmp_path)
    s, tenant = made_store(url, monkeypatch)
    served = Made(issuer=authority)
    cert, key = served.files(tmp_path, "unit")
    (tmp_path / "state").mkdir()
    port = free_port()
    older = Real(tmp_path, url, ["--listen", "127.0.0.1:%d" % port, "--cert", cert, "--key", key], name="older")
    try:
        assert until(lambda: handshake(port, authority), 60, older.said) == served.fingerprint()
        c = signed_in(port, authority)
        assert words.INSTALLATION_NO_STATE in html.unescape(c.get("/installation").text)
        c.close()
        assert "no --state" in older.said()
    finally:
        older.end()
    port = free_port()
    real = Real(tmp_path, url, ["--listen", "127.0.0.1:%d" % port, "--cert", cert, "--key", key, "--state",
                                str(tmp_path / "state"), "--unit-restarts"])
    try:
        assert until(lambda: handshake(port, authority), 60, real.said) == served.fingerprint()
        c = signed_in(port, authority)
        page = c.get("/installation")
        assert words.RESTART_SAID in html.unescape(page.text)
        got = c.post("/installation", data={"form": form_of(page), "mine": PASSWORD, "act": "restart"})
        assert got.status_code == 200 and words.RESTART_DONE in html.unescape(got.text)
        c.close()
        real.process.wait(timeout=60)
        assert real.process.returncode == installation.END == cli.END_CODE
        assert any(r["what"] == words.RECORD_RESTART for r in s.record(tenant))
    finally:
        real.end()
        s.close()


# --- P3.4b: ADR-0013 Amendment A ------------------------------------------------------------------------------------

def single(tmp_path, served, endpoints=0, **given):
    """An installation of one organisation, its administrator signed in, endpoints enrolled, made's pair served."""
    s = store.make(fx.sqlite_url(tmp_path, "single.db"))
    tenant = store.new_tenant_id()
    s.tenant_add(tenant, "Alpha organisation", web.now())
    add_account(s, tenant, "alpha-admin", "administrator")
    for n in range(endpoints):
        s.endpoint_heard(tenant, "ep%d.example" % n, fx.ENGINE_VERSION, "none", [], web.now())
    application = console(tmp_path, s, served, **given)
    c = page_of(application)
    assert sign_in(c, "Alpha organisation", "alpha-admin").status_code == 303
    return s, tenant, application, c


def confirmed(c, got, **data):
    """A-1: the act again, with the value its refusal carried."""
    assert got.status_code == 409, notice(got)
    return acted(c, confirm=CONFIRM.search(got.text).group(1), **data)


def test_no_first_form_offers_the_confirmation_and_the_way_back_asks_it_as_the_answer_to_its_refusal(tmp_path, clock):
    own = Made()
    s, tenant, application, c = single(tmp_path, own, endpoints=2)
    try:
        page = c.get("/installation").text
        assert 'name="silence"' not in page and 'name="confirm"' not in page   # A-1: never on a first form
        assert acted(c, act="back").status_code == 400   # no way back kept yet
        new = Made()
        first = acted(c, act="pair", certificate=new.pem().decode("ascii"), key=new.key_pem().decode("ascii"))
        assert 'name="confirm"' in first.text and words.CONFIRM_SAID in html.unescape(first.text)
        assert key_text(new) not in first.text   # the key is asked again, never shown back
        assert confirmed(c, first, act="pair", certificate=new.pem().decode("ascii"),
                         key=new.key_pem().decode("ascii")).status_code == 200
        back = acted(c, act="back")   # the way back: to the unit's own, which the endpoints may not hold now
        assert back.status_code == 409 and words.pair_silence(2, words.TRUST_SELF_JUDGED, []) in notice(back)
        assert confirmed(c, back, act="back").status_code == 200
        assert installation.settings_read(str(tmp_path / "state"))["pair"] is None
    finally:
        s.close()


def test_every_trust_handed_since_the_first_endpoint_is_kept_and_judges_each_new_certificate(tmp_path, clock,
                                                                                              authority, monkeypatch):
    monkeypatch.setattr(installation, "anchors_of_server", lambda: [authority.cert])
    own = Made()   # an installation made before this number: endpoints, and no trust kept - its unit's counted
    s, tenant, application, c = single(tmp_path, own, endpoints=3)
    try:
        page = html.unescape(c.get("/installation").text)
        assert words.TRUSTS_HANDED in page and own.fingerprint()[:16] in page and words.HANDED_UNIT in page
        asked = acted(c, act="trust", trust="store")   # A-2: a change of trust with endpoints enrolled asks
        assert asked.status_code == 409 and words.trust_change_asks(3, "store") in notice(asked)
        assert confirmed(c, asked, act="trust", trust="store").status_code == 200
        kept = installation.settings_read(str(tmp_path / "state"))
        assert [e["way"] for e in kept["handed"]] == ["self"] and kept["handed"][0]["pem"] == own.pem().decode("ascii")
        issued = Made(issuer=authority)   # this server's store covers it; what the endpoints were handed does not
        got = acted(c, act="pair", certificate=issued.pem().decode("ascii"), key=issued.key_pem().decode("ascii"))
        assert got.status_code == 409 and words.TRUST_SELF_JUDGED in notice(got)
        assert confirmed(c, got, act="pair", certificate=issued.pem().decode("ascii"),
                         key=issued.key_pem().decode("ascii")).status_code == 200
        handed = installation.settings_read(str(tmp_path / "state"))["handed"]
        assert [e["way"] for e in handed] == ["self", "store"]
        assert not any(key_text(own) in json.dumps(e) or key_text(issued) in json.dumps(e) for e in handed)
    finally:
        s.close()


def test_the_organisation_s_own_authority_is_given_judged_kept_and_handed_by_both_scripts(tmp_path, clock, authority):
    served = Made(issuer=authority)
    s, tenant, application, c = single(tmp_path, served)
    try:
        refusals = [(Made().pem(), "is not an authority's"),
                    (Made(names=(), ca=True, cn="Ended", days=-1, starts=-3000).pem(), "does not hold now"),
                    (Made(names=(), ca=True, cn="Another authority").pem(), words.AUTHORITY_NOT_SIGNED),
                    (b"not a certificate", words.AUTHORITY_NOT_READ)]
        for given, said in refusals:
            got = acted(c, act="trust", trust="authority", authority=given.decode("ascii"))
            assert got.status_code == 400 and said in notice(got), said
        got = acted(c, act="trust", trust="authority", authority=authority.pem().decode("ascii"))
        assert got.status_code == 200, notice(got)
        facts = application.console.facts
        assert machine.way_of(facts) == "authority" and facts["authority"] == authority.pem().decode("ascii")
        bundle_ = {"name": machine.bundle_name(), "digest": "0" * 64, "data": b"a bundle"}
        script = machine.make(HOST, 8443, facts, bundle_)
        assert "WAY='authority'" in script and authority.pem().decode("ascii").strip() in script
        command = machine.command(HOST, 8443, facts, script, "%s.%s" % ("0" * 32, "a" * 32))
        assert "cadata=__import__('base64').b64decode('%s')" % machine.authority_der(facts["authority"]) in command
        assert not set(command.split(" && ")[0][len("sudo python3 -I -c "):].strip('"')) & set("$`!" + chr(34))
        windows = machine.windows_script(HOST, 8443, facts, {"name": machine.windows_name(), "digest": "0" * 64,
                                                             "data": b"a bundle"}, "%s.%s" % ("0" * 32, "a" * 32))
        body = [line for line in authority.pem().decode("ascii").splitlines() if not line.startswith("-----")]
        assert all('echo %s' % line in windows for line in body) and '--cacert "%W%\\console.crt"' in windows
        assert '--ca "%W%\\console.crt"' in windows and "organisation's own authority" in windows
        other = Made(issuer=Made(names=(), ca=True, cn="Another authority"))
        got = acted(c, act="pair", certificate=other.pem().decode("ascii"), key=other.key_pem().decode("ascii"))
        assert got.status_code == 400 and words.PAIR_NOT_UNDER_AUTHORITY in notice(got)
        under = Made(issuer=authority)
        assert acted(c, act="pair", certificate=under.pem().decode("ascii"),
                     key=under.key_pem().decode("ascii")).status_code == 200
    finally:
        s.close()


def test_what_the_library_cannot_read_is_refused_with_its_reason_and_rsa_is_bounded(one, authority):
    c = one["client"]
    key = ec.generate_private_key(ec.SECP256R1())
    named = [x509.DNSName(HOST)]
    built = (x509.CertificateBuilder().subject_name(authority.cert.subject).issuer_name(authority.cert.subject)
             .public_key(key.public_key()).serial_number(1).not_valid_before(moment(minutes=-5))
             .not_valid_after(moment(days=30))
             .add_extension(x509.SubjectAlternativeName(named), critical=False)
             .add_extension(x509.IssuerAlternativeName(named), critical=False)).sign(authority.key, hashes.SHA256())
    der = built.public_bytes(serialization.Encoding.DER)   # its second extension made the first's again, by hand:
    doubled = x509.load_der_x509_certificate(der.replace(b"\x06\x03\x55\x1d\x12", b"\x06\x03\x55\x1d\x11"))
    got = acted(c, act="pair", certificate=installation.chain_pem([doubled]).decode("ascii"),
                key=installation.key_pem(key).decode("ascii"))
    assert got.status_code == 400 and "its extensions (DuplicateExtension)" in notice(got)
    elsewhere = Made(names=("elsewhere.example",), issuer=authority)
    got = acted(c, act="pair", certificate=elsewhere.pem().decode("ascii"), key=elsewhere.key_pem().decode("ascii"),
                reached=".elsewhere.example")
    assert got.status_code == 400 and "is not a name the library takes" in notice(got)
    assert acted(c, act="pair", certificate=elsewhere.pem().decode("ascii"), key="x" * 9000).status_code == 400
    huge = rsa.RSAPublicNumbers(65537, (1 << 8199) | 1).public_key()   # its size alone is judged: 8200 bits
    with pytest.raises(installation.Refused, match="RSA of 8200 bits"):
        installation.key_kind(huge)
    assert installation.key_kind(rsa.RSAPublicNumbers(65537, (1 << 8191) | 1).public_key()) == "RSA 8192"


def test_a_pair_ended_or_ending_soon_is_said_with_an_alarm_at_a_start_and_once_a_day(tmp_path, clock, authority):
    from raqib2.server import api
    s, tenant, application, c = single(tmp_path, Made(issuer=authority, days=10))
    try:
        console_ = application.console
        console_.started = installation.Started()
        console_.start_said()
        timer = api.Timer(s, console_)
        timer.tick()
        clock.t += 3600
        timer.tick()   # the same day: not again
        ending = [f for f in s.findings(tenant) if f["kind"] == store.CONSOLE_ENDING]
        assert len(ending) == 1 and ending[0]["alarm"] == 1 and "within thirty days" in ending[0]["detail"]
        clock.t += 86400
        timer.tick()
        assert len([f for f in s.findings(tenant) if f["kind"] == store.CONSOLE_ENDING]) == 2
        clock.t += 20 * 86400
        timer.tick()
        assert "ended at" in [f for f in s.findings(tenant) if f["kind"] == store.CONSOLE_ENDING][-1]["detail"]
    finally:
        s.close()


def test_an_address_nothing_can_connect_to_is_refused_and_the_page_says_so_before_the_act(one):
    c = one["client"]
    assert words.ADDRESS_BEFORE in html.unescape(c.get("/installation").text)
    group4 = str(ipaddress.IPv4Address(0xE0000001))              # a multicast group of IPv4, made as the test runs
    group6 = str(ipaddress.IPv6Address((0xFF02 << 112) | 1))      # and one of IPv6
    for data in (dict(listen="%s:8443" % group4), dict(listen="255.255.255.255:8443"), dict(listen="[%s]:8443" % group6),
                 dict(listen="127.0.0.1:8443", origin="https://0.0.0.0"),
                 dict(listen="127.0.0.1:8443", origin="https" + "://" + group4 + ":8443")):
        got = acted(c, act="address", **data)
        assert got.status_code == 400 and "nothing can connect to" in notice(got), data
    elsewhere = Made(names=("elsewhere.example",))
    got = acted(c, act="pair", certificate=elsewhere.pem().decode("ascii"), key=elsewhere.key_pem().decode("ascii"),
                reached="0.0.0.0")
    assert got.status_code == 400 and "nothing can connect to" in notice(got)


def test_forget_judges_what_it_moves_and_says_it_closed_only_where_it_is(tmp_path, capsys):
    state = tmp_path / "state"
    state.mkdir()
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    os.symlink(str(elsewhere), str(state / installation.FOLDER))   # a link: nothing moved
    assert cli.main(["server", "forget", "--state", str(state)]) == 2
    assert "a link, or not a folder - nothing was moved" in capsys.readouterr().err
    os.unlink(str(state / installation.FOLDER))
    linked_state = tmp_path / "linked-state"
    os.symlink(str(state), str(linked_state))
    installation.settings_write(str(state), dict(installation.DEFAULT, listen="127.0.0.1:9443"))
    assert cli.main(["server", "forget", "--state", str(linked_state)]) == 2   # the state's folder a link
    assert os.path.isdir(str(state / installation.FOLDER))
    os.chmod(str(state / installation.FOLDER), 0o755)
    assert cli.main(["server", "forget", "--state", str(state)]) == 0
    assert "NOT closed: it is open to others" in capsys.readouterr().out
    (aside,) = [n for n in os.listdir(str(state)) if n.startswith(installation.FORGOTTEN)]
    assert os.path.isfile(str(state / aside / installation.FORGOT_NOTE))
    s = store.make(fx.sqlite_url(tmp_path))   # A-10: the next start writes the forgetting in the record
    try:
        tenant = store.new_tenant_id()
        s.tenant_add(tenant, "Alpha organisation", web.now())
        application = web.app(s, started=installation.started(str(state), unit_of(), bind=Bound()),
                              state=str(state))
        application.console.start_said()
        assert any("were forgotten by the server's command" in r["what"] for r in s.record(tenant))
        assert installation.forgotten_unsaid(str(state)) == []
    finally:
        s.close()


def test_one_request_waits_at_a_time_and_a_start_removes_a_pair_s_folder_no_setting_names(one):
    c, state = one["client"], one["state"]
    assert acted(c, act="request", names=HOST, kind="ec-p256").status_code == 200
    first = installation.settings_read(state)["pending"]
    got = acted(c, act="request", names=HOST, kind="ec-p256")
    assert got.status_code == 200 and words.REQUEST_BEFORE_REMOVED in notice(got)
    assert not os.path.lexists(installation.pair_folder(state, first))
    stray, _path = installation.pair_new(state)   # a key written to be tried, and its act ended by a death
    got = installation.started(state, unit_of(), bind=Bound())
    assert got.swept == 1 and not os.path.lexists(installation.pair_folder(state, stray))
    assert os.path.isdir(installation.pair_folder(state, installation.settings_read(state)["pending"]))


def test_behind_a_proxy_the_confirmation_says_what_is_true_there(tmp_path, clock):
    s, tenant, application, c = single(tmp_path, None, endpoints=1, origin="https://proxy.example",
                                       listen=("127.0.0.1", 8443))
    try:
        c = TestClient(application, base_url="https://proxy.example", follow_redirects=False)
        assert sign_in(c, "Alpha organisation", "alpha-admin").status_code == 303
        new = Made(names=("proxy.example",))
        got = acted(c, act="pair", certificate=new.pem().decode("ascii"), key=new.key_pem().decode("ascii"))
        assert got.status_code == 409 and words.pair_silence_behind(1, True) in notice(got)
    finally:
        s.close()


def test_the_endpoints_are_counted_once_for_a_page(one, monkeypatch):
    calls = []
    real = web.Console.endpoints_counted
    monkeypatch.setattr(web.Console, "endpoints_counted", lambda self, at: calls.append(at) or real(self, at))
    one["client"].get("/installation")
    assert len(calls) == 1
    calls.clear()
    acted(one["client"], act="address", listen="127.0.0.1:9443")
    assert len(calls) == 2   # the page the form was read from, and the act's own page: once each


def test_a_certificate_made_for_itself_handed_and_one_of_an_authority_after_it_clears_that_trust(tmp_path, clock,
                                                                                                   authority):
    own = Made()
    s, tenant, application, c = single(tmp_path, own)
    try:
        assert acted(c, act="trust", trust="self").status_code == 200
        issued = Made(issuer=authority)
        got = acted(c, act="pair", certificate=issued.pem().decode("ascii"), key=issued.key_pem().decode("ascii"))
        assert got.status_code == 200 and words.TRUST_SELF_CLEARED in notice(got)
        assert installation.settings_read(str(tmp_path / "state"))["trust"] is None
        assert machine.way_of(application.console.facts) == "store"
        windows = machine.windows_script(HOST, 8443, application.console.facts, {
            "name": machine.windows_name(), "digest": "0" * 64, "data": b"a bundle"}, "%s.%s" % ("0" * 32, "a" * 32))
        assert "--system-store" in windows and "--cacert" not in windows   # after the change: no certificate named
    finally:
        s.close()


def test_two_acts_at_once_are_one_after_the_other(one, monkeypatch):
    inside, most = [], []
    real = installation.settings_write

    def slow(state, settings):
        inside.append(1)
        most.append(len(inside))
        time.sleep(0.3)
        inside.pop()
        return real(state, settings)
    monkeypatch.setattr(installation, "settings_write", slow)
    pages = [one["client"].get("/installation") for _ in range(2)]
    results = []

    def post(page, port):
        results.append(one["client"].post("/installation", data={"form": form_of(page), "mine": PASSWORD,
                                                                 "act": "address",
                                                                 "listen": "127.0.0.1:%d" % port}).status_code)
    threads = [threading.Thread(target=post, args=(page, 9440 + n)) for n, page in enumerate(pages)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(60)
    assert results == [200, 200] and max(most) == 1


def test_an_entered_operator_acts_and_a_customer_s_analyst_and_auditor_find_nothing(url, clock, capsys, tmp_path,
                                                                                    authority):
    from test_server_provider import act as provider_act
    got = provider_installation(url, clock, capsys)
    s, op, key = got["store"], got["op"], got["key"]
    try:
        (tmp_path / "state").mkdir()
        got["app"].console.state = str(tmp_path / "state")
        tenant = s.tenant_named("Alpha organisation")
        for name, role in (("alpha-analyst", "analyst"), ("alpha-auditor", "auditor")):
            add_account(s, tenant, name, role)
            them = page_of(got["app"])
            assert sign_in(them, "Alpha organisation", name).status_code == 303
            assert them.get("/installation").status_code == 404 and them.post("/installation", data={
                "form": "x", "act": "address"}).status_code in (403, 404)
        inside = provider_act(op, clock, "/provider", key, act="enter", role="administrator", tenant=tenant,
                              reason="a test of the installation's page")
        assert inside.status_code == 303
        done = provider_act(op, clock, "/installation", key, act="address", listen="127.0.0.1:9443")
        assert done.status_code == 200, notice(done)
        assert any("the address 127.0.0.1:9443" in r["what"] for r in s.installation_record())
        assert not any("the address 127.0.0.1:9443" in r["what"] for r in s.record(tenant))   # rule 11
    finally:
        s.close()


def test_a_real_start_says_in_its_log_that_the_console_s_settings_rule(tmp_path, authority, monkeypatch):
    url = fx.sqlite_url(tmp_path)
    s, tenant = made_store(url, monkeypatch)
    served = Made(issuer=authority)
    cert, key = served.files(tmp_path, "unit")
    state = tmp_path / "state"
    state.mkdir()
    unit_port, port = free_port(), free_port()
    installation.settings_write(str(state), dict(installation.DEFAULT, listen="127.0.0.1:%d" % port))
    real = Real(tmp_path, url, ["--listen", "127.0.0.1:%d" % unit_port, "--cert", cert, "--key", key, "--state",
                                str(state)])
    try:
        assert until(lambda: handshake(port, authority), 60, real.said) == served.fingerprint()
        said = real.said()
        assert ("the console's settings rule over the unit's arguments: %s" % words.start_rules_listen(
            "127.0.0.1:%d" % port, "127.0.0.1:%d" % unit_port)) in said
        assert handshake(unit_port, authority) is None   # the unit's address is not listened on
    finally:
        assert real.end() is not None
        s.close()


# --- P4.1b: ADR-0013 Amendment C -----------------------------------------------------------------------------------

CONFIRM_FORM = re.compile(r'<h2>%s</h2>.*?(<form method="post" action="/installation" class="stack">.*?</form>)'
                          % re.escape(html.escape(words.CONFIRM_GO)), re.S)
FIELD = re.compile(r'<input([^>]*)>|<textarea([^>]*)>(.*?)</textarea>', re.S)
ATTR = re.compile(r'(\w+)="([^"]*)"')


def form_as_given(page, typed):
    """C-1: the confirmation's form exactly as the page renders it - each field with the value it carries - and what a
    person types into the fields it leaves empty (`typed`: the password, the key asked again); nothing else."""
    (form,) = CONFIRM_FORM.findall(page.text)
    data = {}
    for attrs, area_attrs, area_text in FIELD.findall(form):
        kv = dict(ATTR.findall(attrs or area_attrs))
        name = kv.get("name")
        if not name:
            continue
        value = html.unescape(kv.get("value", "") if attrs else area_text)
        if not value and name in typed:
            value = typed[name]
        assert value or "required" not in (attrs or area_attrs), name   # a required field left empty: none
        data[name] = value
    return data


def test_c1_the_confirmation_s_form_as_the_page_gives_it_is_taken_for_each_way(tmp_path, clock, authority,
                                                                              monkeypatch):
    monkeypatch.setattr(installation, "anchors_of_server", lambda: [])   # this server's store covers none here
    own = Made()
    s, tenant, application, c = single(tmp_path, own, endpoints=2)
    try:
        new = Made()   # the second way: a certificate and its key, given on the page
        first = acted(c, act="pair", certificate=new.pem().decode("ascii"), key=new.key_pem().decode("ascii"))
        assert first.status_code == 409 and 'name="act" value="pair"' in first.text
        data = form_as_given(first, {"mine": PASSWORD, "key": new.key_pem().decode("ascii")})
        assert data["act"] == "pair" and set(data) == {"form", "act", "confirm", "reached", "certificate", "key",
                                                       "mine", "code"}
        got = c.post("/installation", data=data)
        assert got.status_code == 200 and (words.PAIR_NOW in notice(got) or words.PAIR_NEXT in notice(got))
        # the first way: a key made here, its request signed by an authority the trust handed does not cover
        got = acted(c, act="request", names=HOST, kind="ec-p256")
        (text,) = re.findall(r'<pre class="mono script">(.*?)</pre>', got.text, re.S)
        request = x509.load_pem_x509_csr(html.unescape(text).encode("ascii"))
        issued = (x509.CertificateBuilder().subject_name(request.subject).issuer_name(authority.cert.subject)
                  .public_key(request.public_key()).serial_number(x509.random_serial_number())
                  .not_valid_before(moment(minutes=-5)).not_valid_after(moment(days=90))
                  .add_extension(request.extensions.get_extension_for_class(x509.SubjectAlternativeName).value,
                                 critical=False)
                  .add_extension(x509.ExtendedKeyUsage([ExtendedKeyUsageOID.SERVER_AUTH]), critical=False)
                  .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
                  .sign(authority.key, hashes.SHA256()))
        pem = installation.chain_pem([issued, authority.cert]).decode("ascii")
        asked = acted(c, act="certificate", certificate=pem)
        assert asked.status_code == 409 and 'name="act" value="certificate"' in asked.text
        data = form_as_given(asked, {"mine": PASSWORD})
        assert data["act"] == "certificate" and "key" not in data
        got = c.post("/installation", data=data)
        assert got.status_code == 200 and installation.settings_read(str(tmp_path / "state"))["pending"] is None
        back = acted(c, act="back")   # the way back, by its own form as well
        assert back.status_code == 409 and 'name="act" value="back"' in back.text, notice(back)
        data = form_as_given(back, {"mine": PASSWORD})
        assert data["act"] == "back" and "certificate" not in data and "key" not in data
        got = c.post("/installation", data=data)
        assert got.status_code == 200, notice(got)
    finally:
        s.close()


def test_c2_a_confirmation_is_good_once_and_for_the_count_of_endpoints_it_spoke_of(tmp_path, clock):
    own = Made()
    s, tenant, application, c = single(tmp_path, own, endpoints=3)
    try:
        asked = acted(c, act="trust", trust="store")
        value = CONFIRM.search(asked.text).group(1)
        s.endpoint_heard(tenant, "ep9.example", fx.ENGINE_VERSION, "none", [], web.now())   # a fourth since
        again = acted(c, act="trust", trust="store", confirm=value)
        assert again.status_code == 409 and words.trust_change_asks(4, "store") in notice(again)
        value = CONFIRM.search(again.text).group(1)
        assert acted(c, act="trust", trust="store", confirm=value).status_code == 200
        replayed = acted(c, act="trust", trust="store", confirm=value)   # the same value a second time
        assert replayed.status_code == 409 and words.trust_change_asks(4, "store") in notice(replayed)
    finally:
        s.close()


def test_c3_past_the_bound_of_trusts_kept_the_change_is_refused_none_dropped(tmp_path, clock):
    own = Made()
    s, tenant, application, c = single(tmp_path, own, endpoints=1)
    try:
        state = str(tmp_path / "state")
        handed = [installation.entry("authority", Made(names=(), ca=True, cn="Authority %d" % n).pem().decode("ascii"),
                                     web.now()) for n in range(installation.HANDED_MOST)]
        installation.settings_write(state, dict(installation.DEFAULT, handed=handed))
        before = installation.settings_read(state)
        asked = acted(c, act="trust", trust="store")   # the bound's kept, and the one handed now: one past it
        assert asked.status_code == 400 and words.trusts_past_bound(installation.HANDED_MOST) in notice(asked)
        assert 'name="confirm"' not in asked.text and installation.settings_read(state) == before   # none dropped
        new = Made()
        got = acted(c, act="pair", certificate=new.pem().decode("ascii"), key=new.key_pem().decode("ascii"))
        assert got.status_code == 400 and words.trusts_past_bound(installation.HANDED_MOST) in notice(got)
        assert installation.settings_read(state) == before and os.listdir(
            os.path.join(installation.folder_of(state), installation.PAIRS)) == []   # nor a pair's folder left
    finally:
        s.close()


def test_c3_settings_their_own_reader_would_refuse_are_not_written(tmp_path, monkeypatch):
    state = str(tmp_path / "state")
    os.makedirs(state, mode=0o700)
    settings = dict(installation.DEFAULT, handed=[])
    installation.settings_write(state, settings)
    monkeypatch.setattr(installation, "SETTINGS_MOST", 10)
    with pytest.raises(installation.Refused) as got:
        installation.settings_write(state, dict(settings, names=["console.example"]))
    assert str(got.value) == words.settings_past_bound(10)
    monkeypatch.undo()
    assert installation.settings_read(state) == settings   # the file before stands


def test_c4_the_authority_s_way_is_offered_only_where_it_covers_the_certificate_served_now(tmp_path, clock,
                                                                                          authority):
    served = Made(issuer=authority)
    s, tenant, application, c = single(tmp_path, served)
    try:
        console_ = application.console
        console_.trust, console_.authority = "authority", installation.chain_pem([authority.cert]).decode("ascii")
        console_.facts_read()
        assert console_.facts["way"] == "authority"
        other = Made()   # a start that fell back to a certificate the authority did not sign
        console_.cert = other.files(tmp_path, "other")[0]
        console_.facts_read()
        assert "way" not in console_.facts and "authority" not in console_.facts
    finally:
        s.close()


# --- ADR-0014 B-0 (P4.4): a trust kept, let go by a guarded act ------------------------------------------------------

KEPT_OPTION = re.compile(r'<option value="([0-9a-f]{32})">')


def test_b0_a_kept_trust_is_let_go_by_a_guarded_act_recorded_never_the_one_in_force_nor_the_last(tmp_path, clock):
    own = Made()   # made for itself: the trust handed now is it
    s, tenant, application, c = single(tmp_path, own, endpoints=1)
    try:
        state = str(tmp_path / "state")
        handed = [installation.entry("authority", Made(names=(), ca=True, cn="Authority %d" % n).pem().decode("ascii"),
                                     "2026-11-%02dT00:00:00.000Z" % (n + 1)) for n in range(installation.HANDED_MOST)]
        installation.settings_write(state, dict(installation.DEFAULT, handed=handed))
        page = c.get("/installation")
        assert escaped(words.TRUST_LET_GO_SAYS) in page.text and "2026-11-16T00:00:00.000Z" in page.text
        ids = KEPT_OPTION.findall(page.text)
        assert ids == [web.trust_kept_id(e) for e in handed]   # each listed, with what it stood on and since when
        assert acted(c, act="trust", trust="store").status_code == 400   # past the bound: neither trust nor pair
        wrong = c.post("/installation", data={"form": form_of(page), "act": "letgo", "kept": ids[0], "mine": "no"})
        assert wrong.status_code == 403 and installation.settings_read(state)["handed"] == handed
        asked = acted(c, act="letgo", kept=ids[0])   # I-7: with endpoints enrolled, the confirmation, their count
        assert asked.status_code == 409 and words.trust_let_go_asks(1) in notice(asked)
        assert installation.settings_read(state)["handed"] == handed   # nothing changed
        got = c.post("/installation", data=form_as_given(asked, {"mine": PASSWORD}))   # the form as the page gives it
        assert got.status_code == 200 and words.TRUST_LET_GONE in notice(got)
        assert installation.settings_read(state)["handed"] == handed[1:]
        again = c.post("/installation", data=form_as_given(asked, {"mine": PASSWORD}))   # good once
        assert again.status_code in (400, 409) and installation.settings_read(state)["handed"] == handed[1:]
        record = [r["what"] for r in s.record(tenant)]
        assert words.record_trust_let_go("authority", handed[0]["since"], installation.entry_shown(
            handed[0])["marks"]) in record
        asked = acted(c, act="trust", trust="store")   # room again: the change asks its confirmation, as before
        assert asked.status_code == 409 and CONFIRM.search(asked.text)
        for kept, said in ((ids[0], words.TRUST_NOT_KEPT), ("0" * 32, words.TRUST_NOT_KEPT)):
            got = acted(c, act="letgo", kept=kept)
            assert got.status_code == 400 and said in notice(got)
        now_ = installation.entry("self", own.pem().decode("ascii"), "2026-12-01T00:00:00.000Z")   # the one in force
        installation.settings_write(state, dict(installation.DEFAULT, handed=[now_, handed[1]]))
        page = c.get("/installation").text
        assert KEPT_OPTION.findall(page) == [web.trust_kept_id(handed[1])]   # the one in force is not offered
        assert "(%s)" % words.TRUST_IN_FORCE_MARK in html.unescape(page)   # I-8: marked in words of its own
        got = acted(c, act="letgo", kept=web.trust_kept_id(now_))
        assert got.status_code == 400 and words.TRUST_IN_FORCE in notice(got)
        installation.settings_write(state, dict(installation.DEFAULT, handed=[handed[1]]))
        got = acted(c, act="letgo", kept=web.trust_kept_id(handed[1]))
        assert got.status_code == 400 and words.TRUST_LAST in notice(got)
        assert installation.settings_read(state)["handed"] == [handed[1]]
    finally:
        s.close()


def escaped(text):
    return html.escape(text, quote=True).replace("&#x27;", "&#39;")
