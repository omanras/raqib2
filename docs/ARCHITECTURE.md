# Architecture

Status: design (2026-11-26). It follows docs/DECISIONS.md. Where it names a technology it names a choice made
to start with, and what would change it. Nothing here is built or measured yet.

## The parts

```
  endpoint (Windows, Linux, macOS)                     the organisation's server
 +----------------------------------+                +--------------------------------------+
 |  status app (the user's session) |                |  console (web)  <- administrators    |
 |    state, notices, protected     |                |  API            <- XDR, scripts      |
 |    paths                         |                |  ingest         <- agents            |
 |        | local pipe / socket     |    HTTPS,      |  policy, rules, updates -> agents    |
 |  agent service (the system's)    | ------------>  |  outputs  -> SIEM, XDR, webhooks     |
 |    engine: watch, judge, record  |  agent calls   |  store (a database), evidence files |
 |    queue on disk, updater        |  out, always   +--------------------------------------+
 +----------------------------------+
```

Three things run, and each has one job.

### 1. The agent service

A service of the operating system (a Windows service, a systemd unit, a launchd daemon). It runs the Raqib
engine's host watch: it samples and follows what processes do, tells which trees are AI agents by what they
do, judges with the deterministic rules, and writes every event to a file on the machine with the engine's
chain of hashes.

- It judges on the machine. The server being away changes nothing of what is seen or judged (rule 5).
- It sends each event to the server, at least once, from a cursor in its file; what the server has not taken
  stays on disk, bounded, and what the bound drops is said as dropped (rule 4).
- It calls out; nothing calls in. An endpoint opens no port. Commands from the server (a new policy, a
  request for a collection, an update) are answers to the agent's own call.
- It runs with the system's rights so that the watched user cannot stop it or write its record; a user-level
  agent could be stopped by the very agent it watches.
- It never stops, kills or blocks (D-1).

### 2. The status app

A small program in the user's own session, with an icon near the clock. The service cannot show a window (on
Windows a service has no desktop), so the two are separate and talk over a local pipe or socket whose other end
is checked to be the service.

It shows, and only shows: that the agent is running and since when; whether it reaches the server and when it
last did; what it could not see on this machine; the findings on this machine the policy lets the user see;
and the protected paths (D-5). It is where the user's notices come from (D-6). It can change nothing of the
agent but the user's own protected paths.

### 3. The server

One installation serves one organisation, or many (D-2). It has:

- **Enrolment.** An administrator makes an enrolment token for a group; an installer carries it; the agent
  presents it once and receives a certificate of its own, signed by the server's own authority. From then on
  the agent is known by that certificate (mutual TLS), and a token cannot be used to read anything.
- **Ingest.** Takes events, checks each against the event contract and each run's chain, files it under the
  agent's tenant. A line that is no event is kept as what it is, with the reason; none is dropped in silence.
- **The fleet's state.** For each endpoint: its version, its policy's version, when it last spoke, what it
  cannot see. An endpoint that has passed two of its own heartbeats is silent, and silence is an alert, judged
  by the server's clock and never the endpoint's.
- **Findings and investigation.** See "For the investigator" below.
- **Policy and rules.** Groups of endpoints; a policy per group (which rules, what the user is shown, protected
  paths offered or not, how often the agent speaks); rules with versions, a dry run against recorded events
  before a rule goes out, and a rollout in stages.
- **Updates.** Signed agent packages, offered ring by ring, with a way back.
- **Outputs.** See "Connections".
- **Administration.** Accounts and roles, single sign-on, API tokens, and a record of everything an
  administrator did that no administrator can edit.

## How the two ends talk

HTTPS, the agent calling. After enrolment every call is mutual TLS with the agent's own certificate.

- `enrol` (token -> certificate), once.
- `events` (a batch of lines as the file holds them -> which were taken).
- `state` (a heartbeat with what the agent could not see -> the versions of policy, rules and package the agent
  should have).
- `fetch` (a policy, a rule set, a package, each with its signature).
- `tasks` (what the server asks of this agent, such as a collection for a case -> the agent's answer). A task
  is from a closed list, each read-only on the endpoint (D-1).

The events are the engine's own contract, `raqib-event/1`, unchanged: what a SIEM reads from Raqib today it
reads from Raqib 2.

## What the user sees (D-6)

A notice from the operating system's own notifier, from the status app, when a finding is made on the user's
machine: what was seen, which agent, when; never more of a path or a command than the policy shows.

The policy of the endpoint's group decides: which levels reach the user (all; high only; none), and whether a
protected path's reach always does. "None" exists because an investigation of a person must be able to run
without telling them; the choice, and who made it, is in the administrators' record.

A notice is never the only place a finding lives: it is in the endpoint's record and on the server first.

## For the investigator

- **A timeline** of one endpoint, one agent's tree, one user: every event in order, with what could not be seen
  in the same list, so that a quiet hour and a blind hour never look the same.
- **A search across the fleet**: where else did this program, this destination, this rule appear.
- **A collection on request**: the server asks an endpoint for a fixed, read-only set - its processes, their
  connections, what starts with the system, the agent's own record for a span of time. The request, who made
  it and the answer are part of the case.
- **A case**: findings, timelines, collections and an investigator's notes gathered; exported as one package
  with a manifest of hashes and each run's chain, so that whoever receives it can check that nothing in it was
  changed. Mapped to ATT&CK where a rule has a technique.
- **Retention** set per tenant, and said on every export: what the case holds and what had already aged out.

A model may summarise a case or point at what looks odd; what it says is marked as a model's, and no finding
is closed or lowered by it (rule 3).

## Connections

- **SIEM.** Splunk first (the HTTP event collector, and an app: the field extractions, the searches of
  Raqib's siem/ content, a dashboard). Then Elasticsearch and OpenSearch (Raqib's content as it stands),
  Microsoft Sentinel, and syslog in CEF for what takes nothing else.
- **XDR and everything else.** A REST API over every object the console shows; webhooks on a finding, a silent
  endpoint, a case; events in OCSF.
- The server sends; where an organisation wants the endpoints to send straight to its collector, the engine's
  own forwarder still can.

## Tenancy and roles (D-2)

Every row carries its tenant. A request is bound to one tenant before it reads anything, in one place in the
code - the store, which has no way to read or write without a tenant (rule 11, ADR-0002). Where the database can
itself refuse a row of another tenant (row-level security), that is added as a second guard; it is not the
ground, because not every database has it (D-8).

Roles, per tenant: administrator (policy, enrolment, accounts), analyst (findings, cases, collections), auditor
(reads everything, changes nothing). Above tenants: a provider's operator, who can enter a tenant only as a
named role and whose every entry is in that tenant's record.

Where a provider serves customers, a customer's data lies on storage of its own (D-10): a server of its own, or
a database of its own on a partition of its own on a shared server. Until that is built, tenants of one
installation share one database, told apart by the store alone - right for one organisation, and not yet what a
provider should give its customers.

## Installing

- **The server:** one command on a Linux machine with a container runtime (a compose file: the server and its
  database), then a first-run page that makes the first administrator. Its address and certificate are the only
  things asked.
- **The agent:** a native package for each system - an MSI (also by group policy or a device manager), a deb
  and an rpm, a macOS pkg - that carries its own runtime, so that the machine needs nothing installed first.
  The package is given the server's address and an enrolment token (as properties, or a small file beside it).
  One command also removes it, and the removal is an event the server sees.

## Choices made to start with

- **The agent is the Raqib engine (Python, standard library), packed with its own runtime.** FOR: its rules
  and its reads are measured on real Windows and Linux machines; rewriting them means measuring them again.
  What would change it: the measured cost of the packed agent on an endpoint (memory, disk, start time) being
  more than an organisation accepts - then the sensor is rewritten in a compiled language behind the same
  event contract, and the rules and the server do not move.
- **The server is Python, its pages rendered on the server, and its store one layer over any of several
  databases (D-8, docs/specs/ADR-0002-the-store-over-many-databases.md).** FOR: the event contract and the
  chain's check are one implementation, shared with the agent; no second build chain; an organisation keeps the
  database it already runs.
- **macOS:** the engine's host watch reads Linux and Windows today. A first macOS agent samples processes and
  connections as the Linux one does, without Apple's entitlement; the deep events wait for O-2.

## What it is not

- Not an antivirus and not a prevention product: it stops nothing (D-1).
- Not as deep as a commercial EDR with a driver in the kernel: it reads what the operating system gives a
  service - Sysmon and ETW on Windows, the kernel's process events on Linux - and says what that does not give.
- Not a judge of whether an AI agent is good: it tells what an agent did, and what it could not see.

## Threats it is designed against (to be written in full as docs/THREAT_MODEL.md)

The watched agent, running as the user, that tries to stop or blind the watcher; a stolen enrolment token; a
forged or replayed event; an endpoint that lies about itself; one tenant reaching another's data; an
administrator who misuses the console; the update channel as a way in. Each gets its own entry with what is
done, what is left, and what was measured.
