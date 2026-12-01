# HANDOFF - none open  (0.11.0 on main: Windows - the judge of lists, identity, the bundle; 2026-12-01)

Task: none on main. Do not build here.

Where things stand (docs/DECISIONS.md D-9 to D-20, O-11; CHANGELOG.md says what each number measured, and not):
  - main is 0.11.0. Linux: the server, the console, the endpoint's service and its installs, whole.
    Windows: the agent's code judges its place by the system's lists, reads its identity, and is built
    into a bundle that carries its own Python; no service and no install yet.
  - the gate is read on GitHub's Linux and Windows at every push to main, with the Windows rig.
  - read on a machine that is not GitHub's through 0.5.0 alone (docs/measurements/).

Next, under D-17, in this order:
  1. ADR-0010 P2.2: the service of Windows by the engine's measured code, the install and the uninstall,
     the rest of the rig, the console's command for Windows.
  2. The status app; the output to Splunk; packages.
  3. Phase 2 (D-20: every setting and the rules from the console), then Phases 3 to 5 of docs/ROADMAP.md.

Scope:
  (none)
