"""ADR-0029 Amendment I (P15.3): the first run's page, which says where its code is and how another is made
(I-1), and Add machines, three steps on one page with the token by hand closed beneath them (I-2, I-3). The
product's own command is run as the page gives it; the install's own words are read from the install. On
SQLite, and on each database that RAQIB2_TEST_DATABASES names where a store is read by more than one tenant.
How the pages look is judged by no test: none reads a picture."""

import html
import io
import logging
import os
import re
import types

import pytest
from starlette.testclient import TestClient

import server_fixtures as fx
from raqib2 import cli
from raqib2.server import machine, store, web, words
from test_console_frame import about, between, body, css
from test_identity import (CONSOLE, OFFERED, ask_machine, console_of, enrol, made_certificate,  # noqa: F401
                           reachable)
from test_overview import said, steps
from test_server_provider import provider_installation
from test_server_web import (PASSWORD, ROOT, add_account, alpha, client, clock, escaped,  # noqa: F401
                             fast_digests, first_run, form_of, made, sign_in)
from test_windows_console import ask, made_on_page, windows  # noqa: F401

BUSY = store.Busy(store.BUSY_SAID)


@pytest.fixture(params=fx.PARAMS, ids=fx.IDS)
def url(request, tmp_path):
    yield from fx.database(request.param, tmp_path)


def installer(name="install-server.sh"):
    with open(os.path.join(ROOT, "packaging", "linux", name), encoding="utf-8") as handle:
        return handle.read()


def in_order(text, *parts):
    """Each part stands in the text, once, and after the one before it."""
    assert [text.count(p) for p in parts] == [1] * len(parts), [p for p in parts if text.count(p) != 1]
    at = [text.index(p) for p in parts]
    assert at == sorted(at), parts


# --- I-1: the first run ---

def test_the_first_run_says_before_its_fields_where_the_code_is_and_the_command_that_makes_another(alpha):
    page = client(alpha["app"]).get("/first-run").text
    before, after = page.split('<form method="post" action="/first-run"')
    in_order(before, *[escaped(one) for one in (
        words.FIRST_RUN_SAYS, words.FIRST_RUN_WHERE, words.FIRST_RUN_PRINTED, words.FIRST_RUN_LINE,
        words.FIRST_RUN_ONCE, words.FIRST_RUN_LOST, words.FIRST_RUN_ANOTHER, words.FIRST_RUN_COMMAND,
        words.FIRST_RUN_COMMAND_SAYS, words.FIRST_RUN_COMMAND_ELSE)])
    assert "<details" not in page and "<script" not in page and " style=" not in page   # in sight, all of it
    assert re.findall(r'<pre class="mono script">([^<]*)</pre>', page) == [escaped(words.FIRST_RUN_COMMAND)]
    fields = re.findall(r'<label>([^<]+)(?:<span class="hint">([^<]*)</span>)?<input [^>]*name="([a-z]+)"',
                        after)
    assert [(label, name) for label, _hint, name in fields] == [
        (words.CODE, "code"), (words.ACCOUNT_NAME, "name"), (words.PASSWORD, "password"),
        (words.AGAIN, "again")]
    assert words.NAME_WRONG in fields[1][1] and words.NAME_AT in fields[1][1]
    assert fields[2][1] == words.password_short(web.PASSWORD_LEAST)   # before the field it is typed in


def test_what_a_password_and_a_name_must_hold_is_said_in_the_very_words_a_refusal_says(tmp_path, clock):
    s, code, application = made(fx.sqlite_url(tmp_path))
    try:
        for given, wanted in (({"password": "short"}, words.password_short(web.PASSWORD_LEAST)),
                              ({"name": "a@b"}, words.NAME_AT), ({"name": "a\tb"}, words.NAME_WRONG)):
            c = client(application)
            assert c.get("/first-run").text.count(escaped(wanted)) == 1
            got = first_run(c, code, **given)
            clock.t += web.SOURCE_WAIT_MOST
            assert got.status_code == 400 and got.text.count(escaped(wanted)) == 2, given   # and as the refusal
            assert '<p class="notice alarm" role="status">%s</p>' % escaped(wanted) in got.text
        assert s.first_run_open()
    finally:
        s.close()


def test_the_line_before_each_code_the_install_prints_ends_with_the_words_the_page_gives(tmp_path, capsys):
    for n, more in enumerate(([], ["--provider"])):
        assert cli.main(["server", "init", "--db", fx.sqlite_url(tmp_path, "%d.db" % n), "--organisation",
                         "Alpha organisation"] + more) == 0
        printed = capsys.readouterr().out.splitlines()
        codes = [at for at, line in enumerate(printed) if " " not in line]
        assert len(codes) == 1 + n and codes[-1] == len(printed) - 1
        assert all(printed[at - 1].endswith(words.FIRST_RUN_LINE) for at in codes)
    assert installer().count("-m raqib2.cli server init --unless-made") == 2   # it prints what init says


def typed(monkeypatch, url_):
    """The page's command run as it is typed: what its last program is given on its line and its input."""
    given = words.FIRST_RUN_COMMAND.rstrip('"').split("-m raqib2.cli ")[1].split(" ")
    monkeypatch.setattr("sys.stdin", types.SimpleNamespace(buffer=io.BytesIO(url_.encode("ascii") + b"\n")))
    return cli.main(given)


def test_the_command_the_page_gives_makes_another_code_which_the_running_console_takes_and_ends_the_one_before(
        url, clock, monkeypatch, capsys):
    s, code, application = made(url)
    try:
        c = client(application)
        assert c.get("/first-run").status_code == 200   # the console runs already
        assert typed(monkeypatch, url) == 0
        printed = capsys.readouterr().out.splitlines()
        another = printed[-1]   # "on its last line"
        assert another != code and " " not in another and "good for seven days" in printed[-2]
        assert first_run(c, code).status_code == 403   # the one before makes nothing any more
        clock.t += web.SOURCE_WAIT_MOST
        assert first_run(c, another).status_code == 200
        assert typed(monkeypatch, url) == 2   # its account is made already: it says so, and makes none
        assert "holds no account" in capsys.readouterr().err
    finally:
        s.close()


def test_the_command_names_what_the_install_writes_and_is_run_as_the_install_runs_its_own():
    command, install = words.FIRST_RUN_COMMAND, installer()
    assert command.startswith('sudo sh -c "') and command.count("sudo") == 1   # one asks
    assert '"RAQIB2_DB=$db" > "$envfile.new"' in install
    assert "EnvironmentFile=/etc/raqib2/server.env" in install
    assert "sed -n 's/^RAQIB2_DB=//p' " in command and "sed -n 's/^RAQIB2_DB=//p' " in installer("uninstall.sh")
    assert " /etc/raqib2/server.env | runuser -u raqib2 -- /opt/raqib2/server/bin/python -I -m " in command
    assert "User=raqib2\n" in install and "runuser -u raqib2 -- " in install and "--db-file - " in install
    assert "ExecStart=/opt/raqib2/server/bin/python -I -m raqib2.cli server run" in install


def test_with_a_provider_the_command_makes_its_first_operator_s_code_and_the_page_is_the_same(
        url, clock, monkeypatch, capsys):
    assert cli.main(["server", "init", "--db", url, "--organisation", "Alpha organisation", "--provider"]) == 0
    with store.open(url) as s:
        application = web.app(s)
        assert typed(monkeypatch, url) == 0
        got = first_run(client(application), capsys.readouterr().out.splitlines()[-1], name="op-one")
        assert got.status_code == 200 and "op-one@provider" in got.text
        assert words.FIRST_RUN_NEXT not in got.text   # an operator's sign-in leads to the provider's page
        assert typed(monkeypatch, url) == 2   # "where the account it would be for is made already"
        capsys.readouterr()
        shown = client(application).get("/first-run").text   # ADR-0008 A-6: it speaks of no other installation
        assert escaped(words.FIRST_RUN_COMMAND_SAYS) in shown and "provider" not in shown.lower()


def test_after_the_first_run_a_sign_in_lands_on_the_overview_whose_steps_go_on_from_there(tmp_path, clock):
    s, code, application = made(fx.sqlite_url(tmp_path))
    try:
        c = client(application)
        done = first_run(c, code)
        assert "%s %s" % (words.first_run_done("alpha-admin"), words.FIRST_RUN_NEXT) in done.text
        assert "raqib2_session" not in str(done.headers)   # no guard changed: the person signs in
        landed = sign_in(c, "Alpha organisation", "alpha-admin")
        assert landed.headers["location"] == "/overview"
        assert steps(c.get("/overview").text)[0][::2] == ("to-do", ["/enrolment"])
    finally:
        s.close()


# --- I-2: Add machines, three steps on one page ---

def stages(text):
    """The page's three steps, by their numbers and names: each one's own piece of the page."""
    whole = between(text, '<ol class="stages" aria-label="%s">' % words.ADD_MACHINE, "\n</ol>")
    found = re.findall(r'<li class="stage">\s*<h2><span class="nth">(\d)</span> ([^<]*)</h2>(.*?)'
                       r'(?=<li class="stage">|\Z)', whole, re.S)
    assert [(n, name) for n, name, _rest in found] == [
        ("1", words.STAGE_SYSTEM), ("2", words.STAGE_RUN), ("3", words.STAGE_SEE)]
    return [html.unescape(rest) for _n, _name, rest in found]


def parts(text):
    """The parts of step one: {the system's name: (whether it stands open, what is in it)}."""
    return {name: (bool(opened), rest) for opened, name, rest in re.findall(
        r'<details class="opens" name="systems"( open)?>\s*<summary>([^<]*)</summary>(.*?)</details>',
        stages(text)[0], re.S)}


def by_hand(text):
    """Whether the part beneath the steps stands open, and what is in it."""
    ((opened, rest),) = re.findall(r'<details class="opens by-hand"( open)?>\s*<summary>%s</summary>(.*?)'
                                   r'</details>' % words.TOKEN_BY_HAND, text, re.S)
    assert "</ol>" not in text or text.index("</ol>") < text.index("by-hand")
    return bool(opened), html.unescape(rest)


def test_add_machines_is_three_numbered_steps_linux_open_first_and_the_token_by_hand_closed_beneath(windows):
    text = windows["client"].get("/enrolment").text
    assert [(name, opened) for name, (opened, _rest) in parts(text).items()] == [
        ("Linux", True), ("Windows", False)]
    for system, (_opened, rest) in zip(("linux", "windows"), parts(text).values()):
        assert '<input type="hidden" name="system" value="%s">' % system in rest and words.MACHINE_MAKE in rest
        assert re.findall(r'<option value="([^"]+)">', rest) == ["console.example"]
    one, two, three = stages(text)
    assert words.STAGE_SYSTEM_SAYS in one and words.STAGE_RUN_EMPTY in two and words.ENROLLED_NONE in three
    for system in ("linux", "windows"):
        assert words.STAGE_RUN_DOES[system] in two and words.stage_needs(system) in two
    assert words.machine_way(True) in two and machine.colons(machine.certificate_facts(windows["cert"])[
        "fingerprint"]) in two and "<pre" not in two
    opened, rest = by_hand(text)
    assert not opened and words.MAKE_TOKEN in rest and words.TOKENS_NONE in rest
    assert words.TOKEN_BY_HAND_SAYS in rest
    assert "<script" not in text and " style=" not in text
    assert escaped(words.ADD_MACHINE_SAYS) in about(text) and escaped(words.ENROLMENT_INTRO) in about(text)


def test_for_windows_its_part_offers_the_names_alone_and_linux_s_the_numbers_too(tmp_path, clock):
    from test_windows_console import signed_in_console
    s, c = signed_in_console(tmp_path, made_certificate(OFFERED[:1], OFFERED[1:]))   # G-5
    try:
        found = {name: re.findall(r'<option value="([^"]+)">', rest)
                 for name, (_opened, rest) in parts(c.get("/enrolment").text).items()}
        assert found == {"Linux": OFFERED, "Windows": OFFERED[:1]} and len(OFFERED) == 2
    finally:
        s.close()


def test_linux_s_one_command_stands_whole_in_its_box_after_what_it_does_and_needs_and_the_certificate(
        reachable):
    text = ask_machine(reachable["client"]).text
    one, two, three = stages(text)
    assert not [name for name, (opened, _rest) in parts(text).items() if opened]   # no form over the command
    (command,) = re.findall(r'<pre class="mono script">(.*?)</pre>', two, re.S)
    assert command.startswith("sudo python3 -I -c ") and command.count("\n") == 1   # one line, whole
    (token,) = re.findall(r'<code class="mono">([0-9a-f]{32}\.[A-Za-z0-9_-]{32,})</code>', two)
    assert token not in command
    needs = words.stage_needs("linux", "console.example", 8443)
    assert "root there, by sudo" in needs and "reaches this console at console.example, port 8443." in needs
    in_order(two, words.STAGE_RUN_DOES["linux"], needs, words.machine_way(True), words.MACHINE_COMMAND, command,
             words.MACHINE_TOKEN, '<code class="mono">' + token, words.MACHINE_DOWNLOAD_SAYS,
             "The script's SHA-256")
    assert words.ENROLLED_AGAIN_LEAVES in three and not by_hand(text)[0]
    assert "user-select: all" in re.search(r"\.stage pre\.script[^{]*\{([^}]*)\}", css()).group(1)
    assert "font-family: var(--mono)" in re.search(r"code, pre, \.mono \{([^}]*)\}", css()).group(1)


def test_windows_script_stands_in_step_two_after_what_it_needs_with_its_button(windows):
    got = ask(windows["client"])
    _page, script, token = made_on_page(got)
    two = stages(got.text)[1]
    needs = words.stage_needs("windows", "console.example", 8443)
    assert "a command prompt opened as an administrator" in needs
    in_order(two, words.STAGE_RUN_DOES["windows"], needs, words.STAGE_RUN_WINDOWS,
             words.MACHINE_WINDOWS_DOWNLOAD, '<pre class="mono script windows">', words.MACHINE_WINDOWS_TOKEN,
             words.MACHINE_WINDOWS_SAYS, words.MACHINE_WINDOWS_MEASURED)
    assert script.strip() in two and token in script


def test_a_refused_step_leaves_the_system_asked_for_open_and_makes_nothing(windows):
    c = windows["client"]
    got = ask(c, mine="not the password")
    assert got.status_code == 403 and escaped(words.OWN_PASSWORD_WRONG) in got.text
    assert [name for name, (opened, _rest) in parts(got.text).items() if opened] == ["Windows"]
    assert words.STAGE_RUN_EMPTY in stages(got.text)[1] and windows["store"].tokens(windows["tenant"]) == []


@pytest.mark.parametrize("how, why", [("loopback", "LOOPBACK_ALONE"), ("origin", "BEHIND_ORIGIN"),
                                      ("certificate", "CERTIFICATE_NOT_READ")])
def test_a_console_no_other_machine_reaches_says_so_at_step_two_in_its_words_and_offers_no_form(
        reachable, how, why):
    given = {"loopback": {"listen": ("127.0.0.1", 8443)}, "certificate": {"pem": "not a certificate"},
             "origin": {"origin": "https://console.example", "cert": None}}[how]
    c = TestClient(console_of(reachable["store"], reachable["tmp"], **given), base_url=CONSOLE,
                   follow_redirects=False)
    assert sign_in(c, "Alpha organisation", "alpha-admin").status_code == 303
    text = c.get("/enrolment").text
    one, two, _three = stages(text)
    assert getattr(words, why) in two and html.unescape(text).count(getattr(words, why)) == 1
    assert "<form" not in one and one.count(words.STAGE_SYSTEM_NOT_HERE) == 2
    assert words.STAGE_RUN_EMPTY not in two
    assert 'class="notice alarm"' not in two   # no alarm: how the console is set
    assert words.MAKE_TOKEN in by_hand(text)[1]   # a token by hand is made as before


def test_a_system_s_own_reason_stands_beside_that_system_and_the_other_is_offered(reachable):
    text = reachable["client"].get("/enrolment").text   # it holds no Windows bundle
    found = parts(text)
    assert words.NO_WINDOWS_BUNDLE in found["Windows"][1] and "<form" not in found["Windows"][1]
    assert words.MACHINE_MAKE in found["Linux"][1] and words.STAGE_RUN_EMPTY in stages(text)[1]
    c = TestClient(console_of(reachable["store"], reachable["tmp"], bundles=None), base_url=CONSOLE,
                   follow_redirects=False)
    assert sign_in(c, "Alpha organisation", "alpha-admin").status_code == 303
    text = c.get("/enrolment").text   # neither bundle: each its own words, and step two leads back to them
    assert words.NO_BUNDLE in parts(text)["Linux"][1] and words.NO_WINDOWS_BUNDLE in parts(text)["Windows"][1]
    assert words.STAGE_RUN_NOT_HERE in stages(text)[1] and words.STAGE_RUN_EMPTY not in text


# --- I-2, step three: the machine seen here; rules 4 and 11 ---

def lately(text):
    """The endpoints step three names: (their words, the exact time of the enrolment)."""
    return [(said(row), title) for title, row in re.findall(
        r'<li title="([^"]*)">(.*?)</li>', body(text).split('<ul class="lines enrolled">')[-1], re.S)] if (
            '<ul class="lines enrolled">' in body(text)) else []


def test_step_three_names_the_endpoints_enrolled_in_the_last_hour_the_latest_first_and_no_other(alpha):
    s, tenant, at, app = alpha["store"], alpha["tenant"], alpha["clock"], alpha["app"]
    c = alpha["client"]
    empty = stages(c.get("/enrolment").text)[2]
    assert words.ENROLLED_NONE in empty and words.ENROLLED_LOOK in empty and words.ENROLLED_LOOK_LINUX in empty
    assert '<a href="/enrolment">%s</a>' % words.ENROLLED_AGAIN in empty
    assert words.ENROLLED_AGAIN_LEAVES not in empty
    assert '<a href="/fleet">%s</a>' % words.ALL_ENDPOINTS in empty
    s.endpoint_heard(tenant, "z-never-enrolled.example", fx.ENGINE_VERSION, "p", [], at(), beat=3600)
    assert enrol(app, s, tenant, name="a-first.example").status_code == 200
    at.t += 1800
    assert enrol(app, s, tenant, name="b-second.example").status_code == 200
    text = c.get("/enrolment").text
    assert lately(text) == [
        ("Reporting: b-second.example enrolled 0 s ago", "2026-11-28 10:30:00 +00:00"),
        ("Silent: a-first.example enrolled 30 min 0 s ago", "2026-11-28 10:00:00 +00:00")]
    assert '<a href="/endpoint?name=b-second.example">b-second.example</a>' in stages(text)[2]
    assert words.ENROLLED_NONE not in text and words.ENROLLED_LOOK not in html.unescape(text)
    s.credential_withdraw(tenant, "b-second.example", at(), ("alpha-admin", "withdrawn"))
    at.t += 1800   # an hour to the second since the first
    s.heard(tenant, "a-first.example", at())
    c = client(app)
    assert sign_in(c, "Alpha organisation", "alpha-admin").status_code == 303
    assert [row.split(" enrolled")[0] for row, _title in lately(c.get("/enrolment").text)] == [
        "Silent: b-second.example", "Reporting: a-first.example"]
    assert "withdrawn at 2026-11-28 10:30:00" in lately(c.get("/enrolment").text)[0][0]
    at.t += 1
    assert [row.split(" enrolled")[0] for row, _title in lately(c.get("/enrolment").text)] == [
        "Silent: b-second.example"]


def test_step_three_reads_the_endpoints_page_s_own_read_and_an_enrolment_of_those_heard_lately_alone(
        alpha, monkeypatch):
    s, tenant, at = alpha["store"], alpha["tenant"], alpha["clock"]
    monkeypatch.setattr(web, "PAGE", 3)
    s.endpoint_heard(tenant, "a-old.example", fx.ENGINE_VERSION, "p", [], at(), beat=3600)
    at.t += web.LATELY + 1
    for name in ("b-one.example", "c-two.example", "d-past-the-page.example"):
        assert enrol(alpha["app"], s, tenant, name=name).status_code == 200
    asked = []
    for name in ("endpoints", "credential_of"):
        real = getattr(store.Store, name)
        monkeypatch.setattr(store.Store, name, lambda self, *given, _n=name, _r=real, **named: asked.append(
            (_n,) + given) or _r(self, *given, **named))
    c = client(alpha["app"])
    assert sign_in(c, "Alpha organisation", "alpha-admin").status_code == 303
    text = c.get("/enrolment").text
    assert asked == [("endpoints", tenant), ("credential_of", tenant, "b-one.example"),
                     ("credential_of", tenant, "c-two.example")]
    assert len(lately(text)) == 2 and words.overview_first(3) in stages(text)[2]   # what was read is said


@pytest.mark.parametrize("fault", [store.StoreError("a detail of the store"), BUSY], ids=["a failure", "busy"])
@pytest.mark.parametrize("name", ["endpoints", "credential_of"])
def test_step_three_not_read_is_said_there_never_as_none_and_a_token_just_made_is_still_shown(
        reachable, monkeypatch, caplog, name, fault):
    caplog.set_level(logging.INFO, logger="raqib2.server.web")
    s, tenant, c = reachable["store"], reachable["tenant"], reachable["client"]
    assert enrol(reachable["app"], s, tenant).status_code == 200

    def unread(self, *given, **named):
        raise fault
    monkeypatch.setattr(store.Store, name, unread)
    for got in (c.get("/enrolment"), ask_machine(c)):
        assert got.status_code == 200 and "a detail" not in got.text
        three = stages(got.text)[2]
        assert words.ENROLLED_UNREAD in three and words.ENROLLED_NONE not in three and lately(got.text) == []
    assert "sudo python3 -I -c " in stages(got.text)[1]
    lines = [r.getMessage() for r in caplog.records if r.levelno >= logging.ERROR]
    assert lines == [words.LOG_ENROLLED_UNREAD % type(fault).__name__] and tenant not in lines[0]


def test_step_three_names_no_endpoint_of_another_customer_nor_to_an_operator_entered_in_one(url, clock, capsys):
    p = provider_installation(url, clock, capsys)
    s, op = p["store"], p["op"]
    try:
        one, two = s.tenant_named("Alpha organisation"), store.new_tenant_id()
        s.tenant_add(two, "Beta organisation", clock())
        add_account(s, two, "beta-admin", "administrator")
        beta = client(p["app"])
        assert sign_in(beta, "Beta organisation", "beta-admin").status_code == 303
        assert sign_in(p["admin"], "Alpha organisation", "alpha-admin").status_code == 303
        assert enrol(p["app"], s, one, name="alpha-laptop.example").status_code == 200
        assert enrol(p["app"], s, two, name="beta-laptop.example").status_code == 200
        assert op.post("/provider", data={"form": form_of(op.get("/provider")), "act": "enter", "role":
                                          "auditor", "tenant": one, "reason": "a ticket"}).status_code == 303
        for c, own, other in ((p["admin"], "alpha", "beta"), (op, "alpha", "beta"), (beta, "beta", "alpha")):
            text = c.get("/enrolment").text
            assert [row.split(" ")[1] for row, _title in lately(text)] == [own + "-laptop.example"]
            assert other + "-laptop" not in text
    finally:
        s.close()


# --- I-3: by hand, and who may ---

def test_the_token_by_hand_is_made_shown_and_withdrawn_as_before_and_its_part_opens_for_its_own_acts(alpha):
    c, s, tenant = alpha["client"], alpha["store"], alpha["tenant"]

    def act(**data):
        return c.post("/enrolment", data=dict({"form": form_of(c.get("/enrolment")), "mine": PASSWORD}, **data))
    got = act(act="make", hours="2", uses="3")
    (token,) = re.findall(r'<code class="mono">([0-9a-f]{32}\.[^<]+)</code>', got.text)
    assert body(got.text).index(token) < body(got.text).index('<ol class="stages"')   # above the steps
    opened, rest = by_hand(got.text)
    assert opened and words.token_left(3, 3) in rest and token not in rest
    assert by_hand(act(act="make", mine="not it").text)[0] and by_hand(act(act="make", hours="721").text)[0]
    got = act(act="withdraw", token=store.digest_of(token.split(".")[1]))
    assert by_hand(got.text)[0] and words.TOKEN_STATES["withdrawn"] in by_hand(got.text)[1]
    assert by_hand(c.get("/enrolment?part=rest").text)[0] and not by_hand(c.get("/enrolment").text)[0]
    assert [t["uses"] for t in s.tokens(tenant)] == [3]


def test_a_role_that_makes_no_token_is_shown_no_step_and_still_sees_who_enrolled_and_the_tokens(alpha):
    s, tenant = alpha["store"], alpha["tenant"]
    assert enrol(alpha["app"], s, tenant, name="a-first.example").status_code == 200
    for role in ("analyst", "auditor"):
        add_account(s, tenant, "alpha-" + role, role)
        c = client(alpha["app"])
        assert sign_in(c, "Alpha organisation", "alpha-" + role).status_code == 303
        text = c.get("/enrolment").text
        assert '<ol class="stages"' not in text and words.ENROLMENT_READ_ONLY in text
        assert [row for row, _title in lately(text)] == ["Reporting: a-first.example enrolled 0 s ago"]
        opened, rest = by_hand(text)
        assert not opened and "<form" not in rest and '<table class="tokens">' in rest
        assert words.MACHINE_MAKE not in text and words.MAKE_TOKEN not in text


# --- I-4: a busy store ---

def test_a_busy_store_is_said_as_busy_and_a_store_not_served_as_that_on_every_page(alpha, monkeypatch):
    for fault, wanted, other in ((BUSY, words.STORE_BUSY, words.ERRORS[503]),
                                 (store.NotServed("made-up"), words.ERRORS[503], words.STORE_BUSY)):
        def failed(self, *given, **named):
            raise fault
        with monkeypatch.context() as patched:
            for name in ("tokens", "endpoints", "accounts", "record"):
                patched.setattr(store.Store, name, failed)
            for path in ("/enrolment", "/fleet", "/accounts", "/record"):
                page = alpha["client"].get(path)
                assert page.status_code == 503 and escaped(wanted) in page.text, path
                assert escaped(other) not in page.text and "made-up" not in page.text, path
    assert "busy now" in words.STORE_BUSY and "Ask again in a moment" in words.STORE_BUSY
    assert "nothing was" not in words.STORE_BUSY   # a write may stand where a read after it found it busy
