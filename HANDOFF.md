# HANDOFF - P15.8b  (the pages of administration: the review's faults mended; ADR-0029 AB; 2026-12-28)

Task: build ADR-0029 Amendment AB, AB-1 to AB-7. It mends; it adds no part, page, sentence or feature.

Read first: docs/specs/ADR-0029-the-console-designed-anew.md (Amendment AB; AA and H-1 for what it
amends; Z-1); docs/review/2026-12-28-P15.8.md (findings 1 to 5 and 8; the Table's T-a).

Scope: raqib2/server/templates/  raqib2/server/static/console.css  raqib2/server/web.py
       raqib2/server/words.py  tests/  docs/review/2026-12-28-P15.8b-questions.md

In order:
1. AB-1: the Outputs page's own name for its finding; the frame's alarm as in 0.29.0; its test.
2. AB-2: a read of the Overview or Outputs writes nothing and keeps nothing; its test, before and after.
3. AB-3: the head's step of the next start taken out; the waiting request's step stands.
4. AB-4 to AB-7: no token held; single sign-on's line at the head; failures in sight; "No endpoint".
5. Tests for each, and each new test shown red against the fault it holds (say how in your paper).

Rules: no script; nothing fetched from outside; no address, act, guard, right or field of a form changes;
nothing kept, chained, sent or exported changes by a byte; a GET writes nothing; rule 11; rule 4; no
verdict of calm; raqib2/server/store.py and api.py are not touched. No existing test weakened or removed.
No design answered locally. No real name, host or address; no path of this machine. No exploit code or
attack steps. Stop only programs you started, by their id. Not pushed.

Exit: write your paper first, with no count in it; then tools/gate.sh green both ways, PostgreSQL in
three parts (T-3), on the committed tree; the gate's results in the commit's body alone; T-2 for the
tests it names. ONE commit `landed: P15.8b ...` or `STOP: P15.8b ...`, the tree clean.
