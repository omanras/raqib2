# HANDOFF - P17.1b  (a key for many machines: built, with its fetches; ADR-0030 Amendment A; 2027-01-02)

Task: build ADR-0030 decisions 2 to 6 as Amendment A rules them (A-1 to A-6): your own paper's proposal,
with Q-1 (a), Q-2 and Q-3 taken as you would take them, and Q-4 to Q-6.

Read first: docs/specs/ADR-0030-many-machines-by-one-key.md Amendment A; your paper
docs/review/2027-01-02-P17.1-questions.md; ADR-0007 A-7 and Amendment B.

Scope: raqib2/server/web.py  raqib2/server/words.py  raqib2/server/machine.py
       raqib2/server/store.py (`token_fetched` and its record line's count, alone)
       raqib2/server/templates/  raqib2/server/static/console.css  tests/
       docs/review/2027-01-02-P17.1b-questions.md

In order:
1. A-1: the bound, and its tests at the edges. 2. Decision 2: the key, its act and its fields.
3. Decision 3 and A-2, A-3: the Linux script made for many, the loop, the play.
4. Decision 4 and A-2, A-3, A-4: the Windows script made for many; Group Policy; a management tool.
5. Decisions 5, 6 and A-4: the warnings, what bounds a key, each line of what was not measured.
6. A-6: the tests. Your new paper says what was built against the first one, and what differs.

Rules: no script in a page; in store.py nothing but A-1 - no table, column or form; api.py is not
touched; the scripts for ONE machine stay byte for byte, Linux's and Windows's, and a test holds it; the
token never on a command line in any text for Linux; nothing a request sent is written into a text but
what is judged first (X); rule 11; no verdict of calm. No existing test weakened or removed. No design
answered locally. No real name, host or address (.example names, documentation addresses); no path of
this machine. No exploit code or attack steps. Stop only programs you started, by their id; one gate
at a time, never under nohup. Not pushed. Exit: tools/gate.sh green both ways, PostgreSQL in three
parts (T-3), on the committed tree; results in the commit's body; T-2. ONE commit `landed: P17.1b ...`
or `STOP: P17.1b ...`, the tree clean.
