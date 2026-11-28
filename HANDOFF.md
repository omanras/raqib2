# HANDOFF - P1.3  enrolment, the ingest, silence as a finding, the agent's sending  (ADR-0004; 2026-11-28)

Task: build what docs/specs/ADR-0004-enrolment-the-ingest-and-the-agents-sending.md rules - its eight
decisions, each as its words say - on the store and the console of 0.2.0. Read it whole first, then
ADR-0002 (decision 3, Amendments A and B), ADR-0003 (decision 6, Amendments A and B), CLAUDE.md rules 4, 5, 11.

Scope:
  raqib2/ (the whole)   tests/ (the whole)   pyproject.toml

Expect:
  E1 Decision 1: /api/v1/ in the console's app; one function binds an API request to its tenant by the
     endpoint's credential; one answer, slowed, for a credential not known or not right.
  E2 Decision 2: the Enrolment page (make, list, withdraw; in the record); `raqib2 agent enrol`; the
     credential kept as a digest on the server and in a 0600 file on the endpoint; a name enrolled refused.
  E3 Decisions 3 and 4: lines and the beat, bounded; the answer for each line; the cursor follows the
     server's count; heard written at every request; a gap said by the agent is a finding.
  E4 Decision 5: the server's timer and its findings table; one line for a silence, one when heard again;
     the Findings page shows both kinds; the walk over tenants named in the installation's list.
  E5 Decision 6: `raqib2 agent run [--once]` and `raqib2 agent status`, standard library alone on the
     endpoint's side (the agent imports nothing of raqib2/server/); offline it waits and loses nothing.
  E6 Decision 7's bounds, tested.
  E7 Decision 8's tests, in process, no real port, no skip; tests/seed_console.py still seeds; a second
     script or its lines in the hand-back say how to enrol and send by hand on a loopback port.

Samples that offend are built from parts at run time. ASCII. No real name of anything in any file.
Gate: `PYTHON=$VENV/bin/python tools/gate.sh` green, with and without RAQIB2_TEST_DATABASES. Install nothing.
Questions: docs/review/2026-11-28-P1.3-questions.md; one that does not stop the build is written and the
build goes on. ONE commit at the end: `landed: P1.3 ...` or `STOP: ...`.
