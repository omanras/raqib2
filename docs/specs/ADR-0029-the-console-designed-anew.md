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
