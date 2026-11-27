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
