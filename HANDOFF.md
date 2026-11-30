# HANDOFF - P1.8b  the review of P1.8, fixed  (ADR-0008 Amendment A; 2026-12-01)

Task: fix what the review found, as ADR-0008 Amendment A rules it (A-1 to A-9). Read the amendment and
the packet docs/review/2026-12-01-P1.8.md whole first; every finding has its ruling. Change nothing under
engine/. ADR-0009 is NOT this task: alarms on the master page are shown as held (A-9), no more.

Scope:
  raqib2/  tests/  packaging/linux/  README.md  pyproject.toml  tools/build.sh  tools/gate.py (A-8 alone)

Expect:
  F1 A-1: every end of an entered session writes its leaving first; the timer ends lapsed entries; one
     customer at a time across an operator's sessions; unbound before the next; moved by a write that
     names the customer it expects.
  F2 A-2: a factor turned off and reset as ruled; an operator removed; turning on is a guarded act; the
     server's own command for one locked out with nobody above; a new operator by a one-time code,
     choosing its own password. Each act in a record.
  F3 A-3 and A-4: attempts counted under the tenant's id or the provider, with the name; a wrong code
     at a guarded act counted; the pending step five minutes from its making, the session's value made
     anew; no `@` in an account's or an operator's name.
  F4 A-5: factor keys sealed with the server's key outside the database, by `cryptography` pinned
     exactly (==50.0.2, in the server's dependencies, the lock and the bundle); the key made at install,
     named to `server run`, in no copy; a console given none says so; unconfirmed keys cleared.
  F5 A-6 and A-7: `/first-run` answers the same everywhere; a customer's first code ends after seven
     days, is shown, withdrawn, remade; words name a provider or suffix only where one is; the
     installation's own chained record and its page; the customer's line for a right password, wrong code.
  F6 A-8, A-9: the gate's named list of schemes, the split address written whole; the packet's tests on
     every database; the walk, the whole reason, the entry in the list, the copy, alarms held.
ASCII. No real name, address or path of this machine in any file. No file of docs/ but your questions.
Gate: `PYTHON=$VENV/bin/python tools/gate.sh` green, with and without RAQIB2_TEST_DATABASES. Install nothing.
Questions: docs/review/2026-12-01-P1.8b-questions.md. ONE commit at the end: `landed: P1.8b ...` or `STOP: ...`.
