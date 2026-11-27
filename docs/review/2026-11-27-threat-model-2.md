# Review packet - docs/THREAT_MODEL.md, second writing (commit 5d840e9)

Filed by the Table, 2026-11-27, as the second fresh read-only reviewer returned it. Verdict: NEXT, with seventeen
findings to take before the Phase 1 tasks that rest on them are written. The Table's note is at the end.

Review of docs/THREAT_MODEL.md, second writing. I read the eight files you named in full, then the first packet
  (docs/review/2026-11-27-threat-model.md), then the document line by line. Line numbers are THREAT_MODEL.md unless
  another file is named. I wrote no file: this run had no write tool and was read-only. The Table can file this text,
  for example as docs/review/2026-11-27-threat-model-2.md. I could not see the first writing (commit 7c1456f), because
  the git objects are compressed and I had no shell. Where I call something "new", I am judging from the first
  packet's line references.

## A. The first reviewer's 19 findings

1. Signing: answered (232-238, 34-36). One wording problem remains at 345; see F8.
2. User who is a machine administrator: answered (85-94, 26-28, 45-46). "Cannot be quiet" is gone, and the fleet's
  page is to say which endpoints are in this case.
3. First contact, renewal, withdrawal, clones: partly (392-398, 172-183, 142-144). Still open: whether the installer's
  file can be changed, not only read; how endpoints get a new authority after T-9; who an endpoint is when it enrols
  again. See F7.
4. Console as a web application, and API tokens: answered as an entry (T-18). It brings new conflicts; see F2.
5. Starter's environment and build rules: answered (T-20; 111-113). Line 452 claims too much; see F15.
6. T-10's refusal: answered as to D-1 and D-7 (276-281). Not carried over: the first reviewer's "a finding and a
  notice" (packet 55-56), and the cost to D-5. See F3.
7. What is seen of every process, and "always": partly. "Always" is now a question (511-516), but "not kept as events"
  (376) has no source. See F4.
8. Installer, uninstaller, first run, update gap: partly (T-19; 256-258). The token's place before first start, the
  install that never enrols, and the update gap while the update road is closed are open. See F1.
9. Measured claims beyond the files: partly. See B and F10.
10. The SIEM copy and the named acts: answered (212-223). The list still lacks a policy that lets path names leave the
  machine; see F16.
11. Masking's costs: partly (517-524). Two costs are missing; see F6.
12. Covert investigation, and the icon: answered (511-516; DECISIONS O-6). The founding order and protected paths
  under "none" are not covered; see F5.
13. A hole or fork at ingest: answered (155-159).
14. The "asked" layer, and following the specification: answered (359-365). The collection road around "names stay on
  the machine" is open; see F9.
15. The gathered list: partly. It claims to be whole (482-483) and is not; see F13.
16. Clocks, logs, backups, exports: answered at the level asked (T-21; 303-305). Some points are thin; see F14.
17. Plain language: mostly answered (17-20, 66-71, 45-46, 135, 539). The definitions themselves cause new misreadings;
  see F12 and F17.
18. Gate, tag, trusted list: answered (341-344, 42-45, 347).
19. Row rules, address check, imitated window, where the policy key lives: answered (192-194, 298-300, 286, 238).

## B. "Measured" sentences not at the file's strength

- **Lines 11 and 287-289.** Line 11 says the readings are "of Raqib 0.8.2 to 0.17.0, each named". T-10's
  scheduled-task reading comes from phase0, which is Raqib 0.8.0, Windows x64, one run (phase0 3, 13). Neither the
  version nor the processor is named at 287-288. The session-0 reading at 288 (engine.md 34-38) names no version
  either.
- **Lines 95-98.** The readings are tied to "(Raqib 0.9.0)". engine.md 36-47 were taken before the runner landed
  (40-41 still says "To be built"). The file does not say they are readings of 0.9.0 as landed.
- **Lines 98-99.** The 0.16.0 restart timings come from engine.md 221-223, in the section whose claim X54 is "met on
  x64" (215). That line names no processor. Following "x64 and ARM64" in the sentence before, a reader carries ARM64
  over to it.
- **Lines 99-100.** "Read on the engine's own rig at every run" overstates engine.md 256, which records one reading,
  at the merge of 0.17.0. Rig results are also listed under "Measured", although lines 10-11 say the rig's results are
  not called measured.
- **Line 441.** "The engine's install makes no folder" is what the install does (engine.md 218-220). It is not in the
  measured line (224-226).
- **Lines 456-458.** This drops the file's caveat. On Windows "the entry puts that folder back, and says so where it
  cannot" (engine.md 23-24), so it is not given "without them" in every case. The file also does not say plainly that
  the "Now:" change was measured on the three systems.
- Everything else under "Measured" (T-2 122-125, T-14 349-350, and the "Nothing" lines) matches the files at the
  stated strength.

## C. New contradictions, over-promises, and O-5 to O-7

- **T-8's "no update road until the package key exists" (236-238).** This is consistent with D-1 and is the safe
  default. It conflicts with T-19 (433-435) and leaves O-5's costs unstated (F1, F8). ROADMAP Phase 2 (53) does not
  say the update task waits for O-5.
- **T-10.** The refusal is now made at the door by the caller's identity, not by judging it an AI agent's. That is a
  correct reading of D-1, D-7 and rule 6. The cost to D-5 is unsaid (F3).
- **T-18 (413-416, with T-7 214-218).** API tokens are barred from collections, timelines and exports. That conflicts
  with the founding order (XDR, incident response) and with ARCHITECTURE 118 (F2).
- **T-16 (376).** It makes an unsourced claim about the engine (F4).
- **T-6 (199-201).** "Named role" reads as a control over the provider, who is trusted and holds the database (F11).
- **O-5.** Rightly the commander's: it is a key that runs code as the system on every customer's machines. The cost of
  losing it or having it taken is not stated, and DECISIONS O-5 carries no recommendation (F8).
- **O-6.** Rightly his. It does not cite the founding order's "a status the end user can see", and it does not cover
  protected paths under "none" (F5).
- **O-7.** Rightly his. Two costs are hidden: a hash beside the masked text confirms guesses, and masking needs a
  change to the contract or the engine. DECISIONS O-7 carries no recommendation (F6).
- **Question order.** The questions (509-528) number only O-5, and their order differs from DECISIONS.

## D. The new entries T-17 to T-21

- **T-17.** Too thin in three places: whether the installer's file can be changed (address, fingerprint, where the
  package key's public half comes from), how endpoints get a new authority after T-9, and who the endpoint is when it
  enrols again (F7).
- **T-18.** Wrong in its lists, and the API reading at 413-414 is wrong. Logs and our own SIEM content are missing
  from 410-411 (F2, F14).
- **T-19.** Three gaps a builder will hit in Phase 1 (F1).
- **T-20.** Sound; one sentence (452) goes beyond the file (F15).
- **T-21.** Thin in places (F14).

## E. Rule 10 and how-to

- I searched THREAT_MODEL.md and the packet for IPv4 addresses, URLs, mail addresses, the three forms of a user's
  folder and a Windows user's identifier [the Table: written here in words, since the gate reads this file too]. There
  were no matches, and no person's name or private host name appears. Only ADR-0001 carries a URL, the public
  repository, which is on the gate's list.
- Nothing tells how to attack. Lines 87-94, 139-142 and 282-286 name what could be done, not how.

## F. Plain language

- 279: "It is not refused for being an agent's" reads as "it is accepted".
- 345: reads as "CI signs".
- 413-414: reads as "the API changes nothing".
- 19-20: the definition of "of the system's alone" does not fit the code tree (F12).
- 136, 395, 470: "the administrators' record" is used for enrolment, renewal and restore, which are not
  administrators' acts by its own definition (18-19).
- 111-113: T-2's Program Files and drive-letter rules read as if they held on all three systems, but they are Windows
  only.
- 223: "the second question" (masking) does not speak of auditors.
- 257: "a word" reads as a dictionary word. It is printed to a terminal that automation may log, against 301-302.

VERDICT: NEXT

This rests on the Table making the fixes below before the Phase 1 tasks that rest on them are written: F1, F7 and F10
  for the installer and enrolment, and F4 and F5 for the status app. No entry needs a whole rewrite. The ruling is the
  Table's.

## Findings

1. **Medium-high. T-19 429-435 and 441, against T-8 236-238 and T-1 80-81; engine.md 46-47 and 49-52 against 218-219
  and 231-233.**
   - Wrong:
          - (a) The token "rests only in the service's own folder once that exists", but the service makes that folder
       at its first start (441). Where the token rests between install and first start is unsaid. engine.md itself
       says both that the installer makes the folder (49-52) and that it does not (218-219, 231-233).
          - (b) A folder made first by a user is refused (81, 96-98). A service whose place was taken in advance
       therefore never starts, never enrols, and is on no fleet page. No silence alert can exist for an endpoint the
       server never knew (rule 4).
          - (c) With the road closed, every update before O-5 is the organisation's own reinstall, which the console
       never ordered. By 433-435 each one is then "a gap with no update ordered": an alert on every endpoint at every
       release.
          - (d) Unsaid whether the certificate survives the remove step of an update. The token is destroyed after use
       (430), and the remove leaves only the record (440).
   - Right:
          - Name where the token rests before first start, who makes that place, and that it is of the system's alone.
       Say which engine.md text is followed.
     - Say how an install that never started or never enrolled is seen, or say it as Left.
     - Say how a reinstall by the organisation's own distribution is told apart from an unordered gap.
     - Say whether the certificate survives an update.
2. **Medium. T-18 413-416 with T-7 214-218; DECISIONS 9-11; ARCHITECTURE 118-119.**
      - Wrong: T-7's list of recorded acts has become, unchanged, the list that needs the second factor again and the
     list barred to API tokens. That list includes a collection, a timeline opened and a case exported. So an XDR
     cannot ask a collection or read a timeline through the API, and an analyst gives the second factor again at every
     timeline. This narrows the founding order without saying so. Read literally, 413-414 also forbids the API from
     changing anything.
      - Right: three lists, each written down: acts recorded, acts needing the second factor again, acts barred to
     tokens. Say what an XDR may do with a token. If collections and timelines are barred, put that cost before the
     commander. Bound 413-414 to browser sessions.
3. **Medium. T-10 276-286; D-5 (DECISIONS 27-30); PROTECTED-PATHS 9-11 and 73; packet 55-56.**
      - Wrong: the service applies a removal it knows came from an AI agent's tree. A removal driven through the
     screen comes from the app itself, so it is only an event. After a removal, a reach of that path is no longer
     PROTECTED-PATH. Line 279 keeps the finding but not the notice the first reviewer named, so under "none" the
     person may never learn their protection was lifted.
      - Right: say whether a removal is told to the person, under every policy level. In Left and in PROTECTED-PATHS
     "What it cannot promise", say plainly that an AI agent can lift a protection and that later reaches are then not
     findings. This is a cost to the commander's D-5 that he has not seen (rule 8).
4. **Medium. T-16 375-377; ARCHITECTURE 26-28.**
      - Wrong: "what it sampled of a tree that was no AI agent's is not kept as events" is a claim about the pinned
     engine that no file in this tree supports. It is the document's weightiest privacy sentence. Telling an agent "by
     what it does" may mean holding a tree's earlier acts, and the strict mode keeps any process's events.
      - Right: give a source (the engine's ADR, or a reading of 0.17.0's record), or move it to "Not measured" as
     something to be read of the pinned engine. Say what the strict mode keeps.
5. **Medium. Lines 511-516; DECISIONS 9 and 62-64; PROTECTED-PATHS 10; line 37.**
   - Wrong:
     - A hidden mode would change the founding order's "a status the end user can see", and O-6 does not say so.
          - Under the recommended "none" policy, the status app shows nothing of findings but still lists the person's
       paths as watched, and a reach is not told. That goes against PROTECTED-PATHS 10 and line 37.
     - DECISIONS O-6 carries a shorter recommendation than 514-516.
      - Right: cite the founding order. Ask whether a reach of a person's own protected path is told under "none", and
     if not, whether the list says so. Make the two texts the same.
6. **Medium. Lines 517-524; DECISIONS 65-66; ARCHITECTURE 83-84; rule 9.**
   - Wrong:
          - A hash of the whole line sent beside the masked text confirms a guess of what was masked, so a short
       secret is not truly kept from the server or the SIEM.
          - A masked event with a hash beside it, checked "over hashes", changes raqib-event/1 (ARCHITECTURE:
       "unchanged") or the engine's chain, and that is the engine's to change first (rule 9).
     - Named patterns miss what they do not name.
     - DECISIONS O-7 has no recommendation.
   - Right: put all three costs in the question, and carry the recommendation into O-7.
7. **Medium. T-17 392-400; T-9 262-263; T-8 235-236.**
   - Wrong:
          - Line 399 calls the installer's file only secret. Whoever can change it can point the endpoint at another
       server and another fingerprint.
     - Where the package key's public half comes from is unsaid.
          - The fingerprint is fixed at install, so after T-9 the authority is taken and nothing says how endpoints
       learn a new one.
          - Re-enrolling after an absence: same endpoint or a new one, and under which certificate the record held
       while away is sent.
     - Line 395: renewal is not an administrator's act.
      - Right: one sentence each. Say the public half is built into the package and never taken from a property or a
     file beside it.
8. **Medium-low. DECISIONS 59-61; lines 525-528; T-14 345; ROADMAP 53 and 75-80.**
      - Wrong: the costs of O-5 are not put. The public half is fixed at install, so a lost key ends the road for
     every service and a taken key means reinstalling everywhere. One key reaches every organisation. Until O-5, fixes
     arrive only as fast as each organisation redeploys. DECISIONS has no recommendation. Line 345 reads as "CI
     signs", against 234 ("held on no server") and 528. The roadmap does not show the wait.
      - Right: put the costs in O-5 with the recommendation; reword 345 so that CI builds and the key's holder signs,
     off CI; add the wait to the roadmap.
9. **Medium-low. T-8 243-247; T-9 262-263; T-15 359-361; ARCHITECTURE 103.**
      - Wrong: a taken server can also send a policy that lets path names leave the machine or that sets notices to
     "none". With O-6's recommendation, the user then sees nothing of that policy change. A collection of "the agent's
     own record" carries protected-path names to the server, past the "stay on the machine" default.
   - Right: say both, in T-8/T-9 Left and in T-15.
10. **Medium-low. Lines 8-11, 95-101, 287-289, 441, 456-458.**
    - Wrong: the items listed in B.
        - Right: name 0.8.0 and x64 at 288, and fix line 11's range. Say "the file names no processor" at 98. Drop "at
      every run". Move 441 out of "Measured". Restore engine.md's Windows caveat at 458.
11. **Medium-low. T-6 199-201 with 42-43.**
        - Wrong: "a named role" reads as a control over the provider. The provider runs the trusted server and holds
      the database, so a tenant has no defence in the product against it.
    - Right: say so in Left.
12. **Medium-low. Lines 19-20 against 114-115; engine.md 75-78.**
        - Wrong: "of the system's alone" is defined as "only the system and administrators can read or write". For
      code, the engine's check lets others read and execute, and accepts the system's installer as owner. A builder
      who follows the definition will block users from reading the code folder, and the status app then cannot run
      from it.
        - Right: use two terms: code written only by the system, and the service's folder read and written only by the
      system.
13. **Low-medium. Lines 480-507.**
    - Wrong: the list claims to be whole (482-483) but leaves out:
      - T-2, T-14, T-16 and T-20 entirely;
      - T-6's evidence-file names and opaque identifiers;
      - T-8's check of the unpacked tree;
      - T-9's shut install;
      - T-11's encrypted credentials;
      - T-19's token handling and the uninstaller telling the server.
    - Right: complete it, or drop the claim.
14. **Low. T-21 466-474; T-18 410-411; T-11 299.**
    - Wrong:
      - No order is said for a timeline across runs or endpoints.
      - "Outside the thing restored" does not say where.
            - After a restore, every endpoint shows a break, and nothing says how those breaks are told apart from
        tampering.
      - The server's receipt time is not said to be held beside the event rather than in it.
      - Logs and our own SIEM content are missing from "text as text".
      - The refused addresses are given as two examples, not as a list.
    - Right: one sentence each.
15. **Low. T-20 452; engine.md 23-24.**
        - Wrong: line 452 says "a program it starts", but the file says "the one program". The status app is started
      from the user's session and has no such defence.
    - Right: cite the file's words, and cross-refer to T-10.
16. **Low. Lines 214-218 and 432.**
        - Wrong: the list of acts lacks the policy switch that lets path names leave (PROTECTED-PATHS 78). A removal
      "the console did not order" assumes a road that does not exist: there is no removal task (240-241; D-1).
    - Right: add the act; say that "ordered" means marked to retire beforehand.
17. **Low. Lines 279, 345, 413-414, 136/395/470, 111-113, 223, 257.**
    - Wrong: the misreadings listed in F.
    - Right: reword.

## The Table's note (2026-11-27): NEXT; all seventeen taken in the text as it now stands (ff1f5c9 and the commit after it)

- F1 (the installer): taken in T-19 - a place of the installer's own for the token before the first start (the
  engine's install makes no folder; the earlier note is superseded); an install that waits for enrolment and
  fails where the organisation's distribution sees it; an update's gap told by the version an administrator
  marked; the certificate where the engine's remove leaves the folder; said as left: a machine the server never
  knew.
- F2 (API tokens): taken - three lists in T-7; a token reads, asks a collection and exports within its role, and
  cannot do the acts that weaken the watch; the rule about the console's own pages is the browser's.
- F3 (a protection lifted): taken - always told to its person; said in T-10's "left" and in PROTECTED-PATHS
  under what it cannot promise that an AI agent can lift a protection.
- F4 (what is kept of other processes): taken - the claim is withdrawn; it is the first thing to read of the
  pinned engine's record before ingest is designed.
- F5, F6, F8 (the three open items): rewritten with their costs, in the same words in DECISIONS, numbered alike.
  O-7's recommendation changed: mask what leaves the server, not on the endpoint.
- F7 (T-17), F9 (a taken server's policies; labels in the record), F11 (the provider), F12 (two kinds of place),
  F14 (T-21, T-18, T-11), F15, F16, F17: taken where each stands.
- F10 (measured lines): each restated at the file's strength; the rig's word is said as the rig's.
- F13 (the list): its claim to be whole is dropped and the larger items added.
- ROADMAP Phase 2 now says the update from the server waits for O-5.
