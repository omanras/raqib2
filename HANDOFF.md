# HANDOFF - P10.3  (removing a customer, its export, the key's command: ADR-0023; 2026-12-15)

Task: build ADR-0023 decisions 7 and 8 as Amendment B's B-5 (a) to (i) and Amendment E's E-5 and E-7 rule.
Read decisions 7 and 8, B-5 and Amendment E whole before any code.

Scope:
  raqib2/  tests/  README.md  packaging/linux/install-server.sh  packaging/linux/uninstall.sh
  docs/review/2026-12-15-P10.3-questions.md

What is asked (in this order; each with a test that is red before it):
  1. `raqib2 server store-detach` and `store-attach`: the one refusal on sign-in, ingest and the API for a
     detached customer; the timer skips it; attach only where store and key answer the directory.
  2. `store-export --organisation SUFFIX --to sqlite:///FILE`: read-only, never over a file, compared as
     a copy; the manifest of B-5 (f) on the terminal and beside the file; the digest rule for SQLite.
  3. `store-destroy --organisation SUFFIX --cannot-be-undone`: only of a detached customer; the words of
     B-5 (a) to (c); the record's line of B-5 (d); the directory's row kept as destroyed, date alone.
  4. `customer-key` (E-5): `--reseal-from FILE`, and `--clear --cannot-be-undone`.
  5. Each act's lines in the installation's record and the customer's (B-5 g); refused when not run as
     the directory's owner; the master page shows detached and destroyed, and acts on neither.
  6. README: what "detached", "handed over", "destroyed" mean and do not; the two NIST texts named for
     their terms only, none quoted, conformance to none claimed. The installer's and uninstaller's words.
  7. Last: C-15 (A-14's rest over the pages' routes; A-21's seven weak tests).
Rules: no real address, host or user name; no path of this machine in a tracked file; no exploit code or
  attack steps; stop only programs you started, by their id, never by name. What you cannot finish is
  named in your questions file as not built, never left half-made in the code. No measures here (P10.4).
End: ONE commit `landed: P10.3 ...` or `STOP: P10.3 ...` behind tools/gate.sh green both ways; not pushed.
