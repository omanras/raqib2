# HANDOFF - P15.2  (the console anew: the Overview; ADR-0029 Amendment D; 2026-12-26)

Task: build ADR-0029 Amendment D, D-1 to D-10: the page a person lands on, which answers "what needs me
now". Nothing else of the console changes but the strip's items and the place marked.

Read first: docs/specs/ADR-0029-the-console-designed-anew.md (whole; Amendment D is the task, A and B what
it stands on); raqib2/server/templates/base.html, fleet.html, findings.html; in raqib2/server/web.py the
functions that serve /fleet and /findings and the strip; tests/test_console_frame.py.

Scope: raqib2/server/templates/  raqib2/server/static/console.css  raqib2/server/web.py
       raqib2/server/words.py  tests/  docs/review/2026-12-26-P15.2-questions.md

In order:
1. D-1, D-2: the page, its place, where a sign-in lands; its reads, each said where it fails.
2. D-3, D-4, D-5: needs attention; the endpoints at a glance; the latest alerts.
3. D-6, D-7: what the console cannot see; getting started.
4. D-8: the strip's alarms; "never reported" gone; the place marked. D-10: the tests.

Rules: no script; nothing fetched from outside; no word a page says today is dropped; no address, act, guard
or right changes but where a sign-in lands; nothing kept, chained, sent or exported changes by a byte; rule
11 at every read; rule 4: nothing read as nought, nothing empty read as quiet; no table, no column, no
dependency; raqib2/server/store.py is not in the Scope - a read that is missing is a question. No existing
test weakened or removed. No design answered locally. No real name, host or address; no path of this
machine. Stop only programs you started. Not pushed.

Exit: tools/gate.sh green both ways (SQLite; then with RAQIB2_TEST_DATABASES on the rig's PostgreSQL, only if
pg_isready answers), one at a time. ONE commit `landed: P15.2 ...` or `STOP: P15.2 ...`, the tree clean.
