# HANDOFF - P15.7b  (the forms, and Groups and policies: the fixes of their review; ADR-0029 V; 2026-12-28)

Task: build ADR-0029 Amendment V, V-1 to V-8.

Read first: docs/specs/ADR-0029-the-console-designed-anew.md (Amendment V; U for what it amends);
docs/review/2026-12-28-P15.7.md (MUST 1 and 2; SHOULD 1 to 7, with their files and lines). To read what an
act does: raqib2/server/store.py, output.py and web.py, read only.

Scope: raqib2/server/templates/  raqib2/server/static/console.css  raqib2/server/web.py
       raqib2/server/words.py  tests/  docs/review/2026-12-28-P15.7b-questions.md

In order:
1. V-2, V-3: the two sentences that are not true, made true; a test of each.
2. V-1: every sentence of what an act changes walked against its act's code; the paper names the lines.
3. V-4, V-5, V-6, V-7.
4. V-8: a refused act gives back what was typed, never the password or the code.

Rules: no script; nothing fetched from outside; no value or word a page shows today leaves it but a sentence
this ruling mends; no address, act, guard or right changes; nothing kept, chained, sent or exported changes
by a byte; rule 11 at every read and act; rule 4; no verdict of calm (Amendment G); raqib2/server/store.py
and api.py are not touched. No existing test weakened or removed. No design answered locally. No real name,
host or address; no path of this machine. Stop only programs you started. Not pushed.

Exit: tools/gate.sh green both ways, PostgreSQL in three parts (T-3), on the committed tree (write your
paper before the gate; the gate's results in the commit's body alone); T-2 for the tests it names. ONE
commit `landed: P15.7b ...` or `STOP: P15.7b ...`, the tree clean.
