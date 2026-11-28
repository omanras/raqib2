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

## Not read

- Whether the engine's reader of process events works under the unit without CAP_NET_ADMIN: its child process
  was alive, and the journal said nothing either way. The next read asks the engine's own notes.
- Enrolment against the console and a line seen on the Endpoint page, on this machine.
- The engine dying or hanging under systemd; a stop; the uninstall, with and without --purge.
- A port below 1024; a certificate; `--origin`; a database of another product.
- Debian; any other Ubuntu; Windows; macOS.
