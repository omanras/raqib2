# Changelog

Every merge into main that changes what Raqib 2 does has a number and an entry here, the newest first. Each entry
says what is new and what was not measured.

## 0.1.0 - 2026-11-28

What is new:
- The gate (tools/gate.py, tools/gate.sh): one standard-library program that says whether a commit may land -
  HANDOFF's length, ASCII outside docs, no real address, host or user's name as far as a program can tell, no
  private key, the engine installed at the pinned commit, the tests - and prints what it cannot see.
- The engine pinned: Raqib 0.17.0 at a named commit (raqib2/engine.py, pyproject.toml).
- The workflow for CI on the three systems (ADR-0001, its Amendments A to C).

Not measured:
- The gate on Windows and macOS: GitHub started no job on this private repository (the account's billing). It
  was read on Linux only, in the Table's own environment, which is not a machine of the rig's.
