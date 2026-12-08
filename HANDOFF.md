# HANDOFF - P5.2  (investigation, second: a case and its export with a manifest; ADR-0017; 2026-12-08)

Task: build ADR-0017, decisions 1 to 13. Read it whole, with ADR-0016 (and its Amendments A, B), D-2, D-10,
D-12, THREAT_MODEL T-5, T-7, T-11, T-18, raqib2/server/proof.py, how the store's seventh form was added and
copied, how a guarded act and the hour's bound of readings are done, and the test that pins the paths.

Scope:
  raqib2/  tests/  README.md  docs/review/2026-12-08-P5.2-questions.md

What is asked (each by its decision):
  1. The store's eighth form: cases, their items, notes and acts, each keyed by tenant first, copied and
     walked by the tenant-walk test (1); the bounded reads by keys; the findings' chain's check (12).
  2. The case's pages and acts: make, add from the timeline and the search, note, close, make anew from
     a closed one; roles; a record line in each act's own transaction; the bounds and their words (1, 2).
  3. The export: its files, the manifest and its digest on the page, in the record and in a finding of
     the server's own; the bytes the same twice but for what must differ; bounds; in memory; guarded;
     the words of what it does not hold and what a manifest proves (3 to 10).
  4. The verifier: a command outside the server's code, the standard library alone, three codes (11).
  5. One tenant in every read and in the archive; the two-tenant tests with the same everything (8).
  6. The times and bytes of decision 13, both ways, in your questions file.
  7. From ADR-0016 B-2: the Fleet's search button gets its own word back ("Find").

Exit: gate green both ways as root. GitHub is not running (ADR-0015 D-0): say what waits for it. Hard limits:
ASCII outside docs/; no real name, address, path, account or SID; no exploit code or attack steps (a test
of the verifier's refusals uses plain wrong archives); every read bounded; every tenant's data its own.
tools/, .github/, HANDOFF.md, docs/specs/, engine/ are not yours. Design questions go to the questions
file. One commit: `landed: P5.2 ...` or `STOP: P5.2 ...`.
