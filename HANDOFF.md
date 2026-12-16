# HANDOFF - P10.6  (the measures made again: ADR-0023 Amendments K and L; 2026-12-16)

Task: make the measures K and L name, and make the paper and README true. One small fix of the product
(L-1 K8-1), with its test red before it. Nothing else under raqib2/ is touched.
Read first: ADR-0023 Amendments K (K-1, K-8, K-9) and L; docs/review/2026-12-16-P10.4.md (M-1, S-8 to
S-13, MEASURES B-2, B-3, B-6, Q-7, Q-9, Q-10); docs/measurements/2026-12-15-stores.md.

Scope:
  tests/measure_stores*.py  tests/measure_report.py  docs/measurements/2026-12-15-stores.md  README.md
  raqib2/server/removal.py  tests/test_stores_p106.py  docs/review/2026-12-16-P10.6-questions.md

What is asked (in this order):
  1. L-1 K8-1: destroy removes a judging folder left under the customer's folder and says it.
  2. K-9, the script: it removes what it made (SQLite too), clears only a folder it made, uses the
     tests' exact prefix; every claim of the paper comes from the script as committed.
  3. K-1: the cold measure with one customer, every request truly cold.
  4. L-2: the whole bound (10, 20, 50 slow; 200 none slow, warm and cold; both kinds); the policy's
     folder in its new places; engines taken out beside the open ones; one directory read beside a
     call; tests/measure_report.py mended and run once.
  5. K-9, the paper and README: each claim the packet names is measured, or said as inferred, or as NOT
     measured; the versions named; README says which numbers stay not measured, its lines wrapped.
  A measure that shows a chosen number to be wrong changes nothing: it is a question.
Rules for the runs: one heavy run at a time; never while the gate runs; only databases of the tests'
  prefix, every one dropped; each run bounded, stopped by its id past an hour and said.
Rules: no real address, host or user name, no name or path of this machine in a tracked file; no
  exploit code or attack steps; stop only programs you started, by their id, never by name.
End: ONE commit `landed: P10.6 ...` or `STOP: P10.6 ...` behind tools/gate.sh green both ways; not pushed.
