# ADR-0008 - signing in by name, the provider's master page, and the second factor

The Table, 2026-11-30. Decisions D-2, D-10, D-11, D-17, D-20; CLAUDE.md rule 11; ADR-0003 (A-3, B-1, B-2, B-7, C-1).

## Context

D-11: the sign-in page holds no choice of customer - the user's name is known and the person goes straight to
the tenant that is theirs; and the provider's own user has a master page where all the customers are seen at
once and any can be chosen. The questions D-11 left to be ruled when built are ruled here, under D-17.

## Decisions

1. A name that is one in the installation. Each organisation has a short sign-in suffix of its own - small
letters, digits and hyphens, one in the installation, given at its making (from its name unless said) and shown
to its administrators. A person signs in as `name@suffix` with the password; the page asks nothing else. Where
the installation holds one organisation alone, the bare `name` is taken too (D-2). Account names stay one within
their organisation, as before; no name of one organisation is ever tested against another's, so making an
account tells nothing of other customers (rule 11). ADR-0003 A-3's organisation field and Amendment C-2 are
replaced; C-1 stands.

2. One answer. A suffix not known, a name not known and a password not right get one answer at one cost, counted
and slowed as ADR-0003 B-1 and B-2 rule.

3. The provider's operators. An installation may have accounts that belong to no organisation: the provider's
operators, kept in the installation's own directory, signing in on the same page as `name@provider` (a suffix no
organisation can take). The first is made by a one-time code that `raqib2 server init --provider` prints beside
the organisation's; later ones by an operator, on the master page. An installation made without it has no
operator and no master page, and says so nowhere.

4. The master page. `/provider`, for operators alone: every customer at once - its name, its suffix, its
endpoints, how many are silent, how many alarms are open - read from each customer's own store, one after
another, never by a query across them (D-10), a page at a time, with a search by name. There an operator adds a
customer (its name, its suffix, and the one-time code for its first administrator) and enters one.

5. Entering a customer. An operator enters as an auditor - reading everything, changing nothing - by choosing
the customer. Entering as an administrator asks the operator's own password again and a reason in words. Each
entry and each leaving is written in that customer's own record, with the operator's name, the role and the
reason, where that customer's administrators read it. While entered, every page says so at its top, with the way
out. An operator's session is bound to one customer at a time by the same one function that binds any session to
its tenant.

6. The second factor. A time-based one-time code (RFC 6238), by the standard library alone. Any account may turn
it on: the key shown once, as text and as the address an authenticator takes, confirmed by a code before it
counts; ten codes for one use each, kept as digests, for a lost device. It is required for every operator from
the first sign-in, and an organisation's administrator may require it of the organisation's accounts (a setting
on the console, D-20). With it on, the acts ADR-0003 B-7 guards by the password again ask the code as well.

7. Tests. Every page as an operator not entered, entered as each role, and as another customer's administrator;
no page shows a customer's name to one not signed in; an entry is in the record; the one answer compared by its
calls; codes by the replaced clock, a code used twice refused.

## Not in this task

Single sign-on; each customer's data on storage of its own (D-10's two placements: the master page already reads
customer by customer, so that it holds when they come); reports.

## Amendment A (the Table, 2026-12-01) - P1.8 reviewed (NEXT, eighteen findings, two high): the rulings

The packet is docs/review/2026-12-01-P1.8.md. Ruled under D-17.

- A-1 (an entry always has its leaving; findings 1, 5). Whatever ends an operator's session while it is entered
  - a sign-out, a lapse, the sweep at a sign-in, the cap, the operator's removal - writes the leaving in that
  customer's record first; the server's timer ends lapsed entries and writes them. An operator is in one
  customer at a time across all its sessions: entering ends any other entry, each leaving written. The binding
  is taken away before anything is written for the next customer, and is moved by a write that names the
  customer it expects.
- A-2 (what was turned on can be turned off, and who can be removed; findings 2, 3; Q6). An account turns its
  own factor off by its password and a code, or a spare code; an organisation's administrator resets another
  account's, by the guarded way; an operator removes another operator - its sessions ended, its leavings written
  - and resets another's factor; never the last operator by itself. Turning a factor on is itself a guarded act
  (the password again). For one who is locked out with nobody above - the last operator, or the one
  administrator of an installation with no provider - the server's own command resets the factor, written in the
  record as the server's command. A new operator is made with a one-time code of its own and chooses its own
  password, as a first administrator does; no operator knows another's password. Each of these acts is in a
  record.
- A-3 (counting, and the step between the password and the code; findings 4, 10, 11; Q1). An attempt is counted
  under the tenant's own id, or the provider, with the name - one key whichever way the name was typed, and
  never one key for two organisations. A code not right at a guarded act is counted as at sign-in. The step
  after a right password lasts five minutes from its making, and the session's value is made anew when the code
  is taken.
- A-4 (a name holds no @; finding 6). Neither an account's name nor an operator's may hold `@`: an operator's
  line in a customer's record cannot be made by an account's name.
- A-5 (keys are sealed; finding 7; Q7). A second factor's key is kept sealed with a key of the server's own that
  lies outside the database - made at install, read by the service alone, named to `server run`; a console given
  none says that the second factor cannot be turned on, and why. The sealing is the pinned `cryptography`
  library's authenticated encryption, not a construction of ours (ADR-0002 decision 7 lets the server use pinned
  dependencies). The key is in no copy of the store, and the install and the copy say that it must be kept with
  an organisation's backups. A key made and not confirmed is cleared after ten minutes.
- A-6 (the first-run page says nothing; findings 8, 14; Q4). `/first-run` answers the same in every
  installation, whether a code is open or not, and a code not good gets the one answer. A customer's first-
  administrator code ends after seven days; the master page shows whether it was taken, and an operator
  withdraws it or makes another. The pages speak of a provider, of several organisations or of a suffix only
  where there is one.
- A-7 (the installation's own record; finding 9; Q5). A chained record of the installation's own, apart from
  every customer's and read by operators on a page of theirs: an operator's sign-in and sign-out, the making and
  removing of operators, factors turned on, off and reset, customers added, codes made and withdrawn, the
  server's own commands. In a customer's record: a line when an account's password was right and its code was
  not.
- A-8 (the gate learns a scheme; finding 18; Q11). tools/gate.py knows, in one short named list, the schemes
  whose first part is not a host; the address split to pass the check is written whole again.
- A-9 (smaller things, and what is confirmed; findings 12, 13, 15 to 17; Q2, Q3). The tests the packet names, on
  every database. The walk holds each operator's method to the functions that may call it. The whole reason is
  checked. The setting has its own entry in the one list of who can what. The copy does not carry the provider's
  open code, and says which customers arrive without theirs. The master page shows alarms held until ADR-0009
  says what open means. Decision 4's reading of the customers through the directory's own method stands, for the
  master page alone.

## Amendment B (the Table, 2026-12-01) - P1.8b landed: its questions ruled

The builder's questions are docs/review/2026-12-01-P1.8b-questions.md. Ruled under D-17; each is the commander's
to overrule.

- B-1 (where the server's key lies; Q2). Apart from the state: `/etc/raqib2/factor.key`, the service's user's
  alone to read, so that a copy of the state's folder holds no key beside what it seals. Until the next task
  moves it, it lies in the state, and the changelog says so.
- B-2 (a server's key replaced; Q3). A command of the server's own seals every key again under a new key, the
  old one named to it; built with the settings of Phase 2. Until then a replaced key loses the factors sealed
  under the old one, and the install's words say it.
- B-3 (a leaving more than one; Q4). Stands as built: a leaving written twice for one entry is said twice; a
  leaving not written is the fault A-1 closed.
- B-4 (what is counted, and the server's commands; Q5, Q6). Confirmed as built.
- B-5 (codes for new operators; Q7). Shown on the master page as a customer's are - open, taken, ended - and
  withdrawn there; with the next task.
- B-6 (pages of refusal; Q8). A page that refuses or fails says that the operator is entered, as every other
  page does; with the next task.
- B-7 (the lock; Q1). The Table fetched the wheels and wrote the lock's lines at the merge: cffi for CPython
  3.12 and 3.14. `cryptography` is taken as the very files the tests ran on (one wheel for every CPython from
  3.11, built for glibc 2.34 and later), and pycparser is a pure wheel; by ADR-0005 A-7 neither needs a line.
  The server therefore asks glibc 2.34 or later: said in the changelog, not yet in the install's own check.
- B-8 (the fixes are read once more). P1.8b was not reviewed again by itself. The reviewer of the next task
  reads its sealing (A-5) and its leaving (A-1) with that task's commit.

## Amendment C (the Table, 2026-12-01) - P1.8b's sealing and leaving read with P1.9's review

Findings 15 to 22 of docs/review/2026-12-01-P1.9.md, as Amendment B-8 asked. Ruled under D-17.

- C-1 (a key that does not open; finding 15). Where the server's key does not open a factor's key, that is said
  as what it is: the person is told that the second factor cannot be checked here and to tell the administrator;
  no attempt is counted and no "code not right" is written; a line of its own is written in the record (the
  organisation's, or the installation's). A console whose key opens none of the keys it holds says so when it
  starts and on the operators' and the administrator's pages (rule 4).
- C-2 (a leaving is one write; findings 16, 17, 18). The leaving's line and the taking away of the binding are
  one write of the store, which reads the binding as it is at that moment: it writes the leaving of the customer
  the session is in then, and ends or unbinds it. Signing out, a lapse, a removal and an entry elsewhere all go
  through it; none acts on a binding read earlier. Entering is one write that finds no other session of the
  operator entered, or leaves each in the same write. What is left, and said: a request begun while entered may
  be written a moment after the leaving; its line names the operator.
- C-3 (the timer; finding 19). Each lapse is its own guarded step: a fault in one is logged by its kind and the
  tick goes on to the others and to the silences.
- C-4 (a copy while entered; finding 20). A copy carries, for each session entered when it was taken, who was in
  which customer; arriving, it writes that leaving in the customer's record, saying that the store was copied
  while the operator was entered.
- C-5 (pages of refusal; finding 10). A page of refusal has the way out, as every page has. Showing it reads the
  binding and writes nothing: no session marked used, no lapse written by a page of refusal.
- C-6 (the install's key; finding 9). The key is copied to /etc/raqib2 and the unit written before the state's
  copy is removed, at the end, so that a failure between leaves a service that starts. A key already in
  /etc/raqib2 is checked - a regular file, the service's user's, read by no other - and refused in words
  otherwise; a second key left in the state is said and removed only when it is the same key, refused otherwise.
  A key in the state that is no regular file stops the install: no new key is made over factors already sealed.
  The mark is written after the move.
- C-7 (smaller; findings 11, 22). The master page's codes are paged; a code's state ended is tested on the page;
  the test that could not fail is made to assert what it says. The store takes as sealed only what has the
  sealing's own form and length; the key's file is read only where it is the service's user's.

## Amendment D (the Table, 2026-12-01) - P1.9b's one write, read with P1.10's review

- D-1 (a lapse is judged in the write; finding 13). The write that ends a lapsed session reads, in that write,
  whether it is still lapsed; a session used since is left as it is.
- D-2 (one way to enter; finding 14). The store's older way of binding a session with no line in a record is
  taken out, or a test holds that nothing of the server calls it.
- D-3 (confirmed; finding 15). A removal refused after its leavings were written loses no leaving: as built.
