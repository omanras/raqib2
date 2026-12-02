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
