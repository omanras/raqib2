# HANDOFF - P15.5  (the console anew: the Alerts list; ADR-0029 Amendment O; 2026-12-27)

Task: build ADR-0029 Amendment O, O-1 to O-10.

Read first: docs/specs/ADR-0029-the-console-designed-anew.md (Amendment O is the task; L, M and N what it
stands on; G); docs/review/2026-12-27-P15.4b.md (SHOULD 1, 2, 5, 6, 7 are O-1);
raqib2/server/templates/findings.html, parts.html, fleet.html, base.html; the function of
raqib2/server/web.py that serves /findings; the findings' reads in raqib2/server/store.py.

Scope: raqib2/server/templates/  raqib2/server/static/console.css  raqib2/server/web.py
       raqib2/server/words.py  raqib2/server/store.py (O-5's filters of the findings' read alone)
       tests/  docs/review/2026-12-27-P15.5-questions.md

In order:
1. O-1: N-3's five.
2. O-5: the filters of the read; their links; the pages keep them. O-6: where "Open" leads.
3. O-2, O-3, O-4: the two short heads; what a row shows; "More"; the plain words.
4. O-7, O-8, O-9. O-10: the tests, each change named.

Rules: no script; nothing fetched from outside; no value or word the page shows today leaves the page; no
address, act, guard or right changes but O-9's link; nothing kept, chained, sent or exported changes by a
byte; rule 11 at every read; rule 4; no verdict of calm (Amendment G); no table, no column, no change of
a store's form, no dependency. No existing test weakened or removed. No design answered locally. No real
name, host or address; no path of this machine. Stop only programs you started. Not pushed.

Exit: tools/gate.sh green both ways, the PostgreSQL way on the committed tree itself (write your paper
before the gate; the gate's results in the commit's body alone); T-2 for the tests it names. ONE commit
`landed: P15.5 ...` or `STOP: P15.5 ...`, the tree clean.
