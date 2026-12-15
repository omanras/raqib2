# HANDOFF - P10.3e  (the shoulds of P10.3d's review: ADR-0023 Amendment I; 2026-12-15)

Task: build Amendment I, each item with a test that is red before it. Nothing else.
Read first: ADR-0023 Amendments H and I; docs/review/2026-12-15-P10.3d.md (the packet: S-1 to S-8,
QUESTIONS, TESTS); the code it names by file and line.

Scope:
  raqib2/  tests/  README.md  docs/review/2026-12-15-P10.3e-questions.md

What is asked (in this order):
  1. I-1 (must): the count of running calls kept where the console gives a customer's store; no road
     outside it; a test that fails where a method takes a store outside the count.
  2. I-2: destroy's order (store, row, key, counts) and its words, each as ruled there.
  3. I-3 and I-4: the page's answer in the race; a store not kept is closed; the row read again
     before the removal and written only where still detached.
  4. I-5: item 3 (a database not there against a server not reached), item 6's words, item 7 (the five
     statements named in one place and the store's test holding the list exact).
  5. I-6: README made true to the code.
  6. I-7: every test the packet names as weak or missing.
Where a ruling cannot be built as written, do not build another: say so in the questions file, build
  the careful side and name it. Never weaken a test to make it pass. No wait goes into any act.
Rules: no real address, host or user name; no path of this machine in a tracked file; no exploit code or
  attack steps; stop only programs you started, by their id, never by name. What you cannot finish is
  named in your questions file as not built. One gate at a time; never a second while one runs.
End: ONE commit `landed: P10.3e ...` or `STOP: P10.3e ...` behind tools/gate.sh green both ways; not pushed.
