# ADR-0003 - the console, a web system

Status: ruled by the Table, 2026-11-28, for the task P1.2. It follows D-8 (the console is a web system),
docs/ARCHITECTURE.md ("The server") and docs/THREAT_MODEL.md T-7, T-9 and T-18. It rests on the store of
ADR-0002 and adds to it only through the store.

## Measured before ruling (rule 7)

In the Table's own environment (Linux): starlette 1.10.0, Jinja2 3.1.6, uvicorn 0.54.0, itsdangerous 2.2.0,
python-multipart 0.0.34 and httpx 0.29.0 installed from the package index beside the store's own. Nothing of the
console was run before this ruling.

## Decisions

### 1. What it is built from.

`raqib2/server/web.py` and its templates: Starlette for the requests, Jinja2 for the pages with escaping on for
every value, uvicorn to serve. Each at one exact version in the `server` extra. Pages are made on the server; no
page needs a script to be read or used, and none loads anything from another site. FOR: T-18 - text an AI agent
chose is shown as text; few parts to trust (T-14).

### 2. Where it listens.

`raqib2 server run --db URL [--listen ADDRESS:PORT] [--cert FILE --key FILE]`. With no certificate it listens on
the loopback address alone and says so in one line; asked for any other address without a certificate it refuses
to start. FOR: T-9, "the console speaks HTTPS only" - plain HTTP exists only where nobody else can reach it
(behind the organisation's own proxy, or a person at the server).

### 3. The first run (T-9).

`raqib2 server init --db URL` makes the store and prints a one-time code, once; the store keeps only its digest.
While no administrator exists every page leads to the first-run page, which asks that code, the organisation's
name (the first tenant) and the first administrator's name and password. It works once: after it the page is
gone and the code is void. There is no default account and no default password anywhere.

### 4. Accounts and sessions (T-18).

An account belongs to one tenant and has one role: administrator, analyst or auditor (ARCHITECTURE). A password
is kept as a salted scrypt digest by the standard library, never the password; sign-in is slowed after failures,
by account and by source. A session is a row in the store, named by a random value in a cookie the browser sends
only to this site over this scheme and hides from scripts; it ends after a set time without use and at sign-out.
Every request that changes anything carries a value tied to its session, and is refused without it. The second
factor of T-7 is NOT in this task: the sign-in page and the documents say so until it is built, and the acts it
would guard are not in this task either.

### 5. The pages of this task.

The fleet: every endpoint of the tenant with when the server last heard it, by the server's clock, and whether
it is silent (not heard for two of its own heartbeats, or never) - silence is shown as an alarm, never as a
blank (rule 4). One endpoint: what it said of itself, what it cannot see, and its events in order with the
server's time of receipt beside each and every break of a chain shown as a break. Findings: the tenant's events
that carry a finding, newest first, each leading to its endpoint. The administrators' record, with whether its
chain is whole. Every page says at its top which organisation it shows and who is signed in. An auditor reads
all of these and changes nothing; an analyst the same in this task; an administrator may also add an account.

### 6. Tenancy in the web layer.

A request is bound to its session's tenant in one function, and every call to the store passes that tenant; the
web layer never calls the store's provider method, nor the methods the copy alone uses. A test asks every page
as a second tenant's administrator and finds nothing of the first tenant in any answer, and asks every page with
no session and is led to sign-in.

### 7. What every answer carries.

Headers that forbid framing by another site, guessing of content types and loading from elsewhere; an error page
that says a number and no detail of the fault; nothing of one tenant in any log line while serving another (rule
11); no secret in a log.

### 8. Its look.

A console a tired analyst reads at night: plain, dense where the data is, calm elsewhere; one stylesheet of our
own, served by the console; light and dark by the browser's own setting; every state said in words beside any
colour. All the console's own words live in one module, so that an Arabic face of it can be added without
touching a page's logic.

## Not in this task

Enrolment and the agents' calls (the next task); the second factor; policies, cases, collections, outputs;
single sign-on; API tokens; an Arabic face. The store gains the tables this task needs - accounts, sessions, the
first-run code, sign-in failures - through ADR-0002's own rules: the tenant first, and the walk of every method
extended.

## Amendment A (the Table, 2026-11-28) - the first builder stopped (P1.2): the rulings

The builder's questions are docs/review/2026-11-28-P1.2-questions.md on its branch. It stopped rightly: the
scope named too little, and two sentences of this ADR could not both be held with ADR-0002's tenant-first rule.

- A-1 (the stop; Q1, Q2). The task's scope is the whole of raqib2/ and tests/, and pyproject.toml. A test that
  counts the store's tables reads the count from the store, not from a number written down. Nothing of the store
  is released: its new tables join schema version 1, and no step is written.
- A-2 (the installation's own questions; Q4, decision 3). A short, named list of the store's methods asks of the
  installation and not of a tenant: the provider's list of tenants, adding a tenant, finding a tenant by its
  name, and whether the first run is still open (with taking its code). They are one list in the store, and the
  walk's test holds that every other method takes the tenant first. The web layer may call the last two, and
  never the provider's list.
- A-3 (signing in; Q5 to Q8). `server init` asks a name for the organisation (the first tenant) and prints the
  one-time code. The sign-in page asks the organisation's name, the account's name and the password; a name not
  known and a password not right are answered with the same words and the same slowing. The cookie holds the
  tenant's id and a random value, the store holds only the value's digest. Pages before a session carry a value
  of their own against forged posts. Failures are counted in the store by tenant and account, and in the process
  by source address for every attempt, a known organisation or not.
- A-4 (the copy; Q3). Accounts are copied with their tenant. Sessions, sign-in failures and a first-run code are
  not, and the copy says so in a line.
- A-5 (silence, and reads with a bound; Q9, Q10). The store keeps with each endpoint the beat it last said (60
  seconds where it never said one), written when it is heard. An endpoint is silent when it was last heard more
  than three beats ago, and the Fleet page says since when. The reads the pages use take a bound and can run
  newest first; no page reads all a tenant holds.
- A-6 (the documents; Q11, decision 4). The sign-in page says the second factor is not built. The documents'
  line is the Table's, written at the merge.
