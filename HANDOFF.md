# HANDOFF - P15.6  (the console anew: an endpoint's page; ADR-0029 Amendment R; 2026-12-27)

Task: build ADR-0029 Amendment R, R-1 to R-10.

Read first: docs/specs/ADR-0029-the-console-designed-anew.md (Amendment R is the task; decision 6; O, P and
Q what it stands on; G); docs/review/2026-12-27-P15.5b.md (SHOULD 1 to 4 are R-1);
raqib2/server/templates/endpoint.html, parts.html, findings.html, fleet.html, group.html, base.html; the
function of raqib2/server/web.py that serves /endpoint.

Scope: raqib2/server/templates/  raqib2/server/static/console.css  raqib2/server/web.py
       raqib2/server/words.py  tests/  docs/review/2026-12-27-P15.6-questions.md

In order:
1. R-1: Q-1's four.
2. R-2, R-3: the head, its alarms, its acts.
3. R-4, R-5: the links to the sections; the sections in order; the lines' rows; where "Open" lands.
4. R-6, R-7, R-8. R-10: the tests, each change named.

Rules: no script; nothing fetched from outside; no value or word the page shows today leaves the page; no
address, act, guard or right changes but R-5's mark; nothing kept, chained, sent or exported changes by a
byte; rule 11 at every read; rule 4; no verdict of calm (Amendment G); raqib2/server/store.py and api.py
are not touched. No existing test weakened or removed. No design answered locally. No real name, host or
address; no path of this machine. Stop only programs you started. Not pushed.

Exit: tools/gate.sh green both ways, PostgreSQL in three parts (T-3), on the committed tree (write your paper
before the gate; the gate's results in the commit's body alone); T-2 for the tests it names. ONE commit
`landed: P15.6 ...` or `STOP: P15.6 ...`, the tree clean.
