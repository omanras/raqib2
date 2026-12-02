# HANDOFF - none open  (0.17.0 on main: the installation's settings on the console; 2026-12-02)

Task: none on main. Do not build here.

Where things stand (docs/DECISIONS.md D-9 to D-20, O-11, O-12; CHANGELOG.md says what each number measured):
  - main is 0.17.0. D-20 is built: rules and policies go from the console to the endpoints
    (ADR-0012), and the console's own certificate, address and proxy are set on a page (ADR-0013).
    Two settings stay the shell's for good: where the database is, and the server's own key.
  - the gate is read on GitHub's Linux and Windows at every push to main, with the Windows rig.
  - read on a machine that is not GitHub's through 0.5.0 alone (docs/measurements/).

Next, under D-17, in this order:
  1. Protected paths (asked, watched; docs/specs/PROTECTED-PATHS.md), after its measurements.
  2. The status app and the notice to the person (D-6); packages (deb, rpm).
  3. Phases 3 to 5 of docs/ROADMAP.md.

Scope:
  (none)
