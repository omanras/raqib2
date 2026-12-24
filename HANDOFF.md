# HANDOFF - P13.5  (the fixes of the review of P13.4, and the leavings of P13.3; 2026-12-24)

Task: build ADR-0027 Amendment A (A-1 to A-10, A-12; five musts and the design's change), ADR-0024
Amendment G (G-1, G-2) and ADR-0026 Amendment C (C-1). The switch of the refusal stays off.

Read first: docs/review/2026-12-24-P13.4.md (it names the file, the function and the line of each item);
docs/specs/ADR-0027-refusing-an-open-the-design.md (whole, with Amendment A); ADR-0024 Amendment G and
ADR-0026 Amendment C (the ends of their files); docs/review/2026-12-23-P13.4-questions.md.

Scope: engine/raqib/  engine/tests/  raqib2/cli.py  tests/test_server_store.py  tests/test_cli*.py
       tests/measure_refusal.py  tests/test_measure_refusal.py  README.md
       docs/review/2026-12-24-P13.5-questions.md

In order:
1. A-1 (must): which trees are an agent's for a refusal - the engine's classes read and named first, a test
   that a person's browser, editor and shell are never refused, seen red. A-2 (must): an ancestor shown.
2. A-6: the opener's parents read at the event, each shown, to a bound. A-9.
3. A-3 (must): the guard in a session of its own; a listener truly stopped, under the rails.
4. A-4, A-5 (musts): removed is not moved out; the last word of a place is its true state. A-7, A-8.
5. A-10's words; A-12's tests. G-1, G-2. C-1.

Rules: the switch is off and nothing in the tree turns it on outside a test. Nothing else stops anything
(D-1). No dependency added. Real tests of the kernel's events watch only folders they made, under a guard
apart and the kernel's timer, and are skipped and counted where rights are not given. The measure is not
run. No design answered locally: where a class of tree is in doubt it is not refused. No existing test
weakened or removed. No real name, host or address; no path of this machine. No exploit code. Not pushed.

Exit: tools/gate.sh green both ways (SQLite; then with RAQIB2_TEST_DATABASES on the rig's PostgreSQL, only if
pg_isready answers), one at a time. ONE commit `landed: P13.5 ...` or `STOP: P13.5 ...`, the tree clean.
