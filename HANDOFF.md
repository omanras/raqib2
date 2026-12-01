# HANDOFF - P1.10  the gate green on GitHub's Linux and Windows  (ADR-0001 Amendment D; 2026-12-01)

Task: make the gate's run on GitHub true and green on Linux and Windows, as ADR-0001 Amendment D rules
(D-2 to D-7). Read it whole first, then ADR-0001 (decision 6, A-11), ADR-0007 (decision 7, A-8),
.github/workflows/, tools/gate.py (LINUX_ALONE and its line), tests/conftest.py. Nothing under engine/.

Scope:
  tests/   raqib2/   .github/workflows/   README.md   tools/gate.py (the list of Linux alone and its
  line, nothing else)

Expect:
  E1 D-2, D-3: the workflow has no macOS job; it runs at a push to main and when asked by hand; its
     own words at its head say so.
  E2 D-4: each test of the gate that failed on another system says which system it speaks of, with a
     case for Linux and a case for another system. No test is loosened.
  E3 D-5: the real-Python install test holds the refusal where that Python is not root's and the whole
     install where it is; the Linux job gives it the system's own Python where one fits.
  E4 D-6: the server's tests of POSIX facts in the list of Linux alone, said in the gate's line; the
     agent's tests of what it says on Windows; on Windows the agent says in its status and to the
     console that its files' protection was not judged. The sixteen failures are named in the Table's
     brief; each is fixed by its ruling, none by removing what it asserts on Linux.
  E5 D-7: a line that says `alarm: true` is an alarm of its endpoint whatever its kind, counted and
     shown with them as a line of a kind not known.

ASCII. No real name, address or path of this machine, or of a runner, in any file. No file of docs/ but
your questions. Gate: `PYTHON=$VENV/bin/python tools/gate.sh` green, with and without
RAQIB2_TEST_DATABASES. Install nothing. You cannot run Windows: write what you could not run.
Questions: docs/review/2026-12-01-P1.10-questions.md. ONE commit: `landed: P1.10 ...` or `STOP: ...`.
