"""ADR-0012 decisions 7 and 8, with Amendments A and B: the policy on the endpoint - its document's form and its
word as the console makes them, judged again here by this endpoint's own engine, put in the engine's home whole or
not at all, and the endpoint's own record of each policy taken or refused. The standard library alone: the engine is
imported by the judging's child alone (child(), judged()) - a process of the agent's own interpreter, isolated, no
shell, given its folder - never by the agent's own process; nothing of raqib2/server/ is imported.

The form (decision 2): one document of a fixed form with a format's number, as raqib2/server/policy.py's form() reads
it - the engine's overlay entries, the rules added as the engine's form's answers, the agent's settings (the beat).
A key the form does not know, at any level, refuses the whole document; a format not known refuses it whole. A test
holds that this form and the console's agree.

The word (decision 3): the document's bytes are its JSON in one fixed order (sorted keys, no space, ASCII), and its
word is p<number>-<the first twelve hexadecimal digits of their SHA-256>, as the store's policy_word() makes it; the
bytes the console answers must make the word the beat named (made()), else nothing of them is taken. The word `none`
is the engine's catalog as it comes: the empty document, taken with no request.

The judging (decision 7): Judging runs the document's judging in a child process of the agent's own interpreter
(child_command: -I -B -c, the folders of this code and of the engine given; on Windows no console window), its
working folder the judging's folder - made closed by the caller inside the engine's home - holding the document
(DOCUMENT) and, at its end, the child's answer (ANSWER). In the child (judged()): each added rule made again from its
answers by the engine's form (ruleform.build), its files written through the engine's own path check
(overlay.fixture_file) in the folder's .raqib/rules.d and judged by the engine's loader and fixture runner
(overlay.validate_rule); the overlay's entries written by the engine (overlay.write) to the folder's .raqib/rules.yaml
where there are any; then all of it loaded as a watch loads it (overlay.build, which measures a changed threshold) and
described (overlay.describe): anything the engine refuses refuses the whole. A place that begins with ~ is refused
before the engine is asked, as the console refuses it. The judging is bounded (JUDGE_SECONDS): past it its child is
ended (it alone) and the judging refused.

Placing (decision 7): only when everything is accepted, place() moves what the engine judged - the rules folder, the
overlay file (or, for a policy with no overlay entry, none), and the engine's measurement of it - into the engine's
home, the engine's rules folder there being the agent's alone and made equal to the policy. It is done while the
engine's watch is stopped, after the held file names the folder being placed (a journal): each step is done where it
is not yet done, so that a placing broken off is completed by the same call before any watch starts. digest_of()
names what a home holds, so that what was placed is held to what was judged.

The held policy (HELD in the agent's home, private as its other files): the word held, its document, its beat, when it
was taken, the folder being placed, the digest of what was placed, a refusal (one that stands - its engine's or its
form's - or one said alone, C-4), and the line a placing completed is to have and whether it was written (C-6); its
bound is on the file as written, checked at the writing (C-5). The endpoint's own record (decision 8, C-6): one file
of the policies taken and one apart of those refused, appended, private as the agent's other files - the time, the
word held before, the word, taken or not, and the reason - each turned over by itself at RECORD_MOST.

Amendment C: a judging's end is judged (an answer of its form), refused (its engine's or its form's: Refused) or a
fault (Fault: the endpoint's own - no answer, the bound, a file not read or written); judged_tree() judges the
engine's overlay, its rules folder and a staged folder as the agent's other files are before they are read or
placed (C-10); catalog_home() brings the engine's home to the catalog as it comes (C-4); a child not held in the
service's job and not seen ended is Unended (C-10).

What the engine reports off (decision 6): rules_said() reads, from the engine's own state (its rules_overlay, written
by the watch that runs), each rule it reports off and each entry of the overlay it refused, with why; None where that
report cannot be read (a beat then says no list: shown as not said, never as none off).

ADR-0014 Amendment E (P4.3), the protected places. E-1: a document may hold `places` - each a label, the system it is
of (linux or windows), its whole path of that system and whether the names inside it may leave the machine
(names_leave, false where not said) - at most PLACES_MOST of each system; a document that names none holds no such key
(its bytes and its word are as they were). Its shape is judged here (places_form) as the console judges it; whether
each place is of a place's form is the engine's own judging (places_judged, in the child: raqib.protected.judge_places,
each system's places by that system's rules, on any system), and a place it refuses refuses the policy whole. E-3: the
child writes the places of this endpoint's own system (own_system) into the staged folder's engine file of places
(.raqib/host/protected.json, names_leave always said; none: an empty list); place() moves it into the engine's home in
one step, inside the same journal as the rules, before the watch starts again; digest_of names it, so that a file of
places found other than what was placed is a change by another; a return to the catalog writes an empty list. The
places of another system are passed over and counted (the judged answer's `other`). E-4: places_said() reads, from the
engine's own state, each place of the policy held by its label: watched, or NOT protected with the watch's own
reason.

ADR-0015 decision 2 (P4.5): a document may hold `notices` - what a person is shown: {level (all, high or none),
places_always (whether a reach of a protected place is always shown)} - only where the setting is not the default
(all, and always), so that the bytes and the word of every document made before are as they were; its form is
raqib2/notice.py's (form_of), and a key of it this form does not know refuses the document whole, as every key."""

import hashlib
import importlib.util
import json
import os
import re
import secrets
import shutil
import stat
import subprocess
import sys
import time

from raqib2 import agent, notice

FORMAT = 1                     # decision 2: the format's number
NONE = "none"                  # decision 3: the word of a group that never had a policy: the catalog as it comes
KEYS = ("added", "agent", "format", "overlay")
PLACES = "places"              # ADR-0014 E-1: a key of the document where it names a place; none: not there at all
NOTICES = "notices"            # ADR-0015 decision 2: what a person is shown, where it is not the default (notice.py)
PLACE_KEYS = ("label", "names_leave", "path", "system")   # a place: its label, its system, its whole path, its names
SYSTEMS = ("linux", "windows")   # the systems a place is of
PLACES_MOST = 64               # E-1: a system's places, at most: the engine's own bound for one machine (PLACES_MAX)
PLACE_TEXT_MOST = 16384        # the bytes of a label or a path judged of its shape here; the engine judges each finer
ENTRY_KEYS = ("status", "thresholds")
STATUSES = ("on", "off")
ADDED_KEYS = ("fires", "id", "quiet", "severity", "title", "values", "when")
AGENT_KEYS = ("beat",)
ADDED_MOST, ENTRIES_MOST, THRESHOLDS_MOST, TEXT_MOST = 64, 256, 16, 1024   # the console's own bounds
BIGGEST = 2 ** 63 - 1
NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,63}\Z")   # a rule's id or a threshold's name, as the overlay writes it
WORD = re.compile(r"p([1-9][0-9]{0,17})-([0-9a-f]{12})\Z")   # decision 3: the store's POLICY_WORD
DOCUMENT_MOST = 1024 * 1024    # decision 2: the bytes of a document (the store's POLICY_MOST)
ANSWER_MOST = 2 * DOCUMENT_MOST + 4096   # the console's answer holding it, as a JSON string: each byte two at most
FETCH_SECONDS = 60             # the whole of the document's request, at most
JUDGE_SECONDS = 120            # decision 7: a judging's bound
KILL_SECONDS = 5               # the wait for a judging's child ended at its bound, bounded
HELD_MOST = 2 * DOCUMENT_MOST + 64 * 1024   # C-5: the held file as written - its document escaped, each byte two
RECORD_MOST = 4 << 20          # decision 8: each record's bytes, past which it is turned over (one older kept)
WHY_MOST = 1000                # the bytes of a refusal's reason said and recorded (the console keeps as many)
SAID_OFF_MOST, SAID_WHY_MOST = 128, 200   # A-3: the rules off a beat says, and the bytes of each one's reason
FOLDER_PREFIX = "policy-judging-"   # the judging's folder inside the engine's home
FOLDER_NAME = re.compile(r"policy-judging-[0-9a-f]{16}\Z")
DOCUMENT, ANSWER, BEFORE = "document.json", "answer.json", "before"
RAQIB_DIR, OVERLAY_NAME, RULES_NAME, MEASURED_NAME = ".raqib", "rules.yaml", "rules.d", "rules.measured.json"
# ADR-0014 E-3: the engine's file of places, in its watch's home (.raqib/host; raqib.protected.PLACES_NAME), and its
# form's number: a test holds them to the engine's own
HOST_NAME, PLACES_NAME, PLACES_VERSION = "host", "protected.json", 1
PLACES_FILE_MOST = 1 << 18     # the bytes of it digest_of reads (the engine reads as many: PLACES_FILE_MAX)
FILE_MOST, FILES_MOST = 1024 * 1024, 4096   # what digest_of reads of one file, and of a rules folder
WHERE = ("", "posix")          # the home a ~ place would stand for: none (refused before the engine is asked)
HOME_MARK = "~"
FOLDER_WORDS = "(the judging's folder)"   # the folder's path, said as words of its own
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)   # Windows: a child given no console window
# The child: the agent's own interpreter, isolated (-I), given the judging's folder and the folders this code and the
# engine's are imported from (sys.path made of them), on this module's child().
BOOT = ("import sys; sys.path[:0] = [p for p in sys.argv[2:] if p not in sys.path]; "
        "from raqib2 import policy; policy.child(sys.argv[1])")


class Refused(Exception):
    """A document or a judging refused: lines, each in words of the endpoint's or its engine's own."""

    def __init__(self, lines):
        self.lines = [str(line) for line in lines]
        super().__init__("; ".join(self.lines))


class Fault(Refused):
    """C-8: a judging that could not be made here - a fault of the endpoint's own, never its engine's refusal."""


class Unended(agent.Fault):
    """C-10: a judging's child that could not be held in the service's job and was not seen ended: as the watch's
    (ADR-0010 G-8), the service ends with a failure."""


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


def places_form(given):
    """ADR-0014 E-1: a document's protected places judged of their shape alone, as the console judges them - a list of
    at most PLACES_MOST for each system there is, each {label, system (linux or windows), path, names_leave (true or
    false; not said: false - the names inside may not leave the machine)}, no key it does not know - and made anew,
    each with its names_leave said. Whether a label and a path are of a place's form, and the bound of a system's
    places, are the engine's to judge (judged(), in the child: raqib.protected.judge_places), never here."""
    if not isinstance(given, list) or len(given) > PLACES_MOST * len(SYSTEMS):
        raise Refused([_wrong("its protected places (at most %d of each system)" % PLACES_MOST)])
    out = []
    for n, place in enumerate(given, 1):
        what = "its protected place %d" % n
        _keys(place, PLACE_KEYS, what)
        if not {"label", "path", "system"} <= set(place):
            raise Refused(["the policy's document: %s lacks %s: the whole document is refused" % (
                what, ", ".join(sorted({"label", "path", "system"} - set(place))))])
        if place["system"] not in SYSTEMS:
            raise Refused([_wrong("%s's system (%s)" % (what, " or ".join(SYSTEMS)))])
        leave = place.get("names_leave", False)
        if not isinstance(leave, bool):
            raise Refused([_wrong("%s's names_leave (true or false)" % what)])
        for key in ("label", "path"):
            if not isinstance(place[key], str) or len(place[key].encode("utf-8", "surrogatepass")) > PLACE_TEXT_MOST:
                raise Refused([_wrong(what)])
        out.append({"label": place["label"], "names_leave": leave, "path": place["path"], "system": place["system"]})
    return out


def form(doc):
    """Decision 2: the document judged of its form alone, as the console judges it - every key known, of its kind
    and bounded - and made anew (a copy); Refused where it is not. What it holds is the engine's to judge. ADR-0014
    E-1: places, where the document names any (places_form); a document that names none holds no such key, so that
    the bytes of every document made before it are as they were."""
    _keys(doc, KEYS + (PLACES, NOTICES), "the document")
    if not set(KEYS) <= set(doc):
        raise Refused(["the policy's document: the document lacks %s: the whole document is refused" % (
            ", ".join(sorted(set(KEYS) - set(doc))))])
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
    out = {"added": added, "agent": agent_, "format": FORMAT, "overlay": overlay_}
    places = places_form(doc.get(PLACES, []))
    if places:
        out[PLACES] = places
    if NOTICES in doc:   # ADR-0015 decision 2: what a person is shown, where it is not the default
        try:
            setting = notice.form_of(doc[NOTICES])
        except ValueError as exc:
            raise Refused([_wrong("%s (%s)" % (NOTICES, exc))]) from None
        if setting != notice.DEFAULT:
            out[NOTICES] = setting
    return out


def own_system(platform=None):
    """ADR-0014 E-1, E-3: the system of a place this endpoint's engine watches - linux, windows - or None (another
    system: macOS, D-18), by the interpreter's own word."""
    platform = sys.platform if platform is None else platform
    return "linux" if platform.startswith("linux") else "windows" if platform == "win32" else None


def places_of(doc, system=None):
    """E-1, E-3: (the places of this endpoint's own system in the document, in their order; the count of those of
    another system, passed over)."""
    system = own_system() if system is None else system
    places = list(doc.get(PLACES) or ()) if isinstance(doc, dict) else []
    mine = [p for p in places if p.get("system") == system]
    return mine, len(places) - len(mine)


# --- the word (decision 3) ---------------------------------------------------------------------------------------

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


def word_of(number, text):
    """Decision 3: the word of the document text as the number-th policy of its group - the store's own way."""
    return "p%d-%s" % (number, hashlib.sha256(text.encode("ascii")).hexdigest()[:12])


def made(word, text):
    """Decision 7: None where the bytes text make the word (for `none`, the empty document alone); else why not."""
    if word == NONE:
        return None if text == EMPTY else "the word none names the empty document alone"
    found = WORD.match(word) if isinstance(word, str) else None
    if found is None:
        return "%r is not a policy's word" % str(word)[:64]
    problem = document_problem(text)
    if problem is not None:
        return problem
    if word_of(int(found.group(1)), text) != word:
        return "the bytes the console answered do not make the word %s (their digest begins %s)" % (
            word, hashlib.sha256(text.encode("ascii")).hexdigest()[:12])
    return None


def word_said(value):
    """The word a beat's answer named: the word, or None where it named none (keep what is held) or no word."""
    return value if isinstance(value, str) and (value == NONE or WORD.match(value)) else None


def document_of(text):
    """The document of text, judged of its form: (doc, None) or (None, the lines of its refusal)."""
    problem = document_problem(text) if text != EMPTY else None
    if problem is not None:
        return None, [problem]
    try:
        return form(json.loads(text)), None
    except Refused as exc:
        return None, exc.lines


# --- the judging (decision 7) ------------------------------------------------------------------------------------

def code_folders():
    """The folders this code and the engine's are imported from, as the child is given them - the engine's found by
    the interpreter's own finder, never imported here. Fault where the engine cannot be found."""
    found = [os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
    spec = importlib.util.find_spec("raqib")
    origin = getattr(spec, "origin", None) if spec is not None else None
    if not origin:
        raise agent.Fault("this endpoint's engine (raqib) cannot be found by its interpreter: nothing can be judged")
    engine_folder = os.path.dirname(os.path.dirname(os.path.abspath(origin)))
    return list(dict.fromkeys(found + [engine_folder]))


def child_command(folder, folders, executable=None):
    """The judging's child: the agent's own interpreter, isolated, no shell; ADR-0015 decision 8 (P4.5): writing no
    bytecode beside the code it judges (-B)."""
    return [executable or sys.executable, "-I", "-B", "-c", BOOT, folder] + list(folders)


def _said(text, folder):
    """The engine's words with the judging's folder said as words of its own."""
    text = str(text)
    for path in sorted({folder, os.path.realpath(folder)}, key=len, reverse=True):
        text = text.replace(path, FOLDER_WORDS)
    return text


def homes(doc, split):
    """The added rules of places with a place or an example that begins with ~: [(n, id)]."""
    found = []
    for n, answers in enumerate(doc["added"], 1):
        if answers["when"] != "path":
            continue
        typed = split(answers["values"]) + [answers["fires"], answers["quiet"]]
        if any(t.strip().startswith(HOME_MARK) for t in typed):
            found.append((n, answers["id"]))
    return found


def judged(folder):
    """The child's own (decision 7): the document in folder judged whole by this endpoint's engine, in folder - its
    .raqib/rules.d and .raqib/rules.yaml written there as a watch would read them in a home. Returns the answer
    {answer: judged, applied, off, added, overlay, digest (C-4: of what it judged, digest_of)}; Refused with the
    engine's words where it refuses anything; Fault (C-8) where the judging could not be made here."""
    from raqib import overlay, protected, ruleform
    from raqib.rules import engine
    try:
        with open(os.path.join(folder, DOCUMENT), "rb") as handle:
            text = handle.read(DOCUMENT_MOST + 1).decode("ascii")
    except (OSError, UnicodeDecodeError) as exc:
        raise Fault(["the document could not be read in the judging's folder (%s)" % type(exc).__name__]) from None
    doc, lines = document_of(text)
    if doc is None:
        raise Refused(lines)
    refused = ["its added rule %d (%s): a place begins with ~, and an endpoint's engine has a home of its own that "
               "is no person's" % (n, rid) for n, rid in homes(doc, ruleform.split_values)]
    refused += places_judged(doc, protected)
    if refused:
        raise Refused(refused)
    try:
        os.mkdir(overlay.raqib_dir(folder), 0o700)
        mine, other = places_of(doc)
        places_written(os.path.join(overlay.raqib_dir(folder), HOST_NAME), mine)   # E-3: staged, judged before
        rules_d = overlay.user_dir(folder)
        os.mkdir(rules_d, 0o700)
        taken = {r.id for r in engine.load_catalog(overlay.CATALOG)}
        added = []
        for n, answers in enumerate(doc["added"], 1):
            try:
                built = ruleform.build(dict(answers, values=list(answers["values"])), taken, WHERE)
                place = overlay.fixture_file(rules_d, built.rid)
                os.mkdir(place, 0o700)
                for rel, body in list(built.files.items()) + [(built.rid + ".yaml", built.yaml)]:
                    with open(overlay.fixture_file(place, rel), "w", encoding="ascii", newline="\n") as handle:
                        handle.write(body)
                overlay.validate_rule(os.path.join(place, built.rid + ".yaml"), place, taken, user=True)
            except ruleform.Refused as exc:
                refused += ["its added rule %d (%s), %s: its engine says: %s" % (
                    n, answers["id"], ruleform.FIELD_WORDS.get(field, field), _said(why, folder))
                    for field, why in exc.refusals]
                continue
            except overlay.OverlayError as exc:
                refused.append("its added rule %d (%s): its engine says: %s" % (n, answers["id"], _said(exc, folder)))
                continue
            taken.add(built.rid)
            added.append(built.rid)
        if refused:
            raise Refused(refused)
        if doc["overlay"]:
            try:
                overlay.write({"rules": doc["overlay"]}, folder)
            except (overlay.OverlayError, AssertionError) as exc:
                raise Refused(["its engine says: %s" % _said(exc, folder)]) from None
        rules = overlay.build(engine.load_catalog(overlay.CATALOG), overlay=overlay.overlay_path(folder),
                              user_rules=rules_d)
        info = overlay.describe(rules)
        said = ([info["hole"]] if info.get("hole") else []) + list(info.get("refused") or []) + list(
            info.get("user_refused") or [])
        if said:
            raise Refused(["its engine says: %s" % _said(line, folder) for line in said])
        return {"answer": "judged", "applied": [_said(a, folder) for a in info.get("applied") or []],
                "off": sorted(str(o["rule_id"]) for o in info.get("off") or []), "added": added,
                "overlay": bool(doc["overlay"]), "digest": digest_of(os.path.join(folder, RAQIB_DIR)),
                "places": len(mine), "other": other}
    except (engine.RuleError, overlay.OverlayError) as exc:
        raise Refused(["its engine says: %s" % _said(exc, folder)]) from None
    except OSError as exc:   # C-8: the endpoint's own, not its engine's refusal
        raise Fault(["the judging could not write or read in its folder: %s" % _said(exc, folder)]) from None


def places_judged(doc, protected):
    """ADR-0014 E-1: the document's places judged by this endpoint's engine, each system's by its own rules on any
    system (protected: the engine's raqib.protected, as the judging's child alone imports it; its judge_places, a pure
    function - a label's form, a whole path of that system, no label and no path twice, at most PLACES_MAX), as its
    watch judges its file of places: the lines of its refusal, or []."""
    lines = []
    for system in SYSTEMS:
        given = [{"label": p["label"], "path": p["path"], protected.NAMES_LEAVE: p["names_leave"]}
                 for p in doc.get(PLACES) or () if p["system"] == system]
        if not given:
            continue
        _got, why = protected.judge_places({"v": protected.PLACES_VERSION, "places": given},
                                           protected.WINDOWS if system == "windows" else None)
        if why is None:
            why = places_bounded([dict(p, system=system) for p in doc.get(PLACES) or () if p["system"] == system],
                                 protected)
        if why is not None:
            lines.append("its protected places of %s (counted in their order among that system's): its engine says: "
                         "%s" % (system, why))
    return lines


def places_bounded(places, protected):
    """ADR-0014 G-4 (P4.3b): why one system's places, together, pass what the engine's watch takes - the bytes of its
    file of places as the agent writes it (places_text; the engine's PLACES_FILE_MAX) or of the one line its helper
    is handed (the engine's own places_line and PLACES_BYTES_MAX), read from the engine - or None. The console and
    the endpoint call it alike (protected: the engine's raqib.protected), so that no place is left unwatched for the
    helper's line being too long: the document is refused before."""
    size = len(places_text(places))
    if size > protected.PLACES_FILE_MAX:
        return ("together they pass the bound of %d bytes of the watch's file of places (%d bytes)" % (
            protected.PLACES_FILE_MAX, size))
    _line, _kept, left = protected.places_line([{"label": p["label"], "path": p["path"]} for p in places])
    if left:
        return ("together they pass the bound of %d bytes of the one line the watch's helper is handed: %d of them "
                "would be left out" % (protected.PLACES_BYTES_MAX, len(left)))
    return None


def places_text(places):
    """ADR-0014 E-3: the bytes of the engine's file of places holding these places of the endpoint's own system -
    {"v": 1, "places": [{label, path, names_leave}]}, its names_leave always said; no place: an empty list."""
    return json.dumps({"v": PLACES_VERSION, "places": [{"label": p["label"], "names_leave": p["names_leave"] is True,
                                                        "path": p["path"]} for p in places]},
                      sort_keys=True, ensure_ascii=True).encode("ascii")


def places_written(host, places):
    """E-3: the engine's file of places written in host (its watch's home, made closed where it is not), whole in one
    step - beside it, then put in its place - the agent's own and closed (agent.write_private). OSError where it
    cannot be; a host that is a link or no folder is refused."""
    if not os.path.lexists(host):
        os.mkdir(host, 0o700)
    if not stat.S_ISDIR(_not_link(host).st_mode):
        raise OSError("%s is not a folder" % host)
    agent.write_private(os.path.join(host, PLACES_NAME), places_text(places))


def child(folder):
    """The judging's child: the document in folder judged, and its one answer written in folder (ANSWER):
    {answer: judged, ...}, {answer: refused, lines} (its engine's or its form's), or {answer: fault, lines} (C-8).
    C-10: what it writes is its own alone (its mask 077: no other may read or write it, on POSIX)."""
    os.umask(0o077)
    try:
        answer = judged(folder)
    except Fault as exc:
        answer = {"answer": "fault", "lines": exc.lines}
    except Refused as exc:
        answer = {"answer": "refused", "lines": exc.lines}
    except Exception as exc:   # the engine's fault: said by its kind alone
        answer = {"answer": "fault", "lines": ["its engine failed while it judged (%s)" % type(exc).__name__]}
    agent.write_private(os.path.join(folder, ANSWER), json.dumps(answer, ensure_ascii=True).encode("ascii"))


def answer_of(folder, code):
    """The child's answer, read from its folder and judged of its form: {answer: judged, applied, off, added,
    overlay, digest}, {answer: refused, lines} (its engine's or its form's) or {answer: fault, lines} (C-8: no
    answer, or one of no form, is a fault of the endpoint's own)."""
    try:
        with open(os.path.join(folder, ANSWER), "rb") as handle:
            got = json.loads(handle.read(DOCUMENT_MOST + 1).decode("ascii"))
    except (OSError, ValueError, UnicodeDecodeError, RecursionError):
        got = None
    texts = lambda value: isinstance(value, list) and all(isinstance(v, str) for v in value)   # noqa: E731
    counts = lambda value: isinstance(value, int) and not isinstance(value, bool) and value >= 0   # noqa: E731
    if isinstance(got, dict) and got.get("answer") == "judged" and texts(got.get("applied")) and texts(
            got.get("off")) and texts(got.get("added")) and isinstance(got.get("overlay"), bool) and isinstance(
            got.get("digest"), str) and agent.SHA256.match(got["digest"]) and counts(got.get("places")) and counts(
            got.get("other")):
        return got
    if isinstance(got, dict) and got.get("answer") in ("refused", "fault") and texts(got.get("lines")) and (
            got["lines"]):
        return {"answer": got["answer"], "lines": got["lines"]}
    return {"answer": "fault", "lines": ["the judging gave no answer of its form (its child ended with %s)" % code]}


class Judging:
    """Decision 7: one document's judging, in a child process of the agent's own interpreter, in a closed folder the
    caller made inside the engine's home; looked at by poll(), never waited for. At its bound its child alone is
    ended. hold(child): ADR-0010 D-2 on Windows - the child held in the service's job (None, or the fault in
    words). system: os.name, as the agent reads it (on Windows the child has no console window)."""

    def __init__(self, word, text, folder, command, environ, seconds=JUDGE_SECONDS, mono=None, hold=None,
                 system=None, again=False):
        self.word, self.text, self.folder, self.again = word, text, folder, again
        self.command, self.environ, self.seconds = list(command), dict(environ), seconds
        self.mono = mono or time.monotonic
        self.hold, self.system = hold, system or agent.SYSTEM
        self.child, self.deadline = None, None

    def start(self):
        """The document written in the folder and the child started; Fault where it could not be."""
        agent.write_private(os.path.join(self.folder, DOCUMENT), self.text.encode("ascii"))
        flags = NO_WINDOW if self.system == "nt" else 0
        more = {"creationflags": flags} if flags else {}
        self.child = subprocess.Popen(self.command, cwd=self.folder, env=self.environ, stdin=subprocess.DEVNULL,
                                      stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, close_fds=True, **more)
        self.deadline = self.mono() + self.seconds
        if self.hold is not None:
            fault = self.hold(self.child)
            if fault is not None:
                self.end()
                if self.child.poll() is None:   # C-10: as the watch's (G-8)
                    raise Unended("the judging's child could not be held in the service's job (%s) and was NOT seen "
                                  "ended in %d s" % (fault, KILL_SECONDS))
                raise agent.Fault("the judging's child could not be held in the service's job (%s): it was ended"
                                  % fault)
        return self

    def end(self):
        """Its child alone, ended and waited for, bounded."""
        child = self.child
        if child is None or child.poll() is not None:
            return
        try:
            child.kill()
            child.wait(KILL_SECONDS)
        except (OSError, subprocess.SubprocessError):
            pass

    def poll(self):
        """None while its child judges inside its bound; else its answer (answer_of), or at its bound its child ended
        and a refusal that says so."""
        code = self.child.poll()
        if code is None:
            if self.mono() < self.deadline:
                return None
            self.end()
            return {"answer": "fault", "ended": True, "lines": [
                "the judging passed its bound of %d s and was ended: nothing of the policy is taken" % self.seconds]}
        return answer_of(self.folder, code)


# --- placing (decision 7) -----------------------------------------------------------------------------------------

def _not_link(path):
    st = os.lstat(path)
    if stat.S_ISLNK(st.st_mode) or (getattr(st, "st_file_attributes", 0) or 0) & 0x400:
        raise OSError("%s is a link" % path)
    return st


def digest_of(base):
    """What a home's .raqib holds of a policy - its overlay file (or none) and its rules folder, each file by its
    path and bytes - as one SHA-256; OSError where a link is met or a bound passed."""
    h = hashlib.sha256(b"raqib2 policy placed 1\n")
    overlay_ = os.path.join(base, OVERLAY_NAME)
    if os.path.lexists(overlay_):
        if not stat.S_ISREG(_not_link(overlay_).st_mode):
            raise OSError("%s is not a file" % overlay_)
        with open(overlay_, "rb") as handle:
            data = handle.read(FILE_MOST + 1)
        if len(data) > FILE_MOST:
            raise OSError("%s is past its bound of %d bytes" % (overlay_, FILE_MOST))
        h.update(b"overlay %d\n" % len(data) + data)
    else:
        h.update(b"overlay absent\n")
    rules = os.path.join(base, RULES_NAME)
    if not os.path.lexists(rules):
        h.update(b"rules absent\n")
        return places_digested(base, h)
    if not stat.S_ISDIR(_not_link(rules).st_mode):
        raise OSError("%s is not a folder" % rules)
    count = 0

    def unlisted(exc):
        raise exc
    for top, folders, names in os.walk(rules, onerror=unlisted):
        folders.sort()
        for name in sorted(folders) + sorted(names):
            count += 1
            if count > FILES_MOST:
                raise OSError("%s holds more than %d things" % (rules, FILES_MOST))
            path = os.path.join(top, name)
            rel = os.path.relpath(path, rules).replace(os.sep, "/")
            st = _not_link(path)
            if stat.S_ISDIR(st.st_mode):
                h.update(b"folder %s\n" % rel.encode("utf-8", "replace"))
                continue
            if not stat.S_ISREG(st.st_mode):
                raise OSError("%s is not a file" % path)
            with open(path, "rb") as handle:
                data = handle.read(FILE_MOST + 1)
            if len(data) > FILE_MOST:
                raise OSError("%s is past its bound of %d bytes" % (path, FILE_MOST))
            h.update(b"file %s %d\n" % (rel.encode("utf-8", "replace"), len(data)) + data)
    return places_digested(base, h)


def places_digested(base, h):
    """ADR-0014 E-3: the digest h, with the engine's file of places where it is there (host/protected.json: its
    bytes); where it is not, nothing is added - so that what a home held before places were placed is named as it
    was. OSError where it is a link, not a regular file, or past its bound."""
    host = os.path.join(base, HOST_NAME)
    if not os.path.lexists(host):
        return h.hexdigest()
    if not stat.S_ISDIR(_not_link(host).st_mode):
        raise OSError("%s is not a folder" % host)
    path = os.path.join(host, PLACES_NAME)
    if os.path.lexists(path):
        if not stat.S_ISREG(_not_link(path).st_mode):
            raise OSError("%s is not a file" % path)
        with open(path, "rb") as handle:
            data = handle.read(PLACES_FILE_MOST + 1)
        if len(data) > PLACES_FILE_MOST:
            raise OSError("%s is past its bound of %d bytes" % (path, PLACES_FILE_MOST))
        h.update(b"places %d\n" % len(data) + data)
    return h.hexdigest()


def place(engine_home, folder, overlay_kept):
    """Decision 7: what the engine judged in folder put in the engine's home, the engine's watch stopped: its rules
    folder (the one there moved aside into folder, removed with it), its overlay file - or, where the policy has no
    overlay entry (overlay_kept False), the one there moved aside - and the engine's measurement of it. Each step is
    done where it is not yet done, so that a placing broken off is completed by the same call. OSError where a step
    fails; nothing is ever put back half."""
    target, staged = os.path.join(engine_home, RAQIB_DIR), os.path.join(folder, RAQIB_DIR)
    before = os.path.join(folder, BEFORE)
    if not os.path.lexists(target):
        os.mkdir(target, 0o700)
    if not stat.S_ISDIR(_not_link(target).st_mode):
        raise OSError("%s is not a folder" % target)

    def aside(path, name):
        if not os.path.isdir(before):
            os.mkdir(before, 0o700)
        os.rename(path, os.path.join(before, name))
    new, old = os.path.join(staged, RULES_NAME), os.path.join(target, RULES_NAME)
    if os.path.lexists(new):
        if os.path.lexists(old):
            aside(old, RULES_NAME)
        os.rename(new, old)
    new, old = os.path.join(staged, OVERLAY_NAME), os.path.join(target, OVERLAY_NAME)
    if overlay_kept:
        if os.path.lexists(new):
            os.replace(new, old)
    elif os.path.lexists(old):
        aside(old, OVERLAY_NAME)
    new, old = os.path.join(staged, MEASURED_NAME), os.path.join(target, MEASURED_NAME)
    if os.path.lexists(new):
        os.replace(new, old)
    new = os.path.join(staged, HOST_NAME, PLACES_NAME)   # ADR-0014 E-3: the engine's file of places, in one step
    if os.path.lexists(new):
        host = os.path.join(target, HOST_NAME)
        if not os.path.lexists(host):
            os.mkdir(host, 0o700)
        if not stat.S_ISDIR(_not_link(host).st_mode):
            raise OSError("%s is not a folder" % host)
        os.replace(new, os.path.join(host, PLACES_NAME))


def judged_tree(base):
    """C-10: what a home's .raqib holds of a policy - the folder itself, its overlay file and its rules folder with
    everything beneath - judged as the agent's other files are: no link, whose it is, and nobody else may write it
    (agent.judged: on POSIX its user's own, open no wider than 755; on Windows by its list). agent.Fault where any is
    refused; what is not there is not judged."""
    if not os.path.lexists(base):
        return
    agent.judged(base, 0o755, secret=False)
    overlay_ = os.path.join(base, OVERLAY_NAME)
    if os.path.lexists(overlay_):
        agent.judged(overlay_, 0o755, secret=False)
    places = os.path.join(base, HOST_NAME, PLACES_NAME)   # ADR-0014 E-3: the engine's file of places, the agent's
    if os.path.lexists(places):
        agent.judged(places, 0o755, secret=False)
    rules = os.path.join(base, RULES_NAME)
    if not os.path.lexists(rules):
        return
    agent.judged(rules, 0o755, secret=False)
    count = 0

    def unlisted(exc):
        raise agent.Fault("%s could not be listed (%s): refused" % (getattr(exc, "filename", rules),
                                                                    type(exc).__name__))
    for top, folders, names in os.walk(rules, onerror=unlisted):
        folders.sort()
        for name in sorted(folders) + sorted(names):
            count += 1
            if count > FILES_MOST:
                raise agent.Fault("%s holds more than %d things: refused" % (rules, FILES_MOST))
            agent.judged(os.path.join(top, name), 0o755, secret=False)


REPARSE, FOLDER_ATTRIBUTE = 0x400, 0x10   # Windows' file attributes: a point of reparse (a link, a junction); a folder


def is_link(st):
    """A link, by its stat: a symbolic link, or on Windows any point of reparse (a junction too)."""
    return stat.S_ISLNK(st.st_mode) or bool((getattr(st, "st_file_attributes", 0) or 0) & REPARSE)


def link_removed(path, system=None, calls=None):
    """ADR-0012 E-1: a link removed as a link alone, never what it leads to. On Windows a link or a junction to a
    folder is removed by the call that removes a folder's entry (RemoveDirectory, which takes the point away and not
    what it points at); every other link, on every system, by unlink, which removes the link itself. system and calls
    (lstat, rmdir, unlink) are passed in so that both ways are held by tests on one system. The words of a failure,
    or None."""
    system = agent.SYSTEM if system is None else system
    calls = calls or {"lstat": os.lstat, "rmdir": os.rmdir, "unlink": os.unlink}
    try:
        st = calls["lstat"](path)
        if not is_link(st):
            return "not a link"
        if system == "nt" and (getattr(st, "st_file_attributes", 0) or 0) & FOLDER_ATTRIBUTE:
            calls["rmdir"](path)
        else:
            calls["unlink"](path)
    except OSError as exc:
        return type(exc).__name__
    return None


def catalog_home(engine_home, keep=None, system=None, calls=None):
    """C-4: the engine's home brought to the catalog as it comes - no overlay file, no rules folder, no measurement
    of one, and the folders of a placing removed, but keep (ADR-0012 E-1: the folder of a judging that is running);
    ADR-0014 E-3: and the engine's file of places an empty list, written whole in one step - no place is watched under
    rules the endpoint does not hold (one that could not be written is said in what is returned).
    E-1: where the engine's folder is itself a link, the link alone is removed - nothing beneath it, never what it
    leads to. Returns (the words of what could not be removed, or None; the words of a link removed - changed by
    another - or None)."""
    left, linked = [], None
    target = os.path.join(engine_home, RAQIB_DIR)
    try:
        st = os.lstat(target)
    except OSError:
        st = None
    if st is not None and is_link(st):
        failed = link_removed(target, system, calls)
        linked = ("the engine's folder %s was a link - changed by another: the link itself %s, never what it leads "
                  "to" % (RAQIB_DIR, "was removed" if failed is None else "could NOT be removed (%s)" % failed))
        if failed is not None:
            left.append("%s (%s)" % (RAQIB_DIR, failed))
    elif st is not None:
        for name in (OVERLAY_NAME, MEASURED_NAME, RULES_NAME):
            path = os.path.join(target, name)
            if not os.path.lexists(path):
                continue
            try:
                if os.path.isdir(path) and not os.path.islink(path) and not is_link(os.lstat(path)):
                    said = removed_folder(path)
                    if said is not None:
                        left.append("%s (%s)" % (name, said))
                elif is_link(os.lstat(path)):
                    failed = link_removed(path, system, calls)
                    if failed is not None:
                        left.append("%s (%s)" % (name, failed))
                else:
                    os.unlink(path)
            except OSError as exc:
                left.append("%s (%s)" % (name, type(exc).__name__))
    for folder in leftovers(engine_home, keep=keep):
        said = removed_folder(folder)
        if said is not None:
            left.append("%s (%s)" % (os.path.basename(folder), said))
    try:   # ADR-0014 E-3: no place is watched under rules the endpoint does not hold - an empty list, in one step
        if not os.path.lexists(target):
            os.mkdir(target, 0o700)
        if not stat.S_ISDIR(_not_link(target).st_mode):
            raise OSError("not a folder")
        places_written(os.path.join(target, HOST_NAME), [])
    except OSError as exc:
        left.append("%s/%s/%s (the empty list of places NOT written: %s)" % (RAQIB_DIR, HOST_NAME, PLACES_NAME,
                                                                              type(exc).__name__))
    return "; ".join(left) or None, linked


def removed_folder(folder):
    """The judging's folder removed; the words of what could not be removed, or None."""
    failed = []
    if not os.path.lexists(folder):
        return None
    if sys.version_info >= (3, 12):
        shutil.rmtree(folder, onexc=lambda fn, path, exc: failed.append(type(exc).__name__))
    else:
        shutil.rmtree(folder, onerror=lambda fn, path, exc: failed.append(exc[0].__name__))
    return (", ".join(sorted(set(failed))) or "not removed") if failed or os.path.lexists(folder) else None


def folder_new(engine_home):
    """The path of a new judging's folder inside the engine's home (made closed by the caller)."""
    return os.path.join(engine_home, FOLDER_PREFIX + secrets.token_hex(8))


def leftovers(engine_home, keep=None):
    """The judging's folders a service that ended left in the engine's home, but the one being placed."""
    try:
        names = os.listdir(engine_home)
    except OSError:
        return []
    return sorted(os.path.join(engine_home, n) for n in names if FOLDER_NAME.match(n) and n != keep)


# --- the held policy -----------------------------------------------------------------------------------------------

def held_default():
    """No policy taken: the word none, the engine's home as it is (nothing placed by the agent). why and recorded
    (C-6): the line of the endpoint's record a placing completed is to have, and whether it was written."""
    return {"word": NONE, "document": None, "beat": None, "taken": None, "placing": None, "digest": None,
            "overlay": False, "refused": None, "was": None, "why": None, "recorded": True}


def held_problem(held):
    """None where held is of the held file's form; else why not."""
    if not isinstance(held, dict) or set(held) != set(held_default()):
        return "not of its form"
    word = held["word"]
    if not (word == NONE or (isinstance(word, str) and WORD.match(word))):
        return "its word is not a policy's"
    if held["document"] is None:   # none held, with no document: the digest of a home brought to the catalog (C-4)
        if word != NONE or held["placing"] is not None:
            return "a word with no document"
    elif made(word, held["document"]) is not None or document_of(held["document"])[0] is None:
        return "its document does not make its word"
    beat = held["beat"]
    if beat is not None and (isinstance(beat, bool) or not isinstance(beat, int) or not
                             agent.BEAT_LEAST <= beat <= agent.BEAT_MOST):
        return "its beat"
    if held["placing"] is not None and not (isinstance(held["placing"], str) and FOLDER_NAME.match(held["placing"])):
        return "the folder it places"
    if held["digest"] is not None and not (isinstance(held["digest"], str) and agent.SHA256.match(held["digest"])):
        return "its digest"
    if not isinstance(held["overlay"], bool) or not isinstance(held["recorded"], bool):
        return "its overlay"
    if held["why"] is not None and (not isinstance(held["why"], str) or len(held["why"]) > WHY_MOST * 2):
        return "its line"
    for key in ("taken", "was"):
        if held[key] is not None and (not isinstance(held[key], str) or len(held[key]) > 64):
            return key
    refused = held["refused"]
    if refused is not None and not (isinstance(refused, dict) and set(refused) == {"policy", "why", "at", "engine",
                                                                                   "stands"}
                                    and word_said(refused["policy"]) and all(isinstance(refused[k], str) for k in (
                                        "why", "at", "engine")) and 0 < len(refused["why"]) <= WHY_MOST * 2
                                    and isinstance(refused["stands"], bool)):
        return "its refusal"
    return None


def read_held(home):
    """The policy held, from HELD in the agent's home - judged as the agent's other private files are; the default
    where there is none. Fault where it is not the agent's own, or not of its form."""
    path = os.path.join(home, agent.POLICY_HELD)
    if not os.path.lexists(path):
        return held_default()
    agent.judged(path, 0o600)
    try:
        with open(path, "rb") as handle:
            data = handle.read(HELD_MOST + 1)
        held = json.loads(data.decode("ascii")) if len(data) <= HELD_MOST else None
    except (OSError, ValueError, UnicodeDecodeError, RecursionError) as exc:
        raise agent.Fault("the policy held (%s) could not be read (%s)" % (path, type(exc).__name__)) from None
    problem = held_problem(held)
    if problem is not None:
        raise agent.Fault("the policy held (%s) is not of its form: %s" % (path, problem))
    return held


def held_bytes(held):
    """The held file's bytes; ValueError where held is not of its form or (C-5) they pass the bound its reading
    takes - checked at the writing, so that what is written is always read back."""
    problem = held_problem(held)
    if problem is not None:
        raise ValueError("the policy held: %s" % problem)
    data = json.dumps(held, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("ascii")
    if len(data) > HELD_MOST:
        raise ValueError("the policy held: %d bytes, past the bound of %d its reading takes" % (len(data), HELD_MOST))
    return data


def write_held(home, held):
    """The policy held written whole or not at all, private (agent.write_private); ValueError where it cannot be
    held (held_bytes)."""
    agent.write_private(os.path.join(home, agent.POLICY_HELD), held_bytes(held))


def word_in(home):
    """C-4: the word a held file that cannot be believed names, where it names one of a word's form; else none."""
    try:
        with open(os.path.join(home, agent.POLICY_HELD), "rb") as handle:
            got = json.loads(handle.read(HELD_MOST + 1).decode("ascii"))
    except (OSError, ValueError, UnicodeDecodeError, RecursionError):
        return NONE
    return (word_said(got.get("word")) or NONE) if isinstance(got, dict) else NONE


def cut(text, most):
    """A text as one line of printable ASCII, at most most bytes (past it cut and ended with ...)."""
    text = " ".join("".join(ch if 32 <= ord(ch) < 127 else (" " if ord(ch) < 32 else "?")
                            for ch in str(text)[:most * 4]).split())
    return text if len(text) <= most else text[:most - 3] + "..."


# --- the endpoint's own record (decision 8) -------------------------------------------------------------------------

def record_names(taken):
    """C-6: the record of policies taken, and apart the record of policies refused: (its name, its older one's)."""
    return (agent.POLICY_RECORD, agent.POLICY_RECORD_OLDER) if taken else (agent.POLICY_REFUSED,
                                                                           agent.POLICY_REFUSED_OLDER)


def record(home, at, held, word, taken, why):
    """Decision 8: one line appended to the endpoint's own record in the agent's home - the time, the word held
    before, the word, taken or not, the reason - private as the agent's other files (0600, judged; on Windows born
    in its closed home). C-6: a policy taken in one file, a policy refused in another, each turned over by itself
    past RECORD_MOST (one older kept), so that refusals never push out what was taken. OSError or Fault where it
    cannot be."""
    name, older_name = record_names(taken)
    path = os.path.join(home, name)
    line = json.dumps({"at": at, "held": held, "word": word, "taken": bool(taken), "why": cut(why, WHY_MOST)},
                      sort_keys=True, ensure_ascii=True).encode("ascii") + b"\n"
    if os.path.lexists(path):
        agent.judged(path, 0o600)
        if os.lstat(path).st_size + len(line) > RECORD_MOST:
            older = os.path.join(home, older_name)
            if os.path.lexists(older):
                agent.judged(older, 0o600)
            os.replace(path, older)
    fd = os.open(path, os.O_WRONLY | os.O_APPEND | os.O_CREAT | getattr(os, "O_NOFOLLOW", 0)
                 | getattr(os, "O_BINARY", 0), 0o600)
    try:
        os.write(fd, line)
        os.fsync(fd)
    finally:
        os.close(fd)
    agent.judged(path, 0o600)


def record_lines(home, most=RECORD_MOST, taken=True):
    """A record's lines, as written (for the tests and the rig): [dict] of the policies taken, or (taken False) of
    those refused; a line not read is left out."""
    try:
        with open(os.path.join(home, record_names(taken)[0]), "rb") as handle:
            data = handle.read(most)
    except OSError:
        return []
    lines = []
    for raw in data.splitlines():
        try:
            got = json.loads(raw.decode("ascii"))
        except (ValueError, UnicodeDecodeError):
            continue
        if isinstance(got, dict):
            lines.append(got)
    return lines


# --- what the engine reports off (decision 6) ----------------------------------------------------------------------

def rules_said(state, word):
    """From the engine's own state (its rules_overlay, as the watch that runs wrote it): (off, lines). off: each rule
    it reports off and each entry of the overlay it refused, {rule, why}, at most SAID_OFF_MOST - or None where its
    report cannot be read; lines: what it says that is no rule's (an overlay it took for a hole), for what the
    endpoint cannot see."""
    info = state.get("rules_overlay") if isinstance(state, dict) else None
    if not isinstance(info, dict) or not isinstance(info.get("off"), list) or not isinstance(
            info.get("refused") or [], list) or not isinstance(info.get("hole") or "", str):
        return None, []   # C-2: a report not of the shape read is no report, and ends nothing
    off, lines = [], []

    def add(rule, why):
        rule = cut(rule, 64) if isinstance(rule, str) and rule.strip() else None
        if rule is not None and len(off) < SAID_OFF_MOST:
            off.append({"rule": rule, "why": cut(why, SAID_WHY_MOST)})
    for entry in info["off"]:
        if not isinstance(entry, dict):
            continue
        by = str(entry.get("by") or "")
        if entry.get("refused"):
            why = "refused at its load by its engine: %s" % entry["refused"]
        elif by.startswith("the overlay"):
            why = ("off by the policy %s" % word) if word != NONE else (
                "off by an overlay in its engine's home that is no policy's")
        else:
            why = by or "off"
        add(entry.get("rule_id"), why)
    for said in info.get("refused") or []:
        rule, _colon, why = str(said).partition(": ")
        add(rule, "its entry %s refused by its engine: %s" % (
            "in the policy %s" % word if word != NONE else "in an overlay that is no policy's", why))
    if info.get("hole"):
        lines.append(cut("the engine's watch applies no overlay: %s" % info["hole"], agent.NAME))
    return off, lines


# --- what the endpoint says of its protected places (ADR-0014 E-4) --------------------------------------------------

PLACE_STATES = ("watched", "not protected")   # the engine's own two words (raqib.protected WATCHED, NOT_PROTECTED)
SAID_PLACES_MOST = PLACES_MOST   # the places a beat says, at most: the engine's own bound for one machine
NOT_SAID_PLACE = "the engine's watch says nothing of it%s"


def places_said(state, mine, unread=None):
    """E-4: what a beat says of each protected place of the policy held, of this endpoint's system, by its label -
    from the engine's own state (host.protected.places, as the watch that runs wrote it; its places file not used,
    host.protected.file), never from what was handed to it: {label, state: watched, why: None} or {label, state: not
    protected, why: the watch's own reason, cut to SAID_WHY_MOST bytes and marked}; a place the watch does not say is
    NOT protected, said so (rule 4). unread: why the state is not the running watch's (none runs, not yet its own),
    for every place. Returns (the list, at most SAID_PLACES_MOST; the count of those past it)."""
    told, reason = {}, unread
    if reason is None:
        host = state.get("host") if isinstance(state, dict) else None
        part = host.get("protected") if isinstance(host, dict) else None
        if not isinstance(part, dict) or not isinstance(part.get("places") or [], list):
            reason = "the engine's watch says nothing of the protected places"
        else:
            if isinstance(part.get("file"), str) and part["file"]:
                reason = "its places file is not used: %s" % part["file"]
            for entry in part.get("places") or []:
                if isinstance(entry, dict) and isinstance(entry.get("label"), str) and entry.get(
                        "state") in PLACE_STATES:
                    told[entry["label"]] = entry
    out = []
    for place in mine[:SAID_PLACES_MOST]:
        entry = told.get(place["label"]) if reason is None else None
        if entry is not None and entry["state"] == "watched":
            out.append({"label": place["label"], "state": "watched", "why": None})
        elif entry is not None:
            out.append({"label": place["label"], "state": "not protected",
                        "why": cut(entry.get("why") or "no reason given", SAID_WHY_MOST)})
        else:
            out.append({"label": place["label"], "state": "not protected", "why": cut(NOT_SAID_PLACE % (
                ": %s" % reason if reason else " (yet)"), SAID_WHY_MOST)})
    return out, max(0, len(mine) - SAID_PLACES_MOST)

