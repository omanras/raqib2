# HANDOFF - none open  (0.10.0 on main: the gate green on GitHub's Linux and Windows; 2026-12-01)

Task: none on main. Do not build here.

Where things stand (docs/DECISIONS.md D-9 to D-20, O-11; CHANGELOG.md says what each number measured, and not):
  - main is 0.10.0: the store, the console, enrolment and the ingest, the endpoint's service and the Linux
    installs, the engine under engine/, a machine's identity, installing from the console, signing in by
    name with the provider's master page and the second factor, alarms alone stored (D-12).
  - the gate is read on GitHub's Linux and Windows at every push to main, and by hand for a branch.
  - read on a real machine through 0.5.0 alone (docs/measurements/2026-11-28-field-linux.md).

Next, under D-17, in this order:
  1. ADR-0010: the endpoint on Windows - measured first on GitHub's Windows, then built, then its rig.
  2. The status app; the output to Splunk; packages.
  3. Phase 2 (D-20: every setting and the rules from the console), then Phases 3 to 5 of docs/ROADMAP.md.

Scope:
  (none)
