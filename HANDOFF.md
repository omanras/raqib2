# HANDOFF - P16.3  (an operator between two customers is told what was done; ADR-0029 AO; 2027-01-02)

Task: build ADR-0029 Amendment AO, AO-1 to AO-7: the refusals of an operator's entry into a customer, and
of the provider's other acts that write before they can be refused, say what was done before the refusal.

Read first: docs/specs/ADR-0029-the-console-designed-anew.md (Amendment AO; Z-4, Y-1 and X for where it
comes from); raqib2/server/store.py `operator_enter_one` and `operator_leave` of the store that holds
each customer apart (read only); raqib2/server/web.py `provider_page`, its `enter` and `remove` acts;
tests/test_refused_page.py (the operator between two customers).

Scope: raqib2/server/web.py  raqib2/server/words.py  raqib2/server/templates/
       tests/  docs/review/2027-01-02-P16.3-questions.md

In order:
1. Your paper's list (AO-4): each act of the provider's page, each refusal of it, and what can have
   been written before that refusal. Write it first; the Table reads it with the code.
2. AO-2 and AO-3: the entry's refusals. AO-5 and AO-6: the page that answers, and what it reads.
3. AO-4: the other acts of the list. AO-7: the tests, each shown red against what it holds.

Rules: no script; nothing fetched from outside; the order of the store's writes does not change and
raqib2/server/store.py and api.py are not touched; no address, method, guard, right or field's name
changes; a GET writes nothing; nothing sent or exported changes by a byte; rule 11; rule 4; X (nothing a
request sent is written into a page); no verdict of calm. No existing test weakened or removed (one that
held words AO changes is changed and named in your paper). No design answered locally. No real name,
host or address; no path of this machine. No exploit code or attack steps. Stop only programs you
started, by their id. Not pushed.

Exit: write your paper first, with no count in it; then tools/gate.sh green both ways, PostgreSQL in
three parts (T-3), on the committed tree; the gate's results in the commit's body alone; T-2 for the
tests it names. ONE commit `landed: P16.3 ...` or `STOP: P16.3 ...`, the tree clean.
