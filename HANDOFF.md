# HANDOFF - P3.4  the installation's settings on the console  (ADR-0013; 2026-12-02)

Task: build docs/specs/ADR-0013-the-installations-settings-on-the-console.md, its ten decisions as its
words say. Read it first, then ADR-0003 (the console; B-3 and B-10 on addresses and the proxy),
ADR-0005 and ADR-0007 (the install, the trust handed to machines), ADR-0008 (operators, guarded acts,
the installation's record), CLAUDE.md rules 4 and 11, and the code: raqib2/cli.py (`server run`),
raqib2/server/web.py (serve, the page of settings), store.py, words.py, machine.py, api.py (the
beat), packaging/linux/install-server.sh (the unit). Change nothing under engine/.
Scope:
  raqib2/server/   raqib2/cli.py   raqib2/agent.py and service.py (decision 9's flag alone)
  tests/   packaging/linux/   README.md

Expect:
  E1 Decisions 1 to 4: whose the settings are, guarded, recorded, unseen by a provider's customer;
     the certificate both ways (a key and a request made here; a pair given); judged by
     `cryptography` as decision 3 lists, refused with the reason; kept in a closed folder of the
     state, outside the database, the key never shown or logged, one before kept.
  E2 Decision 5: a handshake with itself before force; force for new connections without a restart
     where it can be; a start that cannot load the pair falls back, with an alarm; a way back.
  E3 Decision 6: the count of endpoints and the trust handed out said before the act; the new
     certificate judged by that trust; the second confirmation in words; the trust set there.
  E4 Decisions 7, 8: the address, the port, the proxy, judged as `server run` judges; force at the
     next start, offered; the console's settings over the unit's; a listen that fails falls back,
     with an alarm; the command that forgets them; the unit and the install as they then must be.
  E5 Decision 9: the alarm for rules changed by another; `--policy` gone from the agent's commands.
     Decision 10's tests on a real console on loopback, every wait bounded; tenancy held.

ASCII. No real name, address or path of this machine in any file; no private key in any file: a test
makes its keys as it runs. No file of docs/ but your questions. Gate green both ways. Install nothing.
Questions: docs/review/2026-12-02-P3.4-questions.md. ONE commit: `landed: P3.4 ...` or `STOP: ...`.
