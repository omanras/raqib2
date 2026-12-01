# HANDOFF - P1.10b  the review of P1.10, fixed  (ADR-0001 Amendment E; ADR-0009 C; ADR-0008 D; 2026-12-01)

Task: fix what the review found, as the three amendments rule. Read first, whole: the packet
docs/review/2026-12-01-P1.10.md, ADR-0001 Amendment E (E-1 to E-6), ADR-0009 Amendment C (C-1, C-2),
ADR-0008 Amendment D (D-1, D-2). Every finding has its ruling. Nothing under engine/.

Scope:
  tests/   raqib2/   .github/workflows/   README.md   tools/gate.py (the list of Linux alone and its
  line, nothing else)

Expect:
  F1 E-1: two tests - the whole install with a Python of the system's own that is root's, red in words
     where none fits; the refusal of a Python others can write. The Linux job sees that such a Python
     is there before the gate; the workflow's head says what is true.
  F2 E-2: on Windows `status` says the line with no state too; `agent enrol` says what is true of the
     credential's file on its system; tests with the system set; one test that the agent's system is
     the real one's.
  F3 E-3, E-4: the Findings page's words; the two tests of `--db-file -` back on every system, their
     child given what a system needs to start a program.
  F4 E-5: a red result read by running the program's file on the real system; the openssl line's words
     held on every system; the test of a temporary file made able to fail.
  F5 ADR-0009 C-1, C-2: a copy carries the runs' counts, their values and the heads; the test named;
     the marking nothing reaches taken out or held.
  F6 ADR-0008 D-1, D-2: a lapse judged in the write that ends it; the older way of binding taken out,
     or held by a test that nothing of the server calls it.

ASCII. No real name, address or path of this machine, or of a runner, in any file. No file of docs/ but
your questions. Gate: `PYTHON=$VENV/bin/python tools/gate.sh` green, with and without
RAQIB2_TEST_DATABASES. Install nothing. You cannot run Windows: write what you could not run.
Questions: docs/review/2026-12-01-P1.10b-questions.md. ONE commit: `landed: P1.10b ...` or `STOP: ...`.
