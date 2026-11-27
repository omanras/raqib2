# Decisions

What the commander decided, dated, in his order. A decision is changed only by a later entry here. Each names
what it is for and what it must not touch.

## 2026-11-26 - the founding order

The commander opened this repository and asked for a new Raqib at the level of an organisation: an agent on the
endpoint as an EDR has one, with a status the end user can see; the main console on a server of its own, where
an administrator signs in and configures; easy to use and to install; Linux, macOS and Windows; as a real
product of a large company; able to help with forensics and incident response; easy to connect to an XDR and
a SIEM. He approved the Table's four recommendations (D-1 to D-4) and added two features (D-5, D-6).

- **D-1 Observe first.** Raqib 2 watches, judges and tells. It does not stop, kill, isolate or block.
  FOR: an organisation can install it beside what it already runs without a new thing that can break work.
  MUST NOT TOUCH: any response action is a later decision, made for a named mechanism, after it is measured.
- **D-2 Many tenants from the first day.** Every record belongs to a tenant; one server can serve several
  organisations, each seeing only its own. FOR: a provider can run it for its customers. MUST NOT TOUCH: a
  single organisation installs it as one tenant and sees no tenancy at all.
- **D-3 Raqib stays public; Raqib 2 is private and uses its engine.** What the engine sees and judges is
  improved in the public repository and arrives here by a pinned version. FOR: one engine, measured once.
  MUST NOT TOUCH: nothing of this repository's server, policy or tenancy goes back into the public one unless
  the commander says so.
- **D-4 The order of building.** First a server, enrolment, an agent on Windows and on Linux, the fleet's
  state and findings, and an output to Splunk. Then macOS and investigation. Then single sign-on and the rest
  of an organisation's needs. docs/ROADMAP.md holds it.
- **D-5 Protected paths.** An end user can name a folder or a file that no AI agent may touch or look at. An
  administrator can switch the feature on or off for the users of a group. FOR: a person keeps what is theirs
  out of an agent's reach without asking anyone. docs/specs/PROTECTED-PATHS.md holds the design, and what each
  operating system lets it promise.
- **D-6 The user is told.** When something is detected on a machine, its user gets a notice. FOR: the person
  at the machine is the first who can say "that was not me". An administrator's policy says which findings
  are shown (see ARCHITECTURE, "What the user sees").

## 2026-11-26 - how far protected paths go (the commander: "I agree with your proposal")

- **D-7 Protected paths: asked and watched everywhere; blocked on Linux and macOS after it is measured;
  Windows apart.** The layers "asked" and "watched" (docs/specs/PROTECTED-PATHS.md) are built on the three
  systems. The layer "blocked" - the operating system refusing an AI agent's open of a protected path - is
  approved for Linux and for macOS, each after its mechanism is measured on a real machine and found to
  refuse the agent's process and nothing else. FOR: where a service can keep an agent out of a person's
  folder without a kernel driver, it does. MUST NOT TOUCH: D-1 for everything else - this is the one
  mechanism ruled, it refuses an open of a path a person or an administrator protected, and it stops, kills
  and isolates nothing; a path whose blocking could not be set is said as watched only, never as blocked.
  Blocking on Windows needs a signed driver in the kernel: a decision of its own, not made (O-1).

## Open, for the commander

- **O-1 Blocking a protected path on Windows.** It needs a file-system filter driver in the kernel, signed
  through Microsoft: a product of another kind. Until ruled, a protected path on Windows is asked and
  watched, and says so.
- **O-2 Signing.** A Windows installer without a warning needs a code-signing certificate; a macOS package
  needs an Apple Developer account, notarisation, and for deep monitoring an entitlement Apple grants.
  These are the commander's to obtain. Until then the builds are unsigned and say so.
- **O-3 The licence** of this repository.
- **O-4 Splunk on the rig.** Running Splunk's trial container in CI means accepting its licence terms under
  the commander's account (asked 2026-11-20 for Raqib, still open). Until yes, Splunk content is written from
  documentation and said as not run.
- **O-5 The package key.** The endpoint's service will take code from a server only when it is signed by a key
  of the product's own, apart from O-2 (docs/THREAT_MODEL.md, T-8). Who holds that key, on what, and who may
  sign with it. Until it exists no update travels from a server; an organisation updates as it installed.
- **O-6 Told or not.** Whether a person may be watched without being told at all: a policy may silence notices
  (ARCHITECTURE); whether the status app still shows that the service runs, and whether an administrator may
  hide it, is not ruled (docs/THREAT_MODEL.md, T-16). The Table recommends: it always shows; no hidden mode.
- **O-7 Secrets in command lines.** Whether a tenant's policy may mask part of a command before it leaves the
  endpoint, and its costs to the chain's check, to collections and to exports (docs/THREAT_MODEL.md, T-11).
