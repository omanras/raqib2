"""ADR-0023 Amendment J (P10.4): the measures of each customer's store its own, J-2's (1) to (9). Not a test, and not
collected by the gate (its name is no test's): run by hand, one measure at a time,

    python tests/measure_stores.py MEASURE --db URL --work FOLDER [--runs N] [--counts 1,50,200] [--lines 100000]

with the tree, engine/ and tests/ on the path. MEASURE is one of ingest, master, split, reports, bounds, policy, acts,
connection. --db: on SQLite a file under --work (made there; the folder is the measure's own and is emptied after); on
a database server a database that holds no table - each customer's database is made beside it with the tests' own
prefix (server_fixtures.MADE_PREFIX) and dropped after, with the store's tables of the database given. --work: an
empty folder of the measurer's own, for the files a measure makes; every file made there is removed after. What it
prints is times (milliseconds or seconds, as said), the median and the spread, and peak memory where asked. The
lines are made by the engine's own writer (server_fixtures.written_run) or as tests/measure_report.py makes them; the
requests go through the console's whole app in process (starlette's test client: no TLS, no socket). The ninth
measure (the tests' run) is pytest's own --durations, read by hand; it is not here."""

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
FAR = ("2026-12-15T00:00:00.000Z", "2026-12-16T00:00:00.000Z")   # sweeps far apart: every engine idle is closed


# --- the measure's own: its databases, its numbers, its memory -----------------------------------------------------

class Rig:
    """The databases of one measure: on a server, the database given refused unless it holds no table, and each
    customer's database made with the tests' prefix; all of them dropped at clear()."""

    def __init__(self, url):
        self.url, self.made = url, []
        if store.kind(url) != "sqlite":
            fx.refuse_held(url)
            store.TESTS_MADE = fx.database_maker(url, self.made)

    @property
    def server(self):
        return store.kind(self.url) != "sqlite"

    def clear(self):
        if not self.server:
            folder = os.path.dirname(store._url(self.url).database)
            for name in os.listdir(folder):
                path = os.path.join(folder, name)
                shutil.rmtree(path) if os.path.isdir(path) else os.remove(path)
            return
        fx.drop(self.url)
        fx.databases_dropped(self.url, self.made)
        del self.made[:]

    def close(self):
        if self.server:
            self.clear()
            store.TESTS_MADE = None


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
    from test_stores_p103 import credential
    lines = fx.written_run(os.path.join(args.work, "run.jsonl"), "run-1", "host.example", 2 * args.runs + 3)
    for n in args.counts:
        begun = time.perf_counter()
        s = store.open(rig.url)
        try:
            tenants = [tenant_of(s, "Customer %03d" % k) for k in range(n)]
            creds = [credential(s, t, "c%03d" % k) for k, t in enumerate(tenants)]
            made = time.perf_counter() - begun
            c = TestClient(web.app(s), base_url="https://console.example")
            sent = {k: 0 for k in range(n)}

            def post(k):
                i = sent[k]
                if n == 1:   # one endpoint: paced under the API's own rate of one endpoint (api.RATE a second)
                    time.sleep(0.06)
                body = {"run": "run-1", "from": i + 1, "lines": [base64.b64encode(lines[i]).decode("ascii")]}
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
            for r in range(rounds):   # one customer: each round its engine closed, then a line cold and one warm
                s.sweep(FAR[r % 2])
                for k in range(n):
                    cold.append(post(k))
                    warm.append(post(k))
            if n > 1:   # a pass over every customer again, in the same order: warm where all fit the table
                again = [post(k) for k in range(n)]
            print("ingest, %d customer store(s) (%d made in %.1f s; open at once at most %d): one line a request" % (
                n, n, made, s._open_most))
            print("  cold (its engine closed, the store opened by the request): %s" % said_ms(cold))
            print("  warm (its engine open): %s" % said_ms(warm))
            if again:
                print("  a pass over all %d again, in order (%s): %s" % (
                    n, "each warm" if n <= s._open_most else "each closed by then: the least used first",
                    said_ms(again)))
            print("  engines open after: %d; process: rss %.0f MiB, open files %d" % (s.opened(), rss_mib(), fds()))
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


def m_master(args, rig):
    import test_server_provider as tp
    import test_server_web as tw
    web.now = tw.Clock()
    web.SCRYPT["n"] = 16   # the tests' own: a sign-in's digest made cheap (no page measured here signs in)
    captured = Captured()
    with contextlib.redirect_stdout(captured.buffer):
        p = tp.provider_installation(rig.url, web.now, captured)
    s, op = p["store"], p["op"]
    try:
        alpha = s.tenant_named("Alpha organisation")
        tenants = [alpha] + [tenant_of(s, "Customer %03d" % k) for k in range(args.customers - 1)]
        for t in tenants:
            filled_small(s, t)

        def page():
            started = time.perf_counter()
            got = op.get("/provider")
            took = time.perf_counter() - started
            if got.status_code != 200:
                raise RuntimeError("the master page answered %d" % got.status_code)
            return took, got.text
        page()   # the first, its engines warm after
        times = [page()[0] for _ in range(args.runs)]
        print("master page, %d customers, each 5 endpoints and 200 lines; none slow: %s" % (len(tenants),
                                                                                           said_ms(times)))
        s.sweep(FAR[0])
        print("  the first page after every engine was closed: %s" % said_ms([page()[0]]))
        now = store.millis("2026-11-28T12:00:00.000Z")
        span = report.provider_span("week", "2026-11-25", "", "", "Asia/Muscat", 6, now)
        made = []
        for _ in range(3):
            started = time.perf_counter()
            got = report.provider_made(s, span, now, "op-one", "2026-12-15T10:00:00.000Z")
            made.append(time.perf_counter() - started)
        print("  the provider's report over a week, %d customers (%d read): %s" % (len(tenants), len(got["read"]),
                                                                                  said_s(made)))
        for count in (1, apart.LATE_MOST + 2):
            slow = set(tenants[1:1 + count])
            back = slowed("alarms", slow, 5)
            try:
                print("  %d of them sleeping 5 s at each read (the deadline %d s, %d at once, %d late at most):" % (
                    count, apart.PAGE_SECONDS, apart.AT_ONCE, apart.LATE_MOST))
                for n in range(5):
                    late = len(apart.SHARED.running_late("page"))
                    took, text = page()
                    print("    page %d: %.2f s; rows: not reached %d, a read of it runs %d, eight run late %d (late "
                          "before it: %d)" % (n + 1, took, text.count(words.customer_not_reached(apart.PAGE_SECONDS)),
                                              text.count(words.CUSTOMER_RUNNING), text.count(words.CUSTOMER_CROWDED),
                                              late))
                time.sleep(11)   # every slow read ended
            finally:
                back()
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
        got = child(args, "child-split", ["--places", json.dumps(places)])
        times.append(got["seconds"])
        peaks.append(got["peak"])
        print("  run %d: the split ended %s in %.1f s, peak %.0f MiB (the process's whole)" % (
            run + 1, got["ended"], got["seconds"], got["peak"]))
        rig.clear()
    print("split of one organisation of 100,000 alarm lines, 200 endpoints, 5,000 findings, 10,000 lines of its "
          "record: %s; peak %s MiB" % (said_s(times), ", ".join("%.0f" % p for p in peaks)))


def child_split(args):
    from raqib2.server import copy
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
        print("reports at 100,000 lines, temp_store %s: opened, peak %.0f MiB" % (pragma, got["opened"]))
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
            return c.exec_driver_sql("SELECT count(*) FROM pg_stat_activity WHERE datname LIKE 'raqib2t%%'").scalar()
    finally:
        engine.dispose()


def m_bounds(args, rig):
    soft, hard = resource.getrlimit(resource.RLIMIT_NOFILE)
    print("the process's limit of open files: %d (hard %d); the stores open at once it lets: %d (OPEN_MOST %d)" % (
        soft, hard, min(store.OPEN_MOST, soft // 2 // store.POOL_MOST), store.OPEN_MOST))
    s = store.open(rig.url)
    try:
        tenants = [tenant_of(s, "Customer %03d" % k) for k in range(args.customers)]
        s.sweep(FAR[0])
        before, files = rss_mib(), fds()
        for t in tenants[:store.OPEN_MOST]:
            s.endpoints(t)
        print("%d customers' engines opened, one call each: rss +%.1f MiB (%.2f MiB each), open files +%d" % (
            s.opened(), rss_mib() - before, (rss_mib() - before) / max(1, s.opened()), fds() - files))
        one = tenants[0]
        engine = own_of(s, one)._engine
        gate, holding = threading.Event(), []
        undo = held_at_checkout(engine, gate, holding)
        files = fds()
        got, seen = at_once(s, [one] * (store.POOL_MOST + 2), lambda t: s.endpoints(t), gate)
        undo()
        print("%d calls at once on one customer's store, each holding its connection: %s; open files at the peak "
              "+%d" % (store.POOL_MOST + 2, summary(got), seen["files"] - files))
        if rig.server:
            many = tenants[:store.CONNECTIONS_MOST + 10]
            gate, holding, undos = threading.Event(), [], []
            for t in many:
                undos.append(held_at_checkout(own_of(s, t)._engine, gate, holding))
            counted = {}

            def count():
                time.sleep(1.5)
                counted["server"] = server_connections(rig.url)
            counter = threading.Thread(target=count)
            counter.start()
            got, seen = at_once(s, many, lambda t: s.endpoints(t), gate)
            counter.join()
            for u in undos:
                u()
            print("%d calls at once, one on each of %d customers (the bound %d): %s; the server's connections to the "
                  "customers' databases at the peak, counted by the server: %d" % (
                      len(many), len(many), store.CONNECTIONS_MOST, summary(got), counted["server"]))
    finally:
        s.close()


# --- (6) the policy's judging and its temporary folder (the P10.1 builder's question 13) ---------------------------

def m_policy(args, rig):
    from test_policy import TF, SLOW
    folder = os.path.join(args.work, "tmp")
    os.mkdir(folder)
    os.environ["TMPDIR"] = folder
    tempfile.tempdir = None   # read TMPDIR again
    marker = TF["id"]   # the customer's own text: the id of the rule it added (the tests' added rule, as they judge it)
    doc = policy.added(policy.switched(policy.empty(), "NET-TOOL", "off"), dict(TF, values=["terraform"]))
    seen = []
    real = policy.Judge.run

    def run(self, doc_, home):
        try:
            return real(self, doc_, home)
        finally:
            held = []
            for root, _dirs, names in os.walk(home):
                for name in names:
                    path = os.path.join(root, name)
                    with open(path, "rb") as handle:
                        held.append((os.path.relpath(path, home), os.path.getsize(path),
                                     marker.encode("ascii") in handle.read()))
            seen.append((os.path.dirname(home) == folder, oct(os.stat(home).st_mode & 0o777), held))
    policy.Judge.run = run
    times = []
    for _ in range(args.runs):
        begun = time.perf_counter()
        policy.Judge()(doc)
        times.append(time.perf_counter() - begun)
    print("a policy judged (one rule added holding a marker, one switched off): %s" % said_ms(times))
    where, mode, held = seen[0]
    print("  its folder: in the system's temporary folder (TMPDIR) %s; mode %s; files in it when the child ended: %s"
          % (where, mode, held or "none"))
    print("  the temporary folder after %d judgings: %s" % (args.runs, os.listdir(folder) or "empty"))
    try:
        policy.Judge(seconds=1, command=lambda folders: [sys.executable, "-I", "-c", SLOW])(doc)
    except policy.Ended:
        pass
    where, mode, held = seen[-1]
    print("  a judging ended at its bound (a stand-in child that writes a file and sleeps): files when it was ended: "
          "%s; the temporary folder after: %s" % (held or "none", os.listdir(folder) or "empty"))
    print("  the marker in any file under the temporary folder after: %s" % any(
        marker.encode("ascii") in open(os.path.join(r, n), "rb").read() for r, _d, ns in os.walk(folder) for n in ns))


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
    parser.add_argument("--lines", type=int, default=mr.LINES)
    args = parser.parse_args(argv)
    mr.LINES = args.lines   # the alarm lines of a large store (100,000 unless scaled down, and then said)
    args.counts = [int(n) for n in args.counts.split(",")]
    if args.measure in CHILDREN:
        CHILDREN[args.measure](args)
        return 0
    print("database: %s; python %s; processors %d" % (store.kind(args.db), sys.version.split()[0], os.cpu_count()))
    rig = Rig(args.db)
    begun = time.perf_counter()
    try:
        MEASURES[args.measure](args, rig)
    finally:
        rig.close()
    print("the measure took %.0f s" % (time.perf_counter() - begun))
    return 0


if __name__ == "__main__":
    sys.exit(main())
