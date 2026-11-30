"""Every word the console says (ADR-0003 decision 8): one module, so that another face of it - an Arabic one - can
be added beside this one without touching a page's logic. English and ASCII (rule 12). The standard library
only; nothing here reads a value of any tenant: the functions put the numbers and the names they are given into
words, and the pages escape what they show.
"""

LANG, DIR = "en", "ltr"
PRODUCT = "Raqib 2"
PLACES = "The console's places"
NAV = (("fleet", "Fleet"), ("findings", "Findings"), ("enrolment", "Enrolment"), ("record", "Record"),
       ("accounts", "Accounts"))
TITLES = {"fleet": "Fleet", "findings": "Findings", "record": "Record", "accounts": "Accounts", "enrolment": "Enrolment",
          "endpoint": "Endpoint", "sign-in": "Sign in", "first-run": "First run"}
ORGANISATION = "Organisation"
SIGNED_IN_AS = "Signed in"
SERVER_TIME = "Server's clock"
SIGN_OUT = "Sign out"
ROLES = {"administrator": "administrator", "analyst": "analyst", "auditor": "auditor"}
NEWER = "Back to the newest"
OLDER = "Older"
NEXT = "Next"
NONE = "none"

# a state is always said in a word, beside any colour (decision 8)
STATES = {"active": "ACTIVE", "silent": "SILENT", "never": "NEVER HEARD", "break": "BREAK", "whole": "WHOLE",
          "alarm": "ALARM"}

# --- the fleet ---------------------------------------------------------------------------------------------------
FLEET_INTRO = ("Every endpoint of the organisation: when the console last heard it, by the server's clock, and "
               "whether it is silent - not heard for more than three of its own beats.")
FLEET_EMPTY = "No endpoint of this organisation has been heard by the console."
STATE = "State"
ENDPOINT = "Endpoint"
HEARD = "Last heard (server's clock)"
SINCE = "Since then"
BEAT = "Its beat"
ENGINE = "Engine"
POLICY = "Policy"
BLIND = "Cannot see"


def fleet_silent(silent, total):
    return ("%d of the organisation's %d endpoints %s silent: not heard for more than three of %s own beats, "
            "whatever page is shown." % (silent, total, "is" if silent == 1 else "are",
                                          "its" if silent == 1 else "their"))


def fleet_heard(total):
    return "Each of the organisation's %d endpoints was heard within three of its own beats." % total


def fleet_broken(broken, total):
    return "%d of the organisation's %d endpoints %s a break of a chain among %s lines." % (
        broken, total, "holds" if broken == 1 else "hold", "its" if broken == 1 else "their")


def endpoint_breaks(count):
    return "This endpoint holds %d break%s of a chain among its lines, whatever page is shown." % (
        count, "" if count == 1 else "s")


def silent_since(heard):
    return "silent since %s" % heard


def ago(seconds):
    """A span of time in words: 42 s, 3 min 5 s, 2 h 10 min, 4 d 3 h."""
    seconds = max(0, int(seconds))
    if seconds < 60:
        return "%d s" % seconds
    if seconds < 3600:
        return "%d min %d s" % (seconds // 60, seconds % 60)
    if seconds < 86400:
        return "%d h %d min" % (seconds // 3600, seconds % 3600 // 60)
    return "%d d %d h" % (seconds // 86400, seconds % 86400 // 3600)


def beat(seconds):
    return "%d s" % seconds


def blind_count(count, left=0):
    """ADR-0005 B-1: how many things an endpoint names that it cannot see, and how many of them its beat left out."""
    if left:
        return "%d named (%d left out of the beat)" % (count, left)
    return "%d named" % count if count else "nothing named"


# --- one endpoint ------------------------------------------------------------------------------------------------
SAID = "What it said of itself"
NAME = "Name"
CANNOT_SEE = "What it cannot see"
BLIND_NONE = "It names nothing it cannot see."
EVENTS = "Its events, newest first, with the server's time of receipt beside each"
EVENTS_NONE = "The console holds no event of this endpoint."
RECEIVED = "Received (server's clock)"
SEQ = "No."
CHAIN = "Chain"
KIND = "Kind"
SEVERITY = "Severity"
TIME = "Its own time"
RULE = "Rule"
SUMMARY = "Summary"
SUBJECT = "Subject"
LINE = "The line as it came"
CONTINUES = "continues"
BREAKS = {"none": "it holds no prev", "prev": "its prev is not of its shape",
          "names": "it does not follow the last line held of its run", "not an event": "it is no event of a run"}


def break_why(word):
    return BREAKS.get(word, word)




# --- findings ----------------------------------------------------------------------------------------------------
def findings_intro(kinds):
    return ("The organisation's events that carry an alarm - the engine's findings and holes in its capture alike "
            "(of the kinds %s) - newest first; each leads to its endpoint." % ", ".join(kinds))


FINDINGS_NONE = "The console holds no finding of this organisation."
ENGINE_FINDINGS = "The engines' own: findings and holes in capture, from the endpoints' lines"
SERVER_FINDINGS = ("The server's own, kept apart from every endpoint's chain: an endpoint fallen silent, heard "
                   "again, a gap its agent found in the engine's file, or a change in what it says of its machine")
SERVER_FINDINGS_NONE = "The server holds no finding of its own here."
FINDING_KINDS = {"silent": "silent", "heard again": "heard again", "gap": "a gap in what it sent",
                 "file": "the engine's file", "absent": "the server's own absence",
                 "run elsewhere": "a run under a second endpoint", "not written": "findings not written",
                 "bounded": "a bound reached", "another machine": "another machine under its credential",
                 "identity changed": "its host name or addresses changed",
                 "identity left out": "a part of what it says of itself, left out"}
TIMER_NEVER = ("The server's timer has not finished a pass of this organisation yet: no silence of its endpoints "
               "has been judged.")
FILE = "Its engine's file, as its agent says"
FILE_READ = "read"


def timer_old(passed, ago_):
    return ("The server's timer last finished a pass of this organisation at %s (%s ago), more than two of its "
            "ticks: silence is not being judged." % (passed, ago_))


def server_findings_count(count, alarms):
    return "The server holds %d finding%s of its own here, %d of them alarms." % (count, "" if count == 1 else "s",
                                                                               alarms)


def more_than(count):
    return "more than %d" % count
LAST_HEARD = "Last heard before (server's clock)"
DETAIL = "What was said"
AT_SERVER = "When (server's clock)"


def finding_kind(kind):
    return FINDING_KINDS.get(kind, kind)


def gap_too_long(size, digest):
    return "too long: a line of %d bytes, longer than one request carries, was passed unsent (sha256 %s)" % (
        size, digest)


# --- enrolment (ADR-0004 decision 2) -----------------------------------------------------------------------------
ENROLMENT_INTRO = ("An endpoint joins the organisation with an enrolment token: raqib2 agent enrol --server URL "
                   "--token TOKEN. A token is shown once, when it is made, and kept only as its digest; it ends at "
                   "its time or when its uses are spent, and an administrator can withdraw it.")
TOKEN_MARK = "Token (the start of its digest)"
TOKEN_ENDS = "Ends (server's clock)"
TOKEN_LEFT = "Uses left"
TOKEN_STATES = {"good": "good", "ended": "ended", "spent": "used up", "withdrawn": "withdrawn"}
TOKENS_NONE = "No enrolment token was made in this organisation."
MAKE_TOKEN = "Make an enrolment token"
TOKEN_HOURS = "Good for, in hours (at most 720: 30 days)"
TOKEN_USES = "Enrolments it is good for (at most 1000)"
MAKE = "Make the token"
WITHDRAW = "Withdraw"
TOKEN_MADE = ("The token was made, and the act is in the record. It is shown this once and kept nowhere but as "
              "its digest; copy it now:")
TOKEN_BOUNDS = "A token is good for 1 to 720 hours, and for 1 to 1000 enrolments."
TOKEN_WITHDRAWN = "The token was withdrawn, and the act is in the record."
TOKEN_NOT_HELD = "No token of that mark that is not withdrawn; nothing was changed."
ENROLMENT_READ_ONLY = "Only an administrator makes or withdraws a token; this role reads the page and changes nothing."
RECORD_ENROLMENT = "an endpoint's enrolment"


def token_left(left, uses):
    return "%d of %d" % (max(0, left), uses)


def record_token_made(mark, hours, uses):
    return "enrolment token made: %s, good for %d hours, for %d enrolments" % (mark, hours, uses)


def record_token_withdrawn(mark):
    return "enrolment token withdrawn: %s" % mark


def record_enrolled(name, system, mark):
    return "endpoint enrolled: %s (%s), by the token %s" % (name, system, mark)


def record_credential_withdrawn(name):
    return "endpoint's credential withdrawn: %s" % name


ENROLLED = "Its enrolment"
SYSTEM = "System"
ENROLLED_AT = "Enrolled (server's clock)"
CREDENTIAL = "Its credential"
CREDENTIAL_GOOD = "held: the endpoint sends with it"
NEVER_ENROLLED = "This endpoint was never enrolled: no credential of it is held."
WITHDRAW_CREDENTIAL = "Withdraw its credential"
WITHDRAW_SAYS = ("The endpoint is then not enrolled any more, and its name can be enrolled again with a new "
                 "token. The act is in the record.")
CREDENTIAL_WITHDRAWN = "Its credential was withdrawn, and the act is in the record."
CREDENTIAL_NOT_HELD = "No credential of this endpoint that is not withdrawn; nothing was changed."
WAITING = "Lines waiting, as its agent said at its last beat"


def credential_withdrawn_at(at):
    return "withdrawn at %s" % at

# --- the administrators' record ----------------------------------------------------------------------------------
RECORD_INTRO = ("The administrators' record: every act done here that changes anything, newest first, chained as "
                "events are. Nothing changes an entry.")
RECORD_NONE = "The record holds no entry."
AT = "When (server's clock)"
WHO = "Who"
WHAT = "What"
RECORD_BROKEN = "The chain of the entries shown is broken:"


def record_whole(low, high):
    return ("This page checks the entries it shows: the chain of entries %d to %d, and their link to the entry "
            "before them, is whole." % (low, high))


RECORD_FIRST_RUN = "first run: the first administrator made"
RECORD_SIGNED_IN = "signed in"
RECORD_SIGNED_OUT = "signed out"


def record_account_added(name, role):
    return "account added: %s, as %s" % (name, role)


# --- accounts ----------------------------------------------------------------------------------------------------
ACCOUNTS_INTRO = "The organisation's accounts. Each has one role: administrator, analyst or auditor."
ROLE = "Role"
MADE = "Made (server's clock)"
MAKER = "Made by"
ADD_ACCOUNT = "Add an account"
ACCOUNT_NAME = "Account name"
PASSWORD = "Password"
AGAIN = "The password again"
ADD = "Add the account"
OWN_PASSWORD = "Your own password, again (it stands where the second factor will)"
OWN_PASSWORD_WRONG = "Your own password is not right; nothing was changed."
ACCOUNTS_READ_ONLY = "Only an administrator adds an account; this role reads the page and changes nothing."
ACCOUNT_ADDED = "The account was added, and the act is in the record."
ACCOUNT_HELD = "An account of that name is held already; nothing was changed."
ROLE_WRONG = "A role is one of administrator, analyst and auditor."
NAME_WRONG = "A name of 1 to 200 characters, with no control character."
PASSWORDS_DIFFER = "The two passwords are not the same."


def password_short(least):
    return "A password of at least %d characters, and at most 1024." % least


# --- before a session --------------------------------------------------------------------------------------------
SIGN_IN = "Sign in"
SIGN_IN_ORGANISATION = "Organisation's name"
SIGN_IN_REFUSED = "The organisation, the name or the password is not right."
SECOND_FACTOR_NOT_BUILT = ("A second factor at sign-in is not built yet (threat model T-7): this console asks a "
                           "password alone.")
FIRST_RUN_DONE = "The first administrator was made. Sign in."


def sign_in_wait(seconds):
    return "Too many failed sign-ins: try again in %s." % ago(seconds)


FIRST_RUN = "First run"
FIRST_RUN_SAYS = ("No administrator exists yet. Give the one-time code that `raqib2 server init` printed, and make "
                  "the first administrator. It works once.")
CODE = "One-time code"
FIRST_RUN_MAKE = "Make the first administrator"
FIRST_RUN_REFUSED = "That is not the one-time code of this installation, or it was used."

# --- errors (decision 7): a number and no detail of the fault -----------------------------------------------------
ERRORS = {400: "The request was not understood.", 403: "Refused.", 404: "Not found.",
          405: "Not a method this address takes.", 413: "Too large.", 429: "Too many requests.",
          500: "The console failed. Nothing of the fault is shown."}
ERROR = "An error."
BACK = "Back to the console"


def error_title(code):
    return "Error %d" % code


# --- the console's log (decision 7): no value of a tenant, no secret ----------------------------------------------
LOG_ANSWER = "%s %d"
LOG_FAULT = "%s: a fault of the kind %s; its detail is not logged"
LOG_TIMER = "the server's timer: a fault of the kind %s; its detail is not logged; it goes on"
OTHER_PATH = "(a path the console does not serve)"


# ADR-0007 decision 2: a machine's identity, on the Fleet and on its page
HOST = "Host name"
ADDRESS = "Address it reaches the console from"
NOT_KNOWN = "not known"
OS = "System"
NOT_SAID = "not said"
SEARCH_LABEL = "Find an endpoint by its enrolled name, host name, address, hardware address or system"
SEARCH = "Find"
SEARCH_ALL = "All endpoints"


def search_found(count, text, more=False):
    return "%s%d endpoint%s found by %s." % ("More than " if more else "", count, "" if count == 1 else "s", text)


SEARCH_NONE = "No endpoint of this organisation is found by that."
IDENTITY = "Its machine, as it says of itself"
IDENTITY_NONE = ("Its agent has said nothing of its machine: an agent before 0.7.0 does not, and one of 0.7.0 says it "
                 "at its enrolment and in every beat.")
IDENTITY_AT = "Said (server's clock)"
HOST_NAME = "Host name"
VERSION = "System's version"
INTERFACES = "Its interfaces that are up and are not the loopback"
INTERFACES_NONE = "It names no interface that is up and is not the loopback."
INTERFACE = "Interface"
HARDWARE = "Hardware address"
IPV4 = "IPv4 addresses"
IPV6 = "IPv6 addresses"
NOT_READ = "not read"
NOT_READ_SAID = "What it could not read of its machine"
HEARD_FROM = "Where the console heard it from"
HEARD_FROM_SAYS = ("The address its agent's requests came from, as the console saw it - behind the organisation's "
                   "proxy, the address the proxy gives. It is the console's word, not the endpoint's.")
ORIGIN = "Address"
ORIGIN_AT = "Last heard so (server's clock)"
ORIGIN_NONE = "The console has not kept the address it heard this endpoint from yet: it does at its next beat."

# ADR-0007 decisions 4 and 5: installing an endpoint from the console
ADD_MACHINE = "Add a machine"
ADD_MACHINE_SAYS = ("Give another machine of the network its agent. Name its system: the console makes a token good "
                    "for one use and for one hour, and a short script made for this console. Run the script as root "
                    "on that machine; it asks there for the token, which never stands on a command line.")
MACHINE_SYSTEM = "Its system"
MACHINE_LINUX = "Linux"
MACHINE_WINDOWS = "Windows: not built yet"
MACHINE_MAKE = "Make the token and the script"
MACHINE_SYSTEM_WRONG = "Only Linux is built; Windows is not built yet. Nothing was made."
MACHINE_MADE = ("A token was made for one machine - one use, one hour - and the act is in the record. The token is "
                "shown this once.")
MACHINE_TOKEN = "The token: type it on that machine when the script asks for it"
MACHINE_DOWNLOAD = "Download the script"
MACHINE_DOWNLOAD_SAYS = "then, on that machine: sudo sh raqib2-add-machine.sh"
MACHINE_COMMAND = ("Or type this on that machine, as one command: it fetches the script from this console - its address "
                   "is good for this token's hour - checks it against the digest below, and runs it.")
MACHINE_FINGERPRINT = "The certificate this console serves, by its SHA-256 fingerprint:"
NO_BUNDLE = ("This console holds no endpoint's bundle of its number, so no machine can be given its agent from here. "
             "Give it one: install-server.sh of this number places the endpoint's bundle its server's bundle carries "
             "in the console's state; or run the console with --bundles DIR, a folder holding the endpoint's bundle "
             "(raqib2-VERSION-linux-agent.tar and its .sha256, made by tools/build.sh).")
BUNDLE_DIFFERS = ("The endpoint's bundle this console holds does not match its digest: no script is made. Install the "
                  "server's bundle of this number again.")
LOOPBACK_ALONE = ("This console listens on loopback alone: no other machine reaches it, so none can be given its "
                  "agent from here. It is made reachable by install-server.sh --self-signed NAME[,ADDRESS] (a "
                  "certificate made on this machine) or --cert FILE --key FILE (a certificate of the organisation's "
                  "own authority).")
BEHIND_ORIGIN = ("This console stands behind the organisation's proxy (--origin) and does not hold the certificate the "
                 "proxy shows, so it cannot make a script that checks it. Give a machine its agent by hand: from the "
                 "endpoint's bundle, sudo sh install-agent.sh --server URL --token-file FILE.")
CERTIFICATE_NOT_READ = "The certificate this console serves could not be read: no script is made."
REACHED_BY_LOOPBACK = ("This page was reached by a loopback address: open the console by the name or the address other "
                       "machines reach it by, and make the script there.")
HOST_NOT_TAKEN = ("This page was reached by a name that is not a name of a machine or an address: no script is made.")


def machine_checks(fingerprint, digest, self_issued):
    return ("The script refuses the console unless its certificate's SHA-256 fingerprint is %s, and the endpoint's "
            "bundle unless its SHA-256 is %s. %s" % (fingerprint, digest, machine_way(self_issued)))


def record_machine_token(mark, system, address):
    return "an enrolment token %s... made to add one machine (%s) by %s: one use, one hour" % (mark, system, address)


def record_bundle_fetched(mark):
    return "the endpoint's bundle fetched with the token %s..." % mark


def record_script_fetched(mark):
    return "the script of the token %s... fetched" % mark


# ADR-0007 A-4: what the server left out of what an endpoint said of itself - its own words, and counts
NOT_SAID_WORD = "not said"
NOT_AN_ADDRESS = "not an address"
LOCAL_NOT_AN_ADDRESS = "the address it reaches the console from is not an address: left out"


def identity_left_whole():
    return "what it said of itself is not of its form: left out whole"


def identity_left_words(count):
    return "%d word%s not of its identity: left out" % (count, "" if count == 1 else "s")


def identity_left_part(part):
    return "its %s is not of its form: left out" % part


def identity_left_interface(place):
    return "the interface at place %d is not of its form: left out" % place


def identity_left_of(place, part):
    return "the interface at place %d: its %s is not of its form: left out" % (place, part)


def identity_left_addresses(place, count):
    return "the interface at place %d: %d address%s with a zone or not of its form, left out" % (
        place, count, "" if count == 1 else "es")


def identity_cut(what, count, bound):
    return "%d %s more, past the bound of %d: left out" % (count, what, bound)


NO_ADDRESS = ("The certificate this console serves names no address other machines reach it by (a DNS name or an IP "
              "address that is not the loopback): no script is made. Give it a certificate that names one.")
ADDRESS_NOT_OFFERED = "That address is not one the console's certificate names: nothing was made."
MACHINE_ADDRESS = "The address that machine reaches the console by (the names its certificate holds)"
DEVICE = "A device behind it"
DEVICE_YES = "yes"
DEVICE_NO = "no"


def machine_way(self_issued):
    if self_issued:
        return ("The certificate this console serves is its own, made for itself: the script checks it by its "
                "fingerprint alone, and hands it to the agent, which verifies the console by it alone.")
    return ("The certificate this console serves is of an authority: the script checks the console by that machine's "
            "own store and by its fingerprint, and the agent verifies the console by that store; a certificate an "
            "earlier install kept there is removed.")


def machine_digest(digest):
    return "The script's SHA-256, which the command checks before it runs it: %s" % digest
