"""Helpers of the store's and the console's tests (ADR-0002, decision 7 and Amendment A-6); not a test module.

The databases of a run: SQLite always, and each URL RAQIB2_TEST_DATABASES names (apart by a space); a database
not named there is not a test, and none skips (ADR-0001 A-4). A database given must hold no table at all: one
that holds any is refused in words, and nothing in it is touched. After each test the store's own tables, and
nothing else, are dropped from it - by the tests' own drop(), which the product does not have (A-5). Events are
written by the engine's own writer (raqib.eventlog.EventLog), as an endpoint writes them, into a file made at
run time.
"""

import base64
import os
import queue
import re
import secrets
import socket
import threading
import time
import types

from raqib import event, eventlog

from raqib2.server import apart, store, web

GIVEN = os.environ.get("RAQIB2_TEST_DATABASES", "").split()
PARAMS = list(range(1 + len(GIVEN)))
IDS = ["sqlite"] + ["given%d-%s" % (i, url.split(":", 1)[0].split("+", 1)[0]) for i, url in enumerate(GIVEN, 1)]
ENGINE_VERSION = "0.17.0"
KDF, SALT, SECRET = "scrypt:16:8:1:32", "ab" * 16, "cd" * 32   # an account's made-up digest, for the store's tests


class GivenNotEmpty(Exception):
    """A database given to the tests holds a table: refused, untouched (A-6)."""


# ADR-0008 C-7: a value of a sealed key's own form and length (a Fernet token: 0x80, 88 bytes more)
SEALED_KEY = base64.urlsafe_b64encode(b"\x80" + bytes(88)).decode("ascii")
SEALED_OTHER = base64.urlsafe_b64encode(b"\x80" + bytes([7]) * 88).decode("ascii")   # another sealed text's form


FORM = re.compile(r'name="form" value="([^"]+)"')


def signed_in(c, typed, password, headers=None):
    """ADR-0022 decision 5: a sign-in by password through the name-first page - the name and Continue, then the
    password page it leads to, the name carried - as a browser does it; the last answer."""
    page = c.get("/sign-in")
    shown = c.post("/sign-in", data={"form": FORM.search(page.text).group(1), "name": typed}, headers=headers)
    assert shown.status_code == 200 and 'action="/sign-in/local"' in shown.text, shown.status_code
    return c.post("/sign-in/local", data={"form": FORM.search(shown.text).group(1), "name": typed,
                                          "password": password}, headers=headers)


def output_settings(address="https://collector.example:8088", token=SEALED_KEY, enabled=True, beginning=False,
                    **given):
    """ADR-0011: an output's settings as the store takes them (the token as the console seals it)."""
    settings = {"address": address, "token": token, "index": None, "source": None, "sourcetype": None,
                "trust": None, "enabled": enabled, "beginning": beginning,
                "form": "raqib2", "kind": "collector", "path": None}   # ADR-0019: the present form, a collector
    settings.update(given)
    return settings


def at(second=0, minute=0):
    """A time in the one written form; tests pass times in, the store reads no clock."""
    return "2026-11-28T10:%02d:%02d.000Z" % (minute, second)


def state_of(url):
    """ADR-0023 K-8 q-2: a state folder of its own (0700) for a console on a database server, where its policies are
    judged; None on SQLite (there they are judged under the customer's own store). Removed at the run's end."""
    if store.kind(url) == "sqlite":
        return None
    import atexit
    import shutil
    import tempfile
    folder = tempfile.mkdtemp(prefix=MADE_PREFIX + "state-")
    os.chmod(folder, 0o700)
    atexit.register(shutil.rmtree, folder, True)
    return folder


def sqlite_url(tmp_path, name="store.db"):
    return "sqlite:///" + (tmp_path / name).as_posix()


def held_tables(url):
    """The tables the database at url holds (its default schema), read by the store's own means."""
    engine = store._engine(url)
    try:
        return store.inspect(engine).get_table_names()
    finally:
        engine.dispose()


def drop(url):
    """The tests' own: drop the store's tables and the directory's (ADR-0023), and nothing else, from the database at
    url."""
    engine = store._engine(url)
    try:
        store.metadata.drop_all(engine)
        store.directory_metadata.drop_all(engine)
    finally:
        engine.dispose()


MADE_PREFIX = "raqib2t_"   # ADR-0023: the databases the tests make for their customers, named so, dropped after


def server_engine(url):
    """The tests' own: an engine of the given database's server that makes and drops databases (the product's role
    makes none: ruled B)."""
    return store.create_engine(store._url(url), isolation_level="AUTOCOMMIT")


def database_maker(url, made):
    """ADR-0023 (store.TESTS_MADE): a database made on the given database's server for each customer a test adds, its
    name kept in made so that it is dropped after the test."""
    def maker(tenant, suffix):
        name = MADE_PREFIX + secrets.token_hex(8)
        engine = server_engine(url)
        try:
            with engine.connect() as c:
                c.exec_driver_sql('CREATE DATABASE "%s" TEMPLATE template0 ENCODING \'UTF8\'' % name)
        finally:
            engine.dispose()
        made.append(name)
        return store._url(url).set(database=name).render_as_string(hide_password=False)
    return maker


def databases_dropped(url, made):
    """The tests' own: every database a test made for its customers dropped (its own, by its name's mark)."""
    engine = server_engine(url)
    try:
        with engine.connect() as c:
            for name in made:
                assert name.startswith(MADE_PREFIX) and re.match(r"[a-z0-9_]+\Z", name)
                c.exec_driver_sql('DROP DATABASE IF EXISTS "%s" WITH (FORCE)' % name)
    finally:
        engine.dispose()


def refuse_held(url):
    held = held_tables(url)
    if held:
        raise GivenNotEmpty("the database given to the tests holds %d table(s); the tests take only a database "
                            "that holds none, and nothing in it was touched" % len(held))


def tamper(url, change):
    """Change a stored row by hand, as one who holds the database could (T-9): change(store) is a statement made
    of the store's own tables and the library's names the store holds. ADR-0023: given an installation's directory,
    the statement is made in each database that holds its table - the directory and each customer's own store."""
    urls = [url] + ([r["url"] for r in store.directory_stores_marked(url)] if held_kind(url) == "directory" else [])
    done = 0
    for one in urls:
        engine = store._engine(one)
        try:
            statement = change(store)
            if statement.table.name in store.inspect(engine).get_table_names():
                with engine.begin() as c:
                    c.execute(statement)
                done += 1
        finally:
            engine.dispose()
    assert done, "no database of the installation holds the table changed"


def held_kind(url):
    """ADR-0023: what the database at url holds - directory, single, customer or empty - read alone."""
    engine = store._engine(url)
    try:
        return store._held(engine)
    finally:
        engine.dispose()


def stores_of(url):
    """ADR-0023: the URL itself, or each customer's own store where it holds an installation's directory."""
    return [r["url"] for r in store.directory_stores_marked(url)] if held_kind(url) == "directory" else [url]


def database(param, tmp_path):
    """For a fixture: the URL of the param-th database of the run; a given one refused unless it holds no table,
    and emptied of the store's tables after."""
    if param == 0:
        yield sqlite_url(tmp_path)
        return
    url = GIVEN[param - 1]
    refuse_held(url)
    made = []
    store.TESTS_MADE = database_maker(url, made)   # ADR-0023: a database for each customer
    try:
        yield url
    finally:
        store.TESTS_MADE = None
        drop(url)
        databases_dropped(url, made)


# ADR-0017 A-1: the tables each step of the store makes - the store "as an older number left it" is this number's with
# the later steps' tables taken away and its form written back (not a store truly made by an older number's code)
STEP_TABLES = {1: ("RUN_VALUES", "CHAINS"), 2: ("OUTPUTS", "OUTPUT_PRIVATE"),
               3: ("GROUPS", "MEMBERS", "POLICIES", "POLICY_SAID"), 4: ("PLACES_SAID",), 5: ("NOTICES_SAID",),
               6: ("EVENT_FIELDS",), 7: ("CASES", "CASE_ITEMS", "CASE_NOTES", "CASE_ACTS"),
               8: ("TENANT_TIME", "PROVIDER_TIME"), 9: ("OUTPUT_FORM",), 10: ("READ_TOKENS", "READ_HOURS"),
               11: ("RUN_MARKS", "COLLECTS_SAID", "COLLECTIONS", "COLLECTED", "EVENT_PLACES", "RUN_LAST"),
               12: ("SSO", "SSO_ROLES", "SSO_PRIVATE", "ACCOUNT_WAYS", "SSO_PENDING", "SSO_FRESH")}   # ADR-0022


def older(url, version):
    """The store at url set back to the form version: every table and index a later step makes, dropped (each step's
    own, in the order backwards), and its form written. ADR-0023: given a directory, each customer's own store."""
    for one in stores_of(url):
        _older(one, version)


def _older(url, version):
    engine = store._engine(url)
    try:
        with engine.begin() as c:
            for step in range(store.VERSION - 1, version - 1, -1):
                if step == 6:
                    for index in store.SEVENTH_INDEXES:
                        index.drop(c, checkfirst=True)
                if step == 8:   # ADR-0018 decision 9: the ninth form's indexes
                    for index in store.NINTH_INDEXES:
                        index.drop(c, checkfirst=True)
                for name in reversed(STEP_TABLES[step]):
                    getattr(store, name).drop(c, checkfirst=True)
            c.execute(store.update(store.SCHEMA).values(version=version, copying=None))
    finally:
        engine.dispose()


def moved(url):
    """The store at url moved forward by its one road (ADR-0017 A-1); the steps it said, as (from, to, got).
    ADR-0023: given a directory, each customer's own store - the steps of the first said."""
    said = []
    for n, one in enumerate(stores_of(url)):
        steps = []
        store.move(one, lambda before, after, got: steps.append((before, after, got)))
        said = steps if n == 0 else [(b, a, g + steps[i][2] if isinstance(g, int) else g)   # what each filled, summed
                                     for i, (b, a, g) in enumerate(said)]
    return said


def form_of(url):
    """ADR-0023: the form of the store at url, or of each customer's store a directory names (one form, or a set)."""
    forms = {store.form_of(one) for one in stores_of(url)}
    return forms.pop() if len(forms) == 1 else forms


def written_run(path, run, host, count):
    """count lines of one run, written by the engine's writer to path; each line's bytes, without its newline."""
    facts = event.facts({"run": run, "mode": "host", "platform": "linux"}, host=host, beat=60.0)
    log = eventlog.EventLog(str(path), facts, {})
    for i in range(count):
        got = log.say("watch", lambda n, rev, i=i: event.watch_start({}, log.facts, at(i), n, rev=rev), force=True)
        assert got[0] == "written", got
    with open(str(path), "rb") as handle:
        return handle.read().splitlines()


def fill(s, tmp_path, word="alpha", minute=0):
    """A tenant of its own words: one endpoint, a run of five lines of which the third never arrives (the fourth is
    a break), a line that is no event, and two entries of its administrators' record."""
    tenant = store.new_tenant_id()
    name = "%s organisation" % word.capitalize()
    s.tenant_add(tenant, name, at(0, minute))
    endpoint, host, run = "%s-endpoint.example" % word, "%s-host.example" % word, "%s-run" % word
    s.endpoint_heard(tenant, endpoint, ENGINE_VERSION, "%s-policy" % word, ["%s blind spot" % word], at(1, minute))
    lines = written_run(tmp_path / ("%s.jsonl" % word), run, host, 5)
    for i, line in enumerate(lines):
        if i != 2:
            s.take(tenant, endpoint, line, at(10 + i, minute))
    s.take(tenant, endpoint, ("%s: no event" % word).encode("ascii"), at(20, minute))
    who = "%s-admin" % word
    s.record_add(tenant, who, "%s act one" % word, at(30, minute))
    s.record_add(tenant, who, "%s act two" % word, at(31, minute))
    token = store.digest_of("%s token" % word)
    s.token_add(tenant, token, at(59, 59), 1, at(32, minute), (who, "%s act token" % word))
    s.enrol(tenant, token, endpoint, "linux", ENGINE_VERSION, store.digest_of("%s id" % word)[:32],
            store.digest_of("%s secret" % word), at(33, minute), ("enrolment", "%s act enrolled" % word))
    s.gap_add(tenant, endpoint, "%s gap detail" % word, at(34, minute))
    sent = written_run(tmp_path / ("%s-sent.jsonl" % word), run + "-sent", host, 1)   # ADR-0009 A-8: a run of its own
    s.take_run(tenant, endpoint, "%s-sending" % word, 0, sent[0], at(35, minute))
    return {"tenant": tenant, "name": name, "endpoint": endpoint, "host": host, "run": run, "lines": lines,
            "who": who, "word": word, "token": token, "id": store.digest_of("%s id" % word)[:32]}


def marks(filled):
    """What of a tenant filled is its own and could be seen elsewhere only by a fault."""
    return [filled["tenant"], filled["name"], filled["endpoint"], filled["host"], filled["run"], filled["who"],
            "%s act" % filled["word"], "%s blind spot" % filled["word"], "%s-policy" % filled["word"],
            "%s gap detail" % filled["word"], filled["token"], filled["id"],
            store.name_key(filled["endpoint"]), store.run_key(filled["host"], filled["run"])] + [
        event.digest(line) for line in filled["lines"]]


def everything(s, tenant):
    """All the store holds of one tenant, read by its own methods."""
    return {"tenant": s.tenant(tenant), "endpoints": s.endpoints(tenant), "events": s.events(tenant),
            "heads": s.copy_heads(tenant), "record": s.record(tenant), "record_check": s.record_check(tenant),
            "accounts": s.accounts(tenant), "alarms": s.alarms(tenant, at(0, 30)),
            "findings": s.findings(tenant), "runs": [s.runs(tenant, e["name"]) for e in s.endpoints(tenant)],
            "credential": s.credential_of(tenant, s.endpoints(tenant)[0]["name"])
            if s.endpoints(tenant) else None,
            "groups": s.group_list(tenant),   # ADR-0012
            "counts": [s.copy_count(tenant, t) for t in store.ORDER],
            "rows": [s.copy_rows(tenant, t) for t in store.ORDER]}


def engine_lines(path, run, host, beat, wanted):
    """Lines of one run, written by the engine's own writer to path, as an endpoint writes them. wanted: a list of
    (kind, time, said): "watch" (a start), "finding" (said: {summary, path, and severity, rule, image or attack where
    given}),
    "hole" (said: its detail). Returns each line's bytes, without its newline."""
    facts = event.facts({"run": run, "mode": "host", "platform": "linux"}, host=host, beat=beat)
    log = eventlog.EventLog(str(path), facts, {})
    for i, (kind, time, said) in enumerate(wanted, 1):
        if kind == "watch":
            about = "watch"

            def build(n, rev, time=time):
                return event.watch_start({}, log.facts, time, n, rev=rev)
        elif kind == "finding":
            about = "finding:%d" % i

            def build(n, rev, time=time, said=said, about=about, i=i):
                entry = {"severity": said.get("severity", "high"), "summary": said["summary"],
                         "rule_id": said.get("rule", "RULE-%d" % i), "path": said["path"], "round": i}
                if said.get("image") is not None:   # ADR-0016: the program's name a finding names
                    entry["image"] = said["image"]
                return event.finding(entry, log.facts, time, n, about, rev=rev,
                                     rule={"attack": list(said.get("attack", ["T1059"]))})
        else:
            about = "hole:%d" % i

            def build(n, rev, time=time, said=said, about=about):
                return event.hole({"kind": "capture", "detail": said}, log.facts, time, n, about, rev=rev)
        got = log.say(about, build, force=True)
        assert got[0] == "written", got
    with open(str(path), "rb") as handle:
        return handle.read().splitlines()


def single(url):
    """ADR-0023: a store of the form held before the split (every organisation in one store), made in an empty
    database as P9.1b made it - the tests' own, to split and to move; the product makes none."""
    return store._made_empty(url, store.Store)


def store_of(s, tenant):
    """ADR-0023 I-1: a customer's store as the console gives it - taken inside a count of the test's own, since the
    console refuses a taking outside one (store.Uncounted). The test's hook to reach its engine."""
    with s._calling(tenant):
        return s._store_of(tenant)


def store_url(s, tenant):
    """ADR-0023 decision 1: the URL of a customer's own store, as the installation s's directory names it."""
    return s.where(s._directory.customer_row(tenant))


def stopped(url, beside):
    """ADR-0023 D-6: a customer's store made one that cannot be reached, by its own name alone - on PostgreSQL its
    database closed to connections and its sessions ended, from a connection to beside (the test's directory database:
    never the server, never another database); on SQLite its file put aside and a folder in its place (D-4: a file
    that cannot be opened). Returns the function that puts it back."""
    if store.kind(url) == "sqlite":
        path = store._url(url).database
        os.rename(path, path + ".aside")
        os.mkdir(path)

        def back():
            os.rmdir(path)
            os.rename(path + ".aside", path)
        return back
    name = store._url(url).database
    assert name.startswith(MADE_PREFIX)   # the test's own database, and no other
    engine = server_engine(beside)
    with engine.connect() as c:
        c.exec_driver_sql("ALTER DATABASE %s WITH ALLOW_CONNECTIONS false" % name)
        c.exec_driver_sql("SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE datname = '%s'" % name)

    def back():
        with engine.connect() as c2:
            c2.exec_driver_sql("ALTER DATABASE %s WITH ALLOW_CONNECTIONS true" % name)
        engine.dispose()
    return back


def told(said, *given):
    """ADR-0025: words that hold a kept time as a page shows them - each time in its shown form, its kept form beside
    it in the time element's datetime (UTC, where the organisation set no zone)."""
    return web.Told(said, *[web.Kept(g) if isinstance(g, str) and store.TIME_FORM.match(g) else g
                            for g in given]).__html__()


# --- ADR-0023 P-5: a deadline that falls by an event of the test's, never by the machine's load ---------------------

HUNG = 120   # seconds of the real clock after which a wait for an event that never came fails its test, said as that


# ADR-0028 C-3, read on GitHub's Windows: a connection this side ends (shutdown, both ways, from the
# watchdog's thread) wakes the thread that waits on it for bytes on a POSIX system; on Windows, where the far
# side says nothing and stays, that thread waited on, to the end of its own socket's bound - of real seconds,
# which a test of its own clock never reaches. There a far side of the tests' own lets go once it sees that
# end, and by nothing sooner: the call still ends at its bound by the watchdog's act alone. What such a call
# does on Windows against a far side that stays is the wait's own bound, and is NOT measured.
ENDING_WAKES = os.name != "nt"


def let_go_at_its_end(connection):
    """C-3: the far side's own thread, on a system where an ending does not wake (ENDING_WAKES): it reads what
    the call sent until the call's side is ended, says nothing, and then ends its own."""
    def follow():
        try:
            while connection.recv(65536):
                pass
        except OSError:   # a TLS connection cut without its last word among them
            pass
        try:
            connection.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass
    if not ENDING_WAKES:
        threading.Thread(target=follow, daemon=True).start()


class OwnClock:
    """A clock of the test's own: it stands where the test left it, and moves only where the test moves it. T-1: it
    counts how often it was read (read), and a timer set on it (own_waits) falls where it is moved to its time; the
    bounds seen kept until a second before them are in kept (past)."""

    def __init__(self):
        self.at, self.read, self.kept = 0.0, 0, []
        self._timers, self._lock = [], threading.Lock()

    def __call__(self):
        with self._lock:
            self.read += 1
            return self.at

    def moved(self, seconds):
        with self._lock:
            self.at += seconds
            due = [t for t in self._timers if t.falls <= self.at]
            self._timers = [t for t in self._timers if t not in due]
        for timer in due:
            timer.function()

    def _timer(self, timer, held):
        with self._lock:
            self._timers = [t for t in self._timers if t is not timer] + ([timer] if held else [])


def own_waits(monkeypatch, clock, *modules, joins=False):
    """ADR-0023 T-1: the clock, the timers and the waits of those modules on the test's own clock. A timer falls when
    the clock is moved to its time, and at no other; a wait with a bound - a place waited for, a sleep; joins: a thread
    joined too, where the test lets none of them end by itself - is that much time of this clock where what is waited
    for has not come, so that a call that waited shows it."""

    class Timer:   # as threading.Timer is used: made, made a daemon, started, cancelled
        daemon = False

        def __init__(self, interval, function):
            self.interval, self.function, self.falls = interval, function, None

        def start(self):
            self.falls = clock.at + self.interval
            clock._timer(self, True)

        def cancel(self):
            clock._timer(self, False)

    class Thread(threading.Thread):
        def join(self, timeout=None):
            if timeout is None:
                return super().join(HUNG)
            return clock.moved(timeout) if self.is_alive() else super().join()

    class BoundedSemaphore(threading.BoundedSemaphore):
        def acquire(self, blocking=True, timeout=None):
            if super().acquire(blocking=False):
                return True
            if blocking:
                clock.moved(HUNG if timeout is None else timeout)
            return False
    for module in modules:
        monkeypatch.setattr(module, "threading", types.SimpleNamespace(**dict(
            vars(threading), Timer=Timer, BoundedSemaphore=BoundedSemaphore, **({"Thread": Thread} if joins else {}))))
        if hasattr(module, "time"):
            monkeypatch.setattr(module, "time", types.SimpleNamespace(**dict(vars(time), monotonic=clock,
                                                                             sleep=clock.moved)))
    return clock


def at_its_bound(clock, bound, call, reached, said):
    """ADR-0023 T-1: call() in a thread of its own, against a far side that never ends by itself; once reached() it is
    known to wait there. The clock is moved to a second before the bound - it waits still - and then a second past it:
    it ends. Returns ("answer", its value) or ("raised", its exception)."""
    begun, got = clock.at, []

    def run():
        try:
            got.append(("answer", call()))
        except BaseException as exc:   # said by the test that asked
            got.append(("raised", exc))
    thread = threading.Thread(target=run, daemon=True)
    thread.start()
    until(lambda: got or reached(), said)
    clock.moved(begun + bound - 1 - clock.at)
    thread.join(0.2)   # a call that ended before its bound has this long to show it; one that keeps it is not hurried
    assert not got, ("it ended before its bound", got)
    clock.moved(2)
    thread.join(HUNG)
    assert got, "it did not end at its bound"
    return got[0]


def past(clock, bound, waited):
    """ADR-0023 T-1: the clock moved to a second before a bound, and - once whoever waits has read it there, twice - to
    a second past it: the bound is where it is said to be, on both sides. Where nothing had been let go before it
    (waited() true) it is put in clock.kept, for the test to read: this may run in the slow read's own thread, whose
    failure nobody hears."""
    clock.moved(bound - 1)
    seen = clock.read
    until(lambda: clock.read > seen + 4, "a reading of the clock by whoever waits")
    if waited():
        clock.kept.append(bound)
    clock.moved(2)


class Woken(queue.Queue):
    """A queue whose wait is woken often, so that who waits reads the test's clock again; what falls is told by that
    clock alone."""

    def get(self, block=True, timeout=None):
        return super().get(block, None if timeout is None else min(timeout, 0.02))


def own_clock(monkeypatch):
    """The clock of the reads of each customer apart (apart.py) replaced by the test's own, on the very branch
    production takes: no clock is given to each(), and the one it takes is the one a read's thread reads."""
    clock, each = OwnClock(), apart.Apart.each
    taken = tuple(clock if d is time.monotonic else d for d in each.__defaults__)
    assert taken != each.__defaults__, "each() takes its clock another way now"
    monkeypatch.setattr(each, "__defaults__", taken)
    monkeypatch.setattr(apart, "time", types.SimpleNamespace(monotonic=clock))
    monkeypatch.setattr(apart, "queue", types.SimpleNamespace(Queue=Woken, Empty=queue.Empty))
    return clock


class Gate(threading.Event):
    """S-1: an event the test opens: whoever waits at it waits until then, whatever bound it gives, or for HUNG (times
    over: T-1, a far side that must not end by itself before who waits for the end of a call has given it up)."""

    def __init__(self, times=1):
        super().__init__()
        self.times = times

    def wait(self, timeout=None):
        return super().wait(self.times * HUNG)


def held_at(monkeypatch, name, tenant, before=None):
    """ADR-0023 S-1: the store's method name waits, for tenant alone, at a gate of the test's - after before(), once -
    and then goes on: a store slow for as long as the test says, and no number of seconds. Returns (the gate, begun: a
    list that holds one thing once a call came to it)."""
    real, gate, begun = getattr(store.Store, name), Gate(), []

    def slow(self, *args, **kwargs):
        if (args[0] if args else kwargs.get("tenant")) == tenant and not gate.is_set():
            if not begun:
                begun.append(True)
                if before is not None:
                    before()
            assert gate.wait(), "the test's gate was never opened"
        return real(self, *args, **kwargs)
    monkeypatch.setattr(store.Store, name, slow)
    return gate, begun


def until(event, said):
    """Waits for an event of the test's (event() true); HUNG alone ends the wait, and fails the test."""
    ends = time.monotonic() + HUNG
    while not event():
        assert time.monotonic() < ends, "it never came: %s" % said
        threading.Event().wait(0.005)


def begun_of(monkeypatch, reads):
    """ADR-0023 R-2: every read begun of those of each customer apart, as (kind, tenant), from now on - so that one not
    yet begun is told from one that ended."""
    begun = set()

    class Marked(set):
        def add(self, read):
            begun.add(read)
            super().add(read)
    with reads._lock:
        monkeypatch.setattr(reads, "_running", Marked(reads._running))
    return begun


def ended_of(reads, kind, tenant, then=None):
    """Whether no read of that kind of that customer runs - one not yet begun is not told from one that ended
    (begun_of) - and then(), done while none can begin or end."""
    with reads._lock:
        if (kind, tenant) in reads._running:
            return False
        if then is not None:
            then()
        return True
