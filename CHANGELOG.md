# Changelog

Every merge into main that changes what Raqib 2 does has a number and an entry here, the newest first. Each entry
says what is new and what was not measured.

## 0.2.0 - 2026-11-28

What is new:
- The store (raqib2/server/store.py, ADR-0002 with its Amendment A): the one place that speaks to a database,
  over SQLAlchemy Core. Every method takes the tenant first; one writer of a tenant at a time; an endpoint's
  lines kept as their bytes and their chains checked with the engine's own code; the administrators' record as a
  chain. Tested on SQLite and on PostgreSQL 16 (a UTF8 database). MySQL, MariaDB, SQL Server and Oracle are
  written for and not tested.
- `raqib2 db copy --from URL --to URL`: an installation moved from one database to another, of the same kind or
  not, with what was compared said at its end.
- The console, a web system (raqib2/server/web.py, ADR-0003 with its Amendments A and B): `raqib2 server init`
  and `raqib2 server run`; a first-run page taken with a one-time code; sign-in by organisation, name and
  password; three roles; the pages Fleet (silence and a break of a chain shown as alarms for the whole
  organisation), one Endpoint, Findings, the administrators' Record and Accounts. On loopback alone without a
  certificate; `--origin` behind the organisation's own proxy. No script, one stylesheet, light and dark.
- D-10 written down: a provider's customers each on storage of their own (not built).

Not measured, and not built:
- Read on Linux only, in the Table's own environment (ADR-0001 Amendment C): 401 tests on SQLite, 433 with
  PostgreSQL. Windows and macOS not read: GitHub starts no job on this repository (the account's billing).
- The console was served on the loopback address and signed in to through a real browser there; never with a
  real certificate, never behind a real proxy, never from another machine.
- Each of the two tasks had one review; the fixes of those reviews (P1.2c) were not reviewed again.
- Nothing sends the console an event yet: enrolment and the ingest are the next task. The second factor is not
  built, and the sign-in page says so. The console's words are English alone.

## 0.1.0 - 2026-11-28

What is new:
- The gate (tools/gate.py, tools/gate.sh): one standard-library program that says whether a commit may land -
  HANDOFF's length, ASCII outside docs, no real address, host or user's name as far as a program can tell, no
  private key, the engine installed at the pinned commit, the tests - and prints what it cannot see.
- The engine pinned: Raqib 0.17.0 at a named commit (raqib2/engine.py, pyproject.toml).
- The workflow for CI on the three systems (ADR-0001, its Amendments A to C).

Not measured:
- The gate on Windows and macOS: GitHub started no job on this private repository (the account's billing). It
  was read on Linux only, in the Table's own environment, which is not a machine of the rig's.
