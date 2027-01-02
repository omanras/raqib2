# HANDOFF - P17.1  (a key for many machines, and the texts that carry it; ADR-0030, decisions 2-6; 2027-01-02)

Task: build ADR-0030 decisions 2 to 6: on the Enrolment page, "Add machines" for many machines by one
key - Linux and Windows - with the ready texts an administrator or his tool runs, each said as not
measured. The console logs in to no machine (decision 1).

Read first: docs/specs/ADR-0030-many-machines-by-one-key.md (whole); docs/DECISIONS.md D-25, D-26;
raqib2/server/web.py `enrolment`, `guarded`, `machine_offered`, `machine_script`, `machine_download`,
`windows_script`, `windows_download`; raqib2/server/machine.py `make`, `command`, `windows_script`;
templates/enrolment.html; ADR-0029 Amendments I, J (the page's three steps) and X; ADR-0004 A-4.
Scope: raqib2/server/web.py  raqib2/server/words.py  raqib2/server/machine.py
       raqib2/server/templates/  raqib2/server/static/console.css  tests/
       docs/review/2027-01-02-P17.1-questions.md

In order:
1. Your paper first: where the second way stands in the page's steps; each field, its bounds and its
   refusal's words; each text the page gives, whole; how long the script's fetch address is good and
   where that is held; what each test stands on.
2. Decision 2: the key. 3. Decision 3: Linux - the loop, the play. 4. Decision 4: Windows.
5. Decisions 5, 6: the two warnings. 6. Tests: the bounds; a key for many enrols as many and no more;
   the token in no text but where it is shown once; every text made for an address offered alone; each
   shell text read by `sh -n`; rule 11; a GET writes nothing.
Rules: no script in a page; store.py and api.py are not touched - no table, column or form; the token
never on a command line in any text for Linux; nothing a request sent is written into a text but what
is judged first (X); no verdict of calm. No existing test weakened or removed. No design answered
locally. No real name, host or address (.example names, documentation addresses); no path of this
machine. No exploit code or attack steps. Stop only programs you started, by their id; one gate at a
time, never under nohup. Not pushed. Exit: tools/gate.sh green both ways, PostgreSQL in three parts
(T-3), on the committed tree; results in the commit's body; T-2. ONE commit `landed: P17.1 ...` or
`STOP: P17.1 ...`, the tree clean.
