# HANDOFF - P15.7d  (the forms: what was typed is not given back; ADR-0029 Amendment X; 2026-12-28)

Task: build ADR-0029 Amendment X, X-1 to X-5. It takes code out; it adds none but X-5's tests.

Read first: docs/specs/ADR-0029-the-console-designed-anew.md (Amendment X; V-8 and W-1 for what is
withdrawn); docs/review/2026-12-28-P15.7c.md; `git show 63b2cd0:<path>` for a page as 0.28.0 had it.

Scope: raqib2/server/templates/  raqib2/server/static/console.css  raqib2/server/web.py
       raqib2/server/words.py  tests/  docs/review/2026-12-28-P15.7d-questions.md

In order:
1. X-1: the giving back, its lists, its lines in the forms and its tests, taken out; a refused form as the
   page shows it afresh, its part open, the refusal at the head saying the form is to be filled again.
2. X-2, X-3: the words of a refusal and a page that confirms as in 0.28.0, but a group's confirmation,
   which carries its own act's fields alone.
3. X-4: see that V-1 to V-7, W-2 and what stays of W-3 still hold.
4. X-5: the walk's test, and the test that a refused page is the page before it.

Rules: no script; nothing fetched from outside; no value or word a page showed in 0.28.0 leaves it; no
address, act, guard or right changes; nothing kept, chained, sent or exported changes by a byte; rule 11;
rule 4; no verdict of calm (Amendment G); raqib2/server/store.py and api.py are not touched. No real key
or certificate in any test. No existing test of 0.28.0 weakened or removed. No design answered locally.
No real name, host or address; no path of this machine. Stop only programs you started. Not pushed.

Exit: tools/gate.sh green both ways, PostgreSQL in three parts (T-3), on the committed tree (write your
paper before the gate; the gate's results in the commit's body alone); T-2 for the tests it names. ONE
commit `landed: P15.7d ...` or `STOP: P15.7d ...`, the tree clean.
