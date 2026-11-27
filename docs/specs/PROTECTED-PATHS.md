# Protected paths (decision D-5)

Status: design. Nothing here is built, and nothing about an operating system below is measured yet: each
statement about what a system gives is what its documentation says, to be measured on a real machine before a
task rests on it (CLAUDE.md rule 7).

## What it is

A person names a folder or a file on their machine: "no AI agent may touch this, or look at it." From then on
Raqib 2 treats any reach into it by an AI agent as a finding of the highest level, tells the person at once,
and tells the console.

An administrator decides, for each group of machines, whether its users may use the feature at all, and can
name protected paths for the whole group (a share of contracts, a folder of keys).

## What "may not" can honestly mean

Three layers. Each is said in the product by its own name, because they promise different things.

1. **Asked.** Some agents read a settings file or an ignore file that keeps them out of named paths. Where an
   agent on the machine has such a mechanism, Raqib 2 writes the protected paths into it. This is the agent's
   own promise: an agent that ignores its settings, or one that has none, is not held by it. It costs nothing,
   needs no right on the system, and works today for the agents that honour it. Which agents have such a file,
   and whether they honour it, is measured for each and listed.
2. **Watched.** The agent's service asks the operating system to tell it when a protected path is opened, read,
   changed, renamed or deleted, and by which process. Where that process is in an AI agent's tree - as the
   engine tells an agent: by what it does, not by its name - it is a finding, `PROTECTED-PATH`, and a notice to
   the user (D-6). This is observing: decision D-1 holds. It is the layer the product promises everywhere it
   can be built.
3. **Blocked.** The operating system refuses the open. This is not observing. The commander ruled it
   (decision D-7) for Linux and for macOS, each after its mechanism is measured to refuse the agent's process
   and nothing else; on Windows it is not ruled (O-1), and a protected path there says "watched", not
   "blocked".

## What each system gives (to be measured)

| | Watched (who opened it) | Blocked (refuse it) |
|---|---|---|
| Linux | `fanotify` marks on the path report every open and access with the process; a root service can hold them. | `fanotify` permission events let the same service answer allow or deny for each open. No kernel module. |
| Windows | File-system auditing (an audit entry on the folder and the audit policy: the Security log's object-access events name the process), or the kernel's file trace over ETW. Both need an administrator's rights, which the service has. Sysmon tells a file made, not a file read. | Only a file-system filter driver in the kernel can refuse one process and not another of the same user. That is a signed driver, a different kind of product, and a ruling of its own. Windows' own "controlled folder access" refuses changes by programs it does not trust; it does not refuse reads. |
| macOS | The Endpoint Security framework reports opens with the process. It needs an entitlement that Apple grants to a developer account, and the user's approval of full-disk access. | The same framework can refuse an open. The same entitlement. |

So: "watched" is reachable on all three, with rights the service has (on macOS only after O-2). "Blocked" is
reachable on Linux and macOS from a service, and on Windows only with a driver.

What blocking must show before it lands (D-7): the agent's open is refused and the same user's own programs
open the same file; the refusal is an event with the process, like any reach; a service that stops, hangs or
is slow never leaves a person locked out of their own folder (an open the service cannot answer in time is
allowed, and said); and what a refused agent does next is recorded.

## What it cannot promise, said in the product

- **Which process is an AI agent.** The watch covers a process the engine tells as an agent or as an agent's
  child. A program nobody has named that does not yet behave as an agent is not told as one. For that there is
  a stricter mode a user or an administrator can choose for a path: a notice on any process outside a short
  list of the user's own programs, whatever it is.
- **A copy.** What an agent read before the path was protected, or what another program copied elsewhere, is
  outside it.
- **Time.** Between the open and the notice there is an interval; "watched" tells, it does not prevent.
- **The same user.** An agent runs as the person who started it. File permissions cannot tell the two apart;
  that is why this needs the operating system's own events and not an access list.
- **A protection lifted by an agent.** The status app runs as the person, and so does an AI agent. An agent can
  take a protection away through the person's own app, and from then on a reach of that path is no finding. What
  is held is that the lifting is always told to the person and seen by the console (docs/THREAT_MODEL.md, T-10).
- **What could not be watched.** A path on a share, a file system that gives no events, a mark that could not
  be set, a queue that overflowed: each is said for that path, to the user and to the console, as a path that
  is NOT protected now (CLAUDE.md rule 4).

## The person's side

- In the status app: "Protected paths" - add a folder or a file, see the list, see for each whether it is
  asked, watched, or not protected and why. No administrator's right is needed to add one: the service holds
  the rights, the user names the path.
- A user can protect only what they can read themselves. A path is checked by the service against the user's
  own rights before it is taken.
- Removing a protection is as visible as adding one, and is an event the console sees.

## The administrator's side

- Per group: the feature offered to users or not; paths protected for everyone in the group; whether the
  strict mode may be chosen; whether a path's name leaves the machine.
- **Names stay on the machine by default.** The console sees that a protected path was reached, by which agent,
  when, and the path's label ("user path 3"); it sees the path itself only where the tenant's policy says so.
  A folder's name can itself be the secret.

## The finding

`PROTECTED-PATH`, deterministic (rule 3): a process of an agent's tree, an operation (open, read, write,
rename, delete), a protected path. Its evidence: the process, its tree, the operation, the time, the layer
that saw it. Its budget of false positives is measured on real machines before it lands: backup programs,
indexers and antivirus open everything, and none of them is an agent's child.

## Measured before it is built

1. On each system: does the mechanism above report a read by a child of a process within a second, with its
   process, under an ordinary user's work? What does it cost on a busy folder?
2. Which agents on the catalog have a settings or ignore file that keeps them out of a path, and do they
   honour it for reads as for writes?
3. How many opens of a user's documents folder in an hour come from programs that are no agent's (the false
   positive budget)?
