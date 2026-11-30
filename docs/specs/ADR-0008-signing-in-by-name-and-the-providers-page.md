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
