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
