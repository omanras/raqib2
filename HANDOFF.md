# HANDOFF - P15.2d  (the Overview gives no verdict of calm; ADR-0029 Amendment G; 2026-12-26)

Task: build ADR-0029 Amendment G, G-1 to G-3.

Read first: docs/specs/ADR-0029-the-console-designed-anew.md (Amendment G);
docs/review/2026-12-26-P15.2c.md (MUST 1; SHOULD 1, with their files and lines).

Scope: raqib2/server/templates/overview.html  raqib2/server/templates/base.html  raqib2/server/web.py
       raqib2/server/words.py  tests/  docs/review/2026-12-26-P15.2d-questions.md

In order:
1. G-1: the calm sentence, its seen mark and the condition it stood on taken out; where no row is shown, the
   part says so and then the counts as read, each said as not read where it was not. A test holds that no
   page of the console says that nothing needs attention.
2. G-2: the frame says in sight where the installation's own findings could not be read; once in the
   journal for each kind. Its test, on the Overview and on one other page.
3. G-3: an output whose token cannot be opened, by either key, stands as not done and says which.

Rules: no script; no word another page says is dropped; no guard or right changes; no read added or changed
but what G-2 makes of a read's failure; nothing kept, chained, sent or exported changes by a byte; rule 11;
rule 4. No existing test weakened or removed but those of the sentence G-1 takes out, each named. No design
answered locally. No real name, host or address; no path of this machine. Stop only programs you started.
Not pushed.

Exit: tools/gate.sh green both ways, the PostgreSQL way on the committed tree itself (write your paper
before the gate, and say the gate's results in the commit's body alone); T-2 for the one test it names.
ONE commit `landed: P15.2d ...` or `STOP: P15.2d ...`, the tree clean.
