# HANDOFF - P5.1  (investigation, first: timeline, search, ATT&CK as declared; ADR-0016; 2026-12-08)

Task: build ADR-0016, decisions 1 to 7, 9 and 10 (8 is designed, NOT built). Read it whole, with D-2, D-10,
D-12, THREAT_MODEL T-7, T-16, T-21, ADR-0008 (who enters a customer), ADR-0009 (what is kept) and how the
store's sixth form was added and its tenant-walk test.

Scope:
  raqib2/server/  raqib2/words.py  tests/  README.md  docs/review/2026-12-08-P5.1-questions.md

What is asked (each by its decision):
  1. The store's seventh form: the five things taken out of each kept line at its keeping, lines held
     before filled in bounded batches, "not read" kept as itself (1); the indexes (7).
  2. The timeline of an endpoint: its page, its bounded reads, its words at a bound, the clock's jump,
     silent times as rows, runs with what was counted and not kept (2).
  3. The search: its form of fixed fields, its bounds, bound parameters alone, its words (3).
  4. One tenant in every read, the operator inside one customer, the two-tenant tests (4); the record's
     line at each opening and each search, never rows or words searched (5).
  5. ATT&CK as the endpoint's engine declared it, shown and searched, with the page's words (6).
  6. The times of decision 10, measured both ways at about 100000 kept lines, said in your questions file
     (a test that measures is not in the gate if it is slow: say how it was run).
  7. One test mended: tests/test_server_store.py's second-tenant test refuses four-digit marks that a
     random identifier can hold by chance (red once, P4.6b Q-8): marks that chance cannot hold.

Exit: gate green both ways as root. GitHub is not running (ADR-0015 D-0): say what waits for it. Hard limits:
ASCII outside docs/; no real name, address, path, account or SID; no exploit code or attack steps; every
read bounded; every tenant's data its own (rule 11). tools/, .github/, HANDOFF.md, docs/specs/ are the
Table's. Design questions go to the questions file. One commit: `landed: P5.1 ...` or `STOP: P5.1 ...`.
