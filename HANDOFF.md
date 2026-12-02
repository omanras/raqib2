# HANDOFF - none open  (0.18.0 on main: protected paths watched, the engine on Linux; 2026-12-02)

Task: none on main. Do not build here.

Where things stand (docs/DECISIONS.md D-9 to D-20, O-11, O-12; CHANGELOG.md says what each number measured):
  - main is 0.18.0. The engine (0.19.0+r2.2) watches protected places on Linux: a helper of the
    watch's own holds fanotify marks, a reach is a line placed in an agent's tree or said not placed,
    two rules judge it. No place is named by anyone yet: the policy and the console are P4.3.
  - the gate is read on GitHub's Linux and Windows at every push to main, with the Windows rig, and
    the path helper's own tests as root on Linux.
  - read on a machine that is not GitHub's through 0.5.0 alone (docs/measurements/).

Next, under D-17, in this order:
  1. P4.2: protected paths, the engine on Windows (ADR-0014 decision 4); P4.3: the policy's places,
     the agent's handing of them, the console's pages.
  2. The status app and the notice to the person (D-6); packages (deb, rpm).
  3. Phases 3 to 5 of docs/ROADMAP.md.

Scope:
  (none)
