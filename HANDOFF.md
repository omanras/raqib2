# HANDOFF - P10.5  (the product's fixes of P10.4's review: ADR-0023 Amendment K; 2026-12-16)

Task: build Amendment K's items marked P10.5, each with a test that is red before it. Nothing else.
Read first: ADR-0023 Amendments I, J and K; docs/review/2026-12-16-P10.4.md (the packet: S-1 to S-7,
Q-1 to Q-4, TESTS); the code it names by file and line.

Scope:
  raqib2/  tests/test_*.py  tests/server_fixtures.py  README.md  docs/review/2026-12-16-P10.5-questions.md

What is asked (in this order):
  1. K-2 (must): no engine closed under a running call, on any road; an engine taken out is given to no
     call, closed at its last call's end, closed by a pass whatever the row's state; counted and said.
  2. K-5: nothing written into a store not serving; the row judged before an act's first write.
  3. K-6 and K-4: destroy under `--store-gone` with a side file; destroy's three words.
  4. K-3: the same server told by host and port in the address alone; else not told, refused.
  5. K-8 q-1: the whole bound of ten seconds on the page of all customers and the provider's report,
     each customer not read said in its row. K-8 q-2: where a policy is judged.
  6. K-10: tests T-1 to T-8. README: K-3, K-5, K-7, K-8's words. Numbers and measures are NOT yours:
     tests/measure_*.py and docs/measurements/ are P10.6's.
Where a ruling cannot be built as written, do not build another: say so in the questions file, build
  the careful side and name it. Never weaken a test to make it pass. No wait goes into any act.
Rules: no real address, host or user name; no path of this machine in a tracked file; no exploit code or
  attack steps; stop only programs you started, by their id, never by name. What you cannot finish is
  named in your questions file as not built. One gate at a time; never a second while one runs.
End: ONE commit `landed: P10.5 ...` or `STOP: P10.5 ...` behind tools/gate.sh green both ways; not pushed.
