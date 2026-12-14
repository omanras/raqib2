# HANDOFF - P9.1  (single sign-on by OpenID Connect: an organisation's own provider; ADR-0022; 2026-12-14)

Task: build ADR-0022, decisions 1 to 21. Read it whole, with THREAT_MODEL T-6, T-7, T-18; ADR-0003 and
ADR-0008 with their amendments (sessions, roles, guarded acts, signing in by name, the second factor);
ADR-0011 A-4, C-2 and ADR-0019 A-4 (the outbound call, the secret asked again); web.py and output.py there.

Scope:
  raqib2/  tests/  README.md  pyproject.toml (no dependency added)  docs/review/2026-12-14-P9.1-questions.md

What is asked (each by its decision):
  1. The token's reader on `cryptography` alone, RS256 and ES256, every refusal by a test; the published
     examples verify (9, 10). First, alone, before any page.
  2. The outbound road: one bounded call, GET and POST, judged at each call, no redirect; discovery
     confirmed by a person; the keys kept and fetched again within bounds (4, 7, 8).
  3. The setting and its secret, by a guarded act, recorded, the alarm at turning on and at a change of
     issuer; the secret asked again (2, 3). The copy brings it in off (21).
  4. The name first on every installation; the road there and back - the binding cookie, state, nonce,
     PKCE, once; the page that leads on; what a stranger learns and does not (5, 6, 19).
  5. Accounts made first and bound to `iss` and `sub`; roles from a claim by the table; no match, no
     entry (12, 13, 14). Break-glass, never none, each use an alarm; other local passwords refused (11).
  6. Guarded acts by a fresh sign-in at the provider; the console's own second factor still asked; the
     provider's operators never by a customer's provider (15, 16, 17, 18).
  7. The store's thirteenth form by the move command alone (20). README: what is and is not measured.

Exit: gate green both ways as root. GitHub is not running (ADR-0015 D-0): say what waits for it. Hard limits:
ASCII outside docs/; no real name, address, path, account or SID (.example names, the loopback); no exploit
code or attack steps; no cryptography of ours; no certificate check ever turned off; no redirect followed;
no token, code, state or secret in a log, record, page or error; every call and read bounded; every
tenant's data its own (rule 11). tools/, .github/, HANDOFF.md, docs/ (but your questions file), engine/ are
not yours. Stop only processes you started, by their id. One commit: `landed: P9.1 ...` or `STOP: P9.1 ...`.
