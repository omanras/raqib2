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

## Amendment B (the Table, 2026-12-01) - P2.1 read on GitHub's Windows and reviewed (REDO; eighteen findings, two high)

The packet is docs/review/2026-12-01-P2.1.md. Ruled under D-17; each is the commander's to overrule.

- B-1 (a list not read is a refusal; finding 1, 4). Decision 3's "said, never passed" means refused: on Windows
  nothing is loaded from a thing whose owner and list could not be read, and the refusal says the system's own
  code. Whoever may change a thing's list can withhold its reading; a warning there would be a way in. No road
  is left on which the agent loads with a line that says "not judged", and the service's own judging of its
  homes follows the same road and has its test.
- B-2 (the process's own account; findings 5, 6; Q6). Read on GitHub's Windows (run 46578735771, 39 of 693 red):
  a folder that Python makes for its user alone is owned by that user's own account, not by administrators. As
  Linux accepts the running user's own files, the judge accepts, as owner and as one who may write or read, the
  account the process runs as: the SID of the process's own token's user - never a thread's, never its groups -
  read by the system's calls and compared as a whole SID with the owner's, which the reading gives whole beside
  the text. Where it cannot be read nothing is widened. The machine's built-in administrator, which the text
  names by its short name, is an administrator by definition and is trusted as administrators are. The judge
  stays pure: the account is given to it; the rig and every caller give it. For the service that account is the
  system, so its rule is as strict as before.
- B-3 (the code is judged whole; finding 2; Q2, Q8). The folder of our code and the interpreter's folder are
  judged with everything beneath them, each by its own list, when the service starts and at `status`; and for a
  folder of ours an entry that is inherit-only and would let others write what is made beneath is refused too.
  What is left, and said: code already running judges itself - the install judges the code before it starts
  anything (P2.2).
- B-4 (the home first, the credential born protected; findings 3, 5, 9; Q1, Q3). The home is made and judged
  before the server is asked for anything. On Windows the agent gives a home it makes a list of its own, cut
  from what is above it, and the home's list must be so cut; the home is judged as a secret. The credential's
  file is made inside it, so that it is never readable by another; it is judged once written, and where that
  refuses, the file is removed and the words say that the credential the server issued must be withdrawn there
  and the enrolment made again. Linux's order and its tests are as they were before this task, the dropped
  assertion restored.
- B-5 (one way to read and judge; findings 6, 7, 8, 13; Q11). One function reads and judges a path and is what
  the agent, the rig and the install call: it refuses a link or a reparse point, gives the owner whole, and no
  fault of the reading escapes it. `agent judge PATH [--secret]` prints its answer for an administrator and for
  the rig, whose cut sets the owner as the probe did. The reading of interfaces checks each record's length
  before it reads past it. The words about the creator-owner entry say the true reason.
- B-6 (the build; findings 10, 11, 15). The fetch follows no redirect to another host; what was fetched and
  refused is removed; the digest is taken and the package unpacked from the same bytes; every member's name is
  checked, ours too; two members of one name are a refusal in words.
- B-7 (the real code's folder; finding 12). A test holds, with no seam, that the code's folder is the folder the
  agent is imported from; on Windows the rig judges the unpacked bundle's real folders.
- B-8 (the rig always runs). The rig's steps run whether the gate's step was green or red, and the job is red
  where either is: a red gate must not hide the rig's reading. Six of the 39 failures have a cause not known;
  they are read again after these fixes.
- B-9 (said, not judged; finding 14). Whoever holds the system's privilege to back up reads any file whatever
  its list says. That is no entry of a list and is not judged, as root is not on Linux.
- B-10 (the store's paging; part two, finding 17). The copy's paging by two columns is written out as plain
  comparisons, so that it does not rest on a form two of the databases named may not take.
- B-11 (confirmed; Q4, Q5, Q7, Q9, Q10, Q12 to Q15; findings 16, 18). As built.

## Amendment C (the Table, 2026-12-01) - before P2.2: how the service is built

Ruled under D-17; each is the commander's to overrule.

- C-1 (decision 1 amended: the engine's modules are not changed). Read by the Table before P2.2: the engine's
  service is bound to the first Raqib's name, place, mark and command, and its command asks the interpreter for
  the engine as a module, which the package for embedding cannot give without a file of its own being changed
  (A-1 forbids it). To make it take other names would change a great deal of code that the engine's own tests
  hold word for word. So nothing of the engine changes. What is used of it is what already takes its name as a
  thing given: its measured calls to the system's service manager - the control dispatcher, the handler's
  registering, the status said, the interrupt - and its measured reading of a service with no rights.
- C-2 (the service's process). A runner of Raqib 2's own over those calls, in the shape the engine measured: the
  dispatcher in a second thread; in the main thread, starting is said, then the code is judged whole and the
  homes made and judged (B-1, B-3, B-4), and only then running is said and the supervisor runs as it does on
  Linux - the engine's host watch as a child, the sender beside it. A Stop or a Shutdown is the interrupt, and
  the supervisor's ordinary stop. A refusal before running is said as stopped with a number of the service's
  own, and in words in a text file in the home. A start that the service manager did not make is said and
  nothing runs.
- C-3 (made, read and removed). Made and removed by the system's own tool for services, called by its whole path
  in the system's folder: a process of its own, automatic start, the system's account, its description with
  Raqib 2's mark first, started again after a failure at the engine's measured waits (5, 30 and 300 seconds, the
  count forgotten after an hour). Read back by the engine's measured reading: its state, its account, its start,
  its command, its description, its actions. The command is the bundle's interpreter and the folder of our code,
  each quoted, and it is refused where a path holds a quote, a percent sign or a character that is not
  printable. A service of the name without the mark is not ours: nothing of it is touched.
- C-4 (the install and the uninstall; decision 5, A-3). In Python, run by the bundle's own interpreter from the
  unpacked bundle, by an administrator. The state's folder is made with its closed list in the one call that
  makes it (the engine's measured call), never taken where it is there and not ours. The code is copied under
  the folder for programs, each file held to the bundle's list, and judged whole before anything is started.
  Then the service, the enrolment (or `--later`), the start, and its state read as running. At the first that
  fails what was made is removed and that is said.
- C-5 (a limit, said and read). A service has no console, so the child cannot be asked to end as a person's
  interrupt asks it: at a Stop the supervisor ends the child by the system's hard end. The engine's run is then
  cut, not closed. The rig reads what the next run and the console's side say of it.
- C-6 (the rig's second part; decision 8). After the first part, on GitHub's Windows machine at every run:
  installed with `--later`; the service read as running, automatic, the system's account, our command and mark;
  the engine's events file under the state seen to grow; `agent status` read; the child ended and seen started
  again; the service stopped and no process of ours left; uninstalled; the name asked again and answered as not
  there; `--purge` and the state gone. Each line said, names masked.
- C-7 (the order). P2.2: C-2 to C-6. P2.3: the console's command for Windows (decision 6) and the server's
  bundle carrying the Windows endpoint's.

## Amendment D (the Table, 2026-12-01) - P2.2 read on GitHub's Windows and reviewed (REDO; thirty findings, one high)

Read first (runs 46595332084 and 46597216769): the service installed, ran as the system's account, its child
ended and seen again, stopped, removed, purged; Linux 887 tests, Windows 758, the rig's two parts as expected.
The packet is docs/review/2026-12-01-P2.2.md. Ruled under D-17; each is the commander's to overrule.

- D-1 (the console's certificate is the endpoint's own; finding 1). A certificate file given to the install is
  copied into the state's folder, as Linux's install copies it where root alone writes, and the enrolment is
  made with that copy, named by its whole path. Where the state names such a file the agent judges it at every
  load with its other files: written by ours alone. Whoever can write that file decides which console the
  endpoint trusts and is sent its credential.
- D-2 (the child does not outlive the service; finding 2). On Windows the supervisor starts the child inside a
  job of the system's that ends its processes when the service's process ends, by the system's calls. A
  supervisor that starts looks first whether a watch still holds the home, as it does later. The child's start
  lies inside what ends it. A hard end not seen is said, and the service ends with a number of failure, not as
  stopped clean. The rig reads it: the service's process ended from outside, the child gone, the service started
  again by the system with a new child.
- D-3 (a refusal is said where a person reads it; findings 3, 7, 8; Q1, Q3). `agent service status` says the
  service's own number with its words. An install whose start is not read as running says that number and its
  words and the service's text, bounded, before it undoes anything. A text file that could not be written to its
  end has its own number.
- D-4 (the undo runs for every way out; finding 4). Whatever ends an install or an uninstall part way - any
  fault, an interrupt - what was made is removed and that is said, and the fault is said after. What a kill
  leaves is said in the bundle's words: a second install says to uninstall first, and uninstall recovers it.
- D-5 (the rig's readings; findings 5, 6). A reading that failed is never read as none. Every line is said.
  C-5's reading is built: after the child is ended, the rig says what the service's text and the engine's next
  run say of the run that was cut.
- D-6 (the stop; findings 9, 10, 18). A Stop sets the supervisor's stop itself as well as by the interrupt. The
  supervisor looks at its stop before it starts a child, and a refusal at its own judging has its own number.
  While it judges, the service says that it is still starting, as the engine's does; the wait it tells for
  stopping covers what stopping may take.
- D-7 (a state's folder that is there already; finding 11). Taken only where it is a folder, not a file or a
  link, owned by the system or administrators alone, its list closed and cut, and everything beneath it judged
  the same way. Else refused, nothing made.
- D-8 (the places and the arguments; findings 12, 13). The service is told its home by the install, in its
  command, and does not read it again from an environment. A path's part that ends in a space or a dot, holds a
  colon past the drive's, or one of the characters the system keeps for itself, is refused. A name is passed in
  the one-item form, the events file as the service's own, and what is done with `--system-store` is said.
- D-9 (the uninstall, and true words; findings 14 to 17). The uninstall stops the service, waits for no process
  of ours, and only then removes the service and the code; run from the installed copy it refuses in words. The
  code's folder is removed only where it holds the install's own mark and is a folder, not a link. A process it
  could not read is counted and said. An undo says what it did, never more. Files the bundle's list does not
  name are called that, and not copied.
- D-10 (the child's words and its environment; Q2, Q11). The child's error stream is kept in a bounded text file
  in the engine's home. The child is given the system's own names for the system's folders, and a temporary
  folder inside the engine's home, not one that others can write. What the watch sees differently as the system
  is not measured, and said.
- D-11 (one handle; part two, findings 24 to 27, 30). A path's kind, owner and list are read through one handle
  that does not follow a link, as the engine's measured reading does. A folder of the code that cannot be listed
  is a refusal. A home the agent makes on Windows is made closed in the one call that makes it; nothing is left
  where that fails. An enrolment that fails after the server issued a credential always says that it must be
  withdrawn, and says truly whether the file was removed. Where the interpreter that runs the code is not the
  bundle's, that is said.
- D-12 (confirmed; Q4 to Q7, Q9, Q10, Q12, Q13; findings 19 to 23, 28, 29). As built. The commands are `agent
  install` and `agent uninstall`: decision 5's word is amended. That nothing holds the bundle's own digest yet
  is a limit until P2.3 gives the console's command.

## Amendment E (the Table, 2026-12-01) - P2.2b landed and read on GitHub's Windows

- E-1 (D-7 amended: who may own the state). Read on GitHub's Windows (run 46607069150): there the machine's
  built-in administrator owns what it makes, so the state's folder the install had just made was refused at
  `--purge` by D-7's own words. The owners of a state that is taken or purged are the system, administrators,
  and the machine's built-in administrator - named by the text's short word and by its whole SID together; never
  the account the command runs as, never the installer service.
- E-2 (read there, and now held). A folder made closed in the one call has its list written `D:P(...)`;
  `D:PAI(...)` is how the system's tool leaves one - the engine had measured both. A private file was written on
  Windows with every line's end as two bytes, since 0.3.0: it is now written byte for byte. Two constants lost
  in a rewrite were an error on Windows alone, in a road that never raises, so every account "could not be
  read": a test on every system now holds that no name is used and never defined in the modules whose Windows
  roads Linux cannot run. Where the interpreter is not the bundle's own, `status` says so last.
- E-3 (the job, and the cut run: read). The service's own process ended from outside: its child was gone with
  it, the system started the service again with another process, and a new child was seen. After the child alone
  was ended, the engine's next run wrote one line of the kind hole among its lines; the rig reads the kinds, not
  the words.
- E-4 (P2.2b's questions). Confirmed as built. Said as limits: the child is put in its job just after it starts,
  not before; on Linux a certificate file is not judged at each load - the install puts it where root alone
  writes; on every system a service that starts again at once waits for the watch before it to go stale before
  it starts a new one.
- E-5 (the fixes are read once more). P2.2b and the Table's own fixes after the readings were not reviewed again
  by themselves. The reviewer of P2.3 reads them.

## Amendment F (the Table, 2026-12-01) - before P2.3: the console's command for Windows

Ruled under D-17; each is the commander's to overrule.

- F-1 (decision 6, measured). The second reading in docs/measurements/2026-12-01-windows-runner.md. The
  console's command for Windows is built on the system's own curl, certutil and tar, each by its whole path;
  nothing of the system's checking is turned off, and no PowerShell is needed.
- F-2 (what the console gives Windows). "Add a machine" gives Windows a script of the command shell, made for
  this console as Linux's is and held by its digest on the page, shown there and given as a file to the
  administrator who is signed in. Run by an administrator on the machine, it: makes a folder of its own, new,
  under that administrator's temporary folder; writes there the console's certificate, the same one Linux's
  script is pinned to, and the token for one use and one hour; fetches the Windows bundle from the console with
  that certificate, https alone and no redirect; holds the bundle's SHA-256 against the digest the script
  carries before anything of it is unpacked; unpacks it; runs the bundle's own install with the console's
  address, the token's file and the certificate's file; removes its folder; and says each step, stopping in
  words at the first that fails. The script is made only where the address and the token hold none of the
  characters the command shell reads for itself. A one-line command that fetches the script by a pinned key is
  not given for Windows: that was not measured.
- F-3 (decision 6's last sentence). The server's bundle carries the Windows endpoint's bundle of the same number
  beside the Linux one's, whole and with its digest in the list; the server's install places it where root alone
  writes; the console serves it to the script, as it serves Linux's.
- F-4 (the rig's third part). On GitHub's Windows machine: a console run on the machine's own loopback with a
  certificate of the test's own, as a stand for the measurement - the server is not built for Windows, and the
  rig says so. An administrator made, a machine added, the script as the console made it run by the command
  shell: the bundle fetched and held, installed, enrolled; then the console asked: the endpoint enrolled, heard,
  its identity said, its lines counted. Then uninstalled and purged. Where the console cannot be run there, that
  is said and the rig serves the bundle by a stand of its own and installs to wait.
- F-5 (the review). The reviewer of P2.3 reads P2.2b's fixes and the Table's own after the readings (E-5).

## Amendment G (the Table, 2026-12-01) - P2.3 read on GitHub's Windows and reviewed (REDO; twenty-six findings, one high)

Read first (run 46621974435): a console on the machine's loopback; the script as the console made it, run by the
command shell - fetched, held, unpacked, installed, enrolled; the console heard the endpoint again from its
service and read its system as windows. The packet is docs/review/2026-12-01-P2.3.md. Ruled under D-17; each is
the commander's to overrule.

- G-1 (what runs is what was checked; finding 1, 5, 7). F-2's place is amended. The script's folder is not under
  the administrator's temporary folder, which that account's other processes can write. It is made new under the
  folder for programs, where they cannot, and before anything is written in it its inheritance is cut and it is
  given to the system and administrators alone, its owner set to administrators, by the system's tool as
  measured; where any of that fails the script stops. So the bundle that tar unpacks and the interpreter that
  runs are the bytes whose digest was held, and the token and the certificate lie where no other account reads
  or writes. Each file the script writes is read back before it is used. The install is run by the bundle's own
  interpreter named whole, not through a second script, so that no line is read by the shell twice.
- G-2 (nothing of curl's own is taken from the account; finding 2). The script's curl is told, first of all, to
  read no configuration of its own.
- G-3 (an end is an end; findings 3, 6). The script judges an exit by whether it is nought, so a number below
  nought is a failure; the install's own number is the script's. What a run that is broken off leaves - the
  closed folder, with the token for its one use and one hour - is said by the script, the page and the bundle's
  words.
- G-4 (whose environment; findings 4, 16, 22). Said plainly, on the page and in the bundle's words: the script
  is run by an administrator, and whatever already runs as that administrator on that machine can change the
  script before it is run, or the prompt it is run in; adding a machine is done on a machine not yet in the
  hands of what it is to watch. What can be held is held: the install reads the folders for programs and for
  programs' data from the system's own registry, and refuses where the environment names others; it judges the
  copied code as the service will, by the system and administrators alone, never by the account that installs;
  the uninstall knows its own folder by what it is, not by how it is spelled, and removes the code's folder only
  where its owner and list are ours as well as its mark.
- G-5 (what was not measured is not offered; findings 8, 14; Q5, Q13). For Windows the page offers the names the
  certificate holds and no address by number, until that is measured. The rig's certificate is made in the shape
  the server's own install makes, and the rig reads a name the certificate does not hold: refused.
- G-6 (an organisation's own authority; Q4, D-19). Where the console's certificate is an authority's, the script
  names no certificate: the system's own checking, by the machine's own store, is what holds the console, and
  the install is told to use that store. Nothing is turned off in either form. Built and held by its text; not
  measured on a machine whose store knows an organisation's authority, and the page says so.
- G-7 (the smaller things; findings 9 to 13, 15). The rig: no line that passes whatever it reads; at its bound
  the script's whole tree of processes ended; the console ended on every way out. The carried bundle: its digest
  is made at the carry and said so; a member's name is checked whole; two bundles given are refused. The
  download writes its line in the record, and the page's words are true of the token's hour.
- G-8 (part two; findings 17 to 21, 25). The copy of the console's certificates holds certificates alone, a
  bounded number, and never replaces one a kept state names. A child not seen ended is said as that, and the
  service ends with a failure. Whatever fails after the server issued a credential, the words of withdrawal are
  said, true of whether a file was written. An undo says what it did. A home's missing parent is a refusal. A
  path's part that is one of the system's device names is refused.
- G-9 (confirmed; Q1 to Q3, Q6 to Q12, Q14; findings 23, 24, 26). As built; `net session` refuses an
  administrator where the system's Server service is off: a refusal, said.

## Amendment H (the Table, 2026-12-01) - P2.3b landed and read on GitHub's Windows

- H-1 (read on GitHub's Windows, and now held). The script's folder made under the folder for programs and cut
  by the system's tool; a certificate in the shape the server's own install makes, taken by the system's curl
  and by the bundle's own Python; a name the certificate does not hold refused by the system's curl (its exit
  60) - the second reading's gap. `dir` of a folder that holds nothing ends with nought: the script reads the
  folder's own listing to know it empty.
- H-2 (P2.3b's questions). Confirmed as built: the registry's two values and their types; the copied code judged
  with no account of the installer's; the uninstall's own folder; names alone for Windows; the certificates'
  copy.
- H-3 (a wait that has no end). GitHub's Linux job hung once in the gate on this branch and was ended at its
  twenty minutes; it was not seen again and its cause is not known. Every wait in the tests now has a bound, and
  a test that waits past five minutes is named - on a stream the gate does not keep. With the next task: such a
  test ends the run, red, and the gate keeps what names it.
- H-4 (the fixes are read once more). P2.3b and the Table's own fixes after the readings were not reviewed again
  by themselves. The reviewer of the next task reads the script as it now stands, the registry's reading, and
  the uninstall's guards.

## Amendment I (the Table, 2026-12-01) - P2.3b's script and install, read with P3.1's review

- I-1 (the emptiness check fails closed; finding 15). The listing's writing is judged, and of the tool that
  reads it one answer alone means empty: any other, the tool's own failure too, is a refusal.
- I-2 (the folder for programs' data; finding 16). What the registry's value refers to is filled in from the
  system's own folder, read by the system's call, never from the prompt's environment; a value that refers to
  anything else is refused.
- I-3 (true words; findings 17, 18). The page and the script say that the tools and the script's folder are
  found by two values of the prompt it is run in. The script clears, at its start, the names of its own that a
  prompt could have set.
- I-4 (confirmed; findings 19, 20). A file read back is read for its presence; the token stays off every command
  line.
