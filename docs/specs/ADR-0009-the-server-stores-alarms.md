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

## Amendment A (the Table, 2026-12-01) - P1.9 reviewed (STOP: rulings first; twenty-two findings, two high)

The packet is docs/review/2026-12-01-P1.9.md. Ruled under D-17; each is the commander's to overrule.

- A-1 (one head for a run of the engine; finding 1; Q3). For an endpoint, a run of the engine has one head: the
  last line counted of it, whichever run of the agent counted it. The first line of it in a new run of the agent
  continues where it names that head; begins where it names the run's start and nothing of the run was ever
  counted or held; and is otherwise a break, kept and shown - a line that names the start of a run already
  counted says that the run was sent again, a line that names any other place says that the chain has two heads.
  After a break the new run counts on from that line, so that one fork is one break. The last row held serves as
  the head only for a run of the engine that has no head kept (held before version 2). Each of the three has its
  test.
- A-2 (what a digest cannot say; finding 2). The engine's chain has no key: it shows that lines were dropped,
  added or changed by accident or by one who cannot make the chain again, and no more. One who ends TLS before
  the console - the organisation's own proxy - reads and can change what passes, and can pass a line as its
  digest alone. This is said in the threat model (T-4) and in the changelog, and open decision O-11 is made:
  each request signed with the endpoint's credential, so that what ends TLS can read and not change. Taken under
  D-17: built with Phase 4's API work unless the commander rules otherwise.
- A-3 (whole unless known quiet; Q2). The list is turned over: one short list of the kinds that are known to
  carry no alarm (decision 2's: a tree, a note, the watch's own lines, the engine's heartbeat), in one place. A
  line of any other kind - an alarm's, or a kind the list does not know - travels whole and is kept; so does a
  line that says `alarm: true`, a line that is no event, and a line whose prev is missing or not of the chain's
  shape. A kind nobody knows is shown on the Endpoint's page as a line, not as a finding. A test holds the quiet
  list against the engine's own kinds: a kind the engine adds is whole until it is listed.
- A-4 (a break that came as a digest; Q4). Confirmed as built: kept as a row of its digest with no bytes, and
  the page says that the line is on the endpoint. Asking the endpoint for it is Phase 3's.
- A-5 (a line held and come again; findings 5, 6). A line whose digest is held is answered held; it moves its
  run's head only where it follows that head, and where it does not the head stays, so the line after it breaks
  and is shown. It is counted as held whole only where the row held has its bytes.
- A-6 (a number, and a line the server refuses; finding 7, 14). One bound for n, in one place, the agent's and
  the server's. A line the server refuses is never sent for ever: a batch refused is sent line by line, and the
  line refused alone is passed as a gap with the server's reason, its own finding. A break's row says that its
  number is as the endpoint said it.
- A-7 (the page's words; finding 8, 12). The Endpoint's page says of lines held before this version that they
  are held whole, of every kind; "not kept" is said of a run begun before, and another word of a run whose value
  is not kept because a gap came without a digest; the runs are paged. The proof's word for not agreeing says
  both causes: the file is not the one this run read, or was changed since.
- A-8 (the tests; findings 3, 4). Two tenants with an endpoint of one name and a run of the engine of one id:
  neither sees nor moves the other's runs, values or chains; the walk's first tenant has a run. The test through
  agent, API and page runs on every database; the API's refusal of an entry that is neither a line nor a digest
  is tested, with the agent's answer to it.
- A-9 (confirmed; Q1, Q5 to Q9). The digest's shape; the fold as the run's value (stronger than decision 3's
  last chain value, which this amends) and the two tables; a run begun again; a line too long as a gap (finding
  13 stands as it is); `Store.take()` stays for the tests alone, and a test holds that nothing of the server
  calls it; the proof called by nothing until Phase 3.

## Amendment B (the Table, 2026-12-01) - P1.9b landed: its questions ruled

The builder's questions are docs/review/2026-12-01-P1.9b-questions.md. Ruled under D-17.

- B-1 (a kind nobody knows that says alarm; Q3). A line that says `alarm: true` is an alarm of its endpoint
  whatever its kind: counted among its alarms and shown with them, as a line of a kind not known. With the next
  task.
- B-2 (confirmed; Q1, Q2, Q4 to Q6). Heads are not copied, and a run sent again after a copy or a lost count
  says so once; a first line that names a place where nothing was counted or held is "names"; a refused line's
  gap moves no head; the start's read goes through the directory's own method, bounded; entering writes each
  leaving and the entry in one write.
- B-3 (the fixes are read once more). P1.9b was not reviewed again by itself. The reviewer of the next task
  reads its one head (A-1) and its one write (ADR-0008 C-2) with that task's commit.

## Amendment C (the Table, 2026-12-01) - P1.9b's one head, read with P1.10's review

- C-1 (a copy carries what the runs came to; finding 11). A copy carries, for each endpoint, its runs' counts,
  their values and the heads of the engine's runs, so that an agent is answered its true count after a copy and
  nothing counted is counted again in silence. This amends B-2's first clause and ADR-0002's list of what a copy
  carries. A test: a run with nothing held whole, copied, sent on - no line counted twice, no break.
- C-2 (a way nothing reaches; finding 12). The marking of heads when a run of the agent begins again is reached
  by nothing: it is taken out, or held by a test that reaches it, and which is said.
