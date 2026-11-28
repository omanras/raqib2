# HANDOFF - P1.2c  the store's and the console's reviews, fixed  (2026-11-28)

Task: make the store and the console as their two reviews were ruled. Read, whole and first:
  docs/specs/ADR-0002-the-store-over-many-databases.md "Amendment A" (A-1 to A-6; A-7 is recorded, not built)
  docs/specs/ADR-0003-the-console-a-web-system.md "Amendment B" (B-1 to B-12; B-13 is recorded)
The packets they answer, for the detail of each finding: docs/review/2026-11-28-P1.1.md and -P1.2b.md.
The store first, the console on it after. Nothing of the store is released: schema version 1 still, no step.

Scope:
  raqib2/ (the whole)   tests/ (the whole)   pyproject.toml

Expect:
  F1 ADR-0002 A-1: one writer of a tenant at a time; a take ends taken, held or conflict; tested with
     writers at once on every database the tests are given.
  F2 A-2: a database the store cannot use is said in the store's own words and ends 2; the encoding asked
     at open, any but UTF-8 refused. The tests' PostgreSQL URL now names a UTF8 database, with no option.
  F3 A-3: the line kept as bytes with its reason; names unique on a digest; byte bounds; the samples that
     differ by product in the tests.
  F4 A-4: the copy - a still source, the target marked while copied, what "agree" compares, an untested
     kind only by a word of its own, any failure ends 2.
  F5 A-5 and A-6: `drop` out of the product; the copy's methods named; a store opened to be read refuses
     every writer; the tenant-column test; the tests refuse a database that holds a table.
  F6 ADR-0003 B-1 to B-3 and B-7 to B-10: signing in, sessions, the proxy's origin, the digest.
  F7 B-4 to B-6 and B-11: alarms beyond the page shown, what a finding is, the log, the store off the loop.
  F8 B-12's tests. No test skips. tests/seed_console.py still seeds a store a person can sign in to.

Samples that offend are built from parts at run time. ASCII. No real name of anything in any file.
Gate: `PYTHON=$VENV/bin/python tools/gate.sh` green, with and without RAQIB2_TEST_DATABASES. Install nothing.
Questions: docs/review/2026-11-28-P1.2c-questions.md; one that does not stop the build is written and the
build goes on. ONE commit at the end: `landed: P1.2c ...` or `STOP: ...`.
