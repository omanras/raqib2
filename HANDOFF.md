# HANDOFF - none open  (0.15.0 on main: the policy on the server; 2026-12-01)

Task: none on main. Do not build here.

Where things stand (docs/DECISIONS.md D-9 to D-20, O-11, O-12; CHANGELOG.md says what each number measured):
  - main is 0.15.0. The console holds groups and policies: the engine's rules seen, switched and
    added there, judged by the engine, with versions. No endpoint takes a policy yet: P3.3.
  - the gate is read on GitHub's Linux and Windows at every push to main, with the Windows rig.
  - read on a machine that is not GitHub's through 0.5.0 alone (docs/measurements/).

Next, under D-17, in this order:
  1. P3.3: the policy on the endpoint (ADR-0012 decisions 7, 8), built on claude/P3.3.
  2. P3.4: the installation's settings on the console (D-19); protected paths; the status app; packages.
  3. Phases 3 to 5 of docs/ROADMAP.md.

Scope:
  (none)
