"""ADR-0014 G-5 (P4.3b): the form of a policy's document as the agent of 0.19.0 judged it, recorded from this
repository's history - raqib2/policy.py at the merge of 0.19.0 (commit 72fa9f2), whose whole file's SHA-256 was
e94360e44d73dda0f2de701d4453161a6eb66d20fff5ef7d198e8f8e36bff184 - its constants, its refusal, its form and its reading
of a document's bytes, as they stood, byte for byte. A test runs it (form_0_19_0) to hold that agent's answer to a
document that names a place: the whole document refused, as a key its form does not know."""

import json
import re

SOURCE = r'''
FORMAT = 1                     # decision 2: the format's number
NONE = "none"                  # decision 3: the word of a group that never had a policy: the catalog as it comes
KEYS = ("added", "agent", "format", "overlay")
ENTRY_KEYS = ("status", "thresholds")
STATUSES = ("on", "off")
ADDED_KEYS = ("fires", "id", "quiet", "severity", "title", "values", "when")
AGENT_KEYS = ("beat",)
ADDED_MOST, ENTRIES_MOST, THRESHOLDS_MOST, TEXT_MOST = 64, 256, 16, 1024   # the console's own bounds
BIGGEST = 2 ** 63 - 1
NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,63}\Z")   # a rule's id or a threshold's name, as the overlay writes it
WORD = re.compile(r"p([1-9][0-9]{0,17})-([0-9a-f]{12})\Z")   # decision 3: the store's POLICY_WORD
DOCUMENT_MOST = 1024 * 1024    # decision 2: the bytes of a document (the store's POLICY_MOST)

class Refused(Exception):
    """A document or a judging refused: lines, each in words of the endpoint's or its engine's own."""

    def __init__(self, lines):
        self.lines = [str(line) for line in lines]
        super().__init__("; ".join(self.lines))

# --- the form (decision 2) ---------------------------------------------------------------------------------------

def empty():
    """The document of the word `none`: the engine's catalog as it comes."""
    return {"added": [], "agent": {}, "format": FORMAT, "overlay": {}}


def canonical(doc):
    """Decision 3: a document's bytes, in the one fixed order, as ASCII text."""
    return json.dumps(doc, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


EMPTY = canonical(empty())


def _wrong(what):
    return "the policy's document: %s is not of its form: the whole document is refused" % what


def _text(value, what, empty_ok=False):
    if not isinstance(value, str) or len(value.encode("utf-8", "surrogatepass")) > TEXT_MOST or (
            not value and not empty_ok):
        raise Refused([_wrong(what)])
    return value


def _count(value, least, most, what):
    if isinstance(value, bool) or not isinstance(value, int) or not least <= value <= most:
        raise Refused([_wrong(what)])
    return value


def _keys(given, known, what, all_=False):
    """A key the form does not know refuses the whole document; all_: every one of them is given."""
    if not isinstance(given, dict):
        raise Refused([_wrong(what)])
    unknown = sorted(str(k) for k in given if k not in known)
    if unknown:
        raise Refused(["the policy's document: %s holds a key its form does not know (%s): the whole document is "
                       "refused" % (what, ", ".join(unknown)[:200])])
    if all_ and set(given) != set(known):
        raise Refused(["the policy's document: %s lacks %s: the whole document is refused" % (
            what, ", ".join(sorted(set(known) - set(given))))])
    return given


def form(doc):
    """Decision 2: the document judged of its form alone, as the console judges it - every key known, of its kind
    and bounded - and made anew (a copy); Refused where it is not. What it holds is the engine's to judge."""
    _keys(doc, KEYS, "the document", all_=True)
    if _count(doc["format"], FORMAT, FORMAT, "its format (a format this endpoint does not know)") != FORMAT:
        raise Refused([_wrong("its format")])
    entries = doc["overlay"]
    if not isinstance(entries, dict) or len(entries) > ENTRIES_MOST:
        raise Refused([_wrong("its overlay")])
    overlay_ = {}
    for rule, entry in entries.items():
        what = "the overlay's entry %s" % str(rule)[:64]
        if not isinstance(rule, str) or not NAME.match(rule):
            raise Refused([_wrong("an entry of its overlay")])
        _keys(entry, ENTRY_KEYS, what)
        if not entry:
            raise Refused([_wrong(what)])
        kept = {}
        if "status" in entry:
            if entry["status"] not in STATUSES:
                raise Refused([_wrong(what)])
            kept["status"] = entry["status"]
        if "thresholds" in entry:
            given = entry["thresholds"]
            if not isinstance(given, dict) or not given or len(given) > THRESHOLDS_MOST:
                raise Refused([_wrong(what)])
            for name, value in given.items():
                if not isinstance(name, str) or not NAME.match(name):
                    raise Refused([_wrong(what)])
                _count(value, 1, BIGGEST, what)
            kept["thresholds"] = dict(given)
        overlay_[rule] = kept
    if not isinstance(doc["added"], list) or len(doc["added"]) > ADDED_MOST:
        raise Refused([_wrong("its rules added (at most %d)" % ADDED_MOST)])
    added = []
    for n, answers in enumerate(doc["added"], 1):
        what = "its added rule %d" % n
        _keys(answers, ADDED_KEYS, what, all_=True)
        kept = {key: _text(answers[key], what, empty_ok=key == "title") for key in ADDED_KEYS if key != "values"}
        if not isinstance(answers["values"], list):
            raise Refused([_wrong(what)])
        kept["values"] = [_text(v, what) for v in answers["values"]]
        added.append(kept)
    agent_ = dict(_keys(doc["agent"], AGENT_KEYS, "its agent's settings"))
    if "beat" in agent_:
        _count(agent_["beat"], agent.BEAT_LEAST, agent.BEAT_MOST, "its agent's beat")
    return {"added": added, "agent": agent_, "format": FORMAT, "overlay": overlay_}

def document_problem(text):
    """None where text is a document's bytes as the store keeps them - ASCII, 1 to DOCUMENT_MOST bytes, one JSON
    object in its one fixed order; else why not."""
    if not isinstance(text, str) or not text.isascii() or not 0 < len(text) <= DOCUMENT_MOST:
        return "the policy's document is not ASCII text of at most %d bytes" % DOCUMENT_MOST
    try:
        held = json.loads(text)
    except (ValueError, RecursionError):
        held = None
    if not isinstance(held, dict) or canonical(held) != text:
        return "the policy's document is not one JSON object in its one fixed order (sorted keys, no space)"
    return None

def document_of(text):
    """The document of text, judged of its form: (doc, None) or (None, the lines of its refusal)."""
    problem = document_problem(text) if text != EMPTY else None
    if problem is not None:
        return None, [problem]
    try:
        return form(json.loads(text)), None
    except Refused as exc:
        return None, exc.lines
'''


def module():
    """The recorded code, run: its names, the agent's bounds of a beat as 0.19.0 held them (10 to 3600 s)."""
    class Agent:
        BEAT_LEAST, BEAT_MOST = 10, 3600
    names = {"json": json, "re": re, "agent": Agent}
    exec(compile(SOURCE, "raqib2/policy.py at 0.19.0 (recorded)", "exec"), names)
    return names
