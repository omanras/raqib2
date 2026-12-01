# HANDOFF - P2.3  Windows from the console: the script, the bundle carried, the rig's third part  (ADR-0010 F)

Task: build ADR-0010 decision 6 as Amendment F rules (F-1 to F-4). Read the ADR whole with its amendments,
both readings in docs/measurements/2026-12-01-windows-runner.md, then ADR-0007 (decisions 4, 5; Amendments
A, B), raqib2/machine.py (Linux's script), raqib2/server/web.py ("Add a machine") and api.py (the bundle and
the script served), raqib2/bundle.py, packaging/linux/install-server.sh, packaging/windows/,
tests/windows_rig.py. Change nothing under engine/.
Scope:
  raqib2/   tests/   packaging/windows/   packaging/linux/   tools/build.sh   .github/workflows/   README.md

Expect:
  E1 F-2: the script for Windows, made for this console as Linux's is - its steps in F-2's order, each
     said, each failure a stop in words; the system's tools by their whole paths; made only where the
     address and the token hold no character the command shell reads for itself; its digest on the page.
     Pure and tested on every system, byte for byte.
  E2 F-2: "Add a machine" offers Windows: the script shown and given as a file to the administrator
     signed in; the token for one use and one hour as Linux's; the page's words say what was measured.
  E3 F-3: the server's bundle carries the Windows endpoint's bundle with its digest in the list; the
     server's install places it where root alone writes; the console serves it to the script as it
     serves Linux's, and nothing else of the disk.
  E4 F-4: the rig's third part after the second, each line said and names masked, the machine left
     clean; where the console cannot be run on Windows, said, and the stand used.
  E5 Tests of every part on every system; tenancy held: a script, a token and a bundle's serving are
     of the tenant that asked.

ASCII. No real name, address or path of this machine, or of a runner, in any file. No file of docs/ but
your questions. No exploit code. Gate green with and without RAQIB2_TEST_DATABASES. Install nothing.
Questions: docs/review/2026-12-01-P2.3-questions.md. ONE commit: `landed: P2.3 ...` or `STOP: ...`.
