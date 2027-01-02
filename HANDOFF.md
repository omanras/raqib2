# HANDOFF - P17.2  (a key for many machines: what the second review carried; ADR-0030 C-2 to C-4; 2027-01-02)

Task: build ADR-0030 Amendment C, C-2, C-3 and C-4, and nothing else. C-1 is NOT built here: whether the
script asks the system if the service runs is measured on a real machine first (rule 7).

Read first: docs/specs/ADR-0030-many-machines-by-one-key.md Amendment C (and B, for what stands);
docs/review/2027-01-02-P17.1c.md (findings 2 to 6, each with file and line);
packaging/linux/install-agent.sh, uninstall.sh, install-server.sh (read only: where the endpoint's
bundle stands on the console's machine; what --later needs).
Scope: raqib2/server/web.py  raqib2/server/words.py  raqib2/server/machine.py
       raqib2/server/templates/  tests/  docs/review/2027-01-02-P17.2-questions.md

In order:
1. C-2: the play says a line of its own for a machine it passes over; the page speaks of a play
   broken off as it speaks of the loop; the play's own words say where the console's address is read;
   the loop's sentence of a machine not added is exact for each state.
2. C-3: the advice for a machine that holds an agent's state alone - in the script made for many and
   in the play: the way true whatever became of the credential first; keeping the enrolment with its
   condition; where the endpoint's bundle comes from.
3. C-4: a test holds that one machine's script address ends at its token's last second and at its
   withdrawal; the test that takes either of two answers holds the one; the comment made true.

Rules: store.py and api.py are not touched; the scripts for ONE machine stay byte for byte; the key
never on a command line in any text for Linux; rule 4; rule 11; X; no verdict of calm; nothing said as
measured that was not. No existing test weakened or removed (one that held what C changes is changed
and named). No design answered locally. No real name, host or address (.example names, documentation
addresses); no path of this machine. No exploit code or attack steps. Stop only programs you started,
by their id; one gate at a time, never under nohup. Not pushed. Exit: tools/gate.sh green both ways,
PostgreSQL in three parts (T-3), on the committed tree; results in the commit's body; T-2. ONE commit
`landed: P17.2 ...` or `STOP: P17.2 ...`, the tree clean.
