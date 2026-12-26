# ADR-0023 - each customer's store its own

The Table, 2026-12-14, from a read-only designer's draft. Decisions D-2, D-8, D-10, D-11, D-17, D-19, D-20,
D-22;
CLAUDE.md rules 4, 7, 8, 10, 11; docs/ROADMAP.md Phase 4 ("each customer's data on storage of its own");
docs/THREAT_MODEL.md T-6, T-9, T-13, T-21; ADR-0002 (decisions 3, 4, A-1, A-4, B), ADR-0008 (decisions 3 to 5,
C-2), ADR-0013, ADR-0017 (A-1), ADR-0018 (decision 6), ADR-0020 (decision 2), ADR-0022 (decisions 3, 6, 7).

## Status

Accepted by the Table under D-17; every decision is the commander's to overrule. Built in two tasks: P10.1
(decisions 1 to 5 and 9, with the keys) and P10.2 (decisions 6 to 8, the installer, the measures). D-10 names
two placements. The shared server with a store for each customer is built whole. A server of the customer's own
is given for its data alone - a customer's database may lie on another database server - and a console of the
customer's own, reached from the provider's, is NOT built: it waits (decision 1). No partition was mounted here:
that a customer's folder is a partition of its own is the field's word on a real machine.

## Context

D-10: a provider serves its customers with each customer's data on storage of its own, so that a backup, a
restore, a deletion, and above all a forensic image of a disk taken bit by bit, takes that customer's data and
no other's. The commander: "not a priority now, but it must be tight"; two placements, chosen customer by
customer - (a) a server of the customer's own, reached from the provider's console; (b) one shared server, a
database of its own on a partition of its own for each customer. Until now every organisation of an
installation lies in one database, told apart by the store alone (ARCHITECTURE, "Tenancy and roles").

## Measured before ruling (read in the code; nothing run)

- Tenant first, everywhere but a named list. Every table but eight carries its tenant first in its key
  (store.py:1254-1265, UNTENANTED); every method takes the tenant first but those of INSTALLATION
  (store.py:201-223). A router that sends a call to a customer's store by its first argument is mechanical.
- Sequences and chains are a tenant's own. A line's number, a finding's, a case's and a collection's are each
  the tenant's max plus one (store.py:5031, 6144, 6540); the record's chain is per tenant and carries the
  tenant's id in each chained line (store.py:5385-5394). No shared sequence, no shared chain: a store moved
  keeps its numbers and its chains, if it keeps its id.
- Every secret names its tenant. An endpoint's credential is `TENANT.ID.SECRET` (api.py:300-309, 421), an
  enrolment token and a fetch key `TENANT.SECRET` (api.py:405, 619, 644), a reading token
  `raqib2-read.TENANT.ID.SECRET` (ADR-0020 decision 4), a session's cookie `TENANT.SECRET` or
  `provider.SECRET` (web.py:732-741). Each is found from the id first, then by its digest inside the tenant.
  No shared table of secrets is needed for the ingest, the API or a session.
- One lookup by secret across tenants. A customer's first administrator's one-time code is found by its digest
  alone, across every tenant (store.py:3366-3379 first_run_open, 3382-3395 first_run_take): the one place
  that does not begin from a tenant.
- One table is both directory and customer. TENANTS holds the name and the suffix the sign-in and the master
  page need, and the customer's own timer state (`passed`, `hold`) and second-factor rule (store.py:518-531);
  the tenant's lock is a write of that very row (store.py:2704-2709).
- Writes that span the installation and a customer in one transaction: an operator's entry and leaving
  (store.py:3029-3083, ADR-0008 C-2), a customer's making with its code (store.py:2778-2788), the first run's
  taking (store.py:3382-3400), a code made or withdrawn with its record line (store.py:2799-2827).
- The installation's sign-in counts hold digests of the organisation and the name typed
  (store.py:3407-3414), unsalted SHA-256, swept after SOURCE_WAIT_MOST, 900 seconds (web.py:160).
- One key seals for every customer: the factor key file (web.py:477-503, 599) seals accounts' second-factor
  keys, outputs' tokens and single sign-on's client secrets, each bound to an owner of [tenant, ...]
  (web.py:820-855, 1180-1183), and the binding cookie (web.py:1185-1191). Page and confirmation keys live in
  the process alone (web.py:589-590). The installation's settings and pairs lie in the state folder, never in
  a database (installation.py, decision 4).
- Nothing of a customer is written to a file by the code: a case's archive and a report are made in memory and
  given once (case.py:1-2, report.py:1-2); a posted form spools no file (web.py:675, max_files=0); no request
  line is logged (web.py:4650), and no log line names a tenant (api.py:891-963).
- But the database writes beside the code: no pragma is set on SQLite (store.py:1542-1566), so its journal
  lies beside its file, and its temporary files go to the system's temporary folder - under the unit's
  PrivateTmp, one for every customer (install-server.sh:758-765). The engine is made with the library's
  default pool, unbounded per installation (store.py:1546).
- The walks over customers are serial in one thread: the timer (api.py:904-956), the master page, 50
  customers a page and five reads each (web.py:2914-2926), the provider's report, 200 customers
  (report.py:594-620). A slow customer delays every one after it.
- `db copy` already walks tenant by tenant (copy.py:109-121) and compares tenant by tenant (copy.py:201-275);
  it copies the installation's own tables too (store.py:227, OWN), ends every reading token and every waiting
  collection, and carries no session, enrolment token or first-run code (store.py:162-200).
- `upgrade-store` moves one URL (store.py:1416-1442); the installer's store is one SQLite file under the
  state, `/var/lib/raqib2/raqib2.db`, the only place the unit may write (install-server.sh:468, 763).

## The published standards named, and not read

D-10 asks that the published standards for shared services and for digital evidence be read at this task. They
are not read yet, and until they are README claims conformance to none and quotes none. Named, from knowledge
alone, as what the design aims at: ISO/IEC 27017 and 27018 (cloud services: customers kept apart), ISO/IEC 27037
(digital evidence: its identification, collection, acquisition and preservation), ISO/IEC 27040 (storage
security), NIST SP 800-86 (forensics in incident response), NIST SP 800-88 (media sanitisation: what "destroyed"
can mean). The two of NIST are published freely: the Table reads them before P10.2 is opened, for decisions 7
and 8 rest on them. The four of ISO are sold, not published: they stay named and not read until the commander
gives them.

## Decisions (each under D-17, the commander's to overrule)

### 1. The model: a store per customer, found by a directory; one console.

(a) is built: one console, one small directory store of the installation's, and one store per customer, each
named by its own URL in the directory. On SQLite a customer's store is one file in a folder of its own,
`stores/<tenant id>/` under the state, which a machine's administrator may make the mount point of a partition
of its own. On PostgreSQL it is a database of its own; for the claim of decision 3 to hold whole, a server
(a cluster) of its own, whose data folder - its WAL with it - lies on the customer's partition (decision 3).
Because a store is a URL, a customer's database may already be on another machine: separate database servers
are given by (a). FOR: the code is tenant first already; the walk is mechanical; one console keeps one sign-in,
one master page, one timer, and every rule of ADR-0008 as it is.

(b), a console per customer on a server of its own reached by the provider's console, is NOT built. The road
that exists - the reading API (ADR-0020) - is bound to one tenant's token, of the reader's role, and gives no
token to the provider (its decision 2). It could feed the master page's counts and the provider's report (its
kinds "endpoints", "findings", "reports"), but not entering a customer: that needs the provider's console to
hold a lasting credential on each customer's console, a trust between consoles (a pinned certificate each way),
and entry lines written by the customer's console, not the provider's. Each is a design of its own and a
threat entry of its own (a taken provider's console holds a door into every customer). Later, if ruled.

(c), both, is (a) now and (b) later: the directory names, for each customer, either a store or, later, a
console; the master page reads both through one interface whose second side does not exist yet.

What the first task delivers and measures: the shared server with a folder per customer on SQLite, and a
database per customer, and a cluster per customer, on PostgreSQL in the rig. What waits: a partition really
mounted (a field claim), a tablespace, a customer's console on its own server.

### 2. What the installation's directory holds, and why each is not a customer's data.

The directory is a store of its own (its own URL, its own schema form). It holds, and nothing else:
- The customers: id, name, suffix, where its store is (a URL; on SQLite a path under the state), its form as
  last read, a state (serving, not reachable, being made, being moved, detached). The name and the suffix are
  how the installation knows the customer and how a person reaches it (D-11): the provider's own fact about its
  customer, not the customer's data. Said, not hidden.
- The provider's operators, their sessions, their codes, the installation's own record, the provider's time
  (ADR-0008, ADR-0018): of no customer.
- A customer's first administrator's code, by its digest (moved out of FIRST_RUN): it is the provider's act of
  onboarding, and the one lookup by secret (store.py:3366-3395) needs it there. Its code is changed to carry
  the tenant's id (`TENANT.CODE`), as every other secret does, so that even this lookup begins from a tenant.
- The sign-in counts: the source's digest and the digest of [organisation, name] typed (ADR-0003 B-1). The
  second is derived from a person's name: it is made with a key of the installation's key folder
  (HMAC-SHA-256), so that the directory's bytes alone tell no name; kept 900 seconds at most (ruled, D).
- Owed lines: a line for a customer's record that a cross-store act could not write yet (decision 5) - the
  tenant's id and the line's words - kept until written, and said on the master page while it waits.
The sign-in by name (D-11) reads the directory for the suffix alone, then the customer's store for the account:
no person's name is in the directory. Endpoints' enrolment and ingest find the customer by the id their secret
begins with, then the secret's digest in that customer's store: no secret's digest is in the directory. Reading
tokens, single sign-on's setting, role table, pending starts and fresh marks, accounts and their ways, outputs,
the private-address allowances (set by the provider, about that customer's outbound road): the customer's own
store. Single sign-on's binding cookie stays sealed by the installation's key: it is in a browser, not a store.

The seals' keys (ruled, A): a key per customer, in the installation's key folder (beside the
factor key, 0600, never on the customer's partition), sealing that customer's second-factor keys, output token
and client secret. Then an image of one customer's partition holds those fields sealed and unreadable; a key
taken opens one customer, not all; and destroying a customer destroys its key, so that its sealed fields are
unreadable in every backup that outlives it. The cost: one more file per customer to back up, and a key lost is
that customer's factors, output and single sign-on set again. The binding cookie and the operators' keys stay
under the installation's key.

### 3. "A backup or a forensic image of one customer holds no other's", as claims a test can hold.

On SQLite, every byte the server writes for a customer lies under that customer's folder: the database, its
journal (or its WAL and shared-memory files, should the mode change), and nothing else - for archives, reports
and forms are never written (measured in the code above). The store sets on every connection to a customer's
store `PRAGMA temp_store = MEMORY`, so that no sort, index or VACUUM writes a temporary file elsewhere; the cost
is memory for the reports' large sorts (to be measured). The test: two customers A and B, each
filled through the console's own calls with marker strings of its own in every text a customer can put - an
endpoint's name and identity, a line, a rule added, a case's name and note, an account's name, a group, an
output's address, a record's reason - then a report, an export, a timeline and a search run for each; then
every file under the state folder and under a temporary folder given to the process (TMPDIR set to an empty
folder of the test's) is read: A's markers appear in no file outside A's folder, B's in none inside it, and the
temporary folder is empty. The directory may hold each customer's name and suffix: these are not markers.
On PostgreSQL, a database per customer on one cluster holds a customer's tables in its own folder (or its own
tablespace), but the cluster's WAL, its commit status, its catalogue of databases and its log are shared: an
image of a tablespace's partition holds one customer's relation files, and the WAL's partition holds every
customer's recent changes. That is the database's documented design; not measured here. So: a cluster per
customer is the form that holds the claim whole on PostgreSQL; a database per customer is said as holding it
for the data files and NOT for the WAL. The test on PostgreSQL: A's and B's markers searched per database
(every table of B's database read for A's markers), and, where the rig runs two clusters, every file of B's data
folder for A's markers.
Not covered, said: the server's process memory and its swap (a customer's rows pass through one process);
the system's journal, which holds the console's log lines - they name no customer (rule 11) - and the unit's
own; free space and deleted blocks on a partition, which are the partition's own and the administrator's
matter (NIST SP 800-88); a backup the administrator makes of the whole state folder.

### 4. The move: every organisation out of the one store, once, by a command at the machine.

`raqib2 server split-store --cannot-be-undone`, with the console stopped. It reuses `copy`'s walk and compare,
for one tenant at a time: for each organisation, a new store is made empty and marked as being copied
(ADR-0002 A-4), its rows are put by copy_put, and it is compared as `copy` compares (small tables whole, large
ones by count, each run's head worked again, the record's check); the directory is made last, from the old
store's own tables, and the mark taken off each store only when all agree. Unlike `db copy`, a move stays in
the same installation under the same keys: reading tokens, enrolment tokens and waiting collections are carried
live, not ended (ruled, C); sessions are not carried, and every person signs in again (said).
After: the old store is not written or changed. It is renamed `raqib2.db.before-split` (on PostgreSQL left as
it is and named in the words) and kept as the move's own backup until the administrator ends it with
`raqib2 server split-store --end-before --cannot-be-undone`, which deletes it and says, in words, that the bytes
of a deleted file stay on the device and in every backup made before, holding every organisation, until the
device is sanitised. No row is deleted from the old store to "move" a customer: deleted rows are not erased
bytes (SQLite keeps free pages; PostgreSQL keeps dead tuples until VACUUM, and the device keeps blocks after).
A partial move: any failure leaves the old store untouched and the new stores marked, so that no opening takes
them; the command run again removes the marked stores it made (its own, by their mark) and begins again. The
console refuses to start while a split is marked unfinished.
Forms over many stores: `upgrade-store` moves the directory, then each customer's store, each a move of its own
(ADR-0017 A-1), in the directory's order; it says each by suffix. A store that fails or cannot be reached is
said, the others are moved, and it ends 1. `server run` starts where the directory is of this form; a customer
whose store is older, missing or unreadable is "not served" (decision 6) - a finding of the installation with an
alarm, a line of the installation's record, its state on the master page - and no other customer waits for it.
Its endpoints are answered "busy" with a time to come back, so that each keeps its queue (rule 4), and when it
is served again the span it was not is written in its own findings as the server's absence for it, not as its
endpoints' silence.
Later, one organisation moved alone (to another partition, another database server, out of a placement):
the same walk for one tenant, its directory row changed last. Not in this task (decision 7, removing, is).

### 5. Locks, connections, bounds, and no transaction across stores.

A customer's store holds one tenant row; the tenant's lock stays the write of that row (store.py:2704), now in
that store alone. The directory's lock is its schema row. A store opened for a customer refuses every call
whose tenant is not its one tenant (a second guard against a wrong route: T-6).
Engines are opened on first use, kept in a bounded table (at most 64 open, the least used closed first, and
any idle ten minutes closed), each with a pool of two connections and two more at most; on PostgreSQL an
installation-wide count bounds all connections (at most 60, below the server's own limit); past it a request
waits at most a second, then is answered busy. Numbers to be measured ("Measured and not measured"). A provider
of 200
customers on SQLite: 200 folders, 200 files and journals, at most some 256 open files for the stores; on one
PostgreSQL cluster 200 databases, at most 60 connections; with a cluster per customer, 200 servers - said as
the administrator's cost.
No transaction ever spans two stores, and none is held open in one while another is opened. The acts that
wrote two at once, each in an order safe to fail between:
- Entering a customer: the entry's line in the customer's record first, then the binding in the directory. A
  failure between leaves a line with no entry: said too much, never too little. If the customer's store cannot
  be written, the entry is refused.
- Leaving (by the operator, a lapse, a removal, an ended session): the binding taken away in the directory
  first, with an owed line in the same write; then the line in the customer's record, and the owed line removed.
  A failure between leaves an owed line, written by the timer's next pass; never a binding without its line.
- Adding a customer: its store made and marked "being made", its tenant row in it; then the directory's row;
  then the mark taken off. A failure leaves a marked store no directory names: `raqib2 server stores --check`
  says it, and a run again removes it.
- A first administrator by code: the code voided in the directory first, then the account and its line in the
  customer's store. A failure between leaves no account and a void code: the operator makes another (allowed
  where the customer holds no account, store.py:2810).
- A code made: the line in the customer's record first, then the code. Withdrawn: the code voided first, with an
  owed line; then the line.
- The provider's reading (ADR-0018 A-6, ADR-0019 B-2): already separate writes, one per customer
  (web.py:2308-2320); unchanged.

### 6. The provider's pages when each customer is a store.

The master page, the provider's report and the timer read customer by customer as today, but each customer's
reads run with a deadline of their own (two seconds a customer on a page, ten in the report, the timer's pass
bounded likewise) and at most four customers at once. A customer whose store does not answer in time, is not
served, or is of an older form is a row that says so in words - "not reached in 2 s", "not served: its store is
missing" - never left out, never a nought, never waited for. The timer passes each customer apart: a customer
slow or failing is a finding of the installation's, and the next customer's silences are judged on time. Every
read stays bounded per customer as now (PROVIDER_PAGE 50, CUSTOMERS_MOST 200). Entering a customer whose store
is not served is refused in words. The report drops "until each customer's storage is its own, the customers'
counts are read from the one store" (words PROVIDER_ONE_STORE) for the words of where each was read from.

### 7. Removing a customer: three acts, each a command at the machine.

None is a page's act: each cannot be undone, or hands data to someone (D-17). Each writes a line in the
installation's record (who at the machine, which suffix, which act), and the customer's own record gets its
line before its store leaves.
- Detach: `raqib2 server store-detach --organisation SUFFIX`: its sign-in, ingest and API refused, its row
  kept as detached; its store left as it is, where it is. The way back: `store-attach`.
- Hand over: decision 8, then detach.
- Destroy: `raqib2 server store-destroy --organisation SUFFIX --cannot-be-undone`, only of a detached customer:
  its store deleted (its folder on SQLite; its database dropped on PostgreSQL, or words to drop its cluster),
  its key destroyed, its directory row kept as destroyed, with the date and no other data. It
  says that the device's blocks and every backup made before still hold it, until sanitised (NIST SP 800-88).
The master page may mark a customer "to be removed" and show it; nothing more there.

### 8. A customer's own export: the whole store handed over.

`raqib2 server store-export --organisation SUFFIX --to sqlite:///FILE`: the customer's store copied, by the
walk of decision 4, into a new SQLite file (whatever its own kind), compared as a copy is, with a manifest of
the file's SHA-256 said on the terminal, to be sent by another road. Any SQLite reader opens it; every chain
in it can be checked again from its own bytes. What is sealed in it - second-factor keys, the output's token,
the client secret - stays sealed and is void outside the installation: these are the customer's secrets, not its
evidence, and are not handed over; the customer's key is not handed over either. The forensic image of a
partition is the administrator's act at the machine;
the product's part is only that the partition holds no other customer (decision 3).

### 9. One form for every installation.

From this task on, every installation is a directory and one store per organisation; there is no form in which
organisations share a store. A single organisation sees nothing new on any page (D-2): its directory names one
customer; its installer makes `stores/<id>/` under the state; `upgrade-store` (or `split-store` for one held
before) moves it once. FOR: one code path, one test suite, and no installation that a provider could grow into
with its customers mixed. The cost: every installation held today is moved, with the console stopped, by a
command that cannot be undone (its old file kept until ended); an organisation on PostgreSQL makes two databases
where it made one, beforehand, at the machine (ruled, B); the tests' fixtures change.

### 10. The threat model.

- T-6 rewritten: a customer's rows lie in its own store, reached through the directory by its id; a store
  refuses a call of any other tenant; one customer's backup, restore or image holds no other's on SQLite, and on
  PostgreSQL with a cluster per customer. Left: the directory names every customer; the machine and its process
  are shared.
- T-9 restated: a machine's administrator, or whoever holds the machine, reads every customer's store and the
  installation's keys. Nothing in this design changes that; it is said. Encrypting a partition (by the system)
  protects an image taken of a device switched off, not a running machine; the administrator's matter.
- A taken operator: as today - may enter any customer, each entry in that customer's record; may read the
  directory; reaches no store file. Unchanged.
- T-13 amended: one customer's partition filled to its end fails that customer's writes alone; its endpoints
  are answered busy and keep their queues; the finding is the installation's; no other customer is harmed. A
  test claim on SQLite by the database's own page limit (`PRAGMA max_page_count`) set low on A's store: A's
  ingest is answered busy, B's lines taken, the timer passes B. On PostgreSQL a full tablespace: not measured.
- T-21 amended: a backup can now be one customer's; the directory's backup holds operators, codes' digests and
  owed lines; a key per customer is backed up with the installation's keys, never with that customer's store.

## Not in this task

(b), a console per customer reached by the provider's console, and any token of the provider's; one
organisation moved alone between placements after the split; a tablespace per customer on PostgreSQL made by the
console; MySQL, MariaDB, SQL Server and Oracle (written for, as before); encrypting a store by a key of its own
(it needs a dependency); a page that removes, hands over or destroys; reports sent on a schedule.

## Measured and not measured

To be measured here, on SQLite and on PostgreSQL 16 (a database per customer; two clusters where the rig can
start them): the marker test of decision 3; the full partition by page limit; every cross-store act failed at
each step between; a store missing, older or slow while others are served. NOT measured, said in README: a real
partition mounted under the state folder (the field's word, on a real machine); a tablespace; PostgreSQL's WAL
and log on a partition; swap; the standards' clauses until the task reads them.

## For the builder

Files likely touched: raqib2/server/store.py (the directory's schema, the router, a store's one-tenant guard,
pragmas, the engines' table and bounds), raqib2/server/copy.py (one tenant's walk; the split and the export),
raqib2/server/web.py and api.py and reading.py (the store by tenant; the deadlines of decision 6),
raqib2/server/report.py, raqib2/cli.py (split-store, stores --check, store-export, store-detach, store-attach,
store-destroy; upgrade-store over many), packaging/linux/install-server.sh (the folder of stores), words.py,
templates, README.md, tests.
The order of work, in two tasks.
P10.1:
1. The directory's schema and the router; the store's one-tenant guard; a key per customer; the keyed digest of
   the sign-in counts. Red first: a call with tenant B on A's store is refused; every public method walked.
2. The pragma and the marker test. Red first: on the old code, B's markers are found in the file A's lies in.
3. The cross-store acts in their order, with owed lines. Red first: each act failed between its writes leaves
   what decision 5 says, and never a binding without its line.
4. split-store and its compare; upgrade-store over many; a store missing or older. Red first: a split of three
   organisations whose third store fails leaves the old store untouched and the console refusing to start.
P10.2:
5. The provider's pages and the timer with deadlines per customer. Red first: a store that sleeps five seconds
   delays the master page by no more than its deadline, and B's silences are judged on time.
6. Removing and the export. Red first: a destroyed customer's sign-in, ingest and API get the one refusal.
7. The installer, README and the measures: the ingest's cost with 1, 50 and 200 customer stores (the engines'
   table warm and cold); the master page with 50 stores, and with one of them sleeping; the split of an
   organisation with 100,000 alarm lines (time, and peak memory with temp_store in memory); the reports at
   100,000 lines with temp_store in memory.
In P10.1 the provider's pages and the timer read each customer's store one after another, as now; a store not
served is a row that says so (decision 4), without a deadline yet.

## Ruled on the draft's open choices (each under D-17, the commander's to overrule)

- A, the seals' keys: a key for each customer, in the installation's key folder, never on the customer's
  partition - the more careful side. A key lost is that customer's second factors, output and single sign-on set
  again.
- B, who makes a PostgreSQL customer's database: made beforehand at the machine and named by a command; the
  console's role holds no right to make or drop a database - the more careful side. It is against the letter of
  D-20 for one act: adding a customer on PostgreSQL needs the machine. On SQLite a customer is still added on
  the page. Named as the commander's first to overrule.
- C, what the split carries: reading tokens, enrolment tokens and waiting collections are carried as they are.
  The draft marks ending them as the more careful side; the Table finds no harm it prevents: the same
  installation, the same keys, and each digest goes to its own customer's store and nowhere else. Ending them
  would break every integration in silence. Sessions are not carried.
- D, the sign-in counts: they stay in the directory, and the digest of the organisation and the name typed is
  made with a key of the installation's, so the directory's bytes alone tell no name. Counting them in the
  customer's own store waits for the measure of its cost (ADR-0008 decision 2: one cost).
- E, a customer's store older or missing at a start: that customer is not served, the others are, with an alarm
  - the more careful side for the others.
- F, one form: every installation is a directory and a store for each organisation, a single organisation among
  them - the more careful side. Every installation held today is moved once, with the console stopped.
- G, the old store after the split: kept, renamed, until ended by its own command - the more careful side. Until
  then its bytes hold every organisation; the command and README say so.
- H, PostgreSQL: only a server (a cluster) for each customer is said to hold decision 3 whole; a database for
  each customer is allowed and said as not holding it for the WAL - the more careful side in what is claimed.
- The numbers of decision 5 (64 stores open, ten minutes idle, two connections and two more, 60 in all, a
  second's wait) and of decision 6 (two seconds, ten, four at once) are chosen, not measured, until P10.2's
  measures.

## Amendment A (the Table, 2026-12-14) - P10.1 reviewed: REDO, five findings that must be fixed; ruled

The packet is docs/review/2026-12-14-P10.1.md; the builder's questions are
docs/review/2026-12-14-P10.1-questions.md. P10.1 landed as 3054e4d: the gate green both ways by the builder's
word (1676 on SQLite, 1996 on PostgreSQL); GitHub is not running (ADR-0015 D-0). The reviewer ran nothing: each
finding is read from the code. Ruled under D-17; each is the commander's to overrule - among them, as chosen and
not measured: the numbers of A-2 and A-4; no password in a customer's database address; a sign-in at a customer
not served answered as any refusal; the factor key's road removed at the split. P10.1b fixes what follows; its
fixes are read with the next task's review. Part two is of P9.1b (ADR-0022 Amendment A), whose fixes this review
read; the condition of ADR-0022 B-2 on question 2 is found held.

- A-1 (F-1, must; questions 4 and 5). A first administrator's code is still voided before the account is made:
  made the other way, a death between the writes leaves an open code beside an administrator. What changes: the
  customer's store is opened and found served before the code is voided, and a store not served or busy leaves
  the code as it was; a new code may be made wherever the customer holds no account - judged by the accounts in
  its store, not by the code's mark; and where the installation holds no provider's operator, the machine's
  command that prints the provider's first code makes another. The test makes the new code and enters with it.
  The split says in its words that it prints the installation's new code.
- A-2 (F-2, F-15, must; question 9). The bound is of connections open, not of calls. On a database server a
  customer's engine keeps no idle connection; every connection opened to a customer's database - the one that
  reads its form among them - is counted from its opening to its closing against the one bound of 60; the
  directory's own pool is 5 and is said beside it, and README says the server must allow more than their sum. A
  failure to connect is answered busy and is never "not served" by itself: the timer tries such a store at each
  pass, and one that could not be reached at two passes in a row is not served, by the kind `unreachable`, with
  A-3's finding. A connection is asked for with a deadline (two seconds), at the console's start too, so that no
  customer waits behind another's store. A test on PostgreSQL counts the connections the server itself holds
  while many customers are called, and holds the bound. The cost of a connection for each call is not measured
  (P10.2).
- A-3 (F-3, must; questions 7 and 8). Every change into "not served" - at the start or while the console runs -
  writes a line in the installation's record and a log line, and opens a finding of the installation, with an
  alarm. The findings of the installation are a table of the directory (kind, customer, reason by its kind,
  first seen, last seen, ended): one open row for a customer and a kind, shown at the head of the provider's
  master page and counted with its alarms. The customer's row in the directory holds the state and its reason,
  so a start and `stores --check` read it. "Served again" ends the finding, writes its line, and writes the span
  in the customer's own store as the server's absence, not as its endpoints' silence. Tests: a store removed,
  and one made older, after the start.
- A-4 (F-4, must; question 10). Busy is answered busy: 429 `busy` with its wait by the API, 503 by a page,
  `busy` by the reading API, and no fault line. A customer's pool admits what the API admits of one customer at
  once and two more (ten), so that a customer's own lines do not reach busy in ordinary use; the server reads
  its own limit of open files at its start and lowers the number of stores open so that ten for each fit in half
  of it, saying so in a log line; the unit sets the limit to 4096. A test over HTTP with the pool held.
- A-5 (F-5). The sign-in's "continue" is counted by its source, as the start is.
- A-6 (F-6; question 10). A stranger is told nothing by a customer's store. The same reads of the directory, in
  the same order, for a tenant it names and one it does not, and the tests see the reads at the engine, not at
  the methods; the store of no tenant never answers busy. At "continue" and at sign-in a customer not served is
  answered as any refused sign-in is, at the same cost, and the one refusal's words say for every refusal alike
  that the organisation may be one that cannot be served now. The API still answers 429 `busy` to a customer not
  served before its credential is read, since the credential lies in that store and an agent refused as unknown
  would lose its lines: one who holds a customer's identifier (32 random hexadecimal digits, not its suffix)
  learns that it is down. Said in README. The times are not measured.
- A-7 (F-7). Adding a customer: the directory's row as `being made`; the store made, marked; the mark taken off;
  the row as `serving`. A row `being made` at a start is finished where its store is whole and is otherwise a
  finding of the installation; `customer-add` run again for it finishes it or removes what this act marked and
  starts over; `stores --check` says which. The test fails the act between each two steps.
- A-8 (F-8). A session is bound to a customer only while it is bound to none; otherwise the entry is refused,
  and no line says an entry that was not made.
- A-9 (F-9; question 6). The directory keeps the identifier of each customer's key (the first bytes of its
  digest) from its making. A key's file missing, unreadable or of another identifier is never made anew: the
  customer's sealed fields read as not set, their pages say the key is missing, nothing is a fault page, and a
  finding of the installation is opened with an alarm - for each customer, not the first found. `--keys`: the
  folder's mode (0700) and owner are checked at the start, and a folder inside the state or a stores' folder is
  refused. `packaging/linux/uninstall.sh` names the key folder among what it leaves, and removes it with the
  state under `--purge`.
- A-10 (F-10; question 6). The split seals each customer's sealed fields again under that customer's key, and
  compares them opened. After it no customer's field is opened by the installation's factor key: the road that
  still read them so is removed. No installation was split by 3054e4d's code outside this tree, so none is moved
  from it.
- A-11 (F-11). The split opens the old store for reading only; refuses at its start where a journal's file lies
  beside it; and holds one read of it open from its start to its end, so that a writer waits or is refused. On a
  database server the old store's session is read-only, and the split refuses where another session is connected
  to that database at its start, and reads again before it agrees.
- A-12 (F-12; question 11). `--cannot-be-undone` is asked before anything is done, a finish among them. A fault
  in the finish is caught and said in words with the command's own ending. `--check` and the installer know
  "split agreed" and finish it; the installer does not put the old code back over it.
- A-13 (F-13). `upgrade-store` ends 0 where every store is of this form and read; 1 where nothing can be used;
  and by an ending of its own, free today and named in README, where stores were moved and one or more could not
  be read or moved - also where nothing was older and one could not be read. The installer goes on at that
  ending: the console starts, and those customers are not served, with A-3's finding. Decision 4's "ends 1" is
  amended by this.
- A-14 (F-14). The marker test is rebuilt: a marker of its own for each text, each found in A's store and in no
  other place; the endpoint's identity and an added rule among them; filled over the console's own routes where
  a route exists; the pragma read on every engine the code makes - the split's, the copy's and the move's too -
  by one hook at the making. SQLite's own temporary files cannot be seen once made, so the pragma's read is the
  proof of them, and README says so.
- A-15 (F-15, F-16). A test for each claim the packet names as without one. The owed lines: written twice is
  safe and stays; a pass takes a bounded number for each customer, so that one customer's lines cannot hold
  every other's back.
- A-16 (F-17). README says what the directory holds as it is: the owed lines and the digests of the first
  administrators' codes among it. The provider's report no longer says one store holds every customer: its words
  say that each customer's store is its own and is read one after another.
- A-17 (F-18; questions 2, 3 and 15). A customer's database address holds no password: one that does is refused,
  by `server init`, `customer-add`, `db copy` and the split, with words that name the database's own password
  file or an entry without a password. The stores' file: its owner is checked (the one who runs the command, or
  root). `customer-add` prints its code and writes its owed line where the record's line fails. The installer
  takes `--stores-file` (root's, 0600) and hands it to `server init` on its standard input, written nowhere.
- A-18 (F-19). A command that makes a store on SQLite refuses where it is not run as the owner of the
  directory's file, and its words name that user. Every folder made for a store is 0700, each by its own making.
- A-19 (F-20; the questions). The questions file says what waits for GitHub. Questions 1, 12 and 14 confirmed.
  Question 13 stays a debt said in README, for P10.2: the policy's document in a temporary folder that is one
  for every customer. The others are ruled above.
- A-20 (part two: G-1, must). ADR-0022 A-19 is not met over the API: a collected line holding a line feed gets
  the one answer and its finding, with an alarm, and a test over HTTP that holds the answer's number.
- A-21 (part two: G-2 to G-6). Turning single sign-on off on the page raises a finding with an alarm, as every
  change of who gets in does. The collection's guard keeps any fault of its own work from the lines' answer, not
  four kinds. The weak tests the packet names are rebuilt, each holding its claim. The unused default name claim
  is removed. Any fault at the sign-in's return gets the one answer, logged by its kind alone.
- A-22 (seen, not read). The engine's `test_e7` (protected helper) was red once in the builder's run on
  PostgreSQL and green in every other; the engine was not touched. It is not explained. If it is seen again it
  is read before anything else lands (D-9).

## Amendment B (the Table, 2026-12-15) - P10.1b landed; its rest carried; the standards read; P10 in three

- B-0. P10.1b landed as a7cd319: the five musts of Amendment A (A-1 to A-4, A-20) built, and A-7, A-8, A-12,
  A-13, A-16, A-18, A-19 whole. The gate green both ways by the builder's word (1683 on SQLite, 2009 on
  PostgreSQL) and by the Table's own run of the tree this amendment is committed on. GitHub is not running
  (ADR-0015 D-0). The engine's `test_e7` (A-22) was not seen red again.
- B-1 (what the next reviewer reads of P10.1b, as its second part). A code voided only after its store is found
  served and its accounts read, and the command that makes another first administrator's code; no idle
  connection for a customer on a database server, every connection counted against the one bound, the two-second
  deadline, busy before "not served: unreachable"; the installation's findings in the directory, a customer's
  state and reason kept there, "served again" and the absence written in the customer's own store; busy answered
  as busy on every road, ten at once, the open files' limit read; a line feed in a collected line judged by the
  store; a customer added in four steps and the act failed between each two; a session bound only while bound to
  none; the split's read-only opening, its flag asked first, its finish; the ending 6 of `upgrade-store`; a
  password in a customer's database address refused, in its query too; the owner of the directory's file; the
  collection guard catching any fault and still passing on the three it must.
- B-2 (the builder's questions). Q-1: accepted. The request that finds a store not served is answered so at
  once; the record's line, the log's line and the finding follow within one pass of the timer (30 seconds), and
  a console stopped before that pass writes them at its next start. README says "within one pass". Q-2:
  confirmed - on SQLite the bound is each store's pool and the number of stores open, under the open files'
  limit; the count of 60 is a database server's. Q-3: confirmed. Q-4: not left as a debt: a sign-in whose store
  turns not served or busy while it is answered gets the one refusal, never a 503 (built in P10.2).
- B-3 (what P10.1b did not build is carried, none of it dropped). Into P10.2: A-5, by a count of its own for
  "continue" by source, of its own kind and with the start's bound, so that an ordinary sign-in is not counted
  twice; A-6's tests that see the reads at the engine; A-9's key identifier, a missing or foreign key never made
  anew, its finding for each customer, and the checks of `--keys`; A-10 whole; A-11's one read held from the
  split's start to its end; A-14's marker test rebuilt; A-15's test of a missing key; A-17's `--stores-file` in
  the installer; A-21's weak tests rebuilt. Until each is built README says what is not held: ruling A is not
  held for a field sealed before a split, and a missing key is made anew in silence.
- B-4 (three tasks, not two; under D-17). P10.1b left nine rulings unbuilt at its size, so what remains is cut
  smaller. P10.2: what B-3 carries, B-2's Q-4, and decision 6. P10.3: decisions 7 and 8, the installer's rest,
  README's words on what "destroyed" and "handed over" mean, and the measures.
- B-5 (the published standards: what was read, and how). Read on 2026-12-15, the two that are published freely:
  NIST SP 800-88 Rev. 2 (its sections 2 to 4 and its appendix on the certificate) and NIST SP 800-86 (its
  sections 2 to 5). They were read through a reader's summary of the public text, section by section, not clause
  by clause against the page; the sections named below are as that reading named them. The four of ISO (27017,
  27018, 27037, 27040) are sold and are still not read. README names the two for the meaning of their terms
  alone, quotes neither, and claims conformance to none. What is drawn from them, for P10.3:
  - (a) `store-destroy` is a deletion. It is none of the standard's three acts (clear, purge, destroy): a file
    removed leaves its blocks on the device (800-88 3.1.1). The command's words, its record's line and README
    say "deleted, not sanitised".
  - (b) Destroying the customer's key is not a cryptographic erase of its store (800-88 3.2.2): the store's
    lines lay on the device unsealed; the key sealed a few fields alone. It makes those fields unreadable only
    where no copy of the key is left, and a backup of the key folder is such a copy. Said in the same places.
  - (c) The standard prefers a whole device sanitised to a part of one, and names a part on a shared device as a
    risk (800-88 4.2). This is what D-10's placement is for: on a partition - better, a volume or a device - of
    the customer's own, the machine's administrator can sanitise the whole of it and touch no other customer.
    The product's part is that the volume holds no other customer (decision 3). The sanitising, its verification
    and its certificate are the administrator's, under the organisation's own programme; the product issues no
    certificate of sanitisation.
  - (d) The line of a destroy, in the installation's record, holds: who at the machine, when (UTC), the
    customer's suffix and identifier, its store's kind, what was removed (the store, the key), the method in the
    words of (a), and the product's version.
  - (e) `store-export` is a logical copy, not an image (800-86 4.2.1): it carries the rows that are, not rows
    deleted, free pages or slack. Said. An image of the partition is the administrator's act, with tools and a
    write blocker of their own; the product is no write blocker, and opens the store for reading only.
  - (f) Integrity (800-86 4.2.2). The export's manifest holds the SHA-256 of the file (the standard's text of
    2006 names SHA-1 and MD5; SHA-256 is taken as the stronger, and said), the product's name and version, the
    store's form, the time (UTC), who at the machine, the count of rows of each table and the head of each
    chain. It is said on the terminal and written beside the file. For a detached customer on SQLite the digest
    of the store's own file is taken before the export and after it, both said, and the export is refused where
    they differ; for a store being served, and on a database server, the export is one read and the source's
    digest is not said.
  - (g) Custody (800-86 3.1.2). A detach, an attach, an export and a destroy are each a line in the
    installation's record and in the customer's own, written before the store leaves: who, what, when. What
    becomes of the file after is its holder's own record.
  - (h) Times (800-86 4.2.3). The export's file carries the time of its own making; the lines' times lie in the
    rows and are carried as they are. Said.
  - (i) Readiness (800-86 2.4, 2.5): how long lines are kept is still not ruled (ADR-0016 decision 8); it waits
    for the commander's word.

## Amendment C (the Table, 2026-12-15) - P10.2 reviewed: REDO, four findings that must be fixed; ruled

- C-1 (F-1, must). The provider's report writes its day's line only in the customers whose counts were read,
  each write under that customer's deadline; the rows of the rest say why, and the report and its file are made
  of what was read. One customer not served, busy or slow never withholds the report from the others. A test
  through the report's own page with one customer not served, one busy and one slow.
- C-2 (F-2, must). A customer's pass of the timer in which any step failed is a failed pass: a finding of the
  installation (customer not passed) is opened or kept. Such a finding ends only by a pass that ended whole and
  within its deadline. Tests: a pass whose step raises a store's fault; one late and then failing.
- C-3 (F-3, must; F-4). The one refusal on every road of sign-in - the password, the second factor's code page,
  single sign-on's start and its return, the first run - where the customer's store is not served or busy: never
  a 503, the same answer as for a suffix not held, after the same reads. A test for each road, not served and
  busy.
- C-4 (G-1, must). On a database server a connection that fails at any call - not the engine's first alone - is
  answered busy and counted toward "not served: unreachable" by the timer's passes, as the first is. A test
  stops a customer's database under an engine kept open, and reads the finding and the alarm.
- C-5 (F-5). The tick's other work for each customer - the leavings, the look again at a store not served, the
  owed lines - runs apart and under the timer's deadline, as the passes do.
- C-6 (F-6; question 6). A read of one kind for one customer is marked from its start, so that at most one runs;
  the reads running late are counted, and beyond eight in the installation a customer's row says it was not read
  for that reason. On PostgreSQL the provider's reads and the timer's set the statement's own deadline for their
  transaction, so that the server ends a late read and its connection returns to the bound. On SQLite a late
  read holds its thread and one of its store's connections until it ends: said in README. Eight is chosen, not
  measured.
- C-7 (F-7). Whether a finding of the installation is open is read from the directory, never from the process's
  memory: a key put back or a customer passed again while the console was stopped ends its finding at the next
  start or pass, with its line. A test across a restart for each kind.
- C-8 (F-8; question 3). The split refuses, before anything is made, where sealed fields are held and the factor
  key given opens none of them. Where it opens some and not others, those others are carried as they are,
  counted in the split's words by kind, and a finding of the installation is opened for each such customer. No
  flag carries a whole installation's fields unopened. A test with a wrong key.
- C-9 (G-3). A change into or out of "not served" is taken off the list only after its writes; a fault of the
  directory midway leaves the rest to the next pass.
- C-10 (G-7, G-4). A first administrator's account is made only where the customer holds none, judged in the
  same transaction as its making; every open code of that customer is voided after it. The making and the
  removing of a customer's database are counted against the bound.
- C-11 (G-6). The installation's findings are never without a reader: where the installation holds no provider's
  operator they are shown at the head of its one organisation's administrators' pages, and `raqib2 server stores
  --check` prints the open ones in every installation.
- C-12 (G-5). The agent's guard: a fault that is not of reading the file ends the collection with a word of its
  own, true to what happened, not "file not readable". A test that a withdrawal is still passed on.
- C-13 (F-9, F-10, F-11, F-12, F-13, F-15, F-16, G-2). The page's and the report's words as the code reads (four
  at once, not one after another; where the day's line was written). README's numbers as held (two and eight,
  two seconds), and "the same statements" said of a second call, the first differing. The marker test's case
  holds its lines again. The tests F-11 names are written: the owner of the key folder refused, a busy customer
  entered, a two-factor account still asked its factor while its key is in trouble. The split judges `--keys`
  with the state, as the console does. `--stores-file -` is taken with `--db-file -` by the split, by `customer-
  add` and by `db copy`, and the installer's split hands its stores' file on, so that a store on a database
  server can be split by it. The timer's count of faults is kept under its lock.
- C-14 (the builder's questions). Q-1: no key is made anew by the console; a command at the machine that makes a
  lost key anew and clears what it sealed is built in P10.3 with the key's other acts, and until then README
  says a customer whose key is lost seals nothing. Q-2: yes - at a start, a customer that holds sealed fields
  and no key file is a key finding, and no key is made for it. Q-3: no flag (C-8). Q-4: not in silence - at a
  start, fields that the customer's key does not open are a key finding for that customer; they are not sealed
  again at a start, the split being the one place of that. Q-5: confirmed, README saying that a pass of N
  customers that do not answer takes N/4 times ten seconds and may pass the tick. Q-6: C-6. Q-7: changed -
  twenty free from one source in the window, then the start's wait; a sign-in that passes clears it; README says
  everyone behind one address shares the count. Twenty is chosen, not measured. Q-8: confirmed, said as C-13
  says it; the times not measured.
- C-15 (carried again). A-14's rest (the marker test's remaining texts filled over the pages' own routes) and
  A-21's rest (the seven weak tests of G-4) are still not built. They are last in P10.2b; what of them is not
  built there goes to P10.3, none dropped.
- C-16 (what the reviewer found held). No road by which one customer's rows, names or state reach another's
  page, report, log line or error; no road that makes a key anew where its identifier is kept; a second factor
  whose key cannot be read is never read as no second factor. A-1, A-3 and A-20 of Amendment A fixed; A-2 and
  A-4 partly (C-4, C-3). The reviewer ran nothing: every finding is read from the code.

## Amendment D (the Table, 2026-12-15) - P10.2b landed; its rest is task P10.2c; P10 in four

- D-0 (landed). P10.2b landed as fa3b9bd: the four musts of Amendment C (C-1, C-2, C-3, C-4), each with a test
  red on 6a301d7, and C-8, C-9, the greater part of C-13, C-14's Q-1, Q-5 and Q-7, C-7 for two kinds. The gate
  was green both ways, by the builder's word 1702 on SQLite and 2046 with PostgreSQL. GitHub's run waits
  (ADR-0015 D-0).
- D-1 (not built, and where it goes). C-5, C-6, C-10, C-11, C-12, the three named tests of C-13, C-14's Q-2 and
  Q-4, C-7 for the remaining kinds of finding, and C-15 were not built. They are a review's rulings and are not
  carried into a task of new work: they are task P10.2c, on this branch, before P10.3. P10 is therefore in four
  tasks. What P10.2c leaves of C-15 alone may go to P10.3; of the rest nothing may.
- D-2 (question 1). Accepted. On the code page a store not served or busy answers a GET as a session not found
  (sent to the sign-in) and a POST by the code's refusal. That is the answer anyone without a waiting sign-in is
  given, and no waiting sign-in can be begun at a store not served; one begun before the store fell is ended by
  it, which is the careful way.
- D-3 (question 2). Confirmed. A customer whose counts were read and whose day's line could not be written is a
  row that says not shown, its counts withheld: a reading that is not recorded is not shown.
- D-4 (question 3). Confirmed. A store file that cannot be opened is counted on SQLite as a connection that
  fails on a database server: busy at the call, and toward not served: unreachable by the passes.
- D-5 (question 4). Yes. The finding sealed unopened says, beside its customer, how many fields were not opened,
  by kind (a second factor's secret, a single sign-on's client secret, and so on): numbers and kinds only, never
  a value, an account's name or a row's identifier. Built in P10.2c.
- D-6 (C-4's test). C-4's test replaces the engine's connect; no database is stopped. That is said as it is: a
  database really stopped under an engine kept open is NOT measured. P10.2c measures it on the rig's PostgreSQL
  where the test can end the connections of its own test database alone (by that database's name, never the
  server, never another database); where it cannot, it stays said as not measured.
- D-7 (what the next reviewer reads). Part two of P10.3's review reads fa3b9bd and P10.2c's commit as one: the
  four musts first (is the report's line ever written where its counts were not read; can a failed pass end a
  finding; is any road of sign-in left that answers a store's state apart; is a connection's fault at any call
  counted), then C-8's refusal before anything is made, then the two tests changed to pass (test_reading's 503
  and test_sso_review's count) - whether each change follows a ruling or hides a fault.

## Amendment E (the Table, 2026-12-15) - P10.2c landed; P10.3 opened; the measures are P10.4

- E-0 (landed). P10.2c landed as daba0f3: C-5, C-6, C-10, C-11, C-12, C-14's Q-2 and Q-4, C-7 for every kind,
  C-13's three tests, D-5 and D-6. The gate was green both ways, by the builder's word 1714 on SQLite and 2066
  with PostgreSQL. C-15 (A-14's rest, A-21's rest) was not built and is in P10.3, none dropped. GitHub's run
  waits (ADR-0015 D-0). D-6 is measured on the rig's PostgreSQL for one database closed and its sessions ended;
  a whole server stopped is NOT measured.
- E-1 (question 1). Confirmed. A page asked while a read of the same kind for that customer runs says that a
  read of it runs already; it does not wait for it and is not given its answer. One read's answer is one
  asker's: the reading's record is made for who asked.
- E-2 (question 2). Confirmed, with its way out. A customer whose fields were sealed by the factor key while the
  console ran without a key folder stays a key finding (sealed no key) once the folder is given; no key is
  guessed and nothing is resealed at a start. The command of E-5 is its way out: with the old factor key given
  it reseals, without it the fields are cleared.
- E-3 (question 3). Confirmed. `raqib2 server stores --check` ends other than 0 while a finding of the
  installation is open: a check that ended 0 over an open finding would be a silence. README names each ending.
- E-4 (question 4). Confirmed. A code withdrawn after the account's making and before the voiding changes
  nothing: the account stands, the take answers as made, and the record holds both lines in their order.
- E-5 (the key's command; C-14 Q-1). `raqib2 server customer-key --organisation SUFFIX`, at the machine, as the
  directory's owner, for a customer with an open key finding. Two ways. `--reseal-from FILE` (a key that opens
  the fields - the old factor key, or the customer's key brought back from a copy): a new key is made only where
  none is held, each sealed field is opened by the given key and sealed by the customer's, compared as the split
  compares, and it refuses before anything is written where the given key opens none. `--clear --cannot-be-
  undone`: a new key is made and every field it cannot open is set empty, by kind and count said before and
  after - second factors are enrolled again, the output's token and the client secret given again; an account is
  never left signed in by it. Each way writes its line in the installation's record and the customer's, and ends
  the finding only when a read at the end finds no field unopened. The key's file is never printed and never
  read from a page.
- E-6 (P10.3's size; under D-17). P10.3 builds decision 7 (detach, attach, destroy), decision 8 (the export and
  its manifest), E-5, README's words, the installer's and uninstaller's words on customers detached or destroyed
  and on what stays on the disk, and C-15's rest. Amendment B's B-5 (a) to (i) governs the words and the record
  of each act. The measures of decision "For the builder" item 7 are a task of their own, P10.4, after P10.3's
  review: they are hours of running, not of building, and a builder that runs short would leave them half said.
  P10 is in five tasks.
- E-7 (the acts' rules, gathered). Each of the four acts is refused unless run as the directory's owner; writes
  its line in the installation's record and in the customer's own before the store leaves or changes; and says
  on the terminal what it did and what it did not. Detach: sign-in, ingest and the API get the one refusal
  (C-3), the store is left as it is, the timer's passes skip it without a finding. Attach: only of a detached
  customer whose store and key answer the directory's identifiers; else refused in words. Destroy: only of a
  detached customer, with `--cannot-be-undone`; words say deleted, not sanitised (B-5 a, b, c), and its record's
  line holds B-5 (d)'s fields. Export: the store opened read-only, a file never written over, the manifest of
  B-5 (f) on the terminal and beside the file; for a detached SQLite customer the store file's digest before and
  after equal, else refused and the export's file removed. No act opens a network connection other than to the
  customer's own database.

## Amendment F (the Table, 2026-12-15) - P10.3 reviewed REDO; its fixes are P10.3b; C-15 is P10.3c

- F-0 (landed, reviewed). P10.3 landed as e3f11ee: decisions 7 and 8, E-5, the words; the gate green both ways,
  by the builder's word 1728 on SQLite and 2089 with PostgreSQL. C-15 was not built. A fresh reviewer read it,
  and with it P10.2b and P10.2c: REDO, six musts (M-1 to M-6), nine shoulds, six findings on the earlier fixes
  (T-1 to T-6); filed as docs/review/2026-12-15-P10.3.md. The fixes are task P10.3b on the same branch. GitHub's
  run waits (ADR-0015 D-0).
- F-1 (M-1; must). An act opens the directory and the one customer's store, and no other customer's: E-7's last
  rule as written. No act finishes another customer's making, or changes any row other than its own. Its test
  holds two customers and counts the addresses each act opens.
- F-2 (M-2; must; builder's question 2). On a database server the folder given by `--keys` is tied to the
  installation: beside its owner and mode, the act is refused unless the folder holds the key file whose
  identifier the directory keeps for the customer acted on; where the directory keeps none for that customer, a
  key file the directory names for another customer; where the directory names no key at all, the act goes on by
  owner and mode alone and its line says that the folder could not be tied. README says what this is and is not:
  it ties an act to the installation's key folder; it does not defend against the database's own administrator.
- F-3 (M-3; must). Destroy is refused, before anything is removed, where the directory keeps a key identifier
  for the customer and the folder holds no file of it. One way past, for a key truly lost: `--key-lost`, whose
  line and words say that the key was not found and not deleted, and that a copy of it, wherever it lies, still
  opens the sealed fields in every backup. The words on the key's deletion are said only where a key was
  deleted.
- F-4 (M-4; must). No line says done before the act. Each act writes `begun` in both records, then a closing
  line: done, or the step that failed and what was and was not changed up to it (after a destroy the closing
  line is in the installation's record alone, and says so). The terminal never points to a record that says more
  than was done. In the key's command the one-administrator-left judgement is made before any key is made, and
  ending 2 is given only where nothing changed. Tests fail each step in turn.
- F-5 (M-5, S-6; must; builder's question 4). The bound is said as it is held: a running console lets go at its
  next pass, and README and detach's words say how long a pass may take. From the detach's write on, every road
  that reads the row refuses by the row's state and not by what is held: the master page's acts answer 409, an
  operator cannot enter, a binding is refused. The console writes in the directory, for that detach, that it let
  go; `stores --check` shows it. Destroy is refused until that mark is written, or `--console-stopped` is given,
  the administrator's own word, written in the line; on a database server it is refused in either case while
  another session is on the customer's database, as the split refuses. Destroy unbinds every operator's session
  bound to the customer. The sixty-second wait is taken away: a count of seconds is not evidence. Tested with a
  slow timer.
- F-6 (M-6; must). Destroyed rows are not customers: they are out of the directory's paging, out of the report's
  count of customers, out of the count that says whether an installation is plain, and are listed apart. An
  installation with no provider whose one organisation was destroyed and another added is plain again and its
  findings have their reader. Tested with one more destroyed row than a page holds.
- F-7 (the shoulds). Each is taken. S-1: destroy on SQLite refuses, before anything is removed, unless the file
  opens as this customer's alone. S-2: on PostgreSQL the database is named, without user or password, on the
  terminal and in the line, as to be dropped at the machine, never as dropped. S-3: the customer's line says
  what the installation's line holds; a failed export leaves a line saying so. S-4: the manifest is written
  last, and no failure leaves a manifest beside no file or a part of one. S-5: `--to` is refused inside the
  state, a stores' folder or the keys' folder. S-7: the key's file is read after the owner check; `--clear` says
  its after by kind; the end's read pages through every account; attach says what it did not do. S-8: the
  uninstaller names each customer's own database as left, an emptied one too. S-9: a failure to list destroyed
  rows is said, and a destroyed customer's left folder is called what it is.
- F-8 (question 10; the export is a record, not a store). Taken on the careful side under D-17, his to overrule.
  The export does not carry what would let it be served or guessed at: no sessions, and the password verifiers,
  the agents' credential digests and the tokens' digests set empty, the tokens ended as a copy ends them
  (ADR-0020 decision 19). The manifest and README name what is not carried, by kind and count; the comparison
  leaves those fields out as the copy's does. The file carries a mark that it is an export, and the product
  refuses to open it as a store to serve. Who needs the verifiers as evidence has the store itself on its own
  partition (decision 3).
- F-9 (questions 3, 5, 6, 9, 11). Q-3: the code holds and README is made true to it: an agent of a detached
  customer is told unknown, keeps its place while the engine's file holds the lines and sends them after an
  attach; what the file turned over meanwhile is lost and is a silence at the attach; a collection under way is
  ended by the agent after its tries. A test holds the first half; a real agent across a detach is NOT measured.
  Q-5: the suffix is freed, since every token, credential and record line carries the identifier; destroy
  removes the sign-in counts kept under the suffix. Q-6: a detached customer's own open findings are shown under
  their own head and do not make `stores --check` end other than 0; attached, they count again. Q-9: `upgrade-
  store` leaves a detached store and names it; it moves one only when named by `--detached SUFFIX`, its line in
  both records first; attach of an older store says so. Q-11: confirmed, the installation's record holds the
  file's and the manifest's SHA-256 and who was at the machine, and no row's content (B-5 f, g). The builder's
  questions 1, 7 and 8 are confirmed as built.
- F-10 (part two: P10.2b and P10.2c). The four musts of Amendment C were found built on every road. T-1: the
  deadline is read after the day's line is written, so no reading is recorded and shown as not reached. T-2: the
  timer's pass is out of the count of late reads; a pass that could not begin has its own word and finding, true
  to what happened, and counts the leavings and owed lines it skipped. T-3: the reading of sealed fields pages
  through every account. T-4: the return road is tested with its binding cookie, and each road's answer
  compared, body and status, with a suffix not held. T-5: README says that a whole server stopped is not
  measured and corrects its words for SQLite. The changed tests were found to follow their rulings;
  test_reading's name is made true.
- F-11 (the tests). Every test the packet names as missing or weak is written or mended in P10.3b: the read-only
  refusal asserted as itself; destroy's failure midway, the wrong key folder, a new customer under the freed
  suffix; the report and `stores --check` with detached and destroyed rows; every road of E-7 for a detached
  customer; the manifest's mode and digest; the export's sealed fields and no key's bytes; the key's command in
  each refusal and a part reseal.
- F-12 (C-15 is carried no further). Four tasks named it last and none built it. It is task P10.3c, of its own,
  in tests/ alone, after P10.3b and before the measures: A-14's rest over the pages' own routes and A-21's seven
  weak tests. P10 is in six tasks: P10.1, P10.2 (with b and c), P10.3 (with b), P10.3c, P10.4. The next reviewer
  reads P10.3b and P10.3c as one, the six musts first.

## Amendment G (the Table, 2026-12-15) - P10.3b landed; P10.3c opened (C-15 and three tests)

- G-0 (landed). P10.3b landed as 8a56a17: F-1 to F-10, and F-11 but for three tests; the gate green both ways,
  by the builder's word 1756 on SQLite and 2139 with PostgreSQL. Not reviewed yet: the next reviewer reads it
  with P10.3c, the six musts first (F-12). GitHub's run waits (ADR-0015 D-0). NOT measured: a real agent across
  a detach and an attach; a whole database server stopped; the acts' time and cost.
- G-1 (the builder's questions 1, 2, 4, 5, 6, 7). Confirmed as built. The folder's tie of F-2 holds wherever
  `--keys` is given, on SQLite too. The key's command ties the folder by another customer's key where its own is
  the one missing. An act that fails after its `begun` lines ends 1, though the lines alone were written. The
  export empties the spare codes' digests with the password verifiers. A detached store moved by `upgrade-store
  --detached` has the installation's line before the move and its own record's line after, since an older store
  is not opened to be written; the words say so. T-1's race of a few milliseconds at the deadline stays and is
  said.
- G-2 (question 3; the let-go mark). Left as built for now and given to the reviewer: the mark is kept in the
  detached row's reason field and not in a column of its own. The reviewer judges whether any other road can
  write or wipe that field, and so make destroy go on without a console having let go; if one can, the mark gets
  its own column and the directory its next form.
- G-3 (what P10.3b left). The three tests of F-11 not written (the key's command clearing an output's token and
  a client secret; the collection road and the single sign-on's start for a detached customer) are in P10.3c.
  The sign-in counts kept under names that were never the customer's accounts stay until their nine hundred
  seconds end: they are kept by a digest of the name typed and cannot be found; README says so.
- G-4 (P10.3c). In tests/ alone. C-15 whole: A-14's rest (the marker test's remaining texts, filled over the
  pages' own routes) and A-21's rest (the seven weak tests the P10.1 packet names under G-4), then G-3's three
  tests. A test that finds a fault in the code does not mend it there: the test stays, marked as expected to
  fail and strict, the fault named beside it and in the questions file, and the Table rules.
- G-5 (a fault found by the gate, older than this task). The gate on this opening was red with PostgreSQL: three
  tests of the split in one whole run, one test of the move in another, none of them when run alone; the one
  read said that another session was connected to the store. The count of other sessions (A-11) counts every
  backend the server lists on the database, and the server's own autovacuum worker is one: measured on the rig,
  a worker was seen on the tests' database within about a minute of tests. So a split, a move or a destroy can
  be refused on a real server while nobody is connected, in words that ask whether the console is stopped.
  Ruled: the count leaves out the server's autovacuum workers and nothing else; every other backend counts as
  before. It is P10.3c's first item, the one change outside tests/ there. NOT measured: a worker caught at the
  refusal itself; a session of an earlier test still ending is not ruled out as a second cause, and if the gate
  is red by these words after the mend it is read before anything else lands.

## Amendment H (the Table, 2026-12-15) - P10.3b and P10.3c reviewed REDO; the fixes are P10.3d

- H-0 (landed, reviewed). P10.3c landed as b9c474c: G-5, C-15 whole, G-3's three tests; no test found a fault;
  the gate green both ways, by the builder's word 1763 on SQLite and 2152 with PostgreSQL. A fresh reviewer read
  P10.3b and P10.3c as one: REDO, two musts (M-1, M-2), eleven shoulds; the six musts of Amendment F found built
  but for these; filed as docs/review/2026-12-15-P10.3b.md. The fixes are task P10.3d on the same branch.
  GitHub's run waits (ADR-0015 D-0).
- H-1 (M-1; must; the folder not tied). F-2's untied road is for a directory that names no key for any customer,
  and for nothing else. Where the directory names a key for the customer acted on, its file is not in the
  folder, and no other customer's key ties the folder, the act is refused before anything is made or changed, in
  words that say the folder could not be tied to this installation and do not say that the directory names no
  key. One way past, for an installation whose one key is truly lost: `--keys-untied`, the administrator's word,
  written in both begun lines as his word. It is asked by `customer-key --clear` and by `store-destroy --key-
  lost` alone; no other act has it. Taken under D-17 on the careful side; his to overrule.
- H-2 (M-2; must; no store found). Destroy is refused, before anything is removed, where no store is found where
  the directory says (no file; a database holding no store): the words say that nothing was removed and that a
  volume not mounted is one cause. One way past: `--store-gone`, the administrator's word, written in the line.
  Under it no file and no table is said as removed, and the customer's folder is left as it is and said so (it
  may be a mount point). In every run each thing is said as removed only where this run removed it. A run that
  removed the store and failed after says to run again with `--store-gone`, and the second run says that it
  removed no store.
- H-3 (the shoulds; all taken). S-1: the column named in the sessions' table is confirmed; the scope's words
  were the Table's and too narrow. S-2: the console keeps no engine for a row that is not serving (the row's
  state is read again after the store is opened and before the engine is kept), and its pass writes the let-go
  mark only where no call on that customer's store is running in it, else at a later pass; on SQLite destroy
  takes the store's exclusive lock from its last check to the removal and is refused where it cannot be had;
  what an idle connection of another process can still do is said in README. S-3: detach writes the row first
  and unbinds after, so no entry made between is kept; a code, a withdrawal and each of the master page's writes
  judge the row's state in the write's own transaction. S-4: `--key-lost` given where the key's file is in the
  folder is refused before anything is removed. S-5: an act that fails before its begun lines ends 2; README's
  words on 1 are made true (failed after its begun lines; the closing line says what changed). S-6: where the
  closing line cannot be written the terminal says what was changed and that the line was not written; in export
  the installation's closing line is written before the customer's. S-7: the destroyed rows not shown beyond the
  bound are counted and said. S-8: sign-in counts not looked for are said as not looked for, with the cause,
  never as none removed. S-9: `upgrade-store` ends in words that are true where a detached store was left aside,
  and names it. S-10: `--to` is judged against each customer's folder by its real path; on a database server
  README says what is not judged. S-11: the bound's words count the sessions' lapse that runs before the let-go,
  or say that they do not.
- H-4 (G-2; the let-go mark). Safe as built by the reviewer's reading of every road that writes the row's
  reason: it stays there and gets no column. README says that the detach's time and the mark's time are each
  machine's own clock.
- H-5 (G-5; the second cause). Real by the code, not measured: the act that counts the sessions on a customer's
  database opens and closes a first connection just before it counts on a second, and the first may still be
  listed while it ends; a destroy can be refused by its own ended session. Mended in P10.3d as the reviewer
  says: the count is read on the very connection the engine first made, held from the encoding's read to the
  count. No wait and no retry: a count of seconds is not evidence. The builder reads the move's road for the
  same and says what it found.
- H-6 (the questions). Builders' b-7, c-3, c-4, c-6: confirmed. c-2: README names PostgreSQL 10 as the least for
  the count of sessions, says that the count leaves out the server's autovacuum workers, and that 16 alone was
  measured. c-5: the test stays, and a second holds the cold case (a right and a wrong password each tried first
  from a cold state). Q-14: one console serves one directory; README says that where more than one runs the mark
  of one is not the word of another, and destroy then goes by `--console-stopped` alone; more than one console
  is NOT measured. Q-15: confirmed, F-5 asks no more; detach's first line on the terminal is made true (the
  roads that reach the customer by a held engine are refused from the console's next pass, not at once). Q-16:
  confirmed as built: a customer whose key is lost has `customer-key --clear` first and the acts after; README
  says the order. Q-17: confirmed; README says that only `stores --check` reads the findings of an installation
  holding a detached customer and no provider.
- H-7 (the tests). Every test the packet names as missing or weak is written or mended in P10.3d: F-1's test
  counts destroy and the key's command, and its third customer holds a store truly half made; F-4's test fails
  each step of each act in turn; the judge's test reaches the real one-administrator rule; the deadline test
  holds its order without sleeping; the clearing test asserts the counts by kind; and tests of H-1, H-2, S-2,
  S-3, S-4, more destroyed rows than the page shows, and a detached customer's single sign-on return and second-
  factor code page.
- H-8 (the tasks). P10 is in seven tasks: P10.1, P10.2 (with b and c), P10.3 (with b), P10.3c, P10.3d, P10.4.
  The next reviewer reads P10.3d alone, H-1 and H-2 first. NOT measured: a real autovacuum worker at the refusal
  itself; the second cause on a real server; more than one console; real threads at the pass; a volume truly not
  mounted at a destroy.

## Amendment I (the Table, 2026-12-15) - P10.3d reviewed NEXT; its shoulds are P10.3e

- I-0 (landed, reviewed). P10.3d landed as ce535eb: Amendment H whole by the builder's word, two rulings built
  on their careful side and named; the gate green both ways, by the builder's word 1801 on SQLite and 2224 with
  PostgreSQL. A fresh reviewer read it: NEXT, no must, H-1 and H-2 found built on every road read; eight
  shoulds, two of them against a ruling's letter; filed as docs/review/2026-12-15-P10.3d.md. The shoulds are
  taken, all, as task P10.3e on the same branch; the measures (P10.4) follow it, and the next reviewer reads
  P10.3e and P10.4 as one. GitHub's run waits (ADR-0015 D-0).
- I-1 (S-1, question 8; raised to a must). The count of running calls is kept where the console gives a
  customer's store, not by each method's own care: no road in the console has a customer's store outside the
  count - the first administrator's making, the timer's second look, the finishing of a making and the adding of
  a customer among them - and the let-go mark is written only where the count is none. A test fails where a
  method takes a store outside it.
- I-2 (S-2 to S-5, Q-9; destroy's order and words). Destroy removes in this order: the store, the row, the key,
  the sign-in counts; the key's file is deleted only after the row is written destroyed. A run that fails before
  the row says to run again, with `--store-gone` where this run removed the store, and the key is still in its
  folder for that run. A run that fails after the row never says to run again: it says what is left and how it
  ends (the key's file, named by its identifier, to be deleted at the machine; the counts, which end by
  themselves). Each thing is written as removed at its own removal, the store's main file as soon as it is
  unlinked and a side file left named apart; the words on deleted blocks are in the closing line only where this
  run deleted a file; under `--store-gone` on a database server the database is still named as to be dropped at
  the machine; the folder's words say whether a folder is there. Taken under D-17; his to overrule.
- I-3 (S-6, S-7). Where the console holds no engine for a customer detached between the page's read and its act,
  the page answers by the row's state as every other road does, in true words, for a code, a withdrawal and each
  private setting. A store opened and not kept is closed on every path, a failed second read of the directory
  among them.
- I-4 (Q-10; two acts on one customer). One act at a time on one customer at the machine: README says so, and no
  lock across acts is built. Destroy reads the row's state again just before the store's removal and is refused
  there where it is no longer detached; the row's write holds only where the row is still detached, and where it
  is not the closing line says truly what was removed. Two acts truly at once are NOT measured.
- I-5 (the builder's questions). 1, 4, 5: confirmed; the words under `--store-gone` name the side files left. 2:
  confirmed (`--key-lost` asks for `--keys`); the flag's help says so. 3: where the database server answers that
  the customer's database is not there, that is no store found and `--store-gone` is its way; where the server
  cannot be reached the act stays refused, since nothing can be known. Where the store's layer cannot tell the
  two apart it stays refused and README says the way (an empty database of that name made at the machine, then
  `--store-gone`). 6: no wait is put in any act. A command run just after another can be refused by that
  command's session still ending: the refusal's words name that cause beside the console and say to run it
  again, README says it, and the tests' waits stay in the tests. NOT measured on a real server. 7: the record
  was wrong and is mended here: the statements written by hand and given to the driver are five, not one (the
  statistics, the deadline, the held read, the pragmas, the exclusive lock). They are the whole list of
  exceptions to ADR-0002 decision 1; the store names them in one place and its test holds the list exact
  wherever a statement reaches the driver, by its cursor too.
- I-6 (S-8; README). Made true to the code: the lock is taken twice and a lock lost between ends 1; the Windows
  branch is said and said as not measured; the three refusals of `--keys-untied`; destroy refused where the
  customer's database cannot be reached, under `--store-gone` too; I-5's item 6.
- I-7 (the tests). Every test the packet names as weak or missing is mended or written in P10.3e: the deadline
  test's result is the one result the code gives; the sixteen steps' test compares what the line says changed
  with what the step changed, and fails the steps not yet failed; the cold case holds the warm test's guards;
  and the tests named missing for H-1, H-2 (I-2's cases), S-2 (I-1's roads; the second lock lost), S-3 (the
  page's answer, I-3's race) and S-8's four causes.
- I-8 (the tasks). P10 is in eight tasks: P10.1, P10.2 (with b and c), P10.3 (with b), P10.3c, P10.3d, P10.3e,
  P10.4. NOT measured, beside H-8's list: a database truly dropped at the machine; the lock against a console in
  another process; Windows.
- I-9 (the gate's bound of time; ADR-0011 A-8). The gate on this ruling was red with PostgreSQL by its own bound
  and by nothing else: the tests' run was ended at thirty minutes, with no test failed up to there. The bound
  was set when the slowest run seen was under twelve minutes; the run with PostgreSQL took twenty-five minutes
  and a half at 2152 tests and is past thirty at 2224 on this rig. Ruled: the bound is sixty minutes; it is
  there to end a run that hangs, and still does. The time of the tests' run is its own matter: it grows with
  every task and is named for P10.4's measures.

## Amendment J (the Table, 2026-12-15) - P10.3e landed; P10.4 opened (the measures)

- J-0 (landed). P10.3e landed as 8555ce0: Amendment I whole by the builder's word, nothing named as not built;
  the gate green both ways, by the builder's word 1832 on SQLite and 2278 with PostgreSQL (the tests' run there
  twenty-six minutes). Not reviewed yet: the next reviewer reads it with P10.4, I-1 first. GitHub's run waits
  (ADR-0015 D-0).
- J-1 (the builder's questions). q-1: confirmed; an engine taken out at a pass while a call runs on it is closed
  at a later pass and gives its store to no new call meanwhile - the reviewer judges that last. q-2: as built: a
  side file left fails the run before the row, since no row is written destroyed while a file of the store is
  known to remain. q-3: confirmed, it ends 1: its begun lines are written (H-3 S-5). q-4: confirmed: the
  server's own list is read by the directory's connection, on the same server alone; a database on another
  server stays refused. q-5: confirmed. e-1: confirmed: the acts at the machine are not the console's and are
  outside its count.
- J-2 (P10.4, the measures). The last task of P10: hours of running, no change to the product. Its scripts are
  tests/measure_stores.py (and more of that name where one grows too long), run by hand and not by the gate; its
  paper is docs/measurements/2026-12-15-stores.md; README's numbers said as chosen are then said as measured,
  with the machine. Each measure names the machine's kind (processors, memory, the disk's kind where it can be
  known), the database and its version, how many times it ran and the spread, and what it does not show.
  Measured: (1) the ingest's cost with 1, 50 and 200 customer stores, the engines' table warm and cold, on
  SQLite and on PostgreSQL as far as the rig can hold (said where it cannot); (2) the master page with 50
  stores, and with one of them slow; (3) the split of an organisation with 100,000 alarm lines: time and peak
  memory; (4) the reports at 100,000 lines with temp_store in memory: time and peak memory; (5) each bound's
  number chosen in this ADR (A-2, A-4, decision 6, C-13) beside what the rig shows; (6) the policy's judging and
  its temporary file (the P10.1 builder's question 13): where it is written and whether anything of a customer
  stays after; (7) each act's time (detach, attach, export, destroy, the key's command) on a store of 100,000
  lines; (8) the cost of a connection for each call on PostgreSQL; (9) the tests' run: where its time goes (the
  slowest tests by name), nothing changed (I-9). A measure that shows a chosen number to be wrong does not
  change it: it is a question for the Table. A measure that cannot be made on this rig is said as not measured,
  with the cause.
- J-3 (the tasks). P10 stays in eight tasks; P10.4 is the last. After its review the phase is closed in this ADR
  with what was built, measured and not measured, and what waits for the commander.

## Amendment K (the Table, 2026-12-16) - P10.3e and P10.4 reviewed REDO; the fixes are P10.5 and P10.6

- K-0 (landed, reviewed). P10.4 landed as e315dfb: the nine measures, nothing of the product changed; the gate
  green both ways by the builder's word, 1832 on SQLite and 2278 with PostgreSQL. A fresh reviewer read P10.3e
  and P10.4 as one: REDO, one must (a measure said as measured that the script did not measure), thirteen
  shoulds, eleven questions; I-1 found built on every road read; filed as docs/review/2026-12-16-P10.4.md. Its
  findings are two tasks on the same branch: P10.5 (the product and its tests) and P10.6 (the measures made
  again where K names them, the paper and README's numbers); the next reviewer reads the two as one. GitHub's
  run waits (ADR-0015 D-0).
- K-1 (M-1, must; P10.6). The cold measure with one customer is withdrawn: half of its requests were warm. It is
  made again with every cold request truly cold (the sweep's time never earlier than the last use), and until
  then the paper says it as NOT measured. The rows of 50 and 200 stand.
- K-2 (S-1, S-2, T-1; raised to a must by J-1 q-1's letter; P10.5). No engine of a customer is closed under a
  call that runs on it, on any road: the detach's pass, the row found not serving, the eviction past decision
  5's bound, the idle sweep. Such an engine is taken out of the table, gives its store to no new call, and is
  closed at the end of the last call running on it; a pass closes any it finds with no call, whatever the row's
  state then, attached again too. The eviction takes the least used engine with no call running; where every one
  has a call it takes the least used and that one waits as above. Engines taken out and not yet closed are
  counted and said wherever the open engines are said, and they are closed before a let-go mark is written and
  at the console's stop. Their number is bounded by the calls running at once; A-4's arithmetic is said with
  them. Tests: an engine taken out is given to no call, is closed at its call's end, and is closed by a pass
  after an attach.
- K-3 (S-3, T-5; P10.5). The same server is told only where both addresses name one host and one port in the
  address itself. Where either names its server another way (a service's name, an address of a host apart, a
  list of hosts, no host at all), the server cannot be told: the database is never read as not there, and the
  destroy stays refused, under `--store-gone` too. One host and port that stands before more than one server
  cannot be seen by the console: README says so, and that `--store-gone` is not for such an installation; NOT
  measured. Taken under D-17; his to overrule.
- K-4 (S-4 to S-6, T-7; P10.5). Destroy's words: a run on a database server that fails after its row says on the
  terminal that the database is to be dropped at the machine; where the directory keeps no identifier for a
  key's file found, the words say that and name no identifier; the store's main file is known as removed at its
  unlink, whatever fails after it, so no run says to run again without `--store-gone` after it removed the file.
- K-5 (S-7, T-3; P10.5). The console writes nothing into a store that is not serving: an act judges the row
  before its first write, whether or not an engine is held. A code's act on a customer detached writes no line
  in that customer's record. README's words made true.
- K-6 (Q-1, T-8; P10.5). J-1 q-2 holds under `--store-gone` too: no row is written destroyed while a file of the
  store, the main one or a side file, is known to remain. A run under `--store-gone` that finds a side file
  removes it as the store's own; where it cannot, it fails before the row and names the file.
- K-7 (Q-2, Q-11). Confirmed, both. The acts at the machine stay outside the console's count; one act at a time
  on one customer is the administrator's to keep, said in README, enforced by nothing, NOT measured with two at
  once. BY_HAND is the whole list of statements given by hand; the read-only setting given at a connection's
  start is a setting and not a statement, and is named beside the list.
- K-8 (the measures' questions; P10.5 where built). q-1, decision 6: the page of all customers and the
  provider's report get a bound on their whole time, ten seconds, chosen and not measured until P10.6; a
  customer not read by then is said in its own row as not read, with the cause, never left out (rule 4); which
  customers are read first when the bound cuts is not ruled and is said as not built. q-2, decision 3: a policy
  is judged in a folder under the customer's own store where the store is a file; on a database server, in a
  private folder of the installation's own and never the system's temporary folder; decision 3's words are then
  true for a store that is a file, and README says what lies where on a server, and for how long. q-3: sixty-
  four stays, until the unit's limit is truly set and the files are counted under writes. q-4: A-2 stays exact:
  no idle connection is kept on a database server. q-5: the slow request in two hundred is said as not
  explained, and no cause is written beside it. q-6: the two marker tests stay whole; no bound on one test's
  time. q-7: tests/measure_report.py is mended in P10.6 so that it runs. Q-10: the rig is a virtual machine: its
  numbers are said as the rig's, and README keeps its line that they are NOT measured on a machine of an
  installation. Taken under D-17; his to overrule.
- K-9 (S-8 to S-13, B-2, B-3, B-6; P10.6). The script's words are made true: it removes what it made, on SQLite
  too, and clears only a folder it made itself; its own prefix is the tests' exact one. In the paper and in
  README each claim the packet names as wider than what ran is either measured by the script as committed or
  said as inferred, or as NOT measured: the rule of k slow stores beyond the two that ran, the trial of twelve,
  the connection's share of a page's and the ingest's time, the split under the default setting, the freed
  blocks, the files under writes, the seventy customers' run and its evictions, the report that took longer than
  a second once. The versions of SQLite and of the driver are named. README says which of its numbers stay not
  measured, each; its added lines are wrapped; the doubled word goes. After P10.5 the page's whole bound (K-8)
  and the policy's folder are measured.
- K-10 (the tests; P10.5). T-1 to T-8 are each mended or written: the race's test holds an engine in every one
  of its cases; the roads named as not exercised are exercised; the store's rule on statements by hand reads
  every module of the product and not the store alone.
- K-11 (the tasks). P10 is in ten tasks: the eight of I-8, P10.5 and P10.6. After the review of the last two the
  phase is closed here.

## Amendment L (the Table, 2026-12-16) - P10.5 landed; P10.6 opened (the measures made again)

- L-0 (landed). P10.5 landed as ef25a6b: K-2 to K-8 and K-10 by the builder's word, each product item's test red
  on the tree before it; the gate green both ways, by the builder's word 1859 on SQLite and 2316 with
  PostgreSQL. Not built, by K-8's own word: which customers are read first when the whole bound cuts. Not
  reviewed yet: the next reviewer reads it with P10.6, K-2 first. GitHub's run waits (ADR-0015 D-0).
- L-1 (the builder's questions). K5-1: K-5 does not reach the customer's own calls. A line sent or a page asked
  between a detach's row and the console's next pass goes to the engine the console still holds, and is answered
  in true words; the let-go mark is the line after which the console writes nothing, and the acts that need the
  store let go wait for it. A read of the directory on every call is not added. This is not the stricter side:
  taken under D-17, his to overrule, and P10.6 measures what the stricter side would cost (one read of the
  directory beside a call). K8-1: a judging folder left under a customer's own folder is the product's own and
  holds a rule of that customer: destroy removes it with the store, says it as removed, and never names it as
  files the product did not write (P10.6). Confirmed, the careful sides built: a port left out of an address is
  a port not named (README says to name it); a console on a database server given no state folder judges no
  policy and says so; one engine for one call; the whole bound's two rows.
- L-2 (P10.6, the measures made again). K-1 and K-9 whole, and beside them: the whole bound of ten seconds on
  the page and the provider's report - with 10, 20 and 50 stores slow, and with 200 customers none slow, warm
  and cold, on both kinds: where the bound begins to cut and what the rows then say; the policy's folder in its
  new places on both kinds: where the rule lies, for how long, what is left after; the engines taken out, said
  beside the open ones in measure (5); the cost of one read of the directory beside a call (L-1);
  tests/measure_report.py mended and run once. The paper keeps its name and says, at its head, what was made
  again on 2026-12-16 and why.
- L-3 (the tasks). P10 stays in ten tasks; P10.6 is the last. After the review of P10.5 and P10.6 the phase is
  closed here.

## Amendment M (the Table, 2026-12-16) - P10.5 and P10.6 reviewed REDO; the fixes are P10.7

- M-0 (landed, reviewed). P10.6 landed as 7802554: the measures made again, the paper and README, and L-1 K8-1
  in destroy; the gate green both ways by the builder's word, 1863 on SQLite and 2320 with PostgreSQL. A fresh
  reviewer read P10.5 and P10.6 as one, K-2 first: REDO, three musts (one road of K-6 in the product; three
  claims said as measured that the script did not print; the provider's report measured without its day's lines
  and not said so), eleven shoulds, seventeen questions. K-2 found built on every road read but two narrow ones
  (M-5, M-6); rule 11 found kept. Filed as docs/review/2026-12-16-P10.6.md. The fixes are one task more on the
  same branch, P10.7. GitHub's run waits (ADR-0015 D-0).
- M-1 (the packet's M-1, must). K-6 holds for the main file too, under `--store-gone` too. A file at the store's
  own path that holds no table at all (no bytes, or emptied) is the store's own: destroy removes it, says it as
  removed and that it held no table, and only then writes its row. Where it cannot be removed the run fails
  before its row and names it. A file there that holds what the product did not write is never removed: the run
  fails before its row and names it. No run ends done with a file at the store's path.
- M-2 (the packet's M-2, must). Each of the three is said as what the script printed: (a) the engines of the run
  of twelve are said as read after the run, or the script reads them at the peak and the run is made again; (b)
  ten, twenty and fifty slow, each named; every other count of slow stores is NOT measured; (c) README says the
  connection's share of a call as inferred by subtraction, in that word.
- M-3 (the packet's M-3, must). The provider's report is measured as the console makes it, its day's lines
  written: 50 customers and 200, none slow, warm and cold, on both kinds, and 50 with ten slow. Each number of
  P10.6 that was of a report without its day's lines is said as that, wherever it stands (the paper, README, the
  questions), or is replaced by the new one. tests/measure_report.py says which it makes.
- M-4 (S-1, Q-5). A policy is never judged for a customer whose row is not serving. Where the customer's own
  folder is not given because the row is detached or destroyed, the change of policy is refused in words true of
  both kinds (the customer's store is not served now); nothing is judged in another place, and the refusal's
  words name no database server where there is none. This is K-5's side for this one act; it costs no read that
  is not made already. The paper's (6) says what holds.
- M-5 (S-3, S-4). K-2's two narrow roads are closed. An engine taken out of the table to be closed is counted
  with the engines taken out until its close has returned, on every road (the eviction, the sweep, the row not
  serving): no let-go mark is written while one is closing. A close that fails does not leave the others: each
  engine in a list is closed in its turn whatever the one before did; the failure is said in the journal, names
  no customer, and the engine is counted as not closed where the open engines are said.
- M-6 (Q-1). One engine for one call, whatever happens to the row meanwhile: a call that holds an engine is
  given that same engine each time it asks, before the table of customers not known is read.
- M-7 (S-5). The whole bound is read before every begin. No read is begun after it fell; a customer not begun is
  said as cut and never enters the late reads. README's sentence is then true as it stands.
- M-8 (S-6). K-4 holds whatever fails after the unlink, the closing of the store's lock too: the run ends FAILED
  in the product's words, which name `--store-gone`, never in a trace.
- M-9 (S-7). The system's journal names no customer. The line on a judging folder left gives the folder's own
  name and says it lies under a customer's store folder or under the installation's judging folder; it gives no
  path that holds a customer's identifier.
- M-10 (Q-14, the builder's q-6). The installation's judging folder is the console's own and closed. At its
  start, before it serves, the console removes whatever lies in it (real folders of the product's name; never a
  link followed; anything else is left and named in the journal), and says how many it removed, naming no
  customer. One console serves one directory (H), so nothing there is another's work in hand.
- M-11 (the words: S-2, S-8 to S-11). README's section on `--store-gone` says what the run now does (the side
  files and the judging folder removed and said; M-1's file). Each cause or reach the packet names is said as
  inferred, or as NOT measured, or is taken out: the eight late reads as the cause; steady ingest past 64
  customers, measured for passes in order alone; the rig's spread; a console's death; the cut reads still
  running. The paper's head names each run made before the script's last changes, one by one. The slow cases are
  said as run warm alone; cold with stores slow is NOT measured. README tells the administrator to name the host
  and the port in both addresses, and why (K-3).
- M-12 (confirmed; the careful sides built). A judging folder left is removed under `--store-gone` too, and one
  that cannot be removed fails the run before its row; any real folder of the product's name directly in the
  customer's folder is the product's own, whatever it holds. At the console's stop every engine is closed
  without waiting for a call still running (no wait goes into any act); README says it; what such a call then
  answers is NOT measured. Why the reports on PostgreSQL were slower than in P10.4's run stays not measured, and
  is said so.
- M-13 (L-1 stays; D-17, his to overrule). The stricter side of K-5 for the customer's own calls was measured:
  one read of the directory costs about 0.09 ms beside a call of 0.11 to 0.25 ms on SQLite, and 0.35 ms beside
  4.3 to 4.5 ms on PostgreSQL, on the rig. On a server it would draw on the directory's five connections at
  every line sent; that was NOT measured. L-1 stays as ruled, not the stricter side.
- M-14 (three chosen numbers a measure puts in doubt; D-17, his to overrule). Measured on the rig: with ten or
  more of fifty stores slow the page of all customers read two or three of the fifty; the provider's report,
  whose whole bound equals each customer's own deadline, was cut at five of fifty then; and a report over 200
  customers none slow was never whole on PostgreSQL. Every row said the truth of its customer, and each
  customer's own console was not touched. The numbers stay as chosen (eight late reads, ten seconds, 64
  engines): none is a fault of what a customer's store holds or of who reads it, and a new number chosen without
  a measure would be one more guess. README says the three limits plainly, as limits of the provider's page and
  report at that size. Named and NOT built, for the commander's word: a store that ran late read last on the
  next page; the report's whole bound apart from a customer's deadline; a report made off the request and
  fetched when ready.
- M-15 (the tasks). P10 is in eleven tasks. P10.7 builds M-1 to M-11, each product item with its test red before
  it. After its review the phase is closed here.

## Amendment N (the Table, 2026-12-16) - P10.7 reviewed NEXT; its leavings are P10.8

- N-0 (landed, reviewed). P10.7 landed as c8c1102: M-1 to M-11, each product item's test red on the tree before
  it; the gate green both ways by the builder's word, 1881 on SQLite and 2346 with PostgreSQL. A fresh reviewer
  read it alone: NEXT, no must; nine shoulds, eleven questions; every new number found printed by the script as
  committed; rule 11 found kept. Filed as docs/review/2026-12-16-P10.7.md. Its leavings are one small task,
  P10.8; the phase is closed below as M-15 ruled. GitHub's run waits (ADR-0015 D-0).
- N-1 (S-1). An engine taken out is closed whatever fails after it. In the pass that writes the let-go marks,
  the engines already taken out are closed though a later read of the directory fails; none stays counted as
  closing for the life of the process; the stop closes those closing too.
- N-2 (Q-1; M-4 made whole). M-4 holds on a database server too. M-4's words on no read added are withdrawn for
  this one act: a change of policy reads the customer's row once before anything is judged or written, and is
  refused in the same words where the row is not serving. Its cost was measured: about 0.35 ms beside a judging
  of half a second, once for a change of policy, never for a line sent. Until P10.8 a change of policy on a
  server in the window after a detach is judged and kept in the store being let go.
- N-3 (Q-2). The let-go mark is the console's word that it holds nothing of the store. Where the close of a
  customer's engine failed, this console cannot say so: it writes no let-go mark for that customer while it
  counts an engine of that customer as not closed, and the acts that wait for the mark say that the console is
  to be started again. A console at its start holds nothing. The count stays in memory and names no customer in
  the journal.
- N-4 (Q-7, S-2, S-3; the day's line). The order stays: a customer's day's line is written before its counts can
  be shown, so no reading is shown without its line. The other way round can happen and is said: where the whole
  bound falls between the line's writing and the read's end, the line stands in that customer's own record for a
  reading whose counts the operator was not shown; the next report of that day finds it and writes no second.
  README and the comments say this, and no longer that such a line is undone; the paper says that the script's
  count of lines was not tied to one report, so that the one line more is not shown to be of that report: NOT
  measured. The script keeps its count report by report from now; it is not run again.
- N-5 (S-4, S-5, S-8, S-9, Q-8; the words). README's three limits say what was printed: five of fifty read with
  ten or twenty slow and four with fifty; each number of a report without its day's lines is marked where it
  stands; what the script judged is said (the rows' words; no customer's console was read by it). README names
  as NOT measured the report through the console's own page and tests/measure_report.py not run again. The first
  report of a day is not called the costliest. Added lines are wrapped. The Table has noted P10.6's questions
  file at its head.
- N-6 (S-6, Q-11; M-1's words and reach). A file at the store's path that could not be read is named as not
  read, with the kind of the failure, never as written by another; it is not removed. A file that holds no table
  but holds anything else of a schema is not a file of no table: it is never removed. What lies at the path is
  told to be a real file before it is read; a link is never followed.
- N-7 (S-7). The journal's line at the emptying says what was found, each in its own words: the folder could not
  be listed, or it is not the service's alone.
- N-8 (Q-9). The emptying never removes another console's work in hand. A console empties the installation's
  judging folder only where it holds that folder for itself, by a lock taken without waiting and kept while it
  runs; where another holds it, nothing is emptied and the journal says so. Where the system gives no such lock,
  nothing is emptied and that is said. More than one console on one state stays not supported and NOT measured
  (H).
- N-9 (Q-10). The whole bound is judged on a clock read after the lock is held: no read begins after the bound
  fell, and no read's own deadline is later than the bound.
- N-10 (confirmed). M-1's two moments stand: two acts at once on one customer at the machine are the
  administrator's to keep (K-7), and README says it. The stop is as M-12 left it.
- N-11 (the tasks). P10 is in twelve tasks. P10.8 builds N-1 to N-9, each product item with its test red before
  it; its review is read with the first task of the next phase.

## The closing of phase P10 (the Table, 2026-12-16)

- Built (P10.1 to P10.7). Each customer's store is its own: a file in a folder of its own, or a database of its
  own on a server, made beforehand at the machine; a key for each customer; a directory that holds no customer's
  lines. One command splits an older shared store and keeps the old one renamed. The acts at the machine
  (attach, detach, export, destroy, with `--keys-untied`, `--store-gone`, `--key-lost`) each say what they did
  and what they left. The console opens at most 64 customers' stores, closes none under a running call, and
  writes a let-go mark when it holds nothing of a store. The page of all customers and the provider's report
  read each customer apart, each within its own bound and a whole bound, and say each customer not read in its
  own row. A policy is judged in the customer's own folder or in a closed folder of the installation. A customer
  whose store is older, missing or not serving is not served; the others are.
- Measured. On the rig alone (a virtual machine; Ubuntu 24.04, Python 3.13, PostgreSQL 16, both kinds):
  docs/measurements/2026-12-15-stores.md, made again on 2026-12-16. Three limits stand measured (M-14): the page
  with ten or more of fifty stores slow; the report cut then; the report over 200 customers on PostgreSQL never
  whole (about half read, with its day's lines).
- NOT measured. Anything on a machine of an installation; a partition really mounted, a tablespace, a cluster
  for each customer, PostgreSQL's own log; free space and blocks left after a destroy; the limit on open files
  truly set; a whole database server stopped; a pooler before more than one server; network or TLS to the
  database; more than one console; two acts on one customer at once; more than 200 customers; millions of lines;
  a real agent across a detach and an attach; the report through the console's own page; and what the paper
  names. GitHub's runs: none (ADR-0015 D-0); nothing of P10 is merged.
- Waits for the commander (taken under D-17, his to overrule). A customer's database made at the machine and not
  from the console (against D-20's letter for one act); K-5 not reaching a customer's own calls after a detach
  (L-1, M-13: not the stricter side); the three chosen numbers and their remedies named and not built (M-14);
  the same server told by host and port alone; no standard claimed or quoted; a console for each customer
  reached from the provider's console, not built; and each other choice the amendments mark.

## Note (the Table, 2026-12-16) - P10.8 landed, not yet reviewed

P10.8 (Amendment N, N-1 to N-9) landed as one commit behind the gate green both ways, by the builder's word 1899
tests on SQLite and 2370 with PostgreSQL; no measure was run in it. It is not reviewed: by N-11 its review is
read with P11.1 (ADR-0024), and the builder's ten questions (docs/review/2026-12-16-P10.8-questions.md) are
ruled then. Until then N-1 to N-9 are built and not reviewed.

## Amendment O (the Table, 2026-12-21) - P10.8 reviewed NEXT; its leavings are in P11.2

P10.8 was read by a fresh reviewer with P11.1 (docs/review/2026-12-21-P11.1.md): no must; N-1 to N-9 built to
their letter, and beyond it in two places the builder named (q-1, q-5). Ruled under D-17, the commander's to
overrule:

- O-1 (S-3, q-1, T-7). The lock taken at the first judging that finds or makes the folder is ruled in. What it
  finds is said in the journal, once for the life of the console and not at every judging: another console holds
  the folder; the system gives no such lock; the folder could not be opened. The judging goes on, as built.
  Tested.
- O-2 (S-4, q-7). N-6 reaches a destroy without `--store-gone` on SQLite too: the customer's store path is told
  a real file before anything reads it; a link, a folder or anything else there is refused before anything is
  begun, named, and never followed. No destroy says a store's file was removed where what it removed was a link.
  Tested.
- O-3 (S-5, q-5, T-8). The wider reading of "empty" stays on every road and both kinds, the careful side: a
  database with no table and a view (on a server, a view or a sequence in the default schema) is another's.
  README says what it asks of whoever makes a customer's database at the machine: made empty, from a template
  that puts nothing in the default schema; else the customer is not served and it is said. Tested on PostgreSQL
  by a view and by a sequence, and on the roads of an opening and an attach. NOT measured: a real extension's
  objects.
- O-4 (Q-21; N-3 made whole). An engine opened and closed without being kept (a making finished, a store looked
  at, a store still serving read, a refusal) is closed through the one counting road: a close that fails there
  is said in the journal and counted, and holds back that customer's let-go mark as N-3 rules. Tested on one of
  those roads at least; the others named in the questions file as read.
- O-5 (T-6). N-9 is tested on the branch production takes (the thread's own clock).
- O-6 (W-1 to W-4). Words. Added lines are wrapped. The lock on a folder is said as held by tests on the rig's
  Linux alone and NOT measured on any machine of an installation, on macOS or on a network file system. The 0.35
  ms of N-2 is the paper's read of the directory beside a call; a change of policy with its read is NOT measured
  as a judging, and README says so (N-2's own words are read so). A report's day's line is said as written or
  found.
- O-7 (confirmed as built). q-2 (the lock itself), q-3 (the stop may close twice), q-4 (the count by customer,
  never lowered), q-6 (not read said as not read), q-8, q-9, and q-10: the script does not wait for reads that
  end late.
- O-8. P10's leavings end with P11.2; no task of P10 remains.

## Amendment P (the Table, 2026-12-22) - Amendment O's building reviewed, no must; its leavings are in P12.2

P11.2's part of this ADR (O-1 to O-6) was read by a fresh reviewer (docs/review/2026-12-22-P12.1.md): built to
the letter, no must. Ruled under D-17, the commander's to overrule:

- P-1 (S-1). The test and the taking of the judging folder's lock are under one lock of the console's own: two
  judgings at once in one console never say that another console holds the folder. Tested.
- P-2 (S-4). At the act too, on SQLite, the store's path is told a real file before anything opens it. Tested
  without replacing what opens it.
- P-3 (Q-15). The closes still outside the counting road - in a customer's opening where the form is refused, in
  a making that fails, in a making dropped - go through it.
- P-4 (Q-14). The making reads "empty" as every road does: ruled in. README says its effect on a server: a
  making refused for a database that holds another's leaves its row as being made, and it is made again only
  with a database that is empty.
- P-5 (T-9; a test that failed once). On P12.1's first gate with PostgreSQL one older test failed once and
  passed with nothing changed (tests/test_stores_p102b.py, a pass whose step fails; its timer's second is one).
  The reviewer read it as a race of the test's own, margins of a second or less, and no sign of a fault in the
  product; this is NOT proven. A test that fails by the machine's load is a false alarm that hides a true one
  (rule 4): that test and O-5's second test are made to rest on events the test itself gives - its own clock, a
  gate it opens - and not on a margin of time, holding all they held; each change named in the questions file.
- P-6 (Q-13; named, stays). A link above the store's path, in the installation's own folders, is outside O-2's
  letter and stays so: those folders are the installation's private ones.

## Amendment Q (the Table, 2026-12-22) - Amendment P's building reviewed, whole; two leavings in P12.3

P-1 to P-5 were read by a fresh reviewer (docs/review/2026-12-22-P12.2.md) and found whole; the two tests of P-5
hold all they held, on the test's own clock. Ruled under D-17, the commander's to overrule:

- Q-1 (the builder's q-16). The third test that rests on seconds of the real clock (the provider's report with
  one slow customer) is made to rest on the test's own clock as P-5 rules, holding all it held.
- Q-2 (the reviewer's Q-18; P-2 made whole). On a destroy on SQLite nothing opens the customer's store by its
  path without its own look that a real file lies there: the run's begun line and the reading of the accounts'
  names too. Tested.

## Amendment R (the Table, 2026-12-22) - Amendment Q's building reviewed, whole; two leavings in P12.4

Q-1 and Q-2 were read by a fresh reviewer (docs/review/2026-12-22-P12.3.md) and found whole. Ruled under D-17,
the commander's to overrule:

- R-1 (S-5). A look at the store's path that fails otherwise than "not there" is a refusal of the run, said in
  words, never a traceback; where the run's begun line was written, its closing line is written. Tested.
- R-2 (T-6, W-3). The test of the provider's report with one slow customer rests on the order the directory
  gives its customers: said in the test, or made not to rest on it. README's two sentences on the looks of a
  destroy are made one.

## Note (the Table, 2026-12-23) - a third test that rests on real seconds failed once

On P12.4's first gate with PostgreSQL one older test failed once and passed three times alone and in the second
run, on the same tree (tests/test_stores_p102c.py, a slow store owed a line does not hold another customer's
silences; its timer's deadline is one second of the real clock). The builder read the run's log as a stall of
the machine; this is NOT proven. It is of the kind P-5 and Q-1 ruled: it is to be made to rest on the test's own
clock in the next task of leavings, with any other test found that sets the timer to real seconds.

## Amendment S (the Table, 2026-12-23) - no test rests on real seconds

Three times an older test that sets a deadline in seconds of the real clock failed once on the gate with
PostgreSQL and passed unchanged (P-5, Q-1, and this day's note). Ruled under D-17:

- S-1. tests/test_stores_p102c.py (a slow store owed a line) is made to rest on the test's own clock as P-5
  rules, holding all it held. Every other test that sets the server's timer, a deadline or a bound in real
  seconds and asserts on what happened within them is found by one search and either mended the same way or
  named in the questions file with why it cannot fail by the machine's load.

## Amendment T (the Table, 2026-12-23) - S-1's building reviewed: no test weakened, exactness lost in some

S-1 was read by a fresh reviewer (docs/review/2026-12-23-P13.2.md): no test was found that passes with its
product behaviour removed; in eight files a bound that is kept, but late, now passes. Ruled under D-17:

- T-1. Where a test's purpose is the bound itself - a deadline kept, a call that does not wait for another - it
  holds that bound on the test's own clock, read by the product, and not by a stand of two minutes. An assert
  that cannot fail (a gate only the test opens, asked whether it is open) is taken out or made into one that
  can.
- T-2 (named, stays). Tests that run on the product's own default deadlines without setting them are left on the
  real clock: ten seconds for a call, two for a page. None has failed; each is named in the questions file.
