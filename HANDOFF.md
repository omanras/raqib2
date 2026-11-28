# HANDOFF - P1.6a  the sign-in page and the organisation  (ADR-0003 Amendment C; 2026-11-28)

Task: the first half of P1.6 alone. The engine's part (ADR-0006) waits for a ruling the builder's stop asked
for, and is NOT this task: bring nothing of the engine, change nothing of the gate.
Read docs/specs/ADR-0003-the-console-a-web-system.md "Amendment C" (C-1, C-2).

Scope:
  raqib2/   tests/

Expect:
  E1 C-1: with one organisation the sign-in page asks none; one answer, one cost, as before; the
     installation's list gains the one method, and the walk's tests hold it.
  E2 C-2: with several, the page asks; it is filled from `?organisation=` and from the browser's last; no
     page shows a list of organisations to one not signed in (a test asks every page with no session, with
     one organisation and with two).
  E3 tests/seed_console.py still seeds a store a person can sign in to, with one organisation and with two.
  E4 No test skips.

ASCII. No real name of anything in any file; no path of this machine. Change no file under docs/ but yours.
Gate: `PYTHON=$VENV/bin/python tools/gate.sh` green, with and without RAQIB2_TEST_DATABASES. Install nothing.
Questions: docs/review/2026-11-28-P1.6a-questions.md. ONE commit at the end: `landed: P1.6a ...` or `STOP: ...`.
