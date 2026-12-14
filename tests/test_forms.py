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
    again = {"token": fx.SEALED_KEY} if set(given) & {"address", "kind", "path", "trust"} else {}   # A-4
    settings = fx.output_settings(**dict({"address": row["address"], "token": None, "form": row["form"],
                                          "kind": row["kind"], "path": row["path"]}, **dict(again, **given)))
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
        server = [one["unmapped"]["raqib2"].get("received") or one["time_dt"] for one in got]
        assert server == sorted(server)   # three streams, each in its own order, merged by the server's time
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
            tenant, newest=True, limit=1)[0]["seq"]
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
    refused = (422, {"text": "not this form"})   # a line's refusal for its form (A-3: never 415)
    answers = [refused, SUCCESS, refused]
    server, authority, seen = tls_stand(tmp_path, answers)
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
            assert "the receiver answered 422: " in aside["detail"] and s.output(tenant)["failures"] == 0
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
            s.gap_add(tenant, a["endpoint"], "a gap after", fx.at(57))
            marks = (s.output(tenant)["events_mark"], s.output(tenant)["findings_mark"], s.output(tenant)["record_mark"])
            answers.append((415, {"text": "unsupported media type"}))   # ADR-0019 A-3: the destination's, not a
            seen.clear()                                                  # line's: the output's failure
            assert sender.offer(tenant, fx.at(58)) is True and len(seen) == 1
            row = s.output(tenant)
            assert row["failures"] == 1 and "the receiver answered 415" in row["failure"]
            assert (row["events_mark"], row["findings_mark"], row["record_mark"]) == marks   # no mark moved
            assert len([f for f in s.findings(tenant) if f["kind"] == store.OUTPUT_ASIDE]) == 1   # none set aside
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
                     line_form="cef")   # ADR-0019 A-4: a new path without the secret entered again
    assert got.status_code == 400 and escaped(words.OUTPUT_SECRET_AGAIN) in got.text
    assert s.output(tenant)["path"] == "/ingest/raqib" and s.output(tenant)["told"] is None
    for change in (dict(address="https://other.example:8443/ingest/raqib"), dict(kind="collector",
                   address="https://receiver.example:8443"), dict(trust=authority_text())):
        got = set_output(c, clock, token="", **dict(dict(address="https://receiver.example:8443/ingest/raqib",
                                                         kind="receiver", line_form="ocsf"), **change))
        assert got.status_code == 400 and escaped(words.OUTPUT_SECRET_AGAIN) in got.text, change
    got = set_output(c, clock, address="https://receiver.example:8443/elsewhere", kind="receiver", line_form="cef")
    assert got.status_code == 200 and s.output(tenant)["told"]["path"] == "/ingest/raqib"
    page = c.get("/output")
    assert escaped(words.OUTPUT_TOLD_WAITING) in page.text and TOKEN not in page.text
    got = set_output(c, clock, address="https://receiver.example:8443/third", kind="receiver", line_form="cef")
    assert got.status_code == 409 and escaped(words.OUTPUT_WAITS_TOLD) in got.text
    got = set_output(c, clock, token="", address="https://receiver.example:8443/elsewhere", kind="receiver",
                     line_form="cef", enabled=None)   # turned off while a change waits: refused too (A-8)
    assert got.status_code == 409 and s.output(tenant)["enabled"] == 1
    got = act(c, clock, "/output", act="trial")   # ADR-0019 A-2: no trial while the change is told
    assert got.status_code == 409 and escaped(words.OUTPUT_TRIAL_TOLD) in got.text
    assert s.output(tenant)["trial_asked"] is None
    assert s.output(tenant)["path"] == "/elsewhere"
    assert set_output(c, clock, line_form="xml").status_code == 400
    s.close()


def test_the_tenth_form_keeps_an_output_held_before_in_the_present_form_its_record_from_the_move_on(url, tmp_path):
    with store.open(url) as s:
        a = filled(s, tmp_path)
        tenant = a["tenant"]
    fx.older(url, 9)
    assert fx.moved(url) == [(9, 10, None), (10, 11, None), (11, 12, None), (12, 13, None)]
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


# --- ADR-0019 Amendment A ------------------------------------------------------------------------------------------

SECRET, OTHER_SECRET = "Qz7Kp2Vx9Lm4Wn8R", "Hj3Tb6Yc1Fd5Gs0P"   # made up; no window of four of either is in any word


def no_part(text, secret=SECRET):
    """A-1: no part of the secret - no four of its characters together - in the text."""
    return not any(secret[i:i + 4] in text for i in range(len(secret) - 3))


def test_a_secret_said_back_is_out_of_the_words_before_the_cut_at_it_and_across_it():
    """A-1 (F-1): a receiver's and a collector's words, the secret said back before the cut, ending at it, across it,
    and at the end of what the read's own bound let in."""
    most = output.SAID_MOST
    bodies = {"before": "x" * 10 + "Bearer " + SECRET + "y" * 300,
              "at": "x" * (most - len(SECRET)) + SECRET + "tail",
              "across": "x" * (most - 6) + SECRET + "tail",
              "read's end": "x" * (output.ANSWER_MOST - 7) + SECRET[:7]}
    for where, body in bodies.items():
        kind, said = output.receiver_answer_judged(422, body.encode("ascii"), SECRET)
        assert kind == "event" and no_part(said) and said.startswith("the receiver answered 422"), where
        stand = Stand((422, body.encode("ascii")))
        sender = output.Sender("https://receiver.example:8443", SECRET, transport=stand, resolver=resolver,
                               kind="receiver", path="/in", form="cef")
        kind, said = sender.send([b"CEF:0|a line"])
        assert kind == "event" and no_part(said), where
    composed = output.SAID_MOST * 2 - len("the collector answered 403, code 4: ")
    for text in ("x" * (composed - 5) + SECRET, "x" * (composed - len(SECRET)) + SECRET, SECRET + "x" * 900):
        stand = Stand((403, {"text": text, "code": 4}))
        kind, said = output.Sender("https://collector.example:8088", SECRET, transport=stand,
                                   resolver=resolver).send([{"event": {}}])
        assert kind == "failure" and no_part(said) and said.startswith("the collector answered 403, code 4: ")
    kind, said = output.answer_judged(403, json.dumps({"text": "t", "code": "abc" + SECRET}).encode(), SECRET)
    assert said.startswith("the collector answered 403, code abc") and no_part(said)   # out before its cut at 12


def test_no_part_of_a_secret_said_back_is_kept_shown_or_sent_by_another_destination(url, clock):
    """A-1: the page, the finding of a line set aside, the answer kept for a change told, and what leaves by another
    destination - a receiver that says its secret back across the cut each time."""
    s, tenant, application, c = console(url)
    outputs_ = application.console.outputs
    stands = {"receiver.example": Stand(), "other.example": Stand()}
    outputs_.transport = lambda host, port, context, path, body, headers, **given: stands[host](
        host, port, context, path, body, headers, **given)
    outputs_.resolver, outputs_.threaded = resolver, False
    across = ("x" * (output.SAID_MOST - 6) + SECRET + "tail").encode("ascii")
    at = ("x" * (output.SAID_MOST - len(SECRET)) + SECRET + "tail").encode("ascii")
    assert set_output(c, clock, address="https://receiver.example:8443/in", kind="receiver", line_form="cef",
                      token=SECRET).status_code == 200
    stands["receiver.example"].answers = [(422, across)]   # its one line alone, refused: set aside
    assert outputs_.offer(tenant, web_now()) is True
    (aside,) = [f for f in s.findings(tenant) if f["kind"] == store.OUTPUT_ASIDE]
    assert "the receiver answered 422" in aside["detail"] and no_part(aside["detail"])
    s.record_add(tenant, "alpha-admin", "an act to send", web_now())
    stands["receiver.example"].answers = [(503, at)]
    assert outputs_.offer(tenant, web_now()) is True
    row = s.output(tenant)
    assert "the receiver answered 503" in row["failure"] and no_part(row["failure"])
    assert no_part(c.get("/output").text)
    stands["receiver.example"].answers = [(503, across)]   # the change told: not taken, its words said back
    assert set_output(c, clock, address="https://other.example:8443/in", kind="receiver", line_form="ocsf",
                      token=OTHER_SECRET).status_code == 200
    assert outputs_.offer(tenant, web_now()) is True
    row = s.output(tenant)
    assert "503" in row["told_answer"] and no_part(row["told_answer"])
    (untold,) = [f for f in s.findings(tenant) if f["kind"] == store.OUTPUT_UNTOLD]
    assert no_part(untold["detail"])
    sent = b"".join(call["body"] for call in stands["other.example"].calls).decode("ascii")
    assert "finding:%d" % untold["seq"] in sent and no_part(sent)   # it leaves by the other: no part of the first's
    assert no_part(c.get("/output").text) and no_part(repr(s.record(tenant)) + repr(s.findings(tenant)))
    s.close()


def authority_text():
    """A certificate authority's PEM text of the tests' own (made at the call)."""
    import tempfile
    import pathlib
    from test_output import certificates
    with tempfile.TemporaryDirectory() as folder:
        return certificates(pathlib.Path(folder))[0]


def web_now():
    from raqib2.server import web
    return web.now()


def test_three_streams_are_merged_by_receipt_where_the_lines_own_times_are_in_another_order(url, tmp_path):
    """A-9 (F-9): lines whose own times run backwards against their receipt leave by their receipt."""
    with store.open(url) as s:
        a = filled(s, tmp_path)
        tenant = a["tenant"]
        made = [event.line(dict(engine_finding(), time="2026-11-28T09:%02d:00.000Z" % (59 - i), n=10 + i,
                                id="run-1:%d" % (10 + i))).encode("ascii") for i in range(3)]
        for i, line in enumerate(made):   # received in order, their own times backwards; kept as breaks
            s.take(tenant, a["endpoint"], line, fx.at(40 + i))
        stand = Stand()
        assert outputs(s, stand, {(tenant, fx.SEALED_KEY): TOKEN}).offer(tenant, fx.at(51)) is True
        got = [json.loads(part)["event"] for call in stand.calls for part in call["body"].split(b"\n")]
        late = [e for e in got if e["raqib2"] == "alarm" and isinstance(e["line"], dict) and e["line"]["n"] >= 10]
        assert [e["line"]["time"] for e in late] == sorted((e["line"]["time"] for e in late), reverse=True)
        server = [e["received"] if e["raqib2"] == "alarm" else e["at"] for e in got]
        assert server == sorted(server) and [e["seq"] for e in late] == sorted(e["seq"] for e in late)


def test_the_present_form_s_bytes_on_the_wire_through_the_making_and_the_sending():
    """A-9 (F-9): the golden bytes, made by made() and sent by the Sender, are what the collector receives."""
    stand = Stand()
    row = dict(PLAIN, form="raqib2", kind="collector")
    lines = [output.made(0, one, "alpha-host.example", row)[0] for one in ROWS] + [
        output.made(1, one, "alpha-host.example" if one["endpoint"] else None, row)[0] for one in FINDINGS]
    sender = output.Sender("https://collector.example:8088", TOKEN, transport=stand, resolver=resolver)
    assert sender.send(lines) == ("ok", None)
    assert stand.calls[0]["body"] == b"\n".join([PRESENT[0], PRESENT[2], PRESENT[4]] + PRESENT_FINDINGS)


def test_a_trial_asked_before_a_change_waits_until_the_change_is_told(url, tmp_path):
    """A-2 (F-2): a trial asked, then the destination changed: the pass tells the one before first; asked while a
    change waits, a trial is refused."""
    with store.open(url) as s:
        a = filled(s, tmp_path)
        tenant = a["tenant"]
        first, second = Stand(), Stand()
        route = lambda host, port, context, path, body, headers, **given: (   # noqa: E731
            first if host == "collector.example" else second)(host, port, context, path, body, headers, **given)
        sender = outputs(s, route, {(tenant, fx.SEALED_KEY): TOKEN})
        assert sender.offer(tenant, fx.at(51))
        assert s.output_trial_ask(tenant, fx.at(52), (a["who"], "trial asked")) is True
        formed(s, tenant, a["who"], fx.at(53), address="https://beta-collector.example:8088")
        assert s.output_trial_ask(tenant, fx.at(53), (a["who"], "another")) is False   # one waits already
        calls = len(first.calls)
        assert sender.offer(tenant, fx.at(54)) is True
        assert len(first.calls) == calls + 1 and json.loads(first.calls[-1]["body"])["event"]["raqib2"] == "record"
        trial = [json.loads(c["body"]) for c in second.calls if b'"raqib2":"trial"' in c["body"]]
        assert len(trial) == 1 and s.output(tenant)["trial_asked"] is None   # sent after, by the new
        formed(s, tenant, a["who"], fx.at(55), address="https://collector.example:8088")
        with pytest.raises(store.Waits):   # asked while a change waits: refused, nothing written
            s.output_trial_ask(tenant, fx.at(56), (a["who"], "a trial"))
        assert s.output(tenant)["trial_asked"] is None


def test_a_receiver_s_certificate_outside_its_trust_and_its_redirect_are_refused(tmp_path, monkeypatch):
    """A-9: over real TLS on the loopback - a receiver whose certificate its trust does not hold is refused; an
    answer of 3xx is not followed."""
    monkeypatch.setattr(output, "REFUSED_ALWAYS", output.REFUSED_ALWAYS[1:])
    monkeypatch.setattr(output, "own_address", lambda address: False)
    server, authority, seen = tls_stand(tmp_path, [(302, {"text": "moved"})])
    try:
        address = "https://127.0.0.1:%d" % server.server_address[1]
        other = tmp_path / "other"
        other.mkdir()
        from test_output import certificates
        foreign = output.trust_judged(certificates(other)[0])
        kind, said = output.Sender(address, SECRET, foreign, kind="receiver", path="/in", form="cef").send([b"x"])
        assert kind == "failure" and "not trusted" in said and seen == []
        kind, said = output.Sender(address, SECRET, output.trust_judged(authority), kind="receiver", path="/in",
                                   form="cef").send([b"x"])
        assert kind == "failure" and said.startswith("the receiver answered 302") and "not followed" in said
        assert [r["path"] for r in seen] == ["/in"]   # nothing at the place it pointed to
    finally:
        server.shutdown()
        server.server_close()


def test_a_receiver_s_5xx_is_counted_to_failing_and_moves_no_mark(url, tmp_path):
    with store.open(url) as s:
        a = filled(s, tmp_path)
        tenant = a["tenant"]
        formed(s, tenant, a["who"], fx.at(51), address="https://receiver.example:8443", kind="receiver",
               path="/in", form="ocsf")
        moments = iter(["2026-11-28T10:%02d:00.000Z" % m for m in (52, 53, 55)] +
                       ["2026-11-28T11:%02d:00.000Z" % m for m in (0, 15, 30)])
        stand = Stand(*[(503, b"busy")] * 6)
        sender = outputs(s, stand, {(tenant, fx.SEALED_KEY): TOKEN}, clock_=lambda: next(moments))
        marks = None
        for _ in range(5):
            row = s.output(tenant)
            marks = marks or (row["events_mark"], row["findings_mark"], row["record_mark"])
            assert sender.offer(tenant, fx.at(52) if not row["next_try"] else output_written(row["next_try"]))
        row = s.output(tenant)
        assert row["failures"] >= 4 and "the receiver answered 503: busy" in row["failure"]
        assert (row["events_mark"], row["findings_mark"], row["record_mark"]) == marks
        (failing,) = [f for f in s.findings(tenant) if f["kind"] == store.OUTPUT_FAILING]
        assert failing["alarm"] == 1


def output_written(millis):
    from raqib2.server import web
    return web.written(millis / 1000.0)


def test_a_moved_tenth_form_is_the_same_as_a_fresh_one(url, tmp_path):
    """A-9: the table the step makes on a store held before is the table a new store makes."""
    with store.open(url) as s:   # ADR-0023: a customer's own store
        s.tenant_add(store.new_tenant_id(), "Alpha organisation", fx.at(0))

    def shape():
        engine = store._engine(fx.stores_of(url)[0])
        try:
            seen = store.inspect(engine)   # the store's own reader of a database's tables
            return ([(c["name"], str(c["type"]), c["nullable"]) for c in seen.get_columns("raqib2_output_form")],
                    seen.get_pk_constraint("raqib2_output_form")["constrained_columns"])
        finally:
            engine.dispose()
    fresh = shape()
    fx.older(url, 9)
    assert fx.moved(url) == [(9, 10, None), (10, 11, None), (11, 12, None), (12, 13, None)] and shape() == fresh


def test_every_kind_of_the_engine_s_contract_has_its_cef_name_and_no_kind_stops_an_output(url, tmp_path,
                                                                                          monkeypatch):
    """A-9: each kind event.KINDS names has its fixed words; a kind not known is sent under a fixed name and
    counted, and the pass goes on."""
    assert set(event.KINDS) <= set(forms.CEF_NAMES)
    other = raw(dict(engine_finding(), kind="a-kind-to-come"))
    line, counts = forms.cef_alarm(alarm_row(other), None)
    head, pairs = cef_parsed(line)
    assert head[5] == forms.CEF_NAMES[forms.UNKNOWN_KIND] and "kind" in pairs["not read"] and counts["unread"] == 1
    monkeypatch.setattr(event, "KINDS", event.KINDS + ("a-kind-to-come",))   # the contract grown, the names not
    line, counts = forms.cef_alarm(alarm_row(other), None)
    assert cef_parsed(line)[0][5] == forms.CEF_NAMES[forms.UNKNOWN_KIND] and counts["unread"] == 1
    with store.open(url) as s:
        a = filled(s, tmp_path)
        tenant = a["tenant"]
        formed(s, tenant, a["who"], fx.at(50), form=store.FORM_CEF)
        s.take(tenant, a["endpoint"], other, fx.at(51))
        stand = Stand()
        assert outputs(s, stand, {(tenant, fx.SEALED_KEY): TOKEN}).offer(tenant, fx.at(52)) is True
        assert s.output(tenant)["waiting"] == {"events": 0, "findings": 0, "record": 0}
        assert s.output(tenant)["unread"] >= 1


def test_a_line_s_time_is_read_by_the_console_s_one_form_in_every_form_that_leaves():
    """A-5 (F-5): a time in digits of another script is not read - by the console, the reader, OCSF, CEF and the
    present form's framing alike."""
    other = "".join(chr(0x0660 + int(ch)) if ch.isdigit() else ch for ch in "2026-11-28T10:00:03.000Z")
    for when, read in (("2026-11-28T10:00:03.000Z", True), (other, False)):
        line = raw(dict(engine_finding(), time=when))
        assert (store.taken(line)["time"] is not None) is read
        assert ("time" in forms.read(line)[0]) is read and ("time" in forms.read(line)[1]) is not read
        row = alarm_row(line)
        assert forms.line_time(row) == (when if read else row["received"])
        made, _ = forms.ocsf_line(row, None)
        assert made["time_dt"] == forms.line_time(row)
        assert cef_parsed(forms.cef_alarm(row, None)[0])[1]["rt"] == str(store.millis(forms.line_time(row)))
        assert output.alarm_event(row, None, PLAIN)["time"] == store.millis(forms.line_time(row)) / 1000.0
        framed = json.loads(output.made(0, row, None, dict(PLAIN, form="cef", kind="collector"))[0])
        assert framed["time"] == store.millis(forms.line_time(row)) / 1000.0   # A-7: one framing time


def test_cef_s_bounds_hold_after_the_escapes_and_a_whole_number_is_one_or_is_left_out():
    """A-6 (F-6): a value of escapes cut after them, never inside one; a program's number past the form's range
    left out and counted; the host's name at the dictionary's bound."""
    full = "=" * 2000
    line, counts = forms.cef_alarm(alarm_row(raw(engine_finding(summary=full))), "h" * 300 + ".example")
    head, pairs = cef_parsed(line)
    escaped = forms.value_escaped(pairs["msg"])
    assert len(escaped) <= 1023 and pairs["msg"].endswith(forms.CUT_MARK) and set(pairs["msg"][:-8]) == {"="}
    assert len(pairs["dvchost"]) == 100 and counts["cut"] == 2
    big = raw(engine_finding(pid=2 ** 40))
    line, counts = forms.cef_alarm(alarm_row(big), None)
    pairs = cef_parsed(line)[1]
    assert "spid" not in pairs and "subject.pid" in pairs["not read"] and counts["unread"] == 1
    made, counts = forms.ocsf_line(alarm_row(big), None)
    assert made["evidences"] == [{"process": {"name": "curl"}}] and "subject.pid" in made["unmapped"]["raqib2"][
        "not_read"] and counts["unread"] == 1
    made, _ = forms.ocsf_line(alarm_row(raw(engine_finding()), seq=2 ** 40), None)
    assert "sequence" not in made["metadata"] and made["unmapped"]["raqib2"]["seq"] == 2 ** 40


# --- ADR-0020 A-12: the fixes of P6.2b (G-1 to G-6) ----------------------------------------------------------------

def test_a_batch_of_which_no_line_is_taken_sets_nothing_aside_whatever_ended_its_sending(url, tmp_path):
    """G-1, G-2: lines refused one by one, then a failure - no line taken: nothing set aside, no mark moves, the
    output's failure said (the code before set the refused lines aside)."""
    with store.open(url) as s:
        a = filled(s, tmp_path)
        tenant = a["tenant"]
        refused = (400, {"text": "Invalid data format", "code": 6})
        stand = Stand(refused, refused, ConnectionRefusedError("the collector of the test is down"))
        sender = outputs(s, stand, {(tenant, fx.SEALED_KEY): TOKEN})
        waiting = s.output(tenant)["waiting"]
        sender.offer(tenant, fx.at(51))
        row = s.output(tenant)
        assert len(stand.calls) == 3 and row["failures"] == 1 and row["waiting"] == waiting
        assert not [f for f in s.findings(tenant) if f["kind"] == store.OUTPUT_ASIDE]


def test_an_order_number_past_the_form_s_range_is_named_not_read_and_counted_and_a_cut_counts_once(monkeypatch):
    """G-3: metadata.sequence named and counted in each stream; a value cut at its own bound and again at the line's
    counted once."""
    made, counts = forms.ocsf_line(alarm_row(raw(engine_finding()), seq=2 ** 40), None)
    assert forms.SEQUENCE in made["unmapped"]["raqib2"]["not_read"] and counts["unread"] == 1
    finding = {"seq": 2 ** 40, "kind": "gap", "detail": "d", "alarm": 1, "at": "2026-11-28T10:00:00.000Z",
               "endpoint": "e.example", "digest": "ab" * 32, "heard": None, "beat": None}
    made, counts = forms.ocsf_finding(finding, None)
    assert made["unmapped"]["raqib2"]["not_read"] == [forms.SEQUENCE] and counts == {"unread": 1}
    record = {"seq": 2 ** 40, "at": "2026-11-28T10:00:00.000Z", "who": "w", "what": "x", "digest": "ab" * 32,
              "prev": "first"}
    made, counts = forms.ocsf_record(record)
    assert made["unmapped"]["raqib2"]["not_read"] == [forms.SEQUENCE] and counts == {"unread": 1}
    assert forms.ocsf_record(dict(record, seq=5))[1] == {}
    values = {k: "v" * 5000 for k, _m, _l in forms.CEF_KEYS if k not in ("cn1", "cn2")}
    _line, whole = forms.cef_line("SIG", "name", "5", values)
    monkeypatch.setattr(forms, "CEF_LINE_MOST", 4000)   # past the line's bound: cut again, counted once
    line, again = forms.cef_line("SIG", "name", "5", values)
    assert len(line) <= 4000 and again["cut"] == whole["cut"] == len(values)


def test_a_secret_said_back_with_its_escapes_is_found_and_never_kept(url, tmp_path):
    """G-5: looked for as given and with JSON's escapes unmade."""
    secret = "a1b2c3d4-e5f6-a7b8-c9d0-e1f2a3b4c5d6"
    escaped_ = secret[:5] + "\\u%04x" % ord(secret[5]) + secret[6:]
    for said in ('the token "%s" is not good' % escaped_, "%s" % escaped_.replace("-", "\\u002d")):
        kept = output.said_of(said, secret, 500)
        assert secret not in kept and secret[:20] not in output.unescaped(kept), kept
    assert output.said_of("plain words", secret, 500) == "plain words"


def test_a_collector_s_address_changed_without_its_token_is_refused_and_a_change_of_form_counts_anew(url, tmp_path):
    """A-12: a collector's own address changed with no secret entered (A-4 of ADR-0019); the counts begin again at a
    change of form (A-8)."""
    with store.open(url) as s:
        a = filled(s, tmp_path)
        tenant = a["tenant"]
        row = s.output(tenant)
        moved = fx.output_settings("https://moved-collector.example:8088", token=None, form=row["form"])
        with pytest.raises(store.SecretNeeded):
            s.output_set(tenant, moved, fx.at(51), (a["who"], "moved without its token"))
        assert s.output(tenant)["address"] == "https://collector.example:8088"
        fx.tamper(url, lambda st: st.update(st.OUTPUT_FORM).where(st.OUTPUT_FORM.c.tenant == tenant).values(
            unread=5, cut=3))
        formed(s, tenant, a["who"], fx.at(52), form=store.FORM_OCSF)
        held = s.output(tenant)
        assert {k: held[k] for k in store.OUTPUT_COUNTS} == dict.fromkeys(store.OUTPUT_COUNTS, 0)
        assert held["counted_since"] == fx.at(52)


def test_a_change_of_trust_is_told_first_to_the_destination_before(url, tmp_path):
    """A-12 (A-8 of ADR-0019): a trust changed waits to be told, and is told first, under the trust before."""
    from test_output import certificates
    authority, _cert, _key = certificates(tmp_path)
    with store.open(url) as s:
        a = filled(s, tmp_path)
        tenant = a["tenant"]
        stand = Stand()
        sender = outputs(s, stand, {(tenant, fx.SEALED_KEY): TOKEN})
        assert sender.offer(tenant, fx.at(51))
        sent = len(stand.calls)
        row = formed(s, tenant, a["who"], fx.at(52), trust=authority)
        assert row["told"] is not None and row["told"]["trust"] is None
        assert sender.offer(tenant, fx.at(53)) is True
        told = json.loads(stand.calls[sent]["body"].split(b"\n")[0])["event"]
        assert told["raqib2"] == "record" and told["seq"] == row["told_seq"]
        assert stand.calls[sent]["context"] is not stand.calls[-1]["context"] or len(stand.calls) == sent + 1
        assert s.output(tenant)["told"] is None
