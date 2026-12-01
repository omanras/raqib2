"""ADR-0004 Amendment A: the review of P1.3, fixed (F1 to F8). In process, no real port, no skip, the replaced
clock; lines by the engine's own writer. Helpers and fixtures are test_ingest's."""

import email.message
import io
import json
import logging
import os
import shutil
import ssl
import threading
import urllib.request
import urllib.response

import pytest
from starlette.testclient import TestClient

import server_fixtures as fx
from raqib2 import agent, cli
from raqib2.server import api, store, web, words
from test_ingest import (PASSWORD, ROOT, SERVER, add_account, alpha, clock, console_of, enrolled,   # noqa: F401
                         fast_digests, form_of, make_token, page_client, raw, sign_in, ticking, url, wire, write)

BEAT = {"engine": "0.17.0", "policy": "none"}
NAME = "alpha-laptop.example"


def kinds(s, tenant, kind):
    return [f for f in s.findings(tenant, limit=1000) if f["kind"] == kind]


# --- F1 (A-1): a right credential is never turned away for its address ------------------------------------------

def test_a_right_credential_is_never_answered_by_its_source_s_wait_in_two_tenants(url, tmp_path, clock):
    s, first, application, a = console_of(url)
    try:
        second = store.new_tenant_id()
        s.tenant_add(second, "Beta organisation", clock())
        add_account(s, second, "beta-admin", "administrator")
        b = sign_in(page_client(application), "Beta organisation", "beta-admin")
        _g, token_a = make_token(a)
        _g, token_b = make_token(b)
        one, _e = enrolled(tmp_path, application, token_a)
        two, _e = enrolled(tmp_path, application, token_b, name="beta-laptop.example")
        shared = "192.0.2.10"
        stale = one.credential()[:-4] + "xxxx"   # the first's endpoint, its random part not right
        said = [raw(application, "beat", BEAT, stale, source=shared).status_code
                for _ in range(web.FREE_ATTEMPTS + 2)]
        assert said[:web.FREE_ATTEMPTS] == [401] * web.FREE_ATTEMPTS and said[-1] == 429
        for good in (one.credential(), two.credential()):
            assert raw(application, "beat", BEAT, good, source=shared).status_code == 200
        person = TestClient(application, base_url="http://console.example", follow_redirects=False,
                            client=(shared, 50000))
        sign_in(person, "Beta organisation", "beta-admin")   # the endpoints' failures never slow a person's
        other = "198.51.100.20"
        person = TestClient(application, base_url="http://console.example", follow_redirects=False,
                            client=(other, 50000))
        for _ in range(web.FREE_ATTEMPTS + 2):
            person.post("/sign-in", data={"form": form_of(person.get("/sign-in")), "name": "nobody@beta-organisation", "password": "not the password at all"})
        assert raw(application, "beat", BEAT, "x" * 10, source=other).json() == {"word": "refused"}   # nor reverse
    finally:
        s.close()


# --- F2 (A-2, A-7): the engine's file under the cursor ------------------------------------------------------------

def test_a_file_never_there_is_said_in_every_beat_and_by_status_and_as_a_gap_once(alpha, clock):
    c, s, tenant = alpha["client"], alpha["store"], alpha["tenant"]
    _g, token = make_token(c)
    one, events = enrolled(alpha["tmp"], alpha["app"], token)
    assert one.run(once=True) == 0
    clock.t += 61
    assert one.run(once=True) == 0
    beats = [g for p, g, _s, _t in one.transport.said if p == "beat"]
    assert len(beats) == 2 and all(g["file"].startswith("not there: no engine's file at ") for g in beats)
    (gap,) = kinds(s, tenant, store.GAP)
    assert gap["detail"].startswith("not there: no engine's file at ") and gap["alarm"] == 1
    said = "\n".join(agent.Agent(one.home).status()[1])
    assert "the engine's file: not there: no engine's file at" in said and "last fault: not there" in said
    assert "not there: no engine" in c.get("/endpoint?name=" + NAME).text
    write(events, clock, "alpha-run")
    clock.t += 61
    assert one.run(once=True) == 0
    assert "file" not in [g for p, g, _s, _t in one.transport.said if p == "beat"][-1]
    assert [(f["kind"], f["alarm"]) for f in s.findings(tenant)][-1] == (store.FILE, 0)
    assert len(kinds(s, tenant, store.GAP)) == 1 and agent.Agent(one.home).state["fault"] is None


def test_a_file_that_comes_is_said_at_once_not_a_beat_later(alpha, clock):
    # Seen by hand on a loopback port (2026-11-28): the file came, its lines were sent, and the Endpoint page
    # went on saying "not there" until the next beat was due.
    c = alpha["client"]
    _g, token = make_token(c)
    one, events = enrolled(alpha["tmp"], alpha["app"], token)
    assert one.run(once=True) == 0
    said = "not there: no engine"   # on the page twice: on the endpoint's own card, and in the finding that stays
    before = c.get("/endpoint?name=" + NAME).text.count(said)
    assert before >= 2
    write(events, clock, "alpha-run")
    clock.t += 1
    assert one.run(once=True) == 0
    assert "file" not in [g for p, g, _s, _t in one.transport.said if p == "beat"][-1]
    assert c.get("/endpoint?name=" + NAME).text.count(said) == before - 1


def test_one_open_file_a_pass_and_a_count_beyond_what_was_sent_is_a_gap_and_a_new_run(alpha, clock, monkeypatch):
    s, tenant = alpha["store"], alpha["tenant"]
    _g, token = make_token(alpha["client"])
    one, events = enrolled(alpha["tmp"], alpha["app"], token)
    lines = write(events, clock, "alpha-run", count=5)
    one.most_lines = 2
    opened, real = [], open
    monkeypatch.setattr(agent, "open", lambda path, *a, **k: opened.append(path) or real(path, *a, **k),
                        raising=False)
    assert one.run(once=True) == 0
    assert opened.count(str(events)) == 1 and len([p for p, *_r in one.transport.said if p == "lines"]) == 4
    run = one.state["cursor"]["run"]
    fx.tamper(fx.sqlite_url(alpha["tmp"]), lambda st: st.update(st.RUNS).values(count=st.RUNS.c.count + 5))
    more = write(events, clock, "alpha-run-2")
    assert one.run(once=True) == 0
    clock.t += 1
    assert one.run(once=True) == 0   # the gap found is said first
    assert one.state["cursor"]["run"] != run and [r["line"] for r in s.events(tenant) if r["broken"] != "again"] == [
        x for x in lines + more if agent.digest_entry(x) is None]
    (ahead,) = [g for g in kinds(s, tenant, store.GAP) if g["detail"].startswith("ahead: ")]
    assert "more than this agent sent" in ahead["detail"]


def test_a_gap_found_is_said_before_the_backlog_and_the_count_waiting_is_bounded(alpha, clock, monkeypatch):
    _g, token = make_token(alpha["client"])
    one, events = enrolled(alpha["tmp"], alpha["app"], token)
    write(events, clock, "alpha-run")
    assert one.run(once=True) == 0
    with open(str(events), "r+b") as handle:
        handle.truncate(10)
    write(events, clock, "alpha-run-2", count=30)
    one.transport.said.clear()
    one.most_lines = 5
    monkeypatch.setattr(agent, "WAITING_BYTES", 100)
    clock.t += 61
    assert one.run(once=True) == 0
    paths = [p for p, *_r in one.transport.said]
    assert paths[0] == "beat" and set(paths[1:]) == {"lines"}   # the gap's beat first, then the backlog
    assert one.transport.said[0][1]["gaps"][0]["kind"] in ("cut short", "replaced")   # longer again: rewritten
    last = one.transport.said[0][1]   # the gap's beat, said while the backlog waits: counted to its bound
    assert words.more_than(last["waiting"]) in alpha["client"].get("/endpoint?name=" + NAME).text
    assert "lines waiting, at the last beat: more than" in "\n".join(agent.Agent(one.home).status()[1])


def test_a_run_under_a_second_endpoint_of_the_tenant_is_a_finding(alpha, clock):
    s, tenant = alpha["store"], alpha["tenant"]
    _g, token = make_token(alpha["client"], uses="2")
    one, events = enrolled(alpha["tmp"], alpha["app"], token)
    two, events_two = enrolled(alpha["tmp"], alpha["app"], token, name="second.example")
    write(events, clock, "alpha-run")
    shutil.copyfile(str(events), str(events_two))
    assert one.run(once=True) == 0 and two.run(once=True) == 0
    (found,) = kinds(s, tenant, store.ELSEWHERE)
    assert found["endpoint"] == "second.example" and "alpha-run" in found["detail"]


# --- F3 (A-3): a credential is a row of its own --------------------------------------------------------------------

def test_a_withdrawn_credential_stays_withdrawn_under_the_rate_writes_no_heard_and_takes_no_line(alpha, clock):
    c, s, tenant, application = alpha["client"], alpha["store"], alpha["tenant"], alpha["app"]
    _g, token = make_token(c, uses="2")
    one, events = enrolled(alpha["tmp"], application, token)
    old = one.credential()
    page = c.get("/endpoint?name=" + NAME)
    assert c.post("/endpoint?name=" + NAME, data={"form": form_of(page)}).status_code == 200
    again = agent.Agent(str(alpha["tmp"] / "again"), transport=wire(application))
    again.enrol(SERVER, token, name=NAME, events=str(events))   # the name enrolled again
    assert len(s.copy_rows(tenant, "credentials")) == 2
    heard = s.endpoint(tenant, NAME)["heard"]
    clock.t += 1
    assert raw(application, "beat", BEAT, old).json() == {"word": "withdrawn"}
    assert s.endpoint(tenant, NAME)["heard"] == heard   # a withdrawn credential writes no heard
    said = [raw(application, "beat", BEAT, old).status_code for _ in range(api.RATE)]
    assert set(said[:-1]) == {403} and said[-1] == 429   # under the rate like any other
    with pytest.raises(store.Withdrawn):
        s.take_run(tenant, NAME, "run-1", 0, b"a line", clock(), credential=old.split(".")[1])
    clock.t += 1
    assert one.run(once=True) == 3 and again.run(once=True) == 0
    assert s.credential_of(tenant, NAME)["withdrawn"] is None


# --- F4 (A-4): the agent's own files ---------------------------------------------------------------------------------

def test_the_agent_judges_the_server_s_address_at_every_load_and_takes_its_token_once(alpha, clock, tmp_path):
    """A-4, on every system. Its judging of its folder and files by their POSIX owner and modes is in
    tests/test_agent_posix.py, collected on Linux alone (ADR-0001 D-6)."""
    _g, token = make_token(alpha["client"])
    one, _events = enrolled(alpha["tmp"], alpha["app"], token)
    home = one.home
    state = json.loads(open(one.path(agent.STATE), "rb").read())
    for wrong in ("http://console.example", "https://console.example/elsewhere"):
        agent.write_private(one.path(agent.STATE), json.dumps(dict(state, server=wrong)).encode("ascii"))
        with pytest.raises(agent.Fault, match="the server"):
            agent.Agent(home)
    agent.write_private(one.path(agent.STATE), json.dumps(state).encode("ascii"))
    assert agent.Agent(home).state["server"] == state["server"]
    given = tmp_path / "token.txt"
    given.write_text("the-token-of-a-file\n")
    assert agent.token_of(None, str(given), environ={}) == "the-token-of-a-file"
    assert agent.token_of(None, None, environ={agent.TOKEN_VARIABLE: " t-env "}) == "t-env"
    for args in (("a", str(given)), (None, None)):
        with pytest.raises(agent.Fault, match="the token"):
            agent.token_of(*args, environ={})
    home2 = str(tmp_path / "h2")
    assert cli.main(["agent", "enrol", "--server", "http://console.example", "--token-file", str(given),
                     "--home", home2]) == 2 and not os.path.exists(home2)


def test_the_agent_s_system_is_the_real_one_s():
    # ADR-0001 E-2 (finding 7): the tests that set agent.SYSTEM speak of a system; this holds the one bound.
    # ADR-0010 decision 3: protection is judged on Windows too, by the lists; no test leaves a reader of its own
    assert agent.SYSTEM == os.name and agent.protection_judged() is True and agent.READ_LIST is None


FAULT = "GetNamedSecurityInfoW answered 5"


def read_as(system, monkeypatch):
    """The system said as the agent reads it, and on Windows set on another system the lists it reads: accepted
    ("nt"), or not read ("nt, not read"). POSIX on Windows cannot be set: the system's own is read there."""
    from test_winlist import CUT, filled
    if system == "posix" and os.name == "nt":
        system = "nt"
    monkeypatch.setattr(agent, "SYSTEM", system.split(",")[0])
    if system == "nt" and os.name != "nt":
        monkeypatch.setattr(agent, "READ_LIST", lambda path: (filled(CUT), None))
    elif system == "nt, not read":
        monkeypatch.setattr(agent, "READ_LIST", lambda path: (None, FAULT))
    return system


@pytest.mark.parametrize("system", ["posix", "nt", "nt, not read"])
def test_agent_enrol_says_what_is_true_of_the_credential_s_file_and_status_with_no_state_says_it_too(
        alpha, clock, monkeypatch, capsys, tmp_path, system):
    """ADR-0001 E-2 (findings 2 and 3), ADR-0010 decision 3: `agent enrol` says of the credential's file what is
    true on the system it runs on - its mode where modes are judged, on Windows that its list was judged, or where
    the list could not be read that it was not judged, with each path not judged; and `agent status` of a home with
    no state file says each path whose list could not be read (there, the code's folder)."""
    system = read_as(system, monkeypatch)
    home = str(tmp_path / "no-state-yet")
    capsys.readouterr()
    assert cli.main(["agent", "status", "--home", home]) == 2
    said = capsys.readouterr().out.splitlines()
    assert said[0] == "raqib2 agent status: not enrolled (no state file in %s)" % home
    unread = system == "nt, not read"
    assert said[1:] == ([agent.not_judged(agent.CODE, FAULT)] if unread else [])
    _g, token = make_token(alpha["client"])
    monkeypatch.setattr(agent, "transport_for", lambda server, ca=None: wire(alpha["app"]))
    enrolled_home = str(tmp_path / "enrolled")
    assert cli.main(["agent", "enrol", "--server", SERVER, "--token", token, "--name", NAME,
                     "--home", enrolled_home]) == 0
    said = capsys.readouterr().out.splitlines()
    credential = os.path.join(enrolled_home, agent.CREDENTIAL)
    kept = "raqib2 agent enrol: enrolled as %s; the credential is kept in %s " % (NAME, credential)
    if system == "posix":
        assert said == [kept + agent.KEPT_MODE]
    elif not unread:
        assert said == [kept + agent.KEPT_LIST]
    else:
        assert said == [kept + agent.KEPT_NO_MODE] + ["raqib2 agent enrol: " + agent.not_judged(path, FAULT) for path
                                                      in (agent.CODE, enrolled_home, credential)]
    assert "0600" not in agent.KEPT_NO_MODE + agent.KEPT_LIST


def test_on_windows_a_list_not_read_is_said_in_its_status_and_to_the_console_and_never_passed_in_silence(
        alpha, clock, monkeypatch, capsys):
    """ADR-0010 decision 3: on Windows, where the list of the agent's folder or a file of it cannot be read, its
    protection is not judged, and that is said - in its status, and to the console in every identity's "not read",
    which the Endpoint's page shows - and the agent still sends. Windows set as the agent reads its system, the list
    of the credential alone not read, so that every system's run reads it."""
    from test_winlist import CUT, filled
    monkeypatch.setattr(agent, "SYSTEM", "nt")
    monkeypatch.setattr(agent, "READ_LIST", lambda path: (None, FAULT) if path.endswith(agent.CREDENTIAL) else (
        filled(CUT), None))
    _g, token = make_token(alpha["client"])
    one, events = enrolled(alpha["tmp"], alpha["app"], token)
    line = agent.not_judged(one.path(agent.CREDENTIAL), FAULT)
    assert one.unjudged == [line] and one.credential_judged is False
    sent = agent.bounded(line, agent.NAME)   # the identity's lines are bounded: the fault first, the path's end cut
    assert sent.startswith(agent.PROTECTION_NOT_JUDGED + " (%s): " % FAULT)
    assert agent.identity(unjudged=[line])["not read"][0] == sent   # first: no bound of their count cuts it
    code, said = agent.Agent(one.home).status()
    assert said[-1] == line and said.count(line) == 1
    capsys.readouterr()
    assert cli.main(["agent", "status", "--home", one.home]) == code
    assert capsys.readouterr().out.splitlines()[-1] == line
    write(events, clock, "alpha-run")
    sender = agent.Agent(one.home, transport=one.transport)
    assert sender.run(once=True) == 0
    beats = [given for path, given, _st, _t in one.transport.said if path == "beat"]
    assert beats
    for given in beats:   # every beat: the identity whole, or the digest of the one kept, which says it
        if "identity" in given:
            assert given["identity"]["not read"][0] == sent
        else:
            assert given["identity_digest"] == agent.identity_digest(agent.identity(unjudged=[line]))
    page = alpha["client"].get("/endpoint?name=alpha-laptop.example").text
    assert agent.PROTECTION_NOT_JUDGED in page


# --- F5 (A-5): one endpoint cannot spend the server -----------------------------------------------------------------

def test_requests_in_the_server_at_once_are_bounded_by_credential_and_by_tenant(alpha, clock):
    _g, token = make_token(alpha["client"])
    one, _e = enrolled(alpha["tmp"], alpha["app"], token)
    good = one.credential()
    tenant, cid, _secret = good.split(".")
    flying = alpha["app"].api.api.flying
    for key, most in (((tenant, cid), api.CREDENTIAL_AT_ONCE), (tenant, api.TENANT_AT_ONCE)):
        flying.clear()
        flying[key] = most
        assert raw(alpha["app"], "beat", BEAT, good).json() == {"word": "wait", "seconds": 1}
        clock.t += 1
    flying.clear()
    assert raw(alpha["app"], "beat", BEAT, good).status_code == 200 and flying == {}


def test_an_endpoint_s_findings_and_new_runs_are_bounded_with_a_line_of_what_was_not_written(alpha, clock,
                                                                                            monkeypatch):
    c, s, tenant = alpha["client"], alpha["store"], alpha["tenant"]
    _g, token = make_token(c)
    enrolled(alpha["tmp"], alpha["app"], token)
    monkeypatch.setattr(store, "FINDINGS_AN_HOUR", 3)
    assert [s.gap_add(tenant, NAME, "gap %d" % i, clock()) for i in range(5)] == [1, 2, 3, None, None]
    clock.t += 3601
    assert s.silences(tenant, clock()) == 1   # its silence; and the line of what was not written, by the timer
    (line,) = kinds(s, tenant, store.UNWRITTEN)
    assert line["detail"] == "2 findings of this endpoint were not written: more than 3 in an hour"
    page = sign_in(page_client(alpha["app"]), "Alpha organisation", "alpha-admin").get("/findings").text
    assert words.server_findings_count(5, 5) in page
    monkeypatch.setattr(store, "RUNS_A_DAY", 1)
    lines = fx.written_run(alpha["tmp"] / "r.jsonl", "r", "h.example", 2)
    assert s.take_run(tenant, NAME, "run-1", 0, lines[0], clock())["answer"] == (
        "taken" if agent.digest_entry(lines[0]) is None else "counted")   # ADR-0009
    assert s.take_run(tenant, NAME, "run-2", 0, lines[1], clock()) == {"answer": "bounded", "count": 0}
    assert len(kinds(s, tenant, store.BOUNDED)) == 1


# --- F6 (A-6): the timer says its own state ---------------------------------------------------------------------------

def test_the_app_starts_the_timer_which_keeps_its_last_pass_and_the_pages_say_when_it_is_old(tmp_path, clock,
                                                                                            monkeypatch, caplog):
    caplog.set_level(logging.ERROR, logger="raqib2.server.web")
    s, tenant, application, c = console_of(fx.sqlite_url(tmp_path))
    try:
        assert s.passed(tenant) is None and words.TIMER_NEVER in c.get("/fleet").text.replace("&#39;", "'")
        with TestClient(application, base_url="http://console.example"):
            timer = application.console.timer
            assert s.passed(tenant) == clock() and timer.thread.is_alive()   # a first pass at once
        assert timer.stop.is_set()
        clock.t += store.STALE + 1
        old = words.timer_old(s.passed(tenant), words.ago(store.STALE + 1))
        for path in ("/fleet", "/findings"):
            assert old in c.get(path).text.replace("&#39;", "'"), path
        monkeypatch.setattr(store.Store, "silences", lambda self, tenant_, at: (_ for _ in ()).throw(
            store.StoreError("a made-up fault")))
        assert timer.safe() == 0 and timer.faults == 1 and "the server's timer: a fault" in caplog.text
        assert s.passed(tenant) != clock()
    finally:
        s.close()


def test_the_server_s_own_absence_is_a_finding_and_no_silence_is_judged_for_six_minutes_after(alpha, clock):
    c, s, tenant = alpha["client"], alpha["store"], alpha["tenant"]
    _g, token = make_token(c)
    one, events = enrolled(alpha["tmp"], alpha["app"], token)
    write(events, clock, "alpha-run")
    assert one.run(once=True) == 0
    timer = api.Timer(s)
    assert timer.tick() == 0
    before = clock()
    clock.t += 400   # the server was down
    assert timer.tick() == 0
    (absent,) = kinds(s, tenant, store.ABSENT)
    assert (absent["heard"], absent["at"], absent["endpoint"]) == (before, clock(), None)
    assert before in absent["detail"] and clock() in absent["detail"]
    assert ticking(timer, clock, store.HOLD - api.TICK) == 0   # silent by its beats, but not judged yet
    assert ticking(timer, clock, 2 * api.TICK) == 1
    page = c.get("/findings").text
    assert words.finding_kind(store.ABSENT) in page.replace("&#39;", "'")


# --- F7 (A-8 to A-12) -------------------------------------------------------------------------------------------------

def test_a_request_turned_away_writes_nothing_and_a_stated_size_a_request_carries_is_refused(alpha, clock):
    _g, token = make_token(alpha["client"])
    one, _e = enrolled(alpha["tmp"], alpha["app"], token)
    good = one.credential()
    clock.t += 1
    for _ in range(api.RATE):
        raw(alpha["app"], "beat", BEAT, good)
    heard = alpha["store"].endpoint(alpha["tenant"], NAME)["heard"]
    clock.t += 0.01
    assert raw(alpha["app"], "beat", BEAT, good).status_code == 429
    assert alpha["store"].endpoint(alpha["tenant"], NAME)["heard"] == heard   # A-8
    clock.t += 1
    for size, status in ((api.LINE_CARRIED, 400), (api.LINE_CARRIED + 1, 200)):
        got = raw(alpha["app"], "lines", {"run": "r", "from": 0, "lines": [{"too long": size, "sha256": "ab" * 32}]},
                  good)
        assert got.status_code == status, size


def test_making_a_token_asks_the_administrator_s_own_password_and_the_list_is_paged_good_first(alpha, clock,
                                                                                              monkeypatch):
    c, s, tenant = alpha["client"], alpha["store"], alpha["tenant"]
    got = c.post("/enrolment", data={"form": form_of(c.get("/enrolment")), "act": "make", "mine": "not mine"})
    assert got.status_code == 403 and words.OWN_PASSWORD_WRONG in got.text and s.tokens(tenant) == []
    monkeypatch.setattr(web, "PAGE", 2)
    made = []
    for _ in range(4):
        made.append(make_token(c)[1])
        clock.t += 1
    newest = store.digest_of(made[-1].split(".")[1])
    c.post("/enrolment", data={"form": form_of(c.get("/enrolment")), "act": "withdraw", "token": newest})
    first = c.get("/enrolment").text
    marks = lambda text: [m for m in (store.digest_of(t.split(".")[1])[:web.MARK] for t in made) if m in text]
    assert set(marks(first)) == {store.digest_of(t.split(".")[1])[:web.MARK] for t in made[1:3]}   # good first
    assert newest[:web.MARK] not in first and words.NEXT in first
    shown = set(marks(first))
    href = web.re.search(r'<p class="pager"><a href="([^"]+)">', first).group(1).replace("&amp;", "&")
    second = c.get(href).text
    shown |= set(marks(second))
    href = web.re.search(r'<p class="pager"><a href="([^"]+)">', second)
    if href:
        shown |= set(marks(c.get(href.group(1).replace("&amp;", "&")).text))
    assert len(shown) == 4   # every token is listed, the good ones first, and can be withdrawn


def test_the_agent_says_each_fault_in_its_own_words_and_checks_what_the_server_bounds(alpha, clock):
    _g, token = make_token(alpha["client"])
    one, _e = enrolled(alpha["tmp"], alpha["app"], token)
    for kw, match in (({"policy": "p" * 65}, "--policy"), ({"blind": ["a\tb"]}, "--blind"),
                      ({"blind": ["b"] * 65}, "--blind"), ({"beat": 9}, "--beat")):
        before = len(one.transport.said)
        with pytest.raises(agent.Fault, match=match):
            one.run(once=True, **kw)
        assert len(one.transport.said) == before
    one.transport = lambda *a: (429, b'{"word": "wait", "seconds": 7}')
    assert one.run(passes=2) == 0 and clock.waits[0] >= 7
    assert one.state["fault"].startswith("the server asked a wait of 7 s")
    os.remove(one.path(agent.CREDENTIAL))
    assert one.run(once=True) == 1 and one.state["fault"].startswith("no credential could be read in")


def test_a_token_is_judged_by_a_read_before_any_lock_at_one_cost_for_a_tenant_known_or_not(alpha, clock,
                                                                                         monkeypatch):
    calls = []
    for name in ("token_good", "enrol", "attempt"):
        method = getattr(store.Store, name)
        monkeypatch.setattr(store.Store, name, lambda self, *a, _m=method, _n=name, **k: calls.append(_n) or _m(
            self, *a, **k))
    seen = []
    for tenant in (alpha["tenant"], "ef" * 16):
        calls.clear()
        got = raw(alpha["app"], "enrol", {"token": tenant + "." + "z" * 43, "name": "n.example", "system": "linux",
                                          "engine": "0.17.0"}, source="203.0.113.%d" % len(seen))
        seen.append((got.json(), list(calls)))
    assert seen[0] == seen[1] == ({"word": "refused"}, ["token_good", "attempt"])


def test_no_value_is_cut_the_stylesheet_s_rules_for_1280_and_390_wide():
    with open(os.path.join(ROOT, "raqib2", "server", "static", "console.css"), encoding="ascii") as handle:
        css = handle.read()
    for rule in ("repeat(auto-fit, minmax(min(100%, 24rem), 1fr))", "container-type: inline-size",
                 "@container (max-width: 30rem)", ".facts dd { margin: 0; min-width: 0; overflow-wrap: break-word;",
                 "main table { display: block; max-width: 100%; overflow-x: auto; }"):
        assert rule in css, rule
    assert "overflow-wrap: anywhere; }" not in css.split("/* cards and facts */")[1].split("/* forms */")[0]


# --- F8 (finding 16) --------------------------------------------------------------------------------------------------

def at_once(calls):
    out, threads = [None] * len(calls), []

    def go(i):
        for _ in range(200):
            try:
                out[i] = calls[i]()
                return
            except store.Conflict:
                continue
            except store.StoreError as exc:
                out[i] = exc
                return
    for i in range(len(calls)):
        threads.append(threading.Thread(target=go, args=(i,)))
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    return out


def test_two_enrolments_at_once_on_one_use_or_on_one_name_make_one(url, clock):
    with store.make(url) as s:
        tenant = store.new_tenant_id()
        s.tenant_add(tenant, "Alpha organisation", clock())
        one_use, four_uses = "a1" * 32, "a4" * 32
        s.token_add(tenant, one_use, web.written(clock.t + 60), 1, clock(), ("admin", "token"))
        s.token_add(tenant, four_uses, web.written(clock.t + 60), 4, clock(), ("admin", "token"))
        enrol = lambda token, name, i: lambda: s.enrol(tenant, token, name, "linux", "0.17.0", "%032x" % (i + 1),
                                                       "%064x" % (i + 1), clock(), ("enrolment", "enrolled"))
        got = at_once([enrol(one_use, "e%d.example" % i, i) for i in range(4)])
        assert None not in got, got
        assert len([g for g in got if isinstance(g, dict)]) == 1
        assert all(isinstance(g, store.Refused) for g in got if not isinstance(g, dict))
        got = at_once([enrol(four_uses, "same.example", 10 + i) for i in range(4)])
        assert len([g for g in got if isinstance(g, dict)]) == 1
        assert all(isinstance(g, store.Enrolled) for g in got if not isinstance(g, dict))
        assert sorted(t["used"] for t in s.tokens(tenant)) == [1, 1]


def test_the_agent_refuses_a_redirect_and_its_https_context_checks_the_server_s_name(monkeypatch):
    opened = []

    def found(self, request):
        opened.append(request.full_url)
        headers = email.message.Message()
        headers["Location"] = "http://127.0.0.1:9/elsewhere"
        response = urllib.response.addinfourl(io.BytesIO(b"{}"), headers, request.full_url, code=302)
        response.msg = "Found"
        return response
    monkeypatch.setattr(urllib.request.HTTPHandler, "http_open", found)
    send = agent.transport_for("http://127.0.0.1:8443")
    assert send("POST", "http://127.0.0.1:8443/api/v1/beat", {}, b"{}")[0] == 302 and len(opened) == 1
    made, real = [], ssl.create_default_context
    monkeypatch.setattr(ssl, "create_default_context", lambda cafile=None: made.append(real(cafile=cafile)) or made[-1])
    agent.transport_for("https://console.example")
    assert made[0].check_hostname is True and made[0].verify_mode == ssl.CERT_REQUIRED
