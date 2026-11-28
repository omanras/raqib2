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

## Amendment A (the Table, 2026-11-28) - P1.1 reviewed (NEXT, twenty-two findings): the rulings

The packet is docs/review/2026-11-28-P1.1.md. The fixes are one session of the builder's, after the console's
task (P1.2), and before any endpoint sends a line (P1.3): two findings are of what happens when two write at
once, and nothing writes at once until then.

- A-1 (two writers at once; finding 1, Q-7). Every write of one tenant is made in one transaction that first
  takes that tenant's own row for itself (the library's portable row lock; SQLite lets one writer in at a time
  by itself). The number of a line and the head of its run are read inside it, so no line is stored judged
  against a head that is not the run's last. A take ends as taken, as held, or as a conflict to ask again - and
  the word "twice" is said of a held line alone. Tested with writers at once on every database the tests are
  given.
- A-2 (a database the store cannot use; finding 2, Q-1). Whatever fails at the first connection is said by the
  store in words - the kind, and what failed - never as a driver's own error, and every command that opens a
  store ends 2 on it. The store needs a database that keeps Unicode text as given: where a product can say its
  encoding, the store asks at open and refuses any other in plain words. Connection options a product needs for
  that are one small table in the store, by kind. The PostgreSQL run of P1.1 was against a database of the
  encoding SQL_ASCII with the client's set by hand; "supported" is said of PostgreSQL after a run against a UTF8
  database (finding 20).
- A-3 (the line is kept as its bytes; findings 7 and 10, Q-3). A line is kept in a column of bytes, whole, and
  its digest is of those bytes: not ASCII, empty, holding a zero byte or long, it is the same on every product.
  A line that is no event is kept with the reason beside it, in the engine's own word where the engine has one.
  Names that people or endpoints choose are compared exactly on every product: their uniqueness rests on a
  digest of the name, never on a product's own comparing of text; text columns are the Unicode kind; bounds are
  counted in bytes of UTF-8; the schema's own table has a key. The tests carry the samples that differ by
  product - a long line, names and record text not ASCII, an empty line, a zero byte, names that differ only by
  case or a space at the end.
- A-4 (the copy says only what it compared; findings 3 to 6, 13). The source must be still, and the copy says so
  at its start. It marks the target as being copied and takes the mark away only at its end: a store so marked
  is refused by every other opening. At its end it reads the source's tenants again and, tenant by tenant,
  compares every row of the small tables whole, the count of the large ones, each run's head worked out again
  from the bytes the target holds, and runs the record's own check on the target; "agree" means those and is
  said as those. A kind outside the tested list is copied into only when asked for by a word of its own, and is
  then said as written for and not tested. Any failure, wherever it falls, ends 2 with what the target then
  holds.
- A-5 (what belongs to whom; findings 11, 12, 16, 22, Q-6). `drop` leaves the product: the tests keep their own.
  The methods the copy alone uses are named as the copy's, and a store opened to be read refuses every writing
  method (a test walks them all, the module's functions too). A test holds that every table but the schema's
  carries its tenant first in its key, and that nothing outside raqib2/server/ imports it but the command's own
  entry.
- A-6 (the tests' database; finding 9). A database given to the tests must hold no table; one that does is
  refused in words, and nothing in it is touched.
- A-7 (taken as built, and recorded). Q-2: a line is held for its own endpoint; a run that arrives under a
  second endpoint of the tenant is a sign for the ingest task (T-5), not the store's to refuse. Q-4 and Q-5 as
  built. Recorded: reads without a bound (finding 15, to be bounded with the pages that use them); dependencies
  of dependencies not pinned (finding 17) until the server is packed; a URL with a password on a command line
  (finding 19) - the commands take a URL from a named variable of the environment as well; what the record's
  check proves and does not (finding 5 of the review's fifth point) said in its own words. T-6 of the threat
  model is rewritten to rest on the store (finding 21).

## Amendment B (the Table, 2026-11-28) - what the fixes' builder could not hold as written, taken

- A-1's lock is a write of the tenant's own row that changes nothing, not a locking read: on SQLite a locking
  read locks nothing, and one way on every product is better than two.
- Two tables carry no tenant: the schema's, and the installation's table of sign-in attempts (ADR-0003 B-1),
  which holds digests alone. The installation's list of methods holds seven, with the two that count an attempt.
- A-4's mark is taken away only at an end that agrees: a copy that differed or failed leaves its target marked,
  and every opening refuses it.
