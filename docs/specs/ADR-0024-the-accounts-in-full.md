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
