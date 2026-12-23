# HANDOFF - P13.1  (refusing an open on Linux: the measure first; ADR-0026; 2026-12-23)

Task: build ADR-0026, decisions 1 to 6: a script that measures the kernel's permission events on opens,
within its rails, and the paper of what it printed on the rig. A measure alone: nothing of the product.

Read first: docs/specs/ADR-0026-refusing-an-open-what-is-measured-first.md (whole); the manual pages of the
interface on the rig (fanotify, fanotify_init, fanotify_mark); tests/measure_stores.py for the way a measure
script and its paper are written here (docs/measurements/2026-12-15-stores.md, its head alone).

Scope: tests/measure_refusal.py  tests/test_measure_refusal.py
       docs/measurements/2026-12-23-refusing-an-open.md  docs/review/2026-12-23-P13.1-questions.md

In order:
1. Decision 3's rails, with their test (it needs no rights and is run by the gate): seen red, then built.
2. Decision 4, (a) to (g), then decision 5: each measure printed by the script, run on the rig as root.
3. The paper: every number as the script printed it, with its count and its command; NOT measured said.

Rules: no file under raqib2/ changes; no dependency is added (the standard library alone). The script watches
only folders it made, lets go at once every event that is not of its own children, and ends its listening by
its own guard: run it first with the smallest counts. It is never run by the gate. No measure is said that
the committed script did not print. The paper says outcomes and no way of making them. No real name, host or
address; no path of this machine in any file. Stop only programs you started, by their id. Not pushed.

Exit: tools/gate.sh green both ways (SQLite; then with RAQIB2_TEST_DATABASES on the rig's PostgreSQL, only if
pg_isready answers), one at a time. ONE commit `landed: P13.1 ...` or `STOP: P13.1 ...`, the tree clean.
