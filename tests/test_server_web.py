"""ADR-0003 with its Amendments A and B: the console, a web system. The app runs in process under starlette's
test client; no test opens a port (E7). The tenancy walk runs on SQLite and on each database
RAQIB2_TEST_DATABASES names; none skips. The scrypt parameters are replaced in one named place (web.SCRYPT) by
a fixture, and one test holds the ruled ones."""

import ast
import asyncio
import html
import io
import logging
import os
import re
import threading
import tomllib

import pytest
from cryptography.fernet import Fernet
from starlette.testclient import TestClient

import seed_console
import server_fixtures as fx
from raqib2 import cli
from raqib2.server import store, web, words

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SERVER = os.path.join(ROOT, "raqib2", "server")
WEB_PY = os.path.join(SERVER, "web.py")
TEMPLATES = os.path.join(SERVER, "templates")
STYLESHEET = os.path.join(SERVER, "static", "console.css")
HTTP, HTTPS = "http://console.example", "https://console.example"
PASSWORD = "a long password of the tests"
PAGES = ("/fleet", "/findings", "/record", "/accounts", "/endpoint?name=alpha-endpoint.example", "/enrolment",
         "/groups", "/group?id=" + "0" * 32, "/settings",   # ADR-0012: the groups, the group all, the settings
         "/timeline?name=alpha-endpoint.example", "/search",   # ADR-0016 (P5.1; A-8: a search is posted)
         "/overview")   # ADR-0029 D-1
FORM = re.compile(r'name="form" value="([^"]+)"')
NOTICE = re.compile(r'<p class="notice[^"]*"[^>]*>(.*?)</p>', re.S)
LT, GT, QUOTE = chr(60), chr(62), chr(34)
START = "2026-11-28T10:00:00.000Z"
STYLESHEET_PATH = web.STYLESHEET_PATH
REAL_SCRYPT = dict(web.SCRYPT)
FACTOR_KEY = Fernet.generate_key()   # ADR-0008 A-5: the server's own key, made at the tests' run


@pytest.fixture(autouse=True)
def fast_digests(monkeypatch):
    """The one named place of the scrypt parameters, replaced: the tests do not pay 128 MiB a digest."""
    monkeypatch.setitem(web.SCRYPT, "n", 16)


class Clock:
    """The one clock function of the console, replaced: it says what the test sets."""

    def __init__(self):
        self.t = web.seconds(START)

    def __call__(self):
        return web.written(self.t)


@pytest.fixture
def clock(monkeypatch):
    replaced = Clock()
    monkeypatch.setattr(web, "now", replaced)
    return replaced


@pytest.fixture(params=fx.PARAMS, ids=fx.IDS)
def url(request, tmp_path):
    yield from fx.database(request.param, tmp_path)


def client(application, https=False, **kwargs):
    return TestClient(application, base_url=HTTPS if https else HTTP, follow_redirects=False, **kwargs)


def form_of(page):
    return FORM.search(page.text).group(1)


def first_run(c, code, name="alpha-admin", password=PASSWORD, again=None):
    page = c.get("/first-run")
    return c.post("/first-run", data={"form": form_of(page), "code": code, "name": name, "password": password,
                                      "again": password if again is None else again})


def sign_in(c, organisation, name, password=PASSWORD, headers=None):
    """ADR-0022 decision 5: the name first, then the password page (fx.signed_in)."""
    return fx.signed_in(c, "%s@%s" % (name, store.suffix_of(organisation)), password, headers=headers)


def add_account(s, tenant, name, role, who="provider"):
    salt = "0f" * web.SALT_BYTES
    s.account_add(tenant, name, role, web.kdf(), salt, web.password_digest(PASSWORD, salt), web.now(),
                  (who, words.record_account_added(name, role)))


def made(url_, organisation="Alpha organisation", origin=None):
    """A store as `raqib2 server init` makes it: the organisation, and the digest of a one-time code."""
    s = store.make(url_)
    code, tenant = "a-made-up-one-time-code-of-the-tests", store.new_tenant_id()
    s.tenant_add(tenant, organisation, web.now(), code=store.digest_of(code))
    return s, tenant + "." + code, web.app(s, origin=origin, factor_key=FACTOR_KEY)   # ADR-0023: TENANT.CODE


@pytest.fixture
def alpha(tmp_path, clock):
    """A console whose first run is taken: Alpha organisation, its administrator signed in."""
    s, code, application = made(fx.sqlite_url(tmp_path))
    c = client(application)
    assert first_run(c, code).status_code == 200
    assert sign_in(c, "Alpha organisation", "alpha-admin").status_code == 303
    yield {"store": s, "client": c, "app": application, "tenant": s.tenant_named("Alpha organisation"),
           "code": code, "clock": clock, "tmp": tmp_path, "url": fx.sqlite_url(tmp_path)}
    s.close()


def fill(s, tenant, tmp_path, word, at, beat=60.0, summary=None, path=None, endpoint=None, blind=None):
    """An endpoint of the tenant with a run the engine wrote: a start, a finding, a hole, a start that never
    arrives, and a start after it - a break."""
    endpoint = endpoint or "%s-endpoint.example" % word
    s.endpoint_heard(tenant, endpoint, fx.ENGINE_VERSION, "%s-policy" % word, blind or ["%s blind spot" % word], at,
                     beat=beat)
    lines = fx.engine_lines(tmp_path / ("%s.jsonl" % word), "%s-run" % word, "%s-host.example" % word, beat, [
        ("watch", at, None),
        ("finding", at, {"summary": summary or "%s finding summary" % word, "path": path or "/tmp/%s-path" % word,
                         "rule": "%s-RULE" % word.upper()}),
        ("hole", at, "%s hole detail" % word), ("watch", at, None), ("watch", at, None)])
    for i, line in enumerate(lines):
        if i != 3:
            s.take(tenant, endpoint, line, at)
    return endpoint


def own(c, **data):
    value = form_of(c.get("/accounts"))
    base = {"form": value, "name": "alpha-analyst", "role": "analyst", "password": PASSWORD, "again": PASSWORD,
            "mine": PASSWORD}
    return c.post("/accounts", data=dict(base, **data))


# --- E1, decisions 1 and 2, B-3, B-6, B-9, B-10: the command and serve -------------------------------------------

def test_init_makes_the_store_and_the_organisation_and_prints_the_code_once_kept_as_its_digest(tmp_path, capsys):
    at = fx.sqlite_url(tmp_path)
    assert cli.main(["server", "init", "--db", at, "--organisation", "Alpha organisation"]) == 0
    out = capsys.readouterr().out.splitlines()
    code = out[-1]
    tenant, _dot, secret = code.partition(".")   # ADR-0023 decision 2: TENANT.CODE
    assert len(out) == 4 and store.TENANT_ID.match(tenant) and web.TOKEN.match(secret)
    assert "NAME@alpha-organisation" in out[0]   # ADR-0008
    assert "the organisation's own time: the zone UTC, its week beginning on monday" in out[1]   # ADR-0018
    with open(str(tmp_path / "store.db"), "rb") as handle:
        held = handle.read()
    assert secret.encode("ascii") not in held and store.digest_of(secret).encode("ascii") in held
    with store.open(at) as s:
        assert s.first_run_open() and s.first_run_open(store.digest_of(secret), tenant=tenant)
        assert s.accounts(s.tenant_named("Alpha organisation")) == []
    assert cli.main(["server", "init", "--db", at, "--organisation", "Other organisation"]) == 2
    assert "not empty" in capsys.readouterr().err
    assert not hasattr(web, "init")   # B-9: making the store and its organisation is the command's


def test_run_listens_on_loopback_alone_without_a_certificate_and_behind_an_origin(tmp_path, capsys, monkeypatch):
    served = []
    monkeypatch.setattr(web, "serve", lambda application, host, port, cert, key, origin=None, **_: served.append(
        (type(application).__name__, host, port, cert, key, origin, application.console.origin)))
    at = fx.sqlite_url(tmp_path)
    assert cli.main(["server", "run", "--db", at]) == 2
    assert "raqib2 server init" in capsys.readouterr().err and served == []
    assert not (tmp_path / "store.db").exists()
    cli.main(["server", "init", "--db", at, "--organisation", "Alpha organisation"])
    capsys.readouterr()
    cert, key = tmp_path / "console.pem", tmp_path / "console.key"
    cert.write_text("a made-up certificate\n")
    key.write_text("a made-up key\n")
    for argv, said in [(["--listen", "192.0.2.10:8443"], "loopback address alone"),
                       (["--listen", "0.0.0.0:8443"], "loopback address alone"),
                       (["--listen", "localhost:8443"], "an address, not a name"),
                       (["--listen", "127.0.0.1"], "an address and a port"),
                       (["--cert", str(cert)], "both or neither"),
                       (["--listen", "192.0.2.10:8443", "--cert", str(tmp_path / "none.pem"), "--key", str(key)],
                        "no file at"),
                       (["--origin", "http://console.example"], "the https address a browser sees"),
                       (["--origin", "https://console.example/a/path"], "the https address a browser sees"),
                       (["--origin", "https://console.example", "--listen", "192.0.2.10:8443"], "loopback"),
                       (["--origin", "https://console.example", "--cert", str(cert), "--key", str(key)],
                        "give one or the other")]:
        assert cli.main(["server", "run", "--db", at] + argv) == 2, argv
        assert said in capsys.readouterr().err, argv
    assert served == []
    assert cli.main(["server", "run", "--db", at]) == 0
    assert capsys.readouterr().out.splitlines() == [
        "raqib2 server run: http://127.0.0.1:8443/ on the loopback address alone: no certificate was given, so "
        "nobody but this machine reaches it"]
    assert cli.main(["server", "run", "--db", at, "--listen", "[::1]:9443"]) == 0
    assert cli.main(["server", "run", "--db", at, "--listen", "192.0.2.10:443", "--cert", str(cert), "--key",
                     str(key)]) == 0
    assert cli.main(["server", "run", "--db", at, "--origin", "https://Console.example:8443"]) == 0
    assert capsys.readouterr().out.splitlines()[-1] == (
        "raqib2 server run: http://127.0.0.1:8443/ on the loopback address alone, behind the proxy a browser "
        "reaches at https://console.example:8443")
    assert served == [("Guard", "127.0.0.1", 8443, None, None, None, None),
                      ("Guard", "::1", 9443, None, None, None, None),
                      ("Guard", "192.0.2.10", 443, str(cert), str(key), None, None),
                      ("Guard", "127.0.0.1", 8443, None, None, "https://console.example:8443",
                       "https://console.example:8443")]


def test_serve_itself_refuses_an_address_beyond_loopback_without_a_certificate_and_gives_the_log_a_handler(
        tmp_path, monkeypatch):
    ran = []   # ADR-0013: serve() runs uvicorn's own Server over a Config of its own, and gives it no socket here
    monkeypatch.setattr(web.uvicorn.Server, "run", lambda server, sockets=None: ran.append(
        {"access_log": server.config.access_log, "server_header": server.config.server_header,
         "proxy_headers": server.config.proxy_headers, "sockets": sockets}))
    s, _code, application = made(fx.sqlite_url(tmp_path))
    try:
        for host, cert, origin in (("192.0.2.10", None, None), ("192.0.2.10", "c.pem", "https://console.example"),
                                   ("0.0.0.0", None, None)):
            with pytest.raises(ValueError, match="beyond loopback"):
                web.serve(application, host, 8443, cert, "k.pem" if cert else None, origin)
        assert ran == []
        for handler in [h for h in web.LOG.handlers if getattr(h, "raqib2", False)]:
            web.LOG.removeHandler(handler)
        web.serve(application, "127.0.0.1", 8443)
        mine = [h for h in web.LOG.handlers if getattr(h, "raqib2", False)]
        assert len(mine) == 1 and web.LOG.getEffectiveLevel() == logging.INFO
        assert ran[0]["access_log"] is False and ran[0]["server_header"] is False and ran[0]["proxy_headers"] is False
        assert ran[0]["sockets"] is None
        written = io.StringIO()
        mine[0].setStream(written)
        client(application).get("/sign-in")
        assert "GET /first-run" not in written.getvalue() and "GET /sign-in 303" in written.getvalue()
        web.serve(application, "127.0.0.1", 8443)
        assert len([h for h in web.LOG.handlers if getattr(h, "raqib2", False)]) == 1
    finally:
        for handler in [h for h in web.LOG.handlers if getattr(h, "raqib2", False)]:
            web.LOG.removeHandler(handler)
        s.close()


def test_each_dependency_of_the_console_is_named_at_the_version_installed_and_its_pages_are_package_data():
    with open(os.path.join(ROOT, "pyproject.toml"), "rb") as handle:
        project = tomllib.load(handle)
    server = project["project"]["optional-dependencies"]["server"]
    for name in ("starlette==1.10.0", "Jinja2==3.1.6", "uvicorn==0.54.0", "python-multipart==0.0.34"):
        assert name in server
    assert "httpx==0.29.0" in project["project"]["optional-dependencies"]["test"]
    assert project["tool"]["setuptools"]["package-data"]["raqib2.server"] == ["templates/*.html", "static/*.css"]
    assert web.TEMPLATES == TEMPLATES and web.STYLESHEET == STYLESHEET


# --- E2, decisions 3 and 4, A-2, A-3, B-1, B-2, B-7, B-8, B-10 ----------------------------------------------------

def test_while_the_first_run_is_open_every_page_leads_to_it_and_it_works_once(tmp_path, clock, monkeypatch):
    s, code, application = made(fx.sqlite_url(tmp_path))
    c = client(application)
    for path in PAGES + ("/", "/sign-in"):
        got = c.get(path)
        assert got.status_code == 303 and got.headers["location"] == "/first-run", path
    page = c.get("/first-run")
    assert page.status_code == 200 and words.FIRST_RUN_SAYS[:20] in page.text
    assert c.post("/first-run", data={"code": code, "name": "alpha-admin", "password": PASSWORD,
                                      "again": PASSWORD}).status_code == 403
    digests = []
    real = web.password_digest
    monkeypatch.setattr(web, "password_digest", lambda *a: digests.append(a) or real(*a))
    refused = first_run(c, "not the code")
    assert refused.status_code == 403 and words.FIRST_RUN_REFUSED in refused.text and digests == []   # B-8
    assert first_run(c, code, password="short", again="short").status_code == 400
    assert first_run(c, code, again=PASSWORD + " not").status_code == 400
    assert s.first_run_open() and s.accounts(s.tenant_named("Alpha organisation")) == []
    slowed = first_run(c, code)   # three failed posts from this source: the fourth waits its turn (B-8)
    assert slowed.status_code == 429 and digests == []
    clock.t += web.WAIT_FIRST
    done = first_run(c, code)
    assert done.status_code == 200 and words.FIRST_RUN_DONE in done.text
    assert words.first_run_done("alpha-admin") in done.text and "Alpha organisation" not in done.text   # A-6
    assert len(digests) == 1
    told = c.get("/sign-in?organisation=Alpha+organisation&done=first-run")
    assert words.FIRST_RUN_DONE not in told.text and "Alpha organisation" not in told.text   # B-10
    again = c.get("/first-run")   # ADR-0008 A-6: the page answers the same, whether a code is open or not
    assert again.status_code == 200 and FORM.sub("", again.text) == FORM.sub("", page.text)
    clock.t += web.SOURCE_WAIT_MOST
    assert first_run(c, code).status_code == 403   # a code taken: the one answer
    assert not s.first_run_open()
    other = client(web.app(s))
    assert other.get("/first-run").status_code == 200 and other.get("/fleet").headers["location"] == "/sign-in"
    tenant = s.tenant_named("Alpha organisation")
    assert [r["what"] for r in s.record(tenant)] == [words.RECORD_FIRST_RUN]
    assert [(a["name"], a["role"]) for a in s.accounts(tenant)] == [("alpha-admin", "administrator")]
    held = s.account(tenant, "alpha-admin")
    assert held["kdf"] == web.kdf() and PASSWORD not in repr(held)
    assert held["digest"] == real(PASSWORD, held["salt"], held["kdf"])
    clock.t += web.SOURCE_WAIT_MOST + 1
    assert sign_in(other, "Alpha organisation", "admin", "admin").status_code == 403   # no default account


def test_the_digest_is_scrypt_at_the_ruled_parameters_at_most_two_at_once(monkeypatch):
    assert REAL_SCRYPT == {"n": 2 ** 17, "r": 8, "p": 1} and web.SCRYPT_RULED == (2 ** 17, 8, 1)
    ruled = "scrypt:%d:%d:%d:%d" % (2 ** 17, 8, 1, web.SCRYPT_LENGTH)
    real = web.password_digest(PASSWORD, "0f" * 16, ruled)
    assert len(real) == 64 and real != web.password_digest(PASSWORD, "0f" * 16)
    working, most, lock = [0], [0], threading.Lock()
    scrypt = web.hashlib.scrypt

    def counted(*args, **kwargs):
        with lock:
            working[0] += 1
            most[0] = max(most[0], working[0])
        fx.until(lambda: most[0] >= 2, "two digests at once")   # S-1: the first waits for a second beside it
        threading.Event().wait(0.05)   # and a third, were it let in, has a moment to be seen
        with lock:
            working[0] -= 1
        return scrypt(*args, **kwargs)

    monkeypatch.setattr(web.hashlib, "scrypt", counted)
    threads = [threading.Thread(target=web.password_digest, args=(PASSWORD, "0f" * 16)) for _ in range(6)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(120)
    assert most[0] == web.DIGESTS_AT_ONCE == 2


def test_with_no_session_every_page_leads_to_sign_in(alpha):
    c = client(alpha["app"])
    for path in PAGES + ("/",):
        assert c.get(path).status_code == 303, path
    assert c.get("/fleet").headers["location"] == "/sign-in"
    assert c.post("/accounts", data={}).headers["location"] == "/sign-in"
    assert c.post("/sign-out", data={}).headers["location"] == "/sign-in"
    page = c.get("/sign-in")
    assert page.status_code == 200 and 'name="organisation"' not in page.text   # ADR-0008: nothing else asked
    assert 'name="name"' in page.text and 'name="password"' not in page.text   # ADR-0022 decision 5: the name first
    local = c.get("/sign-in/local")   # and the password page, the same in every installation
    for name in ('name="name"', 'name="password"'):
        assert name in local.text


def test_every_failure_of_a_sign_in_has_one_answer_the_same_calls_and_the_same_cost(alpha, monkeypatch):
    calls, kinds = [], []
    for name in ("attempt", "attempt_passed", "tenant_named", "tenant_signing", "account", "session_add", "record_add", "tenant",
                 "session"):
        for cls in [c for c in (store.Store, store.Directory) if name in vars(c)]:   # ADR-0023: as held
            method = vars(cls)[name]
            monkeypatch.setattr(cls, name, lambda self, *a, _m=method, _n=name, **k: calls.append(_n) or _m(
                self, *a, **k))
    real = web.password_digest
    monkeypatch.setattr(web, "password_digest", lambda p, salt, kind=None: kinds.append(kind) or real(p, salt, kind))
    c = client(alpha["app"])
    answers, seen = [], []
    for organisation, name, password in (("Alpha organisation", "alpha-admin", "not the password"),
                                         ("Alpha organisation", "nobody-here", PASSWORD),
                                         ("No such organisation", "alpha-admin", PASSWORD)):
        calls.clear()
        answers.append(sign_in(c, organisation, name, password))
        seen.append(list(calls))
    assert {a.status_code for a in answers} == {403}
    assert {NOTICE.search(a.text).group(1) for a in answers} == {words.SIGN_IN_REFUSED}
    # A-3; ADR-0022 decision 5: the name-first page and Continue (each reads the suffix alone) come before them
    assert seen[0] == seen[1] == seen[2] and seen[0][4:7] == ["tenant_signing", "attempt", "account"]
    assert kinds == [alpha["store"].account(alpha["tenant"], "alpha-admin")["kdf"], web.kdf(), web.kdf()]


def test_the_account_s_wait_never_passes_five_seconds_and_the_source_s_grows(tmp_path, clock):
    s, code, application = made(fx.sqlite_url(tmp_path), origin="https://console.example")
    try:
        c = client(application, https=True)
        assert first_run(c, code).status_code == 200
        for i in range(10):   # from sources of their own, one failure after another: never shut past 5 s
            got = sign_in(c, "Alpha organisation", "alpha-admin", "not the password",
                          headers={"x-forwarded-for": "198.51.100.7, 192.0.2.%d" % (10 + i)})
            assert got.status_code == 403, i
            clock.t += web.ACCOUNT_WAIT_MOST + 1
        clock.t -= web.ACCOUNT_WAIT_MOST + 1
        slowed = sign_in(c, "Alpha organisation", "alpha-admin", headers={"x-forwarded-for": "192.0.2.98"})
        assert slowed.status_code == 429 and NOTICE.search(slowed.text).group(1) == words.sign_in_wait(5)
        clock.t += web.ACCOUNT_WAIT_MOST
        assert sign_in(c, "Alpha organisation", "alpha-admin",
                       headers={"x-forwarded-for": "192.0.2.99"}).status_code == 303   # the owner is not shut out
        names = iter(range(100))

        def wrong():   # the password page alone: "continue" has a count of its own (ADR-0023 A-5)
            other = client(application, https=True)
            page = other.get("/sign-in/local")
            return other.post("/sign-in/local", data={"form": form_of(page), "password": "x",
                                                      "name": "name-%d@alpha-organisation" % next(names)},
                              headers={"x-forwarded-for": "192.0.2.200"})

        for _ in range(web.FREE_ATTEMPTS):
            assert wrong().status_code == 403
        for wait in (2, 4, 8, 16):   # the source's wait grows past the account's
            got = wrong()
            assert got.status_code == 429 and NOTICE.search(got.text).group(1) == words.sign_in_wait(wait)
            clock.t += wait
            assert wrong().status_code == 403
    finally:
        s.close()


def test_the_cookies_are_sent_only_here_over_this_scheme_and_hidden_from_scripts(alpha, tmp_path):
    s, tenant = alpha["store"], alpha["tenant"]
    for c, name, flags in ((client(alpha["app"], https=True), "__Host-raqib2_session",
                            {"httponly", "path=/", "samesite=strict", "secure"}),
                           (client(alpha["app"]), "raqib2_session", {"httponly", "path=/", "samesite=strict"})):
        got = sign_in(c, "Alpha organisation", "alpha-admin")
        cookie = [v for k, v in got.headers.multi_items() if k == "set-cookie" and "raqib2_session=" in v][0]
        assert cookie.startswith(name + "=" + tenant + ".")
        assert {p.strip().lower() for p in cookie.split(";")[1:]} == flags
        secret = cookie.split(";")[0].split(".", 1)[1]
        assert s.session(tenant, store.digest_of(secret))["account"] == "alpha-admin"
    behind = web.app(s, origin="https://console.example")   # the app sees plain http, as behind a proxy
    for origin, want in ((HTTP, 403), ("https://console.example", 303)):
        c = client(behind)
        page = c.get("/sign-in/local")
        form_cookie = [v for k, v in page.headers.multi_items() if k == "set-cookie" and "raqib2_form=" in v][0]
        assert form_cookie.startswith("__Host-raqib2_form=") and "Secure" in form_cookie
        got = c.post("/sign-in/local", data={"form": form_of(page), "name": "%s@%s" % ("alpha-admin", store.suffix_of("Alpha organisation")), "password": PASSWORD},
                     headers={"origin": origin, "cookie": form_cookie.split(";")[0]})
        assert got.status_code == want, origin   # behind a proxy, the origin is the proxy's
    cookie = [v for k, v in got.headers.multi_items() if k == "set-cookie" and "raqib2_session=" in v][0]
    assert cookie.startswith("__Host-raqib2_session=") and "Secure" in cookie
    assert got.headers["strict-transport-security"] == web.HSTS[1]


def test_a_session_ends_after_a_time_without_use_after_its_longest_and_at_sign_out(alpha):
    c, clock = alpha["client"], alpha["clock"]
    clock.t += web.SESSION_IDLE - 1
    assert c.get("/fleet").status_code == 200
    clock.t += web.SESSION_IDLE + 1
    assert c.get("/fleet").headers["location"] == "/sign-in"
    assert sign_in(c, "Alpha organisation", "alpha-admin").status_code == 303
    for _ in range(int(web.SESSION_MOST // (web.SESSION_IDLE - 1)) + 1):
        clock.t += web.SESSION_IDLE - 1
        if c.get("/fleet").status_code != 200:
            break
    assert c.get("/fleet").headers["location"] == "/sign-in"
    assert sign_in(c, "Alpha organisation", "alpha-admin").status_code == 303
    kept = dict(c.cookies)
    page = c.get("/fleet")
    assert c.post("/sign-out", data={}).status_code == 403
    out = c.post("/sign-out", data={"form": form_of(page)})
    assert out.status_code == 303 and out.headers["location"] == "/sign-in"
    again = client(alpha["app"])
    again.cookies.update(kept)
    assert again.get("/fleet").headers["location"] == "/sign-in"
    assert [r["what"] for r in alpha["store"].record(alpha["tenant"])][-1] == words.RECORD_SIGNED_OUT


def test_a_sign_in_ends_the_browser_s_earlier_session_and_an_account_holds_at_most_ten(alpha):
    s, tenant, c = alpha["store"], alpha["tenant"], alpha["client"]
    first = dict(c.cookies)
    assert sign_in(c, "Alpha organisation", "alpha-admin").status_code == 303
    stale = client(alpha["app"])
    stale.cookies.update(first)
    assert stale.get("/fleet").headers["location"] == "/sign-in"
    browsers = []
    for _ in range(store.SESSIONS_MOST + 1):
        b = client(alpha["app"])
        assert sign_in(b, "Alpha organisation", "alpha-admin").status_code == 303
        browsers.append(b)
        alpha["clock"].t += 1
    assert c.get("/fleet").headers["location"] == "/sign-in"   # the oldest ended
    assert [b.get("/fleet").status_code for b in browsers] == [303] + [200] * store.SESSIONS_MOST


def test_a_live_session_reads_its_account_s_role_at_each_request_and_ends_with_the_account(alpha):
    s, tenant, c = alpha["store"], alpha["tenant"], alpha["client"]
    add_account(s, tenant, "alpha-analyst", "analyst", "alpha-admin")
    b = client(alpha["app"])
    assert sign_in(b, "Alpha organisation", "alpha-analyst").status_code == 303
    assert 'action="/accounts"' not in b.get("/accounts").text
    key = store.name_key("alpha-analyst")
    fx.tamper(alpha["url"], lambda st: st.update(st.ACCOUNTS).where(st.ACCOUNTS.c.tenant == tenant,
                                                                     st.ACCOUNTS.c.key == key)
              .values(role="administrator"))
    assert 'action="/accounts"' in b.get("/accounts").text
    fx.tamper(alpha["url"], lambda st: st.delete(st.ACCOUNTS).where(st.ACCOUNTS.c.tenant == tenant,
                                                                     st.ACCOUNTS.c.key == key))
    assert b.get("/fleet").headers["location"] == "/sign-in"


def test_a_changing_request_is_refused_without_its_value_or_from_another_site(alpha):
    c, s, tenant = alpha["client"], alpha["store"], alpha["tenant"]
    value = form_of(c.get("/accounts"))
    data = {"name": "alpha-analyst", "role": "analyst", "password": PASSWORD, "again": PASSWORD, "mine": PASSWORD}
    assert c.post("/accounts", data=data).status_code == 403
    assert c.post("/accounts", data=dict(data, form="not the value" * 4)).status_code == 403
    assert c.post("/accounts", data=dict(data, form=value),
                  headers={"origin": "https://elsewhere.example"}).status_code == 403
    assert c.post("/accounts", data=dict(data, form=value),
                  headers={"sec-fetch-site": "cross-site"}).status_code == 403
    assert s.account(tenant, "alpha-analyst") is None
    fresh = client(alpha["app"])
    page = fresh.get("/sign-in/local")
    assert fresh.post("/sign-in/local", data={"name": "%s@%s" % ("alpha-admin", store.suffix_of("Alpha organisation")),
                                              "password": PASSWORD}).status_code == 403
    assert fresh.post("/sign-in", data={"name": "alpha-admin"}).status_code == 403   # ADR-0022: Continue too
    assert fresh.post("/sign-in/local", data={"form": form_of(page), "name": "%s@%s" % ("alpha-admin", store.suffix_of("Alpha organisation")), "password": PASSWORD},
                      headers={"origin": "https://elsewhere.example"}).status_code == 403


def test_adding_an_account_asks_the_administrator_s_own_password_and_its_words_follow_the_act(alpha):
    c, s, tenant = alpha["client"], alpha["store"], alpha["tenant"]
    wrong = own(c, mine="not my password")
    assert wrong.status_code == 403 and words.OWN_PASSWORD_WRONG in wrong.text
    assert s.account(tenant, "alpha-analyst") is None
    done = own(c)
    assert done.status_code == 200 and words.ACCOUNT_ADDED in done.text
    assert s.account(tenant, "alpha-analyst")["role"] == "analyst"
    assert words.record_account_added("alpha-analyst", "analyst") in [r["what"] for r in s.record(tenant)]
    assert words.ACCOUNT_ADDED not in c.get("/accounts?done=added").text   # B-10
    held = own(c)
    assert held.status_code == 400 and words.ACCOUNT_HELD in held.text
    wrong_role = own(c, name="x2", role="owner")
    assert wrong_role.status_code == 400 and words.ROLE_WRONG in wrong_role.text


@pytest.mark.parametrize("role", ["analyst", "auditor"])
def test_an_analyst_and_an_auditor_read_every_page_and_change_nothing(alpha, role):
    add_account(alpha["store"], alpha["tenant"], "alpha-" + role, role, "alpha-admin")
    c = client(alpha["app"])
    assert sign_in(c, "Alpha organisation", "alpha-" + role).status_code == 303
    for path in PAGES[:4]:
        assert c.get(path).status_code == 200, path
    page = c.get("/accounts")
    assert 'action="/accounts"' not in page.text and words.ACCOUNTS_READ_ONLY in page.text
    refused = c.post("/accounts", data={"form": form_of(page), "name": "made-by-" + role, "role": "administrator",
                                        "password": PASSWORD, "again": PASSWORD, "mine": PASSWORD})
    assert refused.status_code == 403 and alpha["store"].account(alpha["tenant"], "made-by-" + role) is None


def test_the_bounds_of_a_body_and_of_its_fields(alpha):
    c = client(alpha["app"])
    page = c.get("/sign-in")
    assert c.post("/sign-in", content=b"organisation=" + b"x" * (web.BODY_MOST + 1),
                  headers={"content-type": "application/x-www-form-urlencoded"}).status_code == 413
    many = {"f%d" % i: "x" for i in range(web.FIELDS_MOST + 1)}
    assert c.post("/sign-in", data=dict(many, form=form_of(page))).status_code == 400


# --- E3, decision 5, A-5, B-4, B-5: the pages --------------------------------------------------------------------

def test_every_page_says_which_organisation_it_shows_and_who_is_signed_in(alpha):
    fill(alpha["store"], alpha["tenant"], alpha["tmp"], "alpha", alpha["clock"]())
    for path in PAGES:
        page = alpha["client"].get(path)
        assert page.status_code == 200, path
        top = page.text.split('<header class="top">', 1)[1].split("</header>", 1)[0]
        assert "Alpha organisation" in top and "alpha-admin" in top and words.ROLES["administrator"] in top, path


def test_the_fleet_says_silence_and_breaks_of_the_whole_organisation_whatever_page_is_shown(alpha, monkeypatch):
    s, tenant, clock = alpha["store"], alpha["tenant"], alpha["clock"]
    empty = alpha["client"].get("/fleet").text
    assert words.FLEET_EMPTY in empty and words.STATES["never"] in empty and 'class="notice alarm"' in empty
    heard = clock()
    s.endpoint_heard(tenant, "a-steady.example", fx.ENGINE_VERSION, "p-1", ["a", "b"], heard)
    s.endpoint_heard(tenant, "z-quiet.example", fx.ENGINE_VERSION, "p-1", [], heard, beat=20)
    clock.t += 3 * 20
    page = alpha["client"].get("/fleet").text
    assert escaped(words.fleet_heard(2)) in page and "row-silent" not in page
    clock.t += 1
    monkeypatch.setattr(web, "PAGE", 1)
    page = alpha["client"].get("/fleet").text   # ADR-0029 L-3: the silent one first, whatever its name
    assert "a-steady.example" not in page and escaped(words.fleet_silent(1, 2)) in page
    later = html.unescape(re.search(r'href="(/fleet\?[^"]*after=[^"]+)"', page).group(1))
    other = alpha["client"].get(later).text   # beyond the page it is shown on
    assert "a-steady.example</a>" in other and "row-silent" not in other
    assert escaped(words.fleet_silent(1, 2)) in other
    row = page.split("z-quiet.example</a>", 1)
    assert "row-silent" in row[0].rsplit("<tr", 1)[1] and words.STATES["silent"] in row[0].rsplit("<tr", 1)[1]
    assert ">%s<" % words.PLAIN["silent"] in row[0].rsplit("<tr", 1)[1]   # L-2
    assert fx.told(words.silent_since, heard) in row[1] and words.ago(61) in row[1] and words.beat(20) in row[1]
    fill(s, tenant, alpha["tmp"], "zz", clock())
    page = alpha["client"].get("/fleet").text
    assert escaped(words.fleet_broken(1, 3)) in page and "zz-endpoint.example" not in page
    assert web.state_of(None, 0, clock.t) == "never" and store.SILENT_BEATS == 3 and store.BEAT == 60


def test_one_endpoint_says_what_it_said_what_it_cannot_see_and_its_events_newest_first_with_a_break(alpha,
                                                                                                     monkeypatch):
    s, tenant, clock = alpha["store"], alpha["tenant"], alpha["clock"]
    endpoint = fill(s, tenant, alpha["tmp"], "alpha", clock())
    page = alpha["client"].get("/endpoint?name=" + endpoint)
    assert page.status_code == 200
    for said in (endpoint, fx.ENGINE_VERSION, "alpha-policy", "alpha blind spot", words.STATES["active"],
                 words.CANNOT_SEE, words.SAID, words.endpoint_breaks(1)):
        assert said in page.text, said
    rows = page.text.split("<tbody>", 1)[1].split("<tr")[1:]
    assert len(rows) == 4
    seqs = [int(re.search(r'class="num">([0-9]+)<', r).group(1)) for r in rows]
    assert seqs == sorted(seqs, reverse=True) and all(clock() in r for r in rows)
    broken = [r for r in rows if words.STATES["break"] in r]
    assert len(broken) == 1 and words.break_why("names") in broken[0] and "row-break" in broken[0]
    assert alpha["client"].get("/endpoint?name=none.example").status_code == 404
    assert alpha["client"].get("/endpoint").status_code == 404
    monkeypatch.setattr(web, "PAGE", 3)
    first = alpha["client"].get("/endpoint?name=" + endpoint).text
    assert words.endpoint_breaks(1) in first
    older = re.search(r'href="(/endpoint\?name=[^"]+&amp;before=[0-9]+)#lines"', first).group(1).replace("&amp;", "&")
    rest = alpha["client"].get(older).text
    assert len(rest.split("<tbody>", 1)[1].split("<tr")[1:]) == 1 and words.NEWER in rest
    assert words.endpoint_breaks(1) in rest   # whatever page is shown


def test_findings_hold_every_event_that_carries_an_alarm_newest_first_each_leading_to_its_endpoint(alpha,
                                                                                                    monkeypatch):
    s, tenant, clock = alpha["store"], alpha["tenant"], alpha["clock"]
    assert words.FINDINGS_NONE in alpha["client"].get("/findings").text
    first = fill(s, tenant, alpha["tmp"], "alpha", clock())
    clock.t += 5
    second = fill(s, tenant, alpha["tmp"], "other", clock())
    page = alpha["client"].get("/findings").text
    assert web.ALARM_KINDS == ("finding", "source-finding", "hole")
    assert page.index("other hole detail") < page.index("other finding summary") < page.index("alpha finding summary")
    assert 'href="/endpoint?name=%s"' % first in page and 'href="/endpoint?name=%s"' % second in page
    assert "alpha hole detail" in page and "OTHER-RULE" in page
    assert page.split('<h2 id="list">')[1].count("<tr") == 1 + 4   # ADR-0029 O-7: the server's has a head too
    monkeypatch.setattr(web, "PAGE", 1)
    one = alpha["client"].get("/findings").text
    assert "other hole detail" in one and "alpha finding summary" not in one
    older = re.search(r'href="(/findings\?before=[0-9]+)"', one).group(1)
    assert "other finding summary" in alpha["client"].get(older).text


def test_the_record_checks_the_entries_it_shows_and_shows_a_changed_entry_or_a_broken_edge_as_a_break(alpha,
                                                                                                    monkeypatch):
    s, tenant, at = alpha["store"], alpha["tenant"], alpha["url"]
    page = alpha["client"].get("/record").text
    assert words.record_whole(1, 2) in page and words.STATES["whole"] in page
    assert page.index(words.RECORD_SIGNED_IN) < page.index(words.RECORD_FIRST_RUN)   # newest first
    for i in range(3, 7):
        s.record_add(tenant, "alpha-admin", "act %d" % i, web.now())
    monkeypatch.setattr(web, "PAGE", 2)
    assert words.record_whole(5, 6) in alpha["client"].get("/record").text
    fx.tamper(at, lambda st: st.update(st.RECORD).where(st.RECORD.c.tenant == tenant, st.RECORD.c.seq == 4)
              .values(digest="0" * 64))   # the link at the page's edge: entry 5 names entry 4's digest
    broken = alpha["client"].get("/record").text
    assert words.STATES["break"] in broken and "entry 5: its prev is not the digest" in broken
    fx.tamper(at, lambda st: st.update(st.RECORD).where(st.RECORD.c.tenant == tenant, st.RECORD.c.seq == 3)
              .values(what="act changed"))
    shown = alpha["client"].get("/record?before=5").text
    assert "entry 3: its line is not its row&#39;s" in shown and words.STATES["break"] in shown
    fx.tamper(at, lambda st: st.delete(st.RECORD).where(st.RECORD.c.tenant == tenant, st.RECORD.c.seq == 2))
    gap = alpha["client"].get("/record?before=4").text
    assert gap.count("<tr") == 1 + 2 and words.STATES["break"] in gap   # a jump in the numbers: a break, not 500


def test_the_pages_read_with_a_bound_and_no_call_of_the_store_runs_on_the_event_loop(alpha, monkeypatch):
    asked, on_loop = [], []
    public = [n for n, v in vars(store.Store).items() if not n.startswith("_") and callable(v) and n != "close"]

    def running():
        try:
            asyncio.get_running_loop()
        except RuntimeError:
            return False
        return True

    for name in public:
        method = getattr(store.Store, name)
        monkeypatch.setattr(store.Store, name, lambda self, *a, _m=method, _n=name, **k: (
            asked.append((_n, k.get("limit"), k.get("newest"))), running() and on_loop.append(_n), _m(self, *a, **k))[2])
    fill(alpha["store"], alpha["tenant"], alpha["tmp"], "alpha", alpha["clock"]())
    asked.clear()
    for path in PAGES:
        alpha["client"].get(path)
    own(alpha["client"])
    sign_in(client(alpha["app"]), "Alpha organisation", "alpha-admin")
    assert on_loop == [] and asked
    listing = [(n, limit, new) for n, limit, new in asked if n in ("events", "record", "endpoints", "accounts")]
    assert listing and all(0 < limit <= web.PAGE + 1 for _n, limit, _new in listing)
    assert all(new for n, limit, new in listing if n in ("events", "record") and limit == web.PAGE + 1)


# --- E4, decision 6, B-9: tenancy in the web layer ---------------------------------------------------------------

def test_a_second_tenant_s_administrator_finds_nothing_of_the_first_on_any_page_nor_in_a_log(url, tmp_path, clock,
                                                                                            caplog):
    caplog.set_level(logging.INFO, logger="raqib2.server.web")
    s, code, application = made(url)
    try:
        c = client(application)
        first_run(c, code)
        sign_in(c, "Alpha organisation", "alpha-admin")
        first = s.tenant_named("Alpha organisation")
        endpoint = fill(s, first, tmp_path, "alpha", clock())
        add_account(s, first, "alpha-analyst", "analyst", "alpha-admin")
        own(c, name="alpha-auditor", role="auditor")
        for path in PAGES:
            assert "alpha" in c.get(path).text, path
        marks = [first, "Alpha organisation", endpoint, "alpha-host.example", "alpha-run", "alpha-admin",
                 "alpha-analyst", "alpha-auditor", "alpha finding summary", "alpha blind spot", "alpha-policy",
                 "ALPHA-RULE", "alpha hole detail"]
        second = store.new_tenant_id()
        s.tenant_add(second, "Beta organisation", clock())
        add_account(s, second, "beta-admin", "administrator")
        b = client(application)
        assert sign_in(b, "Beta organisation", "beta-admin").status_code == 303
        caplog.clear()
        for path in PAGES + ("/endpoint?name=" + endpoint, "/fleet?after=a", "/findings?before=99",
                             "/record?before=99", "/accounts?after=a", "/no-such-page", STYLESHEET_PATH):
            got = b.get(path)
            assert got.status_code in (200, 404), path
            assert [m for m in marks if m in got.text or m in str(got.headers)] == [], path
        assert b.get("/endpoint?name=" + endpoint).status_code == 404
        refused = b.post("/accounts", data={"form": "x" * 40, "name": "alpha-admin"})
        assert refused.status_code == 403 and [m for m in marks if m in refused.text] == []
        assert [m for m in marks if m in caplog.text] == [] and caplog.text
        nobody = client(application)
        for path in PAGES:
            assert nobody.get(path).headers["location"] == "/sign-in", path
    finally:
        s.close()


def store_calls(tree):
    """(the function a call is in, the method, the first argument's text) for every call of a Store method's name,
    on whatever object (B-9) - and (ADR-0024 F-9) for every call of a method that the installation's own class alone has
    (store.Stores), on the console's store."""
    methods = {n for n, v in vars(store.Store).items() if callable(v) and not n.startswith("_")}
    alone = {n for n, v in vars(store.Stores).items() if callable(v) and not n.startswith("_")} - methods
    found = []
    for function in ast.walk(tree):
        if not isinstance(function, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        for node in ast.walk(function):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and (
                    node.func.attr in methods or (node.func.attr in alone and
                                                  ast.unparse(node.func.value) == "self.store")):
                owner = ast.unparse(node.func.value)
                first = ast.unparse(node.args[0]) if node.args else None
                found.append((function.name, owner, node.func.attr, first))
    return found


def test_one_function_binds_a_request_to_its_tenant_and_every_page_passes_that_tenant():
    with open(WEB_PY, encoding="ascii") as handle:
        tree = ast.parse(handle.read())
    calls = [c for c in store_calls(tree) if c[0] != "route"]
    assert calls and {owner for _f, owner, _m, _a in calls} == {"self.store"}
    may = {   # ADR-0008 A-9: each of the installation's methods, held to the functions that may call it
        "tenant_signing": {"sign_in", "plain", "whose", "installation_line", "installation_alarm",   # ADR-0013
                           "endpoints_counted", "sign_in_local", "oidc_start"},   # ADR-0022: the name first
        "first_run_open": {"first_run_page", "first_run"},   # first_run_page's own reading of a code: first_run_kind
        "first_run_take": {"first_run_page"}, "attempt": {"counted", "continue_counted"},   # ADR-0023 A-5
        "attempt_passed": {"first_run_page", "sign_in_local", "sign_in_code", "guarded", "oidc_signed", "oidc_fresh",
                           "continue_passed"},
        "provider": {"first_run_page", "plain", "output_private_ok", "whose", "installation_line", "sso_private_ok",
                     "installation_alarm", "endpoints_counted",
                     "own_findings"},   # ADR-0023 C-11: the findings shown where no provider is held   # ADR-0013 decision 1: whose the settings are
        "provider_take": {"first_run_page"},
        "operator_code_open": {"first_run_page"}, "operator_code_take": {"first_run_page"},
        "operator": {"sign_in_local", "own", "provider_page", "keys_unopened"},
        "operators": {"provider_page", "keys_unopened"}, "directory": {"provider_page", "keys_unopened", "endpoints_counted", "keys_checked"}, "customer_add": {"provider_page"}, "operator_code_add": {"provider_page"},
        "operator_codes": {"provider_page"}, "operator_code_withdraw": {"provider_page"},
        "operator_remove": {"provider_page"}, "operator_factor_off": {"provider_page", "second_factor"},
        "operator_entries": {"provider_page", "removal_refused"}, "operator_leave": {"leave"}, "operator_enter_one": {"provider_page"},
        "operator_session_add": {"sign_in_local"},
        "operator_session": {"bind", "entry_refused"},   # ADR-0029 AO-6: read again after an entry was refused
        "operator_session_used": {"bind", "sign_in_code"}, "operator_session_end": set(),
        "operator_sessions_lapsed": {"lapse"}, "operator_factor_begin": {"second_factor"},
        "operator_factor_confirm": {"second_factor"}, "operator_factor_use": {"use_factor"},
        "installation_record_add": {"first_run_page", "sign_in_local", "sign_in_code", "sign_out", "second_factor",
                                    "provider_page", "say_unopened", "installation_line", "installation_alarm",
                                    "served_said",   # ADR-0023 decision 4: a customer not served, said
                                    "key_said"},   # ADR-0023 A-9: a customer's key in trouble, said
        "installation_record": {"provider_record"}, "installation_record_check": {"provider_record"},
        # ADR-0018 decision 6: the provider's own time, and the line of each making of its report
        "provider_time": {"provider_report_asked", "provider_report_values",
                          "zone_of"},   # ADR-0025 decision 3: the provider's own pages in its own time
        "provider_time_set": {"provider_reports"},
        "installation_record_reading": {"provider_reading"},   # ADR-0018 A-6: an operator's readings, bounded
    }
    assert set(may) <= set(store.INSTALLATION)
    alone = {   # ADR-0024 F-9 (T-6): the methods of store.Stores alone, each held to the functions that may call it
        "first_run_stood": {"first_run"}, "customer_held": {"provider_page"},   # E-1; F-3
        "changes": {"served_said"}, "customer": {"key_said", "provider_page", "key_look",
                                                      "entry_refused"}, "customer_key": {"key_read"},   # ADR-0029 AK-5
        "customer_key_set": {"key_read"}, "destroyed_count": {"provider_page"}, "destroyed_rows": {"provider_page"},
        "finding": {"key_said"}, "finding_ended": {"key_said"},
        "installation_findings": {"own_findings", "provider_page"}, "owed": {"provider_page"},
        "own_folder": {"judging_own"}, "served": {"customer_unread", "sign_in"},
    }
    assert not set(alone) & {n for n, v in vars(store.Store).items() if callable(v)}
    assert {m for _f, _o, m, _a in calls} >= set(alone)   # each is seen by this walk
    for function, _owner, method, first in calls:
        function = {"signed_local": "sign_in_local", "code_signed": "sign_in_code",   # ADR-0023 B-2 Q-4, C-3
                    "first_run_kind": "first_run_page",   # ADR-0024 F-2: the code read before a making, and after one
                    "provider_page_read": "provider_page"}.get(function, function)   # decision 6: each apart
        assert method not in {"provider_tenants", "tenant_add", "tenant_named", "operator_add",
                              "operator_factor_pending_clear"} | set(store.COPY), (function, method)
        if method in store.INSTALLATION:
            assert function in may.get(method, ()), (function, method)
        elif not hasattr(store.Store, method):
            assert function in alone.get(method, ()), (function, method)
        elif function in ("bind", "leave"):
            assert first == "tenant", (function, method)
        elif function == "sign_in":   # ADR-0022 decision 5: Continue reads the suffix's tenant and its setting alone
            assert (method, first) == ("sso_lead", "tenant"), (method, first)
        elif function == "sign_in_local":
            assert (method, first) in {("account", "tenant"), ("session_add", "tenant"), ("record_add", "tenant"),
                                       ("sso_lead", "tenant"), ("account_break_glass", "tenant"),   # ADR-0022 A-2
                                       ("console_finding", "tenant")}, (method, first)
        elif function in ("oidc_start", "oidc_back", "oidc_refuse", "oidc_fresh", "oidc_signed", "sso_tick",
                          "sso_daily_fetch", "sso_private_ok", "oidc_returned", "oidc_judged", "oidc_role"):
            # ADR-0022 decision 19: the start's tenant, read from its suffix (or the session's); the return's, from
            # the binding cookie its start set; the timer's, its own walk's - each read under its tenant first
            assert first == "tenant", (function, method, first)
        elif function in ("keys_unopened", "sealed_kinds"):   # C-1, C-14: at the start, each through its own calls
            assert first == "customer", (function, method, first)
        elif function == "provider_page" and first == "customer":   # ADR-0008 decision 4: each customer's own calls
            assert method in {"tenant", "record_add", "alarms", "open_alarms", "customer_code", "customer_code_make",
                              "customer_code_withdraw", "output_private", "output_private_set",
                              "sso_private", "sso_private_set"}, (function, method)   # ADR-0022 decision 7
        elif function == "output_private_ok":   # ADR-0011 A-4: the tenant its caller names (the page: seat.tenant;
            assert (method, first) == ("output_private", "tenant"), (function, method)   # the timer: its own walk's)
        elif function in ("installation_line", "installation_alarm", "endpoints_counted"):   # ADR-0013: the one
            assert (method, first) in {("record_add", "alone"), ("console_finding", "alone"),   # organisation's, or
                                       ("alarms", "alone"), ("alarms", "customer")}, (function, method)   # each's own
        elif function in ("provider_report_asked", "provider_daily_written") and first == "customer":   # ADR-0018
            # decision 6 (T-7), ADR-0019 A-10 (G-2): a line a day in each customer read, and the ones a fault left
            assert method == "record_daily", (function, method)
        elif function == "provider_report_asked" and first == "customer":   # ADR-0018 decision 6: T-7, a line a
            assert method == "record_daily", (function, method)               # day in each customer read
        elif function == "provider_page" and first == "new":
            assert method == "record_add", (function, method)
        else:
            assert first == "seat.tenant", (function, method, first)
    text = open(WEB_PY, encoding="ascii").read()
    assert "provider_tenants(" not in text and "open_source" not in text and "open_empty" not in text


def test_one_clock_function_and_no_other_reading_of_a_clock():
    with open(WEB_PY, encoding="ascii") as handle:
        tree = ast.parse(handle.read())
    reads = []
    for function in [n for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]:
        for node in ast.walk(function):
            if isinstance(node, ast.Attribute) and node.attr in ("now", "utcnow", "time", "monotonic", "today"):
                reads.append((function.name, node.attr))
    assert reads == [("now", "now")]
    assert not any(isinstance(n, ast.Import) and any(a.name == "time" for a in n.names) for n in ast.walk(tree))
    assert web.seconds("2026-11-28T10:00:01.500Z") - web.seconds(START) == 1.5


# --- E5, decision 7: headers, the error page, logs; text as text (B-12) --------------------------------------------

def test_every_answer_carries_the_headers_and_an_error_says_a_number_and_no_detail(alpha, monkeypatch, caplog):
    caplog.set_level(logging.INFO, logger="raqib2.server.web")
    c = alpha["client"]
    detail = "a detail of the fault " + "alpha-admin"

    def failing(self, request, form, seat):
        raise RuntimeError(detail)

    monkeypatch.setattr(web.Console, "findings", failing)
    faulty = client(web.app(alpha["store"]))
    faulty.cookies.update(dict(c.cookies))
    answers = {"page": c.get("/fleet"), "door": client(alpha["app"]).get("/sign-in"),
               "css": c.get(STYLESHEET_PATH), "404": c.get("/no-such-page"), "405": c.delete("/fleet"),
               "403": c.post("/accounts", data={}), "500": faulty.get("/findings")}
    for name, got in answers.items():
        for header, value in web.HEADERS:
            assert got.headers.get(header) == value, (name, header)
        assert "strict-transport-security" not in got.headers, name
    assert answers["500"].status_code == 500 and ">500<" in answers["500"].text
    assert detail not in answers["500"].text and "RuntimeError" not in answers["500"].text
    assert words.ERRORS[500] in answers["500"].text and words.ERRORS[404] in answers["404"].text
    assert answers["405"].status_code == 405 and answers["404"].status_code == 404
    assert "RuntimeError" in caplog.text and detail not in caplog.text and "alpha-admin" not in caplog.text
    assert "GET /findings: a fault of the kind RuntimeError" in caplog.text and "GET /fleet 200" in caplog.text
    assert PASSWORD not in caplog.text and alpha["code"] not in caplog.text
    secure = client(alpha["app"], https=True).get("/sign-in")
    assert secure.headers["strict-transport-security"] == web.HSTS[1]
    assert "default-src 'none'" in answers["page"].headers["content-security-policy"]
    assert "frame-ancestors 'none'" in answers["page"].headers["content-security-policy"]


def escaped(text):
    return (text.replace("&", "&amp;").replace(LT, "&lt;").replace(GT, "&gt;").replace(QUOTE, "&#34;")
            .replace("'", "&#39;"))


def test_text_from_an_event_and_every_name_a_person_chose_is_shown_as_text(tmp_path, clock):
    organisation = "Q" + QUOTE + " " + LT + "b" + GT + "organisation"
    s, code, application = made(fx.sqlite_url(tmp_path), organisation=organisation)
    try:
        c = client(application)
        admin = "adm" + LT + "s" + GT + QUOTE + "x"
        assert first_run(c, code, name=admin).status_code == 200
        refused = sign_in(c, organisation, admin, "not the password")
        assert escaped(organisation) not in refused.text and organisation not in refused.text   # ADR-0008
        assert sign_in(c, organisation, admin).status_code == 303
        tenant = s.tenant_named(organisation)
        command = "ran " + LT + "em" + GT + "loud" + LT + "/em" + GT
        path = "/tmp/" + LT + "b" + GT + "bold" + QUOTE
        endpoint = "ep" + LT + "i" + GT + QUOTE + "x.example"
        blind = "bl" + LT + "u" + GT + QUOTE + "x"
        fill(s, tenant, tmp_path, "alpha", clock(), summary=command, path=path, endpoint=endpoint, blind=[blind])
        s.take(tenant, endpoint, LT + "i" + GT + "no event" + LT + "/i" + GT, clock())
        pages = [c.get(p).text for p in ("/fleet", "/findings", "/record", "/accounts",
                                         "/endpoint?name=" + web.urllib.parse.quote(endpoint))]
        whole = "\n".join(pages)
        for raw in (organisation, admin, command, path, endpoint, blind):
            assert raw not in whole, raw
        assert escaped(organisation) in pages[0] and escaped(admin) in pages[3]
        assert escaped(endpoint) in pages[0] and web.urllib.parse.urlencode({"name": endpoint}) in pages[0]
        assert escaped(command) in pages[1] and escaped(path) in pages[4] and escaped(blind) in pages[4]
        assert "&lt;i&gt;no event&lt;/i&gt;" in pages[4] and words.break_why(store.NOT_AN_EVENT) in pages[4]
    finally:
        s.close()


def test_the_referrer_policy_lets_a_browser_say_its_origin_on_the_consoles_own_forms():
    # Measured in a browser (2026-11-28): under "no-referrer" it sends "Origin: null" with a form of the same
    # site, the console refuses a null origin, and so nobody could sign in. The policy stays same-origin.
    assert dict(web.HEADERS)["referrer-policy"] == "same-origin"


# --- E6, decision 8: one stylesheet of our own, no script, light and dark, states in words -----------------------

def templates():
    for name in sorted(os.listdir(TEMPLATES)):
        with open(os.path.join(TEMPLATES, name), encoding="ascii") as handle:
            yield name, handle.read()


def test_one_stylesheet_of_our_own_light_and_dark_and_no_script_or_anything_from_elsewhere(alpha):
    got = alpha["client"].get(STYLESHEET_PATH)
    with open(STYLESHEET, "rb") as handle:
        assert got.content == handle.read()
    assert got.headers["content-type"].startswith("text/css")
    css = got.text
    assert "@media (prefers-color-scheme: dark)" in css and "@import" not in css and "url(" not in css
    assert "//" not in css.replace("/*", "").replace("*/", "") and "@font-face" not in css
    for state in words.STATES:
        assert ".state-%s" % words.DRAWN_AS.get(state, state) in css, state
    for state in words.DRAWN_AS:   # ADR-0029 AR-2: drawn as another only where the sheet has no class of it
        assert state in words.STATES and ".state-%s" % state not in css, state
    for name, text in templates():
        lower = text.lower()
        assert "<script" not in lower and " on" + "click" not in lower and "javascript:" not in lower, name
        assert "http:" not in lower and "https:" not in lower and 'src="' not in lower, name
        for href in re.findall(r'href="([^"]*)"', text):
            assert href.startswith(("/", "{{")) and not href.startswith("//"), (name, href)
    links = [h for _n, t in templates() for h in re.findall(r'<link [^>]*>', t)]
    assert links and set(links) == {'<link rel="stylesheet" href="/static/console.css">'}


def test_every_state_is_a_word_beside_its_colour():
    for name, text in templates():
        for match in re.finditer(r'(<span title="[^"]*(?:"[a-z]+"[^"]*)?">)?<span class="state state-([^"]+)"'
                                 r'( title="[^>]*")?>([^<]*)<', text):   # an old word and all: none passed by
            around, _state, title, word = match.groups()
            if "w.STATES" not in word:   # ADR-0029 L-2: its plain word, and the exact one as its title
                assert "w.STATES[" in (title or around or "") or "w.STATES.never" in (title or ""), (
                    name, match.group(0))
                assert re.search(r"plain|w\.PLAIN", word), (name, match.group(0))
        assert text.count('class="state state-') == len(re.findall(
            r'<span class="state state-[^"]+"(?: title="[^>]*")?>[^<]+<', text)), name
    assert set(words.STATES.values()) == {"ACTIVE", "SILENT", "NEVER HEARD", "BREAK", "WHOLE", "ALARM",
                                          "HELD", "BEHIND", "REFUSED", "TAKING NONE",   # ADR-0012 decision 6
                                          "GROUP NOT KEPT",                             # and A-6
                                          "RULES NOT THE POLICY'S",   # ADR-0029 AR-2
                                          "WATCHED", "NOT PROTECTED", "NOT WATCHED THERE",   # ADR-0014 E-4 (P4.4)
                                          "NOT SAID",
                                          "CLOCK JUMPED", "SERVER ABSENT",   # ADR-0016 decision 2 (P5.1)
                                          "OPEN", "CLOSED"}   # ADR-0017 decision 1 (P5.2): a case's state


def test_every_word_of_a_page_is_of_words_py():
    for name, text in templates():
        bare = re.sub(r"\{#.*?#\}|\{%.*?%\}|\{\{.*?\}\}", " ", text, flags=re.S)
        bare = re.sub(r"<[^>]*>", " ", bare)
        assert not re.search(r"[A-Za-z]", bare), (name, re.findall(r"\S*[A-Za-z]\S*", bare)[:5])
    with open(os.path.join(SERVER, "words.py"), encoding="ascii") as handle:
        tree = ast.parse(handle.read())
    assert not [n for n in ast.walk(tree) if isinstance(n, (ast.Import, ast.ImportFrom))]


# --- the seed, for a look at the pages by hand -------------------------------------------------------------------

def test_the_seed_fills_a_store_init_made_and_a_person_can_sign_in_to_it(tmp_path, capsys, clock):
    at = fx.sqlite_url(tmp_path)
    assert cli.main(["server", "init", "--db", at, "--organisation", "Example organisation"]) == 0
    code = capsys.readouterr().out.splitlines()[-1]
    assert seed_console.main(["--db", at, "--code=" + code]) == 0
    said = capsys.readouterr().out.splitlines()
    assert len(said) == 5 and said[1].startswith("sign in as 'admin-one@example-organisation' (administrator)")
    password = re.search(r"password '([^']+)'", said[1]).group(1)
    with store.open(at) as s:
        c = client(web.app(s))
        assert sign_in(c, "Example organisation", "admin-one", password).status_code == 303
        fleet = c.get("/fleet").text
        assert escaped(words.fleet_silent(1, 3)) in fleet and escaped(words.fleet_broken(1, 3)) in fleet and fleet.count("<tr") == 4
        assert "an agent wrote under a protected path" in c.get("/findings").text
