# HANDOFF - P16.1  (what the new console carries, first part; ADR-0029 Amendment AI; 2027-01-01)

Task: build ADR-0029 Amendment AI, AI-1 to AI-8. Each change it makes is named there; nothing else changes.

Read first: docs/specs/ADR-0029-the-console-designed-anew.md (Amendment AI; AH, AG, AB-8, AF-1, AE-7,
X and Z-1 for where each comes from); docs/review/2027-01-01-P15.10.md (q-1 to q-3, findings 1 and 2).

Scope: raqib2/server/templates/  raqib2/server/static/console.css  raqib2/server/web.py
       raqib2/server/words.py  raqib2/server/store.py (the read of a tenant's accounts alone)
       tests/  docs/review/2027-01-01-P16.1-questions.md

In order:
1. AI-1: the provider's forms carry `q` and `after`; an act's answer reads that page.
2. AI-2 and AI-3: the second factor in an account's row and in each operator's row; the list's bound said.
3. AI-4: the role's field of a new account opens on no role.
4. AI-5: the three sentences. AI-6: the stylesheet's test.
5. AI-8: the tests, each new one shown red against what it holds (say how in your paper).

Rules: no script; nothing fetched from outside; beyond AI's letter no address, method, guard, right or
field's name changes and no read of the store; a GET writes nothing; nothing kept, chained, sent or
exported changes by a byte; rule 11; rule 4; X; no verdict of calm; raqib2/server/api.py is not
touched. A name a page gives its template must not be one base.html or parts.html reads. No existing
test weakened or removed (one that held what AI changes is changed and named in your paper). No design
answered locally. No real name, host or address; no path of this machine. No exploit code or attack
steps. Stop only programs you started, by their id. Not pushed.

Exit: write your paper first, with no count in it; then tools/gate.sh green both ways, PostgreSQL in
three parts (T-3), on the committed tree; the gate's results in the commit's body alone; T-2 for the
tests it names. ONE commit `landed: P16.1 ...` or `STOP: P16.1 ...`, the tree clean.
