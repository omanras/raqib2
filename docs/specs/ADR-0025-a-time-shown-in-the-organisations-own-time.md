# ADR-0025 - a time shown in the organisation's own time

The Table, 2026-12-21. Decisions D-2, D-17, D-20, D-21; CLAUDE.md rules 4, 7, 8, 11; ADR-0018 decision 11
("Other pages in the organisation's time: not in this task, said"); ADR-0016, ADR-0017, ADR-0019, ADR-0020,
ADR-0023.

## Status

Accepted by the Table under D-17; every decision is the commander's to overrule. Named as his first: decision 6
(a time typed by a person is still read as UTC unless it carries its own offset). Built as P12.1. Nothing here
is measured yet.

## Context

The commander asked for the organisation's own time (D-21). ADR-0018 gave each organisation a zone and the day
its week begins, set at the installation and in Settings, and cut the reports by it; every other page still
shows a time as it is kept, in UTC. Read in the code, nothing run: the templates print kept times as they are
(some forty places); the forms of the timeline and the search ask a time "UTC, as 2026-11-28T10:00:00.000Z"; the
store gives `tenant_time` and `provider_time`. An analyst reads a page in one time and a report in another. This
task shows every time on a page in the organisation's own time and changes nothing that is kept or that leaves.

## Decisions

- 1 (what does not change). Every time kept, chained, sent, exported or logged stays as it is today, in UTC and
  in its kept form: the store's rows, the record's lines and digests, the outputs in each form, the API and the
  reading tokens' answers, a case's export and its manifest, the report files, the journal. No store's form
  changes; no table, no column. Only what a page of the console shows to a person changes.
- 2 (one way of showing). One function makes the shown form of a kept time: the same instant in a zone, written
  as the day, the time to the second and the zone's offset from UTC at that instant, always with the offset (as
  2026-11-28 14:00:00 +04:00). The kept form stands beside it in the page's own markup (the `time` element's
  `datetime`), so the kept instant is always on the page.
- 3 (which zone). A seated account of an organisation, and an operator entered into it: that organisation's own
  zone. The provider's own pages (its page of customers, its record, its reports' pages): the provider's own
  time. A page with no seat (signing in, the first run, a fault): UTC. The zone is read once in a request, from
  the seat's own tenant alone (rule 11); a zone that cannot be read or is not known to the server shows the page
  in UTC and says so on the page (rule 4), never a guessed zone.
- 4 (every time, by one filter). Every place a template prints a kept time goes through that one way. A test
  walks the templates and fails where a kept time is printed without it. A value that is not a kept time (empty,
  never, a count of seconds, "ago") is shown as today; a kept time that cannot be read is shown as it is kept,
  marked, never guessed.
- 5 (said on the page). Every page that shows a time says once, in the same place on each, which zone its times
  are shown in and that they are kept and sent in UTC.
- 6 (a time a person types). The forms that ask a time (the timeline's and the search's span, and any other
  found) read it as today, in UTC, and also take a time that carries its own offset (as
  2026-11-28T14:00:00+04:00), which is turned to the instant it names. A time with no zone and no Z is refused
  as today, never read as the organisation's: a span read an hour wrong hides evidence. The form's words say
  both ways and show the organisation's present offset as an example.
- 7 (a day the clocks change). The offset is in every shown time, so two instants an hour apart never show as
  the same text. Tested on a zone and a day where the clocks go back.
- 8 (downloads). A file a page gives (a case's export, a report's file, an installer's script) is what leaves:
  unchanged (decision 1). Reports stay cut by the zone as ADR-0018 rules.
- 9 (tests). On SQLite and PostgreSQL: each page that shows a time shows it in the organisation's zone with its
  offset and holds the kept form beside it; a zone changed in Settings shows on the next page; two organisations
  of two zones each see their own (rule 11); the provider's pages; a page with no seat; an operator entered; a
  zone not known; the clocks' change; a typed time with an offset, with Z, and with neither; and that what
  leaves is the same bytes under two zones - an output's line in each form, an API answer, a case's export, the
  record's digests. README says what is shown, what is typed and what never changes.
- 10 (not built, named). A zone of each person's own (it needs a column); the browser's zone (it would make the
  page depend on a script and on the reader's machine); times in the endpoint's own zone; a twelve-hour clock or
  a date in another order.

## Measured and not measured

To be measured by P12.1's tests in process, on SQLite and PostgreSQL, with the zones the rig's system holds. NOT
measured: a real browser; a server whose list of zones is older or newer than the rig's; what the one more read
of the zone costs a page.

## Amendment A (the Table, 2026-12-22) - P12.1 reviewed REDO; the fixes are P12.2

P12.1 landed as one commit behind the gate (1958 tests on SQLite; with PostgreSQL 2470 on the second run, the
first having failed one old test once: ADR-0023 P-5) and was read by a fresh reviewer with P11.2: two musts
(docs/review/2026-12-22-P12.1.md). Decision 1 was found to hold on every road read: nothing kept, chained, sent,
exported or logged changed. The builder itself had reported decisions 4, 5 and 9 not whole. Ruled under D-17,
the commander's to overrule:

- A-1 (M-1, must). Every time in words made in code that a page shows goes through the one way, shown in the
  page's zone with its offset and its kept form beside it: the timer's words (Fleet, Findings, the timeline, the
  reports' page); an installation's finding at a page's head; the search's bound; a collection's words on a
  case's page (silence, empty, older); a reading token's hour; the Installation page's refusals of a
  certificate; the detached row of the provider's reports' page. A file that leaves holds the same bytes as
  before (decision 8): where a page and a file share words, only the page's change.
- A-2 (M-2, must; decision 3 made exact). The zone is the page's, not the seat's alone. The provider's own pages
  - its page of customers, its record, its reports' pages, the installation's page where a provider is - are
  shown in the provider's own time whoever is seated, an operator entered into a customer too, and the page's
  line names it as the provider's own time. Every other page of a seat with a tenant is in that tenant's zone.
- A-3 (T-1, T-2, Q-17). A test reads every page the tests can make, under a zone that is not UTC, with the
  states that show A-1's words (a timer's pass that is old, a search at its bound, a collection of each outcome,
  a token used, a certificate refused, a customer detached, an operator entered on each of the provider's
  pages): no time in the kept form stands as text a person reads, outside the kept words of A-5. The two older
  assertions that hold UTC words on a page as right are changed to the shown form, each named.
- A-4 (S-5). A zone that could not be read is said on the page, as built, and in the journal: one line for each
  kind of failure for the life of the console, naming no customer (rule 4).
- A-5 (S-6, Q-20, W-1 to W-3). Kept words are never rewritten: a record's line, a finding's detail and an
  engine's own line are shown as they were written, their times in UTC with Z. The page's line says so, truly:
  the times are shown in the zone with their offset; a time inside a kept line stands as written, in UTC;
  nothing is promised of a form "beside" that a reader cannot see. The words of the reports' page and README's
  list are made true and whole.
- A-6 (T-3 to T-6). Tests. The line that leaves by an output is compared under two zones truly set. A record's
  line written while a zone is set (a span typed with its offset) is held to its UTC form and its digest. A
  collection's span typed with an offset, with Z and with neither, and its form's words. The walk of the
  templates refuses a kept time printed outside the one way or names each exemption. For each kind of page one
  test holds the shown text by a form made in the test, not by the product's own function.
- A-7 (confirmed as built). The one function; a typed time read by `typed_time` with -00:00 refused; the API's
  own reading untouched; report tables' days and counts left as made; a time inside a select's option with its
  kept form in the source alone; the eleven older tests changed, none weakened.
- A-8. P12.2 builds A-1 to A-6 with ADR-0024 Amendment B and ADR-0023 Amendment P. Until it lands, a page of
  0.22.0's successors may say one zone and show a time in another: nothing of P12 is called done.

## Amendment B (the Table, 2026-12-22) - P12.2 reviewed REDO; the fixes are P12.3

P12.2 landed as one commit behind the gate green both ways (by the builder's word 2004 tests on SQLite, 2551
with PostgreSQL) and was read by a fresh reviewer (docs/review/2026-12-22-P12.2.md): A-1 on pages and A-2 found
whole, and two musts, one of them here. The gate was green with an answer that leaves broken: no test asked it.
Ruled under D-17, the commander's to overrule:

- B-1 (M-1, must). What leaves is text, as before P12. A report's words made for the reading API - and for any
  reader that is not a page - are the same bytes as before P12.1; the page's road alone makes the shown form.
  The API's report asked while the server's timer is late answers as it did, and says that silence is not being
  judged. Tested: that answer, byte for byte, under two zones; and the comparison of the API's answers under two
  zones asks every kind of list the API has, each in a state that shows A-1's words where it has them.
- B-2 (one guard more). No object of the showing way can reach an answer that leaves: a test asks every road
  that leaves (each kind of the API, each form of the output, a case's export, each report file) in the states
  of A-3 and holds that each is made of text alone.
- B-3 (Q-12; decision 4). A value that is not a kept time is shown as today and never marked as a time not read:
  the Installation page's word for a certificate of the unit's own, in the table and the list of trusts too.
  Tested in that state.
- B-4 (Q-17). A time a person typed is given back in its field as it was typed, its offset with it, not in the
  kept form. Tested; README's list is made whole.
- B-5 (T-3, W-2, W-3). Tested: A-4 on the provider's own zone and on a zone this server does not know. README
  names the reading API among what leaves unchanged.
- B-6 (confirmed as built). The showing way moved to its own module unchanged; A-2 on every road; A-3 to A-6;
  what an agent said of itself shown as kept words; the journal's line of a zone not read naming the kind of
  failure alone.
- B-7. Nothing of P12 is called done until P12.3 lands and is read.

## Amendment C (the Table, 2026-12-22) - P12.3 reviewed NEXT; P12's rulings are built

P12.3 landed as one commit behind the gate green both ways (by the builder's word 2066 tests on SQLite, 2662
with PostgreSQL; one earlier run red by the builder's own way of starting it, kept and said) and was read by a
fresh reviewer (docs/review/2026-12-22-P12.3.md): no must; both musts of the review before found closed. Ruled
under D-17, the commander's to overrule:

- C-1 (where P12 stands). Built and read: decisions 1 to 10, Amendment A and Amendment B. Every time a page
  shows is in the page's zone with its offset; the provider's own pages are in the provider's time; what leaves
  is the bytes it was before P12 - by the tests, and by the builder's comparison outside the tree of sixty API
  answers and twelve report files with the code before P12.1, which is its word alone. Three tasks and two
  verdicts of REDO it took: the first for words made in code that the walk of the templates could not see, the
  second for an answer that leaves which no test asked.
- C-2 (T-1). The guard of B-2 hears every making of an object of the showing way, the one made directly too, or
  its own words say what it does hear.
- C-3 (NOT measured, as it stands). A real browser, and the page's line and marks under the console's style; a
  server whose list of zones is older or newer than the rig's; what the read of the zone costs a page.
