"""ADR-0003 and its Amendment A: the console, a web system. The app runs in process under starlette's test
client; no test opens a port (E7). The tenancy walk runs on SQLite and on each database RAQIB2_TEST_DATABASES
names; none skips."""

import ast
import logging
import os
import re
import tomllib

import pytest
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
PAGES = ("/fleet", "/findings", "/record", "/accounts", "/endpoint?name=alpha-endpoint.example")
FORM = re.compile(r'name="form" value="([^"]+)"')
LT, GT = chr(60), chr(62)
START = "2026-11-28T10:00:00.000Z"
STYLESHEET_PATH = web.STYLESHEET_PATH
NOTICE = re.compile(r'<p class="notice[^"]*"[^>]*>(.*?)</p>', re.S)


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


def client(application, https=False):
    return TestClient(application, base_url=HTTPS if https else HTTP, follow_redirects=False)


def form_of(page):
    return FORM.search(page.text).group(1)


def first_run(c, code, name="alpha-admin", password=PASSWORD, again=None):
    page = c.get("/first-run")
    return c.post("/first-run", data={"form": form_of(page), "code": code, "name": name, "password": password,
                                      "again": password if again is None else again})


def sign_in(c, organisation, name, password=PASSWORD):
    page = c.get("/sign-in")
    return c.post("/sign-in", data={"form": form_of(page), "organisation": organisation, "name": name,
                                    "password": password})


def add_account(s, tenant, name, role, who="provider"):
    salt = "0f" * web.SALT_BYTES
    s.account_add(tenant, name, role, web.KDF, salt, web.password_digest(PASSWORD, salt), web.now(),
                  (who, words.record_account_added(name, role)))


def made(url_, organisation="Alpha organisation"):
    s = store.make(url_)
    code = web.init(s, organisation)
    return s, code, web.app(s)


@pytest.fixture
def alpha(tmp_path, clock):
    """A console whose first run is taken: Alpha organisation, its administrator signed in."""
    s, code, application = made(fx.sqlite_url(tmp_path))
    c = client(application)
    assert first_run(c, code).status_code == 303
    assert sign_in(c, "Alpha organisation", "alpha-admin").status_code == 303
    yield {"store": s, "client": c, "app": application, "tenant": s.tenant_named("Alpha organisation"),
           "code": code, "clock": clock, "tmp": tmp_path}
    s.close()


def fill(s, tenant, tmp_path, word, at, beat=60.0, summary=None, path=None):
    """An endpoint of the tenant with a run the engine wrote: a start, a finding, a hole, a start that never
    arrives, and a start after it - a break."""
    endpoint = "%s-endpoint.example" % word
    s.endpoint_heard(tenant, endpoint, fx.ENGINE_VERSION, "%s-policy" % word, ["%s blind spot" % word], at,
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


# --- E1, decisions 1 and 2: the app, served by `raqib2 server run` -----------------------------------------------

def test_init_makes_the_store_and_the_organisation_and_prints_the_code_once_kept_as_its_digest(tmp_path, capsys):
    at = fx.sqlite_url(tmp_path)
    assert cli.main(["server", "init", "--db", at, "--organisation", "Alpha organisation"]) == 0
    out = capsys.readouterr().out.splitlines()
    code = out[-1]
    assert len(out) == 2 and web.TOKEN.match(code)
    with open(str(tmp_path / "store.db"), "rb") as handle:
        held = handle.read()
    assert code.encode("ascii") not in held and web.digest_of(code).encode("ascii") in held
    with store.open(at) as s:
        assert s.first_run_open() and s.tenant_named("Alpha organisation") is not None
        assert s.accounts(s.tenant_named("Alpha organisation")) == []
    assert cli.main(["server", "init", "--db", at, "--organisation", "Other organisation"]) == 2
    assert "not empty" in capsys.readouterr().err


def test_run_listens_on_loopback_alone_without_a_certificate_and_refuses_any_other_address(tmp_path, capsys,
                                                                                         monkeypatch):
    served = []
    monkeypatch.setattr(web, "serve", lambda application, host, port, cert, key: served.append(
        (type(application).__name__, host, port, cert, key)))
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
                        "no file at")]:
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
    assert capsys.readouterr().out.splitlines()[-1] == (
        "raqib2 server run: https://192.0.2.10:443/ with the certificate given")
    assert served == [("Guard", "127.0.0.1", 8443, None, None), ("Guard", "::1", 9443, None, None),
                      ("Guard", "192.0.2.10", 443, str(cert), str(key))]


def test_each_dependency_of_the_console_is_named_at_the_version_installed_and_its_pages_are_package_data():
    with open(os.path.join(ROOT, "pyproject.toml"), "rb") as handle:
        project = tomllib.load(handle)
    server = project["project"]["optional-dependencies"]["server"]
    for name in ("starlette==1.10.0", "Jinja2==3.1.6", "uvicorn==0.54.0", "python-multipart==0.0.34"):
        assert name in server
    assert "httpx==0.29.0" in project["project"]["optional-dependencies"]["test"]
    assert project["tool"]["setuptools"]["package-data"]["raqib2.server"] == ["templates/*.html", "static/*.css"]
    assert web.TEMPLATES == TEMPLATES and web.STYLESHEET == STYLESHEET


# --- E2, decisions 3 and 4, A-2 and A-3 --------------------------------------------------------------------------

def test_while_the_first_run_is_open_every_page_leads_to_it_and_it_works_once(tmp_path, clock):
    s, code, application = made(fx.sqlite_url(tmp_path))
    c = client(application)
    for path in PAGES + ("/", "/sign-in"):
        got = c.get(path)
        assert got.status_code == 303 and got.headers["location"] == "/first-run", path
    page = c.get("/first-run")
    assert page.status_code == 200 and words.FIRST_RUN_SAYS[:20] in page.text
    assert c.post("/first-run", data={"code": code, "name": "alpha-admin", "password": PASSWORD,
                                      "again": PASSWORD}).status_code == 403
    assert first_run(c, code, password="short", again="short").status_code == 400
    assert first_run(c, code, again=PASSWORD + " not").status_code == 400
    refused = first_run(c, "not the code")
    assert refused.status_code == 403 and words.FIRST_RUN_REFUSED in refused.text
    assert s.first_run_open() and s.accounts(s.tenant_named("Alpha organisation")) == []
    done = first_run(c, code)
    assert done.status_code == 303
    assert done.headers["location"] == "/sign-in?organisation=Alpha+organisation&done=first-run"
    assert words.FIRST_RUN_DONE in c.get(done.headers["location"]).text
    assert c.get("/first-run").status_code == 404
    assert c.post("/first-run", data={"code": code}).status_code == 404
    assert not s.first_run_open()
    other = client(web.app(s))
    assert other.get("/first-run").status_code == 404 and other.get("/fleet").headers["location"] == "/sign-in"
    with pytest.raises(store.StoreError):
        s.first_run_take(web.digest_of(code), "late-admin", web.KDF, "0f" * 16, "0f" * 32, clock(), ("x", "y"))
    tenant = s.tenant_named("Alpha organisation")
    assert [r["what"] for r in s.record(tenant)] == [words.RECORD_FIRST_RUN]
    assert [(a["name"], a["role"]) for a in s.accounts(tenant)] == [("alpha-admin", "administrator")]
    held = s.account(tenant, "alpha-admin")
    assert held["kdf"] == web.KDF == "scrypt:16384:8:1:32" and PASSWORD not in repr(held)
    assert held["digest"] == web.password_digest(PASSWORD, held["salt"])
    assert sign_in(other, "Alpha organisation", "admin", "admin").status_code == 403   # no default account


def test_with_no_session_every_page_leads_to_sign_in(alpha):
    c = client(alpha["app"])
    for path in PAGES + ("/",):
        got = c.get(path)
        assert got.status_code == 303, path
        assert got.headers["location"] in ("/sign-in", "/fleet"), path
    assert c.get("/fleet").headers["location"] == "/sign-in"
    assert c.post("/accounts", data={}).headers["location"] == "/sign-in"
    assert c.post("/sign-out", data={}).headers["location"] == "/sign-in"
    page = c.get("/sign-in")
    assert page.status_code == 200 and words.SECOND_FACTOR_NOT_BUILT in page.text
    for field in ('name="organisation"', 'name="name"', 'name="password"'):
        assert field in page.text


def test_every_failure_of_a_sign_in_has_one_answer_and_the_same_slowing(alpha):
    c = client(alpha["app"])
    answers = [sign_in(c, "Alpha organisation", "alpha-admin", "not the password"),
               sign_in(c, "Alpha organisation", "nobody-here", PASSWORD),
               sign_in(c, "No such organisation", "alpha-admin", PASSWORD)]
    assert {a.status_code for a in answers} == {403}
    assert {NOTICE.search(a.text).group(1) for a in answers} == {words.SIGN_IN_REFUSED}


@pytest.mark.parametrize("organisation, name", [("Alpha organisation", "alpha-admin"),
                                                ("Alpha organisation", "nobody-here"),
                                                ("No such organisation", "alpha-admin")])
def test_a_name_is_slowed_after_failures_known_or_not(alpha, organisation, name, monkeypatch):
    monkeypatch.setattr(alpha["app"].console.counted, "wait", lambda key, t: 0 if key[0] == "source" else (
        web.Counted.wait(alpha["app"].console.counted, key, t)))
    c = client(alpha["app"])
    for _ in range(web.FREE_FAILURES):
        assert sign_in(c, organisation, name, "not the password").status_code == 403
    slowed = sign_in(c, organisation, name, PASSWORD)
    assert slowed.status_code == 429 and words.sign_in_wait(web.WAIT_FIRST) in slowed.text
    alpha["clock"].t += web.WAIT_FIRST + 1
    assert sign_in(c, organisation, name, "not the password").status_code == 403
    assert sign_in(c, organisation, name, PASSWORD).status_code == 429
    assert words.sign_in_wait(web.WAIT_FIRST * 2) in sign_in(c, organisation, name, PASSWORD).text
    alpha["clock"].t += web.FORGET + 1
    want = 303 if name == "alpha-admin" and organisation == "Alpha organisation" else 403
    assert sign_in(c, organisation, name, PASSWORD).status_code == want


def test_a_source_is_slowed_after_failures_of_any_organisation_and_a_signed_in_account_s_count_is_forgotten(alpha):
    c, s, tenant = client(alpha["app"]), alpha["store"], alpha["tenant"]
    assert sign_in(c, "Alpha organisation", "alpha-admin", "not the password").status_code == 403
    assert s.failures(tenant, "alpha-admin")["failed"] == 1
    assert sign_in(c, "Alpha organisation", "alpha-admin").status_code == 303
    assert s.failures(tenant, "alpha-admin") is None
    for i in range(web.FREE_FAILURES - 1):
        assert sign_in(c, "Organisation %d" % i, "someone", PASSWORD).status_code == 403
    assert sign_in(c, "Alpha organisation", "alpha-admin").status_code == 429   # the source, not the account
    alpha["clock"].t += web.WAIT_FIRST
    assert sign_in(c, "Alpha organisation", "alpha-admin").status_code == 303


def test_a_session_is_a_row_named_by_a_cookie_sent_only_here_and_hidden_from_scripts(alpha):
    s, tenant = alpha["store"], alpha["tenant"]
    c = client(alpha["app"], https=True)
    got = sign_in(c, "Alpha organisation", "alpha-admin")
    cookie = [v for k, v in got.headers.multi_items() if k == "set-cookie" and "raqib2_session" in v][0]
    assert cookie.startswith("__Host-raqib2_session=" + tenant + ".")
    flags = [part.strip().lower() for part in cookie.split(";")[1:]]
    assert set(flags) == {"httponly", "path=/", "samesite=strict", "secure"}
    secret = cookie.split(";")[0].split(".", 1)[1]
    assert s.session(tenant, web.digest_of(secret))["account"] == "alpha-admin"
    assert c.get("/fleet").status_code == 200
    over_http = sign_in(client(alpha["app"]), "Alpha organisation", "alpha-admin")
    cookie = [v for k, v in over_http.headers.multi_items() if k == "set-cookie" and "raqib2_session" in v][0]
    assert cookie.startswith("raqib2_session=" + tenant + ".")
    assert {p.strip().lower() for p in cookie.split(";")[1:]} == {"httponly", "path=/", "samesite=strict"}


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


def test_a_changing_request_is_refused_without_its_value_or_from_another_site(alpha):
    c, s, tenant = alpha["client"], alpha["store"], alpha["tenant"]
    value = form_of(c.get("/accounts"))
    data = {"name": "alpha-analyst", "role": "analyst", "password": PASSWORD, "again": PASSWORD}
    assert c.post("/accounts", data=data).status_code == 403
    assert c.post("/accounts", data=dict(data, form="not the value" * 4)).status_code == 403
    assert c.post("/accounts", data=dict(data, form=value),
                  headers={"origin": "https://elsewhere.example"}).status_code == 403
    assert c.post("/accounts", data=dict(data, form=value),
                  headers={"sec-fetch-site": "cross-site"}).status_code == 403
    assert s.account(tenant, "alpha-analyst") is None
    done = c.post("/accounts", data=dict(data, form=value),
                  headers={"origin": HTTP, "sec-fetch-site": "same-origin"})
    assert done.status_code == 303 and done.headers["location"] == "/accounts?done=added"
    assert s.account(tenant, "alpha-analyst")["role"] == "analyst"
    assert words.record_account_added("alpha-analyst", "analyst") in [r["what"] for r in s.record(tenant)]
    assert words.ACCOUNT_ADDED in c.get("/accounts?done=added").text
    held = c.post("/accounts", data=dict(data, form=value))
    assert held.status_code == 400 and words.ACCOUNT_HELD in held.text
    wrong = c.post("/accounts", data=dict(data, form=value, name="x2", role="owner"))
    assert wrong.status_code == 400 and words.ROLE_WRONG in wrong.text
    fresh = client(alpha["app"])
    page = fresh.get("/sign-in")
    assert fresh.post("/sign-in", data={"organisation": "Alpha organisation", "name": "alpha-admin",
                                        "password": PASSWORD}).status_code == 403
    assert fresh.post("/sign-in", data={"form": form_of(page), "organisation": "Alpha organisation",
                                        "name": "alpha-admin", "password": PASSWORD},
                      headers={"origin": "https://elsewhere.example"}).status_code == 403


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
                                        "password": PASSWORD, "again": PASSWORD})
    assert refused.status_code == 403 and alpha["store"].account(alpha["tenant"], "made-by-" + role) is None


# --- E3, decision 5 and A-5: the pages ---------------------------------------------------------------------------

def test_every_page_says_which_organisation_it_shows_and_who_is_signed_in(alpha):
    fill(alpha["store"], alpha["tenant"], alpha["tmp"], "alpha", alpha["clock"]())
    for path in PAGES:
        page = alpha["client"].get(path)
        assert page.status_code == 200, path
        top = page.text.split('<header class="top">', 1)[1].split("</header>", 1)[0]
        assert "Alpha organisation" in top and "alpha-admin" in top and words.ROLES["administrator"] in top, path


def test_the_fleet_shows_silence_as_an_alarm_in_words_and_since_when(alpha):
    s, tenant, clock = alpha["store"], alpha["tenant"], alpha["clock"]
    empty = alpha["client"].get("/fleet").text
    assert words.FLEET_EMPTY in empty and words.STATES["never"] in empty and 'class="notice alarm"' in empty
    heard = clock()
    s.endpoint_heard(tenant, "quiet.example", fx.ENGINE_VERSION, "p-1", [], heard, beat=20)
    s.endpoint_heard(tenant, "steady.example", fx.ENGINE_VERSION, "p-1", ["a", "b"], heard)
    clock.t += 3 * 20
    page = alpha["client"].get("/fleet").text
    assert words.fleet_heard(2) in page and words.STATES["silent"] not in page.split("<table", 1)[1]
    clock.t += 1
    page = alpha["client"].get("/fleet").text
    assert words.fleet_silent(1, 2) in page and 'class="notice alarm"' in page
    row = page.split("quiet.example</a>", 1)[0].rsplit("<tr", 1)[1]
    assert words.STATES["silent"] in row and "state-silent" in row and "row-silent" in row
    after = page.split("quiet.example</a>", 1)[1].split("</tr>", 1)[0]
    assert words.silent_since(heard) in after and words.ago(61) in after and words.beat(20) in after
    assert words.STATES["active"] in page.split("steady.example</a>", 1)[0].rsplit("<tr", 1)[1]
    assert page.index("quiet.example") < page.index("steady.example")
    assert web.state_of(None, 60, clock.t) == "never" and web.SILENT_BEATS == 3 and store.BEAT == 60


def test_one_endpoint_says_what_it_said_what_it_cannot_see_and_its_events_newest_first_with_a_break(alpha,
                                                                                                     monkeypatch):
    s, tenant, clock = alpha["store"], alpha["tenant"], alpha["clock"]
    endpoint = fill(s, tenant, alpha["tmp"], "alpha", clock())
    page = alpha["client"].get("/endpoint?name=" + endpoint)
    assert page.status_code == 200
    for said in (endpoint, fx.ENGINE_VERSION, "alpha-policy", "alpha blind spot", words.STATES["active"],
                 words.CANNOT_SEE, words.SAID, words.breaks_shown(1)):
        assert said in page.text, said
    rows = page.text.split("<tbody>", 1)[1].split("<tr")[1:]
    assert len(rows) == 4
    seqs = [int(re.search(r'class="num">([0-9]+)<', r).group(1)) for r in rows]
    assert seqs == sorted(seqs, reverse=True)
    assert all(clock() in r for r in rows)
    broken = [r for r in rows if words.STATES["break"] in r]
    assert len(broken) == 1 and words.break_why("names") in broken[0] and "row-break" in broken[0]
    assert words.STATES["alarm"] in page.text   # the hole and the finding carry alarm
    assert alpha["client"].get("/endpoint?name=none.example").status_code == 404
    assert alpha["client"].get("/endpoint").status_code == 404
    monkeypatch.setattr(web, "PAGE", 3)
    first = alpha["client"].get("/endpoint?name=" + endpoint).text
    older = re.search(r'href="(/endpoint\?name=[^"]+&amp;before=[0-9]+)"', first).group(1).replace("&amp;", "&")
    rest = alpha["client"].get(older).text
    assert len(rest.split("<tbody>", 1)[1].split("<tr")[1:]) == 1 and words.NEWER in rest


def test_findings_are_the_engine_s_newest_first_and_each_leads_to_its_endpoint(alpha, monkeypatch):
    s, tenant, clock = alpha["store"], alpha["tenant"], alpha["clock"]
    assert words.FINDINGS_NONE in alpha["client"].get("/findings").text
    first = fill(s, tenant, alpha["tmp"], "alpha", clock())
    clock.t += 5
    second = fill(s, tenant, alpha["tmp"], "other", clock())
    page = alpha["client"].get("/findings").text
    assert web.FINDING_KINDS == ("finding", "source-finding")
    assert page.index("other finding summary") < page.index("alpha finding summary")
    assert 'href="/endpoint?name=%s"' % first in page and 'href="/endpoint?name=%s"' % second in page
    assert "hole detail" not in page and "OTHER-RULE" in page
    monkeypatch.setattr(web, "PAGE", 1)
    one = alpha["client"].get("/findings").text
    assert "other finding summary" in one and "alpha finding summary" not in one
    older = re.search(r'href="(/findings\?before=[0-9]+)"', one).group(1)
    assert "alpha finding summary" in alpha["client"].get(older).text


def test_the_record_says_whether_its_chain_is_whole_and_shows_a_break_as_a_break(alpha, monkeypatch):
    page = alpha["client"].get("/record").text
    assert words.record_whole(1, 2) in page and words.STATES["whole"] in page
    assert words.RECORD_FIRST_RUN in page and words.RECORD_SIGNED_IN in page
    assert page.index(words.RECORD_SIGNED_IN) < page.index(words.RECORD_FIRST_RUN)   # newest first
    monkeypatch.setattr(store.Store, "record_check", lambda self, tenant, after=0, limit=None: [
        "entry 2: its prev is not the digest of the entry before it"])
    broken = alpha["client"].get("/record").text
    assert words.STATES["break"] in broken and words.RECORD_BROKEN in broken and "entry 2: its prev" in broken


def test_the_pages_read_with_a_bound(alpha, monkeypatch):
    asked = []
    for name in ("events", "record", "endpoints", "accounts"):
        method = getattr(store.Store, name)
        monkeypatch.setattr(store.Store, name, lambda self, *a, _m=method, _n=name, **k: asked.append(
            (_n, k.get("limit"), k.get("newest"))) or _m(self, *a, **k))
    fill(alpha["store"], alpha["tenant"], alpha["tmp"], "alpha", alpha["clock"]())
    for path in PAGES:
        alpha["client"].get(path)
    assert asked and all(0 < limit <= web.PAGE + 1 for _n, limit, _new in asked)   # the check reads what is shown
    assert all(newest for n, limit, newest in asked if n in ("events", "record") and limit == web.PAGE + 1)


# --- E4, decision 6: tenancy in the web layer --------------------------------------------------------------------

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
        value = form_of(c.get("/accounts"))
        c.post("/accounts", data={"form": value, "name": "alpha-auditor", "role": "auditor", "password": PASSWORD,
                                  "again": PASSWORD})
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



def calls_of_the_store(tree):
    """(the function a call is in, the method, the first argument's text) for every self.store.<method>(...)."""
    found = []
    for function in ast.walk(tree):
        if not isinstance(function, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        for node in ast.walk(function):
            if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                    and isinstance(node.func.value, ast.Attribute) and node.func.value.attr == "store"):
                first = ast.unparse(node.args[0]) if node.args else None
                found.append((function.name, node.func.attr, first))
    return found


def test_one_function_binds_a_request_to_its_tenant_and_every_page_passes_that_tenant():
    with open(WEB_PY, encoding="ascii") as handle:
        tree = ast.parse(handle.read())
    calls = calls_of_the_store(tree)
    assert calls
    methods = {name for name, value in vars(store.Store).items() if callable(value) and not name.startswith("_")}
    allowed_installation = {"tenant_named", "first_run_open", "first_run_take"}
    for function, method, first in calls:
        assert method in methods, method
        assert method not in {"provider_tenants", "count", "rows", "put_rows", "tenant_add"}, (function, method)
        if method in store.INSTALLATION:
            assert method in allowed_installation, (function, method)
        elif function == "bind":
            assert first == "tenant", (function, method)
        elif function == "sign_in":
            assert first == "tenant" and method in {"failures", "account", "failure_add", "failures_clear",
                                                    "session_add", "record_add"}, (function, method)
        else:
            assert first == "seat.tenant", (function, method, first)
    assert {f for f, m, _a in calls if m == "tenant_named"} == {"sign_in"}
    text = open(WEB_PY, encoding="ascii").read()
    assert "provider_tenants(" not in text and "open_source" not in text and "open_empty" not in text


def test_one_clock_function_and_no_other_reading_of_a_clock():
    with open(WEB_PY, encoding="ascii") as handle:
        tree = ast.parse(handle.read())
    reads = []
    for function in [n for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]:
        for node in ast.walk(function):
            if isinstance(node, ast.Attribute) and node.attr in ("now", "utcnow", "time", "monotonic", "today"):
                if not (isinstance(node.value, ast.Name) and node.value.id in ("self",)):
                    reads.append((function.name, node.attr))
    assert reads == [("now", "now")]
    assert not any(isinstance(n, ast.Import) and any(a.name == "time" for a in n.names) for n in ast.walk(tree))


# --- E5, decision 7: headers, the error page, logs; text as text --------------------------------------------------

def test_every_answer_carries_the_headers_and_an_error_says_a_number_and_no_detail(alpha, monkeypatch, caplog):
    caplog.set_level(logging.INFO, logger="raqib2.server.web")
    c = alpha["client"]
    detail = "a detail of the fault " + "alpha-admin"

    async def failing(self, request, seat):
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


def test_text_from_an_event_is_shown_as_text(alpha):
    s, tenant, clock = alpha["store"], alpha["tenant"], alpha["clock"]
    command = "ran " + LT + "em" + GT + "loud" + LT + "/em" + GT
    path = "/tmp/" + LT + "b" + GT + "bold" + LT + "/b" + GT
    endpoint = fill(s, tenant, alpha["tmp"], "alpha", clock(), summary=command, path=path)
    for page in (alpha["client"].get("/findings").text, alpha["client"].get("/endpoint?name=" + endpoint).text):
        assert command not in page and path not in page
        assert "ran &lt;em&gt;loud&lt;/em&gt;" in page and "/tmp/&lt;b&gt;bold&lt;/b&gt;" in page
    s.take(tenant, endpoint, LT + "i" + GT + "no event" + LT + "/i" + GT, clock())
    page = alpha["client"].get("/endpoint?name=" + endpoint).text
    assert "&lt;i&gt;no event&lt;/i&gt;" in page and words.break_why(store.NOT_AN_EVENT) in page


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
        assert ".state-%s" % state in css, state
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
        for match in re.finditer(r'class="state state-([^"]+)">([^<]*)<', text):
            assert "w.STATES" in match.group(2), (name, match.group(0))
    assert set(words.STATES.values()) == {"ACTIVE", "SILENT", "NEVER HEARD", "BREAK", "WHOLE", "ALARM"}


def test_every_word_of_a_page_is_of_words_py():
    for name, text in templates():
        bare = re.sub(r"\{#.*?#\}|\{%.*?%\}|\{\{.*?\}\}", " ", text, flags=re.S)
        bare = re.sub(r"<[^>]*>", " ", bare)
        assert not re.search(r"[A-Za-z]", bare), (name, re.findall(r"\S*[A-Za-z]\S*", bare)[:5])
    with open(os.path.join(SERVER, "words.py"), encoding="ascii") as handle:
        tree = ast.parse(handle.read())
    assert not [n for n in ast.walk(tree) if isinstance(n, (ast.Import, ast.ImportFrom))]


# --- the seed, for a look at the pages by hand -------------------------------------------------------------------

def test_the_seed_fills_a_store_init_made_and_its_pages_show_it(tmp_path, capsys, clock):
    at = fx.sqlite_url(tmp_path)
    assert cli.main(["server", "init", "--db", at, "--organisation", "Example organisation"]) == 0
    code = capsys.readouterr().out.splitlines()[-1]
    assert seed_console.main(["--db", at, "--code", code]) == 0
    said = capsys.readouterr().out.splitlines()
    assert len(said) == 5 and said[1].startswith("sign in: organisation 'Example organisation', name 'admin-one'")
    password = re.search(r"password '([^']+)'", said[1]).group(1)
    with store.open(at) as s:
        c = client(web.app(s))
        assert sign_in(c, "Example organisation", "admin-one", password).status_code == 303
        fleet = c.get("/fleet").text
        assert words.STATES["silent"] in fleet and fleet.count("<tr") == 4
        assert "an agent wrote under a protected path" in c.get("/findings").text


def test_the_referrer_policy_lets_a_browser_say_its_origin_on_the_consoles_own_forms():
    # Measured in a browser (2026-11-28): under "no-referrer" it sends "Origin: null" with a form of the same
    # site, the console refuses a null origin, and so nobody could sign in. The policy stays same-origin.
    assert dict(web.HEADERS)["referrer-policy"] == "same-origin"
