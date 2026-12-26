"""ADR-0020 (P7.1): a program reads the console - reading tokens, and the API they read under /api/read/v1/.

The tests' main claims of the ADR's "For the builder", each failing if false; on SQLite and on each database
RAQIB2_TEST_DATABASES names. The app runs in process under starlette's test client; one test serves it over TLS on
the loopback to a client of the standard library, with a certificate made for the test (decision 21). Two
organisations alike - the same endpoint's name, rule, program, order numbers and case - and one's answers held the
same before and after the other is filled (decision 8)."""

import ast
import datetime
import hashlib
import ipaddress
import json
import logging
import os
import re
import socket
import ssl
import threading
import urllib.error
import urllib.request

import pytest
import uvicorn
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import NameOID
from starlette.testclient import TestClient

import needs
import server_fixtures as fx
from raqib2.server import api, copy, reading, store, web, words
from test_server_web import (FACTOR_KEY, PASSWORD, add_account, clock, fast_digests, fill, first_run,  # noqa: F401
                             form_of, made, sign_in)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
READING_PY = os.path.join(ROOT, "raqib2", "server", "reading.py")
README = os.path.join(ROOT, "README.md")
HTTPS = "https://console.example"
ENDPOINT = "same-endpoint.example"
TOKEN_SEEN = re.compile(r"raqib2-read\.[0-9a-f]{32}\.[0-9a-f]{32}\.[A-Za-z0-9_-]{43}")


@pytest.fixture(params=fx.PARAMS, ids=fx.IDS)
def url(request, tmp_path):
    yield from fx.database(request.param, tmp_path)


def api_client(application, source=None):
    return TestClient(application, base_url=HTTPS, follow_redirects=False,
                      **({"client": (source, 50000)} if source else {}))


def made_token(s, tenant, name="puller", kinds=store.READ_KINDS, quiet=24, days=90, who="alpha-admin"):
    token, id, digest = reading.made_token(tenant)
    at = web.now()
    ends = web.written(web.seconds(at) + days * 86400)
    s.read_token_add(tenant, id, digest, name, who, at, ends, list(kinds), quiet,
                     (who, words.record_read_made(name, id, ends, kinds, quiet)))
    return token, id


def bearer(token):
    return {"authorization": "Bearer " + token}


def filled_alike(s, tenant, tmp_path, extra=0):
    """One organisation's endpoint, its lines (a finding, a hole, a break), a finding of the server's own and a case
    - the same names in every organisation; extra: that many more findings, so that numbers past the other's are
    held."""
    at = web.now()
    fill(s, tenant, tmp_path, "same", at, endpoint=ENDPOINT, path="/srv/same-secret-path")
    s.gap_add(tenant, ENDPOINT, "same gap detail", at)
    number = s.case_make(tenant, "same case", at, "same-admin", lambda n: words.record_case_made(n, "same case"))
    s.case_note(tenant, number, "same note", at, "same-admin", lambda n, d: "noted in the case %d" % number)
    if extra:
        lines = fx.engine_lines(tmp_path / "extra.jsonl", "extra-run", "same-host.example", 60.0, [
            ("finding", at, {"summary": "extra %d" % i, "path": "/srv/extra", "rule": "SAME-RULE"})
            for i in range(extra)])
        for line in lines:
            s.take(tenant, ENDPOINT, line, at)


def two(url):
    s = store.make(url)
    a, b = store.new_tenant_id(), store.new_tenant_id()
    s.tenant_add(a, "Alpha organisation", web.now())
    s.tenant_add(b, "Beta organisation", web.now())
    return s, a, b


def asked(c, token, kind, body=None, number=None, **kw):
    if number is not None:
        return c.get(reading.PREFIX + "%s/%d" % (kind, number), headers=bearer(token), **kw)
    return c.post(reading.PREFIX + kind, content=json.dumps(body or {}), headers=dict(
        bearer(token), **{"content-type": "application/json"}), **kw)


def everything_read(c, token):
    """Every kind's answer to the token: one of each by its number, and each list."""
    got = {}
    for kind in reading.ONE:
        for n in (1, 2, 3):
            r = asked(c, token, kind, number=n)
            got["%s/%d" % (kind, n)] = (r.status_code, r.json())
    for kind, body in (("alarms", {}), ("findings", {}), ("endpoints", {}), ("cases", {}),
                       ("timeline", {"endpoint": ENDPOINT}), ("reports", {"report": "alarms"})):
        r = asked(c, token, kind, body)
        got[kind] = (r.status_code, r.json())
    return got


def no_null(value):
    if value is None:
        return False
    if isinstance(value, dict):
        return all(no_null(v) for v in value.values())
    if isinstance(value, list):
        return all(no_null(v) for v in value)
    return True


def tables_held(s):
    """Every row of every table of the store, as held."""
    held = {}   # ADR-0023: the directory's, then each customer's own store's
    for one, tables in [(s._directory, store.directory_metadata.sorted_tables)] + [
            (fx.store_of(s, t), store.metadata.sorted_tables) for t in s.provider_tenants()]:
        with one._read() as c:
            for t in tables:
                held.setdefault(t.name, []).extend(repr(tuple(r)) for r in c.execute(store.select(t)))
    return {name: sorted(rows) for name, rows in held.items()}


# --- decision 8: one tenant first ----------------------------------------------------------------------------------

def test_a_token_reads_its_own_organisation_alone_and_another_s_number_is_not_held_by_the_same_words_and_calls(
        url, tmp_path, clock):
    s, a, b = two(url)
    try:
        c = api_client(web.app(s, factor_key=FACTOR_KEY))
        token, _id = made_token(s, a)
        filled_alike(s, a, tmp_path)
        before = everything_read(c, token)
        assert before["alarms"][0] == 200 and before["alarms"][1]["rows"]
        assert all(r["endpoint"] == ENDPOINT for r in before["alarms"][1]["rows"])
        filled_alike(s, b, tmp_path, extra=5)   # the same names, rules, numbers and case, and more numbers
        assert everything_read(c, token) == before
        held_by_b = max(e["seq"] for e in s.events(b, limit=store.BATCH))
        assert held_by_b > max(e["seq"] for e in s.events(a, limit=store.BATCH))
        calls = []
        for name in ("read_token", "read_token_failed", "read_hour", "read_counted", "alarm_one"):
            real = getattr(s, name)
            setattr(s, name, lambda *a_, _real=real, _name=name, **k: (calls.append(_name), _real(*a_, **k))[1])
        theirs = asked(c, token, "alarms", number=held_by_b)
        seen, calls[:] = list(calls), []
        nobody = asked(c, token, "alarms", number=10 ** 15)
        assert theirs.status_code == nobody.status_code == 404 and theirs.content == nobody.content
        assert seen == calls and theirs.json() == {"error": "not held", "say": words.READ_ERRORS["not held"][1]}
        assert b not in theirs.text and "Beta" not in theirs.text
    finally:
        s.close()


def test_no_query_header_or_body_field_changes_the_organisation_read(url, tmp_path, clock):
    s, a, b = two(url)
    try:
        c = api_client(web.app(s, factor_key=FACTOR_KEY))
        token, _id = made_token(s, a)
        filled_alike(s, a, tmp_path)
        filled_alike(s, b, tmp_path, extra=3)
        plain = asked(c, token, "alarms")
        for headers in ({"x-tenant": b}, {"x-forwarded-for": "192.0.2.9"}, {"host": "beta.example"},
                        {"cookie": "raqib2_session=%s.%s" % (b, "x" * 43)}):
            got = c.post(reading.PREFIX + "alarms", content="{}", headers=dict(bearer(token), **headers))
            assert got.status_code == 200 and got.json()["rows"] == plain.json()["rows"]
        for body in ({"tenant": b}, {"organisation": "Beta organisation"}, {"endpoint": ENDPOINT, "tenant": b}):
            got = asked(c, token, "alarms", body)
            assert got.status_code == 400 and got.json()["error"] == "value" and b not in got.text
        got = c.post(reading.PREFIX + "alarms?tenant=" + b, content="{}", headers=bearer(token))
        assert got.status_code == 400 and got.json()["error"] == "query" and b not in got.text
    finally:
        s.close()


# --- decisions 1, 4, 18: made on the page, shown once, kept as a digest ---------------------------------------------

@pytest.fixture
def alpha(tmp_path, clock):
    s, code, application = made(fx.sqlite_url(tmp_path))
    c = TestClient(application, base_url="http://console.example", follow_redirects=False)
    assert first_run(c, code).status_code == 200
    assert sign_in(c, "Alpha organisation", "alpha-admin").status_code == 303
    yield {"store": s, "client": c, "app": application, "tenant": s.tenant_named("Alpha organisation"),
           "tmp": tmp_path}
    s.close()


def made_on_page(c, name="siem puller", days="30", kinds=("alarms", "findings"), quiet="6", unset=False,
                 mine=PASSWORD):
    data = {"form": form_of(c.get("/settings")), "act": "read_make", "name": name, "days": days, "quiet": quiet,
            "mine": mine}
    data.update({"kind_" + k: "yes" for k in kinds})
    if unset:
        data["unset"] = "yes"
    return c.post("/settings", data=data)


def test_an_administrator_makes_a_token_by_a_guarded_act_shown_once_and_ends_it_at_once(alpha):
    c, s, tenant = alpha["client"], alpha["store"], alpha["tenant"]
    assert made_on_page(c, mine="not the password").status_code == 403
    for refused, said in ((dict(quiet="", unset=False), words.READ_QUIET_WRONG),
                          (dict(quiet="6", unset=True), words.READ_QUIET_WRONG),
                          (dict(kinds=()), words.READ_KINDS_WRONG), (dict(name=" spaced"), words.READ_NAME_WRONG),
                          (dict(days="367"), words.READ_DAYS_WRONG), (dict(quiet="8785"), words.READ_QUIET_WRONG)):
        got = made_on_page(c, **refused)
        assert got.status_code == 400 and said.replace("'", "&#39;") in got.text
    assert s.read_tokens(tenant, web.now()) == []
    page = made_on_page(c)
    assert page.status_code == 200 and page.headers["cache-control"] == "no-store"
    (token,) = TOKEN_SEEN.findall(page.text)
    secret = token.rsplit(".", 1)[1]
    (row,) = s.read_tokens(tenant, web.now())
    assert row["digest"] == hashlib.sha256(secret.encode("ascii")).hexdigest() and row["quiet"] == 6
    assert row["kinds"] == "alarms,findings" and row["maker"] == "alpha-admin"
    assert secret not in c.get("/settings").text and row["id"] in c.get("/settings").text
    made_line = s.record(tenant, newest=True, limit=1)[0]["what"]
    assert made_line.startswith("made the reading token siem puller (id %s)" % row["id"]) and secret not in made_line
    assert made_on_page(c, name="SIEM PULLER").status_code == 400   # one among the live, whatever its case
    unset = made_on_page(c, name="no reader", quiet="", unset=True)
    assert unset.status_code == 200 and words.read_quiet_said(None) in c.get("/settings").text
    reader = api_client(alpha["app"])
    assert asked(reader, token, "alarms").status_code == 200
    ended = c.post("/settings", data={"form": form_of(c.get("/settings")), "act": "read_end", "token": row["id"]})
    assert ended.status_code == 200 and words.READ_ENDED_NOW in ended.text
    assert asked(reader, token, "alarms").status_code == 401   # at once
    assert s.record(tenant, newest=True, limit=1)[0]["what"] == words.record_read_ended("siem puller", row["id"], [
        next(r for r in s.read_tokens(tenant, web.now()) if r["id"] == row["id"])["hour"]])   # A-6: at its end
    assert made_on_page(c, name="siem puller").status_code == 200   # its name is free once it is ended
    add_account(s, tenant, "alpha-analyst", "analyst")
    other = TestClient(alpha["app"], base_url="http://console.example", follow_redirects=False)
    assert sign_in(other, "Alpha organisation", "alpha-analyst").status_code == 303
    assert made_on_page(other).status_code == 403 and "read_make" not in other.get("/settings").text


def test_the_21st_live_token_is_refused_and_an_ended_one_or_one_past_its_end_is_refused_at_once(url, clock):
    s = store.make(url)
    try:
        tenant = store.new_tenant_id()
        s.tenant_add(tenant, "Alpha organisation", web.now())
        c = api_client(web.app(s, factor_key=FACTOR_KEY))
        tokens = [made_token(s, tenant, name="reader %d" % i, days=1 if i == 0 else 90)
                  for i in range(store.READ_TOKENS_MOST)]
        with pytest.raises(store.Bound):
            made_token(s, tenant, name="one more")
        assert asked(c, tokens[0][0], "alarms").status_code == 200
        clock.t += 86400   # the first is past its end: refused at once, before the timer says it ended
        assert asked(c, tokens[0][0], "alarms").status_code == 401
        made_token(s, tenant, name="one more")   # one live less: the 21st made is the 20th live
        s.read_token_end(tenant, tokens[1][1], web.now(), ("alpha-admin", lambda n, h: words.record_read_ended(n, "x", h)))
        got = asked(c, tokens[1][0], "alarms")
        assert got.status_code == 401 and got.json() == {"error": "token", "say": words.READ_ERRORS["token"][1]}
    finally:
        s.close()


# --- decision 4: the secret is nowhere but in the answer of its making ----------------------------------------------

def test_the_secret_is_in_no_log_record_error_page_finding_or_copy_and_the_store_cannot_open_the_api(alpha, caplog,
                                                                                                     tmp_path):
    caplog.set_level(logging.INFO, logger="raqib2.server.web")
    c, s, tenant = alpha["client"], alpha["store"], alpha["tenant"]
    (token,) = TOKEN_SEEN.findall(made_on_page(c).text)
    secret = token.rsplit(".", 1)[1]
    reader = api_client(alpha["app"])
    assert asked(reader, token, "alarms").status_code == 200
    assert asked(reader, token, "alarms", {"unknown": secret}).status_code == 400
    wrong = token[:-4] + ("AAAA" if not token.endswith("AAAA") else "BBBB")
    for _ in range(3):
        asked(reader, wrong, "alarms")
    held = json.dumps(tables_held(s))
    assert secret not in held and token not in held and secret not in caplog.text
    assert secret not in c.get("/settings").text and secret not in c.get("/record").text
    assert secret not in c.get("/findings").text
    # the store holds no secret: every text it holds, tried as a token's secret, opens nothing
    texts = set()
    for rows in tables_held(s).values():   # ADR-0023: the directory's and each customer's own store's
        for row in rows:
            texts.update(re.findall(r"'([^']*)'", row))
    tid = token.split(".")[2]
    for text in sorted(texts):
        for tried in {text[:43], text[-43:]}:
            if re.fullmatch(r"[A-Za-z0-9_-]{43}", tried):
                assert asked(reader, "%s.%s.%s.%s" % (reading.TOKEN_WORD, tenant, tid, tried),
                             "alarms").status_code in (401, 429)
    target = fx.sqlite_url(tmp_path, "copied.db")
    assert copy.copy(fx.sqlite_url(alpha["tmp"]), target,
                     say=lambda line: None) == copy.AGREE
    with store.open(target) as t:
        copied = json.dumps(tables_held(t))
        assert secret not in copied and hashlib.sha256(secret.encode("ascii")).hexdigest() not in copied
        assert all(r["digest"] is None and r["ended"] for r in t.copy_rows(tenant, "read_tokens"))
        again = api_client(web.app(t, factor_key=FACTOR_KEY))
        assert asked(again, token, "alarms").status_code == 401   # no token opens a copy


# --- decision 7: a token is not a session, and the reverse ---------------------------------------------------------

def test_a_session_does_not_answer_the_api_a_token_opens_no_page_and_a_token_in_an_address_is_refused(alpha):
    c, s, tenant = alpha["client"], alpha["store"], alpha["tenant"]
    token, _id = made_token(s, tenant)
    got = c.post(reading.PREFIX + "alarms", content="{}")   # the signed-in browser's cookie
    assert got.status_code == 401 and got.json()["error"] == "token"
    stranger = TestClient(alpha["app"], base_url="http://console.example", follow_redirects=False)
    for page in ("/fleet", "/findings", "/settings", "/record"):
        assert stranger.get(page, headers=bearer(token)).headers["location"] == "/sign-in"
    for address in ("alarms/1?token=" + token, "alarms?access_token=" + token):
        got = stranger.get(reading.PREFIX + address, headers=bearer(token))
        assert got.status_code == 400 and token not in got.text and got.json()["error"] == "query"
    got = stranger.get(reading.PREFIX + "alarms/" + token, headers=bearer(token))
    assert got.status_code == 404 and token not in got.text and got.json()["error"] == "address"


def test_an_endpoint_s_credential_and_an_enrolment_token_are_the_one_refusal_and_a_reading_token_on_v1_too(alpha):
    s, tenant = alpha["store"], alpha["tenant"]
    c = api_client(alpha["app"])
    secret = "e" * 43
    s.token_add(tenant, store.digest_of(secret), web.written(web.seconds(web.now()) + 3600), 2, web.now(),
                ("alpha-admin", "an enrolment token of the tests"))
    enrolment = "%s.%s" % (tenant, secret)
    enrolled = c.post("/api/v1/enrol", json={"token": enrolment, "name": "alpha-1.example", "system": "linux",
                                             "engine": fx.ENGINE_VERSION})
    credential = enrolled.json()["credential"]
    token, _id = made_token(s, tenant)
    one = None
    for i, wrong in enumerate((credential, enrolment, "Basic " + token, "x" * 80)):
        got = api_client(alpha["app"], source="192.0.2.%d" % (20 + i)).post(
            reading.PREFIX + "alarms", content="{}", headers={"authorization": "Bearer " + wrong})
        assert got.status_code == 401
        one = one or got.content
        assert got.content == one
    beat = api_client(alpha["app"], source="192.0.2.40").post("/api/v1/beat", json={"beat": 60}, headers=bearer(token))
    assert beat.status_code == 401
    assert api_client(alpha["app"], source="192.0.2.41").post(
        "/api/v1/beat", json={"beat": 60}, headers=bearer(credential)).status_code != 401   # the credential is good


# --- decisions 6, 9, 10: the kinds, and no route writes ------------------------------------------------------------

def test_no_route_of_the_api_writes_but_its_own_counts_and_the_record(url, tmp_path, clock):
    s, a, _b = two(url)
    try:
        c = api_client(web.app(s, factor_key=FACTOR_KEY))
        filled_alike(s, a, tmp_path)
        token, id = made_token(s, a)
        asked(c, token, "alarms")   # the hour's first line
        before = tables_held(s)
        read = everything_read(c, token)
        for body, kind in (({"level": "nope"}, "alarms"), ({"x": 1}, "cases"), ({}, "record")):
            asked(c, token, kind, body)
        c.put(reading.PREFIX + "alarms", headers=bearer(token))
        after = tables_held(s)
        changed = {name for name in before if before[name] != after[name]}
        assert changed <= {store.READ_HOURS.name, store.READ_TOKENS.name}, changed   # no record line in the hour
        row = s.read_token(a, id)
        assert row["used"] == web.now() and row["failures"] == 0
        assert all(status == 200 or status == 404 for status, _got in read.values())
    finally:
        s.close()


def test_a_kind_not_given_is_403_no_kind_gives_the_kept_line_and_the_record_accounts_and_tokens_are_no_kind(
        url, tmp_path, clock):
    s, a, _b = two(url)
    try:
        c = api_client(web.app(s, factor_key=FACTOR_KEY))
        filled_alike(s, a, tmp_path)
        token, _id = made_token(s, a, kinds=("findings",))
        got = asked(c, token, "alarms")
        assert got.status_code == 403 and got.json() == {"error": "kind", "say": words.READ_ERRORS["kind"][1]}
        assert asked(c, token, "findings").status_code == 200
        whole, _id = made_token(s, a, name="whole")
        said = json.dumps(everything_read(c, whole))
        for line in s.events(a, limit=store.BATCH):
            assert line["line"].decode("utf-8") not in said
        assert "/srv/same-secret-path" not in said and "same gap detail" not in said   # neither a path nor a detail
        for kind in ("record", "accounts", "tokens", "sessions", "enrolment", "output", "places", "line", "lines"):
            for got in (asked(c, whole, kind), c.get(reading.PREFIX + kind + "/1", headers=bearer(whole))):
                assert got.status_code == 404 and got.json()["error"] == "address"
        assert set(reading.KINDS) == {"alarms", "findings", "endpoints", "timeline", "cases", "reports"}
    finally:
        s.close()


def test_a_protected_place_s_label_is_never_given_and_never_searched(url, tmp_path, clock):
    s, a, _b = two(url)
    try:
        c = api_client(web.app(s, factor_key=FACTOR_KEY))
        at = web.now()
        s.endpoint_heard(a, ENDPOINT, fx.ENGINE_VERSION, "p", [], at)
        summary = 'opened in the protected place "payroll-vault" (file) at seq 3'
        for i, line in enumerate(fx.engine_lines(tmp_path / "place.jsonl", "place-run", "h.example", 60.0, [
                ("finding", at, {"summary": summary, "path": "/srv/p", "rule": "PROTECTED-PATH"})])):
            s.take(a, ENDPOINT, line, at)
        token, _id = made_token(s, a)
        got = asked(c, token, "alarms").json()
        assert got["rows"] and "payroll-vault" not in json.dumps(got)
        assert got["rows"][0]["summary"] == words.READ_PLACE_SUMMARY
        assert asked(c, token, "alarms", {"words": "payroll-vault"}).json()["rows"] == []
        assert asked(c, token, "alarms", {"words": "opened"}).json()["rows"] == []
    finally:
        s.close()


def test_every_value_not_read_not_seen_or_blind_is_a_word_never_null_and_a_report_says_its_zone(url, tmp_path, clock):
    s, a, _b = two(url)
    try:
        c = api_client(web.app(s, factor_key=FACTOR_KEY))
        filled_alike(s, a, tmp_path)
        token, _id = made_token(s, a)
        got = asked(c, token, "alarms").json()
        assert got["sight"]["timer"] == words.READ_TIMER_NEVER and got["sight"]["seen"] == words.READ_NOT_WHOLLY_SEEN
        s.silences(a, web.now())
        clock.t += 20 * 60
        s.silences(a, web.now())   # a pass after a long gap: the server's absence, a blind time
        got = asked(c, token, "alarms").json()
        assert got["sight"]["blind"] and set(got["sight"]["blind"][0]) == {"from", "to"}
        findings = asked(c, token, "findings").json()["rows"]
        absent = [f for f in findings if f["kind"] == store.ABSENT]
        assert absent and absent[0]["endpoint"] == words.READ_NO_ENDPOINT and absent[0]["blind"]["from"]
        assert all(f["blind"] == words.READ_NOT_BLIND for f in findings if f["kind"] != store.ABSENT)
        s.tenant_time_set(a, needs.known("Asia/Muscat"), 6, web.now(), ("alpha-admin",
                                                                        "the organisation's own time set: x"))
        report = asked(c, token, "reports", {"report": "sight"}).json()
        assert report["zone"] == needs.known("Asia/Muscat") and report["week_begins"] == "sunday"
        empty = asked(c, token, "alarms", {"endpoint": "nobody.example"}).json()
        assert empty["rows"] == [] and empty["over"]["since"] and empty["sight"]["seen"]
        for kind in ("alarms", "findings", "endpoints", "cases", "timeline", "reports"):
            body = {"endpoint": ENDPOINT} if kind == "timeline" else {"report": "alarms"} if kind == "reports" else {}
            answer = asked(c, token, kind, body)
            assert answer.status_code == 200 and no_null(answer.json()) and "null" not in answer.text, kind
        rows = asked(c, token, "alarms").json()["rows"]
        (line,) = [r for r in rows if r["rule"] == "SAME-RULE"]
        assert line["not_read"] == ["program"] and line["program"] == words.READ_NOT_READ   # fill names no program
        assert line["techniques"] == ["T1059"] and line["broken"] == words.READ_WHOLE
        hole = [r for r in rows if r["kind"] == "hole"]
        assert hole and hole[0]["techniques"] == words.READ_NOT_READ and "techniques" in hole[0]["not_read"]
    finally:
        s.close()


# --- decision 10: filters as bound parameters ------------------------------------------------------------------------

def test_a_filter_s_value_never_reaches_the_database_s_language(url, tmp_path, clock):
    s, a, _b = two(url)
    try:
        c = api_client(web.app(s, factor_key=FACTOR_KEY))
        at = web.now()
        s.endpoint_heard(a, ENDPOINT, fx.ENGINE_VERSION, "p", [], at)
        for line in fx.engine_lines(tmp_path / "odd.jsonl", "odd-run", "h.example", 60.0, [
                ("finding", at, {"summary": "50% done_x", "path": "/srv/a", "rule": "ODD-RULE", "image": "50%_d'o"}),
                ("finding", at, {"summary": "plain", "path": "/srv/b", "rule": "ODD-RULE", "image": "plain"})]):
            s.take(a, ENDPOINT, line, at)
        token, _id = made_token(s, a)
        rows = lambda body: [r["program"] for r in asked(c, token, "alarms", body).json()["rows"]]
        assert rows({"program": "50%_d'o"}) == ["50%_d'o"]
        assert rows({"program": "50%"}) == [] and rows({"program": "%"}) == [] and rows({"program": "' OR '1'='1"}) == []
        assert rows({"words": "% done_"}) == ["50%_d'o"] and rows({"words": "_"}) == ["50%_d'o"]
        assert rows({"words": "%"}) == ["50%_d'o"] and rows({"words": "' or 1=1 --"}) == []
        for body in ({"rule": "odd-rule"}, {"level": "high'"}, {"technique": "T1059%"}, {"since": "yesterday",
                                                                                         "until": "today"},
                     {"broken": "yes"}, {"program": " plain"}, {"words": ""}, {"endpoint": ["a"]}):
            got = asked(c, token, "alarms", body)
            assert got.status_code == 400 and got.json()["error"] == "value", body
        assert asked(c, token, "alarms", "[1]").status_code == 400
        big = c.post(reading.PREFIX + "alarms", content=b"{" + b" " * reading.BODY_MOST + b"}", headers=bearer(token))
        assert big.status_code == 413 and big.json()["error"] == "too large"
    finally:
        s.close()


# --- decision 11: pages, seals and bounds ---------------------------------------------------------------------------

def test_every_list_stops_at_200_with_a_seal_of_its_own_token_tenant_and_hour_and_a_restart_voids_it(url, tmp_path,
                                                                                                      clock):
    s, a, b = two(url)
    try:
        application = web.app(s, factor_key=FACTOR_KEY)
        c = api_client(application)
        filled_alike(s, a, tmp_path, extra=reading.PAGE + 3)
        filled_alike(s, b, tmp_path, extra=reading.PAGE + 3)
        token, _id = made_token(s, a)
        other, _oid = made_token(s, a, name="other")
        theirs, _tid = made_token(s, b, name="puller")
        first = asked(c, token, "alarms").json()
        assert len(first["rows"]) == reading.PAGE and first["next"] != words.READ_UNSAID["next"]
        second = asked(c, token, "alarms", {"next": first["next"]}).json()
        orders = [r["order"] for r in first["rows"] + second["rows"]]
        assert len(orders) == len(set(orders)) == len(s.events(a, alarmed=True, limit=store.BATCH_MOST))
        assert second["next"] == words.READ_UNSAID["next"]
        for who, body in ((other, {"next": first["next"]}), (theirs, {"next": first["next"]}),
                          (token, {"next": first["next"], "level": "high"}), (token, {"next": "AAAA.0000"})):
            got = asked(c, who, "alarms", body)
            assert got.status_code == 400 and got.json()["error"] == "seal"
        clock.t += reading.SEAL_SECONDS + 1
        assert asked(c, token, "alarms", {"next": first["next"]}).json()["error"] == "seal"
        clock.t -= reading.SEAL_SECONDS + 1
        restarted = api_client(web.app(s, factor_key=FACTOR_KEY))
        assert asked(restarted, token, "alarms", {"next": first["next"]}).json()["error"] == "seal"
        too_long = {"since": web.written(web.seconds(web.now()) - 32 * 86400), "until": web.now()}
        assert asked(c, token, "alarms", too_long).json()["error"] == "value"
    finally:
        s.close()


def test_each_other_list_pages_by_its_seal_and_a_timeline_loses_and_repeats_no_row(url, tmp_path, clock,
                                                                                   monkeypatch):
    s, a, _b = two(url)
    try:
        c = api_client(web.app(s, factor_key=FACTOR_KEY))
        filled_alike(s, a, tmp_path, extra=4)
        for i in range(3):
            s.endpoint_heard(a, "more-%d.example" % i, fx.ENGINE_VERSION, "p", [], web.now())
            s.case_make(a, "case %d" % i, web.now(), "same-admin", lambda n: words.record_case_made(n, "c"))
            s.gap_add(a, ENDPOINT, "gap %d" % i, web.now())
        token, _id = made_token(s, a)
        whole = asked(c, token, "timeline", {"endpoint": ENDPOINT}).json()
        monkeypatch.setattr(reading, "PAGE", 2)
        for kind, body, key in (("endpoints", {}, "name"), ("cases", {}, "number"), ("findings", {}, "order"),
                                ("timeline", {"endpoint": ENDPOINT}, None)):
            got, page = [], asked(c, token, kind, body).json()
            while True:
                assert len(page["rows"]) <= 2
                got += page["rows"]
                if page["next"] == words.READ_UNSAID["next"]:
                    break
                page = asked(c, token, kind, dict(body, next=page["next"])).json()
            if key is None:
                assert sorted(map(json.dumps, got)) == sorted(map(json.dumps, whole["rows"]))
            else:
                assert len({r[key] for r in got}) == len(got) > 2, kind
    finally:
        s.close()


# --- decision 14: bounds on asking -----------------------------------------------------------------------------------

def test_61_requests_in_a_minute_are_429_with_a_wait_and_the_refused_one_writes_nothing(url, clock):
    s = store.make(url)
    try:
        tenant = store.new_tenant_id()
        s.tenant_add(tenant, "Alpha organisation", web.now())
        c = api_client(web.app(s, factor_key=FACTOR_KEY))
        token, _id = made_token(s, tenant)
        clock.t = (clock.t // 60) * 60 + 1
        for _ in range(reading.TOKEN_A_MINUTE):
            assert asked(c, token, "cases").status_code == 200
        before = tables_held(s)
        got = asked(c, token, "cases")
        assert got.status_code == 429 and got.headers["retry-after"] == "59" and got.json()["error"] == "wait"
        assert tables_held(s) == before
        clock.t += 60
        assert asked(c, token, "cases").status_code == 200
    finally:
        s.close()


def test_21_failures_of_one_id_in_an_hour_make_one_finding_with_no_secret_and_no_address_and_a_source_is_slowed(
        url, clock):
    s = store.make(url)
    try:
        tenant = store.new_tenant_id()
        s.tenant_add(tenant, "Alpha organisation", web.now())
        application = web.app(s, origin=HTTPS, factor_key=FACTOR_KEY)   # behind a proxy: its sources vary
        token, id = made_token(s, tenant)
        wrong = token[:-6] + ("ZZZZZZ" if not token.endswith("ZZZZZZ") else "YYYYYY")   # never the token itself
        c = api_client(application)
        for i in range(store.READ_FAILURES_MOST + 4):
            got = c.post(reading.PREFIX + "alarms", content="{}", headers=dict(
                bearer(wrong), **{"x-forwarded-for": "198.51.100.%d" % (i + 1)}))
            assert got.status_code == 401
        (finding,) = [f for f in s.findings(tenant) if f["kind"] == store.READ_FAILED]
        assert finding["alarm"] == 1 and id in finding["detail"] and "puller" in finding["detail"]
        assert wrong.rsplit(".", 1)[1] not in finding["line"] and "198.51.100" not in finding["line"]
        assert s.read_token(tenant, id)["failures"] == store.READ_FAILURES_MOST + 1   # A-17 (G-1): at the bound
        assert application.reading.flush(web.written(web.seconds(web.now()) + 3600)) == 1   # the timer's, the hour over
        assert s.read_token(tenant, id)["failures"] == store.READ_FAILURES_MOST + 4
        for i in range(web.FREE_ATTEMPTS):
            assert c.post(reading.PREFIX + "alarms", content="{}", headers=dict(
                bearer(wrong), **{"x-forwarded-for": "203.0.113.5"})).status_code == 401
        slowed = c.post(reading.PREFIX + "alarms", content="{}", headers=dict(
            bearer(token), **{"x-forwarded-for": "203.0.113.5"}))
        assert slowed.status_code == 200   # a good token is never slowed by its source
        waited = c.post(reading.PREFIX + "alarms", content="{}", headers=dict(
            bearer(wrong), **{"x-forwarded-for": "203.0.113.5"}))
        assert waited.status_code == 429 and int(waited.headers["retry-after"]) >= 1
    finally:
        s.close()


# --- decisions 15, 16: the record and a reader's silence -------------------------------------------------------------

def test_one_line_of_the_record_per_token_per_hour_with_the_hour_before_s_counts_and_a_quiet_passed_is_a_finding(
        url, tmp_path, clock):
    s, a, _b = two(url)
    try:
        c = api_client(web.app(s, factor_key=FACTOR_KEY))
        filled_alike(s, a, tmp_path)
        token, id = made_token(s, a, quiet=2)
        unset, uid = made_token(s, a, name="no reader", quiet=None)
        clock.t = (clock.t // 3600) * 3600 + 10
        before = len(s.record(a, limit=store.BATCH))
        assert asked(c, token, "findings").status_code == 200
        asked(c, token, "alarms")
        asked(c, token, "alarms", {"level": "nope"})
        lines = s.record(a, limit=store.BATCH)[before:]
        assert [r["what"] for r in lines] == [words.record_read_hour("puller", id, "findings", [])]
        assert lines[0]["who"] == words.read_who("puller")
        clock.t += 3600
        asked(c, token, "cases")
        last = s.record(a, newest=True, limit=1)[0]["what"]
        assert last.startswith("the reading token puller (id %s) reads in this hour, first cases; in the hour from" % id)
        assert "it was asked 3 times" in last and "refused 1" in last
        clock.t += 3 * 3600   # past its longest quiet: the timer says the reader stopped reading, once
        timer = api.Timer(s)
        timer.tick()
        timer.tick()
        quiet = [f for f in s.findings(a) if f["kind"] == store.READER_QUIET]
        assert len(quiet) == 1 and quiet[0]["alarm"] == 1 and "puller" in quiet[0]["detail"]
        assert not [f for f in s.findings(a) if "no reader" in (f["detail"] or "")]
        asked(c, token, "cases")
        clock.t += 3 * 3600
        timer.tick()
        assert len([f for f in s.findings(a) if f["kind"] == store.READER_QUIET]) == 2   # read again, quiet again
        clock.t += 91 * 86400   # past their end: each ended by its date, a line each, by the timer
        timer.tick()
        assert s.read_token(a, id)["end_how"] == s.read_token(a, uid)["end_how"] == store.READ_BY_DATE
        assert [r["what"] for r in s.record(a, newest=True, limit=2)] and all(
            r["what"].startswith("a reading token ended by its date: ") for r in s.record(a, newest=True, limit=2))
    finally:
        s.close()


# --- decisions 13, 17: one form of error, no cross-origin reading, no-store ----------------------------------------

def test_an_origin_is_refused_no_answer_has_an_access_control_header_and_every_answer_is_no_store(url, clock):
    s = store.make(url)
    try:
        tenant = store.new_tenant_id()
        s.tenant_add(tenant, "Alpha organisation", web.now())
        c = api_client(web.app(s, factor_key=FACTOR_KEY))
        token, _id = made_token(s, tenant)
        answers = [c.post(reading.PREFIX + "alarms", content="{}", headers=dict(
            bearer(token), origin="https://elsewhere.example"))]
        assert answers[0].status_code == 403 and answers[0].json()["error"] == "origin"
        answers += [asked(c, token, "alarms"), asked(c, token, "alarms", number=1), c.post(reading.PREFIX + "alarms"),
                    c.options(reading.PREFIX + "alarms", headers=bearer(token)),
                    c.head(reading.PREFIX + "alarms/1", headers=bearer(token)),
                    c.request("GET", reading.PREFIX + "alarms/1", content="{}", headers=bearer(token)),
                    c.get(reading.PREFIX + "alarms", headers=bearer(token)),
                    c.post(reading.PREFIX + "alarms/1", content="{}", headers=bearer(token)),
                    c.get("/api/read/v2/alarms", headers=bearer(token)),
                    c.get(reading.PREFIX + "timeline/1", headers=bearer(token))]
        assert [a.status_code for a in answers] == [403, 200, 404, 401, 405, 405, 405, 405, 405, 404, 405]
        for got in answers:
            assert got.headers["cache-control"] == "no-store" and got.headers["x-content-type-options"] == "nosniff"
            assert not [h for h in got.headers if h.lower().startswith("access-control")]
            assert got.status_code < 300 or got.headers.get("location") is None
            if got.request.method != "HEAD":
                assert got.headers["content-type"] == "application/json; charset=utf-8"
                assert set(got.json()) == ({"error", "say"} if got.status_code >= 400 else set(got.json()))
        for word, (status, say) in words.READ_ERRORS.items():
            assert say.isascii() and word.isascii() and status in (400, 401, 403, 404, 405, 408, 413, 429, 500, 503)
    finally:
        s.close()


def test_a_fault_of_the_store_is_500_in_one_word_logged_without_the_organisation_s_data(url, clock, caplog,
                                                                                       monkeypatch):
    caplog.set_level(logging.INFO, logger="raqib2.server.web")
    s = store.make(url)
    try:
        tenant = store.new_tenant_id()
        s.tenant_add(tenant, "Alpha organisation", web.now())
        c = api_client(web.app(s, factor_key=FACTOR_KEY))
        token, _id = made_token(s, tenant)

        def failing(*a, **k):
            raise store.StoreError("a made-up fault of %s" % tenant)
        monkeypatch.setattr(s, "cases", failing)
        got = asked(c, token, "cases")
        assert got.status_code == 500 and got.json() == {"error": "failed", "say": words.READ_ERRORS["failed"][1]}
        monkeypatch.setattr(s, "read_hour", failing)
        got = asked(c, token, "cases")
        assert got.status_code == 503 and got.json()["error"] == "unrecorded"   # a reading not recorded is not given
        assert tenant not in caplog.text and "Alpha" not in caplog.text and "StoreError" in caplog.text
    finally:
        s.close()


# --- decision 8: the one function that binds; decision 19: the eleventh form ----------------------------------------

def test_one_function_binds_a_reading_request_and_every_read_passes_its_tenant():
    with open(READING_PY, encoding="ascii") as handle:
        tree = ast.parse(handle.read())
    methods = {n for n, v in vars(store.Store).items() if callable(v) and not n.startswith("_")}
    found = []
    for function in [n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)]:
        for node in ast.walk(function):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr in methods:
                found.append((function.name, ast.unparse(node.func.value), node.func.attr,
                              ast.unparse(node.args[0]) if node.args else None))
    assert found
    for function, owner, method, first in found:
        assert owner == "self.store", (function, method)
        assert method not in store.INSTALLATION and method not in store.COPY, (function, method)
        if function in ("bind", "failed", "tried"):   # ADR-0021 A-17 (G-1): tried writes what failed counted
            assert first == "tenant" and method in ("read_token", "read_token_failed"), (function, method)
        else:
            assert first == "seat.tenant", (function, method, first)
    code = open(READING_PY, encoding="ascii").read().split('"""', 2)[2]   # the code, after its docstring
    assert ".cookies" not in code and "query_params" not in code and '"access-control' not in code.lower()


def schema_of(url_):
    engine = store._engine(url_)
    try:
        seen = store.inspect(engine)
        return {name: (sorted((c["name"], str(c["type"]), c["nullable"]) for c in seen.get_columns(name)),
                       seen.get_pk_constraint(name)["constrained_columns"],
                       sorted((i["name"], tuple(i["column_names"])) for i in seen.get_indexes(name)))
                for name in sorted(seen.get_table_names())}
    finally:
        engine.dispose()


def test_the_eleventh_form_moved_from_the_tenth_equals_one_made_fresh(url):
    with store.make(url) as s:   # ADR-0023: a customer's own store
        s.tenant_add(store.new_tenant_id(), "Alpha organisation", fx.at(0))
    fresh = schema_of(fx.stores_of(url)[0])
    assert "raqib2_read_tokens" in fresh and "raqib2_read_hours" in fresh
    fx.older(url, 10)
    own = fx.stores_of(url)[0]   # ADR-0023: the customer's own store
    assert "raqib2_read_tokens" not in schema_of(own) and fx.form_of(url) == 10
    assert fx.moved(url) == [(10, 11, None), (11, 12, None), (12, 13, None)]
    assert schema_of(own) == fresh and fx.form_of(url) == store.VERSION == 13


# --- decision 20: README held to the code --------------------------------------------------------------------------

def readme_rows(heading):
    text = open(README, encoding="utf-8").read()
    part = text.split(heading, 1)[1].split("\n\n", 2)[1]
    rows = []
    for line in part.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) >= 2 and not set(cells[0]) <= set("-: ") and cells[0] not in ("kind", "source", "word", "field", "filter",
                                                                                      "bound"):
            rows.append(cells)
    return rows


def test_readme_s_tables_of_kinds_fields_filters_errors_and_bounds_equal_the_code_s_lists():
    kinds = {r[0].strip("`"): r for r in readme_rows("#### The kinds, their fields and their filters")}
    assert list(kinds) == list(reading.KINDS)
    for kind, row in kinds.items():
        assert [f.strip().strip("`") for f in row[1].split(",")] == list(reading.FIELDS[kind]), kind
        filters = [f.strip().strip("`") for f in row[2].split(",") if f.strip() and f.strip() != "none"]
        assert filters == list(reading.FILTERS[kind]), kind
        assert (row[3] == "yes") == (kind in reading.ONE), kind
    sources = {r[0].strip("`"): [f.strip().strip("`") for f in r[1].split(",")]
               for r in readme_rows("#### A timeline's rows by their source")}
    assert sources == {k: list(v) for k, v in reading.TIMELINE_FIELDS.items()}
    errors = {r[0].strip("`"): (int(r[1]), r[2]) for r in readme_rows("#### Its errors")}
    assert errors == words.READ_ERRORS
    bounds = [(r[0].strip("`"), int(r[1].replace(",", "")), r[2]) for r in readme_rows("#### Its bounds")]
    assert bounds == list(reading.BOUNDS)   # A-7: the code's one list, whole - a bound added and not said is caught
    names = {n for n in dir(reading) if n.isupper() and isinstance(getattr(reading, n), int) and (
        n.endswith(("_MOST", "_ONCE", "_MINUTE", "_HOUR", "_DAYS", "_SECONDS")) or n == "PAGE")}
    assert names <= {n for n, _v, _w in reading.BOUNDS}
    types = {r[0].strip("`"): r[1] for r in readme_rows("#### The fields' types")}
    assert types == reading.TYPES and set(types) == {f for k in reading.KINDS for f in reading.FIELDS[k]} | {
        f for v in reading.TIMELINE_FIELDS.values() for f in v}
    forms = {r[0].strip("`"): r[1] for r in readme_rows("#### The filters' forms")}
    assert forms == reading.FORMS and set(forms) == {f for k in reading.KINDS for f in reading.FILTERS[k]} | {
        "next"}
    unsaid = {r[0].strip("`"): r[1] for r in readme_rows("#### A value not held")}
    assert unsaid == words.READ_UNSAID


# --- decision 21: over TLS on the loopback, by the standard library --------------------------------------------------

def certificate(tmp_path):
    key = ec.generate_private_key(ec.SECP256R1())
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "console.example")])
    now = datetime.datetime.now(datetime.timezone.utc)
    cert = (x509.CertificateBuilder().subject_name(name).issuer_name(name).public_key(key.public_key())
            .serial_number(x509.random_serial_number()).not_valid_before(now - datetime.timedelta(days=1))
            .not_valid_after(now + datetime.timedelta(days=1))
            .add_extension(x509.SubjectAlternativeName([x509.IPAddress(ipaddress.ip_address("127.0.0.1"))]),
                           critical=False)
            .add_extension(x509.BasicConstraints(ca=True, path_length=None), critical=True)
            .sign(key, hashes.SHA256()))
    cert_path, key_path = tmp_path / "console.pem", tmp_path / "console.key"
    cert_path.write_bytes(cert.public_bytes(serialization.Encoding.PEM))
    key_path.write_bytes(key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                                           serialization.NoEncryption()))
    return str(cert_path), str(key_path)


def test_a_client_of_the_standard_library_reads_over_tls_on_the_loopback(url, tmp_path, clock):
    s, a, b = two(url)
    cert, key = certificate(tmp_path)
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    try:
        filled_alike(s, a, tmp_path)
        filled_alike(s, b, tmp_path, extra=2)
        token, _id = made_token(s, a)
        application = web.app(s, cert=cert, key=key, listen=("127.0.0.1", port), factor_key=FACTOR_KEY)
        server = uvicorn.Server(uvicorn.Config(application, host="127.0.0.1", port=port, ssl_certfile=cert,
                                               ssl_keyfile=key, lifespan="off", log_level="warning",
                                               access_log=False))
        thread = threading.Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
        thread.start()
        fx.until(lambda: server.started, "the server's start")
        context = ssl.create_default_context(cafile=cert)   # the certificate checked, never gone round
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}),
                                             urllib.request.HTTPSHandler(context=context))
        base = "https://127.0.0.1:%d" % port

        def ask(path, body=None, token_=token):
            request = urllib.request.Request(base + path, data=json.dumps(body).encode("ascii") if body is not None
                                             else None, method="POST" if body is not None else "GET",
                                             headers={"Authorization": "Bearer " + token_,
                                                      "Content-Type": "application/json"})
            try:
                with opener.open(request, timeout=fx.HUNG) as answer:
                    return answer.status, {k.lower(): v for k, v in answer.headers.items()}, json.loads(
                        answer.read())
            except urllib.error.HTTPError as exc:
                with exc:
                    return exc.code, {k.lower(): v for k, v in exc.headers.items()}, json.loads(exc.read())

        status, headers, got = ask(reading.PREFIX + "alarms", {})
        assert status == 200 and got["rows"] and headers["cache-control"] == "no-store"
        assert headers["strict-transport-security"] and headers["content-type"] == "application/json; charset=utf-8"
        assert ask(reading.PREFIX + "alarms/%d" % got["rows"][0]["order"])[0] == 200
        assert ask(reading.PREFIX + "alarms/999999")[0] == 404
        other = token[:-1] + ("A" if token[-1] != "A" else "B")   # never the token itself
        assert ask(reading.PREFIX + "alarms", {}, token_=other)[0] in (401, 429)
        refused = urllib.request.build_opener(urllib.request.ProxyHandler({}), urllib.request.HTTPSHandler(
            context=ssl.create_default_context()))
        with pytest.raises(urllib.error.URLError):   # a client that does not trust it is not answered
            refused.open(urllib.request.Request(base + reading.PREFIX + "cases", data=b"{}", method="POST"),
                         timeout=fx.HUNG)
        server.should_exit = True
        thread.join(fx.HUNG)
    finally:
        sock.close()
        s.close()


# --- ADR-0020 Amendment A (P7.1b) -----------------------------------------------------------------------------------

def test_a_fault_of_the_store_on_the_timeline_is_500_failed_logged_with_a_seal_and_without(url, tmp_path, clock,
                                                                                            caplog, monkeypatch):
    """A-1 (F-1, must): never a 400 for the store's fault."""
    caplog.set_level(logging.INFO, logger="raqib2.server.web")
    s, a, _b = two(url)
    try:
        c = api_client(web.app(s, factor_key=FACTOR_KEY))
        filled_alike(s, a, tmp_path)
        token, _id = made_token(s, a)
        monkeypatch.setattr(reading, "PAGE", 2)
        first = asked(c, token, "timeline", {"endpoint": ENDPOINT}).json()
        assert first["next"] != words.READ_UNSAID["next"]

        def failing(*a_, **k):
            raise store.StoreError("a made-up fault of the database")
        monkeypatch.setattr(s, "timeline", failing)
        for body in ({"endpoint": ENDPOINT}, {"endpoint": ENDPOINT, "next": first["next"]}):
            caplog.clear()
            got = asked(c, token, "timeline", body)
            assert got.status_code == 500 and got.json() == {"error": "failed", "say": words.READ_ERRORS["failed"][1]}
            assert [r.getMessage() for r in caplog.records if "StoreError" in r.getMessage()] == [
                words.LOG_READ_FAULT % "StoreError"]
            assert a not in caplog.text
    finally:
        s.close()


def test_one_source_that_keeps_trying_one_id_makes_the_finding_whatever_its_wait(url, clock):
    """A-2 (F-2, must): every wrong try of a held id is counted, before the source's wait answers."""
    s = store.make(url)
    try:
        tenant = store.new_tenant_id()
        s.tenant_add(tenant, "Alpha organisation", web.now())
        application = web.app(s, factor_key=FACTOR_KEY)
        c = api_client(application)
        token, id = made_token(s, tenant)
        wrong = token[:-6] + ("ZZZZZZ" if not token.endswith("ZZZZZZ") else "YYYYYY")
        statuses = [asked(c, wrong, "alarms").status_code for _ in range(store.READ_FAILURES_MOST + 1)]
        assert 429 in statuses and set(statuses) <= {401, 429}   # the one source waits, and is counted all the same
        assert s.read_token(tenant, id)["failures"] == store.READ_FAILURES_MOST + 1
        assert [f["kind"] for f in s.findings(tenant)] == [store.READ_FAILED]
        asked(c, wrong, "alarms")
        assert len(s.findings(tenant)) == 1   # one an id an hour
        s.read_token_end(tenant, id, web.now(), ("alpha-admin", lambda n, h: words.record_read_ended(n, id, h)))
        asked(c, token, "alarms")   # an ended token's right secret is not a wrong try
        application.reading.flush(web.written(web.seconds(web.now()) + 3600))   # A-17 (G-1): the hour over
        assert s.read_token(tenant, id)["failures"] == store.READ_FAILURES_MOST + 2
    finally:
        s.close()


def test_a_full_map_of_sources_sheds_its_oldest_never_all_here_and_on_the_endpoints_api(url, clock, monkeypatch):
    """A-3 (F-3)."""
    s = store.make(url)
    try:
        application = web.app(s, origin=HTTPS, factor_key=FACTOR_KEY)
        t = web.seconds(web.now())
        monkeypatch.setattr(reading, "SOURCES_MOST", 2)
        mine = application.reading
        mine.slowed.update({"192.0.2.1": (1, t, t), "192.0.2.2": (1, t, t)})
        got = api_client(application).post(reading.PREFIX + "alarms", content="{}", headers=dict(
            bearer("x" * 40), **{"x-forwarded-for": "192.0.2.3"}))
        assert got.status_code == 401 and list(mine.slowed) == ["192.0.2.2", "192.0.2.3"]
        monkeypatch.setattr(api, "SLOWED_MOST", 2)
        monkeypatch.setattr(web, "FREE_ATTEMPTS", 0)
        theirs = application.api.api
        theirs.slowed.update({"192.0.2.1": t + 900, "192.0.2.2": t + 900})
        theirs.refused("192.0.2.3", store.NO_TENANT, store.NO_TENANT, web.now(), t)
        assert list(theirs.slowed) == ["192.0.2.2", "192.0.2.3"]
    finally:
        s.close()


def test_a_slow_body_is_refused_408_before_any_seat_or_any_read_of_the_store(url, clock, monkeypatch):
    """A-4 (F-4)."""
    import asyncio
    s = store.make(url)
    try:
        tenant = store.new_tenant_id()
        s.tenant_add(tenant, "Alpha organisation", web.now())
        application = web.app(s, factor_key=FACTOR_KEY)
        token, _id = made_token(s, tenant)
        monkeypatch.setattr(reading, "BODY_SECONDS", 0.2)
        read = []
        real = s.read_token
        monkeypatch.setattr(s, "read_token", lambda *a, **k: (read.append(a), real(*a, **k))[1])

        async def run():
            sent = []

            async def receive():
                await asyncio.Event().wait()   # S-1: a body that never comes: its bound alone ends the wait

            async def send(message):
                sent.append(message)
            scope = {"type": "http", "method": "POST", "path": reading.PREFIX + "alarms", "raw_path": b"",
                     "query_string": b"", "root_path": "", "scheme": "https", "http_version": "1.1",
                     "headers": [(b"authorization", ("Bearer " + token).encode("ascii")),
                                 (b"content-type", b"application/json"), (b"content-length", b"2")],
                     "client": ("127.0.0.1", 50000), "server": ("console.example", 443)}
            await application.reading(scope, receive, send)
            return sent
        sent = asyncio.run(run())
        assert sent[0]["status"] == 408 and json.loads(sent[1]["body"])["error"] == "slow"
        assert application.reading.flying == {} and read == []
    finally:
        s.close()


def test_binding_writes_nothing_before_a_secret_is_right_and_reads_alike_for_a_tenant_or_an_id_not_held(url, clock):
    """A-5 (F-5): a tenant not held and an id not held cost the same calls and write nothing; a held id's wrong
    try is the one write (A-2)."""
    s = store.make(url)
    try:
        tenant = store.new_tenant_id()
        s.tenant_add(tenant, "Alpha organisation", web.now())
        c = api_client(web.app(s, origin=HTTPS, factor_key=FACTOR_KEY))
        token, id = made_token(s, tenant)
        secret = token.rsplit(".", 1)[1]
        calls = []
        for name in ("read_token", "read_token_failed", "read_hour"):
            real = getattr(s, name)
            setattr(s, name, lambda *a, _r=real, _n=name, **k: (calls.append(_n), _r(*a, **k))[1])
        before = tables_held(s)
        seen = []
        for i, given in enumerate(("%s.%s.%s.%s" % (reading.TOKEN_WORD, "ab" * 16, id, secret),
                                   "%s.%s.%s.%s" % (reading.TOKEN_WORD, tenant, "cd" * 16, secret))):
            calls[:] = []
            got = c.post(reading.PREFIX + "alarms", content="{}", headers=dict(
                bearer(given), **{"x-forwarded-for": "192.0.2.%d" % (60 + i)}))
            assert got.status_code == 401
            seen.append(list(calls))
        assert seen == [["read_token"], ["read_token"]] and tables_held(s) == before
        calls[:] = []
        wrong = token[:-1] + ("A" if token[-1] != "A" else "B")
        c.post(reading.PREFIX + "alarms", content="{}", headers=dict(bearer(wrong), **{"x-forwarded-for": "192.0.2.70"}))
        assert calls == ["read_token", "read_token_failed"]
        changed = {n for n, rows in tables_held(s).items() if rows != before[n]}
        assert changed == {store.READ_TOKENS.name, store.TENANTS.name} or changed == {store.READ_TOKENS.name}
    finally:
        s.close()


def test_a_token_s_last_hour_reaches_the_record_at_its_end_by_its_date_and_by_the_timer(url, tmp_path, clock):
    """A-6 (F-6)."""
    s, a, _b = two(url)
    try:
        c = api_client(web.app(s, factor_key=FACTOR_KEY))
        filled_alike(s, a, tmp_path)
        clock.t = (clock.t // 3600) * 3600 + 10
        ended, eid = made_token(s, a, name="ended by a person")
        dated, did = made_token(s, a, name="ended by its date", days=1)
        stopped, sid = made_token(s, a, name="stopped", quiet=None)
        for token in (ended, ended, dated, stopped, stopped, stopped):
            assert asked(c, token, "cases").status_code == 200
        s.read_token_end(a, eid, web.now(), ("alpha-admin", lambda n, h: words.record_read_ended(n, eid, h)))
        line = s.record(a, newest=True, limit=1)[0]["what"]
        assert line.startswith("ended the reading token ended by a person") and "it was asked 2 times" in line
        clock.t += 3600   # the hour is over: the timer writes the stopped reader's hour
        api.Timer(s).tick()
        lines = [r["what"] for r in s.record(a, limit=store.BATCH)]
        (said,) = [w for w in lines if w.startswith("the reading token stopped (id %s) read: " % sid)]
        assert "it was asked 3 times" in said
        (dated_said,) = [w for w in lines if w.startswith("the reading token ended by its date (id %s) read: " % did)]
        assert "it was asked 1 times" in dated_said
        clock.t += 86400   # past its end: its end by its date says no hour waits, the timer said it
        api.Timer(s).tick()
        last = [r["what"] for r in s.record(a, limit=store.BATCH) if r["what"].startswith(
            "a reading token ended by its date: ended by its date")]
        assert len(last) == 1 and words.read_hours_said([]) in last[0]
        api.Timer(s).tick()
        assert len([r for r in s.record(a, limit=store.BATCH) if r["what"].startswith(
            "the reading token stopped (id %s) read: " % sid)]) == 1   # each hour said once
    finally:
        s.close()


def test_the_bounds_on_asking_of_a_token_a_tenant_and_the_server(url, clock, monkeypatch):
    """A-7 (F-7): 2 at once and 1,000 an hour of a token; 4 at once and 240 a minute of a tenant's; the server's busy."""
    s = store.make(url)
    try:
        mine = web.app(s, factor_key=FACTOR_KEY).reading
        t = 3600.0 * 100000
        one = reading.Seat("ab" * 16, "01" * 16, "one", reading.KINDS)
        assert mine.room(one, t) is None and mine.room(one, t) is None
        assert mine.room(one, t).status_code == 429   # its 2 at once
        mine.land(one), mine.land(one)
        others = [reading.Seat("ab" * 16, "%02x" % i * 16, "t", reading.KINDS) for i in range(2, 7)]
        assert all(mine.room(o, t) is None for o in others[:4])
        assert mine.room(others[4], t).status_code == 429   # the tenant's 4 at once
        for o in others[:4]:
            mine.land(o)
        assert mine.flying == {}
        for i in range(reading.TENANT_A_MINUTE + 1):   # the tenant's 240 a minute, by many of its tokens
            seat = reading.Seat("ab" * 16, "%032x" % (1000 + i), "t", reading.KINDS)
            got = mine.room(seat, t + 61)
            if i < reading.TENANT_A_MINUTE:
                assert got is None
                mine.land(seat)
            else:
                assert got.status_code == 429 and got.headers["retry-after"] == "59"
        hourly = reading.Seat("cd" * 16, "99" * 16, "h", reading.KINDS)
        refused = None
        for n in range(reading.TOKEN_AN_HOUR + 1):   # the token's 1,000 an hour, across its minutes
            got = mine.room(hourly, t + (n // 50) * 60)
            if got is None:
                mine.land(hourly)
            else:
                refused = n
                break
        assert refused == reading.TOKEN_AN_HOUR
        monkeypatch.setattr(reading, "SERVER_AT_ONCE", 1)
        held = reading.Seat("ef" * 16, "03" * 16, "x", reading.KINDS)
        assert mine.room(held, t + 7200) is None
        busy = mine.room(reading.Seat("12" * 16, "04" * 16, "y", reading.KINDS), t + 7200)
        assert busy.status_code == 503 and json.loads(busy.body)["error"] == "busy"
    finally:
        s.close()


def test_the_page_asks_the_code_refuses_an_analyst_s_act_itself_says_unused_lists_90_days_and_more(alpha, clock,
                                                                                                    monkeypatch):
    """A-7 (F-7), A-9 (F-10): the second factor's code asked at making; the act's own role check reached; not used
    for 30 days; live and ended of the last 90 days; the 21st refused by the page's words; more than listed."""
    import test_server_provider as provider
    c, s, tenant = alpha["client"], alpha["store"], alpha["tenant"]
    key, _spare = provider.turn_on(c, clock)
    assert made_on_page(c).status_code == 403   # the code not given
    page = c.get("/settings")
    got = c.post("/settings", data={"form": form_of(page), "act": "read_make", "name": "with code", "days": "90",
                                    "kind_cases": "yes", "quiet": "6", "mine": PASSWORD,
                                    "code": provider.code_now(key)})
    assert got.status_code == 200 and TOKEN_SEEN.search(got.text)
    clock.t += web.STEP
    add_account(s, tenant, "alpha-analyst", "analyst")
    analyst = TestClient(alpha["app"], base_url="http://console.example", follow_redirects=False)
    assert sign_in(analyst, "Alpha organisation", "alpha-analyst").status_code == 303
    reached = []
    real = web.Console.read_act
    monkeypatch.setattr(web.Console, "read_act", lambda self, *a: (reached.append(a[-1]), real(self, *a))[1])
    assert made_on_page(analyst).status_code == 403 and reached == ["read_make"]   # the act's own check
    assert "with code" in analyst.get("/settings").text   # every role that reads Settings sees the list (Q-8)


def test_the_page_lists_90_days_says_unused_refuses_the_21st_in_words_and_says_more_than_listed(alpha, clock,
                                                                                               monkeypatch):
    """A-7 (F-7), A-9 (F-10)."""
    c, s, tenant = alpha["client"], alpha["store"], alpha["tenant"]
    _old, o = made_token(s, tenant, name="ended long ago", days=200)
    s.read_token_end(tenant, o, web.now(), ("alpha-admin", lambda n, h: words.record_read_ended(n, o, h)))
    unused, _u = made_token(s, tenant, name="never used", days=200)
    clock.t += 31 * 86400
    _recent, r = made_token(s, tenant, name="ended lately")
    s.read_token_end(tenant, r, web.now(), ("alpha-admin", lambda n, h: words.record_read_ended(n, r, h)))
    clock.t += 60 * 86400
    assert sign_in(c, "Alpha organisation", "alpha-admin").status_code == 303
    shown = c.get("/settings").text
    assert "ended lately" in shown and "ended long ago" not in shown and "never used" in shown
    assert words.READ_UNUSED in shown   # made 91 days ago and never used
    for i in range(store.READ_TOKENS_MOST - 1):
        made_token(s, tenant, name="filler %d" % i)
    full = made_on_page(c, name="one more")
    assert full.status_code == 400 and words.READ_TOO_MANY.replace("'", "&#39;") in full.text
    monkeypatch.setattr(web, "PAGE", 3)
    assert escaped(words.read_more_tokens(3)) in c.get("/settings").text


def escaped(text):
    return text.replace("&", "&amp;").replace("'", "&#39;").replace('"', "&#34;")


def test_an_operator_entered_as_administrator_makes_no_token_and_ends_one(url, clock, capsys):
    """A-7 (F-7), A-11 (Q-8): decision 2 by the page; ending weakens nothing, and the record names who ended."""
    import test_server_provider as provider
    p = provider.provider_installation(url, clock, capsys)
    s, op, key = p["store"], p["op"], p["key"]
    try:
        tenant = s.tenant_named("Alpha organisation")
        token, id = made_token(s, tenant)
        inside = provider.act(op, clock, "/provider", key, act="enter", role="administrator", tenant=tenant,
                              reason="the customer's ticket 7")
        assert inside.status_code in (200, 303)
        got = made_on_page(op)
        assert got.status_code == 403 and escaped(words.READ_OPERATOR_REFUSED) in got.text
        assert len(s.read_tokens(tenant, web.now())) == 1
        ended = op.post("/settings", data={"form": form_of(op.get("/settings")), "act": "read_end", "token": id})
        assert ended.status_code == 200 and s.read_token(tenant, id)["ended"] is not None
        line = s.record(tenant, newest=True, limit=1)[0]
        assert line["what"].startswith("ended the reading token puller") and "op-one" in line["who"]
    finally:
        s.close()


def test_a_list_that_met_its_bound_says_so_from_where_is_kept_nowhere_and_not_read_is_never_nought(
        url, tmp_path, clock, monkeypatch):
    """A-7 (F-7, F-8): the bound said; no table holds a source; not read is a word, never null, nought or empty;
    the kept line looked for in the answer's own bytes."""
    s, a, _b = two(url)
    try:
        c = api_client(web.app(s, origin=HTTPS, factor_key=FACTOR_KEY))
        filled_alike(s, a, tmp_path, extra=6)
        token, _id = made_token(s, a)
        monkeypatch.setattr(store, "SEARCH_ASKED", 3)
        got = c.post(reading.PREFIX + "alarms", content=json.dumps({"words": "no such words"}), headers=dict(
            bearer(token), **{"x-forwarded-for": "198.51.100.77"})).json()
        assert got["bounded"].startswith("met its bound: 3 rows were read") and got["rows"] == []
        assert "198.51.100.77" not in json.dumps(tables_held(s))
        answer = c.post(reading.PREFIX + "alarms", content="{}", headers=bearer(token))
        (hole,) = [r for r in answer.json()["rows"] if r["kind"] == "hole"]
        for field in ("rule", "level", "techniques", "program", "engine_time"):
            assert hole[field] not in (None, 0, "", []) and isinstance(hole[field], str), field
        for line in s.events(a, limit=store.BATCH):
            whole = line["line"]
            assert whole not in answer.content and json.dumps(whole.decode("utf-8"))[1:-1].encode() not in (
                answer.content)
    finally:
        s.close()


def test_a_value_not_held_is_its_field_s_own_word_and_a_case_counts_its_items(url, tmp_path, clock, monkeypatch):
    """A-8 (F-9), A-10 (F-12): words of their own; a case by its number counts its items; no answer uncounted."""
    s, a, _b = two(url)
    try:
        c = api_client(web.app(s, factor_key=FACTOR_KEY))
        filled_alike(s, a, tmp_path)
        lines = [e["seq"] for e in s.events(a, limit=store.BATCH)]
        s.case_add(a, 1, web.now(), "same-admin", lambda g: "added to the case 1", lines=lines)
        token, id = made_token(s, a)
        one = asked(c, token, "cases", number=1).json()["row"]
        assert one["closed"] == one["closer"] == words.READ_UNSAID["closed"]
        assert asked(c, token, "cases").json()["next"] == words.READ_UNSAID["next"]
        assert len(set(words.READ_UNSAID.values())) >= len(words.READ_UNSAID) - 1   # not one word for all
        hour = s.read_tokens(a, web.now())[0]["hour"]
        assert hour["rows"] == 1 + (1 + len(lines) + 1)   # the cases' list, then the case, its lines and its note
        monkeypatch.setattr(s, "read_counted", lambda *a_, **k: (_ for _ in ()).throw(store.StoreError("x")))
        got = asked(c, token, "cases", number=1)
        assert got.status_code == 500 and got.json()["error"] == "failed"
    finally:
        s.close()


def test_a_jump_of_the_endpoint_s_clock_across_a_page_s_edge_is_judged(url, tmp_path, clock, monkeypatch):
    """A-9 (F-11): the seal carries each run's last time."""
    s, a, _b = two(url)
    try:
        c = api_client(web.app(s, factor_key=FACTOR_KEY))
        at = web.now()
        s.endpoint_heard(a, ENDPOINT, fx.ENGINE_VERSION, "p", [], at)
        later = web.written(web.seconds(at) + 300)
        for line in fx.engine_lines(tmp_path / "jump.jsonl", "jump-run", "h.example", 60.0, [
                ("finding", later, {"summary": "first", "path": "/srv/a", "rule": "JUMP-RULE"}),
                ("finding", at, {"summary": "then back", "path": "/srv/b", "rule": "JUMP-RULE"})]):
            s.take(a, ENDPOINT, line, at)
        token, _id = made_token(s, a)
        whole = [r for r in asked(c, token, "timeline", {"endpoint": ENDPOINT}).json()["rows"] if r["source"] == "line"]
        assert [r["summary"] for r in whole[:2]] == ["then back", "first"]
        assert whole[0]["jump"] != words.READ_UNSAID["jump"]   # within one page: judged as before
        monkeypatch.setattr(reading, "PAGE", 1)
        page = asked(c, token, "timeline", {"endpoint": ENDPOINT}).json()
        rows = list(page["rows"])
        while page["next"] != words.READ_UNSAID["next"]:
            page = asked(c, token, "timeline", {"endpoint": ENDPOINT, "next": page["next"]}).json()
            rows += page["rows"]
        (first,) = [r for r in rows if r["source"] == "line" and r["summary"] == "first"]
        assert first["jump"] == words.read_jump_after(at)   # across the edge: said on the older line
    finally:
        s.close()


def test_a_seal_that_lets_runs_go_says_a_jump_across_the_edge_was_not_judged_for_them(url, tmp_path, clock,
                                                                                       monkeypatch):
    """ADR-0020 B-2 (Q-3): where a timeline's seal let runs go past its bound, the answer says by a value of its own that
    a jump across the page's edge was not judged for them; else its own word."""
    s, a, _b = two(url)
    try:
        c = api_client(web.app(s, factor_key=FACTOR_KEY))
        at = web.now()
        s.endpoint_heard(a, ENDPOINT, fx.ENGINE_VERSION, "p", [], at)
        for run, summary in (("run-a", "a first"), ("run-b", "b first"), ("run-a", "a second")):
            path = tmp_path / ("%s.jsonl" % run)
            got = fx.engine_lines(path, run, "h.example", 60.0, [
                ("finding", at, {"summary": summary, "path": "/srv/a", "rule": "JUMP-RULE"})])
            s.take(a, ENDPOINT, got[-1], at)
        token, _id = made_token(s, a)
        monkeypatch.setattr(reading, "PAGE", 1)
        monkeypatch.setattr(reading, "JUMPS_MOST", 1)
        said = []
        page = asked(c, token, "timeline", {"endpoint": ENDPOINT}).json()
        said.append(page["jumps_not_judged"])
        while page["next"] != words.READ_UNSAID["next"]:
            page = asked(c, token, "timeline", {"endpoint": ENDPOINT, "next": page["next"]}).json()
            said.append(page["jumps_not_judged"])
        assert words.read_jumps_dropped(1, 1) in said and said[0] == words.READ_UNSAID["jumps_not_judged"]
        assert said[-1] == words.READ_UNSAID["jumps_not_judged"]   # the last page carries no seal
    finally:
        s.close()


def test_a_fault_in_one_customer_s_daily_line_withholds_its_row_alone_and_the_next_reading_writes_it(
        url, clock, capsys, monkeypatch):
    """A-11 (Q-14), as ADR-0023 C-1 amends it: each customer's line inside its own read; a customer whose line could
    not be written is a row that says so and its counts are not shown; the others' are, with their lines and the
    installation's; the next reading writes the line not written."""
    import test_server_provider as provider
    p = provider.provider_installation(url, clock, capsys)
    s, op = p["store"], p["op"]
    try:
        alpha_ = s.tenant_named("Alpha organisation")
        beta = store.new_tenant_id()
        s.customer_add(beta, "Beta organisation", "beta", web.now(), store.digest_of("x" * 24),
                       web.written(web.seconds(web.now()) + 86400))
        real = s.record_daily
        failing = {"on": beta}
        monkeypatch.setattr(s, "record_daily", lambda tenant, *a, **k: (_ for _ in ()).throw(store.StoreError(
            "x")) if tenant == failing["on"] else real(tenant, *a, **k))
        held = len(s.installation_record(limit=store.BATCH))
        day = web.now()[:10]
        got = op.get("/provider/reports?span=day&on=%s" % day)
        assert got.status_code == 200 and words.REPORT_LINE_UNWRITTEN in got.text.replace("&#39;", "'")
        daily = lambda t: [r for r in s.record(t, limit=store.BATCH) if r["what"].startswith(words.PROVIDER_READ)]
        assert len(daily(alpha_)) == 1 and daily(beta) == []   # the first's stands: its data was read
        assert len([r for r in s.installation_record(limit=store.BATCH)[held:] if r["what"].startswith(
            words.READING_PROVIDER_MADE)]) == 1
        failing["on"] = None
        assert op.get("/provider/reports?span=day&on=%s" % day).status_code == 200
        assert len(daily(alpha_)) == len(daily(beta)) == 1
        made_lines = [r for r in s.installation_record(limit=store.BATCH)[held:] if r["what"].startswith(
            words.READING_PROVIDER_MADE)]
        assert len(made_lines) == 2
    finally:
        s.close()
