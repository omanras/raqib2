"""`raqib2 verify ARCHIVE [--file ENDPOINT FILE]... [--digest SHA256]` (ADR-0017 decision 11, Amendment A-2, A-3,
A-5): a case's archive checked offline, by the standard library alone, outside the server's code - nothing here
imports the server, the engine or a library.

What it checks, as decision 10 says a reader can: the names against the manifest - none missing, none extra, none
twice, none that leaves the archive's own folder, each stored and not encrypted, each size bounded, the entries
counted from the archive's end record before any is parsed; each file's SHA-256; each kept line's digest against
its bytes; the server's own findings, each line against its row and its digest, and their chain over the case's range
link by link; the record's lines, each against its row and its digest, and their links where they are neighbours; and,
with an endpoint's own files given by hand (one or more for an endpoint), each of its runs said proved by the file
whose lines make its chain value, and each kept line found among the lines a file's runs counted - what no file
given proves is said apart, as not proved, never as disagreeing (A-3: runs of one endpoint may have read different
files, and a line is not yet tied to its run). It says the manifest's SHA-256, to be compared with the one received
by another road, or compares it with --digest.

It does not check (and says so): a finding's alarm and moment, which its chained line does not hold; the store's own
check written in export.json, which is the server's word of itself; anything not said above.

It ends with one of four codes (A-2): AGREES (0: every check made agrees, the manifest's digest the one given),
DOES_NOT (1), UNREADABLE (2: not an archive of this form - not a zip, past a bound, an entry not stored or encrypted, a
name not inside its folder or twice, a file of the form missing or not of its form; in words, never a traceback), and
AGREES_ALONE (3: every check made agrees, and no digest was given - the archive agrees with itself, which proves
nothing of who made it). Its last line names each check that was not made. Each read is bounded; an endpoint's file is
read a line at a time, no line past LINE_MOST, no further than its runs counted.

The derivations below are the engine's and the store's own, written again here (a test holds them equal): a line's
digest (raqib.event.digest of raqib.event.bare), a run's chain value (store.chain_value), the one line of a JSON
object (raqib.event.line) and its chain's link (raqib.event.chained).
"""

import argparse
import hashlib
import json
import os
import re
import struct
import sys
import zipfile

AGREES, DOES_NOT, UNREADABLE, AGREES_ALONE = 0, 1, 2, 3
WORDS = {AGREES: "AGREES", DOES_NOT: "DOES NOT AGREE", UNREADABLE: "CANNOT BE READ",
         AGREES_ALONE: "AGREES WITH ITSELF (no digest given)"}
ARCHIVE_MOST = 64 * 1024 * 1024   # the console's bound of an archive (raqib2.server.case.ARCHIVE_MOST)
ENTRIES_MOST = 50000              # the console's bound of an archive's files (raqib2.server.case.ENTRIES_MOST):
#                                   its lines' files and the files beside them, and its collections' (ADR-0021)
LINE_MOST = 16 * 1024 * 1024      # an endpoint's file's line, read at most
FILES_MOST = 64                   # the endpoint's files given at most
FIRST = "first"                   # the engine's prev of a run's first line, and a chain value before its first line
MANIFEST = "MANIFEST.sha256"
FORM = ("ABOUT.txt", "case.json", "export.json", "lines.jsonl", "findings.jsonl", "runs.jsonl", "record.jsonl",
        MANIFEST)                 # A-2: the files of the form: one missing is cannot be read
ROOT = re.compile(r"raqib2-case-[1-9][0-9]{0,18}\Z")
NAME = re.compile(r"[A-Za-z0-9._-]+(?:/[A-Za-z0-9._-]+)?\Z|collected/[1-9][0-9]{0,4}/[A-Za-z0-9._-]+\Z")   # ADR-0021
PROVED, NOT_AGREE, NOT_PROVED = "proved", "does not agree", "not proved"   # ADR-0021 decision 7: the console's words
LISTED = re.compile(r"([0-9a-f]{64})  (.+)\Z")
HEX = re.compile(r"[0-9a-f]{64}\Z")
LINE_FILE = "lines/%020d.line"
END_RECORD, END_SIZE, COMMENT_MOST = b"PK\x05\x06", 22, 65535
ENCRYPTED = 0x1 | 0x40            # an entry's flags of encryption, of either kind
COVERED = ("tenant", "n (its seq)", "at", "kind", "endpoint", "heard", "beat", "detail", "prev")   # A-5
NOT_COVERED = ("alarm", "moment")


class Unreadable(Exception):
    """The archive is not of this form: nothing more is read."""


# --- the engine's and the store's derivations, written again --------------------------------------------------------

def bare(raw):
    """A line's bytes without its line end: one carriage return before the newline is a line end too."""
    return raw[:-1] if raw.endswith(b"\r") else raw


def digest(raw):
    """The SHA-256, in small hexadecimal digits, of a line's bytes without its newline."""
    return hashlib.sha256(raw).hexdigest()


def chain_value(before, line_digest):
    """A run's chain value after one line more: the SHA-256 of the value before, one space, and the line's digest."""
    return hashlib.sha256(("%s %s" % (before, line_digest)).encode("ascii")).hexdigest()


def line(obj):
    """The one line of a JSON object: keys sorted, compact, ASCII."""
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False)


def chained(said, prev):
    """The object with its chain's link, prev, after its number."""
    out = {}
    for k, v in said.items():
        if k != "prev":
            out[k] = v
        if k == "n":
            out["prev"] = prev
    out.setdefault("prev", prev)
    return out


def lines_of(handle, most=None):
    """An endpoint's file's whole lines, each its bytes without its line end, at most most of them; a last part with
    no newline is not yet a line. A line past LINE_MOST is Unreadable."""
    count = 0
    while most is None or count < most:
        raw = handle.readline(LINE_MOST + 1)
        if not raw:
            return
        if not raw.endswith(b"\n"):
            if len(raw) > LINE_MOST:
                raise Unreadable("a line of the endpoint's file passes %d bytes" % LINE_MOST)
            return
        count += 1
        yield bare(raw[:-1])


# --- the archive ----------------------------------------------------------------------------------------------------

class Report:
    def __init__(self, say):
        self.say, self.code, self.not_made, self.not_proved = say, AGREES, [], []

    def wrong(self, text):
        self.code = max(self.code, DOES_NOT)
        self.say("DOES NOT AGREE: " + text)

    def told(self, text):
        self.say(text)


def counted(path, size):
    """A-2: the archive's entries as its end record says them, read from its last bytes before any entry is parsed:
    refused past ENTRIES_MOST, or where the end record is not found, or is of the larger form the console never
    writes."""
    tail = min(size, END_SIZE + COMMENT_MOST)
    with open(path, "rb") as handle:
        handle.seek(size - tail)
        data = handle.read(tail)
    at = data.rfind(END_RECORD)
    if at < 0 or len(data) - at < END_SIZE:
        raise Unreadable("not a zip archive (no end record)")
    _sig, disk, first, here, total, _cd_size, cd_at, _comment = struct.unpack("<4s4H2LH", data[at:at + END_SIZE])
    if 0xFFFF in (disk, first, here, total) or cd_at == 0xFFFFFFFF or disk or first or here != total:
        raise Unreadable("the archive's end record is not of the form the console writes")
    if not 1 <= total <= ENTRIES_MOST:
        raise Unreadable("the archive's end record says %d entries; one of a case holds 1 to %d" % (
            total, ENTRIES_MOST))
    return total


def opened(path):
    """The archive's entries, judged before any is read: {name inside its folder: ZipInfo}, its folder, its zip."""
    try:
        size = os.path.getsize(path)
        if size > ARCHIVE_MOST:
            raise Unreadable("the archive passes %d bytes, the console's bound" % ARCHIVE_MOST)
        total = counted(path, size)
        z = zipfile.ZipFile(path)
    except (zipfile.BadZipFile, OSError, ValueError, struct.error) as exc:
        raise Unreadable("not a zip archive, or it cannot be opened (%s)" % type(exc).__name__) from None
    try:
        infos = z.infolist()
        if len(infos) != total:
            raise Unreadable("the archive holds %d entries, and its end record says %d" % (len(infos), total))
        roots, entries, held = set(), {}, 0
        for info in infos:
            name = info.filename
            if not name.isascii() or "\\" in name or "\x00" in name or name.startswith("/") or ":" in name:
                raise Unreadable("an entry's name is not a plain name inside the archive's own folder")
            root, slash, rest = name.partition("/")
            if not slash or not ROOT.match(root) or not NAME.match(rest) or any(
                    part in (".", "..") for part in rest.split("/")):
                raise Unreadable("an entry's name is not inside the archive's own folder")
            if info.flag_bits & ENCRYPTED:
                raise Unreadable("an entry is marked as encrypted: the console encrypts none")
            if info.compress_type != zipfile.ZIP_STORED or info.compress_size != info.file_size:
                raise Unreadable("an entry is not stored as the console stores it")
            if info.file_size > ARCHIVE_MOST or rest in entries:
                raise Unreadable("an entry is past its bound, or named twice")
            held += info.file_size
            roots.add(root)
            entries[rest] = info
        if len(roots) != 1 or held > ARCHIVE_MOST:
            raise Unreadable("the archive's entries are not of one folder, or pass its bound")
    except BaseException:
        z.close()
        raise
    return entries, roots.pop(), z


def read(z, info, report):
    """An entry's bytes; None where the archive's own check of them (CRC) fails - a file changed after it was made.
    Bytes shorter than declared, or any other fault of reading, are not of the form (Unreadable)."""
    try:
        return z.read(info)
    except zipfile.BadZipFile as exc:
        if "CRC" not in str(exc):
            raise Unreadable("an entry cannot be read (%s)" % type(exc).__name__) from None
        report.wrong("%s: its bytes fail the archive's own check of them (changed since it was made)" %
                     info.filename.partition("/")[2])
        return None


def rows_of(data, what):
    """The rows of a JSON-lines file: each one JSON object on its own line."""
    if data is None:
        return None
    out = []
    try:
        for text in data.decode("ascii").splitlines():
            row = json.loads(text)
            if not isinstance(row, dict):
                raise ValueError
            out.append(row)
    except (UnicodeDecodeError, ValueError, RecursionError):
        raise Unreadable("%s is not of its form" % what) from None
    return out


def object_of(data, what):
    if data is None:
        return None
    try:
        got = json.loads(data.decode("ascii"))
    except (UnicodeDecodeError, ValueError, RecursionError):
        raise Unreadable("%s is not of its form" % what) from None
    if not isinstance(got, dict):
        raise Unreadable("%s is not of its form" % what)
    return got


def verify(path, files=(), expected=None, say=print):
    """Check the archive at path (decisions 10, 11; A-2, A-3, A-5); files: [(endpoint's name, its own file's path)],
    more than one for an endpoint taken; expected: the manifest's SHA-256 received by another road. Returns AGREES,
    DOES_NOT, UNREADABLE or AGREES_ALONE, having said each step, and last each check not made."""
    said = say
    say = lambda text: said(escaped(text))   # ADR-0018 A-10 (G-3): every line written escaped, whatever it names
    report = Report(say)
    try:
        if len(files) > FILES_MOST:
            raise Unreadable("more than %d endpoint's files given" % FILES_MOST)
        entries, root, z = opened(path)
        with z:
            _verify(z, entries, root, files, expected, report)
    except Unreadable as exc:
        say("CANNOT BE READ: %s" % exc)
        report.code = UNREADABLE
    except Exception as exc:   # A-2: every other failure of form ends as cannot be read, in words, never a traceback
        say("CANNOT BE READ: a file of the archive is not of its form (%s)" % type(exc).__name__)
        report.code = UNREADABLE
    if report.code == AGREES and expected is None:
        report.code = AGREES_ALONE
    if report.code == UNREADABLE:
        report.not_made.append("everything past the point said above")
    try:   # G-3: the last line inside its guard too
        say("raqib2 verify: %s (exit %d); not checked: %s" % (WORDS[report.code], report.code, "; ".join(
            report.not_made + report.not_proved) or "nothing of what it checks"))
    except Exception as exc:
        said("raqib2 verify: %s (exit %d); its list of what was not checked could not be written (%s)" % (
            WORDS[report.code], report.code, type(exc).__name__))
    return report.code


def escaped(text):
    """G-3: a line as the verifier writes it - printable ASCII as it is, every other character as its escape (a name
    taken from an archive may hold any), so that no output's encoding can refuse it."""
    out = []
    for ch in str(text):
        n = ord(ch)
        out.append(ch if 32 <= n < 127 else "\\x%02x" % n if n < 256 else "\\u%04x" % n if n < 65536 else
                   "\\U%08x" % n)
    return "".join(out)


def _verify(z, entries, root, files, expected, report):
    say = report.told
    say("the archive's folder: %s; %d files" % (root, len(entries)))
    missing = [name for name in FORM if name not in entries]
    if missing:
        raise Unreadable("a file of the form is not in the archive: %s" % ", ".join(missing))
    manifest = read(z, entries[MANIFEST], report)
    if manifest is None:
        report.not_made.append("the files against the manifest (the manifest failed the archive's own check)")
        return
    mine = digest(manifest)
    listed = {}
    try:
        for text in manifest.decode("ascii").split("\n")[:-1]:
            got = LISTED.match(text)
            if got is None or not NAME.match(got.group(2)) or ".." in got.group(2).split("/"):
                raise Unreadable("the manifest is not of the form sha256sum reads")
            if got.group(2) in listed:
                report.wrong("the manifest names %s twice" % got.group(2))
            listed[got.group(2)] = got.group(1)
    except UnicodeDecodeError:
        raise Unreadable("the manifest is not of the form sha256sum reads") from None
    say("the manifest's SHA-256: %s" % mine)
    if expected is None:
        report.not_made.append("the manifest's SHA-256 against the one received by another road (none given: "
                               "without it the manifest proves nothing of who made these files)")
    elif expected.lower() == mine:
        say("it is the one received by another road")
    else:
        report.wrong("the manifest's SHA-256 is not the one received by another road")
    held = set(entries) - {MANIFEST}
    for name in sorted(set(listed) - held):
        report.wrong("%s: named by the manifest, missing from the archive" % name)
    for name in sorted(held - set(listed)):
        report.wrong("%s: in the archive, not named by the manifest" % name)
    data = {}
    for name in sorted(held & set(listed)):
        got = read(z, entries[name], report)
        if got is None:
            continue
        if digest(got) != listed[name]:
            report.wrong("%s: its SHA-256 is not the manifest's" % name)
        data[name] = got
    say("files named by the manifest and as it names them: %d of %d" % (
        sum(digest(data[n]) == listed[n] for n in data), len(held)))
    export = object_of(data.get("export.json"), "export.json") or {}
    say("the case %s, export %s, made %s by %s: %s" % (export.get("case"), export.get("export"), export.get("made"),
                                                     export.get("by"), export.get("said")))
    _lines(data, report)
    _findings(data, export, report)
    _record(data, report)
    _runs(data, files, report)
    _collections(data, report)
    report.not_made.append("each finding's %s, which its chained line does not hold" % " and ".join(NOT_COVERED))
    if isinstance(export.get("findings_chain"), dict) and "check" in export["findings_chain"]:
        report.not_made.append("the store's own check written in export.json: the server's word of itself")


def _quiet_part(part):
    """A watch's host or run as the agent takes it (raqib2/agent.py digest_entry): a text of 1 to 200 bytes of UTF-8,
    no control character - a lone half of a pair is no text of UTF-8 (A-15)."""
    try:
        return isinstance(part, str) and 0 < len(part.encode("utf-8")) <= 200 and not any(
            ord(ch) < 32 or ord(ch) == 127 for ch in part)
    except UnicodeEncodeError:
        return False


def folded(raw):
    """ADR-0021 decision 7, A-15: the digest a run's fold took of a line given, as the agent sends it - always of the
    line's bytes: a quiet line's (one of the engine's run, of a quiet kind, no alarm, a prev of the chain's shape) of
    its bytes without a carriage return before its end; any other's of its bytes as given."""
    try:
        text = bare(raw).decode("ascii")
        obj = json.loads(text) if text and "\n" not in text else None
    except (UnicodeDecodeError, ValueError, RecursionError):
        obj = None
    watch = obj.get("watch") if isinstance(obj, dict) else None
    quiet = isinstance(watch, dict) and all(_quiet_part(p) for p in (watch.get("host"), watch.get("run"))) and (
        obj.get("kind") in ("tree", "note", "watch", "heartbeat") and obj.get("alarm") is not True and isinstance(
            obj.get("prev"), str) and (obj["prev"] == FIRST or HEX.match(obj["prev"])))
    return digest(bare(raw)) if quiet else digest(raw)


# ADR-0021 A-10: the one rule of a collection's proof, the console's and this verifier's alike (the store calls it).
# A collection stopped - withdrawn, not answered, its case closed, ended by a copy, refused, the run or the file not
# there, the endpoint stopped taking them, an end that gave nothing - is not proved; a value before that does not
# agree with the server's mark at the first place, or a held alarm line not among the lines, does not agree.
PROOF_STOPS = ("run", "file", "refused", "withdrawn", "closed", "unanswered", "not taking", "no run", "copy",
               "stopped taking", "nothing", "fault")   # ADR-0023 C-12: the agent's own work failed
PROOF_DISAGREES = ("before", "alarm missing")
PROOF_WORDS = {PROVED: "proved - these are the lines the server counted at these places",
               NOT_AGREE: "does not agree", NOT_PROVED: "not proved"}


def proof_word(said, given_from, folded_count, mark_count, fold, mark_fold):
    """ADR-0021 A-10: a collection's proof - said: the words of its end; given_from: its first place given (None:
    none); folded_count: the lines counted and the digests after, folded from the value before into fold; mark_count
    and mark_fold: the mark (or the snapshot) it folds to. PROVED, NOT_AGREE or NOT_PROVED."""
    if any(w in PROOF_STOPS for w in said):
        return NOT_PROVED
    if any(w in PROOF_DISAGREES for w in said):
        return NOT_AGREE
    if given_from is None or fold is None or mark_fold is None or given_from + folded_count != mark_count:
        return NOT_PROVED
    return PROVED if fold == mark_fold else NOT_AGREE


def _collections(data, report):
    """ADR-0021 decision 17, A-10, A-14: each collection folded offline - from the value before, through the lines
    counted when asked (its one file of lines, each line's digest against its bytes), through the digests after - to
    the mark or snapshot it names, judged by the one rule of proof (proof_word) by the console's words, and set
    against the console's own word."""
    if "collections.jsonl" not in data:
        return
    for row in rows_of(data["collections.jsonl"], "collections.jsonl"):
        n, folder = row.get("number"), row.get("folder")
        proof = rows_of(data.get("%sproof.jsonl" % folder), "%sproof.jsonl" % folder) if isinstance(
            folder, str) else []
        heads = [r for r in proof if r.get("kind") == "head"]
        if len(heads) != 1:
            report.wrong("collection %s: its proof holds no head" % n)
            continue
        head = heads[0]
        value, count = head.get("before"), 0
        given = (data.get("%slines" % folder) or b"").split(b"\n")[:-1] if isinstance(folder, str) else []
        rows = [r for r in proof if r.get("kind") == "line"]
        if len(rows) != len(given):
            report.wrong("collection %s: its file of lines holds %d lines, its proof names %d" % (
                n, len(given), len(rows)))
        for line, raw in zip(rows, given):
            if digest(raw) != line.get("digest"):
                report.wrong("collection %s: the line at place %s is not the one its proof names" % (
                    n, line.get("place")))
                raw = None
            if line.get("counted") and value is not None:
                value = chain_value(value, folded(raw)) if raw is not None else None
                count += 1
        for after in [r for r in proof if r.get("kind") == "after"]:
            if value is not None and isinstance(after.get("digest"), str) and HEX.match(after["digest"]):
                value, count = chain_value(value, after["digest"]), count + 1
        mark = head.get("mark") if isinstance(head.get("mark"), dict) else {}
        said = [w.get("word") for w in row.get("said") or [] if isinstance(w, dict)]
        word = proof_word(said, head.get("given_from"), count, mark.get("count"), value, mark.get("fold"))
        why = unchecked_of(row.get("said"))   # ADR-0022 A-17: the word beside the proof, wherever it is said
        report.told("collection %s: %s%s" % (n, PROOF_WORDS[word], "" if why is None else (
            "; the alarm lines the server holds of these places were NOT checked (%s) - the console's word, taken "
            "and not judged here" % ", ".join(why))))
        if row.get("proof") is not None and word != row["proof"]:
            report.wrong("collection %s: folded here %s, and the console said %s" % (n, word, row["proof"]))
    report.not_made.append("whether collected lines are true: a collection proves the lines are those the endpoint "
                           "sent when they were counted, and lines not counted when asked prove nothing")
    report.not_made.append("the console's own words of a collection - the value before not agreeing with its mark, an "
                           "alarm line it holds missing among the lines, and its alarm lines not checked: taken from "
                           "collections.jsonl and not judged here, though the word folded here rests on them (G-10)")


def unchecked_of(said):
    """ADR-0022 A-17: why the console did not check a collection's alarm lines - the reasons of its word "alarms
    unchecked" - or None where it says it checked them."""
    for entry in said if isinstance(said, list) else []:
        if isinstance(entry, dict) and entry.get("word") == "alarms unchecked":
            why = entry.get("why")
            return [str(w) for w in why] if isinstance(why, list) and why else ["bound"]
    return None


def _lines(data, report):
    rows = rows_of(data.get("lines.jsonl"), "lines.jsonl")
    named, checked, only = set(), 0, 0
    for row in rows:
        seq = row.get("seq")
        if not isinstance(seq, int) or isinstance(seq, bool) or row.get("file") != LINE_FILE % seq:
            raise Unreadable("lines.jsonl is not of its form")
        named.add(row["file"])
        raw = data.get(row["file"])
        if raw is None:
            report.wrong("line %d: its file is not in the archive" % seq)
        elif row.get("whole") is False and raw == b"":
            only += 1
        elif digest(raw) != row.get("digest"):
            report.wrong("line %d: its bytes are not those its digest names" % seq)
        else:
            checked += 1
    for name in sorted(n for n in data if n.startswith("lines/") and n not in named):
        report.wrong("%s: a line's file that lines.jsonl does not name" % name)
    report.told("kept lines: %d, each against its digest: %d agree; %d came as their digest alone (on the endpoint)" % (
        len(rows), checked, only))
    if only:
        report.not_made.append("the %d lines that came as their digest alone (their bytes are on the endpoint)" % only)


def _findings(data, export, report):
    rows = rows_of(data.get("findings.jsonl"), "findings.jsonl")
    ok = 0
    for row in rows:
        text = row.get("line")
        try:
            obj = json.loads(text) if isinstance(text, str) else None
        except (ValueError, RecursionError):
            obj = None
        said = {"n": row.get("seq"), "at": row.get("at"), "kind": row.get("kind")}
        for word in ("endpoint", "heard", "beat", "detail"):
            if row.get(word) is not None:
                said[word] = row[word]
        if not isinstance(obj, dict) or line(chained(dict(said, tenant=obj.get("tenant")), row.get("prev"))) != text:
            report.wrong("finding %s: its line is not its row's" % row.get("seq"))
        elif digest(text.encode("ascii")) != row.get("digest"):
            report.wrong("finding %s: its digest is not its line's" % row.get("seq"))
        else:
            ok += 1
    report.told("the server's own findings: %d, each line against its row (%s) and its digest: %d agree" % (
        len(rows), ", ".join(COVERED), ok))
    chain = export.get("findings_chain")
    if not rows:
        return
    if not isinstance(chain, dict) or chain.get("from") != rows[0].get("seq") or chain.get("to") != rows[-1].get("seq"):
        report.wrong("export.json does not name the findings' range")
        return
    if chain.get("left_out"):
        report.told("the findings' chain over the range: %s" % chain["left_out"])
        report.not_made.append("the findings' chain over the range (left out at the export)")
        return
    if "findings-chain.jsonl" not in data:
        raise Unreadable("export.json names the findings' chain, and its file is not in the archive")
    links = rows_of(data["findings-chain.jsonl"], "findings-chain.jsonl")
    by = {}
    head, seq = None, chain["from"] - 1
    for link in links:
        seq += 1
        if link.get("seq") != seq:
            report.wrong("the findings' chain: link %d is not numbered in order" % seq)
            return
        if head is not None and link.get("prev") != head:
            report.wrong("the findings' chain: finding %d's prev is not the digest of the one before it" % seq)
        head = link.get("digest")
        by[seq] = link
    if seq != chain["to"]:
        report.wrong("the findings' chain does not reach the range's end")
    for row in rows:
        link = by.get(row.get("seq"))
        if link is None or link.get("prev") != row.get("prev") or link.get("digest") != row.get("digest"):
            report.wrong("finding %s: not the link of the chain at its number" % row.get("seq"))
    report.told("the findings' chain over the range %s to %s: %d links, checked link by link" % (
        chain["from"], chain["to"], len(links)))


def _record(data, report):
    rows = rows_of(data.get("record.jsonl"), "record.jsonl")
    ok = linked = 0
    before = None
    for row in rows:
        text = row.get("line")
        try:
            obj = json.loads(text) if isinstance(text, str) else None
        except (ValueError, RecursionError):
            obj = None
        said = {"tenant": obj.get("tenant") if isinstance(obj, dict) else None, "n": row.get("seq"),
                "at": row.get("at"), "who": row.get("who"), "what": row.get("what")}
        if not isinstance(obj, dict) or line(chained(said, row.get("prev"))) != text:
            report.wrong("the record's line %s is not its row's" % row.get("seq"))
        elif digest(text.encode("ascii")) != row.get("digest"):
            report.wrong("the record's line %s: its digest is not its line's" % row.get("seq"))
        else:
            ok += 1
        if before is not None and isinstance(row.get("seq"), int) and row["seq"] == before.get("seq", -2) + 1:
            if row.get("prev") != before.get("digest"):
                report.wrong("the record's line %s: its prev is not the digest of its neighbour" % row["seq"])
            else:
                linked += 1
        before = row
    report.told("the record's lines of the case's acts: %d, each against its row and digest: %d agree; links between "
                "neighbours: %d agree (the links of lines that are not neighbours are not checked)" % (
                    len(rows), ok, linked))


def _file_read(path, wanted, most, kept):
    """One endpoint's file read once, a line at a time, up to most lines: {count: its chain value} for the counts
    wanted, the digests of kept lines found, and how many whole lines were read."""
    values, value, count, seen = {0: FIRST}, FIRST, 0, set()
    try:
        with open(path, "rb") as handle:
            for raw in lines_of(handle, most):
                d = digest(raw)
                value, count = chain_value(value, d), count + 1
                if d in kept:
                    seen.add(d)
                if count in wanted:
                    values[count] = value
    except OSError as exc:
        raise Unreadable("a file given cannot be read (%s)" % type(exc).__name__) from None
    return values, seen, count


def _runs(data, files, report):
    runs = rows_of(data.get("runs.jsonl"), "runs.jsonl")
    lines = rows_of(data.get("lines.jsonl"), "lines.jsonl")
    given = {}
    for endpoint, path in files:
        given.setdefault(endpoint, []).append(path)
    endpoints = sorted({r.get("endpoint") for r in runs if isinstance(r.get("endpoint"), str)} | {
        row.get("endpoint") for row in lines if isinstance(row.get("endpoint"), str)})
    for endpoint in sorted(set(given) - set(endpoints)):   # G-4: a file given and not used is named, never passed over
        report.not_made.append("the file%s given for %s: not read - the archive names no such endpoint (%s)" % (
            "s" if len(given[endpoint]) > 1 else "", endpoint, ", ".join(given[endpoint])))
    for endpoint in endpoints:
        mine = [r for r in runs if r.get("endpoint") == endpoint]
        kept = {row.get("digest"): row.get("seq") for row in lines if row.get("endpoint") == endpoint
                and row.get("whole") is not False}
        if endpoint not in given:
            report.not_made.append("the runs and kept lines of %s against its own files (none given)" % endpoint)
            continue
        wanted = {r["count"] for r in mine if r.get("chain") is not None and isinstance(r.get("count"), int)}
        most = max([r["count"] for r in mine if isinstance(r.get("count"), int)] or [0])
        read = [(path,) + _file_read(path, wanted, most, kept) for path in given[endpoint]]
        runs_unproved = lines_unproved = 0
        for r in mine:
            if r.get("chain") is None:
                report.told("run %s of %s: %s" % (r.get("run"), endpoint, r.get("said")))
                continue
            proving = [path for path, values, _seen, _count in read if values.get(r["count"]) == r["chain"]]
            if proving:
                report.told("run %s of %s: proved by the file %s - its first %d lines are the lines the run counted" % (
                    r.get("run"), endpoint, proving[0], r["count"]))
            else:
                runs_unproved += 1
                report.told("run %s of %s: not proved by the files given - none of them makes its chain value over "
                            "its first %d lines" % (r.get("run"), endpoint, r["count"]))
        found = set().union(*[seen for _path, _values, seen, _count in read]) if read else set()
        for d, seq in sorted(kept.items(), key=lambda x: x[1] if isinstance(x[1], int) else 0):
            if d not in found:
                lines_unproved += 1
                report.told("line %s of %s: not proved by the files given - not among the lines their runs counted" %
                            (seq, endpoint))
        report.told("the kept lines of %s found among the lines the files given hold, up to their runs' count: %d of %d"
                    % (endpoint, len(kept) - lines_unproved, len(kept)))
        if runs_unproved or lines_unproved:
            report.not_proved.append("not proved by the files given of %s: %d runs, %d kept lines" % (
                endpoint, runs_unproved, lines_unproved))


def main(argv=None):
    top = argparse.ArgumentParser(prog="raqib2 verify", description=__doc__.split("\n\n")[0])
    top.add_argument("archive", metavar="ARCHIVE")
    top.add_argument("--file", nargs=2, action="append", default=[], metavar=("ENDPOINT", "FILE"),
                     help="an endpoint's own engine's file, collected from it; given again for each of its files")
    top.add_argument("--digest", metavar="SHA256", help="the manifest's SHA-256 as received by another road")
    args = top.parse_args(argv)
    if args.digest is not None and not HEX.match(args.digest.lower()):
        print("CANNOT BE READ: --digest is 64 hexadecimal digits")
        return UNREADABLE
    return verify(args.archive, [tuple(f) for f in args.file], args.digest)


if __name__ == "__main__":
    sys.exit(main())
