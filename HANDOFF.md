# HANDOFF - P1.1  the server's store, over many databases  (ADR-0002; D-8; 2026-11-28)

Task: build what docs/specs/ADR-0002-the-store-over-many-databases.md rules - its seven decisions, each as
its words say - and nothing else. Read it whole first, then docs/THREAT_MODEL.md T-4, T-6 and T-21.

Scope:
  raqib2/server/ (new)  raqib2/cli.py (new: `raqib2 db copy`, `raqib2 --version`)  pyproject.toml
  tools/gate.py and .github/workflows/gate.yml (ONLY as E6 says)  tests/ (new files; and
  tests/test_stdlib_only.py and tests/test_workflow.py ONLY as E6 says)

Expect:
  E1 raqib2/server/store.py on SQLAlchemy Core (decision 1): open(url), the schema made and its version
     held (decision 5); no other module imports sqlalchemy (a test).
  E2 Decision 6's tables and the store's methods for them, the tenant first in each (decision 3): tenants;
     endpoints; events taken once, a line held answered as held, a line that does not continue its run's
     chain kept and marked a break, the server's time of receipt beside the line; the administrators'
     record, chained, added to and never changed (no method changes or removes a line of it).
  E3 A test that walks every public method of the store and shows a second tenant reads nothing of the
     first and changes nothing of it; it fails if a method is added without being named in it.
  E4 `raqib2 db copy --from URL --to URL` (decision 4), every sentence tested, copying SQLite to PostgreSQL
     and back where both are given, SQLite to SQLite always.
  E5 Every store test runs once for each database in RAQIB2_TEST_DATABASES and for SQLite (decision 7);
     none skips. Times are passed in (a clock argument), never read inside a method, so tests fix them.
  E6 Dependencies (decision 7): pyproject.toml's `server` extra (sqlalchemy at the exact version installed
     in $VENV) and `postgresql` extra (psycopg likewise); tests/test_stdlib_only.py holds raqib2/ outside
     raqib2/server/ and tools/ to the standard library, and raqib2/server/ to those extras; the workflow's
     install line reads the `server` extra from pyproject.toml too, and its test says so. tools/gate.py
     changes only if a check refuses what this task rightly adds.

Build offending samples from parts at run time. ASCII everywhere. No real name of anything: a database URL
in a test or a document is SQLite's, or uses a .example host; real ones come from the environment alone.
Gate: `PYTHON=$VENV/bin/python tools/gate.sh` green, with and without RAQIB2_TEST_DATABASES. Install nothing.
Design questions go to docs/review/2026-11-28-P1.1-questions.md (rule 8), not into the code.
End with ONE commit, `landed: P1.1 ...` or `STOP: ...`, on this branch; the tree clean.
