# ADR-0015 - the person is told: the notice and the status app

The Table, 2026-12-03. Decisions D-1, D-6, D-9, D-17, D-20; CLAUDE.md rules 3 to 7, 10, 11;
docs/ARCHITECTURE.md "What the user sees"; docs/THREAT_MODEL.md T-10, T-16; ADR-0012. The open decision O-6 is
not settled here: its careful side is built, under D-17, and is the commander's to overrule.

## Context

D-6: when something is found on a machine, its user is told. The service runs as the system and no notice from
the system's own session reaches a person (measured, Phase 0), so a program of the person's own must show it:
the status app. Between the two stands T-10: a program of any user, an AI agent among them, may talk to the
service as if it were the app, or stand where the service should be; and a second user of a machine must not
read the first one's findings.

Read before this was written: the engine records nothing of whose a tree is - its events and its inventory hold
no user. So the service cannot yet answer each person with their own.

## Decisions (each under D-17, the commander's to overrule)

- 1 (whose a tree is). The engine says, for each tree it follows, the owner of the tree's first process, by the
  system's own word (a number on Linux, the system's identifier of an account on Windows), read with no new
  right. It is kept on the machine alone, in the watch's own closed home; it is in no event, no beat, no line
  that leaves, and no log (T-16, rule 10). A tree whose owner could not be read, or is one of the system's own
  accounts, has no person.
- 2 (what the policy says). A policy holds what a person is shown: the level - all, high only, none - and
  whether a reach of a protected place is always shown. The default is all, and always (T-16). The key is in the
  document only where the setting is not the default, since an endpoint before this number refuses whole a
  document with a key it does not know; before a group's first setting that is not the default the page counts
  those endpoints and asks for it in words, as ADR-0014 G-5 asks. Showing less than before - a lower level, or a
  place's reach no longer always shown - is a hole: it asks a reason, is a line of the record with who chose it,
  and raises an alarm. Set from the group's page (D-20), a guarded act.
- 3 (what a notice holds). Its number, when, the level, the rule's id and its own short words, the agent as the
  engine names it, and a place by its label alone. Never a path, a command, a destination, a name inside a
  place. Bounded in each part and in all.
- 4 (the road: T-10 as designed). The service makes one listening end: on Linux a socket in a folder of root's
  own that no other can write; on Windows a named pipe made as its first instance, which the system's account
  alone may make. The service takes who is calling from the system's word alone, never from what the caller
  sends, and answers each person with the notices of trees that are theirs. The app, before it believes a word,
  checks by the system's word that the other end is the system's: the folder's and the socket's owner and the
  listening end's own account on Linux; the pipe's owner on Windows. What the service reads is one line of a
  fixed list of two requests - the state; the notices after a number - of bounded length; anything else is
  closed unanswered and counted. Nothing received is run, kept, or used to build a command or a path. Bounds:
  the callers at once, the seconds each may take, the bytes of an answer, the notices kept for a person. The
  road changes nothing on the machine: the one changing request of T-10, a person's own protected places, is not
  built here, and with it waits the finding of a request that comes from an AI agent's tree. The listening is a
  part of the service that refuses, delays and blocks nothing of another program's (D-1); a fault in it never
  ends the watch or the sending, and is said as a hole.
- 5 (the state, and O-6's careful side). The state says that the service runs, since when, and when it last
  looked - to anyone who asks, always. There is no hidden mode. Under a policy that shows none, the answer holds
  nothing of findings and nothing of the policy but one fixed line: that what is found on this machine is not
  shown here. A service that does not answer, or an other end the app does not believe, is said by the app as
  that, once at each change, never as "nothing found" (rule 4).
- 6 (the app). A command of the product run as the person, with no right: once, it prints the state and what is
  new and ends with a code that tells answered from not answered from not believed; kept running, it looks every
  few seconds and hands each new notice to the system's own notifier through the engine's notifier, and where
  the session has none it says so in a line. It keeps the number it read up to in the person's own folder. Left,
  and said (T-10): a program of the same user can drive the app, change that number or hide a notice; the
  finding is on the endpoint's record and on the server first, whatever the app shows. Its start at sign-in and
  its icon come with the packages, next.
- 7 (what the console is told). The beat carries counts alone: notices made for a person, not made by the
  policy's word, not made for no person known. The endpoint's page shows them; the last is a line of its own
  (rule 4). No account's number or identifier leaves the machine.
- 8 (the judging children). The product's children that judge run without writing bytecode beside the code they
  judge (ADR-0014 J-2).
- 9 (measured, and not). To be read on GitHub's Linux as root: the socket, a caller of another number answered
  with its own alone, and the app's check. On GitHub's Windows by the rig's seventh part, the service run by the
  system: the pipe, its owner as the app reads it, the state, and a notice of the runner's own tree. Not
  measured, and said: a second person on Windows; a notice seen on a real desktop of either system; a machine
  with many people signed in.

## Amendment A (the Table, 2026-12-03) - P4.5 reviewed: NEXT, ten findings, none high; ruled

The packet is docs/review/2026-12-03-P4.5.md; the builder's questions are
docs/review/2026-12-03-P4.5-questions.md. Ruled under D-17; each is the commander's to overrule. P4.5b fixes
what follows before the merge; its fixes are read with the next task's review.

- A-0 (what GitHub read of the branch). GitHub's run of the branch at the Table's commit over 54a81b4: green on
  both. Linux: the gate 1326 passed; as root, each in a step of its own, the engine's path helper, a whole watch
  with a place a policy named, and the road to the person (the socket, a caller of another number answered with
  its own alone, the app's check). Windows: the gate 1107 passed; the rig's seventh part, the service run by the
  system: the pipe opened as the app opens it, its owner as the app reads it, the state answered; the app's
  status once as the runner's own user; within its bound a notice of a new tree of the runner's own, no line of
  it holding a path; the endpoint's three counts in the console's store. Not read: the pipe's own list, a second
  person, a notice on a desktop.
- A-1 (F-1: a caller gone before it is taken). A caller that opened the pipe and left before the service took it
  is one caller gone: counted, its instance closed, another of ours made. It is never the road's failure, and
  one instance of ours always stands. The rig opens and closes the pipe once, as any program may, and reads the
  state after it.
- A-2 (F-2: each notice's fate). A notice is not folded into another by the notifier and then never shown: each
  is handed on, or what was folded is handed on in its time. What the notifier answered - failed, or no notifier
  - is said in a line. The notifier is closed at the app's end.
- A-3 (F-3: a person's own numbers). Each person's notices are numbered on their own, from one, since the
  service's start; the state's newest is that person's. No answer lets a person tell how many notices another
  had, or when.
- A-4 (F-4, Q-7: what the road counted). The road's counts - answered, refused, busy, slow, and a caller's fault
  of any kind - leave in the beat as counts alone, with nothing of who called, and are shown on the endpoint's
  page. A fault in a caller's thread, whatever it is, is counted and said as a hole. No alarm is raised by a
  count: any person of the machine can make them, and an alarm any person can raise at will tells an
  administrator nothing. The finding of a request from an AI agent's tree waits, as decision 4 says.
- A-5 (F-5: showing less, and what is kept). An answer is made under the policy in force when it is made: a
  notice kept from before a lowering that the policy now in force would not show is not given. The page says so
  where the setting is made, and says that what a person was already shown stays shown.
- A-6 (F-6: a place's label). A label is taken only from a finding whose evidence names the watch's own feed of
  reaches; any other is said as a place whose label could not be believed. The builder reads whether a line of a
  tree's own feed could match the rule, and says what was read.
- A-7 (F-7: passed over). Findings written before the service's first look are counted and said as not made into
  notices for that reason. A tree whose owner is no longer kept is counted among those with no person, as built;
  README says the bound.
- A-8 (F-8, F-9, F-10: words, tests, the rig). The words of the owners' file and its code agree. The tests named
  hold the thing itself: what the pipe is made with, a notifier that folds as the real one does, and nothing of
  an owner anywhere under the watch's home but its one file. The rig's seventh part closes what it opened on
  every way out, reads its first line within a bound, and reads the pipe's own list of who may do what, as the
  system says it, with a machine's identifiers masked. That a person who is no administrator cannot make an
  instance stays not measured: GitHub's runner is an administrator.
- A-9 (part two: the fixes of P4.4b). G-1: an asking that is not obeyed and cannot be removed is said once for
  that file and reason, its repeats counted, within a bound. G-2: its words say the kind alone, never an owner's
  number. G-3: a label refuses every character that shows nothing by itself - the engine holds the list, by the
  standard's own property, and a test holds the list; judged alike on the console and on every endpoint. G-4: on
  Linux, after a hard end of the watch, the service looks for the watch's own helper, ends it with the watch -
  it is the product's own child, no other program's - and says it; read as root. G-5: the pause of the service's
  loop at a policy taken is said in the beat that follows it, with its length.
- A-10 (the builder's questions). Q-2: confirmed, and said in README: a tree run as root, an agent run under
  sudo among them, has no person and is counted; the real number is the owner. Q-3: confirmed as built - "shows
  none" is the level none with a place's reach not always shown; under none with places always the answer says
  in fixed lines what is shown here and never names the policy, its time or who chose. Q-4: the card gets a
  button's word of its own. Q-5: confirmed. Q-6: kept in memory alone; the app, seeing the service started
  again, says so and that earlier notices are not kept. Q-8: the owner alone; the list is read by the rig (A-8).
  Q-9: with the packages. Q-10: the engine's own helpers run without writing bytecode too.
