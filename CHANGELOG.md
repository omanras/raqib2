# Changelog

Every merge into main that changes what Raqib 2 does has a number and an entry here, the newest first. Each entry
says what is new and what was not measured.

## 0.37.0 - 2027-01-02

What is new (ADR-0030, with its Amendments A to C; the commander's words D-25 and D-26):
- Many machines by one key. On the Add machines page, beneath each system's form for one machine, an
  administrator makes one key for many: for 1 to 1000 machines and 1 to 30 days, its password given again. It is
  the enrolment token as it was - shown once, kept as its digest, its uses counted on the page, withdrawn by an
  act, each enrolment a line in the record. The console logs in to no machine and keeps no machine's credential:
  whoever may enter the machines runs what the page gives.
- For Linux the page gives a script made for many, which holds no key, a loop for the administrator's own
  terminal over his own SSH access, and an Ansible play. The key goes from a file of his into a file root alone
  reads on each machine, never on a command line, and is removed when the script ends.
- For Windows it gives a script made for many, which carries the key, with the steps for a computer's startup
  script by Group Policy and the command a management tool runs as the system.
- The scripts made for many ask first whether the agent is on the machine - on Linux its state and its service
  both: there, they say so and change nothing; one without the other is said, with what to run, and the machine
  is not added. Where the console answers that a machine is to wait, they wait and ask again, a bounded number
  of times, each wait said.
- The page says what bounds a key, warns where a key lies that many can read, and says of each way, in a line of
  its own, that it was not measured on a real machine.

Changed in what the server does:
- A token's fetches - of its script and its bundle - are bounded at five for each enrolment it is good for,
  where they were five whatever its uses (ADR-0007 A-7, ADR-0030 A-1). A token for one machine keeps its five; a
  token made by hand for several gains the same. No table, column or form of the store changes.

Not done, and said (ADR-0030 C-1 to C-4):
- An install that failed after its service's unit was written is read as an agent that is there; the play says
  no line of its own for a machine it passes over, and the page does not speak of a play broken off; the advice
  for a machine that holds an agent's state alone is true only while its credential is good. One task, next.

Measured, and not:
- The gate, on the rig (a virtual machine, everything as root), on the branch's last commit (782053b): 3190
  passed on SQLite; with PostgreSQL in three parts (T-3) 1528, 1577 and 1235 passed, 4340 in all; the engine's
  own tests were not run there, nothing under engine/ differing from main. The merge's own tree was gated anew,
  each way by itself: its commit says the counts, and those of GitHub's machines on the branch's last commit.
- Three builder commits. The first stopped before building, on a bound the Table's design had not read: a token
  was good for five fetches whatever its uses; measured on the tree, a key for twelve enrolled two to four
  machines. Two reviews by fresh readers that ran nothing: the first found two things untrue, both on sentences
  of the Table's rulings; the second found nothing to mend before a merge.
- Measured by the builder on the rig, with the bundle's own install a stand-in: forty copies of the Linux script
  made for many started at one moment against a console of this tree over the loopback, with its real
  certificate and its real waits - all forty ended well, seventeen given the bundle at the first asking and
  twenty-three after one wait, the last after 59 seconds. Sixty enrolments at one moment: all enrolled. The loop
  run with stand-ins for ssh, for sudo and for the script. The script made for many run after this tree's own
  install-agent.sh and uninstall.sh: installed to enrol later, removed, purged. The play read once by a reader
  of YAML outside the gate. The Table opened the pages the tests' console answers in Chromium at 1366 and at
  420.
- NOT measured, and the page says each in its own line: the loop over a real ssh and a real sudo, or with its
  connection cut; the play by Ansible, and how Ansible carries the key's file; the Windows script made for many
  on any Windows machine; Group Policy; a management tool, and a run as the system. Also not measured: a
  thousand machines (a model alone); what a Windows machine's curl does when told to wait; an install of this
  number on a real machine.

## 0.36.0 - 2027-01-02

What is new (ADR-0029 Amendments AR and AS):
- An endpoint that says the rules in force are not its policy's - its engine's folder not its service's own, or
  open to others - stands in a state of its own, "Rules not the policy's", in the alarm's ink: in the Endpoints
  list's row, on its own page, in the Overview's count and in its group's line, by one reading. Before, the row
  and its page read "Up to date", "Out of date" or "Policy refused" - where nothing was refused - with the alarm
  beside.
- The Endpoints list has a filter for it, "Rules not the policy's"; the Overview's count and a group's line open
  it. "Policy out of date" no longer holds such an endpoint: each stands in one list.

Changed in what a program reads (the reading API):
- `policy.state` of an endpoint gives a sixth value, "rules not the policy's". A reader that knew five values
  meets it where it read "held", "behind" or "refused" of such an endpoint before.
- A fault mended: one endpoint whose group is not kept made the list of endpoints answer 500, "failed", from its
  page on, to every reading token. Its `in_force` now says "a group not kept", and the list answers. A reader
  that met that 500 meets rows.

Not done, and said (ADR-0029 AS-1, AS-2):
- The list's row of such an endpoint is six lines high on a wide screen and says the word it holds twice; and
  the count of protected places not watched still reads such an endpoint's places as watched under the policy
  whose word it holds. Each is a task of its own.

Measured, and not:
- The gate, on the rig (a virtual machine, everything as root), on the branch's last commit (c0ceb50): 3095
  passed on SQLite; with PostgreSQL in three parts (T-3) 1645, 1475 and 1120 passed, 4240 in all; the engine's
  own tests were not run there, nothing under engine/ differing from main. Two SQLite runs before it were red,
  neither by a test T-2 names: one started in a way that sets a hang-up aside, which one test waits for; one on
  a test that counts the store's filters, changed and named. The merge's own tree was gated anew, each way by
  itself: its commit says the counts, and those of GitHub's machines on the branch's last commit.
- One builder commit, read by a fresh reader that ran nothing and found nothing to mend before a merge.
- The Table ran a console from the commit's tree on the rig with six made-up endpoints - two that say the rules
  in force are not the policy's, one holding its group's word and one another - and looked in Chromium at 1366
  and at 420: the Overview's count, the list whole and by both filters, the groups, one such endpoint's page,
  the glossary. Each page answered and none was wider than its window. The row of such an endpoint is six lines
  high at 1366 (AS-1).
- NOT measured: an endpoint whose group is not kept, in a browser; the reading API by a real program; a real
  agent of 0.20.0 (its words are the constant this repository keeps); the filter over very many endpoints;
  either filter on a database other than SQLite and PostgreSQL - both now rest on a function and an equality of
  text not measured elsewhere; Windows and macOS as the console's own machine; any browser but the rig's
  Chromium; an install of this number on a real machine.

## 0.35.0 - 2027-01-02

What is new (ADR-0029 Amendments AO to AQ):
- A provider's operator who asks to enter a customer is told what was done when the entry is refused. The store
  leaves every customer the operator is inside before it writes the new entry - by design, so that an operator
  is never inside two at once - and that order is as it was. What changed is the answer: it said "nothing else
  was changed", or that a record says what it does not, after a leaving had been made. Now a refusal that comes
  once the store was asked says what the page read of the session - that it was inside a customer, by name, and
  was left there first, and where it is now - and then what may be so and cannot be read: that the operator's
  other sessions were left too, and that the record of the customer asked for may hold the line of an entry that
  was not made. The page that answers is drawn for the session as it is.
- A leaving's line that could not be written is said as kept, and written when that customer's store can be
  written - for a detached customer, when it is attached - and not as written by the server's timer.
- The removal of an operator, a customer's code made or withdrawn, and a customer added no longer say that
  nothing was changed where a write came first. raqib2/server/store.py is not touched.

Not done, and said (ADR-0029 AQ-1, AQ-2):
- Three older sentences still say of a line kept for a detached customer that it is in the record, or that the
  timer's next pass writes it; one stands beside the new sentence on the same page. And where it is this very
  session that was left, in a race, the answer names only the operator's other sessions.

Measured, and not:
- The gate, on the rig (a virtual machine, everything as root), on the branch's last commit (dfedb96): 3090
  passed on SQLite; with PostgreSQL in three parts (T-3) 1564, 1414 and 1253 passed, 4231 in all. The builder's
  SQLite run overlapped for its last nine minutes or so a PostgreSQL part that was then stopped and run again
  alone; the engine's own tests were not run there, nothing under engine/ differing from main. The merge's own
  tree was gated anew, each way by itself: its commit says the counts, and those of GitHub's machines on the
  branch's last commit.
- Two builder commits, each read by a fresh reader that ran nothing. The first review found the refusals true
  where the page can read what was done and untrue where it cannot: another session of the same operator, the
  entry's line already written, a leaving kept for a detached customer. The second found nothing the second
  commit made untrue.
- The Table ran a console with a provider on the rig and, in a browser, as its made-up operator: entered one
  customer, was refused by the guard for another from inside it - the frame still said the first - entered the
  second, and left. The refusals that follow a leaving were not made in a browser.
- NOT measured: any refusal after a leaving on a running console - a customer's store that takes no line, a
  customer detached at the machine inside the race, two requests at one moment, a commit whose answer is lost
  (the tests make each on the store's own methods); how the longer answers read on a narrow screen; any of it by
  a person who runs a provider; an install of this number on a real machine.

## 0.34.0 - 2027-01-01

What is new (ADR-0029 Amendments AK to AN):
- The alarm of an organisation's key ends when the key is well. Before, it ended only when something sealed or
  opened with the key, or at the next start; where a start had found a key that did not open what is held, only
  at a start. Now the console looks again, on the server's timer and at most once a minute, at each organisation
  whose key it holds as in trouble, as its start looks at it. A key found well ends its alarm with one line, by
  "the server's timer"; a changed kind of trouble is said once; a look that finds what was found before writes
  nothing. A look takes no key out of the console's memory and keeps no identifier; what runs late of the looks
  is counted by itself and stops neither the timer's passes nor a page. Reading a page still looks at nothing.
- An output that holds no token says so - in the failure its pass keeps, in a trial's answer and in what is said
  of a destination it had - where it said that the server's key does not open the token. The store refuses to
  leave an output on with no token given and none held; it is turned off, or kept off, with none.
- The Accounts page says that the second factor it shows is this console's, and in the row of an account that
  comes by the organisation's provider that what the provider asks is not known here.
- Where a look says a key's file is in trouble while the console still works with the key it holds, the
  organisation's notice says that, and that what the key seals will not be read after the next start if the file
  is not back.

Changed in what is sent: one sentence of one finding, where an earlier destination held no token (AN-1).

Not done, and said (ADR-0029 AN-2, AM-5):
- In the rare state of a key's file in trouble while a key is held, older words beside the new notice still say
  that sealed fields read as not set. A finding open for an organisation that this console does not hold as in
  trouble is still ended by the next opening without a count.

Measured, and not:
- The gate, on the rig (a virtual machine, everything as root), on the branch's last commit (b843531), both
  ways: 3011 passed on SQLite; with PostgreSQL in three parts (T-3) 1426, 1279 and 1369 passed, 4074 in all; the
  engine's own tests were not run there, nothing under engine/ differing from main. The merge's own tree was
  gated both ways too: its commit says the counts, and those of GitHub's machines on the branch's last commit.
- Three builder commits, each read by a fresh reader that ran nothing. The first review found that a look which
  found trouble dropped the key the console held, so that one alarm could be lost and people's codes refused,
  and that an output on with no token could not be turned off. The second found that the Table's own mend of
  where a look is counted would let eight hung looks stop every customer's pass. The third found nothing against
  the ruling's letter.
- The Table ran a console of one organisation on the rig, three times, once on each commit: its made-up key file
  put aside before the start - the alarm opened, in the frame of the Overview and of Outputs, and through more
  than a minute nothing more was written; the file put back while the console ran - within 100 seconds the
  finding was ended with one line of the installation's record and the alarm was gone from the pages; through
  more than a minute after, nothing was written; the server's log held no error.
- NOT measured: a key that does not open what is held, and a key held in memory whose file is then moved - the
  states the reviews turned on - on a running console (the tests hold them); looks that really hang on a disk
  that does not answer (the tests make them hang); an output that is on, and one that holds no token, on a
  running console; how long a look or an act's count takes at an organisation of very many accounts; Windows as
  a server; any of it on a real installation.

## 0.33.0 - 2027-01-01

What is new (ADR-0029 Amendments AI and AJ): six things the reviews of the new pages had carried.
- A new account's role is chosen, not given. The field opened on administrator, so an account added without
  touching it was an administrator; it now opens on no role, and a form sent with none makes no account.
- The Accounts page says in each account's row whether its second factor is on. The provider's page says each
  operator's own, where every row said "Your second factor is on."; and a list of operators as long as a page
  says that it may not hold them all.
- An act on the provider's page is answered where the page stood: its forms carry the search and the place the
  page was read with, so a refusal for a customer of a later page, or found by a search, opens that customer's
  part.
- Three sentences made true: one endpoint is said as one on the installation's page; an export's digest is said
  to be shown in the case's acts, where it is; and a case says that closing is asked twice until it was asked,
  and "again" only in the answer to the first asking.
- The test that holds the stylesheet's rules to their own pages is made whole.

Not done, and said (ADR-0029 AJ-2, AI-9):
- An account that comes by the organisation's own provider reads "Off": true of this console's second factor,
  and silent about the provider's. The next task gives it words of its own.
- What changes the store or the output is the task after: an output that holds no token, the alarm of a key that
  is well again, an operator who enters one customer from another, and the state of an endpoint whose rules are
  not the policy's.

Measured, and not:
- The gate, on the rig (a virtual machine, everything as root), on the branch's last commit (61c9a1c), both
  ways: 2965 passed on SQLite; with PostgreSQL in three parts (T-3) 1535, 1148 and 1302 passed, 3985 in all; the
  engine's own tests were not run there, nothing under engine/ differing from main. The merge's own tree was
  gated both ways too: its commit says the counts, and those of GitHub's machines on the branch's last commit.
- One builder commit, read by a fresh reader that ran nothing: no must in the code. It found that a key made and
  not yet confirmed reads "Off", as the Second factor page itself reads it, and that no other reader of the
  accounts passes the new yes-or-no on.
- The Table ran three consoles on the rig and, in a browser, with their made-up accounts: read the Accounts
  page's new column; sent the form that adds an account with no role, as a browser would not send it - no
  account was made; read the installation's sentence of one endpoint, a case's words before and after the first
  asking to close it, and the provider's page under a search, where an entry refused under a password that was
  not right was answered under the same search with that customer's part open.
- NOT measured: a provider with more customers than one page shows, in a browser (the test holds it); a list of
  as many operators as a page shows; an account that comes by a provider; the cost of the one column more in the
  accounts' read on a large organisation; any browser but the rig's Chromium; an install of this number on a
  real machine.

## 0.32.0 - 2027-01-01

What is new (ADR-0029 Amendments AG and AH; D-24):
- The provider's page is made anew. Before, each customer's row held four forms inside the cells of a table,
  three of them with the whole "Confirm it is you" block: a row was two screens tall, the table ran sideways,
  and every act of the page stood open at once. Now the head counts the customers read, those holding an alarm
  and those with a silent endpoint; the customers are a list, each with what its row said, one button to enter
  as an auditor, and its other acts as closed parts beneath it - entering as an administrator, and each
  permission of a private network's address - opened by the answer that refuses that customer's act and no
  other. Then adding a customer, the operators, the codes of new operators, and resetting or removing an
  operator, the removal last and apart.
- The provider's report, Your password and Second factor stand in the same shape: the report's form in sight and
  the provider's own time a closed part; turning the second factor off a closed part, last.
- Nothing that any of these pages does is changed: no act, address, method, guard, right or field of a form, and
  no read of the store.

Not done, and said (ADR-0029 AH-1, AG-8):
- An act refused for a customer who is beyond the provider's first page is answered with the first page, where
  that customer's part is not there to open. It was so before; it is the first thing carried.
- A provider's operator still has no page to change its own password.

Measured, and not:
- The gate, on the rig (a virtual machine, everything as root), on the branch's last commit (ad38aa6), both
  ways: 2930 passed on SQLite; with PostgreSQL in three parts (T-3) 1535, 1119 and 1276 passed, 3930 in all; the
  engine's own tests were not run there, nothing under engine/ differing from main. The merge's own tree was
  gated both ways too: its commit says the counts, and those of GitHub's machines on the branch's last commit.
- One builder commit, read by a fresh reader that ran nothing: no must. It found rule 11 sound on the provider's
  page - a refusal for one customer cannot open, fill or mark another's part - and every form as it was.
- The Table ran a console with a provider on the rig and, in a browser, signed in as a made-up operator with a
  second factor it had turned on there: the provider's page with two customers is one screen at 1366, where on
  0.31.0 it was some five and its table ran sideways; no form stands in a table; nothing ran past the edge at
  1366 or 420. It had an entry as administrator refused under a password that was not right - that customer's
  part open and no other, nothing typed given back; added a customer; entered a customer as an auditor. It
  looked at the pages before a session on 0.31.0 and found them sound.
- NOT measured: a provider with more customers than one page shows (AH-1), a detached customer, and a customer
  whose store is not served, in a browser; Your password on this tree in a browser; the pages in any browser but
  the rig's Chromium, in dark colours, on paper or by a reader for the blind; any of it by a person who runs a
  provider; an install of this number on a real machine.

## 0.31.0 - 2026-12-29

What is new (ADR-0029 Amendments AD to AF; D-24):
- The pages of Investigate are made anew, in the one shape of the pages before them: Search, Cases, a case,
  Reports and the timeline. Nothing that any of them does is changed: no act, address, method, guard, right or
  field of a form, and no read of the store.
- Search: the span and the filters reached for first stand in sight, the others in one closed part that is open
  where one of them is set. Above the lines found the page says what was asked and how many rows were read; the
  lines are shown as the Alerts list shows them, each with a way to its endpoint's lines and its timeline. Where
  nothing is found the page says so of what this server holds, and not of what happened on an endpoint. The form
  no longer runs past the edge of a narrow screen. A search is posted, as before, so that what is searched for
  never stands in an address.
- A case: its name, state, maker and counts at the head; then its kept lines, the server's own findings, its
  runs, its notes, its collections, its acts in the record, the export, and closing it, last and apart. Each act
  is a closed part - adding a note, asking an endpoint, the export, closing - opened by the answer that refuses
  it. What an archive proves and does not is in "About this page"; what the export does and its bounds stay
  beside it.
- Cases: the list first, open cases before closed among the rows a page holds; making a case a closed part
  beneath it. Reports and the timeline: a head that says the zone or whose span it is; the rest as it was.
- Mended, sentences that were not true past the end of a list or on a search's next page.

Measured, and not:
- The gate, on the rig (a virtual machine, everything as root), on the branch's last commit (8a8bc98), both
  ways: 2898 passed on SQLite; with PostgreSQL in three parts (T-3) 1433, 1067 and 1376 passed, 3876 in all; the
  engine's own tests were not run there, nothing under engine/ differing from main. The merge's own tree was
  gated both ways too: its commit says the counts, and those of GitHub's machines on the branch's last commit.
- Two builder commits, each read by a fresh reader that ran nothing. The first review found the forms, the
  guard, the reads and the tenants sound, and one must: a rule of the stylesheet made for Search that also
  reached a report's row of "others", on Reports and on the provider's reports; with it, three things that had
  left sight on a case's rows, and two sentences of what the export does. The second review found them mended
  and no must.
- The Table ran the console on the rig and, in a browser, with the scratch console's own made-up accounts:
  looked at Search (empty, with lines found, with none found), Cases, a case, Reports with a report shown and an
  endpoint's timeline at 1366 and at 420 - nothing ran past the edge, where on 0.30.0 Search ran 140 past it at
  420; read where each form is sent; searched for a word and found it in no address; added a note to a case; had
  an export refused under a password that was not right - the refusal at the head, the export's part open, the
  password nowhere in the page.
- NOT measured: a report past 200 rows, a collection and its lines, a closed case, and a case that holds lines,
  in a browser; a line of the largest size on a case's page; the pages in any browser but the rig's Chromium, in
  dark colours, on paper or by a reader for the blind; any of it by a person who investigates; the provider's
  reports in a browser; an install of this number on a real machine.

## 0.30.0 - 2026-12-28

What is new (ADR-0029 Amendments AA to AC; D-24):
- The pages of administration are made anew, in the one shape of the pages before them: Accounts, Settings,
  Outputs, the Activity record and the installation. Each opens on how things stand, then each alarm that stands
  from its own cause, a row of links to its sections, and the sections in the order of use. Each act is a closed
  part with the fields it had, opened by the answer that refuses it; what cannot be undone stands last and
  apart. No act, address, guard, right or field of a form is changed.
- Accounts: the list first, then adding, then changing, and removing last. Settings: time, single sign-on,
  reading tokens, then what the installation says and what is always so; the explanations moved to "About this
  page". Outputs: what leaves stands in sight before any act. The Activity record: whether the chain of the
  entries shown is whole, at its head. The installation: how it is served now, then the two ways to a
  certificate, the way back, the address, trust, and starting again last.
- The Overview's step of the output and the Outputs page ask one question, at the moment the page is read:
  whether the output's token opens now. Before, the Overview said what the console had found at its start.
  Reading either page writes nothing and keeps nothing.
- Mended, sentences that were not true in a state: "None: the console serves plain HTTP" where a certificate is
  served whose file cannot be read now; "The record holds no entry" on an address past the record's oldest
  entry; "No endpoint is enrolled" on a console that serves no certificate and has endpoints enrolled; a token
  said to be one that cannot be opened where none is held.

Not done, and said (ADR-0029 AB-8, AC-2, AC-3):
- An account's row does not say its second factor: the page's read of the accounts does not give it.
- Where an organisation's key was cleared while its output was on, some older words still speak of a token that
  cannot be opened; and the alarm of a key that is well again stands until something seals with it. Each is
  written down as a task of its own.

Measured, and not:
- The gate, on the rig (a virtual machine, everything as root), on the branch's last commit (c2e4d37), both
  ways: 2876 passed on SQLite; with PostgreSQL in three parts (T-3) 1333, 1165 and 1336 passed, 3834 in all; the
  engine's own tests were not run there, nothing under engine/ differing from main. The merge's own tree was
  gated both ways too: its commit says the counts, and those of GitHub's machines on that same commit.
- Two builder commits, each read by a fresh reader that ran nothing. The first review found the forms, the
  guard, the alarms and the tenants sound, and three faults: a name shared with the frame that put an untrue
  alarm of the second factors' keys on Outputs; a read of a page that could write a finding and a line of a
  record - of the Table's own ruling; and a sentence at the installation's head that promised a start which, in
  two states, does not come. The second review found them mended and no must.
- The Table ran the console on the rig and, in a browser, with the scratch console's own made-up accounts: read
  where each form of the five pages is sent; added an account - refused under a password that was not right, the
  refusal at the head and nothing typed given back, then made; set the organisation's time; set an output with a
  made-up address and token; and, with a made-up key put aside before the start and put back after it, read the
  Overview and Outputs as an administrator and as an auditor and compared what the store kept before and after:
  nothing but the two sign-ins. It looked at the five pages at 1366 and at 420: nothing ran past the edge.
- NOT measured: the timer's own tick while a key's alarm stands; a real collector; a real sign-in provider; the
  installation's page with a certificate served, a request waiting or a start that fell back, in a browser; the
  pages in any browser but the rig's Chromium, in dark colours, on paper or by a reader for the blind; any of it
  by a person who administers an organisation; the console on Windows as a server; an install of this number on
  a real machine.

## 0.29.0 - 2026-12-28

What is new (ADR-0029 Amendments U to Z; decision 7; D-24):
- Every form of the console is now sent by a test as a browser sends it. One test walks every page that holds a
  form, in every state that shows one, reads each of the eighty-five forms from the page's own HTML - its
  method, its address, every field - sends it, and asks that the console answers as that act. A form that no
  state reaches turns it red, and so does the fault of 0.24.0 to 0.27.0. Run first on 0.28.0's pages, it found
  no other broken form.
- Every guarded act has one form: the act's own fields first; then one block, "Confirm it is you", with one
  sentence of why and the password and the code once; then one sentence of what the act changes, and a button
  named for what it does. The guard itself - what is asked, of whom, and what the server checks - is not
  changed. What an act did, or why it did not, stands at the page's head with its mark, and the part of a
  refused act is open.
- The sentences beside the acts were each read against the act's own code and made true of it: what an output
  sends where its address changes, a copy that names the group whose policy it replaces, the sessions that
  unbinding and a change of single sign-on end, a code that replaces the one before.
- Groups and policies are made anew. The list: a group's name, how many endpoints it holds as a link to their
  list, its policy's word, and what its endpoints say of it - an endpoint that says the rules in force are not
  the policy's counted apart with the alarm's mark, never as up to date, here and on the Overview. A group's
  page: one head, each alarm that stands, then Endpoints, Policy, Protected places, Notices, and last and apart
  the removing of the group, each act a closed part in its own section.
- An endpoint's page says in its head how many alarms its newest lines hold; an endpoint that has not said its
  protected places says so in sight on the lists.
- Mended, a fault since before 0.28.0: on Settings the address the console fetches a sign-in provider's signing
  keys from was shown as a part of the program's own text - to every role, and to the person asked to confirm
  the fetched addresses. It is shown as the address. And the README's list of what leaves by an output now names
  the administrators' record.

Tried on the way, and taken out (ADR-0029 X, Y, Z-1):
- A refused act does NOT give back what was typed: the form stands as the page shows it afresh, as in 0.28.0,
  and is filled again. Giving it back was the Table's own addition; in three reviews it made three faults 0.28.0
  did not have - a private key pasted in a certificate's field would have been written back - and it was
  withdrawn whole, with a sentence the Table added in its place. One thing shows less than 0.28.0 by it: a
  refused act of single sign-on shows what the console holds, not what was typed.

Measured, and not:
- The gate, on the rig (a virtual machine, everything as root), on the branch's last commit (7472d49), both
  ways: 2852 passed on SQLite; with PostgreSQL in three parts (T-3) 1184, 1321 and 1282 passed, 3787 in all;
  none of this repository's own tests skipped; the engine's own tests were not run there, nothing under engine/
  differing from main. The merge's own tree was gated both ways too: its commit says the counts, and those of
  GitHub's machines on that same commit.
- Five builder commits, each read by a fresh reader that ran nothing: REDO four times, then no must. The first
  review found the guard whole and two sentences beside an act untrue of its code. The three after it each found
  a fault of something the Table itself had added on the way - giving back what was typed on a refusal, then a
  sentence beneath a refusal - and each was taken out; the last review followed every value a request sends and
  found none that reaches a page where 0.28.0 did not already write it.
- The Table ran the console on the rig and, in a browser, sent forms to their end as a person does, with the
  scratch console's own made-up accounts: a group made; an endpoint's move refused under a password that was not
  right - the refusal at the page's head, the act's part open, nothing typed given back, the password nowhere in
  the page - and done under the right one. It looked at the list of groups and a group's page at 1366 and at
  420.
- One test failed once on a Windows machine of GitHub's, on the commit before the last, and its cause is NOT
  known: tests/test_accounts_full.py's test of an account of the provider, where the act that marks an account
  kept for an emergency answered without its words of success. Nothing the task changed can refuse that act, by
  two readers; it passed on every other run. It is written down as open beside the tests T-2 names.
- NOT measured: the forms sent from any browser but the rig's Chromium, with a password manager, or by a person
  who comes by an organisation's own sign-in provider; the pages on paper or by a reader for the blind; the
  console on Windows; what the list of groups costs a large fleet; anything of this number on a real machine.

## 0.28.0 - 2026-12-27

Mended - a fault of 0.24.0, 0.25.0, 0.26.0 and 0.27.0 (ADR-0029 Amendment S, S-1):
- In those four numbers no form of an endpoint's page or of a group's page did anything from a browser. The
  frame of the pages, new in 0.24.0, set a name the pages use for the address of their forms; the forms were
  sent to the lists' addresses and answered by an error's page. Withdrawing an endpoint's credential, moving an
  endpoint to another group, and every act of a group's page - its policy, its protected places, its notices -
  were NOT done. Nothing wrong was done in their place, and the same acts from the command line were not
  touched. Who used one of those pages in those numbers should look again at what they meant to change: a
  credential they meant to withdraw is still good until it is withdrawn in 0.28.0 or from the command line. The
  forms go to their own pages again, and a test reads the pages' forms as a browser does.

What is new (ADR-0029 Amendment R; D-24):
- An endpoint's page is made anew. It opens on one head: the endpoint's name, its state, when it was last heard,
  its group, its policy's state and its record; beneath, each alarm that stands for it as a line that leads to
  its section, and nothing where none stands; its two acts as closed parts that open in place. Then a row of
  links and six sections in the order they are used: Alerts, Cannot see, Machine, Policy, Runs, Lines. A section
  with nothing in it is one line that says why.
- Its lines are read as an alert's row is, with the rest in "More". "Open" on the Alerts list and on the
  Overview's rows, and the page's own "Older", open the page at its lines.
- On the Alerts list a severity that differs from a level's word only by spaces, or that shows nothing, is shown
  so that the eye sees it. The Overview words a severity as the list does. A refusal kept beside another state,
  and a reason that was cut, are said wherever they are shown. On a page longer than the window the frame's side
  stands the page's whole height.

Measured, and not:
- The gate, on the rig (a virtual machine, everything as root), on the branch's last commit (c49c69c), both
  ways: 2817 passed on SQLite; with PostgreSQL in three parts (T-3) 1162, 1328 and 1233 passed, 3723 in all;
  none of this repository's own tests skipped; the engine's own tests were not run there, nothing under engine/
  differing from main. The merge's own tree was gated both ways too: its commit says the counts, and those of
  GitHub's machines on that same commit.
- One builder commit, read by a fresh reader that ran nothing and found no must. It read the fault of the forms
  first: the account true, the mend whole - no other form's address comes from a name the frame sets.
- The Table opened main's tree and the branch's in a browser on the rig and read where each form of an
  endpoint's page and of a group's page is sent: on main to the lists' addresses, on the branch to the page's
  own. It looked at the endpoint's page as pictures at 1366 and at 420, and at where "Open" lands. It did NOT
  send a form to its end in a browser: an act asks a password and a code, which the Table does not type.
- NOT measured: the page with any person but the commander, in any browser but the rig's Chromium, in one
  without container queries, on paper or by a reader for the blind; the rig's reading of this page on a real
  Windows machine before GitHub's run; the cost of the page with very many lines.

## 0.27.0 - 2026-12-27

What is new (ADR-0029 Amendments O and P; D-24):
- The Alerts list is made anew. The page keeps its two records apart under short heads: "From this server" -
  what the server itself found - and "From the endpoints" - findings and holes in capture. A row from the
  endpoints shows five things: what it is - the alarm's mark and its severity in a plain word - what happened
  with its rule beneath, the endpoint, when the server received it as how long ago with the exact time beneath,
  and "Open", which leads to the endpoint's own page from that line. A row from this server shows four.
  Everything else a row held is in its own "More"; the two long heads are whole in "About this page".
- Filters are plain links with an address of their own: all, high, medium, low, holes in capture; "Older" and
  "Newer" keep the filter, and the head says how many the list holds. A level's word stands in sight only where
  its filter holds the line: any other severity an endpoint sent reads "Other severity", with the text as it
  came in "More". An unknown filter is refused in words.
- A line that breaks its endpoint's record says so in sight and keeps its bar. A line that gave no summary says
  so in words. An empty list keeps its head and gives no verdict.
- The strip's and the Overview's counts of alarms and of holes open the list they count. On the Endpoints list,
  a refused Find reads no list, and the alarm's sentence in a row is in the alarm's ink.

Measured, and not:
- The gate, on the rig (a virtual machine, everything as root), on the branch's last commit (a77481a), both
  ways: 2797 passed on SQLite and 3691 with PostgreSQL; none of this repository's own tests skipped; the
  engine's own tests were not run there, nothing under engine/ differing from main. The merge's own tree was
  gated both ways too: its commit says the counts.
- On GitHub's machines, on that same commit before the merge, every job green. Linux: 2788 passed. Windows, in
  six parts: 382, 386, 440, 373, 469 and 351 passed - 2401 in all - and 57 skipped by their reasons.
- Two builder commits, each read by a fresh reader that ran nothing. The first found one must: a severity an
  endpoint sent in other letters read "High" in sight and was missing under the High filter; a level's word is
  now in sight only where its filter holds the line, tested with fourteen severities on each database. The
  second found no must.
- The Table ran the console on the rig and looked at the list as pictures at 1366 and at 420, "More" opened,
  each filter, and an unknown filter refused.
- NOT measured: what the filters and their counts cost an organisation with very many alerts - the level has no
  index, and a count past two hundred walks all of that organisation's alarms.
- NOT measured: the list with any person but the commander, in any browser but the rig's Chromium, in one
  without container queries, on paper or by a reader for the blind; the console on Windows; anything of this
  number on a real machine.

## 0.26.0 - 2026-12-27

What is new (ADR-0029 Amendments L and M; D-24):
- The Endpoints list is made anew. A row shows six things - its state, its name, when it was last heard as how
  long ago with the exact time beneath, its policy, its record, and what it cannot see - in plain words, each
  with the exact word as its title; everything else the row held is in its own "More". The endpoints that need
  someone come first: the silent, then those whose record is broken, then the rest by name - read so by the
  store, so that a silent endpoint is found among any number.
- Filters are plain links with an address of their own: all, silent, record broken, policy out of date, a group,
  and what is typed. The head says which list it is, how many it holds and which are shown. An unknown filter
  and a Find too long are refused in words; a list that holds none says so with one link, never that all is
  well.
- No endpoint's words take a page away: the list, a group's page and an endpoint's page answer under an endpoint
  that says the rules in force are not the policy's with no refusal kept, and say what it said. A protected
  place not watched is in sight in its row.
- The Overview's rows of silent endpoints and broken records are of all the organisation's endpoints, with how
  many more as a link; the strip's and the Overview's counts open the list they count. Add machines names what
  is wrong with the certificate beside any other reason.
- On a narrow page a row is a small block of its own; nothing runs past the page's edge at the widths looked at.

Measured, and not:
- The gate, on the rig (a virtual machine, everything as root), on the branch's last commit (3178123), both
  ways: 2765 passed on SQLite and 3653 with PostgreSQL; none of this repository's own tests skipped; the
  engine's own tests were not run there, nothing under engine/ differing from main. The merge's own tree was
  gated both ways too: its commit says the counts.
- On GitHub's machines, on that same commit before the merge, every job green. Linux: 2756 passed. Windows, in
  six parts: 403, 446, 340, 456, 349 and 375 passed - 2369 in all - and 57 skipped by their reasons; the longest
  part twenty-seven minutes of its forty, the one that also builds the agent's bundle and runs the rig's parts.
- Two builder commits, each read by a fresh reader that ran nothing. The first found one must, older than the
  task: an endpoint that says the rules in force are not the policy's, with no refusal kept, took the whole list
  away, and the new order would have put it first once silent; the list, the group's page and the endpoint's
  page now answer, and a test asks each for ninety-three ways an endpoint can speak of its policy. The second
  found no must.
- The Table ran the console on the rig and looked at the list as pictures at 1366 and at 420, "More" opened, a
  filter that finds none, and a Find refused.
- Measured by the builder on the rig, on SQLite and in process, with ten thousand endpoints: the list's read 8
  ms, the list's page 154 ms, the Overview's page 139 ms. The same on a database server over a network is NOT
  measured.
- NOT measured: the list with any person but the commander, in any browser but the rig's Chromium, in one
  without container queries, on paper or by a reader for the blind; the console on Windows; anything of this
  number on a real machine.

## 0.25.0 - 2026-12-27

What is new (ADR-0029 Amendments I and J; ADR-0028 G-1; D-24):
- The first run's page says, before its fields, where the one-time code is - printed once by the install, on the
  line after the one that says so - that only its digest is kept, and the product's own command that makes
  another, as it is typed. What a name and a password must hold is said before they are typed.
- Add machines is three numbered steps on one page: choose the system; run the one command there, whole in its
  box, with what it does and what it needs; see the machine here - the endpoints enrolled in the last hour, read
  by one read of the store's own, so that "none was enrolled" is said of all. Where the console listens to this
  machine alone, or serves no certificate another machine would trust, that is said at the second step, before
  any command. Enrolling with a token made by hand is closed beneath, unchanged in what it does.
- A bundle that does not match its digest is said as an alarm, in sight. A busy store is answered in words of
  its own, not those of a store that is not served.
- The gate: Windows' tests run in six parts, and every run says its twenty slowest tests in a line of its own.

Measured, and not:
- The gate, on the rig (a virtual machine, everything as root), on the branch's last commit (4ce2595), both
  ways: 2732 passed on SQLite and 3613 with PostgreSQL; the engine's own 4864 passed, 112 skipped; none of this
  repository's own tests skipped. The merge's own tree was gated both ways too: its commit says the counts.
- On GitHub's machines, on that same commit before the merge, every job green. Linux: 2723 passed. Windows, now
  in six parts: 470, 331, 434, 319, 400 and 382 passed - 2336 in all - and 57 skipped by their reasons; the
  longest part eighteen and a half minutes of its forty; the build of the agent's bundle and the rig's parts as
  expected.
- Two builder commits, each read by a fresh reader that ran nothing. The first found one must: "none was
  enrolled in the last hour" said where only the first two hundred endpoints by name had been read; step three
  is now one read of the store's own, of all. The second found no must.
- The Table ran the console on the rig and looked at both pages as pictures.
- Measured by the builder on the rig, on SQLite and in process: Add machines takes 12 ms with two hundred
  endpoints enrolled within the hour and 15 ms with two thousand. The read on a database server over a network
  is NOT measured.
- NOT measured: the first run's command on a machine the installer installed, with sudo; either page with any
  person but the commander, in any browser but the rig's, on a small screen or by a reader for the blind;
  anything of this number on a real machine.

## 0.24.0 - 2026-12-26

What is new (ADR-0029 Amendments D to G; D-24):
- The Overview: the page a person lands on, which answers what needs them now. First, what needs attention - the
  alarms of the last day, the highest level first, then each endpoint that is silent, each whose record is
  broken, each hole in capture - eight rows at most, each with one link that opens the thing itself, and beneath
  them a line for whatever is not shown. Then the endpoints at a glance, the five latest alerts, what the
  console cannot see gathered by its kind, and the steps of getting started until each is done.
- It reads what the Endpoints and Alerts pages read, bound to the customer as they are. A part whose read fails
  says so in its own place and the others are shown. It says that nothing needs attention only where every read
  ended well and every count is nought: an empty list is never read as a quiet fleet.
- The strip on every page of a customer now says first how many alarms stand among the newest alerts, read as a
  count and not by reading the alerts, and how many records are broken; "never reported", which could only be
  nought, is gone. A page that is no place marks the place it is reached from. The bare address and an
  operator's entering lead to the Overview.
- Every page: a text of an endpoint's own line that cannot be written - half of a pair standing alone - no
  longer makes the page answer with a failure. It is written as the replacement character and the page says so
  once. On Alerts and an endpoint's page the fault was older; what is kept, sent and exported is as it came.

Measured, and not:
- The gate, on the rig (a virtual machine, everything as root), on the branch's last commit (65906f6), both
  ways: 2695 passed on SQLite and 3570 with PostgreSQL; none of this repository's own tests skipped; the
  engine's own tests not run, the tree not differing from main under engine/. The merge's own tree was gated
  both ways too: its commit says the counts. One PostgreSQL run of the first task was red on one older test, the
  bound of the connections open to a database server (1 in 110 on main's own tree; cause not found; T-2).
- On GitHub's machines, on that same commit before the merge, every job green. Linux: 2686 passed. Windows, in
  four parts: 546, 574, 511 and 668 passed - 2299 in all - and 57 skipped by their reasons; the longest part
  twenty-six and a half minutes of its forty; the build of the agent's bundle and the rig's parts as expected.
- Five builder commits, each read by a fresh reader that ran nothing. The first four each found one must,
  narrow: a text that cannot be written failing the page; and, three times, a sentence that said nothing needs
  attention where the console had not read so. The Overview now gives no verdict of calm at all - counts, as
  they were read (ADR-0029 Amendment G). The fifth found no must.
- The Table ran the seeded console on the rig and looked at the Overview as a picture, twice, and showed it to
  the commander.
- NOT measured: the page with any person but the commander, in any browser but the rig's, in its dark colours,
  on a small screen or by a reader for the blind; what the Overview and the strip's count cost a large fleet or
  a customer with very many alerts; anything of this number on a real machine.
- Open, written down: the console keeps no word that an alarm was dealt with, so what needs attention is of the
  last day and not of what is still open; a busy store is answered in the words of a store not served; a form
  posted in an encoding of the sender's own choosing can answer its own sender with a failure (ADR-0029 F-4).

## 0.23.0 - 2026-12-26

Everything built since 0.22.0, in one merge (ADR-0028 Amendment E): fourteen phases that stood on branches while
GitHub's machines ran nothing, read there for the first time on 2026-12-25 and 26, at the stack's tip and not at
each phase's own commit. The refusal of an open on Linux (ADR-0027) is NOT in this number: its code stands on a
branch, its switch off, held for the commander's word.

Before installing over an older number:
- The store's form goes from 6 to 13 and is then split into one store for each customer. The installer does both
  and says each step; by hand, `raqib2 server upgrade-store --cannot-be-undone`, then `raqib2 server split-store
  --cannot-be-undone`. Neither can be undone: keep a copy of the store first.
- On the commander's own server a store of the form 8 was not moved: the first step failed and said only the
  failure's kind (ADR-0028 F-4). The cause is NOT known - the same move ended well on the rig. This number says
  the database's own words at such a failure, takes up a move that failed when it is run again, and says plainly
  that the service is stopped and what starts it.

What is new, by its phase:
- The engine's reach rules on its own feed; the status command started at sign-in, with its icon (ADR-0015
  Amendments C, D).
- Investigation: an endpoint's timeline, a search across endpoints, ATT&CK techniques as the rules declare them
  (ADR-0016). A case, with what was chosen for it, its export with a manifest, and a verifier that reads the
  export without the console (ADR-0017).
- General reports with statistics, for an organisation and for the provider (ADR-0018). What leaves in the forms
  other systems read: OCSF, CEF, and the record (ADR-0019).
- A program reads the console: reading tokens and the API they read (ADR-0020). The collection on request: a
  file of an endpoint's own record asked for, taken and held to its digest (ADR-0021).
- Single sign-on by OpenID Connect, with the local accounts kept as the way in when it fails (ADR-0022).
- Each customer's store its own: a directory, a router, each customer's key in the installation's key folder,
  the removal of a customer and its export, and the measures of it (ADR-0023, D-10).
- The accounts in full: a person's own password, a role changed, an account removed, the first run's code and
  the installation's own record (ADR-0024).
- Every time on a page shown in the organisation's own zone, with its offset; nothing kept or sent changes
  (ADR-0025).
- Refusing an open on Linux, the measure alone: a script that measures what the system gives, with its rails,
  and its paper (ADR-0026). Nothing refuses anything.
- The field's first word (ADR-0028): tests that need root, a zone's data or a fact of POSIX say so and are
  counted where the machine lacks it; the gate takes a skip only by a reason its own look confirms; Windows'
  tests run in four parts; a run the gate ends says where it stood; the unit's state is read before a store is
  moved; a split, an adding and a first making that failed are taken up when run again; one bound holds every
  call on every system.
- The console's frame, anew (ADR-0029, D-24): the places in groups by plain names - Endpoints, Alerts, Add
  machines, Groups and policies, Outputs, Activity record - the person's own menu, a strip of the endpoints'
  state on every page, "About this page" for what a page does not promise, three marks of shape, colour and
  word, and a glossary. The pages' own bodies are as they were: the tasks after this one take them.

Measured, and not:
- The gate, on the rig (a virtual machine, everything as root), on the branch's last commit (0aa7a1e), both
  ways: 2632 passed on SQLite and 3499 with PostgreSQL; the engine's own 4864 passed, 112 skipped; none of this
  repository's own tests skipped. The merge's own tree was gated both ways too: its commit says the counts.
- On GitHub's machines, on that same commit before the merge, every job green. Linux: 2623 passed, with three
  steps as root (the engine's path helper, a whole watch with a place a policy named, the road to the person);
  the engine's own 4863 passed, 113 skipped. Windows, in four parts: 499, 475, 422 and 840 passed - 2236 in all
  - and 57 skipped, each said by its reason (a zone by its name, where that machine holds no data of zones; a
  file's owner by its number, which that system has not); the build of the agent's bundle and the rig's parts as
  expected. The longest part took thirty-three and a half of its forty minutes: near its bound.
- GitHub's machines are given no PostgreSQL: what needs a database server - a making by the address given now
  among it (ADR-0028 D-1) - is run on the rig alone.
- Every builder's commit was read by a fresh reader that ran nothing; the last four found no must. What each
  left as a should and was not built is named in ADR-0028 E-5, F-3 and G, and in docs/review/.
- Fifteen tests of the console that rest on a fact of POSIX - a mode, an owner, a lock, a link, the removal of a
  file held open - are collected on Linux alone and named in the gate's own line.
- NOT measured: any install of this number on a real machine with systemd; the store's move on the commander's
  server; the console on Windows, which says at its start that it is not made for that system; the databases
  written for and not tested; a large fleet; the console's new look in any browser but the rig's, on any small
  screen, or by any person but the commander.

## 0.22.0 - 2026-12-03

What is new (ADR-0015 with Amendments A and B; decisions D-1, D-6, D-20; O-6 on its careful side, under D-17):
- The person is told. A finding of an AI agent's tree is made a notice for the person whose tree it is: its
  number, when, the level, the rule and its short words, the agent, and a place by its label alone - never a
  path, a command or a destination. `raqib2 status`, run as the person with no right, says the state once, or
  stays and hands each new notice to the system's own notifier.
- The road between the two. The service listens on a socket in a folder of root's own (Linux) or a named pipe
  the system's account alone can make (Windows), takes who calls from the system's word alone, and answers each
  person with their own notices, numbered on their own. The command checks that the other end is the system's
  before it believes a word, and says "not answered" and "not believed" as themselves, never as nothing found.
  Two requests of a fixed list; every count, wait and answer bounded; the road changes nothing on the machine.
- What a person is shown is the group's policy: all, high only, or none, and whether a reach of a protected
  place is always shown. The default is all. Showing less asks a reason, is recorded with who chose it, and
  raises an alarm. There is no hidden mode: the state - that the service runs, and since when - is always given;
  under a policy that shows none the answer holds one fixed line and nothing of findings or the policy.
- Whose a tree is - the owner of its first process, by the system's word - is kept on the machine alone, in the
  watch's closed home; no account's number or identifier is in any event, beat or log. The console is told
  counts alone: notices made, not made by the policy's word, not made for no person known, and what the road
  counted. A tree run as root, an agent under sudo among them, has no person and is counted.
- From the review of the last number's fixes: a label refuses every character that shows nothing; an asking of a
  stop that cannot be removed is said once and counted; on Linux, what is left of the watch's own helpers after
  a hard end is ended and said; the product's children that judge write no bytecode. The engine is 0.19.0+r2.6.

Measured, and not:
- The gate, on Linux in the Table's own environment, as root: 1341 passed (SQLite) and 1452 (PostgreSQL) on the
  branch; the engine's own 4858 passed, 112 skipped.
- On GitHub's runners, on the branch before the merge: green on both at the last commit of the branch (P4.5c) -
  Linux 1336 passed, with three steps as root (the engine's path helper, a whole watch with a place a policy
  named, the road to the person: a caller of another number answered with its own alone, the app's check, the
  watch's helpers ended after a hard end); Windows 1115 passed, with the rig's seventh part, the service run by
  the system: the pipe, its owner as the command reads it, its own list as the system says it, a caller that
  opens and leaves and the state answered after it, a notice of a new tree of the runner's own with no path in
  it, the counts in the console's store. Before it, P4.5b's commit was red once and green once on that one
  reading (B-5).
- Known, and next: a line of a tree's own feed can raise a false finding of a protected place's reach (read in
  the engine's code, not run); it cannot hide one. The engine's change is the next task's (ADR-0015 B-2).
- Not measured: a notice seen on a real desktop of either system; a second person on Windows; that a person who
  is no administrator cannot make the pipe; many people signed in; the unit's folder for the socket under a real
  systemd. The command's start at sign-in and its icon come with the packages. One review, of P4.5 (NEXT, ten
  findings, none high, fixed); its fixes are read with the next task's review.

## 0.21.0 - 2026-12-03

What is new (ADR-0014 Amendments E, I and J; ADR-0012, ADR-0013; decisions D-1, D-5, D-20):
- Protected places on the console. A group's page lists its places and adds, changes and takes one away - each a
  guarded act, judged by the engine before it is kept, a new policy, a line of the record. Taking a place away,
  changing its path, or letting its names leave asks a reason and raises an alarm. Before a group's first place,
  and before a label that holds a joining mark, the page counts the endpoints that would refuse the whole policy
  and asks for it in words. The page says what watched means and does not, what stays on the machine, and what
  it costs (not measured).
- What each endpoint said. An endpoint's page shows each place by its label: watched, or NOT protected and why;
  a place is counted watched only where the endpoint says it holds the very policy in force. The fleet's and the
  group's pages count endpoints with a place not watched. All of it from what the endpoint said, never from what
  the console sent.
- A watch asked to end. At every stop - a policy taken, a restart, the service's Stop, an uninstall - the
  service asks its watch to end and waits for it within a bound; the watch closes its feeds, so that on Windows
  its entries are taken back and the audit of the file system is turned off where the watch had turned it on.
  The hard end is the last resort, said with what it may leave. Before this number the audit stayed on for good
  after the first policy taken while a place was protected: read on GitHub's Windows before the merge, and
  fixed.
- One vocabulary of what was done to a place, for both systems, each saying only what it can tell apart (the
  engine is 0.19.0+r2.5). A label takes the joining marks some scripts are written with, in composed form.
- The endpoint's saying that the rules in force are not the policy's has words and an alarm of its own. A kept
  trust can be let go from the Installation page, by a guarded act with its confirmation.

Measured, and not:
- The gate, on Linux in the Table's own environment, as root: 1287 tests passed with SQLite and 1395 with
  PostgreSQL beside it, on the branch; the engine's own 4847 passed, 112 skipped.
- On GitHub's runners, on the branch before the merge: the run of 383fdd2 green on both: Linux 1286 tests
  passed, with the path helper's own tests and the whole watch as root in their steps; Windows 1071 tests passed
  and the rig's six parts as expected.
- Read on GitHub's Windows by the rig's sixth part, the watch run by the system's own service: a place a policy
  named watched, shown, taken away; its entry gone and the audit as it was. Read on GitHub's Linux as root: the
  same with the kernel's marks. One reading, said and not held: a file opened for writing and closed with
  nothing written was not said written by the Windows feed.
- Not measured: a watch of many places closing within its bound on Windows; a stop at shutdown; a real Windows
  10 or 11; an AI agent reaching a place; the pages' counts on a large fleet; the cost of watching a busy place.
  One review, of P4.4 (REDO, two findings high, fixed); its fixes are read with the next task's review.

## 0.20.0 - 2026-12-02

What is new (ADR-0014 Amendments E, G and H; decisions D-1, D-5, D-20):
- A policy holds protected places. Beside its rules, a group's policy names places: for each a label, the system
  it is of, its whole path, and whether the names inside it may leave the machine - by default they may not. The
  engine judges them on the server and again on the endpoint, as it judges rules; a place refused refuses the
  policy whole. An endpoint takes its own system's places in the same taking as its rules and hands them to the
  engine's watch (the engine is 0.19.0+r2.4); places of another system are passed over and said by their count.
  No page of the console names a place yet: that is the next number.
- Names kept on the machine. Where a place's names may not leave, the line of a reach holds the place's label,
  what was done and whether it was a file or a folder - no path, and nothing made from one - and the whole reach
  with its path is kept in a record of the watch's own on the machine, closed and bounded, never sent. Nothing
  the watch says of a place is made from an error's own words, which can hold a path. The program's own name is
  held back where the program lies inside such a place.
- What may be protected: not a file system's root, the kernel's own trees, a drive's root or the system's own
  folder. A label is letters, digits, spaces, hyphens, underscores and full stops.
- Each beat says each place by its label - watched, or NOT protected and why - and the console keeps what the
  endpoint said. The store is at its fifth schema.
- An agent before this number refuses a policy that names a place, its rules with it: endpoints are brought to
  this number before a group's policy names its first place.

Measured, and not:
- The gate, on Linux in the Table's own environment: 1266 tests with SQLite alone and 1368 with PostgreSQL
  beside it, and the engine's own 4835 passed, 112 skipped, on the branch.
- On GitHub's runners, on the fixes' own commit: green on Linux (1266 tests, the engine's own, and the path
  helper's real tests as root: 4 passed) and on Windows (1053 tests, and the rig's five parts). Said as it
  happened: the Table's own job merged this number on the word of GitHub's run of the commit BEFORE the fixes -
  it asked for the branch's newest run and was given the older one - and the run of the fixes' own commit was
  read only after the merge. It was green; the merge did not wait for it, and should have. The job now asks for
  the run of the very commit.
- Held by tests on Linux: a name from inside a place whose names are kept is looked for, and not found, in
  everything the watch writes and the agent sends, with the watch's own readings made to fail. Read on GitHub's
  Windows by the rig: the feed's line of each act holds no path.
- Not measured: a whole watch, as the system's own service, with a place a policy named - on either system; an
  AI agent reaching a place; what watching a busy place costs a machine, and how fast the Security log of a
  Windows machine fills from it; how fast the record on the machine fills. One review, of P4.3 (REDO, one
  finding high - a name could leave in an error's words - fixed); its fixes are read with the next task's
  review.

## 0.19.0 - 2026-12-02

What is new (ADR-0014 decision 4, with its Amendments C, D and F; decisions D-1, D-5, D-9):
- Protected paths, watched: the engine on Windows (the engine is now 0.19.0+r2.3). Where a place is protected,
  the watch turns on the audit of the file system if it is off - success alone, the machine's own setting, said
  - and sets one audit entry of its own on the place, inherited by what is in it, touching no other entry and no
  access entry at all. It reads the Security log for the file events that name a place and turns each into the
  same line as on Linux: what was done, the place's label, the process and its program. An event that names no
  place is read no further and kept nowhere. Nothing refuses, delays or answers an open (D-1).
- A place is held by one handle while its list is read and set, so that it cannot be swapped for another between
  the look and the setting. For that moment - and at no other time - another program's open of the place may be
  refused by the system; a round's look at a place asks nothing the system weighs against anybody (ADR-0014
  Amendment F, decision D-1). The entry is removed, it alone, when the place is no longer named or the watch
  ends, and the audit is turned off again only by the run that turned it on. What a watch that died left on is
  never turned off by a later one - it may have become the organisation's own - and is said at each start.
- What cannot be watched is said for that place, by its label: a link, a share, a drive's root, a place too
  large, a list holding entries the watch does not know, the audit turned off by another, the entry gone, the
  log turned over or not readable. A place is said watched only once the log can tell of it.
- On Linux (ADR-0014 C-10): a parent read where no beginning of the process was heard is not taken as a record;
  an answer of the helper's not of its form makes every place NOT protected until the next good one.
- No place can be named yet: the policy's places and the console's pages are the next number.

Measured, and not:
- The gate, on Linux in the Table's own environment: 1215 tests with SQLite alone and 1312 with PostgreSQL
  beside it, and the engine's own 4817 passed, 112 skipped, on the branch.
- On GitHub's runners, on the branch before the merge: green on Linux (1215 tests, the engine's own, and the
  path helper's real tests as root: 4 passed in 1.01s) and on Windows (1005 tests, and the rig's five parts).
- Read on GitHub's Windows (Server 2025) by the rig's fifth part, as the machine's administrator, on real
  folders: the audit off before, success alone turned on, one entry set; a child's reads, write, rename, removal
  and listing, in the place and in a folder inside, each told with the label; at the close the entry gone, the
  folder's lists and owner as before, the audit off again by the system's own word; a list set through a held
  handle reaching what is inside; a rename of the place, and of the folder above it, refused while the place is
  held. The first build of this was written with no Windows machine and read right at its first run there; the
  rig then read two faults of the review's fix before anything was merged - the hold did not stop a rename of
  the place itself, and taking the entry back left the list's mark of protection changed on the folder - and
  reads both mended.
- Not measured: the watch as the system's own service with a place named; an AI agent reaching a place; an
  organisation's audit policy laid over the watch's; a Security log turned over, cleared or full; a rename
  racing the setting of a list; a place of many thousands of entries; another version of Windows. One review, of
  P4.2 (REDO, one finding high, fixed); its fixes are read with the next task's review.

## 0.18.0 - 2026-12-02

What is new (ADR-0014 with its Amendments A and B; ADR-0006 Amendment E; ADR-0013 Amendment C; ADR-0012
Amendment F; decisions D-1, D-5, D-9):
- Protected paths, watched: the engine on Linux (the engine is now 0.19.0+r2.2). The watch reads the protected
  places from a file in its home, and a helper process of its own holds the kernel's marks on them, folder by
  folder, following no link. Each reach of a place - opened, read, written, made, renamed, removed - becomes a
  line with the place's label, the process and its program. Nothing outside a place is kept, and nothing
  refuses, delays or answers an open (D-1).
- Whose reach it was is told from the watch's own record of processes. A reach by a process in an agent's tree
  is a finding of the new rule PROTECTED-PATH, high. A reach the record cannot place is kept and marked so, a
  finding of PROTECTED-PATH-UNPLACED: it is not called an agent's and it is not dropped. A reach by a process
  that is nobody's agent is counted and not kept.
- What cannot be watched is said for that place, by its label, for as long as it stands: a place that is a link,
  is not there, is on a share, passes a bound, lost its marks or its events, or whose helper ended.
- No place can be named yet: the policy's places and the console's pages are a later number. Windows is a later
  number too; there the watch runs as before.
- Mended in the console (a fault of 0.17.0): with endpoints enrolled, the page's confirmation for a new
  certificate posted a word the page refused, so that only the way back could be confirmed there. A confirmation
  is now good once. Past the bound of trusts kept a change is refused, none dropped.
- On the endpoint: where the engine's folder is not the service's own, the endpoint says that the rules in force
  are not the policy's.

Measured, and not:
- The gate, on Linux in the Table's own environment: 1214 tests with SQLite alone and 1311 with PostgreSQL
  beside it, and the engine's own 4769 passed, 112 skipped, on the branch.
- On GitHub's runners, on the branch before the merge: green on Linux (1214 tests, the engine's own, and the
  path helper's real tests as root: 4 passed in 1.00s) and on Windows (1004 tests, and the rig's four parts).
- The path helper's real tests ran as root on GitHub's Linux (kernel 7.0, ext4) and here (6.18). The first build
  of this number did not start the engine's watch on Windows at all: GitHub's Windows rig read that, on a real
  installed service, before anything was merged, and reads it starting now.
- Not measured: an AI agent reaching a protected place (the children were the tests' own); any file system but
  ext4; a network share; a place with thousands of folders; a machine under load; the false alarms of real work;
  a container's view of a place. One review, of P4.1 (REDO, three findings high, fixed); its fixes are read with
  the next task's review.

## 0.17.0 - 2026-12-02

What is new (ADR-0013 with its Amendments A and B; ADR-0012 Amendment E; decisions D-19, D-20):
- The installation's settings on the console: a page for the console's own certificate, its address and port,
  and the proxy it stands behind. With a provider it is the operators'; a customer neither sees nor sets it.
  With one organisation it is its administrator's. Each change is a guarded act and a line in the record.
- The certificate, each organisation's own (D-19), two ways: the console makes a key and a request for a
  certificate, and the key never leaves the server; or a certificate, its chain and its key that the
  organisation holds already. Either is judged before it is kept - the key the certificate's, the chain in
  order, holding now and a day more, the key's kind and size, its names - tried by a handshake of the console
  with itself, and then serves new connections without a restart. The key lies in a closed folder outside the
  database and is never shown. The one before is kept, and a way back puts it in force again.
- What new machines trust the console by is set there too, three ways: the console's own certificate, each
  machine's own store, or the organisation's own authority. The console keeps every trust it has handed out, and
  a new certificate that one of them does not cover is refused until a second confirmation that says, in words
  and with the count, that those endpoints will not hear the console until each is given the new trust. The
  console sends no trust to an endpoint.
- No page leaves a console that does not start: a start that cannot load its pair, or listen on its address,
  falls back to the one before and then to the unit's own, with an alarm. A pair that has ended, or ends within
  thirty days, is said with an alarm. `raqib2 server forget` puts the console's settings aside so that the
  unit's rule again.
- An endpoint that says its engine's rules were changed by another is an alarm on the console. The agent's
  `--policy` word is gone.
- On the endpoint (ADR-0012 Amendment E): a link in place of the engine's folder is removed as a link alone; a
  connection made after a request's bound is ended at once; a line owed in the endpoint's record is carried; a
  document that cannot be held is a refusal that stands.

Measured, and not:
- The gate, on Linux in the Table's own environment: 1207 tests with SQLite alone and 1304 with PostgreSQL
  beside it, on the branch; the engine's own tests ran with them.
- On GitHub's runners, on the branch before the merge: green on Linux (1207 tests) and on Windows (1003 tests,
  and the rig's four parts).
- The installation's settings are the server's, and their tests are collected on Linux alone: with a real
  console on loopback, a certificate changed while it serves and the next handshake showing the new one; a pair
  that does not serve refused; a start falling back from a pair it cannot load and from an address it cannot
  listen on.
- Not measured: the unit of the system starting the service again after it ended itself; the closed folder under
  the unit's own hardening; forgetting run as root; a certificate of a real authority; a browser; a fleet losing
  and regaining its console; the removal of a link on Windows. One review, of P3.4; its fixes are read with the
  next task's review.

## 0.16.0 - 2026-12-02

What is new (ADR-0012 decisions 7 and 8, with its Amendments C and D; decisions D-1, D-20):
- The policy reaches the endpoints. An endpoint's service says in each beat that it takes policies, the word it
  holds, the rules its own engine reports off, and a refusal that stands. When its group's word is another, it
  asks for the document on the road its lines go, holds the bytes to the word, and gives all of it to its own
  engine in a process of its own, bounded: the switches and thresholds, each added rule made again from its
  answers and judged by the engine's loader and fixture runner.
- Whole or not at all. All accepted: the engine's rules are made equal to the policy and the watch is started
  again - a stop said as the policy's own, with its word, never counted as a death. Anything refused: nothing of
  it is taken, the policy held stays, and the refusal is said with the engine's reason. Where a placing cannot
  be completed or believed, or the engine's rules are found changed by another, the endpoint goes back to the
  catalog as it comes, says so, and takes its group's policy anew.
- Offline, an endpoint judges with the policy it holds for as long as it takes; the capture path makes no call.
  A fault of the road or of the endpoint itself is tried again and is never a refusal that stands.
- The endpoint's own record: each policy taken and each refused is written in the agent's home, taken and
  refused apart, so that what was taken cannot be pushed out. `agent status` says the policy held.
- One bound of time now holds a whole request of the agent's - connecting, handshake, headers, body - for a beat
  as for a document; an answer the agent cannot read is no answer and ends nothing.
- The server (the review's part two): the judging's finding says its folder removed only when it was; two more
  forms of an IPv4 address carried in IPv6 are judged; what an endpoint said of its policy is written again only
  when it changed.

Measured, and not:
- The gate, on Linux in the Table's own environment: 1157 tests with SQLite alone and 1249 with PostgreSQL
  beside it, on the branch.
- On GitHub's runners, on the branch before the merge: green on Linux (1157 tests) and on Windows (1003 tests,
  and the rig's four parts).
- Read on GitHub's Windows by the rig, on a real installed service running as the system: a policy made on a
  console is taken; the endpoint says its word and the rule off by its own engine's report; a policy its engine
  refuses is kept out and said. On Linux the same is held by a test with a real console on loopback.
- Not measured: any machine of the field; how long an endpoint is unwatched while a policy is taken (on Windows
  up to about thirty seconds, said in its beat); a Windows machine where another program holds the rules folder;
  a fleet taking one policy at once. A policy is not signed (O-12). One review, of P3.3; its fixes are read with
  the next task's review.

## 0.15.0 - 2026-12-01

What is new (ADR-0012 with its Amendments A and B; ADR-0011 Amendment C; decisions D-1, D-2, D-20):
- Groups and policies on the console. Every endpoint is in one group of its organisation - `all` until an
  administrator moves it. A group has one policy in force and the history of all it had; a policy is never
  changed, a change makes the next one, and its word (`p<number>-<digits>`) names its very bytes. A way back and
  a copy to another group each make a new policy.
- The rules, from the console (D-20). A group's page shows the engine's rules as the engine lists them; an
  administrator turns one off or on, sets a threshold inside the bounds its rule gives, and adds a rule by the
  engine's form - a program is run, a file under a place is touched, a host is reached, a tool is used - with
  one example that must fire and one that must not. All of it is judged by the engine itself, in a process of
  the server's own that is ended at its bound, before anything is kept; what the engine refuses is shown in the
  engine's words. A rule's file is not taken from a browser. A rule set there judges and tells; it gives no
  power to act (D-1).
- Each change is a guarded act of the organisation's administrator, with a reason where a rule goes off or away,
  a line in the record with the policy's words before and after, and a finding that leaves by the organisation's
  output - with an alarm when a rule is turned off or removed.
- What an endpoint says of its policy, and what is shown: held, behind (both words, since when), refused (its
  engine's reason), or taking none; the rules its own engine reports off, with the reason given. What an
  endpoint says of its policy never costs its beat. The beat's answer names the group's policy to an agent that
  says it takes policies, and the document is given to that endpoint alone. No agent takes one yet: that is the
  next number. An agent of 0.14.0 is answered as before.
- A page of settings says of each setting where it is set, and of those still the server's shell's, which task
  brings them and which two stay there for good.
- The output (ADR-0011 Amendment C): a finding of the output's own is never sent by it, and the events set aside
  in one pass make one finding; an address the server's own system answers for is refused, as is all of
  0.0.0.0/8, and an IPv4 address carried in an IPv6 one is judged too; the collector's codes for one event's
  form set that event aside; the one bound holds through the TLS handshake. The console's script for Windows:
  its listing must name itself. The gate masks the tests' database's host and name.

Measured, and not:
- The gate, on Linux in the Table's own environment: 1071 tests with SQLite alone and 1161 with PostgreSQL
  beside it, on the branch; the engine's own tests ran with them.
- On GitHub's runners, on the branch before the merge: green on Linux (1071 tests) and on Windows (939 tests,
  and the rig's three parts).
- Seen once and not explained: one run of the gate on the fixes' commit, in the Table's environment, ended
  interrupted (1026 tests passed, none failed, pytest's exit 2); the runs after it, there and on GitHub, were
  whole. On GitHub's Windows one test of the fixes failed for comparing a folder's short name with its whole
  one, and was corrected by the Table.
- Not measured: no endpoint takes a policy yet, so nothing of a policy was read on a machine; the engine's
  judging under the server's own unit of the system; a browser on the new pages; a real Splunk (O-4); the
  server's own-address check on a machine of many addresses. A policy is not signed (O-12). One review, of P3.2;
  its fixes are read with the next task's review.

## 0.14.0 - 2026-12-01

What is new (ADR-0011 with its Amendments A and B; ADR-0010 Amendment I; decisions D-2, D-12, D-20):
- The output to Splunk. An organisation's administrator sets, on the console's Output page, a collector of the
  organisation's own: its address (https alone), its token, an index, a source and a source type where wanted,
  and what the console trusts - the system's store or certificates pasted there. Nothing is sent until it is
  turned on, and the page says before that what leaves: every line that carries an alarm, whole - which may hold
  a command line - each break of a chain, and each finding of the server's own. Lines the server only counted
  are not sent: it does not have them.
- Sent by the server's timer, never by the request that brought a line; once each and at least once - an event
  may arrive twice, and the page says so. A mark per organisation moves on the collector's own word of success
  alone. A collector that does not answer is said on the page, counted, tried again at growing waits and, after
  fifteen minutes, a finding; nothing is dropped. An event the collector refuses for what it is is set aside
  with a finding of its own and stays in the console's store.
- The token is sealed by the server's key and never shown again. TLS is checked always; no setting turns it off;
  no redirect is followed; a whole call has one bound of time. The connection is made from the console's server,
  to an address judged at each sending: the machine's own and the link's are refused always, and a private
  network's is taken for one organisation's installation or, in a provider's, for a customer the operator
  allowed. A trial is asked on the page and sent by the timer.
- The gate ends a test that waits past five minutes, red, and prints what names it, the test's own thread first;
  a run has a bound; the tests' database's address is not printed.
- The console's script for Windows: its check that its new folder is empty fails closed; the script clears names
  of its own that a prompt could have set. The install fills in the folder for programs' data from the system's
  own folder, not from the prompt's environment.

Measured, and not:
- The gate, on Linux in the Table's own environment: 1040 tests of ours and 4687 of the engine's on SQLite, 1117
  of ours with PostgreSQL 16.
- The gate on GitHub, asked by hand for the branch and its logs read: Linux 1040 tests and the engine's 4689;
  Windows 908, and the rig's three parts as expected.
- NOT measured against a real Splunk (open decision O-4): the collector in every test is a stand of the tests'
  own, written from Splunk's published protocol - in process, and over real TLS on loopback. A proxy between the
  console and a collector was not tried. The pages were not looked at in a real browser. The one bound of a call
  was read on loopback alone.
- One review, of P3.1; its fixes, and the Table's own two fixes of tests after GitHub's reading, are read with
  the next task's review.

## 0.13.0 - 2026-12-01

What is new (ADR-0010 with its Amendments F, G and H, the third of its tasks; decision D-13 for Windows):
- A Windows machine is added from the console. "Add a machine" offers Windows beside Linux: a token for one use
  and one hour and a script of the command shell made for this console, shown with its SHA-256 and given as a
  file. Run by an administrator on the machine, it makes a folder of its own under the folder for programs and
  closes it to the system and administrators before anything is written there; writes the console's certificate
  and the token; fetches the Windows bundle from the console with the system's own curl by that certificate
  alone; holds the bundle's SHA-256 before anything of it is unpacked; installs by the bundle's own Python;
  removes its folder. Each step is said, each failure stops it in words, and its exit is the install's.
- Nothing of the system's checking is turned off. A console whose certificate is an authority's gets a script
  that names no certificate: the machine's own store judges the console. Windows is offered by the names a
  certificate holds, not by an address in numbers.
- The server's bundle carries the Windows endpoint's bundle beside Linux's, placed where root alone writes; the
  console serves it to a good token alone.
- The install reads the folders for programs and for programs' data from the system's own registry and refuses
  an environment that names others; judges the copied code as the service will; the uninstall removes the code's
  folder only where its mark, its owner and its list are ours. The copy of the console's certificates holds
  certificates alone.

Measured, and not:
- The gate, on Linux in the Table's own environment: 999 tests of ours and 4687 of the engine's on SQLite, 1055
  of ours with PostgreSQL 16.
- The gate on GitHub, asked by hand for the branch and its logs read: Linux 999 tests and the engine's 4689;
  Windows 867, and the rig's three parts as expected.
- The rig's third part, on GitHub's Windows machine (Server 2025, x64), read at every run: a console run on the
  machine's own loopback with a certificate in the shape the server's install makes - a stand for the
  measurement, the server is not built for Windows; the system's curl refusing a name the certificate does not
  hold; the script as the console's maker makes it, run by the command shell, every step said; an endpoint
  installed and enrolled; from the console's store, the endpoint heard again from its service, its system read
  as windows, its lines counted; then removed and the script's folder gone.
- Said, not solved: the script is run by an administrator, and whatever already runs as that administrator on
  that machine can change the script before it is run or the prompt it runs in. Adding a machine is done before
  it is in the hands of what it is to watch. A run broken off leaves the closed folder with the token, good for
  its one use and one hour.
- Not measured: the page's own road on a real browser to a real Windows machine - the rig makes the script by
  the console's maker and the token by the store; a console whose certificate is an authority's; a Windows for
  people's machines (10, 11) and its prompt under the system's consent for administrators; a start at boot;
  anything on a machine that is not GitHub's. GitHub's Linux job hung once in the gate on this branch, at a
  commit that passed here, and was not seen again: its cause is not known. One review, of P2.3; its fixes, and
  the Table's own after the readings, are read with the next task's review.

## 0.12.0 - 2026-12-01

What is new (ADR-0010 with its Amendments C, D and E, the second of its tasks):
- The endpoint on Windows is a service. From the unpacked bundle, by an administrator: `install.cmd --server URL
  (--token-file FILE | --later) [--ca FILE]` makes the state's folder closed to the system and administrators in
  the one call that makes it, copies the code and the bundle's own Python under the folder for programs with
  every file held to the bundle's list, judges the code whole, makes the service `Raqib2Agent` (the system's
  account, automatic, started again after a failure), enrols or waits, starts it and reads it as running. At the
  first step that fails, what was made is removed and that is said, with the service's own number and words
  where it refused to start. `uninstall.cmd [--purge]` stops it, waits for no process of ours, removes the
  service and the code, and leaves the state unless asked.
- The service's process is Raqib 2's own runner over the engine's measured calls to the service manager; nothing
  of the engine is changed. It judges its home and its code before it says that it runs. It runs the engine's
  host watch as a child, held in a job of the system's so that the child never outlives it, and the sender
  beside it. `agent service status` reads the service with no rights and says its number with its words. A
  service has no console: at a Stop the child is ended hard, its run cut and not closed.
- A certificate file given to the install is copied into the state's folder and the endpoint is enrolled with
  the copy; on Windows it is judged at every load. A path's kind, owner and list are read through one handle
  that does not follow a link. A home is made closed in the one call that makes it.
- Fixed, found on a real Windows: a private file was written there with every line's end as two bytes (since
  0.3.0); a path that held a NUL was read up to it.

Measured, and not:
- The gate, on Linux in the Table's own environment: 913 tests of ours and 4687 of the engine's on SQLite, 969
  of ours with PostgreSQL 16.
- The gate on GitHub, asked by hand for the branch and its logs read: Linux 913 tests; Windows 784, and the
  rig's two parts as expected.
- The rig, on GitHub's Windows machine (Server 2025, x64), read at every run: installed with `--later`; the
  service running, a process of its own, automatic, the system's account, our command with its home, our mark;
  the engine's events file there and growing; `agent status`; the child ended and a new one seen after about
  half a minute; the service's own process ended from outside, its child gone with it, the service started again
  by the system with a new child; stopped, no process of ours left; uninstalled; the name asked again and not
  there; `--purge` and the state gone.
- Not measured: an enrolment from Windows against a console over a network, and lines from a Windows endpoint
  seen on a console - the rig installs with `--later`; a start at boot; a Shutdown; a Windows for people's
  machines (10, 11) - who owns what an administrator makes there is not measured; ARM64; what the engine's watch
  sees as the system's account. The console does not give a command for Windows yet, and nothing holds the
  bundle's own digest until it does (P2.3). Whoever holds the system's privilege to back up reads any file
  whatever its list. One review, of P2.2; its fixes, and the Table's own after the readings, are read with the
  next task's review.

## 0.11.0 - 2026-12-01

What is new (ADR-0010 with its Amendments A and B, the first of its two tasks):
- On Windows the agent judges its place by the system's own lists. It reads the owner and the access list of its
  home, its files, its code and its interpreter by the system's calls, and refuses to load where anyone but the
  system, administrators, the system's installer service or the account it runs as may write them - or, for its
  home and its credential, read them. A list that cannot be read is a refusal, never a warning. The code's and
  the interpreter's folders are judged whole, every file by its own list, when the service starts and at
  `status`. `agent judge PATH [--secret]` says the answer for any path.
- A home the agent makes on Windows gets a list of its own, cut from what is above it, before the server is
  asked for anything; the credential is made inside it, judged, and removed and said where refused.
- The machine's identity on Windows: its system and version, its interfaces with their hardware and IP addresses
  by the system's call. Whether a device is behind an interface is said as not told.
- The Windows bundle: `tools/build.sh --windows` makes raqib2-<version>-windows-agent-x64.zip, which carries
  python.org's own package for embedding (3.13.17, x64) held to its digest in a lock file, unchanged, with the
  agent's and the engine's code unpacked beside it and every file's digest listed. No Python need be installed
  on the machine. Nothing in it is signed by us (D-19).
- A copy of the store pages its rows by plain comparisons.

Measured, and not:
- The gate, on Linux in the Table's own environment: 837 tests of ours and 4687 of the engine's on SQLite, 893
  of ours with PostgreSQL 16.
- The gate on GitHub, asked by hand for the branch and its logs read: Linux 837 tests; Windows 708, and the
  rig's first part as expected.
- The rig's first part, on GitHub's Windows machine (Server 2025, x64), read: the bundle built with its package
  fetched and held to its digest; unpacked, every file against the list; its own Python saying the version and
  `agent status`; a folder cut to the system and administrators judged and accepted, for a secret too; a folder
  that lets ordinary users modify refused, naming them and the right. The facts the design rests on were
  measured first (docs/measurements/2026-12-01-windows-runner.md).
- Not measured: the reading of interfaces on a real machine's own cards beyond the tests' run there; a Windows
  for people's machines (10, 11); ARM64; anything as LocalSystem. No service and no install exist for Windows
  yet (P2.2), so nothing here watches a Windows machine. Whoever holds the system's privilege to back up reads
  any file whatever its list: not judged, and said. One review, of P2.1; its fixes are read with the next task's
  review.

## 0.10.0 - 2026-12-01

What is new (ADR-0001 Amendments D and E; ADR-0009 Amendment C; ADR-0008 Amendment D):
- GitHub runs the gate again, and it is green there on Linux and on Windows for the first time since the engine
  was brought in. main had been red on all three systems, by faults of the tests' own that the gate could not
  see on Linux alone; each is fixed by its ruling and none by asserting less on Linux. The workflow runs at a
  push to main and by hand for a branch; it has no macOS job (D-18).
- On Windows the agent says, in its status, at enrolment and to the console, that the protection of its folder
  and files was not judged there; it says of the credential's file what is true on its system. Judging by the
  system's own access lists comes with the endpoint on Windows (ADR-0010).
- A line that says it is an alarm is an alarm of its endpoint whatever its kind, kept, counted and shown. (Rows
  of such lines kept by 0.9.0 are not marked again; 0.9.0 was installed nowhere.)
- A copy of the store carries the runs' counts, their values and the heads of the engine's runs, so that nothing
  counted before a copy is counted again in silence after it.
- The write that ends a lapsed operator's session judges the lapse in that write; a session used since is left.
  The whole install with a real Python is its own test, red in words where no Python of the system's own fits;
  the refusal of a Python that others can write is another.

Measured, and not:
- The gate, on Linux in the Table's own environment: 713 tests of ours and 4687 of the engine's on SQLite, 769
  of ours with PostgreSQL 16.
- The gate on GitHub, asked by hand for the branch and its logs read: Linux 713 tests and the engine's 4689 (108
  skipped there), with the whole install read by the system's own Python; Windows 585.
- Not measured: Windows runs the tests of the agent and of what does not need a POSIX shell; the server, the
  installs and the service are not for Windows and are not read there, and the gate's line names the files.
  Nothing of this number ran on a machine that is not GitHub's or the Table's. ADR-0010 (the endpoint on
  Windows) is designed and not built. One review, of P1.10; its fixes were not reviewed again.

## 0.9.0 - 2026-12-01

What is new (ADR-0009 with its Amendments A and B; ADR-0008 Amendment C; decision D-12):
- The server stores alarms and proves the rest. An endpoint sends whole every line that is not of a kind known
  to carry no alarm - an alarm's, a kind nobody knows, a line that is no event - and every other line as its
  digest in its place. The server checks each against its run's chain, counts it, and keeps nothing of a line
  that came as its digest. A beat is not a row. An older agent that sends every line whole is served the same
  way. Lines held before this number stay.
- A line dropped, added, doubled or changed on the way is still a break, kept and shown. A run of the engine has
  one head for its endpoint: a run sent again from its start, or continued from another place, is a break of its
  own word, once.
- For each run the server keeps its count, how many lines it holds whole, and one value made of every line's
  digest in order; the Endpoint's page says them, and that the other lines are on the endpoint. A function sets
  a collected events file against a run and answers whether it agrees (called by nothing until Phase 3's
  collection). The store's schema is version 2, moved by the store's own step.
- A line the server refuses is passed as a gap with the reason, never sent for ever.
- From 0.8.0's review: a second factor's key that the server's key does not open is said as that, to the person,
  in the record and at the console's start; an operator's leaving and its entering are each one write; the
  server's key lies at /etc/raqib2/factor.key and an install never makes a new key over factors already sealed;
  a new operator's code is shown and withdrawn on the master page; a page of refusal says "entered" and has the
  way out; the install refuses a glibc older than 2.34.

Measured, and not:
- The gate, on Linux in the Table's own environment: 686 tests of ours on SQLite, 740 with PostgreSQL 16.
- A limit, said (threat model T-4; open decision O-11): the chain has no key and an endpoint's requests are
  bound by a credential sent with them. Whatever ends TLS before the console - an organisation's own proxy - can
  change what passes, and can pass an alarm's line as its digest alone, which is then counted and not kept, with
  no break. Each request signed with the credential is planned with Phase 4.
- Not measured: nothing of this number ran on a real machine - the wire over a real port, the install's key step
  under the real root, a server started with another key, a glibc that is older. One review, of P1.9; its fixes
  are read with the next task's review. Carried: a line of a kind not known that says `alarm: true` is kept and
  shown as a line, not yet counted among the endpoint's alarms.

## 0.8.0 - 2026-12-01

What is new (ADR-0008 with its Amendments A and B; decisions D-11 and D-20, toward D-10):
- Signing in asks a name and a password and nothing else. An organisation has a sign-in suffix and its people
  sign in as `name@suffix`; where the installation holds one organisation alone, the bare name is enough. The
  organisation field is gone. One answer at one cost whatever was wrong.
- The provider's master page (`server init --provider`, `install-server.sh --provider`): the provider's
  operators are of the installation, not of any customer; they see every customer on one page, add a customer
  with its suffix and its first administrator's one-time code, and enter a customer as an auditor, or as an
  administrator by the password again and a reason. Each entry and each leaving is written in that customer's
  own record, whatever ends the session; an operator is in one customer at a time; every page says so while
  entered. An installation without a provider has no such page.
- The second factor: a code from an authenticator application (RFC 6238), turned on with a confirmed code and
  the password, ten spare codes for one use; required of operators, and of an organisation's accounts where its
  administrator sets it. Turned off, reset by an administrator or another operator, and - for one locked out
  with nobody above - by a command of the server's own, written in the record as such. The guarded acts ask it.
- A factor's key is kept sealed by the `cryptography` library (pinned at 50.0.2) under a key of the server's own
  that lies outside the database, made at install and in no copy of the store. A console started without it says
  that the second factor cannot be turned on.
- The installation's own chained record, read by operators: their signing in and out, operators made and
  removed, factors, customers added, codes made and withdrawn, the server's commands. Attempts are counted under
  the organisation and the name; a name holds no `@`; `/first-run` answers the same everywhere, and a customer's
  first code ends after seven days.

Measured, and not:
- The gate, on Linux in the Table's own environment: 667 tests of ours and 4687 of the engine's on SQLite, 710
  of ours with PostgreSQL 16.
- Not measured: no authenticator application, no browser and no real machine ran the new pages, the install's
  key step or the server's commands; the codes are held to RFC 6238's vector in the tests. The server's bundle
  now asks glibc 2.34 or later (Ubuntu 22.04, Debian 12, RHEL 9), and the install does not check it itself yet.
- Known and carried to the next task (ADR-0008 Amendment B): the server's key lies in the state's folder and is
  to lie under /etc/raqib2; no command seals the keys again under a new server's key; a new operator's code is
  not listed on the master page; a page of refusal does not say "entered". One review, of P1.8; its fixes are
  read with the next task's review.

## 0.7.0 - 2026-12-01

What is new (ADR-0007 with its Amendment A; decisions D-13 and D-16):
- A machine is known on the console by what it is: its host name, its system, its interfaces with their hardware
  and IP addresses, said by the endpoint at enrolment and when they change; and, apart, the address the console
  heard it from. The Fleet shows host name, address and system beside the enrolled name, and is searched by any
  of them; the Endpoint's page shows all of it.
- A change of identity is said: another machine sending with an endpoint's credential is an alarm, judged on
  real hardware addresses so that a dock, a bridge or a randomised address raises none.
- Installing from the console (D-13's first way): "Add a machine" on the Enrolment page gives a token for one
  use and one hour and a script for the other machine, which checks the console's certificate and the bundle's
  digest before it installs and enrols. The server's bundle carries the endpoint's, placed where root alone
  writes. Linux; Windows is said on the page as not built yet.
- The three systems' workflow follows the engine's coming in; the gate itself makes the engine's run on Linux
  alone.

Measured, and not:
- The gate, on Linux in the Table's own environment: 657 tests of ours and 4687 of the engine's on SQLite, 694
  of ours with PostgreSQL 16.
- Not read on a real machine: the identity read from a real system, the script run over a real port and a real
  terminal, a second machine of a real network given its agent, the bundle placed at the real root. The workflow
  not read on GitHub. One review; its fixes not reviewed again.

## 0.6.0 - 2026-11-30

What is new (ADR-0006 with its Amendments A to D; decisions D-9 and D-15):
- The engine is in this repository, under engine/: the public Raqib at 0.19.0, byte for byte, with the digest of
  every file brought (441) and a test that holds each one unchanged but the four this number changes. The pin is
  gone; the engine says its version as 0.19.0+r2.1, and the endpoint's bundle carries a wheel built from
  engine/. The first Raqib's repository was read and not touched.
- The gate holds the engine's lists itself: the allowance D-15 ruled (595 lines of the engine's own files, by
  digest - addresses of outside services, ranges it judges by, placeholders; read by the Table) and the list of
  the base's digests are constants of the gate, which fails where either differs. It runs the engine's own tests
  where anything of the engine differs from main, and says when it did not.
- The engine's first change: its record of rounds is bounded (32 MiB unless said) and turned over once, so that
  at most twice the bound lies on the disk; each turning is said in its notes and events, and a turning whose
  saying a crash lost is said at the next start. On the first real machine that record grew some 40 MB a day
  with no bound.

Measured, and not:
- The gate, on Linux in the Table's own environment: 569 tests of ours and 4687 of the engine's on SQLite, 605 of ours with PostgreSQL 16. The Table computed the base's digests from the
  public commit apart from the builder: all 441 equal (docs/measurements/2026-11-30-engine-base.md).
- Of the engine's 6,452 tests at its commit, 4,687 run here; 110 are skipped by the engine itself as tests of
  other systems; 146 are deselected and 19 files not brought, each named with its need in engine/LEFT - they
  need the public repository's own papers, tools or rig. Four of those files are unit tests of the engine's
  rules (tree, cross, demands, and its documents' test): ADR-0006 Amendment D keeps those parts of the engine
  unchanged until their tests run here.
- Not read on a real machine: this bundle installed, the engine's version in the Fleet's column, a turning at
  the real bound. Windows and macOS not read; the three systems' workflow was not changed for the engine and
  will fail if GitHub starts its jobs - a task of its own. One review; its fixes not reviewed again.

## 0.5.0 - 2026-11-28

What is new (ADR-0005 Amendments B and C, from the first read on a real machine):
- What an endpoint cannot see is the engine's own word: the service reads the holes the engine names, from the
  engine's files, and sends them in every beat; the Fleet says how many, the Endpoint's page each one. On the
  real machine the console had said "nothing named" of an engine that named eleven.
- A console other machines reach: `install-server.sh --self-signed NAMES` makes a key and a certificate with the
  system's openssl and listens on every IPv4 address; its words say what that exposes. An endpoint is given the
  certificate by `--ca`.
- `raqib2 agent server` moves an enrolled endpoint to its console's new address, its credential kept.

Measured, and not:
- The gate, three times: 550 tests on SQLite (twice), 586 with PostgreSQL 16, on Linux in the Table's own
  environment. A test that had failed by chance was found (an element dropped from a set) and made sure.
- Not read on a real machine yet: the engine's holes from a real engine reaching the console; --self-signed, the
  console serving on the network under systemd, a second machine or a browser reaching it; the move of an
  enrolment. Windows and macOS not read. One review; its fixes not reviewed again.

## 0.4.0 - 2026-11-28

What is new:
- The endpoint's one service (ADR-0005 with its Amendment A): `raqib2 agent service` runs the engine's own host
  watch as its child and the sender beside it; an engine that dies, or lives and no longer beats, or is not the
  pinned version, is said as a gap; capture never waits on the server.
- Installing on Linux with one command each, from a bundle and with no network: `install-server.sh`, `install-
  agent.sh`, `uninstall.sh`, with hardened systemd units. `tools/build.sh` makes the endpoint's bundle and a
  server's bundle for a named CPython (3.12, 3.13 and 3.14 were built), with a lock file of digests.
- A store's URL is given by `--db-file` or a variable, never on a command line.

Measured, and not:
- Read on a real machine for the first time (docs/measurements/2026-11-28-field-linux.md): Ubuntu Server
  26.04.1, Python 3.14, systemd 259 - both units taken and running, the engine watching under the hardening, the
  console on loopback alone, modes and owners as written. The first run there found a fault no test had shown,
  fixed before this number.
- Not read there yet: the reader of process events under the unit; enrolment and a line on the console; a death
  of the engine under systemd; the uninstall. packaging/linux/README still lists as not measured some things
  this read measured; it is corrected with the next task.
- The gate: 516 tests on SQLite, 552 with PostgreSQL 16, on Linux in the Table's own environment. Windows and
  macOS not read. One review; its fixes not reviewed again.

## 0.3.0 - 2026-11-28

What is new:
- Enrolment (ADR-0004 with its Amendment A): an administrator makes a token on the console's Enrolment page;
  `raqib2 agent enrol --server URL --token-file FILE` joins a machine to the organisation and keeps its
  credential in a file of its own. A credential is withdrawn on the endpoint's page.
- The ingest: `raqib2 agent run` sends the engine's lines from a cursor that follows the server's count, beats,
  and says what it found wrong with the engine's file - cut short, replaced, gone, or never there. Offline it
  waits and loses nothing: the engine's file is the queue. `raqib2 agent status` says its state. The endpoint's
  side is the standard library alone.
- Silence as a finding: the server's timer writes one line when an endpoint falls silent and one when it is
  heard again, says when the timer itself last passed, and writes its own absence as a finding instead of
  blaming endpoints for it.
- Bounds: a right credential is never turned away for its address; one endpoint cannot spend the server.

Not measured, and not built:
- Read on Linux only, in the Table's own environment: 437 tests on SQLite, 473 with PostgreSQL 16. Windows and
  macOS not read (the account's billing); the protection of the credential's file on Windows not measured.
- Tried by hand on a real loopback port: a token made in a browser, a machine enrolled, the engine's own lines
  sent and shown, a second use of the token refused, a silence written after three beats of a real clock, a file
  never there said and then said as read. Never over a real certificate, never from a second machine, never with
  more than one endpoint, never with several server processes.
- One review; its fixes (P1.3b) were not reviewed again. One fault was found by hand after them and fixed.
- The agent does not start the engine and neither runs as a service yet: the packages are the next task.

## 0.2.0 - 2026-11-28

What is new:
- The store (raqib2/server/store.py, ADR-0002 with its Amendment A): the one place that speaks to a database,
  over SQLAlchemy Core. Every method takes the tenant first; one writer of a tenant at a time; an endpoint's
  lines kept as their bytes and their chains checked with the engine's own code; the administrators' record as a
  chain. Tested on SQLite and on PostgreSQL 16 (a UTF8 database). MySQL, MariaDB, SQL Server and Oracle are
  written for and not tested.
- `raqib2 db copy --from URL --to URL`: an installation moved from one database to another, of the same kind or
  not, with what was compared said at its end.
- The console, a web system (raqib2/server/web.py, ADR-0003 with its Amendments A and B): `raqib2 server init`
  and `raqib2 server run`; a first-run page taken with a one-time code; sign-in by organisation, name and
  password; three roles; the pages Fleet (silence and a break of a chain shown as alarms for the whole
  organisation), one Endpoint, Findings, the administrators' Record and Accounts. On loopback alone without a
  certificate; `--origin` behind the organisation's own proxy. No script, one stylesheet, light and dark.
- D-10 written down: a provider's customers each on storage of their own (not built).

Not measured, and not built:
- Read on Linux only, in the Table's own environment (ADR-0001 Amendment C): 401 tests on SQLite, 433 with
  PostgreSQL. Windows and macOS not read: GitHub starts no job on this repository (the account's billing).
- The console was served on the loopback address and signed in to through a real browser there; never with a
  real certificate, never behind a real proxy, never from another machine.
- Each of the two tasks had one review; the fixes of those reviews (P1.2c) were not reviewed again.
- Nothing sends the console an event yet: enrolment and the ingest are the next task. The second factor is not
  built, and the sign-in page says so. The console's words are English alone.

## 0.1.0 - 2026-11-28

What is new:
- The gate (tools/gate.py, tools/gate.sh): one standard-library program that says whether a commit may land -
  HANDOFF's length, ASCII outside docs, no real address, host or user's name as far as a program can tell, no
  private key, the engine installed at the pinned commit, the tests - and prints what it cannot see.
- The engine pinned: Raqib 0.17.0 at a named commit (raqib2/engine.py, pyproject.toml).
- The workflow for CI on the three systems (ADR-0001, its Amendments A to C).

Not measured:
- The gate on Windows and macOS: GitHub started no job on this private repository (the account's billing). It
  was read on Linux only, in the Table's own environment, which is not a machine of the rig's.
