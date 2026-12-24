# ADR-0024 - the accounts in full: a role changed, an account removed, one's own password

The Table, 2026-12-16. Decisions D-1, D-2, D-10, D-17, D-20; CLAUDE.md rules 4, 7, 8, 10, 11; docs/ROADMAP.md
Phase 4 ("the roles in full"); ADR-0003 (decision 4, B-7, A-3), ADR-0008 (A-2), ADR-0020, ADR-0022 (decisions 11
to 16, "Not in this task": account removal and the roles in full), ADR-0023.

## Status

Accepted by the Table under D-17; every decision is the commander's to overrule. Named as his first: decision 6
(the reading tokens an account made are ended with it unless the administrator says otherwise) and decision 9
(no administrator sets another account's password; no password must be changed at the first sign-in). Built as
P11.1. Nothing here is measured yet.

## Context

An organisation's administrator makes an account with a role and a password the administrator chose (ADR-0003).
Read in the code, nothing run: the accounts page (raqib2/server/web.py `Console.accounts`) adds an account, ends
an account's sessions, sets its way (ADR-0022) and resets its second factor; it changes no role and removes no
account. The store's one change of a role (`account_role_set`) is reached only by a sign-in through the
provider. No page changes a password: a person keeps for ever the password an administrator typed, and a person
who leaves keeps the account until its sessions are ended by hand at every sign-in. An account's row lives in
its customer's own store (ADR-0023); the directory holds no account's name. This task builds the three acts that
close that, on the console (D-20), with no new road outward.

## Decisions

1. Three acts and no more: a person changes its own password; an administrator changes another account's role;
  an administrator removes another account. No table and no column is added, and no store's form changes: a
  builder who finds one needed stops and returns it as a question.
2. One's own password. A page `/password`, of any seated account of an organisation that holds a password (its
  way local or break-glass). It asks the own password again as every guarded act does (`guarded`: counted and
  slowed as a sign-in, the code too where the second factor is on) and the new password twice, under the rules a
  new account's password is under. A new password that is the old one is refused. One write: a new salt, the
  digest, how it was made; every other session of the account ended in that write, the one that asked kept; one
  line in the organisation's record naming the account and never either password. An account that comes by the
  provider holds no password anyone knows: the page says so and changes nothing. A provider's operator's own
  password is not in this task.
3. A role changed. An act of the accounts page, an administrator's (its own entry of CAN), guarded. Refused,
  each in its own words, with nothing written: on the account that asks; on an account that comes by the
  provider (its role is set from the provider's table at each sign-in, ADR-0022 decision 13: the words say where
  it is changed); where it would leave the organisation with no account of the administrator's role; where
  ADR-0022's rule of a break-glass administrator refuses it (kept as built). The same role: nothing written,
  said. One write: the role, the account's sessions ended (a role lowered holds at once; a role raised begins at
  a new sign-in), and one line in the record with the role before and after.
4. An account removed. An act of the accounts page, an administrator's (its own entry of CAN), guarded, and it
  asks the account's name typed again. Refused, each in its own words, with nothing written: on the account that
  asks; where it would leave no account of the administrator's role; where ADR-0022's rule of a break-glass
  administrator refuses it. An operator entered as an administrator does these acts as it does the others, under
  its own name in the record.
5. What a removal writes, in one write under the organisation's lock, all or none: the account's sessions ended;
  its second factor and spare codes; its way and its tie to the provider; whatever else in the store is the
  account's alone and lets it in (the builder names each in its questions file); the account's row; and one line
  in the record: who, the name, its role, its way, how many sessions were ended, and decision 6's counts. Never
  removed and never rewritten: the record's lines, and the account's name where it stands as text - who made a
  case, a note, an export, a token, an account.
6. What the account made and could still use. Enrolment tokens it made and that are not used up are ended in the
  same write: nothing rests on them for long. Reading tokens it made (ADR-0020) are ended in the same write
  where the form's box says so, and the box is on unless the administrator takes it off; where it is off, how
  many stay live is in the answer and in the record's line. Collections it asked and cases it made stay: they
  are the organisation's.
7. After a removal the name may be made again: a new account with a new salt, no second factor and no tie to a
  provider; the record holds the removal and the making, each with its time. A person who comes by the provider
  to an account removed finds no account and is refused as ADR-0022 refuses one never made.
8. A session of an account removed, or of one whose role changed, is no session at its next request. Two acts on
  one account truly at once are not designed for beyond the organisation's lock: each act reads the account
  under that lock before it writes, and an act that finds the account gone is refused as not held.
9. Not built, named, his to overrule: an administrator setting another account's password (the way is to remove
  the account and make it again, each recorded); a password that must be changed at the first sign-in (it needs
  a column); a history of old passwords; an account switched off and kept (it needs a column).
10. Rule 11: every statement of these acts carries its tenant and goes to that customer's own store; no answer
  and no refusal holds another customer's data. The refusals say no more of an account than the accounts page
  already lists to an administrator. A customer whose store is not serving is served none of these acts, as
  ADR-0023 rules for every act.
11. The accounts page shows each account's role and way and, to an administrator, the acts; an analyst and an
  auditor read the list as today. Every page a seated account of an organisation sees links to `/password` where
  the account holds a password.
12. Tests, each red before its act is built, on SQLite and PostgreSQL: every refusal above with nothing written
  (the record's length the same); each act's one write (the rows gone or changed, the sessions ended, the
  record's line); an operator entered; an account of the provider; the last administrator; a second
  organisation's account of the same name untouched by any of the three acts (rule 11); the old password no
  longer signs in and the new one does; README says the three acts and decision 9's four things not built.

## Threats read

- An administrator's session taken: each act asks the own password (and code) again, counted and slowed; no
  administrator can remove or lower itself, and none can leave the organisation with no administrator.
- A person who left: the removal ends its sessions, its enrolment tokens and (unless said otherwise) its reading
  tokens in the one write; what a person copied out before is not taken back by any act here.
- A password an administrator knew: the person changes it; nothing makes the person do so (decision 9).
- A name made again to pass as the one before: the record holds both the removal and the making.

## Measured and not measured

To be measured by P11.1's tests in process, on SQLite and PostgreSQL. NOT measured: a real browser; two
administrators acting on one account truly at once; a removal while that account's own act is in flight; an
account of a real identity provider; these acts on a real server of an installation.

## Amendment A (the Table, 2026-12-21) - P11.1 reviewed NEXT; its leavings are P11.2

P11.1 landed as one commit behind the gate green both ways (by the builder's word 1914 tests on SQLite, 2399
with PostgreSQL) and was read by a fresh reviewer with P10.8: no must, decisions 1 to 11 built whole, decision
12 with gaps (docs/review/2026-12-21-P11.1.md). Ruled under D-17, the commander's to overrule:

- A-1 (S-1, T-2). The role's act and the removal's act judge the posted name's form before the store is called
  (empty; longer than a name may be, counted as the store counts it), and answer it in words. No error of the
  store's write on these two acts reaches the fault page: each is answered in words, with nothing written, as
  the page's older acts do.
- A-2 (S-2, Q-14, T-3). What a refusal may write. "With nothing written" in decisions 3 and 4 is of the
  organisation's store and its record. The refusals that read nothing of the store - the account that asks, the
  name typed again not the same, a role that is none of the three, A-1's form - are judged before the guard, so
  no password is counted, no code and no spare code is spent and no fresh mark is used on them. The refusals
  that read the store (not held, by the provider, the last administrator, break-glass) stay behind the guard,
  and what the guard itself writes there stands: it is the guard's, as on every guarded act.
- A-3 (T-1). Tested, on both kinds: a removal and a lowering refused for the last administrator and for break-
  glass, where the account aimed at holds a live session with its fresh mark, leave that session and that mark
  as they were.
- A-4 (Q-12; decisions 3, 4 made stricter). The account that must be left is an administrator that holds a
  password (its way local or break-glass), not any administrator: an organisation left with administrators of
  the provider alone, single sign-on off, would have no one who can sign in. Both acts refuse what would leave
  none, in the words of the last administrator.
- A-5 (Q-11). The provider's sign-in road (ADR-0022 decision 13) stands as built: it is held by ADR-0022's own
  rule, that while single sign-on is on a break-glass administrator is always left. The Threats line of this ADR
  is read so. A test shows it: a sign-in through the provider that would lower the one administrator left is
  refused.
- A-6 (Q-22; decision 8 made stricter). A sign-in rests on what it checked. The session's making reads again,
  under the organisation's lock, that what the sign-in rested on still stands - on the password's road the
  digest it checked, on the provider's road the account's tie to that provider - and where it does not, the
  sign-in is refused in the one words every refused sign-in has. So a password changed, or an account removed
  and its name made again, between the check and the session, seats no one. Two acts truly at once stay NOT
  measured.
- A-7 (Q-16). The removal's line in the record names each reading token it ended, by the name its page shows and
  never its value, beside the counts. The tokens' hours not yet said are left to the timer, as built.
- A-8 (Q-13, W-7). The words of a role refused for an account of the provider say both cases: where a roles
  claim is named the role follows the role table at each sign-in; where none is named the way is to remove the
  account and make it again. README says the same.
- A-9 (T-4, W-6). Decision 10 is tested on the store's own road of a customer not served, for the three acts,
  where the fixtures give one; where they give none it is said in the questions file as not tested. README's
  list of what is not measured gains: a removal while that account's own act is in flight.
- A-10 (confirmed as built). `by_hand` on the store's change of a role; fresh marks and pending starts ended
  with their sessions; the reading tokens ended where a post holds no word of the box; `/password` not found for
  an operator; the guard before a new password's rules are judged.
- A-11 (Q-19; named, not built, his to overrule). Where the administrator leaves a removed account's reading
  tokens live, they keep its name as their maker, and an account made again under that name is shown as their
  maker. It is let into nothing by that (read in the code: no act is given by a maker's name). Telling the two
  apart needs a column.
- A-12. P11.2 builds A-1 to A-9 with ADR-0023 Amendment O's items; its review is read with the task after it.

## Note (the Table, 2026-12-21) - P11.2 landed, not yet reviewed

P11.2 (Amendment A's A-1 to A-9 and ADR-0023 Amendment O's O-1 to O-6) landed as one commit behind the gate
green both ways, by the builder's own run 1944 tests on SQLite and 2448 with PostgreSQL; no measure was run.
Twenty of its tests were red before their items; nine passed at once (the items that are tests alone, and O-3's
roads already built). It is not reviewed: by A-12 its review is read with P12.1 (ADR-0025), and its builder's
questions (docs/review/2026-12-21-P11.2-questions.md) are ruled then.

## Amendment B (the Table, 2026-12-22) - P11.2 reviewed, no must; its leavings are in P12.2

P11.2 was read by a fresh reviewer with P12.1 (docs/review/2026-12-22-P12.1.md): A-1 to A-9 built to their
letter, no must. Ruled under D-17, the commander's to overrule:

- B-1 (S-2). On the provider's road nothing is written on any account before the session's making has read the
  tie again: the role from the provider's claims, and any ending of sessions that follows it, are written in
  that same write or after it, never before. A sign-in refused writes on no account.
- B-2 (S-3; A-6 reaches the operators). An operator's session's making reads again, in its write, the digest its
  sign-in checked; an operator removed, or removed and made again, is refused in the one words. A pending
  session ended before its code was given (a password changed, a role changed, an account removed) is answered
  in the one words of a refused sign-in. Neither reaches the fault page.
- B-3 (Q-32; A-6 made wider). The session's making reads again, under the same lock, whether that way of signing
  in is still allowed to that account: single sign-on on or off and, on the provider's road, its issuer; the
  account's way and its break-glass mark; whether a second factor is now required of it. Where it is no longer
  allowed, the sign-in is refused in the one words. What cannot be read in that one write is named in the
  questions file, not guessed.
- B-4 (Q-33). Where the store itself failed on the role's act or the removal's act - not a refusal - the words
  do not say that nothing was changed: they say the store failed and that the accounts' page and the record show
  whether it was. A refusal still says nothing was changed, which is true of it.
- B-5 (T-8, W-4). Tested: no break-glass alarm is written for a sign-in refused at the session's making.
  README's sentence of A-6 says the operators are within it.
- B-6 (confirmed as built). The builder's q-1 to q-13; the token's id beside its name in the removal's line is
  ruled in (names may repeat over time; neither lets anyone in).

## Amendment C (the Table, 2026-12-22) - P12.2's part reviewed: one must; the fixes are P12.3

P12.2's part of this ADR (B-1 to B-5) was read by a fresh reviewer (docs/review/2026-12-22-P12.2.md): B-2, B-4
and B-5 whole, B-1 and B-3 in part. The rightful sign-ins it followed were all found still seated. Ruled under
D-17, the commander's to overrule:

- C-1 (M-2, must). A first sign-in through the provider rests on the account that waits under that person's name
  at the provider. The session's making reads that again in its write: the account still comes by the provider,
  is bound to no one, and is kept under that same provider's name; where it is not, the sign-in is refused in
  the one words and nothing is written. The ending of sessions for claims of no role reads the same. Tested: the
  account removed and its name made again for another person of the provider, and as a local one, between the
  finding and the making.
- C-2 (S-1). After the one write of the binding, the role and the session, nothing can turn that sign-in into a
  refusal while the account stays bound. The alarm of an administrator's first binding and the record's line are
  written in that same write. The ending of the browser's earlier session comes after and cannot fail the sign-
  in: where it cannot be ended (another organisation's store not served), it is said in the journal, naming no
  customer, and the sign-in stands.
- C-3 (S-2). The fresh sign-in's road takes the role before from its own write, as the sign-in's road does: no
  chained line holds a role before that was read outside the write.
- C-4 (S-3). A code given for an account or an operator removed after the pending session was read is answered
  in the one words of a refused sign-in, and no line of a wrong code is written for a code that was not judged.
- C-5 (Q-7, W-4, W-5). No words say that nothing was written where that is not known. The journal's line of a
  failed account act, the docstrings, and the store's own words for a commit whose outcome is not known say that
  it is not known and where to look. Where such words reach an API's answer they are left as they are and named
  in the questions file.
- C-6 (Q-2; B-1 read exactly). A sign-in refused writes on no account but the person's own, and on that only
  after its tie is read: claims that give no role end that person's own sessions (ADR-0022 decision 13), as
  built.
- C-7 (T-3). Tested: an operator's second factor turned on between its check and its session; that a refusal on
  the provider's road leaves the browser's earlier session; B-4's words on the removal's act.
- C-8 (confirmed as built). A first sign-in given no role binds nothing; a code for a pending session that
  ended, or past its five minutes, answered in the one words; the way read again when the code is given; the
  fresh sign-in's road reading again; the earlier session ended after the new one is made.

## Amendment D (the Table, 2026-12-22) - P12.3's part reviewed NEXT; its leavings are P12.4

P12.3's part of this ADR (C-1 to C-7) was read by a fresh reviewer (docs/review/2026-12-22-P12.3.md): C-1 found
whole, every rightful way of signing in followed and found unchanged in effect; no must. What is left is of one
kind: words, lines and alarms where a write's answer is lost or a later write fails. Ruled under D-17, the
commander's to overrule:

- D-1 (S-1). The first run. The first administrator's making and the closing of the one-time code are one write.
  Where that write's answer is lost, the page says that it is not known whether the administrator was made and
  that signing in shows it; never that the code is not this installation's.
- D-2 (S-2, W-4). The Installation page's acts are done first and their line is written after. Where the line's
  own write is not known to be taken, the words are again what is true there: the act may have been done, the
  page shows what is in force now, and the record may hold no line of it.
- D-3 (S-3). At the machine. Where the commit of a detach or an attach was not answered, the failed line of both
  records and the terminal say that it is not known whether the row changed and how to see it; never that
  nothing else was changed. No line already written is touched.
- D-4 (S-4, W-1). A console that holds no key for the second factor judges no code: no line of a wrong code is
  written for it. It is said in the journal, once for the life of the console.
- D-5 (Q-7). Where the one write of a sign-in through the provider is not answered, the refusal is said in the
  journal by the kind of the failure, naming no customer. README says what may then stand: an account bound and
  a record's line of a sign-in for which the browser was given no session; the next sign-in finds it.
- D-6 (Q-8). The password's road as C-2 rules the provider's: the sign-in's line, and a break-glass sign-in's
  line and alarm, are written in the session's own write. No alarm is lost by a later write that fails.
- D-7 (Q-9). The alarm of an administrator's first binding is raised also where the claims of that same write
  make the account an administrator.
- D-8 (Q-12). On the fresh sign-in's road a failure of the store is said as the store's failure - as not known
  where the commit was not answered - and never answered or chained as "no role".
- D-9 (Q-13). Where the confirming of a second factor is not answered, the words say that it may be on, that its
  spare codes were not shown, and the way out (it is turned off and on again, or an administrator resets it).
- D-10 (named, stays). A code refused once to its rightful person where the factor changed between its judging
  and its taking: left as built.
- D-11 (tests). Each of D-1 to D-9 with a test that fails without it; the provider's sign-in with its commit
  lost; the order of the lines where the browser's earlier session is an operator's entered in that
  organisation. The walk that holds C-5 says in its own words what it cannot see.

## Note (the Table, 2026-12-23) - P12.4 landed, not yet reviewed

P12.4 (Amendment D, ADR-0023 Amendment R and ADR-0025 C-2) landed as one commit behind the gate: SQLite green
with 2142 tests; with PostgreSQL green on its second run with 2798, the first having failed one older test once
(ADR-0023's note of this day). No rightful sign-in was found refused by the builder's own runs of the sign-in
tests. It is not reviewed: its review is read with P13.1 (ADR-0026), and its builder's questions
(docs/review/2026-12-22-P12.4-questions.md) are ruled then - first among them that the first run's making and
the closing of its code cannot be one write, being in two databases.

## Amendment E (the Table, 2026-12-23) - P12.4 reviewed NEXT; its leavings are in P13.2

P12.4 was read by a fresh reviewer with P13.1 (docs/review/2026-12-23-P13.1.md): no must; no rightful sign-in
newly refused, no road that seats a person without its line or its alarm, the slowing of wrong passwords whole.
Ruled under D-17, the commander's to overrule:

- E-1 (S-1, the builder's q-1, Q-1; D-1 read exactly). The first administrator's making and the closing of the
  one-time code are two writes, in two databases: accepted, in that order. A code left open after a making that
  was answered is said in the journal, and its closing does not wait for the person to give it again: the
  console closes it wherever it next finds that code's customer holding an account, and says so. A code closed
  so is written as closed because an account stood, never as taken by a giving that was refused.
- E-2 (S-2, q-2, W-2). No road of the first run says that a code is not this installation's where the code was
  right: a store that fails after the making, or is busy or not served when the code is given, is said as the
  store's failure, and where the administrator may have been made the words say that signing in shows it. The
  count passed after a making is guarded as a sign-in's is.
- E-3 (S-3, q-11, Q-2). At the machine, a destroy: a row's commit, or a closing line's, that was not answered is
  said as not known, with how to see it, never as not written. Where a later run finds no such customer and a
  key file of its name left in the key folder, it says that the file is left.
- E-4 (S-4, q-4). On the password's road too the browser's earlier session is ended after the session's own
  write and cannot refuse the sign-in; where it cannot be ended it is said in the journal.
- E-5 (S-5; D-8 made whole). On a return known to be a fresh sign-in, a store's failure anywhere on the road is
  said as the store's failure and in the journal, by its kind.
- E-6 (q-9, W-3; D-4 read exactly). A console without the key judges no code but a spare one. A spare code
  judged wrong there is answered as a code that was not right.
- E-7 (W-1, W-4). README and the words say: that a making answered can leave its code open and what the console
  then does; at claims of no role, that what may have been done is the ending of the person's sessions.
- E-8 (T-1, T-2). Tested: that no operator's session stands where its line failed; E-2's road; a commit lost on
  the password's road and the break-glass alarm with it; D-2 at the restart; E-5.
- E-9 (confirmed as built; named). An operator's making and second factor with their line in one write; the
  builder's q-5 to q-8, q-10, q-12. A failed look at a side file of a store read as nothing there: named, stays.

## Amendment F (the Table, 2026-12-23) - P13.2's part reviewed NEXT; its leavings are P13.3

P13.2's part of this ADR (E-1 to E-8) was read by a fresh reviewer (docs/review/2026-12-23-P13.2.md): no must;
no rightful sign-in newly refused; the console's own closing of a code found to close nothing but a customer's
first-run code whose customer holds an account. Ruled under D-17, the commander's to overrule:

- F-1 (S-2). One reading of "a first run is open": a code withdrawn is not open, wherever it is asked. No sign-
  in is led to a first run that no code can take. Tested in the state the review names.
- F-2 (S-1). "No account was made" is said only where an account was looked for and none stood. Where the look
  itself failed - the store busy, not served, or failing - the words say that it is not known and that signing
  in shows it, on the page and in the console's own closing.
- F-3 (S-3). The provider's page offers another code only where the store would make one: a code closed because
  an account stood is shown as closed and offers none.
- F-4 (S-4, q-11). The installation's record can be read where no provider is: a command at the machine prints
  its last lines, read only, by the one who holds the directory. The words that send a person to see a line name
  what is there in that installation - the provider's page, or that command.
- F-5 (S-5). Where a destroy's row may have been taken with its answer lost, the terminal names all that may be
  left and how each is seen: the key's file, the sign-in counts under the freed suffix, and on a database server
  the database still to be dropped. A later run that finds no such customer says the same of what it finds.
- F-6 (q-2). A code closed by the console is said in the customer's own record too, as a withdrawal is: the line
  owed is written in the directory's own write.
- F-7 (Q-2). Where the console closes a code between a rightful making and that giving's own taking, the giving
  still writes its line: that the account was made by that code. The record then holds both, truly.
- F-8 (Q-3, q-6, q-1). Where more codes are open than one pass reads, it is said in the journal. E-2 names its
  one exception: a detached customer's code is answered as no code. Marking a code closed by the two columns
  that exist is no change of form: accepted; the column's comment and the reader's docstring are made true.
- F-9 (E-2's rest; W-1, W-2; T-5, T-6). A directory that fails while a code is judged is answered in words, not
  by the fault page. README is made true of a fresh sign-in's return (answered as the store's failure). Tested:
  F-1's and F-2's states, the directory failing at the judging, E-3's words where no provider is; the two walks
  of the store's methods see the new functions.

## Note (the Table, 2026-12-23) - P13.3 landed, not yet reviewed

P13.3 (Amendment F, ADR-0026 Amendment B's B-2 to B-4, ADR-0023 Amendment T) landed as one commit behind the
gate green both ways on its committed tree, 2332 tests on SQLite and 3113 with PostgreSQL; one earlier SQLite
run was red for a new function not yet named in a list, mended and said. No measure was run and the kept output
is untouched. It is not reviewed: its review is read with P13.4 (ADR-0027), and its builder's questions
(docs/review/2026-12-23-P13.3-questions.md) are ruled then.

## Amendment G (the Table, 2026-12-24) - P13.3 reviewed, no must; its leavings are in P13.5

P13.3 was read by a fresh reviewer with P13.4 (docs/review/2026-12-24-P13.4.md): F-1 to F-9 built whole; a first
run is not taken twice nor without its code; no rightful sign-in found newly refused. Ruled under D-17:

- G-1 (T-9; the builder of P13.4's q-19). The older test of two takers of the first run at once failed on two
  gates, under load 9 of 74 times. Read by the reviewer as the test's fault and not the product's: the taker
  that loses may close the code before the winner takes it, and F-6 rightly writes that line in the customer's
  own record; one administrator, one making, both lines true. The test is made to allow that line. This reading
  is by the code, not by a run.
- G-2 (S-8). The command that prints the installation's record says that it does not check the record's chain.
- G-3 (T-6, T-7). The two stand-in waits that are asked the exact bound, and the 0.2 real seconds of
  at_its_bound, are named as they are; none has failed.
- G-4 (named, not built). A line in the customer's own record that joins a withdrawal by an operator to a making
  it fell between: his to ask for.
