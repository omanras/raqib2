"""`raqib2 verify ARCHIVE [--file ENDPOINT FILE]... [--digest SHA256]` (ADR-0017 decision 11): a case's archive
checked offline, by the standard library alone, outside the server's code - nothing here imports the server, the
engine or a library.

What it checks, as decision 10 says a reader can: the names against the manifest - none missing, none extra, none
twice, none that leaves the archive's own folder, each stored, each size bounded; each file's SHA-256; each kept line's
digest against its bytes; the server's own findings, each line against its row and its digest, and their chain over
the case's range link by link; the record's lines, each against its row and its digest, and their links where they
are neighbours; and, with an endpoint's own file given by hand, each of its runs' chain value and each of its kept
lines among the lines its runs counted. It says the manifest's SHA-256, to be compared with the one received by
another road (or compares it with --digest).

It ends with one of three codes: AGREES (0), DOES_NOT (1: a file, a digest, a link or a run is not as the archive
says), UNREADABLE (2: not an archive of this form - not a zip, past a bound, an entry not stored, a name not inside its
folder or twice, a file not of its form). Each read is bounded; an endpoint's file is read a line at a time, no line
past LINE_MOST, no further than its runs counted.

The derivations below are the engine's and the store's own, written again here (a test holds them equal): a line's
digest (raqib.event.digest of raqib.event.bare), a run's chain value (store.chain_value), the one line of a JSON
object (raqib.event.line) and its chain's link (raqib.event.chained).
"""

import argparse
import hashlib
import json
import os
import re
import sys
import zipfile

AGREES, DOES_NOT, UNREADABLE = 0, 1, 2
WORDS = {AGREES: "AGREES", DOES_NOT: "DOES NOT AGREE", UNREADABLE: "CANNOT BE READ"}
ARCHIVE_MOST = 64 * 1024 * 1024   # the console's bound of an archive (raqib2.server.case.ARCHIVE_MOST)
ENTRIES_MOST = 2000 + 16          # its lines' files at most, and the files beside them
LINE_MOST = 16 * 1024 * 1024      # an endpoint's file's line, read at most
FIRST = "first"                   # the engine's prev of a run's first line, and a chain value before its first line
MANIFEST = "MANIFEST.sha256"
ROOT = re.compile(r"raqib2-case-[1-9][0-9]{0,18}\Z")
NAME = re.compile(r"[A-Za-z0-9._-]+(?:/[A-Za-z0-9._-]+)?\Z")
LISTED = re.compile(r"([0-9a-f]{64})  (.+)\Z")
HEX = re.compile(r"[0-9a-f]{64}\Z")
LINE_FILE = "lines/%020d.line"
JSON_MOST = 64 * 1024 * 1024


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
        self.say, self.code = say, AGREES

    def wrong(self, text):
        self.code = max(self.code, DOES_NOT)
        self.say("DOES NOT AGREE: " + text)

    def told(self, text):
        self.say(text)


def opened(path):
    """The archive's entries, judged before any is read: {name inside its folder: ZipInfo}, its folder, its zip."""
    try:
        size = os.path.getsize(path)
    except OSError as exc:
        raise Unreadable("the archive cannot be opened (%s)" % type(exc).__name__) from None
    if size > ARCHIVE_MOST:
        raise Unreadable("the archive passes %d bytes, the console's bound" % ARCHIVE_MOST)
    try:
        z = zipfile.ZipFile(path)
    except (zipfile.BadZipFile, OSError, ValueError) as exc:
        raise Unreadable("not a zip archive (%s)" % type(exc).__name__) from None
    infos = z.infolist()
    if not infos or len(infos) > ENTRIES_MOST:
        z.close()
        raise Unreadable("the archive holds %d entries; one of a case holds 1 to %d" % (len(infos), ENTRIES_MOST))
    roots, entries, total = set(), {}, 0
    for info in infos:
        name = info.filename
        if not name.isascii() or "\\" in name or "\x00" in name or name.startswith("/") or ":" in name:
            z.close()
            raise Unreadable("an entry's name is not a plain name inside the archive's own folder")
        root, slash, rest = name.partition("/")
        if not slash or not ROOT.match(root) or not NAME.match(rest) or any(
                part in (".", "..") for part in rest.split("/")):
            z.close()
            raise Unreadable("an entry's name is not inside the archive's own folder")
        if info.compress_type != zipfile.ZIP_STORED or info.compress_size != info.file_size:
            z.close()
            raise Unreadable("an entry is not stored as the console stores it")
        if info.file_size > ARCHIVE_MOST or rest in entries:
            z.close()
            raise Unreadable("an entry is past its bound, or named twice")
        total += info.file_size
        roots.add(root)
        entries[rest] = info
    if len(roots) != 1 or total > ARCHIVE_MOST:
        z.close()
        raise Unreadable("the archive's entries are not of one folder, or pass its bound")
    return entries, roots.pop(), z


def read(z, info, report):
    """An entry's bytes; None where its archive's own check of them fails (a file changed after it was made)."""
    try:
        return z.read(info)
    except zipfile.BadZipFile:
        report.wrong("%s: its bytes fail the archive's own check of them (changed since it was made)" %
                     info.filename.partition("/")[2])
        return None


def rows_of(data, what):
    """The rows of a JSON-lines file: each one JSON object on its own line, in the one form."""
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
    """Check the archive at path (decisions 10, 11); files: [(endpoint's name, its own file's path)]; expected: the
    manifest's SHA-256 received by another road. Returns AGREES, DOES_NOT or UNREADABLE, having said each step."""
    report = Report(say)
    try:
        entries, root, z = opened(path)
    except Unreadable as exc:
        say("CANNOT BE READ: %s" % exc)
        say("raqib2 verify: %s (exit %d)" % (WORDS[UNREADABLE], UNREADABLE))
        return UNREADABLE
    try:
        with z:
            _verify(z, entries, root, files, expected, report)
    except Unreadable as exc:
        say("CANNOT BE READ: %s" % exc)
        report.code = UNREADABLE
    say("raqib2 verify: %s (exit %d)" % (WORDS[report.code], report.code))
    return report.code


def _verify(z, entries, root, files, expected, report):
    say = report.told
    say("the archive's folder: %s; %d files" % (root, len(entries)))
    if MANIFEST not in entries:
        report.wrong("no manifest (%s)" % MANIFEST)
        return
    manifest = read(z, entries[MANIFEST], report)
    if manifest is None:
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
        say("compare it with the one received by another road - the console's page, its record, a finding of its own "
            "sent by its output: without that, the manifest proves nothing of who made these files")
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


def _lines(data, report):
    rows = rows_of(data.get("lines.jsonl"), "lines.jsonl") or []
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


def _findings(data, export, report):
    rows = rows_of(data.get("findings.jsonl"), "findings.jsonl") or []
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
    report.told("the server's own findings: %d, each line against its row and its digest: %d agree" % (len(rows), ok))
    chain = export.get("findings_chain")
    if not rows:
        return
    if not isinstance(chain, dict) or chain.get("from") != rows[0].get("seq") or chain.get("to") != rows[-1].get("seq"):
        report.wrong("export.json does not name the findings' range")
        return
    if chain.get("left_out"):
        report.told("the findings' chain over the range: %s" % chain["left_out"])
        return
    links = rows_of(data.get("findings-chain.jsonl"), "findings-chain.jsonl")
    if links is None:
        report.wrong("the findings' chain over the range is named and not in the archive")
        return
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
    rows = rows_of(data.get("record.jsonl"), "record.jsonl") or []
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
                "neighbours: %d agree" % (len(rows), ok, linked))


def _runs(data, files, report):
    runs = rows_of(data.get("runs.jsonl"), "runs.jsonl") or []
    lines = rows_of(data.get("lines.jsonl"), "lines.jsonl") or []
    given = dict(files)
    for endpoint in sorted({r.get("endpoint") for r in runs if isinstance(r.get("endpoint"), str)} - set(given)):
        report.told("the runs of %s: not checked against the endpoint's own file (none given)" % endpoint)
    for endpoint, path in files:
        mine = [r for r in runs if r.get("endpoint") == endpoint]
        kept = {row.get("digest"): row.get("seq") for row in lines if row.get("endpoint") == endpoint}
        wanted = sorted({r["count"] for r in mine if r.get("chain") is not None and isinstance(r.get("count"), int)})
        most = max([r.get("count") for r in mine if isinstance(r.get("count"), int)] or [0])
        values, value, count, seen = {0: FIRST}, FIRST, 0, set()
        try:
            with open(path, "rb") as handle:
                left = iter(wanted)
                target = next(left, None)
                for raw in lines_of(handle, most):
                    d = digest(raw)
                    value, count = chain_value(value, d), count + 1
                    if d in kept:
                        seen.add(d)
                    while target is not None and count == target:
                        values[target] = value
                        target = next(left, None)
        except OSError as exc:
            raise Unreadable("the file given for %s cannot be read (%s)" % (endpoint, type(exc).__name__)) from None
        for r in mine:
            if r.get("chain") is None:
                report.told("run %s of %s: %s" % (r.get("run"), endpoint, r.get("said")))
            elif r["count"] not in values:
                report.wrong("run %s of %s: the file holds %d whole lines, fewer than the %d it counted" % (
                    r.get("run"), endpoint, count, r["count"]))
            elif values[r["count"]] != r["chain"]:
                report.wrong("run %s of %s: the file's first %d lines are not the lines it counted" % (
                    r.get("run"), endpoint, r["count"]))
            else:
                report.told("run %s of %s: the file's first %d lines are the lines it counted" % (
                    r.get("run"), endpoint, r["count"]))
        for d, seq in sorted(kept.items(), key=lambda x: x[1]):
            if d not in seen:
                report.wrong("line %s of %s: not among the %d lines its runs counted in the file" % (seq, endpoint, count))
        report.told("the kept lines of %s among the lines its runs counted: %d of %d" % (endpoint, len(seen), len(kept)))


def main(argv=None):
    top = argparse.ArgumentParser(prog="raqib2 verify", description=__doc__.split("\n\n")[0])
    top.add_argument("archive", metavar="ARCHIVE")
    top.add_argument("--file", nargs=2, action="append", default=[], metavar=("ENDPOINT", "FILE"),
                     help="an endpoint's own engine's file, collected from it, set against its runs and kept lines")
    top.add_argument("--digest", metavar="SHA256", help="the manifest's SHA-256 as received by another road")
    args = top.parse_args(argv)
    if args.digest is not None and not HEX.match(args.digest.lower()):
        print("CANNOT BE READ: --digest is 64 hexadecimal digits")
        return UNREADABLE
    return verify(args.archive, [tuple(f) for f in args.file], args.digest)


if __name__ == "__main__":
    sys.exit(main())
