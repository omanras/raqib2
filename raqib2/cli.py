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
RECORD_LAST = 20            # ADR-0024 F-4: the lines of the installation's record a command prints, where none is said
CODE_BYTES = 24             # the first run's one-time code: 192 random bits
CHECK_OLDER, CHECK_NONE = 3, 4   # ADR-0017 A-1: `server upgrade-store --check`'s words for the installer, as codes
UNDONE = "--cannot-be-undone"   # ADR-0017 B-3: the flag without which the move changes nothing
CHECK_SPLIT = 5   # ADR-0023 decision 9: `server upgrade-store --check`'s word for a store held before the split
PARTLY = 6        # ADR-0023 A-13: every store that could be is of this form; one or more could not be read or moved
STORES_HELP = ("ADR-0023, ruled B: where the database is not SQLite, the organisation's empty database made beforehand "
               "at the machine, on a line 'SUFFIX URL' (a regular file 0600 at most, so that no URL stands on a command "
               "line)")
STORES_FILE_MOST = 64 * 1024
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
    copy.add_argument("--stores-file", metavar="FILE",
                      help="ADR-0023: where the target is not SQLite, each customer's empty database made beforehand, "
                           "one line each: SUFFIX URL (a regular file 0600 at most)")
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
    init.add_argument("--stores-file", metavar="FILE", help=STORES_HELP)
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
    run.add_argument("--keys", metavar="DIR",
                     help="ADR-0023 (ruled A, D): the installation's key folder, beside the factor key and never on a "
                          "customer's partition - each customer's own key that seals its fields, and the key of the "
                          "sign-in counts, made there at their first need (0600). Without it the factor key seals for "
                          "every customer, and the log says so")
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
    upgrade.add_argument("--detached", metavar="SUFFIX", action="append", default=[],
                         help="ADR-0023 F-9: move this detached customer's store too (a detached store is otherwise left "
                              "as it is, and named); its lines in the installation's record and its own")
    upgrade.add_argument(UNDONE, action="store_true", dest="cannot_be_undone",
                         help="ADR-0017 B-3: move it, knowing that the move cannot be undone; without this flag it "
                              "says what it would do and changes nothing (code %d)" % CHECK_OLDER)
    add = server_commands.add_parser(
        "customer-add", help="add a customer at the machine, its database made beforehand (ADR-0023, ruled B)",
        description="ADR-0023 decision 5 and ruled B: a customer added at the machine - on a database server its "
                    "database is made there beforehand and named by --stores-file (the console's role makes none); "
                    "on SQLite its store is made in a folder of its own beside the directory. It prints its first "
                    "administrator's one-time code once (TENANT.CODE, good for seven days); the act is a line of the "
                    "installation's record and of the customer's own.")
    add.add_argument("--db", metavar="URL", help="the installation's directory (default: the variable %s)" % DB_VARIABLE)
    add.add_argument("--db-file", metavar="FILE", help="a file whose first line is the database's URL")
    add.add_argument("--organisation", required=True, metavar="NAME", help="the customer's name")
    add.add_argument("--suffix", metavar="SUFFIX", help="its sign-in suffix (default: made from its name)")
    add.add_argument("--stores-file", metavar="FILE", help=STORES_HELP)
    split = server_commands.add_parser(
        "split-store", help="move a store held before ADR-0023 into a directory and a store for each organisation",
        description="ADR-0023 decisions 4 and 9: with the console stopped, every organisation of a store held before "
                    "is moved into a store of its own, one at a time, each compared as a copy is, and the directory "
                    "made last; the old store is not written or changed, and is kept - on SQLite renamed %s - until "
                    "%s. Reading tokens, enrolment tokens and waiting collections are carried live; sessions are not "
                    "(every person signs in again). It ends 0 where all agree, 1 where one does not, 2 where it was "
                    "refused or failed - the old store untouched, the new stores marked so that no opening takes them; "
                    "run again, it removes what it marked and begins again." % ("raqib2.db.before-split",
                                                                               "ended by --end-before"))
    split.add_argument("--db", metavar="URL", help="the store held before (default: the variable %s)" % DB_VARIABLE)
    split.add_argument("--db-file", metavar="FILE", help="a file whose first line is the database's URL")
    split.add_argument("--stores-file", metavar="FILE",
                       help="where the store is not SQLite: the directory's empty database on a line 'directory URL', "
                            "and each organisation's on a line 'SUFFIX URL', each made beforehand at the machine")
    split.add_argument("--factor-key", metavar="FILE",
                       help="ADR-0023 A-10: the installation's factor key, which sealed the customers' fields before: "
                            "each is sealed again under its customer's own key (needed where any field is sealed)")
    split.add_argument("--keys", metavar="DIR",
                       help="ADR-0023 A-10: the installation's key folder, where each customer's own key is made (0700, "
                            "the service's user's own, never under the state or a stores' folder)")
    split.add_argument("--end-before", action="store_true",
                       help="end the old store kept by the split: delete it (on SQLite), saying what stays on the device")
    split.add_argument(UNDONE, action="store_true", dest="cannot_be_undone",
                       help="split it (or end the old store), knowing that it cannot be undone")
    stores = server_commands.add_parser(
        "stores", help="say each customer's store: where, its form, and what no directory names",
        description="ADR-0023 decision 5: each customer's store as the directory names it - its form, or why it "
                    "cannot be served - and, on SQLite, a folder of stores no directory names (a customer's making that "
                    "did not end). It changes nothing.")
    stores.add_argument("--db", metavar="URL", help="the installation's directory (default: the variable %s)" % (
        DB_VARIABLE))
    stores.add_argument("--db-file", metavar="FILE", help="a file whose first line is the database's URL")
    stores.add_argument("--check", action="store_true", required=True, help="read and say; change nothing")
    record = server_commands.add_parser(
        "installation-record", help="print the last lines of the installation's own record, each as it is kept",
        description="ADR-0024 F-4: the last lines of the installation's own record, the oldest of them first, each "
                    "printed as it is kept (what the provider's record shows on the console, and the one way to see it "
                    "where the installation has no provider). Run as the directory's owner (on a database server the "
                    "owner of --keys). It reads the directory alone, writes nothing and opens no customer's store. It "
                    "ends 0 done, 2 refused.")
    record.add_argument("--db", metavar="URL", help="the installation's directory (default: the variable %s)" % (
        DB_VARIABLE))
    record.add_argument("--db-file", metavar="FILE", help="a file whose first line is the database's URL")
    record.add_argument("--keys", metavar="DIR",
                        help="on a database server: the installation's key folder (the service's user's own, 0700)")
    record.add_argument("--last", type=int, default=RECORD_LAST, metavar="N",
                        help="how many lines at most (default %d)" % RECORD_LAST)
    acts = (("store-detach", "detach a customer: its sign-in, ingest and API refused, its store left where it is"),
            ("store-attach", "attach a detached customer again, where its store and key answer the directory"),
            ("store-export", "copy one customer's whole store into a new SQLite file, with its manifest"),
            ("store-destroy", "delete a detached customer's store and key: deleted, not sanitised"),
            ("customer-key", "mend a customer's key finding: reseal its fields from a key given, or clear them"))
    for name, said in acts:   # ADR-0023 decisions 7, 8 and E-5: each an administrator's command at the machine
        act = server_commands.add_parser(name, help=said, description=(
            "ADR-0023 decision %s: %s. Run as the directory's owner (on a database server the owner of --keys); a line "
            "of the installation's record and of the customer's own is written before its store leaves or changes. "
            "It ends 0 done, 1 failed (said, with what is left), 2 refused (nothing changed)." % (
                "8" if name == "store-export" else "7, E-5" if name == "customer-key" else "7", said)))
        act.add_argument("--db", metavar="URL", help="the installation's directory (default: the variable %s)" % (
            DB_VARIABLE))
        act.add_argument("--db-file", metavar="FILE", help="a file whose first line is the database's URL")
        act.add_argument("--organisation", required=True, metavar="SUFFIX", help="the customer's sign-in suffix")
        act.add_argument("--keys", metavar="DIR", help="the installation's key folder (the service's user's own, 0700)")
        if name == "store-export":
            act.add_argument("--to", required=True, metavar="sqlite:///FILE",
                             help="a new SQLite file, never one that is there; its manifest is written beside it")
        if name in ("store-destroy", "customer-key"):
            act.add_argument(UNDONE, action="store_true", dest="cannot_be_undone",
                             help="do it, knowing that it cannot be undone")
        if name == "store-destroy":   # ADR-0023 F-3, F-5
            act.add_argument("--key-lost", action="store_true",
                             help="its key is truly lost: destroy without it (the key is not deleted, and a copy of it "
                                  "still opens its sealed fields in every backup); it asks for --keys, the folder the "
                                  "key was looked for in")
            act.add_argument("--console-stopped", action="store_true",
                             help="your word that no console of the installation runs, where none has written that it "
                                  "let go of the store")
            act.add_argument("--store-gone", action="store_true",
                             help="ADR-0023 H-2: your word that its store is truly gone, where none is found where the "
                                  "directory says (nothing of it is then removed, and its folder is left as it is)")
        if name in ("store-destroy", "customer-key"):   # ADR-0023 H-1: with --key-lost, or with --clear, alone
            act.add_argument("--keys-untied", action="store_true",
                             help="your word that the customer's one key is truly lost and --keys is the installation's "
                                  "key folder, where no key ties it (with --key-lost, or with --clear, alone)")
        if name == "customer-key":
            way = act.add_mutually_exclusive_group(required=True)
            way.add_argument("--reseal-from", metavar="FILE",
                             help="a key that opens the fields (the old factor key, or the customer's key brought back)")
            way.add_argument("--clear", action="store_true",
                             help="set empty every field its key cannot open (with --cannot-be-undone)")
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
                # ADR-0023 A-17: where --stores-file - is given too, its lines follow the URL on the input
                stores_too = getattr(args, "stores_file", None) == "-"
                data = sys.stdin.buffer.read((STORES_FILE_MOST + DB_FILE_MOST if stores_too else DB_FILE_MOST) + 1)
                if stores_too:
                    first, _nl, rest = data.partition(b"\n")
                    args.stores_input, data = rest, first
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


def stores_of(path, command, given=None):
    """ADR-0023, ruled B: the databases made beforehand at the machine, from a regular file others cannot read (so that
    no URL stands on a command line) - {name: URL}, a line 'NAME URL' each (an organisation's suffix, or the word
    directory); None (said) where it cannot be read."""
    try:
        if path == "-":   # A-17: on the input, after the URL of --db-file - (the installer's: written nowhere)
            if given is None:
                raise ValueError("- is taken only with --db-file -, its lines after the URL's")
            data = given
        else:
            with open(path, "rb") as handle:
                st = os.fstat(handle.fileno())
                if not stat.S_ISREG(st.st_mode):
                    raise ValueError("not a regular file")
                if os.name != "nt" and st.st_mode & 0o077:
                    raise ValueError("it can be read by others (mode %o): 0600 at most" % (st.st_mode & 0o777))
                if os.name != "nt" and st.st_uid not in (os.geteuid(), 0):   # ADR-0023 A-17: its owner checked
                    raise ValueError("it is neither the user's who runs the command nor root's")
                data = handle.read(STORES_FILE_MOST + 1)
        if len(data) > STORES_FILE_MOST:
            raise ValueError("longer than %d bytes" % STORES_FILE_MOST)
        places = {}
        for n, line in enumerate(data.decode("utf-8").splitlines(), 1):
            if not line.strip() or line.lstrip().startswith("#"):
                continue
            name, _space, url = line.strip().partition(" ")
            if not url.strip() or name in places:
                raise ValueError("line %d: NAME URL, each name once" % n)
            places[name] = url.strip()
        return places
    except (OSError, ValueError, UnicodeDecodeError) as exc:
        print("raqib2 %s: refused: --stores-file: %s" % (command, exc), file=sys.stderr)
        return None


def owner_problem(url):
    """ADR-0023 A-18: on SQLite, a command that makes a store refuses where it is not run as the owner of the
    directory's file - the words name that user; None where it may go on."""
    if os.name == "nt" or not url.startswith("sqlite:///"):
        return None
    path = url[len("sqlite:///"):].split("?", 1)[0]
    try:
        owner = os.stat(path).st_uid
    except OSError:
        return None
    if owner == os.geteuid():
        return None
    try:
        import pwd
        who = pwd.getpwuid(owner).pw_name
    except (ImportError, KeyError):
        who = "the user of number %d" % owner
    return ("the directory's file is %s's: run the command as that user (as install-server.sh runs it, by runuser), "
            "so that every store it makes is that user's too" % who)


def _made_by(places):
    """ADR-0023, ruled B: (tenant, suffix) -> the URL named for that suffix, or None (the store refuses in its words)."""
    return lambda tenant, suffix: places.get(suffix)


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


def _left_said(command, left):
    """ADR-0028 C-4: what was begun before at an address other than the one given now, said as left as it is.
    D-4: nothing is said here of what this run makes: it may be refused yet."""
    for place in left:
        print("raqib2 %s: what was begun before at %s is left as it is: that address is not the one given now, "
              "and nothing there was read or removed" % (command, place))


def server_init(args):
    modules = _server_modules("server init")
    if modules is None:
        return 2
    store, web = modules
    args.db = db_of(args, "server init")
    if args.db is None:
        return 2
    if args.unless_made:   # ADR-0028 D-3: a store that is whole is read, through a link too: nothing is made
        try:
            store.open_source(args.db).close()
        except store.Unsplit:   # ADR-0023 decision 9: a store held before the split is a store that is made
            print("raqib2 server init: the store is made already, of the form held before the split: nothing is "
                  "made and no one-time code is printed (raqib2 server split-store moves it)")
            return 0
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
    try:   # ADR-0028 C-5: from here on a store is made: a link at the directory's place is refused
        store.link_refused(args.db)
    except store.StoreError as exc:
        print("raqib2 server init: refused: %s; nothing was made" % exc, file=sys.stderr)
        return 2
    zone = args.zone if args.zone is not None else store.ZONE_UTC   # ADR-0018 decision 11: judged before anything
    week = WEEKDAYS.index(args.week_start) if args.week_start is not None else store.WEEK_MONDAY   # is made
    try:
        store._zone(zone)
    except store.StoreError as exc:
        print("raqib2 server init: refused: %s; nothing was made" % exc, file=sys.stderr)
        return 2
    places = stores_of(args.stores_file, "server init", getattr(args, "stores_input", None)) if (
        args.stores_file is not None) else {}
    if places is None:
        return 2
    left = []   # ADR-0028 C-4: the older addresses at which what was begun is left as it is
    sought = args.suffix or store.suffix_of(args.organisation)
    try:   # B-4: marked as being made until all of it is, below; what a run before left is removed
        s = store.make(args.db, made=_made_by(places) if places else None, whole=False,
                       address=places.get(sought), left=left, suffix=sought)
        _left_said("server init", left)
    except store.StoreError as exc:
        _left_said("server init", left)
        print("raqib2 server init: refused: %s" % exc, file=sys.stderr)
        return 2
    code, second = secrets.token_urlsafe(CODE_BYTES), secrets.token_urlsafe(CODE_BYTES)
    try:
        from raqib2.server import words
        tenant = store.new_tenant_id()
        s.tenant_add(tenant, args.organisation, web.now(), code=store.digest_of(code), suffix=args.suffix)
        code = tenant + "." + code   # ADR-0023 decision 2: TENANT.CODE, found from its tenant first
        suffix = s.tenant(tenant)["suffix"]
        if args.zone is not None or args.week_start is not None:   # a recorded act, as the server's command
            s.tenant_time_set(tenant, zone, week, web.now(), (words.SERVER_COMMAND, words.record_server_command(
                words.record_time_set({"zone": store.ZONE_UTC, "week": store.WEEK_MONDAY}, zone, week))))
        if args.provider:
            s.provider_add(store.digest_of(second), web.now())
            if args.zone is not None or args.week_start is not None:
                s.provider_time_set(zone, week, web.now(), words.SERVER_COMMAND, words.record_server_command(
                    words.record_provider_time({"zone": store.ZONE_UTC, "week": store.WEEK_MONDAY}, zone, week)))
        store.made_whole(s)
    except store.Taken as exc:   # ADR-0028 D-5: what is there now is another run's, and not this one's
        print("raqib2 server init: refused: %s" % exc, file=sys.stderr)
        return 2
    except store.StoreError as exc:
        print("raqib2 server init: refused: %s (nothing of it can be used, and its mark says so: run again in "
              "%d seconds or later, this command begins again; what it made is removed then - on a database "
              "server only at the address given it then)" % (exc, store.MAKING_SECONDS), file=sys.stderr)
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
    if args.server_command == "operator-code" and s.provider() is None:
        # ADR-0023 A-1: an installation with no provider's operator - another first administrator's code, where its
        # organisation holds no account (judged by its store), printed TENANT.CODE
        tenant = s.tenant_signing(None)
        if tenant is None or s.accounts(tenant, limit=1):
            print("raqib2 %s: refused: only where the installation's one organisation holds no account" % command,
                  file=sys.stderr)
            return 2
        code = secrets.token_urlsafe(CODE_BYTES)
        s.customer_code_make(tenant, store.digest_of(code), at, web.Console.code_ends(at), (
            words.SERVER_COMMAND, words.record_server_command(words.record_code_made(words.SERVER_COMMAND))))
        print("raqib2 %s: another one-time code for the organisation's first administrator, given on the first-run "
              "page, good for seven days - shown once, kept nowhere but as its digest:" % command)
        print(tenant + "." + code)
        return 0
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


def modes_judged():
    """ADR-0028 C-1: web.modes_judged, asked before the server's dependencies are looked for."""
    return os.name != "nt"


def server_run(args):
    if not modes_judged():   # C-1: the first line of all, whatever follows
        from raqib2.server import words
        print("raqib2 server run: %s" % words.NOT_MADE_FOR_THIS_SYSTEM, file=sys.stderr, flush=True)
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
    if args.keys is not None:   # ADR-0023 A-9: the key folder's mode, owner and place, judged at the start
        problem = web.keys_problem(args.keys, state=args.state, stores=_stores_folder_of(store, args.db))
        if problem is not None:
            print("raqib2 server run: refused: --keys: %s" % problem, file=sys.stderr)
            return 2
    try:   # ADR-0017 A-1: the server's run never changes a store's form; an older one is refused, naming the road
        store.open_source(args.db).close()
        s = store.open(args.db)
    except (store.Older, store.Unsplit) as exc:   # ADR-0023 decision 4: a store held before the split, refused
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
        try:   # ADR-0023 A-4: ten connections of each store open at once fit half of the process's open files
            import resource
            files = resource.getrlimit(resource.RLIMIT_NOFILE)[0]
        except (ImportError, OSError, ValueError):
            files = None
        if files is not None and files > 0:
            most = s.open_most(max(1, files // 2 // store.POOL_MOST))
            print("raqib2 server run: %d open files allowed: at most %d customers' stores open at once, ten "
                  "connections each (ADR-0023 A-4)" % (files, most), file=sys.stderr)
        if args.keys is None and factor_key is not None:   # ADR-0023, ruled A: said, as no --factor-key is
            print("raqib2 server run: no --keys: the server's one key seals every customer's fields, and the sign-in "
                  "counts' key is the process's own (ADR-0023, ruled A and D, not held)", file=sys.stderr)
        application = web.app(s, origin=origin, cert=cert, key=key, listen=(str(address), port), bundles=args.bundles,
                              factor_key=factor_key, state=args.state, unit=unit, started=started,
                              restarts=args.unit_restarts, keys=args.keys)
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
    """ADR-0017 A-1: the one road that moves a store forward (store.move), each step said; --check reads the form.
    ADR-0023 decision 4: over an installation's directory - the directory first, then each customer's store, each a
    move of its own, in the directory's order, said by suffix; a store that fails or cannot be reached is said, the
    others are moved, and it ends 1. A store held before the split is moved to this number's form as before, and split
    by its own command after (CHECK_SPLIT). ADR-0028 decision 4: a failure of the database is said with the
    database's own words beside it (store.told), here on the terminal alone."""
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
        held, found = store.held_form(args.db)
    except store.Empty as exc:
        print("%s: %s: %s (a store is made there by raqib2 server init)" % (me, "no store" if args.check else
                                                                           "refused", exc),
              file=sys.stdout if args.check else sys.stderr)
        return CHECK_NONE if args.check else 2
    except store.StoreError as exc:
        print("%s: refused: %s; nothing was changed" % (me, store.told(exc)), file=sys.stderr)
        return 2
    if held == "customer":
        print("%s: refused: %s holds one customer's store; the installation's directory is given, and its stores are "
              "moved through it; nothing was changed" % (me, where), file=sys.stderr)
        return 2
    if held == "split agreed":   # ADR-0023 A-12: a split that agreed and did not end - finished by split-store
        print("%s: %s holds a directory whose split agreed and did not end: raqib2 server split-store %s finishes it; "
              "nothing was changed" % (me, where, UNDONE))
        return CHECK_SPLIT
    if held == "directory":
        return _upgrade_directory(args, store, me, where, found)
    if found == store.VERSION:
        print("%s: %s holds a store of this number's form (%d), held before the split (ADR-0023): every organisation "
              "in one store. It is moved once, with the console stopped, by raqib2 server split-store %s; nothing was "
              "changed" % (me, where, found, UNDONE))
        return CHECK_SPLIT
    if args.check:   # ADR-0023 decision 9: held before the split - moved forward, then split (CHECK_SPLIT)
        print("%s: %s holds a store of the form %d, older than this number's (%d), held before the split: it is to be "
              "moved forward by %s and then split by raqib2 server split-store, neither of which can be undone; "
              "nothing was changed" % (me, where, found, store.VERSION, store.MOVE_COMMAND))
        return CHECK_SPLIT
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
    if _moved(store, me, args.db, "") is None:
        return 1
    print("%s: %s holds a store of this number's form (%d), held before the split: it is split by raqib2 server "
          "split-store %s, with the console stopped, before the console may start" % (me, where, store.VERSION, UNDONE))
    return 0


def _moved(store, me, url, who):
    """One store's move, each step said (who: the customer's suffix and a colon, or nothing); its form after, or None
    where a step failed (said)."""
    begun = [time.monotonic()]

    def said(before, after, got):
        filled = "; %d lines held before were read and filled" % got if isinstance(got, int) else ""
        print("%s: %sthe form %d to %d: %s%s, in %.1f s" % (me, who, before, after, store.STEP_SAID.get(before, "made"),
                                                          filled, time.monotonic() - begun[0]))
        begun[0] = time.monotonic()
    try:
        store.move(url, said)
    except store.StoreError as exc:
        try:
            now = "the store is of the form %d now" % store.form_of(url)
        except store.StoreError:
            now = "its form now could not be read"
        left = ("the one that failed may have left tables or indexes it had made (SQLite makes them outside the "
                "step's transaction), while the store keeps the form before it; running the move again is harmless"
                if store.kind(url) == "sqlite" else "the one that failed left nothing")   # ADR-0018 A-10 (G-2)
        print("%s: %sFAILED: %s; the steps said above were made and are kept, %s: %s" % (
            me, who, store.told(exc), left, now), file=sys.stderr)
        return None
    refused = store.statistics(url)   # ADR-0020 A-11 (Q-13): the move ends by asking for the statistics
    print("%s: %s%s" % (me, who, "the database was asked to read its statistics" if refused is None else
                        "%s; the move is whole all the same - leave the database's own keeping of statistics on" %
                        refused))
    return store.VERSION


def _upgrade_directory(args, store, me, where, found):
    """ADR-0023 decision 4: the directory, then each customer's store, each a move of its own, said by suffix."""
    try:
        listed = store.directory_stores(args.db)
    except store.StoreError as exc:
        print("%s: refused: %s; nothing was changed" % (me, store.told(exc)), file=sys.stderr)
        return 2
    named = {x.strip().lower() for x in getattr(args, "detached", None) or []}   # ADR-0023 F-9 (Q-9)
    unknown = named - {e["suffix"] for e in listed if e.get("state") == store.DETACHED}
    if unknown:
        print("%s: refused: --detached names no detached customer: %s; nothing was changed" % (
            me, ", ".join(sorted(unknown))), file=sys.stderr)
        return 2
    aside = [e for e in listed if e.get("state") == store.DETACHED and e["suffix"] not in named]
    listed = [e for e in listed if e not in aside]
    for entry in aside:   # left as it is, perhaps held for a hand-over: named, never moved in silence
        print("%s: %s: detached - its store is left as it is, not moved; raqib2 server upgrade-store --detached %s "
              "moves it, its lines in both records" % (me, entry["suffix"], entry["suffix"]))
    forms = []
    for entry in listed:
        try:
            forms.append((entry, store.form_of(entry["url"]), None))
        except store.Newer as exc:   # a store this number cannot take: refused, nothing changed
            print("%s: refused: %s: %s; nothing was changed" % (me, entry["suffix"], exc), file=sys.stderr)
            return 2
        except store.StoreError as exc:
            forms.append((entry, None, store.told(exc)))
    older = [f for f in forms if f[1] is not None and f[1] < store.VERSION]
    print("%s: %s holds an installation's directory of the form %d (this number's: %d) and names %d customers' "
          "stores: %d of this number's form, %d older, %d not read" % (
              me, where, found, store.DIRECTORY_VERSION, len(forms), sum(f[1] == store.VERSION for f in forms),
              len(older), sum(f[1] is None for f in forms)))
    for entry, form, why in forms:
        if form is None:
            print("%s: %s: its store cannot be read: %s - it is not served until it is" % (me, entry["suffix"], why),
                  file=sys.stderr)
        elif form < store.VERSION:
            print("%s: %s: its store is of the form %d, older: to be moved" % (me, entry["suffix"], form))
    moving = found < store.DIRECTORY_VERSION or older
    unread = sum(f[1] is None for f in forms)
    if args.check or not moving:
        if not moving:
            print("%s: nothing to move%s" % (me, "; %d stores could not be read (said above): each is not served until "
                                                 "it is (ADR-0023 A-13)" % unread if unread else ""))
        return CHECK_OLDER if moving else (0 if not unread else PARTLY if unread < len(forms) else 1)
    if not args.cannot_be_undone:
        print("%s: nothing was changed. The move cannot be undone: raqib2 of the number before will not open the stores "
              "again, and a backup taken before it is the only way back. To move them, take that backup and give %s "
              "%s" % (me, store.MOVE_COMMAND, UNDONE))
        return CHECK_OLDER
    print("%s: The move cannot be undone: raqib2 of the number before will not open the store again, nor any "
          "customer's store, and a backup taken before it is the only way back. Each step is said as it ends, by its "
          "customer's suffix." % me)
    failed = sum(f[1] is None for f in forms)
    try:
        store.move_directory(args.db, lambda before, after, got: print("%s: the directory: the form %d to %d" % (
            me, before, after)))
    except store.StoreError as exc:
        print("%s: the directory: FAILED: %s; no customer's store was moved" % (me, store.told(exc)),
              file=sys.stderr)
        return 1
    for entry, form, _why in forms:
        if form is None or form >= store.VERSION:
            continue
        detached = entry.get("state") == store.DETACHED
        if detached:
            _detached_line(store, args.db, entry, "begun")
        if _moved(store, me, entry["url"], entry["suffix"] + ": ") is None:
            failed += 1
            if detached:
                _detached_line(store, args.db, entry, "failed")
        elif detached:
            _detached_line(store, args.db, entry, "done")
    if forms and failed == len(forms):   # A-13: nothing can be used
        print("%s: no customer's store could be read or moved (said above): nothing can be served" % me,
              file=sys.stderr)
        return 1
    if failed:   # ADR-0023 A-13: an ending of its own - the console may start; those customers are not served
        print("%s: %d customers' stores were not moved or not read (said above): each is not served until it is; the "
              "others are moved, and the console may start (exit %d)" % (me, failed, PARTLY), file=sys.stderr)
        return PARTLY
    if aside:   # ADR-0023 H-3 (S-9): true where a detached store was left aside, and named
        print("%s: %s and every store it moved are of this number's form; left aside, not moved, and of its own form: "
              "the detached store of %s (said above): the console may start" % (
                  me, where, ", ".join(e["suffix"] for e in aside)))
        return 0
    print("%s: %s and every store it names are of this number's form: the console may start" % (me, where))
    return 0


def _detached_line(store, url, entry, state):
    """ADR-0023 F-9 (Q-9): a detached store moved forward when named - its line in the installation's record before
    and after, and in its own record once it is of this form (an older store is not opened to be written)."""
    from raqib2.server import removal, web, words
    try:
        s = store.open_acts(url)
    except store.StoreError as exc:
        print("raqib2 server upgrade-store: %s: its line '%s' could not be written: %s" % (entry["suffix"], state, exc),
              file=sys.stderr)
        return
    try:
        who, at = removal.who_at_machine(), web.now()
        s.installation_record_add(words.SERVER_COMMAND, words.record_server_command(words.record_customer_act(
            "the move forward of its detached store " + state, entry["suffix"], entry["tenant"], who)), at)
        if state == "done":
            own = s.act_store(s._directory.customer_row(entry["tenant"]))
            try:
                own.record_add(entry["tenant"], words.SERVER_COMMAND, words.record_act(
                    "move forward", "done", who, "its detached store moved to the form %d" % store.VERSION), at)
            finally:
                own.close()
    except store.StoreError as exc:
        print("raqib2 server upgrade-store: %s: its line '%s' could not be written: %s" % (entry["suffix"], state, exc),
              file=sys.stderr)
    finally:
        s.close()


def server_customer_add(args):
    """ADR-0023 decision 5 and ruled B: a customer added at the machine; its code printed once."""
    me = "raqib2 server customer-add"
    modules = _server_modules("server customer-add")
    if modules is None:
        return 2
    store, web = modules
    args.db = db_of(args, "server customer-add")
    if args.db is None:
        return 2
    places = stores_of(args.stores_file, "server customer-add", getattr(args, "stores_input", None)) if (
        args.stores_file is not None) else {}   # ADR-0023 C-13: - after the URL of --db-file -
    if places is None:
        return 2
    from raqib2.server import words
    problem = owner_problem(args.db)
    if problem is not None:
        print("%s: refused: %s; nothing was made" % (me, problem), file=sys.stderr)
        return 2
    try:
        store.open_source(args.db).close()
        s = store.open_acts(args.db, made=_made_by(places) if places else None)   # ADR-0028 B-4: the directory
        #   alone, so that an adding of this name that did not end is this act's to finish, with its own code
    except store.StoreError as exc:
        print("%s: refused: %s" % (me, exc), file=sys.stderr)
        return 2
    try:
        code, ids, left, at = secrets.token_urlsafe(CODE_BYTES), [], [], web.now()
        try:
            suffix = s.customer_add(store.new_tenant_id(), args.organisation, args.suffix, at,
                                    store.digest_of(code), web.Console.code_ends(at), ids=ids, left=left)
            (tenant,) = ids   # ADR-0028 B-4: one that was finished keeps the id it was given
        except store.StoreError as exc:
            _left_said("server customer-add", left)   # C-4: said where the making at the new address failed too
            print("%s: refused: %s" % (me, exc), file=sys.stderr)
            return 2
        _left_said("server customer-add", left)
        line = (words.SERVER_COMMAND, words.record_server_command(words.record_customer_made(words.SERVER_COMMAND)))
        try:
            s.record_add(tenant, line[0], line[1], at)
        except store.StoreError:   # ADR-0023 A-17: made - its line owed, written by the timer's pass; the code printed
            s.owe(tenant, line[0], line[1], at)
        try:
            s.installation_record_add(words.SERVER_COMMAND, words.record_server_command(
                words.record_customer_added(suffix)), at)
        except store.StoreError as exc:
            print("%s: the installation's record could not be written (%s); the customer is made" % (
                me, type(exc).__name__), file=sys.stderr)
    finally:
        s.close()
    print("%s: %s" % (me, words.customer_added(suffix)))
    print(tenant + "." + code)
    return 0


def _stores_folder_of(store, url):
    """A-9: the folder of the customers' stores beside a SQLite directory, or None."""
    try:
        parsed = store._url(url)
    except store.StoreError:
        return None
    if parsed.get_backend_name() != "sqlite" or parsed.database in (None, "", ":memory:"):
        return None
    return store.stores_folder(parsed.database)


def server_split_store(args):
    """ADR-0023 decisions 4 and 9: the split, or the end of the old store it kept."""
    me = "raqib2 server split-store"
    modules = _server_modules("server split-store")
    if modules is None:
        return 2
    args.db = db_of(args, "server split-store")
    if args.db is None:
        return 2
    places = stores_of(args.stores_file, "server split-store", getattr(args, "stores_input", None)) if (
        args.stores_file is not None) else {}   # ADR-0023 C-13: - after the URL of --db-file -
    if places is None:
        return 2
    problem = owner_problem(args.db)   # ADR-0023 A-18
    if problem is not None:
        print("%s: refused: %s; nothing was changed" % (me, problem), file=sys.stderr)
        return 2
    from raqib2.server import copy
    if args.end_before:
        return copy.end_before(args.db, lambda line: print("%s: %s" % (me, line)), args.cannot_be_undone)
    store, web = modules
    factor_key = None
    try:   # A-10: the seals the split needs, judged before anything is done
        if args.factor_key is not None:
            factor_key = web.factor_key_read(args.factor_key)
    except ValueError as exc:
        print("%s: refused: --factor-key: %s; nothing was changed" % (me, exc), file=sys.stderr)
        return 2
    if args.keys is not None:
        folder = _stores_folder_of(store, args.db)   # C-13: judged with the state, as the console judges it - on
        problem = web.keys_problem(args.keys, state=os.path.dirname(folder) if folder else None,   # SQLite the
                                   stores=folder)   # directory's own folder; the state given on a server is the unit's
        if problem is not None:
            print("%s: refused: --keys: %s; nothing was changed" % (me, problem), file=sys.stderr)
            return 2
    return copy.split(args.db, lambda line: print("%s: %s" % (me, line)), args.cannot_be_undone, places=places,
                      factor_key=factor_key, keys=args.keys)


def server_stores(args):
    """ADR-0023 decision 5: each customer's store, read and said; on SQLite the folders no directory names. F-5, F-9:
    a detached customer is said with whether the console let go of it, and its own open findings under a head of their
    own, not counted in the ending; F-6: the destroyed rows apart."""
    me = "raqib2 server stores"
    modules = _server_modules("server stores")
    if modules is None:
        return 2
    store, _web = modules
    args.db = db_of(args, "server stores")
    if args.db is None:
        return 2
    try:
        listed = store.directory_stores(args.db)
        unnamed = store.stores_unnamed(args.db)
    except store.StoreError as exc:
        print("%s: refused: %s" % (me, exc), file=sys.stderr)
        return 2
    bad = 0
    detached = set()
    for entry in listed:
        try:
            form = store.form_of(entry["url"])
            if entry.get("state") == store.DETACHED:   # ADR-0023 decision 7: kept where it is, served by none
                detached.add(entry["tenant"])
                let_go = store.let_go_at(entry.get("why"))
                print("%s: %s: detached since %s - its store, of the form %d, is kept where it is and is not served "
                      "(store-attach, store-export, store-destroy); %s" % (
                          me, entry["suffix"], store.detached_at(entry.get("why")), form,
                          "the console let go of it at %s" % let_go if let_go else
                          "no console has written that it let go of it"))
                continue
            print("%s: %s: its store is of the form %d%s" % (me, entry["suffix"], form, "" if form == store.VERSION
                                                              else ", older: raqib2 server upgrade-store moves it"))
            bad += form != store.VERSION
        except store.StoreError as exc:
            if entry.get("state") == store.DETACHED:
                detached.add(entry["tenant"])
                print("%s: %s: detached - its store cannot be read: %s" % (me, entry["suffix"], exc))
                continue
            print("%s: %s: its store cannot be served: %s" % (me, entry["suffix"], exc))
            bad += 1
    try:   # ADR-0023 F-6, F-7 (S-9): the destroyed rows apart; a failure to read them is said, and counts
        destroyed = store.directory_destroyed(args.db)
        beyond = store.directory_destroyed_count(args.db) - len(destroyed)   # H-3 (S-7): beyond the bound, said
    except store.StoreError as exc:
        print("%s: the destroyed customers' rows cannot be read: %s" % (me, exc), file=sys.stderr)
        destroyed, beyond = [], 0
        bad += 1
    gone = {row["tenant"] for row in destroyed}
    for folder, mark in unnamed:
        if os.path.basename(folder) in gone:
            print("%s: a destroyed customer's folder is left: %s (%s) - the administrator's to remove" % (
                me, folder, mark))
        else:
            print("%s: a folder of the stores no directory names: %s (%s) - a customer's making that did not end; it "
                  "is the administrator's to remove" % (me, folder, mark))
    for row in destroyed:
        print("%s: %s: destroyed on %s - its row keeps the day alone" % (me, row["tenant"], row["day"]))
    if beyond > 0:
        print("%s: %d more destroyed rows are kept and not listed here (beyond the list's bound of %d)" % (
            me, beyond, len(destroyed)))
    try:   # ADR-0023 C-11: the installation's findings open, in every installation
        found = store.directory_findings(args.db, tenants=True)
    except store.StoreError as exc:
        print("%s: the installation's findings cannot be read: %s" % (me, exc), file=sys.stderr)
        found = []
        bad += 1
    from raqib2.server import words
    counted = [f for f in found if f["tenant"] not in detached]
    aside = [f for f in found if f["tenant"] in detached]
    for f in counted:
        print("%s: %s" % (me, words.installation_finding(f["suffix"], words.finding_why(f["why"], store.WHY),
                                                         f["first"], f["last"], f["kind"])))
    if aside:   # F-9 (Q-6): a detached customer's own, under their own head; attached, they count again
        print("%s: the open findings of detached customers (not counted in the ending while each is detached):" % me)
        for f in aside:
            print("%s:   %s" % (me, words.installation_finding(f["suffix"], words.finding_why(f["why"], store.WHY),
                                                             f["first"], f["last"], f["kind"])))
    print("%s: %d customers named (%d detached); %d not served as they are; %d folders named by none; %d findings of "
          "the installation open (%d of detached customers); %d destroyed" % (
              me, len(listed), len(detached), bad, len(unnamed), len(found), len(aside), len(destroyed) + beyond))
    return 1 if bad or unnamed or counted else 0


def server_installation_record(args):
    """ADR-0024 F-4: the last lines of the installation's record, printed as they are kept - for whoever holds the
    directory, by the judgement of the acts at the machine (removal.owner_problem). The lines alone on the output; what
    the command says of them, on the other stream."""
    me = "raqib2 server installation-record"
    modules = _server_modules("server installation-record")
    if modules is None:
        return 2
    store, _web = modules
    args.db = db_of(args, "server installation-record")
    if args.db is None:
        return 2
    from raqib2.server import removal
    problem = removal.owner_problem(args.db, args.keys)
    if problem is None and not 1 <= args.last <= store.BATCH_MOST:
        problem = "--last: a number of lines from 1 to %d" % store.BATCH_MOST
    try:
        lines, held = ([], 0) if problem is not None else store.directory_record(args.db, args.last)
    except store.StoreError as exc:
        problem = exc
    if problem is not None:
        print("%s: refused: %s; nothing was changed" % (me, problem), file=sys.stderr)
        return 2
    for line in lines:
        print(line)
    said = "%d of the %d lines the installation's record holds, the last ones, the oldest of them first" % (
        len(lines), held)
    print("%s: %s" % (me, said if held else "the installation's record holds no line"), file=sys.stderr)
    return 0


def server_act(args):
    """ADR-0023 decisions 7, 8 and E-5: removing a customer, its export, the key's command (raqib2/server/removal.py)."""
    command = "server " + args.server_command
    modules = _server_modules(command)
    if modules is None:
        return 2
    args.db = db_of(args, command)
    if args.db is None:
        return 2
    from raqib2.server import removal
    say = print
    if args.server_command == "store-detach":
        return removal.detach(args.db, args.organisation, say, keys=args.keys)
    if args.server_command == "store-attach":
        return removal.attach(args.db, args.organisation, say, keys=args.keys)
    if args.server_command == "store-export":
        return removal.export(args.db, args.organisation, args.to, say, keys=args.keys)
    if args.server_command == "store-destroy":
        return removal.destroy(args.db, args.organisation, args.cannot_be_undone, say, keys=args.keys,
                               key_lost=args.key_lost, console_stopped=args.console_stopped,
                               keys_untied=args.keys_untied, store_gone=args.store_gone)
    return removal.customer_key(args.db, args.organisation, args.keys, reseal_from=args.reseal_from, clear=args.clear,
                                undone=args.cannot_be_undone, say=say, keys_untied=args.keys_untied)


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
        places = stores_of(args.stores_file, "db copy", getattr(args, "stores_input", None)) if (
            args.stores_file is not None) else {}   # ADR-0023 C-13
        if places is None:
            return 2
        return copy.copy(args.source, args.target, untested=args.untested, places=places)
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
    if args.command == "server" and args.server_command == "customer-add":
        return server_customer_add(args)
    if args.command == "server" and args.server_command == "split-store":
        return server_split_store(args)
    if args.command == "server" and args.server_command == "stores":
        return server_stores(args)
    if args.command == "server" and args.server_command == "installation-record":
        return server_installation_record(args)
    if args.command == "server" and args.server_command in ("store-detach", "store-attach", "store-export",
                                                            "store-destroy", "customer-key"):
        return server_act(args)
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
