# HANDOFF - P12.4  (the leavings of the review of P12.3; 2026-12-22)

Task: build ADR-0024 Amendment D (D-1 to D-9, D-11), ADR-0023 Amendment R (R-1, R-2) and ADR-0025
Amendment C's C-2. Each product item with a test that fails without it.

Read first: docs/review/2026-12-22-P12.3.md (it names the file, the function and the line of each item);
ADR-0024 Amendments C and D only; ADR-0023 Amendments Q and R only (its end); ADR-0025 Amendment C.

Scope: raqib2/  tests/test_*.py  tests/server_fixtures.py  README.md
       docs/review/2026-12-22-P12.4-questions.md

In order:
1. D-6, D-7: the lines and alarms of a sign-in in the session's own write (the password's road; an account
   made an administrator by its first sign-in's claims).
2. D-1: the first run's one write and its words. D-8, D-5: a store's failure never said as "no role"; the
   journal's line.
3. D-2, D-3, D-9, D-4: words where a write's answer is lost; no line of a wrong code without a key.
4. R-1, R-2, C-2. D-11's tests. README.

Rules: nothing kept, chained, sent or exported changes by a byte, an API's answer among them: new lines may
say new words; no line already written is touched. No table, no column, no change of any store's form: if
one is needed, STOP and say why. No design answered locally: a choice the letter leaves is built on the
careful side and named in the questions file. No existing test weakened or removed; each one changed is
named with why. No real name, host or address; no path of this machine in any file. No exploit code. Stop
only programs you started, by their id. Not pushed.

Exit: tools/gate.sh green both ways (SQLite; then with RAQIB2_TEST_DATABASES on the rig's PostgreSQL, only if
pg_isready answers), one at a time. ONE commit `landed: P12.4 ...` or `STOP: P12.4 ...`, the tree clean.
