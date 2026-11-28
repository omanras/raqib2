# HANDOFF - P1.4b  the review of P1.4, fixed  (ADR-0005 Amendment A; 2026-11-28)

Task: make the endpoint's service, the bundle and the Linux installs as their review was ruled. Read, whole
and first: docs/specs/ADR-0005-the-endpoints-service-and-installing-on-linux.md "Amendment A" (A-1 to A-10).
The packet it answers, for the detail of each finding: docs/review/2026-11-28-P1.4.md.
The engine is used as it is: change nothing of it, copy none of its code.

Scope:
  raqib2/ (the whole)   tests/ (the whole)   pyproject.toml   packaging/linux/   tools/build.sh   tools/gate.py
  (tools/gate.py ONLY for A-9's line of what was not seen)

Expect:
  F1 A-1: the fixed PATH and place first; the bundle copied to a folder of root's own, checked whole and
     installed from the copy; the interpreter at a fixed path and judged; isolated calls; wheels alone.
  F2 A-2: `--db-file` or the named variable; no URL on any command line, tested on real processes.
  F3 A-3 and A-4: the child looked at before every request and at a deadline; a forward-only clock; the
     engine's own heartbeat read; alive and not beating is a gap; one death is one death; status says age
     and ends non-zero where the engine is not known to run.
  F4 A-5: a run again keeps and says; the store made by the service's user; the marks where only root
     writes; the stop-word refused at the real root; an account not ours judged.
  F5 A-6: the units' words; /proc read-only; a SQLite URL outside the state refused.
  F6 A-7: two bundles; `--python X.Y`; `--fetch` with the lock file; members hashed. Build here, with
     `--fetch`, a server's bundle for each of Python 3.12, 3.13 and 3.14 if the index can be reached; say so.
  F7 A-8 to A-10. No test skips; nothing a test does touches the real system outside its own folder.
  F8 The README: the commands a person types now, and each thing not measured.

ASCII. No real name of anything in any file; no path of this machine. Change no file under docs/ but yours.
Gate: `PYTHON=$VENV/bin/python tools/gate.sh` green, with and without RAQIB2_TEST_DATABASES. Install nothing.
Questions: docs/review/2026-11-28-P1.4b-questions.md; one that does not stop the build is written and the
build goes on. ONE commit at the end: `landed: P1.4b ...` or `STOP: ...`.
