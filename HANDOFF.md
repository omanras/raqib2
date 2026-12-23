# HANDOFF - P13.2  (the leavings of the review of P12.4 and P13.1; 2026-12-23)

Task: build ADR-0026 Amendment A (A-2 to A-6), ADR-0024 Amendment E (E-1 to E-8) and ADR-0023 Amendment S.
Each product item with a test that fails without it.

Read first: docs/review/2026-12-23-P13.1.md (it names the file, the function and the line of each item);
ADR-0026 (whole, with Amendment A); ADR-0024 Amendments D and E only; ADR-0023 Amendment S (its end).

Scope: raqib2/  tests/test_*.py  tests/server_fixtures.py  tests/measure_refusal.py  README.md
       docs/measurements/2026-12-23-refusing-an-open.md  docs/measurements/2026-12-23-refusing-an-open.txt
       docs/review/2026-12-23-P13.2-questions.md

In order:
1. E-1, E-2: the first run. E-4: the password's road. E-5. After each, the whole of the sign-in tests.
2. E-3, E-6, E-7. E-8's tests.
3. S-1: no test rests on real seconds (the one named, then the search).
4. A-2 to A-5: the script and its test, the rails first. Then A-6: the measure run once on the rig as root,
   the smallest counts first; its output kept as the .txt beside the paper; the paper from that run alone.

Rules: nothing kept, chained, sent or exported changes by a byte; a new line may say new words. No table, no
column, no change of any store's form: if one is needed, STOP and say why. The measure's rails are not
loosened for any measure; the gate never runs it. No measure is said that the kept output does not hold.
No design answered locally. No existing test weakened or removed; each one changed is named with why. No
real name, host or address; no path of this machine in any file, the kept output among them. Not pushed.

Exit: tools/gate.sh green both ways (SQLite; then with RAQIB2_TEST_DATABASES on the rig's PostgreSQL, only if
pg_isready answers), one at a time. ONE commit `landed: P13.2 ...` or `STOP: P13.2 ...`, the tree clean.
