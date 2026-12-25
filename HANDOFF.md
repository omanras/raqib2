# HANDOFF - P15.1  (the console anew: the frame of every page; ADR-0029 Amendment A; 2026-12-25)

Task: build ADR-0029 Amendment A, A-1 to A-8 and A-11: the frame every page stands in. No page's own body
changes but for the paragraphs A-6 moves.

Read first: docs/specs/ADR-0029-the-console-designed-anew.md (whole; Amendment A is the task);
raqib2/server/templates/base.html; raqib2/server/static/console.css; docs/DECISIONS.md D-24.

Scope: raqib2/server/templates/  raqib2/server/static/console.css  raqib2/server/web.py
       raqib2/server/words.py  tests/  docs/review/2026-12-25-P15.1-questions.md

In order:
1. A-7: the stylesheet's named colours, faces and three marks; the dark set; focus; the narrow layout.
2. A-1, A-2, A-3, A-4: the side list in groups, the places' names, the person's menu, the head.
3. A-6: "About this page" in the frame; each page's fixed opening paragraphs and the zone's sentence moved
   into it, word for word.
4. A-5: the strip, by the Endpoints page's own read; a read that fails is said.
5. A-8: the glossary. A-11: each test changed, named.

Rules: no script; nothing fetched from outside the console; no word a page says today is dropped; no address,
act, guard or right changes; nothing kept, chained, sent or exported changes by a byte; rule 11 at every read
the strip makes; no table, no column, no dependency. No existing test weakened or removed. The provider's
pages and the sign-in pages keep working in the same frame. No design answered locally. No real name, host
or address; no path of this machine. Stop only programs you started. Not pushed.

Exit: tools/gate.sh green both ways (SQLite; then with RAQIB2_TEST_DATABASES on the rig's PostgreSQL, only if
pg_isready answers), one at a time. ONE commit `landed: P15.1 ...` or `STOP: P15.1 ...`, the tree clean.
