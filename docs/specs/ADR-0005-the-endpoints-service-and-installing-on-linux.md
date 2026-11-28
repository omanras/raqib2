# ADR-0005 - the endpoint's service, and installing on Linux with one command

The Table, 2026-11-28. The founding order (easy to install); D-1, D-4, D-9; CLAUDE.md rules 4, 5, 7; ADR-0004.

## Context

0.3.0 has a console that takes lines and an agent that sends them, each started by hand, and nothing starts the
engine. This ADR rules the one service of an endpoint, and how a server and an endpoint are installed on Linux
by one command each. Windows and macOS are tasks of their own after it: nothing here was measured on them, and a
design for them waits for a machine of theirs (rule 7).

## Decisions

1. One service on an endpoint. `raqib2 agent service --home DIR` is a supervisor, standard library alone. It
runs the engine's own host watch as a child - the engine's own command, at the pinned version, its home inside
the agent's home - and ADR-0004's sender beside it. A child that dies is started again after a wait that grows
to a minute, and each death is a gap said at once (rule 4): an engine that is not running is never an endpoint
that looks well. At its own stop the supervisor stops the child and says so in its last beat. It never judges,
and stops nothing but its own child (D-1).

2. What it runs as. The endpoint's service runs as root: the engine must see every user's processes, and the ADR
says so in the install's own words. The server runs as a user of its own, `raqib2`, that owns nothing but its
state.

3. The bundle. `tools/build.sh` makes `dist/raqib2-<version>-linux/`: the wheel of raqib2, the wheels of the
engine at its pin and of the server's dependencies at their exact versions, the two install scripts, the
uninstall script and a SHA256SUMS of all of it. The bundle installs with no network. It carries no signature yet
(open decision O-5), and its README line says that in plain words.

4. Installing a server. `install-server.sh [--db URL] [--listen ADDRESS:PORT] [--cert FILE --key FILE | --origin
URL] --organisation NAME`, run by an administrator: checks SHA256SUMS; makes the user; a virtual environment
under /opt/raqib2 from the system's own Python (3.11 or later, else it stops and says so); the state under
/var/lib/raqib2 (SQLite there unless --db); /etc/raqib2/server.env, readable by root and the service alone,
since a database URL can hold a password; a systemd unit, hardened (no new privileges, the system read-only to
it but its state, a private temporary folder); runs `raqib2 server init` only where the store is not yet made
and prints the one-time code once; enables and starts the unit; says the address.

5. Installing an endpoint. `install-agent.sh --server URL (--token-file FILE | later) [--ca FILE] [--name
NAME]`: the same checks and environment; the home under /var/lib/raqib2-agent, 0700; enrols when a token is
given, else installs the service to wait unenrolled and says so in status; the unit, hardened as far as the
engine's reading allows and said where it is not; enables and starts it.

6. Removing. `uninstall.sh (server | agent) [--purge]` stops and removes the unit, the environment and the
configuration, and names what it leaves - the state, the database, the credential - unless --purge, which
removes those too and says each. It removes only what an install of ours wrote.

7. What is tested here, and what is not measured. The scripts take a root to write under and a word that stops
them before systemd, so the tests run them whole against a folder and read what they wrote: the unit files, the
modes, the environment file, the refusal on a bad checksum or an old Python, the uninstall's leaving and
purging. The supervisor is tested in process with a child of the tests' own. Whether systemd takes the units,
whether the hardening lets the engine read what it must, and the whole on a real Ubuntu and a real Debian, are
the field's, and are said as not measured until read there.

## Not in this task

Packages of a distribution's own kind (deb, rpm) and a repository; signing (O-5); Windows and macOS; the status
app; updating an installed endpoint from the console; a server with more than one process.

## Amendment A (the Table, 2026-11-28) - P1.4 reviewed (NEXT, twenty findings, four high): the rulings

The packet is docs/review/2026-11-28-P1.4.md. The field's machine for this task is a virtual machine of the
commander's own, Ubuntu Server 26.04, made for it; what this ADR calls not measured is read there before 0.4.0
says otherwise.

- A-1 (a script run by root trusts nothing another can write; findings 1, 2, 3, 15, 19). Its first acts: a fixed
  PATH, set and exported, and the root folder as its place. The bundle is copied into a new folder only root can
  reach, checked there - every file, those in folders and those hidden too, and any file not listed refused -
  and installed from that copy alone. The interpreter is taken at a fixed path of the system's, and refused
  where it, or a folder above it, is not root's or can be written by others. Every call of an interpreter is
  isolated and with a clean environment. pip takes wheels alone, by plain names that SHA256SUMS lists. An
  environment is made under a new name, marked, then put in its place.
- A-2 (the database's URL never on a command line; finding 4, Q13). Decision 4 is amended: `--db-file FILE`, a
  file only root reads, or a named variable of the environment; never `--db URL`. The test reads the arguments
  of the real processes.
- A-3 (capture never waits on the server; findings 5, 13, Q10). The supervisor looks at its child, and starts it
  again where due, before every request it sends and at a deadline of its own; its waits and deadlines are timed
  on a clock that only goes forward, and the wall's clock is kept for what is written.
- A-4 (alive is not well; findings 6, 7, 8, Q18). The supervisor reads the engine's own heartbeat, by the
  engine's own means. A child that lives and no longer beats is a gap, and is in what the endpoint says it
  cannot see. After a death a new start waits until the engine's own heartbeat is no longer fresh, says that it
  waits, and the whole is one death. `agent status` says the age of what it reads; a claim of running older than
  a few ticks is said as not known; it ends non-zero wherever the engine is not known to run.
- A-5 (an install run again, and what is ours; findings 9, 10, 17, 18). A run again keeps what was configured
  unless it is given anew, and says each change. The store is made by the service's own user, never by root in a
  folder that user can write. The install's marks are kept where only root writes, and name each thing an
  install wrote; the uninstall removes only those. The word that stops before systemd is refused at the real
  root. An account named raqib2 that an install of ours did not make is used only if it is a system account that
  cannot log in; else the install stops.
- A-6 (the units say what they give; findings 11, 12, 16). Each kept capability is said for what it really gives
  - reading every file; reaching other processes - in the unit and the README; /proc is read-only to the
  service. Whether the engine's reader of process events works under the unit is not measured, and is the first
  thing read on the field's machine. A SQLite URL outside the state is refused.
- A-7 (the bundle; finding 14, Q1). Decision 3 is amended: the endpoint's bundle (pure wheels, any Python from
  3.11) is apart from a server's bundle for one CPython version and one machine, named in its folder's name;
  `tools/build.sh --python X.Y`. With `--fetch` the build - never an install - may take the pinned wheels from
  the index by exact version; their digests are kept in a lock file in the tree, and a wheel that differs from
  its line is refused. A wheel's members are hashed against its own record. An install that finds another Python
  says which bundle it wants.
- A-8 (the engine's version; Q20). Said, never refused: an engine that is not the pin is a gap at each start and
  in what the endpoint cannot see, in every beat. A blind endpoint is worse than one that says.
- A-9 (the three systems' gate; Q11). Tests that need a POSIX shell and its signals are collected on Linux
  alone, and the gate says so in its own line of what was not seen; they are not skips.
- A-10 (smaller things; Q6, Q9, finding 20). The server's environment file is root's alone, 0600. The two new
  kinds of gap are ADR-0004's. The README's list of what is not measured gains ownership, a server's whole
  install with the real pip, and the capability question; the check of the sums is not conditional.

## Amendment B (the Table, 2026-11-28) - what the first real machine showed: the rulings

The read is docs/measurements/2026-11-28-field-linux.md. The task after this one is the endpoint on Windows; it
needs B-2, since an endpoint on a second machine reaches no console that listens on loopback alone.

- B-1 (what the endpoint cannot see is the engine's own word). The service reads the holes the engine itself
  names - at its start and in its rounds, from the files the engine documents, importing nothing of it - and
  sends them as what the endpoint cannot see; what a flag of the command names is added to them, never in their
  place. The list is bounded as the beat bounds it, the count of what was left out said. The Fleet's column says
  how many are named, the Endpoint's page each one. An engine whose holes cannot be read is itself said as one.
- B-2 (a console that other machines reach). `install-server.sh --self-signed NAME[,NAME...]` makes, with the
  system's own openssl, a key and a certificate for the names and addresses given (ten years; the key 0600, the
  service's), listens on every address at the port given, and says where the certificate is, to be given to each
  endpoint by `--ca`. It is for an organisation with no certificates of its own, and its words say that a
  certificate of the organisation's own authority is the better way (`--cert`, `--key`). Without a certificate,
  or an origin, the console stays on loopback alone, as before. The agent checks the name as it checks any.
- B-3 (the README). What the field read is moved from its list of what is not measured to a list of what was
  read and where; nothing is called measured that docs/measurements does not hold.
- B-4 (recorded, not built here). A host of Kubernetes: its own parts are taken as candidate trees and one held
  a RHYTHM streak. It is the engine's to learn, in the engine's code once it is brought in (D-9), by a ruling of
  its own; nothing here hides a tree from the console to make it quiet.

## Amendment C (the Table, 2026-11-28) - P1.5 reviewed (NEXT, fifteen findings, none high): the rulings

The packet is docs/review/2026-11-28-P1.5.md.

- C-1 (the reader says what it could not read; findings 1, 9, 10, 11). A part of the engine's state that is not
  of the shape read is said as one line, where the state shows rounds were run. A file past its bound is said as
  past its bound, not as one that cannot be read. Every entry not made into a line, and every note past the
  bound, is counted in what was left out. A round's inventory is taken only where its round is the state's round
  or a later one.
- C-2 (which of the engine's notes are holes; finding 2, the builder's Q1). The engine's own words decide, not
  where a note was made. The service holds one table of the kinds of note the engine can make, each said as a
  hole or not; a test reads the engine's own text at the pin and fails where the engine can make a note the
  table does not hold - on every system the engine names, Windows too. The note the engine calls never a hole is
  not sent as one.
- C-3 (a self-signed console says what it exposes; findings 3, 4, 5, 14, Q7). Its words: the console now answers
  on every IPv4 address of this machine, to whatever can reach it, and a firewall is the organisation's. An IPv6
  name is refused under --self-signed until listening there is measured and ruled. Each name and address is
  judged whole before anything is written, and a key of a run that failed is removed. The folder of the
  configuration is judged - root's, writable by no other - on every run. Names are compared as a set, whatever
  their order or case.
- C-4 (the README says no more than the record; finding 6). What docs/measurements does not hold stays not
  measured, for 26.04.1 too.
- C-5 (a change is said at once; finding 7, Q4). Holes that cease to be readable, or become readable again,
  force a beat.
- C-6 (what is cut first; Q5). When the list must be cut, the service's own words stand first, then the names an
  administrator gave by the flag, then the round's holes, the newest first.
- C-7 (an endpoint follows its console to a new address). Found by the Table when the field's console was to be
  moved from loopback to the network: an enrolled endpoint had no way to follow. `raqib2 agent server --home DIR
  --server URL [--ca FILE]` changes where an enrolled agent sends, judged as at enrolment, its credential kept,
  said in status; `install-agent.sh` run again with another --server does the same and says so.
- C-8 (tests; findings 8, 12, 13, 15). The test that failed by chance drops a named pair. The gate says in its
  own line when the system has no openssl. The engine's writer is run once as Linux and its start notes reach
  the beat. The console reads a count of what was left out only from a list at its bound. The console's own
  serving with a made key is listed as not exercised.
- C-9 (taken as built, and recorded). Q2, Q6, Q8, Q9. Q3: the size of the engine's state over a day is read on
  the field's machine.
