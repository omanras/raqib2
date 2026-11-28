# ADR-0004 - enrolment, the ingest and the agent's sending

The Table, 2026-11-28. Decisions D-2, D-4, D-10; CLAUDE.md rules 4, 5 and 11; ADR-0002 A-1; ADR-0003.

## Context

0.2.0 holds a store and a console, and nothing sends them a line. This ADR rules how an endpoint joins an
organisation, how its engine's lines reach the store, how the server says that an endpoint fell silent, and the
part of the agent that sends. The agent never judges for the server and never waits for it (rule 5).

## Decisions

1. The wire. HTTPS and JSON under /api/v1/, served by the console's own app. The endpoint's side is the standard
library alone. The agent sends only to an https address whose certificate it verifies - by the system's own
store, or by `--ca FILE` - and takes plain http for a loopback address alone. A request of the API carries no
cookie and is outside the forged-post guard; it is bound to its tenant by the endpoint's credential alone, in
one function, as a page is by its session. Every answer is JSON with a word of its own; a credential not known
and one not right get the same answer, slowed by source as sign-in is.

2. Enrolment. An administrator makes an enrolment token on a new page, Enrolment: a random value shown once and
kept as its digest, with an end (24 hours unless said, 30 days at most) and a number of uses (1 unless said,
1000 at most). Tokens are listed with what is left of each and can be withdrawn; each making and withdrawing is
in the record. The token carries its tenant's id before its random part, so the server binds it with no question
of the installation. `raqib2 agent enrol --server URL --token TOKEN [--name NAME] [--ca FILE]` gives the token,
a name (the machine's own unless said), the system and the engine's version; the server makes the endpoint and
answers once with its credential (tenant, endpoint, random; the digest kept). The agent keeps it in a file of
its own that others cannot read (mode 0600; on Windows the file's protection is said as not measured). A name
already enrolled is refused until an administrator withdraws that endpoint's credential on its page - an act in
the record.

3. The ingest. `POST /api/v1/lines`: a run's id and its lines, as bytes in base64, in order from the cursor. A
body is bounded (500 lines, one mebibyte); past it the answer says so and the agent sends less. The server gives
the lines to the store's take in order, under A-1's one writer, and answers for each - taken, held with its
reason, or a conflict to ask again - and with the count it now holds for that run. The agent's cursor follows
the server's word, never its own count. Every request of an endpoint writes that it was heard.

4. The beat. `POST /api/v1/beat`: the beat in seconds (10 to 3600; 60 unless said), the engine, the policy, what
the endpoint cannot see, how many lines wait, and any gap the agent found in the engine's file under its cursor
(cut short, replaced, gone). A gap is a finding with its own line (rule 4).

5. Silence, as a finding. On a timer of the server's (30 seconds; one clock function) each tenant's endpoints
newly silent get one line of the server's own - which endpoint, last heard, its beat - once for each silence,
and one more when it is heard again. These lines are kept apart from the endpoint's own chains, in a table of
the server's findings, and the Findings page shows both. The walk over tenants that this needs is one named
method of the installation's list, run by the server's timer alone, never by a page (D-10: tenant by tenant, no
query across tenants).

6. The agent's sending. `raqib2 agent run [--once]` reads the engine's own event file from a cursor (the file,
the place in it, the run) kept in the agent's state file, sends in batches and beats. The engine's file is the
queue: when the server cannot be reached the agent holds no more than a batch in memory and asks again after a
wait that grows to five minutes, with a random part. `raqib2 agent status` says, from the state file alone:
enrolled to which server and as what name, last sent, the server's last answer, lines waiting, the last fault. A
credential withdrawn is said as "not enrolled any more". The agent does not start the engine: running both as
services is the packages' task.

7. Bounds. A request past an endpoint's rate (20 a second) is answered with a wait to keep. Every length that
arrives is bounded before it is read whole.

8. Tests. In process: the agent's sender is given a transport that calls the app; no real port. End to end:
enrol, send lines the engine's own writer wrote, see them on the Endpoint page; a line changed on the way shows
a break; an endpoint that stops is a silence finding by the replaced clock, and heard again after; an endpoint
of one tenant can neither write to nor learn of another; the walk's test extended. A look on a real loopback
port is the Table's, by hand.

## Not in this task

A key of the endpoint's own instead of a secret it bears over TLS; the policy's way down to the endpoint;
protected paths; the status app; the packages and the services; the measure of the credential file's protection
on Windows; the provider's operator (D-10).
