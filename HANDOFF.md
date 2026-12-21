# HANDOFF - P11.2  (the leavings of the review of P10.8 and P11.1; 2026-12-21)

Task: build ADR-0024 Amendment A (A-1 to A-9) and ADR-0023 Amendment O (O-1 to O-6). Each product item
with a test that fails without it.

Read first: docs/specs/ADR-0024-the-accounts-in-full.md (whole, with Amendment A);
docs/specs/ADR-0023-each-customers-store-its-own.md Amendments N and O only; docs/review/2026-12-21-P11.1.md.

Scope: raqib2/  tests/test_*.py  tests/server_fixtures.py  README.md
       docs/measurements/2026-12-15-stores.md  docs/review/2026-12-21-P11.2-questions.md

In order:
1. A-6: the session's making reads again what the sign-in rested on (both roads).
2. A-4: the administrator left holds a password. A-1, A-2: the name's form and the order of the guard.
3. A-7, A-8: the record's line names the tokens ended; the words of a role by the provider.
4. O-2: a destroy without --store-gone never follows a link. O-4: every close through the counting road.
5. O-1: the first judging's lock said once. O-3: README, and the tests on PostgreSQL.
6. Tests alone: A-3, A-5, A-9, O-5. Words alone: O-6, A-9's README line.

Rules: no table, no column, no change of any store's form: if one is needed, STOP and say why.
No measure is run. No design answered locally: a choice the letter leaves is built on the careful side and
named in the questions file. No existing test weakened or removed. No real name, host or address; no path
of this machine in any file. No exploit code. Stop only programs you started, by their id. Not pushed.

Exit: tools/gate.sh green both ways (SQLite; then with RAQIB2_TEST_DATABASES on the rig's PostgreSQL, only if
pg_isready answers), one at a time. ONE commit `landed: P11.2 ...` or `STOP: P11.2 ...`, the tree clean.
