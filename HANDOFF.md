# HANDOFF - P17.1c  (a key for many machines: what the review found; ADR-0030 Amendment B; 2027-01-02)

Task: mend what ADR-0030 Amendment B rules (B-1 to B-6), and nothing else (ADR-0029 Z-1).

Read first: docs/specs/ADR-0030-many-machines-by-one-key.md Amendment B;
docs/review/2027-01-02-P17.1b.md (the review, with file and line for each finding); your two papers;
packaging/linux/install-agent.sh and uninstall.sh (read only: what each leaves on a machine).

Scope: raqib2/server/web.py  raqib2/server/words.py  raqib2/server/machine.py
       raqib2/server/templates/  raqib2/server/static/console.css  tests/
       docs/review/2027-01-02-P17.1c-questions.md

In order:
1. B-1: the three states on Linux - the script made for many, the loop's line, the play - each with
   its test; the play puts no key on a machine that has the agent.
2. B-2: the line of a renewed certificate, true for each way; its test for the Windows ways.
3. B-3: no one-line command in the way for many, and no fetch address of such a key that answers.
4. B-4: the five things said plainly, on the page and in the scripts' own words.
5. B-5: the two tests. B-6: the name of the script made for many; the line of the waits' length.

Rules: store.py and api.py are not touched; the scripts for ONE machine stay byte for byte; the key
never on a command line in any text for Linux; nothing a request sent is written into a text but what
is judged first (X); rule 4; rule 11; no verdict of calm. No existing test weakened or removed (one
that held what B changes is changed and named). No design answered locally. No real name, host or
address (.example names, documentation addresses); no path of this machine. No exploit code or attack
steps. Stop only programs you started, by their id; one gate at a time, never under nohup. Not pushed.

Exit: tools/gate.sh green both ways, PostgreSQL in three parts (T-3), on the committed tree; results in
the commit's body; T-2. ONE commit `landed: P17.1c ...` or `STOP: P17.1c ...`, the tree clean.
