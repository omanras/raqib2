# HANDOFF - P15.7e  (the forms: no sentence beneath a refusal; a keys' address; ADR-0029 Y; 2026-12-28)

Task: build ADR-0029 Amendment Y, Y-1 to Y-3. Small: it takes one sentence out and mends two lines.

Read first: docs/specs/ADR-0029-the-console-designed-anew.md (Amendment Y; X-1 for what it amends);
docs/review/2026-12-28-P15.7d.md (MUST 1 and 2; q-1); tests/needs.py for Y-3.

Scope: raqib2/server/templates/  raqib2/server/static/console.css  raqib2/server/web.py
       raqib2/server/words.py  tests/  docs/review/2026-12-28-P15.7e-questions.md

In order:
1. Y-1: the sentence beneath a refusal, the part that decided where it stood and its list, taken out; the
   tests that asked for it changed to hold that it is not there.
2. Y-2: the keys' address on Settings, in both places; its test.
3. Y-3: the test of a refused page on a machine with no data of time zones.

Rules: no script; nothing fetched from outside; no value or word a page showed in 0.28.0 leaves it but
Y-2's part of the program's text; no address, act, guard or right changes; nothing kept, chained, sent or
exported changes by a byte; rule 11; rule 4; no verdict of calm (Amendment G); raqib2/server/store.py
and api.py are not touched. No existing test of 0.28.0 weakened or removed. No design answered locally.
No real name, host or address; no path of this machine. Stop only programs you started. Not pushed.

Exit: tools/gate.sh green both ways, PostgreSQL in three parts (T-3), on the committed tree (write your
paper before the gate; the gate's results in the commit's body alone); T-2 for the tests it names. ONE
commit `landed: P15.7e ...` or `STOP: P15.7e ...`, the tree clean.
