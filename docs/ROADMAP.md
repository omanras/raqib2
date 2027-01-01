# Roadmap

The order the commander approved (D-4), in phases. A phase lands when its claims were read on real machines
(GitHub's throwaway Windows, Linux and macOS runners, as Raqib's rig does), not when its code is written. No
dates: each task is small, built, reviewed by a fresh reader, measured, and merged with a number.

## Phase 0 - foundation (this commit)

The decisions, the architecture, the rules of a session. Next in this phase:

- The threat model (docs/THREAT_MODEL.md).
- The gate (`tools/gate.sh`) and CI on the three systems, and the engine pinned: Raqib at a named commit,
  consumed as a dependency (docs/specs/ADR-0001-the-gate-and-the-engine-pinned.md; the task P0.1, in building).
- Three measurements the design rests on - done 2026-11-26, docs/measurements/2026-11-26-phase0.md: the
  engine packed costs 25 to 59 MiB on disk and about 35 to 40 MiB of memory in a watch; it runs with the
  system's rights on Windows as it is; macOS gives a system's daemon every process and its sockets with no
  entitlement. Found on the way, each an engine task before Phase 1: packed, the Linux watch loses its
  process events (said by the watch itself); a notice from the system's own session reaches nobody; the
  engine has no reader for macOS.
- The engine's tasks that followed (docs/measurements/2026-11-27-engine.md), all landed: the packed engine keeps
  its process events (Raqib 0.8.1); a packed engine hands nothing of its packer to what it starts (0.8.2); the
  watch as a real service of Windows - its runner (0.9.0), a killed service started again with the gap said
  (0.10.0), the check of whose the code is (0.11.0 to 0.14.0), and status, install and remove by the engine's
  own commands, with no rights needed to ask (0.15.0 to 0.17.0). Still to come in the engine, before Phase 2: a
  live reader for macOS.

## Phase 1 - the first fleet

What exists at its end: an administrator installs the server with one command, makes an enrolment token,
installs the agent on a Windows machine and a Linux machine, and sees both in the console with what each found
and what each could not see.

- Server: first-run setup, local accounts with a second factor, tenants (D-2), enrolment and the agents'
  certificates, ingest with the contract's and the chain's check, the fleet's page, the findings' page, the
  silent-endpoint alert.
- Agent: the service on Windows and Linux around the engine's host watch; enrolment; sending from a cursor
  with a bounded queue; the heartbeat.
- Status app: the icon, the state, the notice on a finding (D-6) with the policy's three settings.
- Packages: MSI, deb, rpm; install and remove in one command.
- Output: Splunk's HTTP event collector from the server.

Claims to read on the rig: two agents enrol and their events arrive whole (every run's chain); an agent
stopped is an alert within two of its heartbeats, by the server's clock; with the server away for ten minutes
nothing is lost and nothing is judged late; a second tenant sees nothing of the first; a notice appears in the
user's session for a finding and not where the policy says none; the events reach a collector in the shape
Splunk takes.

## Phase 2 - policy, protected paths, updates

- Groups and policies; rules with versions, a dry run, a rollout in stages.
- Protected paths (D-5), layers "asked" and "watched" (docs/specs/PROTECTED-PATHS.md), after its three
  measurements. The administrator's switch per group. The finding `PROTECTED-PATH`.
- The agent's update from the server: signed packages, rings, a way back. It waits for the package key (O-5);
  until then an organisation updates as it installed.
- A first macOS agent (sampling), its package and its status app.

## Phase 3 - investigation

- The timeline; the search across the fleet; the collection on request; the case and its export with a
  manifest of hashes; ATT&CK on findings; retention.
- A model's summary of a case, marked as a model's (rule 3).

## Phase 4 - an organisation's needs

- Single sign-on (OIDC, SAML); the roles in full; the administrators' record; API tokens.
- The REST API in full, webhooks, OCSF, CEF over syslog; the Splunk app; Sentinel; Elasticsearch and
  OpenSearch content from Raqib.
- The provider's operator above tenants, a page to add a customer, and each customer's data on storage of its
  own (D-10): a server per customer reached from the provider's console, or a shared server with a database and
  a disk partition per customer; a backup or a forensic image of one customer holds no other's.
- Reports for those who do not open a console.

## Phase 5 - blocking a protected path (D-7)

- Linux, then macOS (after O-2): the layer "blocked", each after its measurement, with the four things
  docs/specs/PROTECTED-PATHS.md says it must show.

## Waiting for a ruling or for something of the commander's

- Blocking a protected path on Windows (O-1): a driver in the kernel.
- Any response action (D-1).
- Signed Windows packages and notarised macOS packages; macOS's deep events (O-2).
- The package key (O-5); whether a person is always told (O-6); secrets in command lines (O-7).
- Splunk run on the rig (O-4).

## Added by the commander's word, 2026-11-28 (D-11 to D-14)

- Signing in by the user's name alone, straight to its tenant; the provider's master page of all customers
  (D-11, with D-10).
- The server stores alarms alone; a heartbeat is not stored (D-12).
- Installing the agent on machines from the console (D-13).
- General reports with statistics (D-14).

## Added by the commander's word, 2026-11-30 (D-13 first, D-16 to D-20)

- A machine known by its host name, its address and its hardware address (D-16); installing from the console
  first (D-13): ADR-0007.
- All the phases by the whole cycle, with no question brought to him (D-17). macOS set aside (D-18).
- No certificate of ours: each organisation's own, by settings (D-19).
- Every setting on the administrator's console, the rules too - seen, switched, added there (D-20): Phase 2's
  policies and rules, with a settings page for the rest.

## Found by the Table while the console was made anew (ADR-0029), each a task not yet ruled

- An operator of the provider has no page to change its own password (ADR-0024 left it out; ADR-0029 AG-8).
- One task with the store in its scope: ADR-0029 Z-4, N-1, AB-8, AC-2, AC-3, and what AE-7 and AF carry.
