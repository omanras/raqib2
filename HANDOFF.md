# HANDOFF - none open on main  (0.14.0; ADR-0012 written: the policy; 2026-12-01)

Task: none on main. Do not build here.

Where things stand (docs/DECISIONS.md D-9 to D-20, O-11, O-12; CHANGELOG.md says what each number measured):
  - main is 0.14.0. The endpoint is whole on Linux and on Windows; the server and the console are
    Linux's; an organisation's alarms leave, where it turns it on, for a collector of its own.
  - docs/specs/ADR-0012-the-policy-rules-and-settings-from-the-console.md is the design of D-20.
    P3.2 (the server's side) is built on claude/P3.2; P3.3 (the endpoint's side) follows it.
  - read on a machine that is not GitHub's through 0.5.0 alone (docs/measurements/).

Next, under D-17, in this order:
  1. P3.2, P3.3 (ADR-0012).
  2. The installation's settings on the console (D-19); protected paths; the status app; packages.
  3. Phases 3 to 5 of docs/ROADMAP.md.

Scope:
  (none)
