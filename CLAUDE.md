# RAQIB 2 - read this first, every session

Raqib 2 is Raqib for an organisation: an agent on each endpoint (Windows, Linux, macOS) and a console on a server
of the organisation's own. It watches what AI agents do, judges it with deterministic rules first, and says what
it could not see. It is built on the public Raqib engine (github.com/omanras/raqib), consumed at a pinned
version. This repository is private.

## Non-negotiable rules
1. Read `HANDOFF.md` and do ONLY the task it specifies. Touch only the paths listed under `Scope:`. Anything
   else is out of scope: STOP.
2. One micro-task per session. End with exactly one commit whose message starts with `landed:` or `STOP:`.
   Never leave the tree dirty.
3. Deterministic first. A judgement that can be made without a model MUST be made without a model. A model
   only raises suspicion; it never acquits.
4. Silence is an alarm. An agent that stopped reporting, a gap in capture, a queue that was dropped: each is a
   finding with its own line, never "nothing happened".
5. The agent works offline. No judgement on an endpoint waits for the server. The capture path makes no network
   call.
6. Observe, do not act (decision D-1). No code here stops, kills, isolates or blocks anything until the
   commander rules otherwise, in writing, for a named mechanism. One is ruled: refusing an AI agent's open of
   a protected path, on Linux and macOS, after it is measured (decision D-7). Nothing else.
7. Measure before ruling. A claim about what an operating system gives is measured on a real machine of that
   system before a design rests on it; what was not measured is said as not measured.
8. Design questions are returned in `docs/review/<date>-<task>-questions.md`, never answered locally.
9. The engine is ours to change here (decision D-9). The first Raqib is not worked on. A fault or a gap in what
   the engine sees or judges is fixed in this repository, in the engine's code once it is brought in, and is
   measured here before it is called working.
10. Nothing from the private Haris tree is copied here; only the doctrine. No real IP address, host name or
    user name is ever written into the tree: examples use .example names and documentation addresses.
    One allowance, fixed (decision D-15): the lines the engine's own files held when they were brought in.
11. Every tenant's data is its own. No query, log line, export or error message may hold one tenant's data
    while serving another (decision D-2).
12. Keep `HANDOFF.md` to 30 lines. Keep every file ASCII outside `docs/`.
13. The Table (the session that plans, rules and merges) writes `HANDOFF.md`, `docs/DECISIONS.md`, the ADRs,
    `docs/review/` and merges; a builder stays under rules 1 and 2.

## The loop
A builder on `claude/<task>` in its own worktree; a fresh read-only reviewer on its commit; the Table's rulings
written down; fixes; the gate green; the field's word on real machines; then a merge into main with a number
and a changelog entry.

## Exit of every task
`tools/gate.sh` green, and the field claim the task's HANDOFF names read on a real machine.
