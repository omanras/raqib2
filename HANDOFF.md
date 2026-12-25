# HANDOFF - P14.2  (the gate and a skip; the split's mark; GitHub's Windows: ADR-0028 Amendment A; 2026-12-25)

Task: build ADR-0028 Amendment A, so that the stack's tip is green on GitHub's Linux and Windows.

Read first: docs/specs/ADR-0028-the-fields-first-word-after-0.22.0.md (Amendment A, whole);
docs/review/2026-12-25-P14.1-questions.md; GitHub's output of the run on P14.1's commit, both jobs
(`gh api "repos/omanras/raqib2/actions/runs?branch=claude/P14.1&per_page=3"`, then its jobs and their logs).

Scope: tools/gate.py  tests/  .github/workflows/gate.yml  raqib2/server/  packaging/linux/install-server.sh
       docs/review/2026-12-25-P14.2-questions.md

In order:
1. A-1: the gate takes a skip only by a fixed reason of tests/needs.py that its own look confirms on this
   machine, and says the count by reason; any other skip stays red. The three files of tests that hold the
   gate's check (f) are changed with it, each change named.
2. A-8: GitHub's Windows was ended at 45 minutes, the gate silent (A-3). What can be read is read; what
   the next run says is for the task after. Nothing is guessed at.
3. A-4: the split's mark written first; a split failed at each statement that writes is run again and begins
   again (P14.1's own test of twelve failures turned from refusals to a split that ends).
4. A-3: Windows one hundred minutes, with the workflow's words and their test. A-7: a unit that is starting.

Rules: nothing kept, chained, sent or exported changes by a byte. No table, no column, no change of any
store's form. No dependency added. No existing test weakened or removed. On a machine that holds zones and
owners no skip is taken: the rig's gate must say none. No design answered locally. No real name, host or
address; no path of this machine; a runner's names and a machine's SID are never copied. Stop only programs
you started. Not pushed.

Exit: tools/gate.sh green both ways (SQLite; then with RAQIB2_TEST_DATABASES on the rig's PostgreSQL, only if
pg_isready answers), one at a time. ONE commit `landed: P14.2 ...` or `STOP: P14.2 ...`, the tree clean.
