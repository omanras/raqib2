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
