# HANDOFF - P10.1  (each customer's store its own: the directory, the router, the split; ADR-0023; D-10)

Task: build decisions 1 to 5 and 9 of docs/specs/ADR-0023-each-customers-store-its-own.md, with its keys.
Read the ADR whole first ("Measured before ruling" names the code by file and line; "Ruled" at its end).

Scope:
  raqib2/  tests/  README.md  packaging/linux/install-server.sh  docs/review/2026-12-14-P10.1-questions.md

What is asked, in this order (each with a test red on the old code):
  1. The directory - a store of its own, its own form - and the router: every call goes to its
     customer's store by its tenant; a store refuses any other tenant's call. One form for every
     installation (decision 9). A key for each customer; the sign-in counts' keyed digest (2, A, D).
  2. `PRAGMA temp_store = MEMORY`, and the marker test of decision 3 on SQLite and on PostgreSQL
     (a database for each customer): A's markers in no file or database but A's; the temp folder empty.
  3. The acts that wrote two stores at once, each in decision 5's order, with owed lines; each failed
     between its writes by a test. The engines' bounded table; the connections' bound.
  4. `raqib2 server split-store` (the old store untouched, kept, renamed; ended by its own command),
     its compare; `upgrade-store` over the directory and each store; a store older, missing or
     unreadable not served, an alarm, its endpoints answered busy, no other customer waiting (4, E).
  5. Of P9.1b (ADR-0022 B-2, Q-9): a provider's silence is a finding of a kind of its own.
  6. README: what is held and what is not (the WAL on one PostgreSQL server, memory, swap, deleted
     blocks, a partition not mounted here); no standard claimed or quoted.
Not yours (P10.2): deadlines on the provider's pages, detach, destroy, the export, the measures.

Exit: gate green both ways as root. GitHub is not running (ADR-0015 D-0): say what waits for it. Hard limits
as before: ASCII outside docs/; no real name, address, path, account or SID; no exploit code or attack
steps; no new dependency; no file or folder deleted but one this run made, by its own mark; every read
bounded; every tenant's data its own. tools/, .github/, HANDOFF.md, docs/ (but your questions file),
engine/ are not yours. Stop only processes you started, by their id.
One commit: `landed: P10.1 ...` or `STOP: P10.1 ...`.
