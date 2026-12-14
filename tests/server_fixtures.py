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
import re

from raqib import event, eventlog

from raqib2.server import store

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
    """The tests' own: drop the store's tables, and nothing else, from the database at url."""
    engine = store._engine(url)
    try:
        store.metadata.drop_all(engine)
    finally:
        engine.dispose()


def refuse_held(url):
    held = held_tables(url)
    if held:
        raise GivenNotEmpty("the database given to the tests holds %d table(s); the tests take only a database "
                            "that holds none, and nothing in it was touched" % len(held))


def tamper(url, change):
    """Change a stored row by hand, as one who holds the database could (T-9): change(store) is a statement made
    of the store's own tables and the library's names the store holds."""
    engine = store._engine(url)
    try:
        with engine.begin() as c:
            c.execute(change(store))
    finally:
        engine.dispose()


def database(param, tmp_path):
    """For a fixture: the URL of the param-th database of the run; a given one refused unless it holds no table,
    and emptied of the store's tables after."""
    if param == 0:
        yield sqlite_url(tmp_path)
        return
    url = GIVEN[param - 1]
    refuse_held(url)
    try:
        yield url
    finally:
        drop(url)


# ADR-0017 A-1: the tables each step of the store makes - the store "as an older number left it" is this number's with
# the later steps' tables taken away and its form written back (not a store truly made by an older number's code)
STEP_TABLES = {1: ("RUN_VALUES", "CHAINS"), 2: ("OUTPUTS", "OUTPUT_PRIVATE"),
               3: ("GROUPS", "MEMBERS", "POLICIES", "POLICY_SAID"), 4: ("PLACES_SAID",), 5: ("NOTICES_SAID",),
               6: ("EVENT_FIELDS",), 7: ("CASES", "CASE_ITEMS", "CASE_NOTES", "CASE_ACTS"),
               8: ("TENANT_TIME", "PROVIDER_TIME"), 9: ("OUTPUT_FORM",), 10: ("READ_TOKENS", "READ_HOURS"),
               11: ("RUN_MARKS", "COLLECTS_SAID", "COLLECTIONS", "COLLECTED"),
               12: ("SSO", "SSO_ROLES", "SSO_PRIVATE", "ACCOUNT_WAYS", "SSO_PENDING", "SSO_FRESH")}   # ADR-0022


def older(url, version):
    """The store at url set back to the form version: every table and index a later step makes, dropped (each step's
    own, in the order backwards), and its form written."""
    engine = store._engine(url)
    try:
        with engine.begin() as c:
            for step in range(store.VERSION - 1, version - 1, -1):
                if step == 6:
                    for index in store.SEVENTH_INDEXES:
                        index.drop(c)
                if step == 8:   # ADR-0018 decision 9: the ninth form's indexes
                    for index in store.NINTH_INDEXES:
                        index.drop(c)
                for name in reversed(STEP_TABLES[step]):
                    getattr(store, name).drop(c, checkfirst=True)
            c.execute(store.update(store.SCHEMA).values(version=version, copying=None))
    finally:
        engine.dispose()


def moved(url):
    """The store at url moved forward by its one road (ADR-0017 A-1); the steps it said, as (from, to, got)."""
    said = []
    store.move(url, lambda before, after, got: said.append((before, after, got)))
    return said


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
