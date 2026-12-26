# HANDOFF - P14.6  (the leavings of the review of P14.5 and P15.1, before the merge; 2026-12-26)

Task: build ADR-0028 Amendment E (E-1, E-3) and ADR-0029 Amendment C (C-1 to C-3). Small, and nothing else.

Read first: docs/specs/ADR-0028-the-fields-first-word-after-0.22.0.md (Amendment E);
docs/specs/ADR-0029-the-console-designed-anew.md (Amendment C); docs/review/2026-12-26-P14.5.md
(SHOULD 1 to 5 and 7 to 11, with their files and lines).

Scope: tests/  tools/gate.py  README.md  raqib2/server/templates/  raqib2/server/static/console.css
       raqib2/server/web.py  raqib2/server/words.py  docs/review/2026-12-26-P14.6-questions.md

In order:
1. E-1: the three tests of tests/test_store_making_p145.py that failed on GitHub's Windows (a link; the
   removal of a file held open, twice) moved whole to the gate's Linux-alone file, each named with its fact.
2. ADR-0029 C-1: no strip for a person who must still turn a second factor on, with its test. C-2: the three
   sentences of what an act does back in sight beside their acts, word for word. C-3: the print.
3. E-3: the README's words of a making begun again made true to SHOULD 1 to 5. No line of the product's code
   of a making changes.

Rules: no script; nothing fetched from outside; no word a page says is dropped; no address, act, guard or
right changes; nothing kept, chained, sent or exported changes by a byte; no table, no column, no dependency.
No existing test weakened or removed: a test moved holds all it held. On the rig the gate, told no part, runs
all and says no skip. No design answered locally. No real name, host or address; no path of this machine.
Stop only programs you started. Not pushed.

Exit: tools/gate.sh green both ways (SQLite; then with RAQIB2_TEST_DATABASES on the rig's PostgreSQL, only if
pg_isready answers), one at a time. ONE commit `landed: P14.6 ...` or `STOP: P14.6 ...`, the tree clean.
