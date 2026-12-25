# HANDOFF - P14.1  (the field's first word after 0.22.0: ADR-0028; 2026-12-25)

Task: build ADR-0028 decisions 1 to 6, so that the stack's tip is green on GitHub's Linux and Windows and
a store's move that fails says why.

Read first: docs/specs/ADR-0028-the-fields-first-word-after-0.22.0.md (whole). GitHub's own output of the
two runs (read with `gh api repos/omanras/raqib2/actions/jobs/ID/logs`): the stack's tip - Linux job
159758782477, Windows job 159758782211; the first branch - Linux job 159758773561.

Scope: raqib2/  packaging/linux/  tests/  README.md  docs/review/2026-12-25-P14.1-questions.md
       .github/workflows/gate.yml - its two time limits alone, each to 45 (decision 7), with their test

In order:
1. Decision 1: tests/test_stores.py, the test that changes a file's owner; then every other test that
   needs root and does not say so (the rig runs all as root: run the tests once as another user to find them).
2. Decisions 2, 3: the five test files Windows did not load; the notice's test run as root.
3. Decisions 4, 5: the move and the split say the database's own words on the terminal; a move run again
   takes up what a failed step left. Decision 6: the install's words.
4. The older test of two takers of the first run allows the closing's true line (ADR-0024 G-1; the same
   change stands on claude/P13.4, commit 0edebad, in tests/test_server_store.py: take it as it is).

Rules: nothing kept, chained, sent or exported changes by a byte. The database's words go to the terminal
alone. No table, no column, no change of any store's form. No dependency added. No existing test weakened
or removed: a test skipped where it has no rights still holds all it held with them. No design answered
locally. No real name, host or address; no path of this machine. Stop only programs you started. Not pushed.

Exit: tools/gate.sh green both ways (SQLite; then with RAQIB2_TEST_DATABASES on the rig's PostgreSQL, only if
pg_isready answers), one at a time. ONE commit `landed: P14.1 ...` or `STOP: P14.1 ...`, the tree clean.
