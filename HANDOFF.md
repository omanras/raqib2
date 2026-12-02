# HANDOFF - P4.4  protected places on the console; a whole watch read by the rig  (2026-12-02)

Task: build ADR-0014 Amendment E's E-5 and what its Amendments B-0, C-9, G-5 and H-0 carried here. Read
docs/specs/ADR-0014-protected-paths-watched.md whole, ADR-0012 (a group's page, guarded acts, a reason,
the record, the alarm that leaves), ADR-0013 (the installation's page, the trusts kept), and the code:
raqib2/server/web.py, templates/group.html, endpoint.html, fleet.html, installation.html, words.py,
store.py, policy.py, api.py; tests/windows_rig.py and the Linux test of a real console in tests/.
Scope:
  raqib2/server/   raqib2/policy.py  raqib2/service.py  raqib2/agent.py   engine/   raqib2/engine.py
  tests/   README.md

Expect:
  E1 E-5: on a group's page its places - added, changed, taken away by guarded acts, each recorded; a
     place taken away, or its names let leave, asks a reason and leaves with an alarm; before a
     group's first place the page says how many of its endpoints do not yet say their places (G-5)
     and asks it in words; the page's words on what watched means and costs, and on Windows' audit.
  E2 E-4, rule 4: for each endpoint the places it said, by label - watched, or NOT protected and why;
     a place the policy names that an endpoint does not say watched shown as not watched there;
     the fleet's page counts it. A finding of a protected place shown by its label. All escaped.
  E3 Carried: words and a line of their own for rules in force that are not the policy's (B-0); a
     guarded act on the installation's page that lets a kept trust go, with its words (B-0); one
     vocabulary of what was done for both systems (C-9; the engine's count moves if its lines
     change); marks that join a letter taken in a label after a letter (H-0).
  E4 The rig, and a Linux test with a real console: a policy with a place made on the console's own
     pages; the installed service takes it; its watch says the place watched; the console shows it
     from what the endpoint said; a place taken away is gone and said. On Windows as the system's.

ASCII outside docs. No real name, address, path or SID of a machine in any file. No exploit code or
attack steps. Nothing refuses, delays or answers an open. Gate green both ways. Install nothing.
Questions: docs/review/2026-12-02-P4.4-questions.md. ONE commit: `landed: P4.4 ...` or `STOP: ...`.
