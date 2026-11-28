# HANDOFF - P1.2b  the console, a web system  (ADR-0003 with its Amendment A; D-8; 2026-11-28)

Task: build what docs/specs/ADR-0003-the-console-a-web-system.md rules - its eight decisions as Amendment A
(A-1 to A-6) now reads them - on the store of P1.1. Amendment A answers every question of
docs/review/2026-11-28-P1.2-questions.md; read it first. Then docs/THREAT_MODEL.md T-7, T-9, T-18.
ADR-0002 Amendment A is NOT this task: change nothing of the store for it.

Scope:
  raqib2/ (the whole)   tests/ (the whole)   pyproject.toml

Expect:
  E1 Decisions 1 and 2: the app, served by `raqib2 server run`; loopback alone without a certificate, a
     refusal to start on any other address without one; each dependency at the exact version in $VENV.
  E2 Decisions 3 and 4 with A-2 and A-3, through the store alone: `server init` names the organisation and
     prints the one-time code (kept as a digest, void after use); accounts with a scrypt digest; sessions as
     rows; sign-in by organisation, name and password, slowed after failures, one answer for every failure;
     a value against forged posts on every changing request, before a session and in one.
  E3 Decision 5's pages, every word from raqib2/server/words.py; silence by A-5 shown as an alarm; a break
     of a chain shown as a break; bounded reads, newest first; times from one clock function a test replaces.
  E4 Decision 6: the one function that binds a request to its tenant; tests that ask every page as a second
     tenant's administrator and with no session. The walk's test holds A-2's list and nothing beside it.
  E5 Decision 7's headers and error page, tested; text from an event shown as text (a test with markup in a
     command and in a path: it comes back escaped).
  E6 Decision 8: one stylesheet of our own, no script, light and dark, states in words. The copy by A-4.
  E7 No test skips; tests run the app in process (the test client), never on a real port.

Samples that offend are built from parts at run time. ASCII. No real name of anything in any file.
Gate: `PYTHON=$VENV/bin/python tools/gate.sh` green, with and without RAQIB2_TEST_DATABASES. Install nothing.
Questions: docs/review/2026-11-28-P1.2b-questions.md, only for what Amendment A does not answer; a question
that does not stop the build is written and the build goes on. ONE commit at the end: `landed: P1.2b ...`.
