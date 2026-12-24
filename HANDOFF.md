# HANDOFF - none: P13 is held  (2026-12-25)

Task: none. A builder that reads this stops and changes nothing.

Phase P13 (refusing an AI agent's open of a protected path on Linux) is held for the commander's word
(docs/specs/ADR-0027-refusing-an-open-the-design.md, Amendment B):
- B-1: whether what an agent begins - a browser, an editor, a person's command in its terminal - is refused.
- B-2: whether an agent not known by its name is ever refused.
- B-3: the field's run of tests/measure_refusal.py on his Linux machine.

What stands: P13.5 landed and was reviewed REDO (docs/review/2026-12-25-P13.5.md). The switch of the refusal
is off and nothing in the tree turns it on outside a test. B-4 lists what the next task builds once the
phase goes on; it is not to be built before.

Scope: none.
