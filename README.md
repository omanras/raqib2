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
