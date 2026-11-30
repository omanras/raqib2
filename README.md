# Raqib 2

Raqib for an organisation: an agent on every machine that watches what AI agents do there, and a console on a
server of the organisation's own where an administrator sees the fleet, sets policy and investigates.

It is built on the engine of [Raqib](https://github.com/omanras/raqib) (public): the same deterministic rules,
the same event contract, the same rule that what could not be seen is said. Raqib watches one machine for the
person who owns it; Raqib 2 does it for many machines and the people answerable for them.

By hand, from a checkout - the engine is this tree's, under engine/, and is installed nowhere (ADR-0006); the
Python is one with the `server` and `test` extras of pyproject.toml installed:

    PYTHONPATH=engine python -m raqib2.cli server init --db sqlite:///console.db --organisation "Example organisation"
    PYTHONPATH=engine python tests/seed_console.py --db sqlite:///console.db --code=CODE
    PYTHONPATH=engine python -m raqib2.cli server run --db sqlite:///console.db
    PYTHONPATH=engine python -m raqib2.cli server run --db sqlite:///console.db --listen 0.0.0.0:8443 \
        --cert server.crt --key server.key --bundles dist/raqib2-VERSION-linux-server-cp3XY-MACHINE/endpoint
    PYTHON=python tools/gate.sh
    PYTHON=python tools/build.sh [--python 3.14 --fetch]

Status: design. Nothing here runs yet. Start with:

- [docs/DECISIONS.md](docs/DECISIONS.md) - what the commander decided, in his order, and what is still open
- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) - the parts, how they talk, what each must never do
- [docs/ROADMAP.md](docs/ROADMAP.md) - the phases, and what each must show on real machines before it lands
- [docs/specs/PROTECTED-PATHS.md](docs/specs/PROTECTED-PATHS.md) - folders and files an AI agent must not touch
- [CLAUDE.md](CLAUDE.md) - the rules of every build session

## Signing in (ADR-0008)

Each organisation has a short sign-in suffix of its own - small letters, digits and hyphens, one in the
installation - given at `server init --suffix SUFFIX` (made from its name where none is given) and shown to its
administrators on the Accounts page. A person signs in as `name@suffix` with the password, and nothing else is
asked; where the installation holds one organisation alone, the bare `name` is taken too. A suffix not known, a
name not known and a password not right get one answer at one cost.

A provider's installation is made by `server init --provider`, which prints a second one-time code beside the
organisation's: on the first-run page it makes the provider's first operator, who belongs to no organisation and
signs in as `name@provider`. An operator's second factor is asked from the first sign-in. The operators' page,
`/provider`, shows every customer - its name, its suffix, its endpoints, how many are silent, the alarms it holds -
read customer by customer, a page at a time, with a search by name. There an operator adds a customer (its name,
its suffix, and a one-time code for its first administrator, given on the first-run page), adds an operator, and
enters a customer: as an auditor by choosing it, or as an administrator by its own password, its code and a
reason. Each entry and each leaving is in that customer's own record, and every page says so while entered.
`install-server.sh` takes `--suffix SUFFIX` and `--provider` and passes them to `server init`; a store made
already keeps what it was made with, and init says so.

The second factor (RFC 6238, the standard library alone) is turned on from the console's "Second factor" page: a
key shown once, as text and as the `otpauth://` address an authenticator takes, confirmed by a code before it
counts, then ten spare codes for one use each, kept as digests. An organisation's administrator may require it of
every account (Accounts page). With it on, signing in asks its code on a page of its own, and adding an account,
making an enrolment token and the operators' acts ask it beside the password again. Not measured with a real
authenticator app: the codes are held to RFC 6238's own test vector in the tests.

The seed, for a look at the pages: `server init --provider ...`, then `tests/seed_console.py --db URL --code=CODE
--provider-code=SECOND`; it prints what to type to sign in.

### Recovery, keys and records (ADR-0008 Amendment A)

- The second factors' keys are sealed with a key of the server's own, outside the database:
  `raqib2 server factor-key --make FILE` makes it (0600; never written again), `server run --factor-key FILE` is
  given it, and `install-server.sh` makes it in the state (`/var/lib/raqib2/factor.key`) and names it in the unit. It
  is in no copy of the store: keep it with the organisation's backups of the database, or every second factor is lost
  with it. A console given none says that no second factor can be turned on.
- Turning a factor on asks the password again; turning it off asks the password and a code (or a spare code). An
  administrator resets another account's factor on the Accounts page; an operator removes another operator, or resets
  its factor, on the master page - never the last operator. For one locked out with nobody above,
  `raqib2 server factor-reset --db URL (--operator NAME | --account NAME)` is the server's own command, written in the
  record as such; `raqib2 server operator-code --db URL` makes a first operator's code where a provider has none.
- A new operator comes by a one-time code another operator makes, and chooses its own name and password on the
  first-run page. A customer's first administrator's code is good for seven days; the master page shows whether it was
  taken, and an operator withdraws it or makes another. `/first-run` answers the same in every installation.
- The installation keeps a chained record of its own - operators' sign-ins and sign-outs, operators made and removed,
  factors turned on, off and reset, customers and codes, the server's own commands - read by operators at
  `/provider/record`. A customer's record says when an account's password was right and its code was not.

