# HANDOFF - P15.7c  (the forms: what may hold a secret is never given back; ADR-0029 W; 2026-12-28)

Task: build ADR-0029 Amendment W, W-1 to W-3.

Read first: docs/specs/ADR-0029-the-console-designed-anew.md (Amendment W; V-8 for what it narrows);
docs/review/2026-12-28-P15.7b.md (MUST 1 and 2; SHOULD 1 to 5, with their files and lines).

Scope: raqib2/server/templates/  raqib2/server/static/console.css  raqib2/server/web.py
       raqib2/server/words.py  tests/  docs/review/2026-12-28-P15.7c-questions.md

In order:
1. W-1: the fields never given back; a test of each with a made-up combined text; the walk holds the whole
   page that answers, for every form.
2. W-2: the output's sentence, and its test with a line waiting.
3. W-3: a choice no longer offered; single sign-on's sentence; an alarm never counted up to date, on the
   list of groups and on the Overview.

Rules: no script; nothing fetched from outside; no value or word a page shows today leaves it but what this
ruling mends; no address, act, guard or right changes; nothing kept, chained, sent or exported changes by a
byte; rule 11 at every read and act; rule 4; no verdict of calm (Amendment G); raqib2/server/store.py and
api.py are not touched. No real key or certificate in any test: made-up text alone. No existing test
weakened or removed. No design answered locally. No real name, host or address; no path of this machine.
Stop only programs you started. Not pushed.

Exit: tools/gate.sh green both ways, PostgreSQL in three parts (T-3), on the committed tree (write your
paper before the gate; the gate's results in the commit's body alone); T-2 for the tests it names. ONE
commit `landed: P15.7c ...` or `STOP: P15.7c ...`, the tree clean.
