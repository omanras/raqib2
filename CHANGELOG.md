# Changelog

Every merge into main that changes what Raqib 2 does has a number and an entry here, the newest first. Each entry
says what is new and what was not measured.

## 0.3.0 - 2026-11-28

What is new:
- Enrolment (ADR-0004 with its Amendment A): an administrator makes a token on the console's Enrolment page;
  `raqib2 agent enrol --server URL --token-file FILE` joins a machine to the organisation and keeps its
  credential in a file of its own. A credential is withdrawn on the endpoint's page.
- The ingest: `raqib2 agent run` sends the engine's lines from a cursor that follows the server's count, beats,
  and says what it found wrong with the engine's file - cut short, replaced, gone, or never there. Offline it
  waits and loses nothing: the engine's file is the queue. `raqib2 agent status` says its state. The endpoint's
  side is the standard library alone.
- Silence as a finding: the server's timer writes one line when an endpoint falls silent and one when it is
  heard again, says when the timer itself last passed, and writes its own absence as a finding instead of
  blaming endpoints for it.
- Bounds: a right credential is never turned away for its address; one endpoint cannot spend the server.

Not measured, and not built:
- Read on Linux only, in the Table's own environment: 437 tests on SQLite, 473 with PostgreSQL 16. Windows and
  macOS not read (the account's billing); the protection of the credential's file on Windows not measured.
- Tried by hand on a real loopback port: a token made in a browser, a machine enrolled, the engine's own lines
  sent and shown, a second use of the token refused, a silence written after three beats of a real clock, a file
  never there said and then said as read. Never over a real certificate, never from a second machine, never with
  more than one endpoint, never with several server processes.
- One review; its fixes (P1.3b) were not reviewed again. One fault was found by hand after them and fixed.
- The agent does not start the engine and neither runs as a service yet: the packages are the next task.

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
