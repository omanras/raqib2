# ADR-0006 - the engine brought in, and its first change: a record that does not grow without end

The Table, 2026-11-28. Decision D-9; CLAUDE.md rules 4, 7, 9; docs/measurements/2026-11-28-field-linux.md.

## Context

On the first real machine the engine's record of its rounds grew some 40 MB a day, and the engine has no bound
for it. That is a change the engine needs, the first; D-9 rules that at that moment its code is brought into
this repository, whole and as it stands at 0.19.0, and is developed here from then on.

## Decisions

1. What is brought. The engine's package, `raqib`, whole, from the public repository at 0.19.0 (commit
5ed39bd2a619bf5585da7fc131891926ed43b02a), to `raqib/` at this repository's root, under its own name, with its
licence (CC0) beside it. Nothing is changed in the act of bringing: a list of the digest of every file brought
is written at that moment and kept (raqib/BASE.sha256), and a test holds that a file not named as changed in
this ADR or a later one still has its digest. What the engine is from then on is that base and the changes this
repository's ADRs name.

2. Its tests. The engine's own tests that run without its rig are brought with it, under tests/engine/, and the
gate runs them with ours: the engine is not carried untested. The rig and the probes of the public repository
are not brought; the field's machines are this repository's rig. What a brought test needs and this gate does
not give is said, test by test, never skipped in silence.

3. The pin ends. The gate's check that the engine installed is the pinned one becomes: the engine imported is
the one in this tree, and no other is installed beside it. The engine says its version as its base and this
repository's own count of changes (0.19.0+r2.1); the endpoint's beat carries it, and A-8 of ADR-0005 reads: the
engine that runs is the one this endpoint's bundle carried. The endpoint's bundle carries a wheel of the engine
built from this tree.

4. The first change: the record of rounds bounded. The engine keeps its record of rounds within a bound (32 MiB
unless said, by a flag of the watch): past it the record is turned over once - the full file becomes the one
older file, replacing the one before - so that at most twice the bound lies on the disk. Each turning is said in
the engine's own notes and events (rule 4: what was dropped is said, with its first and last round). Every
reader of the record in the engine - its page, its report, its state - is read for what a turning does to it,
and holds. The service gives the flag its default.

5. Not changed here, and recorded. The engine's events file also grows; it is the sender's queue, and its bound
is ruled with the sender. A host of Kubernetes as candidate trees (ADR-0005 B-4). Everything the public
repository's Windows tasks added between 0.17.0 and 0.19.0 comes with the base, unread on a Windows machine by
this repository.

6. Measured. On the field's machine: the bundle installed over the one there, the engine's version in the
Fleet's column, and after a day the sizes of the record's two files.

## Amendment A (the Table, 2026-11-30) - the builder's stop answered (D-15), and how the engine lies in the tree

The builder of P1.6 stopped rightly and asked three things (docs/review/2026-11-28-P1.6-questions.md on its
branch). The commander ruled the first (D-15).

- A-1 (the allowance; D-15). At the bringing, every line of the engine's files that the gate's check of names
  and addresses finds is recorded - its file, its kind, the digest of the line - in one tracked list beside the
  base's digests. The gate passes such a line in an engine file only where its digest is in that list for that
  file; every other line, there and everywhere, is judged as before. A test holds that the list has no line the
  base did not hold, and that an engine file changed by a later task brings no new one.
- A-2 (where it lies). Decision 1's place is replaced: the engine is brought as the public repository lays it
  out, under `engine/`: `engine/raqib/` (the package), `engine/tests/` (its tests and their fixtures), its
  licence at `engine/LICENSE`. So its tests find the engine and their fixtures as they always did, unchanged,
  and its licence is not read as this repository's. The digests of the base are `engine/BASE.sha256`.
- A-3 (its tests). The engine's tests are run as their own run, from `engine/`, by the gate. The few that test
  the public repository itself - its own gate against its own checkout, its own packaging file - are not
  brought, each named in the list of what was left. Tests the engine itself skips on this system (they are of
  other systems) are counted and said in the gate's own line of what was not seen; the gate's refusal of skips
  stays whole for this repository's own tests. Because the engine's run takes minutes, the gate makes it where
  the tree under the gate differs from main in anything under `engine/`, and otherwise says that it was not run
  and why; a merge into main that touches the engine is made on a gate that ran it.
- A-4 (how the rest finds it). This repository's tests, its service in tests and its build import and run the
  engine of `engine/` and no other: the gate's check holds that no other engine is installed beside it. The
  endpoint's bundle carries a wheel built from `engine/`.

## Amendment B (the Table, 2026-11-30) - P1.6b reviewed (STOP for a ruling; seventeen findings, two high): the rulings

The packet is docs/review/2026-11-30-P1.6b.md. The allowance was read by the Table before this: every name after
a user's folder is a placeholder or a made-up one, the one Windows identity is the documentation's own, fifteen
public addresses are those of outside services, the rest private and link-local ranges; no person's name and no
machine of ours.

- B-1 (what more is brought, so that the engine is not carried untested; the builder's Q1). The files of the
  public repository that the engine's own unit tests read are brought with it, byte for byte, under engine/ at
  their own places: its README.md, tools/event_examples.py, tools/siem_content.py and siem/. Their lines join
  the base's digests and the allowance at this same bringing - the bringing is this task, whole, and the lists
  are closed when it lands. The rig and its tests stay out (decision 2), each file named. Tests that read the
  public repository's own documents and workflow stay deselected, as tests of that repository's papers and not
  of the engine. A-3's "few" is replaced by this.
- B-2 (the gate holds the lists; findings 1, 2, 15). The digest and the count of engine/ALLOWED, and the digest
  of engine/BASE.sha256, are constants of tools/gate.py: the gate fails where either file differs. An allowed
  line passes as many times in its file as the base held it, no more. The Table itself computes the base's
  digests from the public commit, apart from the builder, and writes in docs/measurements that it did.
- B-3 (when the engine's run is made, and what it says; findings 3, 4, 5). The run is made where the working
  tree - what git tracks and what it does not - differs from main under engine/, or in the root's
  pyproject.toml, or in tools/gate.py; and where main cannot be found. The gate fails where the count deselected
  is not the count of ids engine/LEFT lists, or where the engine's skips pass the count the gate holds; its line
  says how many files were not brought.
- B-4 (a changed module is tested by its own tests; finding 6). With B-1 the unit tests of event and of eventlog
  run. A test holds that the version's suffix of this repository's own form is read, and no other.
- B-5 (the record across a fault; findings 7, 10 to 13; Q5). At its start the watch reads the older file
  wherever the record gives no good line; a start from the first count while an older file lies there is a hole,
  said. A record absent or empty beside an older file says once what the older holds - a turning whose saying a
  crash lost is thus said at the next start. A bound below 64 KiB is refused; the owed newline is counted. A
  turning that failed is tried again only after as much growth again, and the state says the record's size. Only
  a regular file is read as a record. A turning made and said is not a hole; one that could not be made is.
- B-6 (an engine that is not the carried one; finding 8). The service gives the bound's flag only to the engine
  its bundle carried; of another it says, in ADR-0005 A-8's own line, that it watches without the bound.
- B-7 (the count means the code; finding 9). A test ties the count in the engine's version to the digests of the
  files changed: a changed engine file with the count unmoved fails.
- B-8 (words and smaller things; findings 14, 16, 17; Q4). The gate's line of what its check of the engine does
  not see says each thing the packet names. Every word that still says a pin says the engine of engine/. The
  root's README gives the by-hand commands as they now are. The tests the packet names.
- B-9 (the workflow; Q3). The three systems' workflow is the Table's to change at the merge: its time, the whole
  history it needs to find main, and its words.

## Amendment C (the Table, 2026-11-30) - the builder's second stop answered: the engine's two documents

The builder of P1.6c stopped rightly: the public README, brought as B-1 rules, holds letters that are not ASCII,
and nothing allowed the gate to pass it (docs/review/2026-11-30-P1.6c-questions.md on its branch).

- C-1 (the engine's documents are documents). Two documents of the public repository are read by the engine's
  unit tests when they are loaded: its README.md and its docs/GUIDE.md. Both are brought byte for byte, to
  engine/README.md and engine/docs/GUIDE.md. CLAUDE.md rule 12 keeps every file ASCII outside docs/, because
  documents may hold other letters; these two are documents, and the gate's check of ASCII reads them as it
  reads docs/ - those two files, by name, held unchanged by the base's digests - and every other file under
  engine/ as before. B-1's list gains docs/GUIDE.md.
- C-2 (the bringing ends here). Nothing more of the public repository is brought. A test file that still cannot
  be loaded for want of the rig is left out, named. A test that fails for want of the public repository's other
  papers, tools, workflow or packaging file is deselected, named with its need; the gate holds their count
  (B-3). What then runs is the engine's tests of the engine.

## Amendment D (the Table, 2026-11-30) - as it landed: what is not yet tested here, and the workflow

- D-1. Four files of the engine's unit tests cannot be loaded here for want of one more paper of the public
  repository (its threat model): the tests of its tree, its cross rules, its demands, and of its documents. C-2
  ended the bringing, and stands. Until a task of its own brings what they need and they run here, nothing of
  the engine that those tests hold - its rules' tree, cross and demands - is changed.
- D-2. Two of the engine's own tests of its version's form are deselected: decision 3 replaced the form.
- D-3. The count of the engine's own skips that the gate holds was measured on Linux. On another system it is
  another count: the engine's run is made on Linux alone until each is measured.
- D-4. The three systems' workflow still installs an engine by a pin that is gone, within ten minutes. It is
  changed, with the tests that hold its shape, by the next task; until then its jobs would fail, and no merge
  rests on them.

## Amendment E (the Table, 2026-12-02) - the engine changed a second time (ADR-0014); P4.1's three stops

The builder of P4.1 stopped at three things the gate held and its scope did not reach. Ruled by the Table and
made by it on the branch.

- E-1 (a document of the engine's that changed). The engine's README shows a report the code prints, and the
  catalog's two new rules change its count. The README is brought in step and stays a document - read as docs/
  is - while its digest is the base's or one the Table writes in the gate at such a change; the change is named
  among the base's changed files with its why.
- E-2 (the engine's skips). Measured again: 112 as root on Linux, and three more where the run is not root's,
  since the real path helper's tests need root. The gate holds 112 for root and 115 otherwise.
- E-3 (the count). The engine's version is 0.19.0+r2.2; the list of what changed at each count holds the second.
- E-4 (measured as root). GitHub's Linux job runs the path helper's own tests once more as root, after the gate,
  and a skip there is a failure.
