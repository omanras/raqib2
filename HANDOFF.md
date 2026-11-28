# HANDOFF - P1.5b  the review of P1.5, fixed  (ADR-0005 Amendment C; 2026-11-28)

Task: make P1.5 as its review was ruled. Read, whole and first:
  docs/specs/ADR-0005-the-endpoints-service-and-installing-on-linux.md "Amendment C" (C-1 to C-8; C-9 recorded)
The packet it answers, for the detail of each finding: docs/review/2026-11-28-P1.5.md.
The engine is used as it is: change nothing of it, copy none of its code, import nothing of it on the
endpoint's side (a TEST may read the engine's own text and run its writer).

Scope:
  raqib2/ (the whole)   tests/ (the whole)   pyproject.toml   packaging/linux/   tools/build.sh   tools/gate.py
  (tools/gate.py ONLY for C-8's line of what was not seen)

Expect:
  F1 C-1: a state of another shape said; past the bound said as that; what was dropped counted; an
     inventory of an earlier round not taken.
  F2 C-2: the table of the engine's kinds of note, hole or not, and the test that reads the engine's own
     text at the pin on every system it names; the note the engine calls never a hole not sent as one.
  F3 C-3: the words of --self-signed; an IPv6 name refused; names judged whole before anything is
     written; a failed run's key removed; the configuration's folder judged on every run; names as a set.
  F4 C-4: the README's two lists against docs/measurements, line by line.
  F5 C-5 and C-6: a beat forced when holes cease or come back; the order of what is kept when cut.
  F6 C-7: `raqib2 agent server`; `install-agent.sh` run again with another --server; status says it.
     Tested in process: an enrolled agent moved to a console behind a made certificate goes on sending.
  F7 C-8's tests and the gate's line. No test skips.

ASCII. No real name of anything in any file; no path of this machine. Change no file under docs/ but yours.
Gate: `PYTHON=$VENV/bin/python tools/gate.sh` green, with and without RAQIB2_TEST_DATABASES. Install nothing.
Questions: docs/review/2026-11-28-P1.5b-questions.md; one that does not stop the build is written and the
build goes on. ONE commit at the end: `landed: P1.5b ...` or `STOP: ...`.
