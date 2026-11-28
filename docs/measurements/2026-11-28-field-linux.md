# The first read on a real Linux machine - 2026-11-28

A virtual machine of the commander's own, made for this: Ubuntu Server 26.04.1 LTS, kernel 7.0, Python 3.14.4,
systemd 259. The bundles of 0.3.0 with the fixes of P1.4b, built by tools/build.sh --fetch for CPython 3.14,
were copied to it and installed by `install-server.sh --organisation NAME` and `install-agent.sh --server
http://127.0.0.1:8443 --later`, each as root, by one script that then wrote what it read to a file. The file was
read by the Table. No name or address of that machine is written here.

## Found, and fixed before 0.4.0

- The first run stopped: `raqib2 server init --db-file /dev/stdin`, run as the service's own user, was refused -
  "Permission denied: '/dev/stdin'" - so no store was made and no unit was written. No test here had shown it:
  it needs a second user. The URL is now read from the input already open (`--db-file -`).
- The Table's own script gave `--later` with no `--server`; the install refused it in words, rightly.

## Read on the second run (after the first had stopped half-way)

- python3-venv was not there on a fresh Ubuntu Server; the script installed it with apt. The install itself used
  no network.
- A run again after a run that stopped half-way went through: the account kept, the state kept, the store made.
- systemd took both units: enabled, active (running), a minute after.
- The account raqib2: a system account (uid below 1000) with the nologin shell.
- Modes and owners: the state 0700 and the database 0600, the service's; the environment file 0600, root's; the
  agent's home 0700, root's.
- The console answered on the loopback address alone (303 to its first-run page); the listener is 127.0.0.1:8443
  and nothing else.
- Under the unit's hardening the engine's watch ran: a round every 10 s, some 460 records of /proc read each
  round, its events file, its rounds and its heartbeat written and growing; six lines of events in the first
  minute (watch, tree, note).
- `agent status`: not enrolled, the service's word 3 s old, the engine's watch running and beating; exit 2.
- `systemd-analyze security`: 2.6 (OK) for the endpoint's service, 3.0 (OK) for the console.
- The machine also runs a small Kubernetes: the engine took its kubelite and calico-node as candidate trees (a
  tree that talks and has children). No finding was raised. Recorded for the engine's own work (D-9).

## Read after, the same day: enrolment, and a machine on the console

- The console's first run was taken in a browser through an ssh tunnel with the one-time code from root's log; a
  token was made on the Enrolment page; `raqib2 agent enrol --token-file` enrolled the machine, its credential
  kept at 0600.
- The Fleet page then showed the machine ACTIVE, heard 0 s before, its beat 60 s, its chain WHOLE, the engine
  0.17.0. This is the first endpoint of a real machine on the console.
- The reader of process events: the engine's own note in its events says that a process that begins and ends
  between two rounds is heard, by its helper process. So it runs under the unit as written. This is the engine's
  word of itself; no short-lived process was shown caught.
- A fault for the next task: the Fleet said of the machine "cannot see: nothing named", while the engine at its
  start names eleven holes. What the endpoint cannot see is taken today from a flag of the command, not from the
  engine's own holes; the console must show the engine's.
- The engine followed a RHYTHM streak of the machine's calico-node and ended it after ten rounds without a
  cycle: no finding, and one more sign that a host of Kubernetes is noise the engine must learn.

- The service took the enrolment by itself, with no start again: the commander's word, the same hour.

## The third read, the same day: 0.5.0 over the installs there, and the console moved to the network

The bundles of 0.5.0, by one script in two steps; its file read by the Table, and the commander's word of what a
browser showed.

- Both installs run again over the ones there kept what was configured and said so: the store, the address, the
  enrolment and its credential. The endpoint went on sending; `agent status` ended 0.
- `install-server.sh --self-signed ADDRESS`: a key 0600 and the service's, a certificate 0644 and root's - not
  an authority, for a server alone, the address as its alternative name, ten years. The change of address was
  said. Under systemd the console then served https on every IPv4 address at its port; plain http on loopback
  answered no more; https with the certificate given was answered (303 to the Fleet), and with no certificate
  given the client refused.
- The enrolled endpoint was moved after its console (`install-agent.sh` again with the new --server and --ca):
  status said "moved from" the old address, "its credential kept", and the console's log showed its beats and
  lines taken (200) from the new address.
- A browser on another machine of the same network reached the console directly at its address and signed in:
  the commander's word. The browser's warning of a self-signed certificate is as said.
- The engine's state after five hours: 33 kB, far below the bound the service reads.

Found in this read:

- The engine's record of its rounds (rounds.jsonl) was 8.3 MB after five hours - some 40 MB a day - and the
  engine has no bound or rotation for it; its events file grows too (0.2 MB in the same hours). An endpoint's
  disk fills in time. This is the engine's to change, and the first change it needs (D-9).
- Each install run again starts the unit again, and so the engine's watch, though the words of the move say
  "with no start again". The words are the command's; the install's own restart is not said.
- The commander's word on the sign-in page: an organisation's name mistyped keeps a person out; it should be
  chosen, not typed. D-2 already says a single organisation sees no tenancy at all, and the page asks it.
- The Fleet's "cannot see" column, for the real engine under the unit: "15 named", where 0.4.0 had said "nothing
  named" (the commander's word, twenty minutes after the move).

## Not read

- The Endpoint page's own lines.
- The engine dying or hanging under systemd; a stop; the uninstall, with and without --purge.
- A port below 1024; a certificate; `--origin`; a database of another product.
- Debian; any other Ubuntu; Windows; macOS.
