# HANDOFF - none open  (0.13.0 on main: Windows from the console; 2026-12-01)

Task: none on main. Do not build here.

Where things stand (docs/DECISIONS.md D-9 to D-20, O-11; CHANGELOG.md says what each number measured, and not):
  - main is 0.13.0. The endpoint is whole on Linux and on Windows: installed by one command or from the
    console's "Add a machine", a service that judges its own place, runs the engine's watch and sends.
    The server and the console are Linux's.
  - the gate is read on GitHub's Linux and Windows at every push to main, with the Windows rig: a
    console on loopback, its script run, an endpoint installed, enrolled, heard and counted, removed.
  - read on a machine that is not GitHub's through 0.5.0 alone (docs/measurements/).

Next, under D-17, in this order:
  1. The status app and the notice to the person (D-6); the output to Splunk; packages.
  2. Phase 2 (D-20: every setting and the rules from the console), then Phases 3 to 5 of docs/ROADMAP.md.

Scope:
  (none)
