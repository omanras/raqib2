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
