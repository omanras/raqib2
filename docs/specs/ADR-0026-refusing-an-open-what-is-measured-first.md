# ADR-0026 - refusing an agent's open of a protected path on Linux: what is measured first

The Table, 2026-12-23. Decisions D-1, D-7, D-17, D-18; CLAUDE.md rules 4, 5, 6, 7, 10; docs/ROADMAP.md Phase 5;
ADR-0014 (protected paths, watched) and docs/specs/PROTECTED-PATHS.md.

## Status

Accepted by the Table under D-17; the commander's to overrule. This ADR rules a measure and no design: nothing
under `raqib2/` changes in its task, and D-1 stands - no code of the product stops anything. The design of the
refusal is a later ADR, written on this measure's numbers. Built as P13.1.

## Context

The commander ruled one act for the product (D-7): refusing an AI agent's open of a path a person protected, on
Linux and macOS, after it is measured; macOS is set aside (D-18). Rule 7 asks that what an operating system
gives is measured on a real machine before a design rests on it. Read on the rig, nothing marked and nothing
refused: its kernel is built with the permission events on opens and answers their opening to root. What such an
event carries, what it costs every open, what a listener that dies or sticks does to the programs that wait on
it, and what it does not see, are not known here: a design written without them would promise what the system
may not give.

## Decisions

- 1 (a measure alone). P13.1 writes a script and a paper. It changes no file of the product, adds no dependency,
  and is run by a person at a machine, never by the gate, the console or the agent.
- 2 (what is measured first). The kernel's permission events on opens, as a listening program of root's: they
  need no module and no program loaded into the kernel. Named and not measured in this task: a program at the
  kernel's security hooks; the paper records only whether the machine's kernel offers it.
- 3 (the probe's rails). The script watches only folders it made itself, under a temporary folder of its own:
  never a mount, never a whole filesystem, never a path it did not make, and it refuses to start where it cannot
  show that. It answers every event that is not of its own children by letting it go, at once. A guard of its
  own ends the listening after a bound, whatever else happens, so that no program of the machine is left
  waiting. It takes its bounds as numbers a person can lower, leaves nothing behind, and says at its end what it
  removed. A test that needs no rights holds the rails: the refusal to watch a path outside its own folder, and
  the bound.
- 4 (what is measured). Each printed by the committed script, as a number with its count or as seen / not seen:
  (a) an open by a child refused when the listener says so, and what the child is told; (b) what an event
  carries - the opener's process number - and whether its program and its parents can be read before the answer
  is given, and what is read where the opener is gone or its number given to another; (c) what an allowed open
  costs with a listener against without, the median and the slowest hundredth over a stated count; (d) what
  becomes of an open that waits when the listener ends, and when it is stuck for a bounded time; (e) whether the
  listener's own opens of a watched file come back to it as events; (f) what the queue of waiting events and the
  count of watches are bounded by; (g) the same for an event on reading, beside the one on opening.
- 5 (what it could not see). Measured as seen / not seen, and named in the paper in the product's own words of
  what is not seen: content reached by a handle opened before the watch began; by a second name of the same file
  outside the watched folder; a file moved out of the folder; a file made new under it after the watch; a file's
  content mapped in memory; a handle given by another program. The paper says each outcome and no way of making
  it.
- 6 (the paper). docs/measurements/2026-12-23-refusing-an-open.md: the machine (the rig is a virtual machine;
  its kernel named as the machine gives it, and it is no distribution's own), every number with its count and
  its command, and NOT measured said as such: a distribution's own kernel; the commander's Linux test machine; a
  container or another mount namespace; a network file system; the kernel's security hooks; macOS.
- 7 (the field's word). The same script run by the commander on his Linux test machine is the field claim of
  this phase. Until it is read, a design may be written on the rig's numbers and no refusal is merged as
  working.
- 8 (what the design will have to answer, not answered here). Which opener is an AI agent at the instant of the
  open, by rule and without a model (rule 3) and without the server (rule 5); what the person and the
  administrator are told of a refusal; what the agent does when it cannot answer in time - it lets the open go
  and says so (rule 4) or holds it; how the switch is given and taken back from the console (D-20).

## Measured and not measured

Measured before this ADR, on the rig alone: that its kernel is built with the permission events and that root
may open a listener; nothing was watched. Everything else is P13.1's to measure.

## Amendment A (the Table, 2026-12-23) - P13.1 reviewed NEXT; what the design must not promise; leavings P13.2

P13.1 landed as one commit; the gate was green on SQLite by the builder (2156 tests) and with PostgreSQL by the
Table on the same tree (2812). A fresh reviewer read it with P12.4 (docs/review/2026-12-23-P13.1.md): no must,
and no road found by which a watch outlives both its guard and the kernel's timer. Measured on the rig alone, a
virtual machine whose kernel is no distribution's own (docs/measurements/2026-12-23-refusing-an-open.md): a
refused open is told EPERM, 1000 of 1000; the opener's number, program and parents were read before the answer,
1000 of 1000; an open costs a median of 0.8 microseconds with no listener, 37 with a listener that allows at
once, 126 where the opener's program and parents are read first. Ruled under D-17, the commander's to overrule:

- A-1 (what the design must not promise). On these numbers the design of the refusal promises none of these:
  that a refusal holds whatever happens - a listener that ended, was ended, or whose queue overflowed (16384
  events) refuses nothing, and an overflow names no file and no count: each is a finding of its own; that a
  refused making changed nothing - an empty file of the new name is left; that the content is out of reach - not
  seen were a handle opened before the watch, a second name outside the folder, a file moved out, a mapping
  after its opening, and a file in a folder made new inside, and of a handle given to another program only the
  giver's opening; that it costs nothing; that a stuck agent harms nobody - every opener waits as long as it is
  stuck; that a number names the opener once the opener has ended; that the agent may freely open what it
  watches - its own opens come back to it; anything of a distribution's kernel, a container, a network file
  system or the commander's machine.
- A-2 (S-6; before the field's run). A hang-up is met as the other signals are: the script's folder is removed
  and what was removed is said. A person's session that drops leaves nothing behind.
- A-3 (S-7, S-8). That a refused open kept the file's content is measured as content, at each open, and counted
  so. The check run before all else takes a reading as well as an opening.
- A-4 (the builder's q-1). The script reads the system's three settings that bound a listener and prints them,
  said as read and not measured. It never reaches a bound: that would take what other listeners of the machine
  may need.
- A-5 (T-4, T-5). The test holds the five rails the review names as loosenable with it green, and the guard's
  and the timer's tests rest on events the test gives, not on real seconds (ADR-0023 Amendment S).
- A-6 (W-5 to W-7). The measure is run once more on the rig with the mended script, and the paper is written
  from that one run, whose printed output is kept in the tree beside the paper so that every number can be
  checked. A second run is said only where its output is kept too. What was measured on opening alone is said
  so, and listed as NOT measured for reading.
- A-7 (the field's run; q-5). For the commander's machine: the first check alone; then all with the counts
  lowered; then the defaults. He is told before he runs it that the script's watches count beside those of any
  other listener of root's on that machine, and that it is not to be run on a machine that serves anyone.
- A-8 (confirmed as built). The whole of decision 4 (d); the kernel's timer behind the guard; NOT measured said
  where a process number does not return.

## Amendment B (the Table, 2026-12-23) - the rig's numbers are the kept run's; P13.2's part reviewed NEXT

P13.2's part of this ADR (A-2 to A-6) was read by a fresh reviewer (docs/review/2026-12-23-P13.2.md): the five
rails held, no road found that leaves a watch with no one answering, the paper agreeing with the kept output.
Ruled under D-17, the commander's to overrule:

- B-1 (the builder's q-17; Amendment A corrected). The rig's numbers are those of the one kept run
  (docs/measurements/2026-12-23-refusing-an-open.txt): an open costs a median of 0.8 microseconds with no
  listener, 34.2 with a listener that allows at once, 98.4 where the opener's program and parents are read
  first. The 37 and 126 that Amendment A's head quotes were of the earlier run, whose output was not kept; they
  are not to be quoted. A-1, what the design must not promise, rests on neither pair and stands.
- B-2 (S-6). The terminal's quit is met as a hang-up is, and the two narrow moments the review names are closed:
  at any signal a program can meet, the folder is removed and what was removed is said.
- B-3 (Q-1, W-3, W-4). Where a watch is refused the script asks for no more, says so, and does not print that
  the bound was never reached. The paper claims of the kept file only what that file holds.
- B-4 (no measure run again). B-2 and B-3 change the script's ends and words and no measure: the kept run
  stands, and the paper says which state of the script printed it.
- B-5 (the field's run, as told to the commander). As root, on his Linux test machine alone: the first check;
  then all with lowered counts; then the defaults. Its output is the field's word of this phase.

## Amendment C (the Table, 2026-12-24) - the measure's script and two signals at once

The test of the script's ends hung in 2 of 280 cases on P13.4's gates. Read by the reviewer, not run: no watch
is left by it - the guard and the kernel's timer are other processes - and the likely cause is the test's own
stand-in, whose wait is not ended by a signal that falls just before it begins. Ruled under D-17:

- C-1 (S-9, T-8). A signal that falls just before the script begins a wait is met at once. The test reads the
  script's output with a bound of its own.
- C-2 (for the commander's run). To end the script: one interrupt, and wait - the listening ends within its
  bound of sixty seconds at most. It is not ended by the signal no program can meet, and its folder is not
  removed while it runs. Where it does not end, the same interrupt is given once more.
