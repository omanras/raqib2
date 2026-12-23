# HANDOFF - P13.3  (the leavings of the review of P13.2; 2026-12-23)

Task: build ADR-0024 Amendment F (F-1 to F-9), ADR-0026 Amendment B (B-2, B-3, B-4's words) and ADR-0023
Amendment T (T-1). Each product item with a test that fails without it.

Read first: docs/review/2026-12-23-P13.2.md (it names the file, the function and the line of each item);
ADR-0024 Amendments E and F only; ADR-0026 Amendments A and B; ADR-0023 Amendments S and T only (its end).

Scope: raqib2/  tests/test_*.py  tests/server_fixtures.py  tests/measure_refusal.py  README.md
       docs/measurements/2026-12-23-refusing-an-open.md  docs/review/2026-12-23-P13.3-questions.md

In order:
1. F-1, F-2, F-7: the first run's readings and words. After them, the whole of the sign-in tests.
2. F-3, F-6, F-8. F-4: the command that prints the installation's record, read only. F-5. F-9.
3. T-1: the eight test files the review names; no assert that cannot fail.
4. B-2, B-3: the script's ends, the rails' test first. B-4: the paper's words. NO measure is run.

Rules: nothing kept, chained, sent or exported changes by a byte; a new line may say new words. No table, no
column, no change of any store's form: if one is needed, STOP and say why. The kept output of the measure
(the .txt) is not touched and the measure is not run. No design answered locally. No existing test weakened
or removed; each one changed is named with why. No real name, host or address; no path of this machine in
any file. No exploit code. Stop only programs you started, by their id. Not pushed.

Exit: tools/gate.sh green both ways (SQLite; then with RAQIB2_TEST_DATABASES on the rig's PostgreSQL, only if
pg_isready answers), one at a time. ONE commit `landed: P13.3 ...` or `STOP: P13.3 ...`, the tree clean.
