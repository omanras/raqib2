# HANDOFF - P1.6  the sign-in page; the engine brought in and its record bounded  (2026-11-28)

Task: two rulings. Read, whole and first:
  docs/specs/ADR-0003-the-console-a-web-system.md "Amendment C" (C-1, C-2)
  docs/specs/ADR-0006-the-engine-brought-in.md (decisions 1 to 6)
then D-9 and docs/measurements/2026-11-28-field-linux.md (the third read). The engine's source is the
checkout the builder's brief names, at ADR-0006's commit: read there, write nothing there.

Scope:
  raqib/ (new: the engine)   raqib2/   tests/   pyproject.toml   packaging/linux/   tools/build.sh
  tools/gate.py (ONLY for ADR-0006 decision 3's check)

Expect:
  E1 ADR-0003 C-1: with one organisation the sign-in page asks none; one answer, one cost, as before; the
     installation's list gains the one method, and the walk's test holds it.
  E2 C-2: with several, the page asks; it is filled from `?organisation=` and from the browser's last; no
     page shows a list of organisations to one not signed in (a test asks every page with no session).
  E3 ADR-0006 decision 1: the engine at raqib/, byte for byte; raqib/BASE.sha256; the test of digests,
     with the short list of files this task changes.
  E4 Decision 2: the engine's tests under tests/engine/, run by the gate; each one that cannot run here
     named with its reason in the questions file, none skipped in silence. Say the gate's time, before, after.
  E5 Decision 3: the gate's check; the engine's version as base and count; the beat carries it; the
     endpoint's bundle carries the tree's engine; nothing reads the old pin.
  E6 Decision 4: the record of rounds bounded and turned over, said in notes and events; every reader of
     the record in the engine holds across a turning; the service's default. Tested with a small bound.
  E7 No test skips of ours; tests/seed_console.py and the by-hand commands still work.

ASCII. No real name of anything in any file; no path of this machine. Change no file under docs/ but yours.
Gate: `PYTHON=$VENV/bin/python tools/gate.sh` green, with and without RAQIB2_TEST_DATABASES. Install nothing.
Questions: docs/review/2026-11-28-P1.6-questions.md. ONE commit at the end: `landed: P1.6 ...` or `STOP: ...`.
