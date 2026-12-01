# HANDOFF - P1.9b  the review of P1.9, fixed  (ADR-0009 Amendment A; ADR-0008 Amendment C; 2026-12-01)

Task: fix what the review found, as the two amendments rule. Read first, whole: the packet
docs/review/2026-12-01-P1.9.md, ADR-0009 Amendment A (A-1 to A-9), ADR-0008 Amendment C (C-1 to C-7).
Every finding has its ruling. Change nothing under engine/. Request signing (O-11) is NOT this task.

Scope:
  raqib2/   tests/   packaging/linux/   README.md

Expect:
  F1 A-1: one head for an endpoint's run of the engine across the agent's runs; a first line continues
     at the head, begins where nothing was counted, else is a break (sent again; two heads), one fork
     one break; the row held serves as head only for a run with no head kept. Three tests.
  F2 A-3: the list turned over - whole unless of a kind known quiet; held against the engine's kinds.
  F3 A-5, A-6: a line held and come again moves the head only where it follows it, whole only where
     its row has bytes; one bound for n; a line the server refuses becomes a gap, never sent for ever.
  F4 A-7, A-8, A-9: the page's words and paging, the proof's word; two tenants with one endpoint name
     and one run id; the whole way on every database; the API's refusal tested; nothing calls take().
  F5 C-1: a key that does not open is said as that - to the person, in the record, at the console's
     start and on the pages; no attempt counted.
  F6 C-2, C-3, C-4: a leaving is one write that reads the binding then; entering is one write; each
     lapse its own guarded step; a copy taken while entered writes that leaving where it arrives.
  F7 C-5, C-6, C-7: a page of refusal has the way out and writes nothing; the install's key copied
     first and removed last, checked, never made over sealed factors; the smaller things.

ASCII. No real name, address or path of this machine in any file. No file of docs/ but your questions.
Gate: `PYTHON=$VENV/bin/python tools/gate.sh` green, with and without RAQIB2_TEST_DATABASES. Install nothing.
Questions: docs/review/2026-12-01-P1.9b-questions.md. ONE commit at the end: `landed: P1.9b ...` or `STOP: ...`.
