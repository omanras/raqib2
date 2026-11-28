# HANDOFF - P1.5  what the first real machine showed, fixed  (ADR-0005 Amendment B; 2026-11-28)

Task: build what docs/specs/ADR-0005-the-endpoints-service-and-installing-on-linux.md "Amendment B" rules
(B-1 to B-3; B-4 is recorded, not built). Read it whole first, then
docs/measurements/2026-11-28-field-linux.md, then ADR-0004 decision 4 (the beat) and ADR-0003 decision 2.
The engine is used as it is: change nothing of it, copy none of its code, import nothing of it on the
endpoint's side. Read in the installed engine (the package `raqib` in $VENV) where it writes its holes.

Scope:
  raqib2/ (the whole)   tests/ (the whole)   pyproject.toml   packaging/linux/   tools/build.sh

Expect:
  E1 B-1: the service reads the engine's own holes from the engine's files and sends them in every beat;
     a flag's names are added, never in their place; bounded, the count left out said; holes that cannot
     be read are said as one. Tested with files the engine's own writer wrote.
  E2 B-1 on the console: the Fleet's column says how many are named; the Endpoint's page lists each.
  E3 B-2: `install-server.sh --self-signed NAMES`; the key 0600 and the service's; the listen address; the
     words that say where the certificate is and what the better way is. A run again keeps the certificate.
     Tested against a folder, with the real openssl where the system has it and a refusal in words where not.
  E4 B-2 end to end, in process: an agent given that certificate by --ca is taken; one with no --ca, or
     with a name the certificate does not hold, is refused by the agent itself.
  E5 B-3: the README's two lists, each line of "read" naming docs/measurements.
  E6 No test skips; nothing a test does touches the real system outside its own folder.

ASCII. No real name of anything in any file; no path of this machine. Change no file under docs/ but yours.
Gate: `PYTHON=$VENV/bin/python tools/gate.sh` green, with and without RAQIB2_TEST_DATABASES. Install nothing.
Questions: docs/review/2026-11-28-P1.5-questions.md; one that does not stop the build is written and the
build goes on. ONE commit at the end: `landed: P1.5 ...` or `STOP: ...`.
