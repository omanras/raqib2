# HANDOFF - P10.2  (the carried rulings of P10.1b; the provider's pages by deadline; ADR-0023; 2026-12-15)

Task: build what ADR-0023 Amendment B carries (B-2 Q-4, B-3) and decision 6, on this branch. Read Amendments
A and B whole, decision 6, and "Not built" in docs/review/2026-12-14-P10.1b-questions.md.

Scope:
  raqib2/  tests/  README.md  packaging/linux/install-server.sh  packaging/linux/uninstall.sh
  docs/review/2026-12-15-P10.2-questions.md

What is asked (in this order; each with a test red on the old code):
  1. A-9 whole, with A-15's test: the key's identifier in the directory; a key missing, unreadable or of
     another identifier never made anew - its fields read as not set, a finding with an alarm for each
     customer; the `--keys` folder's mode, owner and place checked at the start.
  2. A-10, and A-11's rest: the split seals each customer's fields again under its key and compares them
     opened; the factor key's road removed; one read of the old store held from its start to its end.
  3. A-5 by a count of its own (B-3); A-6's rest: the reads seen at the engine; B-2 Q-4: a sign-in whose
     store turns not served or busy while it is answered gets the one refusal, never a 503.
  4. Decision 6: the master page, the report and the timer read each customer by a deadline of its own
     (2 s on a page, 10 s in the report, four at once); a store slow, not served or older is a row that
     says so, never left out, never a nought; the timer passes each customer apart; entering a customer
     not served is refused in words. Red first: a store that sleeps five seconds delays the master page
     by no more than its deadline, and another customer's silences are judged on time.
  5. A-14's rest (the marker test rebuilt), A-21's rest (G-4's tests), A-17's rest (the installer's
     `--stores-file`, handed on standard input, written nowhere).
Not in this task: store-detach, store-attach, store-destroy, store-export, the measures (P10.3).
Rules: no real address, host or user name; no path of this machine in a tracked file; no exploit code or
  attack steps; stop only programs you started, by their id, never by name. A ruling you cannot finish
  is named in your questions file as not built, never left half-made in the code.
End: ONE commit `landed: P10.2 ...` or `STOP: P10.2 ...` behind tools/gate.sh green both ways; not pushed.
