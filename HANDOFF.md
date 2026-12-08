# HANDOFF - P6.2  (what leaves in the forms other systems read: OCSF, CEF, the record; ADR-0019; 2026-12-08)

Task: build ADR-0019, decisions 1 to 12. Read it whole, with ADR-0011 and its amendments (the output),
THREAT_MODEL T-4, T-7, T-9, T-11, T-18, D-19, D-20, O-4, O-7; raqib2/server/output.py whole and its tests;
the engine's own ruled mapping to OCSF (engine/tests/test_event.py, C11) and its contract (engine/raqib/event.py).

Scope:
  raqib2/  tests/  README.md  docs/review/2026-12-08-P6.2-questions.md

What is asked (each by its decision):
  1. The store's tenth form: the output's form, kind of destination, path, the record's mark; by the
     move command alone; copied (11).
  2. The reader of a kept line by the engine's contract, "not read" named and never filled (2).
  3. The forms: the present one unchanged; OCSF 1.3.0 by the engine's ruled mapping, with the server's
     findings and the fallback to a Base Event (3); CEF with its escapes, keys, bounds, counts (4);
     techniques and levels by fixed tables (5). The mapping's table written in README as built.
  4. The record as a third stream with its mark, its links, never its chained line; no pass writes a
     record line; a change of the output told first to the destination before (6).
  5. The new kind of destination, its address and secret, TLS always checked; the collector taking the
     new forms (7). Bounds, order, the key that stays the same (8). Failure as ADR-0011 (9).
  6. One tenant in every line that leaves (10). The page's words for each form and kind.
  7. The parsers of the standard library and the stand-in receiver in tests (12).

Exit: gate green both ways as root. GitHub is not running (ADR-0015 D-0): say what waits for it. Hard limits:
ASCII outside docs/; no real name, address, path, account or SID (a destination in tests is a .example name
or the loopback); no exploit code or attack steps; no certificate check ever turned off or gone round;
every wait and read bounded; every tenant's data its own. tools/, .github/, HANDOFF.md, docs/ (but your
questions file), engine/ are not yours. One commit: `landed: P6.2 ...` or `STOP: P6.2 ...`.
