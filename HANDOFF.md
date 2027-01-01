# HANDOFF - P16.3b  (a refusal says what may be so, where it cannot read what is; ADR-0029 AP; 2027-01-02)

Task: build ADR-0029 Amendment AP, AP-1 to AP-4. It mends what the review found; it adds nothing else.

Read first: docs/specs/ADR-0029-the-console-designed-anew.md (Amendment AP; AO for what it amends; Z-1);
docs/review/2027-01-02-P16.3.md (findings 1 to 5).

Scope: raqib2/server/web.py  raqib2/server/words.py  raqib2/server/templates/
       tests/  docs/review/2027-01-02-P16.3b-questions.md

In order:
1. AP-1: every refusal of an entry after the store was asked - no "nothing was changed", no "the record
   shows"; what was read of this session; then the two things that may be so, in every state.
2. AP-2: the session found bound elsewhere says the same of the entry's line.
3. AP-3: a leaving kept, and when it is written; each sentence of this task that held the old clause.
4. AP-4: the tests, each shown red against what it holds (say how in your paper). Your paper's table of
   sentences and states is made again, every row true, and says no more of the tests than they hold.

Rules: no script; nothing fetched from outside; the order of the store's writes does not change and
raqib2/server/store.py and api.py are not touched; no read added; no address, method, guard, right,
status or field's name changes; a GET writes nothing; rule 11 (no customer named but to the operator
who was inside it, on the provider's page); rule 4; X; no verdict of calm. No existing test weakened
or removed (one that held words AP changes is changed and named in your paper). No design answered
locally. No real name, host or address; no path of this machine. No exploit code or attack steps.
Stop only programs you started, by their id. Not pushed.

Exit: write your paper first, with no count in it; then tools/gate.sh green both ways, PostgreSQL in
three parts (T-3), on the committed tree; the gate's results in the commit's body alone; T-2 for the
tests it names. ONE commit `landed: P16.3b ...` or `STOP: P16.3b ...`, the tree clean.
