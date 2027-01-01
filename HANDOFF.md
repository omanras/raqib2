# HANDOFF - none open  (0.32.0 on main: the provider's page; 2027-01-01)

Task: none on main. Do not build here.

Where things stand (docs/DECISIONS.md D-9 to D-24, T-1 to T-3; CHANGELOG.md says what each number measured):
  - main is 0.32.0. Made anew under D-24 (ADR-0029 A to AH): the frame, Overview, first run, Add
    machines, Endpoints, Alerts, an endpoint, Groups and policies, the pages of administration, the
    pages of Investigate, the provider's page and a person's own pages. The pages before a session
    and the glossary were looked at and left as they are.
  - the gate is read on GitHub at every push to main: Linux whole, Windows in six parts, the rig in the
    first. On the rig the PostgreSQL way is run in three parts (T-3).
  - the refusal of an open on Linux (ADR-0027) is NOT merged: branch claude/P13.4, switch off, held for
    the commander's word on ADR-0027 B-1 and B-2 and for his run of tests/measure_refusal.py.
  - NOT known: why the commander's store of the form 8 was not moved (ADR-0028 F-4); why the tests T-2
    names failed once each.

Next, under D-17, in this order:
  1. One task with the store in its scope, for what the new console carries: ADR-0029 AH-1 first, then
     Z-4, N-1, AB-8, AC-2, AC-3, and what AE-7, AF and AH carry. A ruling names no road, method or
     field the Table has not read (AC-1, AE-6).
  2. The old names outside the pages (README, `raqib2 --help`, the installers' words).
  3. What docs/ROADMAP.md still holds.

Scope:
  (none)
