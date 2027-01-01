# HANDOFF - P16.2b  (a look only looks; an output turned off with no token; ADR-0029 AL; 2027-01-01)

Task: build ADR-0029 Amendment AL, AL-1 to AL-5. It mends what the review found; it adds nothing else.

Read first: docs/specs/ADR-0029-the-console-designed-anew.md (Amendment AL; AK for what it amends; Z-1);
docs/review/2027-01-01-P16.2.md (findings 1 to 4, 6 and 7; q-2 and q-9).

Scope: raqib2/server/web.py  raqib2/server/output.py  raqib2/server/words.py  raqib2/server/templates/
       raqib2/server/store.py (the judgement of setting an output alone)
       raqib2/server/apart.py (the list of the timer's kinds alone)
       tests/  docs/review/2027-01-01-P16.2b-questions.md

In order:
1. AL-1: a look takes no key out of memory; the key judged well is the one held.
2. AL-3: a look keeps no identifier.
3. AL-2: the store refuses only an output left on with no token; the refusal's words.
4. AL-4: the look's kind in apart.py's list; its late, cut or crowded-out looks logged.
5. AL-5: the tests, each shown red against what it holds (say how in your paper).

Rules: no script; nothing fetched from outside; beyond AL's letter no address, method, guard, right or
field's name changes; a GET writes nothing; nothing sent or exported changes by a byte; no key, token
or secret in a page, a line, a finding or a log; rule 11; rule 4; no verdict of calm;
raqib2/server/api.py is not touched. No existing test weakened or removed (one that held what AL
changes is changed and named in your paper). No design answered locally. No real name, host or address;
no path of this machine; made-up keys and tokens alone in tests. No exploit code or attack steps. Stop
only programs you started, by their id. Not pushed.

Exit: write your paper first, with no count in it; then tools/gate.sh green both ways, PostgreSQL in
three parts (T-3), on the committed tree; the gate's results in the commit's body alone; T-2 for the
tests it names. ONE commit `landed: P16.2b ...` or `STOP: P16.2b ...`, the tree clean.
