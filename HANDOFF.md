# HANDOFF - none open  (0.29.0 on main: the forms, and Groups and policies; 2026-12-28)

Task: none on main. Do not build here.

Where things stand (docs/DECISIONS.md D-9 to D-24, T-1 to T-3; CHANGELOG.md says what each number measured):
  - main is 0.29.0: the console's new frame, its Overview, the first run, Add machines, the Endpoints and
    Alerts lists, an endpoint's page, the forms of every guarded act, and Groups and policies. A test sends
    every form of every page as a browser does.
  - the gate is read on GitHub at every push to main: Linux whole, Windows in six parts, the rig in the
    first. On the rig the PostgreSQL way is run in three parts (T-3).
  - the refusal of an open on Linux (ADR-0027) is NOT merged: branch claude/P13.4, switch off, held for
    the commander's word on ADR-0027 B-1 and B-2 and for his run of tests/measure_refusal.py.
  - NOT known: why the commander's store of the form 8 was not moved (ADR-0028 F-4); why one test failed
    once on Windows (ADR-0029 Z-3).

Next, under D-17, in this order:
  1. The console anew, ADR-0029: the other pages - Accounts, Settings, Outputs (H-1), the Activity record,
     Search, Cases, Reports, the installation, the provider's - with Z-5 first; the old names outside the
     pages. A ruling on a review adds nothing (Z-1).
  2. The refusals of 0.28.0 that are not true (Z-4); the cause of the tests T-2 names.
  3. What docs/ROADMAP.md still holds.

Scope:
  (none)
