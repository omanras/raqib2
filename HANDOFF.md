# HANDOFF - P3.2  the policy on the server: groups, rules, the console's settings  (ADR-0012; 2026-12-01)

Task: build the server's side of docs/specs/ADR-0012-the-policy-rules-and-settings-from-the-console.md:
its decisions 1 to 6, the server's half of 7, and 10. Read it first, then ADR-0002 (the store),
ADR-0003 and ADR-0008 (the console, guarded acts), ADR-0004 (the beat), ADR-0011 (the output), CLAUDE.md
rules 3, 4, 11, and the code: raqib2/server/store.py, web.py, api.py, words.py, output.py; the engine's
raqib/overlay.py and raqib/ruleform.py, which you call and do not change. Change nothing under engine/.
Scope:
  raqib2/server/   raqib2/cli.py   tests/   packaging/linux/   README.md

Expect:
  E1 Decision 1: the store's schema 4 (from 3 without loss): groups, `all` from a tenant's making, an
     endpoint's group; made, renamed, removed when empty, endpoints moved - on a page, guarded.
  E2 Decisions 2, 3: the document's form, its fixed bytes and its word; a policy never changed; a
     group's history; a way back; a policy copied to another group; an unknown key refuses it all.
  E3 Decision 4: switches, thresholds and added rules judged by the engine's own overlay, form, loader
     and fixture runner in a closed folder of that act, removed after; the engine's words shown and
     nothing kept on a refusal; no rule file taken; `~` refused; 64 at most; the measuring bounded
     and off the loop.
  E4 Decision 5: who may; a reason where a rule goes off or away; each act a line in the record, and
     sent by the output where it is on.
  E5 Decisions 6, 7: the beat takes what an endpoint says of its policy (that it takes policies, the
     word it holds, rules off, a refusal - bounded), answers the group's word to such an agent alone
     and gives the document to that endpoint's credential alone; the fleet and the endpoint's page
     show held, behind, refused, taking none. A 0.14.0 agent is answered as before: by a test.
  E6 Decision 10: the page of settings. Every database given; tenancy held in all of it (rule 11).

ASCII. No real name, address or path of this machine in any file. No file of docs/ but your questions.
Gate green with and without RAQIB2_TEST_DATABASES. Install nothing. No exploit code or attack steps.
Questions: docs/review/2026-12-01-P3.2-questions.md. ONE commit: `landed: P3.2 ...` or `STOP: ...`.
