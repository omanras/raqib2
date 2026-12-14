# Threat model

Status: design (2026-11-27), written twice and read by two fresh reviewers, the second's verdict NEXT
(docs/review/2026-11-27-threat-model.md). It follows docs/ARCHITECTURE.md and docs/DECISIONS.md. Nothing of the
server or of this product's own endpoint code is built: "by design" below is what a task must build and show,
not what exists.

What is written as measured was read on real machines and is in docs/measurements/ at the strength written here
- the system, the processor and the engine's version are named where that file names them, and where it does
not, that is said - or, where an entry says so, in an ADR of this tree. What the engine's own tests or its rig
hold is said as that, and is not called a measurement of ours. The engine is pinned at Raqib 0.17.0 (ADR-0001);
the readings below are of Raqib 0.8.0 to 0.17.0. An entry is rewritten by the Table when the code it speaks of
lands, with what the rig then read.

This is a defender's document. It says who might want what from this product, what the design does about it, and
- with the same weight - what is left. It holds no way of doing any of it.

Words used in one sense each. "The service" is this product's own program on an endpoint; "an AI agent" is what
it watches. "The endpoint's record" is the events the service wrote. "The administrators' record" is the list of
what was done on and by the console: administrators' acts, tokens' acts, and the server's own (an enrolment, a
renewal, a restore). Two kinds of place are kept apart: the service's code, which anybody may read and run and
only the system may change; and the service's folder, which only the system and the machine's administrators may
read or write.

## What is protected

- **The endpoint's record.** On the endpoint and on the server: that it is whole, in its order, and that a time
  when nothing could be seen reads as that and never as a quiet time (rule 4).
- **The judgement.** That the rules ran on what happened, on the machine, and that nothing an AI agent says - in
  a command, a file's name, a page - lowers a finding (rule 3). What a program can do once it holds the system's
  rights is another matter, and is T-5.
- **What the events hold.** Commands, paths, destinations, users' names: an organisation's working life, and
  each tenant's own (rule 11).
- **The keys.** The server's authority that signs the services' certificates; each service's certificate; the
  product's package key, which signs the code an endpoint will take; the key that signs policies and rule sets;
  administrators' sign-ins; API tokens; the credentials of the outputs (a SIEM's token).
- **The endpoint itself.** The service runs with the system's rights on every machine of an organisation. The
  aim is that it is never the easiest way to those rights, from the machine or from the server; each place where
  that is not yet held is said (T-2, T-8, T-19).
- **The person's trust.** What the status app and a notice tell a user is true. Whether a person can always know
  that the product runs on their machine is asked of the commander below.

## What is trusted, and what is not

Trusted to be what they are: an endpoint's operating system and whoever holds the system's rights on it; the
server's machine, its operating system and the people who run it; the holder of the product's package key; and
what the product is built from and on - the engine's public repository at the pinned commit, the packer, the CI
provider's machines (T-14). Against a holder of the system's rights on an endpoint the product has no defence on
that endpoint; what it has is on the server, against a copied key and against silence (T-5).

Not trusted: everything in a user's session - the AI agent runs there, as the user; the network between an
endpoint and the server; an enrolment token once it has left the console; an endpoint the server has not
enrolled, and what an enrolled one says of itself; one tenant toward another; a single administrator, whose acts
are recorded and not prevented; and the content of every event - text an AI agent chose, which is data wherever
it goes: on a page, in an export, in a notice, in a log, before a model (T-12, T-18).

## Where the lines run

```
  the user's session            | the system on the endpoint     |  network  | the server                | outside
  ------------------------------+--------------------------------+-----------+---------------------------+----------
  an AI agent                   |  the service (the system's)    |           |  ingest (per certificate) |  SIEM
  the user's own programs  ...  |    its folder, the system's    |   mTLS    |  tenant A | tenant B | .. |  webhooks
  status app  --- local pipe -->|    record, queue, certificate  | --------> |  console <- administrators|  a model
                                |  the tree its code is run from |  calls    |  signing of policy, rules |
                                |                                |  out only |  outputs  --------------> |
```

Five lines are crossed. From the user's session into the system's service: T-1, T-2, T-10, T-19, T-20. From an
endpoint to the server: T-3, T-4, T-5, T-13, T-17. Between tenants and between administrators inside the server,
and from a browser into it: T-6, T-7, T-18. From the server back to every endpoint: T-8, T-9. From the server
out to a SIEM, a webhook or a model: T-11, T-12. Four entries sit on no line: what the product is built from
(T-14), what protected paths give away (T-15), what the product is to the people it watches (T-16), and clocks,
logs and backups (T-21).

## The threats

### T-1 An AI agent stops or blinds the watcher

An AI agent, or what steers it, running as the user at the machine, wants the watch ended, the endpoint's record
changed, or a stretch of time unseen.

- **By design.** The service is the system's. Its folder (record, queue, certificate) is made, in the call that
  makes it, readable and writable by the system and the administrators and by nobody else; a folder not found so
  is refused, not repaired. A service ended from outside is started again by the system, and its next watch says
  the one before ended without its end and from when nothing was watched. Each run's events are chained by hash,
  so a cut or a changed line is seen by whoever checks it. The server judges an endpoint silent by its own clock
  after two of the endpoint's heartbeats (rule 4). Judging happens on the machine, so cutting the network cuts
  nothing of what is judged. The fleet's page says, for each endpoint, whether the users signed in to it are
  administrators of it.
- **Left.** Where the user is an administrator of the machine - common where developers work - the line between
  the session and the service is only the operating system's own asking before a program takes those rights. A
  program that has them can stop the service, open its folder and write its record; on such a machine the watch
  is "what this endpoint told us" (T-5) and no more. A Stop and a kill are loud - the first is reported, the
  second leaves a gap that is said, and both end in the server's alert on silence - but a quiet change by a
  holder of the system's rights is not excluded. The host watch samples: what begins and ends between two
  rounds, where the system gives no process events, is not seen, and the engine says which source it had. A
  program that does not yet behave as an AI agent is not told as one.
- **Measured.** On Windows, x64 and ARM64, as a real service, while the engine's runner was being built (it
  landed as Raqib 0.9.0): a user outside the administrators' group could not stop the service nor end its
  process, and was refused its folder once that was closed to all but the system and the administrators; a
  folder such a user made first stayed that user's after it was closed, which is why the runner refuses a folder
  it did not find made so. Measured for Raqib 0.16.0 (the file names no processor): a start that failed was
  asked again by the system 5 s, 30 s and then every 300 s later. Not a measurement of ours but the engine's
  rig's word, read once, at the merge of 0.17.0, on x64: its claims X48 and X52 to X54 met - a service ended
  from outside runs again and says the gap; a service made from a tree a user may write does not watch.
- **Not measured.** Which signed-in users are administrators, as the service can read it; a machine joined to a
  domain; a start at boot; a machine with an endpoint protection product; the Linux unit and the macOS daemon
  (not built); how often a real AI agent's act falls wholly between two samples.

### T-2 The service's own code is made somebody else's

A program in the user's session wants the system to run its code: by writing into the folders the service is
loaded from, or by the service being installed from a place a user can write.

- **By design.** The service ships packed, as one folder, built with one named packer on a Python older than
  3.14, and never runs on a Python found on the endpoint. On Windows it is installed under the system's programs
  folder, on a fixed disk by that disk's own letter; where it lives on Linux and macOS is ruled after the same
  question is measured there. Before the service is made, and again at every start, the engine's check asks
  whose every folder and file on the code's road is: owned by the system, the administrators or the system's
  installer, and nobody else given more than to read and run it. A tree that fails that is not installed, and a
  service made from one does not watch and says why in the system's log and in its own text. Our installer puts
  the files down and asks the engine's own install; it writes nothing to the service manager itself.
- **Left.** The check at a start is run by the code it judges: it keeps a tree that is not the system's alone
  from being watched and says so; it does not keep such code from having run. The place where that is stopped is
  the installer, before any service exists (T-19). A machine whose programs folder an administrator opened to
  users is refused, which is right, and is a support call.
- **Measured.** The check's answers for a packed copy and for a plain interpreter, and the install making
  nothing from each tree the check refuses, on x64 and ARM64 (Raqib 0.11.0 to 0.16.0); the check of a packed
  copy taking hundredths of a second; the check asked by the system's own account saying word for word what it
  says to the user who asked (Raqib 0.14.0; the file names no processor for that reading).
- **Not measured.** A programs folder with changed access lists; a network or removable drive; Linux and macOS,
  where the same question (who may write anything on the road to the code) has its own answer to be measured.

### T-3 A stolen enrolment token

Somebody who came by a token - from an installer left on a share, a ticket, a chat - wants an endpoint of their
own inside a tenant.

- **By design.** A token belongs to one group, lives for a set time and a set number of enrolments, is shown
  once, and can be withdrawn. By itself it reads nothing; it buys one thing, a certificate for a new endpoint.
  Every enrolment is in the administrators' record with what the endpoint said of itself and where the call came
  from, and the new endpoint is shown as new on the fleet's page. A group can be set so that a new endpoint
  receives its policy only after an administrator has approved it.
- **Left.** Inside the token's life its holder can enrol a false endpoint. That endpoint can send made-up events
  into the tenant (noise and false findings, not a read of anything), and - unless the group asks for approval -
  its certificate receives the group's policy: which rules it runs and what the group protects. So the policy of
  a group is to be treated as known to whoever can enrol into it. Machines that are made new at every start
  (virtual desktops) enrol again each time, and approval by hand does not fit them: how they enrol is to be
  ruled with the task.
- **Measured.** Nothing: not built.
- **Not measured.** All of it.

### T-4 A forged or a replayed event

Somebody on the network, or an endpoint of another tenant, wants events filed that never happened, or the same
ones twice.

- **By design.** After enrolment every call is mutual TLS. An event is filed under the tenant and the endpoint
  of the certificate that brought it, never under what the event says of itself. Each line is checked against
  the event contract and against its run's chain. A line the server already has is answered as taken and counted
  once. A line that does not continue the chain as the server holds it - after a hole the queue's bound left,
  after a machine was set back, or made up - is not refused into silence: it is kept, and the break is filed as
  a finding of the server's own with both ends of it (rule 4). A line that is no event is kept as what it is,
  with the reason.
- **Left.** The chain shows order and wholeness since the lines were written. It does not show that what a line
  says happened: an endpoint holding its own certificate can write a false line that chains rightly (T-5).
- **As built (2026-12-01; ADR-0004, ADR-0009 Amendment A-2).** Calls are not mutual TLS: an endpoint's requests
  are bound by a credential sent with them, over the console's TLS. The chain has no key. Whatever ends TLS
  before the console can therefore read and change what passes, and can pass a line as its digest alone: the
  server then counts it and keeps nothing, and no break shows. Open decision O-11 (each request signed).
- **Measured.** Nothing. The engine's chain and its check are the engine's, held by its own tests; the server's
  side is not built.
- **Not measured.** Ingest under load; a run continued after a crash in the middle of a line; a break after a
  restore (T-21).

### T-5 An endpoint that lies about itself

Whoever holds the system's rights on an endpoint, or a copy of its certificate's key, wants the server to
believe the machine is quiet, or to believe something of it that is not so.

- **By design.** Against a copied key: one certificate with two runs alive at once, or one run's chain with two
  heads, or two heartbeats' counts out of step, is a finding of the server's own. A certificate is short-lived,
  renewed by the service, and withdrawn from the console (T-17). The key lives in the service's folder; where
  the machine has a store that binds a key to it, the key goes there (a later task, measured per system).
  Against silence: the server keeps two times for everything - the endpoint's and its own - and judges silence
  only by its own.
- **Left.** With the system's rights on the endpoint, what it sends is what the holder wishes, and a true-
  looking, rightly chained, quiet record can be sent. The product's word for every endpoint is "what this
  endpoint told us", and a case's export says so. It is not a sensor that withstands the machine's own
  administrator. A machine copied with its certificate, and a machine set back to an old state, look to the
  server like a copied key or a broken chain; it says which signs it saw and does not claim to tell the cases
  apart.
- **Measured.** Nothing: not built.
- **Not measured.** All of it.

### T-6 One tenant reaches another's data

A user of one organisation on a shared server - or a fault of ours - shows one tenant what belongs to another.

- **By design.** Every row carries its tenant. A request is bound to one tenant in one place in the code before
  it reads anything, and the database itself refuses a row of another tenant - which holds only while the server
  signs in to the database as a role that neither owns the tables nor may pass those rules, and that is part of
  the design. Work outside a request (a scheduled job, an output, an export) is bound to a tenant by the same
  one place. Evidence files live under their tenant's own folder, by names the server made. No log line, export,
  error message or output holds one tenant's data while serving another (rule 11). Identifiers say nothing of
  how many tenants or endpoints there are. Each tenant has its own outputs and its own credentials for them, and
  its own limits on ingest.
- **Left.** The provider runs the server and holds the database: against the provider a tenant has no defence in
  the product. That the provider's operator enters a tenant only as a named role, with every entry in that
  tenant's own administrators' record, is a trace among honest parties and not a control. Whoever holds the
  database's own password, or a backup, holds every tenant; that is said in the installation guide. The machine,
  the database and the door every unenrolled caller knocks on are shared: one tenant's flood can still slow
  another (T-13).
- **Measured.** Nothing: not built. The claim is on the roadmap's Phase 1: a second tenant sees nothing of the
  first.
- **Not measured.** All of it.
- **Amended (ADR-0023).** Each organisation's rows lie in a store of its own, found through the installation's
  directory by its id; a store refuses a call of any other tenant; no transaction spans two stores. A backup, a
  restore or an image of one customer's store holds no other's on SQLite, and on PostgreSQL with a server for
  each customer; with a database for each on one server the WAL is shared, said. Left: the directory names every
  customer; the machine, its process, its memory and its swap are shared; whoever holds the machine reads every
  store and every key (T-9). One key seals for one customer. A customer's store filled to its end fails that
  customer's writes alone (T-13). A partition really mounted is the field's word, not measured here.

### T-7 An administrator misuses the console

A person with a real sign-in wants to watch a colleague, hide a finding about themselves, weaken the watch or
take data out without it being noticed. Or their sign-in was stolen.

- **By design.** Roles, with a second factor at sign-in. Three lists, each written in the code in one place. The
  acts recorded: everything an administrator or a token does that reads a person's doings, changes anything or
  lets data leave - a person's timeline opened, a collection asked of a machine, a case exported among them -
  goes to the administrators' record, which no administrator can edit: chained as events are, and sent to the
  tenant's SIEM as it is written. The acts that ask the second factor again, because they weaken the watch or
  change who may do what: a policy that shows the user no notice; a policy that lets the names of protected
  paths leave the machine; a rule switched off; an endpoint removed, approved or marked to retire; an output
  added or changed; a model switched on; an API token or an enrolment token made; retention lowered; a role
  given; a protected path taken away for a group. The acts barred to an API token are that same second list
  (T-18). A change of an output is sent to the old destination before it takes effect.
- **Left.** A record tells afterwards; it does not prevent. The copy in the SIEM is outside the console but not
  outside the reach of the administrators who set where it goes; the last line above is what the design does
  about that, and an organisation that wants more gives its SIEM to other hands. Whether the heaviest acts need
  a second administrator is to be ruled with the task that builds them. An auditor reads everything, people's
  commands included (O-7, below).
- **Measured.** Nothing: not built.
- **Not measured.** All of it.
- **Amended (ADR-0022).** With single sign-on an administrator sets the provider that vouches for the
  organisation's people: a taken administrator's quietest way back in is a provider of their own. Turning it on
  and a change of its issuer are findings with an alarm that leave as written; the secret is asked again at a
  change of where it goes; and the console now calls, at sign-in, addresses an administrator set - judged at
  each call as an output's are, over https alone, bounded, no body shown. A way in without the provider is
  always kept (at least one administrator by password and second factor), and each use of it is an alarm.

### T-8 The road from the server to every endpoint

The most valuable thing this product could give an intruder: one place from which code or settings reach every
machine of an organisation, received by a service with the system's rights.

- **By design.** Three kinds of thing travel that road, and each is held differently. A package is code. The
  service takes no package that is not signed by the product's package key - a key of the product's own, apart
  from the operating systems' signing of O-2, held on no server - and checks the signature against the public
  half it was installed with; it refuses a version older than its own unless a signed list of ways back names
  it, and the engine's check is asked of the unpacked tree before any service is made from it. Until the package
  key exists the update road is closed: an organisation updates by installing the new package as it installed
  the first. A policy or a rule set is data, signed by a key of the tenant's on the server: a rule can raise a
  finding or miss one, and nothing in a rule or a policy is ever run, loaded as code, or used as a path to run.
  A task is from a list that is fixed in the service's own code, each read-only, and its details are checked on
  the endpoint: a collection gathers a fixed set - never a path the server names. Updates go ring by ring. A
  change of policy is an event in the endpoint's own record and in the administrators' record.
- **Left.** The package key, if taken, is everything: that the console cannot be turned into a way to fetch any
  file from any machine holds only while nobody else can sign code for the service. Who holds the key and where
  is asked of the commander (O-5). The policy key is on the server, so a server that is taken can send a policy
  that switches rules off, shows a user no notice, or lets the names of protected paths leave the machine. It
  also rules the outputs, so the change need not reach the SIEM; what it cannot reach is each endpoint's own
  record of the change, which is read only when somebody looks.
- **As built (2026-12-02; ADR-0012, its decision 9; O-12).** A policy is not signed. It is data of a fixed form
  (the engine's switches and thresholds, rules made from checked answers, the beat), judged by the engine on the
  server before it is kept and again by each endpoint's own engine before it is taken, whole or not at all; it
  comes on the road the endpoint's lines go and no further. A server that is taken can therefore turn rules off;
  each act that turns a rule off or removes one leaves for the organisation's own watch with an alarm, and each
  endpoint keeps its own record of what it took and what it refused. Read on GitHub's Windows and Linux runners,
  not in the field. No package, update or task travels this road yet.
- **Measured.** Nothing: not built.
- **Not measured.** All of it.
- **Amended (ADR-0021).** A fourth thing travels the road: a request to give the watcher's own kept lines of a
  span. It names no path and no command; the endpoint reads its one events file and nothing else, takes the
  smaller of each bound and its own, and tells the person first. A taken server can ask those lines of any
  endpoint within the bounds, and each asking is told on the machine; it can make nothing run.

### T-9 The server itself is taken

Somebody holds the server's machine or its database.

- **By design.** It installs shut: the database is reachable from the server alone, the console speaks HTTPS
  only, there is no default password. The first-run page makes the first administrator, works once, and asks for
  a one-time code the installing command showed on the installer's own terminal, so that the first person to
  find the page is not the first administrator; an organisation that installs by automation keeps that output as
  it keeps a password. The authority that signs services' certificates is kept apart from the process that
  serves the web pages. Findings and the administrators' record leave for the SIEM as they are written, and each
  endpoint keeps its own record on its own disk for a time, so what a taken server later says can be compared
  with what had already left it and with what the machines hold.
- **Left.** Everything the server holds, of every tenant, at that moment; the outputs from then on; and the road
  of T-8 as far as policies and tasks go. If the authority's key was taken, a new authority reaches the
  endpoints only as T-17 says: by installing again, or by a package signed with the package key.
- **Measured.** Nothing: not built.
- **Not measured.** All of it.

### T-10 The pipe between the status app and the service

A program in a user's session - an AI agent among them - talks to the system's service as if it were the status
app; or stands where the service should be and talks to the app; or a second user of a shared machine reads the
first one's findings.

- **By design.** The service makes the pipe, and the app checks that its other end is the service before it
  believes a word. The service checks who is calling and answers each user with their own session's findings
  only. What comes over the pipe is data of bounded length from a fixed list of requests; nothing received is
  run or used to build a command. One request changes something: the user's own protected paths. The service
  takes it only from a caller it can tell is the status app, and records which process asked. It is taken or
  refused by who the caller is - never by the judgement that the caller belongs to an AI agent: a refusal
  decided by that judgement would be an act against an agent, and D-1 and rule 6 allow one such act only (D-7).
  Where a request does come from a process in an AI agent's tree, that is a finding. A protection of a person's
  own that is taken away is told to that person by a notice, whatever the policy shows of findings: it is their
  own setting, and is an event the console sees, as the specification says.
- **Left.** The status app and an AI agent run as the same user, and what the system lets one program of a user
  do to another, an AI agent may do to the status app; telling "the status app" from "a program of the same user
  that drives it" is not something the system gives. So an AI agent can lift a person's protection, through the
  person's own app or through the screen, and from then on a reach of that path is no finding of a protected
  path. What the design holds is only that the lifting is seen: by the person, in a notice and in the list, and
  by the console. This is a limit of D-5 itself, and docs/specs/PROTECTED-PATHS.md says it under what it cannot
  promise. Any program in a session can show a notice or a window that looks like ours.
- **Measured.** On Windows x64, in one run (Raqib 0.8.0), with the watch run as the system through a scheduled
  task (not a real service), its notice reached nobody. A real service runs in session 0 with no standard
  streams at all (x64 and ARM64; read while the runner was being built, the file names no version). That is why
  the app exists.
- **Not measured.** The pipe on each system, and what each lets one end know of the other.

### T-11 What the events hold, and where they go

Events carry what was done on a machine - and a command line sometimes carries a password. They leave for a
SIEM, a webhook, a case's export.

- **By design.** Outputs are per tenant, each with its own credentials, kept encrypted. An output's destination
  is set by an administrator and recorded (T-7). The server sends to it and follows no redirection, and does not
  connect to a list of addresses written in one place: loopback, link-local, the server's and the database's
  own, and the private ranges unless the installation's own configuration names one - checked for the address it
  actually connects to, each time, for an output, a webhook and a model alike. A case's export carries a
  manifest of hashes and says what had already aged out. Retention is per tenant. No token, key or credential is
  written to any log of the server, the service or the installer.
- **Left.** The engine records what happened, whole, and the server holds it whole; what of it leaves for a
  third party is O-7. A manifest of hashes shows a change only to somebody who received the manifest, or its
  hash, by another road; the export says so.
- **Measured.** Nothing: not built.
- **Not measured.** All of it.

### T-12 A model in the loop

An AI agent writes text into its own commands and file names, hoping a model that later reads the case will call
it harmless.

- **By design.** Rule 3: a model raises suspicion and never acquits. Its words are marked as a model's wherever
  they are shown; no finding is closed, lowered or hidden by them. A model is given the events as data, no tool
  and no credential. Whether any model is used, and which, is each tenant's choice, off until chosen, because
  using one sends events to wherever the model runs.
- **Left.** A summary can be wrong or steered, and a hurried analyst can believe it. The marking is what the
  product can do.
- **Measured.** Nothing. The engine's own suspect layer is the engine's, held by its own tests.
- **Not measured.** A model summarising a real case.

### T-13 Flood and exhaustion

An endpoint, enrolled or not, sends more than the server can take; or a busy machine makes more than its service
can send.

- **By design.** The service's queue on disk is bounded and what the bound drops is said as dropped, with a
  count (rule 4). Ingest is limited per endpoint and per tenant; a batch that is refused is told when to come
  back, and the service waits. Enrolment and sign-in are limited by source.
- **Left.** Many enrolled endpoints sending together, by fault or by intent, can slow their own tenant; callers
  with no certificate share one door, and a flood there slows every tenant's enrolment.
- **Measured.** Nothing: not built.
- **Not measured.** All of it; the roadmap's claim is ten minutes without the server with nothing lost and
  nothing judged late.

### T-14 What we are built from

A dependency, a build tool or the build's own machine is changed, and the change ships inside our package.

- **By design.** The engine is named by a commit, not a branch, a tag or a range (ADR-0001), and uses the
  standard library alone. The packer is one named version, the one the measurements used. The server's
  dependencies are few, each named exactly with its hash. The gate refuses a private key in the tree, and a real
  address, host or user's name as far as a program can tell - not one written in plain prose (ADR-0001).
  Packages are built by CI from a commit the release's record names; the holder of the package key signs them,
  away from CI (T-8).
- **Left.** The CI provider's machines, the engine's public repository and the packer are trusted for the build.
  The workflow's own actions are named by tag, not by commit (ADR-0001, "Not in this task"). Until O-2 the
  operating systems show our packages as unsigned, and an administrator has a published hash to compare.
- **Measured.** What pip records of an engine installed from a commit: on Linux, Python 3.13 (ADR-0001, not
  docs/measurements/).
- **Not measured.** The same record on Windows and macOS; a build repeated on a second machine giving the same
  bytes.

### T-15 Protected paths as a map, and the layer that writes

The list of what a person protects says where their valuables are; and the layer "asked" writes into files that
AI agents read, in the user's own space.

- **By design.** As docs/specs/PROTECTED-PATHS.md rules: names stay on the machine by default - the console sees
  that a protected path was reached, by which AI agent, when, and the path's label, and the path itself only
  where the tenant's policy says so. On the machine the list is kept in the service's folder and shown to its
  user only; the endpoint's record carries the label and not the name, so a collection of that record carries
  labels. Into an AI agent's settings we write the keep-out entries in the form measured for that agent and
  nothing else, and what we wrote is listed for the user. Those files are the user's, so the write is done with
  the user's rights, by the status app: the system's service never writes into a place a user can write. The
  product says each layer by its own name - asked, watched, blocked - and never the stronger for the weaker.
- **Left.** An AI agent that ignores what it was asked is held by the layer "watched" alone: told of, not kept
  out. An AI agent can lift a protection (T-10). A policy that lets names leave is an administrator's act,
  recorded, and one a taken server can make (T-8).
- **Measured.** Nothing: the specification's own measurements are still to do.
- **Not measured.** All of it.

### T-16 The product turned on the people it serves

An organisation uses a watcher of AI agents as a watcher of its employees.

- **By design.** It judges the trees of AI agents. To tell which trees those are it samples every process on the
  machine. What leaves the endpoint as events names those trees alone; what it sampled of everything else stays
  on the machine as one file, the latest inventory, holding for each process its program's name, its process id
  and when it started, and nothing more. The product says both in plain words to the user and to the
  administrator. A collection on request takes the lines of the engine's one events file over a bounded span,
  for one case, asked by an administrator's guarded act, recorded (T-7) and told to the person before a line
  leaves; it takes no inventory, no list of processes and no connection (ADR-0021). The strict mode of a
  protected path keeps a reach by any process, and is chosen per path. What a user is shown of the findings on
  their machine is the policy's choice (D-6); the default the Table builds is all of them, and a policy that
  shows none is recorded with who chose it. Retention is set, and said on every export.
- **Left.** An AI agent's tree shows what a person asked the agent to do. That is what the product is for, and
  it is also knowledge about that person; the roles and the administrators' record are what stands between the
  two. Whether a person may be watched without being told at all is the commander's (O-6).
- **Measured.** On Linux x64, Windows x64 and Windows ARM64, Raqib 0.17.0, three rounds with no AI agent run
  (the trees were the machine's own programs told as candidates): the events named 3 processes of 61 to 67
  records a round on Linux and 5 of 220 to 237 on Windows - the trees and nothing else, a process's only text in
  them its program's name; the latest inventory listed 41 and 147 to 148 processes, each by program's name,
  process id and start, 34 and 133 to 134 of them in no tree.
- **Not measured.** With an AI agent at work: what its tree's events and its own file name of its children and
  their commands. A machine with a person at it. macOS. Everything of the server's side.

### T-17 The first meeting, and a certificate's life

A service with no certificate yet must find the right server; later its certificate must be renewed, withdrawn,
or outlived. Somebody wants to be the server at the first meeting, or to keep a withdrawn endpoint speaking.

- **By design.** The package is given, with the server's address and the token, the fingerprint of the server's
  authority; the service refuses any answer that does not chain to it, at the first call as at every later one,
  so the token is never handed to whoever answers. The package key's public half is built into the package and
  is never taken from a property or a file beside it. A new authority reaches an endpoint only by installing
  again or by a package signed with the package key - never by a word of the server's. Renewal is asked with the
  certificate in hand, before its end, and is recorded. A withdrawn certificate is refused at its next call and
  the endpoint is shown as withdrawn, not as silent. An endpoint away for longer than its certificate's life has
  one way back - enrolling again with a new token; no token is kept on the machine for that. It is then a new
  endpoint unless an administrator joins it to the old one on the console; what it recorded while away is sent
  under the new certificate with its own runs' chains, and is filed as having arrived so. The certificate's life
  is judged by the server's clock.
- **Left.** The address and the fingerprint are believed as the installer is: whoever can change what an
  administrator installs with the system's rights already holds that machine, and can point it at another
  server. An installer file that carries a token is as secret as the token until it is used (T-19). A withdrawn
  certificate that was copied keeps nothing but its refusal.
- **Measured.** Nothing: not built.
- **Not measured.** All of it.

### T-18 The console as a web application, and API tokens

Text an AI agent chose - a command, a file's name, a host - is shown to an administrator in a browser, written
into an export another program opens, and passed to the system's notifier. And a token stands in for an
administrator.

- **By design.** Every text from an event is shown as text and never as markup: on every page, in the status
  app, in a notice, in the server's logs, and in the searches and dashboards we ship for a SIEM. In an export a
  field cannot begin something the opening program would run as a formula. The console's pages load code from
  the console alone. A browser's session is bounded, begins with the second factor, and asks it again before the
  acts of T-7's second list. A browser's request that changes anything is taken only when it comes from the
  console's own pages. The API is another door, opened with a token alone. A token belongs to one tenant,
  carries a role no higher than its maker's, has an end, is shown once, is kept so that a read of the database
  does not give it, and every use is recorded. Within its role a token reads findings and timelines, asks a
  collection and exports a case - what an XDR needs for a response - and it cannot do the acts of T-7's second
  list, which weaken the watch.
- **Left.** This is the shortest line from an endpoint into an administrator's hands, and through them to T-8; a
  fault of ours here is a fault at the product's centre. A stolen API token reads what its role reads, and asks
  what its role may ask, until it is withdrawn.
- **Measured.** Nothing: not built.
- **Not measured.** All of it.

### T-19 The installer, the uninstaller and the update

The moments when files are put down and services are made: somebody wants the token the installer carries, a
file slipped in before the folder is the system's alone, or the watch ended in a way that looks like
housekeeping.

- **By design.** The installer carries the token as a property or a small file beside it, and writes it to no
  log. The engine's install makes no folder: the service makes its own at its first start, as the system (Raqib
  0.16.0; the earlier note that our installer would make it is superseded). So our installer makes one small
  place of its own for the token, the address and the fingerprint, naming its owner in the call that makes it,
  readable by the system and the administrators only; the service reads it at its first start and destroys it
  when the certificate is in hand. The installer asks the engine's check before any service is made (T-2). It
  then waits for the service's state and for the first enrolment's answer, and ends as failed - where the
  organisation's own distribution sees it - if either did not come; the console shows for each token how many
  enrolments it has bought. An update is a remove and an install: the engine's remove leaves the service's
  folder, with the record, the queue and the certificate, so an updated endpoint is the same endpoint. It leaves
  seconds without a watch. An administrator marks on the console the version being rolled out; a gap that ends
  with the endpoint speaking as that version is shown as that update's gap, and any other gap is an alert. A
  true removal is of an endpoint an administrator marked to retire: our uninstaller then destroys the
  certificate and tells the server; a removal of an endpoint not so marked is a finding, and where the
  uninstaller could not tell the server the silence alert remains.
- **Left.** Between the package arriving on a machine and its install, the token is wherever the organisation's
  own distribution put it. A machine where the install failed before enrolment is one the server never knew, and
  it cannot alert on it: the failed install and the token's count are the only signs. Whether a true removal
  takes the endpoint's record with it is to be ruled with the task; the engine's own remove leaves it.
- **Measured.** The engine's install and remove on Windows, x64 and ARM64, by an administrator and by a user
  outside the administrators' group (Raqib 0.16.0): every refusal with nothing made; the remove left nothing but
  the record where it was.
- **Not measured.** Our own installer and uninstaller (not built); that the certificate is where the remove
  leaves it; a start at boot; a machine joined to a domain; an endpoint protection product that watches the
  making of services.

### T-20 The starter's environment

Whoever starts a program chooses its environment, and an operating system's loader reads some of it before the
program's first line runs.

- **By design.** The service is started only by the system's service manager - a Windows service, a systemd
  unit, a launchd daemon - never from a user's shell, a login script or a scheduled entry a user can edit. The
  one program the watch starts with its own environment is given it without the packer's own names. The status
  app is another case: it is started in the user's session, by the user's environment, and has no such defence
  (T-10).
- **Left.** The loader's own variables are read by the system before the first line of the engine: the defence
  is who starts it, and nothing in the engine. An administrator who starts the engine by hand, from their own
  shell, has left this entry's ground.
- **Measured.** On the three systems, packed with PyInstaller 6.11.1 as one folder: a packed start read none of
  the ten interpreter's variables tried, and it adds the packer's own names to its environment. Landed in Raqib
  0.8.2 (the file does not say on which systems the change itself was read): the one program the watch starts
  with its own environment is given it without those names; on Windows the entry puts the library folder back,
  and says so where it cannot.
- **Not measured.** The environment a service receives from each system's manager, read on a real machine of
  each.

### T-21 Clocks, logs and backups

Three plain things that undo careful design when nobody wrote them down.

- **By design.** Clocks: every event carries the endpoint's time; the server keeps its own time of receipt
  beside the event, never in it. Inside a run the order is the chain's; across runs and endpoints a timeline
  orders by the server's receipt and shows both times; a jump in an endpoint's clock is said as one; silence and
  a certificate's life are judged by the server's clock. Logs: rule 11, and no secret in any (T-11). Backups: a
  backup holds the authority's key, the outputs' credentials and the administrators' record, and is as secret as
  the server; a restore is recorded; the list of what was withdrawn is kept apart from the database's backup,
  only ever added to, so what was withdrawn stays withdrawn; after a restore ingest meets chains ahead of what
  it holds, and files each as the break it is (T-4), under the restore's own record so that these are not read
  as tampering.
- **Left.** A machine's administrator can set its clock, and the chain gives order, not time. Who may reach the
  backups is the organisation's own matter, said in the installation guide.
- **Measured.** Nothing: not built.
- **Not measured.** All of it.

## What this adds to ARCHITECTURE

These statements came out of the entries above and are not in docs/ARCHITECTURE.md as it stands, or are there in
fewer words. The Table carries them into it with the task that builds each, measured first where it rests on
what a system gives. The list names the larger ones; the entries are the text.

- T-1: the fleet's page says which endpoints' users are administrators of them.
- T-3: a token's time, count and withdrawal; enrolment recorded with its source; a group may ask approval before
  a new endpoint receives its policy.
- T-4: a line that does not continue its chain is kept and filed as a break; none is refused into silence.
- T-5, T-17: certificates short-lived, renewed, withdrawn; one certificate in two places is a finding; a key
  store bound to the machine.
- T-6: the server's database role cannot pass the row rules; work outside a request is bound to a tenant the
  same way; names of evidence files and identifiers that give nothing away.
- T-7: three lists - what is recorded, what asks the second factor again, what a token may not do; a changed
  output told to the old destination first.
- T-8: a package key on no server, apart from O-2, and no update road before it exists; a signed way back; the
  unpacked tree checked; policies and rules never run; a task's list fixed in the service; a collection never
  takes a path the server names.
- T-9: installed shut; the first-run page asks a one-time code from the installer's terminal; the authority
  apart from the web process.
- T-10: a fixed list of bounded requests; answers per user; the one changing request taken from the status app
  alone and recorded; a protection lifted is always told to its person.
- T-11: outputs' credentials encrypted; a written list of addresses an output never reaches, and no redirection;
  no secret in a log.
- T-12: no model until a tenant chooses one; a model has no tool and no credential.
- T-13: limits per endpoint, per tenant and per source, and a told wait.
- T-15: the layer "asked" writes with the user's rights, from the status app; the record carries a path's label.
- T-16: the events name AI agents' trees alone; the inventory stays on the machine and enters a collection only
  as a collection of processes.
- T-17: the authority's fingerprint travels with the package and the package key's public half inside it; no
  token is kept for a way back.
- T-18: event text shown as text everywhere; bounded sessions; what an API token may and may not do.
- T-19: a place for the token before the first start; an install that waits for enrolment; an update's gap told
  by the version marked; an endpoint marked to retire.
- T-21: receipt time beside the event; a restore recorded; withdrawals outlive a restore.

## Asked of the commander

- **O-5 The package key.** The service will take code only when it is signed by a key of the product's own
  (T-8). Who holds that key, on what, and who may sign with it, is the commander's. Its costs: the public half
  is fixed inside each installed package, so a key that is lost ends the update road for every service installed
  with it, and a key that is taken means installing again everywhere; one key reaches every organisation that
  runs the product; and until it exists a fix reaches machines only as fast as each organisation installs again.
  The Table's recommendation: a key made and kept off every networked machine, used by hand for each release,
  with a second key's public half built in beside it from the first day so that losing one is not the end of the
  road.
- **O-6 May a person be watched without being told at all?** The founding order asks for "a status the end user
  can see"; ARCHITECTURE lets a policy show a user no notices, so that an investigation of a person can run. Not
  ruled: whether the status app still shows that the service runs; whether it shows that a policy changed;
  whether an administrator may hide it altogether; and whether, under such a policy, a reach of the person's own
  protected path is still told to them. The Table's recommendation: notices of findings may be silenced by a
  recorded policy; the status app always shows that the service runs and since when; under such a policy it
  shows nothing of findings or of the policy, and its list of protected paths says in plain words that reaches
  are not shown on this machine; a protection lifted is always told (T-10); there is no hidden mode. A product
  that can hide itself is a different product, and would change the founding order (T-16).
- **O-7 Secrets in command lines.** A command line sometimes holds a password, and events leave for a third
  party's SIEM. Masking on the endpoint has costs: a masked line no longer matches its run's chain; a hash of
  the whole line sent beside it would let a short secret be guessed and confirmed; it changes the event contract
  and the engine's chain, which is the engine's to change first (rule 9); named patterns miss what they do not
  name; and the whole line still leaves in a collection or an export unless those are masked too. The Table's
  recommendation: do not mask on the endpoint. The organisation's own server holds the line whole, as its
  endpoints do; a tenant's policy masks, by named patterns, what leaves that server for a third party - an
  output, a webhook, a model, an export - with every masking counted and said. Masking on the endpoint stays
  possible later, as an engine task of its own (T-11).

## The Table's to rule, with their tasks

Approval as the default for a group whose policy names protected paths, and how machines made new at every start
enrol (T-3); whether the heaviest acts need a second administrator (T-7); whether our uninstaller takes the
endpoint's record (T-19).

## Not covered

Physical access to a machine; the operating system's own faults; an attack on the SIEM or on a model's provider;
whom an organisation makes an administrator of its console. Blocking (D-7) has its own entry when its mechanism
is measured: a service that refuses opens is a new way to lock a person out of their own files, and
docs/specs/PROTECTED-PATHS.md already says what it must show first.
