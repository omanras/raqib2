# ADR-0010 - the endpoint on Windows: its service, its place, its install

The Table, 2026-12-01. Decisions D-1, D-9, D-13, D-16, D-17, D-19; CLAUDE.md rules 4, 5, 7, 9; ADR-0004,
ADR-0005, ADR-0006, ADR-0007; ADR-0001 Amendment D (D-6). Open decisions O-1, O-2 and O-6 are not touched.

## Context

Raqib 2's agent runs on Linux as a service: a supervisor that runs the engine's host watch as a child and sends
beside it. On Windows the agent's own code already sends, and says that the service is not built and that its
files' protection is not judged.

The engine came in with a service of Windows of its own, built and measured for the first Raqib on GitHub's
Windows machines (x64 and ARM64): the control dispatcher by the system's own calls from the standard library
(engine/raqib/winservice.py), the service made and removed by the system's calls with the rights measured
(wininstall.py), its state read with no rights (winmanager.py), the host watched through the system's API
(hostwin.py). Those measurements are the first Raqib's. By rule 9 nothing is called working here until it is
measured here: GitHub's Windows machine runs again (ADR-0001 Amendment D), and its runner is an administrator,
so a service can be made, read and removed there.

The commander has a Windows machine in his lab and will run one command on it. He must not need to install
Python. Nothing is signed by us (D-19).

## Decisions

1. One service, the system's own. `Raqib2Agent`, LocalSystem, automatic start, started again after a failure at
the engine's measured waits, with Raqib 2's mark in its description. Its process is Raqib 2's supervisor, as on
Linux: the engine's host watch as a child, the sender beside it; a Stop or a Shutdown from the system is the
supervisor's ordinary stop, the child ended first. It is made, read and removed by the engine's measured code,
which learns to take the name, the mark, the command and what it runs as things given; none of its calls to the
system changes. That is a change of the engine (D-9), numbered, and its own tests still pass.

2. Its place. Code under the folder the system names for programs, `Raqib2`; state under the folder it names for
programs' data, `Raqib2` - the agent's home, the engine's beneath it. The install makes both with lists that let
the system and administrators write and nobody else, and the home read by them alone.

3. Protection is judged by the system's own lists. Where on Linux the agent judges modes and owners, on Windows
it reads the owner and the access list of its home, its files and its code by the system's calls, and refuses to
load, as on Linux, where anyone but the system and administrators may write them or anyone else may read the
credential. This replaces the line "not judged" of ADR-0001 Amendment D-6. What cannot be read is said, never
passed.

4. The Python it runs on is carried. The bundle holds python.org's own package for embedding, for x64, taken at
the build by its digest, which is written in a lock file; its files are not changed and no file that an
interpreter reads at its start is written by us. The agent's and the engine's code lie unpacked in one folder
with a `__main__` of ours, and the interpreter is given that folder to run. To be measured before it is relied
on (decision 8): that the package as it comes runs such a folder, finds the code beside it, and has what the
agent needs - the system's calls, TLS with a certificate file given.

5. The install is one command, and its logic is Python. In a shell opened as an administrator: the bundle
unpacked, then its own Python runs `install-agent` with what Linux's takes (`--server`, `--token-file` or
`--later`, `--ca`, `--system-store`). In order, each said in a line, and at the first that fails nothing more is
made and what was made is removed: the system and the rights; the place and its lists; the code copied and its
digests held against the bundle's list; the service made; enrolment; the service started and read as running.
`uninstall` stops and removes the service and the code and leaves the state; `--purge` removes the state too. No
script of the shell holds logic: the logic is tested on Linux by its seams and read whole on Windows.

6. From the console (D-13). "Add a machine" gives Windows its command as it gives Linux's: the bundle fetched
from the console with the system's own curl, the console's certificate held by the file or the fingerprint the
command carries, the bundle's digest checked before anything of it runs, then decision 5's install with a token
for one use and one hour. The server's bundle carries the Windows endpoint's beside the Linux one's.

7. Identity (D-16). The host name, the system and its version, the interfaces with their hardware and IP
addresses, read by the system's calls from the standard library; what cannot be read is said.

8. Measured here, in this order. First a job of the workflow, run by hand on GitHub's Windows machine, that
reads decision 4's three facts and decision 3's reading of a list on a folder made for it; the Table files what
it printed, the runner's own names masked. Then the build. Then the rig, in the same job at every run: the
bundle built, installed with `--later`, the service read as running under LocalSystem, the engine's events file
seen to grow, `agent status` read, the lists judged, the child ended and seen started again, the uninstall, and
the name asked again answering that it is not there. What the rig cannot read - enrolment against a console over
a network, a start at boot, a machine that is not GitHub's - is the field's: the commander's machine, by one
command, when he returns.

9. Observe, do not act (D-1). Nothing here stops, blocks or removes anything but Raqib 2's own service and
files.

## Not in this ADR

The status app and the notice to the person (D-6, O-6); blocking (O-1); signed packages and updates (D-19, Phase
2); ARM64; a Windows older than 10, and Windows Server, said as not measured; the engine's network watching by
the system's tracing (etwnet), which stays as the engine has it.

## Amendment A (the Table, 2026-12-01) - measured on GitHub's Windows machine; what follows

The reading is docs/measurements/2026-12-01-windows-runner.md.

- A-1 (decision 4 stands, measured). The package is python.org's for x64 at 3.13.17, held by its digest in a
  lock file of the Windows packaging. It is run as it comes on the folder of our code; nothing is installed into
  it and no file of its own is changed. It has no pip: the build lays the agent's and the engine's code out
  unpacked in the bundle, each file with its digest in the bundle's list, and the install copies and checks
  them.
- A-2 (decision 3: how a list is judged). Read by the system's calls as text and parsed by code of ours that is
  tested on every system against the texts measured. Refused, in words: an owner that is not the system,
  administrators or the system's installer service; no list at all; an entry in force on the thing itself (not
  inherit-only) that allows anyone else to write, append, delete, or change the list or the owner; for the
  credential and the state, one that allows anyone else to read; anything the parser does not know. An entry
  that denies loosens nothing.
- A-3 (decision 2: the state's folder is made, never taken). Ordinary users can add folders under the folder for
  programs' data (measured). So the install makes `Raqib2` there itself, with inheritance cut and the system and
  administrators alone, and where a folder of that name is there already and is not its own by A-2's judgement,
  it refuses and makes nothing.
- A-4 (decision 7). The interfaces are read by the system's call from the standard library, not by PowerShell (3
  s a reading, measured).
- A-5 (the order of building). P2.1: the judge of lists and the agent's use of it on Windows, the identity on
  Windows, the Windows bundle and its lock, and the first part of the rig (the bundle built on GitHub's Windows
  machine, unpacked, its own Python saying the agent's version and status, a folder made and judged). P2.2: the
  service by the engine's measured code, the install and the uninstall, the rest of the rig, and the console's
  command for Windows.
