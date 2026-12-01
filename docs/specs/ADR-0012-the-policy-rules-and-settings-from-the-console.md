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
