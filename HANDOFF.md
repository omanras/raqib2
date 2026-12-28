# HANDOFF - P15.9  (the console anew: the pages of Investigate; ADR-0029 Amendment AD; 2026-12-29)

Task: build ADR-0029 Amendment AD, AD-1 to AD-8: Search, Cases, a case, Reports and the timeline made
anew in the shape of 0.30.0's pages. It changes how they are laid out, and nothing that any of them does.

Read first: docs/specs/ADR-0029-the-console-designed-anew.md (Amendment AD; then AA, AB, U, X and Z-1 for
the shape and its rules); raqib2/server/templates/parts.html and accounts.html, settings.html (0.30.0's
use of the parts); tests/test_administration_pages.py and tests/test_console_forms.py.

Scope: raqib2/server/templates/  raqib2/server/static/console.css  raqib2/server/web.py
       raqib2/server/words.py  tests/  docs/review/2026-12-29-P15.9-questions.md

In order: AD-2 Search; AD-4 a case; AD-3 Cases; AD-5 Reports; AD-6 the timeline; AD-8 the tests.
If your turns will not reach all five pages, land the pages that are whole and say which are not built.

Rules: no script; nothing fetched from outside; no address, method, guard, right or field's name changes;
no read of the store added, changed or reordered; a GET writes nothing; nothing kept, chained, sent or
exported changes by a byte; rule 11; rule 4; no verdict of calm; raqib2/server/store.py and api.py are
not touched. A name the page gives its template must not be one base.html or parts.html reads (S-1,
AB-1). No existing test weakened or removed. No design answered locally. No real name, host or address;
no path of this machine. No exploit code or attack steps. Stop only programs you started, by their id.
Not pushed.

Exit: write your paper first, with no count in it; then tools/gate.sh green both ways, PostgreSQL in
three parts (T-3), on the committed tree; the gate's results in the commit's body alone; T-2 for the
tests it names. ONE commit `landed: P15.9 ...` or `STOP: P15.9 ...`, the tree clean.
