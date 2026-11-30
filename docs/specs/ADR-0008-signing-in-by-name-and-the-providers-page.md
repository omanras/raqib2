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
