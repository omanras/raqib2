"""ADR-0016 decision 10 (P5.1 item 6): the times of an endpoint's timeline and of the search at about a hundred
thousand kept lines of one tenant. Not a test, and not collected by the gate (its name is no test's): run by hand,

    python tests/measure_investigation.py --db URL [--lines 100000]

with engine/ and tests/ on the path, into a database that holds no table (a SQLite file is made where it is not
there; any other is emptied of the store's tables after). The lines are the engine's form, made here, and put as the
store keeps them - each with the five things its one reader takes (store._fields) - in batches, by the store's own
tables, so that a hundred thousand are put in minutes and not hours; the reads measured are the store's own methods.
What it prints is times, in milliseconds, the median of five of each, and the counts read."""

import argparse
import datetime
import statistics
import sys
import time

from raqib import event

import server_fixtures as fx
from raqib2.server import store

ENDPOINTS, RULES, PROGRAMS = 50, 20, 30
TECHNIQUES = (["T1059", "T1059.001"], ["T1003"], ["T1071"], [], ["T1562", "T1059.004"])
SECONDS = 7 * 24 * 3600   # the lines are received over seven days


def at(second):
    return store.millis("2026-11-01T00:00:00.000Z") + second * 1000


def written(ms):
    moment = datetime.datetime(1970, 1, 1, tzinfo=datetime.timezone.utc) + datetime.timedelta(milliseconds=ms)
    return moment.strftime("%Y-%m-%dT%H:%M:%S.") + "%03dZ" % (moment.microsecond // 1000)


def line(i, endpoint, received_ms):
    obj = {"schema": event.SCHEMA, "id": "run-%d:%d" % (endpoint, i), "n": i + 1, "time": written(received_ms - 500),
           "kind": "finding", "about": "finding:%d" % (i + 1), "rev": 1, "severity": ("high", "medium", "low")[i % 3],
           "alarm": True, "summary": "a made-up finding %d of rule %d%s" % (i, i % RULES, " rare words" if i % 5000 == 7
                                                                             else ""),
           "rule": {"id": "MADE-RULE-%d" % (i % RULES), "attack": TECHNIQUES[i % len(TECHNIQUES)]},
           "subject": {"image": "program-%d" % (i % PROGRAMS), "pid": 100 + i % 1000},
           "evidence": {"round": i}, "watch": {"run": "run-%d" % endpoint, "host": "host-%d.example" % endpoint,
                                               "beat": 60}}
    return event.line(obj).encode("ascii")


def fill(s, tenant, count, say):
    for e in range(ENDPOINTS):
        s.endpoint_heard(tenant, "endpoint-%d.example" % e, fx.ENGINE_VERSION, "p-1", [], written(at(0)))
    begun = time.perf_counter()
    with s._engine.begin() as c:
        rows, fields = [], []
        for i in range(count):
            e = i % ENDPOINTS
            received = at(i * SECONDS // count)
            raw = line(i, e, received)
            name = "endpoint-%d.example" % e
            rows.append({"tenant": tenant, "seq": i + 1, "endpoint_key": store.name_key(name), "endpoint": name,
                         "run_key": store.run_key("host-%d.example" % e, "run-%d" % e), "host": "host-%d.example" % e,
                         "run": "run-%d" % e, "n": i + 1, "kind": "finding", "alarm": 1, "digest": event.digest(raw),
                         "prev": None, "after": None, "broken": None, "reason": None, "line": raw,
                         "received": written(received)})
            fields.append(store._fields(tenant, i + 1, raw))
            if len(rows) == 2000:
                c.execute(store.insert(store.EVENTS), rows)
                c.execute(store.insert(store.EVENT_FIELDS), fields)
                rows, fields = [], []
        if rows:
            c.execute(store.insert(store.EVENTS), rows)
            c.execute(store.insert(store.EVENT_FIELDS), fields)
        runs = [{"tenant": tenant, "endpoint_key": store.name_key("endpoint-%d.example" % (r % ENDPOINTS)),
                 "run": "sending-%d" % r, "count": 50, "made": at(r * SECONDS // 5000)} for r in range(5000)]
        c.execute(store.insert(store.RUNS), runs)
    say("filled %d lines and 5000 runs of %d endpoints in %.1f s" % (count, ENDPOINTS, time.perf_counter() - begun))
    for k in range(2000):   # the server's own findings, by its own method (a gap each)
        s.gap_add(tenant, "endpoint-%d.example" % (k % ENDPOINTS), "a made-up gap %d" % k,
                  written(at(k * SECONDS // 2000)))


def timed(call):
    times = []
    for _ in range(5):
        begun = time.perf_counter()
        got = call()
        times.append((time.perf_counter() - begun) * 1000)
    return statistics.median(times), got


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--db", required=True)
    parser.add_argument("--lines", type=int, default=100000)
    args = parser.parse_args(argv)
    if store.kind(args.db) != "sqlite":
        fx.refuse_held(args.db)
    s = store.open(args.db)
    try:
        tenant = store.new_tenant_id()
        s.tenant_add(tenant, "Measured organisation", written(at(0)))
        fill(s, tenant, args.lines, print)
        end = written(at(SECONDS))
        day, week, month = written(at(SECONDS - 86400)), written(at(0)), written(at(SECONDS - 31 * 86400 + 1))
        name = "endpoint-7.example"
        cases = [
            ("timeline, one endpoint, the last day", lambda: s.timeline(tenant, name, day, end)),
            ("timeline, one endpoint, seven days", lambda: s.timeline(tenant, name, week, end)),
            ("search, the span alone (31 days)", lambda: s.search_fleet(tenant, month, end)),
            ("search, rule", lambda: s.search_fleet(tenant, month, end, rule="MADE-RULE-3")),
            ("search, technique (a parent)", lambda: s.search_fleet(tenant, month, end, technique="T1059")),
            ("search, program", lambda: s.search_fleet(tenant, month, end, program="program-11")),
            ("search, endpoint and level", lambda: s.search_fleet(tenant, month, end, endpoint=name, level="low")),
            ("search, words found rarely (reads to its bound)", lambda: s.search_fleet(tenant, month, end,
                                                                                         words="rare words")),
            ("search, a server's kind", lambda: s.search_fleet(tenant, month, end, kind=store.GAP)),
            ("search, a rule none holds", lambda: s.search_fleet(tenant, month, end, rule="NO-SUCH-RULE")),
        ]
        print("database: %s; lines: %d" % (store.kind(args.db), args.lines))
        for title, call in cases:
            ms, got = timed(call)
            if "lines" in got and "runs" in got:
                counts = "lines %d, findings %d, runs %d; bounded %s" % (
                    len(got["lines"]), len(got["findings"]), len(got["runs"]),
                    ",".join(k for k, v in got["bounded"].items() if v) or "none")
            else:
                counts = "rows %d, read %d, bounded %s" % (len(got["rows"]), got["read"], got["bounded"])
            print("%-50s %9.1f ms   (%s)" % (title, ms, counts))
    finally:
        s.close()
        if store.kind(args.db) != "sqlite":
            fx.drop(args.db)
    return 0


if __name__ == "__main__":
    sys.exit(main())
