# HANDOFF - P1.3b  the review of P1.3, fixed  (ADR-0004 Amendment A; 2026-11-28)

Task: make enrolment, the ingest, the timer and the agent as their review was ruled. Read, whole and first:
  docs/specs/ADR-0004-enrolment-the-ingest-and-the-agents-sending.md "Amendment A" (A-1 to A-12; A-13 recorded)
The packet it answers, for the detail of each finding: docs/review/2026-11-28-P1.3.md.
Nothing of the store is released: schema version 1 still, no step.

Scope:
  raqib2/ (the whole)   tests/ (the whole)   pyproject.toml

Expect:
  F1 A-1: a right credential never answered by its source's wait; the API's failures counted apart from
     the sign-in's. Tested with a failing sender and a right one at one address, in two tenants.
  F2 A-2 and A-7: a file never there said as a gap, in status and in every beat; one open file a pass; a
     count beyond what was sent is a gap and a new run; a run under a second endpoint is a finding.
  F3 A-3: a credential a row of its own; withdrawn answered as withdrawn for good, under the rate.
  F4 A-4: the agent's home and files judged at every load; a temporary file made new; `--token-file`.
  F5 A-5: requests in the server at once bounded by credential and by tenant; the server's findings and new
     runs of one endpoint bounded, with the line that says what was not written; the count on Findings.
  F6 A-6: the timer started by the app; its last whole pass kept and said when old; the server's own
     absence a finding, and no silence judged for six minutes after. Tested with the replaced clock.
  F7 A-8 to A-11: as their words say. A-12: no value cut on any page at 1280 wide or at 390 wide.
  F8 The tests the packet names (finding 16). No skip. The hand-back's commands still work by hand.

Samples that offend are built from parts at run time. ASCII. No real name of anything in any file.
Gate: `PYTHON=$VENV/bin/python tools/gate.sh` green, with and without RAQIB2_TEST_DATABASES. Install nothing.
Questions: docs/review/2026-11-28-P1.3b-questions.md; one that does not stop the build is written and the
build goes on. ONE commit at the end: `landed: P1.3b ...` or `STOP: ...`.
