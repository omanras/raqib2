# Raqib 2

Raqib for an organisation: an agent on every machine that watches what AI agents do there, and a console on a
server of the organisation's own where an administrator sees the fleet, sets policy and investigates.

It is built on the engine of [Raqib](https://github.com/omanras/raqib) (public): the same deterministic rules,
the same event contract, the same rule that what could not be seen is said. Raqib watches one machine for the
person who owns it; Raqib 2 does it for many machines and the people answerable for them.

By hand, from a checkout - the engine is this tree's, under engine/, and is installed nowhere (ADR-0006); the
Python is one with the `server` and `test` extras of pyproject.toml installed:

    PYTHONPATH=engine python -m raqib2.cli server init --db sqlite:///console.db --organisation "Example organisation"
    PYTHONPATH=engine python tests/seed_console.py --db sqlite:///console.db --code=CODE
    PYTHONPATH=engine python -m raqib2.cli server run --db sqlite:///console.db
    PYTHONPATH=engine python -m raqib2.cli server run --db sqlite:///console.db --listen 0.0.0.0:8443 \
        --cert server.crt --key server.key --bundles dist/raqib2-VERSION-linux-server-cp3XY-MACHINE/endpoint
    PYTHON=python tools/gate.sh [--part K/N]   # every test, or the K-th of N parts of them (ADR-0028 B-1)
    PYTHON=python tools/build.sh [--python 3.14 --fetch]
    PYTHON=python tools/build.sh --windows (--fetch | --package DIR)   # the Windows endpoint's bundle (ADR-0010)
    PYTHON=python tools/build.sh --windows-bundle dist/raqib2-VERSION-windows-agent-x64.zip   # carried (F-3)

The systems. The agent runs on Linux and Windows. The console is made for Linux alone: its bundle is built for
no other system. Run from a checkout on a system whose files have no such modes (Windows), `raqib2 server run`
says so in its first line, on the terminal and in its log: there it judges neither the mode nor the owner of its
key folder, of the keys in it or of the stores' files, so that who else on that machine can read them is not
known to it. It is not refused: the tests and a developer run it (ADR-0028 C-1).

On Windows, from the bundle unpacked, in a shell opened as an administrator (ADR-0010 C-4; its README says each
step): `install.cmd --server URL --token-file FILE [--ca FILE | --system-store]` or `install.cmd --later`, and
`uninstall.cmd [--purge]`. Or from the console (ADR-0010 Amendment F): "Add a machine", Windows, gives a script
of the command shell, raqib2-add-machine.cmd, to run there as an administrator; the server's bundle must carry the
Windows endpoint's (`--windows-bundle`), and the console's certificate name it by a DNS name (Amendment G).

Status: design. Nothing here runs yet. Start with:

- [docs/DECISIONS.md](docs/DECISIONS.md) - what the commander decided, in his order, and what is still open
- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) - the parts, how they talk, what each must never do
- [docs/ROADMAP.md](docs/ROADMAP.md) - the phases, and what each must show on real machines before it lands
- [docs/specs/PROTECTED-PATHS.md](docs/specs/PROTECTED-PATHS.md) - folders and files an AI agent must not touch
- [CLAUDE.md](CLAUDE.md) - the rules of every build session

## Protected paths, watched on Linux and Windows (ADR-0014; the engine's side, P4.1 and P4.2)

The engine's host watch reads the places to protect from `~/.raqib/host/protected.json` in its own home - `{"v": 1,
"places": [{"label": "contracts", "path": "/srv/contracts"}]}`, at most 64, each a label and a whole path - every
round; a file not of that form is a hole, said, and nothing of it is used. On Linux a helper process of the watch's
own (engine/raqib/protected.py, as root) holds fanotify marks folder by folder - never on the whole file system,
never asking to answer an open: it tells, it refuses nothing (D-1) - and each reach of a place (opened, read,
written, closed after writing, made, renamed away, renamed here, removed) becomes a line of source os, tool file, with
the place's label. The watch places
the process in an agent's tree by its own record of processes: an agent's reach is `PROTECTED-PATH` (high) on that
tree; one it could not place, after a round's wait, is `PROTECTED-PATH-UNPLACED` (medium); a reach by nobody's
agent is not kept. A place that is a link or leads through one, is not there, is on a share, passes the bound of
folders, whose mark is refused or lost, or whose events were lost, is NOT protected, said by its label.

On Windows (engine/raqib/winprotected.py, P4.2 to P4.2d) the same file - each path a whole path of Windows - and the
same lines, placing and rules. At each round the watch only looks at a place - its identity and its audit list -
through a handle that asks no right the system weighs against another program's open, so it refuses nobody. Only
while it sets its entry on a place, and while it takes it back, does it hold the place by one handle that follows no
link and lets nobody rename or remove it (it asks to read the place's data, so that the system weighs its sharing at
all), the list read again, set and read back through it and the path held to the handle's identity before it
believes it: for that moment another program's open of the place - one that does not share reading, a rename, a
removal - may be refused by the system. That is the one such moment, and the watch says so each time it holds a
place. It turns the audit policy's subcategory "File System" on where a place is protected and it is off (its
success alone), remembers in its own state that it did, and turns it off again only in that run and only where every
reading since showed what it set; a claim left by a watch that ended without undoing is never undone, but kept and
said at each start. It sets ONE audit entry of its own on each place (everybody, success, read, write, append,
delete and delete of what is inside, inherited) and touches no other entry, and no access list at all; taking it
back, it leaves the list's mark of protection as it found it, and a place that had no list with none, each read
back; what it cannot take back is kept, said and tried again, and a list is set back at a later trying only where it
is still as the watch left it - changed by another meanwhile, it is left as it is, and said. A place is watched only
once the Security log has been read past a mark taken before its entry was set; the log is read each round
(wevtutil, a bounded wait), and an event that names no place is read no further. A place that is a drive's root, on
a share or a substituted drive, a link or reached through one, not there, past the bound of what may be inside it,
or whose list it cannot leave as it was, is NOT protected; the audit turned off by another, the entry removed by
another, the log turned over, cleared, full or not read, each is said by the label. The privilege to manage auditing
is the service's and an elevated administrator's: elsewhere every place is NOT protected, said. Not yet: macOS
(D-18). P4.2's rig read every act
told on GitHub's Windows, P4.2b's the list set through the held handle reach what is inside, P4.2c's the hold refuse
a rename of the place itself and the place left as it was found; what P4.2d changed (a round's look that refuses
nobody, the hold at a setting and a taking back alone) is read by the rig's fifth part there again, and until that
run is read it is not measured.

## The policy's protected places, and the names kept on the machine (ADR-0014 Amendments E and G, P4.3, P4.3b)

A group's policy may name protected places beside its rules: `"places": [{"label": "contracts", "system": "linux",
"path": "/srv/contracts", "names_leave": false}]` - for each a label, the system it is of (linux or windows), its whole
path of that system, and whether the names inside it may leave the machine (false where not said). Each system's
places are judged by the engine's own judging of its file of places, on the console and again on the endpoint, alike
on any system: a label of letters and digits of any script, spaces, hyphens, underscores and full stops (what is a
letter, a mark or a digit is read in each side's own tables of the Unicode standard, those of the Python it runs on:
a letter newer than an endpoint's tables is refused there, and the console shows the policy as refused by it; the
characters that show nothing by themselves are the engine's own list, alike on both sides - ADR-0015 D-12); a whole path
of that system by that system's rules (no `~`, nothing relative), its bytes UTF-8 strictly; no label and no path
twice; at most 64 of each system, and all of one system's together no more than the watch's file of places and the
one line its helper is handed take (the bounds read from the engine). What may not be named is refused there too: a
file system's root (`/`, a drive's root, a share's root), on Linux the kernel's own trees (`/proc`, `/sys`, `/dev`)
and what is in them, on Windows a drive's `\Windows` folder and what is in it. A place the engine refuses refuses the
policy whole. The policy's word covers its places: a change of a place is a new policy. A document that names no
place holds no `places` key, so every policy kept before keeps its bytes and its word. An agent before 0.19.0+r2.4
refuses a policy that names a place: the whole of it, its rules with it, as a key its form does not know, and the
refusal stands - a fleet of mixed agents takes such a policy only on those of this number and after.

The endpoint hands the places of its own system to its engine's watch in the same taking as the rules: the judging's
child writes the engine's file of places (`.raqib/host/protected.json` in the engine's home, every `names_leave`
said; no place: an empty list) in the staged folder, the agent's own and closed, and the placing - the journal that
never lets a watch start on half a policy - puts it in place in one step before the watch is started again. Places of
another system are passed over, counted in the record's line and in every beat. A return to the catalog writes an
empty list: no place is watched under rules the endpoint does not hold. The agent holds the watch's file of places to
what it placed at each start of a watch, not between: a file changed by another while a watch runs is read by that
watch at once, and is called changed by another, and brought to the catalog, at the next start (meanwhile each beat
says the policy's places as the watch says them). A place that holds the watch's own home, or lies in it, is NOT
protected, said: the watch's own files would be its reaches. Each beat says each place by its label, as the engine
that runs says it - watched, or NOT protected with the watch's own reason; one the watch does not say is NOT
protected, said so - bounded (64 places, a reason cut at 200 bytes and marked); where the beat must be cut, the places
are cut after the rules off and the refusal's reason, and before the identity and the gaps, only while the beat is
past its bound, the cut said and the lines it pushes out of what the endpoint cannot see counted. The console keeps
what each endpoint last said of its places (the store's fifth schema, a table beside what it said of its policy), per
endpoint, for the pages of P4.4; an agent of 0.19.0 says none of it and is shown as not having said, and a console of
0.19.0 reads this agent's beat as before (the fields it adds are ones it does not read).

What watching costs, not measured: on Linux every open of a busy place reaches the watch's helper, which runs as the
service, and a folder of many folders is many marks; on Windows each reach of a place is an event of the Security
log, which fills, and turns over, the sooner - a busy place can cost the organisation's own records there. None of it
is measured on a real machine; protect a place that agents should not touch, not one in daily use.

Where the names inside a place may not leave, the engine's line of a reach holds the label, what was done and file or
folder - and no path, nor anything made from it (no digest, no length, no last part): `input_meta.names` says it
stays on the machine; the line's own key (its act) is made from its place in its tree's record, so one reach is one
act; where the program that reached lies inside the place, or where that is not known, its name is held back from the
line and from a finding's words too, said as kept. Nothing the watch says - a place's reason, a hole, its state, a
line - is made from an error's own text, on either system: only from its kind (an errno's name, a system's code),
since an error's text can hold the path it failed on. Both rules fire on such a line by its label, so what is sent,
counted and chained is the very line that was written. The whole reach, with its path, is kept in a record of the
watch's own on the machine, `protected-reaches.jsonl` in its home (one line a reach, naming the line written of it;
appended, a line a failed write cut short ended before the next; bounded at 8 MiB and turned over once into `.1`; on
Linux made 0600 and not written to where it is a link, another's, or open to others; on Windows judged as the watch's
file of places is - its owner and its list - and held to what was opened; each refusal said, by the label), for the
person and for whoever examines the machine: never sent, never in a line, the inventory, the state or a round's
record. PERSIST-AUTOSTART, the rule of a file made in a Startup folder, passes over a line whose names are kept and
says nothing of it: a Startup folder inside such a place is not judged by it. What keeping names does not cover: on
Windows, where Sysmon gives its own lines of a file made, those lines hold their path as they did. Where the policy
says the names may leave, the line holds the path as before.

## Protected places on the console (ADR-0014 Amendment E-5, P4.4, and what B-0, C-9, G-5 and H-0 carried; Amendment I, P4.4b)

A group's page lists its policy's places - label, system, whole path, and whether the names inside stay on the
machine - and its administrator adds one (its names kept unless said), changes one (its path, or its names) or takes
one away, each a guarded act (the password again, the code where the second factor is on) that makes the group's
next policy, judged whole by the engine before anything is kept, and a line in the record with what was added,
changed and taken away. Taking a place away, changing its path (the watch of the old path ends: I-3), or letting the
names inside it leave where they were kept, asks a reason and its finding leaves by the output with an alarm, as
turning a rule off does (a way back or a copy that does it too). A label is not changed in place: the page says to
add the place anew under its new label first and then take the old one away, since the other way round leaves a
moment in which neither is watched. Before a group's first place the page says, in words of its own before any act,
how many of the group's endpoints have not said their places - an agent before 0.20.0 says nothing of them and
refuses the whole of a policy that names a place, its rules with it - and, where there are any, the act is refused in
words that say so, with a value made from the act, its count, the organisation and the session: it is done only
when that value comes back with it, once (as the Installation page's confirmation). A way back or a copy that brings
the group its first place asks the same. The move's form of an endpoint that does not say its places says how many
of the groups offered name places. The page says, near its form, what watched means and does not (it tells, it does
not prevent; a copy made before is outside it; asked and blocked are not built), what still leaves where the names
are kept, what watching costs (not measured), and, for Windows, what follows.

A label is letters and digits of any script, spaces, hyphens, underscores and full stops, with at most a run of four
marks that join a letter (Unicode's combining marks) directly after a letter, and none of the marks that show
nothing (the selectors of a variant, the joiner of graphemes): I-6. It is held in its composed form (Unicode NFC):
the console composes what is typed, and the engine's judging refuses a label that is not composed, on the console
and on the endpoint alike, so nothing is changed silently on an endpoint. Before a label that holds a mark is kept,
the page counts the group's endpoints whose engine is before 0.19.0+r2.5, or not known to be of it or after - each
refuses the whole of such a policy - and asks in words, with the same value, where there are any.

An endpoint's page shows each place it said, by its label - watched, or NOT protected with its reason - and each place
its group's policy names for its own system that it does not say watched, as not watched there: from what it said,
never from what the console sent. A place is shown and counted watched only where the endpoint says it holds the
very policy in force and says the place watched (I-4); one that holds another policy, or refused the policy in
force, is shown not watched there for each such place, with that as the reason. An endpoint that said a system no
place can be named for (macOS: D-18) is shown by the system it said, its group's places passed over, and counted
apart, never among those with a place not watched (I-5); one that never said its system is shown so, and one that
never said its places is shown so. The fleet's page and a group's list of endpoints count the endpoints with a place
not watched; the counts are read from what each endpoint said at each view of the page, said there as not measured on
a large fleet. A finding of PROTECTED-PATH or PROTECTED-PATH-UNPLACED is shown with its place's label only where the
label passes the engine's judging; otherwise it is said as a place whose label could not be believed. Every label,
reason and path goes through the pages' escaping.

What was done is said in one vocabulary for both systems (C-9): opened, read (of a folder its listing), written (an
append is a write), closed after writing, made, removed, renamed away, renamed here; where a system cannot tell two
apart it says that as one - on Windows a removal and a rename are "removed or renamed away", and of a folder the event
names "a file made or renamed into it", "a folder made or renamed into it", "an entry removed or renamed out of it".
Whether Windows' "written" is a write done or an open that asked to write is read by the rig's fifth part (a file
opened for writing and closed with nothing written) and said, not held. The engine is 0.19.0+r2.5.

An endpoint whose engine's folder is not its service's own, or is open to others, says that the rules in force are not
its policy's in words and a field of its own (`not_policy`), which open truly, and the console makes of it an alarm of
its own kind ("rules not the policy's"), once each time it is said - whether or not a beat cut its words: once is
judged on the cut form; the same saying is kept in the beat's refusal in the words a console of 0.20.0 reads as rules
changed by another, so that such a console still raises its alarm, and this console reads that copy of an agent of
0.20.0 as the same saying. The Installation page lists the trusts kept, each with what it stood on and since when,
the trust handed to new machines now marked in words of its own, and lets one go by a guarded act, recorded, that
asks the confirmation setting a trust asks, with the count of endpoints (I-7): the endpoints enrolled under it are no
longer counted when a new certificate is judged; never the trust handed now, nor the last one kept.

At every stop of the endpoint's watch - a policy taken, a restart, the service's Stop, an upgrade, an uninstall
(`--purge` among them) - the service first asks the watch to end (I-2): a file in the watch's own home, the service's
closed state, naming the watch's process number, which the engine's watch looks at every half second between its
ticks (no console, no new right, no other user's to write); on Linux and macOS SIGTERM is sent beside it, as before. A
file there that names another process, or is not of its form, is removed at the watch's start and said. The watch
then closes its feeds as at a person's interrupt: on Windows it takes its entry back from each place and puts the
audit of the file system back where that run turned it on. The service waits 25 s for that. Only past that bound is
the watch ended hard - on Windows by the system's hard end (TerminateProcess, ADR-0010 C-5, now the last resort), on
Linux by SIGKILL - said in a line and as a hole with what it may leave: on Windows each place whose entry may be left,
and that the audit may be left on (the next watch takes back an entry it no longer names, never the audit: C-3); on
Linux the places' marks are the helper's own and end with it (read, not measured). On Windows the whole of a Stop
stays within the 60 s the service tells the system: the asking 25 s, the hard end seen within 20 s, the sender's last
pass 10 s - 55 s. An uninstall asks the same before anything is removed, and says each place whose entry may be left
and that the audit may be left on, where the watch did not close.

Measured on Linux by a test of its own (tests/test_whole_watch.py, I-1) with a real console on loopback and the real
service with the engine's real watch, as root: a place named on the group's page is taken, watched by fanotify, said
and shown, then taken away and said no more, the watch asked to end and ended within the bound. It holds no skip:
the gate collects it as root on Linux alone and says so where it cannot, and the workflow runs it as root in a step of
its own. It was run as root on the builder's machine (Linux, kernel 6.18), in the tree and in a copy of the tree owned
by another user. On GitHub's Windows the rig's sixth part reads the same as the system's own service (LocalSystem) -
the endpoint's page itself, and the folder's entry and the audit on every way out, the audit as it was just before
the part; until that run is read it is not measured, and no machine of the field has run it. Read in the code, not
measured: on Linux the root of a file system mounted other than the first is not refused by name as `/` is - it is
taken as a place, and the bound of folders marked usually leaves it NOT protected, said by its label (I-10).

## The person is told: the notice and the status app (ADR-0015, P4.5)

The person at a machine is told of each finding of an AI agent's tree that is theirs - the founding order's "a status
the end user can see" (D-6). O-6 is not settled: its careful side is built, under D-17, and is the commander's to
overrule.

- **Whose a tree is** (decision 1). The engine (0.19.0+r2.7) reads, once, the owner of each tree's first process by the
  system's own word - on Linux the real user id in `/proc/PID/status`, on Windows the identifier of the user of the
  process's token - believed only where the process read is the very one the tree is keyed by (its start). A tree of
  one of the system's own accounts (Linux: below `UID_MIN` of `/etc/login.defs`, 1000 where it says none, `nobody`,
  systemd's dynamic users; Windows: every identifier but an account of a machine, a domain or a directory in the
  cloud), or whose owner could not be read, has no person. The owner is the real number, so a tree run as root - an
  agent run under `sudo` among them - has no person: its findings are told to nobody and counted. It is kept in the
  watch's own closed home alone (`owners.json`, at most 4096 trees, the oldest left out first: a later finding of a
  tree left out is told to nobody and counted): it is in no event, no beat, no line that leaves, and no log; the
  engine's own tests hold it.
- **What a person is shown** (decision 2). A group's page sets it - a guarded act: the level (every finding, high
  alone, none) and whether a reach of a protected place is always shown. The default is every finding, and always; the
  policy's document holds the key `notices` only where the setting is not the default. Showing less is a hole: it asks
  a reason, is a line of the record with who chose it, and its finding carries an alarm. It holds at once: a notice
  kept on a machine that the new setting would not show is no longer given, and what a person was already shown stays
  shown. An agent of 0.21.0 or before
  refuses the whole of a policy that holds the key: before a group's first setting that is not the default, the page
  counts its endpoints that have not said what they told their people, and asks in words.
- **A notice** (decision 3): its number, when, the level, the rule's id and its own short words (the engine's
  catalog's title), the agent as the engine names it, and a place by its label alone - never a path, a command, a
  destination or a name inside a place; a place's label is believed only from the watch's own feed of reaches, else it
  is said as a place whose label could not be believed. The endpoint's service makes them from the engine's own event
  file and its file of owners, and keeps at most 100 for a person, in memory alone; each person's notices are numbered
  on their own, from one, so that no answer tells a person how many another had, or when. Findings a watch still
  running wrote before the service first looked are counted as such, never made into notices.
- **The road** (decisions 4, 5). On Linux a socket, `/run/raqib2/notices.sock`, in a folder of root's own that no other
  can write; on Windows a named pipe, `\\.\pipe\raqib2-notices`, made as its first instance, owned by the system's
  account, its list letting signed-in users read and write it and no more, callers from the network refused. Who calls
  is the system's word alone (the kernel's `SO_PEERCRED`; the caller's token), and each caller is answered with the
  notices of its own trees. What is read is one line of two requests, `state` and `notices N`, at most 64 bytes;
  anything else is closed unanswered and counted, and so is a caller that leaves before it is taken (one instance of
  ours always stands). At most 8 callers at once, 5 seconds each, 64 KiB an answer. The
  state says to anyone that the service runs, since when and when it last looked; under a policy that shows nothing
  it says one fixed line - "what is found on this machine is not shown here" - and nothing of findings or of the
  policy. There is no hidden mode. The road refuses, delays and blocks nothing of another program's; a fault in it
  never ends the watch or the sending, is said as a hole in every beat, and the road is opened again every minute.
- **The app** (decision 6): `raqib2 status` (on Windows, `python\python.exe app status` from the installed folder), run
  as the person, with no right. Before it believes a word it checks by the system's word that the other end is the
  system's: on Linux the folder's and the socket's owner (root) and that no other can write the folder, and the
  listening end's own account (root); on Windows the pipe's owner (the system). Once, it prints the state and what is
  new, and ends 0 answered, 1 not answered, 3 not believed - a service that does not answer is never said as
  "nothing found"; a service started again is said, with that earlier notices are not kept. With `--keep` it looks
  every 5 seconds and hands each new notice to the system's own notifier through the engine's - each on its own, none
  folded into another - says in a line any it did not show and where the session has none, and closes it at its end.
  It keeps the number it read up to in `~/.raqib2/notices-read.json`.
- **Left, and said** (T-10): a program of the same user - an AI agent among them - can drive the app, change the
  number it read up to, or hide a notice; any program in a session can show a window that looks like ours. The
  finding is on the endpoint's record and on the server first, whatever the app shows.
- **What the console is told** (decision 7): counts alone, in the beat - notices made for a person, findings not shown
  by the policy's word, findings told to nobody for no person known, and findings passed over before the service
  first looked - and what the road counted (answered, refused, turned away, past their seconds, gone, ended by a
  fault), shown on the endpoint's page, the nobody line a line of its own. No count raises an alarm: any person of the
  machine can make them. A caller's thread ended by a fault of the service's own is said in every beat as a hole. No
  account's number or identifier leaves the machine.
- **The judging children** (decision 8): the console's and the endpoint's children that judge a policy, the engine's
  watch the service starts and the engine's own helpers write no bytecode beside the code they judge (`-B`).
- **The watch's helpers after every end** (P4.5b; P4.6, ADR-0015 C-2; P4.6b, D-1, D-2): on Linux the watch leads a
  group of its own; after every end of it - asked and ended, ended by itself, ended hard, or found ended as a policy is
  taken - its own helpers left in that group (which hold the protected places' marks) are looked for, ended with it,
  and said. Only while the watch's own number is still held - ended and not yet reaped, which the service learns
  without reaping it - so that its number cannot have been given to another program; where that cannot be known (it
  was reaped first) nothing is ended, and that is said. Measured as root: two were left at the instant of a hard end,
  and both were ended; after the watch's own end (its process alone ended from outside) its helpers were left in its
  group, and were ended. Off Linux the group is not read, and that is said.
- **A road that failed** (P4.6, C-2; P4.6b, D-7): a road that failed for a reason other than a caller gone is tried
  again at each tick while the callers' instances it held drain (within 10 seconds of its failure, its callers' own
  bound), then every minute as before. What its callers count while it drains is read with the rest and taken in full
  once it has drained. What the road counts, alike on both systems: slow - a caller that took too long, and nothing
  else; gone - a caller that left before it was taken or while it was answered; a fault - one of the service's own,
  in its answer or in the system's word of who called - counted with its kind and said as a hole. One place they
  differ (ADR-0016 A-11, P4.6b G-7): a caller that leaves before its request is whole is counted refused on Windows,
  where its leaving reads as the end of what it sent, and gone on Linux, where its end of the connection is reset.
  At most 8 failed roads are followed while they drain; past it the oldest is let go - what it counted until then
  carried - and the service says that a road did not drain (G-5).
- **The reaches' rules on the watch's own feed alone** (P4.6, C-1; P4.6b, D-8, D-9): in the host's watch - the one road
  the service runs - the rules of a protected place's reach (PROTECTED-PATH, PROTECTED-PATH-UNPLACED) judge only the
  watch's own feed of reaches. A line of a tree's other feeds - an attached hooks trace (a file a person's own program
  may write), an os follow's file or the host's record of a tree (both written by the watch in its own closed home) -
  that holds what those rules match is not judged by them: it is counted, and said in a note of its own with the count
  and nothing of the line (and in the report's protected places section), never a finding of a reach; what is kept of
  each feed and tree for it is bounded, the rest counted in one sum and one note. Under the service, which attaches no
  hooks, no feed a person writes is judged at all, and the count stays nothing; it leaves in the beat as a count
  (`watch_counts`), with no alarm, and so does an asking of a stop that stays (its repeats, also in the watch's state
  and its last note). Whether such a line should be a finding of its own kind is not ruled: it is not judged. Not
  covered, and not built here: the engine's other roads - a project's watch, a trace judged by hand - still judge
  those rules on what they are given; and under `--attach-hooks` an act's key and the depth of a copy are still read
  from a line of any feed, so a line of a person's own trace could join a real act of another tree.
- **The start at sign-in** (P4.6, C-3). The agent's install writes one entry that starts `raqib2 status --keep` as the
  person at sign-in, and says it; its uninstall takes it away and says so, or that it was not there; `--no-autostart`
  leaves it out (on Linux it also takes away one an earlier install of ours wrote). On Linux a desktop entry in the
  system's own autostart folder, `/etc/xdg/autostart/raqib2-status.desktop` (0644, root's, in a folder no other can
  write), run by a desktop that reads that folder; an entry of that name that is not ours is never touched, and it, or
  a folder that others may write, leaves the entry out - said in a line of its own - and the watch is installed all
  the same (D-4). On Windows one value,
  `Raqib2Status`, under the machine's own Run key (`HKEY_LOCAL_MACHINE\SOFTWARE\Microsoft\Windows\CurrentVersion\Run`),
  a text whose command is whole and quoted: the installed interpreter without a console window and the installed app,
  `"...\python\pythonw.exe" "...\app" status --keep`; one of that name there before, or a bundle without that
  interpreter, is refused before anything is made, and a value there before is never replaced; an undo takes away
  only what its own run wrote; the uninstall takes away only a value whose command is its own, and reads it again. A
  person can end the command; nothing brings it back before the next sign-in, and it says so as it ends. On Linux a
  person may also keep a desktop's entry of their own that hides ours: what a person's session starts is the person's
  (T-10). On Windows the uninstall refuses while a process of ours runs, and names a person's status command among
  them; it says that the service is left stopped and the value gone, and that the person ends the command from its
  icon's menu, or signs out, before the uninstall is run again. The uninstall ends nothing in a person's session.
  From the console later (D-20).
- **The icon** (P4.6, C-4). On Windows the kept command shows the engine's own tray icon where the session has one: its
  tip says the state in a line; its menu shows the state, the last 5 notices and an item that ends the command. Under a
  policy that shows none the icon is there and says the one fixed line - there is no hidden mode. Where the session
  gives no tray the command goes on without one and says so. On Linux there is no icon in this number: no one way
  serves the desktops, and the command says so. The tip says first the latest of: not answered, not believed, no
  notifier of the system's (D-3); the menu says the kind of the other end alone - another account - never an
  identifier (D-5). Under a policy that shows none the menu holds the one fixed line alone, whatever it held before;
  what a person was shown is not taken back from the system's own notifier, and that is all "stays shown" means. A
  lowering tells nothing again: the command reads from the first only where the service started again or says that
  this person's numbers began again; a person whose kept notices were let go by the service's bound of people is told
  so, with the count, at the next answer that reaches them: the count is kept until an answer that holds it was sent
  whole (G-4). Such counts are kept for at most 4096 people; past that the oldest are dropped, and those people are
  not told (D-6). Started at sign-in on Windows it has no console: it keeps its own lines
  - the last 200, each a line of at most 300 characters, nothing it would not say anyway, anything like a path or an
  account's identifier said as such - in one file of the person's own folder, `~/.raqib2/status-said.txt`. The folder
  and the file are made as 0700 and 0600, which Windows does not apply: there they have what the person's own folder
  gives what is made in it, there is no refusal of a link at the file's opening, and a `.raqib2` folder made before
  is not narrowed; each line holds at most 300 characters and its time (A-11, P4.6b G-3; not measured on Windows).
  Left, and said (T-10): any program of that user can read or change that file.
- **On Linux, the unit gives the folder.** The agent's unit is hardened with `ProtectSystem=strict`, which leaves `/run`
  read-only; it gives the service `/run/raqib2` (`RuntimeDirectory=raqib2`, mode 0755, root's), where the socket is
  made. Where the folder cannot be had, the service says in every beat that the road to the person is not open.
- **Measured, and not** (decision 9). On Linux, by the tests as root: the socket in a folder of root's own, callers of
  other numbers each answered with its own notices alone, the app's check refusing a folder another owns and a
  listening end of another account, and the owner of a real process read from `/proc`. On GitHub's Windows, by the
  rig's seventh part, with the service run by the system: the pipe, its owner as the app reads it, the state, and a
  notice of a stand-in tree of the runner's own; then a caller that opens the pipe and leaves, and the pipe's own list
  as the system says it. P4.6 (C-5): on Linux, by the installers' tests as root, the entry written by the install and
  taken away by the uninstall, and the entry's own command run from the installed venv for its help; the watch's
  helpers looked for after its own end and after an asked end, while its number is held. On GitHub's Windows, by the
  rig's second part (not run yet: GitHub is not running, D-0): the Run value as the system holds it - whole, quoted, a
  text - its own command run once as the runner for its help and its end read, and the value gone after the
  uninstall. Not measured: that a person who is no administrator cannot make an instance of the pipe (the runner is an
  administrator); a second person on Windows; a notice seen on a real desktop of either system; a machine with many
  people signed in; a real sign-in on either system (that the entry or the value starts the command and, on Windows,
  its icon); the icon seen; which desktops of Linux read the system's autostart folder; what a person can do about the
  machine's Run value.

## Signing in (ADR-0008)

Each organisation has a short sign-in suffix of its own - small letters, digits and hyphens, one in the
installation - given at `server init --suffix SUFFIX` (made from its name where none is given) and shown to its
administrators on the Accounts page. A person signs in as `name@suffix` with the password, and nothing else is
asked; where the installation holds one organisation alone, the bare `name` is taken too. A suffix not known, a
name not known and a password not right get one answer at one cost. Since ADR-0022 the sign-in page asks the name
first, in every installation: `Continue` leads to the organisation's own provider where its single sign-on is on,
and otherwise to the password page (`/sign-in/local`, the same in every installation), the name carried.

A provider's installation is made by `server init --provider`, which prints a second one-time code beside the
organisation's: on the first-run page it makes the provider's first operator, who belongs to no organisation and
signs in as `name@provider`. An operator's second factor is asked from the first sign-in. The operators' page,
`/provider`, shows every customer - its name, its suffix, its endpoints, how many are silent, the alarms it holds -
read customer by customer, a page at a time, with a search by name. There an operator adds a customer (its name,
its suffix, and a one-time code for its first administrator, given on the first-run page), adds an operator, and
enters a customer: as an auditor by choosing it, or as an administrator by its own password, its code and a
reason. Each entry and each leaving is in that customer's own record, and every page says so while entered.
`install-server.sh` takes `--suffix SUFFIX` and `--provider` and passes them to `server init`; a store made
already keeps what it was made with, and init says so.

The second factor (RFC 6238, the standard library alone) is turned on from the console's "Second factor" page: a
key shown once, as text and as the `otpauth://` address an authenticator takes, confirmed by a code before it
counts, then ten spare codes for one use each, kept as digests. An organisation's administrator may require it of
every account (Accounts page). With it on, signing in asks its code on a page of its own, and adding an account,
making an enrolment token and the operators' acts ask it beside the password again. Not measured with a real
authenticator app: the codes are held to RFC 6238's own test vector in the tests.

The seed, for a look at the pages: `server init --provider ...`, then `tests/seed_console.py --db URL --code=CODE
--provider-code=SECOND`; it prints what to type to sign in.

### Recovery, keys and records (ADR-0008 Amendment A)

- The second factors' keys are sealed with a key of the server's own, outside the database:
  `raqib2 server factor-key --make FILE` makes it (0600; never written again), `server run --factor-key FILE` is
  given it, and `install-server.sh` makes it at `/etc/raqib2/factor.key` (0600, the service's user's alone),
  apart from the state, and names it in the unit; an older install's key found in the state is copied there
  first, checked, and the state's copy removed last, once the unit names the new place. A key that is not a regular
  file, not the service's user's, or two keys that differ, are refused: no key is made over factors already sealed.
  `uninstall.sh server` leaves it with the state, and `--purge` removes it. It
  is in no copy of the store: keep it with the organisation's backups of the database, or every second factor is lost
  with it. A console given none says that no second factor can be turned on.
- Turning a factor on asks the password again; turning it off asks the password and a code (or a spare code). An
  administrator resets another account's factor on the Accounts page; an operator removes another operator, or resets
  its factor, on the master page - never the last operator. For one locked out with nobody above,
  `raqib2 server factor-reset --db URL (--operator NAME | --account NAME)` is the server's own command, written in the
  record as such; `raqib2 server operator-code --db URL` makes a first operator's code where a provider has none.
- A new operator comes by a one-time code another operator makes, and chooses its own name and password on the
  first-run page. A customer's first administrator's code is good for seven days; the master page shows whether it was
  taken, and an operator withdraws it or makes another. `/first-run` answers the same in every installation.
- The installation keeps a chained record of its own - operators' sign-ins and sign-outs, operators made and removed,
  factors turned on, off and reset, customers and codes, the server's own commands - read by operators at
  `/provider/record`. A customer's record says when an account's password was right and its code was not.

## The accounts in full (ADR-0024, P11.1)

Three acts, on the console, each in the organisation's own store and in one write:

- **One's own password.** A person changes its own password at `/password`, a page every seated account that holds
  a password (its way local or break-glass) reaches from every page's places. It asks the password now (and the code
  where the second factor is on), counted and slowed as a sign-in is, and the new one twice, under a new account's
  rules; the new one may not be the old one. One write: a new salt, the digest and how it was made, every other
  session of the account ended (the one that asked is kept), and one line of the record that names the account and
  holds neither password. An account that comes by the provider holds no password anyone knows: the page says so and
  changes nothing. A provider's operator's own password is not changed there.
- **A role changed.** An administrator changes another account's role on the Accounts page (a guarded act, its own
  entry of the roles' table). One write: the role, every session of the account ended (a role lowered holds at once;
  a role raised begins at a new sign-in), and one line of the record with the role before and after. Refused, each in
  its own words, with nothing written: one's own account; an account that comes by the provider (where a roles claim
  is named on the Settings page, its role follows the role table at each of its sign-ins; where none is named, the
  way is to remove the account and make it again - ADR-0024 A-8); a change that would leave the organisation no
  administrator that holds a password (A-4); a change ADR-0022's rule of a break-glass administrator refuses. The same
  role is said, and nothing is written.
- **An account removed.** An administrator removes another account on the Accounts page (a guarded act, its own entry
  of the roles' table), its name typed again. One write, all or none: its sessions ended; its row, with its digest,
  its second factor and its spare codes; its way, its break-glass mark and its tie to the provider; the enrolment
  tokens it made that are not used up, withdrawn; the reading tokens it made that are live, ended - unless the
  administrator takes the form's box off, and then how many stay live is in the answer and in the record's line; and
  one line of the record with who removed it, its name, its role, its way and those counts, and each reading token
  it ended named by the name and id its page shows, never its value (A-7). The record's lines are
  never removed, and its name stays wherever it stands as text (who made a case, a note, an export, a token, an
  account); collections it asked and cases it made stay, the organisation's. Refused, each in its own words, with
  nothing written: one's own account; a name typed again that is not the same; a removal that would leave no
  administrator that holds a password (A-4), or no break-glass administrator while single sign-on is on. The name may
  be made again: a new account
  with a new salt, no second factor and no tie to a provider; the record holds the removal and the making. A person
  who comes by the provider to an account removed finds no account, as for one never made.

A session of an account removed, or of one whose role changed, is no session at its next request. An operator entered
as an administrator does these acts as it does the others, under its own name in the record. Two acts on one account
truly at once are not designed for beyond the organisation's lock: each act reads the account under that lock before
it writes, and one that finds it gone is refused as not held.

Made stricter after the review (ADR-0024 Amendment A, P11.2). The administrator that must be left is one that holds
a password (its way local or break-glass): an organisation left with administrators of the provider alone, single
sign-on off, would have no one who can sign in, so both acts refuse that in the words of the last administrator
(A-4). The provider's own sign-in road is held by ADR-0022's rule that while single sign-on is on a break-glass
administrator is always left: a sign-in through the provider that would lower the one administrator left is refused
(A-5). A sign-in rests on what it checked: the session's making reads again, under the organisation's lock, the
digest the password was checked against (on the provider's road, the account's tie to that provider), and where it
no longer stands the sign-in is refused in the one words every refused sign-in has - so a password changed, or an
account removed and its name made again, between the check and the session, seats no one (A-6). The two acts judge
the posted name's form (empty, or longer than 200 bytes) before the store is called, and an error of the store's
write is answered in words, never the fault page, its kind alone in the journal (A-1). The refusals that read
nothing of the store - one's own account, the name typed again not the same, a role that is none of the three, a
name of no form - are judged before the guard: no password is counted, no code or spare code is spent and no fresh
mark is used on them; the refusals that read the store (not held, by the provider, the last administrator,
break-glass) stay behind the guard, and what the guard writes there stands (A-2). A refused removal or lowering
leaves the session aimed at and its fresh mark as they were (A-3).

Made stricter again (ADR-0024 Amendment B, P12.2). The reading again of A-6 is an operator's as an account's: an
operator removed, or removed and its name made again, between the check and the session is refused in the one words
(B-2); so is a code given for a pending session that ended before it - a password changed, a role changed, an account
or an operator removed, its five minutes over. The session's making reads again, in the same write, whether that way
of signing in is still allowed to that account (B-3): by a password, that the account does not come by the provider,
and while single sign-on is on that it is a break-glass one; by the provider, that single sign-on is on with that
issuer; and that no second factor was turned on since, which its session would have passed over. When the code makes
the session whole, its way is read again too. On the provider's road a sign-in refused writes on no account (B-1): the
first binding and the role of the claims are written in the session's own write, after what the sign-in rests on is
read again (a first one's: C-1, below), or not at all; claims that give no role end the account's sessions only where
its tie still stands, and bind nothing. Where the store itself failed at the change of a role or at a removal - not a
refusal - the words say so, and that the accounts' page and the record show whether it was done (B-4); a refusal still
says that nothing was changed.

Made stricter once more (ADR-0024 Amendment C, P12.3). A first sign-in through the provider has no tie yet: it rests
on the account that waits, kept under that person's name at the provider. The session's making reads that again in its
write - the account still comes by the provider, is bound to no one and is kept under that same name - and where it is
not (removed, and its name made again for another person or as a local account) the sign-in is refused in the one
words and nothing is written; the ending of sessions for claims of no role reads the same (C-1). The binding, the
role, the session, the alarm of an administrator's first binding and the sign-in's line of the record are one write,
all or none; what follows it - the browser's earlier session ended, the sign-in's counts taken back - cannot refuse
it: where a step fails (an earlier session of an organisation whose store is not served) the journal says so, naming
no customer, and the sign-in stands (C-2). A line of a role changed by the provider's claims holds the role before as
its own write found it (C-3). A code given for an account or an operator removed since its pending session was read is
answered in the one words of a refused sign-in: a code that was not judged is no wrong code, and is no line of one
(C-4). Where the store fails at the commit of a write itself, it is not known whether the write was taken: the store's
words, the journal's line of a failed change of a role or removal, and the pages' answers to an act say that and where
to look, never that nothing was changed (C-5); a write refused before its commit still says so, which is true of it. A
sign-in refused writes on no account but the person's own, and on that only after its tie is read: claims that give no
role end that person's own sessions (C-6).

Where a write's answer is lost or a later write fails (ADR-0024 Amendment D, P12.4). By a password as through the
provider, the sign-in's line, and a break-glass sign-in's line and alarm, are written in the session's own write -
with a second factor, the line in the write that makes the session whole once its code is given - so that no session
stands without its line and no alarm is lost by a later write; a count that cannot be passed after it refuses nothing,
and is said in the journal (D-6). The alarm of an administrator's first binding is raised too where the claims of that
same sign-in make the account an administrator (D-7). Where the one write of a sign-in through the provider is not
answered, the person is refused in the one words and the journal says so by the kind of the failure, naming no
customer: an account bound, its alarm and a line of a sign-in for which the browser was given no session may then
stand, and the next sign-in finds it (D-5). On a fresh sign-in's road a store that fails is said as the store's
failure, or as not known where the commit was not answered, and in the journal by its kind - never as "no role", which
is said, and chained, of claims that give none and of the break-glass rule alone (D-8). The first administrator's
making and the closing of its one-time code are two writes, of two stores, in that order: where the making is not
answered the page says that it is not known and that signing in shows it, and wherever the customer's store is found
to hold an account the code is closed (below, E-1). An operator's making, its code's closing and its line are one
write (D-1). An act of the Installation
page is done before its line is written: where that line's write is not known to be taken, the page says that the act
may have been done, that it shows what is in force now, and that the record may hold no line of it (D-2). At the
machine, a detach or an attach whose row's write was not answered says, in both records and on the terminal, that it
is not known whether the row changed; `raqib2 server stores` shows it (D-3). A console that holds no key for the
second factor judges no code but a spare one, which needs none: no line of a wrong code is written for the others, and
the journal says it once for the life of the console (D-4). A second factor whose confirming was not answered may be
on, its spare codes not shown: it is turned off and on again, or an administrator resets it (D-9). Left as it is: a
code refused once to its rightful person where the second factor changed between its judging and its taking (D-10).

What that review left (ADR-0024 Amendment E, P13.2). The first run: a making that was answered can leave its code open,
where the directory fails just after it. The journal says so at once, and nobody has to give the code again: the
console closes it where it next finds that code's customer holding an account - at the next page or sign-in where it
is the installation's first, which is then not led to the first run, else at the timer's pass - and says so in the
journal. A code closed so is written as closed because an account stood - a line of the installation's record, in the
closing's own write, and the word on the master page - never as taken (E-1). A right code is never answered as one that
is not this installation's, but for the code of a customer detached or destroyed, which is no code (F-8): a store that
failed, was busy or was not served when it was given is said as the store's failure (what it then says of an account:
below, F-2); an account that stands already, and an operator's name held already, are said as that;
and nothing that fails after a making is answered as a refusal of it (E-2). By a password too the browser's earlier
session is ended after the session's own write and cannot refuse the sign-in: one that cannot be ended - of an
organisation whose store is not served, say - is a line of the journal (E-4). On a return known to be a fresh sign-in
a store that fails before the sign-in was judged is said as the store's failure too, and in the journal by its kind
(E-5); and where the claims give no role and that write was not answered, the page says that your sessions may have
been ended (E-7). On a console without the key a spare code judged wrong is answered as a code that was not right
(E-6). At the machine, a destroy whose row's commit, or whose closing line's, was not answered is said as not known,
with where to look, never as not written; and a later run that finds no customer of that suffix says that its key's
file is left in the key folder, where it is (E-3).

What the review of that left (ADR-0024 Amendment F, P13.3). A first run is open only where a code can still take it: one
whose code was withdrawn leads no sign-in to it (F-1). "No account was made" is said only where an account was looked
for and none stood; where the look itself failed, the page says that it is not known and that signing in shows it, and
so does the journal where it was the console's own look that failed (F-2). The master page offers another code only
where the store would make one: none beside a code closed because an account stood, nor where an account stands whatever
became of the code (F-3). A code the console closed is a line of the customer's own record too, as one withdrawn is
(F-6); where the console closed it between a making and the end of that very giving, the giving writes its line beside
it, in the installation's record: that the account that stood was made by that code (F-7). Where more codes are open
than one pass of the timer looks at (five hundred), the journal says so (F-8). A directory that fails before a code was
judged is answered in words that say nothing of the code (F-9). At the machine `raqib2 server installation-record`
prints the last lines of the installation's record, each as it is kept - the one way to see them where no provider is;
the words that send a person to such a line name the provider's page or that command, whichever is there (F-4). And
where a destroy's row may have been taken with its answer lost, the terminal names all that may be left and how each is
seen - the key's file, the sign-in counts under the freed suffix, on a database server the database still to be dropped
- and a later run that finds no customer of that suffix says the same of what it finds (F-5).

Not built, named for the commander (ADR-0024 decision 9): an administrator that sets another account's password (the
way is to remove the account and make it again, each recorded); a password that must be changed at the first sign-in
(it needs a column); a history of old passwords; an account switched off and kept (it needs a column). Not measured:
a real browser, two administrators acting on one account truly at once, a removal while that account's own act is in
flight, a sign-in racing a password's change or a removal truly at once (A-6 is held by tests that make the change
between the check and the session), a commit whose answer a database truly lost (C-5 is held by tests that make the
driver's own commit fail, done or not), an account of a real identity provider, and these acts on a real server of an
installation.

## Single sign-on by OpenID Connect (ADR-0022, P9.1)

An organisation's administrator may set, on the Settings page, the organisation's own OpenID Connect provider, so
that its people sign in through it - the authorization code flow with PKCE (S256), the console a confidential client
by a shared client secret, the answer taken in the query. SAML is not built.

- **Setting it.** The issuer, the client id and secret, the trust (the system's store, or the organisation's own
  authority as PEM), the claim that names a person, the claim that carries roles and its role table, the scopes
  (`openid`, `profile` and `email` ticked, one more word at most, never `offline_access`), and on or off - each a
  guarded act and a line of the record that never holds the secret. "Fetch the provider's addresses" fetches
  `<issuer>/.well-known/openid-configuration` once (ten fetches an hour) and shows the authorization, token and keys
  addresses it names; "Set" keeps them as confirmed by that person, never the document. There is no default claim
  that names a person: the administrator names one the provider vouches for and a person cannot change (where it is
  `email`, the token's `email_verified` must be true), and the first binding of an administrator's account is a
  finding with an alarm that names the account, never its subject (ADR-0022 A-8). Its issuer must equal the one
  set byte for byte (a trailing slash is another issuer). The secret is sealed by the server's key (`--factor-key`);
  a console without it says single sign-on cannot be set. A change of the issuer, the trust or an address the
  console calls asks the secret again. Turning it on asks the console's own https address (`--origin`, or the
  installation's address) and at least one break-glass administrator. Every change that can change who gets in is a
  finding with an alarm, which leaves by the output: turning it on, the issuer, the client's id, the trust, the
  confirmed addresses, the name claim, the roles claim, each row of the role table added, changed or taken out (A-13).
  The server's timer fetches the addresses again once a day: one that changed is not taken, and a finding with an
  alarm says so until an administrator confirms anew; a fetch that fails is a line of the organisation's record, two in
  a row a finding with an alarm, once, until one succeeds, which is recorded; the Settings page shows the last
  check's time and its word (A-11).
- **Who turns it off, and what ends (A-10).** While it is on, turning it off or changing its issuer is a guarded act
  of a break-glass administrator in a session made at `/sign-in/local` since it was turned on - never a person who came
  by the provider, a local session opened before, or an entered operator. Turning it on ends every session of the
  organisation but the one that did it; turning it off, or changing the issuer, ends every session a provider made, and
  no other. Where no break-glass administrator is left to do it, `raqib2 server sso-off --db URL --organisation SUFFIX`,
  at the server's own machine, turns one organisation's single sign-on off, ends its provider's sessions, and writes a
  record line and a finding with an alarm; `factor-reset` of the last break-glass administrator stays refused. After a
  change of the issuer an account stays bound to the old one and is refused until an administrator unbinds it on the
  Accounts page, one account at a time, a guarded act of its own, recorded.
- **The road there and back.** `Continue` reads the suffix alone and makes no call out. The start
  (`/sign-in/oidc/start`, a link and a refresh of the console's own page) is counted as a sign-in is, keeps digests
  alone in the store, and sets a binding cookie (SameSite=Lax, path `/sign-in/oidc`, ten minutes) holding its row's
  value and the PKCE verifier. The return (`/sign-in/oidc/back`) takes that row once, compares the state by its
  digest, checks `iss` (RFC 9207), and only then posts the code to the token endpoint. The ID token is verified whole
  by a small reader of ours on `cryptography`'s primitives (RS256 over RSA of 2048 to 8192 bits, ES256 over P-256,
  the algorithm the key's type gives, never the header's alone; `iss`, `aud`, `azp`, `exp`, `nbf`, `iat`, `nonce`,
  `sub`). The provider's error is shown by its code alone, in fixed words; its description never. No code, state,
  token, secret or description is in a log, a record line, a page or a kept answer.
- **The outbound road.** One bounded call each (discovery and keys 64 KiB, the token's answer 32 KiB, ten seconds),
  GET or POST, the address judged at each call as an output's is (loopback, link-local, this network and the server's
  own refused always; a private network's only in an installation of one organisation, or by the provider's
  operator's allowance for that customer, on `/provider`), TLS checked always, no redirect followed, at most two calls
  at once per organisation and eight in the installation. The keys are kept an hour per organisation; a key id not
  known fetches them again at most once in five minutes.
- **Accounts and roles.** An account is made first on the Accounts page, marked to come by the provider and given the
  provider's name for the person (it may hold `@`); at its first sign-in it is bound to the token's `iss` and `sub` for
  good, and a name reassigned at the provider never inherits it (refused, and an alarm). With a roles claim named, the
  highest role a row of the table matches is written at each sign-in (a record line where it changes); no match gives
  no entry, in fixed words, and ends the account's sessions. A session by the provider ends after 30 minutes idle or
  eight hours at most; an administrator ends an account's sessions at once on the Accounts page.
- **Break-glass.** While single sign-on is on, one to three administrators with a password and a confirmed second
  factor, marked on the Accounts page, sign in at `/sign-in/local`, judged by the store's one test (the mark, the
  administrator's role, a confirmed factor); taking the factor or the role takes the mark in the same write; their
  session is never whole before the code; each such sign-in is a record line and a finding with an alarm, and every
  other local password of the organisation is refused with the one answer at the one cost (kept, not cleared) (A-2,
  A-3). The store refuses, in the same write, any act that would leave none. A copy carries the setting with its
  sealed secret, the role table, the allowance and the accounts' ways; it arrives off, and a break-glass administrator
  turns it on again after confirming the addresses anew. Pending starts, fresh marks and keys are not carried.
- **Guarded acts and the second factor.** A person who came by the provider has no password: a guarded act asks
  instead a fresh sign-in at the provider (`prompt=login`, `max_age=0`), which must carry the session's own `sub` and
  an `auth_time` no earlier than its start, and judges the roles claim as a sign-in does (no match: no mark, the
  sessions ended; a changed role written first); it marks the session for the one act it was asked for, by the act's
  own name, five minutes, spent once (A-1, A-14).
  The console's own second factor is still asked of such a person wherever it is on, and always of an administrator.
  The provider's operators sign in as `name@provider` on the password page, never through a customer's provider.
- **The store.** Its thirteenth form adds six tables, tenant first - the setting, the role table, the provider's
  allowance, the accounts' ways, the pending starts and the fresh marks - moved to by `raqib2 server upgrade-store`
  alone; nothing held changes: every account held before signs in as before, and no organisation's single sign-on is
  on. A store moved is the same as one made fresh at thirteen.
- **Said, as ruled under D-17 (A-12).** No hourly re-check: a person taken out at the provider keeps a session to its
  end, eight hours at most - not the careful side, the commander's to overrule. A shared client secret, not
  `private_key_jwt`, taken the same way. A token whose header holds no `kid` is refused, and a claim is named by a plain
  path (no namespaced address): differences a real provider may show.
- **Measured and not measured.** Measured here, in process on SQLite and PostgreSQL, against a stand-in provider of
  the tests' own over TLS on the loopback with a certificate made for the test: discovery, keys, the token endpoint,
  RS256 and ES256 tokens, every refusal of the token's reader and of the return, keys turned over, a stream of
  unknown key ids, two organisations alike. RFC 7515's printed A.2 (RS256) and A.3 (ES256) examples verify as printed
  by the reader's own function of signature, and one byte changed in each part fails (A-4). NOT measured: no
  real provider - Microsoft Entra ID, Okta, Keycloak, Google, AD FS, Auth0 or any other - and no real browser's
  handling of the strict and lax cookies, of `form-action` and of the refresh. Most likely to differ among real
  providers: the shape of the groups claim (ids or names, a list or a string, a path, a reference instead of values
  past a size); whether `prompt=login` and `max_age=0` are honoured and `auth_time` sent; when keys turn over; clock
  skew; whether `iss` is sent in the answer; which client authentication is offered; trailing slashes in an issuer.
  The workflow's run on GitHub waits for GitHub to run again (ADR-0015 D-0).

## What the server keeps (ADR-0009, D-12)

The agent sends as its digest only a line of a kind known to carry no alarm - a tree, a note, the watch's own
lines, the engine's heartbeat (one list, `agent.QUIET_KINDS`) - in its place in the run. Every other line travels
whole and is kept: the engine's findings, holes and knocks, a kind the list does not know, a line that says alarm:
true, a line that is no event of a run, and a line whose chain link is missing or not of its shape. A line the
server refuses is passed as a gap with its reason, never sent for ever. A run of the engine has one head for its
endpoint across the agent's runs: a run sent again, or a chain with two heads, is one break, shown. The server
checks each against the run's chain as it checks a whole line, keeps per run its count, the lines it holds whole and
a chain value of every line counted, and stores nothing else of it; a line dropped, added, doubled or changed on the
way is a break, shown on the Endpoint's page. An older agent that sends every line whole is answered the same way:
its alarms kept, the rest counted. Lines held before this version stay. The others are on the endpoint, in the
engine's own file; a file collected later is set against each run's count and chain value (`raqib2.server.proof`).

The server asks glibc 2.34 or later (its `cryptography` wheels); `install-server.sh` refuses an older one, or
another C library, in words, before it writes anything.

## Investigation: an endpoint's timeline, the search, ATT&CK as declared (ADR-0016, P5.1)

The store's seventh form takes five things out of each kept line, in the act that keeps it, by the engine's own form
and nothing else: the rule's id, the level, the techniques, the engine's own time and the program's name. A thing a
line does not hold in that form is kept as not read and shown as "not read from the line", never as empty; the line
stays the evidence. Moving a store held before to this form fills its lines once, tenant by tenant, in bounded
batches, in the one step that moves its version (`raqib2 server upgrade-store`, below). A copy carries what was read,
as held.

Each endpoint's page leads to its timeline: one list, newest first, in the order the server received, over a span of
at most seven days (the last day by default) - the kept lines with the server's time and the engine's, the server's
own findings of the endpoint, the server's absences, each run as begun with how many lines were counted and not kept
(they are on the endpoint), and the times the endpoint was not heard, as rows of their own. An engine's time that
runs back inside its run is shown as a jump of the endpoint's clock. Each source gives at most a thousand rows; where
one reaches its bound the page says which, and to narrow the span. The administrators' acts are in the record alone.
It is a timeline of an endpoint, not of a person.

The Search page takes a span (at most 31 days) and fixed fields, each optional and exact: an endpoint's name, a kind
(a kept line's, or one of the server's own findings), a rule, a technique (a parent finds its sub-techniques), a
level, a break or none, a program, a thing not read from the line, and words a summary holds (at most 200 bytes,
whatever their case, looked for in the line's summary as read at the search). Every value is a bound parameter; a
value that does not fit is refused in words that do not say it back. A page shows at most 200 rows; with words the
database is asked for at most 10000, and a search that met that bound says so and how far back it read.

Techniques are shown as the endpoint's own engine declared them in its finding; the console keeps no table of its own.
A technique is what a finding is consistent with, never that it happened; a rule added from the console declares none,
and a finding of the server's own is a finding of sight.

Analysts, auditors and administrators read both, and a provider's operator only inside the one customer entered. Each
opening of a timeline and each search writes one line in the organisation's administrators' record - who, which
endpoint or which fields, the span, how many rows were shown; never the rows and never the words searched for. A next
page of a search, sealed by the console at its opening, writes none. Reading the Endpoint and Findings pages is not yet
recorded so, and those pages say it. Removing what is held (retention) is designed and not built: everything is kept.

Since P5.1b (ADR-0016 Amendment A): a time typed is taken only in its one written form, of ASCII digits, as
2026-11-28T10:00:00.000Z, with no space before or after it; any value of the search with a space at an end is refused,
not altered. A search is a posted form, so that the words searched for travel in a request's body and never in an
address: no proxy's log and no browser's history holds them; its next page is posted too, with its seal. Each account
writes at most 120 timelines and searches in the record in a clock hour; past it each is refused in words until the
hour turns, and the refusal is one line of that hour - a reading that is not recorded is not shown. The timeline shows
an absence of the server's whose blind time touches the span, whenever it was written; where the span reaches past
the timer's last pass, or the timer never passed, it says so in the timer's own words; and it says a quiet span only
where the server was judging through all of it. Not measured: how long a large tenant's fill holds the store's move,
and that on PostgreSQL the indexes made in the same step hold the writes to the events' table while it runs.

## Moving a store forward (ADR-0017 Amendment A, A-1)

A number of raqib2 that works on a newer form of the store than the one it finds moves it forward by one command of
its own, and by nothing else: `raqib2 server upgrade-store --db-file FILE` (or --db URL, or the variable RAQIB2_DB).
It names the database (a SQLite file by its path; another by its kind, host, port and name, never its user or
password), says before it begins that the move cannot be undone and that the number before will not open the store
again - a backup taken before is the only way back - and says each step as it ends: from which form to which, what it
made and filled, how long. It refuses a store newer than its number, a store under a copy's mark and a database that
holds no store; a step that fails leaves nothing of itself, the steps before it are kept, and it ends 1 saying the
form the store is of and, where the database failed, what the database itself said (ADR-0028 decision 4, B-5):
of SQLite and PostgreSQL, the two this number is tested on, its own message in one line and its code. The
statement and what it was given are never said as such, but PostgreSQL's first message can quote one value
that did not fit its column, and a database server's can name its host and the user it refused; of any other
database the kind of the failure and its code alone are said, and that its words are held back. Those words
are said on the terminal alone, of the one who runs the move or the split, and are kept in no record and no
journal. `--check` reads the form and changes nothing. `raqib2 server run`, the console's own run, never
changes a store's form: on an older store it refuses, in words that name that command; so do the server's own
commands and `raqib2 db copy` (a copy's source is moved first). `server init --unless-made` takes an older store as a
store that is made.

A step that fails leaves the store at the form before it. Measured (ADR-0018 A-10, G-2): on PostgreSQL the failed step
is undone whole; on SQLite its driver begins no transaction before a table or an index is made, so the tables and
indexes it had made may be left - each is made only where it is not there, so running the move again is harmless - and
the move's words say so. Each step is tested so (ADR-0028 decision 5): failed at each statement that writes, run
again, and the store then holds what a step that never failed leaves, a table's own indexes among it (before P14.1 a
step that failed between a table and its indexes was taken up without them). From the new code's placing until the
move has ended well, any end of install-server.sh - an interrupt among them - puts the code before back and says so
(G-1).

ADR-0017 B-3: run by hand, the move asks nothing, and a move that cannot be undone does not rest on words read too late:
`raqib2 server upgrade-store` moves a store only where it is given `--cannot-be-undone`; without it, it names the
database, says each step it would make and that nothing was changed, and ends 3. install-server.sh gives the flag.

install-server.sh runs that road. Before it replaces anything it reads the store's form with the new code (`--check`,
by the service's own user); it refuses a store the new number cannot take, with nothing replaced. Where the store is
older it reads the unit's state (ADR-0028 A-7, B-3): a service that runs, is starting or is being started
again is stopped; one that is stopping is waited for, 120 seconds at most; and where systemd gives no word the
installer knows, the service cannot be stopped or the wait ends first, it refuses, says what it could not
read, and replaces nothing. Then it keeps the code before aside, puts the new code in place, and runs the move
before the unit starts again; where the move fails it puts the code before back, leaves the unit stopped, and
writes nothing more: it says that it stopped the service, that it was running (or starting) before, and the
one command that starts it - or, where the service was not active, or was stopping, when it came to the move,
that, and the same command (ADR-0028 decision 6). 0.22.0
refused a store made by 0.21.0 on both the installer's command and the server's run (ADR-0017 A-0, measured by the
Table), and by the code's history so did every number that moved the store's form since the server's run first read the
store as a source. Not measured: the move of a store truly made by an older number's code (the tests make an older
store by this number's tables with the later steps' tables taken away and its form written back); the move on a large
tenant; the installer's road at a real root with systemd, the unit's states among it (the tests give the
installer's own lines systemd's words for each).

## Each customer's store its own (ADR-0023, D-10, P10.1)

Every installation is a directory and one store for each organisation - a single organisation too (decision 9);
no form lets organisations share a store, and a single organisation sees nothing new on any page. The database
the console is given (RAQIB2_DB) holds the installation's **directory**, a store of its own form: the customers
(id, name, suffix, where each one's store is, its form, its state), the provider's operators, their sessions and
codes, the installation's own record and time, each customer's first administrator's code by its digest, the
sign-in counts and the lines owed to a customer's record (the words of a line of its record that an act across
two stores could not write yet, until the timer writes it), and the installation's own findings (ADR-0023 A-16).
No account, no endpoint, no line of an endpoint and no digest of a customer's secret; the first administrators'
codes by their digests are there. On SQLite each customer's store is one file in a folder of its own,
`stores/<tenant id>/raqib2.db` beside the directory (0700), which a machine's administrator may make the mount
point of a partition of its own; on PostgreSQL it is a database of its own, made beforehand at the machine (the
console's role makes none, ruled B), named on a line `SUFFIX URL` of a file 0600 given to `raqib2 server init
--stores-file` or `raqib2 server customer-add --stores-file`. install-server.sh takes `--stores-file FILE`
(root's, 0600 at most) and hands it to `server init` on its standard input after the database's URL (`--db-file
- --stores-file -`): it is written nowhere (A-17). On SQLite a customer is still added on the master page; on
PostgreSQL the page says the machine's command. A customer's database may lie on another database server: its
URL is what the directory names (and is kept there as given, a password with it - see the questions of P10.1).

Every call of a customer's goes to that customer's store, found from its id; a store opened for a customer
refuses any call of another tenant (a second guard against a wrong route, T-6), and every call of the
installation's. A customer's first administrator's code is printed as `TENANT.CODE`, as every other secret names
its tenant, so that even that lookup begins from a tenant. The master page, the provider's report and the timer
read each customer apart (decision 6, P10.2): at most four at once, each by a deadline of its own - two seconds
on the master page, ten in the report and in the timer's pass (the timer's is chosen as the report's). A
customer not reached in time, not served, busy or of an older form is a row that says so in words ("not reached
in 2 s", "not served: its store is missing") - never left out, never a nought, never waited for; a read past its
deadline is said "not reached"; a read of one kind for one customer is marked from its start, so that at most
one runs and a page asked again while it runs says "a read of it runs already"; the reads running past their
deadline are counted, and beyond eight in the installation no other is begun - a row says so (C-6; eight chosen;
measured on the rig, a virtual machine of 2 processors and 7.8 GiB (Ubuntu 24.04), on SQLite and on PostgreSQL 16 on
the same machine, docs/measurements/2026-12-15-stores.md: with ten, twenty or fifty of fifty stores slow, the eight
were reached within each page's first six seconds, and every customer after them - 37 to 41 of the fifty, the healthy
ones among them - was said so and not read; what eight late reads cost is NOT measured; NOT measured on a machine of
an installation). On PostgreSQL the provider's reads and the timer's give their transaction the statement's own
deadline, so that the server ends a late read and its connection returns to the bound of 60 (measured here by a
test). On SQLite a late read is not stopped: it holds its thread and one of its store's connections until it
ends. The report writes its day's line only in the customers whose counts were read, each inside that customer's
read and under its deadline, and is made of what was read: a customer not served, busy or slow never withholds
it from the others (C-1). The timer passes each customer apart: one whose pass is late, or in which any step
failed, is a finding of the installation with an alarm (a line of its record), ended only by a pass that ended
whole and within its deadline, read from the directory so that a restart ends it too (C-2, C-7); the next
customer's silences are judged on time. A pass of N customers that do not answer takes N/4 times ten seconds and
may pass the timer's tick of thirty. The tick's other work for each customer - the leavings, the look again at a
store not served or not reached, the owed lines - runs apart and under the timer's deadline as the passes do
(C-5), so that one slow store there delays no other. Entering a customer not served or busy is refused in words.
Measured here by tests alone (a store made to sleep five seconds): the master page answers within its deadline
and another customer's silences are judged within two seconds. Measured on the rig, a virtual machine of 2 processors
and 7.8 GiB (Ubuntu 24.04), on SQLite and on PostgreSQL 16 on the same machine, docs/measurements/2026-12-15-stores.md
(NOT measured on a machine of an installation): the master page of fifty customers in 0.12 s on SQLite and 0.80 s on
PostgreSQL, 0.40 s and 2.1 s with every engine closed; with one store slow, 2.0 s, and again at once while its read
runs; with ten, twenty or fifty slow, six seconds at every page - the eight reads past their deadline (above) are
inferred to be what held it, from the rows and the code, not measured apart (every count of slow stores but 1, 10, 20
and 50 NOT measured); the provider's report of fifty as the console makes it, each customer's day's line written in
its own read, in 0.68 s on SQLite and 2.8 s on PostgreSQL (1.65 s and 4.3 s with every engine closed) - P10.6's
0.64 s and 2.5 s were of a report without its day's lines.
Since ADR-0023 K-8 (q-1) the page of all customers and the provider's report have the bound of ten seconds on the
whole page (and on the whole report) beside each customer's own deadline: once it falls no read is begun (it is
read before every begin, M-7, on a clock read after the lock of the reads is held, N-9: a customer not begun is cut
and never enters the late reads) and none is waited for - a read's own deadline is never later than it - and each
customer not read by then is a row of its own that says so, with the cause ("not read: the bound of 10 s on the whole
page fell before its read began", or "ended"), never left out (rule 4). A customer's day's line in the report is
written before its counts can be shown, so no reading is shown without its line (ADR-0023 N-4); a line whose read
passed its own deadline before the line was checked is undone. The other way round can happen: where the whole bound
falls between the line's writing and the read's end, the line stands in that customer's own record for a reading
whose counts the operator was not shown, and the next report of that day finds it and writes no second. The
customers are read in the page's own order (by name), so which customers are read first when it cuts is not ruled
and is NOT built. Ten seconds is chosen; measured on the rig (the same paper; NOT measured on a machine of an
installation): no page was ended by it, the eight falling first; with ten, twenty or fifty of fifty stores slow (five
seconds each; no other count was run) every report was cut at 10.0 s, five of fifty read (four with all fifty slow),
each other customer a row that says so - P10.6's run, of a report without its day's lines; made again as the console
makes it, with ten slow, the same on both kinds (10.00 s, five read); with 200 customers none slow, as the console
makes it, the report read all 200 in about 7.3 s warm and 7.9 s cold on SQLite, and on PostgreSQL the whole bound cut
it at 10.0 s every time, 95 to 108 of 200 read, warm or cold (P10.6's 6.8 s and 115 to 127, of a report without its
day's lines). The slow cases ran warm alone: cold with stores slow is NOT measured.
The three limits, plainly (ADR-0023 M-14; the numbers stay as chosen - eight late reads, ten seconds, 64 engines - and
none is changed without a measure): with ten, twenty or fifty of fifty stores slow the page of all customers read at
most three of the fifty, the others said and not read, the healthy among them; the provider's report, whose whole
bound equals each customer's own deadline (ten seconds), was cut then, five of fifty read with ten or twenty slow and
four with fifty (ADR-0023 N-5; the twenty and the fifty are P10.6's, of a report without its day's lines; the ten was
made again as the console makes it, five read); and a report over 200 customers none slow was never whole on
PostgreSQL on the rig. These are limits of the provider's page and report at that size, measured on the rig alone.
What the script judged is the rows' own words (each row said its customer read, or not read with its cause); no
customer's console was read by it, and the report it made wrote or found a day's line in the record of each
customer it read (a report made again on one day finds the line the first wrote; ADR-0023 O-6).
The report through the console's own page is NOT measured (the script made it by report.provider_made with the
console's daily line, not through /provider/reports, which has its own making bound and the installation's line),
and tests/measure_report.py was not run again after it began writing the day's lines.

**Keys** (ruled A, D): `raqib2 server run --keys FOLDER` names the installation's key folder (install-server.sh:
`/etc/raqib2/keys`, beside the factor key, 0700, never under the state): each customer's own key (`<tenant
id>.key`, 0600) is made there at its first sealing and seals that customer's second-factor keys, its output's
token and its single sign-on's client secret; the key of the sign-in counts is there too. With `--keys` a
customer's field is opened by its own key alone, never by the factor key (Amendment A-10): the split seals each
customer's sealed fields again under its own key (`split-store --factor-key FILE --keys FOLDER`;
install-server.sh gives both) and compares them opened; a store holding sealed fields is refused by a split
given either one alone, and refused before anything is made where the factor key given opens none of the sealed
fields (C-8). A field the factor key does not open, where it opens others, is carried as it was, counted by kind
in the split's words, reads as not set, and is a finding of the installation for its customer. The directory
keeps each key's identifier (the first 8 bytes of its SHA-256) from its making (A-9, the directory's form 2): a
key's file missing, unreadable (its mode, owner or bytes) or of another identifier is never made anew - that
customer's sealed fields read as not set, nothing of them can be set, its pages say the key is missing (never a
fault page), and a finding of the installation with an alarm is opened for each customer at the console's start
and at its use. Put back from the backup of the key folder, the key reads well again and the finding ends - at
the next start too, read from the directory (C-7). A customer whose key is lost seals nothing until `raqib2 server
customer-key` mends it at the machine (P10.3, E-5, below). At each start every customer's sealed fields are read (C-14): where
it holds sealed fields and no key of its own, or fields its key does not open, that is a key finding for it -
its fields counted by kind (a second factor's secret, an output's token, a single sign-on's client secret:
numbers and kinds alone, D-5) - and no key is made for a customer that holds sealed fields; mended while the
console is stopped, the finding ends at the next start. The split's finding of fields its factor key did not
open is counted by kind the same way. `--keys` is judged at the start: a folder, the service's user's own, open
to no other (0700), and neither inside the state nor inside a stores' folder. uninstall.sh names the key folder
and `--purge` removes it. Without `--keys` the factor key seals for every customer and the run says so. A key
lost is that customer's factors, output and single sign-on set again; the folder is backed up with the factor
key, never with a customer's store. The sign-in counts keep the source's digest and the digest of the
organisation and the name typed made with that key (HMAC-SHA-256): the directory's bytes alone tell no name.

**Acts across two stores** (decision 5): no transaction spans two stores. Entering a customer writes its line in
the customer's record first, then the binding (refused where the line cannot be written); leaving takes the
binding away first with an owed line in the same write, then writes the line - a line owed is said on the master
page and written by the timer's next pass; adding a customer makes its store marked "being made" first, then the
directory's row, then takes the mark off - a marked store no directory names is said by `raqib2 server stores
--check`; a first administrator's account is made only where the customer holds none, judged in the same
transaction as its making, and every open code of that customer is voided after it (C-10); a code made writes
its line first, a code withdrawn is voided first with an owed line. Engines are opened on first use and kept in
a bounded table (64, the least used closed first, any idle ten minutes closed at the timer's pass), each with
two connections and eight more (ten); on a database server every customer's connection at once is bounded by 60
(on SQLite by the 64 engines' pools); past either a call waits two seconds and is answered busy. On a database
server a customer's engine keeps no idle connection (Amendment A-2): every connection opened to a customer's
database - the one that reads its form at its opening among them - is counted from its opening to its closing
against the one bound of 60; the directory's own pool is 5 apart from it, so the database server must allow more
than 65 connections to the console (and its own reserved ones). Each customer's store admits ten calls at once
(what the API admits of one customer, and two more: Amendment A-4); past it, or past the bound of 60, a call
waits two seconds and is answered busy - 429 by the API, 503 by a page, `busy` by the reading API, never a
fault. The console reads its process's limit of open files at its start and lowers the number of stores open so
that ten connections of each fit in half of it (a log line says it); install-server.sh sets the unit's limit to
4096. A customer's owed lines are written at most fifty a pass for each customer, so that one customer's cannot
hold another's back; a line written twice (a death between its writing and its taking away) says too much, never
too little. Adding a customer writes its directory row `being made` first, then its store marked, then takes the
mark off and the row serving (A-7): a row `being made` at a start is finished where its store is whole, else a
finding of the installation; `customer-add` run again for it finishes it - under the id it had, opened by the
code of the run that finished it - or removes what that act marked and begins again. The mark is the first thing
written in the store (ADR-0028 B-4), so that an adding the database failed at any statement ends when it is run
again: tested at each, on SQLite and PostgreSQL (before P14.3 most of them left, on SQLite, a file every next
run refused). So is `server init`, whole: its directory is marked "being made" from its first statement to its
last, no opening takes it, `upgrade-store --check` says that no store is there yet, and init run again removes
what its mark names - the one customer's store it had made, then the directory - and begins again. On SQLite a
file of no byte at a place such an act, or the split, makes is one not yet made; a link, a file that holds a
byte and no such mark, or one an older number's failed adding left is not touched: refused, in words that name
the file, until a person takes it away. A link at the place of the installation's own directory is refused by
`server init` wherever it would make a store, before anything is read through it (C-5); with `--unless-made` it
is read first, and where it leads to a store that is made and whole the command says that it is made already,
makes nothing and ends well (D-3). On a database server a making, the first or one run again, connects by the
address it is given now, whole - its user and its options with it - and by no other (C-4, D-1). The address the
one before was given tells one thing alone: whether the place - host, port and database - is the same. Where it
is, what was begun there is removed by its mark, or finished, by the address given now, and that one is kept.
Where it is another, nothing at the older place is read or removed, whatever is there: the command says that
what was begun there is left as it is, naming it, and goes on at the address given now. An address that cannot
be reached, or whose database is not empty, is refused and named, at the first run as at the next (D-4), and so
is a suffix that has no line in the stores' file; the line is corrected, and the command run again. A mark is
written with when it was begun, by the database's own clock (C-6). A run that meets one less than two minutes
old removes nothing: it says how long ago the making was begun, that it may still be running, and in how many
seconds to run again - so after a making that failed, too. A mark whose time is ahead of that clock, one set
back by less than two minutes, is said as that, with the true wait (D-4). What can still happen where two run at
once on one database: a making that takes longer than two minutes is taken as left by another run after that,
which removes what it made, or finishes it where it is whole; the first is then refused at its end - it finds
another's mark, its file or its row gone, or another's code in its own's place - and says so and shows no code
(D-5). The row of an adding is taken away, or given another code, only while it is still being made, judged in
that same write: one that ended while another run looked at it keeps its row and its code, and the other run is
refused. Its store is another matter, and this is open (E-5): the other run judges the store by a mark it read a
moment before it removes it. So a first run slower than two minutes, which ends at that very moment, can end
well and show its code while the other removes what it had made: its customer then serves with no store, which
the console says as missing, and that code opens nothing; of `server init` the installation is then the other
run's. What is lost so is new and empty. On a database server a mark does not say whose making it is, and that
is open (C-8): a database that holds a making which did not end, its mark still on - of another customer, or of
this one from before its address was changed - is refused as not empty the first time it is named for a
customer, and two minutes later, named again, what the mark marks there is removed. So one database is named for
one customer alone, and a new one is empty. Three things of an address (E-3). What an older address's user made
there is that user's: where the user given now has no right over it, every run is refused, in the database's
words and naming the place, and the way out is the older user, or another database that is empty. A place is
known by the words of its address: the same database named another way - its port in one address and not in the
other, another name of its host - is another place here; what was begun there and is marked still ends as said
above, but a store that was whole, its mark off and its row not yet serving, is refused at every run then, and
the way out is another database that is empty. And the default schema of a connection follows its user and its
options, which the place does not: a corrected user or option may find an empty schema in that database, where
the store is then made, and what was begun in the older one is left where it is, with no word said of it. Where
a run that finishes an adding took the mark off and the write of its row then failed, or its answer was lost, it
is refused in words that say that the store is not of its making's mark and was not touched. Nothing a customer
holds is lost. Where the write was not taken, the next run, at the same address, finishes the adding. Where the
answer alone was lost, the row is serving already: the next run is refused because the name is held, the
customer stands, and since no run showed its code, another is made for it on the master page. These are read in
the code. NOT measured: they, two such commands truly at the same moment, a process truly killed in the middle
of a write, and the databases not tested. A session is bound to a customer only while it is bound to none (A-8).
A customer's database
address holds no password (A-17): one that does is refused, in words that name the database's own password file;
the stores' file's owner is checked. A customer's database on a database server is made at the machine by its
administrator: made empty, from a template that puts nothing in the default schema (`TEMPLATE template0` is one
way). A database that holds no table but a view, or on a server a sequence, in that schema is read as another's on
every road that reads "empty" and on both kinds - the installation's opening, a customer's opening, the attach, the
split, and the making of a customer's store, which refuses a database given that holds one (ADR-0023 N-6, O-3,
P-4): the customer is then not served and it is said (its row, a finding of the installation, a line of the log). On
a server a making refused for a database that holds another's leaves its row as being made, and it is made again
only with a database that is empty: `customer-add` run again with that same address, while its database still
holds the view or the sequence, is refused; given the address of another, it is made there (C-4). Held by tests
with a view and, on PostgreSQL, a sequence, on the roads of an
opening, an attach and a making; a real extension's objects are NOT measured. On SQLite a command that makes a
store refuses where it is not run as the owner of the directory's file (A-18), and every folder made for a store is
0700. These numbers are chosen. Measured on
the rig, a virtual machine of 2 processors and 7.8 GiB (Ubuntu 24.04), on SQLite and on PostgreSQL 16 on the same
machine, docs/measurements/2026-12-15-stores.md (NOT measured on a machine of an installation): seventy calls at once
on seventy customers' databases, every connection held, held 60 connections, the server's own count, and the ten past
it were answered busy after two seconds; twelve at once on one customer, ten served and two busy after two seconds, on
both kinds; a connection on the loopback made in about 3 ms, and each call of a customer's on PostgreSQL in about
4.5 ms where SQLite's took under 0.3 - the connection's share of a call is inferred by subtraction, the two timed
apart and never inside one call; 64 engines open cost 2 MiB (SQLite) and 7 MiB (PostgreSQL); and with 200 customers
sending in one pass after another in the same order - the table's worst order, the only order measured - each
request opened its store cold (about 13.4 ms instead of 7.8 on SQLite, 62 instead of 22 on PostgreSQL): steady
ingest past 64 customers in any other order is NOT measured. NOT measured, each: the directory's pool of 5 at its
bound; idle ten minutes; two passes unreachable; fifty owed lines a pass; the unit's limit of 4096 truly set; the
files held under writes and by engines taken out; the engines taken out at their bound. A customer's
database made or removed is counted against the bound too (C-10). The installation's findings are never without
a reader (C-11): shown at the head of the master page, and where the installation holds no provider's operator
at the head of its one organisation's administrators' pages; `raqib2 server stores --check` prints the open ones
in every installation. One customer's database made unreachable is measured here (D-6): on PostgreSQL the
test's own customer database closed to connections and its sessions ended by its name alone - the engine kept
open; on SQLite its file made one that cannot be opened, the test letting go of the pool first, so that no
connection of it is kept open - the calls are busy, and two passes make it not served: unreachable, with its
finding. A whole database server stopped is NOT measured (F-10, T-5). The agent ends a collection whose own work failed by a word of its own, the fault's kind (C-12); a
file that could not be read is said as that.

**A store not served** (decision 4, ruled E, Amendment A-3): a customer whose store is missing, older, marked or
unreadable - at the console's start or while it runs - is not served. Each change into "not served" is a line of
the installation's record, a line of the log that names no customer, and a finding of the installation with an
alarm, kept in the directory (its kind, the customer, its reason, first and last seen, ended) and shown at the
head of the master page; the customer's state and reason are kept in its directory row, so that a start reads
them. No other customer waits for it. Its endpoints are answered 429 `busy` with sixty seconds to come back, and
keep their queues; its pages are answered 503 and its readers `busy`. A database that cannot be reached (its
connection failed, or came not within two seconds) is answered busy, and is not served (`unreachable`) only
where it was not reached at two of the timer's passes in a row - a connection that fails at any call, not the
first of its engine alone, is answered busy and counted so (C-4). The timer looks at each again at each pass;
served again, the finding is ended, its line written, and the span it was not is written in its own findings as
the server's absence (ADR-0004 A-6), not as its endpoints' silence. One who holds a customer's identifier (32
random hexadecimal digits, not its suffix) and calls the API learns that it is down - the credential lies in
that store, and an agent refused as unknown would stop sending until it is known again (A-6; for a detached
customer, see below: its agent keeps its place while the engine's file holds the lines). At the sign-in a customer not served is
answered as any refused sign-in is, and the one refusal's words say for every refusal alike that the
organisation may be one that cannot be served now; a sign-in whose store turns not served or busy while it is
answered gets that one refusal at the one cost, never a 503 - on every road of sign-in: the password, the second
factor's code page (the session as not found, or the code's refusal), single sign-on's start (as a suffix not
held, by the same read) and an ordinary sign-in's return - but not the return of a fresh sign-in, which is
answered 503 as the store's failure (ADR-0024 D-8, E-5); and on the first run, where whoever gave a right code
is told that the store failed (B-2 Q-4, C-3; ADR-0024 E-2). A tenant the directory does not name is
kept as asked, as an open store is (at most 1024, idle ten minutes, forgotten as an engine is). On a second call
the same statements reach the directory and the store, in the same order, for a customer named and one named by
none - a test sees them at the engine; a first call differs: an id the directory does not name reads the
directory alone, and a customer whose engine is closed also opens its store and reads its form. The times are
not measured. "Continue" on the sign-in is counted by its source, by a count of its own kind (A-5): twenty free
from one source in the window, then the start's wait (C-14 Q-7; twenty chosen, not measured); a sign-in that
passes clears it; everyone behind one address shares the count; a sign-in by password is not counted twice. The
times are not measured.

**The move.** `raqib2 server split-store --cannot-be-undone`, with the console stopped, moves a store held
before (every organisation in one store) - each organisation into a store of its own, one at a time, made empty
and marked, its rows put as they were and compared as `db copy` compares (small tables whole, large ones by
count, each run's head worked out again, the record's own check); the directory last, from the old store's own
tables; the marks taken off only when all agree. Reading tokens, enrolment tokens, waiting collections, outputs
and single sign-on are carried live (ruled C); sessions are not, and every person signs in again; a customer's
open first-administrator code arrives withdrawn (its old form names no tenant: an operator makes another), and
the installation's own open first-run code is made anew and printed once. The old store is not written or
changed: on SQLite it is kept, renamed `raqib2.db.before-split`, as the split's own backup, until `raqib2 server
split-store --end-before --cannot-be-undone` deletes it - and the bytes of a deleted file stay on the device and
in every backup made before, holding every organisation, until the device is sanitised. On PostgreSQL it is left
as it is (`--stores-file` names the directory's database on a line `directory URL`), the console is given the
directory's URL, and the old database is dropped at the machine. A failure leaves the old store untouched and
what was made marked, so that no opening takes it; the console refuses to start on a store held before or a
directory marked; the command run again removes what it marked, by its mark, and begins again (its mark is the
first thing it writes: ADR-0028 A-4; a file it refuses is named before anything is made: B-4). `raqib2 server
upgrade-store` moves the directory, then each customer's store, each a move of its own, said by suffix; a store
that fails or cannot be read is said and the others are moved. It ends 0 where every store is of this form and
read, 1 where nothing can be used, and 6 - an ending of its own (Amendment A-13) - where stores were moved and
one or more could not be read or moved, or nothing was older and one could not be read; install-server.sh goes
on at 6, the console starts, and those customers are not served. On a store held before it moves it to this
number's form and names the split (`--check` ends 5, and so does a directory whose split agreed and did not
end). install-server.sh runs the split as it runs a move: the service stopped, the code before kept aside and
put back where the split fails - never over a split that agreed (A-12). The split opens the old store read-only
and refuses at its start where a journal lies beside it, or (on a database server) where another session is
connected to it, and looks again before it agrees (A-11); it holds one read of the old store from its start to
its end - on SQLite a read transaction whose shared lock makes a writer's commit wait and be refused, on
PostgreSQL a read-only transaction of one snapshot holding every table in SHARE mode (a writer waits); measured
here by a test on both. `--cannot-be-undone` is asked before anything is done, a finish among them; a fault in
the finish is said in words and ends 5; run again, it finishes. The split prints the installation's new
first-run code where the old was open. Where the installation has no provider and its organisation holds no
account, `raqib2 server operator-code` makes another first administrator's code (A-1); a code is voided only
after its store is found served.

**Statements by hand** (ADR-0002 decision 1; ADR-0023 I-5 (7), K-7). The store writes no SQL by hand but five
statements, named in one place (`BY_HAND`): the statistics, the statement's deadline, the held read, the pragmas
and the exclusive lock. BY_HAND is the whole list of statements given by hand; the read-only setting given to a
database server's session at its connection's start (`default_transaction_read_only`) is a setting and not a
statement, and is named beside the list. A test reads every module of the product, not the store alone, for any
other road to the driver (K-10).

**What is held, and what is not** (decision 3). On SQLite every byte the console writes for a customer lies in
its folder: its database and its journal; every SQLite connection keeps its temporary tables and sorts in memory
(`PRAGMA temp_store = MEMORY`), and archives, reports and forms are made in memory. Measured here by a test on
SQLite: two customers filled with a marker of its own in every text (A-14): the endpoint's name and identity
enrolled and heard over the API's own routes, then its lines, an account, a group, a policy with an added rule
and a rule turned off with its reason, an output's address, a case's name and note, a record's reason through
the console's calls (not over the pages' routes: not built), then a report of each kind, an export, a timeline
and a search each - each marker found in its own store and in no other place: not the other's store, not the
directory, no file under the state outside its folder, and the temporary folder given to the process empty. On
PostgreSQL, with a database for each customer (the tests make one on the rig's one server): every table of each
database is read, each one's markers in its own alone. A database for each customer on one server does NOT hold
the claim whole: the server's WAL, its commit status, its catalogue of databases and its log are shared, and an
image of the WAL's partition holds every customer's recent changes - a server (a cluster) for each customer, its
data folder on the customer's partition, is the form that holds it whole. NOT measured here: a real partition
mounted under the state (the field's word, on a real machine); a tablespace; PostgreSQL's WAL and log on a
partition, or a cluster for each customer (the rig ran one server); the memory of the server's process and its
swap (a customer's rows pass through one process); the system's journal (its lines name no customer: the line on
a judging folder left gives that folder's own name and says it lies under a customer's store folder or under the
installation's judging folder, and no path that holds a customer's identifier, M-9); free space
and deleted blocks of a partition; a backup made of the whole state folder. Measured (on a virtual machine of 2
processors and 7.8 GiB, Ubuntu 24.04, docs/measurements/2026-12-15-stores.md): the judging of a policy writes the
policy's document - a customer's added rule whole, in files named by its id - in a folder of its act (0700), for its
run of about half a second, and removes it after: nothing was left after ten judgings and one ended at its bound
(measured first where that folder was made in the system's temporary folder, before ADR-0023 K-8, and again in its new
places). Since K-8 (q-2) a
policy is judged in a folder under the customer's own store where that store is a file (SQLite: beside its
database, on its own partition, so that decision 3's words hold for it too), and on a database server in the
installation's own private folder - the state's closed folder (`--state`, 0700), never in the system's temporary
folder: there a customer's added rule lies on the console's disk, apart from its database, for the judging's run
(at most its bound) and is removed after; a folder that could not be removed is said in the log. A console on a
database server given no `--state` judges no policy: the page says so, and nothing is kept. Measured in the new places
on both kinds (the same paper; NOT measured on a machine of an installation): the act's folder lay directly in the
folder of the customer's store (SQLite) and in the state's closed folder (PostgreSQL), for about half a second, and
nothing of the rule was left after, there or in the temporary folder; the blocks of removed files are NOT measured.
Held by tests, and not measured (no console's death was run): a folder of a judging left under a customer's folder
is removed by destroy and said (ADR-0023 L-1), under `--store-gone` too (M-12); the installation's judging folder
(the state's) is the console's own and closed, and at each start, before it serves, the console removes the folders
of a judging left in it (real folders of the judge's name; a link is never followed; anything else is left and
named in the journal) and says in the journal how many it removed, naming no customer (M-10) - only where it holds
that folder for itself, by a lock taken without waiting on the folder and kept while it runs (ADR-0023 N-8): where
another console holds it, or where the system gives no such lock (Windows), nothing is emptied and the journal says
so; a folder that could not be listed, or one that is not the service's alone, is said each in its own words (N-7).
Where the folder is made after the start, the first judging that finds or makes it takes that lock (ADR-0023 O-1);
where a judging cannot have it - another console holds the folder, the system gives no such lock, or the folder
could not be opened - the judging goes on in it, and what was found is said in the journal once for the life of the
console, each finding once, never at every judging. The folder's making and the test and the taking of its lock are
one at a time inside a console (P-1): two judgings at once never say that another console holds it.
More than one console on one state stays not supported and NOT
measured; the lock on a folder is held by tests on the rig's Linux alone and NOT measured on any machine of an
installation, on macOS or on a network file system (O-6). A change of policy reads the customer's row in the
directory once, before anything is judged or written, on both kinds (M-4, N-2: its cost is one read of the
directory - 0.35 ms on PostgreSQL is the paper's read of the directory beside a call, (8) - once for a change of
policy, never for a line sent; a change of policy with its read is NOT measured as a judging, O-6): where the row is
detached or destroyed (or not served) the change is refused in
words that the customer's store is not served now - nothing is judged in any place and nothing is kept; on SQLite
the customer's own folder is found from that row. Before P10.8, on a database server, a change of policy in the
window after a detach was judged in the installation's folder and kept in the store being let go, through the
engine still held (Q-1 of the review of P10.7); a detach that comes after the row's read and before the change is
kept stays in that narrow window (K-7: one act at a time is the administrator's to keep).
`temp_store` in memory cost about 9 MiB of the process's peak for the reports at
100,000 lines, and no time worth saying (each report under a second on SQLite; on PostgreSQL three took a second or
more, the alarms' 1.6 s). SQLite's own temporary files cannot be seen once made (they are unlinked
at their opening): the pragma, read on every engine the code makes, is their proof (A-14). Two published texts are named in
this README for the meaning of their terms alone - NIST SP 800-88 Rev. 2 (media sanitisation) and NIST SP 800-86
(forensic techniques), read by the Table through a reader's summary of their sections (ADR-0023 B-5) - neither is
quoted, and conformance to neither, nor to any standard, is claimed. ISO/IEC 27017, 27018, 27037 and 27040 are
sold and were not read.

**Removing a customer, its export, its key** (decisions 7 and 8, B-5, E-5, E-7, Amendment F; P10.3, P10.3b).
Each is a command at the machine, never a page's act; each opens the installation's directory and that one
customer's store, and no other customer's (F-1); each is refused unless run as the directory's owner - on SQLite
the owner of the directory's file; on a database server the owner of the key folder given by `--keys`, the
service's user - and a key folder given is tied to the installation (F-2): it must hold the key file whose
identifier the directory keeps for that customer, or, where it keeps none for it, one the directory names for
another; where the directory names no key for any customer the act goes on by the folder's owner and mode alone
and its line says that the folder could not be tied, and nowhere else (H-1): where the directory names a key for
the customer acted on, its file is not in the folder and no other customer's key ties it, the act is refused
before anything is made or changed, in words that say the folder could not be tied to this installation. The one
way past, for an installation whose one key is truly lost, is `--keys-untied`, the administrator's word, written in
both begun lines; it is asked by `customer-key --clear` and by `store-destroy --key-lost` alone, and it is refused
in three cases (I-6): where the folder is tied; where another customer's key is named and its file is not in the
folder either (that folder is then not the installation's); and where the directory names no key at all (the
folder is then judged by owner and mode alone, and the word is not needed).
This ties an act to the installation's key folder; it does not defend against the database's own administrator,
who reaches every store. Each act writes `begun` in the
installation's record and in the customer's own before anything changes, then a closing line - done, or the step
that failed and what was and was not changed up to it (after a destroy, in the installation's record alone, and it
says so) (F-4); the terminal says no more than was done, names no other customer, and says what was not done; where
a closing line cannot be written the terminal says what was changed and that the line was not written (H-3, S-6);
an export writes the installation's closing line before the customer's. None stops a program or blocks anything
but the answers the console gives that customer. They end 0 done; 1 failed after its begun lines were written -
the closing line (or the terminal, where the line cannot be written) says what was changed, perhaps the lines
alone; 2 refused, before its begun lines, with nothing changed - a failure to reach a database or to read the
directory before them among it (H-3, S-5). A customer whose key is lost (Q-16) has `customer-key --clear` first -
with `--keys-untied` where its key was the installation's one key - and the acts after it, for each other act
asks for a key folder that ties.

- **Detached** (`raqib2 server store-detach --organisation SUFFIX`): at once, by its row, the master page's acts,
  an operator's entry and a binding are refused; the customer's sign-in, its endpoints' lines, its reading API and
  its collection get the one refusal - the answer a customer no directory names gets, not `busy` - from the
  console's next pass where a console holds its store open (the roads that reach it by a held engine), at once
  where none does (Q-15). Its agent
  is told its credential is not known; it keeps its place while the engine's file holds the lines and sends them
  after an attach - what the file turned over meanwhile is lost, and is a silence at the attach; a collection under
  way is ended by the agent after its tries (F-9; a test holds the first half; a real agent across a detach is NOT
  measured). Its row is written first, kept as detached (with the time), and then operators entered in it leave,
  each its line in its record - so no entry made between is kept (H-3, S-3); its store left as it is, where it is,
  its key kept. A code made or withdrawn judges the row's state in its own write; the master page's writes to the
  customer's own store (a private network's address) read the row just before the write, since no transaction
  spans the directory and a store (decision 5) - a narrow race, said. From the detach's write on, every road that reads
  the row refuses by its state, not by what a console holds: the master page's acts answer 409, an operator
  cannot enter, a binding is refused (F-5). A console that runs still holds its store open until its timer's next
  pass, which begins 30 seconds after the last one ended; before the customers' passes it runs the operators'
  entered sessions' lapses, each by the timer's deadline of ten seconds, and that time is not counted in this bound
  (S-11) - and a pass of N customers whose stores do not answer may take N/4 times ten seconds; at that pass it
  lets go and writes in the directory, for that detach, that it let go (`raqib2 server stores --check` shows it,
  and the master page says it) - only where no call on that customer's store is running in it, else at a later
  pass; it keeps no engine for a row that is not serving, reading the row again after the store is opened and
  before the engine is kept (H-3, S-2). The count of running calls is kept where the console gives a customer's
  store, not by each road's own care: every road that gives or keeps one - each call, the first administrator's
  making, the timer's second look, the finishing of a making, the adding of a customer, the opening's walk, a
  copy's - does it inside the count, and a taking outside it is refused as a fault of the code (I-1); the pass
  judges the count and the engine under one lock, writes the mark only where the count is none (K-2: and where
  no engine of that customer is held apart). An engine of a customer is never closed under a call that runs on it,
  on any road - the detach's pass, the row found not serving, the eviction past the table's bound, the idle sweep
  (ADR-0023 K-2): it is taken out of the table, given to no new call (a call that was given it before is given it
  again each time it asks, whatever its row says meanwhile, before the table of customers not known is read: one
  engine for one call, M-6), and closed at the end of the last call running on it; a pass closes any it finds
  with no call left, whatever the row says then, attached again too; the eviction takes the least used engine with
  no call running, and where every one has a call the least used is taken out and waits as above. Those taken out
  and not yet closed are counted apart (`parked()` beside `opened()`), closed before a let-go mark is written and
  at the console's stop; there are at most as many as the calls running at once. An engine taken out to be closed is
  counted with them until its close has returned, on every road, and no let-go mark is written while one is closing
  (M-5); each engine of a list is closed in its turn whatever the one before did, and a close that fails is said in
  the system's journal, naming no customer, and counted as not closed (`unclosed()`, beside the two). An engine
  taken out is closed whatever fails after it - a later read of the directory in the same pass too - and none stays
  counted as closing; the stop closes those counted as closing too (ADR-0023 N-1). Where the close of a customer's
  engine failed, the console cannot say that it holds nothing of that store: it writes no let-go mark for that
  customer while it counts an engine of it as not closed (in memory alone; its journal names no customer), and
  destroy, which waits for the mark, says that the console is to be started again (N-3); a console at its start
  holds nothing. An engine opened and not kept is closed by the same road (O-4), and so is one never yet a store of
  the console's: of an opening whose form is refused, of a making that failed, of a making dropped (P-3). At the
  console's stop every engine is closed without waiting for a call still running (no wait goes into any act, M-12);
  what such a call then answers is NOT measured. A-4's arithmetic is said with
  them: the table's bound is set so that ten connections of each store open fit half the process's open files, and
  each engine taken out holds its connections until its last call ends, so the files held are at most (the stores
  open + those taken out) times ten - the other half of the limit is what they may take; NOT measured. A store opened
  and
  not kept is closed on every path, a failed second read of the directory among them (I-3). In the narrow race
  where the customer is detached between the page's read and the act, a code and each private setting answer by
  the row - 409, as every other road does - whether the console still holds its engine or has let it go (I-3). The
  console writes nothing into a store that is not serving (ADR-0023 K-5): each of its acts on a customer's store - a
  code made, each private setting, a first administrator's code, an operator's entry, a line paid or owed - judges
  the row before its first write, whether or not the console holds its engine, so that a code's act on a customer
  detached writes no line in that customer's record; a line owed to a detached customer waits, owed, in the
  directory. Between the row's read and the write a detach can still fall (no transaction spans the directory and a
  store, decision 5): a narrow race, said. The customer's own calls (its endpoints' lines, its pages) are not judged
  by the row at each call: until the console's next pass they go to the engine it holds (Q-15), as said above. The
  detach's time is the machine's clock where the command ran, the mark's
  time the console's: each machine's own clock, so "let go at" may read earlier than "detached since" where the
  clocks are apart (H-4). One console serves one directory (Q-14): where more than one runs, the mark of one is not
  the word of another, and destroy then goes by `--console-stopped` alone; more than one console is NOT measured.
  Only `stores --check` reads the findings of an installation holding a detached customer and no provider: it is
  not plain, so no organisation's page shows them (Q-17). The timer's passes skip it without
  a finding; its own open findings are shown under a head of their own by `stores --check` and are not counted in
  its ending while it is detached; attached, they count again (F-9). The master page and the provider's report say
  "detached since ..." and offer no act on it. Detached does NOT mean moved, copied, deleted or handed over.
  `raqib2 server store-attach` serves it again, only where its store opens as that customer's own store of this
  form and its key (where the directory keeps its identifier) reads well under that identifier; refused in words
  otherwise - an older store with its road, `raqib2 server upgrade-store --detached SUFFIX`. `upgrade-store` leaves a
  detached store as it is and names it; it moves one only when named by `--detached SUFFIX`, its line in the
  installation's record before and after, and in its own once it is of this form. `db copy` refuses an
  installation that holds a detached customer.
- **Handed over** (`raqib2 server store-export --organisation SUFFIX --to sqlite:///FILE`, then `store-detach`):
  the customer's store copied into a new SQLite file, whatever its own kind, its record's `begun` line of the export
  among its rows. The export is a record, not a store (F-8): it carries no sessions, and the password verifiers
  and spare codes' digests, the endpoints' credential digests and their enrolment tokens' digests are set empty,
  the enrolment tokens are not carried, and the reading tokens are ended as a copy ends them (ADR-0020 decision
  19); the manifest names each by kind and count, and the compare leaves those fields out as the copy's does. Who
  needs the verifiers as evidence has the store itself on its own partition (decision 3). The file is compared as a
  copy is (the small tables whole as carried, the large ones by count, each run's head worked out again, the
  record's own check), carries a mark that it is an export for good, and the product refuses to open it as a store
  to serve. It is a logical copy in NIST SP 800-86's sense, not an image: the rows that are, not rows deleted, free
  pages or slack; an image of the partition is the administrator's act, with tools and a write blocker of their
  own - the product is no write blocker. The store is opened for reading alone (SQLite read-only, a database
  server's session read-only) and read in one read held from the start to the end (a writer waits). It is never
  written over a file, nor inside the state, a stores' folder, a customer's folder (judged by its real path, so a
  folder that is a link to the customer's own volume is judged where it leads) or the key folder (H-3, S-10). On a
  database server the act does not know the state's folder and no customer's store has a folder there: only the key
  folder is judged, and writing the export onto a volume of another customer's is the administrator's to avoid. Its manifest (`FILE.manifest.json`,
  0600) is written last - whole, then given its name; no failure leaves a manifest beside no file - and is said on
  the terminal: the file's SHA-256 (the 2006 text names SHA-1 and MD5; SHA-256 is taken as the stronger), the
  product and its version, the store's form, the time (UTC), who at the machine, the count of rows of each table,
  the head of the record, of the findings and of each run, and what is not carried; the manifest's own SHA-256 is
  said too, to be sent by another road, and both digests are in the closing lines of both records. For a detached
  customer on SQLite the store's own file's SHA-256 is taken before the export and after it, both in the manifest,
  and the export is refused - its file removed - where they differ; for a store being served, or on a database
  server, the export is one read and the source's digest is not said. Second-factor keys, the output's token and
  the client secret stay sealed and are void outside the installation; the customer's key is not handed over. The
  file carries the time of its own making; each line's time lies in its row and is carried as it is. What becomes
  of the file after is its holder's own record. Handed over does NOT mean removed: the store stays until destroyed.
- **Destroyed** (`raqib2 server store-destroy --organisation SUFFIX --cannot-be-undone`): only of a detached
  customer whose console wrote that it let go of its store, or with `--console-stopped`, the administrator's own
  word that no console runs, written in the line - a count of seconds is not evidence; on a database server it is
  refused in either case while another session is on the customer's database, as the split refuses (F-5) - the
  count read on the very connection the act first made to that database, with no wait and no retry (H-5); it
  leaves out the server's own autovacuum workers, by the kind the server gives each backend, and nothing else; the
  column it reads is PostgreSQL 10's and after, so PostgreSQL 10 is the least for it (before 10 the read fails and
  the act is refused), and PostgreSQL 16 alone was measured (G-5, H-6). On SQLite it is refused unless the file
  holds that customer's store alone (F-7), and it takes the store's exclusive lock twice - at its last check,
  refused there with exit 2 where the lock cannot be had (another connection reads or writes it), and again at the
  removal, held to the unlink; a lock lost between the two takes ends the run 1, with nothing removed and the words
  to run it again (I-6). On Windows a file held open is not removed, so there the lock is let go just before the
  unlink: written for, and NOT measured. A connection of another process that holds the file open idle and takes no
  lock is not seen by it, and could still write to the file removed - that is why the console's word that it let go
  is asked first (H-3, S-2). On a database server the act makes no wait: a command run just after another can be
  refused because that command's own session is still ending at the server - the refusal's words name that cause
  beside a console that still holds the store, and say to run it again (I-5); NOT measured on a real server. Where
  the customer's database cannot be used at all, destroy is refused, `--store-gone` or not, since nothing can be
  known of its store; where its server answers that the database is not there (read in the server's own list of
  its databases, from the directory's connection, where the directory is on the same server), that is no store
  found and `--store-gone` is its way. Name the host and the port in both addresses - the directory's and each
  customer's - for this reason: the same server is told only where both addresses - the directory's and the
  customer's - name one host and one port named in the address itself, alike (K-3); where either names its server
  another way (a service's name, an address of a host apart, a host or a port in its query, a list of hosts, a
  socket's folder, no host or no port at all), the server cannot be told: the database is never read as not there,
  and destroy stays refused, under `--store-gone` too. One host and port that stands before more than one server (a
  pooler that routes by the database's name) cannot be seen by the console: `--store-gone` is not for such an
  installation; NOT measured. Where that cannot be told, the way is an empty database of that name made at the
  machine, then `--store-gone` (I-5). One act
  at a time on one customer at the machine - the administrator's to keep, enforced by nothing; the acts at the
  machine stay outside the console's count of its calls (K-7): no lock is taken across acts; destroy reads the row
  again just before
  its store's removal and is refused there (ending 1, nothing removed) where it is no longer detached, and writes
  the row destroyed only where it is still detached - where it is not, the closing line says truly what this run
  removed and names no second run (I-4). Two acts truly at once are NOT measured. It is refused, before
  anything is removed, where no store is found where the directory says - no file, or a database that holds no
  store: nothing is removed, and a volume not mounted is one cause (H-2). The one way past is `--store-gone`, the
  administrator's word, written in the line: no store is then said as removed. On SQLite a file at the store's own
  path that holds no table at all (no bytes, or emptied) is the store's own: the run removes it and says it as
  removed and as holding no table, and only then writes its row; a file there that holds what the product did not
  write (or a link, or a folder) is never removed - the run fails before its row and names it; so no run ends done
  with a file at the store's path (M-1). A file there that the database library could not read is named as not
  read, with the kind of the failure, never as written by another, and is not removed; a file of no table that
  holds anything else of a schema (a view) is not a file of no table and is never removed; what lies at the path
  is told to be a real file before it is read, and a link is never followed (ADR-0023 N-6). Without `--store-gone`
  too (O-2): on SQLite what lies at the customer's store path is told a real file before anything reads it, and a
  link, a folder or anything else there is refused before anything is begun, named and never followed; at the act it
  is told so again before anything opens it (P-2) - each thing of the run that opens it has a look of its own, the
  reading of what it holds, its lock's first try, the run's begun line in its own record and the reading of its
  accounts' names too (Q-2) - and at the removal itself only a real file is unlinked and said as its store's file, so
  no destroy says a store's file was removed where what it removed was a link; nothing holds the file between a look
  and what follows it, so two acts at once on one customer at the machine are the administrator's to keep (K-7, N-10);
  and a look that fails otherwise than "not there" - a folder no longer entered, a part of the path that is no folder
  - is a refusal of the run in words, never read as nothing there: nothing is removed, and where the run's begun line
  was written its closing line is (R-1). The side files found in its folder are removed and said, and so is a folder
  of the policy's judging left there (L-1, M-12); one of these that cannot be removed fails the run before its row,
  named. The customer's folder is then left as it is, and said so (it may be a mount point), or said as not there
  where it is not. In
  every run each thing is said as removed only where this run removed it, at its own removal - the store's main
  file as soon as it is unlinked, a side file that could not be unlinked named apart.
  Under `--store-gone` a side file found in its folder (a journal, a WAL) is removed as the store's own, said at its
  removal; one that cannot be removed fails the run before its row, named, with the words to run it again with
  `--store-gone`: no row is written destroyed while a file of the store is known to remain (K-6). The store's main
  file is known as removed at its unlink, whatever fails after it - the closing of the store's lock too: the run
  then ends FAILED in these words, naming `--store-gone`, never in a trace (M-8) - so no run that removed it says to
  run again without `--store-gone`; a run on a database server that fails after its row says on the terminal that its
  database is to be dropped at the machine; a key's file found where the directory keeps no identifier of it is
  said so, and no identifier is named (K-4).
  It removes in this order (I-2): the store, the row, the key's file, the sign-in counts. A run that fails before
  the row says to run it again - with `--store-gone` where this run removed the store - and the key's file is still
  in the folder for that run, so it is tied by it as before; a run that fails after the row never says to run
  again (no customer of that suffix is left to act on): it says what is left and how that ends - the key's file,
  named by its identifier, to be deleted at the machine; the sign-in counts, which end by themselves, each swept at
  a sign-in once its window has passed. The words on deleted blocks are in the closing line only where this run
  deleted a file; under `--store-gone` on a database server the database, holding no store, is still named as to
  be dropped at the machine. `--key-lost` given where the key's file is in the
  folder is refused (S-4), and asks for `--keys`, the folder it was looked for in. Its store deleted (on SQLite its
  file and its folder; on a database server its tables dropped - its database, named without user or password, is
  to be dropped at the machine, or its cluster, for the console's role holds no right to drop a database, ruled
  B); its key's file deleted where the folder holds it under the identifier the directory keeps - where it does
  not, destroy is refused before anything is removed, and `--key-lost` is the one way past, for a key truly lost:
  its line and words say that the key was not found and not deleted, and that a copy of it, wherever it lies,
  still opens the sealed fields in every backup (F-3); every operator's session bound to it unbound; its first
  administrators' codes, its owed lines and its key's identifier removed from the directory; the sign-in counts
  kept under its suffix for its accounts' names removed, by the installation's counts' key in the key folder
  (F-9) - where they were not looked for (no `--keys`, no counts' key in it, the store gone, a read that failed),
  the words say so and why, never "none removed" (S-8); its open findings of the installation ended; and its row kept as destroyed with the day alone - its name
  and suffix free again: every token, credential and record line carries the customer's identifier, never its
  suffix. A destroyed row is no customer: it is out of the master page's paging, the provider's report and the
  count that says whether an installation is plain, and is listed apart (F-6); where more are kept than a list shows, those beyond are counted and said (S-7). The
  closing line holds who at the
  machine, when (UTC), its suffix and id, its store's kind, what was removed, the method, and the product's
  version. Destroyed means **deleted, not sanitised**: none of NIST SP 800-88's three acts (clear, purge, destroy)
  is made - a file removed leaves its blocks on the device, and every backup made before (of its store, of the key
  folder, of the whole state) still holds it. Its key deleted, where it was, is not a cryptographic erase of its
  store: the store's lines lay on the device unsealed, and the key sealed a few fields alone, unreadable only where
  no copy of the key is left - a backup of the key folder is such a copy. On a partition, a volume or a device of
  the customer's own (decision 3) the machine's administrator can sanitise the whole of it and touch no other
  customer; the sanitising, its verification and its certificate are the administrator's, under the
  organisation's own programme. The product issues no certificate of sanitisation.
- **The key's command** (`raqib2 server customer-key --organisation SUFFIX --keys DIR`, E-5), for a customer with
  an open key finding: `--reseal-from FILE` (a key that opens its fields - the old factor key, or its own key
  brought back from a copy; read after the owner check) opens each field its key does not and seals it under the
  customer's own key, a new key made only where no key file is held (its identifier kept in place of the one
  before), compared opened; it refuses before anything is written where the key given opens none.
  `--clear --cannot-be-undone` sets empty every field its key cannot open, counted by kind before and after:
  second factors are taken away whole and enrolled again (every session of such an account ended - none is left
  signed in by it), the output's token and the client secret are given again on their pages; where no key file is
  held a new one is made. Clearing that would leave single sign-on with no break-glass administrator is judged
  before any key is made, and refused with nothing changed (sso-off first). It never deletes nor writes over a key
  file that is there and is not the one the directory names: that file is put back or moved aside at the machine
  first. Each way reads every account's fields and ends the finding only where that read finds no field unopened.
  The key's file is never printed and never read from a page.

How long lines are kept is still not ruled (ADR-0016 decision 8, B-5 i). The acts' times, measured on a store of
100,000 lines (on a virtual machine of 2 processors and 7.8 GiB, Ubuntu 24.04, SQLite and PostgreSQL 16,
docs/measurements/2026-12-15-stores.md): detach, attach, the key's command and destroy each under half a second;
the export some 16 s on SQLite and 18 s on PostgreSQL, a file of 183 MiB. NOT measured here: a destroyed
customer's blocks on a real device; a detach while a console on another machine runs; a
real agent across a detach and an attach.

## A case and its export with a manifest (ADR-0017, P5.2)

The Cases page holds the organisation's cases: a case is a named set of its kept lines, the server's own findings and
runs, with notes. An analyst and an administrator make one, add to it from a timeline or a search (what the page shows,
by order numbers, a run by its id, in a posted body - what is taken out of the field is not added), add notes (never
changed), close it (asked again: it cannot be undone) and make a new case from a closed one, with its items. An auditor
reads. A case holds at most 2000 kept lines, 2000 findings, 500 runs, 48 MiB of lines and 200 notes; past a bound an
adding is refused whole, naming the bound. A case's name and a note refuse the controls (below 32, and 127 to 159) and
the characters that reorder what is read (ADR-0017 A-6). A case is never deleted. Each act is one line of the record, written in the act's own
transaction; opening a case's page is a reading, under the same bound of an hour as a timeline and a search. The store
is of its eighth form: four tables, keyed by the tenant first, copied by `raqib2 db copy` and compared row by row; a
store of the seventh form is moved forward by `raqib2 server upgrade-store` (above), nothing held changed.

Exporting a case is a guarded act (the password again, and the code where the second factor is on) of an analyst or an
administrator. The archive is made in memory and given once as the answer's attachment - never written to the
server's disk, never kept: each kept line byte for byte in a file of its own, with the server's columns beside; the
case's findings and the links of their chain over its range; each run's count, lines held whole and chain value; the
record's lines of the case's acts; the case and its notes; when, by whom, the export's number and the heads of the
record and of the findings then; fixed words of what it is and is not (ABOUT.txt); and MANIFEST.sha256, which
`sha256sum -c` reads from inside the archive's folder. Nothing is signed. The manifest's SHA-256 is shown on the case's
page, written in the record and said in a finding of the server's own (kind "case exported"), which leaves by the
output where it is on: a manifest proves nothing to a reader who did not receive that digest by another road. An
archive is at most 64 MiB, made within 120 seconds, two at once; past a bound nothing is given and the refusal is a line
of the record. Only a closed case's archive is called final.

`raqib2 verify ARCHIVE [--file ENDPOINT FILE]... [--digest SHA256]` checks an archive offline, on the standard library
alone (it imports nothing of the server or the engine): the entries counted from the archive's end record before any
is parsed, the names against the manifest, each file's SHA-256, each line's digest, the findings' chain over the
range, the record's lines and their links between neighbours, and, with an endpoint's own files (one or more), each
run proved by the file that makes its chain value and each kept line among the lines a file's runs counted - what no
file given proves is said apart as not proved, never as disagreeing. It ends 0 where it agrees and the manifest's
digest is the one given, 3 where it agrees with itself and no digest was given, 1 where it does not agree, 2 where it
cannot be read (in words, never a traceback); its last line names each check not made - among them a finding's alarm
and moment, which its chained line does not hold, and the store's own check written in export.json, the server's word
of itself. The archive's runs are as at the export. The making's 120 seconds are judged between the store's reads, and
the two at once are counted in the console's own process (ADR-0017 A-4). A search's next page carries its words in a
posted body, never an address, and its seal ends an hour after its opening (ADR-0017 A-8, G-4, G-5). Measured (P5.2, on SQLite and PostgreSQL, a case at its
bounds): the export's time and bytes, in docs/review/2026-12-08-P5.2-questions.md. Not measured: another system's own
unzip; other databases; a case over millions of rows. Later: the agent's run kept with each line; an export by an API
token; a second administrator for the heaviest exports.

## The collection on request (ADR-0021, P8.1)

What a collection is: one request, of one endpoint of the organisation, for one open case, for the lines of the engine's
events file over one span. It reads that one file, which the agent already reads, and nothing else - never a path the
server names, never another file, the inventory, memory or a process. Nothing on the endpoint is stopped, changed, run
or isolated (D-1). What it is not: a response action, a live shell, a standing stream of every line, a collection
across many endpoints in one act, or a collection by a reading token. It is a stated exception to D-12 (the server keeps
the alarms alone), the commander's to overrule: collected lines live only inside their case, in a table of their own -
never among the kept lines - so the timeline, the search, the reports, the output and the reading API never read them
(a test holds each of those reads byte for byte the same before and after a collection is held); the reading API's
`cases` gives a collection's number, state and counts, never a line. They go when the case's data goes: retention is
not built, and until it is they stay.

Who asks: an administrator alone, from the case's page, by a guarded act (the password again, and the code where the
second factor is on): the endpoint by its name, the span (its start and its end in the one written form, by the
server's time) and a reason of 8 to 500 characters. An analyst works the case and asks an administrator; an auditor, a
reading token and a provider's operator not entered as the customer's administrator ask none. There is no second
administrator's approval - an organisation of one administrator must be able to collect: the guarded act, the record's
line and the telling of the person stand in its place. The asking writes, in one transaction, the request, the reason
as a note of the case (never changed) and one line of the administrators' record - who, the case, the endpoint, the
span, the bounds and the reason's SHA-256 and length, never its text; nothing reaches the endpoint before it commits,
and where the line cannot be written the asking is refused. Withdrawing (an administrator's, not guarded: it weakens
nothing), the endpoint's first answer and the end each write one line of counts and digests, never a line's content.
Closing the case ends what it holds in hand.

How it travels: the endpoint learns of a request only in the answer to its beat, and only where its beat said
`collects: 1` - the endpoint's service alone says it, where its road to the person stands; `raqib2 agent run` alone
never says it and is never asked. The agent judges the request whole (one not of its form is refused in a fixed word),
takes the smaller of each bound and its own, and gives in `POST /api/v1/collected`, on the same server, wire and
credential as its lines: a pass sends its lines first and then one part at most. No new port is opened and no new
destination called; the capture path makes no call. A part is taken only where it answers a request of that
credential's organisation, made for its endpoint, in hand, before its end, the next part in its order; anything else
gets one answer (404, "no such collection") and is a finding of the server's own for that endpoint ("collection answer
to no request", an alarm), at most 100 an hour, past which one line counts the rest.

The person is told, before a line leaves: the state's answer on the road of ADR-0015 carries for 30 days one fixed line
- that the organisation collected this machine's watcher's lines, for which span, when asked and how many lines were
given - and each person the service answers gets it with their notices (`raqib2 status` says it; kept running, it hands
it to the system's notifier). A policy that shows no notices does not silence it. It never says the case, the reason or
who asked. Where the road does not stand nothing is given.

Where a span falls: the store keeps, for each agent's run, a mark of its fold at every 4096th line it counts and at the
first line it counts in each clock hour - a value, never a line. At the asking the span is turned into places of the
endpoint's present run between two marks (the latest before its start; the earliest at or after its end, or the run's
count at the asking). Where no mark reaches its start - lines counted before the twelfth form - the endpoint chooses
the places by each line's own time, said "chosen by the endpoint's clock". Lines not counted when asked are given after
the others where their own time falls in the span, said apart, and never proved.

What proves the lines: the agent gives the fold of its run before the first line given (its own word) and the digests
of the lines after the last one given up to the mark; the console folds from that value through the lines and the
digests and compares with the server's value at the mark: "proved - these are the lines the server counted at these
places", "does not agree", or "not proved" (no mark within the bound of digests). The engine's own prev is checked line
by line, and each alarm line the server holds of those places must be among them. What it does not prove, said on the
page and in the archive: the lines are those the endpoint sent when they were counted - not that they are true; an
endpoint held by the one investigated when the lines were written gives a rightly chained record of what it liked
(T-5); one held at the collection can refuse, say the file gone, or give lines not yet counted that prove nothing; a
server that is taken can write any mark (T-9). The proof rests on SHA-256 and on a store not changed. Wherever the
proof is said - the page, `collections.jsonl`, the head of each `collected/N/proof.jsonl`, the reading API's
`alarms_unchecked` and `raqib2 verify`'s answer - the word that the alarm lines the server holds were NOT checked goes
with it, with why: places given as digests alone or not given, a cut at a bound, lines kept before the server kept
their places, no line given, places chosen by the endpoint's clock (alarm lines of the span outside them not looked
for), or the collection stopped before its end was judged (ADR-0022 A-17, A-20). The verifier takes that word, the
value before not agreeing and an alarm line missing from the console and does not judge them; it says so. A collected
line that holds a line feed is refused at its part - the one answer, and a finding with an alarm - and by the store, so
that no line's bytes can break the archive's one file of lines (A-19). The agent holds its own copy of every bound of a
collection - its lines, bytes and digests and a part's lines, bytes and digests - and takes the smaller of each and the
server's; a span's thirty days are measured from the agent's own clock when the request came, never from the time the
server says it was asked (A-18). A fault of the collection's own work - a read of the file among them - ends it with
its word and never reaches the lines' answer or their pacing (A-20, G-6).

Silence is an alarm: a collection ends given whole, given in part or not given, and each of these is a word of its own,
never empty: the span older than the file holds (its first line's time), a gap inside the span (the server's own gap
findings of the endpoint in it, and the engine's holes among the lines), a silence of the engine's heartbeat past two
of its beats, a line whose prev does not follow, a fold that does not agree, a cut at a bound (named), not counted when
asked, chosen by the endpoint's clock, the run asked not the one the agent reads now, the file not there or not
readable, refused by the agent (its word), withdrawn, the case closed, not answered by its end, the endpoint's agent
does not take collections; an empty span given whole says the times of the lines seen around it. An older agent never
says `collects`: the asking says so at once and nothing waits; an agent that stops saying it ends what waits; a new
agent with an older server is never asked.

Secrets (O-7 open, the careful side): nothing is masked on the endpoint - a masked line would not fold. A collected line
is shown on its case's page alone, as text with each byte past printable ASCII escaped, never followed or rendered,
paged at 200, to the roles that read the case. No log, error, record line or finding holds a line's bytes. The export
carries each collection's lines exactly as given in one file (`collected/N/lines`, each line and its end, in the
places' order), each collection's request and words (`collections.jsonl`) and its proof (`collected/N/proof.jsonl`: the
value before, each line's place and digest, the digests after and the mark), all under the manifest; ABOUT.txt says that collected lines are the endpoint's word and may hold paths
that name people and secrets the engine did not mask. `raqib2 verify` folds each collection offline and says proved,
does not agree or not proved, by the console's words. A case can always leave: the asking is refused, in words,
where the case's bytes held, with the most this collection and the others not yet ended may bring - lines, and 128
bytes for each row of a proof - would pass the case's 48 MiB (which leaves 16 MiB of the archive's 64 for its findings,
record and the rest); a collection whose places are known is bounded by them.

The store is of its twelfth form: the tables of collections, collected lines, runs' marks and what an endpoint said of
collections, keyed tenant first; moved to by `raqib2 server upgrade-store` alone (marks begin at the move). A copy
carries them whole; a collection still in hand arrives ended by the copy, not answered.

Amendment A (P8.1b). The endpoint holds decision 5's bounds itself and takes the smaller of each and the server's; a span
past them is refused whole, in the fixed word: a server that is taken asks no more than an honest one. Where the server
holds the places, `given whole` is said only where the first place asked was given first and every place of the span as
a line; anything less is `given in part`, its word naming the places given as digests alone or not given, and `empty` is
said only where the server's own places, or the endpoint's clock where it chose them, say so; the endpoint's value
before is checked against the server's mark at the first place where one is held. Each line the server keeps whole
holds its agent's run and its place, from the twelfth form on, and the held alarm lines are found among those given by
them; wherever that check was not made - places given as digests alone, a cut, lines kept before their places were,
no line given - a word says so and why. No heartbeat within two beats of either edge of the span, or none at all, is a
silence too. The agent says each of its cuts, the lines not counted when asked among them, and a line too long to read
by its place; a full part goes on in the next. That the person was told is written to the agent's state file before
the first part leaves, and the telling is made again (where the road stands) before each part after a restart. The fold
from the file's start goes at most 100,000 lines a pass, on at the next. A part's failure never holds back the lines:
refused, the collection ends at the agent, said; another failure is tried again, five times at most. A part whose answer
was lost is answered as taken when sent again; a part of this endpoint's own collection that ended at the server is a
finding without an alarm, an id not held or another endpoint's one with an alarm; what was counted past the hour's
bound is said by the timer. A beat without `collects` ends nothing at once (a road's blink, a service's stop, a
reboot): what waits is ended "the endpoint stopped taking collections" only after 24 hours without one beat that says
it. The console and `raqib2 verify` judge a proof by one function of the code. A beat reads first, and writes and takes
the organisation's lock only where what it says of collections changed or a collection is in hand; a line counted
costs no read more for its mark (the run's last mark is read with its count). The marks are kept until retention is
ruled (ADR-0016 decision 8). Measured again (P8.1b, 3000 lines each): the taking-in of a line counted, 2.73 ms without
marks and 2.58 ms with them on SQLite, 3.35 ms and 3.61 ms on PostgreSQL (P8.1: +17% and +27%); a case at its bound
of bytes with the collections its asking let in (2160 collected lines, 34,560,000 bytes) exported in 0.12 s on SQLite
and 0.31 s on PostgreSQL, an archive of 34,902,510 bytes.

#### A collection's bounds

| bound | value | what it bounds |
|---|---|---|
| `COLLECT_SPAN_HOURS` | 24 | a span's hours at most |
| `COLLECT_BACK_DAYS` | 30 | the days before the asking a span may begin, at most |
| `COLLECT_LINES_MOST` | 20,000 | a collection's lines |
| `COLLECT_BYTES_MOST` | 8,388,608 | a collection's bytes of lines |
| `COLLECT_DIGESTS_MOST` | 100,000 | the digests after a collection's lines, for its proof |
| `COLLECTIONS_MOST` | 20 | a case's collections |
| `CASE_BYTES_MOST` | 50,331,648 | a case's bytes, of kept and collected lines together |
| `COLLECT_ENDPOINT_MOST` | 2 | collections waiting of one endpoint: one in hand, one more |
| `COLLECT_TENANT_MOST` | 20 | collections waiting of one organisation |
| `COLLECT_A_DAY` | 50 | collections asked by one organisation in any 24 hours |
| `COLLECT_BEGIN_HOURS` | 72 | the hours an endpoint has to begin to answer |
| `COLLECT_GIVE_HOURS` | 1 | the hours from a collection's first part to its last |
| `COLLECT_PART_LINES` | 500 | a part's lines |
| `COLLECT_PART_BYTES` | 1,048,576 | a part's bytes of lines |
| `COLLECT_PART_DIGESTS` | 10,000 | a part's digests |
| `COLLECT_REASON_LEAST` | 8 | a reason's characters at least |
| `COLLECT_REASON_MOST` | 500 | a reason's characters at most |
| `COLLECT_STRAY_AN_HOUR` | 100 | an endpoint's answers to no request written in an hour |
| `MARK_EVERY` | 4,096 | the lines of a run between two of its marks, at most (and one each clock hour) |
| `COLLECT_STOP_HOURS` | 24 | the hours an endpoint that said collects may not say it before what waits is ended |
| `PROOF_ROW` | 128 | the bytes at most of a row of a collection's proof, counted at the asking |

The bounds are chosen, not measured, the narrow side; each is named once in the code (the store's one list), and this
table is held to that list by a test. Measured (P8.1, in process; the numbers of P8.1, but where P8.1b measured them again, above): the whole road on SQLite
and PostgreSQL - asked,
recorded, answered in the beat, given in parts, held, proved, exported, verified - each refusal and each word above,
two organisations alike; finding a place by folding an engine's file of a million lines from its start, 12.4 s
(329,555,519 bytes, SQLite's machine); the taking-in of a line counted, 2.70 ms without marks and 3.17 ms with them on
SQLite, 3.63 ms and 4.61 ms on PostgreSQL (3000 lines); an export of a case at its bound of bytes with six collections
(2880 collected lines, 46,080,000 bytes), 0.23 s on SQLite and 0.49 s on PostgreSQL, an archive of 47,619,547 bytes
(tests/measure_collect.py). Not measured, and said: any of it on Windows - the same code is the agent's and the
service's there, the road to the person the pipe, and GitHub's runners are not running (ADR-0015 D-0); a real machine
with a person at it; a file of many days; a fleet asking at its bounds; a proxy before the console. Later: masking
(O-7), signing each request (O-11), retention, a bound on the engine's events file on the endpoint.

## General reports, with statistics; an organisation's own time (ADR-0018, D-14, D-21, D-22, P6.1)

The Reports page holds six reports, fixed: the fleet's sight; alarms kept by rule, by level, by technique as declared
(declared none and not read are rows of their own) and by program; the same by endpoint and by the group each endpoint
is in now (said as now); protected places - reaches by endpoint and by rule, and places by state as each endpoint last
said them, never a label; the administrators' acts by kind, from one fixed table of the record's own words (a line of no
known form is counted as other, never dropped), with whether the record's chain over the span is whole; and notices to
persons (the totals each endpoint last said since its service began - not of the span, said so) with the cases made,
made anew, closed, exported and the exports refused. A span is a first and a last day of the organisation's own
calendar, cut by day (at most 92 days), by week, by month, or as one period (at most 366 days); a piece not over is
marked so, and a day the clocks change is said with its hours. Every row of time carries its sight: the server's blind
minutes (each absence with the hold after it), the minutes past the timer's last pass, and the endpoints silent for part
of it with their silent minutes; a row that counts nothing over a time not wholly seen says so, never nothing alone. A
heartbeat is not kept, so an endpoint not judged silent is not shown as heard. Before anything is counted the span is
measured on the store's indexes: past a million kept lines, or two hundred thousand findings or record lines, it is
refused in words to narrow it; each measure stops at its bound and one more, so a refusal costs bounded work. A table
shows at most two hundred rows by count and then name, and one row of the others with their number and their sum; the
console's own rows (not read from the line, declared none, a group not kept, all) are kept apart from rows named by
what an endpoint or a person chose, and marked so. A day out of the range a report cuts, and a fault of the store's in
the making, are said in words, never as a fault page, and the reading is still written. The record's chain over a span
is checked whole in the store's batches, or said as not checked whole. Every read is the seat's tenant's alone.

Each organisation, and the provider, has two reports made at once at most, and the whole server four; a refusal of
the server's own says it is busy and nothing of whom. On a server of many organisations one's makings can still delay
another's: they share the server's processor and its database. The hour's bound of readings is judged before a report
is made: an account at its bound costs no making.

Administrators, analysts and auditors read reports, and a provider's operator inside the customer entered. A report is
shown, or taken as one file: comma-separated, UTF-8, every cell quoted, made in memory and given once, never written to
the server's disk; its head says the report, the organisation, the span, the zone its days were cut by, when and by whom
it was made, and the sight over the span. A cell that would begin a formula is given a leading `'`, and controls and the
characters that reorder what is read are replaced by U+FFFD; the head says how many of each. Opening a report and
taking its file each write one line of the record - who, the kind, the span, the rows - under the hour's bound of
readings; a span refused at its bound is a line too. A cell is marked where, after any leading blank of any kind, it
opens with = + - @, their wide or small forms or the minus sign, or with a tab or a line's end (ADR-0018 A-1). A report by endpoint or by program is knowledge of a person's
doings (T-16): allowed, recorded, and the page says so. Nothing is scheduled, mailed or sent.

An organisation's own time is its zone, by its name in the common list (Asia/Muscat), and the day its week begins:
`raqib2 server init --zone ZONE --week-start DAY` and install-server.sh's `--zone`, `--week-start` give it when the store
is made (UTC and Monday where none is given); its administrator changes it on the Settings page, a recorded act. The
zone is read by the standard library's zoneinfo from the system's own data: a zone the server does not know is refused
in words, and on a system with no data of zones only UTC is taken (on Debian and Ubuntu that data is the package
tzdata). What is kept stays in the server's one time; the zone decides where a report's day, week and month
begin, and every report says it.

A time shown (ADR-0025). Every kept time a page shows - printed by its template, or inside words the console makes -
is shown in the page's own zone, as the day, the time to the second and the zone's offset from UTC at that instant,
always with the offset (2026-11-28 14:00:00 +04:00); the kept form stands in the page's markup alone, in the `time`
element's `datetime` (2026-11-28T10:00:00.000Z). The zone is the page's: the provider's own pages (its customers,
its record, its reports, and the installation's page where a provider is) in the provider's own time, whoever is
seated, an operator entered into a customer too; every other page of an account, or of an operator entered into an
organisation, in that organisation's zone; a page with no seat (signing in, the first run, a fault) in UTC. Each
page that shows a time says once, at its head, which zone its times are shown in, whose it is, and that they are
kept and sent in UTC; a zone that cannot be read, or that the server's system does not know, shows the page in UTC
and says so, never a zone guessed, and the journal says it too: one line for each kind of failure for the life of
the console, naming no customer. A kept time that cannot be read is shown as it is kept, marked. On a day the clocks
change the offset tells two instants an hour apart.

Words made at the page with a time in them, each such time in the page's zone (ADR-0025 A-1): the server's timer late
(Fleet, Findings, the timeline, a report on its page); an installation's finding at a page's head; how far back a
search at its bound read; a silence, a reading refused until an hour's end, a zone or a token set; a collection's
words of what was not given (a silence inside its span, the lines seen around an empty one, the file's first line); a
reading token's last hour; a certificate refused on the Installation page; the row of a customer detached on the
provider's report and on its page of customers. The page's road alone makes the shown form (B-1): what leaves holds
the same words as before, their times in UTC - a report's file, a case's export, an output's lines and the reading
API's answers, a report's words in them too (that the server's timer is late, and silence not being judged). A value
kept where a time stands that is no time - the word of a certificate of the unit's own, on the Installation page - is
shown as it is, and is never marked as a time not read (B-3). Kept words are never rewritten: a record's entry, a
finding's detail, what an agent said of itself (why it is blind) and an engine's own line are shown as they were
written, a time inside them standing in UTC with its Z, and the page's line says so. Not in a zone: a report's days,
weeks and months, which are the zone's own already (cut by it), the day a customer was destroyed, the example of a
form, and a span as a person typed it, given back in its field.

A time typed in a form (the timeline's and the search's span, a collection's span) is read as before, in UTC
(2026-11-28T10:00:00.000Z), or with its own offset (2026-11-28T14:00:00+04:00), turned to the instant it names; a time
with no zone and no Z is refused, never read as the organisation's. The form's words show both, the organisation's
present offset as the example. A span typed on the timeline or the search is given back in its field as it was typed,
its offset with it (B-4), and stands so outside the page's zone; one refused is not said back. The reading API takes
the one UTC form alone, as before.

What never changes with a zone: every time kept, chained, sent, exported or logged - the store's rows, the record's
lines and digests, an output's lines in each form, the reading API's answers, a case's export and its manifest, a
report's file, the journal - each in UTC in its kept form; no table and no column were added for it. Not built
(ADR-0025 decision 10): a zone of each person's own, the browser's zone, times in an endpoint's own zone, a
twelve-hour clock or a date in another order.

The provider's report (/provider/reports, the operators' alone) has one row for each customer, counts alone - endpoints
enrolled, alarms kept by level, endpoints silent and their silent minutes, the server's blind minutes, gaps and breaks,
cases made and exported, the administrators' acts - over a day, a week, a month or a period of the provider's own days
(its zone set on that page, or by `server init --provider --zone`). Each customer is read inside its own, one after
another; no read joins two customers, and each customer's store is its own (ADR-0023): each is read from its own
store, one after another. A customer that could not be read, or whose span was past its bound, is a row that says so; at most two hundred
customers are shown, the others in one row, not read. Each making writes in each customer's own record one line a day
of each operator - judged from that customer's own record, no list kept in the console's process - and then, where the
report is shown, its line of the installation's record (an operator's reading, under the same bound of an hour). A
fault partway through the customers' lines shows nothing; a customer's line written before it stands, for that
customer's data was read, and the next reading writes the lines not written (ADR-0020 A-11, Q-14). A making that
failed is a line of the installation's record that says so. Changing the zone is recorded, with the zone before and after (ADR-0018 A-11).

The store's ninth form adds the indexes by time the reports read by (the server's findings, the runs, the record, a
case's acts) and the tables of each organisation's own time and the provider's; `raqib2 server upgrade-store
--cannot-be-undone` moves an older store to it, nothing held changed. Measured here on SQLite and PostgreSQL at a
hundred thousand kept lines of one tenant (tests/measure_report.py): the time of each report, of a refusal at the bound
and of the ninth form's step, in docs/review/2026-12-08-P6.1-questions.md. Not measured: other databases; millions of
lines; reports beside heavy taking-in; what the new indexes cost a write. GitHub's run waits (ADR-0015 D-0).

## A program reads the console: reading tokens, and the API they read (ADR-0020, P7.1)

An organisation's own programs - a SIEM's puller, a script, a ticketing system - read the console by the API under
`/api/read/v1/`, each with a reading token. A token reads, and does nothing else: no route of this API writes anything
but the token's own counts and the administrators' record. It never opens a page (the pages never read its header), and
a session's cookie never answers the API (the API never reads a cookie). The endpoints' API under `/api/v1/` is another
door and stays as it was: an endpoint's credential or an enrolment token here, and a reading token there, are each the
one refused answer.

A token is made on the Settings page by an organisation's administrator alone, by a guarded act (the password again,
and the code where the second factor is on): its name (plain letters, digits, space, dot, hyphen, underline; 1 to 64;
one among the organisation's live tokens, whatever its case), its end (90 days by default, 366 at the longest, never
none), the kinds it may read, and its reader's longest quiet - "reads at least every N hours" - or the stated choice that
no reader is expected at set times; one of the two is asked at every making. An analyst, an auditor and the provider's
operators make none (an operator entered as an administrator neither): the provider has no token, across customers or
inside one. At most 20 live tokens an organisation. The token is `raqib2-read.TENANT.ID.SECRET`, its secret 32 random
bytes; it is shown once, on the answer of its making, and never again - the store keeps its id and the SHA-256 digest of
its secret alone, so a read of the database opens nothing. A token lost is ended and made anew. Ending is one button, at
once; a token past its end is refused at once, and the server's timer writes its end by its date in the record. An
ended token stays a row, so the record's lines still name it; its id is never given again. The page shows each live
token and those ended in the last 90 days: name, id, maker, made, end, kinds, its reader's quiet, last used (the time
alone - from where is not kept: it would hold the organisation's addresses in the store and its copies), not used for
30 days where so, the last hour's counts, failures this hour, state.

A request carries the token in its Authorization header alone, as `Bearer`. `GET /api/read/v1/{kind}/{number}` reads
one thing of the kinds read one by number; `POST /api/read/v1/{kind}` with a JSON body reads a list. Lists are posted
so that a filter - an endpoint's name, words searched - travels in a body and never in an address, where a proxy's log
or a history would keep it: not the custom of such APIs, ruled so (ADR-0016 A-8). POST here writes nothing. An address
with any query is refused (a token in an address is never taken and never said back); GET with a body, HEAD, OPTIONS
and every other method are 405. Each filter is of a fixed form and goes to the database as a bound parameter; no
field's name, operator or expression comes from the caller. A key not known or a value that does not fit is refused in
words and not said back. Times are the console's one form, UTC, ASCII digits (`2026-11-28T10:00:00.000Z`); a span
given is `since` (taken) and `until` (not taken), both or neither (the last day). A list gives at most 200 rows and a
`next`: a seal of the token, the organisation, the query and where it reads from, good for an hour from the list's
first page; send the same body with `"next": SEAL` for the page after. A restart of the server voids every seal: ask
the list again from its first page. A list that met its bound says so and how far it read. "Not read", "not seen",
"declared none", a blind time and a silence are words of their own, never null, nought or empty; each list over a span
says over what it read and what the server did not see (`sight`: the timer's word, the blind times).

What a token never reads: the kept line whole (a command or a secret in it would leave by it; a case's export gives it,
by a person), the administrators' record (report `acts` gives its acts as counts, with whether its chain is whole),
accounts, sessions, tokens, enrolment tokens, the output's settings, a person's tree, a finding's own words, and a
protected place's label - a summary of a protected place's rule is said in words of its own, and words searched for are
never looked for in it. The organisation comes from the token alone: no address, header or body field changes it, and
an order number, a case or an endpoint of another organisation is answered as one not held, in the same words, by the
same calls.

#### The kinds, their fields and their filters

| kind | fields | filters (in the body) | one by its number |
|---|---|---|---|
| `alarms` | order, endpoint, kind, received, engine_time, rule, level, techniques, program, summary, broken, not_read | since, until, endpoint, kind, rule, technique, level, broken, program, words, unread | yes |
| `findings` | order, kind, endpoint, at, alarm, blind | since, until, endpoint, kind | yes |
| `endpoints` | name, group, heard, state, blind, engine, policy | endpoint | no |
| `timeline` | source, at | endpoint, since, until | no |
| `cases` | number, name, state, made, maker, closed, closer, lines, findings, runs, notes, collections | state | yes |
| `reports` | report, zone, week_begins, grain, first, last, span, said, sight, timer, tables | report, grain, first, last | no |

Every field's type, every filter's form and every word a value not held is given by are the code's own lists
(raqib2/server/reading.py TYPES, FORMS; words.py READ_UNSAID), each held whole to the tables below by a test.

#### The fields' types

| field | type |
|---|---|
| `alarm` | word |
| `at` | time |
| `blind` | list of texts (an endpoint's), {from, to} (a finding's), or a word |
| `broken` | word |
| `closed` | time, or a word |
| `closer` | text, or a word |
| `count` | whole number |
| `endpoint` | text, or a word (of no endpoint) |
| `engine` | text, or a word |
| `engine_time` | time, or a word of not read |
| `findings` | whole number; one case by its number: list of order numbers |
| `first` | day (YYYY-MM-DD) |
| `grain` | word |
| `group` | text, or a word |
| `heard` | time, or a word |
| `jump` | word |
| `kind` | word |
| `last` | day (YYYY-MM-DD) |
| `level` | word, or a word of not read |
| `lines` | whole number; one case by its number: list of order numbers |
| `made` | time |
| `maker` | text |
| `name` | text |
| `not_read` | list of words, or a word |
| `notes` | whole number; one case by its number: list of {n, at, who, text} |
| `collections` | list of {number, state, lines, not_counted, bytes, proof, alarms_unchecked} |
| `number` | whole number |
| `order` | whole number |
| `policy` | {state, in_force, held} |
| `program` | text, or a word of not read |
| `received` | time |
| `report` | word |
| `rule` | text, or a word of not read |
| `run` | text |
| `runs` | whole number; one case by its number: list of {endpoint, run} |
| `said` | list of texts |
| `sight` | object of texts |
| `source` | word |
| `span` | text |
| `state` | word |
| `summary` | text, or a word |
| `tables` | list of {title, columns, rows, others, note, refused} |
| `techniques` | list of texts, or a word |
| `timer` | word |
| `week_begins` | word |
| `whole` | whole number, or a word |
| `zone` | text |

#### The filters' forms

| filter | form |
|---|---|
| `broken` | true or false |
| `endpoint` | an endpoint's name, exactly |
| `first` | a day, YYYY-MM-DD, of the organisation's own calendar; with last |
| `grain` | day, week, month or period |
| `kind` | of the engine's kinds (alarms), of the server's own (findings) |
| `last` | a day, YYYY-MM-DD, of the organisation's own calendar; with first |
| `level` | high, medium, low, info or hole |
| `next` | the seal a list gave |
| `program` | a program's name, exactly |
| `report` | sight, alarms, endpoints, places, acts or cases |
| `rule` | a rule's id, of the rule's form |
| `since` | a time of the one form, UTC; with until, or neither (the last day) |
| `state` | open or closed |
| `technique` | T and four digits, a sub-technique's three after a dot |
| `unread` | rule, level, techniques, time or program |
| `until` | a time of the one form, UTC, not taken; with since, or neither |
| `words` | 1 to 200 bytes the summary holds, whatever their case |

#### A value not held

| field | its own word |
|---|---|
| `next` | no next page: the list is whole |
| `closed` | not closed |
| `closer` | not closed |
| `held` | it said no policy it holds |
| `engine` | its engine's version not said |
| `jump` | no jump of its clock among the rows judged |
| `heard` | not a silence: no time last heard |
| `silent_as_it_began` | not silent as the span began |
| `others` | no other rows |
| `note` | no note |
| `refused` | not refused |
| `timer` | the server's timer judged through the span |
| `jumps_not_judged` | every run's last time on this page is carried by its seal: none let go |
| `proof` | not yet judged: the collection is in hand |
| `alarms_unchecked` | not yet looked at: the collection is in hand |

A value not held is its field's own word, never null, nought or empty; an empty list stays a list and says none by
itself (a line all of whose five things were read has `not_read` [], a span with no blind time has `blind` []).

#### A timeline's rows by their source

| source | fields after source and at |
|---|---|
| `line` | order, endpoint, kind, received, engine_time, rule, level, techniques, program, summary, broken, not_read, alarm, jump |
| `finding` | order, kind, alarm, heard |
| `absence` | order, blind |
| `run` | run, count, whole |

A timeline is one endpoint's, over at most seven days, newest first by the server's time; a next page reads each
source on from the last of its rows given, so no row is lost or given twice. It differs from the console's own page, as
ruled (ADR-0020 A-9): a silence is its finding and the finding of its hearing again, each with the time it was last
heard, not a row made from them, and whether the endpoint was silent as the span began is a field of its own
(`silent_as_it_began`). A jump of the endpoint's clock is judged among the rows read and across a page's edge: the seal
carries each run's last time, and an older line whose run's next line, on the page before, runs back from it says so.

#### Its errors

| word | status | words |
|---|---|---|
| `value` | 400 | A key of the body is not known, or a value does not fit its field: refused, and not said back. |
| `query` | 400 | The reading API takes nothing in an address's query: a token travels in the Authorization header and a filter in the body. Refused, and not said back. |
| `seal` | 400 | The next page's seal is not good here: of another token or organisation, past its hour, of another query, or made before the console's last start. Ask the list again from its first page. |
| `too wide` | 400 | The span is past what one answer counts: narrow it. |
| `token` | 401 | Refused: no reading token that is good was given. |
| `kind` | 403 | This token is not given this kind. |
| `origin` | 403 | Refused: a request that carries an Origin header is not taken. No page of a browser reads this API. |
| `not held` | 404 | Not held. |
| `address` | 404 | No address of the reading API: refused, and not said back. |
| `method` | 405 | Not a method this address takes. |
| `slow` | 408 | The body did not come whole within ten seconds: refused, and nothing was read. |
| `too large` | 413 | The body is past 64 KiB: refused. |
| `wait` | 429 | Past a bound on asking: nothing was read. Ask again after the seconds Retry-After says. |
| `busy` | 503 | The server is busy: nothing was read. Ask again after the seconds Retry-After says. |
| `unrecorded` | 503 | The reading could not be written in the administrators' record, and a reading that is not recorded is not given: nothing was read. Ask again later. |
| `failed` | 500 | The store failed: nothing was read. |

Every error is `{"error": WORD, "say": WORDS}`, both fixed, with its status; none names an organisation, an id, a value
sent, or whether a thing exists elsewhere. A fault of the store is 500, logged by its kind alone.

#### Its bounds

| bound | value | what it bounds |
|---|---|---|
| `TOKEN_AT_ONCE` | 2 | a token's requests in the server at once |
| `TOKEN_A_MINUTE` | 60 | a token's requests in a clock minute |
| `TOKEN_AN_HOUR` | 1000 | a token's requests in a clock hour |
| `TENANT_AT_ONCE` | 4 | an organisation's tokens' requests at once, together |
| `TENANT_A_MINUTE` | 240 | an organisation's tokens' requests in a clock minute |
| `SERVER_AT_ONCE` | 32 | the server's reading requests at once (past it: busy) |
| `PAGE` | 200 | the rows of a list |
| `BODY_MOST` | 65536 | the bytes of a body |
| `BODY_SECONDS` | 10 | the seconds a body has to come whole |
| `NEXT_MOST` | 32768 | the characters of a seal |
| `SPAN_DAYS` | 31 | the days of a span |
| `TIMELINE_DAYS` | 7 | the days of a timeline's span |
| `SEAL_SECONDS` | 3600 | the seconds a seal is good for, from its list's first page |
| `JUMPS_MOST` | 256 | the runs whose last time a timeline's seal carries |
| `SOURCES_MOST` | 100000 | the sources whose failures the process keeps (the oldest shed) |
| `SEARCH_ASKED` | 10000 | the rows the database is asked for by one list with words |
| `READ_TOKENS_MOST` | 20 | an organisation's live tokens |
| `READ_DAYS` | 90 | a token's end by default, in days |
| `READ_DAYS_MOST` | 366 | a token's end at the longest, in days |
| `READ_FAILURES_MOST` | 20 | failures of one id in a clock hour before a finding |
| `READ_QUIET_MOST` | 8784 | a reader's longest quiet, in hours |

Past a bound the answer is 429 with Retry-After and nothing is read (the server's own: 503, busy). A token may be told
`busy` for the server's own bound, or the reports' makings' bound, held by others (decision 14 allows it). The bounds by
minute and by hour count by the clock's own minute and hour, not a sliding window: across a minute's edge twice a
minute's bound can pass (ADR-0020 A-10, Q-11). Reports keep their own bounds (ADR-0018) and their makings' (two of an
organisation's at once, the server's own). A body must come whole within ten seconds, before any seat is taken (A-4):
a slow one is refused, 408 `slow`, and holds nothing. The body is read before the token is judged, and nothing bounds
how many bodies are read at once but the server's own bound (ADR-0021 A-17, G-5). Every answer is counted in its hour
before it leaves, whatever ended it - a fault of the code too (ADR-0021 A-3); where the count cannot be written the
answer is 500 `failed` (A-10); a case read by its number counts its items as rows. Counts that land on an hour already
said (an answer in flight across the hour's edge, or the token's end) are kept in a row of their own just after that
hour and said with the next hours said (G-4). A held id's wrong tries are counted in the console's process whatever
the source's wait, and written - without a lock of the organisation's row - at the first of an hour, at its bound
with the finding, and by the timer once the hour is over: a restart of the console loses what was counted of the hour
and not yet written (ADR-0021 A-17, G-1); and past `SOURCES_MOST` sources kept at once the oldest is shed with its count
not written - a count lost, besides a restart (ADR-0022 A-20, G-8). Measured (P8.1b, in process, 3000 lines counted, four threads trying a held
id's wrong secret meanwhile from changing sources): the taking-in 2.67 ms a line alone and 11.82 ms beside the flood on
SQLite (5279 tries meanwhile), 3.78 ms and 20.69 ms on PostgreSQL (8700 tries) - the tries and the taking-in share one
process and its interpreter's lock here; a console beside a flood from other machines was not measured. A token not good is one
answer (401), after the same calls whatever was wrong, slowed by its source as the endpoints' API's failures are and
counted in the process; under its id where the id is the organisation's, and past 20 in a clock hour the server writes a
finding with an alarm - a token of this organisation was tried with a secret not right - never the secret or an address.
Before a secret is known right, binding reads one row and writes nothing (A-5): a tenant not held and an id not held
in a tenant held cost the same read. What remains: a try of an id the tenant holds, with a secret not right, is
counted under that id (a write), so whether an id was ever made there can be told by timing; an id is not a secret (it
is on the Settings page and in the record). Its times are in docs/review/2026-12-09-P7.1b-questions.md. Every such try
is counted whatever the source's wait, so one source alone that keeps trying one id makes the finding (A-2). The map of
sources a process keeps sheds its oldest when full, never all (A-3).
A reader that read nothing for longer than its token's longest quiet is a finding with an alarm, once until it reads
again (rule 4). The record holds a token's making, its end and its end by its date, and one line per token per clock
hour, written before the hour's first answer: the kind first read and the counts of the hour it read before (requests,
rows, refusals) - never a line per request, never the rows or the words searched for. A reading whose line cannot be
written is refused (503). The hour's counts are a row of the token's. A token's last hour reaches the record too (A-6):
the line that ends it - by a person or by its date - carries the counts of its hours not yet said, the hour then among
them, and the server's timer writes each hour that is over and not yet said, so a reader that stopped has its last hour
in the record. The hours' counts are kept until retention is ruled (ADR-0016 decision 8): a row a token an hour, carried
by every copy (Q-15).

Transport: the console's own TLS (ADR-0013); without a certificate it listens on the loopback alone, and so does this
API. A request that carries an Origin header is refused, and no Access-Control header is ever sent: no page of a browser
reads it. Every answer is `application/json; charset=utf-8` under the console's headers, `Cache-Control: no-store`
among them; no redirect is answered. Left (T-18): this API rides TLS and a bearer token; a request is not signed (O-11),
and a stolen token reads what its kinds read until it is ended.

The store's eleventh form adds the tables of the reading tokens and their hours' counts; `raqib2 server upgrade-store
--cannot-be-undone` moves an older store to it, nothing held changed, and ends by asking the database to read its
statistics (A-11, Q-13: on PostgreSQL a plan chosen before them took seconds where it takes milliseconds); a copy's
putting-in ends so too. Where the asking failed, the move or the copy says so and is whole all the same. Leave the
database's own keeping of statistics on (PostgreSQL's autovacuum): the server asks them only at these two ends. A copy (`raqib2 db copy`) carries every token
ended and without its digest - its name and id, so that the record's lines still name it - and says so: no token opens
a copy, as no session and no enrolment token does, and a token is made anew there.

Not in this task: writing by a token, or any act; webhooks; single sign-on; signing each request; a token of the
provider's; a client library; an OpenAPI file. Measured here on SQLite and PostgreSQL: a client of the standard library
over TLS on the loopback, to a console with a certificate made for the test; two organisations alike; every kind,
filter, page, seal, bound, error and refusal; the record's lines by the hour (tests/test_reading.py); the time of a list
of 200 at about a hundred thousand kept lines (tests/measure_reading.py, its times in
docs/review/2026-12-08-P7.1-questions.md, taken again with statistics in place in
docs/review/2026-12-09-P7.1b-questions.md). Not measured: a real SIEM's puller or a ticketing system; a proxy before the
console; many tokens reading beside heavy taking-in; millions of rows; clients of other languages. GitHub's run waits
(ADR-0015 D-0).

## The output to Splunk (ADR-0011, with its Amendment A)

An organisation's administrator sets, on the console's Output page, one output to a Splunk HTTP event collector of
the organisation's own: its address (as `https://collector.example:8088` - a host name or an address and a port; no
path: the collector's own path, `/services/collector/event`, is the sender's), its token, and where wanted an index,
a source and a source type (`raqib2:alarm` and `raqib2:finding` where none is given), and the trust: the system's
store, or the text of a certificate file pasted on the page (PEM CERTIFICATE blocks alone, at most 16). The token is
sealed with the server's key, as a second factor's key is, under its organisation and a name no account can have,
and never shown again; whatever of it a collector's words hold is taken out before they are kept or shown. A console
started without the server's key (`raqib2 server run --factor-key FILE`) says that the output cannot be set. Each
change is a line in the organisation's record, which never holds the token. An analyst and an auditor see that an
output is on and its state, never the token; a provider's operator sets it only while entered as that customer's
administrator.

Nothing is sent until it is turned on, and the page says first what leaves: each line the server keeps that carries
an alarm (of a kind that does, one that says alarm: true, or a line that is no event), whole - which may hold a
command line, and a secret in it - each break of a chain as what it is, and each finding of the server's own, to a
third party of the organisation's choosing. The administrators' record leaves too, as a third stream of its own:
each line's order, when, who, what, its digest and the digest before it. Nothing else: a line of another kind that
an older store holds whole is not sent, and a finding that speaks of the output itself (an event set aside, the
output failing or well again) is never sent by it (Amendment C-1). Turned on, it sends from then on, unless "from
the beginning" is ticked as it is turned on.

The connection is made from the console's server. At each sending the collector's name is found once, every
address it answers with is judged, and the connection is made to an address judged, TLS checking the name: the
machine's own (loopback, and an address the server's own system answers for), unspecified and all of 0.0.0.0/8,
the link's alone and multicast are refused always, and an IPv6 address that carries an IPv4 one is judged as
both (C-2) - mapped, compatible, 6to4, Teredo, NAT64's well-known prefix and its prefix for local use (each
place a prefix of its lengths may put one), and ISATAP's form (ADR-0012 C-13); a private network's address is
taken in an installation of one organisation, and in a provider's only for a customer its operator allowed it
for on the master page (off until then; a line in both records) - no default takes one. TLS is checked always -
no setting turns it off; a redirect is not followed; a whole call - the name, the connection, TLS, the sending,
the whole answer - has one bound of time, held whatever the far side does, the TLS handshake within it (C-5),
each wait of it given what is left of the bound and no more (ADR-0028 D-7); the answer is read bounded in bytes.

The server's timer sends, never a page or the request that took a line: each line and each finding once, in order,
one event each (its time the line's own, its host the endpoint's host name, its body the line whole with the
endpoint's enrolled name and the kind; a line not read as JSON is sent as its text), in batches bounded by a count
and by bytes; each organisation's pass in a thread of its own, at most eight at once, the longest waiting first, so
that one collector never delays another; the passes end with the server. A mark per organisation moves only on the
collector's own word of success (HTTP 200 with code 0) and only under the settings the batch was read under; after a
failure the same batch is sent again, so an event may arrive twice. An event the collector refuses for what it is (a
400 for its data, its form, its event field, a blank event or its indexed fields, or one event too large sent alone)
is sent alone to be sure, then set aside: the mark passes it, it stays in the console's store, and the events set
aside in one pass are said in one finding of the output's own, their count and the first named (C-1, C-4), written in
the same write as the marks that pass them, before they move - the pass ends with that batch (ADR-0012 C-13). Every
other failure - the
collector's status and its own words, bounded and plain, or a fault's kind, whatever ended the pass - is on the page
with its time, the failures in a row and what waits; the waits between tries grow (1, 2, 5, 15 minutes, then every
15) and end on success; when it has been failing for fifteen minutes the timer's tick writes a finding of the server's
own, once, and another when it is well; turned off while failing is said as that. A collector that is down is found
when something waits to be sent; a trial tells sooner: it is asked on the page, sent by the timer, and the page says
its answer when it has come. A copy of the store carries the output's settings and its sealed token and arrives with
it off, its marks at the copy's now: two consoles never send the same events.

Not measured against a real Splunk (open decision O-4): the collector's side in the tests is a stand of their own,
written from Splunk's published protocol, in process and over real TLS on loopback. Not measured either (ADR-0012
C-13): the reading of the server's own address - the address its system would send from to reach one - for an
address that is not loopback; the tests read it on loopback alone.

## What leaves, in the forms other systems read: OCSF, CEF, the record (ADR-0019, P6.2)

Each organisation's output has a form, chosen on its Output page as a guarded act: Raqib 2's own (the present form,
JSON, byte for byte as before - an output held before keeps it), OCSF 1.3.0 as JSON, or CEF as text. It goes to one of
two kinds of destination: today's Splunk collector, which takes every form as its events (an OCSF object, or a CEF
line, as the event of the collector's own framing: its time, the endpoint's host name, an index, a source and a source
type where set - `raqib2:ocsf`, `raqib2:cef`, `raqib2:record` where not), or a receiver of an HTTPS POST, which takes
lines - JSON (`application/x-ndjson`) or CEF's text (`text/plain; charset=us-ascii`), each ended by a newline - at the
path given in its address. A receiver's address is judged as a collector's is, with a path of letters, digits and
`. _ ~ -` (no `.` or `..` part) and no query, name-and-password or fragment: no credential is ever in an address. Its
secret is sent as `Authorization: Bearer`, sealed as the collector's token is, never shown again, never in a log, the
record or words kept; whatever of a secret a destination says back - whole, or cut by a read's bound or a cut of its
words - is taken out before the words are cut and after (Amendment A-1). Any 2xx moves the marks; 400, 413 or 422 is a
refusal of a line for its form: a batch so refused is sent one by one and a line refused alone is set aside, as today;
415 and any other answer are the output's failure, and so is a batch sent one by one of which no line is taken - no
mark moves and nothing is set aside (A-3) - as ADR-0011 rules for both kinds and every form. A change of the address
(its name, port or path), of the kind of destination or of the trust is taken only with the token or the secret
entered again in the same act - the collector's too: a secret is never sent where it was not entered for (A-4). TLS is checked against the system's store or the organisation's own certificates; nothing turns
the check off. Syslog is not built: it gives no word that a line was taken.

Three streams leave, each in its own order, merged by the server's time: the alarm lines and breaks, the server's own
findings, and the administrators' record - each line's order, when, who, what, its digest and the digest before it,
never its chained line (which names the store's own number of the organisation), so that a break in what was
received can be seen outside the console. In OCSF and CEF every line carries a key that stays the same, its stream and
its order number (`alarm:12`, `finding:3`, `record:7`; OCSF's `unmapped.raqib2.key`, CEF's `externalId`); the present
form carries in its place, as before, its stream (`raqib2`: alarm, finding or record) and its order number (`seq`). A
line may arrive twice, and a receiver drops a line whose key it holds. No pass of sending writes a record line but one:
the answer to a trial a person asked, its one line (ADR-0011 A-5). A change of the output's address, form, kind of
destination, path or trust, or its turning off, is kept with the destination before it (its secret sealed) and first
sent, as its own record line in the form before, to that destination in one call within the call's one bound, at the
server timer's next pass for that organisation - a tick every 30 seconds, and a pass may wait behind others (at most
8 at once); no time is promised beyond that. Until then nothing leaves by the new settings, a trial among it (asking
one is refused in words), and turning the output off or another change of its destination is refused (409). A trial
asked before the change was made goes, once the change is told, to the new destination; its line of the record was
written under the one before (ADR-0020 A-12, G-6). Then the
change takes effect, whether or not it was taken; where the destination before did not take it, an alarm of the
server's own (`output change not told`) says so, and leaves by the output as it is now. A new secret and a collector's
own index, source and source type are not told first. What was not read, what was cut, the characters replaced and
the lines sent as a Base Event are counted on the page, never as a failure, since the output was turned on or its
form last changed, and the page says since when.

The reader (`raqib2/server/forms.py`, `read()`) takes from a kept line only the keys the engine's contract names
(`raqib.event` KEYS, PARTS, TYPES), each only where the engine's own check of its type takes it (and, for `kind` and
`severity`, one of the engine's own words; for `time`, the console's one written form in ASCII digits alone, as the
console reads it - A-5; every form frames a line at a collector by that time, else the receipt's - A-7). A key of another type, or one the line's kind requires and lacks, is left
out and named among what was not read - never sent as empty, nought or a made-up value. A line that is no JSON object,
or came as its digest alone, has nothing read (`line`).

Levels, one fixed table for both forms:

| level | OCSF `severity_id` (`severity`) | CEF severity |
| --- | --- | --- |
| high | 4 (High) | 8 |
| medium | 3 (Medium) | 5 |
| low | 2 (Low) | 3 |
| info | 1 (Informational) | 1 |
| hole | 3 (Medium) | 5 |
| not read | 0 (Unknown) | Unknown |
| a finding of the server's own: an alarm / another | 3 / 1 | 5 / 1 |
| a line of the record | 1 (Informational) | 1 |

OCSF, version 1.3.0 (pinned). The engine's findings, a source's findings and holes are Detection Findings
(`class_uid` 2004, `category_uid` 2; `activity_id` 1 Create at rev 1, 2 Update after; `type_uid` 200400 +
`activity_id`); every other kind is a Base Event (`class_uid` 0, `category_uid` 0, `activity_id` 0, `type_uid` 0) - the
engine's own ruled mapping (its tests' C11 and C11_SENTENCES), as built:

| the engine's key | Detection Finding | Base Event |
| --- | --- | --- |
| `kind` | `class_uid`, `category_uid` (and their names) | `unmapped.raqib.kind` |
| `rev` | `activity_id`, `type_uid` | `unmapped.raqib.rev` |
| `time` | `time` (epoch ms), `time_dt` (as given) | the same |
| `severity` | `severity_id`, `severity` | the same |
| `alarm` | `is_alert` | `unmapped.raqib.alarm` |
| `id` | `metadata.uid` | the same |
| `about` (with `watch.run`) | `finding_info.uid` and `metadata.correlation_uid`: `<watch.run>/<about>` | `unmapped.raqib.about` |
| `hole.kind` (a hole) | `finding_info.title` | `unmapped.raqib.hole.kind` |
| `summary` | `message`, `finding_info.desc` | `message` |
| `rule.id` | `finding_info.analytic.uid` (`type_id` 1, Rule), `finding_info.title` | `unmapped.raqib.rule.id` |
| `rule.class` | `unmapped.raqib.rule.class` | the same |
| `rule.attack` | `finding_info.attacks[].technique.uid` (`[]` where declared none) | `unmapped.raqib.rule.attack` |
| `subject.pid` | `evidences[].process.pid` | `unmapped.raqib.subject.pid` |
| `subject.image` | `evidences[].process.name` | `unmapped.raqib.subject.image` |
| `watch.host` | `device.hostname` (`type_id` 0, Unknown; profile `host`) | `unmapped.raqib.watch.host` |
| `watch.version` | `metadata.product.version` (`name` and `vendor_name` "Raqib") | the same |
| `knocked.status` | `status_detail` | `unmapped.raqib.knocked.status` |
| every other key read | `unmapped.raqib.<key>` | the same |
| the line whole | `raw_data` | `raw_data` |

Beside them, always: `metadata.version` "1.3.0", `metadata.log_name` the stream, `metadata.sequence` its order number,
`metadata.profiles` (`datetime`, and `host` where `device` is given), and `unmapped.raqib2`: the key, the stream, the
order number, the endpoint's enrolled name and host name, the time of receipt, the line's digest, what was not read,
a break as what it is, and - where the line's own time was not read - that `time` is the time of receipt. A finding,
a source's finding or a hole that lacks what the class requires (its `rev`, its `about` and `watch.run`, its title:
`rule.id`, or `hole.kind` for a hole) is sent as a Base Event with its raw data whole and the gap named
(`unmapped.raqib2.gap`), never with a filler. A line that is no event, or a break that came as its digest alone, is a
Base Event of level Unknown at the time of receipt. The server's own findings are Detection Findings by their kind and
order number (`finding_info.uid` `finding:<n>`, `finding_info.title` the kind's words, `message` its words,
`is_alert`, `device.hostname` where an endpoint's; product "Raqib 2" and its number); the record's lines are Base
Events (`message` what was done; who, when, the digest and the digest before in `unmapped.raqib2`). A line's command,
and a secret in it, leaves in `raw_data` as it does in the present form (O-7 is not settled here).

CEF: `CEF:0|Raqib|Raqib 2|<its number>|<class>|<name>|<severity>|<extension>`. The class is the rule's id, else the
kind (`line` for a line that is no event, `break` for one of its digest alone, a server's finding's kind, `record`,
`trial`); the name is the kind's own fixed words, never a text an agent chose. The fixed keys, in their order, each
with its bound: `rt` the line's own time (else the time of receipt, and `time` named as not read), `cat` the stream,
`externalId` the key, `deviceExternalId` the endpoint's enrolled name, `dvchost` its host name, `suser` who (the
record), `sproc` and `spid` the program and its number, `msg` the summary (a finding's words; the record's what), and
labelled `cs1` techniques (as declared, comma-joined, or "declared none"; absent where not read), `cs2` not read,
`cs3` digest (finds the whole line on the console: CEF does not carry it), `cs4` event id, `cs5` break, `cs6` digest
before (the record), `cn1` replaced, `cn2` cut. The header's fields escape `\` and `|`, the extension's values `\` and
`=`, by the form's own rules; every control (a newline and a carriage return among them) and every character outside
ASCII is replaced by `?` and counted; each value is bounded after its escapes, never cut inside one, and each line at
16 KiB, the free texts first, what is cut ending `...[cut]` and counted (A-6). The bounds of `dvchost` (100) and
`deviceExternalId` (255) are the form's dictionary's as known here, not checked against its document. A whole number
(`spid`; OCSF's `evidences[].process.pid` and `metadata.sequence`) is sent only within the forms' range (0 to
2147483647, integer_t and CEF's Integer as known here); past it, a line's key is left out and named as not read. Every
kind the engine's contract names has its fixed name; a kind this console has no name for is sent as "a kept line of a
kind this console has no name for", `kind` named as not read and counted - no kind stops an output (A-9).

Measured here on SQLite and PostgreSQL, with the collector's and a receiver's stand of the tests' own over TLS on the
loopback (`tests/test_forms.py`, `tests/test_output.py`): each form's grammar read back by parsers of the standard
library - every escape of CEF there and back, OCSF's fields and types by a table in the test, the record's links from
what was received; each row of the engine's mapping, read and not read. Not measured: a real Splunk (O-4); any other
system's own parser; the OCSF standard's own files or its validator (the classes' required attributes are written
from the standard as known here); syslog.

## Groups and policies (ADR-0012, the server's side)

Every endpoint is in exactly one group of its organisation: the group `all` is every organisation's from its making,
keeps its name and is never removed, and holds each endpoint until an administrator moves it on the endpoint's page.
On the Groups page an administrator makes a group; on a group's page names it anew and removes it while it holds no
endpoint. A group has one policy in force and the history of every policy it had: a change makes the group's next
one, and none is ever changed. A policy is one document of a fixed form (`format` 1): the engine's overlay entries
(a rule off, or on as its YAML says; a declared threshold's value), the rules added, each as the engine's form's
answers as the engine checked them - never a rule's file - and the agent's beat, in seconds; a key the form does not
know refuses the whole document. Its bytes are its JSON in one fixed order, and its word is `p<number>-<the first
twelve hexadecimal digits of their SHA-256>`; a group that never had one has the word `none`. A way back is a new
policy holding an old one's document; a policy copied to another group is the way to try a change on few machines
before many.

Before it is kept, the engine judges it whole - nothing the engine can judge is judged by the console's own code: in
a child process of the server's own Python (isolated, no shell), in a folder the server makes for that act (0700) -
under the customer's own store's folder on SQLite, in the state's closed folder on a database server, never in the
system's temporary folder (ADR-0023 K-8) - and removes after it, each added rule is made by the engine's form and
judged by its loader and fixture runner, then
the overlay entries are given to its overlay against its catalog and those rules, which measures a changed
threshold. What it refuses is shown in its own words, and nothing is kept. A place beginning with `~` is refused (an
endpoint's engine has a home of its own); at most 64 rules are added; the count of a rule's names is the engine's to
bound, on what was typed, and the answers keep them as typed. One judging runs at a time: a change that finds one
running is refused at once, in words that say nothing of whose it is; a change that changes nothing is refused
before the engine is asked. At its bound of 60 seconds the child is ended and the folder removed: the change is
refused, a finding of the organisation's and a line of the server's log say so; a folder that could not be removed
is said in the log. One read of the policy in force serves a change; one made meanwhile by another administrator
makes the store refuse it, keeping nothing. A field past its bound is refused, never cut. Group names are one
whatever their letters' case.

Every act on a group, a policy or an endpoint's group is a guarded act of the organisation's administrator (the
password again, and the code where a second factor is on; a provider's operator only while entered as the
administrator), with a reason in words required where a rule is turned off or an added rule removed. Each is a line
in the organisation's record - who, when, the words of the policy before and after, the rules turned off or removed,
the reason - and a finding of the server's own, which leaves by the output to Splunk where it is on: with an alarm
where a rule goes off or away; cut at 1000 bytes with the cut said, the record keeping the whole line.

An agent that says it takes policies (`takes: true` in its beat, with the rules its engine reported off and a
refusal) is answered the word of its group's policy, and asks for the document by `POST /api/v1/policy`, with its
credential: the document of its own group's policy in force alone, its group read alone. What it says of its policy
never costs its beat: up to 128 rules off are kept and the rest counted and said, a reason past its bound is cut and
marked, a list not said is shown as not said. The Fleet, an endpoint's page and a group's page show what each
endpoint said - HELD, BEHIND (both words, and since when), REFUSED (its engine's reason), TAKING NONE, GROUP NOT KEPT
(given no policy, with a finding: nothing falls back to `all`) - never what the server believes it sent; beside its
rules off, the reasons of the policy whose word it holds; on a group's page, when each last said it and whether it
is silent. An agent of 0.14.0 says nothing of policies, is answered as
before, and is shown as taking none.

## The policy on the endpoint (ADR-0012 decisions 7 and 8, Amendment C)

The endpoint's service - its sender, never the engine's watch - says in every beat that it takes policies, the word
of the policy it holds (from its first beat after a start, read from its own home), the rules its engine reports off
with why (read from the engine's own state of the watch that runs: off by the policy, by its YAML, refused at its
load, or an entry of the overlay its engine refused; where that report cannot be read no list is said), and a
refusal while one stands. `raqib2 agent run`, the sender alone, says none of it. Every request the agent makes - a
beat, its lines, the policy's document - has one bound of time over the whole of it (60 seconds: the connecting,
the handshake, the answer's first line and headers, its body). Each wait of its connection - the connecting,
the handshake, each write of the request, each read of the answer - is given what is left of that bound and no
more, all but the connecting in turns of a second at most, and a watchdog shuts its socket at the bound beside
them (ADR-0028 D-2): a console that says nothing, that gives a few bytes late and falls silent, or that takes
nothing of what is sent is left at the bound, whether or not the shutting wakes the wait. The looking up of the
console's name is the system's own and is not ended at the bound; no connection is begun after it where the
bound has passed. An answer that cannot be read (nested past what the reader takes, or not of the shape
expected) is no answer, and ends nothing. A beat is held to the console's bound before it is sent: what it says of
its policy is cut first, and the cut said in what the endpoint cannot see. Where the answer names a word that is not
the one it holds, it asks for the document by `POST /api/v1/policy` with its credential, on the road its lines go
(about two mebibytes at most), and takes the bytes only where they make the word as the store makes it; the word
`none` is the engine's catalog as it comes, taken with no request. An answer that names no word keeps what is held.

The document is judged again on the endpoint, by the endpoint's own engine: in a child process of the agent's own
interpreter (isolated, no shell; on Windows with no console window, held in the service's job - one that cannot be
held and is not seen ended ends the service with a failure, as the watch's does), in a closed folder made for it
inside the engine's home and removed after it, each added rule is made again from its answers by the engine's form
and judged by its loader and fixture runner, and the overlay's entries are loaded with those rules as a watch loads
them; a key the form does not know, a format not known, a place beginning with `~`, or anything the engine refuses
refuses the whole, and that refusal stands for its word while the same engine runs. The judging is looked at, never
waited for. A fault of the endpoint's own or of the road - the document not had, bytes that do not make the word, an
answer not of the console's form, the judging's bound of 120 seconds, a file that could not be written - is said as
what it is and tried again at growing waits (30 seconds, doubled, at most an hour), never a refusal that stands.

Where everything is accepted, the folder staged is held to what the engine judged and judged as the agent's own
files are; the watch is looked at - an end found there is a death, counted and said - and stopped: the policy's own
stop, said with both words in the next beat and not counted as a death. The held file names the folder being placed
before anything is moved; the engine's overlay file and its rules folder inside the engine's home are then made
equal to the policy (the folder is the agent's alone), the word is written, the policy's beat is taken, and the
watch is started again once its heartbeat is no longer fresh. Before every start of the watch the held file is read
again, a placing broken off is completed, and the engine's home is held to what was placed; where a placing cannot
be completed, where the held file cannot be believed, or where the engine's home is found other than what was placed
(changed by another), each time it is found, the engine's home is brought to the catalog as it comes - no overlay,
no added rule, the folders of a placing removed - `none` is held and the watch is started: every rule of the catalog
judging, never half a policy and never no watch. That is said in what the endpoint cannot see, in its record, and
as a refusal that does not stand, and the group's policy is then taken anew as any other. A policy is taken no sooner
than a minute after the one before, and that wait is said. Offline, the policy held is judged with for as long as it
takes; nothing waits for the console.

The endpoint's own record, in the agent's home, private as its other files (0600; on Windows born in its closed
home), judged at every load: policy-record.jsonl, a line for each placing completed - written whatever died between,
at the next chance where it could not be written - and apart from it policy-refused.jsonl, a line for each refusal,
at most one a minute, those within it counted into the next; each turned over by itself at 4 MiB with one older
kept, so that refusals never push out what was taken: what a taken console cannot rewrite. `raqib2 agent status`
says the policy held and a refusal that stands.

Not measured: the taking of a policy by an installed service is read on GitHub's Windows machine by the rig's fourth
part and on Linux by a test against a console on loopback with the engine's own watch; not on a machine of the field.
GitHub's Windows read that the watchdog's shutting of a socket does not always wake a read blocked on it there
(ADR-0028 Amendments C and D): the bound of a request rested on that, and one to a console that gave a few
bytes and fell silent could outlast it there, by reading up to twice. It rests on each wait's own bound now,
held on Linux by tests in which the shutting wakes nothing; that it holds on Windows itself is not measured
until GitHub's machine reads it. That
the engine's rules were changed by another is said by the endpoint, and is a finding of the console's own with
an alarm, once each time it is said (ADR-0013 decision 9). The agent's `--policy` word, which set nothing, is
out of its command line.

The Settings page says every setting of the organisation and where it is set: on the console, or the shell's for good
(where the database is, and the server's own key).

## The installation's settings on the console (ADR-0013)

The console's certificate and its key, its address and port, the proxy it stands behind, and what new machines are
given to trust it by are set on the Installation page: with a provider, by its operators (a customer neither sees nor
sets them); with one organisation alone, by its administrator. Each act is guarded (the password again, and the code
where the second factor is on) and a line in the installation's record (the organisation's, where there is no
provider).

- The certificate, two ways. The first and the more careful: the console makes a key (EC P-256 or P-384, RSA 2048 to
  4096) and a request for the names given; the key never leaves the server and is never shown; the certificate and
  its chain the organisation's authority gives are brought back on the page. The second: a certificate, its chain and
  its key (with no password) given on the page.
- Judged before it is kept, by `cryptography`: the key is the certificate's, the chain is in order, every certificate
  holds now and for a day more, the key is RSA of 2048 bits or more or EC P-256 or P-384, its names are read and shown.
  One that does not name the host the administrator's browser reached the console by is refused unless the
  administrator says in words which of its names it will be reached by. What is refused is said, and nothing is kept.
- Kept in a closed folder of the state (`server run --state DIR`: DIR/console, 0700, every file 0600, written whole),
  never in the database; the one before is kept beside it for the way back on the page.
- Tried before it takes force: a TLS handshake of the console with itself over the new pair, in its own process,
  bounded; a pair that does not serve is refused. It then serves new connections at once, with no restart, where the
  console serves TLS already (uvicorn is given the console's own context, which chooses the pair in force for each new
  connection); else at the next start.
- What the endpoints trust: before the act the page says how many endpoints are enrolled and what new machines are
  given - the console's own certificate, pinned; each machine's own store; or the organisation's own authority, its
  certificates given on the page, judged (an authority's, holding now) and handed by the Linux and the Windows scripts
  as the file the agent trusts the console by, the console's certificate then one it signed (Amendment A-3). Every
  trust handed since the first endpoint is kept (public things alone; an installation of an earlier number counts its
  unit's certificate as handed), and a new certificate is judged by each of them (by the certificate handed, the
  authority, or this server's own store of authorities standing in for each endpoint's). Where one does not cover
  it, or the console serves none now, the act is refused with words that say what follows, and a value: the act is
  done only when that value comes back with it (A-1). A change of what new machines are given, with endpoints
  enrolled, asks the same way, with their count. The console sends no trust to an endpoint.
- What the library cannot read is refused with its reason; an RSA key is of 2048 to 8192 bits; a pair in force that
  has ended or ends within thirty days is said with an alarm at a start and once a day (A-4). An address nothing can
  connect to (multicast, broadcast, the unspecified one as a place to reach) is refused (A-5). One request for a
  certificate waits at a time; a pair's folder no setting names is removed at a start (A-7).
- The address, the port and the proxy are judged as `server run` judges them and take force at the next start, which
  the page offers: the service ends itself with code 75 and its unit starts it again (`--unit-restarts`). At a start
  the console's settings rule over the unit's arguments, said in its log; a pair that cannot be loaded falls back to
  the one before and then to the unit's own, an address that cannot be listened on to the one before and then to the
  unit's: each fall-back a finding with an alarm (with a provider, a line of the installation's record its operators
  read).
- The shell's way back, needing no page: `raqib2 server forget --state /var/lib/raqib2` judges the state's folder and
  the console's (folders, no link, the console's of the state's user) and puts the settings made on the console
  aside, saying whether the folder is closed; at the next start the unit's arguments rule, and that start writes it
  in the record. A console started by the unit of an earlier install (no `--state`) starts as before and says on the page
  that nothing can be set there.

Measured by the tests, on loopback, with a real `server run`: a certificate changed while the console serves and the
next handshake showing it; a pair that does not serve refused; a start that cannot load its pair, or listen on its
address, falling back and saying so; the service ending itself with 75. Not measured: a real authority's certificate,
a browser, a fleet of endpoints losing and regaining their console, systemd's restart of the unit on a real machine.
