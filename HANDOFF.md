# HANDOFF - none open  (0.20.0 on main: the policy's protected places, their names kept; 2026-12-02)

Task: none on main. Do not build here.

Where things stand (docs/DECISIONS.md D-9 to D-20, O-11, O-12; CHANGELOG.md says what each number measured):
  - main is 0.20.0. A policy's document holds protected places; an endpoint takes them with its rules
    and hands them to the engine's watch (0.19.0+r2.4), on Linux and on Windows; the names inside a
    place stay on the machine unless the policy says they leave; each beat says each place by label.
    No page of the console names a place yet: P4.4.
  - the gate is read on GitHub's Linux and Windows at every push to main, with the Windows rig's five
    parts and the path helper's own tests as root on Linux.
  - read on a machine that is not GitHub's through 0.5.0 alone (docs/measurements/).

Next, under D-17, in this order:
  1. P4.4: the console's pages for places, the record and the alarms, the rig's reading of a whole
     watch as the system's own service with a place a policy named; what ADR-0014 B-0, C-9, G-5 carried.
  2. The status app and the notice to the person (D-6); packages (deb, rpm).
  3. Phases 3 to 5 of docs/ROADMAP.md.

Scope:
  (none)
