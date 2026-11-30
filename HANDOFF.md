# HANDOFF - P1.9  the server stores alarms and proves the rest  (ADR-0009; D-12; 2026-12-01)

Task: build what docs/specs/ADR-0009-the-server-stores-alarms.md rules - its six decisions, as its words
say - and the four items ADR-0008 Amendment B carried here (B-1, B-5, B-6, B-7). Read both whole first,
then docs/DECISIONS.md D-2 and D-12, ADR-0004 (decisions 3, 4; Amendment A), ADR-0003 B-5, CLAUDE.md
rules 4, 5 and 11. Change nothing under engine/.

Scope:
  raqib2/   tests/   packaging/linux/   README.md

Expect:
  E1 Decisions 1, 2: the agent sends whole only the lines that carry an alarm (one list, in one place,
     with ADR-0003 B-5's) and every other line as its digest in its place in the run; the agent still
     imports nothing of the engine or the server.
  E2 Decisions 2, 3: the server checks each digest against the run's chain as it checks a whole line,
     moves the run's count and last chain value, stores nothing of it. A line dropped, added, doubled
     or changed on the way is a break, shown as today. A beat is not a row.
  E3 An older agent that still sends every line whole: the server keeps its alarms alone and counts the
     rest. Lines stored before this number stay as they are; nothing removes them.
  E4 Decisions 4, 5: the Endpoint's page lists alarms and says, run by run, how many lines the server
     holds whole and how many it only counted, and that the others are on the endpoint; a function
     that sets an events file's runs against the count and chain value kept (agrees, or does not).
  E5 Decision 6's tests, on every database the tests are given. No test skips.
  E6 Amendment B: the server's key at /etc/raqib2/factor.key (B-1; an install that finds it in the
     state moves it); a new operator's code shown and withdrawn on the master page (B-5); a page of
     refusal says "entered" (B-6); install-server.sh refuses, in words, a glibc older than 2.34 (B-7).

ASCII. No real name, address or path of this machine in any file. No file of docs/ but your questions.
Gate: `PYTHON=$VENV/bin/python tools/gate.sh` green, with and without RAQIB2_TEST_DATABASES. Install nothing.
Questions: docs/review/2026-12-01-P1.9-questions.md. ONE commit at the end: `landed: P1.9 ...` or `STOP: ...`.
