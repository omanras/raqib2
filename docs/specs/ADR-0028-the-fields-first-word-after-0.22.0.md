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
