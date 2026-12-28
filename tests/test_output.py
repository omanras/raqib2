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
NAMED = "192.0.2.10"   # what a collector's name answers with in the tests (a documentation address)
PRIVATE_V4 = ".".join(["10", "20", "30", "40"])   # built from parts: a private network's address (A-4)


def resolver(host, port, seconds):
    return [NAMED]
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class Stand:
    """The tests' collector through the transport's seam: it keeps each call and answers as it is told, in turn
    (an exception is raised as a connection's fault), and with success when told nothing."""

    def __init__(self, *answers, hold=None):
        self.answers, self.calls, self.hold = list(answers), [], hold

    def __call__(self, host, port, context, path, body, headers, address=None, deadline=None):
        self.calls.append({"host": host, "port": port, "context": context, "path": path, "body": body,
                           "headers": dict(headers), "address": address, "deadline": deadline})
        if self.hold is not None:
            assert self.hold.wait(fx.HUNG)   # S-1: held until the test lets it go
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

    def __call__(self, host, port, context, path, body, headers, **given):
        return self.stands[headers["Authorization"]](host, port, context, path, body, headers, **given)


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


def sent_total(s, tenant):
    """ADR-0019 decision 6: what an output turned on from the beginning sends - its alarm lines, the server's findings
    and the lines of the administrators' record."""
    return len(s.output_events(tenant)) + len(s.findings(tenant)) + len(s.output_record(tenant))


def outputs(s, transport, tokens, clock_=None):
    return output.Outputs(s, lambda tenant, sealed: tokens.get((tenant, sealed)), clock_ or Times(),
                          transport=transport, threaded=False, resolver=resolver)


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
        events, findings = s.output_events(tenant), s.findings(tenant)
        assert len(events) < len(s.events(tenant))   # A-3: the watch's own lines, of no alarm, are not sent
        assert call["address"] == NAMED   # A-4: the connection to the address judged; TLS checks the name
        assert [e["event"]["raqib2"] for e in got].count("alarm") == len(events) >= 2
        assert not [e for e in got if e["event"].get("kind") == "watch" and not e["event"].get("broken")]
        assert [e["event"]["raqib2"] for e in got].count("finding") == len(findings) >= 1
        record = [e for e in got if e["event"]["raqib2"] == "record"]   # ADR-0019 decision 6: the third stream
        assert [e["event"]["seq"] for e in record] == [r["seq"] for r in s.record(tenant)] and all(
            set(e["event"]) == {"raqib2", "seq", "at", "who", "what", "digest", "prev"} and "host" not in e and
            e["sourcetype"] == "raqib2:record" for e in record)
        server = [e["event"]["received"] if e["event"]["raqib2"] == "alarm" else e["event"]["at"] for e in got]
        assert server == sorted(server)   # three streams merged by the server's time (ADR-0019 A-9)
        assert sorted(e["event"]["seq"] for e in got if e["event"]["raqib2"] == "alarm") == [e["seq"] for e in events]
        for one in got:
            assert set(one) <= {"time", "host", "source", "sourcetype", "index", "event"} and isinstance(
                one["time"], float)
        lines = [e for e in got if e["event"]["raqib2"] == "alarm" and isinstance(e["event"]["line"], dict)]
        first = lines[0]
        assert first["host"] == a["endpoint"] and first["sourcetype"] == "raqib2:alarm"   # no host said: its name
        assert first["event"]["endpoint"] == a["endpoint"] and first["event"]["broken"]   # a break, as what it is
        assert first["time"] == store.millis(first["event"]["line"]["time"]) / 1000.0   # its own time, not receipt's
        texts = [e for e in got if e["event"]["raqib2"] == "alarm" and isinstance(e["event"]["line"], str)]
        assert texts[0]["event"]["line"] == "alpha: no event" and texts[0]["event"]["kind"] == store.NOT_AN_EVENT
        assert texts[0]["time"] == store.millis(fx.at(20)) / 1000.0   # no time of its own: when it was taken
        gap = [e for e in got if e["event"]["raqib2"] == "finding"][0]
        assert gap["sourcetype"] == "raqib2:finding" and "alpha gap detail" in gap["event"]["words"]
        assert tenant not in json.dumps(got)   # the finding's line, which names its tenant, is not sent
        assert s.output(tenant)["waiting"] == {"events": 0, "findings": 0, "record": 0}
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
        assert s.output(tenant)["waiting"] == {"events": 0, "findings": 0, "record": 1}   # the act that turned it
        s.gap_add(tenant, a["endpoint"], "a gap after", fx.at(52))
        assert sender.offer(tenant, fx.at(53)) is True
        assert [e["event"].get("kind") for e in stand.events()] == [None, store.GAP] and len(stand.calls) == 1
        assert stand.events()[0]["event"]["what"] == "alpha act output"   # the act that turned it on, from now
        s.output_set(tenant, fx.output_settings(token=None, enabled=False), fx.at(54), (a["who"], "off"))
        s.output_set(tenant, fx.output_settings(token=None, beginning=True), fx.at(55), (a["who"], "on"))
        assert s.output(tenant)["waiting"] == {"events": len(s.output_events(tenant)), "findings": 2,
                                               "record": len(s.record(tenant))}


# --- decisions 4 and 5: the mark, the same batch again, the failures --------------------------------------------

FAILURES = [
    ((400, {"text": "Incorrect index", "code": 7}), "the index is not one the collector takes (a setting of this "
     "output); the collector answered 400, code 7: Incorrect index"),   # A-1: the setting's, not an event's
    ((401, {"text": "Token is required", "code": 2}), "the collector answered 401, code 2: Token is required"),
    ((401, {"text": "Invalid authorization", "code": 3}), "401, code 3: Invalid authorization"),
    ((403, {"text": "Token disabled", "code": 1}), "the collector answered 403, code 1: Token disabled"),
    ((403, {"text": "Invalid token", "code": 4}), "the collector answered 403, code 4: Invalid token"),
    ((503, {"text": "Server is busy", "code": 9}), "the collector answered 503, code 9: Server is busy"),
    ((500, {"text": "Internal server error", "code": 8}), "500, code 8: Internal server error"),
    ((200, {"text": "Success", "code": 1}), "the collector answered 200, code 1: Success"),   # 200 alone is not it
    ((200, b"<html>not the collector</html>"), "the collector answered 200"),
    ((302, b""), "the collector answered 302 (a redirect: not followed)"),
    ((401, {"text": "line\nbroken\x00" + "x" * 900, "code": 3}), "code 3: line?broken?xxx"),   # plain, bounded
    ((403, {"text": "Invalid token " + TOKEN, "code": 4}), "Invalid token (the token)"),   # A-5: its text out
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
        assert TOKEN not in repr(s.output(tenant)) + repr(s.findings(tenant))
        assert sender.offer(tenant, web.written(s.output(tenant)["next_try"] / 1000.0)) is True   # success at last
        row = s.output(tenant)
        assert row["failures"] == 0 and row["waiting"] == {"events": 0, "findings": 0, "record": 0} and row["sent_at"]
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
        total = sent_total(s, tenant)
        assert sender.offer(tenant, fx.at(51))
        assert [len(c["body"].split(b"\n")) for c in stand.calls] == [2] * (total // 2) + [1] * (total % 2)
        monkeypatch.setattr(output, "BATCH_EVENTS", 100)
        monkeypatch.setattr(output, "BATCH_BYTES", 10)   # each event larger than the bound: sent alone
        s.output_set(tenant, fx.output_settings(token=None, enabled=False), fx.at(52), (a["who"], "off"))
        s.output_set(tenant, fx.output_settings(token=None, beginning=True), fx.at(53), (a["who"], "on"))
        stand.calls.clear()
        total = sent_total(s, tenant)
        assert sender.offer(tenant, fx.at(54))   # ADR-0019 decision 6: its turning off told first, by one call
        assert json.loads(stand.calls[0]["body"])["event"]["what"] == "off"
        assert len(stand.calls) == 1 + min(output.PASS_BATCHES, total) and all(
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
                                                                                                    clock, monkeypatch):
    """ADR-0023 T-1: the tick's wait for a collector is time of the test's own clock, and it took none."""
    with store.open(url) as s:
        waits = fx.own_waits(monkeypatch, fx.OwnClock(), output, joins=True)
        console = web.app(s, factor_key=FACTOR_KEY).console
        console.outputs.resolver = resolver
        a, b = two_tenants(s, tmp_path, console)
        held = threading.Event()
        alpha, beta = Stand(TimeoutError("held"), hold=held), Stand()
        console.outputs.transport = Router({"Splunk " + TOKEN: alpha, "Splunk " + OTHER_TOKEN: beta})
        timer = api.Timer(s, console)
        timer.tick()
        assert waits.at == 0 and a["tenant"] in console.outputs.running   # the tick did not wait for a collector
        fx.until(lambda: s.output(b["tenant"])["waiting"] == {"events": 0, "findings": 0, "record": 0},
                 "beta's lines taken while alpha's collector is still held")
        fx.until(lambda: alpha.calls, "alpha's own call")   # read on GitHub's Windows: its thread may begin after the
        assert len(alpha.calls) == 1 and s.output(a["tenant"])["events_mark"] == 0
        timer.tick()   # alpha's pass runs still: none begun beside it, and it is not waited for
        assert len(alpha.calls) == 1 and waits.at == 0 and a["tenant"] in console.outputs.running
        held.set()
        fx.until(lambda: not console.outputs.running, "the end of alpha's pass")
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
        console.outputs.resolver = resolver
        a, b = two_tenants(s, tmp_path, console)
        beta = Stand()
        console.outputs.transport = Router({"Splunk " + OTHER_TOKEN: beta})   # alpha's: a fault (KeyError)
        calls = []
        real = console.outputs.step

        def counted(tenant):
            calls.append(tenant)
            return real(tenant)

        monkeypatch.setattr(console.outputs, "step", counted)
        monkeypatch.setattr(output, "PASS_SECONDS", 0)   # one batch, then the pass's time is past, always
        api.Timer(s, console).tick()
        assert console.outputs.wait(fx.HUNG)
        assert sorted(calls) == sorted([a["tenant"], b["tenant"]]) and len(beta.calls) == 1
        assert s.output(b["tenant"])["waiting"]["events"] == 0
        faulted = s.output(a["tenant"])   # A-1: the fault that ended alpha's pass is alpha's output's failure
        assert faulted["failure"] == words.output_fault("pass", "KeyError") and faulted["failures"] == 1
        assert faulted["next_try"] > 0 and faulted["events_mark"] == 0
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
    assert TOKEN not in page.text and fx.told(words.output_token_at, row["token_at"]) in page.text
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


def test_the_words_beside_the_button_say_what_setting_the_output_does_and_promise_no_silence(url, clock):
    """ADR-0029 V-2: each thing the sentence says, and the store's own doing of it."""
    s, tenant, _application, c = console(url)
    says = words.DOES["output.set"]
    first, second = "https://collector.example:8088", "https://other.example:8088"
    assert '<div class="does"><p>%s</p><button type="submit">%s' % (escaped(says), words.OUTPUT_SAVE) in (
        c.get("/output").text)
    assert "nothing does" not in says and "sending stops" in says
    assert "each line of the administrators' record" in words.OUTPUT_WHAT_LEAVES   # what the box says was read

    def told():   # by the timer's pass: the destination before, once; then the change takes effect
        row = s.output(tenant)
        s.output_told(tenant, row["told_seq"], clock(), "taken", True)
        assert s.output(tenant)["told"] is None   # once
        return row["told"]["address"]
    s.record_add(tenant, "alpha-admin", "a line kept before", clock())
    assert set_output(c, clock, address=first, beginning="on").status_code == 200
    assert "with From the beginning ticked what the server kept before now goes too" in says
    row = s.output(tenant)
    assert (row["events_mark"], row["findings_mark"], row["record_mark"]) == (0, 0, 0)
    assert row["told"] is None   # none was on before
    assert "given another address, form, kind of destination or trust, is told of that change once, at the " \
           "address it had" in says
    assert set_output(c, clock, address=second).status_code == 200
    assert s.output(tenant)["address"] == second and told() == first
    assert set_output(c, clock, address=second, line_form=store.FORM_OCSF).status_code == 200
    assert told() == second
    assert "an output that is on and is turned off" in says   # rule 4: turned off is no silence either
    assert set_output(c, clock, address=second, line_form=store.FORM_OCSF, enabled=None).status_code == 200
    assert s.output(tenant)["enabled"] == 0 and told() == second
    assert set_output(c, clock, address=first, enabled=None).status_code == 200
    assert s.output(tenant)["told"] is None   # one that is off is told nothing
    assert set_output(c, clock, address=first).status_code == 200   # on again, from now: not what was before
    assert s.output(tenant)["record_mark"] > 0 and "goes to this address from now on" in says
    s.close()


def test_what_waits_goes_to_the_new_address_and_a_trial_already_asked_is_still_sent(url, clock):
    """ADR-0029 W-2: a line that waits when the address of an output that is on is changed, and a trial asked
    before a change and before a turning off: where each goes, and that the sentence says it."""
    s, tenant, _application, c = console(url)
    says, first, second = words.DOES["output.set"], "https://first.example:8088", "https://second.example:8088"
    assert set_output(c, clock, address=first).status_code == 200
    s.record_add(tenant, "alpha-admin", "a line that waits", clock())
    assert act(c, clock, "/output", act="trial").status_code == 200
    assert set_output(c, clock, address=second).status_code == 200
    stand = Stand()
    sending = output.Outputs(s, lambda _tenant, _sealed: TOKEN, clock, transport=stand, threaded=False,
                             resolver=resolver)
    sending.step(tenant)
    sent = [(call["host"], call["body"].decode("ascii")) for call in stand.calls]
    assert [host for host, _body in sent] == [   # the change told; the trial; what waited
        "first.example", "second.example", "second.example"]
    assert "a line that waits" not in sent[0][1] and words.OUTPUT_TRIAL_EVENT in sent[1][1]
    assert "a line that waits" in sent[2][1]
    assert "what is still waiting to be sent goes to the new address" in says
    s.record_add(tenant, "alpha-admin", "a line that stays", clock())
    assert act(c, clock, "/output", act="trial").status_code == 200
    assert set_output(c, clock, address=second, enabled=None).status_code == 200
    del stand.calls[:]
    sending.step(tenant)
    sent = [(call["host"], call["body"].decode("ascii")) for call in stand.calls]
    assert [host for host, _body in sent] == ["second.example"] * 2   # the turning off told; the trial; no more
    assert words.OUTPUT_TRIAL_EVENT in sent[1][1] and not [body for _h, body in sent if "that stays" in body]
    assert "a trial already asked, to the address set here" in says and "One thing is still" not in says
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


def test_the_trial_is_asked_on_the_page_sent_by_the_timer_and_its_answer_said_when_it_has_come(url, clock):
    s, tenant, application, c = console(url)
    page = c.get("/output")
    got = c.post("/output", data={"form": form_of(page), "act": "trial"})
    assert got.status_code == 400 and escaped(words.OUTPUT_TRIAL_NONE) in got.text
    set_output(c, clock, enabled=None)
    outputs_ = application.console.outputs
    stand = Stand(SUCCESS, (403, {"text": "Invalid token", "code": 4}))
    outputs_.transport, outputs_.resolver, outputs_.threaded = stand, resolver, False
    got = act(c, clock, "/output", act="trial")
    assert escaped(words.OUTPUT_TRIAL_ASKED) in got.text and stand.calls == []   # the page waits on no collector
    assert act(c, clock, "/output", act="trial").status_code == 409   # one waits already
    assert escaped(words.OUTPUT_TRIAL_WAITING) in c.get("/output").text
    assert outputs_.offer(tenant, web.now()) is True   # the timer's pass sends it, though the output is off
    (one,) = stand.events()
    assert one["event"]["raqib2"] == "trial" and one["sourcetype"] == "raqib2:trial"
    assert stand.calls[0]["headers"]["Authorization"] == "Splunk " + TOKEN
    assert escaped(words.OUTPUT_TRIAL_OK) in c.get("/output").text
    act(c, clock, "/output", act="trial")
    outputs_.offer(tenant, web.now())
    assert escaped(words.output_trial_failed("the collector answered 403, code 4: Invalid token")) in c.get(
        "/output").text
    assert s.output(tenant)["events_mark"] == 0 and len(stand.calls) == 2   # a trial moves no mark
    said = [r["what"] for r in s.record(tenant) if "trial" in r["what"]]
    assert said == [words.record_output([words.RECORD_TRIAL_ASKED]),
                    words.record_output([words.record_trial(True, None)]),
                    words.record_output([words.RECORD_TRIAL_ASKED]),
                    words.record_output([words.record_trial(True, "the collector answered 403, code 4: Invalid token")])]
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


def tls_stand(tmp_path, answers, slow=None):
    """A collector of the test's own over real TLS on loopback: it keeps each request's path, header and body, and
    answers each with what it is told (a status and a body, and a Location where it redirects). slow: an answer with no
    end, a byte at a time, slow seconds apart, until the far side is gone."""
    authority, cert, key = certificates(tmp_path)
    seen = []

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_POST(self):
            body = self.rfile.read(int(self.headers.get("Content-Length", "0")))
            seen.append({"path": self.path, "authorization": self.headers.get("Authorization"), "body": body,
                         "type": self.headers.get("Content-Type")})   # ADR-0019: a receiver's lines, by form
            status, said = answers.pop(0) if answers else SUCCESS
            data = json.dumps(said).encode("ascii")
            self.send_response(status)
            if status == 302:
                self.send_header("Location", "https://127.0.0.1:%d/elsewhere" % self.server.server_address[1])
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(1 << 30 if slow else len(data)))
            self.end_headers()
            while slow:   # a byte at a time, each within a read's own bound, and never whole
                try:
                    self.wfile.write(b" ")
                    self.wfile.flush()
                except OSError:
                    return
                time.sleep(slow)
            if not slow:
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


def test_over_real_tls_on_loopback_the_trust_given_is_checked_and_a_redirect_is_not_followed(tmp_path, monkeypatch):
    monkeypatch.setattr(output, "REFUSED_ALWAYS", output.REFUSED_ALWAYS[1:])   # the test's own loopback, taken here
    monkeypatch.setattr(output, "own_address", lambda address: False)       # C-2: and not judged as the server's
    server, authority, seen = tls_stand(tmp_path, [SUCCESS, (302, {"text": "moved", "code": 0}), SUCCESS])
    try:
        address = "https://127.0.0.1:%d" % server.server_address[1]
        one = [{"time": 1.5, "event": {"raqib2": "trial"}}]
        assert output.Sender(address, TOKEN, output.trust_judged(authority)).send(one) == ("ok", None)
        assert seen[0]["path"] == output.PATH and seen[0]["authorization"] == "Splunk " + TOKEN
        assert json.loads(seen[0]["body"]) == one[0]
        kind, said = output.Sender(address, TOKEN, output.trust_judged(authority)).send(one)
        assert kind == "failure" and said == "the collector answered 302, code 0: moved (a redirect: not followed)"
        assert [r["path"] for r in seen] == [output.PATH, output.PATH]   # nothing at /elsewhere
        kind, said = output.Sender(address, TOKEN, None).send(one)   # the system's store does not hold the test's
        assert kind == "failure" and said.startswith("the collector's certificate was not trusted") and len(seen) == 2
        (tmp_path / "other").mkdir()
        other, _key, _cert = certificates(tmp_path / "other")   # another authority: not trusted
        kind, said = output.Sender(address, TOKEN, output.trust_judged(other)).send(one)
        assert kind == "failure" and "not trusted" in said and len(seen) == 2
    finally:
        server.shutdown()
        server.server_close()


def test_one_bound_holds_the_whole_call_whatever_the_far_side_does(tmp_path, monkeypatch):
    """A-2: a peer that takes the connection and never shakes hands, and one that answers a byte at a time within
    every read's own bound: each call ends at the one bound, said as such. ADR-0023 T-1: neither peer ever ends by
    itself, and the bound is of the test's own clock, ten minutes of it: a second before it the call still waits."""
    import select
    import socket
    monkeypatch.setattr(output, "REFUSED_ALWAYS", output.REFUSED_ALWAYS[1:])
    monkeypatch.setattr(output, "own_address", lambda address: False)
    monkeypatch.setattr(output, "CALL_SECONDS", 600)
    calls = fx.own_waits(monkeypatch, fx.OwnClock(), output)
    listener = socket.socket()
    listener.bind(("127.0.0.1", 0))
    listener.listen(1)   # it takes the connection and says nothing: no handshake, no answer
    try:
        sender = output.Sender("https://127.0.0.1:%d" % listener.getsockname()[1], TOKEN)
        got = fx.at_its_bound(calls, 600, lambda: sender.send([{"event": {}}]),
                              lambda: select.select([listener], [], [], 0)[0], "its connection")
        assert got == ("answer", ("failure", words.OUTPUT_TIMED_OUT)), got
    finally:
        listener.close()
    server, authority, seen = tls_stand(tmp_path, [], slow=0.05)
    try:
        sender = output.Sender("https://127.0.0.1:%d" % server.server_address[1], TOKEN, output.trust_judged(authority))
        got = fx.at_its_bound(calls, 600, lambda: sender.send([{"event": {}}]), lambda: seen, "its request")
        assert got == ("answer", ("failure", words.OUTPUT_TIMED_OUT)), got
    finally:
        server.shutdown()
        server.server_close()


def test_the_output_s_words_are_ascii_and_the_finding_kinds_have_words():
    for kind in store.FINDING_KINDS:
        assert words.finding_kind(kind) != kind or kind in ("silent", "heard again"), kind
    assert re.fullmatch(r"[ -~]*", words.OUTPUT_WHAT_LEAVES + words.OUTPUT_NOT_MEASURED + words.OUTPUT_NO_KEY)


# --- Amendment A: no pass fails in silence; what leaves; where it may point; the seal; the tick; passes --------

def test_an_event_the_collector_refuses_for_what_it_is_is_sent_alone_then_set_aside_and_the_rest_go(url, tmp_path):
    with store.open(url) as s:
        a = filled(s, tmp_path)
        tenant = a["tenant"]
        refused = (400, {"text": "Invalid data format", "code": 6})
        stand = Stand(refused, SUCCESS, refused)   # the batch, then one by one: the first taken, the second refused
        sender = outputs(s, stand, {(tenant, fx.SEALED_KEY): TOKEN})
        total = sent_total(s, tenant)
        assert sender.offer(tenant, fx.at(51)) is True
        assert [len(c["body"].split(b"\n")) for c in stand.calls] == [total] + [1] * total   # C-1: its finding not sent
        row = s.output(tenant)
        assert row["failures"] == 0 and row["waiting"] == {"events": 0, "findings": 0, "record": 0}
        assert store.OUTPUT_ASIDE not in [json.loads(c["body"].split(b"\n")[0])["event"].get("kind")
                                          for c in stand.calls]
        (aside,) = [f for f in s.findings(tenant) if f["kind"] == store.OUTPUT_ASIDE]
        second = json.loads(stand.calls[2]["body"])["event"]
        what = "alarm line" if second["raqib2"] == "alarm" else "finding"
        assert aside["detail"] == words.output_aside_said(1, what, second["seq"], "the collector answered 400, code "
                                                          "6: Invalid data format") and aside["alarm"] == 1
        assert sender.offer(tenant, fx.at(52)) is False and len(stand.calls) == 1 + total   # nothing waits: it is not
        assert len(s.events(tenant)) == len(a["lines"])   # it stays in the console's store


def test_a_line_not_read_as_its_form_is_sent_as_its_text():
    deep = b"[" * 100000 + b"]" * 100000   # past the reader's depth: RecursionError, sent as its text
    assert output.parsed(deep) == deep.decode("ascii") and output.parsed(b'{"a": NaN}') == '{"a": NaN}'
    assert output.parsed(b'{"a": 1}') == {"a": 1} and output.parsed(b"\xff") == "\ufffd"
    assert output.answer_judged(200, b"[" * 100000) == ("failure", "the collector answered 200")


def test_where_an_address_may_point_is_judged_at_each_sending_and_the_connection_made_to_it(url, tmp_path):
    for address, rule in (("127.0.0.1", "loopback"), ("::1", "loopback"), ("0.0.0.0", "unspecified"),
                          (".".join(["169", "254", "10", "1"]), "link-local"), (":".join(["fe80", "", "1"]), "link-local"), (".".join(["224", "0", "0", "1"]), "multicast"),
                          ("::ffff:127.0.0.1", "loopback")):
        assert rule in output.address_refused(address, True), address
    nobody = lambda address: False   # C-2: the reader of the server's own addresses, given
    assert output.address_refused(PRIVATE_V4, True, nobody) is None and output.address_refused(NAMED, False,
                                                                                                nobody) is None
    assert words.OUTPUT_PRIVATE_NOT_ALLOWED in output.address_refused(PRIVATE_V4, False, nobody)
    with pytest.raises(output.Refused, match="loopback"):
        output.address_judged("https://127.0.0.1:8088")
    with pytest.raises(output.Refused, match="private"):
        output.address_judged(output.SCHEME + PRIVATE_V4 + ":8088", private_ok=False)
    with pytest.raises(output.Refused, match="private"):   # C-2: no default takes a private network's address
        output.address_judged(output.SCHEME + PRIVATE_V4 + ":8088")
    assert output.address_judged(output.SCHEME + PRIVATE_V4 + ":8088", private_ok=True) == (
        output.SCHEME + PRIVATE_V4 + ":8088")
    with store.open(url) as s:
        a = filled(s, tmp_path)
        tenant, stand = a["tenant"], Stand()
        sender = outputs(s, stand, {(tenant, fx.SEALED_KEY): TOKEN})
        sender.resolver = lambda host, port, seconds: [NAMED, "127.0.0.1"]   # a name that answers the machine's own
        assert sender.offer(tenant, fx.at(51)) and stand.calls == []
        assert "loopback" in s.output(tenant)["failure"]
        sender.resolver = lambda host, port, seconds: [PRIVATE_V4]
        sender.private_ok = lambda t: False
        assert sender.offer(tenant, web.written(s.output(tenant)["next_try"] / 1000.0)) and stand.calls == []
        assert words.OUTPUT_PRIVATE_NOT_ALLOWED in s.output(tenant)["failure"]
        sender.private_ok = lambda t: True
        assert sender.offer(tenant, web.written(s.output(tenant)["next_try"] / 1000.0))
        assert stand.calls[0]["address"] == PRIVATE_V4 and stand.calls[0]["host"] == "collector.example"


def test_the_token_is_sealed_under_a_name_no_account_can_have(url, clock):
    s, tenant, application, c = console(url)
    console_ = application.console
    assert web.account_name_problem(output.OWNER) is not None   # no account and no operator of that name
    as_account = console_.seal_as([tenant, "alpha-admin"], TOKEN)
    as_output = console_.seal_as([tenant, output.OWNER], TOKEN)
    assert console_.output_token(tenant, as_account) is None and console_.output_token(tenant, as_output) == TOKEN
    assert console_.unseal_as([tenant, "alpha-admin"], as_output) is None
    s.close()


def test_the_finding_of_a_failing_is_written_by_the_tick_at_its_bound(url, tmp_path, clock):
    with store.open(url) as s:
        a = filled(s, tmp_path)
        tenant = a["tenant"]
        s.output_failed(tenant, "the connection failed (ConnectionRefusedError)", "2026-11-28T10:51:00.000Z")
        assert s.output_failing(tenant, "2026-11-28T11:05:59.000Z") is False   # not yet
        assert s.output_failing(tenant, "2026-11-28T11:06:00.000Z") is True    # at fifteen minutes, no try then
        assert s.output_failing(tenant, "2026-11-28T11:30:00.000Z") is False   # once
        (failing,) = [f for f in s.findings(tenant) if f["kind"] == store.OUTPUT_FAILING]
        assert "failing since 2026-11-28T10:51:00.000Z" in failing["detail"]
        console_ = web.app(s, factor_key=FACTOR_KEY).console
        clock.t = web.seconds("2026-11-28T12:00:00.000Z")
        api.Timer(s, console_).tick()   # the tick asks it of each tenant
        s.output_set(tenant, fx.output_settings(token=None, enabled=False), fx.at(52), (a["who"], "off"))
        (off,) = [f for f in s.findings(tenant) if f["kind"] == store.OUTPUT_OFF]   # A-7: said as what it is
        assert "turned off while failing" in off["detail"] and off["alarm"] == 1
        assert not [f for f in s.findings(tenant) if f["kind"] == store.OUTPUT_WELL]
        assert s.output(tenant)["waiting"] is None   # while off, what waits is not counted


def test_a_mark_moves_only_under_the_settings_the_batch_was_read_under_and_passes_are_bounded(url, tmp_path,
                                                                                            monkeypatch):
    with store.open(url) as s:
        tenants = [filled(s, tmp_path, word)["tenant"] for word in ("alpha", "beta", "gamma")]
        row = s.output(tenants[0])
        marks = (row["events_mark"], row["findings_mark"])
        s.output_set(tenants[0], fx.output_settings(token=None, beginning=True), fx.at(52), ("admin", "set again"))
        assert s.output_sent(tenants[0], marks + (row["record_mark"],), (99, 99, 99), fx.at(53),
                             row["settings"]) is False   # older settings
        assert s.output(tenants[0])["events_mark"] == marks[0]
        stand = Stand()
        sender = outputs(s, stand, {(t, fx.SEALED_KEY): TOKEN for t in tenants})
        monkeypatch.setattr(output, "PASSES_MOST", 2)
        sender.threaded = True
        held = threading.Event()
        stand.hold = held
        begun = sender.dispatch({tenants[0]: 30, tenants[1]: 10, tenants[2]: 20})
        assert begun == [tenants[1], tenants[2]]   # the longest waiting first; the rest wait for a tick
        held.set()
        assert sender.wait(fx.HUNG)
        sender.stop.set()
        assert sender.dispatch({tenants[0]: 30}) == []   # stopped with the server


def test_the_page_says_where_from_when_a_collector_is_found_down_and_offers_from_the_beginning_when_turned_on(
        url, clock):
    s, tenant, application, c = console(url)
    page = c.get("/output")
    for said in (words.OUTPUT_FROM_SERVER, words.OUTPUT_DOWN, words.OUTPUT_BEGINNING):
        assert escaped(said) in page.text
    set_output(c, clock)
    page = c.get("/output")
    assert 'name="beginning"' not in page.text   # on already: nothing to begin
    set_output(c, clock, token="", enabled=None)
    page = c.get("/output")
    assert 'name="beginning"' in page.text and escaped(words.OUTPUT_WAITING_OFF) in page.text
    s.close()


def test_in_a_provider_s_installation_a_private_address_is_taken_only_where_its_operator_allowed_it(url, clock,
                                                                                                    capsys):
    got = provider_installation(url, clock, capsys)
    s, op, key = got["store"], got["op"], got["key"]
    alpha = s.tenant_named("Alpha organisation")
    assert act(op, clock, "/provider", key, act="enter", role="administrator", tenant=alpha,
               reason="the output, a test").status_code == 303
    private = output.SCHEME + PRIVATE_V4 + ":8088"
    refused = act(op, clock, "/output", key, act="set", address=private, token=TOKEN)
    assert refused.status_code == 400 and escaped(words.OUTPUT_PRIVATE_NOT_ALLOWED) in refused.text
    page = op.get("/output")
    op.post("/provider", data={"form": form_of(page), "act": "leave"})
    assert act(op, clock, "/provider", key, act="private", tenant=alpha, allowed="on").status_code == 200
    assert s.output_private(alpha) is True
    assert s.record(alpha, newest=True, limit=1)[0]["what"] == words.record_private(True, "op-one")
    assert s.installation_record(newest=True, limit=1)[0]["what"] == words.record_private_customer(
        "Alpha organisation", True)
    act(op, clock, "/provider", key, act="enter", role="administrator", tenant=alpha, reason="again")
    done = act(op, clock, "/output", key, act="set", address=private, token=TOKEN)
    assert done.status_code == 200 and s.output(alpha)["address"] == private
    s.close()


# --- Amendment C (C-1, C-2, C-4, C-5) --------------------------------------------------------------------------

def test_a_finding_of_the_output_s_own_is_never_sent_by_it(url, tmp_path):
    with store.open(url) as s:
        a = filled(s, tmp_path)
        tenant, stand = a["tenant"], Stand()
        sender = outputs(s, stand, {(tenant, fx.SEALED_KEY): TOKEN})
        assert sender.offer(tenant, fx.at(51)) and s.output(tenant)["waiting"] == {"events": 0, "findings": 0, "record": 0}
        s.output_failed(tenant, "the connection failed (a test)", fx.at(52))
        assert s.output_failing(tenant, "2026-11-28T11:10:00.000Z")   # the output's failing, a finding of its own
        s.output_aside(tenant, 2, words.output_aside_said(2, "finding", 3, "told"), fx.at(53))
        held = [f["kind"] for f in s.findings(tenant)]
        assert store.OUTPUT_FAILING in held and store.OUTPUT_ASIDE in held
        assert s.output_findings(tenant, after=0) == [f for f in s.findings(tenant) if f["kind"] not in
                                                       store.OUTPUT_KINDS]
        assert s.output(tenant)["waiting"] == {"events": 0, "findings": 0, "record": 0}   # nothing waits: those are never sent
        calls = len(stand.calls)
        assert sender.offer(tenant, "2026-11-28T11:30:00.000Z") is False and len(stand.calls) == calls


def test_the_events_set_aside_in_one_pass_make_one_finding_with_their_count_and_the_first_named(url, tmp_path):
    with store.open(url) as s:
        a = filled(s, tmp_path)
        tenant = a["tenant"]
        refused = (400, {"text": "Event field is blank", "code": 13})   # C-4: a blank event is the event's
        total = sent_total(s, tenant)
        stand = Stand(refused, SUCCESS, *[refused] * total)   # the batch, then each alone: the first taken, every
        sender = outputs(s, stand, {(tenant, fx.SEALED_KEY): TOKEN})   # other refused for what it is
        assert sender.offer(tenant, fx.at(51)) is True and len(stand.calls) == 1 + total
        (aside,) = [f for f in s.findings(tenant) if f["kind"] == store.OUTPUT_ASIDE]
        first = json.loads(stand.calls[2]["body"])["event"]
        what = "alarm line" if first["raqib2"] == "alarm" else "finding"
        assert aside["detail"] == words.output_aside_said(total - 1, what, first["seq"], "the collector answered 400, "
                                                          "code 13: Event field is blank")
        assert s.output(tenant)["waiting"] == {"events": 0, "findings": 0, "record": 0}   # and the aside finding is not sent
        assert sender.offer(tenant, fx.at(52)) is False and len(stand.calls) == 1 + total


def test_one_event_too_large_alone_is_set_aside_and_a_batch_too_large_is_sent_one_by_one(url, tmp_path):
    assert output.answer_judged(400, b'{"text": "Indexed fields", "code": 15}')[0] == "event"
    assert output.answer_judged(413, b'{"text": "Content too large", "code": 27}')[0] == "event"
    with store.open(url) as s:
        a = filled(s, tmp_path)
        tenant = a["tenant"]
        total = sent_total(s, tenant)
        large = (413, {"text": "Content too large", "code": 27})
        stand = Stand(large, large)   # the batch, then the first alone: too large; the rest taken
        sender = outputs(s, stand, {(tenant, fx.SEALED_KEY): TOKEN})
        assert sender.offer(tenant, fx.at(51)) is True and len(stand.calls) == 1 + total
        (aside,) = [f for f in s.findings(tenant) if f["kind"] == store.OUTPUT_ASIDE]
        assert aside["detail"].startswith("the collector refused 1 event for what it is") and s.output(tenant)[
            "failures"] == 0


def test_whose_an_address_is_the_machine_s_own_this_network_and_what_an_ipv6_address_carries():
    own = {"192.0.2.77"}   # what the reader says the server's own system answers for (the test's)
    reader = lambda address: address in own
    assert words.OUTPUT_OWN_ADDRESS in output.address_refused("192.0.2.77", True, reader)
    assert output.address_refused("192.0.2.78", True, reader) is None
    for inside in (str(ipaddress.IPv4Address(0x00010203)), str(ipaddress.IPv4Address(0x00FFFFFF))):   # all of
        # 0.0.0.0/8, beyond 0.0.0.0 (built from their numbers)
        assert words.OUTPUT_THIS_NETWORK in output.address_refused(inside, True, reader), inside
    loop = ".".join(["127", "0", "0", "1"])
    v4 = lambda text: int(ipaddress.IPv4Address(text))
    v6 = lambda number: str(ipaddress.IPv6Address(number))   # each form built from its numbers (RFC 4291, 3056,
    carrying = {                                             # 4380, 6052), no address written as one
        "mapped": v6(0xFFFF << 32 | v4(loop)),
        "compatible": v6(v4(loop)),
        "6to4": v6(0x2002 << 112 | v4(loop) << 80 | 1),
        "NAT64": v6(0x64FF9B << 96 | v4(loop)),
        "Teredo": v6(0x20010000 << 96 | v4("192.0.2.1") << 64 | (~v4(loop) & 0xFFFFFFFF)),   # its client, inverted
    }
    for form, address in carrying.items():
        assert "loopback" in output.address_refused(address, True, reader), form
    assert words.OUTPUT_OWN_ADDRESS in output.address_refused(v6(0xFFFF << 32 | v4("192.0.2.77")), True, reader)
    private_6to4 = v6(0x2002 << 112 | v4(PRIVATE_V4) << 80 | 1)
    assert words.OUTPUT_PRIVATE_NOT_ALLOWED in output.address_refused(private_6to4, False, reader)
    assert output.address_refused(v6(0x20010DB8 << 96 | 1), True, reader) is None   # carries none: itself alone
    assert output.own_address(loop) is True   # the system's own reader: its loopback is its own


def test_the_one_bound_holds_through_the_tls_handshake_of_a_peer_slow_within_it(monkeypatch):
    """C-5: a peer that begins the handshake and goes on with it a byte at a time, each within a read's own bound:
    the call ends at the one bound, the socket within the watchdog's reach while the handshake runs. ADR-0023 T-1: the
    peer goes on until the call has ended, and the bound is of the test's own clock."""
    import socket
    calls = fx.own_waits(monkeypatch, fx.OwnClock(), output)
    listener = socket.socket()
    listener.bind(("127.0.0.1", 0))
    listener.listen(1)
    done, shaking = threading.Event(), threading.Event()

    def slow_peer():
        conn, _addr = listener.accept()
        with conn:
            conn.settimeout(fx.HUNG)
            try:
                conn.recv(4096)   # the client's hello
                conn.sendall(b"\x16\x03\x03\x40\x00")   # a handshake record of 16384 bytes, begun
                while not done.wait(0.05):
                    conn.sendall(b"\x02")
                    shaking.set()
            except OSError:
                pass

    peer = threading.Thread(target=slow_peer, daemon=True)
    peer.start()
    try:
        kind, got = fx.at_its_bound(calls, 600, lambda: output.https_post(
            "collector.example", listener.getsockname()[1], output.context_of(None), output.PATH, b"{}", {},
            address="127.0.0.1", deadline=600), shaking.is_set, "the handshake's first bytes")
        assert kind == "raised" and isinstance(got, TimeoutError), got
    finally:
        done.set()
        listener.close()
        peer.join(fx.HUNG)


# --- ADR-0012 C-13 (P3.3b): the prefixes that carry an IPv4 address; the aside finding before its marks ------------

def test_nat64_s_prefix_for_local_use_and_isatap_s_form_carry_an_ipv4_address_judged_as_any(monkeypatch):
    """C-13 (G-5): RFC 8215's prefix, read at each place RFC 6052 gives where that place may be (its u octet and its
    suffix nought), and ISATAP's interface identifier (RFC 5214, its u bit either way). Built from their numbers."""
    reader = lambda address: False
    v4 = lambda text: int(ipaddress.IPv4Address(text))
    v6 = lambda number: str(ipaddress.IPv6Address(number))
    local = int(output.NAT64_LOCAL.network_address)
    loop = ".".join(["127", "0", "0", "1"])
    at96 = v6(local | v4(loop))   # a /96 taken from it: the address in its last 32 bits
    assert "loopback" in output.address_refused(at96, True, reader)
    packed = ipaddress.IPv4Address(PRIVATE_V4).packed   # a /48: two bytes, the u octet, two bytes, a suffix nought
    at48 = v6(local | int.from_bytes(packed[:2], "big") << 64 | int.from_bytes(packed[2:], "big") << 40)
    assert words.OUTPUT_PRIVATE_NOT_ALLOWED in output.address_refused(at48, False, reader)
    public = v6(local | v4("192.0.2.1"))
    assert output.address_refused(public, True, reader) is None   # the /96's own reading alone: taken
    for u in (0x00005EFE, 0x02005EFE):
        isatap = v6(0x20010DB8 << 96 | u << 32 | v4(PRIVATE_V4))
        assert words.OUTPUT_PRIVATE_NOT_ALLOWED in output.address_refused(isatap, False, reader), hex(u)
    assert output.address_refused(v6(0x20010DB8 << 96 | 0x00005EFE << 32 | v4("192.0.2.1")), True, reader) is None


def test_the_aside_finding_is_written_in_the_write_that_moves_the_marks_and_never_after_them(url, tmp_path,
                                                                                          monkeypatch):
    """C-13 (G-6): where the finding of the events set aside cannot be written, the marks do not move past them: the
    pass is the output's failure, and the next pass sends them again."""
    with store.open(url) as s:
        a = filled(s, tmp_path)
        tenant = a["tenant"]
        refused = (400, {"text": "Event field is blank", "code": 13})
        total = sent_total(s, tenant)
        stand = Stand(refused, SUCCESS, *[refused] * total)   # the first alone taken (ADR-0019 A-3)
        sender = outputs(s, stand, {(tenant, fx.SEALED_KEY): TOKEN})
        own = fx.store_of(s, tenant)   # ADR-0023: the customer's own store
        real = own._finding

        def no_aside(c, tenant_, kind, *args, **kwargs):
            if kind == store.OUTPUT_ASIDE:
                raise store.StoreError("the finding could not be written (a test)")
            return real(c, tenant_, kind, *args, **kwargs)
        monkeypatch.setattr(own, "_finding", no_aside)
        assert sender.offer(tenant, fx.at(51)) is True
        marks = (s.output(tenant)["events_mark"], s.output(tenant)["findings_mark"])   # past the first, taken
        assert marks != (0, 0) and s.output(tenant)["failures"] == 1
        assert [f for f in s.findings(tenant) if f["kind"] == store.OUTPUT_ASIDE] == []
        monkeypatch.setattr(own, "_finding", real)
        stand.answers = [refused] + [SUCCESS] + [refused] * total
        sender.run(tenant)   # the next pass (its wait aside: the pass itself, as the timer begins it)
        (aside,) = [f for f in s.findings(tenant) if f["kind"] == store.OUTPUT_ASIDE]
        assert aside["detail"].startswith("the collector refused %d event" % (total - 2))
        assert s.output(tenant)["waiting"] == {"events": 0, "findings": 0, "record": 0}
