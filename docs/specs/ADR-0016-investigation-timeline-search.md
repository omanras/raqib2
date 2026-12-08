# ADR-0016 - investigation, first: an endpoint's timeline, the search across a fleet, ATT&CK as declared

The Table, 2026-12-08. Decisions D-1, D-2, D-10, D-12, D-17, D-20; CLAUDE.md rules 3, 4, 7, 8, 11;
docs/ROADMAP.md Phase 3; docs/THREAT_MODEL.md T-7, T-16, T-21; ADR-0008, ADR-0009, ADR-0012.

## Context

Phase 3 is investigation. Its first task rests only on what the console already holds and asks nothing new of an
endpoint: the lines kept whole are those that carry an alarm or break their chain (D-12, ADR-0009), with the
server's own findings, each run's counts and the administrators' record. What a quiet line said stays on the
endpoint; the console holds that it was counted.

Read before this was written (a reader's packet, not run): the rule, the level, the techniques, the engine's own
time and the program of a kept line live only inside the line and are read again at every view; no read is
bounded by time; reading an endpoint's doings writes nothing in the record. The collection on request, the case
and its export wait: they need a new request to the endpoint. This branch stands on P4.6's, which is not merged:
GitHub is not running (ADR-0015 D-0).

## Decisions (each under D-17, the commander's to overrule)

- 1 (what is taken out of a line). The store's seventh form adds to each kept line five things read from it by
  the engine's own form and nothing else: the rule's id, the level, the techniques, the engine's own time, the
  program's name. They are written in the same act that keeps the line; lines held before are filled in bounded
  batches. A thing that cannot be read from a line is kept as not read, shown and searched as "not read from the
  line", never as empty. The line stays the evidence; nothing else is taken out.
- 2 (an endpoint's timeline). One list for one endpoint and one span, in the order the server received (T-21),
  from bounded reads: the kept lines (alarms, holes, breaks - each with the server's time and the engine's); the
  server's own findings of that endpoint (silent, heard again, a gap, identity, a policy's acts); each run as
  begun, with how many lines were counted and not kept: they are on the endpoint (D-12); and the times the
  endpoint was silent, as rows of their own - a quiet hour and a blind hour never look alike. An engine's time
  that runs backwards inside a run is shown as a jump of the endpoint's clock. A span is at most seven days, the
  last day by default; each source gives at most a thousand rows, and where one reaches its bound the page says
  which and to narrow the span - never a list cut in silence. Acts that are in the record alone are not in it;
  the page says where they are.
- 3 (the search). A form of fixed fields, each optional but the span: endpoint (its name, exact), kind (of the
  fixed lists), rule (exact, of the rule's form), technique (of ATT&CK's form; a parent finds its sub-
  techniques), level (of the fixed list), broken or not, program (exact), and words the summary holds (at most
  200 bytes, escaped as the fleet's search escapes). The span is at most thirty-one days; the database is asked
  for at most ten thousand rows; a page shows at most two hundred. Every value is a bound parameter; no
  expression, operator or field's name comes from the request, and nothing of the request reaches the database's
  own language. A search that met its bound says so and how far it read. A value that does not fit its field is
  refused in words, and is not said back.
- 4 (one tenant). Every new read takes the tenant first, from the seat alone. No read joins, counts or unions
  across tenants (D-2, D-10); results, counts, not-found and errors read the same whatever another tenant holds.
  A provider's operator searches inside the one customer entered (ADR-0008), which is in that customer's record;
  the provider's own page gets no search and no timeline. The tests use two tenants with the same names, rules
  and words.
- 5 (who reads, and the record). Analyst, auditor and administrator read, as they read Findings. Each opening of
  a timeline and each search writes one line in the tenant's administrators' record (T-7): who, which endpoint
  or which fields, the span, how many rows were shown - never the rows, and never the words searched for. A next
  page writes none. The older pages (Endpoint, Findings) are not yet recorded so: said, and next.
- 6 (ATT&CK, as declared). The techniques shown and searched are those the endpoint's own engine wrote in the
  finding, from its catalog. The console keeps no table of its own: a second table could disagree with the
  engine. They are shown as declared by the endpoint's engine; a rule added from the console declares none and
  is shown so; a finding of the server's own is a finding of sight, not a technique. A technique is what a
  finding is consistent with, never that it happened: the page says so.
- 7 (indexes). The seventh form adds the indexes these reads need - by endpoint and order, by time of receipt,
  by rule, by program, and for the server's findings and the runs by endpoint and time. What they cost the
  taking-in of lines is not measured.
- 8 (retention: designed, not built). Removing what is held cannot be undone, and when and whether is the
  commander's. The design that waits for his word: set for each tenant from Settings (D-20), a guarded act that
  asks the second factor again when lowered, with a reason, a record line and an alarm; the default keeps
  everything; never less than thirty days; the record, the runs and the chains are never removed, so the chain
  is still checked and a file from an endpoint still proved; what the output has not yet sent is not removed;
  before the server's findings are removed their chain's cut is kept; every page and export says what was
  removed and from when. Nothing of it is built in this task.
- 9 (no person's timeline on the server). Whose a tree is stays on the machine (ADR-0015 decision 1). The
  console has a timeline of an endpoint, not of a person.
- 10 (measured, and not). Measured here, on SQLite and PostgreSQL, at about a hundred thousand kept lines of one
  tenant: the times of a timeline and of a search, said in the task's own questions file. Not measured: the
  filling of a large tenant's lines held before; the indexes' cost under a full fleet; plans at millions of
  rows; any other database. GitHub's run waits (ADR-0015 D-0).

## Amendment A (the Table, 2026-12-08) - P5.1 reviewed: REDO, fourteen findings, one high; ruled

The packet is docs/review/2026-12-08-P5.1.md; the builder's questions are
docs/review/2026-12-08-P5.1-questions.md. Ruled under D-17; each is the commander's to overrule. P5.1b fixes
what follows; its fixes are read with the next task's review. GitHub is not running (ADR-0015 D-0).

- A-1 (F-1, high; Q-11: a blind time shown as a quiet one). An absence of the server's whose blind time touches
  the span is a row of the span, whenever its finding was written, read under a bound of its own. Where the span
  reaches past the timer's last pass - or the timer never passed - the timeline says so in the timer's own word,
  as Fleet and Findings do. The quiet word is never shown while either holds, and it claims only what was
  judged: that in this span no line with an alarm was kept and no silence was judged, by a server that was
  judging through all of it.
- A-2 (F-2: a time's form). A time typed is taken only where it is the one written form in ASCII digits;
  anything else is refused in words, at the page and in the store alike. No bound of a read rests on comparing a
  text a request can shape. A jump of an endpoint's clock is judged by instants, and an engine's time that is
  not of the form is not read from the line.
- A-3 (F-3: words of other pages changed). The new words get names of their own; the Endpoint page's and the
  Fleet page's words are as they were; each page's text is held by a test of that page.
- A-4 (F-4). Where a search met its bound and found nothing, it says nothing among the rows read, never in the
  span.
- A-5 (F-5). Every page that shows techniques says decision 6's words, and a technique not read is shown as not
  read from the line, never as nothing.
- A-6 (F-6, F-13, F-14: tests). Two tenants with the same endpoint's name, each with runs and their values,
  silences and hearings before and inside the span, and an absence - each counted apart in the store and on the
  page. The fill's batches are counted, and tenants paged under a lowered bound. The second-tenant test's marks
  are such as no generator's alphabet can make.
- A-7 (F-7: the record and its bound). A reading that is not recorded is worse than one refused (T-7). Each
  account writes at most a fixed number of such lines an hour; past it a timeline or a search is refused in
  words until the hour turns, and the refusal is itself one line. The line says the rows of its first page and
  that the pages after it are read under it.
- A-8 (F-8). The words searched for travel in a request's body, never in an address: no proxy's log and no
  browser's history holds them. A next page carries its seal, not the words.
- A-9 (F-9, Q-3: the fill). Filled inside the step, confirmed: no search then misses a line in silence. The
  server's opening says, in a line, how many lines the step filled and how long it took. That a large tenant's
  step holds the server's start, and on PostgreSQL the events' table, is said in README as not measured.
- A-10 (F-10, F-11, F-12). Where the server's findings met their bound, a silence's row says what is not known.
  The read of the silence before the span goes by the index it has. A value with a space at an end is refused,
  not altered.
- A-11 (part two: the fixes of P4.6b). G-1: on Linux, where an entry of ours stands in an autostart folder that
  is not root's alone to write, the install takes ours away - by its name, never through a link - and says so;
  the install's mark and the uninstall's words agree with what is on the disk. G-2: a watch already reaped is
  said with its code not known. G-3: README says what the file of the command's own lines has on Windows - the
  person's folder's own permissions, no modes - as not measured. G-4: a count of notices let go is kept until an
  answer that holds it was sent; the bound on persons is said. G-5: the failed roads kept are bounded, and one
  that did not drain is said. G-6: the Windows uninstall's refusal says what its own step found of the value.
  G-7: README says where the two systems count a caller gone differently.
- A-12 (the builder's questions). Q-1: a table of its own, keyed by tenant and order: confirmed. Q-2: confirmed.
  Q-5: the words never reach the database: confirmed, with its cost as measured. Q-6, Q-9: confirmed. Q-7: one
  source a search, said in the page's heading: confirmed. Q-8: confirmed. Q-10: the page says a jump is judged
  among the rows read. Q-12: the words file under raqib2/server/ is in Scope. Q-13, Q-15: confirmed. Q-14: a
  default of the last day stands for a span not given.

## Amendment B (the Table, 2026-12-08) - P5.1b landed

- B-0 (what was read). The gate here, as root, both ways, at P5.1b's commit: 1407 passed (SQLite) and 1535
  (PostgreSQL); the engine's own 4864 passed, 112 skipped. Nothing on GitHub (ADR-0015 D-0).
- B-1 (the fixes are read once more). P5.1b was not reviewed by itself. The next task's reviewer reads: an
  absence that touches a span and the quiet word; a time's form at the page and in the store; the record's bound
  an hour and what is read past it; the words searched for in a body; the server's run moving a store forward
  (B-2); and of P4.6b's: an entry of ours in a folder not root's alone, a watch reaped said with no code, the
  count of notices let go.
- B-2 (the builder's questions of P5.1b). Q-2, the one that matters: read in the code, not run on a server that
  held an older store - the server's run opened the store first as a source, which refuses an older form, so a
  server could not move its own store forward though its words said it would. The server's run is the opening
  that moves a store forward, and says the step: confirmed. Whether a number already merged refused an upgrade
  is to be read by the next reviewer and said in the changelog. Q-1: a hundred and twenty lines an hour for an
  account, the refusal one line an hour, a next page read under its opening's line: confirmed. Q-3: the Fleet's
  button gets its own word back, in the next task. Q-4: the timer's word by the allowance Fleet and Findings
  use: confirmed. Q-5: an entry of our mark that no install named is said and left: confirmed - no number that
  wrote one was ever merged.
