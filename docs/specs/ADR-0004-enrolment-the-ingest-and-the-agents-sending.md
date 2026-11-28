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

## Amendment A (the Table, 2026-11-28) - P1.3 reviewed (NEXT, seventeen findings): the rulings

The packet is docs/review/2026-11-28-P1.3.md. Read by the Table on a real loopback port before the review: an
endpoint enrolled with a token made in a browser, four lines of the engine's writer sent and shown, a second use
of the token refused, and a silence written by the timer after three beats of a real clock.

- A-1 (a right credential is never turned away for its address; finding 1, Q5). The credential is read first.
  The wait of a source is given only to a request whose credential is not right, and to an enrolment whose token
  is not good. The API's failures are counted under a key of their own, apart from the sign-in's: an endpoint's
  fault never slows a person's sign-in, nor the reverse.
- A-2 (a file that was never there; finding 2). The first look that finds no engine file says it as a gap, and
  `agent status` and every beat say it for as long as it lasts; the endpoint's page shows it. It is said once as
  a finding, and again when it changes.
- A-3 (a withdrawn credential stays answerable; findings 3, 10, Q4). A credential is a row of its own, by its
  own id. Withdrawn, it is answered as withdrawn for good, a name enrolled again or not; that answer is under
  the rate like any other, and a request bound before a withdrawal takes no line after it.
- A-4 (the agent's own files; finding 4, Q12). The agent refuses a home, a credential or a state file that is
  not its user's own or is open wider than 0700 and 0600 (measured on Linux; on Windows said as not measured). A
  temporary file is made new and alone. The server's address is judged at every load as at enrolment. The token
  can be given by `--token-file` or a named variable of the environment, so that it need not stand on a command
  line others can read.
- A-5 (one endpoint cannot spend the server; finding 5, Q10). A credential has at most two requests in the
  server at once, a tenant at most eight; past it the answer is a wait. The server's findings one endpoint may
  cause in an hour are bounded (100), and past the bound one line says how many more were not written; new runs
  of one endpoint in a day are bounded (1000). The Findings page says the count of the server's findings.
- A-6 (the timer says its own state; findings 6, 7). The app starts the timer at its own start. Each tenant's
  store keeps the time of the timer's last whole pass; Fleet and Findings say when it is older than two ticks.
  Where the server finds, at its start or between two passes, that silence was not judged for longer than two
  ticks - it was down, or its clock jumped - it writes that as a finding of its own for each tenant, with both
  times, and judges no silence for six minutes after: longer than an agent's longest wait.
- A-7 (the engine's file under the cursor; findings 8, 9, 17, Q9). The agent opens the file once for a pass and
  reads every batch from that open file. A count from the server beyond what this agent sent is a gap, and a new
  run begins. A run that arrives under a second endpoint of the tenant is a finding of the server's (the sign
  ADR-0002 A-7 left to this task). A gap found is said before the backlog is sent; the count of lines waiting is
  bounded and said as "more than" past its bound.
- A-8 (heard; Q3). Decision 3's "every request" reads: every request that is taken. One turned away for its rate
  writes nothing.
- A-9 (a line too long for a request; Q6, finding 15). The form is taken as built; the server refuses a stated
  size that a request could have carried.
- A-10 (making a token; Q8). It asks the administrator's own password again, as adding an account does (ADR-0003
  B-7): a token adds writers to the organisation.
- A-11 (smaller things; findings 11 to 14, 16). The tokens' list is paged, the good ones first. The agent says
  each fault in its own words (no credential, the engine's file unreadable, the server unreachable, a wait asked
  - whose seconds it keeps), and checks what the server bounds before it sends. An enrolment refused for a name
  already enrolled says the likely cause and what an administrator does. A token is judged by a read before any
  lock, at one cost for a tenant known or not. The tests the packet names.
- A-12 (seen by the Table in a browser). With three cards on the Endpoint page the first one's values were
  squeezed and cut. No value on a page is cut at 1280 wide or at a phone's width; a long name wraps whole.
- A-13 (taken as built, and recorded). Q1, Q2, Q11, Q13. Q7 with its effect said in the copy's own line: after a
  copy each agent sends its file again and each line is answered held.
