# HANDOFF - P1.7  a machine's identity on the console; installing an endpoint from the console  (2026-11-30)

Task: build what docs/specs/ADR-0007-identity-and-installing-from-the-console.md rules - its decisions 1 to
5 and 7, each as its words say. Read it whole first, then docs/DECISIONS.md D-13 and D-16, ADR-0004
(decisions 1, 2, 4 and Amendment A: A-4), ADR-0005 (Amendment A: A-1; Amendment C: C-3), CLAUDE.md rules 10, 11.
Change nothing under engine/.

Scope:
  raqib2/   tests/   pyproject.toml   packaging/linux/   tools/build.sh   README.md
  .github/workflows/gate.yml (ONLY for decision 7)

Expect:
  E1 Decision 1: the endpoint says its host name, system, interfaces with hardware and IP addresses, at
     enrolment and in every beat; standard library alone, no command run; bounded; what is not read said.
  E2 Decision 2: the store keeps the last said and, apart, where the console heard it from; the Fleet's
     columns and its search within the tenant; the Endpoint's page under two headings.
  E3 Decision 3: the two findings, with and without an alarm; tested with the replaced clock.
  E4 Decision 4: "Add a machine" on the Enrolment page; the token for one use and one hour; the script made
     for it; the certificate's fingerprint and the bundle's digest checked by the script; the token never
     on a command line; the bundle served to a good token alone. The script run whole in tests against a
     console in process, with a made certificate; each refusal tested.
  E5 Decision 5: the server's bundle carries the endpoint's; install-server.sh places it; the page's words
     where there is none, and where the console listens on loopback alone.
  E6 Decision 7: the workflow and the tests of its shape.
  E7 No test skips; tests/seed_console.py still seeds; the by-hand commands in README.md still work.

ASCII. No real name, address or path of this machine in any file. No file of docs/ but yours.
Gate: `PYTHON=$VENV/bin/python tools/gate.sh` green, with and without RAQIB2_TEST_DATABASES. Install nothing.
Questions: docs/review/2026-11-30-P1.7-questions.md. ONE commit at the end: `landed: P1.7 ...` or `STOP: ...`.
