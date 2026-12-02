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
