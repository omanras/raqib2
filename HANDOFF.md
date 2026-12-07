# HANDOFF - P4.6  (the engine's reach rules on its own feed; the start at sign-in; ADR-0015 Amendment C; 2026-12-08)

Task: build ADR-0015 Amendment C, C-1 to C-5. Read ADR-0015 whole (its Amendments A, B, C), the builder's
questions of P4.5b (docs/review/2026-12-03-P4.5b-questions.md Q-1, Q-5, Q-7, Q-9), ADR-0010 (the Windows
install) and packaging/linux/install-agent.sh with its tests.

Scope:
  raqib2/  engine/  packaging/  tests/  README.md  docs/review/2026-12-08-P4.6-questions.md

What is asked (each by its ruling):
  1. C-1: the engine judges the rules of a protected place's reach on the watch's own feed alone; a line
     of a tree's own feed that would match is counted and said in a note, never a finding of a reach. The
     engine becomes 0.19.0+r2.7 with its HISTORY entry; its own tests hold both sides.
  2. C-2: the road tried again at each tick; an asking's repeats in the watch's state; the look for what
     is left of the watch's group after every end on Linux (root-only tests go in tests/test_notice_root.py).
  3. C-3: the start of `raqib2 status --keep` at sign-in, written by the agent's install and taken away
     by its uninstall, on Linux and on Windows; said by both; a flag to leave it out.
  4. C-4: on Windows the kept command's icon by the engine's own tray, its tip and menu; none on Linux,
     said. The pure parts held by tests with stand-ins.
  5. C-5: the rig reads the Run value as the system holds it and that it is gone after the uninstall.
     What a system did not give, or you could not measure, is said, not guessed.

Exit: gate green both ways as root; then GitHub's run of the commit. Hard limits: ASCII outside docs/; no
real name, address, path, account or SID; no exploit code or attack steps; nothing refuses, delays or
blocks another program's act (rule 6); every wait and read bounded; no probe of which program Windows runs
for a command not quoted. tools/, .github/, HANDOFF.md, docs/specs/ are the Table's. Design questions go to
the questions file. One commit: `landed: P4.6 ...` or `STOP: P4.6 ...`.
