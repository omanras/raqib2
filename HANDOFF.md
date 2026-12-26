# HANDOFF - none open  (0.23.0 on main: everything since 0.22.0, in one merge; 2026-12-26)

Task: none on main. Do not build here.

Where things stand (docs/DECISIONS.md D-9 to D-24, T-1; CHANGELOG.md says what each number measured):
  - main is 0.23.0: investigation, cases, reports, outputs, the reading API, the collection on request,
    single sign-on, each customer's store its own, the accounts in full, times in the organisation's own
    zone, the field's first word (ADR-0028) and the console's new frame (ADR-0029, D-24).
  - the gate is read on GitHub at every push to main: Linux whole, Windows in four parts, the rig in the
    first. The console is made for Linux alone and says so elsewhere.
  - the refusal of an open on Linux (ADR-0027) is NOT merged: branch claude/P13.4, switch off, held for
    the commander's word on ADR-0027 B-1 and B-2 and for his run of tests/measure_refusal.py.
  - NOT known: why the commander's store of the form 8 was not moved (ADR-0028 F-4).

Next, under D-17, in this order:
  1. The console anew, ADR-0029: P15.2 the Overview, the first run, Add machines; P15.3 the lists;
     P15.4 an endpoint's page; P15.5 the other pages, and the old names outside the pages.
  2. What docs/ROADMAP.md still holds.

Scope:
  (none)
