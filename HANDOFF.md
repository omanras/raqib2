# HANDOFF - P16.2c  (a look's late reads are a family of their own; ADR-0029 Amendment AM; 2027-01-01)

Task: build ADR-0029 Amendment AM, AM-1 to AM-3. It mends what the review found; it adds nothing else.

Read first: docs/specs/ADR-0029-the-console-designed-anew.md (Amendment AM; AL and AK for what it
amends; Z-1); docs/review/2027-01-01-P16.2b.md (findings 1, 3 and 6).

Scope: raqib2/server/apart.py (the families of late reads alone)  raqib2/server/web.py
       raqib2/server/output.py  raqib2/server/words.py  raqib2/server/templates/
       tests/  docs/review/2027-01-01-P16.2c-questions.md

In order:
1. AM-1: a look's late reads counted by themselves; its test, three ways; the look's note made true.
2. AM-2: the organisation's notice where a look says trouble and a key is held in memory.
3. AM-3: what the pass says of an earlier destination that held no token.
4. Each new or changed test shown red against what it holds (say how in your paper).

Rules: no script; nothing fetched from outside; beyond AM's letter no address, method, guard, right or
field's name changes; no read of the store added; a GET writes nothing; nothing sent or exported
changes by a byte; no key, token or secret in a page, a line, a finding or a log; rule 11; rule 4; no
verdict of calm; raqib2/server/api.py and store.py are not touched. No existing test weakened or
removed (one that held what AM changes is changed and named in your paper). No design answered
locally. No real name, host or address; no path of this machine; made-up keys and tokens alone in
tests. No exploit code or attack steps. Stop only programs you started, by their id. Not pushed.

Exit: write your paper first, with no count in it; then tools/gate.sh green both ways, PostgreSQL in
three parts (T-3), on the committed tree; the gate's results in the commit's body alone; T-2 for the
tests it names. ONE commit `landed: P16.2c ...` or `STOP: P16.2c ...`, the tree clean.
