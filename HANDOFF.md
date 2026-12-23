# HANDOFF - P13.4  (refusing an open on Linux: the helper's second listener; ADR-0027; 2026-12-23)

Task: build ADR-0027 decisions 1, 2, 3, 5, 7 and the lines of decision 6, in the engine, behind a switch
that nothing turns on. No rule, no alarm, no console setting in this task (they are P13.5 and P13.6).

Read first: docs/specs/ADR-0027-refusing-an-open-the-design.md (whole); ADR-0026 Amendments A and B;
docs/measurements/2026-12-23-refusing-an-open.md; ADR-0014 decisions 2, 3, 5; engine/raqib/protected.py and
its tests (engine/tests/test_protected*.py); tests/measure_refusal.py for the interface and the rails.

Scope: engine/raqib/  engine/tests/  README.md  docs/review/2026-12-23-P13.4-questions.md

In order:
1. Decision 10's rails for the tests, first: a guard and the kernel's timer, folders of the test's own.
2. Decision 1: the second listener, and the answer from the watch's own record. Decision 2: who is let go.
3. Decision 3: the bound of every answer; the guard that ends a listener that stopped answering; the fall
   back to watched. Decision 7. The lines of decision 6 (refused; let go for want of time; ended; overflowed).
4. Tests both ways for each, under the rails and without rights where a stand-in serves. README: built,
   its switch off, NOT merged as working, NOT measured beyond the rig.

Rules: the switch is off and nothing in the tree turns it on outside a test. Nothing else stops anything
(D-1): no process ended, nothing isolated, nothing removed. No dependency added. Tests that ask the kernel's
permission events watch only folders they made and are skipped, and counted, where rights are not given.
No design answered locally. No existing test weakened or removed. No real name, host or address; no path
of this machine in any file. No exploit code. Stop only programs you started, by their id. Not pushed.

Exit: tools/gate.sh green both ways (SQLite; then with RAQIB2_TEST_DATABASES on the rig's PostgreSQL, only if
pg_isready answers), one at a time. ONE commit `landed: P13.4 ...` or `STOP: P13.4 ...`, the tree clean.
