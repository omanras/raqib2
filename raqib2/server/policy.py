"""ADR-0012: the policy on the server - its document's form and its word (decisions 2, 3), its judging by the engine
before it is kept (decision 4), and what a change is, in words (decision 5).

Decision 2: one document of a fixed form with a format's number - the engine's overlay entries (per rule: on or off;
a declared threshold's value), the rules added, each as the engine's form's answers as the engine checked them
(never as a file), and the agent's settings (the beat, in seconds, inside the agent's own bounds). A key the form
does not know, at any level, refuses the whole document. Nothing in it is run, loaded as code, or used as a path to
run; nothing says where an endpoint sends, what it trusts, or gives it any power to act (T-8, D-1).

Decision 3: its bytes are its JSON in one fixed order (sorted keys, no space, ASCII); its word is its number in its
group and the first twelve hexadecimal digits of their SHA-256 (store.policy_word).

Decision 4: nothing the engine can judge is judged here. judge() gives the document to the engine whole, in a folder
of the server's own made for that act (0700), removed after it: each added rule's answers to the engine's form (its
checks and the rule's files it makes, raqib.ruleform.build), those files written in that folder's rules.d each
through the engine's own path check (overlay.fixture_file), and the rule given to the engine's loader and fixture
runner (overlay.validate_rule) - as `raqib rules --add` judges one; then the overlay entries to the engine's overlay
against its catalog and those rules, loaded as a watch loads them (raqib.overlay.build, which measures a changed
threshold). What the engine refuses is said in the engine's words - the folder's path said as
words of its own - and nothing is kept. A place beginning with ~ is refused before the engine is asked: an
endpoint's engine has a home of its own that is no person's. At most ADDED_MOST rules are added; the count of a
rule's names or places is the engine's to bound, on what was typed, and the stored answers hold them as typed (A-5).

ADR-0014 E-1 (P4.3): the document may hold `places` - each a label, the system it is of (linux or windows), its whole
path of that system and whether the names inside it may leave the machine (names_leave; not said: they may not) - at
most the engine's own bound of each system; each system's places are judged by the engine's own judging of a place's
form (raqib.protected.judge_places, a pure function: Windows' paths by Windows' rules on any system), in form() and so
in the judging's child too; a document that names no place holds no such key, so that its bytes and its word are as
they were. A change of a place is a new policy, as any change: the word covers the places.

Amendment A-1: Judge runs judge() in a child process of the server's own Python (isolated, no shell), given the
document on its standard input and answering one JSON line; one at a time - a change that finds one running is
refused at once, in words of nobody's - and inside a bound: at the bound the child is ended and the act's folder,
made and removed by the server, removed. A judging ended at its bound is the caller's to say (a finding of the
tenant's, a line of the server's log); a folder that could not be removed is told to the server's log.

ADR-0014 E-5 (P4.4): a page's act on a place makes the group's next document by place_put (added, or changed in its
own place) and place_taken; holes() knows places - one taken away, and one whose names are let leave where they were
kept - so that such a change asks a reason and its finding leaves with an alarm, as a rule turned off does.

ADR-0015 decision 2 (P4.5): the document may hold `notices` - what a person is shown: {level (all, high or none),
places_always} - only where the setting is not the default (all, and always), judged by raqib2/notice.py's form_of;
notices_set() makes the next document from the page's choice. holes() knows it: a lower level, or a reach of a
protected place no longer always shown, is a hole - it asks a reason, is a line of the record with who chose it, and
its finding leaves with an alarm.
"""

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading

from raqib import overlay, protected, ruleform
from raqib.rules import engine

from raqib2 import agent, notice
from raqib2 import policy as placing   # ADR-0014 G-4: one bound of a system's places, the endpoint's own words of it
from raqib2.server import store, words

FORMAT = 1                     # decision 2: the format's number
KEYS = ("added", "agent", "format", "overlay")
PLACES = "places"              # ADR-0014 E-1: a key of the document where it names a place; none: not there at all
NOTICES = notice.NOTICES       # ADR-0015 decision 2: what a person is shown, in the document only where not the default
PLACE_KEYS = ("label", "names_leave", "path", "system")   # a place: its label, its system, its whole path, its names
SYSTEMS = ("linux", "windows")   # the systems a place is of, and the engine's word for each (judge_places)
ENGINE_SYSTEM = {"linux": None, "windows": protected.WINDOWS}
PLACES_MOST = protected.PLACES_MAX   # E-1: a system's places, at most: the engine's own bound for one machine
PLACE_TEXT_MOST = 16384        # the bytes of a label or a path judged of its shape here; the engine judges each finer
ENTRY_KEYS = ("status", "thresholds")              # the engine's overlay entry, but its time (since)
STATUSES = ("on", "off")                           # the engine's own two words (overlay.WORDS)
ADDED_KEYS = ("fires", "id", "quiet", "severity", "title", "values", "when")   # the engine's form's answers
AGENT_KEYS = ("beat",)
ADDED_MOST = 64                # decision 4: the rules a policy adds, at most
ENTRIES_MOST = 256             # the overlay's entries (the catalog's rules and the added ones)
THRESHOLDS_MOST = 16           # the thresholds of one entry
TEXT_MOST = 1024               # the bytes of one answer; the engine's form bounds each further, in its own words
VALUES_TEXT_MOST = 16 * 1024   # the bytes of the names or places as typed on the page, before they are split
NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,63}\Z")   # a rule's id or a threshold's name, as the overlay writes it
JUDGE_SECONDS = 60             # decision 4: a judging's bound
WHERE = ("", "posix")          # the home a ~ place would stand for: none (~ is refused before the engine is asked)
HOME = "~"


class Refused(Exception):
    """A document or a change refused: lines, each in words of the console's or the engine's own."""

    def __init__(self, lines):
        self.lines = list(lines)
        super().__init__("; ".join(self.lines))


def empty():
    """The document of a group that has no policy (`none`): the engine's catalog as it comes."""
    return {"added": [], "agent": {}, "format": FORMAT, "overlay": {}}


def canonical(doc):
    """Decision 3: a document's bytes, in the one fixed order, as ASCII text."""
    return json.dumps(doc, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def _text(value, what, most=TEXT_MOST, empty_ok=False):
    if not isinstance(value, str) or len(value.encode("utf-8", "surrogatepass")) > most or (not value and not empty_ok):
        raise Refused([words.policy_form_wrong(what)])
    return value


def _count(value, least, most, what):
    if isinstance(value, bool) or not isinstance(value, int) or not least <= value <= most:
        raise Refused([words.policy_form_wrong(what)])
    return value


def _keys(given, known, what, all_=False):
    """A key the form does not know refuses the whole document; all_: every one of them is given."""
    if not isinstance(given, dict):
        raise Refused([words.policy_form_wrong(what)])
    unknown = sorted(str(k) for k in given if k not in known)
    if unknown:
        raise Refused([words.policy_key_unknown(what, unknown)])
    if all_ and set(given) != set(known):
        raise Refused([words.policy_key_missing(what, sorted(set(known) - set(given)))])
    return given


def places_form(given):
    """ADR-0014 E-1: a document's protected places - a list of at most PLACES_MOST of each system, each {label, system
    (linux or windows), path, names_leave (true or false; not said: false - the names inside may not leave the
    machine)}, no key it does not know - each system's places judged by the engine's own judging of a place's form
    (raqib.protected.judge_places: a label's form, a whole path of that system by that system's rules on any system,
    no label and no path twice, at most its bound), no judging of the console's own beside it; made anew, each with
    its names_leave said. Refused where any is not."""
    if not isinstance(given, list) or len(given) > PLACES_MOST * len(SYSTEMS):
        raise Refused([words.policy_places_most(PLACES_MOST)])
    out = []
    for n, place in enumerate(given, 1):
        what = words.policy_place(n)
        _keys(place, PLACE_KEYS, what)
        if not {"label", "path", "system"} <= set(place):
            raise Refused([words.policy_key_missing(what, sorted({"label", "path", "system"} - set(place)))])
        if place["system"] not in SYSTEMS:
            raise Refused([words.policy_form_wrong(words.policy_place_system(n, SYSTEMS))])
        leave = place.get("names_leave", False)
        if not isinstance(leave, bool):
            raise Refused([words.policy_form_wrong(words.policy_place_names(n))])
        for key in ("label", "path"):   # of its kind and bounded; its form is the engine's to judge
            _text(place[key], what, most=PLACE_TEXT_MOST, empty_ok=True)
        out.append({"label": place["label"], "names_leave": leave, "path": place["path"], "system": place["system"]})
    for system in SYSTEMS:
        mine = [{"label": p["label"], "path": p["path"], protected.NAMES_LEAVE: p["names_leave"]} for p in out
                if p["system"] == system]
        if not mine:
            continue
        _got, why = protected.judge_places({"v": protected.PLACES_VERSION, "places": mine}, ENGINE_SYSTEM[system])
        if why is None:   # G-4: the whole of them, by what the watch's file and its helper take
            why = placing.places_bounded([p for p in out if p["system"] == system], protected)
        if why is not None:
            raise Refused([words.policy_places_refused(system, why)])
    return out


def form(doc):
    """Decision 2: the document judged of its form alone - every key known, of its kind and bounded - and made
    anew (a copy): Refused where it is not. What it holds is the engine's to judge (judge()). ADR-0014 E-1: its
    protected places, where it names any (places_form, by the engine's judging of a place); a document that names
    none holds no such key, so that the bytes and the word of every document made before are as they were."""
    _keys(doc, KEYS + (PLACES, NOTICES), words.POLICY_THE_DOCUMENT)
    if not set(KEYS) <= set(doc):
        raise Refused([words.policy_key_missing(words.POLICY_THE_DOCUMENT, sorted(set(KEYS) - set(doc)))])
    if _count(doc["format"], FORMAT, FORMAT, words.POLICY_FORMAT) != FORMAT:
        raise Refused([words.policy_form_wrong(words.POLICY_FORMAT)])
    entries = doc["overlay"]
    if not isinstance(entries, dict) or len(entries) > ENTRIES_MOST:
        raise Refused([words.policy_form_wrong(words.POLICY_OVERLAY)])
    overlay_ = {}
    for rule, entry in entries.items():
        if not isinstance(rule, str) or not NAME.match(rule):
            raise Refused([words.policy_form_wrong(words.policy_entry(rule))])
        _keys(entry, ENTRY_KEYS, words.policy_entry(rule))
        if not entry:
            raise Refused([words.policy_form_wrong(words.policy_entry(rule))])
        kept = {}
        if "status" in entry:
            if entry["status"] not in STATUSES:
                raise Refused([words.policy_form_wrong(words.policy_entry(rule))])
            kept["status"] = entry["status"]
        if "thresholds" in entry:
            given = entry["thresholds"]
            if not isinstance(given, dict) or not given or len(given) > THRESHOLDS_MOST:
                raise Refused([words.policy_form_wrong(words.policy_entry(rule))])
            for name, value in given.items():
                if not isinstance(name, str) or not NAME.match(name):
                    raise Refused([words.policy_form_wrong(words.policy_entry(rule))])
                _count(value, 1, store.BIGGEST, words.policy_entry(rule))
            kept["thresholds"] = dict(given)
        overlay_[rule] = kept
    if not isinstance(doc["added"], list) or len(doc["added"]) > ADDED_MOST:
        raise Refused([words.policy_added_most(ADDED_MOST)])
    added = []
    for n, answers in enumerate(doc["added"], 1):
        what = words.policy_added(n)
        _keys(answers, ADDED_KEYS, what, all_=True)
        kept = {key: _text(answers[key], what, empty_ok=key == "title") for key in ADDED_KEYS if key != "values"}
        values = answers["values"]
        if not isinstance(values, list):   # A-5: their count is the engine's to bound, as typed
            raise Refused([words.policy_form_wrong(what)])
        kept["values"] = [_text(v, what) for v in values]
        added.append(kept)
    agent_ = dict(_keys(doc["agent"], AGENT_KEYS, words.POLICY_AGENT))
    if "beat" in agent_:
        _count(agent_["beat"], agent.BEAT_LEAST, agent.BEAT_MOST, words.POLICY_AGENT)
    out = {"added": added, "agent": agent_, "format": FORMAT, "overlay": overlay_}
    places = places_form(doc.get(PLACES, []))
    if places:
        out[PLACES] = places
    if NOTICES in doc:   # ADR-0015 decision 2: what a person is shown - the key held only where not the default
        try:
            setting = notice.form_of(doc[NOTICES])
        except ValueError:
            raise Refused([words.policy_form_wrong(words.NOTICES_WHAT)]) from None
        if setting != notice.DEFAULT:
            out[NOTICES] = setting
    return out


def setting_of(doc):
    """ADR-0015 decision 2: what the document says a person is shown (the default where it says nothing)."""
    return notice.setting_of(doc)


def notices_set(doc, level, places_always):
    """ADR-0015 decision 2: the document with what a person is shown set - the key held only where it is not the
    default, so that a document set back to the default is byte for byte one that never named it."""
    setting = notice.form_of({"level": level, "places_always": places_always})
    out = {k: v for k, v in doc.items() if k != NOTICES}
    if setting != notice.DEFAULT:
        out[NOTICES] = setting
    return out


def read(text):
    """A document from its bytes as the store keeps them, judged of its form."""
    try:
        doc = json.loads(text)
    except (ValueError, RecursionError, TypeError):
        raise Refused([words.policy_form_wrong(words.POLICY_THE_DOCUMENT)]) from None
    return form(doc)


def _said(text, home):
    """The engine's words with the folder of this act said as words of its own: no path of the server's shown."""
    text = str(text)
    for path in {home, os.path.realpath(home)}:
        text = text.replace(path, words.POLICY_FOLDER)
    return text


def homes(doc):
    """Decision 4: the added rules of places with a place or an example that begins with ~ - [(n, id)]."""
    found = []
    for n, answers in enumerate(doc["added"], 1):
        if answers["when"] != "path":
            continue
        typed = ruleform.split_values(answers["values"]) + [answers["fires"], answers["quiet"]]
        if any(t.strip().startswith(HOME) for t in typed):
            found.append((n, answers["id"]))
    return found


def judge(doc, home):
    """Decision 4: the document judged whole by the engine, in home - the folder of the server's own made for this
    act (0700) by the parent, which removes it after (Judge). Returns (the document as the engine checked it - each
    added rule's answers as the engine's form checked them, its names or places as they were typed (A-5) - and what
    the engine said: {applied: its lines of what it applied, off: the rules it reported off}); Refused with the
    engine's words, and nothing kept, where it refuses anything."""
    doc = form(doc)
    home_refused = [words.policy_home_refused(n, rid) for n, rid in homes(doc)]
    if home_refused:
        raise Refused(home_refused)
    try:
        os.mkdir(overlay.raqib_dir(home), 0o700)
        rules_d = overlay.user_dir(home)
        os.mkdir(rules_d, 0o700)
        taken = {r.id for r in engine.load_catalog(overlay.CATALOG)}
        refusals, kept = [], []
        for n, answers in enumerate(doc["added"], 1):
            try:
                built = ruleform.build(dict(answers, values=list(answers["values"])), taken, WHERE)
                place = overlay.fixture_file(rules_d, built.rid)
                os.mkdir(place, 0o700)
                for rel, text in list(built.files.items()) + [(built.rid + ".yaml", built.yaml)]:
                    with open(overlay.fixture_file(place, rel), "w", encoding="ascii", newline="\n") as handle:
                        handle.write(text)
                overlay.validate_rule(os.path.join(place, built.rid + ".yaml"), place, taken, user=True)
            except ruleform.Refused as exc:
                refusals += [words.policy_rule_refused(n, answers["id"], ruleform.FIELD_WORDS.get(field, field),
                                                       _said(why, home)) for field, why in exc.refusals]
                continue
            except overlay.OverlayError as exc:
                refusals.append(words.policy_rule_refused(n, answers["id"], ruleform.FIELD_WORDS["rule"],
                                                          _said(exc, home)))
                continue
            taken.add(built.rid)
            checked = built.answers
            kept.append({"fires": checked["fires"], "id": checked["id"], "quiet": checked["quiet"],
                         "severity": checked["severity"], "title": checked["title"],
                         "values": list(answers["values"]), "when": checked["when"]})   # A-5: as typed
        if refusals:
            raise Refused(refusals)
        try:
            overlay.write({"rules": doc["overlay"]}, home)
        except (overlay.OverlayError, AssertionError) as exc:
            raise Refused([words.policy_engine_refused(_said(exc, home))]) from None
        rules = overlay.build(engine.load_catalog(overlay.CATALOG), overlay=overlay.overlay_path(home),
                              user_rules=overlay.user_dir(home))
        info = overlay.describe(rules)
        said = ([info["hole"]] if info.get("hole") else []) + list(info.get("refused") or []) + list(
            info.get("user_refused") or [])
        if said:
            raise Refused([words.policy_engine_refused(_said(x, home)) for x in said])
        return form(dict(doc, added=kept)), {"applied": [_said(a, home) for a in info.get("applied") or []],
                                             "off": sorted(o["rule_id"] for o in info.get("off") or [])}
    except (engine.RuleError, overlay.OverlayError, OSError) as exc:
        raise Refused([words.policy_engine_refused(_said(exc, home))]) from None


# --- A-1: the judging in a child process of the server's own Python ---------------------------------------------

ANSWER_MOST = 8 * 1024 * 1024   # the bytes of the child's one answer, and of what it is given, read at most
KILL_SECONDS = 5               # A-1: the wait for a child ended at the bound, bounded
# The child: the server's own interpreter, isolated (-I), given the folders this code and the engine's are imported
# from (sys.path made of them, and nothing of the environment's), on a module of raqib2.server.
BOOT = ("import sys; sys.path[:0] = [p for p in sys.argv[1:] if p not in sys.path]; "
        "from raqib2.server import policy; policy.child()")


class Busy(Refused):
    """A-1: another judging runs now - said in words of nobody's (rule 11)."""


class Ended(Refused):
    """A-1: the judging passed its bound and was ended by the server. removed (ADR-0012 C-13): whether its folder
    was then removed - the finding says so only where it was."""
    removed = False


def code_folders():
    """The folders this code and the engine's are imported from, as the child is given them."""
    import raqib
    import raqib2
    return list(dict.fromkeys(os.path.dirname(os.path.dirname(os.path.abspath(m.__file__))) for m in (raqib2, raqib)))


def child_command(folders):
    """A-1: the child's command - the server's own interpreter, isolated, no shell; ADR-0015 decision 8 (P4.5): it
    writes no bytecode beside the code it judges (-B)."""
    return [sys.executable, "-I", "-B", "-c", BOOT] + list(folders)   # ADR-0015 decision 8: no bytecode written


def child_environment(home):
    """The child's environment: its home and its temporary place the act's folder (removed with it), the system's
    PATH and, on Windows, its root - nothing else of the server's (the database's address is not given)."""
    env = {"PATH": os.environ.get("PATH", os.defpath), "LANG": "C.UTF-8", "HOME": home, "USERPROFILE": home,
           "TMPDIR": home, "TEMP": home, "TMP": home}
    for name in ("SystemRoot", "SYSTEMROOT", "windir"):
        if os.environ.get(name):
            env[name] = os.environ[name]
    return env


def child(stdin=None, stdout=None):
    """A-1, the child's own: one document and the act's folder on its standard input ({document, home}); one answer
    on its standard output, a JSON line: {answer: judged, document, applied, off}, {answer: refused, lines}, or
    {answer: fault, kind}."""
    stdin = stdin if stdin is not None else sys.stdin.buffer
    stdout = stdout if stdout is not None else sys.stdout
    try:
        given = json.loads(stdin.read(ANSWER_MOST).decode("ascii"))
        judged, said = judge(given["document"], given["home"])
        answer = {"answer": "judged", "document": judged, "applied": said["applied"], "off": said["off"]}
    except Refused as exc:
        answer = {"answer": "refused", "lines": exc.lines}
    except Exception as exc:   # the engine's fault: said by its kind alone
        answer = {"answer": "fault", "kind": type(exc).__name__}
    stdout.write(json.dumps(answer, ensure_ascii=True) + "\n")
    stdout.flush()


PREFIX = "raqib2-policy-"   # the act's folder's name begins so (removal.JUDGING_PREFIX; M-10: the console's start)


def removed_folder(home):
    """Decision 4, A-5: the act's folder removed by the server; the words of what could not be removed, or None."""
    failed = []
    if sys.version_info >= (3, 12):
        shutil.rmtree(home, onexc=lambda fn, path, exc: failed.append(type(exc).__name__))
    else:
        shutil.rmtree(home, onerror=lambda fn, path, exc: failed.append(exc[0].__name__))
    return (", ".join(sorted(set(failed))) or "not removed") if failed or os.path.exists(home) else None


class Judge:
    """Decision 4, A-1: the engine's judging of a document in a child process of the server's own Python, given the
    document on its standard input and answering in a fixed form; one at a time - a change that finds one running is
    refused at once (Busy) - inside a bound: at the bound the child is ended (killed, then waited for, bounded) and
    Ended raised. The act's folder is made here (0700) and removed here after, whatever ended it; one that could not
    be removed is told to left(path, words), the server's log; a child not seen ended after it was ended is told to
    unended(seconds), the server's log too (C-13). command(folders): the child's command (the tests'). C-13: the
    child's output is read inside a bound (ANSWER_MOST kept, the rest read and dropped), and an answer that lacks
    what it must hold is a fault, never an error of the page."""

    def __init__(self, seconds=JUDGE_SECONDS, base=None, command=None, left=None, unended=None):
        self.seconds, self.base = seconds, base
        self.command = command or child_command
        self.left = left or (lambda path, said: None)
        self.unended = unended or (lambda seconds: None)
        self.lock = threading.Lock()

    def __call__(self, doc, base=None):
        """K-8 q-2: base, the folder the act's folder is made in where none was given at the making (the console's: the
        customer's own store's folder, or the installation's own private folder - never the system's temporary one)."""
        doc = form(doc)
        home_refused = [words.policy_home_refused(n, rid) for n, rid in homes(doc)]
        if home_refused:
            raise Refused(home_refused)
        if not self.lock.acquire(blocking=False):
            raise Busy([words.POLICY_BUSY])
        try:
            home = tempfile.mkdtemp(prefix=PREFIX, dir=self.base if self.base is not None else base)
            ended = None
            try:
                os.chmod(home, 0o700)
                return self.run(doc, home)
            except Ended as exc:
                ended = exc
                raise
            finally:
                said = removed_folder(home)
                if said:
                    self.left(home, said)
                if ended is not None:   # C-13: the finding says its folder removed only where it was
                    ended.removed = said is None
        finally:
            self.lock.release()

    def run(self, doc, home):
        given = json.dumps({"document": doc, "home": home}, ensure_ascii=True).encode("ascii")
        try:
            process = subprocess.Popen(self.command(code_folders()), stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                       stderr=subprocess.DEVNULL, cwd=home, env=child_environment(home))
        except OSError as exc:   # the child could not be started: said by its kind, nothing kept
            raise Refused([words.policy_fault(type(exc).__name__)]) from None
        kept = []

        def write():
            try:
                process.stdin.write(given)
            except (OSError, ValueError):
                pass
            finally:
                try:
                    process.stdin.close()
                except (OSError, ValueError):
                    pass

        def read():   # C-13: ANSWER_MOST bytes kept at most; the rest read and dropped, never held
            size = 0
            try:
                while True:
                    part = process.stdout.read(65536)
                    if not part:
                        break
                    if size <= ANSWER_MOST:
                        kept.append(part[:ANSWER_MOST + 1 - size])
                        size += len(kept[-1])
            except (OSError, ValueError):
                pass
        threads = [threading.Thread(target=write, daemon=True), threading.Thread(target=read, daemon=True)]
        for thread in threads:
            thread.start()
        try:
            process.wait(timeout=self.seconds)
        except subprocess.TimeoutExpired:
            process.kill()
            try:
                process.wait(timeout=KILL_SECONDS)
            except subprocess.TimeoutExpired:
                self.unended(self.seconds)   # C-13: not seen ended after it was ended, said in the log
            raise Ended([words.policy_bound(self.seconds)]) from None
        for thread in threads:
            thread.join(KILL_SECONDS)
        out = b"".join(kept)
        try:
            answer = json.loads(out[:ANSWER_MOST].decode("ascii").strip().splitlines()[-1])
        except (ValueError, IndexError, UnicodeDecodeError, RecursionError):
            raise Refused([words.policy_no_answer(process.returncode)]) from None
        if not isinstance(answer, dict):
            raise Refused([words.policy_no_answer(process.returncode)])
        if answer.get("answer") == "judged":
            try:   # C-13: an answer that lacks what it must hold is a fault, not an error of the page
                return form(answer["document"]), {"applied": [str(a) for a in answer.get("applied") or []],
                                                  "off": [str(o) for o in answer.get("off") or []]}
            except (KeyError, TypeError, AttributeError):
                raise Refused([words.POLICY_ANSWER_LACKING]) from None
        if answer.get("answer") == "refused" and isinstance(answer.get("lines"), list):
            raise Refused([str(line) for line in answer["lines"]])
        raise Refused([words.policy_fault(str(answer.get("kind", "not known"))[:64])])


# --- the acts of the page: each makes the group's next document from the one in force --------------------------

def _entries(doc):
    return {rule: dict(entry, **({"thresholds": dict(entry["thresholds"])} if "thresholds" in entry else {}))
            for rule, entry in doc["overlay"].items()}


def switched(doc, rule, status):
    """A rule turned off, or on as its YAML says (its status taken out of its entry)."""
    entries = _entries(doc)
    entry = entries.pop(rule, {})
    entry.pop("status", None)
    if status == "off":
        entry["status"] = "off"
    if entry:
        entries[rule] = entry
    return dict(doc, overlay=entries)


def threshold(doc, rule, name, value):
    """A declared threshold set (value), or as its YAML says (None)."""
    entries = _entries(doc)
    entry = entries.pop(rule, {})
    given = dict(entry.pop("thresholds", {}))
    given.pop(name, None)
    if value is not None:
        given[name] = value
    if given:
        entry["thresholds"] = given
    if entry:
        entries[rule] = entry
    return dict(doc, overlay=entries)


def added(doc, answers):
    """A rule added by the form's answers, after the others."""
    return dict(doc, added=list(doc["added"]) + [dict(answers)])


def removed(doc, rule):
    """An added rule taken away, and its entry in the overlay with it."""
    entries = _entries(doc)
    entries.pop(rule, None)
    return dict(doc, added=[a for a in doc["added"] if a["id"] != rule], overlay=entries)


def beat(doc, seconds):
    """The agent's beat set (seconds), or the agent's own (None)."""
    return dict(doc, agent={} if seconds is None else {"beat": seconds})


def places_of(doc):
    """ADR-0014 E-1: the document's places, each by its system and its label: {(system, label): place}."""
    return {(p["system"], p["label"]): p for p in doc.get(PLACES) or ()}


def place_put(doc, place):
    """ADR-0014 E-5 (P4.4): a place added after the others, or - one of its system and label named already - changed
    in its own place: {label, system, path, names_leave}."""
    key = (place["system"], place["label"])
    places = [dict(p) for p in doc.get(PLACES) or ()]
    at = next((i for i, p in enumerate(places) if (p["system"], p["label"]) == key), None)
    if at is None:
        places.append(dict(place))
    else:
        places[at] = dict(place)
    return dict(doc, **{PLACES: places})


def place_taken(doc, system, label):
    """ADR-0014 E-5 (P4.4): a place taken away; a document left with none holds no such key (its bytes as before)."""
    places = [dict(p) for p in doc.get(PLACES) or () if (p["system"], p["label"]) != (system, label)]
    out = {k: v for k, v in doc.items() if k != PLACES}
    if places:
        out[PLACES] = places
    return out


def off_rules(doc):
    return {rule for rule, entry in doc["overlay"].items() if entry.get("status") == "off"}


def holes(before, after):
    """Decision 5: what a change makes a hole of - the rules it turns off and the added rules it takes away; ADR-0014
    E-5 (P4.4): and each protected place it takes away, each whose whole path it changes (P4.4b, I-3: the old path's
    watch ends as at a taking away), and each whose names it lets leave the machine where they were kept
    (words.place_hole_*); a reason in words is required where it holds any, and its finding leaves with an alarm."""
    gone = {a["id"] for a in before["added"]} - {a["id"] for a in after["added"]}
    out = sorted(off_rules(after) - off_rules(before)) + sorted(gone)
    was, now = places_of(before), places_of(after)
    for key in [k for k in was]:   # in the order the document named them before
        if key not in now:
            out.append(words.place_hole_gone(key[1], key[0]))
            continue
        if was[key]["path"] != now[key]["path"]:   # P4.4b (I-3): the old path's watch ends as at a taking away
            out.append(words.place_hole_path(key[1], key[0], was[key]["path"]))
        if not was[key]["names_leave"] and now[key]["names_leave"]:
            out.append(words.place_hole_names(key[1], key[0]))
    shown_before, shown_after = setting_of(before), setting_of(after)   # ADR-0015 decision 2: showing a person less
    for what in notice.less(shown_before, shown_after):
        out.append(words.notices_hole(what, shown_before, shown_after))
    return out


def offs(before_offs, before, after, reason):
    """Decision 6: the reason each rule the new document turns off was turned off with - the one it was given
    where it was off before, else the reason given now."""
    was = off_rules(before)
    return {rule: (before_offs.get(rule) or reason or "") if rule in was else (reason or "")
            for rule in sorted(off_rules(after))}


def changes(before, after):
    """Decision 5: what a change did, in words, for the record and the output."""
    said = []
    b, a = before["overlay"], after["overlay"]
    for rule in sorted(set(b) | set(a)):
        e0, e1 = b.get(rule, {}), a.get(rule, {})
        if e0.get("status") != e1.get("status"):
            said.append(words.policy_switched(rule, e1.get("status")))
        t0, t1 = e0.get("thresholds", {}), e1.get("thresholds", {})
        for name in sorted(set(t0) | set(t1)):
            if t0.get(name) != t1.get(name):
                said.append(words.policy_threshold(rule, name, t1.get(name)))
    old = {x["id"]: x for x in before["added"]}
    new = {x["id"]: x for x in after["added"]}
    for rid in [x["id"] for x in after["added"]]:
        if rid not in old:
            said.append(words.policy_rule_added(rid, new[rid]["when"], new[rid]["values"]))
        elif old[rid] != new[rid]:
            said.append(words.policy_rule_changed(rid))
    for rid in [x["id"] for x in before["added"]]:
        if rid not in new:
            said.append(words.policy_rule_removed(rid))
    if before["agent"].get("beat") != after["agent"].get("beat"):
        said.append(words.policy_beat(after["agent"].get("beat")))
    was = {(p["system"], p["label"]): p for p in before.get(PLACES) or ()}   # ADR-0014 E-1: its places
    now = {(p["system"], p["label"]): p for p in after.get(PLACES) or ()}
    for key in [(p["system"], p["label"]) for p in after.get(PLACES) or ()]:
        if key not in was:
            said.append(words.policy_place_added(key[1], key[0], now[key]["path"], now[key]["names_leave"]))
        elif was[key] != now[key]:
            said.append(words.policy_place_changed(key[1], key[0], now[key]["path"], now[key]["names_leave"]))
    for key in [(p["system"], p["label"]) for p in before.get(PLACES) or ()]:
        if key not in now:
            said.append(words.policy_place_removed(key[1], key[0]))
    if setting_of(before) != setting_of(after):   # ADR-0015 decision 2
        said.append(words.notices_changed(setting_of(after)))
    return said


def split(text):
    """A list as typed on the page, read as the engine's form reads it (split_values: commas and new lines)."""
    return ruleform.split_values(text)


def choices():
    """The engine's form's choices, as the page offers them - the engine's own lists and words."""
    return {"forms": [(f, ruleform.FORM_WORDS[f]) for f in ruleform.FORMS], "severities": list(ruleform.SEVERITIES),
            "hints": dict(ruleform.VALUE_HINTS)}


# --- the engine's catalog, as the page lists it ----------------------------------------------------------------

_CATALOG = {}
_CATALOG_LOCK = threading.Lock()


def catalog():
    """The engine's catalog as it comes, read once: [{id, severity, kind, status (on, or off by its YAML),
    thresholds: [{name, value, low, high, lo, hi}], fixed: [{name, value, why}]}] - the engine's own listing."""
    with _CATALOG_LOCK:
        if "rows" not in _CATALOG:
            rows = overlay.listing(engine.load_catalog(overlay.CATALOG))
            _CATALOG["rows"] = [{"id": r["id"], "severity": r["severity"], "kind": r["kind"], "status": r["status"],
                                 "thresholds": [{k: t[k] for k in ("name", "value", "low", "high", "lo", "hi")}
                                                for t in r["thresholds"]],
                                 "fixed": [{k: t[k] for k in ("name", "value", "why")} for t in r["fixed"]]}
                                for r in rows]
        return _CATALOG["rows"]
