# HANDOFF - P1.2  the console, a web system  (ADR-0003; D-8; 2026-11-28)

Task: build what docs/specs/ADR-0003-the-console-a-web-system.md rules - its eight decisions, each as its
words say - on the store of P1.1 (raqib2/server/store.py, already here). Read it whole first, then
docs/THREAT_MODEL.md T-7, T-9, T-18 and docs/specs/ADR-0002 decisions 1, 3 and 7.

Scope:
  raqib2/server/ (web.py, words.py, templates/, static/; store.py ONLY to add what E2 names)
  raqib2/cli.py (`raqib2 server init`, `raqib2 server run`)  pyproject.toml (the `server` extra)
  tests/ (new files; tests/test_server_store.py ONLY to extend the walk of every method;
  tests/test_stdlib_only.py and tests/test_workflow.py ONLY for the new dependencies)

Expect:
  E1 Decisions 1 and 2: the app, served by `raqib2 server run`; loopback alone without a certificate, a
     refusal to start on any other address without one; each dependency at the exact version in $VENV.
  E2 Decisions 3 and 4, through the store alone (new tables and methods, the tenant first, the walk
     extended): the first-run code kept as a digest and void after use; accounts with a scrypt digest;
     sessions as rows; sign-in slowed after failures; a value tied to the session on every changing request.
  E3 Decision 5's pages, every word from raqib2/server/words.py; silence shown as an alarm; a break of a
     chain shown as a break; times passed in from one clock function a test replaces.
  E4 Decision 6: the one function that binds a request to its tenant; tests that ask every page as a second
     tenant's administrator and with no session.
  E5 Decision 7's headers and error page, tested; text from an event shown as text (a test with markup in a
     command and in a path: it comes back escaped).
  E6 Decision 8: one stylesheet of our own, no script, light and dark, states in words.
  E7 No test skips; tests run the app in process (the test client), never on a real port.

Samples that offend are built from parts at run time. ASCII. No real name of anything in any file.
Gate: `PYTHON=$VENV/bin/python tools/gate.sh` green, with and without RAQIB2_TEST_DATABASES. Install nothing.
Questions: docs/review/2026-11-28-P1.2-questions.md. ONE commit at the end: `landed: P1.2 ...` or `STOP: ...`.
