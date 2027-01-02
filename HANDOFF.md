# HANDOFF - P17.2b  (a key for many machines: what the page says of a machine enrolled; ADR-0030 D; 2027-01-02)

Task: mend what ADR-0030 Amendment D rules (D-1 to D-3), and nothing else (ADR-0029 Z-1). Words, and
the tests that hold them.

Read first: docs/specs/ADR-0030-many-machines-by-one-key.md Amendment D;
docs/review/2027-01-02-P17.2.md (findings 1 to 5, each with file and line); your own paper.

Scope: raqib2/server/words.py  raqib2/server/machine.py  raqib2/server/templates/  tests/
       docs/review/2027-01-02-P17.2b-questions.md

In order:
1. D-1: the loop's paragraph - a machine enrolled and said as NOT added (an install that failed after
   it enrolled; a connection cut after it enrolled); where an enrolled machine is read, and what step
   3 shows and does not; what stands above NOT added where the loop said nothing.
2. D-2: the advice for a state alone - whose credential "held" is; the bundle's SHA-256 and its check.
3. D-3: the play's folder said as from memory; six characters; "whether it runs is not said" for the
   loop and the script on the page.

Rules: store.py, api.py and web.py are not touched; the scripts for ONE machine stay byte for byte;
nothing said as measured that was not; rule 4; no verdict of calm. No existing test weakened or removed
(one that held a sentence D changes is changed and named). No design answered locally. No real name,
host or address (.example names, documentation addresses); no path of this machine. No exploit code or
attack steps. Stop only programs you started, by their id; one gate at a time, never under nohup. Not
pushed.

Exit: tools/gate.sh green both ways, PostgreSQL in three parts (T-3), on the committed tree; results in
the commit's body; T-2. ONE commit `landed: P17.2b ...` or `STOP: P17.2b ...`, the tree clean.
