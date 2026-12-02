# HANDOFF - P4.1  protected paths, watched: the engine on Linux  (ADR-0014; 2026-12-02)

Task: build ADR-0014's decisions 2, 3, 5, 6 and 7 in the engine, for Linux. Read first
docs/specs/ADR-0014-protected-paths-watched.md, docs/measurements/2026-12-02-protected-paths.md and
docs/specs/PROTECTED-PATHS.md; then, in the engine, how a system's own events become lines and are
joined to an agent's tree: engine/raqib/procevents.py (a helper of the watch's own; its long first
words are its spec), engine/raqib/host.py (the watch, its lines of source os, its holes),
engine/raqib/rules/catalog/PERSIST-AUTOSTART.yaml (a rule on a file line). The engine is ours to change
here (D-9): work in engine/ as its own code is written - measured, bounded, every loss counted and said.
Scope:
  engine/   tests/   README.md

Expect:
  E1 Decision 2: the watch reads the protected places from a file in its home (its form judged; a
     bad file is a hole, said, nothing of it used); a helper of the watch's own holds the marks.
  E2 Decision 3: marked folder by folder, a folder made inside marked when told; the marks bounded;
     a place past the bound, not there, or whose mark cannot be set NOT protected, said.
  E3 Decisions 2, 5: each reach a line of source os, tool file: what was done, the place's label, the
     process; placed in an agent's tree by the watch's own record of processes, or marked not
     placed; a reach by nobody's agent not kept; nothing outside a place kept.
  E4 Decision 6: PROTECTED-PATH (high) and PROTECTED-PATH-UNPLACED in the catalog, fixtures both ways,
     by the engine's own fixture runner. Nothing refuses an open (D-1).
  E5 Decision 7: marks lost, events lost, a file system that gives none - said by the place's label.
  E6 Tests: units with the kernel's side passed in; a test of the real helper as root where it can
     (skipped, said, where not root): a child reads, writes, makes, renames, removes in a place and
     in a folder inside. The engine's own tests hold. The helper's first words are its spec.

ASCII outside docs. No real name, address or path of this machine in any file. No exploit code or attack
steps. Gate green both ways. Install nothing. No file of docs/ but your questions.
Questions: docs/review/2026-12-02-P4.1-questions.md. ONE commit: `landed: P4.1 ...` or `STOP: ...`.
