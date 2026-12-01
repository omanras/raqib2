# HANDOFF - none open  (0.14.0 on main: the output to Splunk; 2026-12-01)

Task: none on main. Do not build here.

Where things stand (docs/DECISIONS.md D-9 to D-20, O-11; CHANGELOG.md says what each number measured, and not):
  - main is 0.14.0. The endpoint is whole on Linux and on Windows; the server and the console are
    Linux's; an organisation's alarms and the server's findings leave, where its administrator turns
    it on, for a collector of its own (Splunk's form; not measured against a real Splunk: O-4).
  - the gate is read on GitHub's Linux and Windows at every push to main, with the Windows rig.
  - read on a machine that is not GitHub's through 0.5.0 alone (docs/measurements/).

Next, under D-17, in this order:
  1. Phase 2 (D-20): every setting on the console; the rules seen, switched and added there.
  2. The status app and the notice to the person (D-6); packages.
  3. Phases 3 to 5 of docs/ROADMAP.md.

Scope:
  (none)
