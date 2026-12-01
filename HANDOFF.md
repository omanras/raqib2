# HANDOFF - none open  (0.12.0 on main: Windows - the service, the install and the uninstall; 2026-12-01)

Task: none on main. Do not build here.

Where things stand (docs/DECISIONS.md D-9 to D-20, O-11; CHANGELOG.md says what each number measured, and not):
  - main is 0.12.0. Linux: the server, the console, the endpoint's service and its installs, whole.
    Windows: the endpoint whole but for the console's command - a bundle that carries its own Python,
    `agent install` and `agent uninstall`, a service of the system's account that judges its place by
    the system's lists, runs the engine's watch as a child held in a job, and sends.
  - the gate is read on GitHub's Linux and Windows at every push to main, with the Windows rig: the
    service installed, read, its child and its own process ended and seen again, stopped, removed.
  - read on a machine that is not GitHub's through 0.5.0 alone (docs/measurements/).

Next, under D-17, in this order:
  1. ADR-0010 P2.3: the console's command for Windows, and the server's bundle carrying the Windows one.
  2. The status app; the output to Splunk; packages.
  3. Phase 2 (D-20: every setting and the rules from the console), then Phases 3 to 5 of docs/ROADMAP.md.

Scope:
  (none)
