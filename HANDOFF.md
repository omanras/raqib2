# HANDOFF - P14.5  (a making by the address given now; one bound on every system: ADR-0028 D; 2026-12-26)

Task: build ADR-0028 Amendment D, D-1 to D-5, closing the two musts of the review of P14.4.

Read first: docs/specs/ADR-0028-the-fields-first-word-after-0.22.0.md (Amendment D whole; C for what it
amends); docs/review/2026-12-25-P14.4.md (MUST 1, 2; SHOULD 1 to 9, with their files and lines; q-1, q-2).

Scope: raqib2/  tests/  tools/gate.py  README.md  docs/review/2026-12-26-P14.5-questions.md

In order:
1. D-1: a making connects by the address given now, whole; the kept address tells the place alone. Tests
   correct a wrong user and a missing option; the test that held the opposite is changed and named.
2. D-2: the agent's request - each read and each write given what is left of the request's bound. The mend
   in the tests' far side for Windows is taken back, whole: the far side never ends by itself. The README's
   words of the bound made true. The same for the console's call to an output (tests/test_output.py's
   test of its one bound did not end at its bound on GitHub's Windows, once, on P15.1's commit).
3. D-3: `server init --unless-made` at a link to a store that is whole reads as before C-5.
4. D-5: the row removed only while it is being made, in that same write; a first run whose adding another
   finished shows no code; the test of a place taken made with the real removal on SQLite.
5. D-4: the words (SHOULD 3, 4, 5, 6, 8, 9).

Rules: nothing kept, chained, sent or exported changes by a byte. No table, no column, no change of any
store's form. No dependency added. No existing test weakened or removed. Rule 5: the agent's capture path
makes no network call, and no judgement waits for the server. On the rig the gate, told no part, runs all and
says no skip. No design answered locally. No real name, host or address; no path of this machine. Stop only
programs you started. Not pushed.

Exit: tools/gate.sh green both ways (SQLite; then with RAQIB2_TEST_DATABASES on the rig's PostgreSQL, only if
pg_isready answers), one at a time. ONE commit `landed: P14.5 ...` or `STOP: P14.5 ...`, the tree clean.
