# HANDOFF - P3.1  the output to Splunk; a wait that has no end  (ADR-0011; ADR-0010 H-3; 2026-12-01)

Task: build what docs/specs/ADR-0011-the-output-to-splunk.md rules - its nine decisions, as its words
say - and ADR-0010 Amendment H-3. Read both first, then ADR-0002 (the store), ADR-0003 (the console),
ADR-0008 A-5 (the sealing), ADR-0009 (what the server keeps), CLAUDE.md rules 4 and 11, and the code:
raqib2/server/store.py, web.py, api.py (the timer), words.py. Change nothing under engine/.
Scope:
  raqib2/   tests/   packaging/linux/   README.md   pyproject.toml (pytest's own settings alone)
  tools/gate.py for H-3 alone

Expect:
  E1 Decisions 1, 2, 7: the page - the address, the token (sealed, never shown again), the index, source
     and source type, the trust, on or off, the trial; each change a line in the record; said before
     it is turned on what leaves; a console without the server's key says the output cannot be set.
  E2 Decisions 3, 4: each alarm line kept and each finding of the server's own sent once each in the
     collector's form, by the timer alone; the mark per tenant, moved on success alone; batches
     bounded; the same batch again after a failure.
  E3 Decision 5: every failure said on the page, counted, and past its bound a finding, once, and
     again when well; growing waits; nothing dropped.
  E4 Decision 6: TLS checked always, no redirect, every call bounded, the address judged when set.
  E5 Decision 9's tests with a stand for the collector, on every database given. Tenancy held.
  E6 H-3: a test that waits past its bound ends the run, red, and the gate keeps and prints what
     names it; held by a test of the gate.

ASCII. No real name, address or path of this machine, or of a runner, in any file. No file of docs/ but
your questions. Gate green with and without RAQIB2_TEST_DATABASES. Install nothing.
Questions: docs/review/2026-12-01-P3.1-questions.md. ONE commit: `landed: P3.1 ...` or `STOP: ...`.
