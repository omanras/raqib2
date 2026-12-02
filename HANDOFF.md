# HANDOFF - P4.2c  what GitHub's Windows read of P4.2b: two things not as ruled  (2026-12-02)

Task: fix the two things the rig's fifth part read on a real Windows (Server 2025) for commit 2ee970f,
and nothing else. All its other lines were as expected: a list set through the held handle reached what
is inside; every act in the place and in the folder inside was told; a rename of the folder ABOVE a
held place was refused by the system; the audit went back off.
Scope:
  engine/   tests/   README.md

Expect:
  E1 ADR-0014 C-1: "a rename of the place itself by a child, while the place is held: refused" read
     `exit 0: nothing said` - the rename went through. The hold as built does not stop it. Find why
     from what Windows documents of how a held handle shares a file (what a handle must ask for
     before the system weighs its sharing against another's rename), change the hold so that the
     place itself can be neither renamed nor removed while it is held, and say in the module's first
     words what was read on the machine and what is only read in the documents. What the hold now
     asks must not itself be told as a reach of the place by anyone but the watch, and the watch's
     own reads are nobody's agent's.
  E2 ADR-0014 C-5: at the close the place's audit list read `none (protected True)` where before the
     watch touched it it read `none (protected False)`. Taking the entry back from a folder that had
     no list leaves the list's mark of protection changed. It must be left as it was found, read
     back, and the stand for the system must hold the mark as Windows does so that Linux's run
     catches it.
  E3 The rig's fifth part keeps both lines as they are worded; no line of it is loosened.

The engine's count stays 0.19.0+r2.3; its digests in tests/test_engine_base.py move with your files.
ASCII outside docs. No real name, address, path or SID of a machine in any file. No exploit code or
attack steps. No access entry is ever set, changed or removed. Gate green both ways. Install nothing.
Questions: docs/review/2026-12-02-P4.2c-questions.md. ONE commit: `landed: P4.2c ...` or `STOP: ...`.
