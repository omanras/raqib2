"""The command raqib2: `raqib2 --version`; `raqib2 db copy --from URL --to URL [--untested]` (ADR-0002, decision 4
and A-4); `raqib2 server init --db URL --organisation NAME` and `raqib2 server run --db URL [--listen ADDRESS:PORT]
[--cert FILE --key FILE | --origin URL]` (ADR-0003, decisions 2 and 3, A-3, B-3 and B-9).

Standard library only when it is imported: the server's modules, and their dependencies, are imported by the
command that needs them, so that `raqib2 --version` runs where only the standard library is. Every command that
opens a store ends 2 where the store cannot be used, and says why in the store's words.
"""

import argparse
import ipaddress
import os
import secrets
import sys
import urllib.parse

from raqib2 import __version__

LISTEN = "127.0.0.1:8443"   # decision 2: the loopback address, where no certificate is given
CODE_BYTES = 24             # the first run's one-time code: 192 random bits


def parser():
    top = argparse.ArgumentParser(prog="raqib2", description="Raqib for an organisation.")
    top.add_argument("--version", action="version", version="raqib2 %s" % __version__)
    commands = top.add_subparsers(dest="command", metavar="COMMAND")
    db = commands.add_parser("db", help="the server's store", description="The server's store.")
    db_commands = db.add_subparsers(dest="db_command", metavar="COMMAND")
    copy = db_commands.add_parser(
        "copy", help="copy the store into an empty database of a tested kind",
        description="Copy an installation's store into an empty database, table by table in bounded batches. The "
                    "source must be still; it is never written. It ends 0 only where all it compares agree, 1 "
                    "where one does not, 2 where it was refused or failed. A URL as sqlite:///raqib2.db.")
    copy.add_argument("--from", dest="source", required=True, metavar="URL", help="the store copied from")
    copy.add_argument("--to", dest="target", required=True, metavar="URL", help="the empty database copied to")
    copy.add_argument("--untested", action="store_true",
                      help="copy into a kind of database written for and NOT tested")
    server = commands.add_parser("server", help="the console", description="The console, a web system.")
    server_commands = server.add_subparsers(dest="server_command", metavar="COMMAND")
    init = server_commands.add_parser(
        "init", help="make the store, the organisation and the first run's one-time code",
        description="Make the store in an empty database, with the organisation (the first tenant), and print "
                    "the one-time code of the console's first run, once; the store keeps only its digest.")
    init.add_argument("--db", required=True, metavar="URL", help="the empty database, as sqlite:///raqib2.db")
    init.add_argument("--organisation", required=True, metavar="NAME", help="the organisation's name")
    run = server_commands.add_parser(
        "run", help="serve the console",
        description="Serve the console. Without a certificate it listens on a loopback address alone; it "
                    "refuses any other address without one. Behind the organisation's own proxy, --origin says "
                    "the https address a browser sees.")
    run.add_argument("--db", required=True, metavar="URL", help="the store, made by raqib2 server init")
    run.add_argument("--listen", default=LISTEN, metavar="ADDRESS:PORT",
                     help="an address and a port, as %s or [::1]:8443 (default %s)" % (LISTEN, LISTEN))
    run.add_argument("--cert", metavar="FILE", help="the console's certificate (PEM)")
    run.add_argument("--key", metavar="FILE", help="its private key (PEM)")
    run.add_argument("--origin", metavar="URL",
                     help="the https address a browser sees in front of the organisation's own proxy")
    return top


def _server_modules(command):
    try:
        from raqib2.server import store, web
    except ImportError as exc:
        print("raqib2 %s: the server's dependencies are not installed (the `server` extra): %s" % (
            command, exc.name), file=sys.stderr)
        return None
    return store, web


def listen_of(text):
    """(an address, a port) of ADDRESS:PORT - an address, never a name - or a ValueError in words."""
    host, colon, port = text.rpartition(":")
    if not colon or not port.isdigit() or not 0 < int(port) < 65536:
        raise ValueError("--listen: an address and a port, as %s" % LISTEN)
    if host.startswith("[") and host.endswith("]"):
        host = host[1:-1]
    try:
        address = ipaddress.ip_address(host)
    except ValueError:
        raise ValueError("--listen: an address, not a name: %r" % host) from None
    return address, int(port)


def origin_of(text):
    """B-3: the https origin a browser sees (scheme and host, a port where given, nothing after), or ValueError."""
    parts = urllib.parse.urlsplit(text)
    if (parts.scheme != "https" or not parts.netloc or "@" in parts.netloc or parts.path not in ("", "/")
            or parts.query or parts.fragment):
        raise ValueError("--origin: the https address a browser sees, scheme and host alone")
    return parts.scheme + "://" + parts.netloc.lower()


def server_init(args):
    modules = _server_modules("server init")
    if modules is None:
        return 2
    store, web = modules
    try:
        s = store.make(args.db)
    except store.StoreError as exc:
        print("raqib2 server init: refused: %s" % exc, file=sys.stderr)
        return 2
    code = secrets.token_urlsafe(CODE_BYTES)
    try:
        s.tenant_add(store.new_tenant_id(), args.organisation, web.now(), code=store.digest_of(code))
    except store.StoreError as exc:
        print("raqib2 server init: refused: %s" % exc, file=sys.stderr)
        return 2
    finally:
        s.close()
    print("raqib2 server init: the store is made, and holds the organisation. Its first administrator is made on "
          "the console's first-run page with this one-time code - shown once, kept nowhere but as its digest:")
    print(code)
    return 0


def server_run(args):
    try:
        address, port = listen_of(args.listen)
        origin = origin_of(args.origin) if args.origin is not None else None
    except ValueError as exc:
        print("raqib2 server run: refused: %s" % exc, file=sys.stderr)
        return 2
    if (args.cert is None) != (args.key is None):
        print("raqib2 server run: refused: a certificate and its key, both or neither", file=sys.stderr)
        return 2
    if origin is not None and args.cert is not None:
        print("raqib2 server run: refused: --origin is for a proxy that holds the certificate; give one or the "
              "other", file=sys.stderr)
        return 2
    if args.cert is None and not address.is_loopback:
        print("raqib2 server run: refused: without a certificate the console listens on a loopback address "
              "alone (decision 2), and %s is not one" % address, file=sys.stderr)
        return 2
    for path in (args.cert, args.key):
        if path is not None and not os.path.isfile(path):
            print("raqib2 server run: refused: no file at %s" % path, file=sys.stderr)
            return 2
    modules = _server_modules("server run")
    if modules is None:
        return 2
    store, web = modules
    try:
        store.open_source(args.db).close()
        s = store.open(args.db)
    except store.StoreError as exc:
        print("raqib2 server run: refused: %s (a store is made by raqib2 server init)" % exc, file=sys.stderr)
        return 2
    where = "%s:%d" % ("[%s]" % address if address.version == 6 else address, port)
    shown = ("https" if args.cert else "http") + "://" + where + "/"
    if origin is not None:
        print("raqib2 server run: %s on the loopback address alone, behind the proxy a browser reaches at %s"
              % (shown, origin))
    elif args.cert is None:
        print("raqib2 server run: %s on the loopback address alone: no certificate was given, so nobody but "
              "this machine reaches it" % shown)
    else:
        print("raqib2 server run: %s with the certificate given" % shown)
    try:
        web.serve(web.app(s, origin=origin), str(address), port, args.cert, args.key, origin=origin)
    except ValueError as exc:
        print("raqib2 server run: refused: %s" % exc, file=sys.stderr)
        return 2
    finally:
        s.close()
    return 0


def main(argv=None):
    args = parser().parse_args(argv)
    if args.command == "db" and args.db_command == "copy":
        try:
            from raqib2.server import copy
        except ImportError as exc:
            print("raqib2 db copy: the server's dependencies are not installed (the `server` extra, and the "
                  "driver of each database in its own): %s" % exc.name, file=sys.stderr)
            return 2
        return copy.copy(args.source, args.target, untested=args.untested)
    if args.command == "server" and args.server_command == "init":
        return server_init(args)
    if args.command == "server" and args.server_command == "run":
        return server_run(args)
    parser().print_help(sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
