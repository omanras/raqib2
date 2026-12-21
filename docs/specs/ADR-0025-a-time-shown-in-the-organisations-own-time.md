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
