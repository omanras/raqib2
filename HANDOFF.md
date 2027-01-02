# HANDOFF - none open  (0.36.0 on main: rules not the policy's, a state of its own; 2027-01-02)

Task: none on main. Do not build here.

Where things stand (docs/DECISIONS.md D-9 to D-25, T-1 to T-3; CHANGELOG.md says what each number measured):
  - main is 0.36.0. The console made anew under D-24 (ADR-0029 A to AH) is on main since 0.32.0;
    0.33.0 to 0.36.0 hold what its reviews had carried (AI to AS).
  - D-25 (2027-01-02): the commander asks for a discovery mode - the console finds the machines and
    installs the agent on them itself. It rules O-10. It comes first.
  - the gate is read on GitHub at every push to main: Linux whole, Windows in six parts, the rig in the
    first. On the rig the PostgreSQL way is run in three parts (T-3).
  - the refusal of an open on Linux (ADR-0027) is NOT merged: branch claude/P13.4, switch off, held for
    the commander's word on ADR-0027 B-1 and B-2 and for his run of tests/measure_refusal.py.
  - NOT known: why the commander's store of the form 8 was not moved (ADR-0028 F-4); why the tests T-2
    names failed once each.

Next, under D-17, in this order, each read before it is ruled (AC-1, AE-6):
  1. D-25: the design first (an ADR of its own), then its tasks.
  2. AS-1 (the row's cell, the state's own class) and AS-2 (the protected places of such an endpoint).
  3. The words of what is kept and not yet so: AN-2, AQ-1, AQ-2.
  4. The old names outside the pages, README's states and values; then what docs/ROADMAP.md still holds.

Scope:
  (none)
