# HANDOFF - P0.1  the gate, CI, and the engine at a named commit  (ADR-0001; 2026-11-27)

Task: build what docs/specs/ADR-0001-the-gate-and-the-engine-pinned.md rules, and nothing else. Read it whole
first; its six decisions are the task, and its words for the gate's answers are the words to print.

Scope:
  pyproject.toml  raqib2/__init__.py  raqib2/engine.py  tools/gate.py  tools/gate.sh
  .github/workflows/gate.yml  tests/ (new files only)

Expect:
  E1 raqib2/engine.py names REPOSITORY, COMMIT and VERSION (decision 1); pyproject.toml has the one
     dependency at that commit; a test ties them. raqib2.__version__ is "0.1.0"; requires-python >=3.11.
  E2 The engine's check (decision 2) is a function of what it is given - a reader of the installed
     distribution that a test can stand in for - with the three answers word for word, and the line of what
     it does not check. A test asks the real installed engine too and expects THE PINNED ENGINE.
  E3 Checks (a) to (g) of decision 4, each a function over a root and its list of files, each with a test
     green on a made-up tree and a test red for every kind of offence the decision names (and for the
     near misses: a version of four numbers is refused as an address; `12:34:56` is no address).
  E4 The gate's output and its exit (decisions 3 and 5), tested by running it on made-up trees.
  E5 The workflow (decision 6); a test reads it: no commit and no engine URL typed in it, the macOS job's
     condition, `contents: read`, and that the install line reads pyproject.toml.
  E6 Standard library only in raqib2/ and tools/. ASCII everywhere you write. No real name of anything.

Gate: `PYTHON=$VENV/bin/python tools/gate.sh` green ($VENV: the Python the Table names when it starts you,
with pytest and the engine at the pin; tools/gate.sh runs "${PYTHON:-python3}"). Install nothing; call no network.
Design questions go to docs/review/2026-11-27-P0.1-questions.md (rule 8), not into the code.
End with ONE commit, `landed: P0.1 ...` or `STOP: ...`, on this branch; the tree clean.
