# ADR-0027 - refusing an agent's open of a protected path on Linux: the design

The Table, 2026-12-23. Decisions D-1, D-7, D-9, D-17, D-18, D-20; CLAUDE.md rules 3, 4, 5, 6, 7; ADR-0014
(protected paths, watched: decisions 2, 3, 5, 6); ADR-0026 with its Amendments A and B (the measure, and what
the design must not promise); docs/measurements/2026-12-23-refusing-an-open.md.

## Status

Accepted by the Table under D-17; every decision is the commander's to overrule. Named as his first: decision 3
(where the agent cannot answer in time the open is let go and it is said - the product never holds a machine's
programs); decision 2 (who is refused, and that a process not placed is never refused); decision 8 (off unless
an administrator turns it on for a place). It rests on the rig's numbers alone: the field's word on the
commander's Linux machine is not read (ADR-0026 decision 7), so what is built here is built with its switch off
and is not merged as working.

## Context

D-7 rules one act for the product: refusing an AI agent's open of a path a person protected, on Linux, after it
is measured. ADR-0014 built the layer "watched": the engine's helper (engine/raqib/protected.py) holds the
kernel's marks on a protected place's folders, each reach becomes a line, and a reach is an agent's when its
process is in a tree the watch holds as an agent's by the watch's own record. ADR-0026 measured the kernel's
permission events on the rig: an open refused is told so (1000 of 1000); a listener costs every open of a
watched folder some thirty-four microseconds and three times that where the system is asked who the opener is; a
listener that ends, is ended, or whose queue overflows refuses nothing; a listener that is stuck makes every
opener wait; and a handle opened before, a second name, a file moved out, a mapping, and a folder made new
inside are not seen. This design refuses what can be refused and says the rest.

## Decisions

- 1 (what is refused). For a protected place set to "refused", the helper asks the kernel's permission events on
  opening for that place's folders, as a listener apart from the one that watches. An open is refused where, at
  that instant, the opener's process is in a tree the watch holds as an agent's by its own record (ADR-0014
  decision 5). Every other open is let go at once. The answer is made from what the watch already holds in
  memory: the system is not asked who the opener is before the answer (it costs every opener, and a short
  process is gone), no model is asked (rule 3), and no server (rule 5).
- 2 (who is never refused). A process the watch cannot place is let go, and its line is marked not placed as
  today: it is not called an agent's and it is not refused. A process that is nobody's agent is let go. The
  product's own processes are let go. A person at the keyboard is never refused: only a process in an agent's
  tree is.
- 3 (where it cannot answer in time). Every event is answered within a bound that the helper holds, in
  milliseconds. Where the answer is not ready in that bound the open is let go and a finding of its own says so.
  A guard apart from the answering ends the listener where it has stopped answering - the kernel then lets every
  waiting open go - and the place falls back to "watched", said as a finding, until the watch is started again.
  The product never holds a machine's programs to keep its promise.
- 4 (what a refusal is not). Said wherever a place is set to "refused" - the console's page of the place, the
  status app, README - in the product's own words of what it cannot promise (ADR-0026 A-1): a refusal holds only
  while the listener lives and its queue is not full; content reached by a handle opened before, by a second
  name of the file outside the place, after the file was moved out, by a mapping after its opening, or in a
  folder made new inside before its mark is set, is not refused; a refused making leaves an empty file of the
  new name; none of it is measured on any machine but the rig.
- 5 (opening alone). Reading is not asked for: it would cost every read of every program in the place. So a
  handle an agent already holds is read freely, and decision 4 says so.
- 6 (lines, rules, alarms). Each refusal is a line of the feed, with what was refused, the process, its program
  and the agent's tree, and fires a deterministic rule of its own in the engine's catalog, with fixtures both
  ways; severity high. An open let go for want of time, a listener ended by its guard, and a queue that
  overflowed - for that time nothing was refused and what was opened is not known - are each a line and a rule
  of its own (rule 4). The person is told of a refusal by the notice the product already gives.
- 7 (the helper's own opens). The helper opens nothing in a refused place by its name: its own opens come back
  to it as events. It reads only the handle an event brings.
- 8 (the switch; D-20). A place is "watched" unless an administrator sets it to "refused" for a group, on the
  console, by a guarded act whose page shows decision 4's words; it is taken back the same way, and the agent
  takes the change as it takes any policy. An endpoint that cannot refuse (no rights, a kernel without the
  events, a file system that gives none, the marks' bound) keeps the place watched and says, for that place,
  that it is not refused. A person's own protected places are not in this phase.
- 9 (what stays as it is). Nothing else stops anything (D-1, rule 6): the helper ends no process, isolates
  nothing, removes nothing, and does not undo what a refused making left. Windows and macOS refuse nothing:
  Windows needs a signed driver of the kernel, a decision of its own; macOS is set aside (D-18).
- 10 (the tests' rails). Tests that ask the kernel's permission events run only in folders the test made, under
  a guard and the kernel's timer as the measure does (ADR-0026 decision 3), need rights, and are skipped and
  counted where the machine does not give them. The gate's count of skipped tests is raised only by those.
- 11 (tasks). P13.4: the helper's second listener in the engine, answering within its bound from the watch's
  record, behind a switch that nothing turns on, with the lines of decision 6 and the guard of decision 3; its
  tests both ways and under the rails. P13.5: the rules, their fixtures, the alarm and the notice. P13.6: the
  console's setting, the policy's road to the agent, the words of decision 4. Then the field: the commander's
  Linux machine with an agent running, before anything is merged as working.

## Measured and not measured

Measured, on the rig alone: ADR-0026's paper and its kept output. NOT measured: the commander's Linux machine; a
distribution's own kernel; a container or another mount namespace; a network or a layered file system; many
openers at once; what the listener costs a real day's work in a protected place; a real agent refused; what an
agent does when it is refused.
