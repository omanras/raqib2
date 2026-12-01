# HANDOFF - P2.2  Windows: the service, the install and the uninstall, the rig's second part  (ADR-0010 C)

Task: build ADR-0010 Amendment C (C-2 to C-6), on decisions 1, 2 and 5 as amended. Read the ADR whole with
its three amendments, docs/measurements/2026-12-01-windows-runner.md, then raqib2/service.py (the
supervisor), raqib2/agent.py and raqib2/winlist.py (the judging), raqib2/bundle.py and packaging/windows/,
tests/windows_rig.py; and, read only, engine/raqib/winservice.py (its System's calls) and winmanager.py
(its reading). Change NOTHING under engine/. The console's command for Windows is P2.3, not this task.
Scope:
  raqib2/   tests/   packaging/windows/   tools/build.sh   .github/workflows/   README.md

Expect:
  E1 C-2: the service's process - a runner of ours over the engine's measured calls, in its measured
     shape; starting said, the code judged whole and the homes made and judged, then running said and
     the supervisor run; Stop and Shutdown its ordinary stop; a refusal said as stopped with a number
     of its own and in words in a text file in the home; a start not made by the service manager said.
  E2 C-3: made and removed by the system's own tool by its whole path; description with our mark first;
     the failure actions; read back by the engine's reading; the command refused where a path holds a
     quote, a percent sign or a character not printable; a service of the name without the mark untouched.
  E3 C-4: `install-agent` and `uninstall` in Python, by the bundle's own interpreter: the state's folder
     made closed in the one call that makes it, never taken; the code copied, held to the list, judged
     whole; the service; enrolment or --later; the start read as running; undone and said at a failure.
     uninstall leaves the state; --purge removes it.
  E4 C-5: the child ended hard at a Stop, said in the words and the README.
  E5 C-6: the rig's second part after the first, each line said and names masked; the job red where an
     answer is not the one expected. Tests of every part by seams on every system.

ASCII. No real name, address or path of this machine, or of a runner, in any file. No file of docs/ but
your questions. No exploit code. Gate green with and without RAQIB2_TEST_DATABASES. Install nothing.
Questions: docs/review/2026-12-01-P2.2-questions.md. ONE commit: `landed: P2.2 ...` or `STOP: ...`.
