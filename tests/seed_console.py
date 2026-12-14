"""Seed a console's store by hand, for a look at its pages; not a test module (ADR-0003).

    PYTHONPATH=engine python -m raqib2.cli server init --db sqlite:///console.db --organisation "Example organisation"
    PYTHONPATH=engine python tests/seed_console.py --db sqlite:///console.db --code=CODE
    PYTHONPATH=engine python -m raqib2.cli server run --db sqlite:///console.db

From the tree's root: the engine is the tree's, under engine/, and is installed nowhere (ADR-0006 A-4).

It takes the first run with the code init printed, adds an analyst and an auditor, a second organisation with
an administrator of its own, and endpoints whose events the engine's own writer wrote: findings, a hole, a break
of a chain, and an endpoint gone silent. Every password is drawn at random and printed once; nothing here is a
default. Names are made up, of .example.
"""

import argparse
import os
import secrets
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [p for p in (os.path.dirname(HERE), HERE) if p not in sys.path]

import server_fixtures as fx   # noqa: E402
from raqib2.server import store, web   # noqa: E402


def account(s, tenant, name, role, at, who):
    password = secrets.token_urlsafe(12)
    salt = secrets.token_hex(web.SALT_BYTES)
    s.account_add(tenant, name, role, web.kdf(), salt, web.password_digest(password, salt), at,
                  (who, "account added: %s, as %s" % (name, role)))
    return password


def endpoint(s, tenant, folder, word, heard, beat, wanted, skip=()):
    name = "%s.example" % word
    s.endpoint_heard(tenant, name, fx.ENGINE_VERSION, "policy-3", ["the bytes of the connections"], heard, beat=beat)
    lines = fx.engine_lines(os.path.join(folder, word + ".jsonl"), word + "-run", word + "-host.example", beat,
                            wanted)
    for i, line in enumerate(lines):
        if i not in skip:
            s.take(tenant, name, line, heard)


def seed(url, code, provider_code=None):
    t = web.seconds(web.now())
    now, before = web.written(t), web.written(t - 7200)
    lines = []
    with store.open(url) as s, tempfile.TemporaryDirectory() as folder:
        admin = "admin-one"
        password = secrets.token_urlsafe(12)
        salt = secrets.token_hex(web.SALT_BYTES)
        owner, _dot, secret = code.partition(".")   # ADR-0023 decision 2: TENANT.CODE, as server init prints it
        made = s.first_run_take(store.digest_of(secret), admin, web.kdf(), salt, web.password_digest(password, salt),
                                now, (admin, "first run: the first administrator made"), tenant=owner)
        tenant, at = made["tenant"], "@" + made["suffix"]   # ADR-0008: name@suffix
        lines.append((admin + at, "administrator", password))
        lines.append(("analyst-one" + at, "analyst", account(s, tenant, "analyst-one", "analyst", now, admin)))
        lines.append(("auditor-one" + at, "auditor", account(s, tenant, "auditor-one", "auditor", now, admin)))
        endpoint(s, tenant, folder, "build-runner", now, 3600, [
            ("watch", now, None),
            ("finding", now, {"summary": "an agent wrote under a protected path", "path": "/srv/keys/deploy.pem"}),
            ("finding", now, {"summary": "unknown agent tree", "path": "/opt/agent/bin/run", "severity": "medium"}),
            ("hole", now, "the notifier did not answer")])
        endpoint(s, tenant, folder, "dev-laptop-7", now, 3600, [
            ("watch", now, None), ("watch", now, None), ("watch", now, None),
            ("finding", now, {"summary": "may reach the network", "path": "/usr/bin/python3", "severity": "low"})],
            skip=(1,))
        endpoint(s, tenant, folder, "lab-desktop-2", before, 60, [("watch", before, None)])
        other = store.new_tenant_id()
        s.tenant_add(other, "Second organisation", now, suffix="second")
        lines.append(("second-admin@second", "administrator",
                      account(s, other, "second-admin", "administrator", now, "provider")))
        if provider_code:   # ADR-0008 decision 3: the provider's first operator, by init --provider's second code
            password = secrets.token_urlsafe(12)
            salt = secrets.token_hex(web.SALT_BYTES)
            s.provider_take(store.digest_of(provider_code), "operator-one", web.kdf(), salt,
                            web.password_digest(password, salt), now)
            lines.append(("operator-one@" + store.PROVIDER_SUFFIX, "the provider's operator: its second factor is "
                          "turned on at its first sign-in", password))
    print("seeded: three endpoints of %s (one silent, one with a break of a chain), and a second organisation"
          % made["name"])
    for signs, role, password in lines:
        print("sign in as %r (%s), password %r" % (signs, role, password))
    return 0


def main(argv=None):
    top = argparse.ArgumentParser(description="Seed a console's store, for a look at its pages.")
    top.add_argument("--db", required=True, metavar="URL", help="a store made by raqib2 server init")
    top.add_argument("--code", required=True, help="the one-time code raqib2 server init printed")
    top.add_argument("--provider-code", help="the second code `raqib2 server init --provider` printed, for the "
                                             "provider's first operator")
    args = top.parse_args(argv)
    return seed(args.db, args.code, args.provider_code)


if __name__ == "__main__":
    sys.exit(main())
