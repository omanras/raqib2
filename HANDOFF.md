# HANDOFF - P2.1  Windows: the judge of lists, identity, the bundle, the rig's first part  (ADR-0010; 2026-12-01)

Task: build ADR-0010's decisions 2 (the judging half), 3, 4 and 7 and the first part of decision 8's rig,
as Amendment A rules (A-1 to A-5). Read the ADR whole and docs/measurements/2026-12-01-windows-runner.md
first, then ADR-0005 (the Linux bundle), ADR-0007 (identity), raqib2/agent.py, raqib2/bundle.py.
The service and the install are P2.2, NOT this task. Change nothing under engine/.
Scope:
  raqib2/   tests/   packaging/windows/   tools/build.sh   .github/workflows/   README.md

Expect:
  E1 A-2: a module that reads a path's owner and list by the system's calls (Windows alone) and a judge
     of that text that is pure and tested on every system against the texts measured: what is accepted,
     and each refusal in its own words. A text the parser does not know is refused.
  E2 Decision 3: on Windows the agent judges its home, its files and its code by that judge and refuses
     to load as on Linux; "not judged" is said only where the reading itself fails.
  E3 A-4, decision 7: the interfaces with their hardware and IP addresses by the system's call from the
     standard library; what cannot be read is said. Tests by seams on every system.
  E4 A-1: packaging/windows/python.lock (the package's name, version and digest, as measured); the build
     makes raqib2-<version>-windows-agent-x64.zip - the package unpacked as it comes, our code and the
     engine's unpacked beside a `__main__` of ours, every file's digest in the bundle's list; the
     package taken from a folder given or by --fetch (the one network act), refused where its digest
     differs. Built on any system; tests with a package of the test's own.
  E5 The rig, in the Windows job after the gate: the bundle built with --fetch, unpacked, its own Python
     saying the agent's version and its status; a folder made and cut to the system and administrators,
     judged and accepted; one that lets ordinary users write, refused in the judge's words.

ASCII. No real name, address or path of this machine, or of a runner, in any file. No file of docs/ but
your questions. No exploit code. Gate green with and without RAQIB2_TEST_DATABASES. Install nothing.
You cannot run Windows: say what you could not run; the Table reads GitHub's Windows after your commit.
Questions: docs/review/2026-12-01-P2.1-questions.md. ONE commit: `landed: P2.1 ...` or `STOP: ...`.
