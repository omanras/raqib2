# ADR-0020 - a program reads the console: tokens to read, and the API they read

The Table, 2026-12-08. Decisions D-1, D-2, D-10, D-11, D-12, D-17, D-19, D-20, D-21, D-22;
CLAUDE.md rules 3, 4, 6, 8, 10, 11; docs/ROADMAP.md Phase 4; docs/THREAT_MODEL.md T-6, T-7, T-13, T-18, T-21;
ADR-0003, ADR-0008, ADR-0016, ADR-0017, ADR-0018, ADR-0019; O-11.

## Context

Today a person reads the console in a browser, and lines leave by the output (ADR-0011, ADR-0019). An
organisation's own tools - a SIEM's puller, a script, a ticketing system - cannot ask the console anything. The
threat model already says what a token must be (T-18) and that making one is an act of T-7's guarded list. The
endpoints' API under /api/v1/ is another door, bound by an endpoint's credential, and stays as it is. This task
is reading alone: no token writes, acts or changes anything (D-1). Writing by a program is later, and its own.

## Decisions (each under D-17, the commander's to overrule)

- 1 (who makes a token). An organisation's administrator alone, on the Settings page (D-20), by a guarded act:
  the password again, and the code where the second factor is on (T-7). An analyst, an auditor and a provider's
  operator make none - an operator entered as administrator neither (decision 2). The making is a line of the
  tenant's record: who, the token's name, its id, its end, what it may read. Never the token.
- 2 (the provider's operator). No token of the provider's, across customers or inside one, in this task. A
  token would be a lasting door into a customer that no entry opened and no entry line names (ADR-0008
  decision 5). The provider's report (D-22) is read on its page as now. Said, and later if ruled.
- 3 (what a token is bound to). One tenant, always, fixed at its making. One role, "reader": below the auditor,
  never above (decision 9). A name of plain characters, 1 to 64, one among the tenant's live tokens. An end:
  90 days by default, 366 at the longest; never none. A list of what it may read, of the fixed kinds of
  decision 6. At most 20 live tokens a tenant; the 21st is refused in words.
- 4 (how it is kept). The token is `raqib2-read.TENANT.ID.SECRET`: the secret is 32 random bytes. The store
  keeps the id and the SHA-256 digest of the secret alone (its entropy needs no slow digest, as an enrolment
  token's does not). It is shown once, on the answer of its making, under no-store, and never again: not on a
  page, in a log, the record, an error, a finding or an export. A token lost is ended and made anew. Compared
  in constant time, after the same calls whether the tenant, the id or the secret was wrong.
- 5 (how it ends). At its end date; by an administrator on the page, at once, a line of the record (not guarded:
  ending makes nothing weaker). An ended token is kept as a row, ended, so its lines still name it; its id is
  never given again. The page lists the live and the ended of the last 90 days.
- 6 (what it reads; fixed kinds). Each kind is a fixed list of fields in the code; nothing else is ever given.
  (a) "alarms": the kept lines with an alarm - order, endpoint, kind, server's time, engine's time, rule, level,
  techniques as declared, program, summary, broken or not, what was not read (ADR-0016 decision 1).
  (b) the kept line itself as text is given to no token in this task: a command and a secret in it would
  leave by it (O-7, T-11); a case's export gives it, by a person. (c) "findings": the server's own findings,
  by kind, endpoint, order and time. (d) "endpoints": the fleet - name, group, last heard by the server's
  clock, silent or not, what it says it cannot see, engine's version, policy in force; and the server's own
  sight - the timer's last pass, its blind times. (e) "timeline": one endpoint's, as ADR-0016 decision 2 and
  A-1. (f) "cases": number, name, state, who and when made and closed, items by key, notes. (g) "reports": the
  six of ADR-0018 decision 2 as counts, by the tenant's zone. A kind not given answers the fixed word for it.
- 7 (a token is not a session). A token is read from the Authorization header alone, as `Bearer`, and only on
  the reading API's prefix (decision 10). It never opens a page: the pages never read that header. A session's
  cookie never answers the API: the API never reads a cookie. A token in an address - a query, a path - is
  refused as an address the API does not take, and is never said back. An endpoint's credential, or an
  enrolment token, on the reading API gets the one refused answer; a reading token on /api/v1/ the same.
- 8 (one tenant first). The tenant comes from the token alone, bound in one function, as a page's is from its
  session: never from an address, a header or a body. Every read takes it first; no read joins, unions or
  counts across tenants (D-2, D-10). An order number, a case or an endpoint of another tenant is answered as
  one not held, in the same words and at the same cost. The tests use two tenants with the same names, rules,
  programs, order numbers and cases, and hold one's answers the same before and after the other is filled.
- 9 (what it shows of people). What an auditor sees on the pages, and less: not the administrators' record -
  it holds who read whom and is already sent as written by the output (ADR-0019 decision 6) - not the accounts,
  not sessions, not tokens, not enrolment tokens, not the output's settings, not a protected place's label
  (T-15), not a person's tree. Report (e), the record's acts as counts with whether its chain is whole, is read.
- 10 (the shape). The prefix `/api/read/v1/`, fixed; a later shape is a new number, the old kept until ruled.
  `GET /api/read/v1/{kind}/{number}` for one thing; `POST /api/read/v1/{kind}` with a JSON body for a list, so
  that a filter - an endpoint's name, words searched - travels in a body and never in an address (ADR-0016
  A-8). POST here writes nothing. Each list takes only the fixed filters of ADR-0016 decision 3 that fit its
  kind, each a bound parameter; no field's name, operator or expression comes from the caller, and nothing of
  the caller reaches the database's own language. A key not known, a value that does not fit, a body past
  64 KiB is refused in words and not said back. GET with a body, HEAD, OPTIONS and every other method: 405.
- 11 (pages and bounds). A list gives at most 200 rows and a `next`: a seal as ADR-0016 decision 5 makes it -
  of the token's id, the tenant, the query's digest and where it reads from - by the console's own key, ending
  an hour after the opening; a seal of another token or tenant, or past its hour, is refused as not good. A
  restart of the server voids every seal, said in README. A span is at most 31 days (7 for a timeline), the
  database asked at most 10,000 rows, and a list that met its bound says so and how far it read. Reports keep
  ADR-0018's bounds and its makings' bounds of A-6: the tenant's two at once, the server's own.
- 12 (times, zones, and what was not seen). Every time is the console's one form, UTC, ASCII digits (ADR-0016
  A-2); a time given in another form is refused. Where a day is meant - a report's - the tenant's zone and the
  day its week begins are fields of the answer (D-21). "Not read", "not seen", "declared none", "at least", a
  blind time and a silence are values of their own, never null, nought or empty; a count over a time not wholly
  seen carries that time (ADR-0018 decision 4). An empty list says over what it read and what was not seen.
- 13 (one form of error). `{"error": WORD, "say": WORDS}`, both fixed in the words module, ASCII, with the
  status: 400 a value, 401 the one answer for any token not good, 403 a kind not given to this token, 404 not
  held, 405, 413, 429 with Retry-After, 503 busy. No error names a tenant, an id, a value sent, or whether a
  thing exists elsewhere; a fault of the store is 500 with one word, logged without the tenant's data.
- 14 (bounds on asking). A token: 2 requests at once, 60 a minute, 1,000 an hour. A tenant's tokens together:
  4 at once, 240 a minute. The server: a bound of its own, whose refusal says busy and nothing of whom. Past a
  bound: 429 and the seconds to wait; nothing read, nothing written. Numbers are the code's, named once.
- 15 (failures, and silence). A token not good is slowed by source as the endpoints' API's A-1 is, counted in
  the process by source and in the store by token where its id is the tenant's. Past 20 failures of one id in
  an hour, a finding of the server's with an alarm: a token of this tenant was tried with a secret not right -
  never the secret or the address. A token not used for 30 days is said on the page as not used. And every
  making asks for the token's longest quiet - "reads at least every N hours" - or the stated choice that no
  reader is expected at set times, shown on the page ever after; past a quiet given, a finding with an alarm
  that the reader stopped reading (rule 4).
- 16 (the record). A token made, ended, ended by its date: a line each. Readings: one line per token per clock
  hour, written before the hour's first answer - the token, the kind first read, and the hour before's counts
  of requests, rows and refusals. Never a line per request, never the rows or the words searched for. Where the
  line cannot be written, the reading is refused (ADR-0016 A-7). The hour's counts are a row of the token's.
- 17 (transport). The console's own TLS as now (D-19, ADR-0013): without a certificate the console listens on
  the loopback alone, and so the API. No cross-origin reading: no Access-Control header is ever sent, and a
  request carrying an Origin header is refused - a browser never reads this API. Every answer carries the
  console's headers, `Cache-Control: no-store` among them, and `application/json; charset=utf-8`; no answer
  can be kept by a shared cache. No redirect is answered.
- 18 (the page in Settings). Make: the name, the end, the kinds, the longest quiet; the token shown once with
  words to keep it now. Seen: name, id, maker, made, end, kinds, last used (the time alone), the hours' counts,
  failures, state. From where is not kept: it would hold an address of the organisation's network in the store
  and its copies; the record and the failure finding say when, not from where. End: one button, at once.
- 19 (the store's eleventh form). Two tables, tenant first: the tokens (id, digest, name, maker, made, end,
  kinds, longest quiet, ended and by whom, last used, failures of the hour) and the hours' counts. Moved to by
  `raqib2 server upgrade-store` alone, which says the step. The copy carries every token as ended - its name
  and id, so that the record's lines still name it, and no digest: no token opens a copy, as no session and no
  enrolment token does. The copy says so, and a token is made anew there.
- 20 (not in this task). Writing by a token, any act; webhooks; single sign-on; signing each request (O-11 -
  this API rides TLS and a bearer token, said in README as T-18's "left"); a token of the provider's; a client
  library; an OpenAPI file. A hand-written description in README is in: each kind, its fields and their types,
  the filters, the errors' words, the bounds - held to the code's own lists by a test.
- 21 (measured, and not). Measured here on SQLite and PostgreSQL: a client of the standard library over TLS on
  the loopback, to a console with a certificate made for the test; two tenants alike; every kind, filter, page,
  seal, bound, error and refusal; the record's lines by the hour; the time of a list of 200 at about a hundred
  thousand kept lines. Not measured: a real SIEM's puller or a ticketing system; a proxy before the console;
  many tokens reading beside heavy taking-in; millions of rows; clients of other languages.

## For the builder

Files likely touched: raqib2/server/web.py (Settings' tokens, the guard's prefix, no cookie on the API);
a new raqib2/server/reading.py (the API: bind, kinds, filters, seal, errors, bounds); store.py (eleventh form,
tokens and hours, tenant-first walk); copy.py; words.py; cli.py (the step's words); templates/settings;
README.md; tests/test_reading_*.py.

The tests' main claims (each fails if false):
- A token works on its own tenant alone; the same order number of the other tenant is 404, same words and calls.
- No query parameter, header or body field changes the tenant read.
- The token's secret is in no log line, record line, error, page after its making, finding or copy.
- The store holds no secret: a full read of the database cannot open the API.
- A session's cookie on the API is 401; a token on any page is led to sign-in; a token in a query is refused.
- An endpoint's credential and an enrolment token on the API are the one 401; a read token on /api/v1/ too.
- No route of the API writes: every table but the hours' counts and the record is byte-equal before and after.
- An ended token and a token past its end are 401 at once; the 21st live token is refused.
- A kind not given is 403; no kind gives the kept line whole; the record, accounts and tokens are never
  readable.
- Every list stops at 200 with a seal; a seal of another token, tenant or hour is refused; a restart voids it.
- A filter's value never reaches SQL text (a value with quotes and wildcards is matched as itself or refused).
- Not read, not seen and blind times come as their words, never null or nought; a report says its zone.
- 61 requests in a minute give 429 with Retry-After; nothing written for the refused one.
- 21 failures of one id in an hour make one finding with an alarm, holding no secret and no address.
- A making without a quiet or the stated choice is refused; a quiet passed makes a finding; one reading per
  token per hour makes exactly one record line.
- A request with an Origin header is refused; no answer has an Access-Control header; every answer is no-store.
- The eleventh form moved from the tenth equals one made fresh; a copy holds every token ended and no digest.
- README's table of kinds and fields equals the code's lists.

## Ruled on the draft's open choices (the Table, under D-17)

- The prefix `/api/read/v1/`, beside the endpoints' own, each refusing the other's token (decisions 7, 10).
- Lists by POST with a body: a filter is never in an address (decision 10). Not the custom of such APIs; said in
  README.
- The kept line whole is given to no token (decision 6): the more careful side; the commander's to overrule.
- From where a token was used is not kept (decision 18). It would help to see a token stolen; the store would
  then hold addresses of the organisation's own network in every copy. The commander's to overrule.
- A longest quiet is asked at every making, or its absence chosen in words (decision 15, rule 4).
- A copy holds no token that works (decision 19).

## Amendment A (the Table, 2026-12-09) - P7.1 reviewed: REDO, two findings that must be fixed; ruled

The packet is docs/review/2026-12-09-P7.1.md; the builder's questions are
docs/review/2026-12-08-P7.1-questions.md. P7.1 landed as d2ce51f: the gate green both ways (1530 on SQLite, 1742
on PostgreSQL); GitHub is not running (ADR-0015 D-0). Ruled under D-17; each is the commander's to overrule.
P7.1b fixes what follows; its fixes are read with the next task's review.

- A-1 (F-1, must: a store's fault is never the asker's). On the timeline as on every kind, a fault of the store
  is 500 `failed`, logged by its kind alone; only what the reading API judged itself is a 400. A test has the
  store fail under the timeline, with a seal and without, and reads 500 and the log's one line.
- A-2 (F-2, must; Q-3: every wrong try of a held id is counted). A try of an id the tenant holds with a secret
  not right counts toward that id's hour whatever the source's wait: it is counted before the wait answers. One
  source that keeps trying one id makes decision 15's finding, and a test from one source alone goes red
  otherwise. The finding stays one per id per hour; a try of an ended token's right secret is not counted, as
  built.
- A-3 (F-3). Each failure of a source is counted once under tries at the same time: the count is read and
  written under one hold of the lock, the store's write outside it. A map of sources at its most sheds its
  oldest, never all; the endpoints' own map (api.py) the same, by a test of each.
- A-4 (F-4: a slow body holds no seat). The body is read whole before any seat at once is taken, and within ten
  seconds, or the request is refused with 408 and the word `slow`, added to decision 13's list and to README's.
  A seat is held across the store's work alone. A test sends a body slowly and reads the refusal and every seat
  free.
- A-5 (F-5: what was wrong is not told by the store's work). Before a secret is known right, binding reads and
  does not write a tenant's row. A tenant not held, and an id not held in a tenant held, cost the same reads.
  The one difference left is A-2's count of a held id's wrong try: an id is not a secret (it is on the page and
  in the record), and it is said in README as what remains. The times of the three are taken in
  tests/measure_reading.py on both databases and said.
- A-6 (F-6: a token's last hour reaches the record). The line that ends a token - by a person, by its date -
  carries the counts of its hours not yet written; and the timer writes any hour that is over and not written,
  so a reader that stopped has its last hour too. Tests hold the three.
- A-7 (F-7, F-8, F-14: the tests). Tests that can go red for: the token's 2 at once and 1,000 an hour, the
  tenant's 4 at once and 240 a minute, the server's busy; an operator entered as administrator refused making;
  the second factor's code asked at making; the role check of the act itself, reached; `not used for 30 days` on
  the page; live and ended of the last 90 days listed; a list that met its bound saying so; no table holding
  from where a token was used; the 21st token refused by the page's words; nought as well as null never standing
  for not read. The kept line is looked for in the answer's own bytes. README's table holds the types and the
  filters' forms, and the code's bounds are one named list the test reads, so a bound added to the code and not
  to README is caught.
- A-8 (F-9: words of their own). A value not held is given by its field's own fixed word - an engine version not
  said, a case not closed, a policy held - listed in the code and in README; no one word for all. An empty list
  stays an empty list: it says none.
- A-9 (F-10, F-11, Q-9). The Settings page says when there are more tokens than it lists. The timeline's seal
  carries each source's last time, so a clock's jump across a page's edge is judged as within a page. The API's
  timeline differing from the page's (silences as findings, a cursor per source) is confirmed and said in
  README.
- A-10 (F-12, F-13). A case read by its number counts its items as rows. Rows are counted before the answer
  leaves; where the count cannot be written the answer is 500 `failed`: no answer leaves uncounted. README says
  that a token may be told `busy` for the server's own bound held by others, and that the bounds by minute and
  hour are by the clock's minute and hour, so twice a minute's bound can pass across its edge (Q-11).
- A-11 (the builder's questions). Q-1, Q-2, Q-4 to Q-7, Q-10, Q-12: confirmed as built. Q-8: confirmed - ending
  weakens nothing and the record names who ended; both the operator's ending and who sees the list are held by
  tests. Q-13: `raqib2 server upgrade-store` and the putting-in of a copy end by asking the database to read its
  statistics, said in their words where it failed; README says to leave the database's own keeping of statistics
  on; the times are taken again with statistics in place. Q-14: the installation's record line is written after
  the customers' daily lines and only where the report was shown; a customer's line written before a fault
  stands, for that customer's data was read - README says so; a test faults partway across two customers. Q-15:
  the hours' counts are kept until retention is ruled (ADR-0016 decision 8, the commander's word); said in
  README.
- A-12 (part two: the fixes of P6.2b). G-1: where no line of a batch was taken, nothing is set aside and no mark
  moves, whatever ended the sending. G-2: a test holds the batch of which no line is taken, and can tell the old
  code from the new. G-3: a sequence past the range is named as not read and counted; a value cut at its own
  bound and again at the line's is counted once. G-4: no step is made - P6.2 was never merged or given a number,
  so no store of the tenth form without `counted_since` exists outside the tests; said here. G-5: a secret is
  looked for in an answer as given and with its JSON escapes unmade. G-6: README says that a trial asked before
  a change goes, once the change is told, to the new destination. Tests are added for a collector's address
  changed without its token, the counts beginning again at a change of form, and a change of trust told first.

## Amendment B (the Table, 2026-12-14) - P7.1b landed

- B-0 (what was read). P7.1b landed as ba245eb: the gate green both ways (1549 on SQLite, 1777 on PostgreSQL;
  the engine's own 4864 passed, 112 skipped). GitHub was tried on 2026-12-14 and still starts no job (ADR-0015
  D-0): its reading of this branch waits.
- B-1 (what the next reviewer reads of P7.1b). A store's fault on the timeline answered as failed; every wrong
  try of a held id counted before the source's wait; no failure lost at the same time and a full map shedding
  its oldest; the body whole within its time before any seat; binding that reads and does not write; a token's
  last hour in the record at its end and by the timer; a value not held by its field's own word; the seal
  carrying each run's last time; no answer uncounted; statistics asked at the end of a move and of a copy put
  in; the installation's line after the daily lines; and of P6.2b, nothing set aside where no line was taken,
  and the secret looked for with its escapes unmade.
- B-2 (the builder's questions). Q-1: confirmed - the one statement written by hand, asking the database to read
  its statistics, by the database's kind, fixed text with no value in it, is the stated exception to ADR-0002
  decision 1; the store's test allows that one alone. Q-2: confirmed - a report whose making failed writes its
  line of the fault and no line of customers read. Q-3: confirmed, with one thing asked of the next task: where
  a seal dropped runs past its bound, the answer says by a value of its own that a jump across the edge was not
  judged for them. Q-4: confirmed - no step for `said`, for P7.1 was never merged or given a number. Q-5:
  confirmed.
