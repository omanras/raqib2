# HANDOFF - P1.6c  the review of P1.6b, fixed  (ADR-0006 Amendments B and C; 2026-11-30)

Task: make the engine's bringing and its bounded record as their review was ruled. Read, whole and first:
  docs/specs/ADR-0006-the-engine-brought-in.md "Amendment B" (B-1 to B-8) and "Amendment C" (C-1, C-2)
The packet it answers, for the detail of each finding: docs/review/2026-11-30-P1.6b.md.
The engine's source is the checkout the builder's brief names, at ADR-0006's commit: read there, write
nothing there.

Scope:
  engine/   raqib2/   tests/   pyproject.toml   packaging/linux/   tools/build.sh   tools/gate.py   README.md
  (tools/gate.py ONLY for B-2, B-3, B-8's line and C-1; README.md ONLY for the by-hand commands)

Expect:
  F1 B-1: the files the engine's unit tests read brought under engine/ byte for byte, their lines in the
     base's digests and the allowance; the rig's files left out, each named; the documents' tests
     deselected, each named. Say how many of the engine's tests now run, are skipped, are deselected.
  F2 B-2: the allowance's digest and count, and the base list's digest, constants of the gate; a line
     passes no more often than the base held it. Tests: an entry added, a line doubled, a base line moved.
  F3 B-3: the run made on the working tree's difference, on pyproject.toml and tools/gate.py too, and where
     main is not found; the gate fails on a count deselected that is not LEFT's, or skips past its count.
  F4 B-4 and B-7: the suffix read and no other; the count tied to the digests of the changed files.
  F5 B-5: the record across a fault, each case of the packet's findings 7 and 10 to 13 with its test.
  F6 B-6: the flag only to the carried engine; A-8's line for another.
  F7 B-8: the words; the README's commands; the tests the packet names. No skip of ours.

ASCII. No real name of anything in any file but what the allowance holds; no path of this machine. No file
of docs/ but yours. Gate: `PYTHON=$VENV/bin/python tools/gate.sh` green, with and without the database.
Questions: docs/review/2026-11-30-P1.6c-questions.md. ONE commit at the end: `landed: P1.6c ...` or `STOP: ...`.
