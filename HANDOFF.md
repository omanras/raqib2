# HANDOFF - P4.5c  (the rig's seventh part made steady: a reading of its own timing; 2026-12-03)

Task: on this branch, over 3d136dd, mend one reading of tests/windows_rig.py's seventh part. Nothing of the
product changes. Read ADR-0015 decision 9 and Amendment A, A-8.

What was read (GitHub's Windows, the run of 3d136dd; the builder's reading of the code, not run): the
stand-in of an agent's tree was started while the watch was being started again after the sixth part's last
policy; the new watch's first round saw it as there before its own start - history, by the engine's own
rule - so no finding of a new tree arose, no notice was made, and 240 s passed with nothing said of why.
At the commit before, the watch had started first and the notice came in 13 s. The reading rested on timing.

Scope:
  tests/windows_rig.py  tests/  docs/review/2026-12-03-P4.5c-questions.md

What is asked:
  1. Before the stand-in is started the part waits, within a bound, on the engine's own state: the watch
     the service now runs, not ended, its heartbeat fresh, started before now, a round done since; and the
     endpoint's said policy the one in force. Past the bound it says so and what it read, and goes on.
  2. Where no notice comes, the part says from the engine's own state and the service's counts why: the
     watch's run, start and rounds; its trees and its findings by rule; for the stand-in's process whether
     a tree holds it, as what, whether as history, and whether it began before the watch; whether its
     owner is a person, the system's, or unread; the counts made, policy, nobody, before. No path, no
     account's identifier, no name of a machine in any line.
  3. The pure parts of both are held by tests that run here with stand-ins.

Exit: gate green both ways as root; then GitHub's run of the commit, the seventh part as expected. Hard limits
as before: ASCII; no real name, address, path, account or SID; no exploit code or attack steps; every wait
bounded. One commit: `landed: P4.5c ...` or `STOP: P4.5c ...`.
