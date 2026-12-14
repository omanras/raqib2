"""ADR-0021 (P8.1, "Measured and not measured"): the times of the collection on request - finding a place in an engine's
file of a million lines (the fold before it, as the agent works it out from the file's start), the marks' cost on the
taking-in (take_run with and without them), and an export of a case at its bound of bytes with collections. Not a
test, and not collected by the gate (its name is no test's): run by hand,

    python tests/measure_collect.py --db URL [--lines N]

with engine/ and tests/ on the path, into a database that holds no table (a SQLite file is made where it is not
there; any other is emptied of the store's tables after). It prints times in seconds and bytes."""

import argparse
import os
import statistics
import sys
import tempfile
import time

from raqib import event

import server_fixtures as fx
from raqib2 import agent, collection
from raqib2.server import case, store

AT = "2026-11-28T10:00:00.000Z"


def quiet(i, prev):
    obj = {"schema": event.SCHEMA, "id": "run-1:%d" % (i + 1), "n": i + 1, "time": AT, "kind": "note",
           "about": "note:%d" % (i + 1), "rev": 1, "severity": "info", "alarm": False, "summary": "a quiet line %d" % i,
           "watch": {"run": "run-1", "host": "host.example", "beat": 60}, "prev": prev}
    return event.line(obj).encode("ascii")


def place_in_file(lines, folder):
    path = os.path.join(folder, "events.jsonl")
    prev = "first"
    with open(path, "wb") as handle:
        for i in range(lines):
            raw = quiet(i, prev)
            prev = event.digest(raw)
            handle.write(raw + b"\n")
    with open(path, "rb") as handle:
        begun = time.perf_counter()
        reader = collection.Lines(handle, 0, agent.Agent.collect_digest, agent.LINE_MOST)
        value, place = "first", 0
        while place < lines:
            got = reader.next()
            value, place = collection.fold(value, got[1]), place + 1
        took = time.perf_counter() - begun
    return took, os.path.getsize(path)


def marks_cost(url, lines):
    times = {}
    for kind, marking in (("without marks", False), ("with marks", True)):
        fx.drop(url) if not url.startswith("sqlite") else None
        with store.make(url) as s:
            tenant = store.new_tenant_id()
            s.tenant_add(tenant, "an organisation", AT)
            s.endpoint_heard(tenant, "endpoint.example", fx.ENGINE_VERSION, "p-1", [], AT)
            real = store.Store.__dict__["_mark"]
            if not marking:
                store.Store._mark = staticmethod(lambda *a, **k: None)
            try:
                prev, begun = "first", time.perf_counter()
                for i in range(lines):
                    raw = quiet(i, prev)
                    prev = event.digest(raw)
                    s.take_run(tenant, "endpoint.example", "run", i, None, AT, counted=agent.digest_entry(raw))
                times[kind] = (time.perf_counter() - begun) / lines
            finally:
                store.Store._mark = real
        if url.startswith("sqlite"):
            os.remove(url.split("///", 1)[1])
    return times


def flood(url, lines):
    """ADR-0021 A-17 (G-1): the taking-in of counted lines alone, and beside a flood of wrong tries of a held reading
    token's id (from many sources, at once) - seconds a line, and the tries made meanwhile."""
    import threading
    import test_reading as tr
    from raqib2.server import web
    out = {}
    for kind in ("alone", "beside a flood"):
        if not url.startswith("sqlite"):
            fx.drop(url)
        elif os.path.exists(url.split("///", 1)[1]):
            os.remove(url.split("///", 1)[1])
        with store.make(url) as s:
            tenant = store.new_tenant_id()
            s.tenant_add(tenant, "an organisation", AT)
            s.endpoint_heard(tenant, "endpoint.example", fx.ENGINE_VERSION, "p-1", [], AT)
            token, _id = tr.made_token(s, tenant)
            wrong = token[:-6] + ("ZZZZZZ" if not token.endswith("ZZZZZZ") else "YYYYYY")
            application = web.app(s, origin=tr.HTTPS, factor_key=tr.FACTOR_KEY)
            stop, tries = threading.Event(), [0]

            def hammer(n):
                c = tr.api_client(application)
                while not stop.is_set():
                    c.post("/api/read/v1/alarms", content="{}", headers=dict(tr.bearer(wrong), **{
                        "x-forwarded-for": "198.51.100.%d" % (1 + (tries[0] + n) % 250)}))
                    tries[0] += 1
            threads = [threading.Thread(target=hammer, args=(n,)) for n in range(4)] if kind != "alone" else []
            for t in threads:
                t.start()
            try:
                prev, begun = "first", time.perf_counter()
                for i in range(lines):
                    raw = quiet(i, prev)
                    prev = event.digest(raw)
                    s.take_run(tenant, "endpoint.example", "run", i, None, AT, counted=agent.digest_entry(raw))
                out[kind] = ((time.perf_counter() - begun) / lines, tries[0])
            finally:
                stop.set()
                for t in threads:
                    t.join(60)
    return out


def export_at_bound(url):
    if not url.startswith("sqlite"):
        fx.drop(url)
    elif os.path.exists(url.split("///", 1)[1]):
        os.remove(url.split("///", 1)[1])
    with store.make(url) as s:
        tenant = store.new_tenant_id()
        s.tenant_add(tenant, "an organisation", AT)
        s.endpoint_heard(tenant, "endpoint.example", fx.ENGINE_VERSION, "p-1", [], AT)
        s.take_run(tenant, "endpoint.example", "run", 0, b"not an event", "2026-11-28T08:00:00.000Z")
        s.collection_heard(tenant, "endpoint.example", True, AT, lambda *a: "said")
        number = s.case_make(tenant, "a case", AT, "admin", lambda n: "made")
        line = b"x" * 16000
        given = 0
        for k in range(store.COLLECTIONS_MOST):   # A-14: asked until the case's bound refuses the next
            id = "%032x" % (k + 1)
            try:
                row = s.collection_ask(tenant, number, "endpoint.example", "2026-11-28T09:00:00.000Z", AT, AT,
                                       "admin", "a reason here", id, lambda *a: "said")
            except store.Bound:
                break
            parts = min(row["bounds"]["bytes"] // (60 * len(line)), store.COLLECT_BYTES_MOST // len(line) // 60)
            for p in range(parts):
                s.collection_part(tenant, "endpoint.example", id, p + 1, {"kind": 2, "places": list(
                    range(1 + 60 * p, 61 + 60 * p)), "lines": [line] * 60, "digest": None}, AT, lambda *a: "said")
                given += 60
            s.collection_part(tenant, "endpoint.example", id, parts + 1, {"kind": 3, "said": [], "digest": None}, AT,
                              lambda *a: "said")
        size = sum(k["size"] for k in s.collections(tenant, number))
        took = []
        for _ in range(3):
            begun = time.perf_counter()
            got = case.made(s, tenant, number, "admin", AT)
            took.append(time.perf_counter() - begun)
        return statistics.median(took), got["size"], given, size


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--db")
    parser.add_argument("--lines", type=int, default=1000000)
    parser.add_argument("--marks", type=int, default=3000)
    args = parser.parse_args(argv)
    with tempfile.TemporaryDirectory() as folder:
        url = args.db or "sqlite:///" + os.path.join(folder, "store.db")
        took, size = place_in_file(args.lines, folder)
        print("finding a place: %d lines (%d bytes) folded from the file's start in %.2f s" % (args.lines, size, took))
        for kind, each in marks_cost(url, args.marks).items():
            print("the taking-in of a line counted, %s: %.2f ms a line (%d lines)" % (kind, each * 1000, args.marks))
        for kind, (each, tries) in flood(url, args.marks).items():
            print("the taking-in of a line counted, %s: %.2f ms a line (%d lines; %d wrong tries meanwhile)" % (
                kind, each * 1000, args.marks, tries))
        took, size, given, collected = export_at_bound(url)
        print("an export of a case with %d collected lines, %d bytes of them: %.2f s, %d bytes" % (
            given, collected, took, size))
        if not url.startswith("sqlite"):
            fx.drop(url)
    return 0


if __name__ == "__main__":
    sys.exit(main())
