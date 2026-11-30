# ADR-0009 - the server stores alarms, and proves the rest

The Table, 2026-11-30. Decisions D-12, D-17; CLAUDE.md rules 4 and 5; ADR-0002 (A-1, A-3), ADR-0004 (decisions 3 and 4).

## Context

D-12: a heartbeat need not be stored; what is stored is the events that are not right - nothing but the alarms
that come from the endpoint. Two things D-12 left to be ruled when built: how a line dropped or changed on the
way is still seen when the server holds only some lines, and how the founding order's help for forensics is
kept.

## Decisions

1. What travels whole. The agent sends whole only the lines that carry an alarm - the kinds the Findings page
holds (the engine's findings, its holes) and a line that is no event at all. One list, in one place, with
ADR-0003 B-5's.

2. What travels as its digest. Every other line - a tree, a note, the watch's own lines, the engine's heartbeat
- travels as its digest alone, in its place in the run. The server checks each against the run's chain as it
checks a whole line, moves the run's count and its last chain value, and stores nothing of it. So a line
dropped, added or changed on the way still breaks the chain where it happened, and the break is shown as today.

3. What the server keeps. Of an endpoint: the time last heard and what it said of itself (one row, as today - a
beat is not a row); its alarm lines whole; for each run its count and last chain value. Of the lines not stored,
nothing.

4. The rest stays on the endpoint, and can be proven. The engine's file on the endpoint holds every line. When
it is collected for an investigation (Phase 3), its runs are worked out again and set against the count and the
last chain value the server kept: a file that was changed since does not agree. The Endpoint's page says how
many lines of each run the server holds whole and how many it only counted.

5. Shown. The Endpoint's page lists its alarms; where it showed every line it now says that the others are on
the endpoint. The Fleet and the Findings pages are as they were.

6. Tests. A run sent with its lines of both kinds: the store holds the alarms alone, and the count and the chain
value of the whole; a digest changed, dropped or doubled on the way is a break; a file collected later agrees or
does not; a second tenant sees nothing. On every database the tests are given.

## Not in this task

A bound on the engine's events file on the endpoint, and how long an endpoint keeps what the server did not
store (with Phase 3's collection); the collection itself.
