# HANDOFF - P15.7  (the console anew: the forms, and Groups and policies; ADR-0029 Amendment U; 2026-12-27)

Task: build ADR-0029 Amendment U, U-1 to U-9.

Read first: docs/specs/ADR-0029-the-console-designed-anew.md (Amendment U is the task; S for the fault it
answers; decision 7; R, C, G, J-2); docs/review/2026-12-27-P15.6.md (SHOULD 1 and 3 to 8);
raqib2/server/templates/ (every file that holds a form; parts.html's guard; groups.html, group.html,
endpoint.html, base.html); the functions of raqib2/server/web.py that serve /groups and /group.

Scope: raqib2/server/templates/  raqib2/server/static/console.css  raqib2/server/web.py
       raqib2/server/words.py  tests/  docs/review/2026-12-27-P15.7-questions.md

In order:
1. U-1: the test of every form, first, on the tree as it is: say in the paper what it finds.
2. U-2, U-3: the block that confirms it is you; what an act does and what it did.
3. U-4, U-5: the list of groups; a group's page.
4. U-6, U-7. U-9: the tests, each change named.

Rules: no script; nothing fetched from outside; no value or word a page shows today leaves it; no address,
act, guard or right changes; nothing kept, chained, sent or exported changes by a byte; rule 11 at every
read and act; rule 4; no verdict of calm (Amendment G); raqib2/server/store.py and api.py are not
touched. No existing test weakened or removed. No design answered locally. No real name, host or address;
no path of this machine. Stop only programs you started. Not pushed.

Exit: tools/gate.sh green both ways, PostgreSQL in three parts (T-3), on the committed tree (write your
paper before the gate; the gate's results in the commit's body alone); T-2 for the tests it names. ONE
commit `landed: P15.7 ...` or `STOP: P15.7 ...`, the tree clean.
