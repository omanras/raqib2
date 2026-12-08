# HANDOFF - P7.1  (a program reads the console: tokens to read and the API they read; ADR-0020; 2026-12-08)

Task: build ADR-0020, decisions 1 to 21. Read it whole, with THREAT_MODEL T-6, T-7, T-13, T-18, T-21;
ADR-0003 (sessions, roles), ADR-0008 decision 5, ADR-0016 and its amendments (the fixed filters, the seal,
the record's line under a bound), ADR-0018 A-6; web.py and store.py where they bind a tenant and keep a secret.

Scope:
  raqib2/  tests/  README.md  docs/review/2026-12-08-P7.1-questions.md

What is asked (each by its decision):
  1. The token: made by an administrator alone by a guarded act, bound to one tenant, its kinds, its end,
     its longest quiet or the stated choice; kept as a digest, shown once; ended; none of the provider's
     (1 to 5, 15). The page in Settings (18).
  2. A token is not a session, and the reverse; carried in the header alone (7). One tenant first, from
     the token alone (8). What it never reads (9); the kept line whole to no token (6).
  3. The API under /api/read/v1/: the fixed kinds and fields (6), lists by POST with fixed filters as
     bound parameters (10), pages by a seal and the bounds (11), times, zones and what was not seen as
     values of their own (12), the one form of error (13), no cross-origin reading, no-store (17).
  4. Bounds on asking, failures counted and found, a reader's silence found (14, 15). The record: made,
     ended, one line per token per hour before the hour's first answer (16).
  5. The store's eleventh form by the move command alone; a copy holds every token ended, no digest (19).
  6. README: each kind, its fields, filters, errors and bounds, held to the code's lists by a test (20).
  7. ADR-0019 B-2 (Q-6): a customer's daily line judged from that customer's own record, no list kept.

Exit: gate green both ways as root. GitHub is not running (ADR-0015 D-0): say what waits for it. Hard limits:
ASCII outside docs/; no real name, address, path, account or SID (.example names, the loopback); no exploit
code or attack steps; no certificate check ever turned off; no route of this API writes but its own counts
and the record; every read bounded; every tenant's data its own (rule 11). tools/, .github/, HANDOFF.md,
docs/ (but your questions file), engine/ are not yours. One commit: `landed: P7.1 ...` or `STOP: P7.1 ...`.
