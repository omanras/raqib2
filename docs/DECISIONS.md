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

## Open, for the commander

- **O-1 How far D-5 goes.** Telling that an agent touched a protected path is observing (D-1 holds). Keeping
  the agent from touching it is blocking, which D-1 excludes until ruled. The design builds the first and the
  agent's own settings (an agent that honours a deny list is asked through it), and leaves blocking by the
  operating system for a ruling: Linux and macOS can do it from a service; Windows needs a kernel driver.
- **O-2 Signing.** A Windows installer without a warning needs a code-signing certificate; a macOS package
  needs an Apple Developer account, notarisation, and for deep monitoring an entitlement Apple grants.
  These are the commander's to obtain. Until then the builds are unsigned and say so.
- **O-3 The licence** of this repository.
- **O-4 Splunk on the rig.** Running Splunk's trial container in CI means accepting its licence terms under
  the commander's account (asked 2026-11-20 for Raqib, still open). Until yes, Splunk content is written from
  documentation and said as not run.
