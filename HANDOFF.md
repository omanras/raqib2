# HANDOFF - P5.2b  (the fixes of P5.2's review: ADR-0017 Amendment A; 2026-12-08)

Task: fix what ADR-0017 Amendment A rules (A-1 to A-9), on this branch. Read Amendment A whole (A-0 is what
the Table measured) and the packet docs/review/2026-12-08-P5.2.md (F-1 to F-13, G-1 to G-6, by file and line).

Scope:
  raqib2/  packaging/  tests/  README.md  docs/review/2026-12-08-P5.2b-questions.md

What is asked (each by its ruling):
  1. A-1 (high), first: one command of its own moves a store forward, says each step and that it cannot
     be undone, and refuses what it must; the server's run never changes a store's form and names that
     command; the installer learns the form before it replaces anything, runs the move before the unit
     starts, and leaves no new code under a unit that will start where the move failed; `server init
     --unless-made` takes an older store as made. Tests run the installer's road and the server's run on
     a store of an older form, both ways. README and the installers' words say the road.
  2. A-2 the verifier: form's failures as cannot be read, no traceback; four codes; each check not made
     named; entries counted from the end record. A-3 an endpoint's files, and "not proved" said apart.
  3. A-4 the case's page past the bound, a case not held, the notes' bound, the refusal's words.
     A-5 what the archive and the verifier say. A-6 what a note and a name refuse.
  4. A-8: G-3 an absence's blind time with its hold; G-5 a seal's end; G-6 the entry's path judged for a
     link in every part, a failed removal said.
  5. A-7 the tests named hold the thing itself.

Exit: gate green both ways as root. GitHub is not running (ADR-0015 D-0): say what waits for it. Hard limits
as before: ASCII outside docs/; no real name, address, path, account or SID; no exploit code or attack
steps; every read bounded; every tenant's data its own; a store is never moved by a road that did not say
so. tools/, .github/, HANDOFF.md, docs/specs/, engine/ are not yours. One commit: `landed: P5.2b ...` or
`STOP: P5.2b ...`.
