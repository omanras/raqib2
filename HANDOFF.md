# HANDOFF - P10.8  (the leavings of P10.7's review: ADR-0023 Amendment N; 2026-12-16)

Task: build Amendment N's items N-1 to N-9. Each product item has a test that is red before it.
Read first: ADR-0023 Amendments M and N; docs/review/2026-12-16-P10.7.md (the packet: S-1 to S-9, Q-1,
Q-2, Q-7, Q-9, Q-10, Q-11); the code it names by file and line.

Scope:
  raqib2/  tests/test_*.py  tests/server_fixtures.py  tests/measure_stores.py
  docs/measurements/2026-12-15-stores.md  README.md  docs/review/2026-12-16-P10.8-questions.md

What is asked (in this order; the product first, then the words):
  1. N-1: an engine taken out is closed though a later read of the directory fails; the stop too.
  2. N-2: a change of policy reads the customer's row once before it is judged or written, on a
     database server too; refused in M-4's words where the row is not serving.
  3. N-3: no let-go mark for a customer while this console counts its engine as not closed.
  4. N-9: the whole bound judged on a clock read after the lock is held.
  5. N-6: M-1's words and reach (not read is not another's; a schema with no table; never a link).
  6. N-8, N-7: the emptying only under a lock held without waiting; the journal's line in its own words.
  7. N-4, N-5: README, the comments and the paper, each as the packet names it; the script's count of
     lines kept report by report. NO measure is run again: what is not measured is said so.
Where a ruling cannot be built as written, do not build another: say so in the questions file, build
  the careful side and name it. Never weaken a test to make it pass. No wait goes into any act.
Rules: no real address, host or user name, no name or path of this machine in a tracked file; no
  exploit code or attack steps; stop only programs you started, by their id, never by name; only
  databases of the tests' prefix, every one dropped. What you cannot finish is named as not built.
End: ONE commit `landed: P10.8 ...` or `STOP: P10.8 ...` behind tools/gate.sh green both ways; not pushed.
