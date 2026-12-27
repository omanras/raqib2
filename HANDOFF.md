# HANDOFF - none open  (0.25.0 on main: the first run and Add machines; 2026-12-27)

Task: none on main. Do not build here.

Where things stand (docs/DECISIONS.md D-9 to D-24, T-1, T-2; CHANGELOG.md says what each number measured):
  - main is 0.25.0: the console's new frame, its Overview, the first run that says where its code is, and
    Add machines in three steps.
  - the gate is read on GitHub at every push to main: Linux whole, Windows in six parts, the rig in the
    first. The console is made for Linux alone and says so elsewhere.
  - the refusal of an open on Linux (ADR-0027) is NOT merged: branch claude/P13.4, switch off, held for
    the commander's word on ADR-0027 B-1 and B-2 and for his run of tests/measure_refusal.py.
  - NOT known: why the commander's store of the form 8 was not moved (ADR-0028 F-4).

Next, under D-17, in this order:
  1. The console anew, ADR-0029: the lists - Endpoints and Alerts with plain words, filters, fewer columns,
     a read of the silent endpoints first, where Open leads on Alerts; then an endpoint's page; then the
     other pages, the step of an output (H-1), and the old names outside the pages.
  2. The cause of the tests T-2 names.
  3. What docs/ROADMAP.md still holds.

Scope:
  (none)
