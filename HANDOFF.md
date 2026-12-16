# HANDOFF - P10.7  (the fixes of the review of P10.5 and P10.6: ADR-0023 Amendment M; 2026-12-16)

Task: build Amendment M's items M-1 to M-11. Each product item has a test that is red before it.
Read first: ADR-0023 Amendments K, L and M; docs/review/2026-12-16-P10.6.md (the packet: M-1 to M-3,
S-1 to S-11, Q-1, Q-14, TESTS, MEASURES); the code it names by file and line.

Scope:
  raqib2/  tests/test_*.py  tests/server_fixtures.py  tests/measure_stores*.py  tests/measure_report.py
  docs/measurements/2026-12-15-stores.md  README.md  docs/review/2026-12-16-P10.7-questions.md

What is asked (in this order; the product first, then the one measure, then the words):
  1. M-1 (must): no destroy ends done with a file at the store's own path, under `--store-gone` too.
  2. M-5, M-6: an engine being closed is counted until closed; one failed close leaves no other
     unclosed; a call is given its own engine again before the table of customers not known.
  3. M-4: a policy change refused where the row is not serving. M-7: the whole bound before each begin.
  4. M-8: a failure after the unlink ends FAILED in words. M-9: the journal names no customer.
  5. M-10: the console empties its own judging folder at its start and says how many.
  6. M-3 (must): the provider's report measured with its day's lines (50 and 200 none slow, warm and
     cold, both kinds; 50 with ten slow). One heavy run at a time, never while the gate runs.
  7. M-2 (must) and M-11: the paper's and README's words, each as the packet names it.
  The chosen numbers stay (M-13, M-14): README says the three limits plainly; nothing else of them.
Where a ruling cannot be built as written, do not build another: say so in the questions file, build
  the careful side and name it. Never weaken a test to make it pass. No wait goes into any act.
Rules: no real address, host or user name, no name or path of this machine in a tracked file; no
  exploit code or attack steps; stop only programs you started, by their id, never by name; only
  databases of the tests' prefix, every one dropped. What you cannot finish is named as not built.
End: ONE commit `landed: P10.7 ...` or `STOP: P10.7 ...` behind tools/gate.sh green both ways; not pushed.
