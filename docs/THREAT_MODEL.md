# Threat model

Status: design, second writing (2026-11-27), after a fresh reviewer's reading of the first
(docs/review/2026-11-27-threat-model.md). It follows docs/ARCHITECTURE.md and docs/DECISIONS.md. Nothing of the
server or of this product's own endpoint code is built: "by design" below is what a task must build and show,
not what exists.

What is written as measured was read on real machines and is in docs/measurements/ at the strength written here
- the system, the processor and the engine's version are named where that file names them - or, where an entry
says so, in an ADR of this tree. What the engine's own tests or its rig hold is said as that, and is not called
measured here. The engine is pinned at Raqib 0.17.0 (ADR-0001); the readings below are of Raqib 0.8.2 to 0.17.0,
each named. An entry is rewritten by the Table when the code it speaks of lands, with what the rig then read.

This is a defender's document. It says who might want what from this product, what the design does about it, and
- with the same weight - what is left. It holds no way of doing any of it.

Three words are used in one sense each. "The service" is this product's own program on an endpoint; "an AI
agent" is what it watches. "The endpoint's record" is the events the service wrote; "the administrators' record"
is the list of what administrators did on the console. A folder "of the system's alone" is one only the system
and the machine's administrators can read or write.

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

- **By design.** The service is the system's; its folder (record, queue, certificate) is made of the system's
  alone in the call that makes it, and a folder not found so is refused, not repaired. A service ended from
  outside is started again by the system, and its next watch says the one before ended without its end and from
  when nothing was watched. Each run's events are chained by hash, so a cut or a changed line is seen by whoever
  checks it. The server judges an endpoint silent by its own clock after two of the endpoint's heartbeats (rule
  4). Judging happens on the machine, so cutting the network cuts nothing of what is judged. The fleet's page
  says, for each endpoint, whether the users signed in to it are administrators of it.
- **Left.** Where the user is an administrator of the machine - common where developers work - the line between
  the session and the service is only the operating system's own asking before a program takes those rights. A
  program that has them can stop the service, open its folder and write its record; on such a machine the watch
  is "what this endpoint told us" (T-5) and no more. A Stop and a kill are loud - the first is reported, the
  second leaves a gap that is said, and both end in the server's alert on silence - but a quiet change by a
  holder of the system's rights is not excluded. The host watch samples: what begins and ends between two
  rounds, where the system gives no process events, is not seen, and the engine says which source it had. A
  program that does not yet behave as an AI agent is not told as one.
- **Measured.** On Windows, x64 and ARM64, as a real service (Raqib 0.9.0): a user outside the administrators'
  group could not stop the service nor end its process, and was refused its folder once it was the system's
  alone; a folder such a user made first stayed that user's after it was closed, which is why the runner refuses
  a folder it did not find made so. Measured for Raqib 0.16.0: a start that failed was asked again by the system
  5 s, 30 s and then every 300 s later. Read on the engine's own rig at every run, on x64 (its claims X48 and
  X52 to X54, met at 0.17.0): a service ended from outside runs again and says the gap; a service made from a
  tree a user may write does not watch.
- **Not measured.** Which signed-in users are administrators, as the service can read it; a machine joined to a
  domain; a start at boot; a machine with an endpoint protection product; the Linux unit and the macOS daemon
  (not built); how often a real AI agent's act falls wholly between two samples.

### T-2 The service's own code is made somebody else's

A program in the user's session wants the system to run its code: by writing into the folders the service is
loaded from, or by the service being installed from a place a user can write.

- **By design.** The service ships packed, as one folder, built with one named packer on a Python older than
  3.14, and never runs on a Python found on the endpoint. It is installed under the system's programs folder, on
  a fixed disk by that disk's own letter. Before the service is made, and again at every start, the engine's
  check asks whose every folder and file on the code's road is; a tree that is not the system's alone is not
  installed, and a service made from one does not watch and says why in the system's log and in its own text.
  Our installer puts the files down and asks the engine's own install; it writes nothing to the service manager
  itself.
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
- **Left.** The provider's operator stands above tenants: they enter one only as a named role, and every entry
  is in that tenant's own administrators' record. Whoever holds the database's own password, or a backup, holds
  every tenant; that is outside the product and is said in the installation guide. The machine, the database and
  the door every unenrolled caller knocks on are shared: one tenant's flood can still slow another (T-13).
- **Measured.** Nothing: not built. The claim is on the roadmap's Phase 1: a second tenant sees nothing of the
  first.
- **Not measured.** All of it.

### T-7 An administrator misuses the console

A person with a real sign-in wants to watch a colleague, hide a finding about themselves, weaken the watch or
take data out without it being noticed. Or their sign-in was stolen.

- **By design.** Roles, with a second factor. Everything an administrator does is written to the administrators'
  record, which no administrator can edit: chained as events are, and sent to the tenant's SIEM as it is
  written. The acts that touch a person, weaken the watch or let data leave are named in it one by one: a policy
  that shows the user no notice; a rule switched off; a collection asked of a machine; a person's timeline
  opened; a protected path added or taken away for a group; an endpoint removed or approved; an output added or
  changed; a case exported; a model switched on; an API token or an enrolment token made; retention lowered; a
  role given. A change of an output is sent to the old destination before it takes effect.
- **Left.** A record tells afterwards; it does not prevent. The copy in the SIEM is outside the console but not
  outside the reach of the administrators who set where it goes; the last line above is what the design does
  about that, and an organisation that wants more gives its SIEM to other hands. Whether the heaviest acts need
  a second administrator is to be ruled with the task that builds them. An auditor reads everything, people's
  commands included (the second question to the commander, below).
- **Measured.** Nothing: not built.
- **Not measured.** All of it.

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
  is asked of the commander below. The policy key is on the server, so a server that is taken can send a policy
  that switches rules off. It also rules the outputs, so the change need not reach the SIEM; what it cannot
  reach is each endpoint's own record of the change, which is read only when somebody looks.
- **Measured.** Nothing: not built.
- **Not measured.** All of it.

### T-9 The server itself is taken

Somebody holds the server's machine or its database.

- **By design.** It installs shut: the database is reachable from the server alone, the console speaks HTTPS
  only, there is no default password. The first-run page makes the first administrator, works once, and asks for
  a word the installing command printed on the installer's own terminal, so that the first person to find the
  page is not the first administrator. The authority that signs services' certificates is kept apart from the
  process that serves the web pages. Findings and the administrators' record leave for the SIEM as they are
  written, and each endpoint keeps its own record on its own disk for a time, so what a taken server later says
  can be compared with what had already left it and with what the machines hold.
- **Left.** Everything the server holds, of every tenant, at that moment; the outputs from then on; and the road
  of T-8 as far as policies and tasks go.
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
  takes it only from a caller it can tell is the status app, records which process asked, and - as the
  specification says - a protection taken away is as visible as one added and is an event the console sees. A
  request from a process in an AI agent's tree is a finding. It is not refused for being an agent's: a refusal
  decided by the judgement of what is an AI agent would be an act against an agent, and D-1 and rule 6 allow one
  such act only (D-7).
- **Left.** The status app and an AI agent run as the same user, and what the system lets one program of a user
  do to another, an AI agent may do to the status app; telling "the status app" from "a program of the same user
  that drives it" is not something the system gives. So a protection can be taken away by an AI agent through
  the person's own app, or through the screen, and what the design holds is that it is seen: by the person, in
  the list, and by the console. Any program in a session can show a notice or a window that looks like ours.
- **Measured.** On Windows, with the watch run as the system through a scheduled task (not a real service), its
  notice reached nobody; a real service runs in session 0 with no standard streams at all (x64 and ARM64). That
  is why the app exists.
- **Not measured.** The pipe on each system, and what each lets one end know of the other.

### T-11 What the events hold, and where they go

Events carry what was done on a machine - and a command line sometimes carries a password. They leave for a
SIEM, a webhook, a case's export.

- **By design.** Outputs are per tenant, each with its own credentials, kept encrypted. An output's destination
  is set by an administrator and recorded (T-7). The server sends to it and follows no redirection, and does not
  connect to addresses of its own machine or of its database's network - checked for the address it actually
  connects to, each time, for an output, a webhook and a model alike. A case's export carries a manifest of
  hashes and says what had already aged out. Retention is per tenant. No token, key or credential is written to
  any log of the server, the service or the installer.
- **Left.** The engine records what happened, whole; masking is asked of the commander below. A manifest of
  hashes shows a change only to somebody who received the manifest, or its hash, by another road; the export
  says so.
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
  Packages are built by CI from a commit the release's record names, and signed with the package key (T-8).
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
  user only. Into an AI agent's settings we write the keep-out entries in the form measured for that agent and
  nothing else, and what we wrote is listed for the user. Those files are the user's, so the write is done with
  the user's rights, by the status app: the system's service never writes into a place a user can write. The
  product says each layer by its own name - asked, watched, blocked - and never the stronger for the weaker.
- **Left.** An AI agent that ignores what it was asked is held by the layer "watched" alone: told of, not kept
  out.
- **Measured.** Nothing: the specification's own measurements are still to do.
- **Not measured.** All of it.

### T-16 The product turned on the people it serves

An organisation uses a watcher of AI agents as a watcher of its employees.

- **By design.** It keeps events of AI agents' trees. To tell which trees those are it samples every process on
  the machine, and what it sampled of a tree that was no AI agent's is not kept as events; a collection on
  request does take every process and its connections, and is an act named in the administrators' record (T-7);
  the strict mode of a protected path tells of any process, and is chosen per path. What a user is shown of the
  findings on their machine is the policy's choice (D-6); the default the Table builds is all of them, and a
  policy that shows none is recorded with who chose it. Retention is set, and said on every export.
- **Left.** An AI agent's tree shows what a person asked the agent to do. That is what the product is for, and
  it is also knowledge about that person; the roles and the administrators' record are what stands between the
  two. Whether a person may be watched without being told at all is the commander's (first question below).
- **Measured.** Nothing: not built.
- **Not measured.** All of it.

### T-17 The first meeting, and a certificate's life

A service with no certificate yet must find the right server; later its certificate must be renewed, withdrawn,
or outlived. Somebody wants to be the server at the first meeting, or to keep a withdrawn endpoint speaking.

- **By design.** The package is given, with the server's address and the token, the fingerprint of the server's
  authority; the service refuses any answer that does not chain to it, at the first call as at every later one,
  so the token is never handed to whoever answers. Renewal is asked with the certificate in hand, before its
  end, and is in the administrators' record. A withdrawn certificate is refused at its next call and the
  endpoint is shown as withdrawn, not as silent. An endpoint away for longer than its certificate's life has one
  way back - enrolling again with a new token - and no token is kept on the machine for that. The certificate's
  life is judged by the server's clock.
- **Left.** An installer file that carries a token and the authority's fingerprint is as secret as the token
  until it is used (T-19). A withdrawn certificate that was copied keeps nothing but its refusal.
- **Measured.** Nothing: not built.
- **Not measured.** All of it.

### T-18 The console as a web application, and API tokens

Text an AI agent chose - a command, a file's name, a host - is shown to an administrator in a browser, written
into an export another program opens, and passed to the system's notifier. And a token stands in for an
administrator.

- **By design.** Every text from an event is shown as text and never as markup, on every page, in the status app
  and in a notice; in an export a field cannot begin something the opening program would run as a formula. The
  console's pages load code from the console alone. A session is bounded, begins with the second factor, and
  asks it again before the acts T-7 names. A request that changes anything is taken only from the console's own
  pages. An API token belongs to one tenant, carries a role no higher than its maker's, has an end, is shown
  once, is kept so that a read of the database does not give it, and every use is recorded; a token cannot do
  the acts that ask the second factor.
- **Left.** This is the shortest line from an endpoint into an administrator's hands, and through them to T-8; a
  fault of ours here is a fault at the product's centre. A stolen API token reads what its role reads until it
  is withdrawn.
- **Measured.** Nothing: not built.
- **Not measured.** All of it.

### T-19 The installer, the uninstaller and the update

The moments when files are put down and services are made: somebody wants the token the installer carries, a
file slipped in before the folder is the system's alone, or the watch ended in a way that looks like
housekeeping.

- **By design.** The installer carries the token as a property or a small file beside it; the token is written
  to no log, rests only in the service's own folder once that exists, and is destroyed when it has been used.
  The installer asks the engine's check before any service is made (T-2) and names the owner of everything it
  makes. A removal the console did not order is a finding with its endpoint shown as removed, not as retired;
  the uninstaller tells the server before it removes, and where it could not, the silence alert remains. An
  update is a remove and an install, so it leaves seconds without a watch: the console shows them as a gap with
  the update's name, and a gap with no update ordered is an alert like any other.
- **Left.** Between the package arriving on a machine and its install, the token is wherever the organisation's
  own distribution put it. Whether the uninstaller takes the endpoint's record with it is to be ruled with the
  task; the engine's own remove leaves it.
- **Measured.** The engine's install and remove on Windows, x64 and ARM64, by an administrator and by a user
  outside the administrators' group (Raqib 0.16.0): every refusal with nothing made; the remove left nothing but
  the record. The engine's install makes no folder: the service makes its own at its first start, as the system.
- **Not measured.** Our own installer and uninstaller (not built); a start at boot; a machine joined to a
  domain; an endpoint protection product that watches the making of services.

### T-20 The starter's environment

Whoever starts a program chooses its environment, and an operating system's loader reads some of it before the
program's first line runs.

- **By design.** The service is started only by the system's service manager - a Windows service, a systemd
  unit, a launchd daemon - never from a user's shell, a login script or a scheduled entry a user can edit. What
  the packed engine hands on to a program it starts is given without the packer's own names.
- **Left.** The loader's own variables are read by the system before the first line of the engine: the defence
  is who starts it, and nothing in the engine. An administrator who starts the engine by hand, from their own
  shell, has left this entry's ground.
- **Measured.** On the three systems, packed with PyInstaller 6.11.1 as one folder (Raqib 0.8.2): a packed start
  read none of the ten interpreter's variables tried; it adds the packer's own names to its environment, and the
  one program the watch starts is given its environment without them.
- **Not measured.** The environment a service receives from each system's manager, read on a real machine of
  each.

### T-21 Clocks, logs and backups

Three plain things that undo careful design when nobody wrote them down.

- **By design.** Clocks: every event carries the endpoint's time and the server's time of receipt; a timeline
  orders by the endpoint's chain and shows both times; a jump in an endpoint's clock is said as one; silence and
  a certificate's life are judged by the server's clock. Logs: rule 11, and no secret in any (T-11). Backups: a
  backup holds the authority's key, the outputs' credentials and the administrators' record, and is as secret as
  the server; a restore is an event in the administrators' record; what was withdrawn before the backup's time
  and after it stays withdrawn - the list of withdrawals is kept outside the thing restored; after a restore
  ingest meets chains ahead of what it holds, and files that as the break it is (T-4).
- **Left.** A machine's administrator can set its clock, and the chain gives order, not time. Who may reach the
  backups is the organisation's own matter, said in the installation guide.
- **Measured.** Nothing: not built.
- **Not measured.** All of it.

## What this adds to ARCHITECTURE

These statements came out of the entries above and are not in docs/ARCHITECTURE.md as it stands, or are there in
fewer words. The Table carries them into it with the task that builds each, measured first where it rests on
what a system gives. The list is by entry and is meant to be whole; where an entry is not named it added nothing
new.

- T-1: the fleet's page says which endpoints' users are administrators of them.
- T-3: a token's time, count and withdrawal; enrolment recorded with its source; a group may ask approval before
  a new endpoint receives its policy.
- T-4: a line that does not continue its chain is kept and filed as a break; none is refused into silence.
- T-5, T-17: certificates short-lived, renewed, withdrawn; one certificate in two places is a finding; a key
  store bound to the machine.
- T-6: the server's database role cannot pass the row rules; work outside a request is bound to a tenant the
  same way.
- T-7: the named acts, the second factor before them, and a changed output told to the old destination first.
- T-8: a package key on no server, apart from O-2, and no update road before it exists; a signed way back;
  policies and rules never run; a task's list fixed in the service; a collection never takes a path the server
  names.
- T-9: the first-run page asks a word from the installer's terminal; the authority apart from the web process.
- T-10: a fixed list of bounded requests; answers per user; the one changing request taken from the status app
  alone and recorded.
- T-11: an output never reaches the server's own addresses and follows no redirection; no secret in a log.
- T-12: no model until a tenant chooses one; a model has no tool and no credential.
- T-13: limits per endpoint, per tenant and per source, and a told wait.
- T-15: the layer "asked" writes with the user's rights, from the status app.
- T-17: the authority's fingerprint travels with the package; no token is kept for a way back.
- T-18: event text shown as text everywhere; bounded sessions; API tokens as described.
- T-19: a removal not ordered is a finding; an update's gap is shown with the update's name.
- T-21: two times on every event; a restore is an event; withdrawals outlive a restore.

## Asked of the commander

- **May a person be watched without being told at all?** ARCHITECTURE lets a policy show a user no notices, so
  that an investigation of a person can run. Three things are not ruled: whether the status app still shows that
  the service runs; whether it shows that a policy changed; and whether an administrator may hide the icon
  altogether. The Table's recommendation: notices may be silenced by a recorded policy; the status app always
  shows that the service runs and since when, and under such a policy shows nothing of findings or of the
  policy; there is no hidden mode. A product that can hide itself is a different product (T-16).
- **Secrets in command lines.** May a policy mask part of a command before it leaves the endpoint? It keeps
  passwords out of the server and of a third party's SIEM, and it keeps evidence from an investigator. Its
  costs: a masked line no longer matches its run's chain, so the endpoint must send the whole line's hash beside
  the masked text and the server check the chain over hashes; the whole line still reaches the server when a
  collection takes the endpoint's own record, or leaves in a case's export, unless those are masked too; and the
  user's notice is a separate setting. The Table's recommendation: record whole on the endpoint always; let a
  tenant's policy mask what is sent, by named patterns, in events, collections and exports alike, with every
  masking counted and said (T-11).
- **The package key (a new open item, O-5).** The service will take code only when it is signed by a key of the
  product's own (T-8). Who holds that key, on what, and who may sign with it, is the commander's. Until it
  exists no update travels from a server, and organisations update as they installed. The Table's
  recommendation: a key made and kept off every networked machine, used by hand for each release.

## The Table's to rule, with their tasks

Approval as the default for a group whose policy names protected paths, and how machines made new at every start
enrol (T-3); whether the heaviest acts need a second administrator (T-7); whether our uninstaller takes the
endpoint's record (T-19).

## Not covered

Physical access to a machine; the operating system's own faults; an attack on the SIEM or on a model's provider;
whom an organisation makes an administrator of its console. Blocking (D-7) has its own entry when its mechanism
is measured: a service that refuses opens is a new way to lock a person out of their own files, and
docs/specs/PROTECTED-PATHS.md already says what it must show first.
