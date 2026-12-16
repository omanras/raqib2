# HANDOFF - P11.1  (the accounts in full: ADR-0024; 2026-12-16)

Task: build ADR-0024, decisions 1 to 12: a person's own password changed, an account's role changed by an
administrator, an account removed by an administrator. Each act with its tests red before it.

Read first: docs/specs/ADR-0024-the-accounts-in-full.md (whole); ADR-0022 decisions 11 to 16; ADR-0003 B-7;
raqib2/server/web.py `Console.accounts`, `guarded`, CAN; raqib2/server/store.py `account_role_set`,
`sessions_end`, `account_add`, `read_token_end`, `token_withdraw`.

Scope: raqib2/  tests/test_*.py  tests/server_fixtures.py  README.md
       docs/review/2026-12-16-P11.1-questions.md

In order:
1. Decision 3: the role changed (the store's act made whole, then the page's act and its words).
2. Decisions 4 to 7: the account removed, in one write; every table that holds what is the account's alone
   is named in the questions file, with what was done with it.
3. Decision 2: `/password`, and decision 11's links.
4. Decision 12's tests on SQLite and PostgreSQL; README (the three acts; decision 9's four things not built).

Rules: no table, no column, no change of any store's form: if one is needed, STOP and say why (decision 1).
No design answered locally: a choice the ADR's letter leaves is built on the careful side, named in the
questions file. No real name, host or address; no path of this machine in any file. No exploit code.
Stop only programs you started, by their id. Not pushed.

Exit: tools/gate.sh green both ways (SQLite; then with RAQIB2_TEST_DATABASES on the rig's PostgreSQL, only if
pg_isready answers), one at a time. ONE commit `landed: P11.1 ...` or `STOP: P11.1 ...`, the tree clean.
