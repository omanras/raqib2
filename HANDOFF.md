# HANDOFF - P15.5b  (the Alerts list: the fixes of its review; ADR-0029 Amendment P; 2026-12-27)

Task: build ADR-0029 Amendment P, P-1 to P-5.

Read first: docs/specs/ADR-0029-the-console-designed-anew.md (Amendment P; O for what it amends);
docs/review/2026-12-27-P15.5.md (MUST 1; SHOULD 1 to 5, with their files and lines).

Scope: raqib2/server/templates/  raqib2/server/static/console.css  raqib2/server/web.py
       raqib2/server/words.py  tests/  docs/review/2026-12-27-P15.5b-questions.md

In order:
1. P-1: High, Medium or Low in sight only where that filter holds the line; "Other severity" for any
   other, the text as it came in "More"; "About this page"; the fixtures with a capital, on each database.
2. P-2: a line that breaks its chain, in sight in "What it is", the row's bar kept.
3. P-3: no "Alarms" link; its address answers as the whole list. P-4: the holes' counts open their list.
4. P-5: the walk over a first customer that holds alarms; the count past two hundred; a summary of spaces;
   a hole's severity in "More"; the two ways.

Rules: no script; nothing fetched from outside; no value or word the page shows today leaves the page; no
address, act, guard or right changes but P-4's link; nothing kept, chained, sent or exported changes by a
byte; rule 11 at every read; rule 4; no verdict of calm (Amendment G); raqib2/server/store.py and api.py
are not touched. No existing test weakened or removed. No design answered locally. No real name, host or
address; no path of this machine. Stop only programs you started. Not pushed.

Exit: tools/gate.sh green both ways, the PostgreSQL way on the committed tree itself (write your paper
before the gate; the gate's results in the commit's body alone); T-2 for the tests it names. ONE commit
`landed: P15.5b ...` or `STOP: P15.5b ...`, the tree clean.
