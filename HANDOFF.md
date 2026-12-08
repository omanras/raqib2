# HANDOFF - P7.1b  (the fixes of P7.1's review: ADR-0020 Amendment A; 2026-12-09)

Task: fix what ADR-0020 Amendment A rules (A-1 to A-12), on this branch. Read Amendment A whole and the
packet docs/review/2026-12-09-P7.1.md (F-1 to F-14 and G-1 to G-6, by file and function).

Scope:
  raqib2/  tests/  README.md  docs/review/2026-12-09-P7.1b-questions.md

What is asked (each by its ruling):
  1. A-1 (must): a store's fault on the timeline is 500 `failed`, logged; never a 400.
  2. A-2 (must): every wrong try of a held id counted whatever the source's wait; one source alone
     makes the finding, by a test. A-3: no failure lost at the same time; a full map sheds its oldest.
  3. A-4: the body whole within ten seconds and before any seat, or 408 `slow`. A-5: binding reads and
     does not write before a secret is right; the same reads for a tenant or an id not held; measured.
  4. A-6: a token's last hour in the record - at its end, and by the timer for an hour over.
  5. A-8: a value not held by its field's own word. A-9: the page says more tokens than listed; a
     clock's jump judged across a page's edge. A-10: a case's items counted; no answer uncounted.
  6. A-11: statistics asked at the end of the move and of a copy put in (Q-13), times taken again;
     the installation's line after the daily lines (Q-14); README's words (Q-9, Q-11, Q-14, Q-15).
  7. A-7: the tests named, the two that passed for the wrong reason, README's table held whole.
  8. A-12: the fixes of P6.2b - nothing set aside where no line was taken, and its test; the sequence
     named and counted, one cut counted once; the secret looked for with escapes unmade; the tests.

Exit: gate green both ways as root. GitHub is not running (ADR-0015 D-0): say what waits for it. Hard limits
as before: ASCII outside docs/; no real name, address, path, account or SID; no exploit code or attack
steps; no certificate check ever turned off; no route of this API writes but its own counts and the record;
every read bounded; every tenant's data its own (rule 11). tools/, .github/, HANDOFF.md, docs/ (but your
questions file), engine/ are not yours. One commit: `landed: P7.1b ...` or `STOP: P7.1b ...`.
