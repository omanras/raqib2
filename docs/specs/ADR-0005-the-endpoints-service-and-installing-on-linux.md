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
