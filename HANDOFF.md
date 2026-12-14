# HANDOFF - P9.1b  (the fixes of P9.1's review: ADR-0022 Amendment A; 2026-12-14)

Task: fix what ADR-0022 Amendment A rules (A-1 to A-20), on this branch. Read Amendment A whole and the
packet docs/review/2026-12-14-P9.1.md (F-1 to F-17 and G-1 to G-10, by file and line).

Scope:
  raqib2/  tests/  README.md  docs/review/2026-12-14-P9.1b-questions.md

What is asked (each by its ruling; the musts first, each with a test red on the old code):
  1. A-1: a fresh sign-in judges the roles claim. A-2: break-glass by the store's one test; the mark
     taken with the factor or the role. A-3: a right password refused costs what a wrong one costs.
  2. A-4: RFC 7515 A.2 and A.3 as printed (docs/review/2026-12-14-P9.1-rfc7515-examples.md).
  3. A-17: the word of alarm lines not checked beside the proof, in the verifier, the archive, the API.
     A-18: the agent's own bounds, a part's among them; thirty days by its own clock.
     A-19: a collected line with a line feed refused; the case exported and verified.
  4. A-5: the start's reads. A-6: a sign-in passes what its start counted. A-7: the cookie's seal, the
     return counted before its first write, the one answer.
  5. A-8: no default name claim; `email_verified`; the first binding's alarm. A-9: `sub`'s one bound.
  6. A-10: who turns it off; what ends; `raqib2 server sso-off`; the unbinding. A-11: a provider's
     silence. A-13: the alarms of a change. A-14: a mark for one act.
  7. A-12: README and the page. A-15: the stand-in and the tests. A-20: the rest of P8.1b.

Exit: gate green both ways as root. GitHub is not running (ADR-0015 D-0): say what waits for it. Hard limits
as before: ASCII outside docs/; no real name, address, path, account or SID; no exploit code or attack
steps; no new dependency; no certificate check turned off; no code, state, token or secret in a log, page,
record or finding; every read bounded; every tenant's data its own. tools/, .github/, HANDOFF.md, docs/ (but
your questions file), engine/ are not yours. Stop only processes you started, by their id.
One commit: `landed: P9.1b ...` or `STOP: P9.1b ...`.
