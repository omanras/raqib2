# HANDOFF - P16.4  (rules not the policy's: a state of its own, in one reading; ADR-0029 AR; 2027-01-02)

Task: build ADR-0029 Amendment AR, AR-1 to AR-6: an endpoint that says the rules in force are not its
policy's reads so - one state - on every page, in the list's filter and in the reading API.

Read first: docs/specs/ADR-0029-the-console-designed-anew.md (Amendment AR; N-1, V-4 and W-3 for where
it comes from); raqib2/server/web.py `policy_shown`, `policy_stands`, `places_counted`,
`policies_counted`, `group_says`, `fleet`; raqib2/server/store.py `not_the_policys` and `endpoints`
(its filter "behind"); raqib2/server/reading.py `endpoint_fields`; templates/parts.html (the list's row).

Scope: raqib2/server/web.py  raqib2/server/words.py  raqib2/server/store.py  raqib2/server/reading.py
       raqib2/server/templates/  tests/  docs/review/2027-01-02-P16.4-questions.md

In order:
1. Your paper's list: every reader of `policy_shown`'s state and of `policy_stands` - pages, counts,
   reports, exports, the API - and what each gives for such an endpoint before and after. Write it first.
2. AR-1, AR-2: the state, its words and mark, the pages. 3. AR-3: the store's filter and the list.
4. AR-4: the reading API. 5. AR-6: the tests, each shown red against what it holds.

Rules: no script; nothing fetched from outside; in raqib2/server/store.py only the read `endpoints` and
what AR-3 names change - no table, column, form or write; api.py is not touched; no address, method,
guard, right or field's name changes; a GET writes nothing; nothing exported changes by a byte unless
your paper names it (AR-5); rule 11; rule 4; no verdict of calm. No existing test weakened or removed
(one that held what AR changes is changed and named in your paper). No design answered locally. No
real name, host or address; no path of this machine. No exploit code or attack steps. Stop only
programs you started, by their id, and run one gate at a time. Not pushed.

Exit: write your paper first, with no count in it; then tools/gate.sh green both ways, PostgreSQL in
three parts (T-3), on the committed tree; the gate's results in the commit's body alone; T-2 for the
tests it names. ONE commit `landed: P16.4 ...` or `STOP: P16.4 ...`, the tree clean.
