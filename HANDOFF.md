# HANDOFF - P15.4  (the console anew: the Endpoints list; ADR-0029 Amendment L; 2026-12-27)

Task: build ADR-0029 Amendment L, L-1 to L-8.

Read first: docs/specs/ADR-0029-the-console-designed-anew.md (Amendment L is the task; A's A-9, G and K
what it stands on); raqib2/server/templates/fleet.html, overview.html, enrolment.html, base.html; the
function of raqib2/server/web.py that serves /fleet; the endpoints' read in raqib2/server/store.py.

Scope: raqib2/server/templates/  raqib2/server/static/console.css  raqib2/server/web.py
       raqib2/server/words.py  raqib2/server/store.py (L-3's order and filters of the endpoints' read)
       tests/  docs/review/2026-12-27-P15.4-questions.md

In order:
1. L-3, L-4: the read's order and filters; the filters' links; how many, and the pages.
2. L-1, L-2: what a row shows; "More"; the plain words.
3. L-5, L-6: nothing to show; the page's widths.
4. L-7: the Overview's rows of all; K-2's three. L-8: the tests, each change named.

Rules: no script; nothing fetched from outside; no value or word the page shows today leaves the page; no
address, act, guard or right changes; nothing kept, chained, sent or exported changes by a byte; rule 11 at
every read; rule 4; no verdict of calm (Amendment G); no table, no column, no change of a store's form, no
dependency. No existing test weakened or removed. No design answered locally. No real name, host or address;
no path of this machine. Stop only programs you started. Not pushed.

Exit: tools/gate.sh green both ways, the PostgreSQL way on the committed tree itself (write your paper
before the gate; the gate's results in the commit's body alone); T-2 for the tests it names. ONE commit
`landed: P15.4 ...` or `STOP: P15.4 ...`, the tree clean.
