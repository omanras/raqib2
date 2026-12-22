# HANDOFF - P12.3  (the fixes of the review of P12.2; 2026-12-22)

Task: build ADR-0025 Amendment B (B-1 to B-5; B-1 is a must), ADR-0024 Amendment C (C-1 to C-7; C-1 is a
must) and ADR-0023 Amendment Q (Q-1, Q-2). Each product item with a test that fails without it.

Read first: docs/review/2026-12-22-P12.2.md (it names the file, the function and the line of each item);
ADR-0025 Amendments A and B; ADR-0024 Amendments B and C only; ADR-0023 Amendments P and Q only (its end).

Scope: raqib2/  tests/test_*.py  tests/server_fixtures.py  README.md
       docs/review/2026-12-22-P12.3-questions.md

In order:
1. B-1 (must): the test first - the API's report asked while the timer is late - seen red; then the mending.
   B-2: every road that leaves is made of text alone, in A-3's states.
2. C-1 (must): the tests first (the account removed and its name made again, two ways), seen red; then the
   mending. C-2, C-3, C-4.
3. B-3, B-4. C-5 (words). Q-2.
4. Tests alone: B-5, C-7, Q-1. README.

Rules: nothing kept, chained, sent or exported changes by a byte, an API's answer among them; no table, no
column, no change of any store's form: if one is needed, STOP and say why. No design answered locally: a
choice the letter leaves is built on the careful side and named in the questions file. No existing test
weakened or removed; each one changed is named with why. No real name, host or address; no path of this
machine in any file. No exploit code. Stop only programs you started, by their id. Not pushed.

Exit: tools/gate.sh green both ways (SQLite; then with RAQIB2_TEST_DATABASES on the rig's PostgreSQL, only if
pg_isready answers), one at a time. ONE commit `landed: P12.3 ...` or `STOP: P12.3 ...`, the tree clean.
