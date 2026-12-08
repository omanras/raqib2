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
