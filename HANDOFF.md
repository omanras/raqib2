# HANDOFF - P6.1  (general reports, with statistics: D-14, D-21, D-22; ADR-0018; 2026-12-08)

Task: build ADR-0018, decisions 1 to 11, and ADR-0017 B-3's flag. Read ADR-0018 whole, with D-2, D-10, D-11,
D-12, D-14, D-21, D-22, THREAT_MODEL T-7, T-15, T-16, T-18, T-21, ADR-0008 (the provider and its page),
ADR-0016 (silences, absences, the hour's bound) and ADR-0017 (a file in memory; the store's move).

Scope:
  raqib2/  packaging/  tests/  README.md  docs/review/2026-12-08-P6.1-questions.md

What is asked (each by its decision):
  1. The store's ninth form: the indexes by time, and each organisation's zone and week's first day;
     moved to by `raqib2 server upgrade-store` alone (9, 11).
  2. The organisation's own time (11): an option where the store is made (`server init` and the
     server's installer), a recorded act in Settings, refused where the zone is not known; reports cut
     by it and say it; a day the clocks change said.
  3. The six reports by day, week, month or a period, each a bounded read inside one tenant, with what
     each says it cannot count, and sight beside every count (2, 3, 4, 5).
  4. The provider's report across customers (6, D-22): counts alone, customer by customer, nothing of a
     customer's content, a customer not read said as such; its record lines.
  5. The page and the file (1); roles and the record's line under the hour's bound (7); the fixed table
     of the record's kinds held by a test (2e).
  6. The times of decision 10, both ways, in your questions file.
  7. ADR-0017 B-3: the move changes a store only with a flag that says it cannot be undone; without it
     it says what it would do; the installer gives the flag.

Exit: gate green both ways as root. GitHub is not running (ADR-0015 D-0): say what waits for it. Hard limits:
ASCII outside docs/; no real name, address, path, account or SID; no exploit code or attack steps; every
read bounded; every tenant's data its own (rule 11). tools/, .github/, HANDOFF.md, docs/, engine/ are not
yours but your questions file. One commit: `landed: P6.1 ...` or `STOP: P6.1 ...`.
