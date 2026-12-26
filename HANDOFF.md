# HANDOFF - P15.3  (the console anew: the first run and Add machines; ADR-0029 Amendment I; 2026-12-26)

Task: build ADR-0029 Amendment I, I-1 to I-6.

Read first: docs/specs/ADR-0029-the-console-designed-anew.md (Amendment I is the task; A, C and G what it
stands on); raqib2/server/templates/first_run.html, enrolment.html, base.html, overview.html; the functions
of raqib2/server/web.py that serve /first-run and /enrolment; tests/test_console_frame.py, test_overview.py.

Scope: raqib2/server/templates/  raqib2/server/static/console.css  raqib2/server/web.py
       raqib2/server/words.py  tests/  tools/gate.py  .github/workflows/gate.yml
       docs/review/2026-12-26-P15.3-questions.md

In order:
1. I-1: the first run's page. I-2, I-3: Add machines in three steps; by hand beneath.
2. I-4: a busy store's own words. I-6: the two tests.
3. I-5: Windows' parts six; the slowest tests said by the gate; the tests of the workflow and of the gate's
   check (f) changed with them, each named.

Rules: no script; nothing fetched from outside; no word a page says today is dropped (a word moved stays
in the page); no address, act, guard or right changes; nothing kept, chained, sent or exported changes by a
byte; rule 11 at every read; rule 4; no table, no column, no dependency; raqib2/server/store.py is not in
the Scope. No existing test weakened or removed. No design answered locally. No real name, host or address;
no path of this machine. Stop only programs you started. Not pushed.

Exit: tools/gate.sh green both ways, the PostgreSQL way on the committed tree itself (write your paper
before the gate; the gate's results in the commit's body alone); T-2 for the tests it names. ONE commit
`landed: P15.3 ...` or `STOP: P15.3 ...`, the tree clean.
