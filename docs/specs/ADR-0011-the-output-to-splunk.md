# ADR-0011 - the output to Splunk

The Table, 2026-12-01. Decisions D-1, D-2, D-12, D-17, D-19, D-20; CLAUDE.md rules 4, 11; ADR-0002, ADR-0003,
ADR-0008 (A-5), ADR-0009. Open decisions O-4 and O-7 are not settled here; what they leave is said.

## Context

The founding order asks that what Raqib finds reach the place an organisation already watches. The roadmap's
first phase names Splunk's HTTP event collector, from the server. Since ADR-0009 the server keeps alarms and its
own findings and nothing else, so those are what there is to send.

Splunk is not run on the rig (O-4: its licence terms are the commander's to accept). So nothing here is measured
against a real Splunk: the collector's side is a stand of the tests' own, written from Splunk's published
protocol, and that is said wherever the output is offered.

What leaves the console leaves for a third party, and a line may hold a command line with a secret in it (O-7).
Under D-17 the careful way is taken: nothing is sent until an organisation's administrator turns the output on,
and the page says, before that, what leaves.

## Decisions

1. An organisation's own, set on its console (D-2, D-20). Each tenant has at most one output to a collector, set
by its administrator on a page of the console: the collector's address (https alone), its token, and, where
wanted, an index, a source and a source type; whether the console's trust is the system's store or a certificate
file's text given there; and on or off. Nothing of it needs a shell on the server. Each change is a line in the
tenant's record. A provider's operator sets it only while entered as that customer's administrator.

2. The token is a secret. Kept sealed by the server's key, as a second factor's key is (ADR-0008 A-5); never
shown again once set, never in a log, a record or an error; a console started without the server's key says that
the output cannot be set, and why.

3. What is sent. Each alarm line the server keeps and each finding of the server's own, once each, as one event
of the collector's form: its time the line's own, its host the endpoint's host name, and its body the line whole
with the endpoint's enrolled name, the kind, and - for a finding of the server's own - its words. Nothing of
another tenant. Lines the server only counted are not sent: it does not have them.

4. How it is sent. By the server's timer, never by the request that brought the line: taking a line from an
endpoint waits for nothing. For each tenant a mark is kept of how far the output has been sent; the timer sends
what lies past it in bounded batches and moves the mark only on the collector's own word of success. What is
sent is sent at least once: after a failure the same batch is sent again, and the page says that an event may
arrive twice.

5. A collector that does not answer is a finding (rule 4). A refusal, a fault of the connection, a certificate
not trusted, an answer that is not success: said on the page with its time and the collector's own words,
bounded; counted; and, past a bound of time, written as a finding of the server's own for that tenant, once, and
again when it is well. The waits between tries grow to a bound. Nothing is dropped: the store holds what waits.

6. The connection. TLS always, checked always: no setting turns the checking off. A redirect is not followed. A
time bound on every call. The address is judged when set: a name or an address, a port; no path of the caller's
but the collector's own.

7. A trial. The page sends one event marked as a trial when asked, and says the collector's answer.

8. Observe, do not act (D-1). The output tells; it changes nothing on any endpoint.

9. Tests. A stand for the collector, of the tests' own, over TLS: the token's header, the body's form, success;
each failure of decision 5; the mark and a batch sent again; a tenant's events never to another's collector; the
token sealed and never said; the timer's pass bounded. On every database the tests are given.

## Not in this ADR

The collector's acknowledgement of indexing; Splunk's own application and its pages; the common formats of other
products and plain webhooks (Phase 4); sending the lines the server only counted. Not measured against a real
Splunk (O-4).

## Amendment A (the Table, 2026-12-01) - P3.1 reviewed (REDO; twenty findings, one high)

The packet is docs/review/2026-12-01-P3.1.md. Ruled under D-17; each is the commander's to overrule.

- A-1 (no pass fails in silence, and no one event holds the rest; finding 1; Q6). Whatever ends a pass - any
  fault, not the collector's answers alone - is a failure of that tenant's output: counted, said on the page by
  its kind, its next try set, and a finding at the bound. A line that cannot be read as its form is sent as its
  text. An event the collector refuses for what it is - not for the token, the collector's state or the road -
  is sent alone to be sure, then set aside: a finding of its own names it and the collector's words, the mark
  passes it, and the event stays in the console's store. Decision 5's "nothing is dropped" stands: what the
  console keeps, it keeps.
- A-2 (one bound for a call; the trial waits on no page; finding 2). A call to a collector - finding its
  address, the connection, TLS, the sending, the whole answer - has one bound of time, held whatever the far
  side does. A trial is asked on the page and sent by the timer, as every event is; the page says its answer
  when it has come. No page and no taking of a line waits on a collector.
- A-3 (what leaves; finding 3). Decision 3's words are held to: lines that carry an alarm, breaks of a chain as
  what they are, and the server's own findings. A line of another kind that an older store holds whole is not
  sent. The page's words say exactly this.
- A-4 (where an address may point; finding 4; Q7). The connection is made from the console's server, and the
  page says so. An address that is the machine's own, unspecified or of the link alone is refused always, judged
  on what a name answers to at each sending, and the connection is made to the address that was judged. An
  address of a private network is taken in an installation of one organisation; in a provider's installation,
  only for a customer the provider's operator has allowed it for, on the master page, off until then.
- A-5 (the token's seal and the collector's words; findings 6, 7). The output's token is sealed under a name no
  account can have. Whatever of the token appears in a collector's words is taken out before they are kept or
  shown. A trial's line in the record says what happened.
- A-6 (when the finding is written; finding 8). When an output has been failing for fifteen minutes, at the
  timer's tick, whether or not a try falls then.
- A-7 (passes, marks and the copy; findings 9, 10, 11; Q1 to Q4). Passes at once are bounded, the longest
  waiting first; they end with the server's stop. A mark moves only where the address, the token and the marks
  are those the batch was read under. "From the beginning" is offered when the output is turned on, and what
  waits is not counted while it is off. Turning it off while it fails is said as that, not as well. A copy
  carries the output's settings and its sealed token and arrives with it off, its marks at now: two consoles
  never send the same events. The page says that a collector that is down is found when something waits to be
  sent.
- A-8 (the gate names the test; findings 5, 14). What the gate prints of a run that was not green begins with
  the thread that ran the test, then the others, within its bound; the engine's own run is kept the same way;
  the run itself has a bound of time. The address of the tests' database is not printed.
- A-9 (confirmed; Q5, Q8, Q9; findings 12, 13). As built.

## Amendment B (the Table, 2026-12-01) - P3.1b landed

- B-1 (P3.1b's questions). Confirmed as built: one address refused refuses the name; a customer's allowance is
  carried by a copy as it is; an output turned off while it fails is a finding that carries an alarm; a trial is
  sent while the output is off, since it is how an output is tried before it is turned on; the one bound's
  making; the order of passes; what the gate prints first.
- B-2 (the fixes are read once more). P3.1b and the Table's two fixes of tests were not reviewed again by
  themselves. The reviewer of the next task reads the sender's one bound, the judging of an address at each
  sending, the setting aside of an event, and the gate's printing.

## Amendment C (the Table, 2026-12-01) - the fixes of P3.1b, read with P3.2's review (B-2); ruled

The packet is docs/review/2026-12-01-P3.2.md, its part two. By reading, the sender's one bound, the judging of
an address at each sending, the setting aside and the gate's printing are as Amendment A asked, with eight
findings, two medium. P3.2b fixes what follows.

- C-1 (G-1: a finding of the output's own). A finding that speaks of the output - an event set aside, the output
  failing or well again - is never itself sent by that output. The events set aside in one pass make one
  finding, with their count and the first of them named.
- C-2 (G-2, G-4: whose an address is). Refused always, beside loopback: an address the server's own system
  answers for (the address the system would send from to reach it is that address itself), and all of 0.0.0.0/8.
  An IPv6 address that carries an IPv4 one - mapped, compatible, 6to4, Teredo, and the well-known prefix of
  NAT64 - is judged as itself and as the address it carries, and both must pass. No default takes a private
  network's address: a caller that does not say is refused.
- C-3 (G-3: the Windows script's empty folder). The listing must name its own file, and the listing command's
  failure ends the script; so that a listing that listed nothing refuses.
- C-4 (G-5: one event's fault). The collector's codes that speak of one event's form - a blank event, its
  indexed fields - and a refusal for size of one event sent alone set that event aside, as Amendment A-1 does
  for the others. Not measured against a real collector (O-4).
- C-5 (G-8: the handshake). The one bound holds through the TLS handshake: the socket is within the watchdog's
  reach before the handshake begins. Held by a test of a peer that answers slowly within it.
- C-6 (G-6, G-7: the gate). The gate masks the database's host and name where they stand alone, as it masks the
  whole string. Said and not closed: on Windows the run's bound may wait on what a test's child still holds (not
  measured); a test's thread deeper than the dump's hundred frames is not put first.
