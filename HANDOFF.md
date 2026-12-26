# HANDOFF - P15.2b  (the Overview: the fixes of its review; ADR-0029 Amendment E; 2026-12-26)

Task: build ADR-0029 Amendment E, E-1 to E-8.

Read first: docs/specs/ADR-0029-the-console-designed-anew.md (Amendment E; D for what it amends);
docs/review/2026-12-26-P15.2.md (MUST 1; SHOULD 1 to 7, with their files and lines).

Scope: raqib2/server/templates/  raqib2/server/static/console.css  raqib2/server/web.py
       raqib2/server/words.py  raqib2/server/store.py (E-6's one count read alone)  tests/
       docs/review/2026-12-26-P15.2b-questions.md

In order:
1. E-1: one place through which every value a page writes goes; a character that cannot be written; the
   page's word of it; tests on the Overview, on Alerts and on an endpoint's page.
2. E-6: the strip's alarms as a count read; the Overview stops at its first wait.
3. E-3, E-5: the rows of what needs attention and their bounds; what the page may say.
4. E-2, E-4, E-7, E-8.

Rules: no script; nothing fetched from outside; no word a page says today is dropped; no guard or right
changes; nothing kept, chained, sent or exported changes by a byte; rule 11 at every read; rule 4: nothing
read as nought, nothing empty read as quiet; no table, no column, no change of a store's form, no
dependency. No existing test weakened or removed. No design answered locally. No real name, host or address;
no path of this machine. Stop only programs you started. Not pushed.

Exit: tools/gate.sh green both ways (SQLite; then with RAQIB2_TEST_DATABASES on the rig's PostgreSQL, only if
pg_isready answers), one at a time; T-2 (docs/DECISIONS.md) for the one test it names. ONE commit
`landed: P15.2b ...` or `STOP: P15.2b ...`, the tree clean.
