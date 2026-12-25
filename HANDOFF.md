# HANDOFF - P14.3  (Windows' tests in parts; a making that failed: ADR-0028 Amendment B; 2026-12-25)

Task: build ADR-0028 Amendment B, B-1 to B-6, so that GitHub's Windows can be read and a failed making is
taken up again.

Read first: docs/specs/ADR-0028-the-fields-first-word-after-0.22.0.md (Amendment B, whole);
docs/review/2026-12-25-P14.2.md (SHOULD 1 to 9); docs/review/2026-12-25-P14.2-questions.md (q-1, q-2, q-5).

Scope: tools/gate.py  tests/  .github/workflows/gate.yml  raqib2/  packaging/linux/  README.md
       docs/review/2026-12-25-P14.3-questions.md

In order:
1. B-1, B-2: the gate told a part; the workflow's four Windows jobs; a run ended says where it stood. The
   tests that hold the workflow and check (f) change with them, each change named.
2. B-3: the unit read before a move; a state not read, or a wait that ends, refuses the move.
3. B-4: the adding of a customer and the first making of a store write their mark first; a file of no byte;
   a refusal names the file. P14.2's measure (71 of 77) turned into an adding that ends when run again.
4. B-5, B-6: the words on a database not tested; --end-before; the gate's line; the workflow's words.

Rules: nothing kept, chained, sent or exported changes by a byte. No table, no column, no change of any
store's form. No dependency added. No existing test weakened or removed; no test left out of every part.
On the rig the gate, told no part, runs all and says no skip. No design answered locally. No real name, host
or address; no path of this machine; a runner's names and a machine's SID are never copied. Stop only
programs you started. Not pushed.

Exit: tools/gate.sh green both ways (SQLite; then with RAQIB2_TEST_DATABASES on the rig's PostgreSQL, only if
pg_isready answers), one at a time. ONE commit `landed: P14.3 ...` or `STOP: P14.3 ...`, the tree clean.
