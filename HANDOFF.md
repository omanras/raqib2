# HANDOFF - P10.3d  (the review's rulings on P10.3b and P10.3c: ADR-0023 Amendment H; 2026-12-15)

Task: build Amendment H, each item with a test that is red before it. Nothing else.
Read first: ADR-0023 Amendments F, G and H; docs/review/2026-12-15-P10.3b.md (the packet: M-1, M-2,
S-1 to S-11, TESTS, G-5); the code it names by file and line.

Scope:
  raqib2/  tests/  README.md  docs/review/2026-12-15-P10.3d-questions.md

What is asked (in this order):
  1. H-1 (must): the untied road only where the directory names no key for any customer; else refused
     in true words; `--keys-untied` for `customer-key --clear` and `store-destroy --key-lost` alone.
  2. H-2 (must): destroy refused where no store is found; `--store-gone`; each thing said as removed
     only where this run removed it; the folder left under `--store-gone`.
  3. H-5: the sessions' count read on the engine's first connection; no wait, no retry. Read the move's
     road for the same and say what you found.
  4. H-3: S-2 to S-11, each as ruled there.
  5. H-6: README's words (PostgreSQL 10, one console per directory, a lost key's order, Q-15, Q-17) and
     the cold case's test of c-5.
  6. H-7: every test the packet names as missing or weak.
Where a ruling cannot be built as written, do not build another: say so in the questions file, build
  the careful side and name it. Never weaken a test to make it pass.
Rules: no real address, host or user name; no path of this machine in a tracked file; no exploit code or
  attack steps; stop only programs you started, by their id, never by name. What you cannot finish is
  named in your questions file as not built. One gate at a time; never a second while one runs.
End: ONE commit `landed: P10.3d ...` or `STOP: P10.3d ...` behind tools/gate.sh green both ways; not pushed.
