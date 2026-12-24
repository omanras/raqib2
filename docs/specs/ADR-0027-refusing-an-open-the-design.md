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

## Amendment A (the Table, 2026-12-24) - P13.4 reviewed REDO: five musts, and the design changed; fixes P13.5

P13.4 landed as one commit behind the gate green both ways on its third run of each (2332 tests on SQLite, 3113
with PostgreSQL, the engine's 4913; the red runs were of two tests outside the task, said below) and was read by
a fresh reviewer with P13.3 (docs/review/2026-12-24-P13.4.md): five musts. Its switch is off and nothing in the
tree turns it on. On the rig its real tests showed an agent's own process refused and told, another's let go, a
listener that stopped answering ended by its guard, and an open costing some ten microseconds. Two of the musts
are the design's own, and the builder's first question showed that the design as ruled refuses little: the
watch's record reaches the listener once a round, so a process some ten to twenty seconds old is all it can
refuse, and the short command an agent runs to read a file is let go every time. Ruled under D-17, the
commander's to overrule; A-1 and A-6 named as his first:

- A-1 (M-1, must; decisions 1 and 2 made exact). Which trees are an agent's for a refusal. Only a tree that the
  watch holds as an agent's by a judgement that says so - an agent known by its mark, or a tree a rule of the
  catalog judged an agent by what it did - and that the watch does not hold as benign. Never refused by what the
  inventory alone holds: a process that merely has a connection outward and a child, a root of acts, a tree
  marked benign. The builder reads the engine's classes, names each in the questions file with which side it
  fell on, and where a class is in doubt it is not refused. A person's browser, editor and shell are held by a
  test as never refused.
- A-2 (M-2, must). An ancestor is believed only where it is shown to be itself: at each step up, the parent
  began before its child. A number that another process took later is not believed, in a member, a record or the
  sample alike. Where it cannot be shown the opener is not placed, and is let go.
- A-3 (M-3, must; decision 3 made exact). The guard is a process in a session of its own, as the measure's is,
  so that what stops the watch's group does not stop it, and it ends a listener by the one signal a stopped
  process takes. A listener stopped by a signal is ended as one that is stuck. Tested under the rails with a
  listener truly stopped. What is left - whoever holds root's rights stopping the guard and the listener both -
  is said among what a refusal does not cover; there the openers wait until one of the two is continued or
  ended.
- A-4 (M-4, must). A folder removed from a place is told as removed, and its identity is forgotten, so that a
  file made later under a number given again is refused as any file of the place. Only a folder moved out is
  held as out, and where what is held meets its bound the place falls back to watched and it is said: the
  listener is not ended for the watch's life by ordinary work.
- A-5 (M-5, S-2, S-3, must; decision 6 made exact). The last word said of a place is its true state. Each reason
  a place stops being refused has a kind of its own, and each change of a place's state - refused, fallen back,
  refused again - is a line, however many times. The counts of late answers, overflows and endings are kept in
  the watch's state. Refusals that were made and told to nobody - in the listener's outbox when it was ended, or
  since the last answer when the helper was ended or replaced - are said as a count with the ending.
- A-6 (the builder's q-1; decision 1 changed). Where the opener is not in the record the listener holds, it
  reads the opener's parents from the system, at the event, up to a bound of steps, each shown to be itself
  (A-2), until it meets a process in a tree that is an agent's (A-1) - then the open is refused - or the bound,
  or a parent that is gone - then it is let go, as not placed. The sentence "the system is not asked who the
  opener is" is withdrawn for such an opener. Measured on the rig: 98.4 against 34.2 microseconds at the median
  for an open whose opener is so read; said in decision 4's words. Still not refused, and said: an agent begun
  since the record was last handed over; a child whose parent ended before the open.
- A-7 (S-1, S-5, S-6, S-7). Every event is answered: the three kinds counted and not answered are let go. What
  an opening waited before the listener was given the processor cannot be known to it, and is said so; the
  guard's bound is the whole bound. A handle's fault read as an empty queue is said as a fault. The words of a
  falling back say only what was seen.
- A-8 (S-4, q-17, q-4). A refusal's line is written from the tree the refusal carried, not placed again by the
  watch, and is kept. When refusals have their own rule (P13.6), the watching's rule does not fire on them too.
- A-9 (q-8, Q-3, q-18, Q-2). The product's own, never refused: the listener, the helper, the watch and the
  agent's service, by their own process numbers. A process of the product that an agent itself starts is the
  agent's. The watching listener's one open of a file-place by its name comes back to the helper's own number
  and is let go: decision 7 names it. A record older than a bound of rounds is not refused by: the place falls
  back, said.
- A-10 (q-10, q-5, W-1 to W-4). Decision 4's words gain: the names in a refused place can still be listed; an
  agent begun since the last hand-over is not refused; the kernel may itself refuse anybody's open where it
  cannot make a handle for the listener (read, NOT measured). To be measured before any switch is offered:
  running a program that lies in a refused place. README and the module's own words are made true.
- A-11 (q-2; the gate). Six real tests of the refusal need root. The Table raises the gate's bound of the
  engine's skipped tests for a user that is not root from 115 to 121 with this amendment; root's stays 112
  (ADR-0006 E-2 is read so).
- A-12 (T-3, T-5). Tested: A-1 to A-6 each, a benign tree and an inventory-only tree among them; that the hand-
  over leaves out the product's own numbers. The six real tests rest on events where they can, and the bound
  that ends a healthy listener on a starved machine is named in the questions file with what it was seen to do
  under load.
- A-13 (the tasks renumbered). P13.5 builds A-1 to A-10 and A-12, with ADR-0024 Amendment G and ADR-0026
  Amendment C, the switch still off. The rules, the alarm and the notice are then P13.6, and the console's
  setting P13.7. Until P13.5 is built and read, nothing may offer the switch.

## Amendment B (the Table, 2026-12-25) - P13.5 reviewed REDO: three musts; the phase is held for the commander

P13.5 landed as one commit behind the gate green both ways (2334 tests on SQLite, 3115 with PostgreSQL, the
engine's 4943) and was read by a fresh reviewer (docs/review/2026-12-25-P13.5.md): of the five musts before,
four closed and one in part; three new musts. No road was found by which an opener waits for good unless
somebody with root's rights stops the product's processes; nothing but the product's own listener is ended; the
switch is off and nothing outside a test turns it on. On the rig its real tests showed what the design's change
was for: an agent's own process refused, and the short command it runs, and that command behind a shell; the
same from a person's process let go. Two tasks and two verdicts of REDO have shown that the open questions are
no longer of building but of what the refusal is to be. The Table rules what needs no word and holds the rest:

- B-1 (held for the commander: what an agent begins). The first new must: a browser or an editor that an agent
  opened is refused, and so is all a person then does inside it, and a person's own command typed in an agent's
  terminal - for as long as the agent's tree is held. A-1 said a tree marked benign is never refused; the mark
  is on a tree of the watch, not on a program, and a program an agent began is the agent's child. Decision 2's
  two sentences meet here - "only a process in an agent's tree" and "a person at the keyboard is never refused"
  - and they cannot both hold. Either what an agent begins is the agent's, and a person who works through it is
  refused with it; or programs a person sits at are let go whoever began them, and an agent that opens one
  reaches the place through it. This is not the Table's to take by itself: it is what the refusal is.
- B-2 (held for the commander: an agent not known by its name). As built, refused is a tree known by its
  program's name - five agents' names and one the engine judges by more - and no other. A tree found by its
  rhythm is not refused: the rule that finds it calls itself a finding and not a verdict, and an editor has the
  same rhythm. The builder took that side and the reviewer agreed. What is lost is the commander's own first
  reason for the product: an agent nobody has named, or one built in private, is watched and never refused. The
  other side refuses on a finding that may be an editor.
- B-3 (held for the field). Nothing of this is measured on any machine but the rig. The measure's script waits
  for the commander's run on his Linux machine (ADR-0026 decision 7, Amendment C-2 for how it is ended).
- B-4 (ruled; built when the phase goes on). The second and third musts and the shoulds need no word and are the
  next task's: what was refused is told by the place it was refused in, also where the helper is replaced or the
  switch taken back, and the totals stay in the watch's state; the finding of late answers says how many were an
  agent's only where it was read, and otherwise that it is not known; the helper says a listener's end was seen
  only where it held its handle; a listener never outlives the product - the service's look knows the guard and
  the listener, or says that it cannot see them; a program known by a name it wrote itself is in doubt and not
  refused; a bare name is not a mark where the program lies outside the places an agent is installed to; a
  stand-in test never reaches a process of the machine; README's sentences on waiting, on a parent that ended,
  and on the cost (the walk's own numbers, not the measure's) are made true; the command that prints the
  installation's record prints beside the lines that the chain is not checked.
- B-5 (where P13 stands). Built, switch off, not merged as working: the helper's second listener, its guard in a
  session of its own, the answer from the watch's record and from the opener's parents read at the event, the
  lines of what was refused and of every way the refusal stops holding. Not built: the rules, the alarm and the
  notice of a refusal; the console's setting; the policy's road. Nothing may offer the switch.
