# HANDOFF - P0.1 fixes  (ADR-0001 Amendment A; the review: docs/review/2026-11-27-P0.1.md; 2026-11-27)

Task: P0.1 was reviewed NEXT with seventeen findings. Build the rulings of Amendment A at the end of
docs/specs/ADR-0001-the-gate-and-the-engine-pinned.md, A-2 to A-12, each as its words say, and nothing else.

Scope:
  tools/gate.py  .github/workflows/gate.yml  pyproject.toml  tests/

Expect:
  E1 A-2: a URL's host as ruled; red tests for a variable before a real domain, a real domain before a
     variable port, a host before a brace or an angle bracket, an at-sign behind a variable; green for a
     host that is wholly one variable, and for a variable under an allowed name.
  E2 A-3: not-text files, symbolic links and tracked paths, each with its own words and its tests; the list
     of files that must be binary is there, empty.
  E3 A-4 and A-5: the tests' run as ruled (each outcome beside passed is red, with a test); a check that
     raises ends RED with every other check's line printed (a test with a raising reader and runner).
  E4 A-6: the module imported must be a file of the distribution read; a test with a stand-in for each.
  E5 A-7, A-8, A-9: the address rule (green tests for the three slice forms, red for an address after a
     key's colon), the allowed list, the key forms and names, the folder names, S-1-12-1; all tested.
  E6 A-10: the lines of what is not seen, word for word from A-10, each on a line of its own, tested.
  E7 A-11: the workflow and pyproject.toml as ruled; tests hold the limit, the group, the kept-no-credential,
     the branches, and that pytest's version is read from pyproject.toml and typed nowhere in the workflow.
  E8 A-12: finding 13's three tests; git's own words in (g); one way of counting lines.

Build offending samples from parts at run time, as before. ASCII everywhere. No real name of anything.
Gate: `PYTHON=$VENV/bin/python tools/gate.sh` green ($VENV as the Table names it). Install nothing.
Design questions go to docs/review/2026-11-27-P0.1-questions.md (append), not into the code.
End with ONE commit, `landed: P0.1 ...` or `STOP: ...`, on this branch; the tree clean.
