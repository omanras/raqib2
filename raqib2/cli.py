"""The command raqib2: `raqib2 --version`; `raqib2 db copy --from URL --to URL [--untested]` (ADR-0002, decision 4
and A-4); `raqib2 server init --db URL --organisation NAME` and `raqib2 server run --db URL [--listen ADDRESS:PORT]
[--cert FILE --key FILE | --origin URL]` (ADR-0003, decisions 2 and 3, A-3, B-3 and B-9); `raqib2 agent enrol
--server URL (--token TOKEN | --token-file FILE | RAQIB2_TOKEN) [--name NAME] [--ca FILE]`, `raqib2 agent run [--once]` and `raqib2 agent status`
(ADR-0004, decisions 2 and 6: the endpoint's side, raqib2/agent.py, the standard library alone); `raqib2 agent
service --home DIR` (ADR-0005, decision 1: the endpoint's one service, raqib2/service.py, the standard library
alone). ADR-0005 decision 4: `server init` and `server run` read the database's URL from the variable RAQIB2_DB
where --db is not given, so that a URL that holds a password need not stand on a command line others can read;
`server init --unless-made` makes nothing, and prints no code, where the store is made already.

Standard library only when it is imported: the server's modules, and their dependencies, are imported by the
command that needs them, so that `raqib2 --version` runs where only the standard library is. Every command that
opens a store ends 2 where the store cannot be used, and says why in the store's words.
"""

import argparse
import ipaddress
import os
import secrets
import stat
import sys
import urllib.parse

from raqib2 import __version__

DB_VARIABLE = "RAQIB2_DB"   # ADR-0005 decision 4: the database's URL, off the command line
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
    init.add_argument("--db", metavar="URL", help="the empty database, as sqlite:///raqib2.db (default: the "
                                                  "variable %s)" % DB_VARIABLE)
    init.add_argument("--db-file", metavar="FILE",
                      help="a file whose first line is the database's URL, so that the URL stands on no command "
                           "line (ADR-0005 A-2; a regular file 0600 at most)")
    init.add_argument("--unless-made", action="store_true",
                      help="where the store is made already, say so and end 0, with no code (an install run again)")
    init.add_argument("--organisation", required=True, metavar="NAME", help="the organisation's name")
    init.add_argument("--suffix", metavar="SUFFIX", help="the organisation's sign-in suffix: its people sign in as "
                      "NAME@SUFFIX (ADR-0008; default: made from its name)")
    init.add_argument("--provider", action="store_true",
                      help="a provider's installation: a second one-time code, for the provider's first operator, "
                           "who signs in as NAME@provider and has the master page of all its customers")
    run = server_commands.add_parser(
        "run", help="serve the console",
        description="Serve the console. Without a certificate it listens on a loopback address alone; it "
                    "refuses any other address without one. Behind the organisation's own proxy, --origin says "
                    "the https address a browser sees.")
    run.add_argument("--db", metavar="URL", help="the store, made by raqib2 server init (default: the variable "
                                                 "%s)" % DB_VARIABLE)
    run.add_argument("--db-file", metavar="FILE",
                      help="a file whose first line is the database's URL, so that the URL stands on no command "
                           "line (ADR-0005 A-2; a regular file 0600 at most)")
    run.add_argument("--listen", default=LISTEN, metavar="ADDRESS:PORT",
                     help="an address and a port, as %s or [::1]:8443 (default %s)" % (LISTEN, LISTEN))
    run.add_argument("--cert", metavar="FILE", help="the console's certificate (PEM)")
    run.add_argument("--key", metavar="FILE", help="its private key (PEM)")
    run.add_argument("--bundles", metavar="DIR",
                     help="the folder of the endpoint's bundle of this number, which the Enrolment page's 'Add a "
                          "machine' serves (ADR-0007; install-server.sh places it in the state)")
    run.add_argument("--origin", metavar="URL",
                     help="the https address a browser sees in front of the organisation's own proxy")
    agent = commands.add_parser("agent", help="the endpoint's agent: enrol, send, say its status",
                                description="The endpoint's agent: it sends the engine's own lines to the console.")
    agent_commands = agent.add_subparsers(dest="agent_command", metavar="COMMAND")
    home = {"default": None, "metavar": "DIR", "help": "the agent's own folder: its state and its credential "
                                                       "(default ~/.raqib2-agent)"}
    enrol = agent_commands.add_parser(
        "enrol", help="enrol this endpoint with a token an administrator made",
        description="Enrol this endpoint with an enrolment token made on the console's Enrolment page. The "
                    "credential the server answers is kept in a file others cannot read (mode 0600).")
    enrol.add_argument("--server", required=True, metavar="URL",
                       help="the console's https address (plain http for a loopback address alone)")
    enrol.add_argument("--token", metavar="TOKEN",
                       help="the enrolment token, shown once (a command line others on this machine may read: "
                            "--token-file or the variable RAQIB2_TOKEN keep it off it)")
    enrol.add_argument("--token-file", metavar="FILE", help="a file whose first line is the enrolment token")
    enrol.add_argument("--name", metavar="NAME", help="the endpoint's name (the machine's own unless said)")
    enrol.add_argument("--ca", metavar="FILE", help="the certificates the console's is verified by (PEM)")
    enrol.add_argument("--events", metavar="FILE",
                       help="the engine's event file (default ~/.raqib/host/events.jsonl, the watch --host's)")
    enrol.add_argument("--home", **home)
    send = agent_commands.add_parser(
        "run", help="send the engine's lines and beat",
        description="Read the engine's own event file from the cursor, send its lines in batches and beat. "
                    "Offline it waits, and loses nothing: the engine's file is the queue. It does not start "
                    "the engine.")
    send.add_argument("--once", action="store_true", help="one pass, then end (0 sent, 1 not, 3 withdrawn)")
    send.add_argument("--beat", type=int, default=60, metavar="SECONDS", help="the beat, 10 to 3600 (default 60)")
    send.add_argument("--policy", default="none", metavar="WORD", help="the policy's version it says")
    send.add_argument("--blind", action="append", metavar="TEXT", help="a thing this endpoint cannot see")
    send.add_argument("--events", metavar="FILE", help="the engine's event file, if not the one enrolled with")
    send.add_argument("--home", **home)
    service = agent_commands.add_parser(
        "service", help="the endpoint's one service: the engine's watch as a child, and the sender beside it",
        description="Run the engine's own host watch as a child, its home inside the agent's, start it again when "
                    "it dies - each death a gap said at once - and send its lines beside it. At its stop it stops "
                    "its child and says so in its last beat. It stops nothing else.")
    service.add_argument("--beat", type=int, default=60, metavar="SECONDS", help="the beat, 10 to 3600 (default 60)")
    service.add_argument("--policy", default="none", metavar="WORD", help="the policy's version it says")
    service.add_argument("--blind", action="append", metavar="TEXT", help="a thing this endpoint cannot see")
    service.add_argument("--home", **home)
    status = agent_commands.add_parser("status", help="say the agent's status, from its state file alone",
                                       description="Say, from the state file alone: the server and the name, "
                                                   "last sent, the server's last answer, lines waiting, the last "
                                                   "fault.")
    status.add_argument("--home", **home)
    move = agent_commands.add_parser(
        "server", help="change where an enrolled agent sends (ADR-0005 C-7), its credential kept",
        description="Change where an enrolled agent sends: the console's new address, judged as at enrolment, and "
                    "the certificates it is verified by (the system's store where --ca is not given). The "
                    "credential is kept; status says the change.")
    move.add_argument("--server", required=True, metavar="URL",
                      help="the console's https address (plain http for a loopback address alone)")
    move.add_argument("--ca", metavar="FILE", help="the certificates the console's is verified by (PEM)")
    move.add_argument("--home", **home)
    return top


def agent_main(args):
    from raqib2 import agent
    if args.home is None:
        args.home = agent.HOME
    if args.agent_command in ("run", "service") and not 10 <= args.beat <= 3600:
        print("raqib2 agent %s: refused: --beat: 10 to 3600 seconds" % args.agent_command, file=sys.stderr)
        return 2
    if args.agent_command == "service":
        from raqib2 import service
        return service.main(args)
    return agent.main(args)


DB_FILE_MOST = 4096   # ADR-0005 A-2: the bytes of a --db-file read at most


def db_of(args, command):
    """--db, --db-file FILE (the URL on its first line: ADR-0005 A-2, so that it stands on no command line; a
    regular file is refused where others can read it), or the variable DB_VARIABLE; None (said) where none is."""
    given = [w for w, v in (("--db", args.db), ("--db-file", getattr(args, "db_file", None))) if v is not None]
    if len(given) > 1:
        print("raqib2 %s: refused: the database: --db or --db-file, not both" % command, file=sys.stderr)
        return None
    url = args.db
    if getattr(args, "db_file", None) is not None:
        try:
            if args.db_file == "-":
                # The input already open, never its path: a process whose user was changed may not open
                # /dev/stdin again (measured on Ubuntu 26.04: "Permission denied", and no store was made).
                data = sys.stdin.buffer.read(DB_FILE_MOST + 1)
            else:
                with open(args.db_file, "rb") as handle:
                    st = os.fstat(handle.fileno())
                    if os.name != "nt" and stat.S_ISREG(st.st_mode) and st.st_mode & 0o077:
                        raise ValueError("it can be read by others (mode %o): 0600 at most" % (st.st_mode & 0o777))
                    data = handle.read(DB_FILE_MOST + 1)
            if len(data) > DB_FILE_MOST:
                raise ValueError("longer than %d bytes" % DB_FILE_MOST)
            url = data.decode("utf-8").splitlines()[0].strip() if data.strip() else ""
        except (OSError, ValueError, UnicodeDecodeError) as exc:
            print("raqib2 %s: refused: --db-file: %s" % (command, exc), file=sys.stderr)
            return None
        url = url or None
    elif url is None:
        url = os.environ.get(DB_VARIABLE, "").strip() or None
    if url is None:
        print("raqib2 %s: refused: the database: --db URL, --db-file FILE or the variable %s" % (command, DB_VARIABLE),
              file=sys.stderr)
    return url


def _server_modules(command):
    try:
        from raqib2.server import store, web
    except ImportError as exc:
        if exc.name == "raqib":   # ADR-0006 A-4: the engine is installed from the bundle, or found in engine/
            print("raqib2 %s: the engine (raqib) cannot be imported: it is installed from the bundle beside raqib2, "
                  "or, from a checkout, found by PYTHONPATH=engine" % command, file=sys.stderr)
            return None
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
    args.db = db_of(args, "server init")
    if args.db is None:
        return 2
    if args.unless_made:
        try:
            store.open_source(args.db).close()
        except store.StoreError:
            pass
        else:
            print("raqib2 server init: the store is made already; nothing is made and no one-time code is printed "
                  "(it was printed once, when the store was made)")
            if args.suffix is not None or args.provider:
                print("raqib2 server init: --suffix and --provider are taken only when the store is made: the store "
                      "keeps the suffix and the provider it was made with")
            return 0
    try:
        s = store.make(args.db)
    except store.StoreError as exc:
        print("raqib2 server init: refused: %s" % exc, file=sys.stderr)
        return 2
    code, second = secrets.token_urlsafe(CODE_BYTES), secrets.token_urlsafe(CODE_BYTES)
    try:
        tenant = store.new_tenant_id()
        s.tenant_add(tenant, args.organisation, web.now(), code=store.digest_of(code), suffix=args.suffix)
        suffix = s.tenant(tenant)["suffix"]
        if args.provider:
            s.provider_add(store.digest_of(second), web.now())
    except store.StoreError as exc:
        print("raqib2 server init: refused: %s (nothing of it can be used: give an empty database again)" % exc,
              file=sys.stderr)
        return 2
    finally:
        s.close()
    print("raqib2 server init: the organisation's people sign in as NAME@%s (ADR-0008), or by the name alone while "
          "it is the installation's one organisation" % suffix)
    if args.provider:
        print("raqib2 server init: the provider's first operator, who signs in as NAME@%s and has the master page, is "
              "made on the console's first-run page with this one-time code - shown once, kept nowhere but as its "
              "digest:" % store.PROVIDER_SUFFIX)
        print(second)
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
    args.db = db_of(args, "server run")
    if args.db is None:
        return 2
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
        web.serve(web.app(s, origin=origin, cert=args.cert, listen=(str(address), port), bundles=args.bundles),
                  str(address), port, args.cert, args.key, origin=origin)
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
    if args.command == "agent" and args.agent_command in ("enrol", "run", "status", "service", "server"):
        return agent_main(args)
    parser().print_help(sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
