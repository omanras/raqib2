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
