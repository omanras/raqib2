"""ADR-0020 decision 21 (P7.1): the time of the reading API's lists of 200 at about a hundred thousand kept lines of one
tenant. Not a test, and not collected by the gate (its name is no test's): run by hand,

    python tests/measure_reading.py --db URL [--lines 100000]

with engine/ and tests/ on the path, into a database that holds no table (a SQLite file is made where it is not
there; any other is emptied of the store's tables after). The store is filled as tests/measure_investigation.py fills
it; the requests go through the console's whole app in process (starlette's test client: no TLS, no socket), each
with its record's hour and counts written as a reader's are. What it prints is times, in milliseconds, the median of
five of each, and the rows given."""

import argparse
import json
import sys

from starlette.testclient import TestClient

import measure_investigation as mi
import server_fixtures as fx
from raqib2.server import reading, store, web, words


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--db", required=True)
    parser.add_argument("--lines", type=int, default=100000)
    args = parser.parse_args(argv)
    if store.kind(args.db) != "sqlite":
        fx.refuse_held(args.db)
    s = store.open(args.db)
    now = mi.written(mi.at(mi.SECONDS))
    web.now = lambda: now   # the console's one clock, at the end of the lines' seven days
    try:
        tenant = store.new_tenant_id()
        s.tenant_add(tenant, "Measured organisation", mi.written(mi.at(0)))
        mi.fill(s, tenant, args.lines, print)
        number = s.case_make(tenant, "measured case", now, "measurer", lambda n: "made")
        s.case_add(tenant, number, now, "measurer", lambda g: "added", lines=list(range(1, 1001)))
        said = store.statistics(args.db)   # ADR-0020 A-11: the times taken with the statistics in place
        print("statistics: %s" % ("read" if said is None else said))
        token, id, digest = reading.made_token(tenant)
        s.read_token_add(tenant, id, digest, "measurer", "measurer", now, mi.written(mi.at(mi.SECONDS + 86400)),
                         list(store.READ_KINDS), None, ("measurer", "made"))
        c = TestClient(web.app(s), base_url="https://console.example")
        heads = {"authorization": "Bearer " + token}
        month = {"since": mi.written(mi.at(mi.SECONDS - 31 * 86400 + 1)), "until": now}
        week = {"since": mi.written(mi.at(0)), "until": now}
        first = c.post(reading.PREFIX + "alarms", content=json.dumps(month), headers=heads).json()
        cases = [
            ("alarms, 31 days, the first 200", "alarms", month),
            ("alarms, 31 days, the next 200 (sealed)", "alarms", dict(month, next=first["next"])),
            ("alarms, 31 days, a rule", "alarms", dict(month, rule="MADE-RULE-3")),
            ("alarms, 31 days, words found rarely (to the bound)", "alarms", dict(month, words="rare words")),
            ("findings, 31 days", "findings", month),
            ("endpoints", "endpoints", {}),
            ("timeline, one endpoint, seven days", "timeline", dict(week, endpoint="endpoint-7.example")),
            ("cases", "cases", {}),
            ("reports, alarms, the last seven days", "reports", {"report": "alarms"}),
        ]
        print("database: %s; lines: %d" % (store.kind(args.db), args.lines))
        for title, kind, body in cases:
            ms, got = mi.timed(lambda: c.post(reading.PREFIX + kind, content=json.dumps(body), headers=heads))
            said = got.json()
            print("%-55s %9.1f ms   (status %d, rows %s, next %s)" % (
                title, ms, got.status_code, len(said.get("rows", said.get("tables", []))),
                "none" if said.get("next", words.READ_UNSAID["next"]) == words.READ_UNSAID["next"] else "sealed"))
        ms, got = mi.timed(lambda: c.get(reading.PREFIX + "cases/%d" % number, headers=heads))
        print("%-55s %9.1f ms   (status %d, lines %d)" % ("a case by its number, 1000 lines", ms, got.status_code,
                                                         len(got.json()["row"]["lines"])))
        # ADR-0020 A-5: what binding costs, by what was wrong - each from a source of its own (behind an origin), so no
        # wait of a source answers first; the median of 51 of each
        behind = TestClient(web.app(s, origin="https://console.example"), base_url="https://console.example")
        secret = token.rsplit(".", 1)[1]
        wrong = secret[:-1] + ("A" if secret[-1] != "A" else "B")
        sources = iter(range(10 ** 6))
        for title, given in (("bind: a tenant not held", "%s.%s.%s.%s" % (reading.TOKEN_WORD, "ab" * 16, id, secret)),
                             ("bind: an id not held in a tenant held", "%s.%s.%s.%s" % (
                                 reading.TOKEN_WORD, tenant, "cd" * 16, secret)),
                             ("bind: a held id, a secret not right (counted)", "%s.%s.%s.%s" % (
                                 reading.TOKEN_WORD, tenant, id, wrong))):
            times = []
            for _ in range(51):
                n = next(sources)
                begun = mi.time.perf_counter()
                got = behind.post(reading.PREFIX + "cases", content="{}", headers={
                    "authorization": "Bearer " + given, "x-forwarded-for": "198.51.100.%d" % (n % 250 + 1) if n < 250
                    else "203.0.113.%d" % (n % 250 + 1)})
                times.append((mi.time.perf_counter() - begun) * 1000)
                assert got.status_code in (401, 429), got.status_code
            print("%-55s %9.2f ms   (median of %d)" % (title, mi.statistics.median(times), len(times)))
    finally:
        s.close()
        if store.kind(args.db) != "sqlite":
            fx.drop(args.db)
    return 0


if __name__ == "__main__":
    sys.exit(main())
