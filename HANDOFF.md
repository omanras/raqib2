# HANDOFF - P1.4  the endpoint's service, and installing on Linux with one command  (ADR-0005; 2026-11-28)

Task: build what docs/specs/ADR-0005-the-endpoints-service-and-installing-on-linux.md rules - its seven
decisions, each as its words say - on 0.3.0. Read it whole first, then ADR-0004 (decision 6 and Amendment A:
A-2, A-4, A-7) and CLAUDE.md rules 4, 5, 6, 7 and 10. Read the engine's own command for its host watch in the
installed engine (the package `raqib` in $VENV), and use it as it is: change nothing of the engine.

Scope:
  raqib2/ (the whole)   tests/ (the whole)   pyproject.toml   packaging/linux/ (new)   tools/build.sh (new)

Expect:
  E1 Decisions 1 and 2: `raqib2 agent service`; the engine's watch as its child, started again when it dies,
     each death a gap said at once; stopped at the supervisor's stop. Standard library alone. Tested in
     process with a child of the tests' own that dies, hangs and ends well.
  E2 Decision 3: tools/build.sh and the bundle, with SHA256SUMS; no network at install. The build may read
     wheels already in pip's cache or in $VENV; where one cannot be had with no network it stops and names it.
  E3 Decisions 4 and 5: the two install scripts (POSIX sh), the units, the environment file and its mode;
     the one-time code printed once; enrolment at install by --token-file.
  E4 Decision 6: uninstall.sh; what it leaves and what --purge removes, each named.
  E5 Decision 7: the scripts take a root to write under and a word that stops them before systemd; the
     tests run them whole against a folder. The refusals: a bad checksum, an old Python, not root.
  E6 A file `packaging/linux/README` (ASCII): the two commands a person types, and each thing not measured.
  E7 No test skips; nothing a test does touches the real system outside its own folder.

ASCII. No real name of anything in any file; no path of this machine. Change no file under docs/ but yours.
Gate: `PYTHON=$VENV/bin/python tools/gate.sh` green, with and without RAQIB2_TEST_DATABASES. Install nothing.
Questions: docs/review/2026-11-28-P1.4-questions.md; one that does not stop the build is written and the
build goes on. ONE commit at the end: `landed: P1.4 ...` or `STOP: ...`.
