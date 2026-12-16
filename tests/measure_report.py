"""ADR-0018 decision 10 (P6.1 item 6): the time of each report at about a hundred thousand kept lines of one tenant,
of a refusal at the bound, and of the ninth form's step. Not a test, and not collected by the gate (its name is no
test's): run by hand,

    python tests/measure_report.py --db URL

with engine/ and tests/ on the path, into a database that holds no table (a SQLite file is made where it is not there,
and its customers' folder beside it: both are the measurer's to remove; any other is emptied of the store's tables
after, and each customer's database, made with the tests' own prefix, is dropped). ADR-0023 (P10.6, K-8 q-7): the store
given is an installation's directory, and each customer's store is reached as the tests reach it (inside a count of
the measure's own), never by the directory's own engine. The lines are the engine's form, made here and put as the store
keeps them, by the store's own tables, over thirty days; two hundred endpoints are heard by the store's own method; the
server's findings and the record are written by the store's own writers of them, chained. Each report is the console's
own (report.made), by day over thirty-one days of the zone Asia/Muscat, the median of three. It prints times in
seconds. ADR-0018 A-7: then the provider's report (report.provider_made) over a week at two hundred customers, each
with five endpoints, two hundred kept lines, ten findings and twenty lines of the record, the median of three.

    python tests/measure_report.py --db URL --customers-only

times the provider's report alone."""

import argparse
import statistics
import sys
import time

from raqib import event

import server_fixtures as fx
from raqib2.server import report, store, words

LINES, ENDPOINTS, FINDINGS, RECORD = 100000, 200, 5000, 10000
BEGIN = store.millis("2026-10-29T00:00:00.000Z")
DAYS = 30


def line(i):
    obj = {"schema": event.SCHEMA, "id": "run-1:%d" % (i + 1), "n": i + 1, "time": "2026-11-28T10:00:00.000Z",
           "kind": "finding", "about": "finding:%d" % (i + 1), "rev": 1,
           "severity": ("high", "medium", "low")[i % 3], "alarm": True, "summary": "a made-up finding %d" % i,
           "rule": {"id": "MADE-RULE-%d" % (i % 50), "attack": [["T1059"], ["T1003", "T1059.001"], []][i % 3]},
           "subject": {"image": "program-%d" % (i % 300)}, "watch": {"run": "run-1", "host": "host.example", "beat": 60}}
    return event.line(obj).encode("ascii")


def fill(s, tenant, say):
    begun = time.perf_counter()
    names = ["endpoint-%03d.example" % k for k in range(ENDPOINTS)]
    for name in names:
        s.endpoint_heard(tenant, name, fx.ENGINE_VERSION, "p-1", [], store._instant_text(BEGIN))
    with s._engine.begin() as c:
        for start in range(0, LINES, 1000):
            rows, fields = [], []
            for i in range(start, min(LINES, start + 1000)):
                raw, name = line(i), names[i % ENDPOINTS]
                received = store._instant_text(BEGIN + i * (DAYS * store.DAY // LINES))
                rows.append({"tenant": tenant, "seq": i + 1, "endpoint_key": store.name_key(name), "endpoint": name,
                             "run_key": store.run_key("host.example", "run-1"), "host": "host.example", "run": "run-1",
                             "n": i + 1, "kind": "finding", "alarm": 1, "digest": event.digest(raw), "prev": None,
                             "after": None, "broken": None, "reason": None, "line": raw, "received": received})
                fields.append(store._fields(tenant, i + 1, raw))
            c.execute(store.insert(store.EVENTS), rows)
            c.execute(store.insert(store.EVENT_FIELDS), fields)
    with s._engine.begin() as c:
        s._lock(c, tenant)
        for k in range(FINDINGS):
            at = store._instant_text(BEGIN + k * (DAYS * store.DAY // FINDINGS))
            if k % 2:
                store.Store._finding(c, tenant, store.GAP, names[k % ENDPOINTS], at, detail="a made-up gap %d" % k)
            else:
                store.Store._finding(c, tenant, store.SILENT, names[k % ENDPOINTS], at, heard=at, beat=60)
        for k in range(RECORD):
            store.Store._record_entry(c, tenant, "measurer", "signed in", store._instant_text(
                BEGIN + k * (DAYS * store.DAY // RECORD)))
    say("filled %d lines, %d endpoints, %d findings and %d lines of the record in %.1f s" % (
        LINES, ENDPOINTS, FINDINGS, RECORD, time.perf_counter() - begun))


CUSTOMERS, CUSTOMER_LINES = 200, 200


def customers(s, say):
    """A-7: two hundred customers, each its own tenant, filled by the store's own tables and writers - each in its own
    store (ADR-0023), reached inside a count of the measure's own."""
    begun = time.perf_counter()
    for k in range(CUSTOMERS):
        tenant = store.new_tenant_id()
        s.tenant_add(tenant, "Customer %03d" % k, "2026-10-28T00:00:00.000Z")
        names = ["endpoint-%d.example" % e for e in range(5)]
        for name in names:
            s.endpoint_heard(tenant, name, fx.ENGINE_VERSION, "p-1", [], "2026-11-22T00:00:00.000Z")
        own = fx.store_of(s, tenant)
        with own._engine.begin() as c:
            rows, fields = [], []
            for i in range(CUSTOMER_LINES):
                raw, name = line(i), names[i % 5]
                rows.append({"tenant": tenant, "seq": i + 1, "endpoint_key": store.name_key(name), "endpoint": name,
                             "run_key": store.run_key("host.example", "run-1"), "host": "host.example", "run": "run-1",
                             "n": i + 1, "kind": "finding", "alarm": 1, "digest": event.digest(raw), "prev": None,
                             "after": None, "broken": None, "reason": None, "line": raw,
                             "received": store._instant_text(store.millis("2026-11-22T00:00:00.000Z") + i * 60000)})
                fields.append(store._fields(tenant, i + 1, raw))
            c.execute(store.insert(store.EVENTS), rows)
            c.execute(store.insert(store.EVENT_FIELDS), fields)
        with own._engine.begin() as c:
            own._lock(c, tenant)
            for j in range(10):
                store.Store._finding(c, tenant, store.GAP, names[j % 5], "2026-11-23T00:00:%02d.000Z" % j, detail="g")
            for j in range(20):
                store.Store._record_entry(c, tenant, "measurer", "signed in", "2026-11-23T01:00:%02d.000Z" % j)
    say("filled %d customers, each of 5 endpoints, %d lines, 10 findings, 20 lines of the record, in %.1f s" % (
        CUSTOMERS, CUSTOMER_LINES, time.perf_counter() - begun))


def timed(work):
    times = []
    for _ in range(3):
        begun = time.perf_counter()
        work()
        times.append(time.perf_counter() - begun)
    return statistics.median(times), times


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--db", required=True)
    parser.add_argument("--customers-only", action="store_true")
    args = parser.parse_args(argv)
    made = []
    if store.kind(args.db) != "sqlite":
        fx.refuse_held(args.db)
        store.TESTS_MADE = fx.database_maker(args.db, made)   # ADR-0023: each customer's database, the tests' prefix
    try:
        return measured(args)
    finally:
        if store.kind(args.db) != "sqlite":
            fx.drop(args.db)
            fx.databases_dropped(args.db, made)
            store.TESTS_MADE = None


def measured(args):
    if args.customers_only:
        s = store.open(args.db)
        try:
            customers(s, print)
            now = store.millis("2026-11-28T12:00:00.000Z")
            span = report.provider_span("week", "2026-11-25", "", "", "Asia/Muscat", 6, now)
            at = "2026-11-28T12:00:00.000Z"

            def daily(customer):   # M-3: as the console gives it (web.py): each customer's day's line in its own read
                s.record_daily(customer, "measurer@provider", words.record_provider_read("measurer", span.said()), at,
                               words.PROVIDER_READ)
            median, times = timed(lambda: report.provider_made(s, span, now, "measurer@provider", at, daily=daily))
            got = report.provider_made(s, span, now, "measurer@provider", at, daily=daily)
            print("database: %s; the provider's report over a week at %d customers (%d read), as the console makes "
                  "it - with its day's lines (written at the first of the three, found at the others): %.2f s "
                  "(median of three: %s)" % (store.kind(args.db), CUSTOMERS, len(got["read"]), median,
                                             ", ".join("%.2f" % t for t in times)))
        finally:
            s.close()
        return 0
    s = store.open(args.db)
    try:
        tenant = store.new_tenant_id()
        s.tenant_add(tenant, "Measured organisation", "2026-10-28T00:00:00.000Z")
        fill(fx.store_of(s, tenant), tenant, print)   # its own store (ADR-0023)
        now = store.millis("2026-11-28T12:00:00.000Z")
        span = report.span_of("day", "2026-10-29", "2026-11-28", "Asia/Muscat", 6, now)
        print("database: %s; a span of %d days by day, %d pieces" % (store.kind(args.db), 31, len(span.pieces)))
        for kind in report.KINDS:
            median, times = timed(lambda: report.made(s, tenant, kind, span, now, "o", "measurer", "x"))
            print("report %s: %.2f s (median of three: %s)" % (kind, median, ", ".join("%.2f" % t for t in times)))
        whole = report.span_of("period", "2026-10-29", "2026-11-28", "Asia/Muscat", 6, now)
        median, times = timed(lambda: report.file_of(report.made(s, tenant, "alarms", whole, now, "o", "m", "x")))
        print("report alarms as one period, and its file: %.2f s (%s)" % (median, ", ".join("%.2f" % t for t in times)))
        report.LINES_MOST = LINES - 1

        def refused():
            try:
                report.made(s, tenant, "alarms", span, now, "o", "measurer", "x")
            except report.Past:
                return
            raise AssertionError("not refused")
        median, times = timed(refused)
        print("a refusal at the bound (%d lines, the bound %d): %.2f s (%s)" % (
            LINES, report.LINES_MOST, median, ", ".join("%.2f" % t for t in times)))
    finally:
        s.close()
    fx.older(args.db, 8)
    begun = time.perf_counter()
    said = fx.moved(args.db)
    print("the ninth form's step on this store: %.2f s %r" % (time.perf_counter() - begun, said))
    return 0


if __name__ == "__main__":
    sys.exit(main())
