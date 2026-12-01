"""ADR-0011: the output to Splunk's HTTP event collector, held by a stand of the tests' own written from the
collector's published protocol (decision 9) - in process through the sender's transport for most, and over real TLS
on loopback with certificates the test makes for the connection itself. Nothing here is a real Splunk (O-4). On
every database the tests are given."""

import datetime
import http.server
import ipaddress
import json
import logging
import os
import re
import socketserver
import ssl
import threading
import time

import pytest
import server_fixtures as fx
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import NameOID
from raqib2.server import api, output, store, web, words
from test_server_provider import act, provider_installation, turn_on  # noqa: F401
from test_server_web import (FACTOR_KEY, add_account, client, clock, escaped, fast_digests,  # noqa: F401
                             form_of, sign_in, url)

TOKEN = "made-up-token-0000-aaaa"
OTHER_TOKEN = "made-up-token-1111-bbbb"
SUCCESS = (200, {"text": "Success", "code": 0})
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class Stand:
    """The tests' collector through the transport's seam: it keeps each call and answers as it is told, in turn
    (an exception is raised as a connection's fault), and with success when told nothing."""

    def __init__(self, *answers, hold=None):
        self.answers, self.calls, self.hold = list(answers), [], hold

    def __call__(self, host, port, context, path, body, headers):
        self.calls.append({"host": host, "port": port, "context": context, "path": path, "body": body,
                           "headers": dict(headers)})
        if self.hold is not None:
            assert self.hold.wait(30)
        answer = self.answers.pop(0) if self.answers else SUCCESS
        if isinstance(answer, BaseException):
            raise answer
        status, said = answer
        return status, said if isinstance(said, bytes) else json.dumps(said).encode("ascii")

    def events(self, n=None):
        calls = self.calls if n is None else [self.calls[n]]
        return [json.loads(part) for call in calls for part in call["body"].split(b"\n")]


class Router:
    """Two collectors behind one seam, told apart by the token each is sent with."""

    def __init__(self, stands):
        self.stands = stands

    def __call__(self, host, port, context, path, body, headers):
        return self.stands[headers["Authorization"]](host, port, context, path, body, headers)


class Times:
    def __init__(self):
        self.t = 0

    def __call__(self):
        self.t += 1
        return fx.at(self.t % 60, self.t // 60)


def filled(s, tmp_path, word="alpha", beginning=True, token=fx.SEALED_KEY, address="https://collector.example:8088"):
    a = fx.fill(s, tmp_path, word)
    s.output_set(a["tenant"], fx.output_settings(address, token=token, beginning=beginning), fx.at(50),
                 (a["who"], "%s act output" % word))
    return a


def outputs(s, transport, tokens, clock_=None):
    return output.Outputs(s, lambda tenant, sealed: tokens.get((tenant, sealed)), clock_ or Times(),
                          transport=transport, threaded=False)


# --- decision 3 and the protocol: the header, the body's form, what is sent -------------------------------------

def test_one_post_with_the_token_s_header_and_one_object_per_event_each_line_once_in_order(url, tmp_path):
    with store.open(url) as s:
        a = filled(s, tmp_path)
        tenant = a["tenant"]
        stand = Stand()
        sender = outputs(s, stand, {(tenant, fx.SEALED_KEY): TOKEN})
        assert sender.offer(tenant, fx.at(51)) is True
        (call,) = stand.calls
        assert call["path"] == "/services/collector/event" and (call["host"], call["port"]) == ("collector.example",
                                                                                                8088)
        assert call["headers"] == {"Authorization": "Splunk " + TOKEN, "Content-Type": "application/json"}
        got = stand.events()
        events, findings = s.events(tenant), s.findings(tenant)
        assert [e["event"]["raqib2"] for e in got].count("alarm") == len(events) >= 4
        assert [e["event"]["raqib2"] for e in got].count("finding") == len(findings) >= 1
        assert sorted(e["event"]["seq"] for e in got if e["event"]["raqib2"] == "alarm") == [e["seq"] for e in events]
        for one in got:
            assert set(one) <= {"time", "host", "source", "sourcetype", "index", "event"} and isinstance(
                one["time"], float)
        lines = [e for e in got if e["event"]["raqib2"] == "alarm" and isinstance(e["event"]["line"], dict)]
        first = lines[0]
        assert first["host"] == a["endpoint"] and first["sourcetype"] == "raqib2:alarm"   # no host said: its name
        assert first["event"]["endpoint"] == a["endpoint"] and first["event"]["line"]["time"] == fx.at(0)
        assert first["time"] == store.millis(fx.at(0)) / 1000.0   # the line's own time, not its receipt's
        texts = [e for e in got if e["event"]["raqib2"] == "alarm" and isinstance(e["event"]["line"], str)]
        assert texts[0]["event"]["line"] == "alpha: no event" and texts[0]["event"]["kind"] == store.NOT_AN_EVENT
        assert texts[0]["time"] == store.millis(fx.at(20)) / 1000.0   # no time of its own: when it was taken
        gap = [e for e in got if e["event"]["raqib2"] == "finding"][0]
        assert gap["sourcetype"] == "raqib2:finding" and "alpha gap detail" in gap["event"]["words"]
        assert tenant not in json.dumps(got)   # the finding's line, which names its tenant, is not sent
        assert s.output(tenant)["waiting"] == {"events": 0, "findings": 0}
        assert sender.offer(tenant, fx.at(52)) is False and len(stand.calls) == 1   # once each


def test_a_break_that_came_as_its_digest_is_sent_as_what_it_is_and_the_host_is_the_endpoint_s_own(url, tmp_path):
    with store.open(url) as s:
        a = filled(s, tmp_path)
        tenant = a["tenant"]
        row = {"seq": 9, "endpoint": a["endpoint"], "line": b"", "digest": "ab" * 32, "kind": None,
               "broken": "names", "reason": store.DIGEST_ONLY, "received": fx.at(30)}
        one = output.alarm_event(row, "alpha-host.example", s.output(tenant))
        assert one["host"] == "alpha-host.example" and one["event"]["line"] is None
        assert one["event"]["digest"] == "ab" * 32 and one["event"]["kind"] == "break"
        assert one["event"]["reason"] == store.DIGEST_ONLY and one["time"] == store.millis(fx.at(30)) / 1000.0
        s.output_set(tenant, fx.output_settings(index="main", source="raqib2", sourcetype="ours:own"), fx.at(51),
                     (a["who"], "set"))
        one = output.alarm_event(row, None, s.output(tenant))
        assert "host" not in one and (one["index"], one["source"], one["sourcetype"]) == ("main", "raqib2", "ours:own")


def test_turned_on_it_starts_from_now_unless_from_the_beginning(url, tmp_path):
    with store.open(url) as s:
        a = filled(s, tmp_path, beginning=False)
        tenant, stand = a["tenant"], Stand()
        sender = outputs(s, stand, {(tenant, fx.SEALED_KEY): TOKEN})
        assert s.output(tenant)["waiting"] == {"events": 0, "findings": 0}
        assert sender.offer(tenant, fx.at(51)) is False and stand.calls == []   # what was kept before is not sent
        s.gap_add(tenant, a["endpoint"], "a gap after", fx.at(52))
        assert sender.offer(tenant, fx.at(53)) is True
        assert [e["event"]["kind"] for e in stand.events()] == [store.GAP] and len(stand.calls) == 1
        s.output_set(tenant, fx.output_settings(token=None, enabled=False), fx.at(54), (a["who"], "off"))
        s.output_set(tenant, fx.output_settings(token=None, beginning=True), fx.at(55), (a["who"], "on"))
        assert s.output(tenant)["waiting"] == {"events": len(s.events(tenant)), "findings": 2}


# --- decisions 4 and 5: the mark, the same batch again, the failures --------------------------------------------

FAILURES = [
    ((400, {"text": "No data", "code": 5}), "the collector answered 400, code 5: No data"),
    ((400, {"text": "Invalid data format", "code": 6}), "the collector answered 400, code 6: Invalid data format"),
    ((400, {"text": "Incorrect index", "code": 7}), "the collector answered 400, code 7: Incorrect index"),
    ((400, {"text": "Event field is required", "code": 12}), "code 12: Event field is required"),
    ((401, {"text": "Token is required", "code": 2}), "the collector answered 401, code 2: Token is required"),
    ((401, {"text": "Invalid authorization", "code": 3}), "401, code 3: Invalid authorization"),
    ((403, {"text": "Token disabled", "code": 1}), "the collector answered 403, code 1: Token disabled"),
    ((403, {"text": "Invalid token", "code": 4}), "the collector answered 403, code 4: Invalid token"),
    ((503, {"text": "Server is busy", "code": 9}), "the collector answered 503, code 9: Server is busy"),
    ((500, {"text": "Internal server error", "code": 8}), "500, code 8: Internal server error"),
    ((200, {"text": "Success", "code": 1}), "the collector answered 200, code 1: Success"),   # 200 alone is not it
    ((200, b"<html>not the collector</html>"), "the collector answered 200"),
    ((302, b""), "the collector answered 302 (a redirect: not followed)"),
    ((400, {"text": "line\nbroken\x00" + "x" * 900, "code": 6}), "code 6: line?broken?xxx"),   # plain, bounded
    (ConnectionRefusedError(111, "refused"), "the connection failed (ConnectionRefusedError)"),
    (TimeoutError("slow"), words.OUTPUT_TIMED_OUT),
    (ssl.SSLCertVerificationError(1, "made-up"), "the collector's certificate was not trusted"),
]


def test_each_failure_is_kept_said_counted_and_the_mark_moves_on_success_alone(url, tmp_path):
    with store.open(url) as s:
        a = filled(s, tmp_path)
        tenant = a["tenant"]
        stand = Stand(*[answer for answer, _said in FAILURES])
        sender = outputs(s, stand, {(tenant, fx.SEALED_KEY): TOKEN})
        waiting = s.output(tenant)["waiting"]
        for n, (_answer, said) in enumerate(FAILURES, 1):
            row = s.output(tenant)
            assert sender.offer(tenant, web.written(row["next_try"] / 1000.0)) is True
            row = s.output(tenant)
            assert said in row["failure"] and len(row["failure"]) <= store.REASON, (said, row["failure"])
            assert row["failures"] == n and row["waiting"] == waiting and (row["events_mark"], row["findings_mark"]) == (
                0, 0)
            assert TOKEN not in row["failure"]
        assert len(stand.calls[-1]["body"]) and all(c["body"] == stand.calls[0]["body"] for c in stand.calls)
        assert sender.offer(tenant, web.written(s.output(tenant)["next_try"] / 1000.0)) is True   # success at last
        row = s.output(tenant)
        assert row["failures"] == 0 and row["waiting"] == {"events": 0, "findings": 0} and row["sent_at"]
        assert stand.calls[-1]["body"].startswith(stand.calls[0]["body"])   # the same batch again


def test_the_waits_grow_and_past_their_bound_a_finding_once_and_another_when_well(url, tmp_path):
    with store.open(url) as s:
        a = filled(s, tmp_path)
        tenant = a["tenant"]
        moments = iter(["2026-11-28T10:%02d:00.000Z" % m for m in (51, 52, 54, 59)] +
                       ["2026-11-28T11:%02d:00.000Z" % m for m in (14, 29, 44)])
        stand = Stand(*[(503, {"text": "Server is busy", "code": 9})] * 6)
        sender = outputs(s, stand, {(tenant, fx.SEALED_KEY): TOKEN}, clock_=lambda: next(moments))
        waits = []
        for _ in range(6):
            row = s.output(tenant)
            assert sender.offer(tenant, web.written(row["next_try"] / 1000.0) if row["next_try"] else fx.at(51))
            waits.append(s.output(tenant)["next_try"])
        assert sender.offer(tenant, web.written(waits[-1] / 1000.0 - 1)) is False   # not before its wait
        assert [waits[i] - store.millis(t) for i, t in enumerate(
            ["2026-11-28T10:%02d:00.000Z" % m for m in (51, 52, 54, 59)] +
            ["2026-11-28T11:%02d:00.000Z" % m for m in (14, 29)])] == [60000, 120000, 300000, 900000, 900000, 900000]
        failing = [f for f in s.findings(tenant) if f["kind"] == store.OUTPUT_FAILING]
        assert len(failing) == 1 and failing[0]["endpoint"] is None and failing[0]["alarm"] == 1   # once
        assert "failing since 2026-11-28T10:51:00.000Z" in failing[0]["detail"] and failing[0]["at"] == (
            "2026-11-28T11:14:00.000Z")   # past fifteen minutes, not before
        assert sender.offer(tenant, web.written(waits[-1] / 1000.0)) is True   # well
        well = [f for f in s.findings(tenant) if f["kind"] == store.OUTPUT_WELL]
        assert len(well) == 1 and well[0]["alarm"] == 0 and s.output(tenant)["failures"] == 0
        assert words.finding_kind(store.OUTPUT_FAILING) != store.OUTPUT_FAILING


def test_a_token_the_server_s_key_does_not_open_is_a_failure_said_and_nothing_is_sent(url, tmp_path):
    with store.open(url) as s:
        a = filled(s, tmp_path)
        stand = Stand()
        sender = outputs(s, stand, {})
        assert sender.offer(a["tenant"], fx.at(51)) is True and stand.calls == []
        assert s.output(a["tenant"])["failure"] == words.OUTPUT_KEY_UNOPENED


def test_batches_are_bounded_by_a_count_and_by_bytes(url, tmp_path, monkeypatch):
    with store.open(url) as s:
        a = filled(s, tmp_path)
        tenant, stand = a["tenant"], Stand()
        monkeypatch.setattr(output, "BATCH_EVENTS", 2)
        sender = outputs(s, stand, {(tenant, fx.SEALED_KEY): TOKEN})
        total = len(s.events(tenant)) + len(s.findings(tenant))
        assert sender.offer(tenant, fx.at(51))
        assert [len(c["body"].split(b"\n")) for c in stand.calls] == [2] * (total // 2) + [1] * (total % 2)
        monkeypatch.setattr(output, "BATCH_EVENTS", 100)
        monkeypatch.setattr(output, "BATCH_BYTES", 10)   # each event larger than the bound: sent alone
        s.output_set(tenant, fx.output_settings(token=None, enabled=False), fx.at(52), (a["who"], "off"))
        s.output_set(tenant, fx.output_settings(token=None, beginning=True), fx.at(53), (a["who"], "on"))
        stand.calls.clear()
        assert sender.offer(tenant, fx.at(54))
        assert len(stand.calls) == min(output.PASS_BATCHES, total) and all(
            len(c["body"].split(b"\n")) == 1 for c in stand.calls)


# --- tenancy: two tenants, two collectors; neither's at the other's, and a failing one delays nothing ----------

def two_tenants(s, tmp_path, console):
    a = filled(s, tmp_path, "alpha", token=console.seal_as(["x", output.OWNER], "x"))
    b = filled(s, tmp_path, "beta", address="https://beta-collector.example:8088", token=fx.SEALED_KEY)
    for tenant, token, address in ((a["tenant"], TOKEN, "https://collector.example:8088"),
                                   (b["tenant"], OTHER_TOKEN, "https://beta-collector.example:8088")):
        s.output_set(tenant, fx.output_settings(address, token=console.seal_as([tenant, output.OWNER], token)),
                     fx.at(51), ("admin", "token"))
    return a, b


def test_two_tenants_two_collectors_neither_s_events_at_the_other_s_and_a_failing_one_delays_nothing(url, tmp_path,
                                                                                                    clock):
    with store.open(url) as s:
        console = web.app(s, factor_key=FACTOR_KEY).console
        a, b = two_tenants(s, tmp_path, console)
        held = threading.Event()
        alpha, beta = Stand(TimeoutError("held"), hold=held), Stand()
        console.outputs.transport = Router({"Splunk " + TOKEN: alpha, "Splunk " + OTHER_TOKEN: beta})
        timer = api.Timer(s, console)
        begun = time.monotonic()
        timer.tick()
        assert time.monotonic() - begun < 5   # the tick does not wait for a collector
        deadline = time.monotonic() + 20
        while s.output(b["tenant"])["waiting"] != {"events": 0, "findings": 0} and time.monotonic() < deadline:
            time.sleep(0.05)
        assert s.output(b["tenant"])["waiting"] == {"events": 0, "findings": 0}   # alpha's is still held
        assert len(alpha.calls) == 1 and s.output(a["tenant"])["events_mark"] == 0
        timer.tick()   # alpha's pass runs still: none begun beside it
        assert len(alpha.calls) == 1
        held.set()
        assert console.outputs.wait(20)
        assert words.OUTPUT_TIMED_OUT == s.output(a["tenant"])["failure"]
        for stand, mine, other in ((alpha, a, b), (beta, b, a)):
            text = json.dumps(stand.events())
            assert mine["endpoint"] in text
            assert [m for m in fx.marks(other) if m in text] == [] and "Beta organisation" not in text and (
                "Alpha organisation" not in text)
        assert console.output_token(b["tenant"], s.output(a["tenant"])["token"]) is None   # bound to its tenant


def test_the_timer_s_pass_is_bounded_and_a_fault_of_one_tenant_s_output_ends_nothing(url, tmp_path, clock, caplog,
                                                                                     monkeypatch):
    with store.open(url) as s:
        console = web.app(s, factor_key=FACTOR_KEY).console
        a, b = two_tenants(s, tmp_path, console)
        beta = Stand()
        console.outputs.transport = Router({"Splunk " + OTHER_TOKEN: beta})   # alpha's: a fault (KeyError)
        calls = []
        real = console.outputs.step

        def counted(tenant):
            calls.append(tenant)
            return real(tenant)

        monkeypatch.setattr(console.outputs, "step", counted)
        monkeypatch.setattr(output, "PASS_SECONDS", 0)   # one batch, then the pass's time is past
        api.Timer(s, console).tick()
        assert console.outputs.wait(20)
        assert sorted(calls) == sorted([a["tenant"], b["tenant"]]) and len(beta.calls) == 1
        assert s.output(b["tenant"])["waiting"]["events"] == 0
        assert a["tenant"] not in caplog.text and TOKEN not in caplog.text and OTHER_TOKEN not in caplog.text


# --- decisions 1, 2, 7: the page -----------------------------------------------------------------------------------

def console(url, key=FACTOR_KEY):
    """A console over a store of one organisation, its administrator signed in (key None: without the server's)."""
    s = store.make(url)
    tenant = store.new_tenant_id()
    s.tenant_add(tenant, "Alpha organisation", web.now())
    add_account(s, tenant, "alpha-admin", "administrator")
    application = web.app(s, factor_key=key)
    c = client(application)
    assert sign_in(c, "Alpha organisation", "alpha-admin").status_code == 303
    return s, tenant, application, c


def set_output(c, clock, **given):
    data = {"act": "set", "address": "https://collector.example:8088", "token": TOKEN, "enabled": "on"}
    data.update(given)
    return act(c, clock, "/output", **{k: v for k, v in data.items() if v is not None})


def test_the_page_says_what_leaves_before_it_is_on_and_the_token_is_sealed_and_never_said(url, clock, caplog):
    caplog.set_level(logging.DEBUG)
    s, tenant, application, c = console(url)
    page = c.get("/output")
    assert page.status_code == 200
    for said in (words.OUTPUT_WHAT_LEAVES, words.OUTPUT_NOT_MEASURED, words.OUTPUT_TWICE, words.OUTPUT_NONE,
                 words.OUTPUT_BEGINNING, words.OUTPUT_ENABLED):
        assert escaped(said) in page.text, said
    assert page.text.index(escaped(words.OUTPUT_WHAT_LEAVES)) < page.text.index('name="enabled"')
    got = set_output(c, clock, index="main")
    assert got.status_code == 200 and escaped(words.OUTPUT_SET) in got.text and TOKEN not in got.text
    row = s.output(tenant)
    assert row["enabled"] == 1 and row["token"] != TOKEN and application.console.output_token(tenant, row["token"]) == (
        TOKEN)
    page = c.get("/output")
    assert TOKEN not in page.text and escaped(words.output_token_at(row["token_at"])) in page.text
    held = [r for t in store.ORDER for r in s.copy_rows(tenant, t)] + s.record(tenant) + s.findings(tenant)
    assert TOKEN not in repr(held) and TOKEN not in caplog.text
    (line,) = [r["what"] for r in s.record(tenant) if "output" in r["what"]]
    assert line == words.record_output(["address https://collector.example:8088", "index main",
                                        "the token set anew", "turned on, from now"])
    got = set_output(c, clock, token="", enabled=None, index="")   # the token kept; turned off
    assert s.output(tenant)["token"] == row["token"] and s.output(tenant)["enabled"] == 0
    assert s.record(tenant, newest=True, limit=1)[0]["what"] == words.record_output(["index none", "turned off"])
    for wrong, said in ((dict(address="http://collector.example:8088"), words.OUTPUT_ADDRESS_WRONG),
                        (dict(address="https://collector.example:8088/services"), words.OUTPUT_ADDRESS_WRONG),
                        (dict(token="short"), words.OUTPUT_TOKEN_WRONG),
                        (dict(index="no spaces here"), words.OUTPUT_FIELD_WRONG),
                        (dict(trust="not a certificate"), words.OUTPUT_TRUST_WRONG)):
        got = set_output(c, clock, **wrong)
        assert got.status_code == 400 and escaped(said) in got.text, wrong
    assert set_output(c, clock, mine="a wrong password").status_code == 403   # guarded
    assert s.output(tenant)["enabled"] == 0
    s.close()


def test_an_analyst_and_an_auditor_see_its_state_and_never_the_token_and_set_nothing(url, clock):
    s, tenant, application, c = console(url)
    set_output(c, clock)
    for role in ("analyst", "auditor"):
        add_account(s, tenant, "beta-" + role, role)
        other = client(application)
        assert sign_in(other, "Alpha organisation", "beta-" + role).status_code == 303
        page = other.get("/output")
        assert page.status_code == 200 and escaped(words.OUTPUT_ON) in page.text
        assert 'name="token"' not in page.text and 'value="trial"' not in page.text and TOKEN not in page.text
        for what in ("set", "trial"):
            assert other.post("/output", data={"form": form_of(page), "act": what, "address": "https://x.example:1",
                                               "token": OTHER_TOKEN, "enabled": "on"}).status_code == 403
    assert application.console.output_token(tenant, s.output(tenant)["token"]) == TOKEN
    s.close()


def test_a_console_without_the_server_s_key_says_the_output_cannot_be_set_and_why(url, clock):
    s, tenant, _application, c = console(url, key=None)
    page = c.get("/output")
    assert escaped(words.OUTPUT_NO_KEY) in page.text and 'name="token"' not in page.text
    got = set_output(c, clock)
    assert got.status_code == 403 and escaped(words.OUTPUT_NO_KEY) in got.text
    assert s.output(tenant) is None
    s.close()


def test_the_trial_sends_one_event_marked_as_a_trial_and_says_the_collector_s_answer(url, clock):
    s, tenant, application, c = console(url)
    page = c.get("/output")
    got = c.post("/output", data={"form": form_of(page), "act": "trial"})
    assert got.status_code == 400 and escaped(words.OUTPUT_TRIAL_NONE) in got.text
    set_output(c, clock, enabled=None)
    stand = Stand(SUCCESS, (403, {"text": "Invalid token", "code": 4}))
    application.console.outputs.transport = stand
    got = c.post("/output", data={"form": form_of(page), "act": "trial"})
    assert escaped(words.OUTPUT_TRIAL_OK) in got.text
    (one,) = stand.events()
    assert one["event"]["raqib2"] == "trial" and one["sourcetype"] == "raqib2:trial"
    assert stand.calls[0]["headers"]["Authorization"] == "Splunk " + TOKEN
    got = c.post("/output", data={"form": form_of(page), "act": "trial"})
    assert escaped(words.output_trial_failed("the collector answered 403, code 4: Invalid token")) in got.text
    assert s.output(tenant)["events_mark"] == 0 and len(stand.calls) == 2   # a trial moves no mark
    assert "a trial event sent: the collector said success" in s.record(tenant, newest=True, limit=2)[1]["what"]
    s.close()


def test_a_provider_s_operator_sets_it_only_while_entered_as_the_customer_s_administrator(url, clock, capsys):
    got = provider_installation(url, clock, capsys)
    s, op, key = got["store"], got["op"], got["key"]
    alpha = s.tenant_named("Alpha organisation")
    assert op.get("/output").headers["location"] == "/provider"   # not entered: no customer's page
    assert act(op, clock, "/provider", key, act="enter", role="auditor", tenant=alpha).status_code == 303
    page = op.get("/output")
    assert page.status_code == 200 and 'name="token"' not in page.text
    assert op.post("/output", data={"form": form_of(page), "act": "set"}).status_code == 403
    op.post("/provider", data={"form": form_of(page), "act": "leave"})
    assert act(op, clock, "/provider", key, act="enter", role="administrator", tenant=alpha,
               reason="the output, a test").status_code == 303
    done = act(op, clock, "/output", key, act="set", address="https://collector.example:8088", token=TOKEN)
    assert done.status_code == 200 and escaped(words.OUTPUT_SET) in done.text
    assert s.record(alpha, newest=True, limit=1)[0]["who"] == words.operator_who("op-one")
    s.close()


# --- decision 6: the address, the trust, the connection ---------------------------------------------------------

def test_the_address_is_judged_when_set():
    good = {"https://Collector.Example:8088": "https://collector.example:8088",
            "collector.example:8088": "https://collector.example:8088", "https://192.0.2.10:443/": "https://192.0.2.10:443",
            "https://[2001:db8::1]:8088": "https://[2001:db8::1]:8088", "c.example:1": "https://c.example:1",
            "https://x.example:65535": "https://x.example:65535"}
    for typed, kept in good.items():
        assert output.address_judged(typed) == kept and store.OUTPUT_ADDRESS.match(kept)
    for typed in ("http://collector.example:8088", "https://collector.example", "https://collector.example:0",
                  "https://collector.example:65536", "https://collector.example:8088/services/collector",
                  "https://collector.example:8088?x=1", "https://collector.example:8088#f",
                  "https://" + "someone@collector.example:8088", "https://" + "someone:pw@collector.example:8088",
                  "ftp://collector.example:21", "https://-bad.example:1", "https://999.1.1.1:1",
                  "https://[not-v6]:1", "https://" + "colle ctor.example:1", "https://" + "c\u00f6llector.example:1", "",
                  "https://" + "a" * 300 + ":1"):
        with pytest.raises(output.Refused):
            output.address_judged(typed)


def certificates(folder):
    """A certificate authority of the test's own and a certificate of loopback signed by it, made by the pinned
    cryptography library (so on every system), each a file: (authority's PEM, certificate file, key file)."""
    now = datetime.datetime.now(datetime.timezone.utc)
    ca_key = ec.generate_private_key(ec.SECP256R1())
    ca_name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "raqib2 tests authority")])
    ca = (x509.CertificateBuilder().subject_name(ca_name).issuer_name(ca_name).public_key(ca_key.public_key())
          .serial_number(x509.random_serial_number()).not_valid_before(now - datetime.timedelta(minutes=5))
          .not_valid_after(now + datetime.timedelta(days=1))
          .add_extension(x509.BasicConstraints(ca=True, path_length=None), critical=True)
          .add_extension(x509.KeyUsage(False, False, False, False, False, True, True, False, False), critical=True)
          .add_extension(x509.SubjectKeyIdentifier.from_public_key(ca_key.public_key()), critical=False)
          .sign(ca_key, hashes.SHA256()))
    key = ec.generate_private_key(ec.SECP256R1())
    cert = (x509.CertificateBuilder()
            .subject_name(x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "collector")])).issuer_name(ca_name)
            .public_key(key.public_key()).serial_number(x509.random_serial_number())
            .not_valid_before(now - datetime.timedelta(minutes=5)).not_valid_after(now + datetime.timedelta(days=1))
            .add_extension(x509.SubjectAlternativeName([x509.IPAddress(ipaddress.ip_address("127.0.0.1"))]),
                           critical=False)
            .add_extension(x509.ExtendedKeyUsage([x509.oid.ExtendedKeyUsageOID.SERVER_AUTH]), critical=False)
            .add_extension(x509.AuthorityKeyIdentifier.from_issuer_public_key(ca_key.public_key()), critical=False)
            .sign(ca_key, hashes.SHA256()))
    (folder / "cert.pem").write_bytes(cert.public_bytes(serialization.Encoding.PEM))
    (folder / "key.pem").write_bytes(key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                                                       serialization.NoEncryption()))
    return (ca.public_bytes(serialization.Encoding.PEM).decode("ascii"), str(folder / "cert.pem"),
            str(folder / "key.pem"))


def test_the_trust_is_pem_certificate_blocks_alone_bounded_and_taken_by_the_tls_library(tmp_path):
    authority, _cert, _key = certificates(tmp_path)
    assert output.trust_judged("") is None and output.trust_judged("  \r\n") is None
    assert output.trust_judged(authority.replace("\n", "\r\n")) == authority
    assert output.trust_judged(authority * 16).count("BEGIN CERTIFICATE") == 16
    key_text = (tmp_path / "key.pem").read_text()
    for wrong in (authority * 17, key_text, authority + key_text, "text\n" + authority,
                  authority.replace("MI", "!!", 1), "-----BEGIN CERTIFICATE-----\nAAAA\n-----END CERTIFICATE-----",
                  authority[:-30], "\u00e9" + authority, authority + "x" * store.TRUST_MOST):
        with pytest.raises(output.Refused):
            output.trust_judged(wrong)


def test_tls_is_checked_always_and_nothing_turns_it_off():
    for trust in (None,):
        context = output.context_of(trust)
        assert context.verify_mode == ssl.CERT_REQUIRED and context.check_hostname is True
    with open(os.path.join(ROOT, "raqib2", "server", "output.py"), encoding="ascii") as handle:
        text = handle.read()
    for never in ("CERT_NONE", "check_hostname = False", "check_hostname=False", "_create_unverified_context",
                  "verify_mode ="):
        assert never not in text


class Collector(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True


def tls_stand(tmp_path, answers):
    """A collector of the test's own over real TLS on loopback: it keeps each request's path, header and body, and
    answers each with what it is told (a status and a body, and a Location where it redirects)."""
    authority, cert, key = certificates(tmp_path)
    seen = []

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_POST(self):
            body = self.rfile.read(int(self.headers.get("Content-Length", "0")))
            seen.append({"path": self.path, "authorization": self.headers.get("Authorization"), "body": body})
            status, said = answers.pop(0) if answers else SUCCESS
            data = json.dumps(said).encode("ascii")
            self.send_response(status)
            if status == 302:
                self.send_header("Location", "https://127.0.0.1:%d/elsewhere" % self.server.server_address[1])
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *args):
            pass

    server = Collector(("127.0.0.1", 0), Handler)
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain(cert, key)
    server.socket = context.wrap_socket(server.socket, server_side=True)
    thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True)
    thread.start()
    return server, authority, seen


def test_over_real_tls_on_loopback_the_trust_given_is_checked_and_a_redirect_is_not_followed(tmp_path):
    server, authority, seen = tls_stand(tmp_path, [SUCCESS, (302, {"text": "moved", "code": 0}), SUCCESS])
    try:
        address = "https://127.0.0.1:%d" % server.server_address[1]
        one = [{"time": 1.5, "event": {"raqib2": "trial"}}]
        assert output.Sender(address, TOKEN, output.trust_judged(authority)).send(one) == (True, None)
        assert seen[0]["path"] == output.PATH and seen[0]["authorization"] == "Splunk " + TOKEN
        assert json.loads(seen[0]["body"]) == one[0]
        ok, said = output.Sender(address, TOKEN, output.trust_judged(authority)).send(one)
        assert not ok and said == "the collector answered 302, code 0: moved (a redirect: not followed)"
        assert [r["path"] for r in seen] == [output.PATH, output.PATH]   # nothing at /elsewhere
        ok, said = output.Sender(address, TOKEN, None).send(one)   # the system's store does not hold the test's
        assert not ok and said.startswith("the collector's certificate was not trusted") and len(seen) == 2
        (tmp_path / "other").mkdir()
        other, _key, _cert = certificates(tmp_path / "other")   # another authority: not trusted
        ok, said = output.Sender(address, TOKEN, output.trust_judged(other)).send(one)
        assert not ok and "not trusted" in said and len(seen) == 2
    finally:
        server.shutdown()
        server.server_close()


def test_a_collector_that_answers_nothing_is_bounded_in_time(tmp_path, monkeypatch):
    import socket
    listener = socket.socket()
    listener.bind(("127.0.0.1", 0))
    listener.listen(1)   # it takes the connection and says nothing: no handshake, no answer
    monkeypatch.setattr(output, "CONNECT_SECONDS", 1)
    monkeypatch.setattr(output, "ANSWER_SECONDS", 1)
    try:
        begun = time.monotonic()
        ok, said = output.Sender("https://127.0.0.1:%d" % listener.getsockname()[1], TOKEN).send([{"event": {}}])
        assert not ok and said == words.OUTPUT_TIMED_OUT and time.monotonic() - begun < 10
    finally:
        listener.close()


def test_the_output_s_words_are_ascii_and_the_finding_kinds_have_words():
    for kind in store.FINDING_KINDS:
        assert words.finding_kind(kind) != kind or kind in ("silent", "heard again"), kind
    assert re.fullmatch(r"[ -~]*", words.OUTPUT_WHAT_LEAVES + words.OUTPUT_NOT_MEASURED + words.OUTPUT_NO_KEY)
