"""ADR-0017 decision 13 (P5.2 item 6): the time and the bytes of a case's export at a case's bounds - 2000 kept lines
of 48 MiB together, 2000 findings of the server's own, 500 runs - and the verifier's time over the archive. Not a
test, and not collected by the gate (its name is no test's): run by hand,

    python tests/measure_case.py --db URL

with engine/ and tests/ on the path, into a database that holds no table (a SQLite file is made where it is not
there; any other is emptied of the store's tables after). The lines are the engine's form, made here and put as the
store keeps them, by the store's own tables; the findings are written by the store's own writer of them, chained; the
case is made and added to by the store's own methods; the export is the console's own (case.made), measured whole,
the median of three, and the verifier is the product's own. It prints times in seconds and bytes."""

import argparse
import io
import statistics
import sys
import tempfile
import time
import zipfile

from raqib import event

import server_fixtures as fx
from raqib2 import verify
from raqib2.server import case, store

LINES, FINDINGS, RUNS = store.CASE_LINES_MOST, store.CASE_FINDINGS_MOST, store.CASE_RUNS_MOST
LINE_BYTES = store.CASE_BYTES_MOST // LINES - 64   # each line, so that the case's lines reach its bound of bytes
AT = "2026-11-28T10:00:00.000Z"


def line(i):
    obj = {"schema": event.SCHEMA, "id": "run-1:%d" % (i + 1), "n": i + 1, "time": AT, "kind": "finding",
           "about": "finding:%d" % (i + 1), "rev": 1, "severity": "high", "alarm": True, "summary": "",
           "rule": {"id": "MADE-RULE-%d" % (i % 20), "attack": ["T1059"]}, "subject": {"image": "program"},
           "watch": {"run": "run-1", "host": "host.example", "beat": 60}}
    raw = event.line(obj).encode("ascii")
    obj["summary"] = "a made-up finding " + "x" * (LINE_BYTES - len(raw) - 18)
    return event.line(obj).encode("ascii")


def fill(s, tenant, say):
    name = "endpoint.example"
    s.endpoint_heard(tenant, name, fx.ENGINE_VERSION, "p-1", [], AT)
    begun = time.perf_counter()
    with s._engine.begin() as c:
        for start in range(0, LINES, 100):
            rows, fields = [], []
            for i in range(start, min(LINES, start + 100)):
                raw = line(i)
                rows.append({"tenant": tenant, "seq": i + 1, "endpoint_key": store.name_key(name), "endpoint": name,
                             "run_key": store.run_key("host.example", "run-1"), "host": "host.example", "run": "run-1",
                             "n": i + 1, "kind": "finding", "alarm": 1, "digest": event.digest(raw), "prev": None,
                             "after": None, "broken": None, "reason": None, "line": raw, "received": AT})
                fields.append(store._fields(tenant, i + 1, raw))
            c.execute(store.insert(store.EVENTS), rows)
            c.execute(store.insert(store.EVENT_FIELDS), fields)
        c.execute(store.insert(store.RUNS), [{"tenant": tenant, "endpoint_key": store.name_key(name),
                                              "run": "sending-%d" % r, "count": 4 * LINES, "made": r}
                                             for r in range(RUNS)])
        c.execute(store.insert(store.RUN_VALUES), [{"tenant": tenant, "endpoint_key": store.name_key(name),
                                                    "run": "sending-%d" % r, "whole": LINES, "chain": "ab" * 32}
                                                   for r in range(RUNS)])
    with s._engine.begin() as c:
        s._lock(c, tenant)
        for k in range(FINDINGS):
            store.Store._finding(c, tenant, store.GAP, name, AT, detail="a made-up gap %d" % k)
    say("filled %d lines (%d bytes), %d findings and %d runs in %.1f s" % (
        LINES, LINES * LINE_BYTES, FINDINGS, RUNS,
        time.perf_counter() - begun))
    number = s.case_make(tenant, "Measured case", AT, "measurer", lambda n: "made")
    begun = time.perf_counter()
    for start in range(0, LINES, store.CASE_ADD_MOST):
        s.case_add(tenant, number, AT, "measurer", lambda g: "added", lines=list(range(
            start + 1, min(LINES, start + store.CASE_ADD_MOST) + 1)), findings=list(range(
            start + 1, min(FINDINGS, start + store.CASE_ADD_MOST) + 1)))
    s.case_add(tenant, number, AT, "measurer", lambda g: "added", runs=[(name, "sending-%d" % r)
                                                                       for r in range(RUNS)])
    say("added to the case in %.1f s: %r" % (time.perf_counter() - begun, {
        k: v for k, v in s.case(tenant, number).items() if k in ("lines", "findings", "runs", "size")}))
    return number


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--db", required=True)
    args = parser.parse_args(argv)
    if store.kind(args.db) != "sqlite":
        fx.refuse_held(args.db)
    s = store.open(args.db)
    try:
        tenant = store.new_tenant_id()
        s.tenant_add(tenant, "Measured organisation", AT)
        number = fill(s, tenant, print)
        times, got = [], None
        for _ in range(3):
            begun = time.perf_counter()
            got = case.made(s, tenant, number, "measurer", AT)
            times.append(time.perf_counter() - begun)
        print("database: %s; the export at the case's bounds: %.2f s (median of three: %s); the archive %d bytes "
              "(%.1f MiB; its bound %d MiB); files %d" % (
                  store.kind(args.db), statistics.median(times), ", ".join("%.2f" % t for t in times), got["size"],
                  got["size"] / 1048576.0, case.ARCHIVE_MOST // 1048576, len(zipfile.ZipFile(io.BytesIO(
                      got["data"])).infolist())))
        with tempfile.NamedTemporaryFile(suffix=".zip") as handle:
            handle.write(got["data"])
            handle.flush()
            begun = time.perf_counter()
            code = verify.verify(handle.name, say=lambda x: None)
            print("the verifier over it: %.2f s, exit %d" % (time.perf_counter() - begun, code))
    finally:
        s.close()
        if store.kind(args.db) != "sqlite":
            fx.drop(args.db)
    return 0


if __name__ == "__main__":
    sys.exit(main())
