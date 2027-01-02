# Decisions

What the commander decided, dated, in his order. A decision is changed only by a later entry here. Each names
what it is for and what it must not touch.

## 2026-11-26 - the founding order

The commander opened this repository and asked for a new Raqib at the level of an organisation: an agent on the
endpoint as an EDR has one, with a status the end user can see; the main console on a server of its own, where
an administrator signs in and configures; easy to use and to install; Linux, macOS and Windows; as a real
product of a large company; able to help with forensics and incident response; easy to connect to an XDR and
a SIEM. He approved the Table's four recommendations (D-1 to D-4) and added two features (D-5, D-6).

- **D-1 Observe first.** Raqib 2 watches, judges and tells. It does not stop, kill, isolate or block.
  FOR: an organisation can install it beside what it already runs without a new thing that can break work.
  MUST NOT TOUCH: any response action is a later decision, made for a named mechanism, after it is measured.
- **D-2 Many tenants from the first day.** Every record belongs to a tenant; one server can serve several
  organisations, each seeing only its own. FOR: a provider can run it for its customers. MUST NOT TOUCH: a
  single organisation installs it as one tenant and sees no tenancy at all.
- **D-3 Raqib stays public; Raqib 2 is private and uses its engine.** What the engine sees and judges is
  improved in the public repository and arrives here by a pinned version. FOR: one engine, measured once.
  MUST NOT TOUCH: nothing of this repository's server, policy or tenancy goes back into the public one unless
  the commander says so.
- **D-4 The order of building.** First a server, enrolment, an agent on Windows and on Linux, the fleet's
  state and findings, and an output to Splunk. Then macOS and investigation. Then single sign-on and the rest
  of an organisation's needs. docs/ROADMAP.md holds it.
- **D-5 Protected paths.** An end user can name a folder or a file that no AI agent may touch or look at. An
  administrator can switch the feature on or off for the users of a group. FOR: a person keeps what is theirs
  out of an agent's reach without asking anyone. docs/specs/PROTECTED-PATHS.md holds the design, and what each
  operating system lets it promise.
- **D-6 The user is told.** When something is detected on a machine, its user gets a notice. FOR: the person
  at the machine is the first who can say "that was not me". An administrator's policy says which findings
  are shown (see ARCHITECTURE, "What the user sees").

## 2026-11-26 - how far protected paths go (the commander: "I agree with your proposal")

- **D-7 Protected paths: asked and watched everywhere; blocked on Linux and macOS after it is measured;
  Windows apart.** The layers "asked" and "watched" (docs/specs/PROTECTED-PATHS.md) are built on the three
  systems. The layer "blocked" - the operating system refusing an AI agent's open of a protected path - is
  approved for Linux and for macOS, each after its mechanism is measured on a real machine and found to
  refuse the agent's process and nothing else. FOR: where a service can keep an agent out of a person's
  folder without a kernel driver, it does. MUST NOT TOUCH: D-1 for everything else - this is the one
  mechanism ruled, it refuses an open of a path a person or an administrator protected, and it stops, kills
  and isolates nothing; a path whose blocking could not be set is said as watched only, never as blocked.
  Blocking on Windows needs a signed driver in the kernel: a decision of its own, not made (O-1).

## 2026-11-28 - the console and its database (the commander's word)

- **D-8 The console is a web system, and its database is not one product's.** The control panel runs on a server
  and is used through a browser. The store behind it supports most database systems from the start, and an
  installation can replace the database it began with by another. He asked for the whole project, every part.
  FOR: an organisation runs the console on the database it already runs and is never held to one. MUST NOT
  TOUCH: D-2 - every tenant's data stays its own on every database, whether or not that database can itself
  refuse a row; and "supported" is said of a database only where the store was tested against a real server of
  it (rule 7).

## 2026-11-28 - the first Raqib is left as it is (the commander's word)

- **D-9 No more work on the first Raqib.** "Nobody wants you to fix the first version": the public Raqib stays
  at 0.19.0 and is not worked on. Raqib 2 is the product. What the engine still needs is done here: its code is
  brought into this repository, whole and as it stands at 0.19.0, when the first change to it is needed, and is
  developed here from then on; until that moment the pin gives the same code. This replaces D-3's "improved in
  the public repository and arrives here by a pinned version" and CLAUDE.md's rule 9. FOR: every hour goes to
  the product he asked for - the console, the agent and their installers. MUST NOT TOUCH: nothing of this
  repository goes into the public one; what was measured for the engine stays said as measured for 0.19.0, and a
  change made here is measured here before it is called working.

## 2026-11-28 - a provider and its customers, kept apart to the disk (the commander's word)

- **D-10 A provider serves its customers with each customer's data on storage of its own.** Not the first thing
  to build, and written here so that it is not forgotten; when it is built it is built tight, and measured
  against the published standards for shared services and for digital evidence, read at that task and named in
  its ADR. Two ways of placing a customer, both supported, and chosen customer by customer: (a) a server of the
  customer's own - the provider's console reaches a number of separate servers; (b) one shared server, where
  each customer has a database of its own on a disk partition (a volume) of its own. FOR: a backup, a restore, a
  deletion, and above all a request for a customer's data for a digital forensic investigation down to the bit -
  an image of the disk - takes that customer's data and no other customer's. MUST NOT TOUCH, from today: nothing
  built may assume that two tenants share a database - no query joins or counts across tenants, the list of
  tenants and where each one lives is a directory of its own apart from every tenant's data, and the store finds
  a tenant's database from the tenant (which the tenant-first rule of ADR-0002 already allows). A single
  organisation still installs one tenant and sees none of this (D-2). The provider's operator of
  docs/ARCHITECTURE.md enters a customer only as a named role, and each entry is in that customer's own record,
  on that customer's own storage.

## 2026-11-28 - the system he proposes, said before a pause (the commander's word)

- **D-11 Signing in: no choice of customer; a master page for the provider.** The main sign-in page holds no
  choice of customer: the user's name is known and the person is taken straight to the tenant that is theirs.
  Apart from it there is a master page for the provider's own user, who sees all the customers at once and can
  choose any. This replaces the organisation field of ADR-0003 A-3 and its Amendment C-2, and settles O-8: no
  list on a page anyone can open; the list is the provider's own, after signing in. TO RULE WHEN BUILT: the form
  of a name that is one in the whole installation; what one answer for every failure means when a name alone
  tells the tenant; how the provider's user enters a customer (a named role, each entry in that customer's
  record - ARCHITECTURE) and how the master page reads customers kept on storage of their own (D-10).
- **D-12 What is stored: alarms, not heartbeats.** A heartbeat need not be stored. What is stored is the events
  that are not right: nothing is stored but the alarms that come from the endpoint. TO RULE WHEN BUILT: the one
  time last heard stays (it is what says silence); what becomes of the chain when the server holds only some of
  an endpoint's lines - how a line dropped or changed on the way is still seen; and how the founding order's
  help for forensics is kept (the lines not stored stay on the endpoint, to be collected on request).
- **D-13 Installing from the console.** An automatic installer through the control panel: an administrator
  installs the agent on machines from the console. TO RULE WHEN BUILT: the means - a command the console makes
  for each machine with its token inside, or the console reaching machines itself, which needs their credentials
  kept on the server; the Table's word is the first.
- **D-14 Reports.** A system of general reports, with statistics.

- **The pause.** "When you finish the task you have, stop the development until I tell you the tokens have
  returned." Nothing is built after the task in hand until his word.

## 2026-11-30 - the pause ended; the engine's own files (the commander's word)

- **D-15 The engine's base is taken as it is, under an allowance fixed to it.** His choice of the two ways O-9
  set out. The engine's own files hold addresses of outside services it knows, network ranges it judges by, and
  placeholders; they are brought byte for byte (D-9, ADR-0006), and each line of them that the gate's check of
  names and addresses finds is recorded by its digest at the moment of bringing. FOR: the engine is not changed
  in the act of bringing, and what was measured on it stays measured. MUST NOT TOUCH: the allowance is those
  lines and no other - a new address, host or user's name fails the gate anywhere, in the engine's files too; no
  real name of a person or of a machine of ours is ever among them. O-9 is settled.

## 2026-11-30 - the commander's word after installing 0.6.0 on his machine

- **D-16 A machine is known on the console by its host name and its address.** "The identification of the
  machines is not clear: it should show the host name and the machine's IP, and possibly the MAC with it." FOR:
  an administrator finds a machine on the Fleet by what he knows it by. MUST NOT TOUCH: what a machine says of
  itself is shown as its own word, apart from the address the console heard it from.
- **D-13 comes first.** "It is not ready: there is no place from which I can install the agent on the rest of
  the machines of the network." Installing from the console is built now, before D-11 and D-12 (ADR-0007).

## 2026-11-30 - the whole project, and three words on its shape (the commander's word)

- **D-17 All the phases, by the whole cycle, without returning to him.** "Carry out all the phases by the full
  SDLC and do not come back to me until the project is complete." Each task goes its whole way - a design
  written, a builder, a fresh reviewer, fixes, the gate, a merge with a number - and no question is brought to
  him. Where a decision would be his, the Table takes the more careful way, writes it here as taken under this
  word and his to overrule, and goes on. MUST NOT TOUCH: what was not measured is still said as not measured; a
  decision that cannot be undone and could go either way is prepared and left for him.
- **D-18 macOS is set aside.** "As for the Mac, we can park it." No macOS agent, package or status app is built
  until he says; the roadmap's lines for it wait.
- **D-19 Certificates are each organisation's own.** "We do not need to install a certificate: each organisation
  buys its own; we give them the choice by the right settings." No certificate of ours is bought, installed or
  required. The product gives the settings: the console's own certificate (already `--cert`, `--self-signed`),
  and, where an organisation signs what it installs or updates, its own key and certificate, set by its
  administrator. This gives O-2 (for Windows) and O-5 their direction: nothing is signed by us; an organisation
  that wants signed packages or signed updates signs with its own.
- **D-20 Every setting from the administrator's console, the rules too.** "Remember: from the control panel the
  administrator can make all the settings, even controlling the rules and adding them." What an organisation can
  set, it sets on the console: no setting of the product needs a shell on the server once it is installed. The
  rules that judge are seen, switched and added there, and reach the endpoints from there. MUST NOT TOUCH: a
  rule set from the console judges and tells; it gives no power to act (D-1).

## 2026-12-08 - reports: the organisation's own time; the provider's report (the commander's word)

- **D-21 An organisation's days are in its own time.** "Add an option at the installation and in the settings to
  choose the time": the days of a report are the organisation's own days, not UTC's. The zone is chosen when the
  store is made and changed from the console's Settings (D-20). What is kept stays in the server's one time
  (T-21); the zone decides where a day, a week and a month begin, and is said on every report.
- **D-22 A provider's report across its customers, built now.** "Required: build it as is customary - statistics
  by day, by week, by month, or over a period of time." The provider's operators get statistics across the
  customers without waiting for each customer's storage of its own (D-10). The spans are the customary ones, for
  every report: daily, weekly, monthly, or a period chosen. MUST NOT TOUCH: D-2 and D-10 - a provider's report
  holds counts of each customer and nothing of a customer's content, and no read joins two customers.
- **Not now.** "Not important now": reports made on a schedule and sent to those who do not open a console.
  Nothing of it is built until his word.

## 2026-12-25 - the repository made public; the console's look and use (the commander's word)

- **D-23 The repository is public.** The commander made the repository public so that GitHub's machines run the
  gate again. CLAUDE.md's sentence that it is private is his to change. Nothing in the tree names a real
  address, host or user (the gate's check), and it stays so.
- **D-24 The console is to be designed anew, for the person who uses it.** After trying the console on his
  machine: "an important note: the control panel is very bad - a user's experience extremely poor. When
  designing the graphical interface, review the best designs of control panels and choose an excellent design
  that is easy for the user." And: continue the development.

## 2027-01-02 - a discovery mode: the console installs on the machines itself (the commander's word)

- **D-25 A discovery mode.** After trying 0.35.0's road of adding a machine: installing the agent is to be
  "extremely easy for the administrator". Raqib 2 is to have a discovery mode: it finds the range of live
  machines by itself, or is given a range and tests which of them are alive, or is given the addresses by hand;
  with the user and the password that enter those machines, it then installs the agent on them by itself. His
  own note: the discovery needs the permission to scan from the organisation's security control. This rules O-10
  (the console reaching machines itself): it is to be built. The design is an ADR of its own; what it takes the
  more careful way - among them that a credential of the machines is used and not kept - is taken under D-17 and
  is his to overrule.
- **D-26 The way Tenable Vulnerability Management installs and controls its agents.** The same morning, after
  the Table had said how it would build D-25: "Review how Tenable vulnerability management is used; I think it
  is the best way for us, in the way we adopt for installing and controlling the agents." The Table read that
  maker's documents and answered: there the console logs in to no machine; one key links many agents, each
  installed on its host by one command that an organisation's own tool can push; the agents are then managed
  from the console. Taken under D-17 and his to overrule: D-26 is built (ADR-0030); of D-25 the login to
  machines by a user and a password is not built, and the discovery stays as finding what is not covered, with
  no login.

## 2026-12-26 - the Table's own commits and the gate (the Table, under D-17)

- **T-1 A commit of the Table that changes HANDOFF.md and files under docs/ alone** is made on the gate green
  the SQLite way. A builder's commit, a merge into main, and any commit that changes a line outside docs/ and
  HANDOFF.md are made on the gate green both ways, as before. Why: the two ways differ in the database the tests
  are given, and no test reads a paper differently by its database; each such commit cost three quarters of an
  hour of the rig for nothing it could find. Taken under D-17, the commander's to overrule.

- **T-2 A gate green on a second run, where the first was red on one test already written down as open,** is
  accepted, and both runs are said in the commit. Open so on 2026-12-26: tests/test_stores.py, the bound of the
  connections open to a database server (four counted where the bound is three; 1 in 110 on main's own tree;
  cause not found - its own task), and the engine's test_e3 of test_event.py (ADR-0028 B-7).
  Open since 2026-12-28 (ADR-0029 Z-3): tests/test_accounts_full.py, the test of an account of the provider -
  once, on a Windows machine of GitHub's, the act that marks an account kept for an emergency answered without
  its words of success; cause not found. And the engine's test_e7 of test_protected_helper.py - a protected file
  renamed away and put back, read within a time: red once on the rig on 2026-12-28, in the first PostgreSQL part
  of the merge of 0.29.0, the engine's files being main's own byte for byte and the same test green in the
  SQLite way on the same tree; cause not found.
  A test not on this
  list that is red is red. Taken under D-17, the commander's to overrule.

- **T-3 The gate's way with PostgreSQL is run on the rig in three parts** (`tools/gate.sh --part 1/3`, `2/3`,
  `3/3`, one after another, each with every other check), and is green where all three are. Why: on 2026-12-27
  the whole run with PostgreSQL reached the gate's own bound of sixty minutes on the merge of 0.27.0 - 3691
  tests of 3691 had ended when the gate ended the run - and in two parts the first took thirty-seven minutes of
  a part's forty. The bound is not raised and the gate is not changed: a run told a part has the bound the gate
  already gives it. The SQLite way stays one run. GitHub's runs are as they were. Taken under D-17, the
  commander's to overrule.

## Open, for the commander

- **O-1 Blocking a protected path on Windows.** It needs a file-system filter driver in the kernel, signed
  through Microsoft: a product of another kind. Until ruled, a protected path on Windows is asked and
  watched, and says so.
- **O-2 Signing.** A Windows installer without a warning needs a code-signing certificate; a macOS package
  needs an Apple Developer account, notarisation, and for deep monitoring an entitlement Apple grants.
  These are the commander's to obtain. Until then the builds are unsigned and say so.
- **O-3 The licence** of this repository.
- **O-4 Splunk on the rig.** Running Splunk's trial container in CI means accepting its licence terms under
  the commander's account (asked 2026-11-20 for Raqib, still open). Until yes, Splunk content is written from
  documentation and said as not run.
- **O-5 The package key.** The service will take code only when it is signed by a key of the product's own
  (docs/THREAT_MODEL.md, T-8). Who holds that key, on what, and who may sign with it, is the commander's. Its
  costs: the public half is fixed inside each installed package, so a key that is lost ends the update road for
  every service installed with it, and a key that is taken means installing again everywhere; one key reaches
  every organisation that runs the product; and until it exists a fix reaches machines only as fast as each
  organisation installs again. The Table's recommendation: a key made and kept off every networked machine, used
  by hand for each release, with a second key's public half built in beside it from the first day so that losing
  one is not the end of the road.
- **O-6 May a person be watched without being told at all?** The founding order asks for "a status the end user
  can see"; ARCHITECTURE lets a policy show a user no notices, so that an investigation of a person can run. Not
  ruled: whether the status app still shows that the service runs; whether it shows that a policy changed;
  whether an administrator may hide it altogether; and whether, under such a policy, a reach of the person's own
  protected path is still told to them. The Table's recommendation: notices of findings may be silenced by a
  recorded policy; the status app always shows that the service runs and since when; under such a policy it
  shows nothing of findings or of the policy, and its list of protected paths says in plain words that reaches
  are not shown on this machine; a protection lifted is always told (docs/THREAT_MODEL.md, T-10); there is no
  hidden mode. A product that can hide itself is a different product, and would change the founding order
  (docs/THREAT_MODEL.md, T-16).
- **O-7 Secrets in command lines.** A command line sometimes holds a password, and events leave for a third
  party's SIEM. Masking on the endpoint has costs: a masked line no longer matches its run's chain; a hash of
  the whole line sent beside it would let a short secret be guessed and confirmed; it changes the event contract
  and the engine's chain, which is the engine's to change first (rule 9); named patterns miss what they do not
  name; and the whole line still leaves in a collection or an export unless those are masked too. The Table's
  recommendation: do not mask on the endpoint. The organisation's own server holds the line whole, as its
  endpoints do; a tenant's policy masks, by named patterns, what leaves that server for a third party - an
  output, a webhook, a model, an export - with every masking counted and said. Masking on the endpoint stays
  possible later, as an engine task of its own (docs/THREAT_MODEL.md, T-11).
- **O-8 A list of organisations on the sign-in page.** The commander asked (2026-11-28) that the organisation be
  chosen on the sign-in page, not typed. Built for one organisation: it is not asked at all (ADR-0003 C-1).
  Where one installation serves several (a provider, D-10), a list on a page anyone can open names every
  customer to every visitor. The Table's word: no list; an address of each organisation's own and the browser's
  memory instead (C-2). His to rule. SETTLED by D-11.
- **O-9 The engine's own files and the gate.** D-9 brings the engine's code in, whole, at its first change
  (ADR-0006: its record of rounds grows some 40 MB a day). The builder of P1.6 stopped rightly: the gate's check
  of names and addresses finds 126 lines in the engine's own files - the addresses of outside services the
  engine knows (eleven), private and link-local ranges it judges by, and placeholders the gate does not know as
  such (`field`, `me`, `x`, `host`); the Table read their kinds and found no person's name and no machine of
  ours. CLAUDE.md rule 10 says no real address is ever written into the tree. His to rule: (1) the engine's base
  is taken as it is, under an allowance fixed to the base's digests, and the gate still refuses every new such
  line anywhere - the Table's word; or (2) the engine's data is cleaned as it is brought, and what was measured
  on it is measured again.
- **O-10 The console reaching machines itself.** ADR-0007 builds D-13's first way: the console gives, for each
  machine, a command to run on it. The other way - the console logs in to machines of the network and installs
  by itself - needs an administrator's credentials of those machines kept on the server, which makes the console
  the key to every machine. Not built. His to rule, with which systems and by what login.
  D-25 (2027-01-02) asked for it; D-26, the same day, names a way that does not need it: not built
  (ADR-0030 decision 1).
- **O-11 Signing each request with the endpoint's credential.** The engine's chain has no key, and an endpoint's
  requests are bound by a credential sent with them: whatever ends TLS before the console (an organisation's own
  proxy) can read what passes and change it, and since ADR-0009 can pass a line as its digest alone, so that an
  alarm is counted and not kept, with no break. Said in the threat model (T-4). The more careful way, taken
  under D-17 and his to overrule: each request signed with the credential, which is then never sent; built with
  Phase 4's API work. It changes what an older agent must send, so it is his to stop.
- **O-12 A policy signed by a key the server does not hold.** ADR-0012 brings rules and settings from the
  console to every endpoint on the road the endpoints' lines go, unsigned (its decision 9): a server that is
  taken can turn rules off on every machine, and what tells of it is each endpoint's own record and the line
  that leaves for the organisation's watch. A key on the server would not change that. The way that would: a
  policy takes force only when signed by a key of the organisation's own, kept off the server (as D-19 gives for
  updates), which costs an administrator a signing step at every change of a rule, and an endpoint a way to
  check a signature. Not built. His to rule whether an organisation may ask it.
