# ADR-0018 - general reports, with statistics

The Table, 2026-12-08. Decisions D-1, D-2, D-10, D-11, D-12, D-14, D-17, D-20, D-21, D-22; CLAUDE.md rules 3, 4, 7, 8, 11;
docs/ROADMAP.md Phase 4; docs/THREAT_MODEL.md T-7, T-15, T-16, T-18, T-21; ADR-0016, ADR-0017.

## Context

D-14 asks for a system of general reports, with statistics. A count is a claim, and a console that keeps alarms
alone (D-12) can make few of them honestly. It holds the lines that carry an alarm, its own findings with each
endpoint's silences and its own absences, each run's count, when each endpoint was enrolled, the administrators'
record, the cases, and what each endpoint last said of its places and its notices. It does not hold heartbeats,
quiet lines, a group's members in the past, or whose a tree is; nothing is removed by age yet.

So these are not counted, and no report shows them: a rate by event or by line; endpoints heard on a day; no
findings over a time the server was blind, an endpoint silent or the timer not passing; notices in a span;
findings by the group an endpoint was in then; a list of the most that drops its tail in silence. This branch
stands on P5.2's, which is not merged: GitHub is not running (ADR-0015 D-0).

## Decisions (each under D-17, the commander's to overrule)

- 1 (what a report is). A page for one tenant, one kind and one span; and the same as one file a person can keep
  - comma-separated, UTF-8, every cell quoted, made in memory by the standard library, given once, never written
  to the server's disk. The file opens with rows that say the report, the organisation, the span, that days are
  UTC, when and by whom it was made, and the sight over the span; then the table. No cell can begin a formula
  (T-18): a cell that would is given a leading mark, and the head says so; controls and the characters that
  reorder what is read are replaced and their number said. The same data gives the same bytes but for when and
  by whom.
- 2 (the first reports: six, fixed). No expression and no column's name comes from a request. (a) The fleet's
  sight by day: endpoints enrolled; endpoints silent for part of the day and their silent minutes; the server's
  blind minutes, with the hold after each absence; minutes past the timer's last pass; gaps and what was not
  written; breaks of a chain; lines that came as a digest alone; endpoints whose engine says it is blind, as
  now. It says that a heartbeat is not kept, so an endpoint not judged silent is not shown as heard. (b) Alarms
  kept: by day, by rule, by level, by technique as declared - with declared none and not read as rows - and by
  program. (c) The same by endpoint, and by the group each endpoint is in now, said as now. (d) Protected
  places: reaches in the span by endpoint and by rule; places by state as last said, with the endpoints that
  never said; never a label (T-15). (e) The administrators' acts in the span by kind, from one fixed table of
  the record's own words; a line of no known form is counted as other, never dropped; the record's chain over
  the span is checked and the report says whether it is whole. (f) Notices to persons, as totals each endpoint
  last said since its service began - said as not of this span; and cases made, closed, made anew, exported and
  exports refused in the span.
- 3 (spans and bounds). As is customary (D-22): by day, by week, by month, or over a period chosen. Days, weeks
  and months are the organisation's own (decision 11). A period is at most three hundred and sixty-six days; by
  day it shows at most ninety-two days, and a longer one is shown by week or by month. A day, week or month not
  over is marked so. Before counting, the span is measured on an index: past a million kept lines, or two
  hundred thousand findings or record lines, the report is refused in words to narrow the span - never counted
  in part and shown as whole. Each table shows at most two hundred rows by count and then name, and one row of
  the others with their number and their sum, so that totals add up. Two reports are made at once at most.
- 4 (sight beside every count). Every row carries the sight of its own time: the server's blind minutes and the
  endpoints silent for part of it. A row that counts nothing over a time not wholly seen reads none kept, not
  seen for so long - never nothing alone. Where the timer never passed or is behind, the page says so in the
  timer's own word.
- 5 (one tenant). Every read takes the tenant first, from the seat; no join, union or count across tenants (D-2,
  D-10); words, empty results and refusals read the same whatever another tenant holds. The tests use two
  tenants with the same names, rules, programs and case numbers, and hold the first's file the same before and
  after the second is filled.
- 6 (the provider). Inside one customer entered, a provider's operator reads that customer's reports as its own
  people do. And the provider's page has a report of its own (D-22): one row for each customer, with counts
  alone - endpoints enrolled, alarms kept by level, endpoints silent and their silent minutes, the server's
  blind minutes, gaps and breaks, cases made and exported, administrators' acts - by day, week, month or period,
  in the provider's own time. It holds nothing of a customer's content: no endpoint's name, no program, no
  rule's words, no line, no place, no person. It is read customer by customer, each read inside one tenant; no
  read joins two customers (D-2, D-10). A customer whose counts could not be read, or whose span was past its
  bound, is a row that says so - never left out and never a nought. At most two hundred customers are shown, the
  others in one row. Read by the provider's operators alone. Each making writes one line in the provider's own
  record, and in each customer's record one line a day for each operator: that the provider read this
  organisation's counts (T-7). Said: until each customer's storage is its own (D-10), the customers' counts are
  read from the one store.
- 7 (who reads, and the record). Administrator, analyst and auditor, as Findings. Opening a report and taking
  its file each write one line of the record - who, the kind, the span, the rows - under the hour's bound of
  readings (ADR-0016 A-7), with its refusal. Taking the file is recorded, not guarded: it holds counts and
  names, no line. A report by endpoint or by program is knowledge of a person's doings (T-16): allowed,
  recorded, and the page says so.
- 8 (no schedule, no sending). Nothing is scheduled, mailed or sent, and the console makes no new call out; the
  page says so. Reports for those who do not open a console wait for a task of their own.
- 9 (the store's ninth form). The indexes these reads need, by time, on the server's findings, the runs and the
  record; moved to by the one command that moves a store (ADR-0017 A-1), which says the step.
- 10 (measured, and not). Measured here on SQLite and PostgreSQL at about a hundred thousand kept lines of one
  tenant: the time of each kind, of a refusal at the bound, and of the ninth form's step - said in the task's
  questions file. Not measured: other databases; millions of lines; reports beside heavy taking-in; what the new
  indexes cost a write.
- 11 (the organisation's own time: D-21). Each organisation has a time zone, by its name in the common list of
  zones, and the day its week begins. Both are given when the store is made - an option of the installation, UTC
  and Monday where none is given - and changed in Settings by an administrator, a recorded act (D-20). A zone
  the server does not know is refused in words. What is kept, and every other page, stays in the server's one
  time (T-21): the zone decides only where a report's day, week and month begin, and every report says the zone
  it was cut by. A day the clocks change is shorter or longer, and is said. Other pages in the organisation's
  time: not in this task, said.

## Amendment A (the Table, 2026-12-08) - P6.1 reviewed: REDO, thirteen findings, two high; ruled

The packet is docs/review/2026-12-08-P6.1.md; the builder's questions are
docs/review/2026-12-08-P6.1-questions.md. Ruled under D-17; each is the commander's to overrule. P6.1b fixes
what follows; its fixes are read with the next task's review. GitHub is not running (ADR-0015 D-0).

- A-1 (F-1, high: a cell that begins a formula). A cell is marked where, after any leading blank of any kind, it
  opens with one of the signs, their wide forms, or a tab or a line's end; each is counted in the head. The test
  tries every form, and holds the cells against the forms themselves, not the code's own list.
- A-2 (F-2, high; F-10: a report that ends in a fault). The record's chain over a span is checked whole up to
  the report's own bound, in the batches the store allows; a span whose chain could not be checked whole says so
  in words. No making of a report ends in a fault page: a day out of the range a report can cut, and any fault
  of the store's in the making, is said in words, and where a reading was begun its line is still written.
- A-3 (F-3, F-4: the measure's own bound). The measure that refuses a span stops at its bound and one more: a
  refusal costs bounded work whatever the span holds. Each of sight's reads is bounded on both sides.
- A-4 (F-5: a silence at the span's edge). A silence is read by whether its not-heard time touches the span,
  whenever it was judged - as an absence is.
- A-5 (F-6). The fixed rows - not read, declared none, a group not kept, all - are kept apart from rows named by
  what an endpoint or a person chose, and cannot be folded into them by a name.
- A-6 (F-7, F-8: bounds of the makings). The hour's bound of readings is judged before a report is made: an
  account at its bound costs no making. The provider's makings are readings of the operator, under the same
  bound, in the installation's record. Each organisation, and the provider, has its own two at once; the whole
  server has a bound of its own, whose refusal says the server is busy and nothing of whom. README says that on
  a server of many organisations one's makings can delay another's.
- A-7 (F-9). The provider's report is timed on both databases at two hundred customers, or said as not measured.
- A-8 (F-11, F-12). The fleet's sight says none kept, not seen for so long where its row counts nothing over a
  time not wholly seen. A count that stopped at a bound is said as at least. No number is written by hand where
  the code holds its name.
- A-9 (F-13: tests). The tests named hold the thing itself: a refusal the same whatever the second tenant holds;
  two tenants in different zones; a zone whose midnight is skipped or comes twice; the absences in the store's
  walk; the chain at more than one batch.
- A-10 (part two: the fixes of P5.2b). G-1: from the new code's placing until the move has ended well, any end
  of the installer - an interrupt among them - puts the code before back, and says so. G-2: on SQLite a step
  that fails can leave the tables and indexes it had made while the store keeps the form before; running the
  move again is harmless. The words are made true and a test holds what is left; on PostgreSQL the step is
  undone whole. G-3: names from an archive are written escaped, and the verifier's last line is inside its
  guard. G-4: a file given and not used is named on the last line. G-5: the uninstaller judges the entry's path
  for a link in every part, as the installer does. G-6: the time between judging and removing is said.
- A-11 (the builder's questions). Q-1 to Q-8 and Q-10: confirmed as built, with what A-4, A-5, A-6 change. Q-9:
  changing the zone is recorded, not guarded: confirmed (D-21) - and the record's line says the zone before and
  after, since the change moves where a day's alarms fall.

## Amendment B (the Table, 2026-12-08) - P6.1b landed

- B-0 (what was read). The gate here, as root, both ways, at P6.1b's commit: 1475 passed (SQLite) and 1655
  (PostgreSQL); the engine's own 4864 passed, 112 skipped. Nothing on GitHub: tried again at this commit, and
  its jobs were not started (ADR-0015 D-0). Measured by the builder: the provider's report over a week at two
  hundred small customers, 1.97 s (SQLite) and 4.67 s (PostgreSQL); a step made to fail on SQLite leaves what it
  had made and the store at its form before, and the move run again ends well.
- B-1 (the fixes are read once more). P6.1b was not reviewed by itself. The next task's reviewer reads: the cell
  that begins a formula and its list of blanks and signs; the record's chain in batches and a report that never
  ends in a fault; the measure's bound; a silence judged after the span; the fixed rows; the bounds of the
  makings and the hour's bound judged first; the installer's end before the move ended well.
- B-2 (the builder's questions of P6.1b). Q-1: the list of blanks and signs: confirmed. Q-2: four makings at
  once on the whole server: confirmed. Q-3: the bound judged before and again at the line; two begun at once at
  the bound's edge may both be made, and the second is not shown: confirmed, said. Q-4: the days a report cuts:
  confirmed. Q-5: each endpoint read twice: confirmed, with its cost as measured. Q-6: SQLite's tables are not
  made inside the step's transaction; said and held, not changed.
