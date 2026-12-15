# HANDOFF - P10.3c  (C-15 and the tests left: ADR-0023 Amendments A, C, F, G; 2026-12-15)

Task: write the tests four tasks carried and did not write. Tests alone, but for G-5's one function.
Read first: ADR-0023 Amendment A's A-14 and A-21, Amendment C's C-15, Amendment G; and in
docs/review/2026-12-14-P10.1.md the finding G-4 (the seven weak tests, each named there).

Scope:
  tests/  raqib2/server/store.py (the function `others` alone)  docs/review/2026-12-15-P10.3c-questions.md

What is asked (in this order):
  0. G-5: `others` leaves out the server's autovacuum workers and nothing else; a test holding that as
     far as it can be held with no worker at hand, and saying what it does not hold.
  1. A-21's rest: each of G-4's seven weak tests mended so that it is red when the claim it names is
     broken. For each, say in the questions file how you saw it red (the line you changed and put back).
  2. A-14's rest: the marker test's remaining texts, each filled over the page's own route (a request to
     the page, not a call into the store), and read back in no other customer's page, export or record.
  3. Amendment G's G-3: a test of `customer-key --clear` emptying an output's token and a client secret;
     tests of the collection road and of the single sign-on's start for a detached customer, each
     answered as a customer no directory names.
A test that finds a fault in the code does not mend it: keep the test, mark it expected to fail and
  strict, name the fault beside it and in the questions file. Never weaken a test to make it pass.
Rules: no real address, host or user name; no path of this machine in a tracked file; no exploit code or
  attack steps; stop only programs you started, by their id, never by name. What you cannot finish is
  named in your questions file as not built. One gate at a time; never a second while one runs.
End: ONE commit `landed: P10.3c ...` or `STOP: P10.3c ...` behind tools/gate.sh green both ways; not pushed.
