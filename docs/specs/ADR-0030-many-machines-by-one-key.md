# ADR-0030 - Many machines by one key; the agents managed from the console

Status: ruled by the Table under D-17 (2027-01-02), on the commander's words D-25 and D-26. His to overrule.

## Context

The commander tried 0.35.0's road of adding a machine - one command, typed on each machine, with a token good
for that machine and an hour (ADR-0007 decision 4) - and said it is not easy enough. First (D-25): a discovery
mode, the console finding the live machines and installing on them with a user and a password that enter them.
Then, the same morning (D-26): the way Tenable Vulnerability Management installs and controls its agents is the
best way for us.

That way, as its maker's own documents say it (read 2027-01-02): an agent is installed on each host by its
system's package and linked by one command that carries a linking key, the manager's address and, where wanted,
the groups it joins; many hosts are reached by the organisation's own software for pushing programs through its
network, and the maker's console logs in to none of them; once linked, agents are managed from the console - by
groups, by profiles that fix an agent's version and its use of the processor, by windows in which no update is
applied, and by unlinking those long inactive.

What the Table read in this tree before ruling (AC-1): the Enrolment page's `enrolment`, `machine_offered`,
`machine_script`, `machine_download`, `windows_script` and `windows_download` in raqib2/server/web.py;
raqib2/server/machine.py `make` and `command`; the store's `token_add` - a token is already good for up to
thirty days and a thousand enrolments (ADR-0004 decision 2), while "Add a machine" makes one for one use and one
hour; and the endpoint's enrolment in raqib2/server/api.py, which takes a name and no group.

## Decisions

1. The console logs in to no machine. It keeps no credential of a machine and sends none. D-25's second half - a
user and a password given to the console - is not built: D-26 names a way that does not need it, and open
decision O-10 had named its cost, a console that is the key to every machine. Whoever has the right to enter the
machines - an administrator at his own terminal, or the organisation's own tool - does the entering; the console
gives him what to run.

2. A key for many machines. "Add machines" gains its second way beside one machine: many. An administrator names
the system, the address the machines reach the console by (one `machine_offered` gives), for how many machines
(1 to 1000) and for how many days (1 to 30), and gives its password again. The key is the enrolment token as it
is: shown once, kept as its digest, its uses counted, withdrawn by an act, each enrolment a line in the record.
Nothing of the store changes: no table, column or form.

3. Linux. The script is the one ADR-0007 makes: it holds no token, checks the console by its certificate's
fingerprint and the bundle by its digest. Its fetch address is good for as long as the key. On each machine the
token stands in a file root alone reads, never on a command line (ADR-0004 A-4). The page gives, made for this
console and ready to copy: the command for one machine, as today; a loop for an administrator's own terminal,
which by his own SSH access puts the token's file and runs the script on each machine of a list and removes the
file; and a short Ansible play that does the same. The token itself is in none of these texts: it is shown once,
beside them, to be put in a file.

4. Windows. The script carries the key, as it carries a token today (ADR-0010 F-2), made for many. The page
gives the ways an organisation runs it on many machines - a computer's startup script by Group Policy, and the
command a management tool runs as the system - each in a few lines.

5. A key that lies where many read it. A script that carries a key, or a file that holds one, placed where every
signed-in person of a domain can read it, gives each of them the key until it ends or is spent: they can enrol a
machine that is not the organisation's (the threat model's stolen token). The page says so where it gives those
ways, beside what bounds it: the key's days and its count, its withdrawal when the work is done, the record's
line for every enrolment and the list of those enrolled in the last hour.

6. What is said as not measured. Each way the page gives that was not run on a real machine says so in its own
line, on the page (rule 7): Group Policy, a management tool, Ansible, the loop over SSH. They stop saying it one
by one, at the field's word.

7. The group at enrolment - its own task. An agent of that maker names its groups itself. Here the group is the
administrator's to give: it is bound to the key when the key is made, and a machine that enrols by it joins that
group; the machine says nothing of groups (an endpoint may lie about itself). It needs a column beside a token,
and so a form of the store: a task of its own, read before it is ruled.

8. Managing from the console - tasks that follow. In one place for each endpoint and for many at once: its name
changed; its credential withdrawn, said plainly as unlinking; its agent's version. Two things are deliberately
not that maker's: an endpoint long silent is never unlinked by the console itself - silence is an alarm here
(rule 4) - and the agent's update from the console waits for the key that signs packages (O-5), which is the
commander's.

9. Packages. deb, rpm and MSI, so that an organisation's tool installs by the system's own means:
docs/ROADMAP.md's entry, moved up behind decisions 2 to 8.

10. Discovery as what is not covered. D-25's first half stays, without a login: within ranges that root gives at
the machine - the permission to scan, as the commander said, a fact of the machine and not of a session - the
console may be asked which addresses answer and which of them no enrolled endpoint says as its own. Off unless
root turns it on; never by itself; its own amendment, measured before it is ruled.

## The tasks

- P17.1: decisions 2 to 6 - the key for many machines, and the texts that carry it.
- Then, each read before it is ruled: the group bound to a key (7); managing from the console (8); packages (9);
  discovery as what is not covered (10).

## Measured, and not

Nothing of this record is measured yet. The field's word for P17.1, before it is called working: on the
commander's machines, one key made for several, two machines enrolled by it from his own terminal with the loop,
the count of the key's uses on the page, and the key withdrawn.

## Amendment A - P17.1 stopped, rightly: the fetches of a key for many; what P17.1b builds (2027-01-02)

The builder stopped before building, with a paper (docs/review/2027-01-02-P17.1-questions.md). ADR-0007 A-7
bounds a token's fetches at five, whatever its uses (`FETCHES_MOST` and `token_fetched` in
raqib2/server/store.py, asked by api.py), and each machine's script fetches the bundle by the token before it
enrols: a key the page made for two hundred machines would have enrolled five at most. The builder measured it
on the tree - two to five machines, then "fetches spent" - and on a copy with one line changed. The Table had
read `token_add` and not this bound, and wrote in decision 2 that nothing of the store changes: its own error,
of the kind AC-1 names, found before a line was built. Taken under D-17, the commander's to overrule:

- A-1 (Q-1: the fetches of a key). A token's fetches are bounded at five for each enrolment it is good for. A
  token for one machine keeps its five (ADR-0007 A-7 as it is); a key for a thousand may be fetched five
  thousand times at most, each a line in the record as today, under the rate of a credential. In
  raqib2/server/store.py `token_fetched` alone, with the count its record line says; no table, column or form;
  api.py is not touched. Decision 2's sentence is corrected so: one read of the store's changes its bound.
- A-2 (Q-2: many at the same moment). Machines that take a startup script start together, and the console
  answers most of them that they are to wait. The script made for many waits the seconds the answer names and a
  spread of its own choosing - so that they do not ask together again - and asks again, a bounded number of
  times, saying each wait; after the last it says so and ends as refused. On Windows by the means its script
  has, said as not measured. The script for one machine stays as it is, byte for byte.
- A-3 (Q-3: the same script run again). A startup script runs at every start. The script made for many asks
  first whether the agent is there; where it is, it says so and ends well, nothing fetched and no fetch of the
  key spent. The play passes over such a machine. The script for one machine stays as it is.
- A-4 (Q-4, Q-5, Q-6: as the builder would take them). The loop keeps a sudo that asks nothing, and the page
  says whose login that needs; who has neither has the play. One line says what becomes of the texts when the
  console is given another number or certificate while a key is good: they are refused by what they check - make
  a new key and withdraw the old. The Windows script made for many says its own count and days.
- A-5 (the texts). As the paper proposes them: the act and its fields, their bounds and the refusal's words; the
  loop; the play; Group Policy; a management tool; the two warnings and what bounds a key; each way's own line
  of what was not measured. The play is read once by a reader of YAML outside the gate and the paper says so; no
  test rests on it.
- A-6 (tests). As the paper lists, and: A-1 at its edges - a token of one use keeps five and not one more; of n
  uses, five times n and not one more; a key for many enrols as many, each by the whole road, and no more. A-2
  against a console that answers to wait and then gives: the waits bounded, and said. A-3.

## Amendment B - P17.1b reviewed REDO: what "the agent is there" means; what P17.1c mends (2027-01-02)

P17.1b (e80cd93) built decisions 2 to 6 as Amendment A ruled them, behind the gate green both ways (3176 tests
on SQLite, 4325 with PostgreSQL in three parts). A fresh reviewer found the key, its bound, its guard and the
texts' handling of the key sound, and two things untrue (docs/review/2027-01-02-P17.1b.md). Both stand on
sentences of the Table's own: A-3 said "whether the agent is there" and did not say what that is; A-4 took,
unread, that a renewed certificate refuses every text. Taken under D-17, the commander's to overrule:

- B-1 (finding 1: "there" is the state and the service both). On Linux the agent is there where its state and
  its service's unit both stand; then the script made for many says so and ends well, nothing fetched. Where one
  stands without the other - an agent removed and its state left, an enrolment whose install did not end - the
  script says which it found and what to run, fetches nothing, and ends as refused: the loop says NOT added, and
  the play fails on that machine and does not pass over it. The play asks the same question first, by its own
  means, and puts no key on a machine that has the agent (the builder's Q-1). Tests hold each of the three
  states, for the script, the loop and the play's text.
- B-2 (finding 2: a renewed certificate). The line says what is so, for each: the Linux texts, and the Windows
  script where the console's certificate is its own, are refused by what they check when the certificate is
  another; the Windows script where the certificate is an authority's goes on working with a certificate that
  authority renewed; every text is refused by another number's bundle. A test holds the Windows ways.
- B-3 (finding 7: no one-line command for many). The way for many gives no command that fetches the script: its
  address would stand on a command line for up to thirty days, and whoever read it could spend the key's fetches
  without the key. One machine's own way, above it on the page, keeps its command and its hour. Whatever the
  store keeps beside a key for many to know its system, no fetch address of it is shown or answers. Decision 3's
  "the command for one machine, as today" is withdrawn for the way for many.
- B-4 (findings 3 to 6 and 8: said plainly). A Windows machine whose agent was installed to enrol later is not
  enrolled by the script made for many: the page and the script say so, and what 0 means to a tool is said as it
  is. A run broken off may leave the key on the machine: the page for many says so itself, for Windows and for
  the loop, and the loop's line of what was not measured names a connection cut in the middle. What was measured
  of one machine's script is said whole, as its own page says it. The loop needs sudo on each machine, root's
  login too. Of the play: how Ansible carries a file to a machine is its own and was not measured here - the key
  may pass through a folder of the login's.
- B-5 (finding 9: tests). One machine's scripts are held byte for byte where the certificate is an authority's
  too. The fresh sign-in of the new act is held by what the console answers, not by a list alone.
- B-6 (the builder's questions). Q-2: an enrolment told to wait is the agent's own code and a task of its own,
  with B-1's second state now said and refused. Q-3: the ten minutes of Group Policy are from memory; the page's
  line of what was not measured says that the waits' length was chosen by it. Q-5: the script made for many is
  downloaded under a name of its own, and the loop and the play name that one.

## Amendment C - P17.1c reviewed NEXT; merged as 0.37.0; what is carried (2027-01-02)

P17.1c (782053b) mended what Amendment B ruled, behind the gate green both ways (3190 tests on SQLite, 4340 with
PostgreSQL in three parts) and on GitHub's machines. A second fresh reviewer found nothing to mend before a
merge (docs/review/2027-01-02-P17.1c.md). Decisions 2 to 6 are merged as 0.37.0: a key for many machines, and
the texts that carry it. None of those texts was run on a real machine: the field's word of this record is owed
before any of it is called working. Taken under D-17, the commander's to overrule:

- C-1 (finding 1 and q-2: both files, and an agent that never ran). An install that failed after its unit was
  written leaves the state and the unit both; the script made for many then ends well, saying that whether the
  agent runs is not said. What tells of such a machine today is the console: it enrolled and was not heard
  again, and is silent there. Whether the script is to ask the system if the service runs, and end as refused
  where it does not, is measured on a real machine before it is ruled (rule 7): the first item of the next task.
- C-2 (findings 2, 4 and q-3: the play says it). The play says a line of its own for a machine it passes over;
  the page speaks of a play broken off as it speaks of the loop; the play's own words say where the console's
  address is read. The loop's sentence of a machine not added is made exact. The same task.
- C-3 (finding 3: the advice for a state alone). The way that is true whatever became of the credential - remove
  the state and add the machine again - is named first; keeping the enrolment is said with its condition, that
  the credential is still good on the console; and where the endpoint's bundle comes from is said. The same
  task.
- C-4 (findings 5 and 6). A test holds again that one machine's script address ends at its token's last second
  and at its withdrawal, which the withdrawn test had held; the test that takes either of two answers holds the
  one; the comment is made true. The same task.
- C-5 (q-1: as built). The Windows script made for many has a name of its own, as Linux's has.

## Amendment D - P17.2 reviewed REDO: a sentence that says more than the page shows (2027-01-02)

P17.2 (34999eb) built C-2 to C-4 behind the gate green both ways (3195 tests on SQLite, 4346 with PostgreSQL in
three parts). A fresh reviewer found the play, the advice and the tests sound, and one sentence of the page
untrue (docs/review/2027-01-02-P17.2.md): of an install that failed after it enrolled, "step 3 shows it" - and
step 3 shows the last hour alone, and twenty endpoints at most. Taken under D-17, the commander's to overrule:

- D-1 (finding 1: where an enrolled machine is read). A machine that enrolled and whose install then failed, or
  whose connection was cut after it enrolled, is said as NOT added by the loop and is enrolled all the same. The
  page says so of both, and says where that is read: among the organisation's endpoints, by its name - the
  Endpoints list - and not in step 3 alone, whose hour and whose count the page names. And the sentence of what
  stands above NOT added is made true for a loop that said nothing above it.
- D-2 (findings 2 and 3: the advice). The condition for keeping an enrolment is said of this machine: that the
  credential held under that name is the one this machine was given - no other machine was enrolled under the
  name since. The advice says the bundle's SHA-256, which the script holds, and to check the file carried
  against it before it is unpacked.
- D-3 (findings 4 and 5: what is from memory, and what is not said). Where the play's folder lies is said as
  from memory, not looked at. A folder's name is said by what makes it - six characters, not six letters - in
  the loop's line too. Of a machine that has the agent, the page says for the loop and the script, as it says
  for the play, that whether it runs is not said.
- D-4 (finding 6 and the questions: carried, written down). The case of a credential withdrawn and not yet heard
  has no test; the heard case is shown by the agent's own code and not through the install, whose Python is a
  stand-in. q-1: the play's folder stays Ansible's to place. q-2, q-3: the advice names the certificate and the
  folder as install-server.sh has them; a console started by hand with another folder, and a script older than
  the console's number, name what may not be there - the page's line of a renewed console already sends to a new
  key.
