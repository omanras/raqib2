# HANDOFF - P15.8  (the console anew: the pages of administration; ADR-0029 Amendment AA; 2026-12-28)

Task: build ADR-0029 Amendment AA, AA-1 to AA-9.

Read first: docs/specs/ADR-0029-the-console-designed-anew.md (Amendment AA is the task; R and U for the
shape it follows; H-1; C, G, J-2; Z); docs/review/2026-12-28-P15.7e.md (SHOULD 1, 2, 4, 5 are AA-1);
raqib2/server/templates/ accounts.html, settings.html, output.html, record.html, installation.html,
endpoint.html, group.html, parts.html, base.html; the functions of raqib2/server/web.py that serve them.

Scope: raqib2/server/templates/  raqib2/server/static/console.css  raqib2/server/web.py
       raqib2/server/words.py  tests/  docs/review/2026-12-28-P15.8-questions.md

In order:
1. AA-1: the four carried things.
2. AA-3 Accounts. 3. AA-4 Settings. 4. AA-5 Outputs and H-1. 5. AA-6 the Activity record.
6. AA-7 the installation. AA-9: the tests, each change named.
If your turns will not reach all five pages, land the pages that are whole and say which are not built.

Rules: no script; nothing fetched from outside; no value or word a page shows today leaves it; no address,
act, guard, right or field of a form changes; nothing a request sent is written into a page that 0.29.0
does not write there; nothing kept, chained, sent or exported changes by a byte; rule 11; rule 4; no
verdict of calm (Amendment G); raqib2/server/store.py and api.py are not touched. No existing test
weakened or removed. No design answered locally. No real name, host or address; no path of this
machine. Stop only programs you started. Not pushed.

Exit: tools/gate.sh green both ways, PostgreSQL in three parts (T-3), on the committed tree (write your
paper before the gate; the gate's results in the commit's body alone); T-2 for the tests it names. ONE
commit `landed: P15.8 ...` or `STOP: P15.8 ...`, the tree clean.
