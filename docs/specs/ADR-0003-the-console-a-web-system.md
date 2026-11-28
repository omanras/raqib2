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

## Amendment B (the Table, 2026-11-28) - P1.2b reviewed (NEXT, twenty findings): the rulings

The packet is docs/review/2026-11-28-P1.2b.md. Found by the Table before the review, in a browser: under the
referrer policy first chosen no sign-in was taken at all; fixed, and held by a test. The fixes below and those
of ADR-0002 Amendment A are one task, before the merge.

- B-1 (an attempt is counted before it is judged; findings 1, 3, 18). Every attempt to sign in is counted in the
  same step that reads its wait, before its password is looked at; attempts made at once cannot all pass. The
  counts are the store's, in one table of the installation that holds digests alone - of the source address, and
  of the organisation and account names as typed - so an organisation that exists and one that does not cost the
  same reads and the same write, and a test compares the calls. The table is bounded: rows older than the
  longest wait are swept when one is written.
- B-2 (slowing never locks an owner out; finding 2). The wait that grows long is the source's. The wait by
  account across all sources never passes five seconds, so nobody outside can keep an account shut.
- B-3 (behind the organisation's own proxy; finding 4, the builder's Q2). `server run --origin URL` says the
  https address a browser sees. Given, the console listens on loopback alone, compares a post's Origin to it,
  sets its cookies as under a certificate and sends the transport header; the source address is the last entry
  of the forwarded-for header, and only then. Not given, no forwarded header is read at all. Tested in process;
  the documents say it was not measured behind a real proxy.
- B-4 (alarms beyond the page shown; finding 5, Q3). The Fleet's first lines say, by reads of their own that are
  counts, how many endpoints of the organisation are silent and how many hold a break, whatever page is shown; a
  mark of a break is kept with the endpoint when a line is taken. The Record's page checks the entries it shows
  and says so in its words; a jump in their numbers is shown as a break, never as a fault (finding 11).
- B-5 (what a finding is; finding 6). The Findings page holds every kind that carries an alarm: the engine's
  findings and a hole in capture alike (CLAUDE.md rule 4). The list is one tuple with this ruling beside it.
- B-6 (the console's own log; finding 7). `serve` gives the console's logger its handler; a test reads what
  serve sets and does not lean on the test's own handler.
- B-7 (giving a role before the second factor exists; finding 8). Adding an account asks the administrator's own
  password again in the same form, until the second factor takes that place; every such act is in the record, as
  built.
- B-8 (the password's digest; findings 9, 10). scrypt at N = 2^17, r = 8, p = 1, at most two digests worked at
  once and the rest waiting their turn; a name not known costs what the account's own stored kind would cost. On
  the first-run page the code is checked, and the source counted, before any digest is made.
- B-9 (the installation's methods; finding 12). Making the store and its organisation is the command's, not the
  web layer's; the test walks every call of a store method in the web layer, by whatever name.
- B-10 (sessions; findings 15, 16, 17). A sign-in ends the browser's earlier session; ended rows of the account
  are swept at its sign-in; an account holds at most ten sessions, the oldest ended first. A test changes a role
  and removes an account under a live session. A page's words of success follow from the act just done, never
  from the address alone. `serve` itself refuses an address beyond loopback without a certificate.
- B-11 (the store off the loop; finding 19). No call of the store runs on the event loop.
- B-12 (tests; findings 13, 14, 20). As the packet says: a stored entry of the record changed and a link broken
  at a page's edge; markup and a quote in an endpoint's name, an organisation's name, an account's name and the
  blind list; the bounds of a body and of its fields; two takers of the first run at once.
- B-13 (taken as built, and recorded). The kind column. Organisations' names are unique in the installation, on
  a digest of the name as ADR-0002 A-3 rules for every name a person chooses. httpx stays as pinned. Until the
  ingest passes a beat every endpoint is judged by sixty seconds: for the ingest task.

## Amendment C (the Table, 2026-11-28) - the sign-in page and the organisation (the commander's word from the field)

On the real machine the commander was kept out by an organisation's name not typed exactly, and asked that it be
chosen, not typed.

- C-1 (one organisation is asked nothing). Where the installation holds one organisation alone, the sign-in page
  does not ask for it (D-2: a single organisation sees no tenancy at all). The question "is there one alone, and
  which" is one more named method of the installation's list, which the web layer may call. The answer for a
  name or a password not right stays one answer, at one cost.
- C-2 (several organisations). The page asks, as before. It is filled from an address of the organisation's own
  (`/sign-in?organisation=NAME`, to be kept as a bookmark) and from what the browser last signed in with (a
  cookie that holds the name alone). No list of organisations is shown to one who is not signed in: it would
  tell every visitor who a provider's customers are (CLAUDE.md rule 11). The commander asked for a choice on the
  page; whether a provider's installation may show such a list is open decision O-8.
