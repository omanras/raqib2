# HANDOFF - P1.7b  the review of P1.7, fixed  (ADR-0007 Amendment A; 2026-11-30)

Task: make the identity and the install from the console as their review was ruled. Read, whole and first:
  docs/specs/ADR-0007-identity-and-installing-from-the-console.md "Amendment A" (A-1 to A-8; A-9 recorded)
The packet it answers, for the detail of each finding: docs/review/2026-11-30-P1.7.md.
Change nothing under engine/.

Scope:
  raqib2/   tests/   pyproject.toml   packaging/linux/   tools/build.sh   README.md
  .github/workflows/gate.yml   tools/gate.py (ONLY for A-8)

Expect:
  F1 A-1: the address chosen from the served certificate's names; every value of the script held to a
     closed form; the served certificate's fingerprint. Tests of each form refused.
  F2 A-2: the bundle where root alone writes; the unit names it; nothing of root's follows the service's
     names. Tested against a folder, the ownership it would give said where the test cannot give it.
  F3 A-3: the two ways, each said on the page and in the script; a kept certificate removed.
  F4 A-4: an identity part not of its form left out and said, the beat taken; whole at enrolment and at a
     change, a digest otherwise; addresses with no zone; cuts counted.
  F5 A-5: interfaces with a device first; the alarm's rule; once an hour; their own bound; the Fleet's
     address by the socket's word. Tests of a dock, a bridge, a randomised address, an empty beat.
  F6 A-6 and A-7: the one command and the hour's address; echo given back; each refusal named in the
     packet tested, and the test that fails on a second connection; fetches bounded and recorded.
  F7 A-8: the gate's own rule and line; the workflow without its injection. A-9's test. No test skips.

ASCII. No real name, address or path of this machine in any file. No file of docs/ but yours.
Gate: `PYTHON=$VENV/bin/python tools/gate.sh` green, with and without RAQIB2_TEST_DATABASES. Install nothing.
Questions: docs/review/2026-11-30-P1.7b-questions.md. ONE commit at the end: `landed: P1.7b ...` or `STOP: ...`.
