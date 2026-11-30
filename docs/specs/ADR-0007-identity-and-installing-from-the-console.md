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
