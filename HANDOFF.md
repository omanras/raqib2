# HANDOFF - P4.3  the policy's protected places: the document, the endpoint, the names kept  (2026-12-02)

Task: build ADR-0014 Amendment E's E-1 to E-4. Read docs/specs/ADR-0014-protected-paths-watched.md whole
(its Amendment E is the law of this task), then ADR-0012 (the policy: its document judged on the server
and again on the endpoint, taken whole or not at all, said in the beat), and the code: on the server
raqib2/server/policy.py, store.py, api.py; on the endpoint raqib2/policy.py, service.py, agent.py; in
the engine raqib/protected.py, winprotected.py and host.py (the file of places, the lines, the holes).
Scope:
  engine/   raqib2/policy.py  raqib2/service.py  raqib2/agent.py  raqib2/engine.py (the count)
  raqib2/server/policy.py, store.py, api.py, words.py   tests/   README.md

Expect:
  E1 E-1: a policy's document holds places - a label, a system, a whole path, whether names inside
     may leave (by default not); bounded as the engine's watch bounds them; judged on the server and
     again on the endpoint by the engine's own judging of a place; part of the word; a place of
     another system passed over by the endpoint, counted and said. No page of the console yet.
  E2 E-2: where names may not leave, the engine's line of a reach holds the label, what was done and
     file or folder, and no path nor anything made from it; the whole reach, with its path, kept in a
     record of the watch's own on the machine, bounded and closed. Where they may leave, as now.
     The engine's count moves to 0.19.0+r2.4, with tests/test_engine_base.py.
  E3 E-3: the agent writes the watch's file of places from the policy it took, whole and in one step,
     its own and closed; no place: an empty list; places the engine refuses refuse the policy whole.
  E4 E-4: each beat says each place by its label - watched, or NOT protected and why - bounded, never
     costing the beat; the server keeps what was said (a schema step if it must, without loss), per
     endpoint, for P4.4's pages. A 0.19.0 agent and a 0.19.0 console each still work with the other.
  E5 Tests on Linux for all of it, on every database given; the rig's parts keep green.

ASCII outside docs. No real name, address, path or SID of a machine in any file. No exploit code or
attack steps. Nothing refuses, delays or answers an open. Gate green both ways. Install nothing.
Questions: docs/review/2026-12-02-P4.3-questions.md. ONE commit: `landed: P4.3 ...` or `STOP: ...`.
