# ADR-0028 - the field's first word after 0.22.0: GitHub's machines and the commander's server

The Table, 2026-12-25. Decisions D-9, D-17, D-23; CLAUDE.md rules 4, 7, 10, 11; ADR-0015 D-0 (nothing merges
until GitHub reads it); ADR-0017 Amendment A (the store's move); ADR-0005 (the installs).

## Status

Accepted by the Table under D-17; the commander's to overrule. Built as P14.1, on the stack's tip without the
refusal's code (claude/P13.1), which is held (ADR-0027 Amendment B).

## Context

Since 0.22.0 nothing was read on any machine but the rig: GitHub started no job, and the rig is a virtual
machine that runs everything as root. On 2026-12-25 the repository was made public (D-23), GitHub ran two
branches, and the commander installed the stack's tip over his server of November. Read there:

- F-1 (GitHub, Linux, the stack's tip). One test failed - a customer's store made by its directory's owner
  changes a file's owner, which only root may - and the job was ended at its twenty minutes, the tests alone
  having taken thirteen.
- F-2 (GitHub, Windows, the stack's tip). Five test files were not loaded: three ask for a zone by its name, and
  that system's Python holds no zones; two of the stores' files, their cause not read yet.
- F-3 (GitHub, Linux, the first unmerged branch). The gate was green and a test of the notice run as root failed
  after it, on a line of the service's own journal.
- F-4 (the commander's server). A store of the form 8, kept by a real console since November, was not moved: the
  first step failed and said only "the database failed (OperationalError)". The same move of a store of the form
  8 made on the rig ended well, so the cause is in that store or that machine and is not known. The install put
  the code before back and left the service stopped; it had been running, and the install's words were that the
  unit "is left as it was".

## Decisions

- 1 (tests and the rights they are given). A test that needs root says so and is skipped, and counted, where it
  has none; it does not fail there. What it holds as root it still holds. The gate's own count of what was not
  run says them.
- 2 (a machine with no zones). The console on a machine that holds no zones shows UTC and says so (ADR-0025
  decision 3). Its tests of named zones are skipped and counted on such a machine, with the reason; no
  dependency is added to give Windows zones, since no console runs there.
- 3 (the two stores' files on Windows, and the notice's test). Their causes are read in GitHub's own output
  first and mended at the cause; where the cause is a thing only Linux has, the test is skipped and counted on
  Windows.
- 4 (the move says what the database said). Where a step of the store's move fails, the command says the
  database's own words beside the kind of the failure, at the machine, to the one who runs it: without them a
  person can do nothing. They are said on the terminal alone, never kept in a record and never sent. The same
  for the split's steps.
- 5 (a move run again). A step that failed and left tables or indexes behind is taken up by the next run (the
  command's own promise that running it again is harmless): tested for each step, with what a failure in its
  middle leaves.
- 6 (the install's words). Where an install stopped the service for a move and ends without starting it, it says
  that the service is stopped, that it was running before, and the one command that starts it; never that the
  unit is left as it was.
- 7 (the workflow's time). The Linux job and the Windows job are each given forty-five minutes: the tests grew
  with thirteen phases. A test of the tree holds the two limits, so the builder of P14.1 changes the two numbers
  in the workflow and that test together, by this ruling; nothing else of the workflow is its to change.
- 8 (the merge). When the stack's tip is green on GitHub on both systems, the Table merges the stack into main
  in order, phase by phase, each with its number and its changelog entry. Each entry says that GitHub read the
  stack at its tip and not at that phase's own commit, and names what F-1 to F-4 found. The refusal's code is
  not in what is merged.
- 9 (what waits for the commander's machine). F-4's cause. The command he was given prints the names of that
  store's tables and indexes and the machine's database library's number, and nothing of what the store holds; a
  copy of the store is kept on his machine. Until it is read, decision 4 is what makes the next failure tell its
  cause.

## Measured and not measured

Measured: F-1 to F-4, each on the machine named. NOT measured: the cause of F-4; the stack on Windows beyond the
loading of its tests; any branch between the first and the tip on GitHub.

## Amendment A - the Table's rulings on P14.1's stop and questions (2026-12-25)

P14.1 built decisions 1 to 7 and stopped, rightly, where decision 2 met the gate: the gate is red on any skip of
this repository's own tests, and decision 2 has tests skipped. The fault is the Table's: decision 2 was ruled
without reading the gate. Taken under D-17, the commander's to overrule.

- A-1 (S-1: the gate and a skip). The gate takes a skip of this repository's own tests only where three things
  hold together: its reason is one of the fixed reasons tests/needs.py gives; the gate itself, by its own look
  and not by the test's word, finds that this machine lacks the thing that reason names; and the count of such
  skips is said in the gate's own line, by reason. Any other skip is red, as before. So on a machine that holds
  zones and owners nothing may be skipped, and nothing new can hide there. Where the gate's look and a skip's
  reason disagree, red.
- A-2 (q-1, q-2, q-3). Taken as built: what needs root stands in the file the gate collects as root alone; what
  needs the lock, a folder's mode or a socket of a path stands in files the gate collects on Linux alone; the
  four tests that are another user for a while are skipped where the system has no such thing, under A-1.
- A-3 (q-4, q-5: the workflow). The Windows job is given one hundred minutes; the Linux job keeps forty-five.
  Read on GitHub, on P14.1's commit: the Linux job ended green in seventeen minutes; the Windows job was ended
  at forty-five with the gate still silent, so nothing was learnt of what ran. The gate itself ends a run of the
  tests past sixty minutes and says where it stood: the job's limit must be longer than the gate's, or the gate
  never speaks. The workflow's own words that name the older limits are mended with them, and their test.
  Whether Windows is slow or stands still is NOT measured.
- A-4 (q-6: a split that failed before its mark). The split writes its mark first, in the first thing it makes,
  so that a split the database fails at any statement is removed by its mark at the next run and begins again.
  No store's form changes. A file that holds no mark is still not touched.
- A-5 (q-7: a store that met the older fault). Not built. A store is without a table's indexes only where a step
  of a move failed between the two on SQLite and was run again before this number; no such store is known. It
  costs speed, never an answer. Said in the changelog.
- A-6 (q-8, q-9). Taken as built: the driver's message in one line and its code, of PostgreSQL the primary
  message alone, kept beside the error and not in it; said by the whole of the move and of the split.
- A-7 (q-10: a service that is starting). The install stops a unit that is starting as it stops one that is
  running, before a move, and says so in the same words: nothing begins to serve a store while it is moved.
- A-8 (Windows, as GitHub reads it). What GitHub's Windows says of P14.1's commit is read by the builder of
  P14.2 and mended at its cause, in the tests where the test is at fault and in the product where the product
  is. A fault that asks a design is returned, not answered.

## Amendment B - P14.1 and P14.2 reviewed NEXT; GitHub's word on P14.2; what is ruled (2026-12-25)

A fresh reviewer read both commits and found no must (docs/review/2026-12-25-P14.2.md). GitHub read P14.2's
commit: the Linux job green, twenty-four minutes. The Windows job red: the gate ended the tests' run at its own
bound of sixty minutes and could say of it only the last line the tests had written, fifteen marks of a test
passed; no test had waited past its own bound. The build and the rig after it were as expected, all their parts.
So on Windows the tests are slow or one stands still without a word: which, and where, is NOT measured. Decision
8's merge waits. Taken under D-17, the commander's to overrule:

- B-1 (Windows: the tests in parts). On Windows the workflow runs the gate's tests in four parts, four jobs side
  by side, each a fixed share of the test files by their sorted names, and no file in no part. The gate is told
  its part and says it in check (f)'s line - which part of how many, how many files - and a gate told no part
  runs all, as today. Every part must be green for the tip to be green; one part's failure ends no other. The
  build and the rig run once, in the first part's job. Each job has sixty minutes, and the gate's own bound for
  a run told a part is forty, so that the gate speaks before the job is ended. No test is left out: what a part
  does not run another does, and a test asks that the parts together are the whole.
- B-2 (a run the gate ended says where it stood). Where the gate ends a run at its bound it says how many tests
  had ended, of how many collected where the tests' own output says it, and the name of the last file the tests'
  output names - so that a run ended is not a run of which nothing is known. To that end the gate asks the
  tests' run for one line a file, not one mark a test.
- B-3 (q-5, SHOULD 1: the unit before a move). Before a store's move the install reads the unit's state. One
  that runs, is starting or is being started again is stopped; one that is stopping is waited for, to a stated
  bound; and where the state cannot be read, or the wait ends with the unit not stopped, the move does not go
  on: the install refuses, says what it could not read, and changes nothing. The words say what was read: "was
  starting" of a unit that was starting.
- B-4 (q-1, q-2, SHOULD 2, 5, 6: a making that failed). What A-4 gave the split is given to the adding of a
  customer and to the first making of a store: the mark, or the form's row, is written first, so that a making
  the database failed at any statement is finished or removed and begun again at the next run, as ADR-0023 A-7
  promised. A file of no byte at a place the same act makes is taken up as not yet made, never a link, never a
  file that holds a byte. A refusal of a file names the file.
- B-5 (SHOULD 3: the database's words on a database not tested). The driver's message is said only for SQLite
  and PostgreSQL, the two the gate runs. For any other database the kind and the code alone are said, and that
  the words are held back. The README's sentence is mended to what is true: PostgreSQL's first message can quote
  one value that did not fit; it is said on the terminal alone.
- B-6 (SHOULD 4, 8, 9). `split-store --end-before` says the database's words as the rest does. The gate's "not
  seen" line of the server's POSIX tests names what they now hold. The workflow's own words no longer call the
  repository private (D-23); CLAUDE.md's sentence stays the commander's.
- B-7 (written down, not built). q-4: the Linux job keeps forty-five minutes, shorter than the gate's bound;
  seventeen and twenty-four were read. q-7: a test of the engine (test_e3, of test_event.py) was red once in
  four runs of the gate on SQLite with no cause found: open, not passed. SHOULD 7: the count of skips Windows
  takes is bounded once Windows has been read. q-3: the mark's table on the databases not tested is NOT
  measured.

## Amendment C - P14.3 reviewed REDO, two musts; Windows read for the first time (2026-12-25)

P14.3 (165ed40) was read by a fresh reviewer: REDO, two musts, both in B-4 and both the Table's doing, which
ruled a making begun again in one sentence (docs/review/2026-12-25-P14.3.md). GitHub read the commit. The Linux
job: green, twenty-eight minutes. Windows, in four parts, each ended inside thirty minutes and each said what it
ran - the first reading of Windows since P4.6. Part 3: green, 667 passed, 11 skipped. Part 1: 11 failed of 529
run. Part 4: 4 failed of 439. Part 2: one test stood still past its five minutes and ended the run, so the files
after it were not run. The build and the rig: as expected in all their parts. What failed, read test by test:
the console judges no folder's mode on Windows and so served where the test waits for a refusal (the test that
stood still); a store's file and the key folder are made there with no mode of their own (0o666, 0o777 read
where 0o600, 0o700 are asked); a store's file held open cannot be removed there, and the removal's own lock is
not had (nine tests of store-destroy and of a store stopped); two tests did not end at their bound of real
seconds; one test of a named zone was not marked. Taken under D-17, the commander's to overrule:

- C-1 (the console is made for Linux; Windows is told so). The console's bundle is built for Linux alone and no
  number has shipped it for another system. What Windows showed is that there it judges no mode and no owner of
  its key folder or of a store's file. So: `raqib2 server run`, on a system that has no such modes, says in its
  first line, on the terminal and in its log, that the console is not made for this system and that the key
  folder, the stores' files and their owners are NOT judged here. It is not refused: the tests and a developer
  run it. The README says the same where it names the systems.
- C-2 (the tests of a fact of POSIX). Each test that failed on Windows for a fact of POSIX - a mode, an owner, a
  lock, the removal of a file held open, a refusal at the start that rests on a mode - is moved whole to a file
  the gate collects on Linux alone, as P14.1 moved nine, each named in the builder's paper with the fact it
  rests on. The gate's "not seen" line names them. Nothing else is moved: a test that fails on Windows for
  another cause is mended at its cause or returned.
- C-3 (the two tests of a bound of real seconds; the zone's test). Read and mended at their cause, as ADR-0023 S
  and T ruled of such tests: a test rests on its own clock, not on the machine's speed. The test of a named zone
  is marked as the others are.
- C-4 (must 1: a making begun again goes to the address given now). A run of `server init` or of `customer-add`
  that finds a making begun before reads the address it is given now. Where that is the address the row kept, it
  goes on as built. Where it differs, it goes to the kept address for nothing: it removes nothing there,
  replaces the row with this run's, says in words that what was begun at the older place is left as it is -
  naming the place as an address is shown, without its password - and makes the store at the place given now. A
  place that cannot be reached, or holds what no making marked, is never named as what to empty.
- C-5 (must 2: a link at the directory's own place). Refused, as the README says: never read through, never
  removed, never written through, with the file named. A test puts a link there.
- C-6 (q-2: two makings at once). A mark is written with its time, by the database's own clock where it has one
  and the server's otherwise. A run that finds a mark younger than two minutes removes nothing: it refuses, says
  that a making was begun so many seconds ago and may still be running, and when to run again. An older mark is
  taken as left, as built. Whether two makings truly at once then both end well is NOT measured; the README says
  what can happen and no longer only that it is not measured.
- C-7 (SHOULD 3, 4, 7). `server init` on a file that is no database names the file. The master page says of an
  adding refused at its file what was refused, in fixed words, and not "held already". Where the install's stop
  fails, the refusal gives the command that starts the service.
- C-8 (written down, not built). SHOULD 1: on a database server the mark does not say whose making it is; one
  database named for two customers is itself a fault the directory does not refuse: open. SHOULD 2: a green
  part's last line reads as a green whole's; the workflow shows four jobs, and check (f)'s line says the part.
  SHOULD 5, 6 and q-3: for the changelog. q-1 (a store made in some seventy-five commits): each part ended
  inside thirty minutes, so it waits. The skips Windows takes: 11, 11 and 21 in the three parts read; bounded
  once part 2 is read (B-7).

## Amendment D - P14.4 reviewed REDO, two musts; what is ruled, and where this ends (2026-12-25)

P14.4 (64c3171) was read by a fresh reviewer: REDO, two musts (docs/review/2026-12-25-P14.4.md). The two musts
of the review before are closed in what they named; one is open beside it. This is the second REDO of the making
begun again, which the Table opened in one sentence (B-4) and has since ruled three times. So its end is ruled
with it: D-6. Built as P14.5, after the console's frame (P15.1), which the commander asked for first. Taken
under D-17, the commander's to overrule:

- D-1 (must 1: the address given now, whole). A making, first or begun again, connects by the address it is
  given now and by no other: its user, its options and its password with it. The address a row kept is used for
  one thing, to tell whether the place - host, port and database, or a file's path - is the one given now; where
  it is not, C-4 stands. A test corrects a wrong user and a missing option.
- D-2 (must 2 and q-1: one bound on every system). The agent's request holds one bound on every system: each
  read and each write is given what is left of the request's bound and no more, so that a far side which stays
  silent, or gives a few bytes late and falls silent, is left at the bound, whether or not another thread's
  shutting wakes a blocked read there. The mend made in the tests' far side for Windows is taken back: the far
  side never ends by itself, on any system, and the tests hold on Windows what they hold on Linux. The README
  says what GitHub's Windows read and what is now so; that it holds on Windows is NOT measured until GitHub
  reads it.
- D-3 (q-2: a link to a store that is whole). `server init --unless-made`, at a link that leads to a store
  already made and whole, goes on as it did before C-5: it reads, makes nothing and says "made already". C-5's
  refusal stands wherever a making would write. So no install is stopped at a store that is whole.
- D-4 (the words: SHOULD 3, 4, 5, 6, 8, 9). Nothing is said to be made before it is made. A wrong address is
  named at the first run as at the second. The README's sentence of an adding run again is made true to C-4. A
  suffix sought and not found is named. The gate's line says what the twelve tests rest on and that whole tests
  went with them. A mark whose time is ahead says the true wait.
- D-5 (SHOULD 1, 2, 7 and q-6: the narrow roads). The write that removes a row left by a making removes it only
  while it is still being made, in that same write, and what it removed is read. A first run that finds its
  adding finished by another shows no code and says so. The test of a place taken is made with the real removal
  on SQLite, and its words read. q-6 and C-8's SHOULD 1 stay open and are said in the README: on a database
  server a mark does not say whose making it is.
- D-6 (where this ends). If a fresh reviewer finds a must in P14.5's making begun again, no fourth ruling is
  made: B-4 is taken back for `server init` and `customer-add` - their code and words as they stood before
  P14.3, the refusal naming its file - and the making begun again waits for a design of its own, written and
  reviewed before a line is built. The split's mark (A-4) and everything else of this ADR stand.
- D-7 (D-2 reaches the console's own calls). Read on GitHub, on the commit of the console's frame (3fb2680):
  Windows' part 4 red on one test, the console's call to an output, which "did not end at its bound" - the cause
  D-2 names, at another call, and red there once where the run before was green. D-2's rule is for every call
  the product bounds, the agent's and the console's alike: each read and each write is given what is left of the
  call's bound.

## Amendment E - P14.5 reviewed NEXT; the making begun again stays; one merge (2026-12-26)

P14.5 (356d41e) and P15.1 (3fb2680) were read by a fresh reviewer: NEXT, no must in either, and of the making
begun again, in its own line, "no must found" (docs/review/2026-12-26-P14.5.md). So D-6 takes nothing back: B-4
stays as P14.3 to P14.5 built it. GitHub read P14.5's commit: Linux green; Windows' parts 3 and 4 green; part 1
green, with the build and the rig as expected; part 2 red on three tests, all three new with P14.5 and all three
of a fact of POSIX - a link, and the removal of a file held open. That the one bound holds on Windows (D-2, D-7)
is now read there: the tests of the bound are green in the parts that hold them, with the far side never ending
by itself. Taken under D-17, the commander's to overrule:

- E-1 (Windows' three). By C-2: the three tests move whole to the file the gate collects on Linux alone, each
  named with its fact.
- E-2 (one merge, one number). Decision 8 is changed. The stack is merged into main in ONE merge with ONE
  number, 0.23.0, and one changelog entry that names each phase. Why: no phase's own commit was ever read by
  GitHub or installed by anyone - what was read, on both systems, is the tip; a number for each phase would name
  fourteen states nobody ran, and each would cost the rig an hour to gate. The entry says so. The merge is made
  when the tip is green on GitHub on both systems and on the rig both ways. The refusal's code is not in it.
- E-3 (SHOULD 1 to 5: what the README must say). The README's words of a making begun again are made true to
  what the reviewer read: that a first run slower than two minutes can end well just as a second removes what it
  made, leaving a customer that serves with no store, said by the console as missing; that a user given now with
  no right over what an older user made is refused at every run, and the way out; that the same database named
  another way is another place to the product; that a corrected user or option may see another schema and leave
  the half-made one where it is. Nothing of the code changes: each is narrow, loses no served customer's data,
  and a fourth round of the making is what D-6 was written to prevent.
- E-4 (SHOULD 6: what GitHub's green does not hold). GitHub's machines are given no PostgreSQL, so the tests of
  D-1, which need a database server, are run on the rig alone. The changelog says so.
- E-5 (open, written down). P14.5's q-1 (the agent's looking up of a name is not ended at the bound), q-2 (the
  script a new machine runs has no bound on the whole), q-3, q-4; C-8's SHOULD 1; SHOULD 1's gap itself, which
  asks the design of its own that D-6 names - not built until asked.

## Amendment F - P14.6 reviewed NEXT; one test that is slow on Windows (2026-12-26)

P14.6 (9a9d6c6) was read by a fresh reviewer: NEXT, no must (docs/review/2026-12-26-P14.6.md). GitHub read it:
Linux green; Windows' parts 1, 2 and 3 green - part 2 with the three tests gone to Linux alone; part 4 red: one
test waited past its five minutes and ended the run. It is the test that fails an adding at each of its seventy-
eight statements that write and runs it again each time. It was green on Windows on the two commits before;
where it stood when it was ended was the making of an index, not a wait. Read so: it is slow there, near its
bound, and passes or not by the machine's hour. Taken under D-17:

- F-1 (a test that fails every statement is made in parts). The tests that fail a making, an adding, a move or a
  split at each statement that writes are each given a parameter that shares their statements among parts, so
  that no one test runs longer than a part of its five minutes on the slowest system read. The statements, the
  assertions and the count are the same; a test holds that the parts together are every statement and share
  none. Nothing is moved to Linux alone for being slow: C-2 is for a fact of POSIX.
- F-2 (the review's SHOULD 2, 3, 4). The README's sentence of a write whose answer was lost is made true: the
  row is serving already and a next run is refused because the name is held. The gate's line and the head of the
  Linux-alone file no longer say "moved whole" of a test of which one case moved. A test reads the strip in the
  very answer that says a second factor is on.
- F-3 (carried). SHOULD 1 - the installation's "Each can lock everybody out", which now has nothing in sight for
  "Each" to point to - is P15.5's, with that page. SHOULD 5 - a browser that does not know the stylesheet's
  means prints the head of "About this page" alone - is accepted as it is and said in the README's words of the
  console.

## Amendment G - P14.7 reviewed NEXT; every job green; the merge, 0.23.0 (2026-12-26)

P14.7 (0aa7a1e) was read by a fresh reviewer: NEXT, no must (docs/review/2026-12-26-P14.7.md). GitHub read it:
every job green - Linux, and Windows' four parts with the build and the rig. So the condition of E-2 holds and
the stack is merged into main as 0.23.0, in the commit that holds this amendment. Carried, under D-17:

- G-1 (Windows' longest part is near its bound). Part 4 took thirty-three and a half of its forty minutes. The
  next task that touches the workflow makes Windows' parts six and has the tests' run say its slowest tests, so
  that what is slow there is read and not guessed at.
- G-2 (the least numbers of the move's steps). They are the rig's own, exact, where the whole test held a wider
  bound; green on Windows at this commit. If one is red there, the number is ruled then.
- G-3 (the README's words of the console's frame). With P15.5, where the README takes the new names: among them,
  that a browser which does not know the stylesheet's means prints the head of "About this page" alone.
