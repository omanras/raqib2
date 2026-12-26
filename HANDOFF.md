# HANDOFF - P14.7  (a test that fails every statement, made in parts; three leavings; 2026-12-26)

Task: build ADR-0028 Amendment F, F-1 and F-2. Tests, the gate's words and the README alone.

Read first: docs/specs/ADR-0028-the-fields-first-word-after-0.22.0.md (Amendment F);
docs/review/2026-12-26-P14.6.md (SHOULD 2, 3, 4, with their files and lines).

Scope: tests/  tools/gate.py  README.md  docs/review/2026-12-26-P14.7-questions.md

In order:
1. F-1: tests/test_store_making_p143.py (an adding failed at each statement; an init failed at each), and
   the like in tests/test_store_move_p141.py and tests/test_store_making_p144.py, _p145.py where a test
   fails every statement: a parameter shares the statements among parts; a test holds that the parts are
   together every statement and share none. Say in your paper how long each part takes on the rig.
2. F-2: the README's sentence; the gate's line and the Linux-alone file's head; the strip read in the answer
   that says the factor is on.

Rules: no line of the product changes but the gate's own words. No existing test weakened or removed: the
same statements, the same assertions, the same counts. On the rig the gate, told no part, runs all and says
no skip. No design answered locally. No real name, host or address; no path of this machine. Stop only
programs you started. Not pushed.

Exit: tools/gate.sh green both ways (SQLite; then with RAQIB2_TEST_DATABASES on the rig's PostgreSQL, only if
pg_isready answers), one at a time. ONE commit `landed: P14.7 ...` or `STOP: P14.7 ...`, the tree clean.
