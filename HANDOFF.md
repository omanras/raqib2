# HANDOFF - P1.6b  the engine brought in, and its record of rounds bounded  (ADR-0006; D-9, D-15; 2026-11-30)

Task: build what docs/specs/ADR-0006-the-engine-brought-in.md rules, as its Amendment A (A-1 to A-4) now
reads it: decisions 2 to 6, and decision 1 at Amendment A-2's place. Read the ADR whole first, then
docs/DECISIONS.md D-9 and D-15 and CLAUDE.md rule 10. The sign-in page is NOT this task (D-11 replaces it).
The engine's source is the checkout the builder's brief names, at ADR-0006's commit: read there, write
nothing there.

Scope:
  engine/ (new)   raqib2/   tests/   pyproject.toml   packaging/linux/   tools/build.sh   tools/gate.py
  (tools/gate.py ONLY for A-1's allowance, A-3's run of the engine's tests and its line, decision 3's check)

Expect:
  E1 A-2 and decision 1: engine/raqib/, engine/tests/, engine/LICENSE, byte for byte; engine/BASE.sha256;
     the test of digests, with the short list of files this task changes.
  E2 A-1: the list of allowed lines made at the bringing; the gate passes those and no other; tests of a
     new address in an engine file (refused) and of the list holding nothing the base did not.
  E3 A-3: the engine's tests run by the gate from engine/ where the tree differs from main under engine/;
     those not brought named with their reason; the engine's own skips counted and said by the gate; our
     own tests still refuse a skip. Say the gate's time with and without the engine's run.
  E4 Decision 3 and A-4: no pin; the engine's version as base and count; the beat carries it; our tests
     and the build use engine/ and no other; the endpoint's bundle carries its wheel.
  E5 Decision 4: the record of rounds bounded and turned over, said in notes and events (and known to the
     service's table of notes); the engine's reader of the record holds across a turning; the service gives
     the flag its default. Tested with a small bound, in the engine's tests and in ours.
  E6 tests/seed_console.py and the by-hand commands still work; the bundle builds.

ASCII. No real name of anything in any file but what A-1 allows; no path of this machine. No file of docs/
but yours. Gate: `PYTHON=$VENV/bin/python tools/gate.sh` green, with and without RAQIB2_TEST_DATABASES.
Questions: docs/review/2026-11-30-P1.6b-questions.md. ONE commit at the end: `landed: P1.6b ...` or `STOP: ...`.
