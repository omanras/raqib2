# HANDOFF - P12.1  (a time shown in the organisation's own time: ADR-0025; 2026-12-21)

Task: build ADR-0025, decisions 1 to 10: every time a page shows is shown in the organisation's own zone with
its offset; nothing kept, sent, exported or logged changes. Each product item with a test red before it.

Read first: docs/specs/ADR-0025-a-time-shown-in-the-organisations-own-time.md (whole); ADR-0018 decision 11;
raqib2/server/report.py (the zone's reading: zone_problem, local_day); raqib2/server/store.py tenant_time,
provider_time; raqib2/server/web.py where a page is rendered and where a span's time is read; the templates.

Scope: raqib2/  tests/test_*.py  tests/server_fixtures.py  README.md
       docs/review/2026-12-21-P12.1-questions.md

In order:
1. Decision 2: the one function, with its tests (the offset, the kept form beside, the clocks' change).
2. Decisions 3, 4: the zone of a request, the one filter, every template; the test that walks the templates.
3. Decision 5: said once on each page. Decision 6: a typed time with its own offset.
4. Decision 9's tests on SQLite and PostgreSQL, the "same bytes under two zones" tests among them; README.

Rules: no table, no column, no change of any store's form: if one is needed, STOP and say why (decision 1).
No design answered locally: a choice the ADR's letter leaves is built on the careful side, named in the
questions file. No existing test weakened or removed: a test that reads a time off a page is changed only to
read the kept form beside it, and each such change is named in the questions file. No real name, host or
address; no path of this machine in any file. Stop only programs you started, by their id. Not pushed.

Exit: tools/gate.sh green both ways (SQLite; then with RAQIB2_TEST_DATABASES on the rig's PostgreSQL, only if
pg_isready answers), one at a time. ONE commit `landed: P12.1 ...` or `STOP: P12.1 ...`, the tree clean.
