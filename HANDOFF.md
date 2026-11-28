# HANDOFF - P1.1  the server's store, over many databases  (ADR-0002; D-8; 2026-11-28)

Task: build what docs/specs/ADR-0002-the-store-over-many-databases.md rules - its seven decisions, each as
its words say - and nothing else. Read it whole first, then docs/THREAT_MODEL.md T-4, T-6 and T-21.

Scope:
  raqib2/server/ (new)  raqib2/cli.py (new: `raqib2 db copy`, `raqib2 --version`)  pyproject.toml
  tests/ (new files); ONLY as E6 says: tools/gate.py, the workflow, tests/test_stdlib_only.py, test_workflow.py

Expect:
  E1 raqib2/server/store.py on SQLAlchemy Core (decision 1): open(url), the schema made and its version
     held (decision 5); no other module imports sqlalchemy (a test).
  E2 Decision 6's tables and the store's methods, the tenant first in each (decision 3): tenants; endpoints;
     events taken once (a line held is answered as held; one that does not continue its run's chain is
     kept and marked a break; the time of receipt beside the line); the administrators' record, chained,
     added to and never changed.
  E3 A test walks every public method of the store: a second tenant reads nothing of the first and changes
     nothing of it; it fails if a method is added without being named in it.
  E4 `raqib2 db copy --from URL --to URL` (decision 4), every sentence tested: SQLite to SQLite always,
     SQLite to PostgreSQL and back where both are given.
  E5 Every store test runs for SQLite and for each database in RAQIB2_TEST_DATABASES (decision 7); none
     skips. Times are passed in, never read inside a method.
  E6 Decision 7: pyproject.toml's `server` and `postgresql` extras at the exact versions in $VENV;
     tests/test_stdlib_only.py holds raqib2/server/ to those and the rest to the standard library; the
     workflow's install line reads the `server` extra too. tools/gate.py only if a check wrongly refuses.

Samples that offend are built from parts at run time. ASCII. No real name of anything: a URL in a test or
a document is SQLite's or a .example host's; real ones come from the environment alone.
Gate: `PYTHON=$VENV/bin/python tools/gate.sh` green, with and without RAQIB2_TEST_DATABASES. Install nothing.
Questions: docs/review/2026-11-28-P1.1-questions.md. ONE commit at the end: `landed: P1.1 ...` or `STOP: ...`.
