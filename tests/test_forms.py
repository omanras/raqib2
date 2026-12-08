"""ADR-0019: what leaves, in the forms other systems read - the present form held byte for byte as it was before
this task (decision 1), the reader of a kept line by the engine's contract (2), OCSF 1.3.0 by the engine's ruled
mapping (3), CEF with its escapes, keys, bounds and counts (4), techniques and levels by fixed tables (5), the
record as a third stream (6). Each form's own grammar read back by parsers of the standard library (12); nothing
here is any other system's own parser, nor the standard's validator."""

import ast
import copy
import json
import os
import re

import pytest
import server_fixtures as fx
from raqib import event
from raqib2 import __version__
from raqib2.server import forms, output, store, words
from test_output import (NAMED, SUCCESS, TOKEN, Router, Stand, console, filled, outputs, resolver,  # noqa: F401
                         set_output, tls_stand)
from test_server_provider import act  # noqa: F401
from test_server_web import FACTOR_KEY, clock, escaped, url  # noqa: F401

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

LINE = (b'{"alarm":true,"id":"run-1:3","kind":"finding","n":3,"severity":"high","summary":"a summary \\u00e9",'
        b'"time":"2026-11-28T10:00:03.000Z"}')
ROWS = [
    {"seq": 7, "endpoint": "alpha-endpoint.example", "line": LINE, "digest": "ab" * 32, "kind": "finding",
     "broken": None, "reason": None, "received": "2026-11-28T10:00:10.000Z"},
    {"seq": 8, "endpoint": "alpha-endpoint.example", "line": b"alpha: no event", "digest": "cd" * 32, "kind": None,
     "broken": "not an event", "reason": "not JSON", "received": "2026-11-28T10:00:20.000Z"},
    {"seq": 9, "endpoint": "alpha-endpoint.example", "line": b"", "digest": "ef" * 32, "kind": None, "broken": "names",
     "reason": "only its digest came: the line is on the endpoint", "received": "2026-11-28T10:00:30.000Z"},
]
PLAIN = {"target_index": None, "source": None, "sourcetype": None}
NAMED = {"target_index": "main", "source": "raqib2", "sourcetype": "ours:own"}
FINDINGS = [
    {"seq": 4, "endpoint": "alpha-endpoint.example", "kind": "gap", "detail": "alpha gap detail",
     "at": "2026-11-28T10:00:34.000Z", "heard": None, "beat": None},
    {"seq": 5, "endpoint": None, "kind": "silent", "detail": None, "at": "2026-11-28T10:01:34.000Z",
     "heard": "2026-11-28T10:00:00.000Z", "beat": 60},
]
# the bytes the present form made before ADR-0019 was built (read from the code at the task's first commit)
EVENT_OF = (b'"event":{"raqib2":"alarm","endpoint":"alpha-endpoint.example","seq":7,"received":"2026-11-28T10:00:10.000Z",'
            b'"line":{"alarm":true,"id":"run-1:3","kind":"finding","n":3,"severity":"high","summary":"a summary '
            b'\\u00e9","time":"2026-11-28T10:00:03.000Z"},"kind":"finding"}')
TEXT_OF = (b'"event":{"raqib2":"alarm","endpoint":"alpha-endpoint.example","seq":8,"received":"2026-11-28T10:00:20.000Z",'
           b'"line":"alpha: no event","kind":"not an event","broken":"not an event","reason":"not JSON"}')
DIGEST_OF = (b'"event":{"raqib2":"alarm","endpoint":"alpha-endpoint.example","seq":9,'
             b'"received":"2026-11-28T10:00:30.000Z","line":null,"digest":"' + b"ef" * 32 + b'","kind":"break",'
             b'"broken":"names","reason":"only its digest came: the line is on the endpoint"}')
HOST = b'"host":"alpha-host.example",'
PLAIN_TAIL, NAMED_TAIL = b'"sourcetype":"raqib2:alarm"}', b'"index":"main","source":"raqib2","sourcetype":"ours:own"}'
PRESENT = [
    b'{"time":1795860003.0,' + EVENT_OF + b',' + HOST + PLAIN_TAIL,
    b'{"time":1795860003.0,' + EVENT_OF + b',' + HOST + NAMED_TAIL,
    b'{"time":1795860020.0,' + TEXT_OF + b',' + HOST + PLAIN_TAIL,
    b'{"time":1795860020.0,' + TEXT_OF + b',' + HOST + NAMED_TAIL,
    b'{"time":1795860030.0,' + DIGEST_OF + b',' + HOST + PLAIN_TAIL,
    b'{"time":1795860030.0,' + DIGEST_OF + b',' + HOST + NAMED_TAIL,
]
PRESENT_FINDINGS = [
    b'{"time":1795860034.0,"event":{"raqib2":"finding","endpoint":"alpha-endpoint.example","kind":"gap","words":"a '
    b'gap in what it sent: alpha gap detail","seq":4,"at":"2026-11-28T10:00:34.000Z"},"host":"alpha-host.example",'
    b'"sourcetype":"raqib2:finding"}',
    b'{"time":1795860094.0,"event":{"raqib2":"finding","endpoint":null,"kind":"silent","words":"silent","seq":5,'
    b'"at":"2026-11-28T10:01:34.000Z","heard":"2026-11-28T10:00:00.000Z","beat":60},"sourcetype":"raqib2:finding"}',
]


# --- decision 1: the present form, unchanged -------------------------------------------------------------------

def test_the_present_form_leaves_byte_for_byte_as_it_did_before_the_forms():
    made = [output.encoded(output.alarm_event(row, "alpha-host.example", given)) for row in ROWS
            for given in (PLAIN, NAMED)]
    assert made == PRESENT
    made = [output.encoded(output.finding_event(row, "alpha-host.example" if row["endpoint"] else None, PLAIN))
            for row in FINDINGS]
    assert made == PRESENT_FINDINGS


# --- decision 2: the reader, held to the engine's contract ------------------------------------------------------

FACTS = event.facts({"run": "run-1", "mode": "host", "platform": "linux"}, host="host.example", beat=60.0)


def engine_finding(**more):
    entry = dict({"rule_id": "NET-TOOL", "class": "net", "kind": "tree", "severity": "high",
                  "summary": "a tool fetched", "pid": 4242, "image": "curl", "round": 2, "named": "named",
                  "tree": "4242:curl:-", "notice": "sent"}, **more)
    return event.finding(entry, FACTS, "2026-11-28T10:00:03.000Z", 3, "finding:1", rule={"attack": ["T1105"],
                                                                                        "fp_budget": 0.05})


def engine_hole():
    return event.hole({"kind": "reader", "detail": "failed", "round": 3, "notice": "sent"}, FACTS,
                      "2026-11-28T10:00:04.000Z", 4, "hole:1", rev=2)


def engine_events():
    return [engine_finding(), engine_hole(), event.note("a note", FACTS, "2026-11-28T10:00:05.000Z", 5, "note:1"),
            event.watch_start({}, FACTS, "2026-11-28T10:00:00.000Z", 1)]


def flat(ev):
    return {("%s.%s" % (k, n) if isinstance(v, dict) else k): (w if isinstance(v, dict) else v)
            for k, v in ev.items() for n, w in (v.items() if isinstance(v, dict) else [(None, None)])}


def raw(ev):
    return event.line(ev).encode("ascii")


def test_the_reader_reads_the_keys_the_engine_s_contract_names_and_no_other():
    assert set(forms.contract()) == set(event.TYPES) - set(event.PARTS)   # every leaf of the contract, by its name
    for ev in engine_events():
        assert event.check(ev) == []
        got, not_read = forms.read(raw(ev))
        assert got == flat(ev) and not_read == [], ev["kind"]
    got, not_read = forms.read(raw(dict(engine_finding(), extra="not of the contract")))
    assert "extra" not in got and not_read == []


def test_a_key_of_another_type_or_one_its_kind_requires_and_lacks_is_named_never_filled():
    ev = engine_finding()
    for key in forms.contract():   # each key of the contract, given a value of no type of the engine's
        bad = copy.deepcopy(ev)
        head, _, tail = key.partition(".")
        if tail:
            bad.setdefault(head, {})[tail] = {"x": 1}
        else:
            bad[head] = {"x": 1}
        got, not_read = forms.read(raw(bad))
        assert key not in got and key in not_read, key
    for key in event.REQUIRED["finding"] + event.BASE:
        bad = copy.deepcopy(ev)
        head, _, tail = key.partition(".")
        (bad[head].pop(tail) if tail else bad.pop(head))
        if head in bad and bad[head] == {}:
            bad.pop(head)
        got, not_read = forms.read(raw(bad))
        assert key in not_read and key not in got, key
    bad = dict(ev, severity="severe", kind="other")   # a word that is not the engine's
    assert set(forms.read(raw(bad))[1]) >= {"severity", "kind"}
    for line in (b"", b"no event", b"[1, 2]", b'{"a": NaN}', b"\xff", b"[" * 100000):
        assert forms.read(line) == ({}, [forms.NOT_READ_LINE])


# --- decision 3: OCSF, by the engine's ruled mapping (C-11) -------------------------------------------------------

def c11():
    """The engine's own ruled mapping, read from its tests' constant (engine/tests/test_event.py, C11) - not
    copied, so that a change there is a change here."""
    with open(os.path.join(ROOT, "engine", "tests", "test_event.py"), encoding="utf-8") as handle:
        tree = ast.parse(handle.read())
    (node,) = [n.value for n in tree.body if isinstance(n, ast.Assign) and [getattr(x, "id", None) for x in n.targets]
               == ["C11"]]
    return ast.literal_eval(node)


def at_path(obj, dotted):
    """The values at an OCSF path (a[] steps into each element), [] where there is none."""
    found = [obj]
    for step in dotted.split("."):
        each = step.endswith("[]")
        step = step[:-2] if each else step
        found = [one[step] for one in found if isinstance(one, dict) and step in one]
        if each:
            found = [x for one in found if isinstance(one, list) for x in one]
    return found


def alarm_row(line, seq=7, received="2026-11-28T10:00:10.000Z", broken=None, reason=None):
    return {"seq": seq, "endpoint": "alpha-endpoint.example", "line": line, "digest": event.digest(line) if line
            else "ef" * 32, "kind": None, "broken": broken, "reason": reason, "received": received}


OCSF_TYPES = {   # decision 12: OCSF's fields and types, by a table of the test's own (from the standard as known here)
    "class_uid": int, "class_name": str, "category_uid": int, "category_name": str, "activity_id": int,
    "activity_name": str, "type_uid": int, "type_name": str, "severity_id": int, "severity": str, "time": int,
    "time_dt": str, "message": str, "raw_data": str, "is_alert": bool, "status_detail": str, "metadata": dict,
    "metadata.version": str, "metadata.product.name": str, "metadata.product.vendor_name": str,
    "metadata.product.version": str, "metadata.uid": str, "metadata.correlation_uid": str,
    "metadata.log_name": str, "metadata.sequence": int, "metadata.profiles": list, "finding_info.uid": str,
    "finding_info.title": str, "finding_info.desc": str, "finding_info.analytic.uid": str,
    "finding_info.analytic.type_id": int, "finding_info.attacks": list, "evidences": list, "device.hostname": str,
    "device.type_id": int, "unmapped": dict}
DETECTION_REQUIRED = ("activity_id", "category_uid", "class_uid", "finding_info", "finding_info.uid",
                      "finding_info.title", "metadata", "metadata.version", "metadata.product", "severity_id",
                      "time", "type_uid")
BASE_REQUIRED = ("activity_id", "category_uid", "class_uid", "metadata", "metadata.version", "metadata.product",
                 "severity_id", "time", "type_uid")


def typed_as_the_table(obj):
    for path, kind in OCSF_TYPES.items():
        for value in at_path(obj, path):
            assert isinstance(value, kind) and not (kind is int and isinstance(value, bool)), (path, value)
    required = DETECTION_REQUIRED if obj["class_uid"] == 2004 else BASE_REQUIRED
    for path in required:
        assert at_path(obj, path), path
    assert obj["type_uid"] == obj["class_uid"] * 100 + obj["activity_id"]
    assert json.loads(json.dumps(obj, allow_nan=False)) == obj


def test_each_row_of_the_engine_s_mapping_read_and_not_read():
    mapping = c11()
    assert set(mapping) == {"kind", "rev", "time", "severity", "alarm", "id", "about", "hole.kind", "summary",
                            "rule.id", "rule.class", "rule.attack", "subject.pid", "subject.image", "watch.host",
                            "watch.version", "knocked.status"}
    for key, (paths, _ecs) in mapping.items():
        ev = engine_hole() if key == "hole.kind" else engine_finding()
        made, _counts = forms.ocsf_line(alarm_row(raw(ev)), "alpha-host.example")
        typed_as_the_table(made)
        assert made["class_uid"] == 2004, key
        for path in paths:
            assert at_path(made, path.replace("unmapped.raqib.", "unmapped.raqib.")), (key, path)
        bad = copy.deepcopy(ev)   # not read: of another type
        head, _, tail = key.partition(".")
        if tail:
            bad[head][tail] = {"x": 1}
        else:
            bad[head] = {"x": 1}
        made, counts = forms.ocsf_line(alarm_row(raw(bad)), "alpha-host.example")
        typed_as_the_table(made)
        assert key in made["unmapped"]["raqib2"]["not_read"] and counts["unread"] == 1, key
        assert made["raw_data"] == raw(bad).decode("ascii")   # the line whole, always
        if key in ("kind", "rev", "about", "rule.id", "hole.kind"):   # what the class requires: a Base Event
            assert made["class_uid"] == 0 and counts["based"] == (0 if key == "kind" else 1), key
            if key != "kind":
                assert made["unmapped"]["raqib2"]["gap"], key
            continue
        assert made["class_uid"] == 2004, key
        for path in paths:
            if path in ("finding_info.title", "metadata.product.name"):
                continue   # the rule's id titles it still; the product is named always
            if key == "time":
                assert made["time"] == store.millis("2026-11-28T10:00:10.000Z") and "receipt" in made[
                    "unmapped"]["raqib2"]["time"]   # the time of receipt, said as such
                break
            if key == "severity":
                assert made["severity_id"] == 0 and made["severity"] == "Unknown"   # the standard's own Unknown
                break
            assert not at_path(made, path), (key, path)


def test_the_engine_s_finding_as_a_detection_finding_with_nothing_made_up():
    ev = engine_finding()
    made, counts = forms.ocsf_line(alarm_row(raw(ev)), "alpha-host.example")
    assert counts == {"unread": 0, "based": 0}
    assert (made["class_uid"], made["category_uid"], made["activity_id"], made["type_uid"]) == (2004, 2, 1, 200401)
    assert made["severity_id"] == 4 and made["time"] == store.millis(ev["time"]) and made["time_dt"] == ev["time"]
    assert made["metadata"]["uid"] == "run-1:3" and made["finding_info"]["uid"] == "run-1/finding:1" == made[
        "metadata"]["correlation_uid"]
    assert made["metadata"]["product"] == {"name": "Raqib", "vendor_name": "Raqib", "version": ev["watch"]["version"]}
    assert made["metadata"]["version"] == "1.3.0" and made["metadata"]["log_name"] == "alarm"
    assert made["finding_info"]["attacks"] == [{"technique": {"uid": "T1105"}}]   # no name or tactic added
    assert made["finding_info"]["analytic"]["uid"] == made["finding_info"]["title"] == "NET-TOOL"
    assert made["evidences"] == [{"process": {"pid": 4242, "name": "curl"}}] and made["is_alert"] is True
    assert made["unmapped"]["raqib"]["rule"]["class"] == "net" and made["unmapped"]["raqib"]["n"] == 3
    assert made["unmapped"]["raqib2"]["key"] == "alarm:7" and made["status_detail"] == "sent"
    assert made["raw_data"] == event.line(ev)
    hole, _ = forms.ocsf_line(alarm_row(raw(engine_hole())), None)
    assert hole["finding_info"]["title"] == "reader" and hole["activity_id"] == 2 and hole["severity_id"] == 3
    note, _ = forms.ocsf_line(alarm_row(raw(engine_events()[2])), None)   # a Base Event: id, summary; the rest in
    assert note["class_uid"] == 0 and note["message"] == "a note" and note["metadata"]["uid"] == "run-1:5"   # the
    assert note["unmapped"]["raqib"]["kind"] == "note" and note["unmapped"]["raqib"]["watch"]["host"] == (   # name-
        "host.example") and "device" not in note                                                        # space
    none = dict(ev, rule=dict(ev["rule"], attack=[]))
    made, _ = forms.ocsf_line(alarm_row(raw(none)), None)
    assert made["finding_info"]["attacks"] == [] and "rule.attack" not in made["unmapped"]["raqib2"].get(
        "not_read", [])   # declared none, told apart from not read


def test_a_line_that_is_no_event_and_a_break_of_its_digest_alone_leave_as_base_events_said_as_what_they_are():
    made, counts = forms.ocsf_line(alarm_row(b"alpha: no event", broken="not an event", reason="not JSON"), "h.example")
    typed_as_the_table(made)
    assert made["class_uid"] == 0 and made["raw_data"] == "alpha: no event" and made["severity_id"] == 0
    assert made["unmapped"]["raqib2"]["not_read"] == ["line"] and made["unmapped"]["raqib2"]["broken"] == (
        "not an event") and counts["unread"] == 1
    made, _ = forms.ocsf_line(alarm_row(b"", broken="names", reason=store.DIGEST_ONLY), None)
    assert "raw_data" not in made and made["unmapped"]["raqib2"]["digest"] == "ef" * 32
    assert made["time"] == store.millis("2026-11-28T10:00:10.000Z")


def test_the_server_s_findings_and_the_record_s_lines_in_ocsf_by_their_kind_and_order_number():
    finding = dict(FINDINGS[0], alarm=1, digest="12" * 32)
    made, _ = forms.ocsf_finding(finding, "alpha-host.example")
    typed_as_the_table(made)
    assert made["class_uid"] == 2004 and made["finding_info"]["uid"] == "finding:4" and made["severity_id"] == 3
    assert made["finding_info"]["title"] == "a gap in what it sent" and made["is_alert"] is True
    assert made["metadata"]["product"] == {"name": "Raqib 2", "vendor_name": "Raqib", "version": __version__}
    quiet, _ = forms.ocsf_finding(dict(FINDINGS[1], alarm=0, digest="34" * 32), None)
    assert quiet["severity_id"] == 1 and quiet["is_alert"] is False and "device" not in quiet
    record = {"seq": 3, "at": "2026-11-28T10:00:31.000Z", "who": "alpha-admin", "what": "alpha act two",
              "digest": "56" * 32, "prev": "78" * 32}
    made, _ = forms.ocsf_record(record)
    typed_as_the_table(made)
    assert made["class_uid"] == 0 and made["message"] == "alpha act two" and made["severity_id"] == 1
    assert made["unmapped"]["raqib2"] == dict(record, key="record:3", stream="record")


# --- decision 4: CEF, by a parser of the form's grammar (the standard library's re) ------------------------------

HEADER = re.compile(r"CEF:(\d+)\|((?:[^|\\]|\\.)*)\|((?:[^|\\]|\\.)*)\|((?:[^|\\]|\\.)*)\|"
                    r"((?:[^|\\]|\\.)*)\|((?:[^|\\]|\\.)*)\|((?:[^|\\]|\\.)*)\|(.*)\Z", re.S)
PAIR = re.compile(r"([A-Za-z0-9]+)=((?:[^\\=]|\\.)*?)(?= [A-Za-z0-9]+=|\Z)", re.S)
ESCAPES = {"\\\\": "\\", "\\|": "|", "\\=": "=", "\\n": "\n", "\\r": "\r"}


def unescaped(text, allowed):
    return re.sub(r"\\(.)", lambda m: ESCAPES["\\" + m.group(1)] if "\\" + m.group(1) in allowed else "!", text)


def cef_parsed(line):
    """A CEF line read by its grammar: (its seven header fields, {key: value}), each unescaped by the form's rules."""
    assert line.isascii() and "\n" not in line and "\r" not in line
    found = HEADER.match(line)
    assert found, line
    head = [unescaped(part, ("\\\\", "\\|")) for part in found.groups()[:7]]
    rest, pairs, at = found.group(8), {}, 0
    for one in PAIR.finditer(rest):
        assert one.start() == at, (rest, at)
        pairs[one.group(1)] = unescaped(one.group(2), ("\\\\", "\\=", "\\n", "\\r"))
        at = one.end() + 1
    assert at >= len(rest), rest
    for key in list(pairs):
        if key.endswith("Label"):
            pairs[pairs.pop(key)] = pairs.pop(key[:-5])
    return head, pairs


PLAIN_VALUES = "a\\b=c|d e=f \\= |x= y"   # each character CEF escapes, in a plain value


def test_every_escape_of_cef_there_and_back_and_what_is_replaced_and_cut_is_counted():
    ev = engine_finding(summary=PLAIN_VALUES, image="tool|one\\two=three", rule_id="NET-TOOL")
    line, counts = forms.cef_alarm(alarm_row(raw(ev)), "alpha-host.example")
    head, pairs = cef_parsed(line)
    assert head == ["0", "Raqib", "Raqib 2", __version__, "NET-TOOL", forms.CEF_NAMES["finding"], "8"]
    assert pairs["msg"] == PLAIN_VALUES and pairs["sproc"] == "tool|one\\two=three" and pairs["spid"] == "4242"
    assert pairs["techniques"] == "T1105" and pairs["digest"] == event.digest(raw(ev)) and pairs["event id"] == (
        "run-1:3") and pairs["externalId"] == "alarm:7" and pairs["cat"] == "alarm"
    assert pairs["rt"] == str(store.millis(ev["time"])) and pairs["deviceExternalId"] == "alpha-endpoint.example"
    assert pairs["dvchost"] == "alpha-host.example" and "not read" not in pairs and counts["unread"] == 0
    assert head[4] == forms.header_escaped(head[4]) and "|" not in head[5]   # the class and the name: never a text
    for signature, values in (("a|b\\c", {"msg": "m"}),):   # the header's own escapes, there and back
        made, _ = forms.cef_line(signature, "x|y\\z", "1", values)
        assert cef_parsed(made)[0][4:6] == ["a|b\\c", "x|y\\z"]
    odd = engine_finding(summary="caf\u00e9\x01line\nbreak\r" + "x" * 2000)
    line, counts = forms.cef_alarm(alarm_row(raw(odd)), None)
    _head, pairs = cef_parsed(line)
    assert pairs["msg"].startswith("caf??line?break?") and pairs["msg"].endswith(forms.CUT_MARK)
    assert len(pairs["msg"]) == 1023 and counts["replaced"] == 4 and counts["cut"] == 1
    assert pairs["replaced"] == "4" and pairs["cut"] == "1"


def test_cef_s_levels_techniques_declared_none_and_not_read_and_the_line_s_bound(monkeypatch):
    for word, want in (("high", "8"), ("medium", "5"), ("low", "3")):
        line, _ = forms.cef_alarm(alarm_row(raw(engine_finding(severity=word))), None)
        assert cef_parsed(line)[0][6] == want
    hole, _ = forms.cef_alarm(alarm_row(raw(engine_hole())), None)
    assert cef_parsed(hole)[0][4:] == ["hole", forms.CEF_NAMES["hole"], "5"]   # no rule: its kind
    ev = engine_finding()
    none = dict(ev, rule=dict(ev["rule"], attack=[]))
    assert cef_parsed(forms.cef_alarm(alarm_row(raw(none)), None)[0])[1]["techniques"] == forms.DECLARED_NONE
    unread = dict(ev, rule=dict(ev["rule"], attack="T1105"), severity="severe")
    _head, pairs = cef_parsed(forms.cef_alarm(alarm_row(raw(unread)), None)[0])
    assert "techniques" not in pairs and pairs["not read"] == "rule.attack,severity" and _head[6] == "Unknown"
    _head, pairs = cef_parsed(forms.cef_alarm(alarm_row(b"no event"), None)[0])
    assert _head[4:6] == ["line", forms.CEF_NAMES["line"]] and pairs["not read"] == "line"
    monkeypatch.setattr(forms, "CEF_LINE_MOST", 600)
    long = engine_finding(summary="y" * 1000)
    line, counts = forms.cef_alarm(alarm_row(raw(long)), None)
    assert len(line) <= 600 and cef_parsed(line)[1]["msg"].endswith(forms.CUT_MARK) and counts["cut"] == 1
    finding, _ = forms.cef_finding(dict(FINDINGS[0], alarm=1, digest="12" * 32), "alpha-host.example")
    head, pairs = cef_parsed(finding)
    assert head[4:] == ["gap", "a gap in what it sent", "5"] and pairs["externalId"] == "finding:4"
    record, _ = forms.cef_record({"seq": 3, "at": "2026-11-28T10:00:31.000Z", "who": "alpha-admin",
                                  "what": "set x=1", "digest": "56" * 32, "prev": "78" * 32})
    head, pairs = cef_parsed(record)
    assert head[4:] == ["record", forms.CEF_NAMES["record"], "1"] and pairs["suser"] == "alpha-admin"
    assert pairs["msg"] == "set x=1" and pairs["digest before"] == "78" * 32 and pairs["externalId"] == "record:3"


# --- decisions 6 to 10 over the store: the record's stream, the change told first, the receiver, one tenant ------

def formed(s, tenant, who, at, **given):
    """The tenant's output set anew with the shape given (its token kept), as its administrator would."""
    row = s.output(tenant)
    settings = fx.output_settings(**dict({"address": row["address"], "token": None, "form": row["form"],
                                          "kind": row["kind"], "path": row["path"]}, **given))
    return s.output_set(tenant, settings, at, (who, "%s set %s" % (who, sorted(given.items()))))


def test_the_record_leaves_as_a_third_stream_and_its_links_are_seen_from_what_was_received(url, tmp_path):
    with store.open(url) as s:
        a = filled(s, tmp_path)
        tenant = a["tenant"]
        formed(s, tenant, a["who"], fx.at(51), form=store.FORM_OCSF)   # told first, to the same collector
        stand = Stand()
        sender = outputs(s, stand, {(tenant, fx.SEALED_KEY): TOKEN})
        held = len(s.record(tenant))
        assert sender.offer(tenant, fx.at(52)) is True
        assert len(s.record(tenant)) == held   # no pass of sending writes a record line
        told, rest = stand.calls[0], stand.calls[1:]
        assert json.loads(told["body"])["event"]["raqib2"] == "record"   # the change, in the form before it
        got = [json.loads(part)["event"] for call in rest for part in call["body"].split(b"\n")]
        record = [one["unmapped"]["raqib2"] for one in got if one["metadata"]["log_name"] == "record"]
        assert [r["seq"] for r in record] == [r["seq"] for r in s.record(tenant)]
        assert record[0]["prev"] == event.FIRST and all(   # the record's links, from what was received
            later["prev"] == earlier["digest"] for earlier, later in zip(record, record[1:]))
        assert [r["digest"] for r in record] == [event.digest(r["line"]) for r in s.record(tenant)]
        assert tenant not in json.dumps(got) and all("line" not in r for r in record)   # never its chained line
        keys = [one["unmapped"]["raqib2"]["key"] for one in got]
        assert len(keys) == len(set(keys)) and all(re.fullmatch(r"(alarm|finding|record):[0-9]+", k) for k in keys)
        times = [one["time"] for one in got]
        assert times == sorted(times)   # three streams, each in its own order, merged by the server's time
        assert s.output(tenant)["waiting"] == {"events": 0, "findings": 0, "record": 0}
        assert s.output(tenant)["unread"] >= 1   # the line that is no event: counted, never a failure


def test_a_change_of_the_destination_is_told_first_to_the_one_before_and_where_not_taken_an_alarm_says_so(url,
                                                                                                        tmp_path):
    with store.open(url) as s:
        a = filled(s, tmp_path)
        tenant = a["tenant"]
        first, second = Stand(), Stand()
        route = lambda host, port, context, path, body, headers, **given: (   # noqa: E731
            first if host == "collector.example" else second)(host, port, context, path, body, headers, **given)
        sender = outputs(s, route, {(tenant, fx.SEALED_KEY): TOKEN})
        assert sender.offer(tenant, fx.at(51)) and s.output(tenant)["waiting"] == {"events": 0, "findings": 0,
                                                                                    "record": 0}
        sent = len(first.calls)
        row = formed(s, tenant, a["who"], fx.at(52), address="https://beta-collector.example:8088",
                     form=store.FORM_CEF)
        assert row["told"]["address"] == "https://collector.example:8088" and row["told_seq"] == s.record(
            tenant, newest=True, limit=1)[0]["seq"] and "token" not in words.output_counted(0, 0, 0, 0)
        with pytest.raises(store.Waits):   # one change of the destination waits at a time
            formed(s, tenant, a["who"], fx.at(53), address="https://third.example:8088")
        formed(s, tenant, a["who"], fx.at(53), index="main")   # another setting is taken; the one before still waits
        assert s.output(tenant)["told"]["address"] == "https://collector.example:8088"
        assert sender.offer(tenant, fx.at(54)) is True
        (told,) = first.calls[sent:]
        said = json.loads(told["body"])["event"]
        assert said["raqib2"] == "record" and said["seq"] == row["told_seq"] and "beta-collector" in said["what"]
        assert second.calls and all(c["host"] == "beta-collector.example" for c in second.calls)
        cef = [json.loads(part)["event"] for call in second.calls for part in call["body"].split(b"\n")]
        assert all(isinstance(one, str) and one.startswith("CEF:0|Raqib|Raqib 2|") for one in cef)
        row = s.output(tenant)
        assert row["told"] is None and row["told_answer"] == words.OUTPUT_TOLD_TAKEN
        assert not [f for f in s.findings(tenant) if f["kind"] == store.OUTPUT_UNTOLD]
        second.answers = [(503, {"text": "Server is busy", "code": 9})]   # the one before now does not take it
        formed(s, tenant, a["who"], fx.at(55), address="https://collector.example:8088", form=store.FORM_OCSF)
        held = len(s.record(tenant))
        assert sender.offer(tenant, fx.at(56)) is True and len(s.record(tenant)) == held
        (untold,) = [f for f in s.findings(tenant) if f["kind"] == store.OUTPUT_UNTOLD]
        assert untold["alarm"] == 1 and "503" in untold["detail"] and "beta-collector.example" in untold["detail"]
        assert s.output(tenant)["told"] is None   # the change took effect all the same
        new = [json.loads(part)["event"] for call in first.calls[sent + 1:] for part in call["body"].split(b"\n")]
        assert [one["unmapped"]["raqib2"]["key"] for one in new if one["metadata"]["log_name"] == "finding"][-1] == (
            "finding:%d" % untold["seq"])   # and it leaves by the new
        assert TOKEN not in repr(s.findings(tenant)) + repr(s.record(tenant))
        formed(s, tenant, a["who"], fx.at(57), enabled=False)   # turned off: told too, though off now
        assert s.output(tenant)["told"] is not None and sender.due(tenant, fx.at(58)) is not None
        calls = len(first.calls)
        assert sender.offer(tenant, fx.at(58)) is True and len(first.calls) == calls + 1
        assert sender.due(tenant, fx.at(59)) is None   # told, and off: nothing more leaves


def test_a_receiver_over_real_tls_takes_lines_of_json_or_of_cef_its_secret_in_a_header(url, tmp_path, monkeypatch):
    monkeypatch.setattr(output, "REFUSED_ALWAYS", output.REFUSED_ALWAYS[1:])   # the test's own loopback, taken here
    monkeypatch.setattr(output, "own_address", lambda address: False)
    refused = (415, {"text": "not this form"})
    server, authority, seen = tls_stand(tmp_path, [refused, SUCCESS, refused])
    try:
        with store.open(url) as s:
            a = filled(s, tmp_path)
            tenant = a["tenant"]
            address = "https://127.0.0.1:%d" % server.server_address[1]
            trust = output.trust_judged(authority)
            s.output_set(tenant, fx.output_settings(address, trust=trust, form="cef", kind="receiver",
                                                    path="/ingest/raqib"), fx.at(51), (a["who"], "receiver set"))
            sender = output.Outputs(s, lambda t, sealed: TOKEN, lambda: fx.at(54), threaded=False,
                                    resolver=lambda host, port, seconds: ["127.0.0.1"])
            assert sender.offer(tenant, fx.at(54)) is True
            (untold,) = [f for f in s.findings(tenant) if f["kind"] == store.OUTPUT_UNTOLD]   # the collector before
            assert "the connection failed" in untold["detail"] and untold["alarm"] == 1   # is not there: an alarm
            batch, one_by_one = seen[0], seen[1:]
            assert batch["path"] == "/ingest/raqib" and batch["authorization"] == "Bearer " + TOKEN
            assert batch["type"] == "text/plain; charset=us-ascii" and batch["body"].endswith(b"\n")
            lines = batch["body"].decode("ascii").splitlines()
            assert len(one_by_one) == len(lines) >= 10
            keys = [cef_parsed(line)[1]["externalId"] for line in lines]
            assert len(set(keys)) == len(keys) and "finding:%d" % untold["seq"] in keys   # it leaves by the new
            assert len([k for k in keys if k.startswith("alarm:")]) == len(s.output_events(tenant))
            (aside,) = [f for f in s.findings(tenant) if f["kind"] == store.OUTPUT_ASIDE]
            assert "the receiver answered 415: " in aside["detail"] and s.output(tenant)["failures"] == 0
            row = s.output(tenant)
            assert row["waiting"] == {"events": 0, "findings": 0, "record": 0} and row["unread"] == 0   # set aside:
            assert "alarm line 5" in aside["detail"]   # the line that is no event, which alone was not read
            s.output_set(tenant, fx.output_settings(address, token=None, trust=trust, form="ocsf", kind="receiver",
                                                    path="/ingest/raqib"), fx.at(55), (a["who"], "ocsf"))
            seq = s.output(tenant)["told_seq"]
            seen.clear()
            assert sender.offer(tenant, fx.at(56)) is True
            told = seen[0]   # the change, told first to the receiver before, in its form: CEF
            assert told["type"] == "text/plain; charset=us-ascii" and told["path"] == "/ingest/raqib"
            assert cef_parsed(told["body"].decode("ascii").rstrip("\n"))[1]["externalId"] == "record:%d" % seq
            assert seen[1]["type"] == "application/x-ndjson"
            objects = [json.loads(line) for line in seen[1]["body"].decode("ascii").splitlines()]
            assert objects and all(one["metadata"]["version"] == "1.3.0" for one in objects)
            assert s.output(tenant)["told_answer"] == words.OUTPUT_TOLD_TAKEN
    finally:
        server.shutdown()
        server.server_close()


def test_a_receiver_s_address_is_judged_with_a_path_of_plain_characters_and_no_credential():
    good = {"https://receiver.example:8443/ingest/raqib": ("https://receiver.example:8443", "/ingest/raqib"),
            "receiver.example:8443": ("https://receiver.example:8443", "/"),
            "https://Receiver.Example:8443/": ("https://receiver.example:8443", "/"),
            "https://[2001:db8::1]:443/a.b_c~d-e": ("https://[2001:db8::1]:443", "/a.b_c~d-e")}
    for typed, kept in good.items():
        assert output.receiver_judged(typed) == kept, typed
    for typed in ("https://receiver.example:8443/a?x=1", "https://receiver.example:8443/a#f",
                  "https://" + "someone:pw@receiver.example:8443/a", "https://receiver.example:8443/../a",
                  "https://receiver.example:8443/a/./b", "https://receiver.example:8443//a",
                  "https://receiver.example:8443/a b", "https://receiver.example:8443/caf\u00e9",
                  "http://receiver.example:8443/a", "https://receiver.example/a", "https://receiver.example:8443/a\\b",
                  "https://receiver.example:8443/" + "a" * 300):
        with pytest.raises(output.Refused):
            output.receiver_judged(typed)
    with pytest.raises(output.Refused, match="loopback"):
        output.receiver_judged("https://127.0.0.1:8443/a")


def test_each_line_is_made_from_one_tenant_s_rows_whatever_the_forms(url, tmp_path):
    with store.open(url) as s:
        a, b = filled(s, tmp_path, "alpha"), filled(s, tmp_path, "beta", address="https://beta-collector.example:8088")
        formed(s, a["tenant"], a["who"], fx.at(51), form=store.FORM_OCSF)
        formed(s, b["tenant"], b["who"], fx.at(51), form=store.FORM_CEF)
        stands = {"collector.example": Stand(), "beta-collector.example": Stand()}
        route = lambda host, port, context, path, body, headers, **given: stands[host](   # noqa: E731
            host, port, context, path, body, headers, **given)
        sender = outputs(s, route, {(a["tenant"], fx.SEALED_KEY): TOKEN, (b["tenant"], fx.SEALED_KEY): TOKEN})
        assert sender.offer(a["tenant"], fx.at(52)) and sender.offer(b["tenant"], fx.at(52))
        for host, mine, other in (("collector.example", a, b), ("beta-collector.example", b, a)):
            text = b"".join(c["body"] for c in stands[host].calls).decode("ascii")
            assert mine["endpoint"] in text and mine["who"] in text
            assert [m for m in fx.marks(other) if m in text] == [] and mine["tenant"] not in text


def test_the_page_sets_each_form_and_kind_says_what_each_leaves_and_never_shows_the_secret(url, clock):
    s, tenant, _application, c = console(url)
    page = c.get("/output")
    for said in (list(words.OUTPUT_FORMS_SAID.values()) + list(words.OUTPUT_KINDS_SAID.values()) +
                 [words.OUTPUT_KEY_SAID, words.OUTPUT_RECORD_SAID]):
        assert escaped(said) in page.text, said
    assert "raw_data" in words.OUTPUT_FORMS_SAID["ocsf"] and "secret" in words.OUTPUT_FORMS_SAID["ocsf"]
    got = set_output(c, clock, address="https://receiver.example:8443/ingest/raqib?x=1", kind="receiver",
                     line_form="ocsf")
    assert got.status_code == 400 and escaped(words.OUTPUT_RECEIVER_WRONG) in got.text
    got = set_output(c, clock, address="https://receiver.example:8443/ingest/raqib", kind="receiver",
                     line_form="ocsf")
    assert got.status_code == 200 and escaped(words.OUTPUT_SET) in got.text and TOKEN not in got.text
    row = s.output(tenant)
    assert (row["form"], row["kind"], row["path"], row["address"]) == ("ocsf", "receiver", "/ingest/raqib",
                                                                        "https://receiver.example:8443")
    line = s.record(tenant, newest=True, limit=1)[0]["what"]
    assert "form ocsf" in line and "kind of destination receiver" in line and "path /ingest/raqib" in line
    assert TOKEN not in line
    got = set_output(c, clock, token="", address="https://receiver.example:8443/elsewhere", kind="receiver",
                     line_form="cef")
    assert got.status_code == 200 and s.output(tenant)["told"]["path"] == "/ingest/raqib"
    page = c.get("/output")
    assert escaped(words.OUTPUT_TOLD_WAITING) in page.text and TOKEN not in page.text
    got = set_output(c, clock, token="", address="https://receiver.example:8443/third", kind="receiver",
                     line_form="cef")
    assert got.status_code == 409 and escaped(words.OUTPUT_WAITS_TOLD) in got.text
    assert s.output(tenant)["path"] == "/elsewhere"
    assert set_output(c, clock, line_form="xml").status_code == 400
    s.close()


def test_the_tenth_form_keeps_an_output_held_before_in_the_present_form_its_record_from_the_move_on(url, tmp_path):
    with store.open(url) as s:
        a = filled(s, tmp_path)
        tenant = a["tenant"]
    fx.older(url, 9)
    assert fx.moved(url) == [(9, 10, None)]
    with store.open(url) as s:
        row = s.output(tenant)
        assert (row["form"], row["kind"], row["path"], row["told"]) == ("raqib2", "collector", None, None)
        assert row["record_mark"] == s.record(tenant, newest=True, limit=1)[0]["seq"]   # what was done before: not
        assert row["waiting"]["record"] == 0 and row["unread"] == row["cut"] == 0       # sent unasked


def test_the_trial_leaves_in_the_output_s_form():
    at = "2026-11-28T10:00:00.000Z"
    row = dict(PLAIN, form="ocsf", kind="receiver")
    one = json.loads(output.trial_made(at, row))
    assert one["class_uid"] == 0 and one["message"] == words.OUTPUT_TRIAL_EVENT
    framed = json.loads(output.trial_made(at, dict(row, form="cef", kind="collector")))
    assert framed["sourcetype"] == "raqib2:cef" and cef_parsed(framed["event"])[0][4] == "trial"
    present = json.loads(output.trial_made(at, dict(row, form="raqib2", kind="collector")))
    assert present["event"] == {"raqib2": "trial", "words": words.OUTPUT_TRIAL_EVENT, "at": at}
    assert output.trial_made(at, dict(row, form="raqib2", kind="receiver")) == output.trial_made(
        at, dict(row, form="raqib2", kind="collector"))   # one present form, to either kind
