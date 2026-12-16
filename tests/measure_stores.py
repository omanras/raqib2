"""ADR-0023 Amendments J, K and L (P10.4, made again in P10.6): the measures of each customer's store its own, J-2's (1)
to (8), with K-1 and L-2's. Not a test, and not collected by the gate (its name is no test's): run by hand, one measure
at a time,

    python tests/measure_stores.py MEASURE --db URL --work FOLDER [--runs N] [--counts 1,50,200] [--lines 100000]
                                   [--customers 50] [--slow 1,10,20,50] [--pragma memory|default]

with the tree, engine/ and tests/ on the path. MEASURE is one of ingest, master, split, reports, bounds, policy, acts,
connection. --work: a folder of the measurer's; the measure makes one folder of its own in it (its name begins with the
tests' prefix, server_fixtures.MADE_PREFIX), puts every file it makes there, and removes that folder whole at its end -
nothing else under --work is read, cleared or removed. --db: on SQLite its kind alone is read (the measure's store is a
file in its own folder, with its customers' folders beside it, all removed with the folder); on a database server a
database that holds no table - each customer's database is made beside it with the tests' own prefix and dropped after,
and the store's tables of the database given are dropped after (each database of that prefix found after is said). What
it prints is times (milliseconds or seconds, as said), the median and the spread, peak memory where asked, and the
versions of Python, SQLAlchemy, the SQLite library or the database server and its driver. The lines are made by the
engine's own writer (server_fixtures.written_run) or as tests/measure_report.py makes them; the requests go through the
console's whole app in process (starlette's test client: no TLS, no socket). The tests' run (J-2's ninth) is pytest's own
--durations, read by hand; it is not here."""

import argparse
import base64
import contextlib
import io
import json
import os
import resource
import shutil
import statistics
import subprocess
import sys
import tempfile
import threading
import time
import types

from starlette.testclient import TestClient

import measure_report as mr
import server_fixtures as fx
from raqib2.server import apart, policy, removal, report, store, web, words

HERE = os.path.dirname(os.path.abspath(__file__))
BEGIN = "2026-12-15T00:00:00.000Z"   # the measure's own time of its sweeps (no clock is read by the store's sweep)


# --- the measure's own: its databases, its numbers, its memory -----------------------------------------------------

class Rig:
    """K-9 (S-8): the measure's own. A folder made by the measure itself under --work (the tests' prefix in its name),
    every file of the measure in it, removed whole at close(); nothing else of --work touched. On SQLite the measure's
    store is a file in that folder (the URL given is read for its kind alone). On a server: the database given refused
    unless it holds no table, each customer's database made with the tests' exact prefix, and all of them dropped at
    clear() and close(), the given database's store tables with them."""

    def __init__(self, url, work):
        if not os.path.isdir(work):
            raise SystemExit("--work: %s is not a folder" % work)
        self.server, self.made = store.kind(url) != "sqlite", []
        if self.server:
            fx.refuse_held(url)
        self.folder = tempfile.mkdtemp(prefix=fx.MADE_PREFIX + "measure-", dir=work)
        os.chmod(self.folder, 0o700)
        self.stores = os.path.join(self.folder, "the-store")   # on SQLite the installation's state: its store and
        os.mkdir(self.stores, 0o700)                              # its customers' folders (an export lies outside it)
        self.url = url if self.server else "sqlite:///" + os.path.join(self.stores, "store.db")
        if self.server:
            store.TESTS_MADE = fx.database_maker(url, self.made)

    def clear(self):
        """The stores made so far removed: on SQLite the store's file, its side files and its customers' folders (each
        in the measure's own folder, its name beginning with the store's), on a server every database made dropped."""
        if not self.server:
            for name in os.listdir(self.stores):
                if name.startswith("store.db"):
                    path = os.path.join(self.stores, name)
                    shutil.rmtree(path) if os.path.isdir(path) else os.remove(path)
            return
        fx.drop(self.url)
        fx.databases_dropped(self.url, self.made)
        del self.made[:]

    def close(self):
        try:
            self.clear()
        finally:
            shutil.rmtree(self.folder, ignore_errors=True)
            store.TESTS_MADE = None
        print("the measure's folder removed: %s" % (not os.path.exists(self.folder)))
        if self.server:
            engine = fx.server_engine(self.url)
            try:
                with engine.connect() as c:
                    left = c.exec_driver_sql("SELECT count(*) FROM pg_database WHERE left(datname, %d) = '%s'" % (
                        len(fx.MADE_PREFIX), fx.MADE_PREFIX)).scalar()
            finally:
                engine.dispose()
            print("databases of the tests' prefix on the server after: %d" % left)


class Clock:
    """K-1 (M-1): the sweep's time, always later than every use stamped before it (a use is stamped with the time of
    the last sweep), so that every engine is closed by it; a sweep that leaves one open or taken out is a fault."""

    def __init__(self):
        self.at = store.millis(BEGIN)

    def cold(self, s, most=60):
        """Swept again, a second apart and at most most seconds, while an engine taken out still has a call running
        (a read past its deadline or cut by the whole bound is not stopped: K-2 closes its engine at its end)."""
        for _ in range(most + 1):
            self.at += 2 * store.IDLE_MOST * 1000
            s.sweep(store._instant_text(self.at))
            if not s.opened() and not s.parked():
                return
            time.sleep(1)
        raise RuntimeError("not cold: %d engines open and %d taken out after the sweeps" % (s.opened(), s.parked()))


def versions(url):
    """The versions the numbers were made with (K-9, S-13): read from the libraries' own metadata and from the database
    itself, the library imported by the store alone."""
    from importlib import metadata
    said = ["python %s" % sys.version.split()[0], "SQLAlchemy %s" % metadata.version("sqlalchemy")]
    if store.kind(url) == "sqlite":
        engine = store.create_engine("sqlite://")
        query, name = "SELECT sqlite_version()", "the SQLite library"
    else:
        engine = fx.server_engine(url)
        query, name = "SHOW server_version", "the server: PostgreSQL"
        said.append("the driver: psycopg %s" % metadata.version("psycopg"))
    try:
        with engine.connect() as c:
            said.append("%s %s" % (name, c.exec_driver_sql(query).scalar()))
    finally:
        engine.dispose()
    return "; ".join(said)


def esc(text):
    """A word as the console's page holds it (escaped as the tests read it)."""
    from test_server_web import escaped
    return escaped(text)


def said_ms(times):
    """Times in seconds, said in milliseconds: the median, the least, the 90th part and the most, and how many."""
    ordered = sorted(times)
    tenth = ordered[min(len(ordered) - 1, int(round(0.9 * (len(ordered) - 1))))]
    return "median %.2f ms (least %.2f, p90 %.2f, most %.2f; n=%d)" % (
        statistics.median(ordered) * 1000, ordered[0] * 1000, tenth * 1000, ordered[-1] * 1000, len(ordered))


def said_s(times):
    return "median %.2f s (each: %s)" % (statistics.median(times), ", ".join("%.2f" % t for t in times))


def peak_mib():
    """The process's peak resident memory so far (Linux: ru_maxrss in KiB), in MiB."""
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0


def rss_mib():
    with open("/proc/self/status") as status:
        for line in status:
            if line.startswith("VmRSS:"):
                return int(line.split()[1]) / 1024.0
    return float("nan")


def fds():
    return len(os.listdir("/proc/self/fd"))


def tenant_of(s, name, at="2026-12-15T10:00:00.000Z"):
    tenant = store.new_tenant_id()
    s.tenant_add(tenant, name, at)
    return tenant


def own_of(s, tenant):
    """A customer's own store, taken inside a count of the measure's own (I-1), as the tests take it."""
    return fx.store_of(s, tenant)


def filled_small(s, tenant, lines=200):
    """A customer of five endpoints, lines alarm lines, ten findings and twenty lines of its record, put by the store's
    own tables and writers into its own store (as tests/measure_report.py's customers)."""
    own = own_of(s, tenant)
    names = ["endpoint-%d.example" % e for e in range(5)]
    for name in names:
        s.endpoint_heard(tenant, name, fx.ENGINE_VERSION, "p-1", [], "2026-11-22T00:00:00.000Z")
    with own._engine.begin() as c:
        rows, fields = [], []
        for i in range(lines):
            raw, name = mr.line(i), names[i % 5]
            rows.append({"tenant": tenant, "seq": i + 1, "endpoint_key": store.name_key(name), "endpoint": name,
                         "run_key": store.run_key("host.example", "run-1"), "host": "host.example", "run": "run-1",
                         "n": i + 1, "kind": "finding", "alarm": 1, "digest": mr.event.digest(raw), "prev": None,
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


def filled_large(s, tenant, say):
    """A customer's own store filled as tests/measure_report.py fills one: 100,000 alarm lines over thirty days, two
    hundred endpoints, 5,000 findings and 10,000 lines of its record."""
    mr.fill(own_of(s, tenant), tenant, say)


def child(args, mode, extra=()):
    """A measure's part run in a process of its own, so that its peak memory is its own: the last line it prints is
    its numbers, in JSON."""
    command = [sys.executable, os.path.abspath(__file__), mode, "--db", args.db, "--work", args.work,
               "--runs", str(args.runs), "--lines", str(args.lines)] + list(extra)
    done = subprocess.run(command, capture_output=True, text=True, env=dict(os.environ), timeout=3600)
    if done.returncode != 0:
        raise RuntimeError("the child ended %d: %s" % (done.returncode, done.stderr[-2000:]))
    return json.loads(done.stdout.strip().splitlines()[-1])


# --- (1) the ingest's cost with 1, 50 and 200 customer stores, the engines' table warm and cold ---------------------

def m_ingest(args, rig):
    """K-1 (M-1): every cold request truly cold - the sweep's time never earlier than the last use, the table found
    empty after it, and each request's engine found open or not just before it is sent (said, counted)."""
    from test_stores_p103 import credential
    lines = fx.written_run(os.path.join(args.work, "run.jsonl"), "run-1", "host.example", 2 * args.runs + 3)
    for n in args.counts:
        begun = time.perf_counter()
        s = store.open(rig.url)
        clock = Clock()
        try:
            tenants = [tenant_of(s, "Customer %03d" % k) for k in range(n)]
            creds = [credential(s, t, "c%03d" % k) for k, t in enumerate(tenants)]
            made = time.perf_counter() - begun
            c = TestClient(web.app(s), base_url="https://console.example")
            sent = {k: 0 for k in range(n)}
            found = {"cold": [0, 0], "warm": [0, 0], "again": [0, 0]}   # [found open before, found closed before]

            def post(k, kind):
                i = sent[k]
                if n == 1:   # one endpoint: paced under the API's own rate of one endpoint (api.RATE a second)
                    time.sleep(0.06)
                body = {"run": "run-1", "from": i + 1, "lines": [base64.b64encode(lines[i]).decode("ascii")]}
                found[kind][0 if tenants[k] in s._open else 1] += 1   # the measure's own look at the table
                started = time.perf_counter()
                got = c.post("/api/v1/lines", content=json.dumps(body),
                             headers={"authorization": "Bearer " + creds[k], "content-type": "application/json"})
                took = time.perf_counter() - started
                if got.status_code != 200:
                    raise RuntimeError("the ingest answered %d: %s" % (got.status_code, got.text[:300]))
                sent[k] = i + 1
                return took
            cold, warm, again = [], [], []
            rounds = args.runs if n == 1 else 1
            for _r in range(rounds):   # each round: every engine closed by a sweep later than every use, then cold, warm
                clock.cold(s)
                for k in range(n):
                    cold.append(post(k, "cold"))
                    warm.append(post(k, "warm"))
            if n > 1:   # a pass over every customer again, in the same order: warm where all fit the table
                again = [post(k, "again") for k in range(n)]
            print("ingest, %d customer store(s) (%d made in %.1f s; open at once at most %d): one line a request" % (
                n, n, made, s._open_most))
            print("  cold (its engine closed, the store opened by the request): %s; its engine found open before it "
                  "%d, closed %d" % (said_ms(cold), found["cold"][0], found["cold"][1]))
            print("  warm (its engine open): %s; found open before it %d, closed %d" % (
                said_ms(warm), found["warm"][0], found["warm"][1]))
            if again:
                print("  a pass over all %d again, in order: %s; found open before it %d, closed %d" % (
                    n, said_ms(again), found["again"][0], found["again"][1]))
            print("  engines open after: %d, taken out and not yet closed: %d; process: rss %.0f MiB, open files %d" % (
                s.opened(), s.parked(), rss_mib(), fds()))
        finally:
            s.close()
        rig.clear()


# --- (2) the master page with 50 stores, and with one of them slow; the provider's report beside it -----------------

class Captured:
    def __init__(self):
        self.buffer = io.StringIO()

    def readouterr(self):
        held = self.buffer.getvalue()
        self.buffer.seek(0)
        self.buffer.truncate()
        return types.SimpleNamespace(out=held, err="")


def slowed(name, tenants, seconds):
    """The store's method name made to sleep seconds for the tenants given (a store slow to answer), as the tests make
    one; returns the way back."""
    real = getattr(store.Store, name)

    def slow(self, *a, **kw):
        if (a[0] if a else kw.get("tenant")) in tenants:
            time.sleep(seconds)
        return real(self, *a, **kw)
    setattr(store.Store, name, slow)
    return lambda: setattr(store.Store, name, real)


def page_rows(text):
    """The rows of the master page that say a customer not read, by their words (as the page holds them, escaped)."""
    return {"not reached in its own deadline": text.count(esc(words.customer_not_reached(apart.PAGE_SECONDS))),
            "cut before its read began": text.count(esc(words.customer_cut(apart.WHOLE_SECONDS, False))),
            "cut before its read ended": text.count(esc(words.customer_cut(apart.WHOLE_SECONDS, True))),
            "a read of it runs": text.count(esc(words.CUSTOMER_RUNNING)),
            "eight run late": text.count(esc(words.CUSTOMER_CROWDED))}


def report_rows(made):
    """The rows of the provider's report: how many read, and each other by its words."""
    said = {words.customer_not_reached(apart.REPORT_SECONDS): "not reached in its own deadline",
            words.customer_cut(apart.WHOLE_SECONDS, False, "report"): "cut before its read began",
            words.customer_cut(apart.WHOLE_SECONDS, True, "report"): "cut before its read ended",
            words.CUSTOMER_RUNNING: "a read of it runs", words.CUSTOMER_CROWDED: "eight run late"}
    rows = {"read": len(made["read"])}
    for row in made["tables"][0]["rows"]:
        if row[-1] in said:
            rows[said[row[-1]]] = rows.get(said[row[-1]], 0) + 1
        elif row[-1]:   # said by its first words
            other = "other: %s" % row[-1][:60]
            rows[other] = rows.get(other, 0) + 1
    return rows


def shown(rows):
    return ", ".join("%s %d" % (k, v) for k, v in rows.items() if v) or "every row read"


def m_master(args, rig):
    """(2) and L-2: the master page and the provider's report, none slow warm and cold, then with k stores slow
    (--slow): each page's and report's time and what its rows say, beside the bound on the whole (K-8 q-1)."""
    import test_server_provider as tp
    import test_server_web as tw
    web.now = tw.Clock()
    web.SCRYPT["n"] = 16   # the tests' own: a sign-in's digest made cheap (no page measured here signs in)
    captured = Captured()
    with contextlib.redirect_stdout(captured.buffer):
        p = tp.provider_installation(rig.url, web.now, captured)
    s, op = p["store"], p["op"]
    clock = Clock()
    try:
        alpha = s.tenant_named("Alpha organisation")
        begun = time.perf_counter()
        tenants = [alpha] + [tenant_of(s, "Customer %03d" % k) for k in range(args.customers - 1)]
        for t in tenants:
            filled_small(s, t)
        print("master page and provider's report, %d customers, each 5 endpoints and 200 lines (made in %.1f s); the "
              "page shows %d; each customer by %d s on the page and %d s in the report, %d at once, %d late at most; "
              "the whole bound %d s" % (len(tenants), time.perf_counter() - begun, web.PROVIDER_PAGE,
                                        apart.PAGE_SECONDS, apart.REPORT_SECONDS, apart.AT_ONCE, apart.LATE_MOST,
                                        apart.WHOLE_SECONDS))

        def page():
            started = time.perf_counter()
            got = op.get("/provider")
            took = time.perf_counter() - started
            if got.status_code != 200:
                raise RuntimeError("the master page answered %d" % got.status_code)
            return took, page_rows(got.text)
        now = store.millis("2026-11-28T12:00:00.000Z")
        span = report.provider_span("week", "2026-11-25", "", "", "Asia/Muscat", 6, now)

        days = iter(range(1, 29))

        def made(day=None):   # M-3: as the console makes it (web.py), each customer's day's line in its own read
            at = "2026-12-%02dT10:00:00.000Z" % (day if day is not None else next(days))
            lines = []   # N-4: this report's own count - a read of an earlier report that returns late is not in it

            def daily(customer):
                lines.append(s.record_daily(customer, "op-one", words.record_provider_read("op-one", span.said()), at,
                                            words.PROVIDER_READ))
            started = time.perf_counter()
            got = report.provider_made(s, span, now, "op-one", at, daily=daily)
            took = time.perf_counter() - started
            held = list(lines)   # N-4: counted as the report returned; a line of its own read cut and ended after
            rows = report_rows(got)   # this is counted in no report (said so in the line printed above)
            rows["day's lines written"] = sum(1 for one in held if one)
            rows["day's lines found"] = sum(1 for one in held if not one)
            return took, rows, int(at[8:10])
        print("  the provider's report is made as the console makes it: report.provider_made with daily, each "
              "customer's day's line written in its own read (store.record_daily), under its deadline and the whole "
              "bound; each report below on a day of its own unless said; its day's lines counted in its own reads "
              "alone, as it returned (a read of it cut that ends after is counted in none)")
        page()   # the first, its engines warm after
        warm = [page() for _ in range(args.runs)]
        print("  the page, none slow, warm: %s; rows: %s" % (said_ms([t for t, _r in warm]), shown(warm[-1][1])))
        cold = []
        for _ in range(3):
            clock.cold(s)
            cold.append(page())
        print("  the page, none slow, cold (every engine closed before each): %s; rows: %s" % (
            said_ms([t for t, _r in cold]), "; ".join(shown(r) for _t, r in cold)))
        made()
        warm = [made() for _ in range(3)]
        print("  the provider's report over a week, none slow, warm, day's lines written: %s; rows: %s" % (
            said_s([t for t, _r, _d in warm]), "; ".join(shown(r) for _t, r, _d in warm)))
        again = [made(warm[-1][2]) for _ in range(2)]
        print("  the provider's report over a week, none slow, warm, again on the last one's day (day's lines found): "
              "%s; rows: %s" % (said_s([t for t, _r, _d in again]), "; ".join(shown(r) for _t, r, _d in again)))
        cold = []
        for _ in range(3):
            clock.cold(s)
            cold.append(made())
        print("  the provider's report over a week, none slow, cold, day's lines written: %s; rows: %s" % (
            said_s([t for t, _r, _d in cold]), "; ".join(shown(r) for _t, r, _d in cold)))
        print("  engines open after: %d, taken out and not yet closed: %d, whose close failed: %d" % (
            s.opened(), s.parked(), s.unclosed()))
        for count in [k for k in args.slow if k <= len(tenants)]:   # the first in the page's and the report's order
            slow = set(tenants[1:1 + count]) if count < len(tenants) else set(tenants)   # but one; or every one
            back = slowed("alarms", slow, 5)
            try:
                print("  %d of them sleeping 5 s at each read of the page:" % count)
                for n in range(3):
                    late = len(apart.SHARED.running_late())
                    took, rows = page()
                    print("    page %d: %.2f s; rows: %s (late before it: %d)" % (n + 1, took, shown(rows), late))
            finally:
                back()
            time.sleep(11)   # every slow read ended
            back = slowed("report_measure", slow, 5)
            try:
                print("  %d of them sleeping 5 s at each read of the report (warm; its day's lines written):" % count)
                for n in range(2):
                    late = len(apart.SHARED.running_late())
                    took, rows, _d = made()
                    print("    report %d: %.2f s; rows: %s (late before it: %d)" % (n + 1, took, shown(rows), late))
            finally:
                back()
            time.sleep(11)
    finally:
        s.close()


# --- (3) the split of an organisation with 100,000 alarm lines: time and peak memory --------------------------------

def m_split(args, rig):
    base = child(args, "child-base")
    print("a process that imports the console and opens nothing: peak %.0f MiB" % base["peak"])
    times, peaks = [], []
    for run in range(args.runs):
        with fx.single(rig.url) as old:
            tenant = tenant_of(old, "Measured organisation")
            mr.fill(old, tenant, lambda line: print("  run %d: %s" % (run + 1, line)))
        places = {}
        if rig.server:
            places = {"directory": store.TESTS_MADE(None, "directory"),
                      "measured-organisation": store.TESTS_MADE(tenant, "measured-organisation")}
        got = child(args, "child-split", ["--places", json.dumps(places), "--pragma", args.pragma])
        times.append(got["seconds"])
        peaks.append(got["peak"])
        print("  run %d: the split ended %s in %.1f s, peak %.0f MiB (the process's whole)" % (
            run + 1, got["ended"], got["seconds"], got["peak"]))
        rig.clear()
    print("split of one organisation of %d alarm lines, 200 endpoints, 5,000 findings, 10,000 lines of its record "
          "(temp_store %s): %s; peak %s MiB" % (mr.LINES, args.pragma if not rig.server else "the server's",
                                                said_s(times), ", ".join("%.0f" % p for p in peaks)))


def child_split(args):
    from raqib2.server import copy
    if args.pragma == "default":   # the measure's own comparison: the pragma the product sets, put back to SQLite's own
        store.PRAGMAS["sqlite"] = ("PRAGMA temp_store = DEFAULT",)
    places = json.loads(args.places)
    begun = time.perf_counter()
    ended = copy.split(args.db, lambda line: None, True, places=places)
    print(json.dumps({"seconds": time.perf_counter() - begun, "peak": peak_mib(), "ended": ended}))


def child_base(args):
    print(json.dumps({"peak": peak_mib()}))


# --- (4) the reports at 100,000 lines with temp_store in memory: time and peak memory -------------------------------

def m_reports(args, rig):
    s = store.open(rig.url)
    try:
        tenant = tenant_of(s, "Measured organisation")
        filled_large(s, tenant, lambda line: print("  " + line))
    finally:
        s.close()
    for pragma in ("memory", "default") if not rig.server else ("server",):
        got = child(args, "child-reports", ["--tenant", tenant, "--pragma", pragma])
        print("reports at %d lines, temp_store %s: opened, peak %.0f MiB" % (mr.LINES, pragma, got["opened"]))
        for kind, times, peak in got["kinds"]:
            print("  report %-10s by day over 31 days: %s; peak after %.0f MiB" % (kind, said_s(times), peak))
        print("  alarms as one period, and its file: %s; peak after %.0f MiB" % (said_s(got["file"][0]),
                                                                                 got["file"][1]))


def child_reports(args):
    if args.pragma == "default":   # the measure's own comparison: the pragma the product sets, put back to SQLite's own
        store.PRAGMAS["sqlite"] = ("PRAGMA temp_store = DEFAULT",)
    s = store.open(args.db)
    try:
        opened = peak_mib()
        now = store.millis("2026-11-28T12:00:00.000Z")
        span = report.span_of("day", "2026-10-29", "2026-11-28", "Asia/Muscat", 6, now)
        kinds = []
        for kind in report.KINDS:
            times = []
            for _ in range(args.runs):
                begun = time.perf_counter()
                report.made(s, args.tenant, kind, span, now, "o", "measurer", "x")
                times.append(time.perf_counter() - begun)
            kinds.append((kind, times, peak_mib()))
        whole = report.span_of("period", "2026-10-29", "2026-11-28", "Asia/Muscat", 6, now)
        times = []
        for _ in range(args.runs):
            begun = time.perf_counter()
            report.file_of(report.made(s, args.tenant, "alarms", whole, now, "o", "m", "x"))
            times.append(time.perf_counter() - begun)
        print(json.dumps({"opened": opened, "kinds": kinds, "file": [times, peak_mib()]}))
    finally:
        s.close()


# --- (5) the bounds chosen (A-2, A-4, decision 6, C-13) beside what the rig shows ----------------------------------

def held_at_checkout(engine, gate, holding):
    """Each connection the engine's pool gives is held, inside the product's own call, until gate is set."""
    def checkout(*_a):
        holding.append(1)
        gate.wait(30)
    store.sa_event.listen(engine, "checkout", checkout)   # the library reached through the store alone
    return lambda: store.sa_event.remove(engine, "checkout", checkout)


def at_once(s, tenants, each, gate, settle=1.0):
    """each(tenant) run in a thread for every tenant given, all at once; the answers (ok, busy, or a fault's kind)
    and the seconds each took; the gate set after settle seconds and the open files counted then."""
    got, seen = [], {}

    def one(t):
        begun = time.perf_counter()
        try:
            each(t)
            got.append(("ok", time.perf_counter() - begun))
        except store.Busy:
            got.append(("busy", time.perf_counter() - begun))
        except Exception as exc:   # said by its kind
            got.append((type(exc).__name__, time.perf_counter() - begun))
    threads = [threading.Thread(target=one, args=(t,)) for t in tenants]
    for t in threads:
        t.start()
    time.sleep(settle + store.POOL_WAIT + 0.5)
    seen["files"] = fds()
    gate.set()
    for t in threads:
        t.join(60)
    return got, seen


def summary(got):
    kinds = {}
    for kind, took in got:
        kinds.setdefault(kind, []).append(took)
    return "; ".join("%s %d (%s)" % (k, len(v), said_ms(v)) for k, v in sorted(kinds.items()))


def server_connections(url):
    engine = fx.server_engine(url)
    try:
        with engine.connect() as c:
            return c.exec_driver_sql("SELECT count(*) FROM pg_stat_activity WHERE left(datname, %d) = '%s'" % (
                len(fx.MADE_PREFIX), fx.MADE_PREFIX)).scalar()   # K-9 (B-2): the tests' exact prefix
    finally:
        engine.dispose()


def m_bounds(args, rig):
    soft, hard = resource.getrlimit(resource.RLIMIT_NOFILE)
    print("the process's limit of open files: %d (hard %d); the stores open at once it lets: %d (OPEN_MOST %d)" % (
        soft, hard, min(store.OPEN_MOST, soft // 2 // store.POOL_MOST), store.OPEN_MOST))
    s = store.open(rig.url)
    try:
        tenants = [tenant_of(s, "Customer %03d" % k) for k in range(max(args.customers, store.OPEN_MOST,
                                                                      store.CONNECTIONS_MOST + 10))]
        Clock().cold(s)
        before, files = rss_mib(), fds()
        for t in tenants[:store.OPEN_MOST]:
            s.endpoints(t)
        print("%d customers' engines opened, one call each: rss +%.1f MiB (%.2f MiB each), open files +%d; taken out "
              "and not yet closed: %d" % (s.opened(), rss_mib() - before, (rss_mib() - before) / max(1, s.opened()),
                                          fds() - files, s.parked()))
        one = tenants[0]
        engine = own_of(s, one)._engine
        gate, holding = threading.Event(), []
        undo = held_at_checkout(engine, gate, holding)
        files = fds()
        got, seen = at_once(s, [one] * (store.POOL_MOST + 2), lambda t: s.endpoints(t), gate)
        undo()
        print("%d calls at once on one customer's store, each holding its connection: %s; open files at the peak "
              "+%d; engines open %d, taken out and not yet closed %d" % (store.POOL_MOST + 2, summary(got),
                                                                         seen["files"] - files, s.opened(),
                                                                         s.parked()))
        if rig.server:
            many = tenants[:store.CONNECTIONS_MOST + 10]
            gate, holding = threading.Event(), []
            counted, table = {}, dict(s._open)   # the measure's own look at the table before
            # K-9 (B-3): every customer's connection held, the engines opened during the run too (a customer's engine
            # on a server is of NullPool, A-2; the directory's pool is not): no call runs unheld past an eviction
            undo = held_at_checkout(store.NullPool, gate, holding)

            def count():
                time.sleep(1.5)
                counted["server"] = server_connections(rig.url)
                counted["open"], counted["out"] = s.opened(), s.parked()
            counter = threading.Thread(target=count)
            counter.start()
            got, seen = at_once(s, many, lambda t: s.endpoints(t), gate)
            counter.join()
            undo()
            print("%d calls at once, one on each of %d customers (the bound %d): %s; the server's connections to the "
                  "customers' databases at the peak, counted by the server: %d" % (
                      len(many), len(many), store.CONNECTIONS_MOST, summary(got), counted["server"]))
            out = [t for t, e in table.items() if s._open.get(t) is not e]
            print("  the engines' table: %d open before; at the peak %d open and %d taken out and not yet closed; after "
                  "%d open and %d taken out; of the %d open before, %d taken out of the table by it (evicted past the "
                  "bound of %d)" % (len(table), counted["open"], counted["out"], s.opened(), s.parked(), len(table),
                                    len(out), store.OPEN_MOST))
    finally:
        s.close()


# --- (6) the policy's judging and its temporary folder (the P10.1 builder's question 13) ---------------------------

def marked_in(folder, marker):
    """Whether any file under folder holds the marker."""
    for root, _dirs, names in os.walk(folder):
        for name in names:
            with open(os.path.join(root, name), "rb") as handle:
                if marker in handle.read():
                    return True
    return False


def m_policy(args, rig):
    """(6) and L-2 (K-8 q-2): a policy judged by the console as it judges one (Console.judged: its act's folder under
    the customer's own store's folder where the store is a file, in the state's closed folder on a server), the system's
    temporary folder (TMPDIR) an empty folder of the measure's own: where the rule lies, for how long, what is left."""
    from test_policy import TF, SLOW
    temp, state = os.path.join(args.work, "tmp"), os.path.join(args.work, "state")
    os.mkdir(temp, 0o700)
    os.mkdir(state, 0o700)
    os.environ["TMPDIR"] = temp
    tempfile.tempdir = None   # read TMPDIR again
    marker = TF["id"].encode("ascii")   # the customer's own text: the id of the rule it added (the tests' added rule)
    doc = policy.added(policy.switched(policy.empty(), "NET-TOOL", "off"), dict(TF, values=["terraform"]))
    seen = []
    real = policy.Judge.run

    def run(self, doc_, home):
        begun = time.perf_counter()
        try:
            return real(self, doc_, home)
        finally:
            held = []
            for root, _dirs, names in os.walk(home):
                for name in names:
                    path = os.path.join(root, name)
                    with open(path, "rb") as handle:
                        held.append((os.path.relpath(path, home), os.path.getsize(path), marker in handle.read()))
            seen.append((home, oct(os.stat(home).st_mode & 0o777), held, time.perf_counter() - begun))
    policy.Judge.run = run
    s = store.open(rig.url)
    try:
        a = tenant_of(s, "Alpha organisation")
        console = web.app(s, state=state).console
        place = console.judging_place(a)
        own = s.own_folder(a)
        if own is not None:
            where = "the folder of the customer's own store (beside its file): %s" % (place == own)
        else:
            where = "the installation's state folder, at %s, mode %s" % (os.path.relpath(place, state),
                                                                         oct(os.stat(place).st_mode & 0o777))
        times = []
        for _ in range(args.runs):
            begun = time.perf_counter()
            console.judged(doc, a)
            times.append(time.perf_counter() - begun)
        home, mode, held, _ran = seen[0]
        print("a policy judged by the console (one rule added holding a marker, one switched off): %s" % said_ms(times))
        print("  its act's folder made in %s; the act's folder directly in it: %s; mode %s" % (
            where, os.path.dirname(home) == place, mode))
        print("  the files in it when the child ended: %s" % (held or "none"))
        print("  the child's run, while the rule lay there (from the folder made to its removal, at most the judging's "
              "whole time above): %s" % said_ms([r for _h, _m, _f, r in seen]))
        print("  after %d judgings: in its place %s; the marker in any file there: %s; the temporary folder: %s" % (
            args.runs, sorted(n for n in os.listdir(place) if n.startswith("raqib2-policy-")) or "no act's folder",
            marked_in(place, marker), os.listdir(temp) or "empty"))
        console.judge = policy.Judge(seconds=1, command=lambda folders: [sys.executable, "-I", "-c", SLOW])
        try:
            console.judged(doc, a)
        except policy.Ended as exc:
            removed = exc.removed
        else:
            removed = "not ended"
        home, mode, held, _ran = seen[-1]
        print("  a judging ended at its bound (a stand-in child that writes a file and sleeps): in its place's act's "
              "folder %s when it was ended: %s; said removed: %s; after, in its place: %s; the temporary folder: %s" % (
                  os.path.dirname(home) == place, held or "none", removed,
                  sorted(n for n in os.listdir(place) if n.startswith("raqib2-policy-")) or "no act's folder",
                  os.listdir(temp) or "empty"))
        print("  the marker in any file under the temporary folder after: %s; under the state folder: %s" % (
            marked_in(temp, marker), marked_in(state, marker)))
    finally:
        s.close()
        policy.Judge.run = real


# --- (7) each act's time on a store of 100,000 lines -----------------------------------------------------------------

def m_acts(args, rig):
    from cryptography.fernet import Fernet
    from test_stores_p103 import sealed_by
    keys = os.path.join(args.work, "keys")
    os.mkdir(keys, 0o700)
    os.chmod(keys, 0o700)
    factor = Fernet.generate_key()
    factor_file = os.path.join(args.work, "factor.key")
    with open(factor_file, "wb") as handle:
        handle.write(factor + b"\n")
    os.chmod(factor_file, 0o600)
    s = store.open(rig.url)
    try:
        a = tenant_of(s, "Alpha organisation")
        tenant_of(s, "Beta organisation")
        filled_large(s, a, lambda line: print("  " + line))
        salt = "ab" * 16
        s.account_add(a, "alpha-admin", "administrator", web.kdf(), salt, web.password_digest("a long password", salt),
                      "2026-12-15T10:00:00.000Z", ("alpha-admin", "made"))
    finally:
        s.close()
    quiet = lambda line: None   # noqa: E731
    acts = {}

    def timed(name, work, want=removal.DONE):
        begun = time.perf_counter()
        ended = work()
        acts.setdefault(name, []).append(time.perf_counter() - begun)
        if ended != want:
            raise RuntimeError("%s ended %r" % (name, ended))
    for run in range(args.runs):
        timed("export, served", lambda: removal.export(rig.url, "alpha-organisation", "sqlite:///" + os.path.join(
            args.work, "served-%d.db" % run), quiet, keys=keys))
        timed("detach", lambda: removal.detach(rig.url, "alpha-organisation", quiet, keys=keys))
        timed("export, detached", lambda: removal.export(rig.url, "alpha-organisation", "sqlite:///" + os.path.join(
            args.work, "detached-%d.db" % run), quiet, keys=keys))
        timed("attach", lambda: removal.attach(rig.url, "alpha-organisation", quiet, keys=keys))
        if run:   # the key's command once: a key once made is known by the directory and never made anew (A-9)
            continue
        value = sealed_by(factor, [a, "alpha-admin"], "ALPHAKEYBASE32")
        fx.tamper(rig.url, lambda st: st.update(st.ACCOUNTS).where(st.ACCOUNTS.c.tenant == a).values(factor_key=value))
        key = os.path.join(keys, a + web.KEY_SUFFIX)
        if os.path.exists(key):
            os.remove(key)
        with store.open(rig.url) as s:
            web.app(s, factor_key=factor, keys=keys)   # the start: the key finding
        timed("customer-key --reseal-from", lambda: removal.customer_key(
            rig.url, "alpha-organisation", keys, reseal_from=factor_file, say=quiet))
    size = os.path.getsize(os.path.join(args.work, "served-0.db"))
    timed("detach", lambda: removal.detach(rig.url, "alpha-organisation", quiet, keys=keys))
    timed("destroy", lambda: removal.destroy(rig.url, "alpha-organisation", True, quiet, keys=keys,
                                             console_stopped=True))
    print("the acts on a customer's store of 100,000 lines (the export's file: %.1f MiB):" % (size / 1048576.0))
    for name, times in acts.items():
        print("  %-28s %s" % (name, said_s(times)))


# --- (8) the cost of a connection for each call on a database server ------------------------------------------------

def m_connection(args, rig):
    counted = []
    s = store.open(rig.url)
    try:
        tenant = tenant_of(s, "Measured organisation")
        filled_small(s, tenant)
        target = fx.store_url(s, tenant)
        store.sa_event.listen(own_of(s, tenant)._engine, "connect", lambda *_a: counted.append(1))
        n = 200
        for title, call in (("tenant", lambda: s.tenant(tenant)), ("endpoints", lambda: s.endpoints(tenant)),
                            ("findings", lambda: s.findings(tenant))):
            call()
            times, before = [], len(counted)
            for _ in range(n):
                begun = time.perf_counter()
                call()
                times.append(time.perf_counter() - begun)
            print("the console's call %-9s on a customer's store (%s): %s; connections opened: %.2f a call" % (
                title, store.kind(rig.url), said_ms(times), (len(counted) - before) / float(n)))
        row = s._directory.customer_row(tenant)   # L-1: what the stricter side would add to each call
        times = []
        for _ in range(n):
            begun = time.perf_counter()
            s._directory.customer_row(tenant)
            times.append(time.perf_counter() - begun)
        print("one read of the directory (the customer's row, its state %s), as the stricter side would add to each "
              "call: %s" % (row["state"], said_ms(times)))
        if not rig.server:
            return
        none, pooled = (store.create_engine(store._url(target), poolclass=store.NullPool),
                        store.create_engine(store._url(target)))
        try:
            for title, engine in (("a connection made, one statement, closed", none),
                                  ("a connection of a pool, one statement, given back", pooled)):
                with engine.connect() as c:
                    c.execute(store.select(store.func.now()))
                times = []
                for _ in range(n):
                    begun = time.perf_counter()
                    with engine.connect() as c:
                        c.execute(store.select(store.func.now()))
                    times.append(time.perf_counter() - begun)
                print("%s: %s" % (title, said_ms(times)))
        finally:
            none.dispose()
            pooled.dispose()
    finally:
        s.close()


MEASURES = {"ingest": m_ingest, "master": m_master, "split": m_split, "reports": m_reports, "bounds": m_bounds,
            "policy": m_policy, "acts": m_acts, "connection": m_connection}
CHILDREN = {"child-split": child_split, "child-base": child_base, "child-reports": child_reports}


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("measure", choices=sorted(MEASURES) + sorted(CHILDREN))
    parser.add_argument("--db", required=True)
    parser.add_argument("--work", required=True)
    parser.add_argument("--runs", type=int, default=3)
    parser.add_argument("--customers", type=int, default=50)
    parser.add_argument("--counts", default="1,50,200")
    parser.add_argument("--places", default="{}")
    parser.add_argument("--tenant")
    parser.add_argument("--pragma", default="memory")
    parser.add_argument("--slow", default="1,10,20,50")
    parser.add_argument("--lines", type=int, default=mr.LINES)
    args = parser.parse_args(argv)
    mr.LINES = args.lines   # the alarm lines of a large store (100,000 unless scaled down, and then said)
    args.counts = [int(n) for n in args.counts.split(",")]
    args.slow = [int(n) for n in args.slow.split(",") if n]
    if args.measure in CHILDREN:
        CHILDREN[args.measure](args)
        return 0
    rig = Rig(args.db, args.work)
    args.db, args.work = rig.url, rig.folder   # every file of the measure, and its children's, in its own folder
    print("database: %s; %s; processors %d" % (store.kind(args.db), versions(args.db), os.cpu_count()))
    begun = time.perf_counter()
    try:
        MEASURES[args.measure](args, rig)
    finally:
        rig.close()
    print("the measure took %.0f s" % (time.perf_counter() - begun))
    return 0


if __name__ == "__main__":
    sys.exit(main())
