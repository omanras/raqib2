# Threat model

Status: design (2026-11-27). It follows docs/ARCHITECTURE.md and docs/DECISIONS.md. Nothing of the server or the
agent's own code is built: "by design" below is what a task must build and show, not what exists. What is
written as measured was measured, on real machines, for the engine this product is built on
(docs/measurements/); everything else is said as not measured. An entry is rewritten by the Table when the code
it speaks of lands, with what the rig then read.

This is a defender's document. It says who might want what from this product, what the design does about it, and
- with the same weight - what is left. It holds no way of doing any of it.

## What is protected

- **The record.** The events an agent wrote, on the endpoint and on the server: that they are whole, in their
  order, and that a time when nothing could be seen reads as that and never as a quiet time (rule 4).
- **The judgement.** That the rules ran on what happened, on the machine, and that nothing the watched program
  says or does can lower a finding (rule 3).
- **What the events hold.** Commands, paths, destinations, users' names: an organisation's working life, and
  each tenant's own (rule 11).
- **The keys.** The server's authority that signs agents' certificates; each agent's certificate; the key that
  signs packages; the key that signs policies and rule sets; administrators' sign-ins and API tokens; the
  credentials of the outputs (a SIEM's token).
- **The endpoint itself.** The agent runs with the system's rights on every machine of an organisation. It must
  never be the easiest way to those rights, from the machine or from the server.
- **The person's trust.** What the status app and a notice tell a user is true, and a person can know that the
  product runs on their machine.

## What is trusted, and what is not

Trusted to be what they are: an endpoint's operating system and whoever holds the system's rights on it; the
server's machine, its operating system and the people who run it; the vendor's build and its signing key (the
commander's, O-2). The product does not defend against these; it says, for each, what they could do (T-5, T-9,
T-8).

Not trusted: everything in a user's session - the watched agent runs there, as the user; the network between an
endpoint and the server; an enrolment token once it has left the console; an endpoint the server has not
enrolled, and what an enrolled one says of itself; one tenant toward another; a single administrator, whose acts
are recorded and not prevented; and the content of every event - text the watched program chose, which is data
wherever it goes and never an instruction, least of all to a model (T-12).

## Where the lines run

```
  the user's session            | the system on the endpoint     |  network  | the server
  ------------------------------+--------------------------------+-----------+---------------------------
  the watched agent             |  agent service (the system's)  |           |  ingest (per certificate)
  the user's own programs  ...  |    its folder, closed          |   mTLS    |  tenant A | tenant B | ...
  status app  --- local pipe -->|    record, queue, certificate  | --------> |  console <- administrators
                                |  the engine's own install tree |  calls    |  signing of policy, rules
                                |                                |  out only |  outputs -> SIEM, webhooks
```

Four lines are crossed, and each threat below sits on one of them: from the user's session into the system's
service (T-1, T-2, T-10); from an endpoint to the server (T-3, T-4, T-5, T-13); between tenants and between
administrators inside the server (T-6, T-7, T-11); and from the server back to every endpoint (T-8, T-9).

## The threats

### T-1 The watched agent stops or blinds the watcher

An AI agent, or what steers it, running as the user at the machine, wants the watch ended, its record changed,
or a stretch of time unseen.

- **By design.** The agent is a service of the system; its folder (record, queue, certificate) is closed to the
  system and the administrators in the call that makes it, and a folder not found so is refused, not repaired. A
  service ended from outside is started again by the system, and its next watch says the one before ended
  without its end and from when nothing was watched. Each run's events are chained by hash, so a cut or a
  changed line is seen by whoever checks it. The server judges an endpoint silent by its own clock after two of
  the endpoint's heartbeats (rule 4). Judging happens on the machine, so cutting the network cuts nothing of
  what is judged.
- **Left.** A user who is an administrator of their machine - common where developers work - can stop the
  service: the system gives them that. The design's answer is not to prevent it but that it cannot be quiet: a
  Stop is an end the service reports, and a silence is an alert. The host watch samples: what begins and ends
  between two rounds, where the system gives no process events, is not seen, and the engine says which source it
  had. A program that does not yet behave as an agent is not told as one.
- **Measured.** On Windows x64 and ARM64, as a real service (Raqib 0.9.0 to 0.16.0): a user outside the
  administrators' group could not stop the service nor end its process; could not read or write its closed
  folder; a folder such a user made first was refused. A killed service was started again by the system, and the
  gap - about half a minute - was in the record and in the events. A start that failed was asked again by the
  system 5 s, 30 s and then every 300 s later.
- **Not measured.** A machine joined to a domain; a start at boot; a machine with an endpoint protection
  product; the Linux unit and the macOS daemon (not built); how often a real agent's act falls wholly between
  two samples.

### T-2 The agent's own code is made somebody else's

A program in the user's session wants the system to run its code: by writing into the folders the service is
loaded from, or by being installed from a place a user can write.

- **By design.** The agent ships packed, as one folder under the system's programs folder, never as a Python
  found on the endpoint. Before the service is made, and again at every start, the engine's check asks whose
  every folder and file on the code's road is; a tree that is not the system's alone is not installed, and a
  service made from one does not watch and says why in the system's log and in its own text. Our installer puts
  the files down and asks the engine's own install; it writes nothing to the service manager itself.
- **Left.** The check at a start is run by the code it judges: it keeps a tree that is not the system's alone
  from being watched and says so; it does not keep such code from having run. The place where that is stopped is
  the installer, before any service exists. A machine whose programs folder an administrator opened to users is
  refused, which is right, and is a support call.
- **Measured.** The check's answers on x64 and ARM64 for a packed copy and a plain interpreter, asked by a user
  and by the system (the same words); the install making nothing from each tree the check refuses; the check of
  a packed agent taking hundredths of a second (docs/measurements/2026-11-27-engine.md).
- **Not measured.** A programs folder with changed access lists; a network or removable drive; Linux and macOS,
  where the same question (who may write anything on the road to the code) has its own answer to be measured.

### T-3 A stolen enrolment token

Somebody who came by a token - from an installer left on a share, a ticket, a chat - wants an endpoint of their
own inside a tenant.

- **By design.** A token belongs to one group, lives for a set time and a set number of enrolments, is shown
  once, and can be withdrawn. It buys one thing: a certificate for a new endpoint. It reads nothing. Every
  enrolment is in the administrators' record with what the endpoint said of itself and where the call came from,
  and the new endpoint is shown as new on the fleet's page. A group can be set so that a new endpoint receives
  its policy only after an administrator has approved it.
- **Left.** Inside the token's life its holder can enrol a false endpoint. That endpoint can send made-up events
  into the tenant (noise and false findings, not a read of anything), and - unless the group asks for approval -
  receive the group's policy: which rules it runs and the paths the group protects. So the policy of a group is
  to be treated as known to whoever can enrol into it, and approval is the default for a group whose policy
  names protected paths.
- **Measured.** Nothing: enrolment is not built.
- **Not measured.** All of it.

### T-4 A forged or a replayed event

Somebody on the network, or an endpoint of another tenant, wants events filed that never happened, or the same
ones twice.

- **By design.** After enrolment every call is mutual TLS. An event is filed under the tenant and the endpoint
  of the certificate that brought it, never under what the event says of itself. Each line is checked against
  the event contract and against its run's chain: the server keeps where each run stands and takes only the line
  that continues it; a line it already has is answered as taken and counted once; a line that is no event is
  kept as what it is, with the reason (rule 4).
- **Left.** The chain shows order and wholeness since the lines were written. It does not show that what a line
  says happened: an endpoint holding its own certificate can write a false line that chains rightly (T-5).
- **Measured.** The engine's chain and its check exist and are tested in the engine. The server's side is not
  built.
- **Not measured.** Ingest under load; a run continued after a crash in the middle of a line.

### T-5 An endpoint that lies about itself

Whoever holds the system's rights on an endpoint, or a copy of its certificate's key, wants the server to
believe the machine is quiet, or to believe something of it that is not so.

- **By design.** The server keeps two times for everything - the endpoint's and its own - and judges silence
  only by its own. A certificate is short-lived, renewed by the agent, and withdrawn from the console. One
  certificate speaking from two places shows as two heads on one run's chain, or two heartbeats' counts out of
  step, and that is a finding of the server's own. The key lives in the agent's closed folder; where the machine
  has a store that binds a key to it, the key goes there (a later task, measured per system).
- **Left.** With the system's rights on the endpoint, what it sends is what the holder wishes, and a true-
  looking, rightly chained, quiet record can be sent. The product's word for every endpoint is "what this
  endpoint told us", and a case's export says so. It is not a sensor that withstands the machine's own
  administrator, and ARCHITECTURE says it is not.
- **Measured.** Nothing of this on the server's side.
- **Not measured.** All of it.

### T-6 One tenant reaches another's data

A user of one organisation on a shared server - or a fault of ours - shows one tenant what belongs to another.

- **By design.** Every row carries its tenant. A request is bound to one tenant in one place in the code before
  it reads anything, and the database itself refuses a row of another tenant, so a filter we forgot is an error
  and not a leak. Evidence files live under their tenant's own place, by names the server made. No log line,
  export, error message or output holds one tenant's data while serving another (rule 11). Identifiers say
  nothing of how many tenants or endpoints there are. Each tenant has its own outputs and its own credentials
  for them. Limits on ingest are per tenant, so one tenant's flood is its own.
- **Left.** The provider's operator stands above tenants: they enter one only as a named role, and every entry
  is in that tenant's own record. Whoever holds the database's own password, or a backup, holds every tenant;
  that is outside the product and is said in the installation guide.
- **Measured.** Nothing: not built. The claim is on the roadmap's Phase 1: a second tenant sees nothing of the
  first.
- **Not measured.** All of it.

### T-7 An administrator misuses the console

A person with a real sign-in wants to watch a colleague, hide a finding about themselves, or weaken the watch
without it being noticed. Or their sign-in was stolen.

- **By design.** Roles, with a second factor. Everything an administrator does is written to a record no
  administrator can edit: chained as events are, and sent to the tenant's SIEM as it is written, so that a copy
  lives where the console's administrators do not rule. The acts that touch a person or weaken the watch are
  named in it one by one: a policy that shows the user no notice; a rule switched off; a collection asked of a
  machine; a person's timeline opened; a protected path added or taken away for a group; an endpoint removed.
- **Left.** A record tells afterwards; it does not prevent. Whether the heaviest acts should need a second
  administrator is to be ruled with the task that builds them. An auditor reads everything, people's commands
  included: what of a command line leaves an endpoint whole is a question for the commander (below).
- **Measured.** Nothing: not built.
- **Not measured.** All of it.

### T-8 The road from the server to every endpoint

The most valuable thing this product could give an intruder: one place from which code or settings reach every
machine of an organisation, received by a service with the system's rights.

- **By design.** Three kinds of thing travel that road, and each is held differently. A package is code: it is
  signed by the vendor's key, which is never on any server; the agent checks the signature against a key it was
  installed with, refuses a version older than its own unless the signed list of ways back names it, and asks
  the engine's check of the unpacked tree before any service is made from it. A policy or a rule set is data: a
  rule can raise a finding or miss one, and nothing in a rule or a policy is ever run, loaded as code, or used
  as a path to run. A task is from a closed list, each read-only, and its details are checked on the endpoint: a
  collection gathers a fixed set - never a path the server names - so that the console cannot be turned into a
  way to fetch any file from any machine. Updates go ring by ring. A change of policy is an event in the
  endpoint's own record, in the administrators' record, and on the status app, with when.
- **Left.** The vendor's signing key, if taken, is everything; where it lives and who can use it is the
  commander's to arrange with O-2, and until then packages are unsigned and say so. A server that is taken can
  send a policy that switches rules off: it cannot do so quietly (the change is recorded on the endpoint and
  leaves for the SIEM), but it can do it.
- **Measured.** Nothing: not built.
- **Not measured.** All of it.

### T-9 The server itself is taken

Somebody holds the server's machine or its database.

- **By design.** It installs closed: the database is reachable from the server alone, the console speaks HTTPS
  only, there is no default password - the first-run page makes the first administrator and can be used once.
  The authority that signs agents' certificates is kept apart from the process that serves the web pages.
  Findings and the administrators' record leave for the SIEM as they are written, and each endpoint keeps its
  own record on its own disk for a time, so what a taken server later says can be compared with what had already
  left it and with what the machines hold.
- **Left.** Everything the server holds, of every tenant, at that moment; and the road of T-8 as far as policies
  and tasks go.
- **Measured.** Nothing: not built.
- **Not measured.** All of it.

### T-10 The pipe between the status app and the service

A program in a user's session - the watched agent among them - talks to the system's service as if it were the
status app; or stands where the service should be and talks to the app; or a second user of a shared machine
reads the first one's findings.

- **By design.** The service makes the pipe, and the app checks that its other end is the service before it
  believes a word. The service checks who is calling and answers each user with their own session's findings
  only. What comes over the pipe is data of bounded length from a closed list of requests; nothing received is
  run or used to build a command. The app can ask for one change only - the user's own protected paths - and the
  service records which process asked. A request to remove a protected path, or any request from a process in an
  agent's tree, is a finding and a notice; from an agent's tree it is also refused, which refuses a request to
  ourselves and stops nothing on the machine (D-1).
- **Left.** An agent that drives the screen - clicking the status app as a person would - is the user as far as
  a program can tell. Any program in a session can show a notice that looks like ours; the status app's own
  window is where a person checks.
- **Measured.** That a program of the system has no desktop: a notice from the service itself reached nobody
  (docs/measurements/2026-11-26-phase0.md), which is why the app exists.
- **Not measured.** The pipe on each system, and what each lets one end know of the other.

### T-11 What the events hold, and where they go

Events carry what was done on a machine - and a command line sometimes carries a password. They leave for a
SIEM, a webhook, a case's export.

- **By design.** Outputs are per tenant, each with its own credentials, kept encrypted. An output's destination
  is set by an administrator and recorded; the server sends to it and follows no redirection, and does not call
  addresses of its own machine or of its database's network on anybody's word. A case's export carries a
  manifest of hashes and says what had already aged out. Retention is per tenant.
- **Left.** The engine records what happened, whole. Masking part of a command before it leaves the endpoint
  would hide secrets and would also hide evidence: it is a policy to be ruled (below), not a default chosen
  silently.
- **Measured.** Nothing: not built.
- **Not measured.** All of it.

### T-12 A model in the loop

The watched agent writes text into its own commands and file names, hoping a model that later reads the case
will call it harmless.

- **By design.** Rule 3: a model raises suspicion and never acquits. Its words are marked as a model's wherever
  they are shown; no finding is closed, lowered or hidden by them. A model is given the events as data, no tool
  and no credential. Whether any model is used, and which, is each tenant's choice, off until chosen, because
  using one sends events to wherever the model runs.
- **Left.** A summary can be wrong or steered, and a hurried analyst can believe it. The marking is what the
  product can do.
- **Measured.** Nothing here. The engine's own suspect layer is schema-constrained and tested in the engine.
- **Not measured.** A model summarising a real case.

### T-13 Flood and exhaustion

An endpoint, enrolled or not, sends more than the server can take; or a busy machine makes more than its agent
can send.

- **By design.** The agent's queue on disk is bounded and what the bound drops is said as dropped, with a count
  (rule 4). Ingest is limited per endpoint and per tenant; a batch that is refused is told when to come back,
  and the agent waits. Enrolment and sign-in are limited by source.
- **Left.** Many enrolled endpoints sending together, by fault or by intent, can slow their own tenant.
- **Measured.** Nothing: not built.
- **Not measured.** All of it; the roadmap's claim is ten minutes without the server with nothing lost and
  nothing judged late.

### T-14 What we are built from

A dependency, a build tool or the build's own machine is changed, and the change ships inside our package.

- **By design.** The engine is named by a commit, not a branch or a range (ADR-0001), and uses the standard
  library alone. The packer is one named version, the one the measurements used. The server's dependencies are
  few, each named exactly with its hash. The gate refuses a private key in the tree and a real name of anything
  (ADR-0001). Packages are built by CI from the tagged tree and nothing else, and signed (O-2).
- **Left.** Until O-2, packages are unsigned and say so, and an administrator has only a published hash to
  compare. The CI provider's machines are trusted for the build.
- **Measured.** What pip records of an engine installed from a commit (ADR-0001).
- **Not measured.** A build repeated on a second machine giving the same bytes.

### T-15 Protected paths as a map

The list of what a person protects says where their valuables are; and the layer "asked" writes into files that
agents read.

- **By design.** A user's protected paths are kept in the agent's closed folder and shown to that user only; a
  finding names the path reached, as any finding names a path. Into an agent's settings we write the keep-out
  entries in the form measured for that agent and nothing else, and what we wrote is listed for the user. The
  product says each layer by its own name - asked, watched, blocked - and never the stronger for the weaker
  (docs/specs/PROTECTED-PATHS.md).
- **Left.** Whether the server holds users' own protected paths as paths, or only what a finding needs, is to be
  ruled with that task. An agent that ignores what it was asked is held by the layer "watched" alone: told of,
  not kept out.
- **Measured.** Nothing: the specification's own measurements are still to do.
- **Not measured.** All of it.

### T-16 The product turned on the people it serves

An organisation uses a watcher of AI agents as a watcher of its employees.

- **By design.** It follows the trees of AI agents, not a person's own programs. By default a user sees every
  finding on their machine (D-6); a policy that shows none is recorded with who chose it. The status app always
  shows that the agent runs and since when. Retention is set, and said on every export.
- **Left.** An agent's tree shows what a person asked the agent to do. That is what the product is for, and it
  is also knowledge about that person; the roles and the record (T-7) are what stands between the two.
- **Measured.** Nothing: not built.
- **Not measured.** All of it.

## What this asks of the design, gathered

Each of these came out of an entry above and is not yet in ARCHITECTURE; each is ruled by the Table with the
task that builds it, measured first where it rests on what a system gives.

- A group can require an administrator's approval before a new endpoint receives its policy (T-3).
- One certificate speaking from two places is a finding of the server's own (T-5).
- The administrators' record leaves for the SIEM as it is written (T-7, T-9).
- A collection gathers a fixed set and never a path the server names; nothing in a rule or a policy is ever run
  (T-8).
- A package is signed by a key that is on no server; a way back is itself signed (T-8).
- A request over the local pipe from a process in an agent's tree is refused and is a finding; taking a
  protected path away is always a notice (T-10).
- An output never reaches the server's own addresses, and follows no redirection (T-11).

## Asked of the commander

- **The icon.** May an administrator hide from a user that the agent runs on their machine? The Table's
  recommendation: no - a policy can silence notices (ARCHITECTURE, "What the user sees"), and the status app
  still shows that the agent runs. A product that can hide itself is a different product (T-16).
- **Secrets in command lines.** May a policy mask part of a command before it leaves the endpoint? It hides
  passwords from the server and the SIEM, and it hides evidence from an investigator. The Table's
  recommendation: record whole on the endpoint always; let a tenant's policy mask what is sent, by named
  patterns, with every masking counted and said (T-11).

## Not covered

Physical access to a machine; the operating system's own faults; an attack on the SIEM or on a model's provider;
the organisation's choice of who is an administrator. Blocking (D-7) has its own entry when its mechanism is
measured: a service that refuses opens is a new way to lock a person out of their own files, and
docs/specs/PROTECTED-PATHS.md already says what it must show first.
