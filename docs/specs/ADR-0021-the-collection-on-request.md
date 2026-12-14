# ADR-0021 - investigation, third: the collection on request

The Table, 2026-12-14, from a read-only designer's draft. Decisions D-1, D-2, D-6, D-9, D-10, D-12, D-17, D-20,
D-21; open O-6, O-7, O-11; CLAUDE.md rules 3 to 8, 10, 11; docs/ROADMAP.md Phase 3 ("the collection on
request"); docs/THREAT_MODEL.md T-4, T-5, T-6, T-7, T-8, T-11, T-13, T-16; ADR-0004, ADR-0005, ADR-0009,
ADR-0010, ADR-0012, ADR-0015, ADR-0016, ADR-0017, ADR-0019, ADR-0020.

## Status

Accepted by the Table under D-17; every decision is the commander's to overrule. Decision 2 (D-12's exception)
and decision 9 (the person told, O-6) are named as his first. Built as P8.1.

## Context

D-12 keeps on the server the alarms alone; the quiet lines - a tree, a note, the watch's own lines, the engine's
heartbeat - travel as their digests, are counted and chained, and stay on the endpoint "to be collected on
request" (ADR-0009 decision 4, A-4). Phase 3 has its timeline, search, case and export (ADR-0016, ADR-0017);
this is its last piece: an investigator asks one endpoint for the lines it kept over a bounded span, for one
open case, and they are held inside that case and leave with its export.

## Measured before ruling (read in the code; nothing run)

- What the endpoint keeps. The engine's one events file, `events.jsonl` under the watch's home
  (engine/raqib/eventlog.py, `EventLog.say`: opened "a+b", appended, flushed). Nothing in eventlog.py bounds,
  turns over or ages it: it holds every line since it was made, across the engine's runs, until it is replaced,
  cut short or removed (only the record of rounds is bounded: engine change 1, host.py `--record-most`). So "how
  long an endpoint keeps" is today "since the file's first line", without a bound on its size.
- What the agent holds. Nothing of the lines but a cursor (raqib2/agent.py `Agent.begin`, `Agent.open`: the
  file, device, number, place, count, a digest of the first 4096 bytes, the agent's run id). An agent's run
  begins at the file's first line (server/proof.py says so); a place in a run is a line number of that file.
  Gaps (`cut short`, `replaced`, `gone`, `ahead`) are said in the beat (`Agent.gap`, `send_beat`) and kept by
  the server as findings with the server's time (api.py `Api.beat` -> `store.gap_add`).
- What the server keeps of a quiet line. Nothing but the run's count (RUNS) and its fold (RUN_VALUES.chain,
  store.py `chain_value`: sha256 of "before digest"), and the head of the engine's run (CHAINS). It keeps no
  time of receipt for a line it only counted, and no fold at any count but the last.
- How an endpoint learns of anything. Only in an answer: `Api.beat` answers `policy` (a word) to a beat that
  says `takes: true`; the agent keeps it (`Agent.send_beat`: `self.answered`) and the service then asks `POST
  /api/v1/policy` (api.py `policy_of`). A beat's unknown keys are not refused: `beat` reads named keys alone, so
  an older server passes over a key it does not know.
- Who could be told. Only the endpoint's service has a road to the person (raqib2/notice.py: the socket or the
  pipe, a fixed list of two requests, `state` and `notices N`). `raqib2 agent run` alone has none.
- What a line holds (engine/raqib/event.py `KEYS`, `PARTS`). No command line field: a summary (free text the
  engine makes), a subject (tree, pid, image, started, agent, path), evidence by citation (never the cited
  text), a hole's detail, a protected place by its label (T-15). The capture hooks mask a secret inside a path
  and keep a secret-looking command head as unknown (engine/raqib/hooks/common.py `redact`, the head's judge);
  whether every `subject.path` and every note's summary pass through that masking was not read: said as not
  read. A path may name a person's home folder, so a user's name.
- The case. CASES and CASE_ITEMS (store.py; version 11) hold references to kept rows by seq; CASE_BYTES_MOST is
  48 MiB, an archive 64 MiB (server/case.py ARCHIVE_MOST). Export: case.py `made`; the verifier raqib2/verify.py
  proves a run's fold only from a whole file given by hand (`proof.against` reads from the file's start).
- Guarded acts and roles: web.py `Console.guarded` (the password again, the code where on), `CAN` (`case_set`,
  `case_export`: administrator and analyst). The store moves only by `raqib2 server upgrade-store` (store.py
  `move`, STEPS; ADR-0017 A-1, B-3). A copy carries each table by store.ORDER (server/copy.py).
- Not measured: anything on a machine; the time to find a place in a large file; the cost of decision 6's marks
  on the taking-in; Windows in any part (GitHub's runners are not running: ADR-0015 D-0).

## Decisions

- 1 (what a collection is). One request, of one endpoint of the asker's own tenant, for one open case, for the
  lines of the engine's events file over one span. It reads that one file, which the agent already reads, and
  nothing else: never a path the server names, never another file, the inventory, memory or a process (T-8).
  Nothing on the endpoint is stopped, changed, run or isolated (D-1, rule 6). After it, a case holds a
  collection: its request, its state, the lines given, and what was not given, each in words.
- 2 (D-12's exception, bound to a case). Collected lines are a stated exception to D-12, taken under D-17 and
  the commander's to overrule. They live only inside their case, under the tenant, in a table of their own -
  never in EVENTS. So by construction the timeline, the fleet's search, the reports, the output (ADR-0011,
  ADR-0019) and the reading API (ADR-0020 decision 6) never read them: none of those reads that table, and a
  test holds it. The reading API's "cases" kind gives a collection's number, state and counts, never a line.
  They go when the case's data goes: retention is not built (ADR-0016 decision 8); until it is, they stay.
- 3 (who asks; a guarded act). An administrator alone, by a guarded act: the password again, and the code where
  the second factor is on. An analyst, an auditor, a reading token and a provider's operator not entered as the
  customer's administrator ask none. Asked from the case's page: the endpoint by its name, the span, and a
  reason in words (8 to 500 characters, the controls and reordering characters refused as a note refuses them,
  ADR-0017 A-6). What an analyst loses: they work the case but must ask an administrator to collect.
- 4 (the record first). The asking writes, in one transaction, the request's row and one line of the tenant's
  administrators' record: who, the case's number, the endpoint, the span, the bounds, and the reason's SHA-256
  and length. The reason's text is kept in the case as a note added by the act, never changed. Nothing reaches
  the endpoint before that transaction commits; where the line cannot be written, the asking is refused.
  Withdrawing a waiting request (the asker or an administrator, not guarded: it weakens nothing), the request's
  end, and its answer each write one line: counts and digests, never a line's content.
- 5 (the bounds; chosen, not measured). The span: at most 24 hours, ending no later than the asking, beginning
  no earlier than 30 days before it. One collection: at most 20,000 lines and 8 MiB of lines; at most 100,000
  digests after them for its proof (decision 7). A case: collected bytes and kept lines' bytes together within
  CASE_BYTES_MOST, at most 20 collections. Waiting: one in hand and one more per endpoint; 20 per tenant; 50
  asked per tenant in any 24 hours by the server's clock. An endpoint that has not begun to answer within 72
  hours is ended as not answered; one that began has one hour from its first part to its last. Each part as a
  batch of lines: 500 lines, 1 MiB. Every number is named once in the code, read by README's table by a test.
- 6 (where a span falls; marks). The server's twelfth form keeps, for each agent's run, a mark at every 4096th
  line it counts and at the first line it counts in each clock hour: (count, fold, server's time). A mark is a
  value, not a line, as a run's count is: no line's content is kept by it. At the asking, the server takes for
  the endpoint's present run a snapshot - its count and fold - and turns the span, by the server's time, into
  places of that run between two marks. Where no mark reaches (lines counted before the twelfth form), the
  places are chosen by the endpoint from each line's own `time`, and the collection says "chosen by the
  endpoint's clock". Lines the server had not yet counted at the asking (a backlog) are given after the others
  when their own time falls in the span, and said apart as "not counted when asked".
- 7 (what proves the lines). The agent gives, with the lines, the fold of its run before the first line given
  (its own word), and the digests of the lines after the last one given, up to the mark or snapshot the request
  names. The console folds from that value through the lines and the digests; equal to the server's value at
  that mark: "proved - these are the lines the server counted at these places"; not equal: "does not agree"; no
  mark or snapshot within the bound of digests: "not proved". The fold is a chain of SHA-256, so a value given
  before cannot be made to fit lines that were not counted. Inside the lines, the engine's own `prev` is checked
  line by line, and each alarm line the server holds whole of that run in the places given must be among them,
  byte for byte. The archive holds the value before, the digests after and the mark, so the verifier can fold
  offline.
- 8 (what it does not prove; residual, said on the page and in the archive). It proves the lines are those the
  endpoint sent when they were counted - not that they are true. An endpoint held by the one investigated, when
  the lines were written, gives a rightly chained record of what it liked (T-5). One held at the collection can
  refuse, say the file gone, or give lines not yet counted that prove nothing - each said as such, never agreed.
  A server that is taken can write any mark (T-9). The proof rests on SHA-256 and on a store not changed.
- 9 (the person is told; O-6's careful side). When the service begins to give a collection it tells, through the
  road of ADR-0015 decision 4, unchanged in its two requests: (a) the state's answer carries, to anyone who
  asks, for 30 days, one fixed line: that the organisation collected this machine's watcher's lines, for which
  span, when asked, how many lines were given; (b) each person the service answers gets a notice of the same. It
  is not told: the case, the reason, who asked. The reason and the case may name another person or a suspicion;
  the asker's name invites pressure on them; the span and the fact are what a person needs to know that their
  machine was read. A policy that shows no notices (ADR-0015 decision 2) does not silence it: a collection is an
  act of the organisation on the machine, not a finding, and is always told, as a protection lifted is.
  Silencing it would be O-6's question, the commander's. Told before the lines leave, not after.
- 10 (only an agent that can tell may give). A beat says `collects: 1` only from the endpoint's service, whose
  road to the person stands; `raqib2 agent run` alone never says it and is never asked. A request is answered in
  the beat's answer (`collect`: its id, the run, the places or the span, the mark, the bounds, its end) to such
  a beat alone; the agent takes the smaller of each bound and its own, and refuses whole, in a fixed word, a
  request not of its form. It holds in its state only the request's id and the part it reached, so a restart
  goes on or ends it, said.
- 11 (the road; no new port). The endpoint opens no listening port and calls no new destination. It learns of a
  request in the answer to its beat, and gives in `POST /api/v1/collected` on the same server, the same wire and
  the same credential as its lines (a new route, as `/api/v1/policy` was). A pass sends its lines first and then
  one part of a collection at most, within the pass's bound (service.py PASS_MOST): a collection never holds
  back the lines. The capture path makes no call (rule 5): the engine only writes its file, as now.
- 12 (one tenant; once). The route is bound by `Api.bind`, the endpoint's credential alone. A part is taken only
  where its id is a request of that tenant, made for that endpoint, in hand, before its end, its part number the
  next, and its last part once. Anything else - an id not held, another endpoint's, ended, a part twice, a part
  out of order - gets one answer, the same words and the same reads, and is a finding of the server's own for
  that endpoint (an answer to no request of it), bounded at 100 an hour per endpoint, past which one line counts
  the rest. No error names a tenant, an id or a value sent; no log line holds a line's bytes (rule 11).
- 13 (silence is an alarm: the fixed words). A collection ends with one state - given whole, given in part, not
  given - and with each of these as a value of its own, never empty and never "nothing happened": the span older
  than the file holds (its first line's time said); a gap inside the span (the server's own gap findings of the
  endpoint whose time falls in it, and the engine's holes among the lines); a silence inside the span (no engine
  heartbeat for longer than two of its beats, judged from the lines given); a line whose `prev` does not follow;
  a fold that does not agree; a cut at a bound, naming it; not counted when asked; chosen by the endpoint's
  clock; the run asked is not the run the agent reads now; the file not there or not readable; refused by the
  agent, with its word; withdrawn; the case closed; not answered by its end; the endpoint's agent does not take
  collections. An empty span given whole says "no line in the span, and these were seen around it" - the lines
  either side's times.
- 14 (old and new). An agent older than this number never says `collects`: the asking says so at once, writes
  its line, and nothing waits. An agent that stops saying it ends its waiting requests with that word. A new
  agent with an older server says `collects` and is never asked: an older server passes over the key it does not
  know (`Api.beat`, as read above). A new server on an older store refuses to run, as now (ADR-0017 A-1).
- 15 (the store's twelfth form). Moved to by `raqib2 server upgrade-store` alone, saying its step: the tables of
  collections (tenant, case, number, id, endpoint, asker, asked, span, bounds, snapshot, state, the words of
  what was not given, parts, lines, bytes, proof), of collected lines (tenant, case, collection, place, bytes,
  digest, the engine's time, kind), of runs' marks, and the column of what an endpoint said of collections.
  Keyed tenant first; no read joins tenants (D-2, D-10). Marks begin at the move: what was counted before has
  none.
- 16 (what a copy carries). Collections, their lines and the marks, whole: they are a case's evidence. A request
  still waiting is carried as ended by the copy, not answered, so that two stores never take one answer.
- 17 (the export). The archive gains, under its manifest of SHA-256: each collection's request and words
  (collections.jsonl), each line given exactly as given (collected/N/PLACE.line), the value before, the digests
  after and the mark (collected/N/proof.jsonl). ABOUT says decisions 7 and 8 in words, and that collected lines
  are the endpoint's word, may hold paths that name people and secrets the engine did not mask (O-7). The
  verifier folds each collection offline and says proved, does not agree, or not proved, by the same words.
- 18 (secrets; O-7 open, the careful side). Nothing is masked on the endpoint: a masked line would not fold, and
  O-7's way is not ruled. The console shows a collected line as text, escaped, never followed or rendered, only
  on its case's page, paged at 200, to the roles that read the case. The export carries lines whole and says so
  (decision 17). No log, error, record line or finding holds a line's bytes or its words: counts, places and
  digests alone. The output never carries them (decision 2).
- 19 (Windows). The same code where the code is the same: agent.py and service.py run on both; the road to the
  person is the pipe there (ADR-0015 decision 4). Nothing of it is measured on Windows: GitHub's runners are not
  running (ADR-0015 D-0), and it is said so in README and in the changelog.

## Not in this task

Any response action; a live shell; any file of the endpoint's disk but the engine's events file; the inventory
(T-16 and T-8 are amended with this ADR: a collection takes no process list and no connection); memory; a
standing stream of every line; collection across many endpoints in one act; a collection by a
reading token; a model's summary of a case; a bound on, or the turning over of, the engine's events file on the
endpoint (an engine task of its own, rule 9); retention on the server (ADR-0016 decision 8); masking (O-7);
signing each request (O-11): a proxy that ends TLS reads collected lines as it reads alarms.

## Measured and not measured

To be measured here, on SQLite and PostgreSQL, in process (the agent given a transport that calls the app): the
whole road - asked, recorded, answered in the beat, given in parts, held, proved, exported, verified; every
refusal and every word of decision 13; two tenants alike. On Linux as root, a service and its socket: the state
line and the notice told before the first part leaves. The times: finding a place in a file of a million lines;
the marks' cost on the taking-in; an export at a case's bound with collections. Not measured, and said: any of
it on Windows (GitHub is not running); a real machine with a person at it; a file of many days; a fleet asking
at its bounds; a proxy before the console.

## For the builder

Files likely touched: raqib2/agent.py (the beat's `collects`, the request read and judged, the parts, the fold
before and the digests after); raqib2/service.py (says `collects`, tells first, one part a pass);
raqib2/notice.py (the state's fixed line, the notice); raqib2/server/api.py (`collect` in the beat's answer,
`/api/v1/collected`); raqib2/server/store.py (twelfth form, marks in `take_run`, collections, collected lines,
case bounds); raqib2/server/web.py (CAN `collect_ask`, the guarded act, the case page); raqib2/server/case.py
and raqib2/verify.py (the archive's new files and the fold); raqib2/server/copy.py; raqib2/server/words.py;
raqib2/cli.py (the step's words); templates; README.md; tests/test_collect_*.py.

The tests' claims (each can go red):
- An analyst, an auditor, a reading token and an operator not entered as administrator cannot ask; a wrong
  password or code asks nothing and writes no request.
- The record's line exists before the endpoint's beat can carry the request; a record that cannot be written
  refuses the asking and nothing reaches the endpoint.
- A span past 24 hours, ending after the asking, or beginning more than 30 days before it, is refused in words.
- The 3rd waiting of an endpoint, the 21st of a tenant and the 51st in 24 hours are refused, nothing written.
- A beat without `collects` is never answered `collect`; `agent run` alone never says `collects`.
- The state's line and the notice exist before the first part is sent; a policy of no notices does not remove
  them; neither holds the case, the reason or the asker.
- An id of another tenant, of another endpoint, ended, a part twice or out of order: one answer, same reads, a
  finding, no row written but the finding; the 101st in an hour is counted by one line.
- No table read by the timeline, the search, the reports, the output or the reading API holds a collected line:
  each of those reads is byte-equal before and after a collection is held.
- No log line, record line, error or finding holds a collected line's bytes (a marked line looked for).
- A collection whose lines were counted folds to the mark: proved; one line changed: does not agree; the value
  before changed alone: does not agree; no mark within the digests' bound: not proved.
- A line not counted when asked is said so and never proved.
- A span before the file's first line, a gap finding inside the span and a stretch with no heartbeat are each
  said in their own words; an empty span says what was seen around it.
- A collection at its line, byte or case bound is cut and says which bound; never cut in silence.
- A request not begun within 72 hours ends not answered by the server's timer; a case closed ends its waiting.
- An older agent: the asking says it does not take collections; an older server answering a new agent's beat
  never makes it give.
- The twelfth form moved from the eleventh equals one made fresh; the step says it; the server refuses an older
  store; a copy carries collections and marks, and a waiting request as ended.
- An archive with a collection: every new file in the manifest; the verifier folds it as the console did, and
  says not proved where the console did.
- README's table of bounds equals the code's one list.

## Ruled on the draft's open choices (the Table, under D-17)

- Who asks: an administrator alone (decision 3). An analyst works the case and asks an administrator.
- No second administrator's approval: an organisation of one administrator must be able to collect; the guarded
  act, the record's line and the telling of the person stand in its place. Said in README.
- The reason: its digest and length in the record, its text in the case (decision 4): the record leaves by the
  output, and a reason may name a person.
- The person is told before the lines leave: the fact, the span, the count; not the case, the reason or the
  asker (decision 9). No policy silences it.
- Marks of a run's fold are kept (decision 6): the span by the server's time and a short proof.
- A collection's bytes count within the case's own bound (decision 5); the archive's bound is not raised.
- The export carries the lines whole and says so (decisions 17, 18); a masked rendering waits for O-7.
- The bounds of decision 5 as drafted: chosen, not measured, the narrow side.

## Amendment A (the Table, 2026-12-14) - P8.1 reviewed: REDO, six findings that must be fixed; ruled

The packet is docs/review/2026-12-14-P8.1.md; the builder's questions are
docs/review/2026-12-14-P8.1-questions.md. P8.1 landed as 4f58894: the gate green both ways (1569 on SQLite, 1811
on PostgreSQL); GitHub is not running (ADR-0015 D-0). Ruled under D-17; each is the commander's to overrule.
P8.1b fixes what follows; its fixes are read with the next task's review. The twelfth form is changed in place
where a ruling needs it: P8.1 was never merged or given a number, so no store of it exists outside the tests.

- A-1 (F-1, must: the endpoint holds the bounds itself). The agent holds its own copy of decision 5's bounds for
  a collection - the span, the lines, the bytes, the digests - and takes the smaller of each and what the server
  says. A span past 24 hours, or beginning more than 30 days before the asking, is refused whole in the fixed
  word. A server that is taken can ask no more than an honest one. Tests hold each.
- A-2 (F-2, must: whole means whole). Where the server holds the places, `given whole` is said only where the
  first place given is the first place asked and the lines given are every place of the span. Anything less is
  `given in part`, with a word of its own naming the places given as digests alone or not given. `empty` is said
  only where the server's own places or the clock say so. Where the server holds a mark at the first place, the
  endpoint's value before is checked against it. The test that held the old behaviour is changed to hold this.
- A-3 (F-3, must; G-2). A collection's proof not yet judged has a word of its own in the reading API and in
  README's table; a test reads `cases` and a case by its number with a collection waiting and in hand. Every
  seated answer of the reading API is counted, whatever the fault that ended it (ADR-0020 A-10).
- A-4 (F-4, F-19, must; Q-7: the held alarm lines). Each line the server keeps whole holds its run and its place
  from the taking-in on; the check that the held alarm lines are among those given goes by run and place, the
  line that made the upper mark among them. Wherever the check was not made - no upper mark yet, places chosen
  by the clock, a cut, digests in place of lines, a line kept before its place was - a word of its own says so
  and why. The proof never stands on a check not made.
- A-5 (F-5, must: no cut in silence at the endpoint). A part that is full goes on in the next part. Each stop at
  a bound - of the part, the collection, the agent's own - sends the cut word naming that bound, the lines not
  counted when asked among them. A line too long to read is said by its place and counted.
- A-6 (F-6, must). No heartbeat within two beats of either edge of the span, or none in it at all, is the
  silence word, as a silence between two heartbeats is.
- A-7 (F-7: told, lastingly, first). That the person was told is written to the agent's state file before the
  first part is sent. After a restart the telling is made again where the road stands, and a part goes only
  after it.
- A-8 (F-8, F-9: a collection never holds back the lines). The fold from the file's start is bounded in each
  pass and goes on in the next, from the state kept. A part's failure is never the lines' failure: the lines'
  sending and its backing off do not hear of it. A part refused with 400 ends the collection at the agent, said;
  any other failure is tried again at a later pass, five times at most, then ended and said.
- A-9 (F-10, F-11, F-12, F-13, F-22; Q-6: the one answer and its finding). The agent follows the next part's
  number as the server says it; a repeat of the last part taken, the same bytes, is answered as taken and writes
  nothing. A part of this endpoint's own collection that ended at the server is a finding without an alarm; an
  id not held or another endpoint's is one with an alarm. Places not counted when asked come after the last one
  taken, or the part is refused with the one answer and its finding. A part with no line and no digest that is
  not an end is refused the same. An end that gives nothing and says nothing has a word of its own. What was
  counted past the hour's bound is said by the timer, without waiting for another.
- A-10 (F-14: one rule of proof). The console and the verifier judge a collection's proof by one function of the
  code: a collection stopped - withdrawn, not answered, its case closed, ended by a copy - is `not proved` in
  both, and a test gives both each end.
- A-11 (F-15, F-20: the cost on every endpoint). A beat reads first; it writes, and takes the tenant's lock,
  only where what the endpoint says of collections changed or a collection is in hand. A line counted costs no
  read more for its mark than the run's row already read: the last mark is kept with the run. Both are measured
  again on both databases and said. The marks are kept until retention is ruled (ADR-0016 decision 8); README
  says so.
- A-12 (F-16; Q-5: a blink is not a refusal). A beat without `collects`, from an endpoint that said it before,
  ends nothing at once. What waits is ended with a word of its own - the endpoint stopped taking collections -
  only after 24 hours without one beat that says it; a service's stop and a moment's road failure end nothing.
  An agent that never said it is answered at the asking, as built.
- A-13 (F-17). On the page a backslash in a collected line is itself escaped: text that looks like an escape is
  never read as the byte.
- A-14 (F-18; Q-8: a case that can always leave). A collection's lines are one file of the archive and its proof
  another, each under the manifest. The asking is refused, in words, where the case's bytes held, with the most
  that this collection and the others not yet ended may bring - lines and proof - would pass the case's bound or
  the archive's; a collection ended counts what it holds, its proof with it. A test makes a case at its bounds
  with twenty collections and exports it.
- A-15 (F-21, F-23, F-24, F-25). A collection ended by a copy has its line in the record of the store the copy
  is put into. A line's digest is of its bytes, never of text read from them, in the agent, the server and the
  verifier alike. The person gets one notice for a collection, not one for each part; what the status keeps of
  them is bounded. No test writes a file in the repository's root.
- A-16 (the tests). Tests that can go red for: an operator not entered as administrator, a wrong code of the
  second factor and a reading token asking; nothing written at the 3rd, the 21st and the 51st (the tables equal
  before and after); no line's bytes in a finding's detail, an answer of error, the agent's state or the
  service's log; `not proved` by the agent's own bound of digests; the agent's own cuts and the backlog's; the
  one answer by the same reads, counted; a waiting request copied as ended; the reading API's own answers equal
  before and after a collection is held.
- A-17 (part two: the fixes of P7.1b). G-1 (must): a wrong try of a held id is counted whatever the source's
  wait, but its writes are bounded for an id in an hour - counted in the process, written at the first, at the
  bound with its finding, and by the timer at the hour's end - and take no lock of the tenant's row; the taking-
  in beside a flood of wrong tries is measured and said; what a restart loses of an hour's count is said in
  README. G-3: the secret as given and with its escapes are both taken out, by a test of both together. G-4: no
  count is lost at an hour's edge or a token's end: counts that land on an hour already said are said by the
  timer in a line of their own. G-5: README says the body is read before the token is judged, and that nothing
  bounds how many are read at once but the server's own bound. The lock of ADR-0020 A-3 is held by a test of
  tries at the same time.
- A-18 (the builder's questions). Q-1 to Q-3, Q-9 to Q-14, Q-16: confirmed as built, with what A-2, A-7, A-9 and
  A-15 change. Q-4: confirmed with A-2. Q-5: A-12. Q-6: A-9. Q-7: A-4. Q-8: A-14. Q-15: A-16.

## Amendment B (the Table, 2026-12-14) - P8.1b landed

- B-0 (what was read). P8.1b landed as c6c5ec3: the gate green both ways (1593 on SQLite, 1854 on PostgreSQL;
  the engine's own 4864 passed, 112 skipped). GitHub still starts no job (ADR-0015 D-0): its reading of this
  branch waits, and nothing of the collection is measured on Windows or on a machine with a person at it.
- B-1 (what the next reviewer reads of P8.1b). The agent's own bounds of a collection and its span; whole
  meaning every place given as a line, and the words for less; the value before against a held mark; the held
  alarm lines checked by run and place and the word where the check was not made, shown wherever the proof's
  word is shown; no cut in silence at the endpoint; a silence at the span's edges; told written before the first
  part; the fold bounded in a pass and a part's failure never the lines'; a repeat of a part taken, the strays
  and their alarms; one function of proof for console and verifier; the beat that reads first; a blink that ends
  nothing; a case that can always leave; and of P7.1b, a held id's wrong tries counted in the process with
  bounded writes, both forms of a secret taken out, counts at an hour's edge.
- B-2 (the builder's questions). Q-1: confirmed - where no place was given as a line the collection is `not
  given`, with the word that names the places given as digests alone. Q-2: confirmed, on one condition the next
  reviewer checks: the word that the alarm lines were not checked stands beside the proof's word on the page, in
  the archive, in the verifier's answer and in the reading API, never apart from it. Q-3: one second of leeway
  on the asking's time, confirmed. Q-4: confirmed. Q-5: confirmed - an id the agent ended is ended at the server
  by its timer; no end part is added. Q-6: confirmed - the state's line stands before every part, the notice
  once for a collection. Q-7: 128 bytes a row of proof, chosen, confirmed. Q-8 to Q-10: confirmed; what README
  says of the flood measure - one process, not other machines - stands.
