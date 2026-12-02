# ADR-0012 - the policy: rules and settings from the console

The Table, 2026-12-01. Decisions D-1, D-2, D-9, D-17, D-19, D-20; CLAUDE.md rules 3, 4, 5, 6, 11; ADR-0003,
ADR-0004, ADR-0005, ADR-0006, ADR-0008, ADR-0010; the threat model's T-8. Open decision O-12 is written with it.

## Context

D-20: what an organisation can set, it sets on the console; the rules that judge are seen, switched and added
there, and reach the endpoints from there. The roadmap's second phase begins with it: groups and policies, rules
with versions.

What exists already is the engine's, and this design rests on it and writes none of it again. The engine has a
catalog of rules; an overlay (`raqib/overlay.py`) that turns a rule off or on and sets a declared threshold
inside the bounds its rule gives, measured before it is allowed; a person's own rules in a folder, each taken
only when the engine's loader and its fixture runner accept it; and a form (`raqib/ruleform.py`) that makes such
a rule from checked answers - a program is run, a file under a place is touched, a host is reached, a tool is
used - with one example that must fire and one that must not. A watch reads all of it from its home when it
starts and says, at its start and in its report, every rule that is off and every entry it refused. An
endpoint's engine has its own home inside the agent's (ADR-0005), and the agent already says a policy's word in
every beat: until now always "none".

So a policy is the engine's own overlay and the engine's own form, held on the server per group of endpoints,
and brought to each endpoint, which judges it again with its own engine before it takes it.

## Decisions

1. Groups. Every endpoint is in exactly one group of its tenant. A tenant has the group `all` from its making,
which cannot be removed, and an endpoint is in it until an administrator moves it. An administrator makes a
group, names it, moves endpoints, and removes a group that holds none. A group has one policy in force and the
history of every policy it had. A change tried on few machines before many is a policy set on a small group and
then copied to another: that is the roadmap's rollout in stages, and nothing more is built for it.

2. What a policy holds. One document of a fixed form with a format's number: the engine's overlay entries (per
rule: on or off; a declared threshold's value); the rules added, each as the form's answers as the engine
checked them, never as a file; and the agent's settings, of which there is one today: the beat, in seconds,
inside the bounds the agent already holds. A key the form does not know refuses the whole document. Nothing in a
policy is run, loaded as code, or used as a path to run (T-8); nothing in it says where an endpoint sends, what
it trusts, or gives it any power to act (D-1). What the status app shows a person (D-6) and the protected paths
(D-5) join the document with their own tasks.

3. Versions. A policy once made is never changed: a change makes the group's next one. Its word is its number in
the group and the first twelve hex digits of the SHA-256 of its bytes in one fixed order, as
`p<number>-<digits>`, so the word an endpoint says back names the very bytes it holds. A way back is a new
policy holding an old one's document. A group that never had one has the word `none`, and its endpoints judge
with the engine's catalog as it comes.

4. Judged on the server by the engine, before it is kept. Nothing the engine can judge is judged by code of ours
(rule 3 and ADR-0006). A switch and a threshold are given to the engine's overlay against its catalog and the
policy's added rules; an added rule's answers are given to the engine's form and the rule it makes to the
engine's loader and fixture runner, in a folder of the server's own made for that act, closed, and removed after
it. What the engine refuses is shown with the engine's words and nothing is kept. A rule is added by the form
alone: a rule's file is not taken from a browser in this design (a file can hold a pattern that costs every
endpoint its time; whether an organisation may bring whole rule files is left open and said). A place in an
added rule is a whole path of a named system; `~` is refused on the console, since an endpoint's engine has a
home of its own that is no person's. A policy holds at most 64 added rules. The engine's measuring of a
threshold takes time: it runs off the console's loop, one at a time, inside a bound, and a measurement that
passes its bound refuses the change.

5. Who, and what is written. An organisation's administrator, by a guarded act (the password again, and the
second factor where it is on), with a reason in words that is required when a rule is turned off or removed. An
auditor reads. A provider's operator changes a customer's policy only while entered as its administrator
(ADR-0008). Each policy made, each group made, renamed or removed, each endpoint moved is a line in the tenant's
record with who, when, the reason, and the words of the policy before and after; and each leaves by the
organisation's output where it is on (ADR-0011), so that a change of what is judged is seen in the place the
organisation watches and not on the console alone.

6. A rule off is a hole, said by the endpoint itself (rule 4). The console shows, for a group and for each
endpoint, the rules that are off, with the reason given. What an endpoint is shown to judge with is what that
endpoint said - the word it holds, the rules its own engine reported off or refused - never what the server
believes it sent. An endpoint that holds another policy than its group's is shown as behind, with both words and
since when; one that refused a policy is shown with its engine's reason. An agent older than this design says
nothing of policies, and is shown as taking none.

7. The road to the endpoint. The beat's answer names the word of the group's policy to an agent that said it
takes policies. When it is not the word the agent holds, the agent asks for the document on the same road its
lines go, with its credential, checks that the bytes make the word, and gives all of it to its own engine in a
closed folder inside the engine's home: the overlay's entries, each added rule made again from its answers by
the endpoint's own form and judged by its own loader and fixture runner. Only when everything is accepted does
it put the overlay and the rules into the engine's home - the rules folder there is the agent's alone and is
made equal to the policy - and write the word it now holds. If anything is refused, nothing of that policy is
taken (never half), the one it held stays, and the refusal is said. Then the engine's watch is started again,
since a watch keeps the rules it started with; that stop is said as the policy's own, with its word, and is not
counted as a child that died. The capture path makes no call for any of this (rule 5): it is the sender's work,
and an endpoint that cannot reach its server keeps judging with the policy it holds, for as long as it takes.

8. The endpoint's own record of it. Each policy taken and each refused is appended to a file in the agent's
home, closed as its other private files, with the time, both words and the reason: what a taken server cannot
rewrite (T-8). The same is told to the server with the next beat.

9. Not signed by a key (taken under D-17; O-12). The threat model says a policy is signed by a key of the
tenant's on the server. That is not built here. An endpoint's bundle holds pure Python alone and no code that
checks a signature; and a key kept on the server guards against one who can write the database but not sign in,
who can make an account there instead. A policy comes on the road the endpoint's lines go - the console's
certificate checked, the endpoint's credential sent - and no further. What bounds a taken server is decision 2
(what a policy cannot hold), decision 5 (each change leaves for the organisation's own watch) and decision 8. A
key that would bound it is one the server never holds - the organisation's own, as D-19 gives for updates - and
that is asked as O-12.

10. Every setting on the console. With this the console sets, for an organisation: its people and their second
factor, its enrolment and its machines, its output, its groups and policies. A page of settings gathers them and
says of each where it is set. What an installation sets for itself and still needs the server's shell is said
there too, with the task that brings it: the console's certificate and its key (D-19), its address and port. Two
stay the shell's for good, said with the reason: where the database is, and the server's own key - the console
cannot run without them, cannot undo a wrong one from a page, and a key typed into the page it protects protects
nothing. His to overrule.

11. Two tasks. P3.2 is the server's side: the store's fourth schema (groups, policies, an endpoint's group, what
an endpoint said of its policy), the pages, the engine's judging on the server, the record's lines, the beat's
answer and the document's road, and what the fleet shows. P3.3 is the endpoint's side: decisions 7 and 8 on
Linux and on Windows, and the rig's reading on GitHub's runners of a policy made on a console, taken by an
endpoint, said back, a rule off said as a hole, a policy refused kept out. Neither changes what an agent of
0.14.0 sends or is answered.

12. Not built, and said. A trial of a rule over a fleet's past records (the server keeps alarms alone, D-12; the
engine's own trial reads one machine's records); rule files brought whole; a policy per endpoint; times at which
a policy begins. Measured on GitHub's runners alone until the field reads it.

## Amendment A (the Table, 2026-12-01) - P3.2 reviewed: NEXT, fourteen findings, none high; ruled

The packet is docs/review/2026-12-01-P3.2.md; the builder's questions are
docs/review/2026-12-01-P3.2-questions.md. Ruled under D-17; each is the commander's to overrule. P3.2b fixes
what follows before the merge.

- A-1 (F-1, Q8: the judging's waits). The engine's judging of a policy runs in a child process of the server's
  own Python, given the document and answering in a fixed form; at the bound the child is ended and the act's
  folder removed by the server, so that a judging that does not end holds nothing. Decision D-1 speaks of what
  is watched, not of the server's own child. One judging at a time stays; a change that finds one running is
  refused at once, in words that say nothing of whose it is (rule 11); a change that changes nothing is refused
  before the engine is asked. A judging ended at its bound is a finding of the tenant whose act it was, without
  an alarm, and a line of the server's log.
- A-2 (F-2: two administrators). One read of the policy in force serves the document a change is built on, the
  number it follows and the record's word before; the store refuses, keeping nothing, a policy made on one that
  is no longer in force, and the page says so.
- A-3 (F-3, F-4, Q4: what an endpoint says). What an endpoint says of its policy never costs its beat. Up to 128
  rules off are taken; a reason past 200 bytes is cut and marked cut; a list past its bound is cut and the page
  says that more were said. A beat that says it takes policies and says no list of rules off is shown as not
  having said, never as none off. The wire's names stand as built: `takes`, `off`, `refused`, the answer's
  `policy`, and the document by POST.
- A-4 (F-5, Q3: what leaves). A policy's act leaves as a finding of kind `policy`. It carries an alarm when it
  turns a rule off or removes one, and none otherwise. Its line names who, the group, both words and the rules
  turned off or removed before the reason; where it is cut, the cut is said in the line.
- A-5 (F-6, F-7, F-12). A folder that could not be removed is said in the server's log. The bound on a rule's
  names is the engine's, on what was typed, and the engine's refusal is what is shown. A field past its bound is
  refused, never cut.
- A-6 (F-8, F-9, F-10, F-11: what is shown). The reasons beside an endpoint's rules off are those of the policy
  whose word it holds, where the tenant keeps it, and otherwise none, said. A group's page shows for each
  endpoint the time it last said its policy and its silence. An endpoint whose group is not kept is shown so and
  given no policy, with a finding; nothing falls back to `all`. A beat reads its own endpoint's group alone.
- A-7 (F-13, Q1, Q2). Group names are one whatever their letters' case, and `all` in any case is the first
  group's alone, which is not renamed. A removed group's policies are kept.
- A-8 (F-14: tests). A 0.14.0 agent's beat is kept in the tests as its bytes, with its answer, so that it holds
  when the agent changes. Tests hold the refusal of a policy made on one no longer in force, the cut said, the
  bound on groups, and the folder removed after a judging ended at its bound.
- A-9 (Q5, Q6, Q7, Q9, Q10, Q11, Q14). Confirmed as built: behind since the later of the policy's making and the
  endpoint's move, by the server's clock; on removes a rule's entry; a reason where a rule newly goes off or an
  added rule is removed; the engine's steps called one by one, every check of the engine's own way of adding
  still made; the form's bounds, but for A-5's; a change that changes nothing refused; an agent that stops
  saying it takes policies shown as taking none.
- A-10 (Q12, Q13, Q15). The console's certificate, address, port and proxy come to the console in P3.4, and the
  page of settings names it. Not measured: the judging under the server's own unit of the system. Whether the
  tests that call the engine hold on Windows is read from GitHub's run on this commit, and ruled then.

## Amendment B (the Table, 2026-12-01) - P3.2b landed

- B-1 (P3.2b's questions). Confirmed as built: an endpoint whose group is not kept is answered no word, which an
  agent reads as keeping what it holds; the child's beginning that adds the code's and the engine's folders
  alone; the child's bare surroundings, its errors not read; the lenient reading of what a beat says of its
  policy; the reasons of the endpoint's own group first where a word is held by more than one; the finding of a
  group not kept, once for each move, with an alarm; an output turned off while failing as the output's own
  finding; an address that cannot be reached taken as not the server's own, nothing remembered between sendings;
  a batch refused for its size sent one by one; the order of the act's line.
- B-2 (carried, and said). The request that asked a judging waits for it on the pool the endpoints' calls share:
  one thread at most, since one judging runs at a time. The test of the handshake's bound cannot tell which of
  two deadlines ended the call.
- B-3 (the fixes are read once more). P3.2b was not reviewed again by itself. The reviewer of P3.3 reads the
  judging's child and its bound, the one read of a policy in force, what a beat's saying costs, and, of the
  output, whose an address is and a finding of the output's own.

## Amendment C (the Table, 2026-12-02) - P3.3 reviewed: NEXT, sixteen findings, none high; ruled

The packet is docs/review/2026-12-02-P3.3.md; the builder's questions are
docs/review/2026-12-02-P3.3-questions.md. Ruled under D-17; each is the commander's to overrule. P3.3b fixes
what follows before the merge.

- C-1 (F-1: a forced pass). A pass forced by a policy taken or refused honours the wait that follows a pass that
  failed and a wait the console asked, as every other forced pass does.
- C-2 (F-2, F-14: an answer's shape). An answer the agent cannot read - nested past what its reader takes, or
  not of the shape expected - is no answer, on every road; and the engine's own state is read the same way.
  Neither ends the service.
- C-3 (F-3, Q8: one bound). One bound of time holds a whole request - the connecting, the handshake, the
  answer's first line and headers, the body - on the document's road and on the beat's. The bounds as built
  stand: sixty seconds and about two MiB for a document, a hundred and twenty seconds for a judging.
- C-4 (F-4, F-7, Q6, Q7: never half, and the agent's alone). Where a placing cannot be completed, or the file
  that says what is held cannot be believed, or the engine's home is found other than what was placed, the agent
  brings the engine's home to the catalog as it comes - no overlay, no added rule, the folders of a placing
  removed - holds `none`, and starts the watch: every rule of the catalog judging is not half a policy, and is
  better than no watch (rule 4). It is said in what the endpoint cannot see, in its record, and as a refusal,
  and the group's policy is then taken anew as any other. This holds each time it is found, not once a run. A
  staged folder is held to what was judged before it is moved in. That the engine's rules were changed by
  another is to be an alarm of the console's own: with the next server task, and said until then.
- C-5 (F-5: the held file's bound). The bound is on the file as it is written, checked at the writing; a
  document that could not be held is not taken.
- C-6 (F-6, F-8, F-15, Q10: the record). Policies taken and policies refused are kept in two files, each turned
  over by itself, so that refusals cannot push out what was taken. A placing completed has its line whatever
  died between, and a line is written as taken only for a placing completed; a line that could not be written is
  written at the next chance. Refusals are written at most once a minute, the rest counted into the next line.
  After a policy is taken the next is taken no sooner than a minute later, and that wait is said.
- C-7 (F-9: a death at the policy's stop). The watch is looked at before the policy's stop: one found ended is a
  death, counted and said as one. What stands after a start that failed says the failure, not the policy's stop.
- C-8 (F-10, Q3: what is a refusal). A refusal that stands for a word is the engine's, or the form's. A fault of
  the endpoint's own or of the road - the held file not written, an answer not of the console's form, the
  judging's bound - is said as what it is and tried again at growing waits, up to an hour apart.
- C-9 (F-11, Q11: the whole beat). The beat is held to the server's bound before it is sent; what the endpoint
  says of its policy is cut first, and the cut said.
- C-10 (F-12, F-13: the child and the folders). A judging's child that could not be held in the service's job is
  handled as the watch's is. The engine's overlay, its rules folder and a staged folder are judged as the
  agent's other private files are - whose they are and who may write them - before they are read or placed.
- C-11 (F-16: tests). Tests hold: the one bound against a slow first line; a held file not believed in the
  middle of a placing; a placing completed with no line; the forced pass offline and asked to wait; a death at
  the policy's stop; that `agent run` says nothing of policies; this agent's beat taken by a console that knows
  nothing of policies (the fields are ones it does not read).
- C-12 (Q1, Q2, Q4, Q5, Q9, Q12, Q13, Q14, Q15). Confirmed as built: the stop's kind on the wire until a server
  task gives it its own; the service alone takes policies, and the flag is dropped with that task; what `off`
  holds; `none` as the empty document; a rule made again is judged, not compared; how the rig and the Linux test
  make their policies; the time unwatched said, and measured on GitHub's Windows alone; the engine's
  measurements carried.
- C-13 (part two, G-1 to G-7: the server). The judging's finding says its folder removed only when it was. A
  child not seen ended after it was ended is said in the log. An answer of the child's that lacks what it must
  hold is a fault, not an error of the page, and its output is read inside a bound. The prefixes that carry an
  IPv4 address gain NAT64's local one and ISATAP's form. A pass's finding of what it set aside is written before
  its marks move. What an endpoint said of its policy is written again only when it changed. Not measured: the
  reading of the server's own address for an address that is not loopback.

## Amendment D (the Table, 2026-12-02) - P3.3b landed

- D-0 (P3.3b's questions). Confirmed as built: a pass forced by a death or a silence goes as it went before; one
  bound of sixty seconds for every request of the agent's; the form of the refusal said after a return to the
  catalog; the engine's home looked at before each start of a watch, which is when a watch reads its rules; the
  count of refusals and the minute between policies kept in memory alone, lost at a restart; bytes that do not
  make the word as a fault of the road; the order of the beat's cuts; the engine's rules judged as the agent's
  private files; a 0.14.0 console's reading held by its fields; the forms of an IPv4 address carried that are
  read; the marks held back from the first event set aside, so that an event may arrive twice, as the page says;
  the time of the last saying written at every beat. Not measured: whether ending a request at its bound wakes a
  waiting read on Windows.
- D-1 (the fixes are read once more). P3.3b was not reviewed again by itself. The reviewer of the next task
  reads the bringing of an engine's home to the catalog, the one bound over a request, the two files of the
  record, and what a fault of the road is.
- D-2 (measured). On GitHub's Windows, by the rig, on a real installed service: a policy made on a console
  taken, its word and the rule off said back by the endpoint's own engine, a policy the engine refuses kept out
  and said. On Linux the same by a test with a real console on loopback. Not on a machine of the field.

## Amendment E (the Table, 2026-12-02) - the fixes of P3.3b, read with P3.4's review (D-1); ruled

The packet is docs/review/2026-12-02-P3.4.md, its part two: by reading, the return to the catalog, the one
bound, the record's two files and the fault and the refusal are as Amendment C asked, with seven findings, two
medium. P3.4b fixes what follows.

- E-1 (G-1, G-7: the engine's own folder). Nothing is removed beneath an engine's folder that is a link: the
  link itself is removed, never what it leads to, and that is said as changed by another. A folder there that is
  not the service's, or is open to others, is said once as what it is, and no policy is taken while it stands;
  it is not said again at every start. A return to the catalog leaves the folder of a judging that is running.
- E-2 (G-2, G-3: the one bound). A connection made after the bound has passed is ended at once; each wait of a
  request is given only what is left of the bound; the ending and the closing of a request's connection hold one
  lock, and what is ended is the request's own alone.
- E-3 (G-4, G-5: the record). A line owed for a placing completed is carried through a return to the catalog;
  the count of refusals is said once.
- E-4 (G-6: what stands). A document that cannot be held is a refusal that stands for its word. The waits after
  a fault are each word's own.

## Amendment F (the Table, 2026-12-02) - the endpoint's fixes of P3.4b, read with P4.1's review; ruled

The packet is docs/review/2026-12-02-P4.1.md, its part two (G-6, G-7). P4.1b fixes what follows.

- F-1 (G-6). Where the engine's folder is not the service's own, or is open to others, the endpoint says that
  the rules in force are not the policy's, as it says rules changed by another, for as long as it stands.
- F-2 (G-7). The address a request went out from is the request's own, not the transport's.
