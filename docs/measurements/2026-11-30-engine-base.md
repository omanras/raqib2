# The engine's base, computed by the Table - 2026-11-30

ADR-0006 B-2 asks that the Table itself compute the base's digests from the public commit, apart from the
builder. Done twice, for the list as first written (400 lines) and as it landed (441 lines): for each line of
engine/BASE.sha256 the file was read from the public repository's commit
5ed39bd2a619bf5585da7fc131891926ed43b02a by git and its SHA-256 computed.

- All 441 lines equal the public commit's files; none differs, none is absent from the commit.
- Four files of this tree differ from their base line, and they are the four the task names as changed: the
  engine's __init__.py, cli.py, event.py and host.py.
- Four files tracked under engine/ are not in the base list: the three lists themselves (ALLOWED, BASE.sha256,
  LEFT) and the one test file this repository added.
- The digests of the two lists as they landed are the constants the gate holds.
- The allowance was read by kind before it was fixed: names after a user's folder are placeholders or made up,
  the one Windows identity is the documentation's own example, fifteen public addresses are those of outside
  services, the rest private and link-local ranges, the URL hosts a schema's, a provider's and placeholders. No
  person's name and no machine of ours.
