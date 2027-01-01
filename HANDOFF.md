# HANDOFF - P16.2  (an output with no token; a key that is well again; ADR-0029 Amendment AK; 2027-01-01)

Task: build ADR-0029 Amendment AK, AK-1 to AK-7. Each change it makes is named there; nothing else changes.

Read first: docs/specs/ADR-0029-the-console-designed-anew.md (Amendment AK; AC-2, AC-3, AB-2, AB-4 and
AJ-2 for where each comes from); docs/review/2026-12-28-P15.8b.md (findings 1 to 3, q-1 and q-2).

Scope: raqib2/server/web.py  raqib2/server/output.py  raqib2/server/words.py  raqib2/server/templates/
       raqib2/server/static/console.css  raqib2/server/store.py (the judgement of setting an output alone)
       tests/  docs/review/2027-01-01-P16.2-questions.md

In order:
1. AK-2 and AK-3: the output with no token - what is kept and answered; what is refused.
2. AK-4: the one notice. AK-1: the Accounts page's column.
3. AK-5: the look on the clock. Your paper names the clock you used, how often it looks, what a look
   reads and writes in each state, and what the line's words for who are.
4. AK-7: the tests, each new one shown red against what it holds (say how in your paper).

Rules: no script; nothing fetched from outside; beyond AK's letter no address, method, guard, right or
field's name changes; a GET writes nothing; nothing sent or exported changes by a byte; no key, token
or secret in a page, a line, a finding or a log; rule 11; rule 4; no verdict of calm;
raqib2/server/api.py is not touched. No existing test weakened or removed (one that held what AK
changes is changed and named in your paper). No design answered locally. No real name, host or address;
no path of this machine; made-up keys and tokens alone in tests. No exploit code or attack steps. Stop
only programs you started, by their id. Not pushed.

Exit: write your paper first, with no count in it; then tools/gate.sh green both ways, PostgreSQL in
three parts (T-3), on the committed tree; the gate's results in the commit's body alone; T-2 for the
tests it names. ONE commit `landed: P16.2 ...` or `STOP: P16.2 ...`, the tree clean.
