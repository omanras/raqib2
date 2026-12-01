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
