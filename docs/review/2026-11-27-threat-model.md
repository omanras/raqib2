# Review packet - docs/THREAT_MODEL.md, first writing (commit 7c1456f)

Filed by the Table, 2026-11-27, as the fresh read-only reviewer returned it (the reviewer writes no file). The
reviewer read the document before it was committed; the text it read is commit 7c1456f. Verdict: REDO. The
Table's answer is the second writing of docs/THREAT_MODEL.md and its note at the end of this file.

Review of docs/THREAT_MODEL.md (not yet committed). I read it against CLAUDE.md, DECISIONS,
  ARCHITECTURE, ROADMAP, PROTECTED-PATHS, ADR-0001 and the two measurement files. Line numbers refer to
  THREAT_MODEL.md unless another file is named. I wrote no file: this session has no write tool and the task was
  read-only. If you want a packet on disk, this text can go to
  docs/review/2026-11-27-threat-model.md.

## 1. The "Measured" sentences

Supported as stated:
- T-1 76-78: a plain user could not stop the service, could not end its process and could not read or write the closed
  folder. Source: engine.md 34 and 42-45 (x64 and ARM64).
- T-2 100-101: the install makes nothing from a tree the check refuses. Source: engine.md 224-225. The check takes
  hundredths of a second: engine.md 167.

Not in the files, or stated more strongly than the files state it:
- a. T-1 78-79, "A killed service was started again ... the gap - about half a minute - was in the record and in the
  events". engine.md 64-66 gives this only as "Landed since (Raqib 0.10.0)". It does not say it was measured and names
  no architecture. The 30 s that was measured (engine.md 39-41) is the old refusal to start, not the gap. Line 76
  still files it under "Windows x64 and ARM64".
- b. T-1 77-78, "a folder such a user made first was refused". engine.md 58-60 lists this as what the runner landed
  with. What was measured (46-47) is that such a folder stayed the user's.
- c. T-1 79-80, the restarts at 5 s / 30 s / 300 s. This is X54, "met on x64" (engine.md 215). The x64-and-ARM64 line
  (224) covers other items, so ARM64 is not in the file for this.
- d. T-2 99-100, "asked by a user and by the system (the same words)" on x64 and ARM64. engine.md 168-169 is in a
  section met on x64 (160) and names no architecture for this reading.
- e. T-4 135-136, "chain and its check ... tested in the engine". This is in neither file. Tests in another repository
  are not "measured, on real machines" in the sense line 5-6 promises.
- f. T-10 241-242, "a notice from the service itself reached nobody". phase0 30-37 ran the watch as SYSTEM through a
  scheduled task, and phase0 41 says a scheduled task is not a real service. The line does not name Windows. What was
  measured of a real service is engine.md 38 (session 0, no standard streams).
- g. T-12 271, "suspect layer is schema-constrained and tested in the engine". In neither file.
- h. T-14 297. The source is ADR-0001 13-19, not docs/measurements/ as line 6 says. ADR-0001 measured it on Linux with
  Python 3.13 only (15, 22-25), and line 297 names no system.
- i. Every measured claim is about Raqib 0.9.0 to 0.16.0, but the pin is 0.17.0 (ADR-0001 33-34). Nothing says 0.17.0
  was read.

## 2. "By design" against the decisions and rules

**T-10 235-237.** The argument is right about the effect: refusing a request to our own service stops no process,
  file, connection or session on the machine. It is wrong as a reading of D-1, rule 6 and D-7, because the entry mixes
  two refusals:
- (i) Refusing a caller that is not the verified status app. This is authorisation of our own interface, the same kind
  of thing as ingest refusing a line or the agent refusing an old package (196-197). It is the Table's to design.
- (ii) Refusing because the engine judged the caller to be in an AI agent's tree. That is what line 236 says. It is an
  action against an AI agent, triggered by a detection.

D-7 (DECISIONS 41-44) calls the protected-path open "the one mechanism ruled" and keeps "D-1 for everything else".
  Rule 6 ends "Nothing else." When the judgement is wrong, the cost falls on the person: their own request is refused,
  for example one made from a terminal that sits inside an agent's tree. So (ii) is a response action. It needs the
  commander's ruling in writing, or it comes out and the request stays a finding and a notice. Where D-1 stops is not
  the Table's to settle locally (rule 8). Item 6 of the gathered list (339-340), together with "each is ruled by the
  Table" (330-331), repeats the error.

Other conflicts:
- 235: a user's removal of a protected path "is a finding", but PROTECTED-PATHS 73 calls it an event. 340 says "always
  a notice", which goes past the policy's levels (ARCHITECTURE 91-93).
- 201-202: a policy change appears "on the status app". ARCHITECTURE 92-93 keeps "none" so an investigation can run
  without telling the person, and the status app would tell them.
- 322: "always shows that the agent runs" is written as design while 345-347 is still asking the commander.
- 321: "By default a user sees every finding (D-6)". D-6 sets no default and ARCHITECTURE names none. This default is
  new and the Table's own.
- 305 ("shown to that user only") and 306 ("a finding names the path reached") conflict with PROTECTED-PATHS 79-81 (a
  label by default, the path only where the policy allows). 310-311 reopens what PROTECTED-PATHS 78 already puts in
  the group policy.
- 152: "ARCHITECTURE says it is not" is not true. ARCHITECTURE 155-160 is about depth, and ARCHITECTURE 35-36 says the
  opposite.
- 179-180: the SIEM copy is said to live "where the console's administrators do not rule", but 250-251 has an
  administrator setting the outputs.
- 294 "from the tagged tree" conflicts with ADR-0001 35-36: tags can be moved.
- 293-294 "a real name of anything" conflicts with ADR-0001 79-81: names in prose are not seen.

No conflict found with D-2 or rule 11 (T-6), D-7 (307-309), rule 3 (T-12) or rule 5 (69-70).

## 3. Promises stronger than the design can keep

- 23-24, "It must never be the easiest way to those rights ... from the server": does not hold while 204 lets packages
  be unsigned. The asked-layer writes (306-307) are not examined against it either.
- 16-17, "nothing the watched program says or does can lower a finding": false on a machine whose user is an
  administrator (149-150).
- 72, "it cannot be quiet": contradicted by 149-150.
- 161-162, "a filter we forgot is an error and not a leak": covers database rows only, and only if the server's
  database role cannot bypass the row rules. Files, logs, outputs and background work are outside it.
- 165, "one tenant's flood is its own": the machine, the database and unauthenticated enrolment are shared.
- 179-180, the copy "where the console's administrators do not rule": contradicted by 250-251.
- 200-201, "cannot be turned into a way to fetch any file from any machine": holds only if the server cannot ship code
  (see 204).
- 205-206, "it cannot do so quietly": a server that has been taken also controls the outputs (220). The endpoint's
  record is read only when someone looks, and the status app is silenced under "none".
- 293-294, "a real name of anything".
- 320, "It follows the trees of AI agents, not a person's own programs": the watch samples every process to tell which
  trees are agents (ARCHITECTURE 26-27), a collection takes all processes and connections (ARCHITECTURE 102-103), and
  the strict mode raises a notice on any process (PROTECTED-PATHS 54-56).
- 322, "always".
- 111, "It reads nothing": the certificate the token buys reads the group's policy (116-117).
- 239-240, "the status app's own window is where a person checks": any program in the session can draw that window
  too.

## 4. What is missing or too thin

All seven threats listed in ARCHITECTURE 164-166 have entries (T-1, T-3 to T-8). Missing or too thin to guide a task:
- **Installer and uninstaller.**
    - The token travels as installer properties or a file beside the package (ARCHITECTURE 140), and it sits on disk
    until the service first starts (the service makes its folder then: engine.md 218-219). The design must hold that
    the token is never in a log, rests only where the closed-folder rule holds, and is gone after use.
    - Uninstall: the design must hold that a removal the console did not order is a finding, not a retirement. Whether
    the record stays is still to be ruled (engine.md 234-235).
    - An update is remove-then-install, so it leaves a gap (engine.md 236-237). That gap must be shown as a gap, and
    an unplanned gap of the same shape must not be taken for an update.
    - Server install: the first-run page (214-215) "can be used once" but says nothing of who uses it first. It must
    be usable only by whoever installed the server.
- **Enrolment's first contact.** Line 128 starts "After enrolment". Nothing says how an agent with no certificate yet
  knows the server is the right one. The design must hold that the package carries what identifies the server's
  authority, and that the agent refuses an answer that does not chain to it. Otherwise the token goes to whoever
  answers, and so do the policy and tasks of T-8.
- **Renewing and withdrawing certificates.** T-5 gives this one sentence (145-146). It must say:
  - renewal is bound to the current certificate and recorded;
  - a withdrawn certificate is refused at its next call and the endpoint is shown as withdrawn, not silent;
    - an endpoint that was away past its certificate's life has a way back that is not a reusable token left on the
    machine.
- **Cloned or reverted machine.** Each clone starts its own run, so "two heads on one run's chain" (147) may never
  fire. The entry should say that one certificate with two concurrent runs is a finding, and whether a snapshot revert
  (an old chain head) can be told apart from a forgery or is said as not told apart. Virtual desktops that re-enrol at
  every boot collide with T-3's approval.
- **The agent's other local files.**
    - The starter's environment: engine.md 29-30 says this threat model "takes 'the starter's environment' as an
    entry", and no entry exists.
  - The status app's own files and settings in the user's profile.
    - The asked layer writing into agents' settings files in the user's space. It must never write with the system's
    rights into a place the user can write.
  - Crash dumps and the engine's text file.
    - Build rules from the measurements that were not carried over: one folder, a Python older than 3.14 (engine.md
    119-126), a fixed disk by its own letter (150-151).
- **Time and clocks.** Only 144-145 touches this. The design must say which clock a timeline orders by, that a jump in
  an endpoint's clock is said as one, and whose clock checks a certificate's life. Left: a machine's administrator can
  set its clock, and the chain gives order, not time.
- **The console as a web application.** Lines 38-39 state the principle, but no entry carries it. The design must
  hold:
    - text from events is shown as text everywhere: pages, exports opened by other programs, the OS notifier, the
    status app, logs;
  - sessions are bounded, with a second factor at sign-in and again for the acts listed in T-7;
  - requests that change state are taken only from the console's own pages.

  This is the shortest line from an endpoint into an administrator's hands, and through them to T-8.
- **API tokens.** Listed among the keys (21) with no entry. The design must hold: one tenant per token, a role no
  higher than its maker's, an end date, shown once, stored so that a database read does not yield it, and every use
  recorded. It must also say whether a token can perform T-7's heavy acts without the second factor.
- **Backups.** 167-168 is too thin. Say what a backup holds (the authority's key, the outputs' credentials and their
  key, the administrators' record). A restore is an event. Withdrawn certificates and tokens stay withdrawn after a
  restore. Say what ingest does with chain positions that a restore rewound.
- **Logs.** Rule 11 covers mixing tenants, not secrets. The design must hold that no token, key or credential appears
  in any log of the server, the agent or the installer.
- **Export integrity** (252-253). A manifest of hashes shows a change only to someone who got the manifest, or its
  hash, by another road. The "Left" should say so.
- **The policy-signing key** (21). Where it lives decides what its signature protects against.

## 5. The gathered list (328-341)

It is incomplete. These new design statements from the entries are missing:
- T-3: the token's life, number of uses, shown once, withdrawal, enrolment recorded with its source, approval as the
  default.
- T-5: short-lived certificates, renewal, withdrawal, two clocks, a key store.
- T-6: evidence file names, opaque identifiers, per-tenant output credentials and ingest limits.
- T-7: the second factor and the named acts.
- T-8: refusing an older version, checking the unpacked tree, a policy change shown on the endpoint.
- T-9: the closed install, one-time first run, the authority kept apart from the web process.
- T-10: a closed list of requests with bounded length, answers per user, the caller recorded.
- T-11: credentials encrypted.
- T-12: the model off until chosen, with no tool and no credential.
- T-13: limits per endpoint and per tenant, the wait-and-retry, limits on enrolment and sign-in.
- T-14: server dependencies pinned by hash, packages built by CI.
- T-15: storage of the paths, the measured form of the asked-layer writes.
- T-16: the default that the user sees every finding.

Two items are partly in ARCHITECTURE already. Item 4's "fixed set" is in ARCHITECTURE 80-81 and 102-103; only "never a
  path the server names" and "nothing is run" are new. Item 5's signed packages and way back are in ARCHITECTURE 66;
  only "a key on no server" and "a signed way back" are new. Item 6 is not the Table's to rule (see 2).

## 6. The questions for the commander

- **The icon.** It is the right question and it is his (D-6 and the character of the product). The recommendation is
  sound. Two problems:
  - Line 322 already writes the answer as design.
    - The question is too narrow. He should also rule whether a person may be investigated without being told at all
    (ARCHITECTURE 92-93), and what the status app then shows of a policy change (201-202).
- **Masking.** It is the right question and it is his: forensics against secrets in a third party's SIEM. The
  direction of the recommendation is sound, but it hides three costs he should see:
    - A masked line no longer matches its run's chain (130-131, ARCHITECTURE 57), and nothing says how the server
    checks it.
    - The whole record still reaches the server through a collection of "the agent's own record" (ARCHITECTURE
    102-104), and through a case's export.
  - The user's notice (ARCHITECTURE 89) is a separate control.
- **Also his:**
  - T-10's refusal based on the agent judgement.
    - Whether the update road may carry code to every machine with the system's rights before any signing key exists
    (204, 295). That is accepting a risk, not a design detail.
  - The covert-investigation point above.
- **The Table's:** the approval default (118-119), a second administrator (183-184), the server holding paths
  (310-311), and whether uninstall keeps the record.

## 7. Rules 10 and 12, and how-to

There is no real IP address, host name or user name. Nothing teaches an attack: 88-89, 107, 115-117, 238 and 262-263
  name what an attacker could do, not how to do it. This point is fine.

## 8. Plain language

- 64-65, "closed to the system and the administrators", reads in English as "keeps them out". It means open only to
  them.
- "Closed" is used in three senses: access (64), hardened install (214), fixed enumeration (199, 233).
- "The agent" means both our service and an AI agent; 305-306 has both in one sentence.
- "Record" means three things: the events (14), the administrators' record (179), "a record tells" (183).
- 53-55, "each threat below sits on one of them", is false for T-12, T-14, T-15 and T-16. The line from the server out
  to the SIEM, webhooks and the model is not named.
- 30-33 says the product "does not defend against" a holder of the system's rights, while T-5 lists defences. Say
  those defences are against a copied key, not against the machine.
- 32-33 cites T-8 for the vendor's build. The build is T-14.
- 356, "who is an administrator": of the console or of a machine? If a machine, it puts out of scope the case T-1 Left
  calls common.
- 130-131, "takes only the line that continues it": a reader cannot tell what happens to the line after a hole left by
  the queue's limit (279-280) or after a revert. As written, ingest could create the very silence rule 4 forbids.

VERDICT: REDO

Rewrite: T-1 Left and T-5 Left (the administrator case), T-8 and T-14 on signing, T-10's refusal, T-16 By design, the
  Measured lines named in 1, and the gathered list. Add entries for: enrolment's first contact and certificate life
  (renewal, withdrawal, clones), the console as a web application with API tokens, the installer and uninstaller
  (including the server's first run and the update gap), and the starter's environment that engine.md promises.

## Findings

1. **high.** Lines 194-196, 203-204, 31-32, 295-296, 23-24, 200-201.
      - Wrong: the product's own update-signing key ("a key it was installed with", 196) is tied to O-2, which is the
     operating systems' signing (DECISIONS 52-54). As written, until O-2 the road the document calls the most valuable
     (191-192) carries unsigned code to a service with system rights, so 23-24 and 200-201 do not hold.
      - Right: say whether the agent takes any package not signed by the product's key. If the two keys are one, say
     the update road stays closed until that key exists. If unsigned updates are to flow, put that to the commander as
     a risk to accept.
2. **high.** Lines 71-75 (72), 16-17, 30-33, 64-65, 149-152, 356.
      - Wrong: where the user is a machine administrator, the watched agent can reach the trusted side (the folder is
     open to the administrators). T-1 says only "can stop" and "cannot be quiet", and 152 cites ARCHITECTURE wrongly.
      - Right: T-1 Left says that on such a machine the watch is T-5's "what this endpoint told us". Remove "cannot be
     quiet", or bound it to users outside the administrators. Correct 152. Say whether the fleet's page tells an
     administrator which endpoints are in this case, or say so as left.
3. **high.** Lines 123-137 (128), 145-148, 35-36.
      - Wrong: there is no entry for how an agent with no certificate knows the server, or for renewal, withdrawal,
     expiry, clones and snapshot reverts.
   - Right: an entry that says what holds for each and what is left (see 4).
4. **high.** Lines 38-39, 21, 53-55.
      - Wrong: there is no entry for the console as a web application (rendering text the watched program chose,
     exports, sessions, requests from other sites) or for API tokens.
   - Right: an entry stating what must hold (see 4), and the line named among those crossed.
5. **medium-high.** engine.md 29-30; lines 90-94, 292.
      - Wrong: the "starter's environment" entry that a committed file promises is absent. The build rules (one
     folder, Python older than 3.14, a fixed disk) are not carried.
   - Right: add the entry, and carry the rules into T-2 and T-14.
6. **medium-high.** Lines 235-237, 330-331, 339-340.
   - Wrong: the refusal triggered by the agent judgement is a response action outside D-7 and rule 6.
      - Right: a third question to the commander, or remove the refusal and keep the finding and notice. Separate it
     from authorising callers.
7. **medium-high.** Lines 320-322.
      - Wrong: "not a person's own programs" is untrue (watch, collection, strict mode). "Always shows" presupposes
     the commander's answer.
   - Right: say what is seen of every process and why. Make 322 conditional on his ruling.
8. **medium.** Lines 214-215; ARCHITECTURE 140-141; engine.md 218-219, 234-237.
   - Wrong: installer, uninstaller, the first use of the first-run page, and the update gap are not covered.
   - Right: an entry (see 4).
9. **medium.** Lines 76-80, 99-101, 135-136, 241-242, 271, 297, and 5-6.
   - Wrong: claims beyond the files (1a to 1i).
   - Right: restate each at the file's strength, or move it out of "Measured". Say what was read of 0.17.0.
10. **medium.** Lines 179-182, 204-206, 250-251.
        - Wrong: the SIEM copy is under the administrators' rule. The named acts leave out the ways data leaves:
      changing an output, exporting a case, switching a model on, making an API or enrolment token, lowering
      retention, approvals, roles.
    - Right: say it as left, and complete the list.
11. **medium.** Lines 348-351.
    - Wrong: the masking recommendation hides its costs to the chain check, the collection and the export.
    - Right: put them in the question.
12. **medium.** Lines 201-202 against ARCHITECTURE 92-93, and 345-347.
    - Wrong: a contradiction on covert investigation, and the icon question is too narrow.
    - Right: ask the commander the wider question.
13. **medium.** Lines 130-131 against 279-280.
    - Wrong: ingest's handling of a hole or a fork is not said.
    - Right: say it; none dropped in silence.
14. **medium.** Lines 305-312.
        - Wrong: the asked-layer writes are not held against system rights in the user's space, and the entry
      contradicts PROTECTED-PATHS 78-81.
    - Right: say what holds for the writes, and follow the spec.
15. **medium.** Lines 328-341.
    - Wrong: the gathered list is incomplete, and two items are partly old (see 5).
    - Right: complete it, or narrow its claim to "not yet in ARCHITECTURE".
16. **medium-low.** Lines 144-145, 167-168, 252-253.
    - Wrong: clocks, logs, backups and export integrity are thin.
    - Right: one held and one left sentence for each (see 4).
17. **low.** Lines 64-65, 199, 214, 233, 305-306, 53-55, 30-33, 111, 235, 356.
    - Wrong: the plain-language issues in 8.
    - Right: reword.
18. **low.** Lines 293-294, 294, 30-32 against 296.
        - Wrong: overstatements of the gate and the tag, and the trusted list leaves out the CI provider, the engine's
      public repository and the packer.
    - Right: correct them, and add to "Left" that the workflow's actions are named by tag (ADR-0001 103).
19. **low.** Lines 161-162, 251-252, 239-240, 21.
        - Wrong: the row rules have unstated conditions. The outputs' address check must hold for the address actually
      connected, each time, and for webhooks and the model too. The app window can be imitated. The policy-signing
      key's place is unsaid.
    - Right: one sentence each.

## The Table's note (2026-11-27): REDO taken; the second writing answers each finding

- Finding 1 (signing): taken. The product's package key is its own, apart from O-2; no update travels from a
  server until it exists (T-8). Who holds it is asked of the commander as O-5.
- Finding 2 (the user who is an administrator): taken. T-1's "left" says the watch on such a machine is "what
  this endpoint told us"; "cannot be quiet" is gone; the wrong citation of ARCHITECTURE is gone; the fleet's
  page is to say which endpoints are in that case.
- Findings 3, 4, 5, 8 (missing entries): taken as T-17, T-18, T-20 and T-19; the build rules are in T-2.
- Finding 6 (the refusal by the agent judgement): taken as the reviewer read it. The refusal is out. The one
  changing request is taken from the status app alone, which is authorising our own door; a request from an AI
  agent's tree is a finding. No question to the commander is needed for what is no longer done.
- Finding 7 and 12 (what is seen of every process; told or not): taken. T-16 says what is sampled and what is
  kept; the wider question is asked of the commander as O-6.
- Finding 9 (measured beyond the files): taken. Each "measured" line is at the measurements file's strength; the
  engine's tests and rig are named as that; the rig's reading at 0.17.0 was added to the measurements file.
- Finding 10 (the SIEM copy, the acts): taken in T-7. Finding 11 (masking's costs): in the question, O-7.
- Finding 13 (a hole or a fork at ingest): taken in T-4 - kept and filed as a break, none refused into silence.
- Finding 14 (the asked layer; the specification): taken in T-15, which now follows PROTECTED-PATHS.
- Finding 15 (the gathered list): rewritten by entry, its claim narrowed to what is not yet in ARCHITECTURE.
- Finding 16 (clocks, logs, backups, exports): T-21 and T-11.
- Findings 17 to 19 (words, overstatements, conditions): taken; three words are fixed in one sense at the top.
- The second writing goes to a second fresh reviewer before anything is built on it.
