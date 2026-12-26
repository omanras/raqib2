"""ADR-0017 decisions 3 to 10: a case's export - one archive, made when asked, in memory, given once; never written
to the server's disk and never kept (decision 6).

Decision 3: each kept line exactly as kept, byte for byte, in a file of its own named by its number, with the server's
own columns beside it (lines.jsonl); the server's findings of the case as kept (findings.jsonl) and the links of their
chain over the case's range (findings-chain.jsonl); each run's count, how many lines are whole, and its chain value or
that it is not kept (runs.jsonl), with the rule that makes a file into that value in words (ABOUT.txt); the record's
lines of the case's acts (record.jsonl); the case, its items and notes (case.json); when, by whom, the export's number
and the heads of the record and of the findings then (export.json); fixed words of what it is and is not (ABOUT.txt,
decisions 9 and 10); and a manifest naming every other file with its SHA-256 in the form `sha256sum -c` reads
(MANIFEST.sha256).

Decision 4: the standard library's zipfile alone; stored, not compressed; names sorted; one fixed date; the same system
and mode in every entry, nothing of the system that made it. Every JSON is of one form (keys sorted, compact, ASCII).
The same case exported twice gives the same bytes in every file but export.json and record.jsonl (and so the manifest).

Decision 5: an archive of at most ARCHIVE_MOST bytes, made within SECONDS_MOST: past either, nothing is given (Past),
and the caller writes the refusal in the record. Where the findings' chain over the range passes
store.FINDINGS_RANGE_MOST links it is left out, and export.json says so.

Every read is the store's, by the tenant given (decision 8): the archive holds nothing of another tenant. Nothing here
opens a file or reads a clock but the one it is given (made()'s clock: the time bound alone).
"""

import datetime
import hashlib
import io
import json
import time
import zipfile

from raqib2.server import store, words

ARCHIVE_MOST = 64 * 1024 * 1024   # decision 5: an archive's bytes at most
ENTRIES_MOST = 50000              # ADR-0021: an archive's files at most (a collected line is a file of its own)
SECONDS_MOST = 120                # decision 5: its making's seconds at most
EXPORTS_AT_ONCE = 2               # decision 5: archives made at once at most (the console's to hold)
BATCH = 100                       # the rows of one read of the case's lines (each holds a line's bytes)
BATCH_SMALL = 500                 # the rows of one read of its other parts
DATE = (1980, 1, 1, 0, 0, 0)      # decision 4: the one fixed date of every entry
SYSTEM, VERSION = 3, 20           # decision 4: one system and one version of every entry, whatever made it
MODE = 0o100644 << 16             # decision 4: one mode of every entry
ROOT = "raqib2-case-%d"           # the archive's own folder: every name is inside it
ABOUT, CASE, EXPORT, LINES, FINDINGS, CHAIN, RUNS, RECORD = (
    "ABOUT.txt", "case.json", "export.json", "lines.jsonl", "findings.jsonl", "findings-chain.jsonl", "runs.jsonl",
    "record.jsonl")
LINE_FILE = "lines/%020d.line"
MANIFEST = "MANIFEST.sha256"
COLLECTIONS, COLLECTED, COLLECTED_LINES, PROOF = (   # ADR-0021 decision 17, A-14: a collection's two files
    "collections.jsonl", "collected/%d/", "lines", "proof.jsonl")
DIFFER = (EXPORT, RECORD, MANIFEST)   # decision 4: the files two exports of one case may differ in
ENTRY = 30 + 46                       # a stored entry's two headers, beside its name twice and its bytes
END = 22                              # the archive's last record
LINE_COLUMNS = ("seq", "endpoint", "received", "digest", "prev", "after", "host", "run", "n", "kind", "alarm",
                "broken", "reason")
FINDING_COLUMNS = ("seq", "at", "kind", "endpoint", "moment", "heard", "beat", "detail", "alarm", "prev", "digest",
                   "line")
RECORD_COLUMNS = ("seq", "at", "who", "what", "prev", "digest", "line")
EMPTY = hashlib.sha256(b"").hexdigest()


class Past(Exception):
    """Decision 5: a bound met while the archive was made - what ("size" or "time") and the bound: nothing is given."""

    def __init__(self, what, most):
        super().__init__("past the bound of %s (%d)" % (what, most))
        self.what, self.most = what, most


def canonical(obj):
    """Decision 4: the one form of every JSON of an archive - keys sorted, compact, ASCII."""
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False)


def jsonl(rows):
    return "".join(canonical(row) + "\n" for row in rows).encode("ascii")


def written(ms):
    """A millisecond since 1970 in the one written form (a run's beginning)."""
    moment = datetime.datetime(1970, 1, 1, tzinfo=datetime.timezone.utc) + datetime.timedelta(milliseconds=ms)
    return moment.strftime("%Y-%m-%dT%H:%M:%S.") + "%03dZ" % (moment.microsecond // 1000)


def sha256(data):
    return hashlib.sha256(data).hexdigest()


class Making:
    """One archive in the making: its files by name, held in memory, their bytes counted against the bound as they
    come, and the time against its own."""

    def __init__(self, clock, most, seconds):
        self.files, self.clock, self.most, self.seconds = {}, clock, most, seconds
        self.begun, self.size, self.read = clock(), END, 0

    def within(self):
        if self.clock() - self.begun > self.seconds:
            raise Past("time", self.seconds)

    def weigh(self, rows):
        """Every read bounded: the bytes of the texts read, counted against the archive's bound as they come - a part
        whose count is not bounded by the case's own (its notes, its acts' lines) ends at the archive's bound."""
        self.read += sum(len(v) for row in rows for v in row.values() if isinstance(v, (str, bytes)))
        if self.read > self.most:
            raise Past("size", self.most)

    def put(self, name, data):
        self.size += ENTRY + 2 * len(name.encode("ascii")) + len(data)
        if self.size > self.most:
            raise Past("size", self.most)
        if len(self.files) >= ENTRIES_MOST:
            raise Past("entries", ENTRIES_MOST)
        self.files[name] = data


def _parts(s, tenant, number, part, batch, making):
    """Every row of one part of the case, read in bounded batches, the time judged after each."""
    rows, after = [], None
    while True:
        got = s.case_part(tenant, number, part, after=after, limit=batch)
        rows += got
        making.weigh(got)
        making.within()
        if len(got) < batch:
            return rows
        after = got[-1]["ref"] if part == "runs" else got[-1]["seq"] if part in ("lines", "findings", "record") \
            else got[-1]["n"]


def made(s, tenant, number, who, at, clock=time.monotonic, most=None, seconds=None):
    """The archive of the tenant's case (decisions 3 to 10), made in memory: {data: its bytes, name: the file's name to
    give, manifest: the manifest's SHA-256, export: its number, state, counts, size}. store.Unknown where the tenant
    holds no such case; Past at a bound, with nothing made."""
    making = Making(clock, ARCHIVE_MOST if most is None else most, SECONDS_MOST if seconds is None else seconds)
    case_ = s.case(tenant, number)
    if case_ is None:
        raise store.Unknown("no such case")
    export = case_["exports"] + 1
    root = ROOT % number
    lines, rows = _parts(s, tenant, number, "lines", BATCH, making), []
    for line in lines:   # decision 3: each line byte for byte, its server's columns beside
        name = LINE_FILE % line["seq"]
        whole = not (line["line"] == b"" and line["digest"] != EMPTY)
        making.put(name, line["line"])
        rows.append(dict({k: line[k] for k in LINE_COLUMNS}, size=len(line["line"]), file=name, whole=whole,
                         said=None if whole else words.ARCHIVE_LINE_DIGEST_ONLY))
    making.put(LINES, jsonl(rows))
    findings = _parts(s, tenant, number, "findings", BATCH_SMALL, making)
    making.put(FINDINGS, jsonl([{k: f[k] for k in FINDING_COLUMNS} for f in findings]))
    chain = None
    if findings:   # decision 3: the links of the findings' chain over the case's range, within its bound (5)
        low, high = findings[0]["seq"], findings[-1]["seq"]
        chain = {"from": low, "to": high, "links": high - low + 1}
        if high - low + 1 > store.FINDINGS_RANGE_MOST:
            chain["left_out"] = words.archive_chain_left_out(high - low + 1, store.FINDINGS_RANGE_MOST)
        else:
            links, after = [], low - 1
            while after < high:
                got = s.findings(tenant, after=after, limit=min(store.BATCH_MOST, high - after))
                links += [{"seq": f["seq"], "prev": f["prev"], "digest": f["digest"]} for f in got]
                making.within()
                if not got:
                    break
                after = got[-1]["seq"]
            making.put(CHAIN, jsonl(links))
            chain["file"] = CHAIN
            chain["check"] = s.findings_check(tenant, after=low - 1, limit=high - low + 1)   # decision 12
            chain["check_is"] = "the store's own check of its chain: the server's word of itself"   # A-5
    runs = sorted(_parts(s, tenant, number, "runs", BATCH_SMALL, making), key=lambda r: r["ref"].encode("ascii"))
    making.put(RUNS, jsonl([{"endpoint": r["endpoint"], "run": r["run"], "count": r["count"], "begun": written(
        r["made"]), "whole": r["whole"], "counted": r["count"] - r["whole"] if r["whole"] is not None else None,
        "chain": r["chain"], "said": None if r["chain"] is not None else words.ARCHIVE_RUN_NOT_KEPT
        if r["whole"] is None else words.ARCHIVE_RUN_UNPROVEN} for r in runs]))
    record = _parts(s, tenant, number, "record", BATCH_SMALL, making)
    making.put(RECORD, jsonl([{k: r[k] for k in RECORD_COLUMNS} for r in record]))
    notes = _parts(s, tenant, number, "notes", BATCH_SMALL, making)
    collected = _collections(s, tenant, number, making)   # ADR-0021 decision 17
    counts = {"lines": len(lines), "findings": len(findings), "runs": len(runs),
              "size": sum(len(line["line"]) for line in lines), "notes": len(notes)}
    if collected:
        counts["collections"] = collected
    making.put(CASE, (canonical({
        "case": {k: case_[k] for k in ("number", "name", "state", "made", "maker", "closed", "closer", "source")},
        "counts": counts,
        "items": {"lines": [{"seq": x["seq"], "added": x["added"], "adder": x["adder"]} for x in lines],
                  "findings": [{"seq": x["seq"], "added": x["added"], "adder": x["adder"]} for x in findings],
                  "runs": [{"endpoint": x["endpoint"], "run": x["run"], "added": x["added"], "adder": x["adder"]}
                           for x in runs]},
        "notes": [{"n": x["n"], "at": x["at"], "who": x["who"], "text": x["text"], "sha256": x["digest"]}
                  for x in notes]}) + "\n").encode("ascii"))
    heads = {}
    for name, row in (("record", s.record(tenant, newest=True, limit=1)),
                      ("findings", s.findings(tenant, newest=True, limit=1))):
        heads[name] = {"seq": row[0]["seq"], "digest": row[0]["digest"]} if row else None
    making.put(EXPORT, (canonical({
        "case": number, "export": export, "made": at, "by": who, "state": case_["state"],
        "final": case_["state"] == store.CASE_CLOSED, "said": words.ARCHIVE_STATE[case_["state"]], "heads": heads,
        "counts": dict(counts, record=len(record)), "findings_chain": chain, "runs_said": words.ARCHIVE_RUNS_SAID,
        "finding_line_holds": ["tenant", "seq", "at", "kind", "endpoint", "heard", "beat", "detail", "prev"],
        "finding_line_holds_not": ["alarm", "moment"],   # A-5 (F-11)
        "bounds": {"lines": store.CASE_LINES_MOST, "findings": store.CASE_FINDINGS_MOST, "runs": store.CASE_RUNS_MOST,
                   "size": store.CASE_BYTES_MOST, "archive": making.most, "seconds": making.seconds,
                   "chain": store.FINDINGS_RANGE_MOST}}) + "\n").encode("ascii"))
    making.put(ABOUT, words.archive_about().encode("ascii"))
    manifest = "".join("%s  %s\n" % (sha256(making.files[name]), name) for name in sorted(making.files))
    making.put(MANIFEST, manifest.encode("ascii"))
    making.within()
    data = archived(root, making.files)
    if len(data) > making.most:
        raise Past("size", making.most)
    return {"data": data, "name": "raqib2-case-%d-export-%d.zip" % (number, export), "export": export,
            "manifest": sha256(manifest.encode("ascii")), "state": case_["state"], "counts": counts,
            "size": len(data)}


def _collections(s, tenant, number, making):
    """ADR-0021 decision 17, A-14: each collection of the case - its request and words (collections.jsonl), its lines
    exactly as given in one file (collected/N/lines, each line and its end, in the places' order), and its proof
    (collected/N/proof.jsonl): the value before, each line's place, digest and whether it was counted when asked, the
    digests after, and the mark or snapshot it folds to.
    Returns how many; none written where the case holds none."""
    held = s.collections(tenant, number)
    if not held:
        return 0
    rows = []
    for k in held:
        folder, given, after, data = COLLECTED % k["number"], [], None, []
        while True:   # bounded reads, the time judged after each
            got = s.collected(tenant, number, k["number"], after=after, limit=BATCH)
            making.weigh(got)
            making.within()
            for line in got:   # A-14: the lines in one file, each as given and its line's end, in the places' order
                data.append(line["line"] + b"\n")
                given.append({"kind": "line", "place": line["place"], "digest": line["digest"],
                              "counted": bool(line["counted"])})
            if len(got) < BATCH:
                break
            after = got[-1]["place"]
        making.put(folder + COLLECTED_LINES, b"".join(data))
        head = {"kind": "head", "collection": k["number"], "given_from": k["given_from"], "before": k["before"],
                "mark": {"count": k["place_to"], "fold": k["mark_fold"], "is": "a mark" if k["high_at"] else
                         "the snapshot at the asking", "at": k["high_at"]},
                "lines": k["lines"], "digests": k["digests"], "proof": k["proof"],
                # ADR-0022 A-17: beside the proof, why the alarm lines the server holds were not checked (None: checked)
                "alarms_unchecked": store.unchecked_of(k["said"]),
                "alarms_unchecked_said": words.collect_unchecked(store.unchecked_of(k["said"])),
                "rule": words.ARCHIVE_CHAIN_RULE}
        after_ = [{"kind": "after", "digest": d} for d in k["after"].split("\n") if d]
        making.put(folder + PROOF, jsonl([head] + given + after_))
        rows.append({"number": k["number"], "endpoint": k["endpoint"], "asker": k["asker"], "asked": k["asked"],
                     "since": k["since"], "until": k["until"], "bounds": k["bounds"],
                     "reason_sha256": k["reason_digest"], "reason_characters": k["reason_size"], "run": k["run"],
                     "snapshot": k["snapshot"], "snapshot_fold": k["snapshot_fold"], "place_from": k["place_from"],
                     "place_to": k["place_to"], "state": k["state"], "said": k["said"],
                     "said_words": [words.collect_said(w) for w in k["said"]], "proof": k["proof"],
                     "proof_said": words.COLLECT_PROOF.get(k["proof"]), "lines": k["lines"],
                     "not_counted": k["backlog_lines"], "bytes": k["size"], "digests": k["digests"],
                     "begun": k["begun"], "ended": k["ended"], "folder": folder})
    making.put(COLLECTIONS, jsonl(rows))
    return len(held)


def archived(root, files):
    """Decision 4: the files, by name inside the folder root, as one archive in memory - stored, names sorted, one
    date, one system, one mode; each file's bytes let go once written."""
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_STORED, allowZip64=False) as z:
        for name in sorted(files):
            info = zipfile.ZipInfo("%s/%s" % (root, name), date_time=DATE)
            info.compress_type = zipfile.ZIP_STORED
            info.create_system, info.create_version, info.extract_version = SYSTEM, VERSION, VERSION
            info.external_attr = MODE
            z.writestr(info, files.pop(name))
    return buffer.getvalue()
