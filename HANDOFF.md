# HANDOFF - P4.4b  (the fixes of P4.4's review: ADR-0014 Amendment I; 2026-12-03)

Task: fix what ADR-0014 Amendment I rules (I-1 to I-10), on this branch, over 70d4ff1. Read Amendment I whole,
the packet docs/review/2026-12-02-P4.4.md, and ADR-0010 C-5 with ADR-0014 C-3 and F-2.

Scope:
  raqib2/server/  raqib2/policy.py  raqib2/service.py  raqib2/agent.py  raqib2/wininstall.py  raqib2/winsvc.py
  engine/  raqib2/engine.py  tests/  README.md  docs/review/2026-12-03-P4.4b-questions.md

What is asked (each by its ruling):
  1. I-1: the Linux test of a whole watch moves to tests/test_whole_watch.py, alone, with no skip in it; it
     passes as root where another user owns the tree (GitHub's step runs it by sudo in the runner's checkout).
     tools/gate.py, tests/conftest.py's list and .github/ are the Table's and are done: do not change them.
  2. I-2: on every stop the service asks its watch to end and waits within a bound; the watch closes its
     feeds (entries taken back, the audit off where C-3 lets it); the hard end only past the bound, said with
     what it leaves. Windows above all; uninstall says what may be left. The page's and README's words true.
     The rig's sixth part then reads the audit as it was; its other readings by I-8.
  3. I-3 a path changed is a hole. I-4 watched only under the very policy in force. I-5 an endpoint of a
     system no place is named for. I-6 a label's marks (run of four, composed form, marks that show nothing,
     the count of endpoints before the engine that takes them). I-7 the value holds the organisation; a way
     back, a copy and letting a trust go ask. I-8 and I-9 the smaller things and words. I-10 the four of
     part two. The engine stays 0.19.0+r2.5 (not merged yet): its fifth HISTORY entry is made true again.

Exit: gate green both ways as root; then GitHub's run of the commit: Linux green with the new root step, the
rig's six parts as expected. Hard limits as before: ASCII outside docs/; no real name, address, path or SID;
no exploit code; nothing refuses, delays or blocks another program's act (rule 6); every wait bounded;
every tenant's data its own. One commit: `landed: P4.4b ...` or `STOP: P4.4b ...`.
