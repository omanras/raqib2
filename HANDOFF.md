# HANDOFF - P3.3  the policy on the endpoint: taken, judged again, said  (ADR-0012; 2026-12-02)

Task: build the endpoint's side of docs/specs/ADR-0012-the-policy-rules-and-settings-from-the-console.md:
decisions 7 and 8, with Amendments A and B, on Linux and Windows. Read it first, then ADR-0004 (the
beat), ADR-0005 and ADR-0010 (the service, the engine's child, private files), CLAUDE.md rules 3 to 6,
and the code: raqib2/agent.py, service.py, server/api.py and server/policy.py (the wire and the form:
taken as they are), the engine's raqib/overlay.py and raqib/ruleform.py, called and not changed.
Scope:
  raqib2/agent.py  raqib2/service.py  raqib2/policy.py (new)  raqib2/bundle.py  tests/  packaging/
  README.md        (nothing under engine/ or raqib2/server/)

Expect:
  E1 The beat says that the agent takes policies, the word it holds, the rules its own engine reports
     off (with why) and a refusal; an answered word that is not the word held makes the sender ask
     for the document, with its credential, bounded; the bytes must make the word; no word: keep.
  E2 Judged again here, by this endpoint's own engine, in a closed folder inside the engine's home:
     the overlay's entries, each added rule made again from its answers and judged by the loader and
     the fixture runner. All accepted: the overlay and the rules folder made equal to the policy, the
     word written, the beat's setting taken. Anything refused: nothing taken, the held one stays, said.
  E3 The engine's watch started again for a policy taken, said as the policy's own stop with its
     word, not counted as a child that died; the capture path makes no call; offline, the policy
     held is judged with for as long as it takes; a policy held is said from the first beat.
  E4 Decision 8: each taken or refused appended to a private file; a form not known refused whole.
  E5 tests/windows_rig.py on GitHub's Windows, and a test on Linux with a real console on loopback:
     a policy made on the console turns a rule off; the endpoint takes it, says the word and the
     rule off; a policy its engine refuses is kept out and said. No rule or example that harms.

ASCII. No real name, address or path of this machine, or of a runner, in any file. No file of docs/ but
your questions. No exploit code or attack steps. Gate green both ways. Install nothing.
Questions: docs/review/2026-12-02-P3.3-questions.md. ONE commit: `landed: P3.3 ...` or `STOP: ...`.
