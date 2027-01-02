# ADR-0029 - the console designed anew, for the person who uses it

The Table, 2026-12-25. Decisions D-2, D-17, D-20, D-24; CLAUDE.md rules 4, 8, 11; ADR-0003 (the console, a web
system), ADR-0025 (a time shown in the organisation's own time).

## Status

Accepted by the Table under D-17, on the commander's word D-24; every decision is his to overrule. Named as his
first: decision 2 (plain words on the page, the exact word one step away), decision 9 (no script and nothing
fetched from outside) and decision 11 (English alone for now). Built as P15.1 to P15.5, after the stack is
merged. Judged by pictures and by his own look.

## Context

The commander tried the console on his machine and ruled it very bad for the person who uses it, and asked that
the best designs of such consoles be reviewed and an excellent, easy one chosen (D-24). The Table ran the
console of the stack's tip on the rig with its seeding script and looked at each page as a picture. Seen there:

- It opens on the table of endpoints. No page answers the first question of whoever opens it: what needs me now.
- Each page begins with two to four paragraphs of what the console does not promise, before anything of the
  organisation's own; some name this project's design papers.
- The labels are the design's own words - HELD, BEHIND, TAKING NONE, a break of a chain, WHOLE, "its beat 3600
  s", "address it reaches the console from" - which a person must learn before reading a row.
- Thirteen places stand in one flat list: the day's work, the administration and the person's own password side
  by side.
- Every page carries two lines about time zones at its head. Every act's form carries a password and a code
  field. An empty table is a sentence with no next step. An endpoint's page is eleven boxes of equal weight,
  five of them saying that the agent said nothing.
- The commander himself, at the first run, did not know where the one-time code was, nor how an enrolment token
  is had.

Reviewed, and named so that no standard is claimed: the writing of the designers of two security consoles on
progressive disclosure - the least a person needs to act comes first, the rest is one step away; the rule of
breadth first, an overview before the tables; that the role decides what comes first - a queue for whoever
triages, the fleet's health for whoever answers for it, a search for whoever investigates; a public design
system's rules that a status is shown by shape, colour and word together and never by colour alone, and that an
empty state stands in the place of the missing data, keeps the table's head, and offers one next step.

## The design's own principles

- **Sight first.** The product's reason is that it says what it saw and what it could not see. The console has
  one idea, the same on every page: a thing is SEEN, NOT SEEN (silent, blind, a gap, a break) or an ALARM -
  three marks, each a shape, a colour and a word.
- **The answer before the explanation.** A page shows the organisation's state first. What the console cannot
  promise is kept whole and one step away. Nothing that is said today is dropped (rule 4): it is moved.
- **Plain words on the page, the exact word one step away.** A row says "up to date", "out of date", "last heard
  a minute ago"; the design's exact word and the exact time stand in the row's own detail and in a glossary.
- **One next step.** Every empty state and every alarm says the one thing to do next, as a link.
- **Calm.** One accent. Red is for an alarm that needs someone, and for nothing else.

## Decisions

- 1 (places). The side list is in four groups. Watch: Overview (new, where a person lands), Endpoints (today's
  Fleet), Alerts (today's Findings). Investigate: Search, Cases, Reports. Set up: Add machines (today's
  Enrolment), Groups and policies, Outputs. Administration: Accounts, Settings, Activity record. The person's
  own - password, second factor, signing out - is a menu at the person's name. A provider's operator has a fifth
  group, the provider's. No address of a page changes.
- 2 (words). Each label a person reads is given a plain form beside the design's exact one, in the one file of
  words, by a table this ADR's first task writes and the Table rules line by line. A glossary page gives each
  plain word with its exact meaning, in the sentences the pages carry today.
- 3 (the head of every page). The organisation, the person and their role, and the zone as a short mark (its
  sentence one step away). Beneath it one strip: endpoints silent, chains broken, the console's own blind time -
  each a count with its mark, each a link to the list it counts. Silence stays an alarm on every page, whatever
  page is shown (rule 4); it no longer takes the page.
- 4 (the Overview). In this order: what needs attention (alarms by severity, endpoints silent, chains broken,
  the console's blind time); the fleet at a glance (how many are heard, silent, never heard; how many hold the
  policy's present word); the latest alerts; what cannot be seen, as counts; and, until each is done, the steps
  of getting started. Every number is a link to the list it counts. No chart that answers no question. Its reads
  are those the pages make today, within their bounds; what it costs a large fleet is NOT measured.
- 5 (lists). Endpoints, Alerts, the record, cases: a bar of filters at the head (state, severity, time, group,
  words), fewer columns - what a person decides by - with the rest on the row's own page, a time as "ago" with
  the exact time beneath, a severity as mark and word, pages of a stated length. An empty list keeps its head
  and says one next step.
- 6 (an endpoint's page). A head: its name, its mark, when it was last heard, its group, its policy's state, its
  acts. Then, in the order they are used: its alerts, what it cannot see, its machine, its policy, its lines. A
  section with nothing in it is one line that says why, not a box.
- 7 (acts). A form shows the act's own fields first; the password and the code that every guarded act asks stand
  once, at the form's end, as one block named for what it is: confirming that it is you. The guard itself does
  not change.
- 8 (the first run, and getting started). The first-run page says where its code is - printed once by the
  install - and the command that makes another. Add machines is three steps on one page: choose the system, run
  this there, see it appear here; the token by hand is beneath them.
- 9 (no script, nothing from outside). Pages stay HTML and one stylesheet of the console's own, as today. What
  opens and closes does so by the browser's own means. No font, script, picture or style is fetched from
  anywhere but the console.
- 10 (the look). Colours, sizes and spaces are named once in the stylesheet and used by name. A light ground
  with dark ink, and a dark one where the person's system asks it. One accent, a deep green, for what is seen
  and for links; an ochre for what is not seen; red for an alarm. Three marks of different shapes - a full
  circle, a half circle, a triangle - so that colour alone never carries a state. The side list is quiet and
  light, not a dark slab. The system's own faces, numbers of one width, a fixed-width face for names, paths and
  digests alone.
- 11 (language). English now. The words stand in one file, which is what a second language needs. Arabic, with
  the page laid out from the right, is named and not built: his to ask.
- 12 (what does not change). Every address, every act, every guard and every right; every word that is kept in a
  record or that leaves; rule 11. A test that holds a page's words is changed only where decision 2's table
  renames a label, each named.
- 13 (tasks). P15.1: the frame of every page - the places, the head and its strip, the named colours and marks,
  "About this page", the glossary - with no page's body changed. P15.2: the Overview, the first run, Add
  machines. P15.3: the lists. P15.4: an endpoint's page. P15.5: the other pages' forms and empty states. Each
  task ends with pictures of its pages, taken on the rig from the seeded console and kept under docs/design/,
  for the reviewer and the commander to look at.
- 14 (how it is judged). By the pictures, read as a person reads a page, and by the commander's own look, which
  is the field's word. A page is not done because its tests pass.

## Measured and not measured

Seen by the Table: the console's pages as they are, as pictures, on the rig. NOT measured: any person but the
commander using it; a small screen; a reader for the blind; what the Overview's counts cost a large fleet.

## Amendment A - what P15.1 builds: the frame, ruled line by line (2026-12-25)

Decision 2 left the table of words to the first task and decision 13 asked for pictures kept in the tree. Both
are changed here, before any building, so that the first task builds and does not design. Taken under D-17, the
commander's to overrule.

- A-1 (the places' names). Fleet becomes Endpoints; Findings, Alerts; Enrolment, Add machines; Record, Activity
  record; Output (and "Output to Splunk"), Outputs; Groups, Groups and policies. Search, Cases, Reports,
  Accounts and Settings keep their names. A page's head follows its place's name. No address changes.
- A-2 (the groups). Watch: Endpoints, Alerts. Investigate: Search, Cases, Reports. Set up: Add machines, Groups
  and policies, Outputs. Administration: Accounts, Settings, Activity record. The provider's three places stand
  as a fifth group, Provider, for an operator alone. A group's name is a small heading in sentence case, not a
  link. The Overview is P15.2's: until it is built the first place is Endpoints, as today.
- A-3 (the person's menu). The person's name and role at the head open, by the browser's own means, a small
  menu: Password (where the page exists for them today), Second factor, Glossary, Sign out. These leave the side
  list. The rights and the forms are as today.
- A-4 (the head). The organisation's name; the zone as a short mark - its name and its offset now - whose whole
  sentence, as ADR-0025 words it, stands in "About this page"; the server's time, named "Server time"; the
  person's menu. Nothing ADR-0025 asks is dropped: the sentence is on every page that shows a time, one step
  away.
- A-5 (the strip). Beneath the head, on every page of a customer: how many endpoints are silent, how many have
  never reported, and how many are reporting, each with its mark and each a link to Endpoints. They are read by
  the read the Endpoints page makes today, bound to the customer as it is (rule 11), and where that read fails
  the strip says that it could not be read - never nothing, never nought. Alerts by severity and broken chains
  join the strip in P15.2 with the Overview's own reads. The alarms the frame shows today at the top of every
  page stay where they are, above everything.
- A-6 (About this page). The frame gives each page one closed part at its foot, "About this page". Into it go,
  unchanged by a word, the fixed paragraphs a page opens with today - what the page is and what the console does
  not promise - and the zone's sentence. What a page says of the customer's own state - a count, an alarm, what
  it could not read, an empty list's sentence - stays in the page's body where it is. The rule for the builder:
  words that are the same for every customer move; words made from what the store holds stay.
- A-7 (the marks and the named colours). Three marks, made by the stylesheet alone, no picture: a full circle
  (seen), a half circle (not seen), a triangle (alarm); each always beside its word. The colours are named once:
  ground f3f4f1, surface ffffff, ink 17211e, quiet ink 5b6864, line d9ddd8, seen 0b6e5b, not seen 8a5a00, alarm
  b3261e, each with a pale ground of its own for a strip's item; and a dark set where the person's system asks
  it, chosen so that ink on ground and each mark's word hold a contrast of 4.5 to 1 or more. One family of
  faces, the system's own; numbers of one width; a fixed-width face for names, paths and digests alone. A link a
  person reaches by the keyboard shows its focus. Below a width of 800 the side list stands above the page. The
  states' words on the pages are not changed by this task (A-9).
- A-8 (the glossary). A new page, /glossary, for any signed-in person: each plain word of A-1 and A-9 with the
  design's exact word and one sentence of what it means, the sentence taken from the words the pages hold today.
  It reads nothing from any store.
- A-9 (the states' plain words, ruled now, built with the lists in P15.3). ACTIVE: Reporting. SILENT: Silent.
  NEVER HEARD: Never reported. BREAK: Record broken. WHOLE: Record intact. ALARM: Alarm. HELD: Up to date.
  BEHIND: Out of date. REFUSED: Policy refused. TAKING NONE: No policy. GROUP NOT KEPT: Group missing. Where a
  plain word is shown the exact word stands with it, as the mark's own title and in the glossary, so that a
  person who knows the exact word still finds it on the page.
- A-10 (pictures). Not kept in the tree: the gate reads every tracked file for names, addresses and keys, and a
  picture's bytes invite a false alarm. After each task the Table runs the seeded console on the rig, takes the
  pictures of its pages, looks at them, and shows them to the commander. Decision 14 stands: a page is not done
  because its tests pass.
- A-11 (tests). A test that holds a place's old name, or looks for a page's opening paragraph or the zone's
  sentence at a fixed place in the page, is changed to the new name or to its place in the page, each named in
  the builder's paper. A test that looks for words anywhere in a page holds without change, since no word is
  dropped. No test is removed.

## Amendment B - P15.1 built; its questions ruled (2026-12-26)

P15.1 (3fb2680) built the frame behind the gate green both ways (2550 tests on SQLite, 3367 with PostgreSQL).
The Table ran the seeded console on the rig and looked at its pages as pictures - Endpoints, Alerts, Add
machines, Accounts, Settings, Activity record, the glossary, an endpoint, and Endpoints at a narrow width - and
showed three to the commander beside the page as it was. Seen: the places in their groups, the head, the strip,
the alarms above the page, "About this page" closed at the foot, the marks; nothing broken, nothing overlapping.
Seen too, for the tasks to come: the tables' own heads and words are still the old ones ("Its beat", "Address it
reaches the console from", ACTIVE, WHOLE), a wide table runs past the page's edge, and a section's head on
Alerts is a sentence of thirty words. Its fresh review is made with P14.5's. Ruled on the builder's questions,
under D-17:

- B-1 (q-1: "never reported"). The store counts an enrolment as a hearing, so the count is always nought. The
  item leaves the strip: an item that can never be other than nought says nothing. The glossary's sentence for
  it, which is the empty list's sentence and wrong there, is mended. Whether a machine enrolled that never sent
  a beat is to be told apart from a silent one is a question of the store, open.
- B-2 (q-2: the old names outside the pages). The README, `raqib2 --help`, the script a new machine runs, the
  installer and the packaging's papers follow the new names in P15.5, with the one sentence of the timeline that
  still names the Record page.
- B-3 (q-3, q-6). The fixed paragraphs that stayed beside a section or an act, and the installation page's
  second paragraph, are their pages' own tasks' to move or word again: P15.4 and P15.5.
- B-4 (q-4). As built: a zone that was read has its sentence in the closed part; a zone that could not be read
  is said open beneath the head.
- B-5 (q-5). A page that is no place - an endpoint, a timeline, a case, a group - marks in the side list the
  place it is reached from. Built with P15.2.

## Amendment C - P15.1 reviewed NEXT; three things brought back into sight (2026-12-26)

The fresh review of P15.1 found no must (docs/review/2026-12-26-P14.5.md) and three places where the frame put
one step away what should stand in sight. Taken under D-17:

- C-1 (SHOULD 7: the strip and a second factor not yet turned on). A person who must turn a second factor on and
  has not is shown no strip: the guard's own words are "nothing else first", and the counts are read from the
  organisation's store. Decision 12 rules where it and A-5 pull apart. A test holds it.
- C-2 (SHOULD 8, 9: what an act does stays beside the act). A-6 moves what a page is and what the console does
  not promise. A sentence that says what an act on the page will do - that changing a password ends every other
  session of the account; that each of the installation's ways can lock everybody out; what leaves, on the
  Outputs page, for every role and while the output is on - is not such a paragraph: it stands in sight, beside
  its act, as it did.
- C-3 (SHOULD 10, 11). The one existing test P15.1 changed is named in this ADR, since its paper did not:
  tests/test_shown_time_p122.py, whose list of pages gained /glossary. On paper the signed-in name is printed
  again, and "About this page" prints open.

## Amendment D - what P15.2 builds: the Overview, ruled line by line (2026-12-26)

0.23.0 is on main with the frame. Decision 4 named the Overview's parts; this amendment rules them so that the
task builds and does not design. Decision 13's P15.2 is made two: the Overview here; the first run and Add
machines after it. Taken under D-17, the commander's to overrule.

- D-1 (where it is). A new page, /overview, the first place of Watch, named Overview. A person who signs in into
  a customer lands on it, where today they land on Endpoints; every other address is as it was. Whoever may read
  Endpoints and Alerts may read it, and reading it is recorded or not exactly as reading those two is.
- D-2 (its reads). It reads what the Endpoints page and the first page of Alerts read today, by their own reads,
  bound to the customer as they are (rule 11), and no more: no new form of query where one of those serves. Each
  part whose read fails says that it could not be read, in its own place, and the others are still shown.
  Nothing on it is a number the console did not read.
- D-3 (needs attention). First on the page. Rows, the most pressing first, eight at most, each with its mark,
  one plain sentence, the endpoint as a link, how long ago with the exact time as the row's title, and one link
  that opens the thing itself: first the alarms among the newest alerts, the highest level first; then each
  endpoint that is silent, with how long and how often it reports; then each endpoint whose record is broken;
  then each hole in capture. Beneath them, how many more there are and a link to Alerts. Where there is nothing:
  one line that says so of what the console received, and beside it, never instead of it, how many endpoints it
  is not hearing - so that an empty list is not read as a quiet fleet (rule 4).
- D-4 (the endpoints at a glance). How many are reporting and how many silent, each with its mark, as large
  numbers; under them, in one line, how many are up to date with their group's policy, out of date, refused it,
  or report none. Each number is a link to Endpoints.
- D-5 (the latest alerts). The five newest, each with its level, its short words, its endpoint and how long ago;
  a link to Alerts.
- D-6 (what the console cannot see). What the Endpoints page says, endpoint by endpoint, that it cannot see,
  gathered by its kind with how many endpoints each holds, in the page's own words; and the holes in capture
  among the alerts read. Each a link to where it is said in full. Where there is none of a kind, that kind is
  not shown; where there is none at all, one line says that no endpoint reported a thing it cannot see.
- D-7 (getting started). Shown until each is done, to whoever may do it: a first machine added (the organisation
  holds an endpoint); alerts sent on (an output is set); this person's own second factor turned on. Each done is
  ticked and stays one line; each not done is one line with one link. When all three are done the part is gone.
- D-8 (the strip, and B-1, B-5). The strip gains, before its other items, how many alarms stand among the newest
  alerts, with the alarm's mark, as a link to Alerts - read once for a page, by the Alerts page's own read, and
  said as not read where it fails. "Never reported" leaves the strip (B-1) and the glossary's sentence for it is
  mended. A page that is no place marks the place it is reached from (B-5).
- D-9 (words and look). The plain words are A-9's, with the exact word as the mark's title. Sentence case; no
  heading in capitals; the page's parts in two columns on a wide screen, the first wider, and in one below a
  width of 800. No chart. The Table takes its pictures after the task and shows them to the commander.
- D-10 (tests). A test that holds where a sign-in lands is changed to the Overview and named. Each part has a
  test of its words with something to show and with nothing, and one where its read fails; one test holds that a
  second customer's counts and rows are on no page of the first (rule 11).

## Amendment E - P15.2 built and seen; reviewed REDO, one must; its questions ruled (2026-12-26)

P15.2 (7d65523) built the Overview behind the gate green both ways (2669 tests on SQLite, 3540 with PostgreSQL;
one PostgreSQL run before was red on the test T-2 names). The Table ran the seeded console and looked at the
page: what needs attention first, the endpoints' two numbers, the latest alerts, what cannot be seen - and
showed it to the commander. A fresh reviewer found one must and no fault of a tenant, a right or the scope
(docs/review/2026-12-26-P15.2.md). Taken under D-17, the commander's to overrule:

- E-1 (the must: a text that cannot be written). A value an endpoint's line holds can be one that UTF-8 cannot
  write - a lone half of a pair - and a page that shows it answered with a failure, whole. Every value a page
  writes now goes through one place of the templates' own, where a character that cannot be written is written
  as the replacement character; the page says once, in sight, that some text held characters that could not be
  shown. So for every page, the Alerts page and an endpoint's among them, where the fault is older. Nothing
  kept, sent or exported changes: what is kept is as it came. A test holds it on the Overview, on Alerts and on
  an endpoint's page.
- E-2 (q-1: the bare address, and an operator entering). Both lead to the Overview.
- E-3 (q-2, q-3, q-7: what needs attention). The rows are, in this order: the alarms received in the last
  twenty-four hours by the server's clock, the highest level first, five at most; each silent endpoint; each
  endpoint whose record is broken; each hole in capture of the last twenty-four hours; eight rows in all, and
  where the alarms are five or more the endpoints not heard are never fewer than three rows if there are so
  many. Beneath them, in one line each and each a link: how many more of each kind there are, and how many
  alarms older than a day stand among the newest alerts. The console keeps no word that an alarm was dealt with:
  that is a question of its own, open, and said in "About this page".
- E-4 (q-5, and the marks). How many records are broken joins the strip, as decision 3 said. A hole in capture
  wears the alarm's mark and its own words - silence is an alarm (rule 4), and the glossary and the strip
  already count it so. A note wears no mark: the seen mark says that a thing was seen whole.
- E-5 (SHOULD 1, 2: what the page may say). The page says, where there are more than two hundred endpoints, that
  the rows of silent and broken ones are of the first two hundred by name, beside the counts, which are of all.
  "Nothing the console received needs attention" is said only where the counts read say there is no alarm and no
  endpoint not heard; otherwise the line says what stands beyond what was read.
- E-6 (SHOULD 3, 4: what the strip and the page cost). The strip's number of alarms is read as a count, bound to
  the customer, and not by reading the alerts' lines: raqib2/server/store.py is in this task's scope for that
  one read, with no table, no column and no change of a store's form. The Overview stops at its first wait on a
  busy store, as Endpoints does, and says so once. What both cost a large fleet is still NOT measured.
- E-7 (SHOULD 5: a step that cannot be done here). Where the installation was given no key for the second
  factor, the steps that need it are not offered as links: each says in one line why it cannot be done on this
  installation and who can change that.
- E-8 (tests: SHOULD 6, 7). An operator entered into one customer, with a second customer beside it, sees on the
  Overview nothing of the second. The line of D-6 for "none at all" is tested by a store that holds none.
- E-9 (carried). q-4 (where Open leads on Alerts) and q-6 (a read of the silent ones first) are P15.3's, with
  the lists.

## Amendment F - P15.2b reviewed REDO, one must: a calm sentence the console did not read (2026-12-26)

P15.2b (151645a) was read by a fresh reviewer (docs/review/2026-12-26-P15.2b.md): the must of the review before
is closed - one place writes every page, and the page that failed answers; the count, the bare address and the
steps are as ruled. One new must, in a sentence the Table's own E-5 asked for: where no row is shown and
something is counted beneath, the page says that nothing of the last day needs attention, which the console did
not read and which can be false. The Table looked at the page again on the rig: the rows, the strip's four items
and the steps without a key read as ruled. Taken under D-17:

- F-1 (the must: the page says calm only of what it read whole). The sentence that nothing needs attention is
  said only where every read of the page ended well, every count is nought and no line beneath counts a thing.
  Where no row is shown and anything is counted beneath, the page says no calm word at all: it says that no row
  is shown here and that what is counted stands beneath, and the counts follow. The test that held the other is
  changed, with an alarm of today beyond what is read.
- F-2 (SHOULD 1, 2, 3: three sentences). Where the counts could not be read, a line that counts from the two
  hundred endpoints read says so, and does not say that the counts are of all. "About this page" says of an
  alarm that it stands in a row while it is among the five highest of the last day, not for the day. The strip's
  word of counts not read names the records broken with the silent.
- F-3 (q-3: an output set whose key is missing). It stands as not done, with its line: alerts that cannot leave
  are not sent on.
- F-4 (written down, open). q-1: a busy store is answered with the words of a store not served; words of its own
  with P15.3. SHOULD 4: a form posted in an encoding of the sender's own choosing can still answer its own
  sender with a failure; older than this task. What the count costs a customer with many alerts is NOT measured.

## Amendment G - a third must on one sentence: the Overview gives no verdict of calm (2026-12-26)

P15.2c (1be1cf2) was read by a fresh reviewer (docs/review/2026-12-26-P15.2c.md): F-1 to F-3 are built as ruled,
and one must stands on F-1's own words - the calm sentence can be said beneath the frame's own alarm of the
installation, and where that alarm's read failed and said nothing. It is the third review to find a must in the
same sentence, each time by one more thing the sentence should have waited for. The fault is the Table's: a
sentence that says "nothing needs attention" must be true of everything the console could know, and each ruling
named a few. So the sentence goes. Taken under D-17, the commander's to overrule:

- G-1 (no verdict of calm). The Overview never says that nothing needs attention, in any words, and shows no
  seen mark for it. Where no row is shown, the part says that no row is shown here, and then only what was read:
  how many alarms were counted among the newest alerts, how many endpoints are reporting and how many silent,
  how many records are broken - each as a count, each said as not read where it was not. A count is a thing
  read; calm is a judgement, and the console does not make it. D-3's and F-1's calm sentence, and the condition
  it stood on, are taken out; the tests that held it hold instead that no page of the console says it.
- G-2 (the installation's own findings, not read). Where the frame's read of the installation's open findings
  fails, the frame says in sight, above the head with its other alarms, that they could not be read - on every
  page, and once in the journal for each kind of failure, naming no customer. Read as nothing was the older
  fault (ADR-0023 C-11).
- G-3 (SHOULD 1: an output whose token cannot be opened). F-3 is meant wide: wherever the output's token cannot
  be opened - the server's key not given, or the customer's own key missing or in trouble - the step stands as
  not done and says which.
- G-4 (where this ends). If a fresh reviewer finds a must in the Overview's part of what needs attention again,
  the part is taken back to its rows and its count lines alone, with no sentence of the Table's wording, and
  merged so.

## Amendment H - P15.2d reviewed NEXT; every job green; the Overview merged, 0.24.0 (2026-12-26)

P15.2d (65906f6) was read by a fresh reviewer: NEXT, no must; no verdict of calm is left on the Overview
(docs/review/2026-12-26-P15.2d.md). GitHub read it: every job green, Linux and Windows' four parts. The Overview
is merged into main as 0.24.0, in the commit that holds this amendment. Carried, under D-17:

- H-1 (SHOULD 1, 2, 3: the step of an output). What the console knows of a key's trouble is what it found at its
  start, and the step of "getting started" rests on it: it can say "not done" after a token was set again, and
  "done" where the token is empty or the key given is another. The step is to rest on whether the output's token
  opens now, read as the Outputs page reads it, with the product's own remedy as its link. Built with the task
  that takes the Outputs page (P15.5).
- H-2 (SHOULD 4: who is told that the installation's findings were not read). Where the read of whether there is
  a provider fails, the notice is shown to each customer's administrator, who would not have seen the findings.
  It names no customer. Accepted as it is: a failure said to one too many is on the right side of rule 4. A test
  with a provider is written with the next task that touches the frame.
- H-3 (SHOULD 5; the builder's q-1). The test that no page says a verdict of calm reads the provider's pages
  too, and the words made by functions, with the next task that touches the frame. Where the organisation's own
  key is in trouble and no output is set, the two steps keep their links: the pages they lead to say so at their
  head.

## Amendment I - what P15.3 builds: the first run and Add machines, ruled line by line (2026-12-26)

0.24.0 is on main with the Overview. Decision 8 named the first run and Add machines; the commander himself, at
his own install, did not know where the first run's code was nor how a machine is added. This amendment rules
both pages so that the task builds and does not design, and carries four small things written down before. Taken
under D-17, the commander's to overrule.

- I-1 (the first run). The page says, in sight and before its fields: that the code was printed once by the
  install, on the terminal, on the line after the one that says so; that it is shown once and kept only as its
  digest; and the product's own command that makes another, exactly as it is typed, with what it needs (who runs
  it, on which machine). Each field has a plain label; what a password must hold is said before it is typed, in
  the words of what the code refuses. A refusal says which field and why, as today. After it, the person lands
  on the Overview, whose steps of getting started go on from there. No guard changes: the code, its one use and
  its bounds are as they are.
- I-2 (Add machines: three steps, one page). In sight, numbered, since they are a sequence. One: choose the
  system - Linux or Windows - each a part that opens by the browser's own means, Linux open first. Two: run this
  on that machine - the one command the page gives today, whole in a box of its own in a fixed-width face so
  that it is selected whole, with one line of what it does and one of what it needs (root, or an administrator's
  terminal; that the machine reaches the console's address). Where the console is reached on this machine alone,
  or serves no certificate another machine would trust, that is said at this step, in the words the page holds
  today, before the command and not after. Three: see it here - the endpoints enrolled in the last hour, by name
  and when, read by the Endpoints page's own read; a plain link that asks the page again; a link to Endpoints.
  Where none came yet, the step says so and what to look at on the machine.
- I-3 (by hand). Beneath the three steps, closed: enrolling with a token made by hand - the form and the list
  the page holds today, unchanged in what they do. Who may make a token, and what is recorded of it, are as they
  are.
- I-4 (a busy store has words of its own). Where the store answers that it is busy, the page says that it is
  busy now and to ask again in a moment, and not the words of a store that is not served (F-4).
- I-5 (Windows' parts six; the slowest tests said). By ADR-0028 G-1: the workflow's Windows parts are six; the
  gate asks the tests' run for its twenty slowest tests and says them, on a green run too, in a line of its own,
  so that what is slow on a machine is read and not guessed at.
- I-6 (two tests carried: H-2, H-3). With a provider, the notice that the installation's findings could not be
  read is held by a test. The test that no page gives a verdict of calm reads the provider's own pages and the
  words made by functions.

## Amendment J - P15.3 built and seen; reviewed REDO, one must; ruled (2026-12-27)

P15.3 (d43f722) built the first run and Add machines behind the gate green both ways (2728 tests on SQLite, 3608
with PostgreSQL). The Table ran the console on the rig and looked at both pages: the first run says where its
code is and the command that makes another, before its fields; Add machines is three numbered steps, and on a
console that listens to this machine alone it says at step two that no machine can be given its agent from here,
and why. A fresh reviewer found one must and no fault of a right, a guard, a tenant or the scope
(docs/review/2026-12-27-P15.3.md). Taken under D-17, the commander's to overrule:

- J-1 (the must: "none was enrolled" only of all). Step three is read by one read of the store's own - the
  endpoints of the customer enrolled since a given time, the newest first, twenty at most - bound to the
  customer as every read is, with no table, no column and no change of a store's form: raqib2/server/store.py is
  in this task's scope for that one read. So "None was enrolled in the last hour" is said of all the customer's
  endpoints and only where that read ended well; where more than twenty were, the step says so. The two hundred
  small reads go. A test holds an organisation of more endpoints than the Endpoints page reads at once, with one
  enrolled just now whose name comes last.
- J-2 (SHOULD 1: a bundle that does not match its digest). It is an alarm and is said as one: in the alarm's own
  box, in sight, at the head of the page and beside the system it is of, never inside a closed part, and once in
  the journal for each system. A-6 moves what a page is; it never moved an alarm.
- J-3 (SHOULD 2: no address of a database on a command line). The page advises the command in its file form
  alone. A store's address can hold a password, and the product refuses one on a command line elsewhere.
- J-4 (SHOULD 3, 4, 5). A busy store in step three is said as busy, and a plain opening of the page stops at its
  first wait, as the Overview does. Where a system cannot be offered, step two names each reason, not the other
  step. The first run says that the code made by the command is for whichever first account is not yet made -
  the terminal's own line says which - and its button says "Make the account".

## Amendment K - P15.3b reviewed NEXT; every job green; merged, 0.25.0 (2026-12-27)

P15.3b (4ce2595) was read by a fresh reviewer: NEXT, no must (docs/review/2026-12-27-P15.3b.md). GitHub read it:
every job green, Linux and Windows' six parts. The first run and Add machines are merged into main as 0.25.0, in
the commit that holds this amendment. Written down, under D-17:

- K-1 (q-1: who sees that a bundle does not match its digest). Every role that reads Add machines, an operator
  entered among them, where before only whoever may make a token did. It is a fault of the installation and
  names no customer: accepted, and said here because it widens who sees a thing.
- K-2 (SHOULD 1, 2, 3: carried). On a console that listens to this machine alone, or behind a proxy, step two
  also names a certificate that names no address or could not be read. A busy store in step three leaves its
  line in the journal as any other failure does. The edges of twenty are held on each database. Built with the
  next task that touches that page.
- K-3 (not measured). The read of the endpoints enrolled since a time has no index of its own on the time; on a
  database server with very many enrolments kept its cost is NOT measured.

## Amendment L - what P15.4 builds: the Endpoints list, ruled line by line (2026-12-27)

0.25.0 is on main. Decision 5 named the lists; the Table's pictures of the frame showed what is left of the old
page in them: a table of twelve columns that runs past the page's edge, heads in the design's own words ("Its
beat", "Address it reaches the console from"), states in capitals. Decision 13's task of the lists is made two:
the Endpoints list here, the Alerts list after it. Taken under D-17, the commander's to overrule.

- L-1 (what a row shows). In sight, six things, in this order: the state, with its mark and A-9's plain word;
  the endpoint's name, as the link to its page; when it was last heard, as how long ago, with the exact time
  beneath it in quiet ink; its policy's state, with its mark and plain word; its record - intact, or broken and
  how many breaks; and how many things it cannot see. Everything else the row holds today - its host name, the
  address it reaches the console from, its system, how often it reports, its engine, its group and the rest -
  stays in the row, in a part of the row that opens by the browser's own means, named "More", each with a plain
  label. No value the page shows today leaves the page.
- L-2 (the plain words). A-9's for the states, the exact word as the mark's title. The table's heads: State;
  Endpoint; Last heard; Policy; Record; Cannot see. Inside "More": Host name; Reaches the console from; System;
  Reports every; Engine; Group; and the others by the same rule - what a person would call it, with the page's
  older words kept as the label's title where a test or a person looks for them.
- L-3 (the order, and the filters). By default the endpoints that need someone come first: the silent, then
  those whose record is broken, then the rest, each by name. Above the table, one row of filters that are plain
  links and one field, sent by GET so that a filtered list has an address of its own: All; Silent; Record
  broken; Policy out of date; a group; and the page's "Find". The filter chosen is marked and said in the list's
  head ("Silent endpoints, 3"). raqib2/server/store.py is in this task's scope for the order and the filters of
  the endpoints' read alone - bound to the customer as it is, with no table, no column and no change of a
  store's form - so that a silent endpoint is found among any number, and not only among the first two hundred
  by name.
- L-4 (how many, and the pages). The head says how many endpoints the list holds and which are shown ("1 to 200
  of 1,240"), with links to the next and the one before, as plain links that keep the filter. Where the count
  could not be read, that is said, never a number.
- L-5 (nothing to show). The table keeps its head. Where the organisation holds no endpoint: the line the page
  says today, and one link, to Add machines. Where a filter holds none: that no endpoint matches it, and one
  link that clears it - never a word that all is well (Amendment G).
- L-6 (it fits the page). At the widths the Table looks at - 1366 and 420 - no row runs past the page's edge.
  Below a width of 800 a row is a small block of its own, its six things one beneath the other, each with its
  label. A name that is long breaks; it is never cut.
- L-7 (carried: the Overview's rows). With the read of L-3, the Overview's rows of silent and broken endpoints
  are of all the customer's endpoints, and its sentence of "the first two hundred by name" goes (E-9's q-6). Add
  machines' carried items of K-2 are built here too.
- L-8 (tests). A test that holds a head's old word, a state in capitals in a row, or the order by name is
  changed to L-1 to L-3 and named. A test that looks for a value anywhere in the page holds without change. New:
  a silent endpoint past the first two hundred is first on the default list; each filter; a second customer's
  endpoint on no list of the first (rule 11); the count not read.

## Amendment M - P15.4 built and seen; reviewed REDO, one must; ruled (2026-12-27)

P15.4 (0a17052) built the Endpoints list behind the gate green both ways (2756 tests on SQLite, 3644 with
PostgreSQL). The Table ran the console on the rig and looked at the list at 1366 and at 420: six things in a
row, the silent endpoint first with its mark, the filters as plain links, "More" in the row, the page's width
held at both. A fresh reviewer found one must - older than the task, and made worse by the order the task brings
- and no fault of the read, of a tenant, of a right or of the scope (docs/review/2026-12-27-P15.4.md). Taken
under D-17, the commander's to overrule:

- M-1 (the must: one endpoint's words never take a page away). Where an endpoint says that the rules in force
  are not the policy's while it holds another word, and no refusal is kept for it, the Endpoints list, the
  group's page and the endpoint's page answer, and the row says what the endpoint said, as the endpoint's own
  page does. No template reads a part of a thing that is not there. A test holds each of the three pages under
  such an endpoint, silent and not.
- M-2 (SHOULD 1, q-4: the Overview's rows are of all, and say so). The Overview's rows of silent endpoints and
  of endpoints with a broken record are read by the list's own read under its filters - the silent; the record
  broken - each the first by name up to the rows the page shows. Where there are more, the page says how many
  more, as a link to that list. "About this page" says exactly this.
- M-3 (q-6: a number opens the list it counts). The strip's count of silent endpoints, its count of broken
  records, and the Overview's same counts link to the Endpoints list under that filter. A test that held the old
  address is changed to the new one and named.
- M-4 (SHOULD 2: a Find that is not used is said). What is typed past the field's bound is refused in words
  beside the field, with the field kept as typed up to what the page can write; the bound is one, said in the
  field's own terms. Never the whole list as if nothing was typed.
- M-5 (SHOULD 3, q-7: a protected place not watched is in sight). Rule 4. The row's "Cannot see" says it in
  sight, with the mark of not seen, beside what the endpoint names: never in quiet ink, never only inside
  "More". A filter for it is not built here; it is carried to the task of the other pages.
- M-6 (SHOULD 4: the two words). "Places not watched" and "Not said" are taken as plain words; each is in the
  glossary with its exact word.
- M-7 (SHOULD 5). That no endpoint was heard is said whatever filter was asked, a refused one too.
- M-8 (the Table's look). Opened, "More" is read without a time or an address broken across lines at 1366. The
  group's menu, opened, does not pass the page's edge at 420. The means are the builder's; no script.
- M-9 (the questions). q-1: the count is of the read's own conditions, and is within "order and filters". q-2:
  filters combine; All clears them. q-3: as built. q-5: as built, since it is said. Not measured, and said: a
  browser without container queries; the cost on a networked database.

## Amendment N - P15.4b reviewed NEXT; merged as 0.26.0; what is carried (2026-12-27)

P15.4b (3178123) built Amendment M behind the gate green both ways (2765 tests on SQLite, 3653 with PostgreSQL)
and on GitHub's machines. The Table looked at the list again on the rig. A fresh reviewer found no must
(docs/review/2026-12-27-P15.4b.md). The Endpoints list is merged as 0.26.0. Taken under D-17, the commander's to
overrule:

- N-1 (q-1, SHOULD 3: a state that says what is true). An endpoint that says the rules in force are not the
  policy's, with no refusal kept, still reads "Policy refused" on the list, in the glossary and in the
  Overview's count, and "Policy out of date" does not find it. The page's state, the store's filter and the
  reading API change together: carried to the task of an endpoint's page, with raqib2/server/store.py and the
  reading API in its scope. Its alarm is in sight meanwhile (M-1).
- N-2 (SHOULD 4, rule 4). A refusal kept while the state reads "Up to date" or "Out of date" is said in the
  list's row and the group's, not on the endpoint's own page alone: the same task.
- N-3 (SHOULD 1, 2, 5, 6, 7: first in the next task). A refused Find reads no list, whatever place its address
  carries. The test of the ways an endpoint speaks of its policy gains the four it lacks. The alarm's sentence
  in a row is in the alarm's ink. The Overview's two reads are tested with one failing and with one busy. The
  words of a Find too long are made plain.
- N-4 (q-5, M-5: carried to the other pages). The policy's counts are of all and open the list they count; a
  filter for the endpoints reporting, and one for a protected place not watched.
- N-5 (the questions). q-2: an alarm beneath "Up to date" stays, by rule 4. q-3: the rows of broken records in
  the list's own order, as "About this page" says. q-4: one bound of a Find, said as places.

## Amendment O - what P15.5 builds: the Alerts list, ruled line by line (2026-12-27)

0.26.0 is on main. The Alerts page is still the old one inside the new frame: two tables of nine and seven
columns that run past the page's edge, heads that are whole sentences, kinds in capitals, and no way to ask for
the alarms alone. Decision 5's second list is ruled here as the Endpoints list was. Taken under D-17, the
commander's to overrule.

- O-1 (first, Amendment N's N-3). Its five: a refused Find reads no list whatever place its address carries; the
  test of the ways an endpoint speaks of its policy gains the four it lacks; the alarm's sentence in a row is in
  the alarm's ink; the Overview's two reads tested with one failing and with one busy; the words of a Find too
  long made plain.
- O-2 (two lists, kept apart, with short heads). The page keeps its two lists, in today's order, because they
  are two records: "From this server" - what the server itself found, kept apart from every endpoint's chain -
  and "From the endpoints" - findings and holes in capture, from the endpoints' own lines. Each head is those
  few words; the sentence each head is today moves, whole, into "About this page".
- O-3 (a row from the endpoints, in sight). Five things, in this order: what it is - the alarm's mark and
  "Alarm" where it is one, and its severity in a plain word (High, Medium, Low; a hole in capture as "Hole in
  capture" with the mark of not seen); what happened - the summary, with the rule beneath it in quiet ink; the
  endpoint, as the link to its page; when the server received it, as how long ago with the exact time beneath;
  and "Open" (O-6). Everything else the row holds today - its number, its chain, its kind's exact word, the
  techniques, the subject, the endpoint's own time - is in the row's "More", each with a plain label. No value
  the page shows today leaves the page.
- O-4 (a row from this server, in sight). Four things: its kind in a plain word with its mark (Silent; Heard
  again; Gap in the engine's file; Changed what it says of its machine; Group or policy changed - the exact word
  as the mark's title); the endpoint, as the link; when, as how long ago with the exact time beneath; and what
  was said. Its number, when it was last heard before, and its beat are in "More".
- O-5 (filters). Above the endpoints' list, plain links sent by GET, each with an address of its own, the chosen
  one marked and said in the head: All; Alarms; High; Medium; Low; Holes in capture. A filter is a word of a
  fixed list and nothing else reaches the read; an unknown one is refused in words. The order stays the newest
  first, and "Older" and "Newer" keep the filter. raqib2/server/store.py is in this task's scope for the filters
  of the findings' read alone - bound to the customer as it is, with no table, no column, no index and no change
  of a store's form. Where the read can say how many the filtered list holds, the head says it; where it cannot,
  the head says no number.
- O-6 (where "Open" leads). To the endpoint's own page, at this line, by an address the console already answers:
  no address is made. Where no address of today can show the line on its endpoint's page, the row has no "Open",
  its "More" is the whole of it, and the builder's paper says so.
- O-7 (nothing to show; no verdict of calm). Each list keeps its head. Where a list holds none, the line it says
  today stays, as plain words and not in the colour of a thing seen; where a filter holds none, that none
  matches it, and one link that clears it.
- O-8 (it fits the page). As L-6 and M-8: no row past the page's edge at 1366 or at 420; below the width where
  six columns cannot stand, a row is a small block of its own; a time and an address are never broken.
- O-9 (what does not change). The endpoint's page and the group's page keep their tables as they are: they are
  the next task. The strip's and the Overview's count of alarms opens the list under "Alarms".
- O-10 (tests). A test that holds a head's old sentence at its place, or a kind in capitals in a row, is changed
  to this ruling and named. New: each filter on each database; an unknown filter; a second customer's alert on
  no list of the first (rule 11); the pages keep the filter; O-1's tests.

## Amendment P - P15.5 built and seen; reviewed REDO, one must; ruled (2026-12-27)

P15.5 (c6543eb) built the Alerts list behind the gate green both ways (2785 tests on SQLite, 3676 with
PostgreSQL). The Table ran the console on the rig and looked at the list at 1366 and at 420: two lists with
short heads, a row read at a glance, the filters as plain links, "More" and "Open" in the row, the page's width
held at both. A fresh reviewer found one must and no fault of a tenant, a right or the scope
(docs/review/2026-12-27-P15.5.md). Taken under D-17, the commander's to overrule:

- P-1 (the must: a word in sight is the word its filter holds). A row reads High, Medium or Low in sight only
  where its line's severity is the level that filter finds. Any other severity an endpoint sent - the same word
  in other letters, a word the console does not know, none - reads "Other severity" with the mark of not seen,
  and the text as it came is in the row's "More". "About this page" says so. A fixture for each of the three
  words written with a capital, on each database: on the whole list as "Other severity", under no level's
  filter, counted in no level's head.
- P-2 (q-2, SHOULD 5: a broken record is in sight). Rule 4, as M-5 read it. A line that breaks its endpoint's
  chain says so in the row's "What it is", with the mark of not seen, and the row keeps its bar at the side;
  "More" keeps the exact word.
- P-3 (q-1: one link for one list). The list holds alarms alone, so All and Alarms are one list. The row of
  filters has no "Alarms" link; the address still answers, as the whole list with All marked, and the strip's
  and the Overview's counts of alarms lead to it. "About this page" says that every line of the list is an
  alarm.
- P-4 (q-4). The Overview's counts of holes in capture open the list under that filter.
- P-5 (SHOULD 1, 2, 3, 4). The second customer's walk is over a first customer that holds an alarm of each level
  and a hole, and the head's count is tested past two hundred. A summary of spaces alone is no summary: the row
  says in words that the line gave none, and no label is blank. A hole's own severity stays on the page, in
  "More". The ways an endpoint speaks of its policy gain the two named.
- P-6 (carried). q-3, that a filter opens the page at its list: to the task of the other pages. q-5 and q-7,
  where "Open" lands and a reason that was cut: to the endpoint's page, with N-1 and N-2. q-6: as built. Not
  measured, and said: the count's cost past two hundred alarms, with no index on the level.

## Amendment Q - P15.5b reviewed NEXT; merged as 0.27.0; what is carried (2026-12-27)

P15.5b (a77481a) built Amendment P behind the gate green both ways (2797 tests on SQLite, 3691 with PostgreSQL)
and on GitHub's machines. The Table looked at the list again on the rig. A fresh reviewer found no must
(docs/review/2026-12-27-P15.5b.md). The Alerts list is merged as 0.27.0. Taken under D-17, the commander's to
overrule:

- Q-1 (SHOULD 1, 2, 3, 4: first in the next task). "About this page" excepts a hole's own severity. A severity
  that differs from a level's word only by spaces, or that shows nothing, is shown so that the eye sees the
  difference - the text as it came between marks, and said as empty where it is. A summary or a label that shows
  nothing, by any character that shows nothing, reads as none; a label is cut before it is judged. P-1's test
  gains the fixtures it lacks.
- Q-2 (q-1, q-2: one console, one word). The Overview words a severity as the list does: a level's word only
  where the list would say it, "Other severity" for any other. With the endpoint's page.
- Q-3 (the Table's look). On a page longer than the window, the frame's side stands the page's whole height.
  With the endpoint's page.
- Q-4 (carried as before). P-6's three: a filter opens the page at its list (the other pages); where "Open"
  lands and a reason that was cut (the endpoint's page, with N-1 and N-2). N-4: the policy's counts of all; the
  filters for reporting endpoints and for a place not watched (the other pages). Not measured: the cost of the
  level's filter and its count with very many alerts.

## Amendment R - what P15.6 builds: an endpoint's page, ruled line by line (2026-12-27)

0.27.0 is on main. "Open" on an alert, and every endpoint's name, lead to the endpoint's page, and that page is
still the old one inside the new frame: boxes side by side in the order they were built, heads in the design's
words, wide tables, and its lines - where "Open" leads - at the very end with nothing to bring a person there.
Decision 6 is ruled here line by line. Taken under D-17, the commander's to overrule.

- R-1 (first, Amendment Q's Q-1). Its four: "About this page" on Alerts excepts a hole's own severity; a
  severity that differs from a level's word only by spaces, or that shows nothing, is shown so that the eye sees
  it; a summary or a label that shows nothing, by any character that shows nothing, reads as none, and a label
  is cut before it is judged; P-1's test gains the fixtures it lacks.
- R-2 (the head). The page opens with one head, in sight without a scroll at 1366: the endpoint's name; its
  state, with its mark and A-9's plain word; when it was last heard, as how long ago with the exact time
  beneath; its group, as the link to the group; its policy's state; its record - intact, or broken and how many
  breaks. Beneath, each alarm that stands for this endpoint today - a gap its agent found in the engine's file,
  rules in force that are not the policy's, places not said, a group not kept, a policy refused - as one line in
  the alarm's ink that leads to its section. Where none stands, nothing is said there: no line of calm.
- R-3 (its acts). Withdrawing its credential and moving it to another group stand in the head as two closed
  parts that open by the browser's own means, each holding today's form with its fields, its words of what the
  act does and its guard, unchanged. Shown to whom they are shown today.
- R-4 (the sections, in the order they are used). A row of plain links beneath the head, one to each section on
  the page: Alerts; Cannot see; Machine; Policy; Runs; Lines. Then the sections, each with those few words as
  its head and the older head's words kept as its title or in "About this page": Alerts - what this server found
  of this endpoint, in the Alerts list's own row without the endpoint's column; Cannot see - its protected
  places, what it names that it cannot see, what was not read; Machine - what it says of itself, its interfaces,
  where it was heard from, its enrolment; Policy - its group, the word in force, what it holds, what it says is
  off, a refusal; Runs; Lines - its lines, newest first, paged as today. A section with nothing in it is one
  line that says why, not a box and not in the colour of a thing seen.
- R-5 (its lines, and where "Open" lands). A line is read as an alert's row is: what it is, what happened with
  its rule beneath, when, and the rest in "More"; a line that is no alarm says its kind in quiet ink. "Open" on
  the Alerts list, the Overview's rows and the page's own "Older" lead to this section, by the same address with
  the section's mark at its end, so that the page opens at the line.
- R-6 (N-2, and a reason that was cut). A refusal kept while the state reads "Up to date" or "Out of date" is
  said in the Endpoints list's row and the group's row, in sight, as it is on this page. A reason that was cut
  is said as cut wherever it is shown.
- R-7 (Q-2, Q-3). The Overview words a severity as the Alerts list does. On a page longer than the window the
  frame's side stands the page's whole height.
- R-8 (it fits the page). No table of the page runs past the page's edge at 1366 or at 420; where its columns
  cannot stand, a row is a small block of its own. A time and an address are never broken.
- R-9 (what does not change). Every address but R-5's mark, every act, guard and right; every value and word the
  page shows today is still on it. The state of an endpoint that says "not the policy's" with no refusal kept
  (N-1) is not changed here: it touches the store and the reading API, and is a task of its own. The forms' own
  design (decision 7) is the next task's.
- R-10 (tests). A test that holds a head's old word at its place, or the order of the page's parts, is changed
  to this ruling and named. New: the head's alarms, each from its cause, and none where none stands; each
  section's empty line; the acts' forms unchanged in their fields and guards; R-5's addresses; a second
  customer's endpoint not opened by the first (rule 11); R-1's and R-6's tests.

## Amendment S - P15.6 reviewed NEXT; merged as 0.28.0; a fault of the Table's; what is carried (2026-12-27)

P15.6 (c49c69c) built Amendment R behind the gate green both ways (2817 tests on SQLite, 3723 with PostgreSQL in
three parts) and on GitHub's machines. A fresh reviewer found no must (docs/review/2026-12-27-P15.6.md). An
endpoint's page is merged as 0.28.0. Taken under D-17, the commander's to overrule:

- S-1 (the fault of the forms, and what the Table changes in its own way). From 0.24.0 to 0.27.0 the frame of
  the pages set a name the pages use for the address of their forms, and no form of an endpoint's page or of a
  group's page did anything from a browser: a credential was not withdrawn, an endpoint not moved, a group's
  policy not changed, and the answer was an error's page. The builder of P15.6 found it; the Table merged four
  numbers with it, having looked at pictures and never sent a form, and four reviewers read past it; the tests
  sent each act to its address themselves. It is mended in 0.28.0. From now the Table's own look at a page that
  holds a form reads, in a browser, where each of its forms is sent; and the next task begins by making the
  forms' test reach every page that holds a form, in every state that shows one, and send it.
- S-2 (SHOULD 3 and 4, rule 4). A place "Not protected", and a notice told to nobody, stand in the head among
  the alarms. A notice of an alarm that an act gives stands in sight, outside the closed part: J-2 holds over
  R-3.
- S-3 (SHOULD 9, the Table's look). The head says how many alarms the endpoint's newest lines hold, as a link to
  its lines, and "Alerts" says it too: never "no finding" above lines that hold alarms.
- S-4 (SHOULD 5 to 8; q-4, q-5). The words about spaces made true; a mark of direction in a text an endpoint
  sent never moves what stands beside it; a character that shows is judged as showing; a label says none only
  where none is in sight; the test of "Watched" holds its exact word; the three new words in the glossary; a
  list cut at two hundred says so.
- S-5 (where these go). S-1's test first, then S-2 to S-4, in the task of the other pages, with N-1, N-4, P-6's
  first, H-1 and decision 7. q-1, q-3 and q-6: as built.

## Amendment U - what P15.7 builds: the forms, and Groups and policies (2026-12-27)

0.28.0 is on main. (No amendment is lettered T: T-1 to T-3 are the Table's own rules in docs/DECISIONS.md.) Four
numbers went out with forms that did nothing from a browser (S-1), so this task begins with the test that would
have seen it, then gives every act the form decision 7 ruled, then makes anew the pages that hold the most acts:
Groups and policies. Taken under D-17, the commander's to overrule.

- U-1 (first: every form, sent as a browser sends it). One test walks every page that holds a form, in every
  state that shows one - each role, a group with a policy and without, an endpoint enrolled and not, a case with
  rows and without, an output, the installation's states, the provider's pages, the pages before a session, the
  error's page, the frame's own forms - reads each form as a browser does (its method; its address resolved
  against the page's own; every field it would send) and sends it. The console must answer as that act answers:
  never 404 or 405, never the refusal of another act. A form of GET is read and sent the same way. The test
  holds the list of every `<form` in the templates and is red where one is not reached; a form it truly cannot
  send is named there with why.
- U-2 (decision 7: confirming that it is you). In every guarded act the act's own fields come first; the
  password and the code stand once, at the form's end, in one block headed "Confirm it is you" with one sentence
  of why it is asked; the button is last and is named for what it does. The guard itself, the names of its
  fields and what the server asks do not change by a byte.
- U-3 (what an act does, and what it did). Beside each act's button stands, in one sentence, what will change,
  as today's words say it (Amendment C). The page that answers an act says at its head, in sight, with its mark,
  what was done or why it was not - never inside a closed part (J-2, S-2).
- U-4 (Groups and policies: the list). A row is a group: its name as the link to its page, how many endpoints it
  holds as the link to the Endpoints list of that group, its policy's word, and what its endpoints say of that
  policy as the page can say it today. Making a group is one closed part at the head, with today's fields. The
  plain words of A-9; the head says how many groups.
- U-5 (a group's page). It opens on one head: the group's name, how many endpoints as that same link, the word
  in force and since when; beneath, each alarm that stands for the group as a line that leads to its section,
  and nothing where none stands. Then a row of links and the sections in the order they are used: Endpoints -
  what each says of the policy, in the Endpoints list's own row; Policy - the rules in force, what is off and
  why, the acts that change it; Protected places; Notices; and last, apart, the acts that cannot be undone. Each
  act is a closed part in its own section, named for what it does, holding today's fields exactly. A section
  with nothing in it is one line that says why.
- U-6 (S-2, S-3, S-4, on an endpoint's page). A place "Not protected" and a notice told to nobody stand in the
  head among the alarms. The head says how many alarms the endpoint's newest lines hold, as a link to its lines,
  and "Alerts" says it too. The words about spaces made true; a mark of direction in a text an endpoint sent
  never moves what stands beside it; a character that shows is judged as showing; a label says none only where
  none is in sight; the test of "Watched" holds its exact word; the three words in the glossary; a list cut at
  two hundred says so.
- U-7 (it fits the page). As before: nothing past the page's edge at 1366 or at 420; a row a small block where
  its columns cannot stand; a time and an address never broken.
- U-8 (what does not change). Every address, act, guard and right; every value and word a page shows today is
  still on it; nothing kept, chained, sent or exported. The other pages - Accounts, Settings, Outputs, the
  Activity record, Search, Cases, Reports, the installation, the provider's - take U-2 and U-3 through the
  forms' shared parts and are otherwise the next task's.
- U-9 (tests). U-1's test. Each guarded form holds its own fields before the block and the block once. A test
  that holds a head's old word at its place or the order of a page's parts is changed to this ruling and named.
  Rule 11: a second customer's group not opened, and not changed, by the first.

## Amendment V - P15.7 built, seen and sent; reviewed REDO, two musts; ruled (2026-12-28)

P15.7 (aada820) built Amendment U behind the gate green both ways (2835 tests on SQLite, 3757 with PostgreSQL in
three parts). Its test of every form, written first and run on 0.28.0's pages, found no other broken form. The
Table ran the console on the rig and, in a browser, sent forms to their end as a person does (S-1): a group
made; an endpoint's move refused under a password that was not right, the notice at the page's head and the
act's part open; the move done under the right one. A fresh reviewer found the guard whole and two musts, both
of words: a sentence beside an act that is not true of what the act does (docs/review/2026-12-28-P15.7.md).
Taken under D-17, the commander's to overrule:

- V-1 (the rule the two musts rest on). A sentence beside an act says what the act's own code does, all of it
  that a person would want to know before pressing, and nothing the code does not do. The builder walks every
  sentence of what an act changes against that act's code, and its paper names, for each, the lines it rests on.
- V-2 (must 1: an output). The sentence does not promise that nothing leaves. It agrees with what the page's
  "About" says of the record: an output turned off, or given another address, is still told once at the address
  it had; "from the beginning" sends what was kept before now.
- V-3 (must 2: a copy). A copy's words name the group whose policy is replaced - the one copied into - in the
  sentence beside its button and in its confirmation, wherever the form stands; and the line above the acts that
  change this group's policy does not stand over the copy.
- V-4 (SHOULD 1, rule 4). On the list of groups an endpoint that holds the policy's word and says the rules in
  force are not the policy's is not counted up to date: it is counted apart, with the alarm's mark.
- V-5 (SHOULD 2, 3, 4). The block's sentence is true of the person who reads it: one who comes by the
  organisation's provider is told what is asked of them, not of a password they do not have. Each sentence names
  every effect: sessions ended by unbinding and by a change of single sign-on; a code that replaces the one
  before. A sentence says what the policy asks of endpoints, not what they will do.
- V-6 (SHOULD 5, 6). The forms' test holds a form as sent only where it was sent, and is red where one is only
  read. The link beneath a notice leads to a part that is on the page, or is not there.
- V-7 (SHOULD 7, rule 4, as M-5). An endpoint that has not said its protected places says so in sight in its
  row's "Cannot see", on the Endpoints list and on a group's page.
- V-8 (the Table's look). A refused act gives back what was typed in the act's own fields - never the password,
  never the code - so that a person mends one field and not all.
- V-9 (the questions). q-1, q-2, q-3, q-7: as built. q-4: the paper's words mended. q-5, q-6, q-8: carried to
  the task of the other pages.

## Amendment W - P15.7b reviewed REDO, two musts; one is the Table's own ruling's; ruled (2026-12-28)

P15.7b (5fe552a) built Amendment V behind the gate green both ways (2849 tests on SQLite, 3781 with PostgreSQL
in three parts). The Table sent a refused act in a browser on the rig: what was typed came back, the password
did not, a tag typed in a field came back as text, and a link filled nothing. A fresh reviewer found two musts
(docs/review/2026-12-28-P15.7b.md). The first is the fault of the Table's own V-8, which ruled that what was
typed is given back and named only the password and the code as never given back: a field made for a certificate
can be given a private key by mistake, and V-8 would have written it back. Taken under D-17, the commander's to
overrule:

- W-1 (must 1: what may hold a secret is never given back). V-8 is narrowed. A field is given back only where it
  is a short text, a choice or a box that cannot hold a secret. Never given back, whatever was typed in them:
  the certificate's field, the authority's, an output's trust, an output's address, and any other field of many
  lines or of a kind where a key, a token, or a name and password could be pasted. For each of these a test
  types a made-up combined text - a certificate's block and a key's block, plainly not real - and holds that no
  part of it stands anywhere in the page that answers. The forms' walk holds, for every form, that no value
  typed in a field outside the fixed list stands anywhere in the whole page that answers.
- W-2 (must 2: an output). The sentence says what goes where: where the address changes while the output is on,
  what is waiting goes to the new address; a trial already asked is still sent. A test holds it with a line
  waiting.
- W-3 (SHOULD 1, 2, 5; q-1: rule 4). A choice that is no longer offered is not replaced by another: the form
  comes back with no choice made and says that what was chosen is no longer there. Beside the act that sets
  single sign-on: that only the accounts kept for an emergency then sign in by a password, and that after an
  issuer's change accounts are refused until unbound. An endpoint that says the rules in force are not the
  policy's is counted apart on the list of groups and on the Overview, whatever word it holds, and never as up
  to date.
- W-4 (carried). q-4 and q-7 to the task of the other pages. q-2, the README's sentence of what leaves by an
  output, is the Table's and is mended at the merge.

## Amendment X - P15.7c reviewed REDO; the Table withdraws its own V-8 (2026-12-28)

P15.7c (c5cac1c) narrowed what a refused act gives back, behind the gate green both ways (2855 tests on SQLite,
3792 with PostgreSQL in three parts). A fresh reviewer found two musts more (docs/review/2026-12-28-P15.7c.md),
both again of a typed text reaching the page that answers. This is the third review in which V-8 - the Table's
own addition, not the commander's word and not decision 7 - has made a fault that the console of 0.28.0 did not
have: first a key in a certificate's field, then the words of a refusal, then a form shown again after a fetch.
A convenience that needs a list of what is never a secret, kept true by hand for every field of every form, is
not worth what it risks in a product whose work is to be trusted with what it is shown. Taken under D-17, the
commander's to overrule:

- X-1 (V-8 and W-1 are withdrawn). A refused act gives back nothing that was sent. Its form stands as the page
  shows it afresh - empty, or holding what the console holds, exactly as in 0.28.0 - with its part open (U-3)
  and the refusal at the page's head, which says that nothing was changed and that the form is to be filled
  again. The code that gave back what was typed, its lists, its lines in the forms and its tests are taken out.
  What W-3 ruled of a choice no longer offered falls with it.
- X-2 (the words of a refusal, and a page that confirms, are as in 0.28.0). What the builder changed in them to
  serve W-1 is turned back: the engine's own words for a rule it refuses are shown whole, as they were - a
  rule's values are the policy's text, shown where the policy is kept - and the part that judged those words
  piece by piece is taken out, for a filter that can be passed is worse than none. One change is kept, being
  narrower than 0.28.0 and not wider: a group's confirmation carries its own act's fields alone.
- X-3 (must 2 is ruled outside). Single sign-on's form after its addresses are fetched is as in 0.28.0. A
  client's id is a name the page shows wherever it is set; the client's secret is never shown, as before.
- X-4 (what stays of P15.7b and P15.7c). V-1 to V-7, W-2, and of W-3 the sentence of single sign-on and an alarm
  never counted up to date on the list of groups and on the Overview.
- X-5 (the one test that replaces the others). The forms' walk types a text of its own in every field of every
  form that posts, is refused, and holds that the text typed in a field that asks for a secret or stands for one
  - a password, a code, a key, a certificate, an authority, a trust, a token, a client's secret, an output's
  address - stands nowhere in the page that answers. And one test holds that the page after a refusal is, but
  for its notice and its open part, the page before it.
- X-6 (if the convenience is wanted). It is a design of its own, with its own ADR: asking the password again on
  a page that confirms, with the act's fields kept by the server and never written into a page. Not now.

## Amendment Y - P15.7d reviewed REDO: the line the Table added is taken out too (2026-12-28)

P15.7d (dca456e) took the giving back out, behind the gate green both ways on the rig (2850 tests on SQLite,
3782 with PostgreSQL in three parts). A fresh reviewer followed every value a request sends and found none that
reaches a page where 0.28.0 did not already write it. Its two musts are both of the one sentence that X-1 added
beneath a refusal - "Nothing was changed, and nothing that was typed is shown again: fill the form again" -
which is untrue where an act did change something before it failed, and untrue where a refusal quotes what was
typed (docs/review/2026-12-28-P15.7d.md). On GitHub's machines one Windows part was red: the new test of a
refused page asks for a zone by its name on a machine that holds no data of time zones. The Table sent forms in
a browser on the rig from this tree: a group made, a move refused, nothing typed given back. Taken under D-17,
the commander's to overrule:

- Y-1 (the sentence is taken out). No sentence is added beneath a refusal. The words of each refusal are its
  act's own, as in 0.28.0, and they already say what happened; a sentence that speaks for every act cannot be
  true of every act. The part that decided where the sentence stood, and its list, are taken out with it. U-3
  stays: the refusal at the page's head with its mark, and the act's part open.
- Y-2 (q-1: a fault of 0.28.0, mended here). On Settings the address the console fetches signing keys from is
  shown as the address, in both places, where the page showed a part of the program's own text. A test holds
  that the three addresses stand on the page, and on the page that asks their confirmation.
- Y-3 (the Windows part). The test of a refused page does what the tests of zones do on a machine that holds no
  data of time zones: that act is skipped by the fixed reason of tests/needs.py, which the gate's own look
  confirms (ADR-0028 A-1), and every other act is still asked.
- Y-4 (carried). SHOULD 3, that single sign-on's form shows what is held after a refusal, is X-1's and is said
  in the changelog. X-6 stands: the convenience, if wanted, is a design of its own.

## Amendment Z - P15.7e reviewed NEXT; merged as 0.29.0; what the Table learned; what is carried (2026-12-28)

P15.7e (7472d49) built Amendment Y behind the gate green both ways (2852 tests on SQLite, 3787 with PostgreSQL
in three parts). A fresh reviewer found no must (docs/review/2026-12-28-P15.7e.md). The forms, and Groups and
policies, are merged as 0.29.0. Taken under D-17, the commander's to overrule:

- Z-1 (what the Table learned, for its own rulings). Of the five reviews of this task, three found a fault in
  something the Table had added while ruling on a review before: V-8, then W-1's narrowing of it, then X-1's
  sentence. None was the commander's word or decision 7. From now a ruling on a review mends what the review
  found and adds nothing; a thing the Table would like to add is a task of its own, with its own lines, after
  the merge.
- Z-2 (Amendment Y corrected). Y gave a machine without data of time zones as the cause of the Windows part that
  was red. It was not: the cause was the part of the program's text that Y-2 took out, written in other letters
  there. The mark that skips the zone's act where a machine holds no zones can come off (SHOULD 2).
- Z-3 (a test red once, its cause not known - rule 4). tests/test_accounts_full.py's test of an account of the
  provider failed once on a Windows machine of GitHub's, on dca456e. It is written beside the tests T-2 names.
  In the next task the helper it failed in is made to say the page's notice where it fails (SHOULD 4), so that
  the next time says why.
- Z-4 (refusals of 0.28.0 that are not true: a task of its own). Where an operator who is in one customer enters
  another, the first is left before the second's entry is written; if that write fails, or the session was moved
  meanwhile, the words say nothing else was changed, or that a record says what it does not. Removing an
  operator, and removing a customer in a race, are alike. These words and the order of those writes are
  0.28.0's, in the store: a task of its own, with raqib2/server/store.py in its scope, after the console's
  pages. Y-1's "they already say what happened" is not true of these.
- Z-5 (carried to the task of the other pages, first). SHOULD 1 and 5: the test of an operator between two
  customers made to run the failure it names; the test of the three addresses with a fetched address that
  differs from the kept one. With them what earlier amendments carried: N-1, N-4, P-6's first, H-1, q-4 and q-7
  of P15.7b.

## Amendment AA - what P15.8 builds: the pages of administration (2026-12-28)

0.29.0 is on main. The pages a person reads all day are made anew, and every act has its form. The pages of
administration - Accounts, Settings, Outputs, the Activity record, the installation - still stand as they were
built, part after part, inside the new frame. They are ruled here by what decisions 3, 6 and 7 and Amendments R
and U already rule, and nothing is added to them (Z-1). Taken under D-17, the commander's to overrule.

- AA-1 (first: what Amendment Z carried). The test of an operator between two customers runs the failure it
  names. The test of the three addresses is given a fetched address that differs from the kept one. The mark
  that skips the zone's act where a machine holds no zones comes off (Z-2). The helper in which a test failed
  once on Windows says the page's notice where it fails (Z-3).
- AA-2 (one shape for the five pages). Each opens on a head that says, in sight and in plain words, the state a
  person came to learn; beneath it each alarm that stands for the page, as a line that leads to its section, and
  nothing where none stands; then a row of links to the page's sections; then the sections in the order they are
  used, each headed by a few words, the older head kept as its title or in "About this page". Each act is a
  closed part in its own section, named for what it does, holding exactly the fields it holds today (U-2, U-3).
  An act that cannot be undone stands last in its section, apart. A table is the lists' own, a block where its
  columns cannot stand. A section with nothing in it is one line that says why.
- AA-3 (Accounts). The head: how many accounts, how many administrators, and whether a second factor is
  required. Then the accounts, a row each: its name, its role in a plain word, how it signs in, its second
  factor, and its sessions' act where the page gives one today. Then two sections: adding an account - the two
  ways, each a closed part - and changing one - its role, how it is bound, the mark of an account kept for an
  emergency, the second factor required and reset - with removing an account last and apart.
- AA-4 (Settings). The head: the organisation's time as it is set, whether single sign-on is on, how many
  reading tokens are good. Sections: Time; Single sign-on; Reading tokens; What this installation says; What is
  always so.
- AA-5 (Outputs, and H-1). The head: whether the output is on, where it sends, when it last sent and how much
  waits, and its trouble where it has one, as an alarm. Then what leaves, in sight, before the act that turns it
  on - that order is the page's own promise and is kept. Then setting it, and a trial. H-1 is built: the step of
  getting started rests on whether the output's token opens now, read as this page reads it.
- AA-6 (the Activity record). A row is read as an alert's is: when, as how long ago with the exact time beneath;
  who; what was done, in the record's own words; the rest - its order, its digest and the one before it - in
  "More". A break of the record's chain stands in sight as an alarm. The pages keep whatever the address asks
  today; no read is added.
- AA-7 (the installation). The head: how the console is served now, and the one next step where there is one.
  Sections in the order of use: a certificate by the organisation's own authority; a pair it brings; the way
  back; the address; trust; the restart, last and apart. What must be known before stands in "About this page",
  but what an act does stays beside the act (Amendment C).
- AA-8 (what does not change). Every address, act, guard and right; every field of every form; every value and
  word a page shows today is still on it; nothing kept, chained, sent or exported. No read of the store is added
  but what H-1 needs of the page's own. raqib2/server/store.py and api.py are not touched.
- AA-9 (tests). The forms' walk and the test of a refused page hold as they are, with these pages' new states
  among theirs. A test that holds a head's old word at its place or the order of a page's parts is changed to
  this ruling and named. New: each page's head from its states; each alarm from its cause and none where none
  stands; rule 11 for each page.

## Amendment AB - P15.8 reviewed REDO: a shared name, a page that writes, a step that may not come (2026-12-28)

P15.8 (b96a7b0) made the five pages of administration anew behind the gate green both ways on the rig (2868
tests on SQLite; 3818 with PostgreSQL in three parts). A fresh reviewer found the forms, the guard, the alarms
and the tenants sound, and three faults that must be mended (docs/review/2026-12-28-P15.8.md). The second of
them is of the Table's own ruling: H-1 asked that the page read the token "by the road the timer that sends
uses", and that road writes. The Table sent forms in a browser on the rig from this tree and found them sound,
and one old sentence that the new page sets beside its own contradiction. Taken under D-17, the commander's to
overrule; by Z-1 each ruling mends what was found and adds nothing:

- AB-1 (MUST 1: the shared name). The Outputs page gives its finding of the token under a name the frame does
  not read. The frame's alarm of the second factors' keys stands on a page only where the console found those
  keys unopened, as in 0.29.0. A test holds, in each of the four states of the token, that the frame's sentence
  of the second factors' keys is not on Outputs.
- AB-2 (MUST 2: a page's read writes nothing; H-1 amended). Reading the Overview or Outputs opens no finding,
  ends none, adds no line to any record, keeps no identifier of a key, makes no key, and puts nothing into the
  console's memory of keys. The page asks whether the token opens now by reading the key and judging it as the
  timer's road does, and saying nothing: what it finds it shows, on that page, and that is all. The alarm of a
  key that was in trouble ends where it ended in 0.29.0, by the timer or by an act that seals; so a page may
  show that the token opens now while the alarm of the key still stands, and the builder's paper says what each
  page shows then. A test holds it: a key in trouble at the start and put back since, then the Overview and
  Outputs read by each role that may read them - the findings, the installation's record and the identifier kept
  are the same before and after, and the page says what is so now.
- AB-3 (MUST 3: the head's step of the next start is taken out). The installation's head says no step that waits
  for a start. What is kept and is not in force stands in its own section under 0.29.0's words, as it stood. The
  step of a request that waits stands, to who may act on it, and nothing hides it.
- AB-4 (finding 4). Where the output holds no token, the page does not say that a token cannot be opened: it
  says that none is held, and that it is set again.
- AB-5 (finding 5 and q-4). The head of Settings carries the line of single sign-on only where single sign-on is
  set, and then in the words of the section's own sentence, which says what was read (the address a browser sees
  in front of the console). Where none is set, the notice stands in its section as in 0.29.0 and the head
  carries no alarm for it.
- AB-6 (finding 8). A reading token's failures of this hour stand in sight in its row, as in 0.29.0.
- AB-7 (T-a of the Table's look). "No endpoint is enrolled" stands only where none is enrolled. Where endpoints
  are enrolled and no trust handed is kept, the sentence is not shown; the row above it already says what new
  machines are given now. No sentence is added.
- AB-8 (finding 6 and q-1: carried). An account's row does not say its second factor in 0.30.0. AA-3 asked for
  it and AA-8 forbade the read it needs: the Table's two rulings pulled apart. It goes to the task that has the
  store in its scope, with Z-4 and N-1.
- AB-9 (finding 7). The paper was changed after the gate by the Table's own word, when a restart had cut the
  builder. For this round: the paper is written before the gate and holds no count; the gate's results stand in
  the commit's body alone.
- AB-10 (carried, each a question of its own). q-2 (the link back to an act's form on these pages); q-3 (a
  certificate that has ended, at the installation's head); q-5 (three notices in the alarm's ink that tell of no
  trouble); q-6; T-b (the first choice of a new account's role is administrator: the careful choice would be the
  least role, or none made); T-c.

## Amendment AC - P15.8b reviewed NEXT; merged as 0.30.0; what is carried (2026-12-28)

P15.8b (c2e4d37) built Amendment AB behind the gate green both ways (2876 tests on SQLite, 3834 with PostgreSQL
in three parts). A fresh reviewer found no must (docs/review/2026-12-28-P15.8b.md); the Table read the pages in
a browser with a key put aside and put back, and what the store kept was the same before and after. The pages of
administration are merged as 0.30.0. Taken under D-17, the commander's to overrule:

- AC-1 (what the Table learned). H-1 named a road - "as the timer that sends reads it" - that the Table had not
  read to its end, and the road writes. Before a ruling names a function or a road of the code, the Table reads
  what it does, to its end.
- AC-2 (an output that holds no token: a task of its own). Findings 1 and 3 and q-2 of P15.8b. Where the
  organisation's key was cleared, the failure the timer keeps, a trial's answer and the refusal of a changed
  address still speak of a token that cannot be opened or of "the one held"; a notice joins two sentences that
  say different causes; and the form takes an empty token and lets the output be turned on. The words kept and
  the form's judgement are 0.29.0's and older, in output.py and the store: a task with them in its scope.
- AC-3 (an alarm of a key that is well again: with AC-2's task). q-1 and finding 2. The frame's alarm of an
  organisation's key stands until an act seals or opens a field; where the start found the key not opening what
  is held, until a restart. An alarm that stays is the careful side, and an alarm that is no longer true wears
  every alarm beside it. Whether the timer looks at a key in trouble at its tick is ruled with that task.
  Finding 4's test goes with it.
- AC-4 (q-3). AB-5 is as built, for both causes.
- AC-5 (carried, as AB-8 and AB-10 say). An account's row says its second factor; q-2, q-3, q-5 and q-6 of
  P15.8; the first choice of a new account's role; "the 1 endpoints".

## Amendment AD - what P15.9 builds: the pages of Investigate (2026-12-29)

0.30.0 is on main. The pages a person works a question on - Search, Cases, a case, Reports, the timeline - still
stand in the older shape. The Table looked at them in a browser on the rig, on 0.30.0: at 420 the Search page
runs 140 past the edge; a case's page is every act open at once, some four screens long at 1366, with the
explanation of what an archive proves standing between the case and its acts. This task makes them anew in the
one shape of the pages before them, and changes nothing in what any of them does. The provider's pages are the
task after. Taken under D-17, the commander's to overrule.

- AD-1 (one shape). Each page uses the parts of parts.html as the pages of 0.30.0 do: the head that says how
  things stand; each alarm the page holds today, in sight and in no closed part; a row of links where the page
  has sections; the sections in the order of use; each act that changes something a closed part with the fields
  it has today, opened by the answer that refuses it; what cannot be undone last and apart.
- AD-2 (Search). A search is a question and its form is the page's purpose: it stands in sight, sent by GET with
  the fields' names of today. The span and the filters a person reaches for first stand in sight; the others are
  one closed part, open where any of them is set. Above the lines found the page says in words what was asked -
  the span and each filter in force - and what the page's read of today says of how much was found, no more. The
  lines found are shown as the Alerts list shows lines. Where nothing is found the page says what was asked and
  that the lines the store holds for that span and those filters are none: it does not say that nothing
  happened. Nothing runs past the edge at 420.
- AD-3 (Cases). The list first: each case's number, name, state, who made it and when, and what the list's read
  of today gives of what it holds; open cases before closed. Making a case is a closed part beneath the list,
  and the sentence of an empty list says where it is.
- AD-4 (a case). The head: its name, its state, who made it and when, and its counts. Then the sections in the
  order a person works a case: the kept lines; the server's own findings; the runs; the notes, with adding one;
  the collections, with asking an endpoint; its acts in the record; the export; and closing the case, last and
  apart. An empty section is one line of words and no box. What an archive proves and does not, and the other
  explanations, go to "About this page"; a sentence stays beside its act where it says what that act does or
  what state forbids it (an open case's archive is not final; nothing is signed). The words a collection said,
  where it was refused or failed, stay in the alarm's mark and in sight.
- AD-5 (Reports). The head says the zone and the week's first day the days are cut by. The form stands in sight,
  by GET, as today; the report beneath it as today; what a report's file holds does not change by a byte.
- AD-6 (the timeline). Reached as it is reached today, and not found where it is not found today. Its head says
  whose it is and its span; its lines as the lists show lines.
- AD-7 (nothing changes). No address, method, guard, right or name of a field changes. No read of the store is
  added, changed or reordered: where a ruling here would need one, it is not built and the builder's paper says
  so (the lesson of AB-8). Every word a page showed in 0.30.0 stays on it or goes to "About this page"; a
  sentence that is found untrue in a state is named in the paper and not silently dropped. X stands: nothing a
  request sent is written into a page beyond what 0.30.0 writes. No verdict of calm.
- AD-8 (tests). The walk of every form stays green and still reaches each form of these pages. For each page:
  the order of its sections; its alarms in sight and in no closed part; a refused act's part open with the
  refusal at the head; the tables' widths as tests/test_endpoint_page.py holds them. For Search: a filter of the
  closed part set opens it; the empty answer's words.

## Amendment AE - P15.9 reviewed REDO: a class shared with a report's row; a case's rows (2026-12-29)

P15.9 (36f7f50) made the five pages of Investigate anew behind the gate green both ways on the rig (2895 tests
on SQLite; 3871 with PostgreSQL in three parts). A fresh reviewer found the forms, the guard, the reads and the
tenants sound, and one must (docs/review/2026-12-29-P15.9.md). The Table sent forms in a browser on the rig and
found them sound, and nothing past the edge at 420. Taken under D-17, the commander's to overrule; by Z-1 each
ruling mends what was found and adds nothing:

- AE-1 (MUST 1: the stylesheet's rule is bound to Search). The rule made for Search's closed filters, and the
  one beside it for a span's form, name Search's own parts and reach no other page: a report's row of "others"
  is a table's row as in 0.30.0, on Reports and on the provider's reports. A test holds it by the stylesheet and
  the templates: no rule this task added styles a class that a template outside the five pages gives.
- AE-2 (finding 2: what left sight on a case comes back). On a case's page the reason a line breaks its record,
  a protected place's label and an unreadable line's own text stand in sight, as in 0.30.0 and as Search and the
  timeline show them. The test's helper says what is so.
- AE-3 (finding 3: what the export does stays beside it). The export's bounds, and that each export is said in a
  finding of the server's own which leaves by the output where it is on, stand beside the act, as AD-4 said.
  What an archive proves and does not stays in "About this page".
- AE-4 (finding 4). A collection that holds lines, read past its last, is not said to hold none: it says what
  the other sections say past their end. The paper names the sentence.
- AE-5 (finding 6). The walk of forms proves the timeline's form by something that stands only where a span was
  read.
- AE-6 (AD-2 corrected: the Table's error). AD-2 said Search is sent by GET. It is posted, and has been since
  ADR-0016 A-8, so that what is searched for never stands in an address; the builder kept it so, by AD-7, and
  was right. AC-1 was a day old when the Table wrote AD-2 without reading the form. AD-5's "by GET" of Reports
  is so.
- AE-7 (as built, and carried). The rows of lines on these pages are the Alerts list's rows, and a state's exact
  word stands in the mark's title as it does there: as built. Carried: open cases before closed over the whole
  list (q-2), with the store's task; "Close it again here to confirm" before anyone has asked (q-3, 0.30.0's);
  links that open a page at its top (q-4, with N-4); finding 5.

## Amendment AF - P15.9b reviewed NEXT; merged as 0.31.0; what is carried (2026-12-29)

P15.9b (8a8bc98) built Amendment AE behind the gate green both ways (2898 tests on SQLite, 3876 with PostgreSQL
in three parts). A fresh reviewer found no must (docs/review/2026-12-29-P15.9b.md), and the Table looked again
in a browser. The pages of Investigate are merged as 0.31.0. Not yet made anew: the provider's pages, a person's
own pages (password, second factor), the pages before a session, and the glossary. Taken under D-17, the
commander's to overrule:

- AF-1 (finding 1: a word the Table's own ruling made loose). AE-3 moved the sentence that says each export's
  SHA-256 "is shown here" to stand beside the export; the digests are shown in the case's acts, a section above.
  The sentence is true of the page and no longer of its place. It is carried with the words of the store's task,
  where a sentence may be reworded with its test: the Table does not rule a third round for one word, and does
  not reword it here by Z-1.
- AF-2 (finding 2: carried). The test of AE-1 can be passed by a rule that names a page's own part only to
  exclude it, or that stands outside the stretches it reads. No such rule exists. It is made whole with the
  provider's pages, the next task that writes rules.
- AF-3 (q-1: carried, a question of its own). On Search and the timeline an unread line shows its beginning and
  is whole in "More", and that a place's label was not believed is said in "More" alone. Whether those two stand
  in sight there, as on a case, is ruled with the task that next touches the rows.
- AF-4 (carried, as AE-7 says). Open cases before closed over the whole list; "Close it again here to confirm"
  before anyone has asked; links that open a page at its top; a page of cases that says it does not hold them
  all under a typed address.

## Amendment AG - what P15.10 builds: the provider's page, and a person's own pages (2027-01-01)

0.31.0 is on main. The Table looked, on 0.31.0 in a browser on the rig, as a provider's operator with a made-up
account and second factor, at the pages not yet made anew. The pages before a session (the door, the three steps
of signing in, the page of an error) are one card each and were found sound: they are not in this task. The
provider's page is the one that is not sound: every act of it is open at once; each customer's row holds four
forms inside the cells of a table, three of them with the whole "Confirm it is you" block, so that one
customer's row is two screens tall at 1366 and the table runs sideways inside its box; the page of two customers
is some five screens long. This task makes that page anew, and brings the provider's report and a person's own
two pages to the same shape. Taken under D-17, the commander's to overrule.

- AG-1 (one shape). As AD-1: the parts of parts.html; the head that says how things stand; each alarm the page
  holds today in sight and in no closed part; a row of links to the sections; each act that changes something a
  closed part with the fields it has today, opened by the answer that refuses it; what cannot be undone last and
  apart.
- AG-2 (the provider's page: customers). The head says what the page's read of today gives: how many customers,
  and of them how many hold an alarm or a silent endpoint, where the read gives it - no more. The search by name
  stays in sight, by GET, with its field's name of today. The customers are a list: a row says what a row says
  today (name, suffix, endpoints, silent, alarms held, the first administrator's code) and holds no form with a
  field in it. A customer's acts stand beneath its row as closed parts: entering as an administrator, and each
  permission of an address of a private network, each with the fields and the "Confirm it is you" block it has
  today; the answer that refuses one opens that customer's part and no other. Entering as an auditor asks for
  nothing today: it stays one button, in the row. No table runs sideways at 1366; at 420 nothing runs past the
  edge of the page.
- AG-3 (the provider's page: the rest). Then, in this order: adding a customer, a closed part; the provider's
  operators, the list first; the codes of new operators and making one; resetting another operator's second
  factor; removing another operator, last and apart. A one-time code just made is shown as it is shown today,
  once, at the head.
- AG-4 (the provider's report). As AD-5 for Reports: the head says the zone and the week's first day; the form
  that shows a report stays in sight, by GET; setting the provider's own time is a closed part after it; the
  report beneath as today, and what its file holds does not change by a byte. AF-2 is done here: the test of
  AE-1 is made whole, so that a rule cannot pass it by naming a page's own part only to exclude it, and so that
  it reads every rule this task and P15.9 added wherever it stands.
- AG-5 (a person's own pages). Your password: the form is the page's one purpose and stays in sight; the head
  says what the page says today of how this account signs in. Second factor: the head says whether it is on; the
  alarm that a second factor is required before any other page stays in sight; making a key and confirming it
  stand in the order a person does them; the key and the spare codes are shown as today, once; turning it off is
  a closed part, last and apart. No address, field or guard of either page changes.
- AG-6 (nothing changes). As AD-7: no address, method, guard, right or name of a field; no read of the store
  added, changed or reordered; every word a page showed in 0.31.0 stays on it or goes to "About this page", and
  a sentence found untrue in a state is named in the builder's paper; X stands; no verdict of calm; a GET writes
  nothing.
- AG-7 (tests). The walk of every form stays green and still reaches each form of these pages, each customer's
  among them. For the provider's page: no form with a field stands inside a table; the order of the sections; a
  refused act of one customer opens that customer's part and leaves another's closed, with the refusal at the
  head and nothing typed given back; the tables' widths as tests/test_endpoint_page.py holds them. For the
  second factor: the alarm in sight and turning it off last.
- AG-8 (not in this task, and written down). An operator has no page to change its own password: ADR-0024 left
  it out, and it is a gap of the product, not of the layout; it goes to docs/ROADMAP.md's list by the Table. The
  glossary and the pages before a session stay as they are.

## Amendment AH - P15.10 reviewed NEXT; merged as 0.32.0; what is carried (2027-01-01)

P15.10 (ad38aa6) built Amendment AG behind the gate green both ways (2930 tests on SQLite, 3930 with PostgreSQL
in three parts). A fresh reviewer found no must at its first reading (docs/review/2027-01-01-P15.10.md); the
Table sent forms in a browser as a made-up operator and found a refusal open one customer's part and no other.
The provider's page and a person's own pages are merged as 0.32.0. Not made anew, and found sound as they are:
the pages before a session; the glossary. Taken under D-17, the commander's to overrule:

- AH-1 (q-1: a customer beyond the first page; first of what is carried). An act refused for a customer who is
  not among the rows of the first page is answered with the first page: the refusal shows, that customer's part
  is not there to open, and the refusal's words speak of a row that is not shown. It was so before this task,
  when every act stood open in its row. To mend it the forms must carry where the page stood, which is a field
  added to a form: a ruling of its own, in the task that next touches this page, and before any provider holds
  more customers than one page shows.
- AH-2 (findings 1 and 2: the stylesheet's test). The test of AE-1 is stricter than it was and still not whole:
  a list inside brackets can be cut in two, and its own note of what a later task must do is not right. No rule
  of the sheet passes it wrongly today. It is mended by the next task that adds a rule to the stylesheet, with
  the note made true; until then a reviewer reads each new rule's reach, as two reviewers now have.
- AH-3 (findings 3 and 4: carried). Tests that would hold what the paper says of Your password's names, of this
  start's alarm on the provider's page, and of a refusal for a customer whose store is not served.
- AH-4 (q-2 to q-4: carried, each 0.31.0's). "Your second factor is on." said of every operator; the operators'
  list cut at its bound unsaid, and no way back from the older codes; a search that cannot be a name passed over
  without a word. With the store's task or the one AH-1 names.

## Amendment AI - what P16.1 builds: the first of what the new console carries (2027-01-01)

0.32.0 is on main and the pages ruled under D-24 are made. What the reviews carried is now taken in two tasks.
This one holds the carried things that stay in the console's own code, with one read of the store widened; the
task after it holds those that change what the store or the output does (AC-2, AC-3, Z-4, N-1). Unlike the tasks
before it, this one changes what some forms send and what some rows say: each change is named here and nothing
else changes. The Table read each place before ruling on it (AC-1, AE-6). Taken under D-17, the commander's to
overrule.

- AI-1 (AH-1: the provider's page answers an act where the page stood). Today the page reads a search (`q`) and
  a place (`after`) from its address, and every form of an act is posted to the page with neither: an act's
  answer is the first page. Each form of an act on the provider's page now carries the `q` and the `after` the
  page was read with, as hidden fields, and the answer to the act reads that same page - each judged on the way
  in exactly as the address's are judged today, a value that does not pass treated as not given. So a refusal
  for a customer opens that customer's part wherever its row stood. The search's own form and the links between
  pages do not change.
- AI-2 (AB-8: an account's row says its second factor). The store's read of the accounts gives, beside what it
  gives today, whether the account holds a second factor - a yes or a no, as the read of the operators already
  gives it, and no key, salt or digest. The Accounts page says it in each row.
- AI-3 (the operators' list says each operator's own). On the provider's page the list of operators says "Your
  second factor is on." in every operator's row. Each row says whether that operator's second factor is on or
  off, in words that are not said to the reader; and where the list holds as many operators as one page shows,
  it says that it may not hold them all (today it is cut unsaid).
- AI-4 (a new account's role is chosen, not given). The role's field of adding an account opens on no role,
  where today it opens on administrator. A form sent with no role makes no account and is answered as a refused
  act is. The builder's paper says what 0.32.0 did with a role that is not of the list. The field of changing an
  account's role is not touched.
- AI-5 (three sentences). "the 1 endpoints enrolled" says one endpoint as one, wherever a count of endpoints is
  put into a sentence of the installation's page. The sentence that each export's SHA-256 "is shown here" says
  where it is shown: in the case's acts. "Close it again here to confirm" stands on every open case before
  anyone has asked to close it: the words are made true of both moments - before the first asking they say that
  closing is asked twice, and "again" is said only in the answer to the first - if the page can tell the two
  apart with what it reads today; if it cannot, one sentence true of both, and the builder's paper says which.
  No other word of these three places changes.
- AI-6 (AH-2: the stylesheet's test made whole). The test reads a selector's list inside brackets as one thing
  however deep, reads what follows a nested rule, and does not count a rule repeated further down as kept. Its
  note of what a later task must do is made true, or the kept sheet is replaced by a way that needs none: the
  builder chooses and the paper says why.
- AI-7 (what does not change). No other address, method, guard, right or name of a field; no other read of the
  store; nothing kept, chained, sent or exported; rule 11 - the two hidden fields of AI-1 are the provider's own
  search and place and hold nothing of a customer; X - `q` is shown where the search's own field shows it today
  and in the hidden fields, escaped, and nowhere else; a GET writes nothing; no verdict of calm.
  raqib2/server/store.py changes in the accounts' read alone; api.py is not touched.
- AI-8 (tests). For AI-1: with more customers than one page shows, an act refused for a customer of the second
  page is answered with the second page and that customer's part open; a `q` or an `after` that does not pass is
  treated as not given and is not printed. For AI-2 and AI-3: each row says its own, for an account and an
  operator with and without a second factor. For AI-4: the form as a browser sends it with no role chosen makes
  no account. For AI-5: each sentence in each of its states. The walk of forms stays green.
- AI-9 (carried further, unchanged). AC-2, AC-3, Z-4 and N-1, to the next task. AF-3 (an unread line's text on
  Search and the timeline), AE-7's other three, AH-3, AH-4's search that cannot be a name, N-4.

## Amendment AJ - P16.1 reviewed NEXT; merged as 0.33.0; AI-7 corrected (2027-01-01)

P16.1 (61c9a1c) built Amendment AI behind the gate green both ways (2965 tests on SQLite, 3985 with PostgreSQL
in three parts). A fresh reviewer found no must in the code, and one disagreement between two of the Table's own
rulings (docs/review/2027-01-01-P16.1.md). It is merged as 0.33.0. Taken under D-17, the commander's to
overrule:

- AJ-1 (finding 1 and q-1: AI-7 corrected; the Table's error). AI-7 said the two hidden fields "hold nothing of
  a customer" and that `q` stands "nowhere else". Neither is so, and the builder was right to build AI-1: the
  place is the name of the last customer of the page before, out of the provider's own directory, and the search
  stands in the link onward as it did. Rule 11 is not touched by it: the page is served to the provider's
  operator alone, who reads every customer's name on it, and the same name stood in the page's address before.
  AI-7 reads: the two fields hold the provider's own search and place, which are what the page's address holds.
- AJ-2 (finding 3: first of what the next task takes). An account that comes by the organisation's own provider
  reads "Off" in the Accounts page's column. It is true of this console's second factor and says nothing of the
  provider's; a reader may take it for none at all. The next task gives that row words that say whose factor the
  console knows.
- AJ-3 (finding 2: carried). Where one endpoint is enrolled, one of the six sentences still says "those" and
  "them" of it; and "will not hear this console until it is given the new trust" can be read two ways. With the
  next task that touches the installation's words.
- AJ-4 (q-2 to q-4: as built, and carried). A posted form's own address is not read for the search and place;
  withdrawing a code from an older page of codes answers with the newest; adding an account with no role spends
  a code, as it did.

## Amendment AK - what P16.2 builds: an output with no token; a key that is well again (2027-01-01)

0.33.0 is on main. This task takes AJ-2, AC-2 and AC-3: what the console says, and does, where an organisation's
output holds no token, and where an organisation's key that was in trouble is well again. It changes what the
server does in two places, each named here; nothing else changes. The Table read each place before ruling on it
(AC-1, AE-6); where it names no function, the builder's paper names the one it found. Z-4 and N-1 are tasks of
their own after it. Taken under D-17, the commander's to overrule.

- AK-1 (AJ-2: whose second factor the Accounts page says). The column says the second factor this console asks.
  In the row of an account that signs in by the organisation's own provider it says, beside on or off, that what
  the provider asks of that person is not known here. No read changes.
- AK-2 (AC-2: an output that holds no token says so). Today the pass that sends, and a trial, ask for the token
  to be opened and, given none, keep and answer "the server's key does not open the output's token" whether a
  token is held that no key opens or no token is held at all. Where the output holds no token, the failure kept
  and the trial's answer say that it holds none and is to be set again; where one is held and is not opened, the
  words of today.
- AK-3 (AC-2: no output is set, or turned on, with no token). Today the page refuses an empty token only where
  no output was ever set; where one is set and holds no token, the form is taken with the field empty and the
  output can be turned on. Setting the output with no token given, where none is held, is refused and changes
  nothing - in the store's own judgement, so that no road past the page can do it - with an answer that says a
  token is needed because none is held. The refusal of a changed address with no token says "the one held" only
  where one is held.
- AK-4 (AC-2: one cause, once). Where the output holds no token and the console was started without the server's
  key, the page and the Overview's step say the cause that stands in the way - the key - and what follows from
  it, in one notice, and do not join two sentences that give different causes.
- AK-5 (AC-3: the console looks again at a key it holds as in trouble). Today the alarm of an organisation's key
  ends only when something seals or opens with it, or at the next start; where the start found a key that does
  not open what is held, only at a start. The console looks again, on a clock it already runs and no oftener
  than once a minute, at each organisation whose key it holds as in trouble - those alone - as its start looks
  at that one organisation: the key's file read and judged, what it does not open counted. What it finds it says
  by the road that says it today: the alarm ended with its line where the key is well; a changed kind of trouble
  said as changed. A look that finds what was found before writes nothing: no finding, no line, no log line each
  minute. The line says who by words true of a look on the clock, not of a start. A detached or destroyed
  customer is not looked at, as at a start.
- AK-6 (what does not change). A GET writes nothing (AB-2 stands: the pages do not look, the clock does). No
  address, method, guard, right or name of a field; nothing of what is sent or exported; no key, token or secret
  in a page, a line, a finding or a log. Rule 11: a look reads one organisation's key and says it in that
  organisation's finding and the installation's record, as a start does. raqib2/server/store.py changes in the
  judgement of setting an output alone; api.py is not touched. Rule 5 and rule 6: nothing here acts on an
  endpoint or calls the network.
- AK-7 (tests). AK-2: each of the two states, for the pass and for a trial. AK-3: the form as a browser sends
  it, and the store called past the page, with no token where none is held - refused, nothing changed, no line;
  with one held, as today. AK-4: the notice in that state holds one cause. AK-5: a key in trouble at the start
  and put back - after a look the finding is ended, the record holds one line more, the frame's alarm is gone; a
  second look writes nothing; a key still in trouble in the same way writes nothing; a changed kind is said
  once; a key found not opening what is held, then mended, is found well without a restart; and between looks a
  page read still writes nothing. AK-1: a row of each kind.

## Amendment AL - P16.2 reviewed REDO: a look only looks; an output is turned off with no token (2027-01-01)

P16.2 (6236d13) built Amendment AK behind the gate green both ways (2983 tests on SQLite, 4021 with PostgreSQL
in three parts). The Table ran it on the rig: a key put aside and put back was found well by the clock within
two minutes, its alarm ended with one line, and nothing was written while it stayed as it was. A fresh reviewer
found one must and three things for the Table's word (docs/review/2027-01-01-P16.2.md). Two of them come of what
the look does beyond looking, and one of AK-3's own letter, which was the Table's and said more than it meant.
Taken under D-17, the commander's to overrule:

- AL-1 (MUST 1 and finding 2: a look takes nothing out of the console's memory). A look reads, judges and says.
  Where it finds trouble it leaves the key the console holds in memory as it was: what that key opened before
  the look it opens after it, as in 0.33.0 - no person's code refused, no single sign-on refused, no output
  stopped, by a look. Where it finds the key well, the key it judged is the one the console holds. So a key
  found at the start not to open what is held, whose file is then moved and put back, is judged again by the
  next look with what it does not open counted, and its alarm stands: no road says it well that did not count.
- AL-2 (finding 3 and q-2: AK-3 said more than it meant). The store refuses to leave an output on with no token
  given where none is held. Turning it off, or keeping it off, with no token is taken as 0.33.0 took it, and
  changes what the form says; so an output that is on and holds no token is turned off by the form with its box
  unticked and its token's field empty, whatever state the organisation's key is in. The refusal's words say
  that an output is not turned on with no token.
- AL-3 (finding 6: a look keeps no identifier). A look keeps no identifier of a key's file: it judges as the
  page's read judges (AB-2), and what is kept is kept, as before, by a start or by an act that seals or opens.
- AL-4 (finding 4 and q-9: the look is of the timer's family). In raqib2/server/apart.py the look's kind is
  listed with the timer's own, so that looks that run late count with the timer's work and never with a page's
  reads, and a page's late reads never stop a look; a look that is late, cut or crowded out is logged as the
  timer's other steps log theirs. apart.py enters the scope for that alone. If the reviewer's account of
  apart.py is not what the builder finds, the builder says so and changes nothing there.
- AL-5 (tests). The state of MUST 1, step by step, with a sign-in's opening between the two looks: the alarm
  stands. While a look holds a key as in trouble: a code of that organisation's person is still taken where it
  was taken before the look. A look at a key that cannot be read. A real look with the output on, the pass and
  the look on the same clock. AL-2: the form and the store, on and off, with and without a token held, and with
  the organisation's key in trouble. AL-3: a wrong file put where none was, looked at, then the right one: it is
  not called another's.
- AL-6 (carried, each written down). Finding 5: the line of a key well again is lost where the finding's end is
  written and the line is not - two writes, as an act's were before. Finding 7 and q-3: the line of an alarm
  ended by an act or by the output's pass still says "the server's start". q-6: the words that tell a changed
  destination where the earlier token was empty. q-8: the notice that the server's key opens none of the second
  factors' keys is judged at a start alone. q-4, q-5, q-7 as built.

## Amendment AM - P16.2b reviewed: AL-4 was wrong; a look's late reads are a family of their own (2027-01-01)

P16.2b (af702dc) built Amendment AL behind the gate green both ways (3000 tests on SQLite, 4054 with PostgreSQL
in three parts). A fresh reviewer found no fault against AL's letter, and that one of AL's own rulings was wrong
(docs/review/2027-01-01-P16.2b.md): AL-4 put the look among the timer's own work, so that eight looks hung on a
key folder that does not answer stop every customer's pass - no silence judged, no output sent - where before
AL-4 the same hang cost the provider's page alone. The Table ruled AL-4 from a reviewer's account of a file it
had not read: AE-6 was four days old. The builder built it and said its price; it is not merged so. Taken under
D-17, the commander's to overrule:

- AM-1 (finding 1: AL-4 withdrawn; a family of its own). The Table read raqib2/server/apart.py: what runs past
  its deadline is counted in two families, the timer's own and everything else, and beyond eight late of one
  family none of that family is begun. A look at a key is a third family: its late reads are counted by
  themselves, so that they keep no pass of the timer and no page's read from beginning, and neither keeps a look
  from beginning. Nothing else of apart.py changes. The look's own note in the code says what is so. A test
  holds it: with eight looks late, a customer's pass is begun and a page's read is begun; with eight of either
  late, a look is begun.
- AM-2 (finding 3: the organisation's notice in the new state). Since a look may say a key's file is missing,
  unreadable or another's while the console still works with the key it read at its start, the notice to that
  organisation's people says so there: the console still holds the key it read at its start and works with it;
  what is sealed until the file is back will not be read after the next start. It does not say that nothing can
  be set. Where the console holds no key, the words of 0.33.0. The page reads the console's memory alone for it;
  no read of the store is added and a GET writes nothing.
- AM-3 (finding 6 and q-6: the act AL-2 allows writes a true line). Where an output is changed or turned off and
  the destination it had held no token, what the pass says of that earlier destination is that it held no token
  - not that the server's key does not open one.
- AM-4 (as built, and ruled). The count an act makes before it says a key well (the builder's q-2) is what
  AL-1's last clause asks and stands: once for each loading of a key held as in trouble, and where it fails the
  person is served and nothing is said.
- AM-5 (carried, each written down). Finding 2: a finding open in the directory that this console does not hold
  as in trouble - after a start whose store did not answer, or an organisation attached while the console runs -
  is ended by the next opening without a count, and no look follows it. Finding 4: the one count can be caused
  by a single sign-on's return before anyone is vouched for. Finding 5: an act's "well" is not checked against a
  newer word of a look. The line and the log that say "the others were passed on time" where none was. q-4 and
  q-7: an act keeps the identifier of a wrong file; a key held in memory that is not the file's seals what the
  file will not open. AL-6's.

## Amendment AN - P16.2c reviewed NEXT; merged as 0.34.0; what is carried (2027-01-01)

P16.2c (b843531) built Amendment AM behind the gate green both ways (3011 tests on SQLite, 4074 with PostgreSQL
in three parts). A fresh reviewer found nothing against AM's letter (docs/review/2027-01-01-P16.2c.md). Three
builder commits and three reviews made this task, two of the rounds because of the Table's own rulings (AK-3's
letter, AL-4). It is merged as 0.34.0. Taken under D-17, the commander's to overrule:

- AN-1 (finding 4 and q-5: said). AM-3 changes one sentence inside a finding that an output sends: where an
  earlier destination held no token, the finding says so. It is the one thing of this number that changes in
  what is sent, and the HANDOFF's "nothing sent changes by a byte" did not say the exception.
- AN-2 (findings 1 and 2, q-1 and q-2: the words of a key in trouble while a key is held; carried as one task).
  Where a look says a key's file is in trouble while the console works with a key held in memory, the
  organisation's notice now says so; the installation's own finding beside it, the provider's page, the
  command's list, the record and the log still say "its sealed fields read as not set"; the notice of a key that
  does not open all that is held still says nothing can be set; and the new notice can be read as if only new
  fields were at risk at the next start. These states are rare - a key found wanting at a start, and its file
  then moved - and each of these words is older than the look but one. One task takes them together, with the
  reviewer's account as its list.
- AN-3 (finding 3: carried). The log line of looks not made says they are tried at the next tick; a look that
  ran late is tried a minute later.
- AN-4 (carried on, unchanged). AM-5's; AL-6's.

## Amendment AO - what P16.3 builds: an operator between two customers is told what was done (2027-01-02)

0.34.0 is on main. This task takes Z-4. The Table read the store's entry of an operator into a customer
(ADR-0008 C-2, ADR-0023 decision 5): every entry the operator holds is left first - the binding taken away, the
leaving's line written in that customer's record, or owed and written by the timer - then the entry's line is
written in the customer being entered, then the session is bound. That order is deliberate: never in two
customers at once, and a record that says too much rather than too little. It stays. What is not true is what
three refusals say after the leaving has been done. Taken under D-17, the commander's to overrule.

- AO-1 (the order of the writes does not change). raqib2/server/store.py is not touched. The task is the words
  of the refusals and what the page reads to choose them.
- AO-2 (an entry refused after the operator was left elsewhere). Today, where the entry's line cannot be
  written, the answer says "it was not entered; nothing else was changed"; where the customer was detached or
  destroyed in the race, "Nothing was changed"; where the store failed at its commit, that it is not known
  whether the act was done. Each may follow a leaving already made. Where the operator was inside a customer
  when it asked, and is inside it no more, the answer says so beside the refusal: that it was left there first,
  by name, and that the leaving is written in that customer's record, or will be by the server's timer where it
  is still owed. Where it was inside none, or is still inside the one it was in, the words of today.
- AO-3 ("its record says so"). Where the session was found bound elsewhere at the same moment, no line is
  written in the record of the customer asked for: the answer does not say that its record says so. It says that
  the session was not entered into this customer, and where the session is now.
- AO-4 (removing an operator, and its like). The same rule for each act of the provider's page that writes
  before it can be refused - the builder's paper lists them, with what each can have written before each
  refusal. "Nothing was changed" and "nothing else was changed" are said only where that is so.
- AO-5 (the page that answers is the session's as it is). The page that carries such a refusal is drawn for the
  session as it stands after the act: an operator who was left a customer is not shown that customer's frame,
  nor told it is inside it.
- AO-6 (what the page reads for it). To know whether a leaving was made, the page reads the session's binding
  after the refusal - one read of the provider's own directory, on a refusal's road alone - and says what it
  read; where that read fails too, it says that it is not known. No customer's store is read for it. A GET
  writes nothing; nothing of one customer is said in another's part (rule 11): the customer left is named to the
  operator who was inside it, on the provider's page, and nowhere else.
- AO-7 (tests). For the entry: from inside one customer into another, with the second's record made not to take
  the line, with the second detached in the race, with the session bound elsewhere at the same moment, and with
  the commit unsure - in each, what the two records hold, what the session is bound to, and words that agree
  with both. From inside none: today's words. For each act AO-4 lists: its refusals after a write. The page
  drawn for the session as it is.

## Amendment AP - P16.3 reviewed REDO: a refusal says what may be so, where it cannot read what is (2027-01-02)

P16.3 (22984eb) built Amendment AO behind the gate green both ways (3063 tests on SQLite, 4178 with PostgreSQL
in three parts). A fresh reviewer found the refusals true where the page can read what was done, and still
untrue where it cannot (docs/review/2027-01-02-P16.3.md): another session of the same operator, in another
browser, is left by the store and this page cannot know; the entry's line may already stand when the refusal
comes; a leaving owed to a customer that is detached is not written by the timer. AO-2 kept "the words of today"
for a session inside no customer, and the words of today are the untrue ones there: the Table's. Where a page
cannot read what was done, it does not say that nothing was; it says what may be so. Taken under D-17, the
commander's to overrule:

- AP-1 (findings 1 and 2: no refusal of an entry says that nothing was changed). Once the store was asked for an
  entry, whatever the refusal and wherever the asking session stood, the answer does not say that nothing, or
  nothing else, was changed, nor that a record shows whether it was entered. It says what the page read of this
  session, as AO-2 built it; and then, in every state, two things that may be so: that every other session of
  this operator that was inside a customer was left it first, each leaving written in that customer's record or
  kept for it; and that the record of the customer asked for may hold the line of an entry that was not made.
  These two are said as what may be, never as what is. The refusals that come before the store is asked (the
  guard's, a customer gone, not served or busy) keep their words.
- AP-2 (finding 4: AO-3 was true of one place only). Where the session is found bound elsewhere, the answer says
  the same of the entry's line: it may stand in the record of the customer asked for.
- AP-3 (finding 3: a leaving that is kept, not owed to the timer). No sentence of this task says that a
  leaving's line is written by the server's timer. It says that the line is kept and is written in that
  customer's record when its store can be written - for a customer that is detached, when it is attached - and
  that it is lost with a customer that is destroyed first. The sentences of this task that hold the clause - of
  a session left, of a session ended, of an operator left, of a code withdrawn - say so.
- AP-4 (finding 5: the tests the paper claims). From inside none: the binding not taken, and the customer
  detached after the line was written. Another session of the same operator inside a customer, and the entry
  refused: the first customer's record holds the leaving and the words do not deny it. A customer left that is
  detached: its leaving kept, and said as kept.
- AP-5 (carried, each written down). Finding 6: with the commit unsure and the second read failed, two sentences
  disagree. Finding 7: a name that cannot be read is said as a session that cannot be read. Finding 8 and q-4,
  q-6, q-7: a removal refused for a cause the words do not list; an act whose line in the installation's record
  is a later write, where the answer says the record shows whether it was done. q-3 and q-5 as built: a session
  that ended at the same moment is answered on the page of an error, with no customer named; a refusal's road
  reads the provider's directory up to three times.

## Amendment AQ - P16.3b reviewed NEXT; merged as 0.35.0; what is carried (2027-01-02)

P16.3b (dfedb96) built Amendment AP behind the gate green both ways (3090 tests on SQLite, 4231 with PostgreSQL
in three parts; the builder's SQLite run overlapped for its last minutes a PostgreSQL part it then stopped and
ran again alone - the merge's own tree was gated anew, each way by itself). A fresh reviewer found nothing this
commit made untrue (docs/review/2027-01-02-P16.3b.md). Z-4 is merged as 0.35.0. Taken under D-17, the
commander's to overrule:

- AQ-1 (findings 1 and 2, q-2: the older words of a kept line; one task). Three sentences older than this task
  say of a line that it is in the record, or that the timer's next pass writes it, where for a detached customer
  it is only kept until that customer is attached: the head line of lines owed on the provider's page, which now
  stands beside the new sentence and contradicts it; the answer to a code withdrawn; the answer to an operator
  removed. They are mended together, with the words AP-3 made, in the task that takes AN-2 - both are the words
  of what is kept and not yet so.
- AQ-2 (finding 3 and q-1: carried with it). What may be so names the operator's other sessions; in three states
  that need another request at the same moment, or an answer lost at a commit, it is this very session that was
  left and the answer does not say it. Nothing is denied. The sentence is widened to every session of the
  operator in that task.
- AQ-3 (findings 4 and 5: written down). States the builder's table does not list, in which the words are true;
  and a page that cannot be drawn after the refusal, which answers as a store that is busy and denies nothing.

## Amendment AR - what P16.4 builds: rules not the policy's, a state of its own (2027-01-02)

0.35.0 is on main. This task takes N-1. The Table read before ruling (AC-1, AE-6): `policy_shown` and
`policy_stands` in raqib2/server/web.py; the store's `not_the_policys`, its list read and the filter "behind" of
its `endpoints`; raqib2/server/reading.py `endpoint_fields`; the row of the Endpoints list in
templates/parts.html; raqib2/service.py, where the agent says it with the word it holds. What it found: since
V-4 and W-3 the Overview's count and a group's line count such an endpoint apart, first, whatever word it holds;
the list's row, the endpoint's own page and the reading API still give the state the two words make - "Up to
date", "Out of date", or "Policy refused" where nothing was refused - with the alarm beside it on the pages and
not at all in the API's state; and no filter of the list finds what the count counts. Taken under D-17, the
commander's to overrule.

- AR-1 (one reading, everywhere). `policy_shown` gives the state "not_policy" for an endpoint that takes
  policies and says, in its refusal's place, that the rules in force are not its policy's (`not_the_policys`) -
  whatever word it holds, and whether or not its group is kept: as the counts have read it since W-3. Every
  reader of that state takes it from there; no second rule decides it. Where the group is not kept, the pages
  still say so, by what is kept and not by the state.
- AR-2 (its words and its mark). The state has an exact word, a plain word, a meaning in the glossary and the
  alarm's mark, with the others in raqib2/server/words.py. Where a row's state says it, the row does not say it
  a second time beside the state; what it said, whole, stays where it is shown today. The word it holds and its
  group's word stay in sight beside the state.
- AR-3 (the list finds what the count counts). `store.ENDPOINTS_ONLY` gains a filter for it, and the Endpoints
  list offers it with the three it has. It finds those that take policies and whose saying opens as
  `not_the_policys` reads it - the same two openings, exact to the letter on SQLite and on PostgreSQL alike; a
  test holds the store's filter and `not_the_policys` to each other, with a saying that differs in the case of a
  letter alone. The filter "behind" no longer finds one that says so: an endpoint stands in one state, and each
  list holds what its count counts. The Overview's count of this state and a group's line of it open that list
  (N-4, for this state alone). This is a change in what the store reads, and nothing in what it writes: no
  table, column or form of the store changes.
- AR-4 (the reading API). `policy.state` of an endpoint read by token gives a sixth value for it, in
  words.READ_POLICY_STATES; `in_force` and `held` are as they were. It is a change in what is read by a program:
  a reader that knew five values meets a sixth where it read "held", "behind" or "refused" of such an endpoint
  before. The CHANGELOG says so, in those words. No address, field's name or right changes.
- AR-5 (what does not change). What an agent says and what the store keeps of it; the alarm written once each
  time it is said (ADR-0014 B-0); the counts of W-3; reports and what is exported, unless one reads
  `policy_shown`'s state - then the builder's paper names it and what it now gives, and changes nothing else
  there.
- AR-6 (tests). Each way an endpoint can say it - holding its group's word, holding another, in the words of an
  agent of 0.20.0, its group not kept - reads that state in the list's row, on its own page, in the Overview's
  count, in its group's line and in the reading API, all from one store. The filter finds each of them and
  "behind" finds none of them; an endpoint truly behind, and one that truly refused, stand as before. The count
  of the filtered list is the list's.

## Amendment AS - P16.4 reviewed NEXT; merged as 0.36.0; what is carried (2027-01-02)

P16.4 (c0ceb50) built Amendment AR behind the gate green both ways (3095 tests on SQLite, 4240 with PostgreSQL
in three parts) and on GitHub's machines. A fresh reviewer found nothing to mend before a merge
(docs/review/2027-01-02-P16.4.md). The Table looked at the pages in a browser on the rig. N-1 is merged as
0.36.0. Taken under D-17, the commander's to overrule:

- AS-1 (q-1, q-2, finding 6: the row's cell; the Table's letter). AR-2 said the word held and the group's word
  "stay in sight beside the state". Built to the letter, the list's row of such an endpoint stands six lines
  high at 1366 and says the word it holds twice, in the cell and in "More". That letter was the Table's, ruled
  without a look at the column's width. One task, with the stylesheet in its scope: the cell holds the state
  alone; both words stand in "More", where the word held already stands; the state has a class of its own in
  console.css, and the two tests q-1 loosened hold again that every state has one.
- AS-2 (finding 1: the protected places read the refusal's place by a rule of their own). `places_seen` counts
  the places an endpoint said watched as watched under its policy where it holds its group's word - also where
  it says the rules in force are not that policy's; and where such an endpoint names its group's word, its
  places table says it refused the policy in force. Older than this task, and AR-1's "every reader of that
  state" did not name it: it reads two words, not the state. A task of its own, read before it is ruled: it
  changes what is counted as not watched.
- AS-3 (q-3, finding 5: accepted). Since when such an endpoint is out of date is no longer said; since when it
  says the word it holds stands beside that word. The store keeps no moment of the saying; the server's finding
  of it holds that moment.
- AS-4 (q-4: accepted, and said). On main, one endpoint whose group is not kept made the reading API's list of
  endpoints answer 500 from that page on. `in_force` of such an endpoint now says "a group not kept". The
  CHANGELOG says both changes in what a program reads. README's table of values gains the word in the task of
  the old names.
- AS-5 (q-5: carried with N-4). The Overview counts this state among its first two hundred endpoints and says
  so; the list it opens holds all.
- AS-6 (q-6, q-7, q-8, findings 2 to 4: written down). README's sentence of the states lacks the new one: the
  task of the old names. On the databases written for and not tested the two filters now rest on a function and
  an equality that were not measured there: said in the CHANGELOG. The filter's place and address are as built.
  The sentence of the states stands on the Endpoints list and the Overview too, and is true there.
