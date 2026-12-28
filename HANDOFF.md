# HANDOFF - P15.9b  (the pages of Investigate: the review's faults mended; ADR-0029 AE; 2026-12-29)

Task: build ADR-0029 Amendment AE, AE-1 to AE-5. It mends; it adds no part, page, sentence or feature.

Read first: docs/specs/ADR-0029-the-console-designed-anew.md (Amendment AE; AD for what it amends; Z-1);
docs/review/2026-12-29-P15.9.md (findings 1 to 4 and 6).

Scope: raqib2/server/templates/  raqib2/server/static/console.css  raqib2/server/web.py
       raqib2/server/words.py  tests/  docs/review/2026-12-29-P15.9b-questions.md

In order:
1. AE-1: the two rules of the stylesheet bound to Search's own parts; a report's row as in 0.30.0; its test.
2. AE-2: a case's rows - the reason of a break, a protected place's label, an unreadable line's text - in
   sight; the test's helper made true.
3. AE-3: the export's bounds and where an export is said, beside the act.
4. AE-4: a collection read past its last. AE-5: the walk's proof of the timeline's form.
5. Each new or changed test shown red against the fault it holds (say how in your paper).

Rules: no script; nothing fetched from outside; no address, method, guard, right or field's name changes;
no read of the store added, changed or reordered; a GET writes nothing; nothing kept, chained, sent or
exported changes by a byte; rule 11; rule 4; no verdict of calm; raqib2/server/store.py and api.py are
not touched. No existing test weakened or removed. No design answered locally. No real name, host or
address; no path of this machine. No exploit code or attack steps. Stop only programs you started, by
their id. Not pushed.

Exit: write your paper first, with no count in it; then tools/gate.sh green both ways, PostgreSQL in
three parts (T-3), on the committed tree; the gate's results in the commit's body alone; T-2 for the
tests it names. ONE commit `landed: P15.9b ...` or `STOP: P15.9b ...`, the tree clean.
