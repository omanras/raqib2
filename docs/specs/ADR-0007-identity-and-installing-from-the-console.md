# ADR-0007 - a machine's identity on the console, and installing an endpoint from the console

The Table, 2026-11-30. Decisions D-13 and D-16; CLAUDE.md rules 4, 5, 10, 11; ADR-0004, ADR-0005.

## Context

The commander installed 0.6.0 on his machine and said two things: the Fleet names a machine by its enrolled name
alone, and there is no place on the console from which the other machines of the network get their agent.

## Decisions

1. What an endpoint says of itself. At enrolment and in every beat: its host name, as the system says it; its
system and that system's version; and for each interface that is up and is not the loopback, its name, its
hardware address where the system gives one, and its IPv4 and IPv6 addresses. Read from the system's own files
and calls, standard library alone, running no command; bounded (sixteen interfaces, eight addresses each, each
text bounded). What cannot be read is said as not read, never left out in silence.

2. What the console keeps and shows. The last said, with its time; and, apart, the address the console heard the
endpoint from (through `--origin`, the one the proxy gives). The Fleet shows, beside the enrolled name: the host
name, the first address, the system. The Endpoint's page shows all of it under two headings - what it says of
itself, and where the console heard it from. Fleet can be searched by any of them, within the tenant. These are
a tenant's data like any other (rule 11).

3. A change of identity is said. A beat whose hardware addresses share none with the ones before - another
machine sending with this credential - is a finding of the server's, with an alarm, beside ADR-0004's run under
a second endpoint. A host name or an address that changed is a finding with no alarm.

4. Installing from the console, the first way (D-13). The Enrolment page gains "Add a machine". An administrator
names the system (Linux; Windows is said there as not built yet) and is given a token for one use, good for one
hour, and a short script made for it - to download, or to copy as one command - to be run as root on the
machine. The script: takes the console's certificate and refuses it unless its fingerprint is the one written in
the script; fetches the endpoint's bundle from the console, by that certificate and by the token, and refuses it
unless its digest is the one written in the script; and runs the bundle's own `install-agent.sh` with the
console's address, the certificate and the token. The token is asked for on the terminal, or read from a file,
never placed on a command line (ADR-0004 A-4). The console serves the bundle to a good token alone.

5. Where the bundle comes from. A server's bundle carries the endpoint's bundle of the same number, whole and
with its digest; `install-server.sh` places it in the console's state, and says so. A console that has none says
on the page what to give it. A console that listens on loopback alone says on the page that no other machine
reaches it, and what makes it reachable (`--self-signed`, `--cert`).

6. Not built here. The console logging in to machines itself (open decision O-10). The endpoint on Windows and
macOS, and so their commands. D-11 and D-12, which follow.

7. The workflow (ADR-0006 D-4). The three systems' workflow installs from the tree, with no pin; makes the
engine's run on Linux alone; gives the Linux job twenty minutes; and takes the history it needs to find main.
The tests that hold its shape change with it.

8. Measured. On the field's machine: the Fleet's new columns for the machine there; and a second machine of the
commander's network given its agent from the console's page.

## Amendment A (the Table, 2026-11-30) - P1.7 reviewed (NEXT, fourteen findings, two high): the rulings

The packet is docs/review/2026-11-30-P1.7.md.

- A-1 (nothing of a request enters the script; findings 1, 9, 13; Q3). The console's address written into a
  script is chosen by the administrator on the page from the names the console's own served certificate holds -
  never taken from the request - and each is held to a closed form: a DNS name, or an IP address with no zone; a
  loopback name or address is not offered. Every other value written is held to a closed form before it is
  written. The fingerprint written is that of the certificate the running console serves.
- A-2 (the bundle lies where root alone writes; finding 2). `install-server.sh` places the endpoint's bundle and
  its digest in a folder of root's own, outside the console's state, read by the service and written by root
  alone; the console's unit names it. Nothing root does at an install follows a name the service's user could
  have placed.
- A-3 (what the agent will verify by, said exactly; finding 3; Q1). For a certificate the console made for
  itself the script hands that certificate to the agent, which verifies by it alone. For a certificate of an
  organisation's own authority the script checks the console by the machine's own store on the very connections
  it makes - the fingerprint is then a second check on the same connections - and the agent verifies by that
  store; an earlier install's kept certificate is removed, so that the script's words are true. The page and the
  script say which of the two holds.
- A-4 (identity never costs the beat; findings 4, 11, 12). A part of an identity that is not of its form is left
  out and said - by the agent where it reads, by the server where it judges, as a finding with no alarm - and
  the beat, its gaps and the lines go on. The identity is sent whole at enrolment and when it changes, and
  otherwise as its digest. An address is an address with no zone; the address heard from is an address or is
  said as not one. Whatever a bound cuts is counted in a line of its own.
- A-5 (ordinary life raises no alarm; findings 5, 6). The agent lists first the interfaces that have a device
  behind them, then the others, and says which are which. "Another machine" is judged only on hardware addresses
  that are not locally administered: the alarm is raised where there were some before, there are some now, and
  none is shared; a beat that names none changes nothing. A changed host name or address is a finding at most
  once an hour for an endpoint, and neither kind is counted against the bound kept for gaps. The Fleet's address
  is the one the endpoint reaches the console from, by its own socket's word; where that is not known the column
  says so.
- A-6 (the one command, and the terminal; findings 7, 8). The form that passed the script through a shell as
  text is removed. The page gives the script to download and, for the other machine, one command that fetches
  the script from an address good for that hour, checks it against the digest the page shows, and runs it; the
  token is typed at its prompt. The terminal's echo is given back on every way out. Each refusal the packet
  names has its test, and a test fails where a second connection is opened.
- A-7 (fetching the bundle; finding 10; Q4). A fetch is not the token's one use, and is bounded - five for a
  token, and the rate of any credential - and written in the record. The bundle's digest is worked out once,
  when the console starts.
- A-8 (the engine's run on Linux alone is the gate's own rule; finding 14; Q7). tools/gate.py says it (ADR-0006
  D-3) in its own line; the workflow injects nothing.
- A-9 (confirmed, and recorded). Q2: behind `--origin` no script is made, and the page says the by-hand way. Q5,
  Q6 as built. Q8: a console that holds a bundle of another number says it has none - a test. A machine cloned
  and enrolled again under its name gives no finding today: recorded for the task that follows enrolments.

## Amendment B (the Table, 2026-12-01) - as it landed (0.7.0): the fixes' readings, taken

- A-5 is judged against every hardware address, not locally administered, that the endpoint has named (the last
  sixty-four), not the last beat's alone: a machine that changes its one such interface raises the alarm once,
  at the first change.
- A-4 is lenient for the identity and the local address alone; a beat whose other parts are not of their form is
  refused whole, as before.
- A-7's five fetches count the script and the bundle together. A-1 reads the certificate's alternative names
  alone, not its common name.
- A folder of bundles left in the console's state by an install made between 0.6.0 and 0.7.0 is not touched; it
  goes with the state at a purge. No such install is known but the field's own.
- The workflow is not read: GitHub still starts no job on this repository (the account's billing).
