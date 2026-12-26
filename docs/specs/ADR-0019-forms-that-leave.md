# ADR-0019 - what leaves for an organisation's own watch, in the forms other systems read

The Table, 2026-12-08. Decisions D-1, D-2, D-10, D-12, D-17, D-19, D-20; CLAUDE.md rules 3, 4, 7, 8, 10, 11;
docs/ROADMAP.md Phase 4; docs/THREAT_MODEL.md T-4, T-7, T-9, T-11, T-18; ADR-0011 (the output), O-4, O-7, O-11.

## Context

Today one thing leaves the console, by one road and in one form: each organisation's alarm lines, breaks of a
chain and the server's own findings, as JSON to a Splunk collector over TLS that is always checked, at least
once, with marks that move only on the collector's own word (ADR-0011). Other systems read other forms. And two
things the threat model asks are not built: the administrators' record does not leave as it is written (T-7,
T-9), and a change of the output is not told to the old destination before it takes effect (T-7).

The engine already holds a ruled mapping of its lines to OCSF, as constants of its own tests; the document it
came from was not brought in, so the mapping is written here as a table of this ADR. Nothing is asked of an
endpoint. This branch stands on P6.1's, which is not merged: GitHub is not running (ADR-0015 D-0).

## Decisions (each under D-17, the commander's to overrule)

- 1 (the forms, chosen by each organisation). An output has a form: the present one, OCSF as JSON, or CEF as
  text. An output that exists keeps the present form. Changing the form is a guarded act, set on the console
  (D-20). Each form is made by one fixed mapping in the code, whose table is in this ADR's task - written into
  README by the builder as built - and the page says, for each form, what leaves: that a line's command, and a
  secret in it, leaves in OCSF's raw data as it does today (O-7 is not settled here).
- 2 (the reading). One reader takes from a kept line only the keys the engine's own contract names, each in the
  engine's form. A key not read, or of another type, is never sent as empty, nought or a made-up value: it is
  left out and named among what was not read. A test holds the reader to the engine's contract.
- 3 (OCSF). One version is pinned, 1.3.0, raised only by a ruling. The engine's findings, a source's findings
  and holes are Detection Findings; other kinds are Base Events; as the engine's own ruled mapping says. The
  server's own findings are Detection Findings by their kind and order number. Where a line lacks what the class
  requires it is sent as a Base Event with its raw data whole and the gap named, never with a filler. A level
  not read is the standard's own Unknown; a time not read is the time of receipt, said as such. Said, and not
  measured: the class's required attributes are written from the standard as known here, not checked against the
  standard's own files or its validator in this task.
- 4 (CEF). The header names the product and its number, a class - the rule's id, else the kind - and a name that
  is the kind's own fixed words, never a text an agent chose. The header's and the extension's characters are
  escaped by the form's own rules; a control or a character outside ASCII in a value is replaced and counted.
  Fixed keys carry the time, the endpoint, the program and its number, the event's id, the summary, the
  techniques, what was not read, and the line's digest - CEF does not carry the whole line, and the digest finds
  it on the console. Each value and each line has a bound; what is cut is marked and counted.
- 5 (ATT&CK and levels). Techniques only as the endpoint's engine declared them, no name or tactic added;
  declared none and not read are told apart. Levels by one fixed table for both forms. The server's own
  findings: an alarm is medium, another is informational, until ruled otherwise.
- 6 (the administrators' record leaves). A third stream with a mark of its own, in the chosen form: each line's
  order, when, who, what, its digest and the digest before it - so that a break in what was received can be seen
  outside the console (T-7, T-9). Its chained line itself is not sent, as the server's findings' is not: it
  names the store's own number of the organisation; a case's export gives it. No pass of sending writes a record
  line. And a change of the output - its address, form, kind of destination, or turning it off - is first sent,
  as its own record line, to the destination before, by one bounded pass; then it takes effect. Where the old
  destination did not take it, an alarm of the server's says so and leaves by the new.
- 7 (destinations). The collector of today, taking the new forms; and one new kind: a receiver of an HTTPS POST,
  lines of JSON or of CEF. Its address is judged as today's, with a path of plain characters and no query, name-
  and-password or fragment: no credential is ever in an address. Its secret is sent in a header, sealed as the
  collector's token is, never shown again, never in a log, the record or words kept. Any answer of success moves
  the marks; a batch refused for its form is sent one by one and what is refused set aside, as today. TLS is
  checked against the system's store or the organisation's own authority (D-19); no check can be turned off.
  Syslog is not in this task: it gives no word that a line was taken.
- 8 (bounds, order, twice). The bounds of today, for each form after it is made. Three streams, each in its own
  order, merged by the server's time. At least once: every line in every form carries a key that stays the same
  - which stream and its order number - and the page says a receiver drops a line whose key it holds.
- 9 (a destination that does not take lines). As ADR-0011 rules, unchanged, for both kinds and every form:
  counted, said on the page, waits that grow, an alarm of the server's after the bound and another when well.
  What was not read and what was cut are said on the page as counts, never as a failure.
- 10 (one tenant). Each line is made from one tenant's rows in that tenant's own pass. No destination of the
  installation's, and nothing of the provider's own leaves by a customer's output. An operator sets an output
  only as the customer's administrator entered; those acts are in the customer's record and leave with it.
- 11 (the store's tenth form). The output's form, kind, path and the record's mark; moved to by the one command,
  which says the step.
- 12 (measured, and not). Measured here on SQLite and PostgreSQL with a stand-in receiver on the loopback over
  TLS: each form's own grammar by parsers of the standard library - every escape of CEF there and back, OCSF's
  fields and types by a table in the test, the record's links from what was received; each row of the mapping,
  read and not read. Not measured: a real Splunk (O-4); any other system's own parser; the standard's validator;
  syslog.

## Amendment A (the Table, 2026-12-08) - P6.2 reviewed: REDO, nine findings, one that must be fixed; ruled

The packet is docs/review/2026-12-08-P6.2.md; the builder's questions are
docs/review/2026-12-08-P6.2-questions.md. Ruled under D-17; each is the commander's to overrule. P6.2b fixes
what follows; its fixes are read with the next task's review. GitHub is not running (ADR-0015 D-0).

- A-1 (F-1, must: a secret in words kept). A destination's secret - the collector's token and the receiver's
  alike - is taken out of an answer before the answer is cut, and what is kept, shown or sent after the cut
  holds no part of it: an answer that ends in a beginning of the secret loses that end. The test has a receiver
  that says the secret back before the cut, at it and across it, and reads the page, the finding set aside, the
  answer kept for a change told, and what leaves by another destination.
- A-2 (F-2: nothing by the new settings before the change is told). While a change waits to be told, a trial is
  not sent: asking one is refused in words that say the change is being told. Nothing, a trial among it, goes by
  the new settings before. A test holds it.
- A-3 (F-3: a refusal that is the destination's). An answer of 415, and any answer of refusal other than 400,
  413 and 422, is the output's failure: no mark moves, nothing is set aside. And where a batch of more than one
  line is sent one by one and every line is refused, that too is the output's failure for the pass - a
  destination that takes no line at all is failing, not fed lines that are each at fault. One line alone that is
  refused is set aside as before. The test no longer takes 415 as a line's fault.
- A-4 (F-4: a secret goes only where it was given for; taken under D-17, the careful side). A change of the
  address - its name, port or path - of the kind of destination, or of the authority trusted is refused unless
  the secret is entered again in the same act; the words say why. This holds for the collector of ADR-0011 too.
  The secret held is never sent to a destination it was not entered for.
- A-5 (F-5: one reading of time). A line's time is read by the console's own one form (ADR-0016 A-2), in ASCII
  digits alone; any other is not read, in every form that leaves as on the page. A test holds the forms and the
  console to the same answer.
- A-6 (F-6: CEF's bounds and kinds of value). A value's bound holds after its escapes, and a cut never parts an
  escape. A key whose value is a whole number carries a whole number within the form's range or is left out and
  counted as not read - in CEF and in OCSF. The bound of a host's name is the form's dictionary's as known here,
  said as not checked.
- A-7 (F-7). The time a line is framed with at a collector is the same in every form: the line's own where it
  was read, the receipt's where not.
- A-8 (F-8, Q-1, Q-2, Q-11: words made true). README and the page say which forms carry the key and what the
  present form carries in its place; when a change takes effect, by what the code holds and no promise of a
  minute; that turning off is refused while a change waits; that the trial's answer is the one record line a
  person's ask writes (ADR-0011 A-5). A change of the authority trusted is told first as a change of address is;
  a new secret and a collector's own fields are not. The counts begin again at a change of form and say since
  when.
- A-9 (F-9: tests). The tests hold the thing itself: the three streams merged by receipt where the lines' own
  times are in another order; the bytes on the wire for the present form, through the making and the sending;
  A-1 and A-2; a receiver whose certificate is outside its trust refused; an answer of 3xx not followed; an
  answer of 5xx counted to failing; a moved tenth form the same as a fresh one. Every kind the engine's contract
  names has its CEF name by a test, and a kind not known is sent under a fixed name and counted: no kind can
  stop an output.
- A-10 (part two: the fixes of P6.1b). G-1: the test tries the separators, the soft hyphen and the old vowel
  separator among the blanks. G-2: the provider's fault is tested; a fault partway through the daily lines is
  said in words, and what was not written is written at the next reading. G-4: a silence whose heard-again falls
  inside the span ends there, whenever it was judged. G-5: a test from end to end with a rule, a program and a
  group named in the console's own fixed words. G-7: an end of the installer after the service was stopped and
  before the move began, or after the move ended well and before the start, starts the service again or says in
  words that it is stopped; tested. G-3, G-6: confirmed.
- A-11 (the builder's questions). Q-3 to Q-9: confirmed as built, with what A-2, A-3 and A-8 change. Q-10: kept;
  the engine's check is named publicly in a later task of the engine's (D-9).

## Amendment B (the Table, 2026-12-08) - P6.2b landed

- B-0 (what was read). The gate here, as root, both ways, at P6.2b's commit, as the builder ran it: 1507 passed
  (SQLite) and 1702 (PostgreSQL); the engine's own 4864 passed, 112 skipped. Nothing on GitHub: tried again at
  this commit, and its jobs were not started (ADR-0015 D-0). Not measured: a real Splunk (O-4); any other
  system's parser of OCSF or CEF; the standard's own files and validator; CEF's dictionary's own document;
  syslog; the installer's end with a real service stopped.
- B-1 (the fixes are read once more). P6.2b was not reviewed by itself. The next task's reviewer reads: the
  secret taken out before and after each cut; no trial while a change waits; which refusals are the
  destination's and the batch of which no line is taken; the secret asked again at a change of address, kind or
  trust; the one reading of time; CEF's bounds after its escapes and the whole numbers; a kind not known sent
  and counted; the daily lines after a fault; the installer's words at its ends.
- B-2 (the builder's questions of P6.2b). Q-1: a part of a secret that a destination says by itself in the
  middle of its words is not looked for: confirmed, and said in README as what is not held. Q-2 to Q-5, Q-7,
  Q-9: confirmed. Q-8: words and no start from the installer's end: confirmed, the more careful side. Q-6:
  whether a customer's line of the day was written is judged from that customer's own record, so a stop of the
  server loses nothing and no list is kept in the process; the next task makes it so if it is not.
