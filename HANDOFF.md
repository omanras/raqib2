# HANDOFF - P10.4  (the measures of each customer's store: ADR-0023 Amendment J; 2026-12-15)

Task: measure, and say what was measured. No change to the product: nothing under raqib2/ is touched.
Read first: ADR-0023 Amendment J (J-2 is the list), its "Measured and not measured", decisions 3 and 6,
Amendments A (A-2, A-4) and C (C-13); tests/measure_report.py and tests/measure_reading.py (the form
of a measuring script); docs/measurements/2026-12-02-protected-paths.md (the form of a paper).

Scope:
  tests/measure_stores*.py  docs/measurements/2026-12-15-stores.md  README.md
  docs/review/2026-12-15-P10.4-questions.md

What is asked: J-2's nine measures, in its order, each on SQLite and on PostgreSQL where it applies.
  For each: the machine's kind, the database and its version, how many runs and their spread, the
  number, and what it does not show. A measure that cannot be made here is said as NOT measured, with
  the cause. A measure that shows a chosen number to be wrong changes nothing: it is a question.
  README: each number it says as chosen and not measured is said as measured where it now is.
Rules for the runs: one heavy run at a time; never while the gate runs. On the rig make only databases
  of the tests' own prefix and drop every one you made; leave the rig as you found it. Keep what you
  write under a temporary folder of your own and remove it. Bound each run's time; a run past an hour
  is stopped (by its id) and said. Write the paper as you go, measure by measure.
Rules: no real address, host or user name, and no name of this machine, in any file; no path of this
  machine in a tracked file; no exploit code or attack steps; stop only programs you started, by their
  id, never by name. What you cannot finish is named in your questions file as not measured.
End: ONE commit `landed: P10.4 ...` or `STOP: P10.4 ...` behind tools/gate.sh green both ways; not pushed.
