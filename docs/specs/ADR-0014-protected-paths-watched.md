# ADR-0014 - protected paths: watched

The Table, 2026-12-02. Decisions D-1, D-5, D-7, D-9, D-17, D-18, D-20; CLAUDE.md rules 3, 4, 6, 7, 9;
docs/specs/PROTECTED-PATHS.md; docs/measurements/2026-12-02-protected-paths.md; ADR-0006, ADR-0012. Open
decisions O-1 (blocking on Windows) and O-6 are not settled here.

## Context

D-5: a person or an administrator names a folder or a file that no AI agent may touch, and a reach into it by an
agent is a finding of the highest level. The spec names three layers - asked, watched, blocked - and says each
is built only after what its system gives is measured. That is now measured for "watched" on Linux and on
Windows, on one machine of each.

The engine already judges lines of a system's own events that it joins to an agent's tree: on Windows a file
made (Sysmon), told as a line of the tool `file` with its path. It has no such line for a file read, and none at
all on Linux. So "watched" is a new feed of those lines, in the engine (D-9), for the places that are protected
and for no other, and a rule of the catalog that fires on them.

## Decisions

1. What is built now, and what waits. Built: the layer "watched", on Linux and on Windows, for paths an
administrator protects for a group. Waits, each said where a protected path is shown: "asked" (which agents keep
out of a path when told, and whether they do, is measured with each agent running, which needs an account of the
commander's with each); "blocked" (D-7: Linux, after the watching has stood; the reading of its mechanism is
filed); a person's own protected paths (they are named in the status app, which is D-6's task); macOS (D-18).

2. A feed of the engine's, for protected places alone. The engine's watch reads, from a file in its home that
the agent writes, the places to watch. On Linux a helper of the watch's own holds fanotify marks; on Windows the
watch sets an audit entry on each place and reads the Security log's file events. Each reach of a protected
place becomes a line of the system's own events as the engine already writes them - the tool `file`, the path,
the process and its program - with what was done (opened, read, written, made, renamed, removed) and the place's
label. Nothing outside a protected place is turned into a line or kept.

3. Linux, as measured. A mark on a folder reaches no deeper than its entries, so a protected folder is marked
folder by folder, and a folder made inside it is marked when its making is told. The marks of one machine are
bounded; a place whose folders pass the bound, or any mark that cannot be set, makes that place NOT protected,
said (rule 4). The whole file system is not marked: it would bring every open of the machine to the service. A
file opened in a folder made a moment before, before its mark is set, is not seen: said in the product among
what it cannot promise.

4. Windows, as measured. The audit of the file system must be on for the machine, and it is the machine's own
setting: the watch turns the subcategory on only where a place is protected, says that it did, and where it
finds it cannot (an organisation's own policy above it) the place is NOT protected, said. The audit entry it
sets on a place is its own, named so that it removes that entry and no other when the place is no longer
protected, and turns the subcategory off again only if it was the one that turned it on. The Security log's file
events that name no protected place are not read further.

5. Whose process it was. A reach is an agent's when the process that made it is in a tree the watch holds as an
agent's, by the watch's own record of processes - not by a look at the system after the event, since a short
process is gone by then (measured). A reach by a process the watch cannot place - ended before it was known, or
never seen to begin - is a line too, marked as not placed: it is not called an agent's and it is not dropped. A
reach by a process that is nobody's agent is not a finding and is not kept.

6. The rule. `PROTECTED-PATH`, in the engine's catalog, deterministic (rule 3): a line of the feed that names a
protected place and a process of an agent's tree; severity high; with fixtures both ways. A reach not placed
fires a second, lower rule of its own, `PROTECTED-PATH-UNPLACED`, so that it is seen and is not mistaken for an
agent's. Both tell and nothing more: no open is refused (D-1).

7. What cannot be watched is said for that place. A place that is not there, is on a file system that gives no
events, passed the bound, lost its marks, or whose events were lost (the kernel's queue overflowing, the
Security log turned over) is said, by its label, among what the endpoint cannot see, at once and for as long as
it stands.

8. From the console (D-20), and names kept on the machine. A group's policy holds its protected places: for each
a label, the place as a whole path of a named system, and whether its name may leave the machine. The endpoint's
engine judges the document as before; the agent writes the places for the watch. What reaches the console of a
reach is the label, the agent, what was done and when; the path itself only where the policy says so. The path
is in the policy, which the administrator wrote: what is kept back is which file inside it was touched.

9. Tasks. P4.1: the engine on Linux - the helper, the lines, the placing, the two rules and their fixtures,
measured by a test that runs as root where the gate can (GitHub's Linux), with what it cannot run said. P4.2:
the engine on Windows - the audit entry, the log's reading - measured by the rig on GitHub's Windows. P4.3: the
policy's places, the agent's handing of them, the console's pages, the label kept and the path held back.

10. Not measured, and said in the product until it is. The false alarms of real machines - a backup, an indexer,
an antivirus run by an agent's tree is unlikely, but an editor an agent started is an agent's tree and a reach
by it is a reach. No AI agent has been run against any of this.

## Amendment A (the Table, 2026-12-02) - P4.1 reviewed: REDO, nineteen findings, three high; ruled

The packet is docs/review/2026-12-02-P4.1.md; the builder's stops and questions are
docs/review/2026-12-02-P4.1-questions.md. Ruled under D-17; each is the commander's to overrule. P4.1b fixes
what follows; nothing of P4.1 is merged before it.

- A-1 (F-1, high: the engine on Windows). Nothing at the top of the helper's module names what one system alone
  has, and a watch that is not on Linux does not load it. Held by a test that builds a watch with those names
  absent, and read on GitHub's Windows, by the rig, before any merge.
- A-2 (F-2, high: nobody's, or not placed). A reach is nobody's only where the watch's own record shows its
  process, or a parent of it, standing outside every agent's tree. Where the walk meets a process the record
  does not hold, the reach is not placed: kept, marked, and never dropped. Records of processes let go at their
  bound are a hole, said, not a count alone.
- A-3 (F-3, high: a folder that moved). A folder made inside a place is marked only where its parent is the very
  folder that told of it, by its identity and not by its path's text. At each asking, each watched place's path
  is opened again and held to the folder that was marked: where they differ the place is marked again, or said
  NOT protected.
- A-4 (F-4, F-12, F-13, F-16: nothing lost without a word). A helper that ended, or was started again, makes
  every place NOT protected until the new helper's first answer. An answer holding a reach not of its shape is a
  hole by the label, with the count dropped. Messages not read past the bound of their kinds are counted in one
  count. The watch asks once more before it stops its helper.
- A-5 (F-5, F-6: descriptors and memory). Each read is sized to the descriptors the helper may still hold, and
  the helper raises its own limit to what it is allowed. A header it does not believe ends that reading, every
  descriptor of it closed, and is a hole. What the helper holds for the watch is bounded, the rest counted by
  label.
- A-6 (F-7, Q-6: the file of places). The file and its folder are the watch's user's own and no other may write
  them, or it is a hole and nothing of it is used. To protect nothing the agent writes a list that is empty; a
  file that is gone after it named places is a hole by each label.
- A-7 (F-8: a place past a bound). It is tried again only at a bounded rate, and never under the lock the
  reading needs: one place too large does not cost the others their watch.
- A-8 (F-9, F-14: what is not seen, said). A reach whose path the helper cannot hold to a place - a file opened
  through another view of the file system, as a container's - is counted by the place it may be of and said as
  not seen, and is named among the rules' evasions with a read through a memory map, an open by a handle, a
  rename of a folder above a place, and a descriptor passed to another process. The line about a descriptor
  opened before the mark is corrected. Whether one group of marks that tells by a folder's handle could replace
  the reading of paths is a measurement of its own, before a later task.
- A-9 (F-10: a number used again). A member of a tree whose number the round's sample, or the newest record,
  gives another start did not make the reach.
- A-10 (F-11, Q-2: the guard of libraries). Loading the program's own symbols is taken at the one place, and
  only with what is taken from it held to the three calls by name, every word for loading a library counted, and
  cases made up that must fail.
- A-11 (F-15, F-17, F-19). The seam itself refuses, by number, a mark of a mount or of a file system and any
  class but telling. The three tests say what they hold. Holes that repeat for one label are folded. Where the
  helper's real tests are asked as root, a skip is a failure.
- A-12 (the builder's questions). Confirmed as built: the rules' class; a place that is not there a hole; a
  listing told as a read of the folder; places that overlap, the later refused and said; reaches still waiting
  at the end said as a hole; a packed build refused and said; the whole catalog judging a tree's reaches; a
  reach's time the helper's reading of it; the bound of the places' line; the budgets said as not measured;
  marks on a folder renamed out counted, and the kernel's own limit of marks said as what it is.

## Amendment B (the Table, 2026-12-02) - P4.1b landed

- B-0 (P4.1b's questions). Confirmed as built: a reach the helper cannot hold to a place counted by the places
  of its device, the rest as outside; the live checks folded into the three tests that need root; a
  confirmation's one use remembered by the console's one process. Carried to the next server task, and said
  until then: the endpoint's saying that the rules in force are not the policy's rides the words of rules
  changed by another, and is to have words and a line of its own; past the sixteen trusts kept the page can
  change neither certificate nor trust, and the way out today is the shell's forgetting - a guarded act that
  lets a kept trust go is to be built. Off Linux the hole names no label until the Windows task. Not measured:
  the sizing of reads under a real want of descriptors.
- B-1 (the fixes are read once more). P4.1b was not reviewed again by itself. The reviewer of P4.2 reads the
  placing of a reach, the holding of a folder to its identity, what is said when a helper ends, and the judging
  of the places' file.
- B-2 (measured, and not). The helper's own tests ran as root on GitHub's Linux (kernel 7.0) and in the Table's
  environment (6.18): a child reads, writes, makes, renames and removes in a place and in a folder inside it,
  and each is told. On GitHub's Windows the rig read the engine's watch starting and serving as before. Not
  measured: any file system but ext4; a share; a place of thousands of folders; a machine under load; an AI
  agent's own reaches; a false alarm of real work. Nobody can name a place yet: P4.3.

## Amendment C (the Table, 2026-12-02) - P4.2 reviewed: REDO, fourteen findings, one high; ruled

The packet is docs/review/2026-12-02-P4.2.md; the builder's questions are
docs/review/2026-12-02-P4.2-questions.md. The reviewer held every call of the system's to its written form and
named none wrong; nothing of it had run on Windows when it was read. Ruled under D-17; each is the commander's
to overrule. P4.2b fixes what follows; nothing of P4.2 is merged before it and before the rig's reading.

- C-1 (F-1, high: the place between the look and the setting). A place is held, from before its list is read
  until after what was set is read back, by one handle that follows no link and lets nobody rename or remove it
  meanwhile; the list is read and set through that handle and not by the place's name; and the path is held to
  that handle's identity once more before the place is said watched. Whether a handle so held stops a rename of
  a folder above it, and whether a list set through a handle reaches what is inside, are read by the rig before
  this is trusted.
- C-2 (F-2, F-3: what was done is not forgotten). What could not be undone stays in the watch's record, is tried
  again, and is said until it is done. Where it is not known whether a setting took, the record is kept and the
  setting read again.
- C-3 (F-4, Q-12, Q-13: whose the audit is). The watch turns the audit off again only in the run that turned it
  on, and only where every reading of it since showed what the watch set. A record found from a watch that ended
  without undoing is not undone: the setting may have become another's - an organisation's own policy laid over
  it - and to turn it off would be to turn off theirs. It is left, kept in the record, and said at each start.
  This leaves an audit on after a watch that died; that is the lesser fault, and said.
- C-4 (F-5: watched only when it can be told). A place is watched only once a mark of the log taken before its
  entry was set has been read; while the log cannot be read every place is NOT protected, by its label, for as
  long as that stands.
- C-5 (F-7, F-8, F-9, Q-6: the entry, it alone). The list is judged before the audit is turned on. The place's
  identity is kept in the record and held before an entry is removed. The list is read again, through the held
  handle, just before it is set, and a change since refuses the setting. A folder that had no list is left with
  none. What is read back is the whole of it: the entries that came from above, and the list's own marks.
- C-6 (Q-7: a place too large). As on Linux, a place past a named bound of what is inside it is NOT protected,
  said: the system's own carrying of an entry into everything inside is not left without a bound.
- C-7 (F-10, F-11, F-14, Q-11). The log's own words for audits lost and for a fault of its service are asked
  with the others, and the mark's own record is held so that a log cleared and filled again is told. Where the
  thread cannot end what it took on for a call, the feed ends and every place is NOT protected, said. A drive
  that stands for another place is NOT protected, said; places are held apart in every form of their names;
  names outside ASCII folded as the language folds them, not as the file system does, are named among the
  evasions. None of the log's own event numbers is measured, and that is said.
- C-8 (F-6, F-12, F-13: the tests and the rig). The rig asks every act in the folder inside as in the place; it
  ends the feed whatever fails, and says what was left; it reads the place's access list and owner, and one
  child's lists, before and after. The stand for the system says what Windows says (the word for a setting left
  alone is not the word for off), and the value passed to turn the audit off is held. The real calls' own order
  - what is given back on every way out - is held by a test with a stand in the library's place.
- C-9 (the builder's questions). Confirmed as built: the shared form, placing and line stay in the one module,
  and Amendment A-1's second half is read as: off Linux no helper is built; success alone turned on; an entry
  removed, or the audit turned off, by another is said and not set again; a list holding kinds of entry the
  watch does not know is left alone, its place NOT protected; a drive's root NOT protected by the watch; the
  audit of processes not turned on; the places' file judged as owned by the system or its administrators.
  Carried: one vocabulary of what was done for both systems, and a whole watch as the system's own service with
  a place named, both with P4.3.
- C-10 (part two, G-1 to G-4: P4.1b's fixes). A parent read where no beginning of the process was heard is not a
  record of its parent: the reach is not placed. A member of a tree with no start known is not believed for a
  number alone. An answer of the helper's that is not of its form is a hole, and every place NOT protected until
  the next good one. Reaches waiting for a place no longer named that round are counted and said.

## Amendment E (the Table, 2026-12-02) - decision 8 made exact: the policy's places, and their names

Decision 8 said that a group's policy holds its protected places and that names stay on the machine. Before it
is built it is made exact here, since an endpoint's lines are chained and counted as they are written
(ADR-0009): a name cannot be taken out of a line on its way.

- E-1 (the policy's places). A group's policy holds its protected places beside its rules: for each a label, the
  system it is of, its whole path, and whether the names inside it may leave the machine - by default they may
  not. At most as many as the engine's watch takes for one machine. The form is judged on the server and again
  on the endpoint by the engine's own judging of a place, as a rule is; a place of another system than the
  endpoint's is not the endpoint's and is passed over, said by its count. A policy's word names its places as it
  names its rules: a change of a place is a new policy.
- E-2 (the names inside a place). Where the names may not leave, the engine's line of a reach holds the label,
  what was done and whether it was a file or a folder, and no path, nor anything made from the path: so that
  what is sent, counted and chained is the same line that was written, and nothing is cut from a line after it
  is made. The whole of each reach, with its path, is kept in a record of the watch's own on the machine,
  bounded, closed as its other private files, for the person and for whoever examines the machine. Where the
  policy says the names may leave, the line holds the path as the engine's lines hold paths.
- E-3 (handing the places to the watch). The agent writes the watch's file of places from the policy it took,
  whole and in one step, in the engine's home, its own and closed; a policy with no place writes a list that is
  empty. It is written with the policy's rules, in the same taking, and a policy whose places the endpoint's
  engine refuses is refused whole, as for its rules.
- E-4 (what the endpoint says of its places). In each beat, by label: watched, or NOT protected with the watch's
  own reason; bounded as what it says of its rules is, and never costing the beat. The console shows it for each
  endpoint, and a place a policy names that an endpoint does not say watched is shown as not watched there -
  from what the endpoint said, never from what the console sent (rule 4).
- E-5 (on the console). On a group's page: its places, added and taken away by guarded acts of the
  organisation's administrator, each a line in the record; taking a place away, or letting its names leave, asks
  a reason and leaves by the output with an alarm, as turning a rule off does. The page says what watched means
  and what it does not - it tells, it does not prevent; a copy made before is outside it; the layers asked and
  blocked are not built - and, for Windows, that the machine's own audit of its file system is turned on where a
  place is protected. A finding of a protected place is shown by its label.
- E-6 (two tasks). P4.3: the document's places on both sides, the engine's line and its record on the machine,
  the agent's handing, the beat's saying and what the server keeps of it. P4.4: the console's pages, the record
  and the alarms, and the rig's reading of a whole watch, as the system's own service, with a place a policy
  named. With P4.4 come the three things carried by B-0 and C-9: words of their own for rules in force that are
  not the policy's; a guarded act that lets a kept trust go; one vocabulary of what was done for both systems.

## Amendment F (the Table, 2026-12-02) - what the rig read of the fix, and the hold against decision D-1

- F-1 (what the rig read of P4.2b). On GitHub's Windows the rig read two things of the review's fix that were
  not as ruled, before anything was merged: a rename of the place itself went through while the place was held;
  and taking the entry back from a folder that had no list left the list's mark of protection changed. The first
  has a cause the system documents: a handle's sharing is weighed against another's open only where the handle
  asked a right to the data. P4.2c mends both.
- F-2 (the hold, and decision D-1). A hold that the system weighs can itself make another program's open fail:
  while it lasts, an open that does not share reading, and a rename or a removal of the place, are refused by
  the system. D-1 says that nothing here blocks anything. So the hold that asks a right to the data is taken
  only around the setting of the watch's entry and the taking of it back - a few moments in a place's life - and
  never at a round's look, which asks no right that the system weighs and can refuse nobody. The product says it
  where a place is protected on Windows: for the moment the watch sets or removes its entry, another program's
  open of that place may be refused. Taken under D-17 and the commander's to overrule: the other way is no hold
  at all, and the window the review named left open and said.
- F-3 (the builder's questions). The watch's own events counted, not asked out of the log's query: confirmed.
  Setting a list back to none by the call that sets one part of a descriptor: taken where the rig reads the
  place left as it was found. Of a list's marks the one of protection kept: confirmed. A mark is set back only
  where the list is still as the watch left it; where another changed it meanwhile it is left, and said. The rig
  holds whether the child has a list at all, before and after. A record of the form before this one is said and
  not used: no watch of that form was ever merged.

## Amendment D (the Table, 2026-12-02) - P4.2b landed

- D-0 (P4.2b's questions). Confirmed as built: a place held only for the length of a reading or a setting, never
  from one round to the next; no falling back to a setting by name; of a list's own marks the one of protection
  held, the others being the system's to compute; an entry a dead watch left on the very folder now named taken
  over as this watch's; a claim to the audit given up, and said once, where another changed the setting; twenty
  thousand as the bound of what is inside a place, not measured; a drive whose own name cannot be read NOT
  protected; a record of an earlier form said and not used; a reach by a member of a tree whose start is not
  known not placed, on Linux too, which lowers it from the first rule to the second; a rename of a folder above
  a place, where it goes through, found at the next round by the place's identity.
- D-1 (the fixes are read once more). P4.2b was not reviewed again by itself. The reviewer of P4.3 reads the
  holding of a place by its handle, the record of what the watch did and what it never undoes, and when a place
  is said watched.
- D-2 (measured, and not). On GitHub's Windows (Server 2025), by the rig's fifth part, as the machine's
  administrator: the audit read off before; success alone turned on; the watch's one entry set; each act of a
  child told with the label - reads, a write, a rename, a removal, a listing, in the place and in a folder
  inside; at the close the entry gone, the folder's lists as before, the audit off again by the system's own
  word. Not measured: the same as the system's own service (LocalSystem); a whole watch with a place named; an
  organisation's own audit policy laid over the watch's; the Security log turned over, cleared or full; a place
  of many thousands of entries; a rename racing the setting; any version of Windows but that one.

## Amendment G (the Table, 2026-12-02) - P4.3 reviewed: REDO, fourteen findings, one high; ruled

The packet is docs/review/2026-12-02-P4.3.md; the builder's questions are
docs/review/2026-12-02-P4.3-questions.md. Ruled under D-17; each is the commander's to overrule. P4.3b fixes
what follows; nothing of P4.3 is merged before it.

- G-1 (F-1, high; F-7: a name that left by an error's words). Nothing the watch says - a place's reason, a hole,
  its state, a line - is made from an error's own text, on either system: only from its kind, by a number or a
  name the system gives it. An error's text can hold the path it failed on, and where a place's names are kept
  that is a name leaving the machine. Held by tests that look for a secret name in everything the watch writes
  and everything the agent sends - the lines, the holes, the state, the beat's body, what the server keeps - for
  both feeds, with the counting and the looking made to fail.
- G-2 (F-2, Q-4: one reach, one act). Where names are kept, a reach's own key is made from what its line already
  holds of itself - its place in its tree's record - so that two reaches are two acts whatever their files and
  whatever instant they were read in. It gives nothing of the path away.
- G-3 (F-3: the program's own name). Where names are kept and the program that reached lies inside the place,
  its name is held back from the line and from a finding's words, and said as kept.
- G-4 (F-4: the whole of the places). The places of one system are bounded together, on the console and on the
  endpoint, by what the watch's file and its helper take; past it the document is refused, with words. No place
  is left unwatched for the helper's own line being too long: it is refused before.
- G-5 (F-5: an agent of an earlier number). An agent before this number refuses a policy that names a place, its
  rules with it, and the refusal stands. Said in the product's words; held by a test of that earlier answer; and
  P4.4's page says, before a group's first place is added, how many of its endpoints do not yet say their
  places, and asks for it in words.
- G-6 (F-6, F-14, Q-7: the rule that reads paths). The rule of a file made in a Startup folder passes over a
  line whose names are kept: it does not judge it and says nothing of it. Named among that rule's evasions, and
  among what keeping names does not cover: a Startup folder inside a place whose names are kept is not judged by
  it; and on Windows the system's own lines of a file made, where another feed gives them, hold their path as
  they did.
- G-7 (F-8: what may be named). The engine's judging of a place refuses, on both sides: the root of a file
  system; on Linux the kernel's own trees and what is in them; on Windows a drive's root, and the system's own
  folder and what is in it. On the endpoint a place that holds, or lies in, the watch's own home is NOT
  protected, said. What watching costs - every open of a busy place reaches the service; on Windows each is a
  line of the Security log, which fills the sooner - is said where a place is protected, and is not measured.
- G-8 (F-9, F-11, F-12, F-13: smaller things). The record of reaches on Windows is judged as the watch's file of
  places is; a line cut short by a failed write is ended before the next. Places are cut from a beat only while
  the beat is past its bound, and what is pushed out to say so is counted. A path's bytes are judged in one
  stated encoding, strictly, the same on every system. A label is letters and digits of any script, spaces,
  hyphens, underscores and full stops, and nothing else.
- G-9 (F-10, and the builder's questions). Confirmed as built, and said as it is: the agent holds the watch's
  file of places to what it placed at each start of a watch, not between. One label on two systems; a list of no
  places left out of the document; the file's form unchanged in its number; the record keeping the reaches whose
  names stay; its turning over no hole; an agent that never wrote the file writing it at its next policy; the
  order of the beat's cuts; the server's table; a place's taking away asking a reason with P4.4.
- G-10 (part two, G-1 to G-4: the Windows feed). By reading, the hold is taken around a setting and a taking
  back alone, a swap cannot put the entry on another object, no owner, group or access list reaches any setting
  call, and the new calls are as their documents write them. Four small things: the places' own marks are reset
  with the log's when the log is cleared; a claim to the audit whose outcome is not known is not undone; a
  handle not given back is said; a place on a file system other than the one measured is NOT protected, said.

## Amendment H (the Table, 2026-12-02) - P4.3b landed

- H-0 (P4.3b's questions). Confirmed as built: an error said by its kind - its type and the system's number or
  name for it - for everything of protected places, the watch's other holes, which name its own files, left as
  they were; a program whose place could not be known held back as one inside; one function of bounds for both
  sides; what may not be named, and the watch's own home; the record judged on Windows by the feed's own
  reading, a cut line ended; the beat's cut and its count of what was pushed out; the Startup folder's rule
  passing over a line of kept names; the earlier agent's form recorded from this repository's history. Said
  among what keeping names does not cover: the watch names a tree's own program as it names any, also where that
  program lies inside a place. Carried to P4.4, where a label is first typed: marks that join a letter, which
  some scripts cannot be written without, are to be taken after a letter.
- H-1 (the fixes are read once more). P4.3b was not reviewed again by itself. The reviewer of P4.4 reads that
  nothing said is made from an error's text, the tests that look for a name that must not leave, a reach's own
  key, and what the engine's judging of a place now refuses.
- H-2 (measured, and not). On Linux, by tests: a policy's places judged on both sides, handed to the watch in
  the taking, said in the beat, kept by the server; a name inside a place whose names are kept found in nothing
  written or sent. On GitHub's Windows, by the rig: the feed's lines of each act hold no path. Not measured: a
  whole watch as the system's own service with a place a policy named, on either system; an AI agent's reach;
  how fast the record of reaches on the machine fills; the cost of watching a busy place.

## Amendment I (the Table, 2026-12-02) - P4.4 reviewed: REDO, thirteen findings, two high; ruled

The packet is docs/review/2026-12-02-P4.4.md; the builder's questions are
docs/review/2026-12-02-P4.4-questions.md. Ruled under D-17; each is the commander's to overrule. P4.4b fixes
what follows; nothing of P4.4 is merged before it.

- I-0 (what GitHub read of the commit). The gate here, as root, was green both ways (1275 and 1381; the engine's
  own 4836 passed, 112 skipped). GitHub's run of 70d4ff1 read what the builder and the reviewer said it would,
  and nothing else: on Linux, where the gate is not root's, one test skipped and the gate refused it (1274
  passed); on Windows the tests passed (1059) and the rig's new reading - a place a policy named, watched by the
  system's own service - was as expected at every step but the last: the place was said watched, its entry was
  on the folder, it was taken away with its alarm and the entry was gone, and the audit of the file system was
  left on.
- I-1 (F-1, high: a test that needs root). A test of this repository that can only run as root is kept in a file
  of its own, named in the gate's list of what is collected as root alone. Where the gate is not root's it is
  not collected, and the gate says so in a line of its own; it holds no skip. On GitHub's Linux it is run as
  root in a step of its own, at every run. The gate's list, its line and the step are the Table's. What is
  measured as root is said with the machine it was measured on.
- I-2 (F-2, high; Q-12: the audit left on, and ADR-0010 C-5). The builder read it rightly before any machine
  did: on Windows the service ends its watch by the system's hard end, the feed never closes, and by C-3 no
  later watch undoes what a dead one claimed - so after the first policy taken while a place is protected, the
  audit of the file system stays on for good, and the page said otherwise. Ruled: C-5 of ADR-0010 stands as the
  last resort and is no longer the only way. The service first asks its watch to end - by a means that needs no
  console, no new right, and that no other user of the machine can use - and waits for it within a bound; the
  watch, asked, closes its feeds as it does at a person's interrupt: its entries taken back, the audit turned
  off where C-3 lets it. Only a watch that does not end within the bound is ended hard, and that is said, with
  what it leaves. This is every stop: a policy taken, a restart, an upgrade, the service's Stop, an uninstall.
  C-3 itself is unchanged: a watch that died is still not undone. An uninstall that removes the state says,
  where a watch could not close, each place whose entry may be left and that the audit may be left on. The page
  and the README say what is, in both cases. Asking the watch to end refuses and delays nothing of another
  program's (D-1); the moments of the hold (F-2 of Amendment F) come once more at each stop, and that is said.
- I-3 (F-3, Q-1: a path changed). Changing a place's path ends the watch of the old path as taking the place
  away does: it is a hole, asks a reason, and its finding leaves with an alarm.
- I-4 (F-4: watched by which policy). A place the policy in force names is shown and counted as watched on an
  endpoint only where the endpoint says it holds that very policy and says the place watched. An endpoint that
  holds another policy, or refused this one, is shown as not watched there for each such place, with that as the
  reason.
- I-5 (F-5, Q-5: a system no place can be named for). An endpoint that said its system, where that system is
  neither of the two a place can be named for, is shown by the system it said; places are passed over for it
  (D-18) and it is counted apart, never among those with a place not watched. 'Not known' is kept for an
  endpoint that never said its system.
- I-6 (F-6, F-10, Q-6, Q-7: a label's marks). A label takes a run of at most four marks that join a letter,
  directly after a letter. It is held in its composed form: the console composes what is typed, and the engine's
  judging refuses a label that is not in that form, on both sides, so that nothing is changed silently on an
  endpoint. Marks that show nothing - the selectors of a variant and the joiner of graphemes - are refused.
  Before a label that holds a mark is kept, the page counts the group's endpoints whose engine is before the one
  that takes such labels - they refuse the policy whole - and asks for it in words, as G-5 asks; the product's
  words say it.
- I-7 (F-7, Q-2, Q-9: what is asked again). The value that answers the refusal before a first place is made from
  the organisation too. A way back and a copy that bring a group its first place ask the same confirmation.
  Moving an endpoint that does not say its places into a group that has places is said on the move's form with
  the count; the refusal that follows is already shown. Letting a kept trust go asks the confirmation that
  setting a trust asks, with its count (ADR-0013 A-1, A-2).
- I-8 (F-8, F-9, F-11, F-12, F-13, Q-11: smaller things). The rig's sixth part reads the audit just before it
  begins, reads the endpoint's page itself, and says the folder's entry and the audit on every way out. A place
  is shown beside a finding only where its label passes the engine's judging; otherwise it is said as a place
  whose label could not be believed. The first place's words before any act, and the mark of the trust in force,
  get words of their own. The three tests named hold the row itself. The saying that the rules are not the
  policy's is one saying whether or not a beat was cut: once is judged on its cut form.
- I-9 (the builder's other questions). Q-3: a label is not changed in place; the page says that taking away and
  adding leaves a moment with neither watched, and to add the new first. Q-4: the counts are read at each view,
  said on the page as not measured on a large fleet; a count the store keeps waits for that measurement. Q-8:
  the copy kept for a console of 0.20.0 stays until a number is ruled out of support; told apart by its opening
  words until the store's next form gives it a column. Q-10: the words are confirmed; whether Windows' 'written'
  is a write done or an open that asked to write is read by the rig and said, not held.
- I-10 (part two: the fixes of P4.3b). By reading, nothing the watch says is made from an error's text, a
  reach's key gives nothing of the path, and the bounds hold. Four small things: the look for a secret name is
  made in everything the host's watch writes and sends for the Linux feed too; the test of a program that could
  not be read holds a reach on a watched place; the watch's own home is compared by what it resolves to, on both
  systems; and it is said among what is not covered that on Linux the root of a mounted file system other than
  the first is not refused by name.

## Amendment J (the Table, 2026-12-03) - P4.4b landed

- J-0 (what was read). On GitHub's Windows, by the rig's sixth part, with the watch run by the system's own
  service: a place a policy named was said watched and shown on the endpoint's page; its entry was on the folder
  and the audit of the file system on; the place taken away with its reason and alarm, the watch asked to end,
  the entry gone and the audit as it was just before the part; the uninstall said the watch left nothing. On
  GitHub's Linux, as root in a step of its own, the same story with the kernel's own marks. One reading said and
  not held: a file opened for writing and closed with nothing written was not said written by the Windows feed.
  The first run of the fixes was red on Windows for a fault of one test's own - a stand-in removed a file it
  still held open, which Windows refuses - mended by the Table.
- J-1 (the fixes are read once more). P4.4b was not reviewed again by itself. The reviewer of the next task
  reads: the asking of a stop on both sides - who may write it, what a stale or a false one does, the bounds;
  what is said at a hard end and at an uninstall; a place watched only under the very policy in force; the value
  of a confirmation with its organisation; a label's composed form and its marks.
- J-2 (the builder's questions of P4.4b). The asking is a file in the watch's own closed home, not a named
  object of the system: confirmed, as read on GitHub's Windows. The bound of twenty-five seconds is measured
  with one place alone; with many places, and at the system's own shutdown, it is not measured, and the notice a
  service may take before shutdown is not taken. The product's children that judge are to run without writing
  bytecode beside the code they judge: carried to the next task. A released engine after this one is counted,
  until its number is ruled, as not taking a label's marks - the asking is then made once more than needed,
  never once less. The move form counts the groups offered that name places: confirmed. The rig reads the
  endpoint's page through the console's own code on the same store, not over TLS from the running console:
  confirmed, said. The Windows feed's 'written' stays as it is worded.
- J-3 (measured, and not). Not measured: how long a watch of many places takes to close on Windows; a stop at
  the system's shutdown; a real Windows 10 or 11; an AI agent's reach of a place; the cost of the pages' counts
  on a large fleet and of watching a busy place; an endpoint of 0.20.0 answering a label that holds a mark (read
  in its code, not run).
