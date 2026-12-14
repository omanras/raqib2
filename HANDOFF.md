# HANDOFF - P10.1b  (the fixes of P10.1's review: ADR-0023 Amendment A; 2026-12-14)

Task: fix what ADR-0023 Amendment A rules (A-1 to A-21), on this branch. Read Amendment A whole and the
packet docs/review/2026-12-14-P10.1.md (F-1 to F-20 and G-1 to G-6, by file and line).

Scope:
  raqib2/  tests/  README.md  packaging/linux/install-server.sh  packaging/linux/uninstall.sh
  docs/review/2026-12-14-P10.1b-questions.md

What is asked (each by its ruling; the musts first, each with a test red on the old code):
  1. A-1: a code voided only after its store is found served; another code where no account is held.
  2. A-2: the bound of connections open, none idle on a database server, a deadline; a failure to
     connect is busy, not served only after two passes. A-4: Busy answered busy; the pool of ten.
  3. A-3: every change into "not served" a record line, a log line and a finding of the installation
     kept in the directory; the state kept; "served again" and the span as the server's absence.
  4. A-20: a line feed in a collected line over the API: the one answer and its finding.
  5. A-5, A-6: "continue" counted; nothing told a stranger by a store. A-7: adding a customer
     finished or removed. A-8: a session bound once. A-9, A-10: a key never made anew; its folder
     checked; the split seals again. A-11, A-12, A-13: the split's reading, its flag, its finish;
     the move's endings and the installer. A-17, A-18: no password in an address; the owner.
  6. A-14, A-15: the marker test rebuilt; the tests that are missing; the owed lines' bound.
  7. A-16, A-19: README and the report's words. A-21: the rest of P9.1b.

Exit: gate green both ways as root. GitHub is not running (ADR-0015 D-0): say what waits for it. Hard limits
as before: ASCII outside docs/; no real name, address, path, account or SID; no exploit code or attack
steps; no new dependency; no file or folder deleted but one this run made, by its own mark; every read
bounded; every tenant's data its own. tools/, .github/, HANDOFF.md, docs/ (but your questions file),
engine/ are not yours. Stop only processes you started, by their id.
One commit: `landed: P10.1b ...` or `STOP: P10.1b ...`.
