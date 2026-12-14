"""ADR-0019: what leaves an organisation's output, in the forms other systems read - made here, by fixed tables, from
one tenant's rows at a time (decision 10). Nothing here reads a clock, a file or the network.

Decision 2 (the reading): read() takes from a kept line only the keys the engine's own contract names (raqib.event:
KEYS, PARTS, TYPES), each only where it is of the engine's own type (the engine's own check of a type); a key of
another type, or one the line's kind requires and lacks, is left out and named among what was not read - never sent
as empty, nought or a made-up value. A line that is no JSON object has nothing read, and is named so ("line").

Decision 3 (OCSF): version 1.3.0, pinned. The engine's findings, a source's findings and holes are Detection
Findings; the other kinds Base Events - the engine's own ruled mapping (C-11, its tests' constants), written whole in
README as built. The server's own findings are Detection Findings by their kind and order number; the record's lines
Base Events. A line that lacks what the class requires is a Base Event with its raw data whole and the gap named. A
level not read is the standard's own Unknown; a time not read is the time of receipt, said as such. Said, and not
measured: the classes' required attributes are written from the standard as known here, not checked against its
own files or its validator.

Decision 4 (CEF): the header names the product and its number, a class - the rule's id, else the kind - and a name
that is the kind's own fixed words. Header and extension are escaped by the form's own rules; a control or a
character outside ASCII in a value is replaced and counted; each value and each line has a bound, and what is cut is
marked and counted. Fixed keys (CEF_KEYS). Decision 5: techniques only as declared (declared none and not read told
apart), levels by one fixed table (LEVELS) for both forms. Decision 8: every line carries the key that stays the
same - its stream and its order number (key_of).
"""

import json

from raqib import event
from raqib2 import __version__
from raqib2.server import store, words

OCSF_VERSION = "1.3.0"   # decision 3: pinned; raised only by a ruling
STREAMS = ("alarm", "finding", "record")   # decision 8: the three streams, each in its own order
NOT_READ_LINE = "line"   # decision 2: what is named where nothing of a line was read
# decision 5: levels by one fixed table for both forms - (OCSF severity_id, its caption, CEF severity)
LEVELS = {"high": (4, "High", "8"), "medium": (3, "Medium", "5"), "low": (2, "Low", "3"),
          "info": (1, "Informational", "1"), "hole": (3, "Medium", "5")}
UNKNOWN = (0, "Unknown", "Unknown")   # decision 3: a level not read - the standard's own Unknown, in each form
SERVER_LEVEL = {1: "medium", 0: "info"}   # decision 5: a finding of the server's own - an alarm medium, else info
RECORD_LEVEL = "info"                     # a line of the administrators' record (said: a question of this task)
ENGINE_LEVELS = event.SEVERITIES + ("info", "hole")   # the engine's own levels (its check's)
DETECTION_KINDS = ("finding", "source-finding", "hole")   # C-11: Detection Finding; every other kind a Base Event
DETECTION = {"class_uid": 2004, "class_name": "Detection Finding", "category_uid": 2, "category_name": "Findings"}
BASE = {"class_uid": 0, "class_name": "Base Event", "category_uid": 0, "category_name": "Uncategorized"}
ACTIVITIES = {1: "Create", 2: "Update"}   # C-11: activity_id 1 Create at rev 1, 2 Update after
# C-11: the keys the engine's mapping places in the standard's attributes, for a Detection Finding; every other key
# read goes to the namespace (unmapped.raqib.<key>)
MAPPED = ("kind", "rev", "time", "severity", "alarm", "id", "about", "hole.kind", "summary", "rule.id", "rule.attack",
          "subject.pid", "subject.image", "watch.host", "watch.version", "knocked.status")
BASE_MAPPED = ("time", "severity", "id", "summary", "watch.version")   # C-11: a Base Event's kinds - its kind
#                                                     in the namespace, with the rest
CEF_VENDOR, CEF_PRODUCT = "Raqib", "Raqib 2"
UNKNOWN_KIND = "kind not known"   # A-9: the fixed name of a kind of the contract that has no name here
# decision 4: the name of each kind, its own fixed words - never a text an agent chose
CEF_NAMES = {"finding": "a finding of the engine's rules", "source-finding": "a finding of the engine's sources",
             "note": "a note of the engine's", "tree": "a tree of processes the engine watches",
             "hole": "a hole or a blind spot in what the engine saw", "knock": "a knock the engine said",
             "heartbeat": "the engine's heartbeat", "watch": "the engine's watch began or ended",
             NOT_READ_LINE: "a kept line that is no event", "break": "a break of a chain, its line on the endpoint",
             "record": "an act in the administrators' record", "trial": "a trial event of the output",
             UNKNOWN_KIND: "a kept line of a kind this console has no name for"}
# decision 4: the fixed keys, in their order, each with its bound in characters (the form's own dictionary's, or
# lower), and the label of a custom one
CEF_KEYS = (("rt", 20, None), ("cat", 16, None), ("externalId", 40, None), ("deviceExternalId", 255, None),
            ("dvchost", 100, None), ("suser", store.NAME, None), ("sproc", 1023, None), ("spid", 20, None),
            ("msg", 1023, None), ("cs1", store.REASON, "techniques"), ("cs2", store.REASON, "not read"),
            ("cs3", 64, "digest"), ("cs4", store.NAME, "event id"), ("cs5", store.REASON, "break"),
            ("cs6", 64, "digest before"), ("cn1", 20, "replaced"), ("cn2", 20, "cut"))
CEF_LINE_MOST = 16 * 1024   # decision 4: a line's bound, in characters (A-6: each bound held after its escapes;
#                             dvchost's 100 and deviceExternalId's 255 are the form's dictionary's as known here, not
#                             checked against its own document)
SEQUENCE = "metadata.sequence"   # ADR-0020 A-12 (G-3): the key named not read where an order number passes INT_MOST
INT_MOST = 2 ** 31 - 1      # A-6: a whole number's range in CEF's Integer and OCSF's integer_t, as known here
CEF_SIGNATURE_MOST = 64     # the class's bound in the header
CUT_MARK = "...[cut]"       # decision 4: the mark of a value cut
COUNTS_ROOM = 48            # what the two counts and their labels may add to a line once a value is cut
DECLARED_NONE = "declared none"   # decision 5: techniques declared none, told apart from not read


def key_of(stream, seq):
    """Decision 8: the key that stays the same - which stream, and its order number."""
    return "%s:%d" % (stream, seq)


def _reject(name):
    raise ValueError(name)


# --- decision 2: the reader ------------------------------------------------------------------------------------

def contract():
    """The keys the engine's own contract names, as the reader reads them: each key of the event, and each key of its
    parts dotted (raqib.event.TYPES), the parts themselves aside."""
    return [k for k in event.KEYS if k not in event.PARTS] + [
        "%s.%s" % (part, k) for part in event.PARTS for k in event.PARTS[part]]


def _typed(key, value):
    """A key's value in the engine's own form: its type by the engine's own check, and for kind and severity one of
    the engine's own words."""
    kind_of = "link" if key == event.PREV else event.TYPES[key]
    if not event._typed(kind_of, value):   # the engine's own check of a type (raqib/event.py)
        return False
    if key == "kind":
        return value in event.KINDS
    if key == "severity":
        return value in ENGINE_LEVELS
    if key == "time":   # A-5: the console's one form, in ASCII digits alone (ADR-0016 A-2)
        return bool(store.TIME_FORM.match(value))
    return True


def line_time(row):
    """A-5, A-7: a kept line's time as every form frames it - its own where read in the console's one form, else its
    receipt's."""
    got, _not_read = read(row["line"])
    return got.get("time") or row["received"]


def whole(value):
    """A-6: a whole number within the forms' range, else None."""
    return value if isinstance(value, int) and not isinstance(value, bool) and 0 <= value <= INT_MOST else None


def read(raw):
    """Decision 2: (got, not_read) of a kept line's bytes. got: {key: value} of the contract's keys (contract()) the
    line holds in the engine's form; not_read: the keys it holds of another type and the keys its kind requires
    (raqib.event BASE, BASE_PARTS, REQUIRED) that it lacks, sorted; [NOT_READ_LINE] where the line is no JSON object
    (or came as its digest alone)."""
    if isinstance(raw, str):
        raw = raw.encode("utf-8", "surrogatepass")
    try:
        obj = json.loads(raw.decode("ascii"), parse_constant=_reject) if raw else None
    except (UnicodeDecodeError, ValueError, RecursionError):
        obj = None
    if not isinstance(obj, dict):
        return {}, [NOT_READ_LINE]
    got, wrong = {}, set()
    for key in event.KEYS:
        if key not in obj:
            continue
        if key in event.PARTS:
            part = obj[key]
            if not isinstance(part, dict) or not part:
                wrong.add(key)
                continue
            for name in event.PARTS[key]:
                if name in part:
                    dotted = "%s.%s" % (key, name)
                    if _typed(dotted, part[name]):
                        got[dotted] = part[name]
                    else:
                        wrong.add(dotted)
        elif _typed(key, obj[key]):
            got[key] = obj[key]
        else:
            wrong.add(key)
    kind = got.get("kind")
    need = event.BASE + event.BASE_PARTS + (event.REQUIRED[kind] if kind in event.REQUIRED else ())
    for key in need:
        held = key in got if key not in event.PARTS else any(k.startswith(key + ".") for k in got)
        if not held and not any(w == key or w.startswith(key + ".") for w in wrong):
            wrong.add(key)
    return got, sorted(wrong)


# --- decision 5: levels and techniques ------------------------------------------------------------------------

def level(word):
    """Decision 5: (OCSF severity_id, its caption, CEF severity) of a level, the standard's Unknown where not read."""
    return LEVELS.get(word, UNKNOWN)


def techniques(got):
    """Decision 5: the techniques as the endpoint's engine declared them - a list (empty: declared none), or None
    where not read."""
    attack = got.get("rule.attack")
    return list(attack) if isinstance(attack, list) else None


# --- decision 3: OCSF ------------------------------------------------------------------------------------------

def _nest(target, dotted, value):
    head, _, tail = dotted.partition(".")
    if not tail:
        target[head] = value
        return
    _nest(target.setdefault(head, {}), tail, value)


def _metadata(stream, seq, product, version, uid=None):
    out = {"version": OCSF_VERSION, "product": {"name": product, "vendor_name": "Raqib"},
           "log_name": stream, "profiles": ["datetime"]}
    if whole(seq) is not None:   # A-6: integer_t; past its range left out (the key in unmapped.raqib2 holds it)
        out["sequence"] = seq
    if version is not None:
        out["product"]["version"] = version
    if uid is not None:
        out["uid"] = uid
    return out


def _class(cls, activity):
    """The class's ids and captions (decision 3), its activity, and its type (type_uid = class_uid * 100 +
    activity_id)."""
    out = dict(cls)
    out["activity_id"] = activity
    out["activity_name"] = ACTIVITIES.get(activity, "Unknown")
    out["type_uid"] = cls["class_uid"] * 100 + activity
    out["type_name"] = "%s: %s" % (cls["class_name"], out["activity_name"])
    return out


def _timed(out, own, received):
    """Decision 3: the line's own time where read, else the time of receipt, said as such."""
    at = own if own is not None else received
    out["time"], out["time_dt"] = store.millis(at), at
    return own is None


def _severity(out, word):
    out["severity_id"], out["severity"] = level(word)[:2]


def ocsf_line(row, host):
    """Decision 3: one kept line (an alarm's line, or a break) as one OCSF 1.3.0 object, by the engine's ruled mapping
    (C-11). Returns (the object, its counts: unread, based)."""
    got, not_read = read(row["line"])
    if "subject.pid" in got and whole(got["subject.pid"]) is None:   # A-6: past the form's range: not read
        del got["subject.pid"]
        not_read = sorted(set(not_read) | {"subject.pid"})
    if whole(row["seq"]) is None:   # ADR-0020 A-12 (G-3): the sequence past integer_t's range, named and counted
        not_read = sorted(set(not_read) | {SEQUENCE})
    kind = got.get("kind")
    detection = kind in DETECTION_KINDS
    title = got.get("hole.kind") if kind == "hole" else got.get("rule.id")
    rev = got.get("rev")
    gap = []
    if detection:   # what the class requires, from what was read: never filled
        gap += [] if rev is not None else ["activity_id"]
        gap += [] if got.get("about") is not None and got.get("watch.run") is not None else ["finding_info.uid"]
        gap += [] if title is not None else ["finding_info.title"]
    based = not detection or bool(gap)
    activity = 0 if based else (1 if rev == 1 else 2)
    out = _class(BASE if based else DETECTION, activity)
    _severity(out, got.get("severity"))
    receipt = _timed(out, got.get("time"), row["received"])
    out["metadata"] = _metadata("alarm", row["seq"], "Raqib", got.get("watch.version"), got.get("id"))
    mapped = BASE_MAPPED if based else MAPPED
    if "summary" in got:
        out["message"] = got["summary"]
    if not based:
        uid = "%s/%s" % (got["watch.run"], got["about"])
        info = {"uid": uid, "title": title}
        out["metadata"]["correlation_uid"] = uid
        if "summary" in got:
            info["desc"] = got["summary"]
        if "rule.id" in got:
            info["analytic"] = {"uid": got["rule.id"], "type_id": 1, "type": "Rule"}
        declared = techniques(got)
        if declared is not None:
            info["attacks"] = [{"technique": {"uid": one}} for one in declared]
        out["finding_info"] = info
        if "alarm" in got:
            out["is_alert"] = got["alarm"]
        process = {name: got["subject.%s" % key] for key, name in (("pid", "pid"), ("image", "name"))
                   if "subject.%s" % key in got}
        if process:
            out["evidences"] = [{"process": process}]
        if "watch.host" in got:
            out["device"] = {"hostname": got["watch.host"], "type_id": 0, "type": "Unknown"}
            out["metadata"]["profiles"].append("host")
        if "knocked.status" in got:
            out["status_detail"] = got["knocked.status"]
    unmapped = {}
    for key, value in got.items():
        if key not in mapped:
            _nest(unmapped, key, value)
    if row["line"]:
        out["raw_data"] = row["line"].decode("utf-8", "replace")
    own = {"key": key_of("alarm", row["seq"]), "stream": "alarm", "seq": row["seq"], "endpoint": row["endpoint"],
           "received": row["received"], "digest": row["digest"]}
    if host:
        own["host"] = host
    if receipt:
        own["time"] = "the time of receipt: the line's own time was not read"
    if not_read:
        own["not_read"] = not_read
    if detection and gap:
        own["gap"] = gap
    if not row["line"]:
        own["line"] = "only its digest came: the line is on the endpoint"
    if row["broken"] is not None:
        own["broken"], own["reason"] = row["broken"], row["reason"]
    out["unmapped"] = dict({"raqib": unmapped} if unmapped else {}, raqib2=own)
    return out, {"unread": 1 if not_read else 0, "based": 1 if detection and gap else 0}


def ocsf_finding(row, host):
    """Decision 3: one finding of the server's own as a Detection Finding, by its kind and order number; its line,
    which names its tenant by the store's own number, is not sent."""
    said = words.finding_kind(row["kind"]) + (": " + row["detail"] if row["detail"] else "")
    out = _class(DETECTION, 1)
    _severity(out, SERVER_LEVEL[1 if row["alarm"] else 0])
    _timed(out, row["at"], row["at"])
    out["metadata"] = _metadata("finding", row["seq"], "Raqib 2", __version__, key_of("finding", row["seq"]))
    out["message"] = said
    out["finding_info"] = {"uid": key_of("finding", row["seq"]), "title": words.finding_kind(row["kind"]),
                           "desc": said}
    out["is_alert"] = bool(row["alarm"])
    if host:
        out["device"] = {"hostname": host, "type_id": 0, "type": "Unknown"}
        out["metadata"]["profiles"].append("host")
    own = {"key": key_of("finding", row["seq"]), "stream": "finding", "seq": row["seq"], "kind": row["kind"],
           "endpoint": row["endpoint"], "digest": row["digest"]}
    for word in ("heard", "beat"):
        if row.get(word) is not None:
            own[word] = row[word]
    unread = whole(row["seq"]) is None   # ADR-0020 A-12 (G-3): named and counted
    if unread:
        own["not_read"] = [SEQUENCE]
    out["unmapped"] = {"raqib2": own}
    return out, {"unread": 1} if unread else {}


def ocsf_record(row):
    """Decision 6: one line of the administrators' record as a Base Event - its order, when, who, what, its digest and
    the digest before it; never its chained line."""
    out = _class(BASE, 0)
    _severity(out, RECORD_LEVEL)
    _timed(out, row["at"], row["at"])
    out["metadata"] = _metadata("record", row["seq"], "Raqib 2", __version__, key_of("record", row["seq"]))
    out["message"] = row["what"]
    out["unmapped"] = {"raqib2": {"key": key_of("record", row["seq"]), "stream": "record", "seq": row["seq"],
                                  "at": row["at"], "who": row["who"], "what": row["what"], "digest": row["digest"],
                                  "prev": row["prev"]}}
    if whole(row["seq"]) is None:   # ADR-0020 A-12 (G-3): named and counted
        out["unmapped"]["raqib2"]["not_read"] = [SEQUENCE]
        return out, {"unread": 1}
    return out, {}


def ocsf_trial(at):
    """Decision 7 of ADR-0011: the trial, in OCSF - a Base Event that holds no line of any endpoint."""
    out = _class(BASE, 0)
    _severity(out, "info")
    _timed(out, at, at)
    out["metadata"] = _metadata("trial", 0, "Raqib 2", __version__, "trial:%s" % at)
    out["message"] = words.OUTPUT_TRIAL_EVENT
    out["unmapped"] = {"raqib2": {"key": "trial:%s" % at, "stream": "trial"}}
    return out


# --- decision 4: CEF ---------------------------------------------------------------------------------------------

def _plain(text, tally):
    """A control or a character outside ASCII replaced by a question mark, and counted (decision 4)."""
    out = []
    for ch in str(text):
        if 32 <= ord(ch) < 127:
            out.append(ch)
        else:
            out.append("?")
            tally["replaced"] += 1
    return "".join(out)


def header_escaped(text):
    """CEF's own rule for a header's field: a backslash and a pipe escaped by a backslash."""
    return text.replace("\\", "\\\\").replace("|", "\\|")


def value_escaped(text):
    """CEF's own rule for an extension's value: a backslash and an equals sign escaped by a backslash (a newline and
    a carriage return, which the form escapes too, never reach here: every control is replaced)."""
    return text.replace("\\", "\\\\").replace("=", "\\=")


def _cut(escaped, most, tally):
    """A-6: an escaped text bounded after its escapes - cut where it passes most, never inside an escape, the cut
    marked and counted."""
    if len(escaped) <= most:
        return escaped
    room, at = max(most - len(CUT_MARK), 0), 0
    while at < len(escaped):
        step = 2 if escaped[at] == "\\" else 1
        if at + step > room:
            break
        at += step
    tally["cut"] += 1
    return escaped[:at] + CUT_MARK


def cef_line(signature, name, severity, values):
    """Decision 4: one CEF line - CEF:0|vendor|product|its number|class|name|severity|extension - of the fixed keys
    given (values: {key: value}, in CEF_KEYS' order), each made plain, bounded and escaped; the line bounded, its
    message cut first where it is past its bound. Returns (the line, its counts: cut, replaced)."""
    tally = {"cut": 0, "replaced": 0}
    head = [_cut(header_escaped(_plain(part, tally)), most, tally) for part, most in (
        (CEF_VENDOR, 64), (CEF_PRODUCT, 64), (__version__, 32), (signature, CEF_SIGNATURE_MOST), (name, 128),
        (severity, 16))]
    plain, cut = {}, set()   # each value plain, escaped, then bounded (A-6); the keys cut, each counted once (G-3)
    for key, most, _label in CEF_KEYS:
        if values.get(key) is not None:
            before = tally["cut"]
            plain[key] = _cut(value_escaped(_plain(values[key], tally)), most, tally)
            if tally["cut"] > before:
                cut.add(key)

    def made(counted):
        pairs = []
        for key, _most, label in CEF_KEYS:
            value = str(counted[key]) if key in ("cn1", "cn2") and counted.get(key) else plain.get(key)
            if value is None or key in ("cn1", "cn2") and not counted.get(key):
                continue
            if label is not None:
                pairs.append("%sLabel=%s" % (key, value_escaped(label)))
            pairs.append("%s=%s" % (key, value))
        return "CEF:0|%s|%s" % ("|".join(head), " ".join(pairs))

    def counts():
        return {"cn1": tally["replaced"] or None, "cn2": tally["cut"] or None}

    line = made(counts())
    for key in ("msg", "cs2", "cs1", "cs5", "sproc", "cs4"):   # past the line's bound: the longest free texts cut
        over = len(line) - CEF_LINE_MOST
        if over <= 0:
            break
        if key in plain and len(plain[key]) > len(CUT_MARK):
            plain[key] = _cut(plain[key], max(len(plain[key]) - over - COUNTS_ROOM, len(CUT_MARK)),
                              {"cut": 0} if key in cut else tally)   # ADR-0020 A-12 (G-3): a value cut once counts once
            cut.add(key)
            line = made(counts())
    if len(line) > CEF_LINE_MOST:   # never: the fixed keys' bounds hold it; said, never sent past its bound
        raise ValueError("a CEF line past its bound")
    return line, dict(tally)


def cef_alarm(row, host):
    """Decision 4: one kept line in CEF: its class the rule's id, else the kind; its name the kind's own words."""
    got, not_read = read(row["line"])
    if "subject.pid" in got and whole(got["subject.pid"]) is None:   # A-6: past CEF's Integer: not read
        del got["subject.pid"]
        not_read = sorted(set(not_read) | {"subject.pid"})
    if not row["line"]:
        kind = "break"
    elif got.get("kind") in CEF_NAMES and got["kind"] not in (NOT_READ_LINE, "break", UNKNOWN_KIND):
        kind = got["kind"]
    elif not_read == [NOT_READ_LINE]:
        kind = NOT_READ_LINE
    else:   # A-9: a line of a kind not read, or of the contract with no name here: a fixed name, and counted
        kind, not_read = UNKNOWN_KIND, sorted(set(not_read) | {"kind"})
    declared = techniques(got)
    values = {"rt": store.millis(got.get("time") or row["received"]), "cat": "alarm",
              "externalId": key_of("alarm", row["seq"]), "deviceExternalId": row["endpoint"], "dvchost": host,
              "sproc": got.get("subject.image"), "spid": got.get("subject.pid"), "msg": got.get("summary"),
              "cs1": None if declared is None else (",".join(declared) or DECLARED_NONE),
              "cs2": ",".join(not_read) or None, "cs3": row["digest"], "cs4": got.get("id"),
              "cs5": "%s: %s" % (row["broken"], row["reason"]) if row["broken"] is not None else None}
    line, tally = cef_line(got.get("rule.id") or kind, CEF_NAMES[kind], level(got.get("severity"))[2], values)
    return line, dict(tally, unread=1 if not_read else 0)


def cef_finding(row, host):
    said = words.finding_kind(row["kind"]) + (": " + row["detail"] if row["detail"] else "")
    values = {"rt": store.millis(row["at"]), "cat": "finding", "externalId": key_of("finding", row["seq"]),
              "deviceExternalId": row["endpoint"], "dvchost": host, "msg": said, "cs3": row["digest"]}
    return cef_line(row["kind"], words.finding_kind(row["kind"]), level(SERVER_LEVEL[1 if row["alarm"] else 0])[2],
                    values)


def cef_record(row):
    values = {"rt": store.millis(row["at"]), "cat": "record", "externalId": key_of("record", row["seq"]),
              "suser": row["who"], "msg": row["what"], "cs3": row["digest"], "cs6": row["prev"]}
    return cef_line("record", CEF_NAMES["record"], level(RECORD_LEVEL)[2], values)


def cef_trial(at):
    return cef_line("trial", CEF_NAMES["trial"], level("info")[2], {"rt": store.millis(at), "cat": "trial",
                                                                    "msg": words.OUTPUT_TRIAL_EVENT})[0]
