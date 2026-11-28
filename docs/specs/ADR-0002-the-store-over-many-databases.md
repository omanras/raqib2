# ADR-0002 - the store over many databases

Status: ruled by the Table, 2026-11-28, for the task P1.1. It follows D-8 (docs/DECISIONS.md) and changes two
sentences of docs/ARCHITECTURE.md and one ground of docs/THREAT_MODEL.md (T-6): the database's own refusal of
another tenant's row is no longer what tenancy rests on.

## Measured before ruling (rule 7)

In the Table's own environment (Linux, not a machine of the rig's): SQLAlchemy 2.1.9 and psycopg 3.3.9 installed
from the package index; a PostgreSQL 16 server started from the system's own programs and answered on the
loopback address. No server of MySQL, MariaDB, Microsoft SQL Server or Oracle is there, and none was asked.

## Decisions

### 1. One layer, and no SQL outside it.

`raqib2/server/store.py` is the only code that speaks to a database. It is written on SQLAlchemy Core with
column types every database below has (integers, bounded text, long text, a time as text in one written form),
no feature of one product, and no SQL written by hand. The database is named by one URL in the server's
configuration. FOR: D-8. MUST NOT TOUCH: no other module imports the database library; a test holds it.

### 2. "Supported" means tested.

A database is called supported where the store's whole test suite ran green against a real server of it. Today
that can be shown for SQLite (the default for one small server, and what every test run uses) and PostgreSQL 16.
Written for and NOT tested until CI can run their servers: MySQL and MariaDB, Microsoft SQL Server, Oracle. The
documents and the console say the two lists apart, by name.

### 3. Tenancy is the store's, on every database.

Every table carries its tenant. Every method of the store that reads or writes takes the tenant first and has no
form without it; the one exception is the provider's own list of tenants, named as that. A test walks every
public method and shows that a second tenant reads nothing of the first and can change nothing of it. FOR: rule
11 on a database that cannot refuse a row. MUST NOT TOUCH: where a database has row rules they are added later
as a second guard, never instead of this.

### 4. Replacing the database.

`raqib2 db copy --from URL --to URL` copies an installation's store into an empty database of any supported
kind: table by table in a fixed order, in bounded batches; it never writes to the source and refuses a target
that is not empty; at the end it reads both and says, table by table, the rows copied and whether each run's
last chain value and the administrators' record's are the same in both. It ends 0 only where every count and
every chain agree. FOR: an installation is never held to the database it began with.

### 5. The schema has a number.

One table holds the schema's version. The store refuses to work on a schema newer than it knows, and moves an
older one forward step by step, each step portable (decision 1).

### 6. What the store holds in this task.

Tenants; endpoints (the name it gave, the engine's and the policy's version, when the server last heard it by
the server's clock, what it cannot see); events as the engine wrote them - the line whole, its run and number,
the server's time of receipt beside it and never in it (docs/THREAT_MODEL.md, T-21) - taken once (a line already
held is answered as held) and, where a line does not continue its run's chain, kept and marked as a break (T-4);
and the administrators' record, chained as events are, which the store can add to and never change. Accounts,
sessions, certificates, policies and findings' own tables arrive with the tasks that use them.

### 7. Which code may have dependencies.

What runs on an endpoint stays standard library only. `raqib2/server/` may import its dependencies, each named
at one exact version in pyproject.toml's `server` extra, the drivers of each database in an extra of their own.
The store's tests take their databases from the environment (`RAQIB2_TEST_DATABASES`, URLs apart by a space;
SQLite always): a database not named there is not a skipped test, it is not a test - and each merge's changelog
says which databases its tests ran against (ADR-0001 A-4 stands: no test skips).

## Not in this task

The web pages, sign-in, enrolment and ingest over the network, each the next tasks (docs/ROADMAP.md, Phase 1);
row rules on PostgreSQL as a second guard; MySQL, MariaDB, SQL Server and Oracle read on real servers.
