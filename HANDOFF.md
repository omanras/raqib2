# HANDOFF - none open  (0.16.0 on main: the policy on the endpoint; 2026-12-02)

Task: none on main. Do not build here.

Where things stand (docs/DECISIONS.md D-9 to D-20, O-11, O-12; CHANGELOG.md says what each number measured):
  - main is 0.16.0. Rules and settings go from the console to the endpoints (ADR-0012): groups and
    policies with versions, judged by the engine on the server and again on each endpoint, taken
    whole or not at all, said back; a rule off is a hole the endpoint itself says.
  - the gate is read on GitHub's Linux and Windows at every push to main, with the Windows rig.
  - read on a machine that is not GitHub's through 0.5.0 alone (docs/measurements/).

Next, under D-17, in this order:
  1. P3.4: the installation's settings on the console (D-19: the certificate, the address); an alarm
     for an engine's rules changed by another; the policy's stop a kind of its own.
  2. Protected paths (asked, watched); the status app and the notice (D-6); packages.
  3. Phases 3 to 5 of docs/ROADMAP.md.

Scope:
  (none)
