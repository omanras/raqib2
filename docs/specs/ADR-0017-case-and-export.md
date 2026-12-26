# ADR-0017 - investigation, second: a case and its export with a manifest of hashes

The Table, 2026-12-08. Decisions D-1, D-2, D-10, D-12, D-17, D-20; CLAUDE.md rules 3, 4, 7, 8, 11;
docs/ROADMAP.md Phase 3; docs/THREAT_MODEL.md T-5, T-7, T-11, T-18; ADR-0009, ADR-0015 decision 1, ADR-0016.

## Context

An investigator gathers what bears on one matter and hands it on. The console holds kept lines, its own
findings, each run's count and chain value, and the administrators' record (ADR-0016's context); it holds no
case, no way to give a set of these out, and no check of its own findings' chain. This task asks nothing new of
an endpoint: the collection on request waits, and so does retention. No key of the product exists (O-5, O-12),
so nothing is signed, and what a manifest can and cannot prove is said in plain words. This branch stands on
P5.1's, which is not merged: GitHub is not running (ADR-0015 D-0).

## Decisions (each under D-17, the commander's to overrule)

- 1 (what a case is). A named set of one tenant's kept lines, server's findings and runs, with notes. A note is
  added and never changed, with who and when, bounded, shown as text. A case is open or closed; a closed case
  takes nothing more and is not opened again - a new case is made from it, with its items, as an act of its own.
  A case is never deleted: it holds no evidence of its own, and its acts are in the record. An analyst and an
  administrator make, add, note and close; an auditor reads; a provider's operator works inside the one customer
  entered, each act in that customer's record. Each act is one line of the record, written in the act's own
  transaction. Opening a case's page is a reading, under the hour's bound (ADR-0016 A-7).
- 2 (how things are added). From the timeline and the search, by their order numbers, in a request's body. What
  a page showed can be added whole - never more than its bounded sources gave. A case holds at most 2000 kept
  lines, 2000 findings, 500 runs and 48 MiB of lines; past a bound the adding is refused in words that name the
  bound, and nothing of it is added. A key the tenant does not hold is answered as a key of another tenant is:
  not held, with nothing said back. A thing added twice is one item, and the page says so.
- 3 (what the export is). One archive, made when asked: each line exactly as kept, byte for byte, with the
  server's own columns beside; the server's findings as kept, with the links of their chain over the case's
  range; each run's count, how many lines are whole, and its chain value or that it is not kept, with the rule
  that makes a file into that value, in words; the record's lines of the case's acts; the case, its items and
  notes; when, by whom, the export's number, and the heads of the record and of the findings then; fixed words
  of what it is and is not; and a manifest naming every other file with its SHA-256, in the form the common tool
  reads. The manifest's own SHA-256 is shown on the page, written in the record, and said in a finding of the
  server's own - so that it leaves by the output and reaches a reader by a second road.
- 4 (the bytes). The standard library alone. Stored, not compressed; names sorted; one fixed date; nothing of
  the system that made it. The same case exported twice gives the same bytes in every file but the two that must
  differ - what says when and by whom, and the record's lines, which now hold the earlier export - and so the
  manifest. A test exports twice and compares.
- 5 (bounds). An archive is at most 64 MiB and its making at most 120 seconds; at most two are made at once and
  another is refused in words. At a bound nothing is given, the page names the bound, and the refusal is a line
  of the record: an archive is never cut in silence. Where the findings' chain over the range is past its own
  bound it is left out and the archive says so.
- 6 (where it lives). Made in memory and given once. Never written to the server's disk, never kept.
- 7 (who exports). An analyst and an administrator, by a guarded act: the password again, and the code where the
  second factor is on. Not an auditor. An open case can be exported, its state said; only a closed case's
  archive is called final. The record holds who, the case, the counts, the bytes and the manifest's digest -
  never a line's content.
- 8 (one tenant). Every read takes the tenant first, from the seat, by keys within it; the archive holds nothing
  of another tenant. The tests use two tenants with the same names, rules, order numbers and cases.
- 9 (what the export says it does not hold). In the archive and on the page: the quiet lines are on the
  endpoint, counted and not held (D-12); whose a tree is stays on the machine; each line is what an endpoint
  said; nothing was removed by age - retention is not built; techniques are as the endpoint's engine declared; a
  case is a chosen set, not all that is held; lines are an agent's own text, to be opened as text.
- 10 (no signature; what a manifest proves). Nothing is signed, and the archive says so. A reader can check that
  the files are those named and unchanged since the manifest was made - if the manifest's digest reached them by
  another road; each line's digest; the findings' chain over the range; the record's lines and their links where
  they are neighbours. A reader cannot check that the server held these lines as they were sent, that an
  endpoint's lines are true, that nothing was left out, or a run's chain value without the endpoint's own file.
- 11 (the verifier). A command of the product that checks an archive offline, the standard library alone,
  outside the server's code: the names against the manifest - none missing, extra or twice, none that leaves the
  archive, each stored, sizes bounded; each file's digest; lines, findings and record as decision 10 says; with
  an endpoint's file given by hand, each run's chain value and each kept line among its counted lines. It says
  the manifest's digest to be compared with the one received otherwise, and ends with one of three codes:
  agrees, does not agree, cannot be read. A test holds its derivations equal to the store's and the engine's.
- 12 (a store's check of its own findings). The store gains a check of its findings' chain over a range, as it
  has of the record.
- 13 (measured, and not). Measured here on SQLite and PostgreSQL at a case's bounds: the time and the bytes of
  an export, said in the task's questions file. Not measured: another system's own unzip; other databases; a
  case over millions of rows. Later, said: the agent's run kept with each line; an export by an API token; a
  second administrator for the heaviest exports.

## Amendment A (the Table, 2026-12-08) - P5.2 reviewed: REDO, one high in what it stands on; ruled

The packet is docs/review/2026-12-08-P5.2.md; the builder's questions are
docs/review/2026-12-08-P5.2-questions.md. Ruled under D-17; each is the commander's to overrule. P5.2b fixes
what follows; its fixes are read with the next task's review. GitHub is not running (ADR-0015 D-0).

- A-0 (measured by the Table: a number on main cannot be installed over the one before). Run here, on Linux with
  SQLite: a store made by 0.21.0's code (the fifth form), then main's 0.22.0 (the sixth). The installer's own
  command, `server init --unless-made`, ended 2: "the target is not empty ... nothing was written". The server's
  run ended 2: "the schema is version 5, older than this store's (6) ... open it once with the server first". So
  0.22.0 cannot be put over an installation of 0.21.0 by the product's own roads, and by the code's history the
  same has held for every number that moved the store's form since the server's run first read the store as a
  source. No test ran either road on an older store. Nothing is destroyed - both refuse and write nothing - but
  the installer has by then put the new code under the old unit, which then refuses to start. Told to the
  commander. It is mended on this branch (A-1) and cannot reach main until GitHub runs (ADR-0015 D-0).
- A-1 (G-1, high; G-2, F-1; ADR-0016 B-2 ruled again: who moves a store). A store is moved forward by one
  deliberate command of its own and by nothing else. It names the database, says each step - from which form to
  which, what it filled, how long - says before it begins that the move cannot be undone and that the number
  before will not open the store again, and refuses a store newer than the code, a store under a copy's mark,
  and a database that holds no store. The server's run never changes a store's form: on an older store it
  refuses, in words that name that command. The installer learns the store's form before it replaces anything,
  refuses then what cannot be moved, runs the move after the new code is in place and before the unit starts,
  and where the move fails leaves no new code under a unit that will start: the code before is put back, or the
  unit is left stopped, and it says which. `server init --unless-made` takes an older store as a store that is
  made. Held by tests that run the installer's road and the server's run on a store of an older form, both ways.
- A-2 (F-2, F-3, Q-7: the verifier's words). Every failure of form ends as cannot be read, in words, with no
  traceback; an entry marked as encrypted is refused. A file of the form that is missing is cannot be read. The
  last line names each check that was not made. Four codes, not three: agrees, with the manifest's digest
  compared to the one given; agrees with itself, where no digest was given - never the same code as the first;
  does not agree; cannot be read. The entries are counted from the archive's end record before they are parsed.
- A-3 (F-4, Q-8: an endpoint's files). More than one file can be given for an endpoint. A run whose chain value
  a given file makes is said proved by that file; a run that none makes, and a kept line found in none, are said
  apart as not proved by the files given - never as disagreeing: runs of one endpoint may have read different
  files, and a line is not yet tied to its run.
- A-4 (F-5, F-7, F-8, F-13: the pages and bounds). Past the hour's bound a case's page shows no more than the
  list of cases does, held by a test. A case not held is said as not held, never as an organisation with no
  case. A case holds at most two hundred notes, said with its other bounds, and the refusal at the archive's
  bound says what can be done. That the making's bound is judged between reads, and two at once counted in one
  process, is said.
- A-5 (F-6, F-9, F-11, Q-9, Q-10: what the archive says). It says each line is what an endpoint said, as the
  console holds it - never that it is held as it came. It says runs are as at the export. It says which columns
  of a finding its chained line covers and which it does not; that the store's own check written in it is the
  server's word of itself; and the verifier says it does not check that. The digest is not given in the answer's
  header.
- A-6 (F-10). A note and a name refuse the controls above the first hundred and twenty-eight and the characters
  that reorder what is read, with the words saying what is taken.
- A-7 (F-12: tests). The tests named hold the thing itself: no archive on a disk by any road of the page; two
  tenants whose lines, runs and chain values differ; an archive holding a silence; the pages asked by a second
  organisation for the first's case and order numbers.
- A-8 (part two: the fixes of P5.1b). G-3: an absence's blind time reaches to its end and the hold after it, in
  which the timer judges no silence; the quiet word is never shown where that touches the span. G-4: A-8 of
  ADR-0016 is amended - the words searched for travel in a body alone; a next page may carry them there. G-5: a
  seal ends an hour after it was made. G-6: before an entry of ours is taken away every part of its path is
  judged for a link, and a removal that fails is said and does not end the install without a word.
- A-9 (the builder's questions). Q-1: the export's finding is no alarm: confirmed. Q-2: the page after an act is
  a reading; the list is not. Q-3, Q-4: confirmed. Q-5: an adding refused whole: confirmed; an absence may be in
  a case. Q-6: one bound for the three readings: confirmed.

## Amendment B (the Table, 2026-12-08) - P5.2b landed

- B-0 (what was read). The gate here, as root, both ways, at P5.2b's commit: 1441 passed (SQLite) and 1599
  (PostgreSQL); the engine's own 4864 passed, 112 skipped. Nothing on GitHub (ADR-0015 D-0).
- B-1 (measured by the Table: the move, on stores an older number made). Run here on Linux: stores made by
  0.21.0's own code (the fifth form, SQLite) and by 0.22.0's (the sixth, SQLite and PostgreSQL), each holding
  one organisation and no line. On each, this branch's server refused to run, named the command and changed
  nothing; the command's check ended with its code for an older store; the move said each step and that it
  cannot be undone, and ended with the store at the eighth form; the server then started and stayed up. Not
  measured: a store that holds lines - the filling of the seventh form on what an older number truly kept; the
  installer's road on a real machine with its service; a large tenant.
- B-2 (the fixes are read once more). P5.2b was not reviewed by itself. The next task's reviewer reads: the
  command that moves a store and what it refuses; the installer's order - the form learned before anything is
  replaced, the service stopped, the move, and what is left where it fails; the server's run on an older store;
  the verifier's four codes and its words of what was not checked; an absence's hold and the quiet word; a
  seal's end; the entry's path judged for a link.
- B-3 (the builder's questions of P5.2b). Q-1: the name stands. Run by hand, the move asks nothing, and a move
  that cannot be undone should not rest on words read too late: the command moves a store only where it is given
  a flag that says the move cannot be undone; without it, it says what it would do and changes nothing. The
  installer gives the flag. Built in the next task. Q-2: the installer stops the service before the move and
  leaves it stopped where the move fails: confirmed. Q-3, Q-4, Q-5: confirmed.
