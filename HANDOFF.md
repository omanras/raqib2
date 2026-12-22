# HANDOFF - P12.2  (the fixes of the review of P11.2 and P12.1; 2026-12-22)

Task: build ADR-0025 Amendment A (A-1 to A-6: two musts), ADR-0024 Amendment B (B-1 to B-5) and ADR-0023
Amendment P (P-1 to P-5). Each product item with a test that fails without it.

Read first: docs/specs/ADR-0025-a-time-shown-in-the-organisations-own-time.md (whole, with Amendment A);
ADR-0024 Amendments A and B only; ADR-0023 Amendments O and P only (the end of that file);
docs/review/2026-12-22-P12.1.md (it names the file, the function and the line of each item).

Scope: raqib2/  tests/test_*.py  tests/server_fixtures.py  README.md
       docs/review/2026-12-22-P12.2-questions.md

In order:
1. A-3's test first (every page read under a zone not UTC, with the states that show the words): seen red.
2. A-1 (must): every time in words made in code. A-2 (must): the zone is the page's. A-4, A-5.
3. B-2, B-3, B-1: what a session's making reads again; no fault page; nothing written before the tie is read.
4. B-4. P-1, P-2, P-3. P-4's README words.
5. P-5: the two tests rest on events, not on a margin of time. A-6 and B-5: tests.

Rules: nothing kept, chained, sent, exported or logged changes by a byte; no table, no column, no change of
any store's form: if one is needed, STOP and say why. No design answered locally: a choice the letter leaves
is built on the careful side and named in the questions file. No existing test weakened or removed; each one
changed is named with why. No real name, host or address; no path of this machine in any file. No exploit
code. Stop only programs you started, by their id. Not pushed.

Exit: tools/gate.sh green both ways (SQLite; then with RAQIB2_TEST_DATABASES on the rig's PostgreSQL, only if
pg_isready answers), one at a time. ONE commit `landed: P12.2 ...` or `STOP: P12.2 ...`, the tree clean.
