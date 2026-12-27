# HANDOFF - P15.4b  (the Endpoints list: the fixes of its review; ADR-0029 Amendment M; 2026-12-27)

Task: build ADR-0029 Amendment M, M-1 to M-8.

Read first: docs/specs/ADR-0029-the-console-designed-anew.md (Amendment M; L for what it amends);
docs/review/2026-12-27-P15.4.md (MUST 1; SHOULD 1 to 5, with their files and lines).

Scope: raqib2/server/templates/  raqib2/server/static/console.css  raqib2/server/web.py
       raqib2/server/words.py  tests/  docs/review/2026-12-27-P15.4b-questions.md

In order:
1. M-1: the three pages answer under an endpoint that says "not the policy's" with no refusal kept; the
   row says what it said; a test of each page, the endpoint silent and not.
2. M-2: the Overview's rows by the list's read under its filters; how many more, as a link; its "About".
   M-3: the strip's and the Overview's counts open the list under that filter.
3. M-4: a Find not used is said. M-5: a place not watched, in sight in "Cannot see". M-6: the two words
   in the glossary. M-7: none heard, said under a refused filter too.
4. M-8: "More" opened at 1366; the group's menu at 420.

Rules: no script; nothing fetched from outside; no value or word the page shows today leaves the page; no
address, act, guard or right changes but M-3's links; nothing kept, chained, sent or exported changes by a
byte; rule 11 at every read; rule 4; no verdict of calm (Amendment G); raqib2/server/store.py and api.py
are not touched. No existing test weakened or removed. No design answered locally. No real name, host or
address; no path of this machine. Stop only programs you started. Not pushed.

Exit: tools/gate.sh green both ways, the PostgreSQL way on the committed tree itself (write your paper
before the gate; the gate's results in the commit's body alone); T-2 for the tests it names. ONE commit
`landed: P15.4b ...` or `STOP: P15.4b ...`, the tree clean.
