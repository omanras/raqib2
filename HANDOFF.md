# HANDOFF - P4.2  protected paths, watched: the engine on Windows  (ADR-0014 decision 4; 2026-12-02)

Task: build ADR-0014's decisions 2, 4, 5 and 7 in the engine, for Windows, beside what P4.1 built for
Linux. Read first docs/specs/ADR-0014-protected-paths-watched.md with its Amendments A and B and
docs/measurements/2026-12-02-protected-paths.md (its Windows part is what you build on); then in the
engine: engine/raqib/protected.py and engine/raqib/host.py (the places' file, the lines, the placing,
the holes - the same for both systems), and how the engine reads a Windows log and joins its events to
a tree today: engine/raqib/eventlog.py, hostwin.py and the watch's following of the system's events.
The engine's count moves to 0.19.0+r2.3 (D-9), with tests/test_engine_base.py.
Scope:
  engine/   tests/   README.md   raqib2/engine.py (the count alone)

Expect:
  E1 Decision 4: where a place is protected the audit of the file system is turned on if off, said,
     and off again at the end only if the watch turned it on; where it cannot be: NOT protected, said.
  E2 An audit entry of the watch's own on each place - for everybody, the reaches measured,
     inherited - set touching no other entry, and removed, it alone, when the place is no longer
     named or the watch ends. A place that is a link, not there, or on a share: NOT protected, said.
  E3 The Security log read for the file events that name a place, each a line as P4.1's are (what was
     done, the label, the process and its program), placed by the watch's own record or marked not
     placed; an event naming no place read no further; the same two rules judge them.
  E4 Decision 7: the log turned over, events lost, the audit turned off by another, the entry gone -
     each said by the place's label.
  E5 Tests: units with the system's side passed in, run on Linux; tests/windows_rig.py reads the real
     thing on GitHub's Windows: a place named, a child reads, writes, renames and removes in it and in
     a folder inside, each told with its label; the entry and the audit as they were at the end.

ASCII outside docs. No real name, address, path or SID of a machine in any file. No exploit code or
attack steps. Nothing refuses, delays or answers an open (D-1). Gate green both ways. Install nothing.
Questions: docs/review/2026-12-02-P4.2-questions.md. ONE commit: `landed: P4.2 ...` or `STOP: ...`.
