"""Helpers of the store's tests (ADR-0002, decision 7); not a test module itself.

The databases of a run: SQLite always, and each URL RAQIB2_TEST_DATABASES names (apart by a space); a database
not named there is not a test, and none skips (ADR-0001 A-4). A database given is left as it was found: the
store's tables are dropped before and after each test. Events are written by the engine's own writer
(raqib.eventlog.EventLog), as an endpoint writes them, into a file made at run time.
"""

import os

from raqib import event, eventlog

from raqib2.server import store

GIVEN = os.environ.get("RAQIB2_TEST_DATABASES", "").split()
PARAMS = list(range(1 + len(GIVEN)))
IDS = ["sqlite"] + ["given%d-%s" % (i, url.split(":", 1)[0].split("+", 1)[0]) for i, url in enumerate(GIVEN, 1)]
ENGINE_VERSION = "0.17.0"


def at(second=0, minute=0):
    """A time in the one written form; tests pass times in, the store reads no clock."""
    return "2026-11-28T10:%02d:%02d.000Z" % (minute, second)


def sqlite_url(tmp_path, name="store.db"):
    return "sqlite:///" + (tmp_path / name).as_posix()


def database(param, tmp_path):
    """For a fixture: the URL of the param-th database of the run; a given one emptied of the store's tables
    before and after."""
    if param == 0:
        yield sqlite_url(tmp_path)
        return
    url = GIVEN[param - 1]
    store.drop(url)
    try:
        yield url
    finally:
        store.drop(url)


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
    return {"tenant": tenant, "name": name, "endpoint": endpoint, "host": host, "run": run, "lines": lines,
            "who": who, "word": word}


def marks(filled):
    """What of a tenant filled is its own and could be seen elsewhere only by a fault."""
    return [filled["tenant"], filled["name"], filled["endpoint"], filled["host"], filled["run"], filled["who"],
            "%s act" % filled["word"], "%s blind spot" % filled["word"], "%s-policy" % filled["word"]] + [
        event.digest(line) for line in filled["lines"]]


def everything(s, tenant):
    """All the store holds of one tenant, read by its own methods."""
    return {"tenant": s.tenant(tenant), "endpoints": s.endpoints(tenant), "events": s.events(tenant),
            "heads": s.heads(tenant), "record": s.record(tenant), "record_head": s.record_head(tenant),
            "record_check": s.record_check(tenant), "counts": [s.count(tenant, t) for t in store.ORDER],
            "rows": [s.rows(tenant, t) for t in store.ORDER]}
