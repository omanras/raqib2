# HANDOFF - P10.2b  (the fixes of P10.2's review: ADR-0023 Amendment C; 2026-12-15)

Task: fix what ADR-0023 Amendment C rules (C-1 to C-15), on this branch. Read Amendment C whole and the
packet docs/review/2026-12-15-P10.2.md (F-1 to F-16 and G-1 to G-7, by file and line).

Scope:
  raqib2/  tests/  README.md  packaging/linux/install-server.sh  packaging/linux/uninstall.sh
  docs/review/2026-12-15-P10.2b-questions.md

What is asked (each by its ruling; the musts first, each with a test red on the old code):
  1. C-1: the report's line written only where the counts were read, each under its deadline.
  2. C-2: a pass in which a step failed is a failed pass and a finding; ended only by a whole pass.
  3. C-3: the one refusal on every road of sign-in where the store is not served or busy.
  4. C-4: a connection failing at any call is busy, and counted toward "not served: unreachable".
  5. C-5, C-6, C-7: the tick's other work apart; one read of a kind running, late reads counted, the
     statement's deadline on PostgreSQL; a finding's being open read from the directory.
  6. C-8, C-9, C-10, C-11, C-12: the split and a factor key that opens nothing; a change taken off after
     its writes; the first administrator's making; the findings' reader; the agent guard's word.
  7. C-13 and C-14: the words, README, the named tests, `--keys` and `--stores-file -`; the questions'
     rulings (Q-2 and Q-4's findings at a start, Q-5's words, Q-7's twenty).
  8. C-15, last: A-14's rest and A-21's rest.
Rules: no real address, host or user name; no path of this machine in a tracked file; no exploit code or
  attack steps; stop only programs you started, by their id, never by name. A ruling you cannot finish
  is named in your questions file as not built, never left half-made in the code.
End: ONE commit `landed: P10.2b ...` or `STOP: P10.2b ...` behind tools/gate.sh green both ways; not pushed.
