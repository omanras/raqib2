# HANDOFF - P1.8  signing in by name, the provider's master page, the second factor  (ADR-0008; 2026-12-01)

Task: build what docs/specs/ADR-0008-signing-in-by-name-and-the-providers-page.md rules - its seven
decisions, each as its words say. Read it whole first, then docs/DECISIONS.md D-2, D-10, D-11 and D-20,
ADR-0003 (decision 6; Amendments A: A-2, A-3; B: B-1, B-2, B-7, B-10; C: C-1), CLAUDE.md rule 11.
Change nothing under engine/. ADR-0009 is NOT this task.

Scope:
  raqib2/   tests/   packaging/linux/   README.md

Expect:
  E1 Decisions 1 and 2: an organisation's sign-in suffix (made, shown, one in the installation); sign-in as
     `name@suffix`, and the bare name where there is one organisation alone; the page asks nothing else;
     one answer at one cost, compared by its calls. The organisation field and its cookie are gone.
  E2 Decision 3: the provider's operators in the installation's own directory; `server init --provider`
     and its second one-time code; `name@provider`; an installation without it has no master page.
  E3 Decision 4: `/provider` - every customer, read customer by customer, a page at a time, searched by
     name; adding a customer with its suffix and its first administrator's one-time code.
  E4 Decision 5: entering as an auditor; as an administrator by the password again and a reason; each
     entry and leaving in that customer's record; every page says so while entered; one binding function.
  E5 Decision 6: the second factor - turned on with a confirmed code, ten codes for one use, required of
     operators, an organisation's setting to require it; the guarded acts ask it. Standard library alone.
  E6 Decision 7's tests, on every database the tests are given. No test skips.
  E7 install-server.sh takes the suffix and `--provider`; tests/seed_console.py and README.md follow.

ASCII. No real name, address or path of this machine in any file. No file of docs/ but yours.
Gate: `PYTHON=$VENV/bin/python tools/gate.sh` green, with and without RAQIB2_TEST_DATABASES. Install nothing.
Questions: docs/review/2026-12-01-P1.8-questions.md. ONE commit at the end: `landed: P1.8 ...` or `STOP: ...`.
