# HANDOFF - P15.10  (the console anew: the provider's page, a person's own pages; ADR-0029 AG; 2027-01-01)

Task: build ADR-0029 Amendment AG, AG-1 to AG-7: the provider's page made anew, and the provider's report,
Your password and Second factor brought to the shape of 0.31.0's pages. Layout and order; no act changes.

Read first: docs/specs/ADR-0029-the-console-designed-anew.md (Amendment AG; then AD, AE, AB, U, X and Z-1
for the shape and its rules); raqib2/server/templates/parts.html, group.html and accounts.html (how a
closed part of an act is made and opened by a refusal); tests/test_investigate_pages.py (AE-1's test),
tests/test_console_forms.py.

Scope: raqib2/server/templates/  raqib2/server/static/console.css  raqib2/server/web.py
       raqib2/server/words.py  tests/  docs/review/2027-01-01-P15.10-questions.md

In order: AG-2 and AG-3 the provider's page; AG-5 Second factor and Your password; AG-4 the provider's
report and AE-1's test made whole; AG-7 the tests. If your turns will not reach all, land what is whole
and say what is not built.

Rules: no script; nothing fetched from outside; no address, method, guard, right or field's name changes;
no read of the store added, changed or reordered; a GET writes nothing; nothing kept, chained, sent or
exported changes by a byte; rule 11 (the provider's page reads many customers: no customer's data in
another's part); rule 4; no verdict of calm; raqib2/server/store.py and api.py are not touched. A name
a page gives its template must not be one base.html or parts.html reads (S-1, AB-1); a rule of the
stylesheet names a part only these pages give (AE-1). No existing test weakened or removed. No design
answered locally. No real name, host or address; no path of this machine. No exploit code or attack
steps. Stop only programs you started, by their id. Not pushed.

Exit: write your paper first, with no count in it; then tools/gate.sh green both ways, PostgreSQL in
three parts (T-3), on the committed tree; the gate's results in the commit's body alone; T-2 for the
tests it names. ONE commit `landed: P15.10 ...` or `STOP: P15.10 ...`, the tree clean.
