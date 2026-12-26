"""ADR-0004: enrolment, the ingest, silence as a finding and the agent's sending (E1 to E7). In process: the
console's app under starlette's test client, the agent given a transport that calls the app; no real port, no
skip. One clock, replaced: the console's web.now and the agent's now and sleep. Lines are written by the engine's
own writer into files made at run time. The scrypt parameters are replaced in their one named place."""

import ast
import base64
import hashlib
import json
import os
import re
import ssl
import stat

import pytest
from starlette.testclient import TestClient

import server_fixtures as fx
from raqib2 import agent, cli
from raqib2.server import api, store, web, words

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SERVER = "https://console.example"
START = "2026-11-28T10:00:00.000Z"
PASSWORD = "a long password of the tests"
TOKEN = re.compile(r'<code class="mono">([0-9a-f]{32}\.[A-Za-z0-9_-]+)</code>')
FORM = re.compile(r'name="form" value="([^"]+)"')


@pytest.fixture(autouse=True)
def fast_digests(monkeypatch):
    monkeypatch.setitem(web.SCRYPT, "n", 16)


class Clock:
    """The one clock of the console (web.now) and of the agent (agent.now, agent.sleep), replaced."""

    def __init__(self):
        self.t = web.seconds(START)
        self.waits = []

    def __call__(self):
        return web.written(self.t)

    def seconds(self):
        return self.t

    def sleep(self, seconds):
        self.waits.append(seconds)
        self.t += seconds


@pytest.fixture
def clock(monkeypatch):
    c = Clock()
    monkeypatch.setattr(web, "now", c)
    monkeypatch.setattr(agent, "now", c.seconds)
    monkeypatch.setattr(agent, "sleep", c.sleep)
    return c


@pytest.fixture(params=fx.PARAMS, ids=fx.IDS)
def url(request, tmp_path):
    yield from fx.database(request.param, tmp_path)


def page_client(application):
    return TestClient(application, base_url="http://console.example", follow_redirects=False)


def form_of(page):
    return FORM.search(page.text).group(1)


def sign_in(c, organisation, name):
    got = fx.signed_in(c, "%s@%s" % (name, store.suffix_of(organisation)), PASSWORD)   # ADR-0022: the name first
    assert got.status_code == 303, got.text
    return c


def add_account(s, tenant, name, role):
    salt = "0f" * web.SALT_BYTES
    s.account_add(tenant, name, role, web.kdf(), salt, web.password_digest(PASSWORD, salt), web.now(),
                  ("provider", words.record_account_added(name, role)))


def console_of(url_, organisation="Alpha organisation", admin="alpha-admin", state=None):
    s = store.make(url_)
    tenant = store.new_tenant_id()
    s.tenant_add(tenant, organisation, web.now())
    add_account(s, tenant, admin, "administrator")
    application = web.app(s, state=state)
    return s, tenant, application, sign_in(page_client(application), organisation, admin)


@pytest.fixture
def alpha(tmp_path, clock):
    s, tenant, application, c = console_of(fx.sqlite_url(tmp_path))
    yield {"store": s, "tenant": tenant, "app": application, "client": c, "tmp": tmp_path, "clock": clock}
    s.close()


def make_token(c, hours="", uses=""):
    got = c.post("/enrolment", data={"form": form_of(c.get("/enrolment")), "act": "make", "hours": hours,
                                     "uses": uses, "mine": PASSWORD})
    match = TOKEN.search(got.text)
    return got, match.group(1) if match else None


def wire(application, source="192.0.2.10", change=None, offline=None):
    """A transport that calls the app in process; change(path, given) alters a request on the way."""
    c = TestClient(application, base_url=SERVER, client=(source, 50000))
    said = []

    def send(method, address, headers, body, **bound):   # bound: ADR-0012's most and seconds, a request's own
        if offline is not None and offline[0]:
            raise ConnectionRefusedError("offline (a test)")
        given = json.loads(body)
        if change is not None:
            given = change(address.rsplit("/", 1)[-1], given)
            body = json.dumps(given).encode("ascii")
        got = c.request(method, address, headers=headers, content=body)
        said.append((address.rsplit("/", 1)[-1], given, got.status_code, got.text))
        return got.status_code, got.content
    send.said = said
    return send


def enrolled(tmp_path, application, token, name="alpha-laptop.example", **kw):
    home = str(tmp_path / ("agent-" + name))
    events = tmp_path / (name + ".jsonl")
    one = agent.Agent(home, transport=wire(application, **kw))
    one.enrol(SERVER, token, name=name, events=str(events))
    return one, events


def alarms(lines):
    """ADR-0009: of lines, those the server keeps whole - the agent's one judgement."""
    return [line for line in lines if agent.digest_entry(line) is None]


def write(events, clock, run, word="alpha", summary=None, count=1):
    """Lines of one run, written by the engine's own writer, appended to the endpoint's event file."""
    part = str(events) + "." + run
    wanted = [("watch", clock(), None)] + [
        ("finding", clock(), {"summary": summary or "%s finding summary %d" % (word, i), "path": "/srv/%s" % word})
        for i in range(count)] + [("hole", clock(), "%s hole detail" % word)]
    lines = fx.engine_lines(part, run, "%s-host.example" % word, 60.0, wanted)
    with open(str(events), "ab") as handle:
        handle.write(b"".join(line + b"\n" for line in lines))
    os.remove(part)
    return lines


def ticking(timer, clock, seconds):
    """The server's timer, a pass every TICK seconds of the replaced clock (A-6); the lines it wrote."""
    done = 0
    for _ in range(int(seconds // api.TICK)):
        clock.t += api.TICK
        done += timer.tick()
    clock.t += seconds % api.TICK
    return done


def raw(application, path, given, credential=None, source="192.0.2.10", **kw):
    c = TestClient(application, base_url=SERVER, client=(source, 50000))
    headers = dict(kw.pop("headers", {}))
    if credential is not None:
        headers["authorization"] = "Bearer " + credential
    content = kw.pop("content", None)
    if content is None:
        content = json.dumps(given).encode("ascii")
    return c.post("/api/v1/" + path, content=content, headers=headers, **kw)


# --- E2, E3, E7: enrol, send the engine's lines, see them on the Endpoint page -----------------------------------

def test_enrol_send_lines_the_engine_wrote_and_see_them_on_the_endpoint_page(url, tmp_path, clock):
    s, tenant, application, c = console_of(url)
    try:
        got, token = make_token(c)
        assert got.status_code == 200 and words.TOKEN_MADE in got.text and token.startswith(tenant + ".")
        listed = c.get("/enrolment").text
        assert words.token_left(1, 1) in listed and token not in listed   # shown once
        one, events = enrolled(tmp_path, application, token)
        if os.name != "nt":   # this system's own (ADR-0001 D-6): POSIX modes where the system has them
            for name in (agent.CREDENTIAL, agent.STATE):
                assert stat.S_IMODE(os.stat(one.path(name)).st_mode) == 0o600, name
        credential = one.credential()
        _t, cid, secret = credential.split(".")
        held = s.copy_rows(tenant, "credentials")
        assert held[0]["digest"] == store.digest_of(secret) and secret not in repr(held) and cid == held[0]["id"]
        assert [t["used"] for t in s.tokens(tenant)] == [1] and token.split(".")[1] not in repr(s.tokens(tenant))
        lines = write(events, clock, "alpha-run")
        assert one.run(once=True) == 0
        kept = s.events(tenant, endpoint="alpha-laptop.example")
        assert [r["line"] for r in kept] == alarms(lines) and [r["broken"] for r in kept] == [None] * len(alarms(lines))
        page = c.get("/endpoint?name=alpha-laptop.example").text
        assert "alpha finding summary 0" in page and "alpha hole detail" in page and words.CREDENTIAL_GOOD in page
        assert agent.system() in page and words.STATES["active"] in page
        # ADR-0010 decision 3: judged on every system (on Windows by the lists); nothing is said as not judged
        assert agent.PROTECTION_NOT_JUDGED not in page
        assert "alpha finding summary 0" in c.get("/findings").text
        record = [r["what"] for r in s.record(tenant)]
        assert any(w.startswith("enrolment token made: ") for w in record)
        assert words.record_enrolled("alpha-laptop.example", agent.system(), token and store.digest_of(
            token.split(".")[1])[:web.MARK]) in record
        clock.t += 5
        more = write(events, clock, "alpha-run-2", count=600)
        assert one.run(once=True) == 0
        assert [r["line"] for r in s.events(tenant, endpoint="alpha-laptop.example", limit=1000)] == alarms(lines + more)
        sizes = [len(given["lines"]) for path, given, _st, _t in one.transport.said if path == "lines"]
        assert max(sizes) <= api.LINES_MOST and sum(sizes) == len(lines) + len(more)
        assert s.endpoint(tenant, "alpha-laptop.example")["heard"] == clock()   # heard at every request
        code, said = agent.Agent(one.home).status()
        assert code == agent.ENGINE_NOT_KNOWN and said[0] == "enrolled to %s as alpha-laptop.example" % SERVER
        assert agent.NO_SERVICE in said   # ADR-0005 A-4: no service has written here: the engine not known to run
        assert said[1] == "last sent: %s" % agent.written(clock.t) and "lines waiting, at the last beat: 0" in said
        again = agent.Agent(str(tmp_path / "second"), transport=wire(application))
        with pytest.raises(agent.Fault, match="refused the enrolment: refused"):
            again.enrol(SERVER, token, name="second.example")   # its one use is taken
    finally:
        s.close()


def test_a_line_changed_on_the_way_shows_a_break(alpha, clock):
    c, s = alpha["client"], alpha["store"]
    _got, token = make_token(c)

    def change(path, given):
        if path == "lines":
            line = base64.b64decode(given["lines"][1])
            given["lines"][1] = base64.b64encode(line.replace(b"finding summary", b"changed summary")).decode()
        return given
    one, events = enrolled(alpha["tmp"], alpha["app"], token, change=change)
    write(events, clock, "alpha-run")
    assert one.run(once=True) == 0
    page = c.get("/endpoint?name=alpha-laptop.example").text
    assert "alpha changed summary 0" in page and words.STATES["break"] in page and words.endpoint_breaks(1) in page
    assert [r["broken"] for r in s.events(alpha["tenant"])] == [None, "names"]   # ADR-0009: the watch's line counted


# --- E4: silence as a finding, by the server's timer ------------------------------------------------------------

def test_an_endpoint_that_stops_is_a_silence_finding_once_and_heard_again_after(alpha, clock, monkeypatch):
    c, s, tenant = alpha["client"], alpha["store"], alpha["tenant"]
    _got, token = make_token(c)
    one, events = enrolled(alpha["tmp"], alpha["app"], token)
    write(events, clock, "alpha-run")
    assert one.run(once=True) == 0
    monkeypatch.setattr(store.Store, "provider_tenants", lambda self: pytest.fail("the provider's list"))
    timer = api.Timer(s)
    assert timer.tick() == 0
    assert ticking(timer, clock, 3 * 60) == 0
    clock.t += 1
    assert timer.tick() == 1 and timer.tick() == 0   # once for each silence
    found = s.findings(tenant)
    assert [(f["kind"], f["endpoint"], f["heard"], f["beat"]) for f in found] == [
        (store.SILENT, "alpha-laptop.example", web.written(clock.t - 181), 60)]
    assert words.fleet_silent(1, 1) in c.get("/fleet").text.replace("&#39;", "'")
    clock.t += 10
    assert one.run(once=True) == 0
    found = s.findings(tenant)
    assert [f["kind"] for f in found] == [store.SILENT, store.HEARD_AGAIN] and timer.tick() == 0
    assert found[1]["prev"] == found[0]["digest"] and json.loads(found[1]["line"])["prev"] == found[0]["digest"]
    page = c.get("/findings").text.replace("&#39;", "'")
    assert words.finding_kind(store.SILENT) in page and words.finding_kind(store.HEARD_AGAIN) in page
    assert "alpha finding summary 0" in page and words.SERVER_FINDINGS in page and words.ENGINE_FINDINGS in page
    assert ticking(timer, clock, 3 * 60 + 1) == 0
    assert ticking(timer, clock, 30) == 1 and [f["kind"] for f in s.findings(tenant)][-1] == store.SILENT
    assert words.finding_kind(store.SILENT) in c.get("/endpoint?name=alpha-laptop.example").text


def test_the_timer_walks_tenant_by_tenant_by_the_installation_s_method_alone(alpha, clock, monkeypatch):
    s = alpha["store"]
    others = [store.new_tenant_id() for _ in range(3)]
    for i, other in enumerate(others):
        s.tenant_add(other, "Organisation %d" % i, clock())
        s.endpoint_heard(other, "ep-%d.example" % i, "0.17.0", "p", [], clock(), beat=10)
    asked = []
    method = store.Stores.timer_tenants   # ADR-0023: the installation's walk, over its directory
    monkeypatch.setattr(store, "BATCH", 2)
    monkeypatch.setattr(store.Stores, "timer_tenants", lambda self, **k: asked.append(k) or method(self, **k))
    clock.t += 31
    assert api.Timer(s).tick() == 3 and len(asked) == 3 and asked[0]["after"] is None   # 4 tenants, 2 a batch
    assert asked[1]["after"] < asked[2]["after"]
    for i, other in enumerate(others):
        assert [(f["tenant"], f["endpoint"]) for f in s.findings(other)] == [(other, "ep-%d.example" % i)]
    assert s.findings(alpha["tenant"]) == []


# --- E1, E2, E6: one tenant's endpoint neither writes to nor learns of another's ---------------------------------

def test_an_endpoint_of_one_tenant_can_neither_write_to_nor_learn_of_another(url, tmp_path, clock):
    s, first, application, a = console_of(url)
    try:
        second = store.new_tenant_id()
        s.tenant_add(second, "Beta organisation", clock())
        add_account(s, second, "beta-admin", "administrator")
        b = sign_in(page_client(application), "Beta organisation", "beta-admin")
        _g, token_a = make_token(a)
        _g, token_b = make_token(b)
        one, events_a = enrolled(tmp_path, application, token_a)
        lines_a = write(events_a, clock, "alpha-run")
        assert one.run(once=True) == 0
        swapped = second + "." + token_a.split(".")[1]   # the first's random part under the second's id
        assert raw(application, "enrol", {"token": swapped, "name": "x.example", "system": "linux",
                                          "engine": "0.17.0"}).json() == {"word": "refused"}
        two, events_b = enrolled(tmp_path, application, token_b, name="beta-laptop.example")
        write(events_b, clock, one.state["cursor"]["run"], word="beta")
        two.open().close()
        two.state["cursor"]["run"] = one.state["cursor"]["run"]   # the first's run's id, sent by the second
        assert two.run(once=True) == 0
        cred_b = two.credential()
        forged = first + cred_b[32:]   # the second's credential under the first's id
        got = raw(application, "lines", {"run": "r", "from": 0, "lines": []}, forged, source="198.51.100.7")
        assert got.status_code == 401 and got.json() == {"word": "refused"}
        assert s.events(first) and [r["line"] for r in s.events(first)] == alarms(lines_a)
        assert all(r["tenant"] == second for r in s.events(second)) and len(s.events(second)) == 2
        marks_a = [first, "alpha-laptop.example", "alpha-host.example", "alpha finding summary", "alpha-run",
                   token_a.split(".")[1], one.credential().split(".")[2]]
        for _path, _given, _status, text in two.transport.said:
            assert [m for m in marks_a if m in text] == [], text
        for path in ("/fleet", "/findings", "/enrolment", "/record", "/endpoint?name=beta-laptop.example"):
            text = b.get(path).text
            assert [m for m in marks_a if m in text] == [], path
        assert b.get("/endpoint?name=alpha-laptop.example").status_code == 404
        assert s.run_count(second, "beta-laptop.example", one.state["cursor"]["run"]) == 3
        assert s.run_count(first, "alpha-laptop.example", one.state["cursor"]["run"]) == len(lines_a)
    finally:
        s.close()


# --- E1: one answer for a credential not known or not right, slowed by source ------------------------------------

def test_a_credential_not_known_and_one_not_right_have_one_answer_the_same_calls_and_are_slowed(alpha, clock,
                                                                                               monkeypatch):
    application = alpha["app"]
    _g, token = make_token(alpha["client"])
    one, _events = enrolled(alpha["tmp"], application, token)
    good = one.credential()
    tenant, cid, secret = good.split(".")
    calls = []
    for name in ("credential", "attempt", "heard", "tenant_named", "account"):
        method = getattr(store.Store, name)
        monkeypatch.setattr(store.Store, name, lambda self, *a, _m=method, _n=name, **k: calls.append(_n) or _m(
            self, *a, **k))
    seen = []
    for credential in ("%s.%s.%s" % (tenant, cid, "x" * 43), "%s.%s.%s" % (tenant, "ab" * 16, secret),
                       "%s.%s.%s" % ("cd" * 16, cid, secret)):
        calls.clear()
        got = raw(application, "beat", {}, credential, source="192.0.2.%d" % (len(seen) + 20))
        seen.append((got.status_code, got.json(), list(calls)))
    assert seen[0] == seen[1] == seen[2] == (401, {"word": "refused"}, ["credential", "attempt"])
    assert raw(application, "beat", {}, "not a credential").json() == {"word": "refused"}
    for i in range(web.FREE_ATTEMPTS - 1):
        assert raw(application, "beat", {}, "x").status_code == 401, i
    raw(application, "beat", {}, "x")
    waited = raw(application, "beat", {}, "x")
    assert waited.status_code == 429 and waited.json()["word"] == "wait" and waited.json()["seconds"] >= 1
    beat = {"engine": "0.17.0", "policy": "none"}
    assert raw(application, "beat", beat, good).status_code == 200   # A-1: a right credential never waits
    assert raw(application, "beat", beat, good, headers={"cookie": "raqib2_session=x"}).status_code == 200
    clock.t += web.ACCOUNT_WAIT_MOST + 1   # the names given (none here) wait across sources, never past 5 s
    assert raw(application, "beat", beat, None, headers={"cookie": alpha["client"].cookies.get(
        "raqib2_session") and "raqib2_session=" + alpha["client"].cookies.get("raqib2_session")},
        source="203.0.113.5").status_code == 401   # a session's cookie is no credential
    assert raw(application, "beat", beat, good, headers={"origin": "https://elsewhere.example"}).status_code == 200


# --- E2: the Enrolment page; a name enrolled is refused until its credential is withdrawn ------------------------

def test_the_enrolment_page_makes_lists_and_withdraws_tokens_within_their_bounds_in_the_record(alpha, clock):
    c, s, tenant = alpha["client"], alpha["store"], alpha["tenant"]
    got, token = make_token(c)
    row = s.tokens(tenant)[0]
    assert (row["uses"], row["ends"]) == (1, web.written(clock.t + 24 * 3600))
    for hours, uses in (("721", ""), ("0", ""), ("", "1001"), ("", "0"), ("x", "")):
        refused, none = make_token(c, hours, uses)
        assert refused.status_code == 400 and words.TOKEN_BOUNDS in refused.text and none is None, (hours, uses)
    most, long_token = make_token(c, "720", "1000")
    (row,) = [r for r in s.tokens(tenant) if r["digest"] == store.digest_of(long_token.split(".")[1])]
    assert most.status_code == 200 and (row["ends"], row["uses"]) == (web.written(clock.t + 720 * 3600), 1000)
    _g, short = make_token(c, "1", "")
    digests = {store.digest_of(t.split(".")[1]): t for t in (token, long_token, short)}
    withdraw = c.post("/enrolment", data={"form": form_of(c.get("/enrolment")), "act": "withdraw",
                                          "token": store.digest_of(long_token.split(".")[1])})
    assert withdraw.status_code == 200 and words.TOKEN_WITHDRAWN in withdraw.text
    assert words.TOKEN_STATES["withdrawn"] in withdraw.text
    again = c.post("/enrolment", data={"form": form_of(c.get("/enrolment")), "act": "withdraw",
                                       "token": store.digest_of(long_token.split(".")[1])})
    assert again.status_code == 400 and words.TOKEN_NOT_HELD in again.text
    clock.t += 3601
    c = sign_in(page_client(alpha["app"]), "Alpha organisation", "alpha-admin")
    assert words.TOKEN_STATES["ended"] in c.get("/enrolment").text
    for given in (long_token, short):
        with pytest.raises(agent.Fault, match="refused"):
            enrolled(alpha["tmp"], alpha["app"], given, name="n%d.example" % len(given))
    record = [r["what"] for r in s.record(tenant)]
    assert len([w for w in record if w.startswith("enrolment token made")]) == 3
    assert words.record_token_withdrawn(store.digest_of(long_token.split(".")[1])[:web.MARK]) in record
    assert not [t for t in digests.values() if t.split(".")[1] in repr(s.tokens(tenant)) + repr(s.record(tenant))]
    add_account(s, tenant, "alpha-analyst", "analyst")
    analyst = sign_in(page_client(alpha["app"]), "Alpha organisation", "alpha-analyst")
    page = analyst.get("/enrolment")
    assert words.ENROLMENT_READ_ONLY in page.text and words.MAKE not in page.text
    assert analyst.post("/enrolment", data={"form": form_of(page), "act": "make"}).status_code == 403


def test_a_name_enrolled_is_refused_until_an_administrator_withdraws_its_credential(alpha, clock):
    c, s, tenant = alpha["client"], alpha["store"], alpha["tenant"]
    _g, token = make_token(c, uses="3")
    one, events = enrolled(alpha["tmp"], alpha["app"], token)
    with pytest.raises(agent.Fault, match="enrolled in the organisation already - perhaps by an earlier try"):
        agent.Agent(str(alpha["tmp"] / "other"), transport=wire(alpha["app"])).enrol(
            SERVER, token, name="alpha-laptop.example")
    page = c.get("/endpoint?name=alpha-laptop.example")
    done = c.post("/endpoint?name=alpha-laptop.example", data={"form": form_of(page)})
    assert done.status_code == 200 and words.CREDENTIAL_WITHDRAWN in done.text
    assert fx.told(words.credential_withdrawn_at, clock()) in done.text
    assert words.record_credential_withdrawn("alpha-laptop.example") in [r["what"] for r in s.record(tenant)]
    write(events, clock, "alpha-run")
    assert one.run(once=True) == 3
    code, said = agent.Agent(one.home).status()
    assert code == 3 and said[0].startswith(agent.NOT_ENROLLED)
    assert cli.main(["agent", "status", "--home", one.home]) == 3
    with pytest.raises(agent.Fault, match=agent.NOT_ENROLLED):
        agent.Agent(one.home).run(once=True)
    again = agent.Agent(str(alpha["tmp"] / "again"), transport=wire(alpha["app"]))
    assert again.enrol(SERVER, token, name="alpha-laptop.example", events=str(events)) == "alpha-laptop.example"
    assert again.run(once=True) == 0 and len(s.events(tenant)) == 2
    assert c.post("/endpoint?name=alpha-laptop.example", data={"form": form_of(page)}).status_code == 200


# --- E3, E6: the bounds -------------------------------------------------------------------------------------------

def test_the_api_s_bounds_and_its_answers_each_a_word_of_its_own(alpha, clock, monkeypatch):
    application = alpha["app"]
    _g, token = make_token(alpha["client"])
    one, _events = enrolled(alpha["tmp"], application, token)
    good = one.credential()
    heard = []

    def answer(path, given=None, **kw):
        got = raw(application, path, given, good, **kw)
        assert got.headers["content-type"].startswith("application/json") and "word" in got.json(), path
        return got.status_code, got.json()
    beat = {"engine": "0.17.0", "policy": "none"}
    big = b"x" * (api.BODY_MOST + 1)
    clock.t += 1
    assert answer("lines", content=big) == (413, {"word": "too large", "most_bytes": api.BODY_MOST,
                                                  "most_lines": api.LINES_MOST})
    heard.append(alpha["store"].endpoint(alpha["tenant"], "alpha-laptop.example")["heard"])
    assert heard == [clock()]   # heard, though its body was refused unread
    assert answer("lines", content=iter([b"x" * 65536] * 17))[0] == 413   # no length said: bounded as it streams
    assert answer("beat", content=b"x" * (api.SMALL_MOST + api.IDENTITY_BYTES + 1))[0] == 413   # ADR-0007 A-4
    assert answer("lines", {"run": "r", "from": 0, "lines": ["eA=="] * (api.LINES_MOST + 1)})[0] == 413
    for wrong in ({"run": "r" * 65, "from": 0, "lines": []}, {"run": "r", "from": -1, "lines": []},
                  {"run": "r", "from": True, "lines": []}, {"run": "r", "from": 0, "lines": ["not base64!"]},
                  {"run": "r", "from": 0, "lines": [{"too long": 5}]}, {"run": "r", "from": 0, "lines": "x"}):
        got = answer("lines", wrong)
        assert got[0] == 400 and got[1]["word"] == "not understood", wrong
    clock.t += 1
    for wrong in ({"beat": 9}, {"beat": 3601}, {"beat": "60"}, {"blind": ["x"] * 65}, {"blind": [""]},
                  {"gaps": [{"kind": "lost", "detail": "x"}]}, {"gaps": [{"kind": "gone", "detail": "x" * 1000}]},
                  {"engine": "e" * 65}, {"policy": "p\n"}, {"waiting": -1}):
        assert answer("beat", dict(beat, **wrong))[0] == 400, wrong
    clock.t += 1
    for edge in (10, 3600):
        assert answer("beat", dict(beat, beat=edge)) == (200, {"word": "heard", "beat": edge, "gaps": 0})
    assert answer("beat", content=b"[1]")[0] == 400 and answer("beat", content=b"{")[0] == 400
    assert answer("beat", content=b"[" * 60000)[0] == 400
    enrol = {"token": token, "system": "linux", "engine": "0.17.0"}
    for name in ("", "n" * (store.NAME + 1), "tab\there.example"):
        assert raw(application, "enrol", dict(enrol, name=name)).json() == {"word": "not understood"}, name
    assert answer("none") == (404, {"word": "not found"})
    got = TestClient(application, base_url=SERVER).get("/api/v1/lines")
    assert got.status_code == 405 and got.json() == {"word": "not a method this address takes"}
    clock.t += 1
    for i in range(api.RATE):
        assert answer("beat", beat)[0] == 200, i
    waited = answer("beat", beat)
    assert waited == (429, {"word": "wait", "seconds": 1})
    clock.t += 1
    assert answer("beat", beat)[0] == 200


# --- E3, E5: the cursor follows the server's word; gaps; offline it waits and loses nothing ------------------------

def test_the_agent_s_cursor_follows_the_server_s_count_and_sends_less_when_told(alpha, clock, monkeypatch):
    s, tenant = alpha["store"], alpha["tenant"]
    _g, token = make_token(alpha["client"])
    one, events = enrolled(alpha["tmp"], alpha["app"], token)
    lines = write(events, clock, "alpha-run", count=4)
    take = store.Store.take_run
    busy = [3]

    def once_busy(self, tenant_, endpoint, run, start, line, received, gap=None, credential=None, counted=None):
        if start == busy[0]:
            busy[0] = None
            raise store.Conflict("busy (a test)")
        return take(self, tenant_, endpoint, run, start, line, received, gap=gap, credential=credential, counted=counted)
    monkeypatch.setattr(store.Store, "take_run", once_busy)
    assert one.run(once=True) == 0
    answers = [given for path, given, _s, _t in one.transport.said if path == "lines"]
    assert [a["from"] for a in answers] == [0, 3] and one.state["cursor"]["count"] == len(lines)
    first = [json.loads(text) for path, _g, _s, text in one.transport.said if path == "lines"][0]
    assert first["answers"][-1] == {"answer": "again"} and first["count"] == 3
    # the server holds less than the agent: its RUNS rows lost, its heads kept - ADR-0009 C-2: the one way to the
    # marking of a head whose agent run began again (store.BEGUN_AGAIN), held by the one "again" below
    fx.tamper(fx.sqlite_url(alpha["tmp"]), lambda st: st.delete(st.RUNS))
    assert {row["run"] for row in s.copy_rows(tenant, "chains")} == {one.state["cursor"]["run"]}
    more = write(events, clock, "alpha-run-2")
    monkeypatch.setattr(api, "LINES_MOST", 2)
    assert one.run(once=True) == 0
    sent = [(given, status) for path, given, status, _t in one.transport.said if path == "lines"][2:]
    assert [(g["from"], st) for g, st in sent[:3]] == [(len(lines), 413), (len(lines), 200), (0, 200)]
    assert max(len(g["lines"]) for g, _st in sent[1:]) <= 2   # told, it sends less; moved, it goes back
    kept = s.events(tenant)
    assert [r["line"] for r in kept if r["broken"] != "again"] == alarms(lines + more)   # nothing twice, nothing lost
    assert [r["broken"] for r in kept].count("again") == 1   # ADR-0009 A-1: the run sent again, once
    assert one.state["cursor"]["count"] == len(lines + more) == s.run_count(tenant, "alpha-laptop.example",
                                                                             one.state["cursor"]["run"])


def test_a_file_cut_short_replaced_or_gone_is_a_gap_said_with_the_beat(alpha, clock):
    c, s, tenant = alpha["client"], alpha["store"], alpha["tenant"]
    _g, token = make_token(c)
    one, events = enrolled(alpha["tmp"], alpha["app"], token)
    write(events, clock, "alpha-run")
    assert one.run(once=True) == 0
    with open(str(events), "r+b") as handle:
        handle.truncate(10)
    assert one.run(once=True) == 0
    other = alpha["tmp"] / "other.jsonl"
    lines = write(other, clock, "alpha-run-2")
    os.replace(str(other), str(events))
    assert one.run(once=True) == 0
    os.remove(str(events))
    assert one.run(once=True) == 0 and one.run(once=True) == 0
    gaps = [f["detail"] for f in s.findings(tenant) if f["kind"] == store.GAP]
    assert [g.split(":")[0] for g in gaps] == ["cut short", "replaced", "not there", "gone"]   # A-2
    assert [r["line"] for r in s.events(tenant)][-len(alarms(lines)):] == alarms(lines)
    page = c.get("/findings").text
    assert words.finding_kind(store.GAP) in page and "cut short: the engine" in page
    assert one.state["gaps"] == []


def test_a_line_longer_than_one_request_carries_is_a_gap_of_its_own_and_passed(alpha, clock, monkeypatch):
    s, tenant = alpha["store"], alpha["tenant"]
    _g, token = make_token(alpha["client"])
    one, events = enrolled(alpha["tmp"], alpha["app"], token)
    monkeypatch.setattr(agent, "LINE_MOST", 2000)
    monkeypatch.setattr(api, "LINE_CARRIED", 2000)
    long_line = b'{"made up": "' + b"y" * 5000 + b'"}'
    with open(str(events), "ab") as handle:
        handle.write(long_line + b"\n")
    lines = write(events, clock, "alpha-run")
    assert one.run(once=True) == 0
    assert [r["line"] for r in s.events(tenant)] == alarms(lines)
    (gap,) = s.findings(tenant)
    assert gap["kind"] == store.GAP and gap["detail"] == words.gap_too_long(len(long_line),
                                                                           hashlib.sha256(long_line).hexdigest())


def test_offline_the_agent_waits_a_growing_wait_with_a_random_part_and_loses_nothing(alpha, clock):
    s, tenant = alpha["store"], alpha["tenant"]
    _g, token = make_token(alpha["client"])
    offline = [False]
    one, events = enrolled(alpha["tmp"], alpha["app"], token, offline=offline)
    one.most_lines = 2
    lines = write(events, clock, "alpha-run", count=5)
    offline[0] = True
    assert one.run(passes=9) == 0
    assert s.events(tenant) == [] and "could not be reached (ConnectionRefusedError)" in one.state["fault"]
    for i, waited in enumerate(clock.waits):
        most = min(agent.WAIT_MOST, agent.WAIT_FIRST * 2 ** i)
        assert most / 2 <= waited <= most, (i, waited)
    assert clock.waits[-1] > agent.WAIT_MOST / 2 and len(set(clock.waits)) == len(clock.waits)
    assert "last fault: the server could not be reached" in "\n".join(agent.Agent(one.home).status()[1])
    offline[0] = False
    assert one.run(once=True) == 0 and [r["line"] for r in s.events(tenant)] == alarms(lines)
    assert max(len(g["lines"]) for p, g, _s, _t in one.transport.said if p == "lines") <= 2
    assert one.state["fault"] is None


# --- E5, E1: the wire, the command, standard library alone ------------------------------------------------------

def test_the_agent_sends_to_https_alone_and_plain_http_to_a_loopback_address(monkeypatch, tmp_path):
    for good in ("https://console.example", "https://console.example:8443/", "http://127.0.0.1:8443",
                 "http://[::1]:8443"):
        assert agent.server_url(good) == good.rstrip("/")
    for wrong in ("http://console.example", "http://192.0.2.10:80", "ftp://console.example",
                  "".join(("https", ":/", "/someone", chr(64), "console.example")), "https://console.example/path", "https://console.example?a",
                  "console.example", ""):
        with pytest.raises(agent.Fault):
            agent.server_url(wrong)
    made = []
    real = ssl.create_default_context
    monkeypatch.setattr(ssl, "create_default_context", lambda cafile=None: made.append(cafile) or real())
    agent.transport_for("https://console.example", ca="the-ca.pem")
    assert made == ["the-ca.pem"]
    home = str(tmp_path / "h")
    assert cli.main(["agent", "enrol", "--server", "http://console.example", "--token", "t", "--home", home]) == 2
    assert cli.main(["agent", "status", "--home", home]) == 2
    assert cli.main(["agent", "run", "--once", "--home", home]) == 2
    assert cli.main(["agent", "run", "--beat", "5", "--home", home]) == 2
    assert not os.path.exists(home)


@pytest.mark.parametrize("system", [None, "nt"], ids=["this-system", "windows"])
def test_the_status_is_read_from_the_state_file_alone(alpha, clock, capsys, monkeypatch, system):
    if system is not None:   # ADR-0001 D-6: Windows, as the agent reads its system, read on every system
        from test_winlist import windows_seams
        if os.name != "nt":   # ADR-0010 decision 3: the lists it reads, a cut folder's (Windows reads its own)
            windows_seams(monkeypatch)
    _g, token = make_token(alpha["client"])
    one, events = enrolled(alpha["tmp"], alpha["app"], token)
    write(events, clock, "alpha-run", count=2)
    assert one.run(once=True) == 0
    with open(str(events), "ab") as handle:
        handle.write(b"a line not yet sent\n")
    capsys.readouterr()
    assert cli.main(["agent", "status", "--home", one.home]) == agent.ENGINE_NOT_KNOWN   # ADR-0005 A-4: no service
    said = capsys.readouterr().out.splitlines()
    assert said[0] == "enrolled to %s as alpha-laptop.example" % SERVER
    assert said[2] == "the server's last answer: 200 heard at %s" % clock() and "last fault: none" in said
    # judged: nothing is said of a protection not judged (ADR-0010). D-11, read on GitHub's Windows: where the
    # interpreter is not the bundle's own (a test's never is), status says so in a last line of its own
    other = agent.interpreter_words() if agent.SYSTEM == "nt" else None
    last = ["raqib2 agent status: %s" % other] if other else []
    assert said[len(said) - len(last) - 1] == agent.NO_SERVICE and said[len(said) - len(last):] == last


def test_the_api_binds_in_one_function_the_timer_alone_walks_tenants_and_neither_reads_a_clock():
    with open(os.path.join(ROOT, "raqib2", "server", "api.py"), encoding="ascii") as handle:
        tree = ast.parse(handle.read())
    methods = {n for n, v in vars(store.Store).items() if callable(v) and not n.startswith("_")}
    alone = {n for n, v in vars(store.Stores).items() if callable(v) and not n.startswith("_")} - methods
    ours = []   # ADR-0024 F-9 (T-6): the calls of what the installation's own class alone has
    found = []
    for function in [n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)]:
        for node in ast.walk(function):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr in methods:
                found.append((function.name, ast.unparse(node.func.value), node.func.attr,
                              ast.unparse(node.args[0]) if node.args else None))
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr in alone and (
                    ast.unparse(node.func.value) == "self.store"):
                ours.append((function.name, node.func.attr))
    assert set(ours) == {("stores_tick", m) for m in ("sweep", "removed_let_go", "recheck", "owed_write",
                                                      "codes_stood")} | {   # E-1: the timer's look at open codes
        ("passed_said", "customer"), ("passed_said", "finding"), ("passed_said", "finding_ended"),
        ("unpassed_held", "installation_findings")}, ours
    assert found and {owner for _f, owner, _m, _a in found} == {"self.store"}
    for function, _owner, method, first in found:
        if method in store.INSTALLATION:
            assert (function, method) in {("refused", "attempt"), ("tick", "timer_tenants"),
                                        ("tick", "operator_factor_pending_clear"),   # ADR-0008 A-5
                                        ("stores_tick", "installation_record_add"),   # ADR-0023
                                        ("passed_said", "installation_record_add")}, (function, method)   # decision 6
        elif function in ("bind", "enrol", "tick", "tenant_pass", "bundle_of", "script_of", "fetch"):   # ADR-0007
            assert first == "tenant", (function, method)
        else:
            assert first == "seat.tenant", (function, method, first)
    assert {m for f, _o, m, _a in found if f == "bind"} == {"credential", "heard"}
    assert {m for f, _o, m, _a in found if f == "bundle_of"} == {"token_good"}   # A-7: and fetch() counts it
    assert {m for f, _o, m, _a in found if f == "script_of"} == {"machine_token"}
    assert {m for f, _o, m, _a in found if f == "fetch"} == {"token_fetched"}
    for name in ("web.py", "copy.py"):
        with open(os.path.join(ROOT, "raqib2", "server", name), encoding="ascii") as handle:
            assert "timer_tenants" not in handle.read(), name
    clocks = [n for n in ast.walk(tree) if isinstance(n, ast.Attribute) and n.attr in (
        "now", "utcnow", "time", "monotonic", "today", "sleep")]
    assert clocks and all(ast.unparse(n) == "web.now" for n in clocks)
    with open(os.path.join(ROOT, "raqib2", "agent.py"), encoding="ascii") as handle:
        tree = ast.parse(handle.read())
    reads = [(f.name, n.attr) for f in ast.walk(tree) if isinstance(f, ast.FunctionDef) for n in ast.walk(f)
             if isinstance(n, ast.Attribute) and n.attr in ("time", "monotonic", "sleep", "perf_counter")]
    assert reads == [("now", "time"), ("sleep", "sleep"), ("mono", "monotonic")]   # ADR-0012: a request's bound
    # ADR-0010 decision 3: of ours it imports the judge of lists alone (raqib2/winlist.py), which imports nothing of
    # ours: nothing of the engine or of the server
    ours = [(n.module, [a.name for a in n.names]) for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)
            and (n.module or "").startswith("raqib")]
    # Windows' adapters (ADR-0010 dec. 7); ADR-0021: the collection's own, of stdlib; ADR-0028 D-2: the one
    # bound of a call's connection, of io and socket alone, which reads no clock
    assert ours == [("raqib2", ["collection", "onebound", "winlist", "winnet"])]
    with open(os.path.join(ROOT, "raqib2", "onebound.py"), encoding="ascii") as handle:
        bound = ast.parse(handle.read())
    assert [[a.name for a in n.names] for n in ast.walk(bound) if isinstance(n, ast.Import)] == [
        ["io"], ["socket"]]
    assert not [n for n in ast.walk(bound) if isinstance(n, ast.Attribute) and n.attr in (
        "now", "time", "monotonic", "sleep", "perf_counter")]
    others = []
    for name in ("winlist.py", "winnet.py", "onebound.py"):
        with open(os.path.join(ROOT, "raqib2", name), encoding="ascii") as handle:
            others.append(ast.parse(handle.read()))
        assert not [n for n in ast.walk(others[-1]) if isinstance(n, ast.ImportFrom) and (n.module or "").startswith(
            "raqib")]
    for one in [tree] + others:
        assert not [a.name for n in ast.walk(one) if isinstance(n, ast.Import) for a in n.names
                    if a.name.startswith(("raqib", "raqib2"))]   # finding 16: a plain import of either, caught too
        assert not [n for n in ast.walk(one) if isinstance(n, ast.Constant) and isinstance(n.value, str)
                    and n.value.startswith("raqib2.server")]
    assert not [n for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, str)
                and n.value.startswith("raqib2.server")]


def test_the_script_for_a_look_by_hand_appends_lines_the_agent_sends(alpha, clock):
    import engine_lines_by_hand
    _g, token = make_token(alpha["client"])
    one, events = enrolled(alpha["tmp"], alpha["app"], token)
    assert engine_lines_by_hand.main(["--events", str(events), "--run", "run-1", "--findings", "2"]) == 0
    assert engine_lines_by_hand.main(["--events", str(events), "--run", "run-2"]) == 0
    assert one.run(once=True) == 0
    kept = alpha["store"].events(alpha["tenant"])
    sent = alarms(events.read_bytes().splitlines())
    assert [r["line"] for r in kept] == sent and 0 < len(sent) < 4 + 3 and [r["broken"] for r in kept] == [None] * len(sent)
    assert "a made-up finding 2 of run-1" in alpha["client"].get("/endpoint?name=alpha-laptop.example").text
