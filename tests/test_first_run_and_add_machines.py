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
    assert "--db URL" not in page and " --db-file FILE," in words.FIRST_RUN_COMMAND_ELSE   # J-3
    assert "0600" in words.FIRST_RUN_COMMAND_ELSE and "whichever first account" in words.FIRST_RUN_COMMAND_SAYS
    assert re.findall(r'<button type="submit">([^<]*)</button>', after) == ["Make the account"]   # J-4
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
        assert "for the organisation's first administrator" in printed[-2]   # J-4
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
        printed = capsys.readouterr().out.splitlines()
        assert "for the provider's first operator" in printed[-2]   # J-4: that line says whose code it is
        got = first_run(client(application), printed[-1], name="op-one")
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

def stages(text, run=words.STAGE_RUN):
    """The page's three steps, by their numbers and names: each one's own piece of the page. run: step two's name,
    another where a key for many was made (ADR-0030)."""
    whole = between(text, '<ol class="stages" aria-label="%s">' % words.ADD_MACHINE, "\n</ol>")
    found = re.findall(r'<li class="stage">\s*<h2><span class="nth">(\d)</span> ([^<]*)</h2>(.*?)'
                       r'(?=<li class="stage">|\Z)', whole, re.S)
    assert [(n, name) for n, name, _rest in found] == [
        ("1", words.STAGE_SYSTEM), ("2", run), ("3", words.STAGE_SEE)]
    return [html.unescape(rest) for _n, _name, rest in found]


def parts(text):
    """The parts of step one: {the system's name: (whether it stands open, what is in it for one machine)}. What
    each holds for many machines (ADR-0030) is many_parts(), which is taken out here."""
    return {name: (bool(opened), rest) for opened, name, rest in re.findall(
        r'<details class="opens" name="systems"( open)?>\s*<summary>([^<]*)</summary>(.*?)</details>',
        MANY_PART.sub("", stages(text)[0]), re.S)}


MANY_PART = re.compile(r'<details class="opens many"( open)?>\s*<summary>([^<]*)</summary>(.*?)</details>', re.S)


def many_parts(text):
    """ADR-0030: each system's closed part for many machines, in the systems' order: [(whether it stands open, what
    is in it)]."""
    found = MANY_PART.findall(stages(text)[0])
    assert {name for _opened, name, _rest in found} <= {words.MANY}
    return [(bool(opened), rest) for opened, _name, rest in found]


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
    text = signed_to(reachable["store"], reachable["tmp"], **given).get("/enrolment").text
    one, two, _three = stages(text)
    assert html.unescape(text).count(getattr(words, why)) == 1
    assert reasons(text) == [(None, getattr(words, why)), ("Windows", words.NO_WINDOWS_BUNDLE)]   # J-4: each
    assert "<form" not in one and one.count(words.STAGE_SYSTEM_NOT_HERE) == 2
    assert words.STAGE_RUN_EMPTY not in two
    assert 'class="notice alarm"' not in two   # no alarm: how the console is set
    assert words.MAKE_TOKEN in by_hand(text)[1]   # a token by hand is made as before


def signed_to(s, tmp, **given):
    """The administrator signed in to another console over the same store."""
    c = TestClient(console_of(s, tmp, **given), base_url=CONSOLE, follow_redirects=False)
    assert sign_in(c, "Alpha organisation", "alpha-admin").status_code == 303
    return c


def reasons(text):
    """J-4: the reasons step two names: (the system, or None: every one, the words)."""
    found = re.findall(r'<p class="notice" role="note">(?:(Linux|Windows): )?(.*?)</p>', stages(text)[1])
    return [(system or None, why) for system, why in found]


def test_step_two_names_each_reason_a_system_cannot_be_offered_and_sends_nobody_to_another_step(reachable):
    s, tmp = reachable["store"], reachable["tmp"]
    text = reachable["client"].get("/enrolment").text   # it holds no Windows bundle: Linux is offered
    assert reasons(text) == [("Windows", words.NO_WINDOWS_BUNDLE)]
    assert words.STAGE_SYSTEM_NOT_HERE in parts(text)["Windows"][1] and "<form" not in parts(text)["Windows"][1]
    assert words.MACHINE_MAKE in parts(text)["Linux"][1] and words.STAGE_RUN_EMPTY in stages(text)[1]
    made_ = ask_machine(reachable["client"]).text   # and beneath the command, once one is made for Linux
    assert reasons(made_) == [("Windows", words.NO_WINDOWS_BUNDLE)]
    in_order(stages(made_)[1], '<pre class="mono script">', words.NO_WINDOWS_BUNDLE)
    neither = [("Linux", words.NO_BUNDLE), ("Windows", words.NO_WINDOWS_BUNDLE)]
    nameless = made_certificate(["localhost"], [])   # the review's own: the certificate, and a bundle too
    for given, wanted in (
            ({"bundles": None}, neither),
            ({"bundles": None, "pem": nameless}, [(None, words.NO_ADDRESS)] + neither),
            ({"bundles": None, "listen": ("127.0.0.1", 8443), "pem": made_certificate([], OFFERED[1:])},
             [(None, words.LOOPBACK_ALONE)] + neither + [("Windows", words.WINDOWS_NO_NAME)])):
        text = signed_to(s, tmp, **given).get("/enrolment").text
        assert reasons(text) == wanted, given
        assert words.STAGE_RUN_EMPTY not in text and "step 1 says why" not in text
        assert stages(text)[0].count(words.STAGE_SYSTEM_NOT_HERE) == 2 and "<form" not in stages(text)[0]


@pytest.mark.parametrize("how, first", [({"listen": ("127.0.0.1", 8443)}, "LOOPBACK_ALONE"),
                                        ({"origin": "https://console.example"}, "BEHIND_ORIGIN")])
def test_step_two_names_the_certificate_too_where_no_other_machine_reaches_the_console_itself(
        windows, how, first):
    """K-2: whoever mends the one is not met by the other."""
    nameless, unread = made_certificate(["localhost"], ["127.0.0.1"]), "not a certificate"
    for pem, wanted in ((nameless, ["NO_ADDRESS"]), (unread, ["CERTIFICATE_NOT_READ"]),
                        (made_certificate(OFFERED[:1], []), [])):   # nothing is wrong with it: none named
        console = console_of(windows["store"], windows["tmp"], pem=pem, **how).console
        named = [why for system, why in console.machine_reasons() if system is None]
        assert named == [getattr(words, key) for key in [first] + wanted], pem
    text = signed_to(windows["store"], windows["tmp"], pem=nameless, listen=("127.0.0.1", 8443)).get(
        "/enrolment").text
    assert reasons(text)[:2] == [(None, words.LOOPBACK_ALONE), (None, words.NO_ADDRESS)]


@pytest.mark.parametrize("system", ["linux", "windows"])
def test_the_reasons_named_hold_the_one_an_act_is_refused_by_in_every_state_of_the_console(windows, system):
    s, tmp = windows["store"], windows["tmp"]
    for given in ({}, {"bundles": None}, {"listen": ("127.0.0.1", 8443)}, {"cert": None}, {"pem": "none"},
                  {"origin": "https://console.example", "cert": None},
                  {"pem": made_certificate(["localhost"], [])}, {"pem": made_certificate([], OFFERED[1:])}):
        if not {"pem", "cert"} & set(given):
            given = dict(given, pem=made_certificate(OFFERED[:1], []))
        console = console_of(s, tmp, **given).console
        name = {"linux": words.MACHINE_LINUX, "windows": words.MACHINE_WINDOWS}[system]
        named = [why for of, why in console.machine_reasons() if of in (None, name)]
        try:
            assert console.machine_offered(system) and named == [], given
        except machine.Refused as exc:
            assert getattr(words, exc.args[0]) in named, given


# --- J-2: a bundle that does not match its digest is an alarm ---

def alarms_of(piece):
    return re.findall(r'<p class="notice alarm" role="alert">(.*?)</p>', html.unescape(piece))


@pytest.mark.parametrize("system", ["Linux", "Windows"])
def test_a_bundle_that_does_not_match_its_digest_is_an_alarm_in_sight_at_the_head_and_beside_its_system(
        windows, caplog, system):
    s, tenant, tmp = windows["store"], windows["tenant"], windows["tmp"]
    name, why = {"Linux": (machine.bundle_name() + ".tar", words.BUNDLE_DIFFERS),
                 "Windows": (machine.windows_name() + ".zip", words.WINDOWS_BUNDLE_DIFFERS)}[system]
    (windows["bundles"] / name).write_bytes(b"another")
    add_account(s, tenant, "alpha-auditor", "auditor")
    for more in ({}, {"listen": ("127.0.0.1", 8443)}):   # whatever else keeps it from being offered
        caplog.clear()
        application = console_of(s, tmp, **more)
        lines = [r.getMessage() for r in caplog.records if r.levelno >= logging.ERROR]
        assert lines == [words.LOG_BUNDLE_DIFFERS % system] and tenant not in lines[0]   # at its start, once
        c = TestClient(application, base_url=CONSOLE, follow_redirects=False)
        assert sign_in(c, "Alpha organisation", "alpha-admin").status_code == 303
        said_ = "%s: %s" % (system, why)
        for text in (c.get("/enrolment").text, c.get("/enrolment").text):
            assert alarms_of(body(text).split('<ol class="stages"')[0]) == [said_]
            assert alarms_of(stages(text)[0]) == [said_]
            beside = stages(text)[0].split(said_)[0]   # outside the closed parts, right after its system's own
            beside = MANY_PART.sub("", beside)   # ADR-0030: Linux's own, for many machines, where it is offered
            assert beside.count("<details") == beside.count("</details>") == {"Linux": 1, "Windows": 2}[system]
            assert (system, why) in reasons(text)
            assert not [rest for _opened, rest in parts(text).values() if "alarm" in rest]
        reader = TestClient(application, base_url=CONSOLE, follow_redirects=False)
        assert sign_in(reader, "Alpha organisation", "alpha-auditor").status_code == 303
        assert alarms_of(body(reader.get("/enrolment").text)) == [said_]   # to whoever reads the page
        assert [r for r in caplog.records if r.levelno >= logging.ERROR][1:] == []
    assert alarms_of(windows["client"].get("/enrolment").text) == []   # the console that read them whole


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


def test_an_endpoint_enrolled_just_now_is_named_though_its_name_comes_past_a_page_of_endpoints(
        alpha, monkeypatch):
    """J-1, the must: an organisation of more endpoints than the Endpoints page reads at once."""
    s, tenant, at = alpha["store"], alpha["tenant"], alpha["clock"]
    for n in range(web.PAGE + 1):
        s.endpoint_heard(tenant, "m-%03d.example" % n, fx.ENGINE_VERSION, "p", [], at(), beat=3600)
    asked, real = [], store.Store.enrolled_since
    monkeypatch.setattr(store.Store, "enrolled_since", lambda self, *given: asked.append(given) or real(
        self, *given))
    for name in ("endpoints", "credential_of"):
        monkeypatch.setattr(store.Store, name, lambda self, *given, **named: pytest.fail("a read that went"))
    three = stages(alpha["client"].get("/enrolment").text)[2]
    assert words.ENROLLED_NONE in three and "Of the first" not in three   # none, and of all of them
    assert enrol(alpha["app"], s, tenant, name="z-last.example").status_code == 200
    text = alpha["client"].get("/enrolment").text
    assert lately(text) == [("Reporting: z-last.example enrolled 0 s ago", "2026-11-28 10:00:00 +00:00")]
    assert words.ENROLLED_NONE not in text and words.ENROLLED_LOOK not in html.unescape(text)
    assert asked == [(tenant, "2026-11-28T09:00:00.000Z")] * 2


def test_where_more_than_twenty_were_enrolled_the_twenty_latest_are_named_and_the_step_says_so(alpha):
    s, tenant, at, app = alpha["store"], alpha["tenant"], alpha["clock"], alpha["app"]
    for n in range(store.ENROLLED_MOST):
        assert enrol(app, s, tenant, name="m-%02d.example" % n).status_code == 200
        at.t += 1
    text = alpha["client"].get("/enrolment").text
    assert store.ENROLLED_MOST == 20 == len(lately(text)) and words.enrolled_more(20) not in text
    assert enrol(app, s, tenant, name="a-latest.example").status_code == 200
    text = alpha["client"].get("/enrolment").text
    assert [row.split(" ")[1] for row, _title in lately(text)] == ["a-latest.example"] + [
        "m-%02d.example" % n for n in range(19, 0, -1)]
    assert words.enrolled_more(20) in stages(text)[2]


def test_the_read_of_the_endpoints_enrolled_since_a_time_is_of_each_one_s_latest_enrolment(url):
    with store.open(url) as s:
        tenant = store.new_tenant_id()
        s.tenant_add(tenant, "Alpha organisation", fx.at(0))
        s.token_add(tenant, "33" * 32, fx.at(0, 59), 9, fx.at(0), ("alpha-admin", "a token"))

        def enrolled(name, minute, number):
            s.enrol(tenant, "33" * 32, name, "linux", "0.19.0", "%032x" % number, "55" * 32, fx.at(0, minute),
                    ("enrolment", "enrolled"))

        def since(minute):
            got = s.enrolled_since(tenant, fx.at(0, minute))
            return [(r["name"], r["made"], r["withdrawn"]) for r in got["rows"]]
        enrolled("a.example", 5, 1)
        enrolled("b.example", 10, 2)
        s.credential_withdraw(tenant, "a.example", fx.at(0, 20), ("alpha-admin", "withdrawn"))
        assert since(0) == [("b.example", fx.at(0, 10), None), ("a.example", fx.at(0, 5), fx.at(0, 20))]
        assert since(10) == [("b.example", fx.at(0, 10), None)] and since(11) == []   # the time itself is in it
        enrolled("a.example", 30, 3)   # again, by the same name: one row, its latest, and its credential good
        assert since(0) == [("a.example", fx.at(0, 30), None), ("b.example", fx.at(0, 10), None)]
        s.credential_withdraw(tenant, "a.example", fx.at(0, 40), ("alpha-admin", "withdrawn"))
        assert since(0)[0] == ("a.example", fx.at(0, 30), fx.at(0, 40)) and len(since(0)) == 2
        with pytest.raises(store.StoreError):
            s.enrolled_since(tenant, "an hour ago")
        assert s.enrolled_since(store.new_tenant_id(), fx.at(0)) == {"rows": [], "more": False}


def test_the_edges_of_twenty_enrolled_are_the_same_on_each_database(url):
    """K-2: exactly twenty are all there are, and twenty-one are twenty and others."""
    with store.open(url) as s:
        tenant, other = store.new_tenant_id(), store.new_tenant_id()
        for one, name in ((tenant, "Alpha organisation"), (other, "Beta organisation")):
            s.tenant_add(one, name, fx.at(0))
            s.token_add(one, one[:32] * 2, fx.at(0, 59), 40, fx.at(0), ("an-admin", "a token"))

        def enrolled(one, n):
            s.enrol(one, one[:32] * 2, "m-%02d.example" % n, "linux", "0.19.0", "%032x" % (n + 1), "55" * 32,
                    fx.at(n), ("enrolment", "enrolled"))
        for n in range(30):   # another customer's, in no count of this one's
            enrolled(other, n)
        for n in range(store.ENROLLED_MOST + 1):
            enrolled(tenant, n)
            got = s.enrolled_since(tenant, fx.at(0))
            assert [r["name"] for r in got["rows"]] == ["m-%02d.example" % i for i in range(n, -1, -1)][:20], n
            assert got["more"] is (n + 1 > 20), n


def test_step_three_not_read_is_said_there_never_as_none_and_a_token_just_made_is_still_shown(
        reachable, monkeypatch, caplog):
    caplog.set_level(logging.INFO, logger="raqib2.server.web")
    s, tenant, c = reachable["store"], reachable["tenant"], reachable["client"]
    assert enrol(reachable["app"], s, tenant).status_code == 200

    def unread(self, *given, **named):
        raise store.StoreError("a detail of the store")
    monkeypatch.setattr(store.Store, "enrolled_since", unread)
    for got in (c.get("/enrolment"), ask_machine(c)):
        assert got.status_code == 200 and "a detail" not in got.text
        three = stages(got.text)[2]
        assert words.ENROLLED_UNREAD in three and words.ENROLLED_NONE not in three and lately(got.text) == []
    assert "sudo python3 -I -c " in stages(got.text)[1]
    lines = [r.getMessage() for r in caplog.records if r.levelno >= logging.ERROR]
    assert lines == [words.LOG_ENROLLED_UNREAD % "StoreError"] and tenant not in lines[0]


def test_a_busy_store_ends_a_plain_opening_at_its_first_wait_and_is_said_as_busy_beside_a_token_just_made(
        reachable, monkeypatch, caplog):
    """J-4, as the Overview does (E-6)."""
    caplog.set_level(logging.INFO, logger="raqib2.server.web")
    c, asked = reachable["client"], []

    def busy(name):
        def waited(self, *given, **named):
            asked.append(name)
            raise BUSY
        return waited
    page = c.get("/enrolment")
    monkeypatch.setattr(store.Store, "enrolled_since", busy("enrolled_since"))
    with monkeypatch.context() as patched:
        for name in ("alarms", "alarms_count"):   # the strip's own reads, which would wait too
            patched.setattr(store.Store, name, busy(name))
        got = c.get("/enrolment")
        assert asked == ["enrolled_since"] and got.status_code == 503
        assert got.text.count(escaped(words.STORE_BUSY)) == 1
    got = c.post("/enrolment", data={"form": form_of(page), "act": "machine", "system": "linux", "address":
                                     "console.example", "mine": PASSWORD})
    three = stages(got.text)[2]
    assert got.status_code == 200 and "sudo python3 -I -c " in stages(got.text)[1]
    assert words.ENROLLED_BUSY in three and "The store is busy now" in three
    assert words.ENROLLED_UNREAD not in three and words.ENROLLED_NONE not in three
    lines = [r.getMessage() for r in caplog.records if "last hour" in r.getMessage()]
    assert lines == [words.LOG_ENROLLED_UNREAD % "Busy"]   # K-2: its line, once, as any other failure leaves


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
