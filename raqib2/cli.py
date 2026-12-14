"""The command raqib2: `raqib2 --version`; `raqib2 db copy --from URL --to URL [--untested]` (ADR-0002, decision 4
and A-4); `raqib2 server init --db URL --organisation NAME` and `raqib2 server run --db URL [--listen ADDRESS:PORT]
[--cert FILE --key FILE | --origin URL]` (ADR-0003, decisions 2 and 3, A-3, B-3 and B-9); `raqib2 agent enrol
--server URL (--token TOKEN | --token-file FILE | RAQIB2_TOKEN) [--name NAME] [--ca FILE]`, `raqib2 agent run [--once]` and `raqib2 agent status`
(ADR-0004, decisions 2 and 6: the endpoint's side, raqib2/agent.py, the standard library alone); `raqib2 agent
service --home DIR` (ADR-0005, decision 1: the endpoint's one service, raqib2/service.py, the standard library
alone). ADR-0005 decision 4: `server init` and `server run` read the database's URL from the variable RAQIB2_DB
where --db is not given, so that a URL that holds a password need not stand on a command line others can read;
`server init --unless-made` makes nothing, and prints no code, where the store is made already.

ADR-0013: `server run --state DIR [--unit-restarts]` - the state's folder, in which the installation's settings made
on the console are kept (raqib2/server/installation.py); at a start they rule over the unit's arguments, and what
cannot be taken of them falls back, each fall-back said with an alarm; where the page asks it, the console ends itself
with installation.END, for its unit to start it again (said to it by --unit-restarts). `server forget --state DIR`, the
shell's way back: the settings made on the console put aside, so that the unit's arguments rule again (decision 8).
Decision 9: the agent's --policy word, which no longer set anything, is out of its command line.
ADR-0015 decision 6: `raqib2 status [--keep]`, the person's status app (raqib2/notice.py), run as the person.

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
import time
import urllib.parse

from raqib2 import __version__

DB_VARIABLE = "RAQIB2_DB"   # ADR-0005 decision 4: the database's URL, off the command line
END_CODE = 75               # ADR-0013 decision 7: the service ended itself, for its unit to start it again
LISTEN = "127.0.0.1:8443"   # decision 2: the loopback address, where no certificate is given
CODE_BYTES = 24             # the first run's one-time code: 192 random bits
CHECK_OLDER, CHECK_NONE = 3, 4   # ADR-0017 A-1: `server upgrade-store --check`'s words for the installer, as codes
UNDONE = "--cannot-be-undone"   # ADR-0017 B-3: the flag without which the move changes nothing
WEEKDAYS = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")   # ADR-0018 decision 11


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
    verify = commands.add_parser(
        "verify", help="check a case's archive offline",
        description="Check a case's archive (ADR-0017 decision 11) offline, on the standard library alone: the names "
                    "against its manifest, each file's SHA-256, each kept line's digest, the findings' chain over the "
                    "case's range, the record's lines; with an endpoint's own file, its runs' chain values and its "
                    "kept lines among those counted. It says the manifest's SHA-256, to be compared with the one "
                    "received by another road. It ends 0 where it agrees, 1 where it does not, 2 where it cannot be "
                    "read.")
    verify.add_argument("archive", metavar="ARCHIVE", help="the archive, as the console gave it")
    verify.add_argument("--file", nargs=2, action="append", default=[], metavar=("ENDPOINT", "FILE"),
                        help="an endpoint's own engine's file, collected from it (repeated for each endpoint)")
    verify.add_argument("--digest", metavar="SHA256", help="the manifest's SHA-256 as received by another road")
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
    init.add_argument("--zone", metavar="ZONE",
                      help="the organisation's own time zone, by its name in the common list, as Asia/Muscat: where "
                           "its reports' days, weeks and months begin (ADR-0018; default UTC); the provider's too, "
                           "with --provider. What is kept stays in the server's one time")
    init.add_argument("--week-start", metavar="DAY", choices=WEEKDAYS,
                      help="the day its week begins: %s (default monday)" % ", ".join(WEEKDAYS))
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
    run.add_argument("--factor-key", metavar="FILE",
                     help="the server's own key that seals second factors (ADR-0008 A-5): a file outside the "
                          "database, read by the service alone (0600 at most); made by `raqib2 server factor-key`. "
                          "Without it no second factor is turned on, nor read")
    run.add_argument("--state", metavar="DIR",
                     help="the state's folder (ADR-0013): the installation's settings made on the console are kept "
                          "in a closed folder of it, and rule over these arguments at a start. Without it nothing of "
                          "them is set on the console, and its page says so")
    run.add_argument("--unit-restarts", action="store_true",
                     help="its unit starts the service again when it ends itself with code %d (ADR-0013 decision 7): "
                          "the page may offer that start" % END_CODE)
    forget = server_commands.add_parser(
        "forget", help="forget the installation's settings made on the console: the unit's arguments rule again",
        description="ADR-0013 decision 8, the shell's way back: the installation's settings made on the console - "
                    "its certificate and key, its address and port, its proxy, what new machines are given - are put "
                    "aside in the state's folder, closed as they were, so that the unit's arguments rule at the "
                    "service's next start (systemctl restart raqib2-server.service), which writes it in the record.")
    forget.add_argument("--state", required=True, metavar="DIR", help="the state's folder, as the unit names it")
    key = server_commands.add_parser(
        "factor-key", help="make the server's own key that seals second factors, in a new file",
        description="Make the server's own key that seals second factors (ADR-0008 A-5) in a new file, 0600; a "
                    "file that is there is never written again. It is in no copy of the store: keep it with the "
                    "organisation's backups of the database, or every second factor is lost with it.")
    key.add_argument("--make", required=True, metavar="FILE", help="the new file")
    for name, said in (("factor-reset", "reset the second factor of one locked out with nobody above"),
                       ("operator-code", "a one-time code for the provider's operator, where it has none"),
                       ("sso-off", "turn one organisation's single sign-on off, at the server's own machine")):
        command = server_commands.add_parser(name, help=said, description=(
            "ADR-0008 A-2, the server's own command, written in the record as such. factor-reset: the second factor "
            "of the last operator (--operator NAME), or of the one administrator of an installation with no "
            "provider (--account NAME). operator-code: where the installation has a provider and no operator, a "
            "one-time code for a first operator, good for seven days. sso-off (ADR-0022 A-10): one organisation's "
            "single sign-on turned off (--organisation SUFFIX; none where the installation holds one alone), every "
            "session its provider made ended, a line of its record and a finding with an alarm."))
        if name == "sso-off":
            command.add_argument("--organisation", metavar="SUFFIX", help="the organisation's sign-in suffix")
        command.add_argument("--db", metavar="URL", help="the store (default: the variable %s)" % DB_VARIABLE)
        command.add_argument("--db-file", metavar="FILE", help="a file whose first line is the database's URL")
        if name == "factor-reset":
            who = command.add_mutually_exclusive_group(required=True)
            who.add_argument("--operator", metavar="NAME", help="the last operator")
            who.add_argument("--account", metavar="NAME", help="the one administrator (NAME or NAME@SUFFIX)")
    upgrade = server_commands.add_parser(
        "upgrade-store", help="move the store forward to this number's form: the one road that does",
        description="ADR-0017 A-1: move the store forward to this number's form - the one road that does; the "
                    "console's run and every other command refuse a store of an older form. It names the database, "
                    "says before it begins that the move cannot be undone and that the number before will not open "
                    "the store again, and says each step: from which form to which, what it made and filled, how "
                    "long. It refuses a store newer than this number, a store under a copy's mark, and a database "
                    "that holds no store. It ends 0 where the store is of this number's form (moved, or already), 1 "
                    "where a step failed (the steps before it are kept; that one left nothing), 2 where it was "
                    "refused. --check reads the form and changes nothing: 0 this number's form, %d older (to be "
                    "moved), %d no store (to be made by server init), 2 refused. ADR-0017 B-3: it moves a store only "
                    "where %s is given; without it, it says what it would do, changes nothing and ends %d." % (
                        CHECK_OLDER, CHECK_NONE, UNDONE, CHECK_OLDER))
    upgrade.add_argument("--db", metavar="URL", help="the store (default: the variable %s)" % DB_VARIABLE)
    upgrade.add_argument("--db-file", metavar="FILE", help="a file whose first line is the database's URL (- : the "
                                                           "input)")
    upgrade.add_argument("--check", action="store_true", help="read the store's form and change nothing")
    upgrade.add_argument(UNDONE, action="store_true", dest="cannot_be_undone",
                         help="ADR-0017 B-3: move it, knowing that the move cannot be undone; without this flag it "
                              "says what it would do and changes nothing (code %d)" % CHECK_OLDER)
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
    send.add_argument("--blind", action="append", metavar="TEXT", help="a thing this endpoint cannot see")
    send.add_argument("--events", metavar="FILE", help="the engine's event file, if not the one enrolled with")
    send.add_argument("--home", **home)
    service = agent_commands.add_parser(
        "service", help="the endpoint's one service: the engine's watch as a child, and the sender beside it",
        description="Run the engine's own host watch as a child, its home inside the agent's, start it again when "
                    "it dies - each death a gap said at once - and send its lines beside it. At its stop it stops "
                    "its child and says so in its last beat. It stops nothing else.")
    service.add_argument("--beat", type=int, default=60, metavar="SECONDS", help="the beat, 10 to 3600 (default 60)")
    service.add_argument("--blind", action="append", metavar="TEXT", help="a thing this endpoint cannot see")
    service.add_argument("--home", **home)
    service.add_argument("action", nargs="?", choices=("run", "status"),
                         help="Windows (ADR-0010 C-2, C-3): run - the service's process, as the service manager runs "
                              "it; status - the service read and said")
    service.set_defaults(policy="none")   # ADR-0013 decision 9: no word on the command line; the service holds its own
    install = agent_commands.add_parser(
        "install", help="install the endpoint on Windows (ADR-0010 C-4), from the unpacked bundle, as an administrator",
        description="Install the endpoint on Windows: the state's folder made closed, the bundle's code copied and "
                    "held to its list and judged, the service made and read back, the enrolment (or --later), the "
                    "service started and read as running; at the first that fails what was made is removed.")
    install.add_argument("--server", metavar="URL", help="the console's https address")
    install.add_argument("--token-file", metavar="FILE", help="a file whose first line is the enrolment token")
    install.add_argument("--later", action="store_true", help="install, and enrol later")
    install.add_argument("--ca", metavar="FILE", help="the certificates the console's is verified by (PEM)")
    install.add_argument("--system-store", action="store_true",
                         help="the console is verified by this machine's own store alone")
    install.add_argument("--name", metavar="NAME", help="the endpoint's name (the machine's own unless said)")
    install.add_argument("--no-autostart", action="store_true",   # ADR-0015 C-3
                         help="write no start of `raqib2 status --keep` at sign-in (the machine's Run key)")
    uninstall = agent_commands.add_parser(
        "uninstall", help="uninstall the endpoint on Windows (ADR-0010 C-4), as an administrator",
        description="Stop and remove the service (ours alone) and the code; the state is left unless --purge.")
    uninstall.add_argument("--purge", action="store_true", help="remove the state's folder too, where it is ours")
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
    judge = agent_commands.add_parser(
        "judge", help="judge a thing's owner and list as the agent judges its own (Windows; ADR-0010 B-5)",
        description="Read a file's or a folder's owner and access list by the system's calls and judge them as the "
                    "agent judges its own: 0 where accepted, 2 where refused - a link, a list that cannot be read, "
                    "an owner not trusted, or anyone else allowed to write (with --secret, or read).")
    judge.add_argument("path", metavar="PATH", help="the file or the folder")
    judge.add_argument("--secret", action="store_true", help="nobody else may read it either")
    judge.add_argument("--home", **home)
    status = commands.add_parser(   # ADR-0015 decision 6: the status app, run as the person, with no right
        "status", help="the person's status app: what the endpoint's service found on this machine for you",
        description="Ask the endpoint's service, as the person signed in, with no right: whether it runs, since when "
                    "and when it last looked, and the notices of what was found in the AI agents' trees that are "
                    "yours. The other end is believed only where the system says it is the system's own. Ends 0 "
                    "answered, 1 not answered, 3 not believed. A program of your own user can drive this app, change "
                    "the number it read up to or hide a notice: a finding is on the endpoint's record and on the "
                    "server first, whatever this shows.")
    status.add_argument("--keep", action="store_true",
                        help="keep running: look every few seconds and hand each new notice to the system's notifier")
    status.add_argument("--road", metavar="FOLDER", dest="socket_folder",
                        help="Linux: the folder of the service's socket (default /run/raqib2); its owner and the "
                             "socket's are judged all the same")
    return top


def status_main(args):
    """ADR-0015 decision 6: `raqib2 status [--keep]`, the standard library alone (the engine's notifier, kept)."""
    from raqib2 import notice
    return notice.main(args)


def agent_main(args):
    from raqib2 import agent
    if args.agent_command in ("install", "uninstall"):   # ADR-0010 C-4
        from raqib2 import wininstall
        return wininstall.main(args)
    if args.agent_command == "service" and args.action is not None:   # ADR-0010 C-2, C-3
        if agent.SYSTEM != "nt":
            print("raqib2 agent service %s: Windows alone (on this system the service is `raqib2 agent service "
                  "--home DIR`, run by systemd)" % args.action, file=sys.stderr)
            return 2
        from raqib2 import winsvc
        return winsvc.main(args)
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
        except store.Older as exc:   # ADR-0017 A-1: a store of an older form is a store that is made
            print("raqib2 server init: the store is made already, of an older form: %s. Nothing is made and no "
                  "one-time code is printed" % exc)
            return 0
        except store.StoreError:
            pass
        else:
            print("raqib2 server init: the store is made already; nothing is made and no one-time code is printed "
                  "(it was printed once, when the store was made)")
            if args.suffix is not None or args.provider:
                print("raqib2 server init: --suffix and --provider are taken only when the store is made: the store "
                      "keeps the suffix and the provider it was made with")
            if args.zone is not None or args.week_start is not None:   # ADR-0018 decision 11
                print("raqib2 server init: --zone and --week-start are taken only when the store is made: the "
                      "organisation's own time is changed on the console's Settings page")
            return 0
    zone = args.zone if args.zone is not None else store.ZONE_UTC   # ADR-0018 decision 11: judged before anything
    week = WEEKDAYS.index(args.week_start) if args.week_start is not None else store.WEEK_MONDAY   # is made
    try:
        store._zone(zone)
    except store.StoreError as exc:
        print("raqib2 server init: refused: %s; nothing was made" % exc, file=sys.stderr)
        return 2
    try:
        s = store.make(args.db)
    except store.StoreError as exc:
        print("raqib2 server init: refused: %s" % exc, file=sys.stderr)
        return 2
    code, second = secrets.token_urlsafe(CODE_BYTES), secrets.token_urlsafe(CODE_BYTES)
    try:
        from raqib2.server import words
        tenant = store.new_tenant_id()
        s.tenant_add(tenant, args.organisation, web.now(), code=store.digest_of(code), suffix=args.suffix)
        suffix = s.tenant(tenant)["suffix"]
        if args.zone is not None or args.week_start is not None:   # a recorded act, as the server's command
            s.tenant_time_set(tenant, zone, week, web.now(), (words.SERVER_COMMAND, words.record_server_command(
                words.record_time_set({"zone": store.ZONE_UTC, "week": store.WEEK_MONDAY}, zone, week))))
        if args.provider:
            s.provider_add(store.digest_of(second), web.now())
            if args.zone is not None or args.week_start is not None:
                s.provider_time_set(zone, week, web.now(), words.SERVER_COMMAND, words.record_server_command(
                    words.record_provider_time({"zone": store.ZONE_UTC, "week": store.WEEK_MONDAY}, zone, week)))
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
    print("raqib2 server init: the organisation's own time: the zone %s, its week beginning on %s - where its "
          "reports' days begin; what is kept stays in the server's one time (ADR-0018)" % (zone, WEEKDAYS[week]))
    print("raqib2 server init: the store is made, and holds the organisation. Its first administrator is made on "
          "the console's first-run page with this one-time code - shown once, kept nowhere but as its digest:")
    print(code)
    return 0


def server_factor_key(args):
    """A-5: the server's own key, made in a new file, 0600; a file there already is never written again."""
    modules = _server_modules("server factor-key")
    if modules is None:
        return 2
    _store, web = modules
    try:
        made = web.factor_key_make(args.make)
    except OSError as exc:
        print("raqib2 server factor-key: refused: %s (%s)" % (args.make, type(exc).__name__), file=sys.stderr)
        return 2
    if not made:
        print("raqib2 server factor-key: the file is there already and is kept as it is: %s" % args.make)
        return 0
    print("raqib2 server factor-key: made %s (0600): it seals the second factors and is in no copy of the store - "
          "keep it with the organisation's backups of the database" % args.make)
    return 0


def server_own_command(args):
    """A-2: the server's own command, for one locked out with nobody above; written in the record as such."""
    command = "server " + args.server_command
    modules = _server_modules(command)
    if modules is None:
        return 2
    store, web = modules
    args.db = db_of(args, command)
    if args.db is None:
        return 2
    try:
        store.open_source(args.db).close()
        s = store.open(args.db)
    except store.StoreError as exc:
        print("raqib2 %s: refused: %s" % (command, exc), file=sys.stderr)
        return 2
    at = web.now()
    try:
        return _own_command(s, store, web, args, command, at)
    except store.StoreError as exc:
        print("raqib2 %s: refused: %s" % (command, exc), file=sys.stderr)
        return 2
    finally:
        s.close()


def _own_command(s, store, web, args, command, at):
    from raqib2.server import words
    if args.server_command == "sso-off":   # ADR-0022 A-10: the way out of a dead end, at the server's own machine
        suffix = args.organisation.strip().lower() if args.organisation else None
        tenant = s.tenant_signing(suffix)
        if tenant is None or suffix == store.PROVIDER_SUFFIX:
            print("raqib2 %s: refused: no organisation of that suffix (or several, and none named)" % command,
                  file=sys.stderr)
            return 2
        name = s.tenant(tenant)["name"]
        was = s.sso_off(tenant, at, (words.SERVER_COMMAND, words.record_server_command(words.record_sso_off(name))),
                        words.sso_off_alarm(name))
        print("raqib2 %s: single sign-on of %s is %s; every session its provider made is ended; the act is in its "
              "record and is a finding with an alarm" % (command, name, "turned off" if was else "off"))
        return 0
    operators = s.operators(limit=2)
    if args.server_command == "operator-code":
        if s.provider() is None or operators:
            print("raqib2 %s: refused: only where the installation has a provider and no operator" % command,
                  file=sys.stderr)
            return 2
        code = secrets.token_urlsafe(CODE_BYTES)
        s.operator_code_add(store.digest_of(code), at, web.Console.code_ends(at), words.SERVER_COMMAND)
        s.installation_record_add(words.SERVER_COMMAND, words.record_server_command(words.RECORD_OPERATOR_CODE), at)
        print("raqib2 %s: a one-time code for the provider's first operator, given on the first-run page, good for "
              "seven days - shown once, kept nowhere but as its digest:" % command)
        print(code)
        return 0
    if args.operator is not None:
        if [o["name"] for o in operators] != [args.operator]:
            print("raqib2 %s: refused: only the last operator's second factor is reset here; another operator "
                  "resets it on the master page" % command, file=sys.stderr)
            return 2
        s.operator_factor_off(args.operator)
        s.installation_record_add(words.SERVER_COMMAND, words.record_server_command(words.record_factor_reset(
            words.operator_who(args.operator), words.SERVER_COMMAND)), at)
    else:
        name, suffix = web.signed_name(args.account)
        tenant = s.tenant_signing(suffix)
        account = s.account(tenant, name) if tenant is not None and web.name_problem(name) is None else None
        admins = [a for a in s.accounts(tenant, limit=store.BATCH) if a["role"] == "administrator"] if (
            tenant is not None) else []
        if s.provider() is not None or account is None or [a["name"] for a in admins] != [name]:
            print("raqib2 %s: refused: only the one administrator of an installation with no provider; another "
                  "administrator resets it on the Accounts page" % command, file=sys.stderr)
            return 2
        try:
            s.factor_off(tenant, name, at, (words.SERVER_COMMAND, words.record_server_command(
                words.record_factor_reset(name, words.SERVER_COMMAND))))
        except store.BreakGlass:   # ADR-0022 decision 11: never the last way in, by any act
            print("raqib2 %s: refused: the organisation's single sign-on is on and this is its last break-glass "
                  "administrator; nothing was changed" % command, file=sys.stderr)
            return 2
    print("raqib2 %s: the second factor is reset, and the act is in the record as the server's command" % command)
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
    factor_key = None
    if args.factor_key is not None:
        try:
            factor_key = web.factor_key_read(args.factor_key)
        except ValueError as exc:
            print("raqib2 server run: refused: --factor-key: %s" % exc, file=sys.stderr)
            return 2
    args.db = db_of(args, "server run")
    if args.db is None:
        return 2
    try:   # ADR-0017 A-1: the server's run never changes a store's form; an older one is refused, naming the road
        store.open_source(args.db).close()
        s = store.open(args.db)
    except store.Older as exc:
        print("raqib2 server run: refused: %s" % exc, file=sys.stderr)
        return 2
    except store.StoreError as exc:
        print("raqib2 server run: refused: %s (a store is made by raqib2 server init)" % exc, file=sys.stderr)
        return 2
    unit = {"listen": "%s:%d" % ("[%s]" % address if address.version == 6 else address, port), "cert": args.cert,
            "key": args.key, "origin": origin}   # ADR-0013: the unit's own arguments, as judged above
    from raqib2.server import installation
    cert, key, started = args.cert, args.key, None
    if args.state is not None:   # ADR-0013 decisions 5, 7: the console's settings rule over the unit's arguments
        try:
            started = installation.started(args.state, {"address": address, "port": port, "cert": args.cert,
                                                        "key": args.key, "origin": origin})
        except (installation.Refused, OSError) as exc:
            s.close()
            print("raqib2 server run: refused: %s" % (exc if isinstance(exc, installation.Refused) else (
                "the unit's own address or certificate cannot be served (%s)" % type(exc).__name__)), file=sys.stderr)
            return 2
        address, port = ipaddress.ip_address(str(started.address)), started.port
        cert, key, origin = started.cert, started.key, started.origin
    else:
        print("raqib2 server run: no --state: the installation's settings cannot be set on the console, and its page "
              "says so (ADR-0013; the unit of an earlier install names no state)", file=sys.stderr)
    where = "%s:%d" % ("[%s]" % address if address.version == 6 else address, port)
    shown = ("https" if cert else "http") + "://" + where + "/"
    if origin is not None:
        print("raqib2 server run: %s on the loopback address alone, behind the proxy a browser reaches at %s"
              % (shown, origin))
    elif cert is None:
        print("raqib2 server run: %s on the loopback address alone: no certificate was given, so nobody but "
              "this machine reaches it" % shown)
    else:
        print("raqib2 server run: %s with the certificate %s" % (shown, "given" if cert == args.cert else
                                                                  "set on the console"))
    application = None
    try:
        if factor_key is None:
            print("raqib2 server run: no --factor-key: no second factor can be turned on or read (ADR-0008 A-5)",
                  file=sys.stderr)
        application = web.app(s, origin=origin, cert=cert, key=key, listen=(str(address), port), bundles=args.bundles,
                              factor_key=factor_key, state=args.state, unit=unit, started=started,
                              restarts=args.unit_restarts)
        if started is None:
            web.serve(application, str(address), port, cert, key, origin=origin)
        else:
            serving = installation.Serving(started.context) if started.context is not None else None
            web.serve(application, str(address), port, cert, key, origin=origin, sock=started.sock, serving=serving)
    except (ValueError, installation.Refused) as exc:
        print("raqib2 server run: refused: %s" % exc, file=sys.stderr)
        return 2
    finally:
        s.close()
        if started is not None and started.sock is not None:
            started.sock.close()
    if application is not None and getattr(application, "console", None) is not None and application.console.end_asked:
        print("raqib2 server run: ended itself, asked on its page, for its unit to start it again (code %d)" % END_CODE)
        return END_CODE
    return 0


def server_upgrade_store(args):
    """ADR-0017 A-1: the one road that moves a store forward (store.move), each step said; --check reads the form."""
    me = "raqib2 server upgrade-store"
    modules = _server_modules("server upgrade-store")
    if modules is None:
        return 2
    store, _web = modules
    args.db = db_of(args, "server upgrade-store")
    if args.db is None:
        return 2
    try:
        where = store.named(args.db)
        found = store.form_of(args.db)
    except store.Empty as exc:
        print("%s: %s: %s (a store is made there by raqib2 server init)" % (me, "no store" if args.check else
                                                                           "refused", exc),
              file=sys.stdout if args.check else sys.stderr)
        return CHECK_NONE if args.check else 2
    except store.StoreError as exc:
        print("%s: refused: %s; nothing was changed" % (me, exc), file=sys.stderr)
        return 2
    if found == store.VERSION:
        print("%s: %s holds a store of this number's form (%d): nothing to move" % (me, where, found))
        return 0
    if args.check:
        print("%s: %s holds a store of the form %d, older than this number's (%d): it is to be moved forward by %s, "
              "which cannot be undone; nothing was changed" % (me, where, found, store.VERSION, store.MOVE_COMMAND))
        return CHECK_OLDER
    if not args.cannot_be_undone:   # ADR-0017 B-3: a move that cannot be undone rests on a flag, not on words read late
        print("%s: %s holds a store of the form %d; this number (raqib2 %s) works on the form %d. It would be moved "
              "forward by these steps:" % (me, where, found, __version__, store.VERSION))
        for step in range(found, store.VERSION):
            print("%s: would move the form %d to %d: %s" % (me, step, step + 1, store.STEP_SAID.get(step, "made")))
        print("%s: nothing was changed. The move cannot be undone: raqib2 of the number before will not open the store "
              "again, and a backup of the database taken before it is the only way back. To move it, take that backup "
              "and give %s %s" % (me, store.MOVE_COMMAND, UNDONE))
        return CHECK_OLDER
    print("%s: %s holds a store of the form %d; this number (raqib2 %s) works on the form %d. The move cannot be "
          "undone: raqib2 of the number before will not open the store again, and a backup of the database taken "
          "before it is the only way back. Each step is said as it ends." % (me, where, found, __version__,
                                                                           store.VERSION))
    begun = [time.monotonic()]

    def said(before, after, got):
        filled = "; %d lines held before were read and filled" % got if isinstance(got, int) else ""
        print("%s: the form %d to %d: %s%s, in %.1f s" % (me, before, after, store.STEP_SAID.get(before, "made"),
                                                       filled, time.monotonic() - begun[0]))
        begun[0] = time.monotonic()
    try:
        store.move(args.db, said)
    except store.StoreError as exc:
        try:
            now = "the store is of the form %d now" % store.form_of(args.db)
        except store.StoreError:
            now = "its form now could not be read"
        left = ("the one that failed may have left tables or indexes it had made (SQLite makes them outside the "
                "step's transaction), while the store keeps the form before it; running the move again is harmless"
                if store.kind(args.db) == "sqlite" else "the one that failed left nothing")   # ADR-0018 A-10 (G-2)
        print("%s: FAILED: %s; the steps said above were made and are kept, %s: %s" % (me, exc, left, now),
              file=sys.stderr)
        return 1
    refused = store.statistics(args.db)   # ADR-0020 A-11 (Q-13): the move ends by asking for the statistics
    print("%s: %s" % (me, "the database was asked to read its statistics" if refused is None else
                      "%s; the move is whole all the same - leave the database's own keeping of statistics on" % refused))
    print("%s: %s holds a store of this number's form (%d): the console may start" % (me, where, store.VERSION))
    return 0


def server_forget(args):
    """ADR-0013 decision 8: the shell's way back - the settings made on the console put aside, closed as they were;
    the unit's arguments rule at the service's next start, which writes it in the record."""
    try:
        from raqib2.server import installation
    except ImportError as exc:
        print("raqib2 server forget: the server's dependencies are not installed (the `server` extra): %s" % exc.name,
              file=sys.stderr)
        return 2
    import time
    try:
        moved = installation.forget(args.state, time.time())
    except (installation.Refused, OSError) as exc:
        print("raqib2 server forget: refused: %s" % (exc if isinstance(exc, installation.Refused) else
                                                     type(exc).__name__), file=sys.stderr)
        return 2
    if moved is None:
        print("raqib2 server forget: nothing was set on the console in %s: the unit's arguments rule already"
              % args.state)
        return 0
    aside, shut = moved   # A-6: said closed only where it is
    print("raqib2 server forget: the installation's settings made on the console are put aside in %s (%s; it holds "
          "the keys made or given there: remove it when they are no longer wanted). The unit's arguments rule from "
          "the service's next start - systemctl restart raqib2-server.service - which writes it in the record." % (
              aside, "closed to all but the service's user" if shut else "NOT closed: it is open to others"))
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
    if args.command == "server" and args.server_command == "factor-key":
        return server_factor_key(args)
    if args.command == "server" and args.server_command == "forget":
        return server_forget(args)
    if args.command == "server" and args.server_command == "upgrade-store":
        return server_upgrade_store(args)
    if args.command == "server" and args.server_command in ("factor-reset", "operator-code", "sso-off"):
        return server_own_command(args)
    if args.command == "status":
        return status_main(args)
    if args.command == "verify":   # ADR-0017 decision 11: the standard library alone, outside the server's code
        from raqib2 import verify
        return verify.main([args.archive] + [x for f in args.file for x in ("--file",) + tuple(f)] + (
            ["--digest", args.digest] if args.digest is not None else []))
    if args.command == "agent" and args.agent_command in ("enrol", "run", "status", "service", "server", "judge",
                                                         "install", "uninstall"):
        return agent_main(args)
    parser().print_help(sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
