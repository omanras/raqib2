# HANDOFF - P4.5  (the person is told: the notice and the status app; ADR-0015; 2026-12-03)

Task: build ADR-0015, decisions 1 to 9. Read it whole, with D-6, O-6, THREAT_MODEL T-10 and T-16,
ARCHITECTURE "What the user sees", ADR-0012 (the policy's form) and ADR-0014 G-5, I-2, J-2.

Scope:
  raqib2/  engine/  tests/  README.md  docs/review/2026-12-03-P4.5-questions.md

What is asked (each by its decision):
  1. The engine says whose each tree is, by the system's word, kept on the machine alone (1). The engine
     becomes 0.19.0+r2.6 with its HISTORY entry; its own tests hold that nothing of an owner leaves.
  2. The policy's setting of what a person is shown, default all and always, in the document only where
     not the default; the group's page sets it: guarded, a hole where less is shown, the count asked (2).
  3. The service makes notices for a tree's person under the policy (3), keeps them bounded, and listens:
     a socket on Linux, a named pipe on Windows; who calls by the system's word; two requests (4, 5).
  4. The app: a command run as the person - once, or kept running with the engine's notifier (6).
  5. The beat's three counts and the endpoint's page (7). The judging children write no bytecode (8).
  6. A test that needs root goes in a file of its own, with no skip; name it in your questions file and
     the Table adds it to the gate's list and the workflow (do not change tools/ or .github/). The rig
     gets a seventh part (9). What a system did not give, or you could not measure, is said, not guessed.

Exit: gate green both ways as root; then GitHub's run of the commit. Hard limits: ASCII outside docs/; no
real name, address, path, account or SID anywhere (a made-up one as the tests already hold); no exploit code
or attack steps; nothing refuses, delays or blocks another program's act (rule 6); every wait and every
read bounded; every tenant's data its own; no network call on the capture path (the road is local alone).
Design questions go to the questions file, never answered locally. One commit: `landed: P4.5 ...` or
`STOP: P4.5 ...`.
