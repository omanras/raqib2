# ADR-0001 - the gate, and the engine at a named commit

Status: ruled by the Table, 2026-11-27, for the task P0.1. It follows docs/DECISIONS.md (D-3) and CLAUDE.md
(rules 9, 10, 12 and the exit of every task). A decision here is changed only by an amendment below it.

## What it is for

Before any part of the product is written, this tree needs the thing that says whether a commit may land, and
the engine it is built on named in a way that cannot move under it. Both are small, and both are the ground
every later task stands on: a gate that lets one real host name through, or an engine that is "whatever main was
that day", is found out months later and paid for then.

## Measured before ruling (rule 7)

- On Linux (Python 3.13, pip as shipped with it), `pip install "raqib @
  git+https://github.com/omanras/raqib@<the forty hex digits of a commit>"` installed the engine and wrote, in
  the engine's own `dist-info`, a file `direct_url.json` holding `vcs_info.commit_id` equal to those forty
  digits; the engine imported said its own version (`raqib.__version__`), equal to the version of the installed
  distribution.
- The tree as it stands (docs only) was read by a first form of the no-real-names check of decision 4: it found
  one URL (github.com, in README.md) and nothing else.
- Not measured: the same record on Windows and on macOS (the gate's first runs there measure it). An engine
  installed any other way (from a folder, as an editable install, from a wheel file): what its record holds was
  neither measured nor read here, and decision 2 does not rest on it - a record with no commit is NOT KNOWN
  whatever else it holds.

## Decisions

### 1. The engine is named by a commit, and the version beside it.

`raqib2/engine.py` holds three words: the repository (`https://github.com/omanras/raqib`), the commit (forty hex
digits) and the version that commit says of itself. `pyproject.toml` has one dependency, the engine at that
repository and that commit, and a test ties the two files so that neither moves alone. The first pin is Raqib
0.17.0, commit b9b4e8b7ec454c3127799d6abc9a049938947d1b. FOR: one engine, measured once (D-3), named by
something that cannot be moved - a branch moves by itself and a tag can be moved by hand; a commit cannot. MUST
NOT TOUCH: rule 9. The pin moves only by a commit of the Table's that names the Raqib changelog entry it moves
to; never a branch, a tag alone, or a range of versions; and nothing of the engine is copied into this tree.

### 2. The gate asks which engine is installed, and has three answers.

It reads the version from the engine itself and the commit from the record pip wrote when it installed it. THE
PINNED ENGINE: both equal the pin. NOT THE PINNED ENGINE: one differs, and the line says which and both values.
NOT KNOWN: no engine is installed, or what is installed carries no record of its commit (an install from a
folder, for one). Only the first is green; the other two are red, each with its own words (rule 4: an engine
that cannot say where it came from is not "probably the right one"). FOR: every later measurement in this tree
is a measurement of a known engine. MUST NOT TOUCH: the gate installs nothing and calls no network; it reads.
What it does not check is said in its output every time: that the files installed are the files of that commit -
the record is pip's word, written at install, and a later hand in the folder is not seen by it.

### 3. The gate is one Python program, standard library only, the same on the three systems.

`tools/gate.py`, with `tools/gate.sh` as a one-line way to it. It needs the engine installed (decision 2) and
pytest. It prints one line per check, `ok` or `FAIL` with the file and line of each offence, and ends `GATE:
GREEN` (exit 0) or `GATE: RED` (exit 1). Every check is deterministic (rule 3) and has a test that shows it
green on a made-up tree and a test that shows it red on each kind of offence. FOR: the builder's gate and CI's
gate are the same lines of code on every system. MUST NOT TOUCH: no check is skipped on any system; a check that
cannot run where it is says so as a failure, not as a pass.

### 4. What the gate checks in this task.

(a) `HANDOFF.md` is at most 30 lines (rule 12). (b) Every tracked file outside `docs/` is ASCII (rule 12). (c)
No real address, host or user's name, as far as a program can tell (rule 10), in every tracked file, docs
included: an IPv4 or IPv6 address must be one the documentation ranges give (192.0.2.0/24, 198.51.100.0/24,
203.0.113.0/24, 2001:db8::/32), loopback, or the unspecified address; the host of a URL and the domain of a mail
address must be `localhost`, end in `.example`, `.invalid`, `.test` or `.localhost`, be one of `example.com`,
`example.net`, `example.org` or a name under them, or be on a short list in the gate itself of public names this
project speaks of (it starts as `github.com` alone), and a URL carries no user before its host; the name after
`/home/`, `/Users/` or `<drive>:\Users\` must be a placeholder (`user`, `alice`, `bob`, or a form that is
plainly a variable: `<...>`, `$...`, `%...%`, `{...}`, `*`); a Windows security identifier of a user
(`S-1-5-21-...`) must be the one made-up value the gate names. (d) No tracked file is, or holds, a private key
(`-----BEGIN ... PRIVATE KEY-----`) - a product that issues certificates will have real ones near it. (e) The
engine (decision 2). (f) The tests pass (`python -m pytest`, with the count said). (g) The tree the gate reads
is the tracked tree: it lists files by `git ls-files`, and a tree that is not a git checkout is a failure said
as that. FOR: rules 10 and 12 stop being a thing a reader must remember. MUST NOT TOUCH: an exception is never a
comment beside the offending line; it is a change of the gate's own list, in a commit the Table reviews.

### 5. What the gate cannot see is written where its user reads it.

The gate's last lines before its verdict say, every run: a host name or a person's name written in plain prose,
with no URL, path or mail address around it, is not seen by check (c); and the installed engine's files are not
compared with its commit (decision 2). FOR: a green gate is not read as more than it is. MUST NOT TOUCH: the
reviewer's eye on rule 10 stays; the gate is beside it, not instead of it.

### 6. CI: the gate on Linux and Windows at every push; on macOS at pushes to main and when asked by hand.

`.github/workflows/gate.yml`, one job per system, one Python (3.12): check out without line-ending conversion,
install pytest and the engine at the pin - the dependency line read from `pyproject.toml`, never typed a second
time in the workflow - and run `tools/gate.py`. `permissions: contents: read`; no secret; the engine's
repository is public. FOR: W-5 of Raqib's own history - a builder's gate is one system, and the Windows jobs
have found what Linux did not, more than once. Why macOS is not at every push: this repository is private, so
its runner minutes are counted against the commander's account, a macOS minute as ten; main and a hand's ask are
enough until there is macOS code (Phase 2). MUST NOT TOUCH: a merge into main waits for the three systems read
on the merged commit's branch (macOS asked by hand before the merge); a job's colour is not its claims, and the
Windows and macOS logs are read, not assumed.

## Not in this task

- A check that no code here stops, kills, isolates or blocks (rule 6), a check of tenancy (rule 11), and a check
  of the capture path's silence on the network (rule 5): each arrives with the first code it could judge, as a
  task of its own, so that it is written against something real.
- The installed engine's files compared with the commit's (decision 2): it arrives with the packed agent, where
  the files are ours to list.
- The actions the workflow uses named by commit instead of by tag: wanted, not done here.

## Amendment A (the Table, 2026-11-27) - P0.1 reviewed (NEXT, seventeen findings): the rulings

The packet is docs/review/2026-11-27-P0.1.md; the builder's questions are
docs/review/2026-11-27-P0.1-questions.md. Read on Linux: the gate green, 187 tests, the engine THE PINNED
ENGINE. Not read anywhere else: at the branch's first push GitHub started no job - "The job was not started
because recent account payments have failed or your spending limit needs to be increased" - which is the
commander's account to put right. Nothing here is measured on Windows or macOS, and the record pip writes is
measured on Python 3.13 only while CI uses 3.12.

- A-1 (the first catch, and Q1). The gate's first refusal was a line of the Table's own HANDOFF, which named the
  sandbox's path. Ruled the builder's way: no sandbox path is written into this tree; the Table names the Python
  to a builder when it starts it. No name is added to the placeholders for it.
- A-2 (a URL's host; finding 2). Decision 4 gives a host no placeholder. The authority of a URL is read up to
  the first slash, white space or quote, braces and angle brackets included. An at-sign in it is refused
  whatever stands before it. An authority that is wholly one variable form names nothing and passes. Any other
  has each variable form in it read as one made-up label, and what results is held to the host rule: a variable
  before a real domain, or a real domain before a variable port, is refused. FOR: a template of ours passes; a
  real host does not ride through behind one.
- A-3 (a file that is not text; findings 3 and 10). A tracked file that is not UTF-8 text, or holds a zero byte,
  is an offence of (c) in words of its own: it was not read as text and its names were not seen. A file that
  must be so (an image) is named by its exact path in a list in the gate, with why; the list starts empty. A
  tracked symbolic link is refused in words of its own. Each tracked path is itself read by (b) and by (c) as a
  line of text. FOR: rule 4 - what was not read is said.
- A-4 (the tests' run; finding 4). The gate starts the tests without PYTEST_ADDOPTS and PYTEST_PLUGINS and with
  PYTHONDONTWRITEBYTECODE set; it reads the count from standard output alone; and any outcome beside passed -
  failed, an error, skipped, xfailed, xpassed, deselected - is a failure of (f), said with its count. A test
  that did not run is not a test that passed. When a later task has tests that belong to one system, the Table
  rules how their skips are named; until then there is none.
- A-5 (a check that raises; finding 5). A check that raises is that check failed - its line says that it raised,
  the kind and the words - the other checks still run, and the verdict is RED. A record of the engine that
  cannot be decoded is NOT KNOWN.
- A-6 (one engine, not two; finding 6, and the builder's reading 5). THE PINNED ENGINE is said only where the
  module imported is a file of the distribution whose record was read; otherwise NOT KNOWN, saying that the
  engine imported is not the one installed and where it was imported from. An engine that says no version of
  itself, or cannot be imported, is NOT KNOWN too, as built.
- A-7 (addresses; findings 8, 11 and 12). An IPv6 address is looked for in each longest run of hex digits,
  colons and dots, tried as it stands and with one colon or dot taken from either end; it is an address for the
  gate where it parses and holds a group of three or more hex digits or three or more colons. So a slice of
  Python is no address, and an address joined to a key by a colon is seen. Allowed beside decision 4's: the
  limited broadcast address, the three whole-byte masks, and the link-local address cloud machines ask their own
  settings of (the server's outputs must refuse it by name; docs/THREAT_MODEL.md, T-11). Any other is a change
  of this list.
- A-8 (private keys; finding 9). (d) refuses a line that begins a private key in any of the forms in use - the
  PEM line whatever stands between BEGIN and PRIVATE KEY (a PGP block's included), the SSH2 form, a PuTTY key
  file's first line - and a tracked file named as a key store (.key, .p12, .pfx, .ppk, .jks, .keystore). A
  binary key under another name is refused by A-3.
- A-9 (a user's folder; finding 11, the builder's reading 2). The name after the Windows users folder is
  compared without regard to case. Added to the placeholders: Public, Default, Shared and linuxbrew - folders
  every such system has, no person's. The rule reads paths, not URLs: text inside a URL is not held to it. The
  names of GitHub's runners are not placeholders; a field log is filed with `user` in their place, by the Table.
  A user's identifier of the S-1-12-1 kind is refused as the S-1-5-21 kind is.
- A-10 (what is not seen; finding 10). The gate's lines before its verdict say all of it: a name in plain prose;
  a name built from parts when a program runs; a user and a host written with no dot, a share's path, an
  account's name inside a public site's URL; an IPv4 address not written as four numbers, and an IPv6 address of
  short groups around one double colon; a file not yet added (the gate reads what git tracks: it is run after
  `git add`); and the engine's files against its commit.
- A-11 (CI; findings 7 and 16, the builder's reading 7). Ruled as the Table added them: each job ends after ten
  minutes; the checkout keeps no credential. A run is one of a group named by its event and its ref, and only a
  push to a branch that is not main ends the run before it - a run asked by hand, and a run on main, are never
  ended by another. The gate runs at pushes to branches, not to tags. Asked by hand it runs the three systems:
  that ask is how a branch is read before its merge. pytest is named at one exact version in pyproject.toml's
  `test` extra, and the workflow reads it from there as it reads the engine.
- A-12 (small; findings 13 to 15). The tests named in finding 13; git's own first line of refusal in (g)'s
  words; lines counted one way.
- A-13 (landing). The fixes are a session of the builder's, ending in the `landed:` commit rule 2 asks. The
  merge waits for decision 6: the three systems read. Not measured, and to be read at the first chance: whether
  GitHub runs a workflow asked by hand on a branch before that workflow is on main; if it does not, the first
  merge is read on main's own run, and main is put back if that is red. Next after it: the first reading the
  threat model asks for (what the pinned engine's record holds of processes in no AI agent's tree), and the
  server's first task.

## Amendment B (the Table, 2026-11-27) - the builder's second questions, after the fixes landed (8492593)

- B-1 (a template with a port; Q2.2). A host that is wholly one variable names nothing whatever port stands
  after it, a variable or a number; A-2 otherwise as it is. FOR: `{host}:{port}` is how our own code will write
  an address it was given.
- B-2 (a run never ended by another; Q2.1). Not measured, and read by the builder in GitHub's documents: a newer
  run waiting in a group takes the place of one already waiting there, whatever `cancel-in-progress` says. So
  the group of a run asked by hand, and of a run on main, also names the run's own number: it is alone in its
  group and nothing can take its place. A push to a branch that is not main keeps the group of A-11.
- B-3 (readings taken; Q2.3 and the three further). "Whatever stands between" in A-8 is capital letters, digits
  and spaces, as built. The placeholders are compared exactly after the Linux and macOS home folders and without
  regard to case after the Windows one. A tracked symbolic link is refused by (g) and its path alone is read by
  the others. The test that runs tools/gate.sh needs `sh` on the job's path: not measured on Windows, and read
  at the first run there.
- B-4 (still waiting). 8492593 is the `landed:` commit rule 2 asks. The gate on Linux: green, 298 tests. GitHub
  started no job for this branch at any push (the account's billing). The merge waits for decision 6.

## Amendment C (the Table, 2026-11-28) - P0.1 lands as 0.1.0 on the Linux gate alone

- C-1 (merging while CI cannot run). The commander asked on 2026-11-28 for the whole product, and GitHub still
  starts no job on this repository. Decision 6's wait for the three systems is lifted until it does: a task
  lands on the gate read green on Linux by the Table, and its changelog entry says each time that Windows and
  macOS were not read. The server runs on Linux alone; what runs on an endpoint - the agent, the status app, the
  installers - is not called working on Windows or macOS before it is read there. FOR: the product is built now
  and nothing is claimed that was not read. MUST NOT TOUCH: the first run of CI, when it can run, is read whole
  and what it refuses is fixed before any new merge.

## Amendment D (the Table, 2026-12-01) - GitHub runs again: main read red on three systems

- D-1 (what was read). GitHub ran the gate again on 2026-12-01, the first time since the engine was brought in.
  main was red on all three systems: one test on Linux, ten on macOS, sixteen on Windows. None is a fault the
  gate could see in the Table's own environment. Nothing of 0.6.0 to 0.9.0 had been read on Windows or macOS
  before, and their changelogs said so.
- D-2 (macOS). The macOS job is taken out of the workflow (D-18); it returns with macOS.
- D-3 (when the workflow runs). At a push to main, and when asked by hand for a branch - which is how a branch
  is read before its merge. Not at every push to a branch. Taken under D-17, for the minutes: a Windows minute
  is counted as two, and in November the runs were refused for the account's limit.
- D-4 (the gate's own tests). A test of the gate says which system it speaks of: each has its case for Linux and
  its case for another system, and none holds Linux's line on Windows.
- D-5 (the install with the real Python). Where the Python the test finds can be written by others than root,
  the install's refusal is the right answer, and the test holds it in the install's own words; where it is
  root's, the test holds the whole install. The Linux job gives the test the system's own Python where one fits,
  so that the whole install is read on GitHub too; where none fits, that is said.
- D-6 (Windows). The server is not built for Windows (ADR-0005). Its tests that hold a fact of POSIX - a file's
  mode, an open input read as a file - are in the gate's list of Linux alone, and the gate's line says so. The
  agent is for Windows: what it says of itself there today is held by tests of Windows's own. What it cannot
  judge there yet - who may write its home and its files, who may read its credential - is not passed in silence
  (rule 4): on Windows the agent says, in its status and to the console, that its files' protection was not
  judged, until the task of the endpoint on Windows judges it by the system's own access lists.
- D-7 (carried). ADR-0009 Amendment B-1: a line that says `alarm: true` is an alarm of its endpoint whatever its
  kind.
- D-8 (the field's word for this task). The gate's run on GitHub, asked by hand for the branch, read green on
  Linux and on Windows by the Table, its logs read and not assumed.

## Amendment E (the Table, 2026-12-01) - P1.10 reviewed (STOP: a ruling first; fifteen findings, one high)

Read first: GitHub ran the branch by hand at d81195d and both systems are green - Linux 701 tests and the
engine's 4689, Windows 572. The packet is docs/review/2026-12-01-P1.10.md. Ruled under D-17.

- E-1 (the whole install is read, or the test is red; finding 1). Two tests, each named for what it holds: the
  whole install with a Python of the system's own that is root's, and the refusal of a Python that others can
  write. Where no Python of the system's own fits, the first fails and says in words that the whole install
  cannot be read on this machine: a test that did not run is not a test that passed. The Linux job sees to it
  that such a Python is there (the system's own, with its venv) before the gate, and the workflow's head says
  what is true of both.
- E-2 (Windows says it always; findings 2, 3, 7). `status` says that protection was not judged where there is no
  state yet too. `agent enrol` says of the credential's file what is true on the system it runs on. Tests hold
  both with the system set, and one test holds that the agent's system is the real one's.
- E-3 (an alarm of any kind; findings 4, 5). The Findings page's words say that it also holds any line that says
  it is an alarm, of whatever kind. Rows kept by 0.9.0 are not marked again: 0.9.0 was installed nowhere, and
  the changelog says so.
- E-4 (the open input; finding 6). The two tests of `--db-file -` hold no fact of POSIX. They come back to every
  system, their child given what a system needs to start a program; where GitHub's Windows still reads them red,
  they go to Linux alone under D-6's first sentence and the gate's line says that, not a fact of POSIX.
- E-5 (the gate's own tests; findings 8, 9, and the one noted apart). A red result is read once more by running
  the program's file itself, on the real system. The words of the line about openssl are held word for word on
  every system. The test of a temporary file made new and alone is made able to fail.
- E-6 (confirmed; Q1, Q2, Q4, Q6, Q7). As built. The line of protection not judged is on the Endpoint's page
  alone until ADR-0010 decision 3 replaces it with a judgement.
