# HANDOFF - none open  (0.28.0 on main: an endpoint's page, and the forms mended; 2026-12-27)

Task: none on main. Do not build here.

Where things stand (docs/DECISIONS.md D-9 to D-24, T-1 to T-3; CHANGELOG.md says what each number measured):
  - main is 0.28.0: the console's new frame, its Overview, the first run, Add machines, the Endpoints and
    Alerts lists, and an endpoint's page. 0.24.0 to 0.27.0 held a fault: no form of an endpoint's or a
    group's page did anything from a browser (CHANGELOG 0.28.0; ADR-0029 S-1). Mended here.
  - the gate is read on GitHub at every push to main: Linux whole, Windows in six parts, the rig in the
    first. On the rig the PostgreSQL way is run in three parts (T-3).
  - the refusal of an open on Linux (ADR-0027) is NOT merged: branch claude/P13.4, switch off, held for
    the commander's word on ADR-0027 B-1 and B-2 and for his run of tests/measure_refusal.py.
  - NOT known: why the commander's store of the form 8 was not moved (ADR-0028 F-4).

Next, under D-17, in this order:
  1. The console anew, ADR-0029: the other pages - S-1's test of every form first; then S-2 to S-4, the
     forms' own design (decision 7), N-1, N-4, P-6's first, the step of an output (H-1), the old names
     outside the pages.
  2. The cause of the tests T-2 names.
  3. What docs/ROADMAP.md still holds.

Scope:
  (none)
