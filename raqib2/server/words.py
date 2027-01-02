"""Every word the console says (ADR-0003 decision 8): one module, so that another face of it - an Arabic one - can
be added beside this one without touching a page's logic. English and ASCII (rule 12). The standard library
only; nothing here reads a value of any tenant: the functions put the numbers and the names they are given into
words, and the pages escape what they show.
"""

LANG, DIR = "en", "ltr"
PRODUCT = "Raqib 2"
PLACES = "The console's places"
# ADR-0029 A-2: the places in their groups, each by the word of its address; A-1: a place's name is its page's
# head (TITLES), said once
NAV = (("Watch", ("overview", "fleet", "findings")), ("Investigate", ("search", "cases", "reports")),
       ("Set up", ("enrolment", "groups", "output")), ("Administration", ("accounts", "settings", "record")))
# ADR-0029 B-5: a page that is no place marks the place it is reached from
REACHED_FROM = {"endpoint": "fleet", "timeline": "fleet", "case": "cases", "group": "groups",
                "provider-record": "provider"}
TITLES = {"overview": "Overview", "fleet": "Endpoints", "findings": "Alerts", "record": "Activity record",
          "accounts": "Accounts", "enrolment": "Add machines", "glossary": "Glossary",
          "endpoint": "Endpoint", "sign-in": "Sign in", "first-run": "First run", "sign-in-code": "Your code",
          "provider": "Provider", "second-factor": "Second factor", "provider-record": "The installation's record",
          "output": "Outputs", "groups": "Groups and policies", "group": "Group", "settings": "Settings"}
ORGANISATION = "Organisation"
SIGNED_IN_AS = "Signed in"
SERVER_TIME = "Server time"   # ADR-0029 A-4
TEXT_UNWRITTEN = ("Some text on this page held characters that could not be shown: each stands here as "
                  "\ufffd. What the console keeps is as it came.")   # ADR-0029 E-1
ABOUT_PAGE = "About this page"   # A-6: the closed part at each page's foot
# ADR-0025: a time shown in the organisation's own time
TIME_AS_KEPT = "as kept: not read as a time"
TIME_IN_KEPT = "a time inside a kept line stands as it was written, in UTC"   # A-5: a record's, a finding's detail
TIME_ZONE_UNREAD = ("The zone set for this page could not be read, or is not known to this server: its times are shown "
                    "in UTC (+00:00), never in a zone guessed. Every time is kept and sent in UTC; %s." % TIME_IN_KEPT)
LOG_ZONE_UNREAD = ("a zone a page is shown in could not be read (a failure of the kind %s): the page is shown in UTC "
                   "and says so; this is said once for each kind while the console runs (ADR-0025 A-4)")


def times_shown(zone, offset, provider=False):
    """ADR-0025 decision 5, made true by A-5: said once on each page that shows a time."""
    return ("Times here are shown in %s (%s now), the %s own zone, each with its offset; %s; every time is kept and "
            "sent in UTC." % (zone, offset, "provider's" if provider else "organisation's", TIME_IN_KEPT))


def zone_mark(zone, offset):
    """ADR-0029 A-4: the page's zone as a short mark: its name and its offset now; the sentence: times_shown."""
    return "%s %s" % (zone, offset)


SIGN_OUT = "Sign out"
ROLES = {"administrator": "administrator", "analyst": "analyst", "auditor": "auditor"}
NEWER = "Back to the newest"
OLDER = "Older"
NEXT = "Next"
NONE = "none"

# a state is always said in a word, beside any colour (decision 8)
STATES = {"active": "ACTIVE", "silent": "SILENT", "never": "NEVER HEARD", "break": "BREAK", "whole": "WHOLE",
          "alarm": "ALARM",
          # ADR-0012 decision 6: what an endpoint said of its policy
          "held": "HELD", "behind": "BEHIND", "refused": "REFUSED", "none": "TAKING NONE",
          "not_policy": "RULES NOT THE POLICY'S",   # ADR-0029 AR-2
          "lost": "GROUP NOT KEPT"}   # A-6: its group is not one the store keeps
# ADR-0029 A-9: each state's plain word, beside its exact one above; the Endpoints list shows them (L-2)
PLAIN = {"active": "Reporting", "silent": "Silent", "never": "Never reported", "break": "Record broken",
         "whole": "Record intact", "alarm": "Alarm", "held": "Up to date", "behind": "Out of date",
         "refused": "Policy refused", "not_policy": "Rules not the policy's",   # AR-2
         "none": "No policy", "lost": "Group missing",
         "unwatched": "Places not watched", "unsaid": "Not said"}   # M-6: what it said of its protected places

# ADR-0029 A-5, D-8: the strip beneath the head of every page of a customer
STRIP = "The organisation's endpoints now, and the alarms among its newest alerts"
STRIP_UNREAD = ("The counts of endpoints could not be read: how many are silent, and how many of their records "
                "are broken, is not known on this page.")
LOG_STRIP_UNREAD = ("the counts of endpoints at the head of a page could not be read (a failure of the kind "
                    "%s): the page says so; this is said once for each kind while the console runs "
                    "(ADR-0029 A-5)")


STRIP_ALERTS_UNREAD = ("The newest alerts could not be read: how many alarms stand among them is not known "
                       "on this page.")
LOG_STRIP_ALERTS_UNREAD = ("the newest alerts, counted at the head of a page, could not be read (a failure "
                           "of the kind %s): the page says so; this is said once for each kind while the "
                           "console runs (ADR-0029 D-8)")


def strip_said(state, count):
    if state == "break":   # E-4
        return "%d record%s broken" % (count, "" if count == 1 else "s")
    return "%d endpoint%s %s" % (count, "" if count == 1 else "s", PLAIN[state].lower())


def strip_alarms(count):
    """ADR-0029 D-8."""
    return "%d alarm%s among the newest alerts" % (count, "" if count == 1 else "s")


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


# ADR-0029 Amendment L: the Endpoints list - the heads of its six columns, and the labels of a row's "More"; the
# older words (HEARD, SINCE, BEAT, CHAIN, ADDRESS) stand as the title of the label that took their place
ROW_HEARD = "Last heard"
ROW_RECORD = "Record"
ROW_MORE = "More"
ROW_FROM = "Reaches the console from"
ROW_EVERY = "Reports every"
ROW_HOLDS = "Policy it holds"
ROW_REFUSED = "Why it refused"
# L-3: the filters, each by the store's own word (store.ENDPOINTS_ONLY): its link, and the list's head
FLEET_FILTERS = "Filters of the list"
FLEET_ALL = "All"
FLEET_SHOWN = {"silent": ("Silent", "Silent endpoints"),
               "broken": ("Record broken", "Endpoints with a broken record"),
               "behind": ("Policy out of date", "Endpoints with a policy out of date"),
               "not_policy": ("Rules not the policy's",   # AR-3
                              "Endpoints that say the rules in force are not the policy's")}
FLEET_FILTER_UNKNOWN = ("The address of this page asks for a filter, a group or a place in the list that this "
                        "page does not know, so no list is shown. Choose a filter here.")
FLEET_ORDER = "The silent stand first, then those whose record is broken, then the rest, each by name."
FLEET_COUNT_UNREAD = "How many endpoints this list holds, and which of them are shown here, could not be read."
FLEET_NONE_MATCH = "No endpoint matches this filter."
FLEET_NONE_FOUND = "No endpoint matches this filter and what was typed together."
FLEET_CLEAR = "Clear the filter"
FLEET_FIND_BY = "Name, address or system"
FIND_NOT_TEXT = ("What was typed holds a character that is no part of a text (a control character): nothing "
                 "was looked for, and no list is shown. Type it again.")
PREVIOUS = "Previous"
LOG_FLEET_COUNT_UNREAD = ("how many endpoints a list on the Endpoints page holds could not be read (a failure "
                          "of the kind %s): the page says so; this is said once for each kind while the "
                          "console runs (ADR-0029 L-4)")


def find_too_long(taken, most):
    """ADR-0029 M-4: the one bound of what is typed in the field, said as the field counts it."""
    return ("Too long to find by: it takes %d places, and the field holds %d. A Latin letter or a digit takes "
            "one, an Arabic letter two, other signs up to four. Nothing was looked for, and no list is shown: "
            "type less of it." % (taken, most))


def places_in_sight(count):
    """M-5: a protected place not watched, in the row's own sight."""
    return "%s: %d" % (PLAIN["unwatched"], count)


# V-7: the same of an endpoint that has not said its protected places at all
PLACES_UNSAID_SHOWN = "Protected places not said"


def fleet_list(show=None, group=None, text=None):
    """L-3: the list's head: what it is a list of, by the filter, the group and the words typed."""
    said = FLEET_SHOWN[show][1] if show else "Endpoints" if group or text else SEARCH_ALL
    return said + (" in the group %s" % group if group else "") + (" found by %s" % text if text else "")


def fleet_count(said, count):
    """L-3: Silent endpoints, 3."""
    return "%s, %s" % (said, "{:,}".format(count))


def fleet_range(first, last, count):
    """L-4: 1 to 200 of 1,240."""
    return "%s to %s of %s" % tuple("{:,}".format(n) for n in (first, last, count))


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


def ago_short(seconds):
    """ADR-0029 L-1: the same span in its largest part alone, to be read at a glance: 42 s, 3 min, 2 h, 4 d."""
    return " ".join(ago(seconds).split()[:2])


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
EVENTS = "The lines it holds whole, newest first, with the server's time of receipt beside each"
EVENTS_NONE = "The console holds no line of this endpoint whole."
# ADR-0009 decisions 4 and 5: the lines the server holds whole, and the others, which are on the endpoint
ON_THE_ENDPOINT = ("Since the server keeps alarms alone (ADR-0009), it holds whole only a line that carries an alarm, "
                   "breaks its run's chain, or is of a kind not known to carry none; every other line was checked "
                   "against its run's chain and counted, and is on the endpoint, in the engine's own file. Lines held "
                   "before then are held whole, of every kind.")
RUNS = "Its runs of sending"
RUNS_SAID = ("Run by run: the lines the server counted, those it holds whole and those it only counted. The "
             "others are on the endpoint; a file collected later is set against each run's count and its chain value.")
RUNS_NONE = "The server holds no run of this endpoint."
RUN = "Run"
BEGUN = "Begun (server's clock)"
RUN_COUNTED = "Lines counted"
HELD_WHOLE = "Held whole"
ONLY_COUNTED = "Only counted (on the endpoint)"
CHAIN_VALUE = "Chain value"
NOT_KEPT = "not kept: the run was begun before the server kept runs' values"
GAP_NOT_PROVEN = "not kept: a gap of the run came without its digest"
UNKNOWN_KIND = "a kind the console does not know: shown as its line"


def digest_only(digest, n=None):
    return "Only its digest came (%s...)%s: the line is on the endpoint." % (
        digest[:12], "" if n is None else ", its number %d as the endpoint said it" % n)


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
          "again": "it names the start of its run, which was counted already: the run was sent again",
          "heads": "it names a line that is not the last counted of its run: the run's chain has two heads",
          "names": "it does not follow the last line held of its run", "not an event": "it is no event of a run"}


def break_why(word):
    return BREAKS.get(word, word)




# --- findings ----------------------------------------------------------------------------------------------------
def findings_intro(kinds):
    """ADR-0001 E-3 (ADR-0009 B-1): the kinds known to carry an alarm, and any other line that says it is one."""
    return ("The organisation's events that carry an alarm - the engine's findings and holes in its capture alike "
            "(of the kinds %s), and any line that says it is an alarm, of whatever kind, shown whole as a line of a "
            "kind not known - newest first; each leads to its endpoint." % ", ".join(kinds))


FINDINGS_NONE = "The console holds no finding of this organisation."
# ADR-0029 Amendment O: the Alerts page - the short heads of its two lists (O-2: the sentence each head was,
# below, stands whole in "About this page"), the heads of their columns, and the labels of a row's "More"; an
# older word (SEQ, CHAIN, SUBJECT, TIME, RECEIVED, LAST_HEARD, BEAT) is the title of the label in its place
ALERTS_SERVER = "From this server"
ALERTS_ENGINE = "From the endpoints"
ROW_WHAT = "What it is"
ROW_HAPPENED = "What happened"
ROW_RECEIVED = "Received"
ROW_WHEN = "When"
ROW_NUMBER = "Number"
ROW_ABOUT = "What it is about"
ROW_OWN_TIME = "Time on the endpoint"
ROW_HEARD_BEFORE = "Last heard before"
OTHER_SEVERITY = "Other severity"
# O-5: the filters of the endpoints' list, each by the store's own word (store.ALARMS_ONLY): its link, and the
# list's head. P-1: the link of a level is the word a row it holds reads, and no other row does
ALERTS_SHOWN = {"high": ("High", "High alarms from the endpoints"),
                "medium": ("Medium", "Medium alarms from the endpoints"),
                "low": ("Low", "Low alarms from the endpoints"),
                "holes": ("Holes in capture", "Holes in capture from the endpoints")}
ALERTS_FILTERS_SAID = ("Every line of the list from the endpoints is an alarm, a hole in capture among them. A "
                       "line reads High, Medium or Low where its severity is that level as the engine writes "
                       "it (high, medium, low), and that filter holds it. Any other severity an endpoint "
                       "sent - another word, the same word in other letters or with spaces about it, or none "
                       "- reads \"Other severity\" and stands under none of the three; but not a hole's own: a "
                       "hole in capture whose severity is hole, as the engine writes it, reads \"Hole in "
                       "capture\" alone. The text as it came is in the row's \"More\": between marks where it "
                       "holds a space at an end, two spaces together or a character that shows nothing, and "
                       "said as empty where nothing of it shows.")
SEVERITY_EMPTY = "empty: it shows nothing"   # R-1
SEVERITY_UNSEEN = "as it came, with spaces or characters that show nothing"
ALERTS_FILTER_UNKNOWN = ("The address of this page asks for a filter that this page does not know, so no list "
                         "is shown. Choose a filter here.")
ALERTS_COUNT_UNREAD = "How many alerts this list holds could not be read."
LOG_ALERTS_COUNT_UNREAD = ("how many alerts a list on the Alerts page holds could not be read (a failure of "
                           "the kind %s): the page says so; this is said once for each kind while the console "
                           "runs (ADR-0029 O-5)")
ALERTS_NONE_MATCH = "No alert matches this filter."
ALERTS_NONE_OLDER = "No alert in this list is older than the place this page's address names."
ENGINE_FINDINGS = "The engines' own: findings and holes in capture, from the endpoints' lines"
SERVER_FINDINGS = ("The server's own, kept apart from every endpoint's chain: an endpoint fallen silent, heard "
                   "again, a gap its agent found in the engine's file, a change in what it says of its machine, or a "
                   "change of a group or a policy made on this console")
SERVER_FINDINGS_NONE = "The server holds no finding of its own here."
FINDING_KINDS = {"silent": "silent", "heard again": "heard again", "gap": "a gap in what it sent",
                 "file": "the engine's file", "absent": "the server's own absence",
                 "run elsewhere": "a run under a second endpoint", "not written": "findings not written",
                 "bounded": "a bound reached", "another machine": "another machine under its credential",
                 "identity changed": "its host name or addresses changed",
                 "identity left out": "a part of what it says of itself, left out",
                 "output failing": "the output to the collector failing",   # ADR-0011 decision 5
                 "output well": "the output to the collector well again",
                 "output set aside": "an event the collector refused, set aside",   # ADR-0011 A-1
                 "output off while failing": "the output to the collector turned off while failing",   # A-7
                 "output change not told": "a change of the output not taken by the destination before",   # ADR-0019
                 "policy": "a group, a policy or an endpoint's group changed",   # ADR-0012 decision 5
                 "judging ended": "a policy's judging ended at its bound",       # A-1
                 "group not kept": "an endpoint in a group the console does not keep"}   # A-6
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


# ADR-0029 O-4: a finding of the server's own in a plain word; any other kind is its own words above, as a
# sentence
SERVER_PLAIN = {"silent": PLAIN["silent"], "heard again": "Heard again", "gap": "Gap in the engine's file",
                "identity changed": "Changed what it says of its machine", "policy": "Group or policy changed"}


def server_plain(kind):
    return SERVER_PLAIN.get(kind) or server_short(kind)


def no_summary(begins=""):
    """P-5: what happened, where the line gives no summary; begins: the start of a line of a kind not known."""
    return "The line gives no summary." + (" It begins: %s" % begins if begins else "")


def severity_marked(text, why):
    """ADR-0029 R-1: a severity whose text the eye would not tell from another, between marks, and why."""
    return '"%s" (%s)' % (text, why)


def alerts_list(show=None):
    """O-2, O-5: the head of the endpoints' list, by the filter chosen."""
    return ALERTS_SHOWN[show][1] if show else ALERTS_ENGINE


def gap_refused(why, digest):
    return "refused: a line the server refused was passed unsent (%s; sha256 %s)" % (why, digest)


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
WITHDRAW_SAYS = ("The endpoint is then not enrolled any more: nothing it sends is taken from then on, and "
                 "its name can be enrolled again with a new token. The act is in the record.")
CREDENTIAL_WITHDRAWN = "Its credential was withdrawn, and the act is in the record."
CREDENTIAL_NOT_HELD = "No credential of this endpoint that is not withdrawn; nothing was changed."
WAITING = "Lines waiting, as its agent said at its last beat"


def credential_withdrawn_at(at):
    return "withdrawn at %s" % at


# --- ADR-0029 Amendment R: an endpoint's page ---------------------------------------------------------------
# R-4: its sections, in the order they are used: each one's mark in the page's address, and its head; the older
# heads (SERVER_FINDINGS, CANNOT_SEE, SAID, IDENTITY, POLICY_ON_ENDPOINT, RUNS, EVENTS) stand as a head's title,
# a part's own head or in "About this page"
SECTIONS = (("alerts", TITLES["findings"]), ("cannot-see", BLIND), ("machine", "Machine"), ("policy", POLICY),
            ("runs", "Runs"), ("lines", "Lines"))
SECTIONS_SAID = "The parts of this page"
# R-2: each alarm that stands for the endpoint now, one line: these, NOT_POLICY_SHOWN and refused_shown()
STANDING_FILE = "Its agent found a gap in the engine's file"
STANDING_PLACES = "It has not said its protected places"
STANDING_LOST = "Its group is not one this console keeps"


def standing_lines(count):
    """U-6: the alarms among the endpoint's newest lines."""
    return "%s among its newest lines" % many(count, "alarm")


def standing_unprotected(count):
    """U-6: the places the endpoint itself says are not protected."""
    return "%s, as it said" % many(count, "place not protected", "places not protected")


def standing_nobody(count):
    """U-6: the findings nobody at the machine was told of (notices_nobody)."""
    return "%s told to nobody" % many(count, "finding")


def server_cut(most):
    """U-6: the server's findings of an endpoint, where it holds more than its page shows."""
    return ("The newest %d of what the server found of this endpoint are shown here, and there are older ones: "
            "the Alerts page goes on past them." % most)


KIND_NONE = "No kind given"   # R-5: a line held whole that says no kind
LINES_SAID = ("A line that carries an alarm reads here as it does on the Alerts page; any other says its kind "
              "alone, and what severity it gave is in its \"More\".")
LINES_NONE_OLDER = "No line held whole of this endpoint is older than the place this page's address names."
RUNS_NONE_OLDER = "No run of this endpoint is older than the place this page's address names."


def refused_shown(word):
    """R-2, R-6: a refusal its engine keeps, in sight beside whatever state its policy reads."""
    return "Its engine refused the policy %s" % word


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
OWN_PASSWORD = "Your own password, again"
OWN_PASSWORD_WRONG = "Your own password, or your code, is not right; nothing was changed."
ACCOUNTS_READ_ONLY = "Only an administrator adds an account; this role reads the page and changes nothing."
ACCOUNT_ADDED = "The account was added, and the act is in the record."
ACCOUNT_HELD = "An account of that name is held already; nothing was changed."
ROLE_CHOOSE = "Choose a role"   # ADR-0029 AI-4
ROLE_WRONG = "A role is one of administrator, analyst and auditor."
NAME_WRONG = "A name of 1 to 200 characters, with no control character."
PASSWORDS_DIFFER = "The two passwords are not the same."


def password_short(least):
    return "A password of at least %d characters, and at most 1024." % least


# --- before a session --------------------------------------------------------------------------------------------
SIGN_IN = "Sign in"
SIGN_IN_NAME = "Your name, as name@suffix"
SIGN_IN_NAME_PLAIN = "Your name"
SIGN_IN_REFUSED = ("The name or the password is not right, or the organisation is one that cannot be served now "
                   "(ADR-0023 A-6: one answer for every refusal).")
FIRST_RUN_DONE = "Made. Sign in as"


def first_run_done(signs):
    return "%s %s." % (FIRST_RUN_DONE, signs)


def sign_in_wait(seconds):
    return "Too many failed sign-ins: try again in %s." % ago(seconds)


FIRST_RUN = "First run"
FIRST_RUN_SAYS = "Give the one-time code you were given, and make the account it is for. A code works once."
CODE = "One-time code"
FIRST_RUN_MAKE = "Make the account"   # ADR-0029 J-4: whichever first account its code is for
FIRST_RUN_REFUSED = ("No account is made with that code: it is not the one-time code of this installation, or it was "
                     "used, withdrawn or ended. Where it was used by you, sign in with the name and the password you "
                     "gave with it: that shows whether the account was made.")   # ADR-0024 E-2: true of a code used too
FIRST_RUN_NOT_KNOWN = ("The store failed as the account was made, and it is not known whether it was made. Signing in "
                       "with that name and that password shows it. Where the sign-in is refused, or leads back to "
                       "this page, give the code again.")   # ADR-0024 D-1
# ADR-0024 E-2: a code that was right is never said as one that is not this installation's
FIRST_RUN_STORE_FAILED = ("The store failed, was busy or was not served when the code was given: no account was made, "
                          "and the code is open still. Give it again in a moment; where it fails again, tell who runs "
                          "this console.")
# F-2: "no account was made" (above) is said only where an account was looked for and none stood; where the look failed:
FIRST_RUN_NOT_LOOKED = ("The store failed, was busy or was not served when the code was given, so it is not known "
                        "whether an account was made with it, by this giving or by one before. Signing in with the "
                        "name and the password you gave shows it. Where the sign-in is refused, or leads back to this"
                        " page, give the code again in a moment; where it fails again, tell who runs this console.")
# F-9: said to whoever gives any code, right or not: it says nothing of the code
FIRST_RUN_NOT_JUDGED = ("The store failed or was busy when the code was given, so the code was not judged: this says "
                        "nothing of whether it is right. Give it again in a moment. Where you gave it before, signing"
                        " in with the name and the password you gave then shows whether the account was made. Where "
                        "it fails again, tell who runs this console.")
FIRST_RUN_STANDS = ("This organisation holds an account already, so no first administrator is made with this code. "
                    "Where you gave it before, the account may have been made then: signing in with the name and the "
                    "password you gave shows it.")
FIRST_RUN_NAME_HELD = ("An operator of that name is held already: no account was made, and the code is open still. "
                       "Give it again with another name.")
LOG_FIRST_RUN_FAILED = ("an account asked with a one-time code was not made, or is not known to have been: the store "
                        "failed (%s); it was answered as the store's failure (ADR-0024 E-2)")
LOG_FIRST_RUN_COUNTS_NOT_PASSED = ("an account was made with a one-time code, but what the giving counted could not be "
                                   "taken back (%s): each count ends by itself (ADR-0024 E-2)")
LOG_CODE_LEFT_OPEN = ("a first administrator was made, but its one-time code could not be closed (%s): it makes no "
                      "other; the console closes it where it next finds that organisation holding an account, and says "
                      "so (ADR-0024 E-1)")
LOG_FIRST_RUN_NOT_JUDGED = ("a one-time code given on the first-run page was not judged: the directory failed (%s); "
                            "it was answered in words, and nothing was made (ADR-0024 F-9)")
LOG_CODE_GAVE_UNSAID = ("a first administrator was made by its one-time code, which was closed before that giving had "
                        "ended, and the line that says so could not be written (%s); the line of the making is in its "
                        "organisation's own record (ADR-0024 F-7)")
LOG_CODE_NOT_LOOKED = ("a one-time code of the installation's first administrator is open, and it is not known "
                       "whether an account of its organisation stands: the look at it failed (%s). Every sign-in is "
                       "led to the first run until the look succeeds; signing in then shows it. Said once for each "
                       "kind of failure for the life of this console (ADR-0024 F-2)")
LOG_CODES_BEYOND = ("the timer: %d one-time code(s) of first administrators are open beyond the ones one pass looks "
                    "at: whether an account stands for them is not looked at until others are closed, taken, "
                    "withdrawn or ended. Said once while it lasts (ADR-0024 F-8)")
LOG_CODES_CLOSED = ("%d one-time code(s) of a first administrator, left open, closed by the console: an account of the "
                    "organisation stood (ADR-0024 E-1)")
LOG_CODE_NOT_CLOSED = ("a one-time code of a first administrator, left open where an account of its organisation "
                       "stands, could not be closed now (%s): it is tried again; signing in is not led to the first "
                       "run by it. Said once for each kind of failure for the life of this console (ADR-0024 E-1)")

# --- errors (decision 7): a number and no detail of the fault -----------------------------------------------------
ERRORS = {400: "The request was not understood.", 403: "Refused.", 404: "Not found.",
          405: "Not a method this address takes.", 413: "Too large.", 429: "Too many requests.",
          500: "The console failed. Nothing of the fault is shown.",
          503: "This organisation's store is not served now (ADR-0023): nothing was read or written. The provider's "
               "operators see why on the master page."}
# ADR-0029 I-4: a store that is busy is not one that is not served; and it is not said that nothing was written,
# for an act's write can stand where the page's own read after it found the store busy
STORE_BUSY = ("The store is busy now, and this page could not be made. Ask again in a moment. Where you had "
              "asked for a change, look first whether it was made.")
ERROR = "An error."
BACK = "Back to the console"


def error_title(code):
    return "Error %d" % code


# --- the console's log (decision 7): no value of a tenant, no secret ----------------------------------------------
LOG_ANSWER = "%s %d"
LOG_FAULT = "%s: a fault of the kind %s; its detail is not logged"
LOG_TIMER_SKIPPED = ("the timer: its %s of %d customers or sessions skipped this pass (late, or not begun): tried "
                     "again at the next (ADR-0023 F-10)")
LOG_TIMER = "the server's timer: a fault of the kind %s; its detail is not logged; it goes on"
OTHER_PATH = "(a path the console does not serve)"


# ADR-0007 decision 2: a machine's identity, on the Fleet and on its page
HOST = "Host name"
ADDRESS = "Address it reaches the console from"
NOT_KNOWN = "not known"
OS = "System"
NOT_SAID = "not said"
SEARCH_LABEL = "Find an endpoint by its enrolled name, host name, address, hardware address or system"
SEARCH_ALL = "All endpoints"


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
                    "for one use and for one hour, and a short script made for this console. On Linux, run the script "
                    "as root on that machine; it asks there for the token, which never stands on a command line. On "
                    "Windows, run it in a command prompt opened as an administrator; it carries the token itself.")
MACHINE_SYSTEM = "Its system"
MACHINE_LINUX = "Linux"
MACHINE_WINDOWS = "Windows"
MACHINE_MAKE = "Make the token and the script"
MACHINE_SYSTEM_WRONG = "That is not a system this page offers (Linux, Windows). Nothing was made."
MACHINE_MADE = ("A token was made for one machine - one use, one hour - and the act is in the record. The token is "
                "shown this once.")
MACHINE_TOKEN = "The token: type it on that machine when the script asks for it"
MACHINE_OR = "Or"   # ADR-0029 I-2: the one command stands first, the script as a file after it
MACHINE_DOWNLOAD = "Download the script"
MACHINE_DOWNLOAD_SAYS = "then, on that machine: sudo sh raqib2-add-machine.sh"
MACHINE_COMMAND = ("Type this on that machine, as one command: it fetches the script from this console - its "
                   "address is good for this token's hour - checks it against the digest below, and runs it.")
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


def machine_checks(fingerprint, digest, way):
    return ("The script refuses the console unless its certificate's SHA-256 fingerprint is %s, and the endpoint's "
            "bundle unless its SHA-256 is %s. %s" % (fingerprint, digest, machine_way(way)))


def record_machine_token(mark, system, address):
    return "an enrolment token %s... made to add one machine (%s) by %s: one use, one hour" % (mark, system, address)


def record_many_token(mark, system, address, machines, days):   # ADR-0030 decision 2
    return "an enrolment token %s... made to add many machines (%s) by %s: %s" % (
        mark, system, address, _many(machines, days))


def _many(machines, days):
    return "%d machine%s, %d day%s" % (machines, "" if machines == 1 else "s", days, "" if days == 1 else "s")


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


def machine_way(way):
    """The trust handed to new machines (ADR-0007 A-3; ADR-0013 decision 6, A-3): True or "self", "authority", else
    each machine's own store."""
    if way == "authority":
        return ("New machines are given the organisation's own authority: the script checks the console by it, by "
                "its name and by its fingerprint, and hands it to the agent, which verifies the console by it alone.")
    if way is True or way == "self":
        return ("The certificate this console serves is its own, made for itself: the script checks it by its "
                "fingerprint alone, and hands it to the agent, which verifies the console by it alone.")
    return ("New machines are given no certificate: the script checks the console by that machine's own store of "
            "authorities and by its fingerprint, and the agent verifies the console by that store; a certificate an "
            "earlier install kept there is removed.")


# ADR-0010 decision 6, Amendment F: Windows from the console
NO_WINDOWS_BUNDLE = ("Windows cannot be added from this console: it holds no Windows endpoint's bundle of its number - "
                     "its server's bundle carries none. Build it with tools/build.sh --windows, give it to the "
                     "server's build by --windows-bundle FILE, and install the server's bundle again; or run the "
                     "console with --bundles DIR, a folder that also holds raqib2-VERSION-windows-agent-x64.zip and "
                     "its .sha256.")
WINDOWS_BUNDLE_DIFFERS = ("The Windows endpoint's bundle this console holds does not match its digest: no script is "
                          "made for Windows. Install the server's bundle of this number again.")
WINDOWS_BY_NUMBER = ("For Windows the page offers the names the console's certificate holds, and no address by number: "
                     "the system's curl reaching a console by an IP address was not measured. Choose a name. Nothing "
                     "was made.")
WINDOWS_NO_NAME = ("Windows cannot be added from this console: the certificate it serves names it by address alone, "
                   "and for Windows the page offers names alone (an address by number was not measured). Give it a "
                   "certificate that names it by a DNS name.")
MACHINE_WINDOWS_STORE = ("New machines are given no certificate: the script for Windows names none - that machine's "
                         "own store of authorities judges the console - and the install "
                         "is told --system-store. This form is held by its text alone: it was not measured on a "
                         "machine whose store knows an organisation's authority.")
WINDOWS_NOT_PLAIN = ("No script for Windows is made: a value it would carry holds a character the command shell reads "
                     "for itself, or the certificate is not plain lines of base64 between its two markers. Nothing "
                     "was made.")
MACHINE_WINDOWS_TOKEN = ("The token is written in the script below. While the token is good - not used, and within its "
                         "hour - the button gives the same script again, and each giving is written in the record; "
                         "keep the file as you would keep the token.")
MACHINE_WINDOWS_SAYS = ("Save the script on that machine as raqib2-add-machine.cmd, open a command prompt as an "
                        "administrator, and run it there. Whatever already runs as that administrator on that "
                        "machine can change the script before it is run, or the prompt it is run in: add a machine "
                        "before it is in the hands of what it is to watch. The script makes a new folder of its own "
                        "under the folder for programs and closes it to the system and administrators before it "
                        "writes anything there; writes the token there (and the console's certificate, where the "
                        "console made it for itself) and reads each file back; fetches the Windows bundle from this "
                        "console with curl, told first to read no configuration of its own, https alone and no "
                        "redirect; holds the bundle's SHA-256, by certutil, against the one written in it before "
                        "anything of the bundle is unpacked; unpacks it with tar; runs the bundle's own interpreter on its install; and removes its folder, ending with "
                        "the install's own number. It says each step, and stops in words at the first that fails. A "
                        "run broken off - an interrupt, a closed window - leaves that folder, closed, with the token "
                        "in it for its one use and one hour: an administrator removes it. No PowerShell is used. The "
                        "tools - net, icacls, curl, certutil, findstr and tar - are found by the SystemRoot of the "
                        "prompt it is run in, and its folder by that prompt's ProgramFiles: two values of the prompt, "
                        "which whatever runs as that administrator can change. The script clears its own names at its "
                        "start.")
MACHINE_WINDOWS_DOWNLOAD = "Download the script (raqib2-add-machine.cmd)"
MACHINE_WINDOWS_MEASURED = ("No one-line command is given for Windows: a command that fetches the script by a pinned "
                            "key was not measured. What was measured, on GitHub's Windows machine (Windows Server "
                            "2025): the system's curl refuses a console whose certificate no authority signed unless "
                            "that certificate is named to it, and then fetches the file whole; certutil gives a "
                            "file's SHA-256 as the second of three lines; tar unpacks a zip; the script as this "
                            "console makes it fetched, held, installed and enrolled an endpoint on loopback. Not "
                            "measured: Windows 10 and 11, a machine that is not GitHub's, a console over a network, a "
                            "console reached by an address by number (not offered), and an authority's certificate "
                            "judged by a machine's own store.")


def windows_checks(fingerprint, digest, self_issued=True):
    if self_issued == "authority":   # ADR-0013 A-3
        return ("The script names the organisation's own authority to the system's curl as the one it trusts (the "
                "console's certificate's SHA-256 fingerprint %s), and refuses the Windows bundle unless its SHA-256 is "
                "%s." % (fingerprint, digest))
    if self_issued is True or self_issued == "self":
        return ("The script names this console's certificate to the system's curl as the one certificate it trusts "
                "(its SHA-256 fingerprint %s), and refuses the Windows bundle unless its SHA-256 is %s." % (
                    fingerprint, digest))
    return ("The script names no certificate: that machine's own store judges this console (its certificate's SHA-256 "
            "fingerprint %s); it refuses the Windows bundle unless its SHA-256 is %s." % (fingerprint, digest))


def record_windows_script_given(mark, address):
    return "the script for Windows of the token %s... given again as a file, for %s" % (mark, address)


def windows_digest(digest):
    return ("The script's SHA-256 - check the file saved on that machine against it there, by certutil -hashfile "
            "raqib2-add-machine.cmd SHA256: %s" % digest)


def record_windows_bundle_fetched(mark):
    return "the Windows endpoint's bundle fetched with the token %s..." % mark


def machine_digest(digest):
    return "The script's SHA-256, which the command checks before it runs it: %s" % digest


# --- ADR-0008: the second factor, the provider's master page, entering a customer ------------------------------
FACTOR_NAV = "Second factor"
PROVIDER_NAV = "Provider"
FACTOR_CODE = "The code your authenticator shows, or one of your spare codes"
FACTOR_CODE_SAYS = "Your account has a second factor: give its code to finish signing in."
FACTOR_CODE_REFUSED = "The code is not right, or it was used already."
FACTOR_ASKED = "Your code, where your second factor is on"
FACTOR_INTRO = ("A second factor: a code of six digits that an authenticator makes from a key every 30 seconds "
                "(RFC 6238). With it on, signing in and every act that asks your own password ask the code too.")
FACTOR_ON = "Your second factor is on."
FACTOR_OFF = "Your second factor is off."


def factor_held(on):
    """ADR-0029 AI-2, AI-3: of an account or an operator in a list, under "Second factor": not said to the reader."""
    return "On" if on else "Off"


# ADR-0029 AK-1: beside on or off, in the row of an account that signs in by the organisation's own provider
FACTOR_PROVIDER = "(this console's; what the provider asks of this person is not known here)"

FACTOR_MUST = "A second factor is required of you before any other page of the console: turn it on here."
FACTOR_BEGIN = "Make a key"
FACTOR_KEY_SAYS = ("Your key is made, and shown this once. Give it to your authenticator, as text or as the address "
                   "below, then confirm it with the code the authenticator shows. It counts only once confirmed.")
FACTOR_KEY = "The key, as text"
FACTOR_ADDRESS = "The address an authenticator takes"
FACTOR_CONFIRM = "Confirm with a code"
FACTOR_CONFIRMED = ("Your second factor is on. Your ten spare codes, each good once, for a lost device - shown this "
                    "once and kept only as digests; keep them apart from the device:")
FACTOR_NOT_CONFIRMED = "That code does not match the key made; the second factor is not on."
FACTOR_CONFIRM_NOT_KNOWN = ("The store failed as your second factor was turned on, and it is not known whether it "
                            "was: it may be on, and its spare codes were not shown. Where this page says that it is "
                            "on, turn it off and on again to be given spare codes, by a code of the key you have, or "
                            "an administrator resets it (an operator's: another operator).")   # ADR-0024 D-9
FACTOR_ALREADY = "Your second factor is on already; nothing was changed."
RECORD_FACTOR_ON = "second factor turned on"
SIGN_IN_AS = "Its people sign in as name@"
REQUIRED_ON = "Every account of the organisation must have a second factor."
REQUIRED_OFF = "A second factor is not required of the organisation's accounts."
REQUIRE = "Require a second factor of every account of the organisation"
REQUIRE_SET = "Set whether one is required"
REQUIRED_SET = "The setting was changed, and the act is in the record."


def record_factor_required(on):
    return "second factor required of every account: %s" % ("yes" if on else "no")


PROVIDER_INTRO = ("Every customer of the installation, each read from its own store - at most four at once, each by "
                  "two seconds of its own (ADR-0023 decision 6); a page at a time.")
CUSTOMER = "Customer"
SUFFIX = "Suffix"
ENDPOINTS = "Endpoints"
SILENT_COUNT = "Silent"
ALARMS_HELD = "Alarms held"
SEARCH = "Search by name"
SEARCH_DO = "Search"
CUSTOMERS_NONE = "No customer is found."
ENTER_AUDITOR = "Enter as auditor"
ENTER_ADMIN = "Enter as administrator"
REASON = "The reason, in words"
ENTER_REFUSED = "Entering as an administrator asks your own password, your code and a reason; nothing was changed."
ADD_CUSTOMER = "Add a customer"
CUSTOMER_NAME = "Its name"
CUSTOMER_SUFFIX = "Its suffix (small letters, digits and hyphens; made from its name where left empty)"
# ADR-0029 AO-4: said of every failure of an adding that has no words of its own, and the row can stand after one
CUSTOMER_HELD = ("No customer was added by this act: one of that name or that suffix is held already, or it could "
                 "not be made now. Where a making of that name was begun and did not end - this one, or one "
                 "before it - its row in the list says so, or it was taken away; asked again under the same name "
                 "after two minutes, it is finished or begun anew.")
SUFFIX_WRONG = "A suffix is 1 to 32 small letters, digits and hyphens, not beginning or ending with one, nor provider."
OPERATORS = "The provider's operators"
ADD_OPERATOR = "Add an operator"
OPERATOR_ADDED = "The operator was added."
OPERATOR_HELD = "An operator of that name is held already; nothing was changed."
LEAVE = "Leave"


def customer_added(suffix):
    return ("The customer was made. Its first administrator is made on the first-run page with this one-time code, "
            "shown once and good for seven days; its people sign in as name@%s:" % suffix)


# ADR-0023 (D-10): each customer's store its own
CUSTOMER_NOT_SERVED = ("That customer's store is not served now: nothing was done. Its row says why; it is served again "
                       "once its store is (raqib2 server upgrade-store, or its file or database back).")
# ADR-0028 C-7: an adding refused at the place of its store, and C-6: one met by another still young
CUSTOMER_AT_ITS_PLACE = ("Refused: at the place of this customer's store lies something no adding of the "
                         "console's marked, or that cannot be read. It was not touched, and no customer was "
                         "added. raqib2 server customer-add, run at the machine under the same name, names it.")
CUSTOMER_BEING_MADE = ("Refused: an adding of a customer of that name was begun less than two minutes ago and "
                       "may still be running. Nothing was changed: ask again in two minutes.")
CUSTOMER_BEING_MADE_AHEAD = ("Refused: an adding of a customer of that name holds a time ahead of the clock "
                             "now (a clock was set back), and may still be running. Nothing was changed: ask "
                             "again in four minutes.")
CUSTOMER_AT_THE_MACHINE = ("On a database server each customer's database is made beforehand at the machine and the "
                           "customer added there: raqib2 server customer-add --stores-file FILE (ADR-0023, ruled B). "
                           "Nothing was made.")
NOT_SERVED_UNSAID = "its store is not served"
LOG_NOT_SERVED = ("%d customer(s) whose store is not served (ADR-0023 decision 4): each is a line of the installation's "
                  "record and a row of the master page; no other customer waits for them")
LOG_SERVED_AGAIN = "%d customer(s) served again: the span each was not is written as the server's absence for it"


def customer_not_served(why):
    return "not served: %s - its endpoints are answered busy and keep their lines" % why


def record_not_served(suffix, why):
    return "the customer %s is not served: %s (ADR-0023 decision 4)" % (suffix, why)


def record_served_again(suffix):
    return "the customer %s is served again (ADR-0023 decision 4)" % suffix


def installation_findings(n):
    return "%d finding(s) of the installation, each an alarm (ADR-0023 A-3):" % n


# ADR-0029 G-2: the frame's own read of them, failed
OWN_FINDINGS_UNREAD = ("The installation's own findings, each an alarm, could not be read: one may stand that "
                       "is not shown here.")
LOG_OWN_FINDINGS_UNREAD = ("the installation's own findings, shown at the head of a page, could not be read (a "
                           "failure of the kind %s): the page says so; this is said once for each kind while "
                           "the console runs (ADR-0029 G-2)")


def installation_finding(suffix, why, first, last, kind="store not served"):
    """A-3, A-9, decision 6: a finding of the installation, by its kind."""
    if kind == "customer key":
        return "the customer %s: %s - its sealed fields read as not set - since %s, last seen %s" % (
            suffix, why, first, last)
    if kind == "customer not passed":
        return "the customer %s: %s - since %s, last seen %s" % (suffix, why, first, last)
    return "the customer %s is not served: %s - since %s, last seen %s" % (suffix, why, first, last)


# ADR-0023 C-14, D-5: a key's findings that count the fields, by kind - numbers and kinds alone
FIELD_KINDS = {"f": "second factor's secret", "o": "output's token", "s": "single sign-on's client secret"}
COUNTED_WHY = {"sealed unopened": "fields sealed by a key the split's factor key did not open, read as not set",
               "sealed no key": "fields sealed, and no key of its own: none is made for it, they read as not set",
               "key unopened": "fields its key does not open, read as not set"}


def counted_why(prefix, counts):
    """C-14, D-5: a finding's reason with its counts by kind, a word of 64 bytes at most: 'prefix f2,o1'."""
    return "%s %s" % (prefix, ",".join("%s%d" % (k, counts[k]) for k in "fos" if counts.get(k)))


def finding_why(why, table):
    """A-3, D-5: a finding's reason in words - its counts by kind where it holds them."""
    for prefix, said in COUNTED_WHY.items():
        if why.startswith(prefix + " "):
            parts = []
            for part in why[len(prefix) + 1:].split(","):
                if part[:1] in FIELD_KINDS and part[1:].isdigit():
                    parts.append("%s of the kind %s" % (part[1:], FIELD_KINDS[part[:1]]))
            return "%s: %s" % (said, "; ".join(parts) or "none counted")
    return table.get(why, why)


# ADR-0023 A-9: a customer's key missing, unreadable or another - never made anew
KEY_MISSING_SAID = "its key is missing"
LOG_KEY_TROUBLE = ("ALARM: a customer's key is missing, unreadable or not the one it was made with (ADR-0023 A-9): it "
                   "is never made anew; its sealed fields read as not set; a finding of the installation says which")


def key_missing(why):
    return ("This organisation's key, which seals its second factors, its output's token and its single sign-on "
            "secret, is in trouble: %s. It is never made anew: those fields read as not set, and nothing of them can "
            "be set until the key is put back from the installation's backup of its key folder (ADR-0023 A-9)." % why)


def key_missing_held(why):
    """ADR-0029 AM-2: the same notice where the key's file is in trouble and the console works with the key it read."""
    return ("This organisation's key, which seals its second factors, its output's token and its single sign-on "
            "secret, is in trouble: %s. It is never made anew. This console still holds the key it read before, at its "
            "start or since, and works with it: what that key opens is read, and those fields can still be set. "
            "What is sealed until the key's file is back will not be read after this console's next start, if the file "
            "is not put back before it from the installation's backup of its key folder (ADR-0023 A-9)." % why)


def record_key_trouble(suffix, why):
    return "the customer %s: %s; its sealed fields read as not set (ADR-0023 A-9)" % (suffix, why)


def record_not_passed(suffix, why):
    return "the customer %s: %s; the others were passed on time (ADR-0023 decision 6)" % (suffix, why)


def record_passed_again(suffix):
    return "the customer %s: the timer's pass of it ends within its deadline again (ADR-0023 decision 6)" % suffix


def record_key_well(suffix):
    return "the customer %s: its key reads well again (ADR-0023 A-9)" % suffix


# ADR-0023 decision 7, B-5 (d), (g): removing a customer - each act's lines, its page's words
def customer_said(suffix, tenant):
    """How an act at the machine names its customer at the head of its lines in the installation's record (its suffix
    and id): read back where its suffix is freed (ADR-0024 E-3)."""
    return "the customer %s (%s)" % (suffix, tenant)


def record_customer_act(act, suffix, tenant, who):
    """B-5 (g): an act at the machine, in the installation's record - who, what, of which customer (its suffix and id)."""
    return "the customer %s (%s): %s by %s (ADR-0023 decision 7)" % (suffix, tenant, act, who)


def record_act(act, state, who, detail=""):
    """F-4: an act's line in the customer's own record - begun, then done or failed at a step - by the person at the
    machine (ADR-0023 decision 7, 8, E-5)."""
    return "the organisation's store %s %s by %s, by the server's command%s (ADR-0023 decision 7)" % (
        act, state, who, ": " + detail if detail else "")


def record_left_detached(operator, role):
    return "the provider's operator %s left (in as %s): the organisation's store was detached" % (operator, role)


def record_destroyed(who, at, suffix, tenant, kind, removed, version, method, given=""):
    """B-5 (d), F-4: the closing line of a destroy - who at the machine, when (UTC), the customer's suffix and identifier,
    its store's kind, what was removed, the method, and the product's version; in the installation's record alone."""
    return ("the customer %s (%s) destroyed by %s at %s: its store of the kind %s; removed: %s; the method: %s; raqib2 "
            "%s%s (ADR-0023 decision 7, B-5); its own record holds no closing line: its store is gone" % (
                suffix, tenant, who, at, kind, removed, method, version, "; " + given if given else ""))


CUSTOMER_REMOVED = ("That customer is detached or destroyed: nothing is done to it on a page - its acts are commands "
                    "at the machine (ADR-0023 decision 7). Nothing was changed.")


def customer_detached(since, let_go=None):
    return ("detached since %s: nothing of it is served or read; its store is kept where it is (raqib2 server "
            "store-attach at the machine); %s" % (since, "the console let go of it at %s" % let_go if let_go else
                                                  "the console has not yet let go of it (its timer's next pass)"))


DESTROYED_APART = "Customers destroyed (each row keeps its day alone; none is a customer now)"
DESTROYED_UNREAD = "The rows of destroyed customers could not be read now."


def destroyed_beyond(count):
    """ADR-0023 H-3 (S-7): the destroyed rows beyond the list's bound, counted and said."""
    return "%d more destroyed rows are kept and not listed here (beyond the list's bound)." % count


def customer_destroyed(day):
    return "destroyed on %s: its store and its key deleted, not sanitised; its row keeps the day alone" % day


def owed_lines(n):
    return ("%d line(s) are owed to customers' own records by an act across the directory and a customer's store "
            "(ADR-0023 decision 5): the timer's next pass writes them" % n)


def customer_alarms(events, findings):
    return "%d (%d of the engines, %d of the server)" % (events + findings, events, findings)


def entered(organisation, role, operator):
    return ("You are inside %s as %s, as the provider's operator %s; your entry and your leaving are in its record."
            % (organisation, role, operator))


def record_left_copied(operator, role):
    return ("the provider's operator %s left as %s: the store was copied while it was entered, and its session was "
            "not carried" % (operator, role))


def record_entered(operator, role, reason):
    return "the provider's operator %s entered as %s%s" % (operator, role, ": " + reason if reason else "")


def record_left(operator, role, lapsed=False):
    return "the provider's operator %s left (in as %s)%s" % (operator, role, ": its session lapsed" if lapsed else "")


def record_customer_made(operator):
    return "the organisation was made by the provider's operator %s" % operator


def operator_who(name):
    return "%s@provider" % name


# --- ADR-0008 Amendment A ---------------------------------------------------------------------------------------
NAME_AT = "A name holds no @."
FACTOR_NO_KEY = ("The console was started without the server's key that seals second factors (raqib2 server run "
                 "--factor-key FILE): a second factor cannot be turned on, nor its codes read, until it is given.")
FACTOR_TURN_OFF = "Turn the second factor off"
FACTOR_TURNED_OFF = "Your second factor is off, and the act is in the record."
RECORD_FACTOR_OFF = "second factor turned off"
RECORD_CODE_WRONG = "a sign-in: the password was right and the code was not"
# ADR-0008 C-1: a key the server's own key does not open, said as what it is
FACTOR_UNOPENED = ("Your second factor cannot be checked here: the server's key does not open it. Nothing was "
                   "counted against you. Tell your administrator (or the provider's operators).")
RECORD_FACTOR_UNOPENED = "a second factor could not be checked: the server's key does not open its key"
FACTOR_KEYS_UNOPENED = ("The server's key that seals second factors opens none of the second factors' keys this store "
                        "holds: it is not the key they were sealed with. No second factor can be checked until the "
                        "console is started with that key.")
FACTOR_RESET = "The second factor was reset, and the act is in the record."
RESET_FACTOR = "Reset the second factor of another account"
RESET = "Reset the second factor"
ACCOUNT_NOT_HELD = "No other account of that name; nothing was changed."
# ADR-0029 AP-3: a leaving, or a code's withdrawal, is made in the directory with its line kept there in the same write;
# the line is written in the customer's record then, or where it cannot be, later: never in a detached customer's
LINE_KEPT = ("is kept and is written there when its store can be written - for a customer that is detached, when it is "
             "attached - and it is lost with a customer that is destroyed first")
# ADR-0029 AO-2, AO-3, AP-1, AP-2: an entry refused once the store was asked for it. The refusal; then, of the session,
# where it was left and where it is now, as the page read it; then, in every state, what may be so (ENTER_MAY_BE)
ENTER_MOVED = ("This act did not enter the session into the customer asked for: the session was moved, or ended, "
               "at the same moment.")
ENTER_REMOVED = ("The customer asked for is detached or destroyed: no session enters it, and its acts are commands at "
                 "the machine (ADR-0023 decision 7). This act did not enter the session into it.")
ENTER_FAILED = ("The entry could not be written whole, so this act did not enter the session into the customer "
                "asked for (ADR-0023 decision 5).")
ENTER_NOT_KNOWN = ("The store failed as this entry was written, and it is not known from that whether it was "
                   "done.")
ENTER_MAY_BE = ("What may be so, and is not known to this page: every other session of this operator that was inside "
                "a customer may have been left there first, each leaving written in that customer's record or kept "
                "for it; and the record of the customer asked for may hold the line of this entry, even where the "
                "entry was not made.")


def session_left(organisation):
    return ("The session was inside %s when this was asked, and was left there first: the leaving is in the record "
            "of %s, or %s." % (organisation, organisation, LINE_KEPT))


SESSION_LEFT_DESTROYED = ("The session was inside a customer when this was asked that has been destroyed since: "
                          "nothing of that customer's record is kept.")


def session_inside(organisation, role):
    return "The session is inside %s now, as %s." % (organisation, role)


SESSION_NOWHERE = "The session is inside no customer now."
SESSION_ENDED = ("The session has ended: sign in again. Any customer it was inside was left: the leaving is in "
                 "that customer's record, or %s." % LINE_KEPT)
SESSION_UNREAD = ("Where the session is now could not be read, and is not known here: open this page again before "
                  "you ask anew.")
SESSION_UNREAD_LEFT = ("Whether the session was left at the customer it was inside when this was asked, and where "
                       "it is now, could not be read and is not known here: open this page again before you ask "
                       "anew.")
CODE_STATES = {"none": "none", "taken": "taken", "withdrawn": "withdrawn", "ended": "ended", "open": "open",
               "closed": "closed: an account stood"}   # ADR-0024 E-1: by the console, not taken by a giving
CUSTOMER_CODE = "First administrator's code"
MAKE_CODE = "Make another code"
CODE_WITHDRAWN = "The code was withdrawn, and the act is in the records."
CODE_NOT_OPEN = "No open code of that customer; nothing was changed."
CODE_NOT_OPEN_OPERATOR = "No open code of that digest; nothing was changed."
OPERATOR_CODES = "New operators' codes"
OPERATOR_CODES_NONE = "No code for a new operator was made."
CODE_MARK = "Code (the start of its digest)"
CODE_ENDS = "Ends (server's clock)"
TAKER = "Taken by"
RECORD_OPERATOR_CODE_WITHDRAWN = "a code for a new operator withdrawn"
# ADR-0029 AO-4: a code's line is written in the customer's record before the code; a withdrawal is made before its line
CODE_NOT_MADE = ("No other code was made: one is made only while the customer holds no account, and where the "
                 "store takes it. Where the store failed at this act, the customer's record may hold the line of "
                 "a code that was not made.")
CODE_REMOVED = ("That customer is detached or destroyed: nothing is done to it on a page - its acts are commands "
                "at the machine (ADR-0023 decision 7). No code was made; where it was removed at the very moment "
                "of this act, its record may hold the line of one.")
CODE_NOT_KNOWN = ("The store failed as this code was written, and it is not known whether it was kept. It is "
                  "shown nowhere, and a code given before it may open nothing now: make another. The customer's "
                  "record may hold the line of this one either way.")
CODE_VOIDED = ("The code was withdrawn and opens nothing, but the act did not end whole: its line is in the "
               "customer's record, or %s. The installation's own record holds no line of it." % LINE_KEPT)
CODE_NOT_VOIDED = "This act did not withdraw the code: the store did not take it now, and nothing was changed."
OPERATOR_CODE = "Make a code for a new operator"
OPERATOR_CODE_MADE = ("A one-time code for a new operator, shown once and good for seven days: the operator gives it "
                      "on the first-run page and chooses its own name and password there:")
RECORD_OPERATOR_CODE = "a code for a new operator made"
REMOVE_OPERATOR = "Remove another operator"
REMOVE_OPERATOR_DO = "Remove the operator"
RESET_OPERATOR = "Reset another operator's second factor"
OPERATOR_REMOVED = "The operator was removed - its entries left, each in its customer's record - and its sessions ended."
OPERATOR_NOT_REMOVED = ("Not another operator of that name, or the last; nothing was changed.")
# ADR-0029 AO-4: the removal of an operator that was inside a customer, refused. No customer is named: the one who
# reads it is not the one who was inside (rule 11)
OPERATOR_STAYS = ("This act did not remove the operator: it is the last, or it was removed or entered a customer "
                  "again at the same moment, or the store did not take the act.")
OPERATOR_REMOVAL_NOT_KNOWN = ("The store failed as this act was written, and it is not known from that whether "
                              "the operator was removed: the operators listed on this page say whether it stands. "
                              "The installation's record holds no line of this act.")
OPERATOR_LEFT = ("Before this was refused it left a customer it was inside, or more than one: each leaving is in "
                 "that customer's record, or %s." % LINE_KEPT)
OPERATOR_LEFT_NONE = "Nothing was changed."
OPERATOR_LEFT_UNREAD = ("Whether it left the customer it was inside when this was asked could not be read, and is "
                        "not known here.")
INSTALLATION_RECORD_LINK = "The installation's own record"
SERVER_COMMAND = "the server's command"


def record_factor_reset(target, by):
    return "second factor of %s reset by %s" % (target, by)


def record_first_operator(name):
    return "the provider's first operator %s made, by the code server init printed" % name


def record_operator_made(name, maker):
    return "the provider's operator %s made, by a code %s made" % (name, maker)


def record_operator_removed(name):
    return "the provider's operator %s removed" % name


def record_customer_added(suffix):
    return "customer added: %s" % suffix


def record_customer_code(suffix, done):
    return "the first administrator's code of %s %s" % (suffix, done)


THE_CONSOLE = "the console"   # ADR-0024 E-1: who closed it - no person did


def record_code_stood(suffix):
    """ADR-0024 E-1: a code closed because an account stood, never as taken: a line of the installation's record."""
    return record_customer_code(suffix, "closed by the console: an account of it stood, and a first administrator is "
                                        "made only where none does")


RECORD_CODE_CLOSED = "the first administrator's code closed by the console: an account of the organisation stood"
#                    ADR-0024 F-6: the customer's own record's


def record_code_gave(suffix):
    """ADR-0024 F-7: beside the line of a code the console closed - the account that stood was made by that very code,
    whose giving had not ended yet. A line of the installation's record: it names no account."""
    return record_customer_code(suffix, "had made the account that stood: the console closed it between the making and "
                                        "the end of that code's own giving")


def record_code_made(operator):
    return "a first administrator's code made by the provider's operator %s" % operator


def record_code_withdrawn(operator):
    return "the first administrator's code withdrawn by the provider's operator %s" % operator


def customer_code_made(suffix):
    return ("Another code for the first administrator of %s, shown once and good for seven days:" % suffix)


def record_server_command(what):
    return "%s, by the server's own command" % what


# ADR-0011: the output to Splunk's HTTP event collector - the page, the sender's words, the record's lines
OUTPUT_INTRO = ("The organisation's one output to a Splunk HTTP event collector of its own choosing. The server's timer "
                "sends; taking a line from an endpoint waits for nothing.")
OUTPUT_WHAT_LEAVES = ("What leaves, once it is turned on, sent from the console's server: each line the "
                      "server keeps that carries an alarm (of a kind that does, one that says alarm: true, "
                      "or a line that is no event), whole - which may hold a command line, and a secret in "
                      "it - each break of a chain as what it is, and each finding of the server's own but "
                      "those of the output itself, with the endpoint's name and host name, and each line of "
                      "the administrators' record - who did what, and when - to the collector named here: a "
                      "third party of the organisation's choosing. Nothing else: a line of another kind an "
                      "older store holds whole is not sent, and lines the server only counted are not sent: "
                      "it does not have them.")
OUTPUT_FROM_SERVER = ("The connection is made from the console's server. Its address is judged at each sending: the "
                      "machine's own, unspecified, the link's alone and multicast are refused always; a private "
                      "network's is taken in an installation of one organisation, and in a provider's only where its "
                      "operator allowed it for this organisation.")
OUTPUT_DOWN = ("A collector that is down is found when something waits to be sent; a trial tells sooner.")
OUTPUT_WAITING_OFF = "not counted while the output is off"
OUTPUT_TOKEN_WORD = "(the token)"
OUTPUT_INDEX_REFUSED = "the index is not one the collector takes (a setting of this output)"
OUTPUT_THIS_NETWORK = "of this network (0.0.0.0/8)"   # ADR-0011 C-2
OUTPUT_OWN_ADDRESS = "the server's own (its system answers for it)"
OUTPUT_PRIVATE_NOT_ALLOWED = ("a private network's - not allowed for this organisation by the provider's operator "
                              "(ADR-0011 A-4)")
OUTPUT_TRIAL_ASKED = "A trial is asked; the server's timer sends it, and this page says its answer when it has come."
OUTPUT_TRIAL_WAITS = "A trial waits already to be sent."
OUTPUT_TRIAL_WAITING = "A trial asked waits to be sent"
OUTPUT_TRIAL_LAST = "The last trial's answer"
RECORD_TRIAL_ASKED = "a trial event asked"
PRIVATE_SET = "The setting of a private network's address for the output is made, and the act is in both records."
PRIVATE_ALLOWED = "Output to a private network's address"
PRIVATE_ALLOW = "Allowed"
OUTPUT_NOT_MEASURED = ("Not measured against a real Splunk (open decision O-4): the collector's side was a stand of the "
                       "tests' own, written from Splunk's published protocol.")
OUTPUT_TWICE = ("An event may arrive twice: what was sent and not answered with success is sent again; nothing is "
                "dropped.")
OUTPUT_NO_KEY = ("The console was started without the server's key (raqib2 server run --factor-key FILE): the "
                 "output's token cannot be sealed, so the output cannot be set, until it is given.")
OUTPUT_NONE = "No output is set."
OUTPUT_ON = "On"
OUTPUT_OFF = "Off"
OUTPUT_STATE = "State"
OUTPUT_ADDRESS = ("Address (https, a host name or an address, and its port; a receiver's with its path, a "
                  "collector's without)")
OUTPUT_TOKEN = "Token"
OUTPUT_TOKEN_KEEP = "Token (left empty: the one set is kept)"
OUTPUT_INDEX = "Index (optional)"
OUTPUT_SOURCE = "Source (optional)"
OUTPUT_SOURCETYPE = "Source type (optional; raqib2:alarm and raqib2:finding where not given)"
OUTPUT_TRUST = ("Trust: a certificate file's text (PEM, CERTIFICATE blocks alone, at most 16); left empty: the "
                "system's store")
OUTPUT_TRUST_SYSTEM = "the system's store"
OUTPUT_TRUST_GIVEN = "the certificates given here"
OUTPUT_ENABLED = "On: I have read what leaves, above"
OUTPUT_BEGINNING = ("From the beginning: send what the server kept before it is turned on, too (where not ticked it "
                    "starts from now, and what was kept before is not sent)")
OUTPUT_SAVE = "Set the output"
OUTPUT_SET = "The output is set, and the act is in the record."
OUTPUT_TOKEN_NEEDED = "An output is first set with its token."
# ADR-0029 AK-3, AL-2: said where the output would be left on, and where its destination or trust would change
OUTPUT_TOKEN_NEEDED_NONE = ("A token is needed: this output holds none. An output is not turned on, or left on, with "
                            "no token, and its address, its kind of destination and its trust are not changed with "
                            "none. Enter the token or the secret, and set the output again. Nothing was changed.")
OUTPUT_ADDRESS_WRONG = ("The address is not one the output takes: https, a host name or an address, and a port from 1 "
                        "to 65535 - no path, query, user or fragment.")
OUTPUT_TOKEN_WRONG = "The token is not one the output takes: 8 to 128 printable characters, no space."
OUTPUT_FIELD_WRONG = ("An index, a source or a source type is not one the output takes: at most 64 letters, digits "
                      "and _ . : / -.")
OUTPUT_TRUST_WRONG = ("The trust is not one the output takes: the text of PEM CERTIFICATE blocks alone, 1 to 16 of "
                      "them, that the TLS library takes as a trust.")
OUTPUT_TRIAL = "Send a trial event"
OUTPUT_TRIAL_EVENT = "a trial event of Raqib 2's output, sent from its console; it holds no line of any endpoint"
OUTPUT_TRIAL_OK = "The trial event was sent; the collector said success."
OUTPUT_TRIAL_NONE = "There is no output to try: set one first."
OUTPUT_TIMED_OUT = "the collector did not answer within the time bound"
OUTPUT_KEY_UNOPENED = ("the server's key does not open the output's token (a console started without its key, or with "
                       "another): set the token again")
OUTPUT_TOKEN_UNHELD = "the output holds no token; one is to be set again"   # ADR-0029 AK-2
OUTPUT_SENT_AT = "Last sent with success"
OUTPUT_NEVER_SENT = "never"
OUTPUT_FAILURES = "Failures in a row"
OUTPUT_LAST_FAILURE = "Last failure"
OUTPUT_FAILING_SINCE = "Failing since"
OUTPUT_NEXT_TRY = "Next try not before"
OUTPUT_WAITING = "Waiting to be sent"
OUTPUT_FROM = "Sends from"
LOG_OUTPUT = "the output to a collector: a fault of the kind %s; its detail is not logged; it is tried again"


OUTPUT_TOKEN_NONE = "None is held: it is to be set again."   # ADR-0029 AB-4


def output_token_at(at):
    return "A token is set (%s); it is never shown again." % at


def output_waiting(events, findings, record=None):
    said = "%d alarm lines and %d findings of the server's own" % (events, findings)
    return said if record is None else "%s, and %d lines of the administrators' record" % (said, record)


def output_from(events, findings, record=None):
    said = "after alarm line %d and finding %d" % (events, findings)
    return said if record is None else "%s, and the record's line %d" % (said, record)


def output_answered(status, text, code):
    said = "the collector answered %d" % status
    if code is not None:
        said += ", code %s" % code
    if text is not None:
        said += ": %s" % text
    if status in (301, 302, 303, 307, 308):
        said += " (a redirect: not followed)"
    return said


def output_untrusted(message):
    return "the collector's certificate was not trusted%s" % (": " + message if message else "")


def output_fault(where, kind):
    return "the %s failed (%s)" % (where, kind)


def output_trial_failed(said):
    return "The trial event was not taken: %s." % said


def record_output(changes):
    """ADR-0011 decision 1: a change of the output, in the record - never the token, only that it was set."""
    return "the output to the collector: %s" % "; ".join(changes)


def output_refused_address(said):
    return "the collector's address is refused: %s" % said


def output_aside_said(count, what, seq, told):
    """ADR-0011 C-1: the events set aside in one pass, in one finding: their count, and the first of them named."""
    return ("the collector refused %d event%s for what %s (the first: %s %d - %s); %s set aside - not sent, and kept "
            "in the console's store; this finding is not sent by the output" % (
                count, "" if count == 1 else "s", "it is" if count == 1 else "they are", what, seq, told,
                "it is" if count == 1 else "they are"))[:1000]


def record_trial(sent, said):
    if not sent:
        return "a trial event not sent: %s" % said
    return "a trial event sent; the collector answered: %s" % ("success" if said is None else said)


# ADR-0019: the forms that leave, the kinds of destination, the record's stream and the change told first
FORM_WORDS = {"raqib2": "Raqib 2's own (the present form: JSON)", "ocsf": "OCSF 1.3.0 (JSON)", "cef": "CEF (text)"}
KIND_WORDS = {"collector": "a Splunk HTTP event collector", "receiver": "a receiver of an HTTPS POST"}
OUTPUT_FORM = "Form"
OUTPUT_KIND = "Kind of destination"
OUTPUT_FORMS_SAID = {
    "raqib2": ("Raqib 2's own: each line whole as the server keeps it (a command, and a secret in it, as it is), the "
               "endpoint's name and host name, the kind; each finding of the server's own with its words; each line "
               "of the administrators' record."),
    "ocsf": ("OCSF 1.3.0, as JSON: the engine's findings, a source's findings and holes as Detection Findings, other "
             "kinds as Base Events, by the engine's own mapping (README); the line whole in raw_data - a command, "
             "and a secret in it, leave there as they do today; the server's own findings as Detection Findings by "
             "their kind and number; the record's lines as Base Events. A line that lacks what the class requires "
             "leaves as a Base Event with the gap named; a level not read is Unknown; a time not read is the time "
             "of receipt, said as such. Not checked against the standard's own files or its validator."),
    "cef": ("CEF, as text: the product and its number, a class (the rule's id, else the kind), the kind's own words, "
            "a level by one fixed table; fixed keys for the time, the endpoint, the program and its number, the "
            "event's id, the summary (a command in it, and a secret, as it is), the techniques as declared, what was "
            "not read, and the line's digest, which finds the whole line on this console - CEF does not carry the "
            "whole line. A control or a character outside ASCII is replaced and counted; each value and each line "
            "has a bound, and what is cut is marked and counted."),
}
OUTPUT_KINDS_SAID = {
    "collector": ("A collector takes every form as its events, at its own path, its token in its own header."),
    "receiver": ("A receiver takes an HTTPS POST of lines - JSON, or CEF's text - at the path given in its address "
                 "(no query, name-and-password or fragment: no credential is ever in an address); its secret is "
                 "sent in a header (Authorization: Bearer), sealed as a token is and never shown again. Any answer "
                 "of success moves the marks; a batch refused for its form (400, 413, 415, 422) is sent one by one "
                 "and what is refused is set aside. An index, a source and a source type are a collector's alone."),
}
OUTPUT_KEY_SAID = ("In OCSF and in CEF every line carries a key that stays the same - its stream and its order "
                   "number, as alarm:12, finding:3 or record:7 (OCSF's unmapped.raqib2.key, CEF's externalId); the "
                   "present form carries in its place its stream (raqib2: alarm, finding or record) and its order "
                   "number (seq), as before. A line may arrive twice, and a receiver drops a line whose key it holds "
                   "already.")
OUTPUT_RECORD_SAID = ("The administrators' record leaves too, as a third stream: each line's order, when, who, what, "
                      "its digest and the digest before it, so that a break in what was received can be seen outside "
                      "this console; its chained line is not sent. No pass of sending writes a line of it, but one: "
                      "the answer to a trial a person asked (ADR-0011 A-5). A change of the output's address, form, "
                      "kind of destination, path or trust, or its turning off, is kept with the destination before "
                      "and sent first, as its own line of the record, to that destination, in one call within the "
                      "call's bound, at the server timer's next pass for this organisation (a tick every 30 seconds; "
                      "a pass may wait behind others, at most 8 at once). Until then nothing leaves by the new "
                      "settings, a trial among it, and turning the output off or another change of its destination "
                      "is refused. Then the change takes effect, whether or not it was taken - where it was not, an "
                      "alarm of the server's own says so and leaves by the output as it is now. A new secret and a "
                      "collector's own index, source and source type are not told first.")
OUTPUT_RECEIVER_WRONG = ("The receiver's address is not one the output takes: https, a host name or an address, a port "
                         "from 1 to 65535, and a path of letters, digits and . _ ~ - - no query, user or fragment.")
OUTPUT_SECRET = "Token, or a receiver's secret"
OUTPUT_PATH_SHOWN = "Path"
OUTPUT_WAITS_TOLD = ("A change of the output's destination waits to be told to the destination before; the server's "
                     "timer sends it at its next pass for this organisation. Until then turning the output off and "
                     "another change of its destination are refused; set it again then.")
OUTPUT_SECRET_AGAIN = ("Enter the token or the secret again: a change of the address (its name, port or path), of the "
                       "kind of destination or of the trust would send the one held to a destination it was not "
                       "entered for. Nothing was changed.")
OUTPUT_TRIAL_TOLD = ("A change of the output is being told to the destination before; a trial is not sent by the "
                     "new settings before that. Ask it again when the change has been told.")
OUTPUT_TOLD_WAITING = "A change waits to be told to the destination before (the record's line)"
OUTPUT_TOLD_LAST = "The last change told to the destination before"
OUTPUT_TOLD_TAKEN = "taken by the destination before"
OUTPUT_TOLD_GONE = "the change's line of the record was not found"
OUTPUT_TOLD_UNHELD = "it held no token, so nothing could be sent to it"   # ADR-0029 AM-3
OUTPUT_COUNTED = "Counted in what was sent"
OUTPUT_COUNTS_NOT_FAILURE = ("What was not read, cut or replaced is counted, never a failure: the line still leaves, "
                             "and the console holds it whole.")


def output_all_refused(count, said):
    """ADR-0019 A-3: a batch sent one by one of which no line was taken - the output's failure, nothing set aside."""
    return "the destination took none of %d lines sent one by one: %s" % (count, said)


def output_told_not(said):
    return "not taken by the destination before: %s" % said


def output_receiver_answered(status, text):
    said = "the receiver answered %d" % status
    if text:
        said += ": %s" % text
    if status in (301, 302, 303, 307, 308):
        said += " (a redirect: not followed)"
    return said


def output_counted(unread, cut, replaced, based, since=None):
    """ADR-0019 decision 9, A-8: the counts of what was sent, and since when they were counted."""
    return ("%d lines with a key not read; %d values cut; %d characters replaced; %d lines sent as a Base Event for "
            "what their class lacked - since %s" % (unread, cut, replaced, based, since or
                                                    "the store's tenth form (its step)"))


def record_private(allowed, operator):
    return "an output to a private network's address %s by the provider's operator %s" % (
        "allowed" if allowed else "not allowed", operator)


def record_private_customer(name, allowed):
    return "the customer %s: an output to a private network's address %s" % (name, "allowed" if allowed else
                                                                             "not allowed")


# --- ADR-0012: groups, policies, and the page of settings ---------------------------------------------------------
POLICY_THE_DOCUMENT = "the document"
POLICY_FORMAT = "its format's number"
POLICY_OVERLAY = "its overlay entries"
POLICY_AGENT = "the agent's settings"
POLICY_FOLDER = "(the server's folder for this act)"


def policy_entry(rule):
    return "the overlay's entry %s" % (rule if isinstance(rule, str) else "of a key that is not a text")


def policy_added(n):
    return "added rule %d" % n


def policy_form_wrong(what):
    return "The policy's form refuses %s: it is not of its kind or past its bound. Nothing was kept." % what


def policy_key_unknown(what, keys):
    return ("The policy's form does not know %s in %s: a key it does not know refuses the whole document. Nothing "
            "was kept." % (", ".join(keys), what))


def policy_key_missing(what, keys):
    return "The policy's form asks %s in %s. Nothing was kept." % (", ".join(keys), what)


def policy_added_most(most):
    return "A policy adds at most %d rules. Nothing was kept." % most


# ADR-0014 E-1: the policy's protected places
PLACE_NO_REASON = "the endpoint said no reason"   # E-4: a place it said NOT protected with no reason of its form


def policy_place(n):
    return "protected place %d" % n


def policy_place_system(n, systems):
    return "protected place %d's system (%s)" % (n, " or ".join(systems))


def policy_place_names(n):
    return "protected place %d's word whether the names inside it may leave the machine (true or false)" % n


def policy_places_most(most):
    return "A policy names at most %d protected places of each system. Nothing was kept." % most


def policy_places_refused(system, why):
    return ("The protected places of %s (counted in their order among that system's): the engine says: %s. Nothing "
            "was kept." % (system, why))


def _names(leave):
    return "the names inside it may leave the machine" if leave else "the names inside it stay on the machine"


def policy_place_added(label, system, path, leave):
    return "protected place \"%s\" (%s) added: %s; %s" % (label, system, path, _names(leave))


def policy_place_changed(label, system, path, leave):
    return "protected place \"%s\" (%s) changed: %s; %s" % (label, system, path, _names(leave))


def policy_place_removed(label, system):
    return "protected place \"%s\" (%s) taken away" % (label, system)


def policy_home_refused(n, rid):
    return ("Added rule %d (%s): a place begins with ~ - a place is a whole path of a named system here, since an "
            "endpoint's engine has a home of its own that is no person's. Nothing was kept." % (n, rid))


def policy_rule_refused(n, rid, field, why):
    return "Added rule %d (%s), %s: the engine says: %s" % (n, rid, field, why)


def policy_engine_refused(said):
    return "The engine refuses it: %s" % said


POLICY_NO_PLACE = ("A policy is judged on a database server in the installation's own private folder, the state's "
                   "(--state): this console was given none, so nothing was judged nor kept (ADR-0023 K-8).")
POLICY_NOT_SERVED = ("The customer's store is not served now (detached or destroyed at the machine, or not served): "
                     "nothing was judged nor kept (ADR-0023 M-4).")
POLICY_BUSY = ("The engine is judging a policy on this server now: nothing was kept. Ask again in a moment.")   # A-1:
# words of nobody's


def policy_bound(seconds):
    return ("The engine's judging of this policy passed its bound of %g s and was ended by the server: the change is "
            "refused, and nothing was kept." % seconds)


def policy_fault(kind):
    return "The engine failed while it judged the policy (a fault of the kind %s): nothing was kept." % kind


def policy_no_answer(code):
    return ("The engine's judging ended with no answer of its form (its exit %s): nothing was kept." % code)


def judging_ended_said(seconds, who, removed=True):
    """A-1: the finding of the tenant whose act it was; C-13: its folder said removed only where it was."""
    return ("a judging of a policy, asked by %s, passed its bound of %g s and was ended by the server; its folder "
            "%s; nothing was kept" % (who, seconds, "removed" if removed else
                                      "could NOT be removed (said in the server's log)"))


LOG_JUDGING_ENDED = "a policy's judging passed its bound of %g s and was ended; its folder removed"   # A-1
LOG_JUDGING_ENDED_LEFT = ("a policy's judging passed its bound of %g s and was ended; its folder could NOT be "
                          "removed")   # C-13
LOG_JUDGING_UNENDED = ("a policy's judging passed its bound of %g s and was ended, and was NOT seen ended after "
                       "it")   # C-13
POLICY_ANSWER_LACKING = ("The engine's judging answered without what its answer must hold (a fault of the server's "
                         "own child): nothing was kept.")   # C-13
LOG_POLICY_FOLDER_LEFT = "the folder of a policy's judging could not be removed: %s, under %s (%s)"   # A-5; M-9: its
#                         own name and where it lies (JUDGING_UNDER), never a path that holds a customer's identifier
JUDGING_UNDER = {"customer": "a customer's store folder", "installation": "the installation's judging folder"}   # M-9
LOG_JUDGING_EMPTIED = ("the installation's judging folder emptied at the console's start, before it serves: %d folders "
                       "of a policy's judging left by an earlier run removed (ADR-0023 M-10)")
LOG_JUDGING_STRANGER = ("the installation's judging folder holds %s, which is not a folder of a policy's judging: left "
                        "as it is (ADR-0023 M-10)")
LOG_JUDGING_UNJUDGED = ("the installation's judging folder, or the closed folder that holds it, is not the service's "
                        "alone (a link, not a folder, another user's, or open to others): nothing in it was removed at "
                        "the console's start (ADR-0023 M-10, N-7)")
LOG_JUDGING_UNLISTED = ("the installation's judging folder could not be listed (%s): nothing in it was removed at the "
                        "console's start (ADR-0023 N-7)")
LOG_JUDGING_HELD = ("the installation's judging folder is held by another console now (its lock, taken without "
                    "waiting, was not had): nothing in it was removed at this console's start; more than one console "
                    "on one state is not supported (ADR-0023 N-8)")
LOG_JUDGING_UNLOCKED = ("the installation's judging folder cannot be held by a lock on this system: nothing in it was "
                        "removed at the console's start (ADR-0023 N-8)")
# ADR-0028 C-1: said first by `raqib2 server run`, and in its log, on a system whose files have no such modes
NOT_MADE_FOR_THIS_SYSTEM = ("the console is not made for this system: it is built for Linux alone (ADR-0028 "
                            "C-1). The key folder and its keys, the stores' files, and whose they are, are NOT "
                            "judged here: who else on this machine can read or change them is not known to it")
LOG_JUDGING_NOT_HELD = ("the installation's judging folder is not held by this console's lock at a judging - %s: the "
                        "judging goes on in it, and this is said once while the console runs (ADR-0023 O-1)")
JUDGING_NOT_HELD = {"held": "another console holds it", "unlocked": "the system gives no such lock",
                    "unopened": "the folder could not be opened (%s)"}   # O-1: each said once


def field_too_long(said, bound):
    """A-5: a field past its bound is refused, never cut."""
    return "%s is longer than %d characters: refused, not cut. Nothing was kept." % (said, bound)


def policy_switched(rule, status):
    return "%s %s" % (rule, "turned off" if status == "off" else "turned on" if status == "on" else
                      "on, as its YAML says")


def policy_threshold(rule, name, value):
    return "%s %s = %s" % (rule, name, value if value is not None else "as its YAML says")


def policy_rule_added(rid, when, values):
    return "rule %s added (%s: %s)" % (rid, when, ", ".join(values))


def policy_rule_changed(rid):
    return "rule %s made anew from other answers" % rid


def policy_rule_removed(rid):
    return "rule %s removed" % rid


def policy_beat(seconds):
    return "the agent's beat %s" % ("%d s" % seconds if seconds is not None else "its own")


# the pages of groups and of one group (ADR-0012 decisions 1 to 6)
GROUPS_INTRO = ("Every endpoint is in exactly one group of the organisation; the group all holds each until an "
                "administrator moves it, and is never removed. A group has one policy in force - the engine's rules "
                "switched, their declared thresholds set, rules added by the engine's form, the agent's beat - and the "
                "history of every policy it had. A policy reaches an endpoint that takes policies with its next beat; "
                "its own engine judges it again before it takes it. To try a change on few machines before many, set "
                "it on a small group, then copy it to another.")
GROUP = "Group"
GROUP_NAME = "Its name"
GROUP_ENDPOINTS = "Endpoints"
GROUP_POLICY = "Policy in force"
GROUP_POLICY_MADE = "Made (server's clock)"
GROUPS_READ_ONLY = "Only an administrator makes, names or removes a group, or changes a policy; this role reads."
MAKE_GROUP = "Make a group"
MAKE_GROUP_DO = "Make the group"
GROUP_HELD = ("A group of that name is held already (all among them), or the organisation holds the most; nothing was "
              "changed.")
GROUP_NOT_HELD = "No such group of this organisation; nothing was changed."
GROUP_ACT_REFUSED = ("Refused: the group all keeps its name and is never removed, a group is removed only when it "
                     "holds no endpoint, and a name is one no other group holds. Nothing was changed.")
REASON_FIELD = "The reason, in words (required where a rule is turned off or removed)"
REASON_WRONG = "A reason of at most 1000 bytes, with no control character; nothing was changed."
RENAME_GROUP = "Name the group anew"
RENAME, RENAME_DID = "Rename the group", "Name it"
REMOVE_GROUP = "Remove the group"
REMOVE_GROUP_SAYS = "A group is removed only when it holds no endpoint; its policies stay held, and the record says it."
GROUP_ALL_SAYS = "The group all is every organisation's from its making: it keeps its name and is never removed."
GROUP_MEMBERS = "Its endpoints, and the policy each says it holds"
GROUP_MEMBERS_NONE = "This group holds no endpoint."
POLICY_NONE = ("This group never had a policy: its word is none, and its endpoints judge with the engine's catalog as "
               "it comes.")
POLICY_WORD = "Word"
POLICY_DOCUMENT = "The document, as its bytes"
POLICY_OFF = "Rules this policy turns off"
POLICY_OFF_NONE = "This policy turns no rule off."
POLICY_CATALOG = "The engine's catalog, and this policy beside it"
POLICY_RULE_ON = "on"
POLICY_RULE_OFF = "off by this policy"
POLICY_RULE_YAML_OFF = "off by its YAML"
POLICY_STATUS = "In this policy"
POLICY_THRESHOLDS = "Declared thresholds (its YAML's value; this policy's; the bounds the engine measures within)"
POLICY_FIXED = "Fixed thresholds, and why"
POLICY_ADDED = "Rules this policy adds, by the engine's form"
POLICY_ADDED_NONE = "This policy adds no rule."
POLICY_STRANGE = "Entries of this policy that name no rule of the engine's catalog nor one it adds"
POLICY_BEAT = "The agent's beat"
POLICY_BEAT_OWN = "the agent's own"
POLICY_HISTORY = "Its history, newest first"
POLICY_HISTORY_NONE = "No policy was made for this group."
POLICY_KIND = "How it was made"
POLICY_KINDS = {"change": "a change", "back": "a way back", "copy": "copied"}
POLICY_FROM = "Holding the document of"
POLICY_BACK = "Go back to an earlier policy"
POLICY_BACK_DO, POLICY_BACK_DID = "Go back to the policy chosen", "Back to this one"
POLICY_COPY = "Copy this group's policy to another group"
POLICY_COPY_DO = "Copy the policy"
POLICY_COPY_TO = "The group it is copied to"
POLICY_SWITCH = "Turn a rule off, or on as its YAML says"
POLICY_SWITCH_DO = "Switch the rule"
POLICY_SWITCH_OFF = "off"
POLICY_SWITCH_ON = "on, as its YAML says"
POLICY_THRESHOLD = "Set a declared threshold (left empty: as its YAML says)"
POLICY_THRESHOLD_DO = "Set the threshold"
POLICY_THRESHOLD_NAME = "Threshold's name"
POLICY_THRESHOLD_VALUE = "Value"
POLICY_ADD = "Add a rule by the engine's form"
POLICY_ADD_SAYS = ("The engine's form makes the rule from these answers, with the one example that must fire and the "
                   "one that must not; the engine's loader and fixture runner judge it, here and again on each "
                   "endpoint. A place is a whole path of a named system: ~ is refused here, since an endpoint's engine "
                   "has a home of its own. No rule's file is taken.")
POLICY_ADD_DO = "Add the rule"
POLICY_REMOVE_RULE = "Remove a rule this policy adds"
POLICY_REMOVE_RULE_DO = "Remove the rule"
POLICY_SET_BEAT = "Set the agent's beat, in seconds (left empty: the agent's own)"
POLICY_SET_BEAT_DO = "Set the beat"
POLICY_RULE = "Rule"
FORM_ID = "Its id (as MY-RULE)"
FORM_TITLE = "Its title (left empty: made from what it watches for)"
FORM_WHEN = "Watch for"
FORM_VALUES = "Names or places"
FORM_SEVERITY = "Severity"
FORM_FIRES = "Must fire on"
FORM_QUIET = "Must stay quiet on"
POLICY_REFUSED = "The change was refused, and nothing was kept:"
POLICY_STALE = ("The group's policy was made anew by another while this change was judged: nothing was kept. Look at "
                "the policy in force, and change it again.")
POLICY_UNCHANGED = "The change leaves the policy in force as it is: no new policy was made."
POLICY_NONE_TO_COPY = "This group has no policy to copy; nothing was changed."
POLICY_NOT_HELD = "This group holds no policy of that number; nothing was changed."
THRESHOLD_WRONG = "A threshold's value is a whole number; nothing was changed."
RULE_NOT_ADDED = "This policy adds no rule of that id; nothing was changed."
ENGINE_SAID = "The engine applied:"
POLICY_ON_ENDPOINT = "Its policy"
POLICY_GROUP_WORD = "Its group's policy"
POLICY_HELD = "The policy it says it holds"
POLICY_SINCE = "Since (server's clock)"
POLICY_STATE = "Policy"
POLICY_REFUSAL = "The policy its engine refused, and why"
POLICY_SAID_OFF = "Rules its own engine reported off or refused"
POLICY_SAID_OFF_NONE = "Its engine reported no rule off."
POLICY_REASON_GIVEN = "The reason given on this console"
POLICY_TAKING_NONE = ("Its agent says nothing of policies: an agent older than ADR-0012 does not. It judges with the "
                      "engine's catalog as its own engine holds it, and takes no policy from here.")
POLICY_STATES_SAID = ("What an endpoint judges with is what it said, never what the server believes it sent: HELD, "
                      "the word of its group's policy; BEHIND, another word; REFUSED, its engine refused its group's "
                      "policy and holds the one before; RULES NOT THE POLICY'S, it says that the rules in force are not "
                      "its policy's, whatever word it holds; TAKING NONE, its agent says nothing of policies.")
MOVE_ENDPOINT = "Move it to another group"
MOVE_DO = "Move the endpoint"
MOVE_REFUSED = "It is in that group already, or no such group is held; nothing was changed."


def moved(group):
    return "The endpoint was moved to the group %s, and the act is in the record." % group


def group_made(name):
    return "The group %s was made, and the act is in the record." % name


def group_renamed(name):
    return "The group is named %s now, and the act is in the record." % name


def group_removed(name):
    return "The group %s was removed, and the act is in the record." % name


def policy_made(group, word):
    return ("The group %s's next policy, %s, was judged by the engine and is in force; the act is in the record. Its "
            "endpoints that take policies take it with their next beat, each judging it again." % (group, word))


def policy_reason_needed(holes):
    return ("A reason in words is required: this change turns off or removes %s. Nothing was kept." %
            ", ".join(holes))


def behind_since(since):
    return "since %s" % since


def policy_held_word(word):
    return "holds %s" % word


def record_group_made(name, reason):
    return "group made: %s (its policy: none)%s" % (name, _reason(reason))


def record_group_renamed(old, new, word, reason):
    return "group %s named anew: %s (its policy: %s)%s" % (old, new, word, _reason(reason))


def record_group_removed(name, word, reason):
    return "group removed: %s (its policy was %s)%s" % (name, word, _reason(reason))


def record_moved(endpoint, was, was_word, now, now_word, reason):
    return "endpoint %s moved from the group %s (policy %s) to the group %s (policy %s)%s" % (
        endpoint, was, was_word, now, now_word, _reason(reason))


def record_policy(group, before, after, holes, changes, reason, kind, from_word=None, from_group=None):
    """A-4: the group, both words, how it was made, the rules turned off or removed, the reason, then the rest."""
    how = {"back": "a way back to the document of %s" % from_word,
           "copy": "copied from the group %s's %s" % (from_group, from_word)}.get(kind, "a change")
    return "policy of the group %s: %s, then %s (%s)%s%s; %s" % (
        group, before, after, how, "; turned off or removed: %s" % ", ".join(holes) if holes else "", _reason(reason),
        "; ".join(changes) or "the same rules")


def _reason(reason):
    return "; reason: %s" % reason if reason else ""


# the page of settings (ADR-0012 decision 10)
SETTINGS_INTRO = ("Every setting of the organisation, and where it is set. What it sets, it sets on this console; what "
                  "an installation sets for itself is said below, with where it is set now.")
SETTING = "Setting"
SETTING_WHERE = "Where it is set"
SETTING_NOW = "Now"
SETTINGS_CONSOLE = (
    ("Its people: accounts and their one role", "/accounts", "Accounts"),
    ("A second factor required of every account", "/accounts", "Accounts"),
    ("Your own second factor", "/second-factor", "Second factor"),
    ("Enrolment tokens", "/enrolment", TITLES["enrolment"]),   # ADR-0029 A-1: a place by its name in the list
    ("Its machines: a machine added, by its system", "/enrolment", TITLES["enrolment"]),
    ("An endpoint's credential withdrawn, and its group", "/fleet",
     TITLES["fleet"] + ", then the endpoint's page"),
    ("The output to a Splunk collector", "/output", TITLES["output"]),
    ("Groups, and each group's policy: rules switched, thresholds set, rules added, the agent's beat", "/groups",
     TITLES["groups"]),
)
SETTINGS_ALWAYS_SAID = ("The shell's for good (ADR-0012 decision 10): the console cannot run without them, cannot "
                        "undo a wrong one from a page, and a key typed into the page it protects protects nothing.")
SETTINGS_ALWAYS = (
    ("Where the database is",
     "install-server.sh --db-file FILE (or the variable RAQIB2_DB); raqib2 server run --db-file"),
    ("The server's own key, which seals second factors and the output's token",
     "raqib2 server factor-key --make FILE; raqib2 server run --factor-key FILE"),
)
SETTING_ON = "yes"
SETTING_OFF = "no"
SETTINGS_REQUIRED = "A second factor required of every account, now"
SETTINGS_SEALED = "The server's key given to this console, now"
SETTINGS_OUTPUT = "An output set, now"
SETTINGS_GROUPS = "Groups, all among them, now"


# ADR-0012 Amendment A: what is shown of what an endpoint said, a group not kept, a field's name
GROUP_NOT_KEPT = "(a group not kept)"
POLICY_SAID_OFF_NOT_SAID = ("It says it takes policies and said no list of rules off: not said - never read as none "
                            "off.")
POLICY_WHY_CUT = "(its reason was longer: cut here)"
POLICY_OFF_NOT_SAID_SHORT = "(no list of rules off said)"
POLICY_REASONS_NOT_KEPT = ("The console keeps no policy of the word it holds: no reason given on this console is shown "
                           "beside its rules off.")
POLICY_LAST_SAID = "Last said (server's clock)"
POLICY_LOST = ("Its group is not one this console keeps: it is given no policy, and no group's policy is taken for "
               "it. Move it to a group.")
HEARD_STATE = "Heard"
FORM_FIELDS = {"id": FORM_ID, "title": FORM_TITLE, "when": FORM_WHEN, "severity": FORM_SEVERITY, "fires": FORM_FIRES,
               "quiet": FORM_QUIET}


def said_more(count, bound):
    """A-3: the rules it said past the bound kept, or not of their form."""
    return "%d more said, not kept: past the bound of %d, or not of their form" % (count, bound)


# --- ADR-0013: the installation's settings on the console ---------------------------------------------------------
TITLES["installation"] = "The installation"
INSTALLATION_NAV = "Installation"
INSTALLATION_INTRO = ("The installation's own settings: the console's certificate and its key, its address and its port, "
                      "the proxy it stands behind, and what new machines are given to trust it by.")
INSTALLATION_LOCKS = ("Each can lock everybody out: each is judged before it is kept and tried before it takes "
                      "force, and each has a way back that needs no page.")   # ADR-0029 C-2: in sight
INSTALLATION_WHOSE_PROVIDER = ("They are the provider's: its operators set them here. No customer sees them or sets "
                               "them.")
INSTALLATION_WHOSE_ORGANISATION = ("They are this organisation's administrators': the installation holds this "
                                   "organisation alone.")
INSTALLATION_READ_ONLY = "Its administrators set them; you read them."
INSTALLATION_NO_STATE = ("Nothing can be set here: this console was started without its state's folder (`raqib2 server "
                         "run --state DIR`), as the unit of an earlier install starts it. Install the server's bundle "
                         "again (install-server.sh): its unit names the folder.")
INSTALLATION_NO_RESTART = ("This console was not told that its unit starts it again (`server run --unit-restarts`, as "
                           "the unit of an earlier install does not): what takes force at the next start takes it when "
                           "the service is started again from the shell, as root: systemctl restart "
                           "raqib2-server.service.")
INSTALLATION_SHELL_WAY = ("The shell's way back, needing no page: as root on the server, raqib2 server forget --state "
                          "/var/lib/raqib2 (run by /opt/raqib2/server/bin/python -I -m raqib2.cli) puts the settings "
                          "made here aside, so that the unit's own arguments rule again; then systemctl restart "
                          "raqib2-server.service. The database's place and the server's key stay the shell's for good.")
INSTALLATION_NOW = "Now"
INSTALLATION_NEXT = "At the next start"
INSTALLATION_SERVED = "The certificate served now"
INSTALLATION_SERVED_NONE = ("None: the console serves plain HTTP - on the loopback address alone, or behind the "
                            "organisation's proxy, which holds the certificate a browser sees.")
INSTALLATION_SOURCE_CONSOLE = "set on this console"
INSTALLATION_SOURCE_UNIT = "the unit's own (--cert, --key)"
INSTALLATION_BEFORE = "The one before, kept for the way back"
INSTALLATION_BEFORE_NONE = "None kept."
INSTALLATION_NAMES = "Its names"
INSTALLATION_FINGERPRINT = "Its SHA-256 fingerprint"
INSTALLATION_NOT_AFTER = "It holds until"
INSTALLATION_KIND = "Its key"
INSTALLATION_LISTEN = "Its address and its port"
INSTALLATION_ORIGIN = "The proxy's address a browser sees (--origin)"
INSTALLATION_ORIGIN_NONE = "none: the console holds its certificate itself"
INSTALLATION_ENDPOINTS = "Endpoints enrolled, in every organisation of the installation"
INSTALLATION_START_FELL = ("At this start the console could not take all of its settings, and fell back - each also a "
                           "finding with an alarm:")
INSTALLATION_START_RULES = "At this start the console's settings ruled over the unit's arguments:"
INSTALLATION_ACT_REFUSED = "Refused; nothing was kept:"
INSTALLATION_FIRST_WAY = "The first way: a key made here, and a request for a certificate"
INSTALLATION_FIRST_WAY_SAID = ("The more careful way: the key is made on this server and never leaves it, and is never "
                               "shown. Take the request to the organisation's own authority, and bring back the "
                               "certificate and its chain below.")
INSTALLATION_SECOND_WAY = "The second way: a certificate, its chain and its key the organisation holds already"
INSTALLATION_SECOND_WAY_SAID = ("The key passes through the page to this server: where the organisation can, the first "
                                "way is the more careful. The key is kept in a closed folder of the server's state, "
                                "never in the database, and is never shown again.")
REQUEST_NAMES = "The names it is for: DNS names or IP addresses, apart by commas; the first stands in its subject"
REQUEST_KIND = "The key"
REQUEST_MAKE = "Make the key and the request"
REQUEST_PENDING = "A request waits for its certificate, for the names"
REQUEST_TEXT = "The request (PEM), to take to the organisation's authority"
REQUEST_MADE = "A key is made and kept on this server, never shown; its request is below."
REQUEST_BEFORE_REMOVED = ("The request made before, and its key, were removed (one request waits at a time): a "
                          "certificate signed for it can no longer be taken.")
REQUEST_NONE_PENDING = "No request waits for its certificate: make one first."
CERTIFICATE_BRING = "The certificate the authority gave, and its chain (PEM, the console's first)"
CERTIFICATE_TAKE = "Take the certificate"
PAIR_CERTIFICATE = "The certificate and its chain (PEM, the console's first)"
PAIR_KEY = "Its key (PEM, with no password)"
PAIR_GIVE = "Take the certificate and its key"
PAIR_REACHED = ("Where this certificate does not name the host you reached this console by: which of its names it will "
                "be reached by, in words")
PAIR_BACK = "Put the one before in force again"
PAIR_BACK_NONE = "No certificate before is kept: there is no way back on the page; the shell's is below."
PAIR_SILENCE = "I confirm what follows where the trust handed out does not cover the new certificate:"
TRUST_HANDED = "What new machines are given to trust this console by"
TRUST_WAYS = {"self": "this console's own certificate, pinned and handed to each machine (a certificate made for itself)",
              "store": "each machine's own store of authorities: no certificate is handed",
              "authority": "the organisation's own authority, its certificates given here and handed to each machine"}
TRUST_DERIVED = "(not set here: as the certificate served asks)"
TRUST_SET = "Set what new machines are given"
TRUST_CLEAR = "as the certificate served asks"
TRUST_SAID = ("The console sends no trust to an endpoint: an endpoint keeps what it was given when it was installed, "
              "until it is given another on its own machine.")
TRUST_SELF_JUDGED = "judged by the certificate this console serves now, which each machine was handed"
TRUST_STORE_JUDGED = ("judged by this server's own store of authorities, which stands in for each endpoint's own: an "
                      "endpoint's store may hold more, or less")
TRUST_SELF_NONE = "this console serves no certificate now: no endpoint holds one of it"
TRUST_STORE_NONE = "this server's own store of authorities could not be read"
TRUST_SELF_NOT_ITS_OWN = ("Refused: a certificate an authority signed cannot be handed to a machine as the one it trusts "
                          "alone - the agent does not verify by it; nothing was changed.")
TRUST_SET_DONE = "What new machines are given is set, and the act is in the record."
TRUST_SELF_CLEARED = ("What new machines are given was this console's own certificate; the new one is an authority's, so "
                      "new machines are now given none - each machine's own store judges the console.")
ADDRESS_SET = "Set the address, the port and the proxy"
ADDRESS_LISTEN = "Its address and its port (ADDRESS:PORT; an address, not a name)"
ADDRESS_ORIGIN = ("The proxy's https address a browser sees (empty: none - the console then holds its certificate "
                  "itself)")
ADDRESS_DONE = ("The address, the port and the proxy are kept; they take force at the service's next start. Where the "
                "new address cannot be listened on, the console listens on the one before, and says so in a finding "
                "with an alarm.")
RESTART = "Start the service again now"
RESTART_SAID = ("The service ends itself, and its unit starts it again within seconds: every connection is cut, and "
                "this page answers again once it has started. What it cannot take of its settings, it falls back from, "
                "each fall-back a finding with an alarm.")
RESTART_DONE = "The service ends itself now; its unit starts it again within seconds."
RESTART_NOT_HERE = "Refused: this console does not end itself here - its unit was not said to start it again."
PAIR_NOW = ("The certificate is kept and tried, and is in force now for new connections; those open keep the one "
            "before until they end. The one before is kept for the way back. The act is in the record.")
PAIR_NEXT = ("The certificate is kept and tried; it takes force at the service's next start (this console serves no "
             "certificate now, or stands behind its proxy). The one before is kept for the way back. The act is in "
             "the record.")
PAIR_UNIT_NEXT = "The unit's own certificate is put in force again: kept as such, and in the record."
INSTALLATION_MEASURED = ("Measured by the tests on loopback alone: a certificate changed while the console serves, the "
                         "next handshake showing it; a pair that does not serve refused; a start that cannot load its "
                         "pair, or listen on its address, falling back. Not measured: a real authority's certificate, a "
                         "browser, a fleet of endpoints losing and regaining their console.")


def installation_not_ours(path, why):
    return "%s cannot be believed: %s" % (path, why)


INSTALLATION_LISTEN_WRONG = "The address: an address and a port, as 127.0.0.1:8443 or [::1]:8443 - an address, not a name."
INSTALLATION_ORIGIN_WRONG = "The proxy: the https address a browser sees, scheme and host alone, as https://console.example."
INSTALLATION_ORIGIN_LOOPBACK = ("Behind a proxy the console listens on a loopback address alone: give a loopback "
                                "address, or no proxy.")
INSTALLATION_BEYOND_LOOPBACK = ("Beyond loopback the console listens only under a certificate of its own, and with no "
                                "proxy: set a certificate first, or give a loopback address.")


def request_names_most(most):
    return "A request is made for %d names at most." % most


def request_name_wrong(name):
    return ("%r is neither a DNS name (labels of small letters, digits and hyphens) nor an IP address with no zone; "
            "nothing was made." % name)


REQUEST_NO_NAME = "Give at least one name the console is reached by; nothing was made."
REQUEST_FIRST_LONG = "The first name stands in the request's subject: 64 characters at most; nothing was made."
REQUEST_KIND_WRONG = "The key: one of those offered; nothing was made."


def pair_key_weak(what):
    return ("The key is %s: RSA of 2048 bits or more, or an elliptic key of P-256 or P-384, is taken; nothing was kept."
            % what)


def pair_too_long(what, most):
    return "%s: at most %d bytes; nothing was kept." % (what[0].upper() + what[1:], most)


PAIR_KEY_NONE = "No key was given; nothing was kept."
PAIR_KEY_PASSWORD = ("The key holds a password: give it without one (it is kept in a closed folder of the server's "
                     "state, which the service reads unattended); nothing was kept.")
PAIR_KEY_NOT_READ = "The key could not be read as a private key in PEM; nothing was kept."
PAIR_CERT_NONE = "No certificate was given; nothing was kept."
PAIR_CERT_NOT_READ = "The certificate and its chain could not be read as certificates in PEM; nothing was kept."
PAIR_NOT_ITS_KEY = "The key is not the certificate's: its public key is another; nothing was kept."
PAIR_NO_NAMES = "The certificate names nothing in its subjectAltName: no browser nor endpoint takes it; nothing was kept."


def pair_chain_most(most):
    return "A chain of %d certificates at most is taken; nothing was kept." % most


def pair_chain_order(place, after):
    return ("The chain is not in order: the certificate at place %d is not issued by the one at place %d (the "
            "console's first, then each issuer); nothing was kept." % (place, after))


def pair_not_yet(place, when):
    return "The certificate at place %d does not hold yet: from %s; nothing was kept." % (place, when)


def pair_ends(place, when):
    return ("The certificate at place %d ends at %s: a certificate must hold now and for a day more at least; nothing "
            "was kept." % (place, when))


def pair_not_loaded(kind):
    return "The pair could not be loaded to serve (%s); nothing was kept." % kind


def pair_not_served(kind):
    return "The pair does not serve: the handshake of the console with itself over it failed (%s); nothing was kept." % kind


def pair_not_served_why(name, said):
    return ("The pair does not serve %s: the handshake of the console with itself over it was refused (%s); nothing was "
            "kept." % (name, " ".join(str(said).split())[:200]))


def pair_not_served_time(seconds):
    return "The pair does not serve: the handshake of the console with itself did not end within %g s; nothing was kept." % (
        seconds)


def pair_names_not_host(host, names):
    return ("The certificate does not name %s, the host your browser reached this console by; its names are %s. Say in "
            "words which of them the console will be reached by, or give a certificate that names it; nothing was "
            "kept." % (host, ", ".join(names)))


def pair_reached_not_named(name):
    return "The certificate does not name %s either; nothing was kept." % name


def pair_silence(count, judged, dropped):
    """Decision 6: the second confirmation's words - what follows where the trust handed out does not cover it.
    ADR-0029 AI-5: in this and in the others that count endpoints, one is said as one."""
    each = "it" if count == 1 else "each"
    lost = (" It no longer names %s, by which an endpoint may reach this console." % ", ".join(dropped)) if dropped else ""
    return ("The trust handed to the endpoints does not cover this certificate (%s).%s The %s enrolled will "
            "not hear this console until %s is given the new trust - by the agent's own command on its machine "
            "(raqib2 agent server --server URL --ca FILE) or by installing it again - and %s will be shown silent. "
            "Nothing was kept: confirm it below to go on." % (judged, lost, endpoints_said(count), each, each))


def trust_now(way, derived):
    return "%s%s" % (TRUST_WAYS[way], (" " + TRUST_DERIVED) if derived else "")


def record_request(names, kind):
    return "the installation's settings: a key (%s) and a request for a certificate made for %s; the key kept on the server" % (
        kind, ", ".join(names))


def record_pair(how, fingerprint, names, before, force, silence):
    return ("the installation's settings: the console's certificate %s, SHA-256 %s, for %s, put in force (%s); the one "
            "before kept: %s%s" % (how, fingerprint, ", ".join(names), force, before,
                                   "; the trust handed out did not cover it, and that was confirmed" if silence else ""))


def record_address(listen, origin, before):
    return ("the installation's settings: the address %s and the proxy %s, at the next start (before: %s)" % (
        listen, origin or "none", before))


def record_trust(way):
    return "the installation's settings: what new machines are given to trust the console by: %s" % (
        TRUST_WAYS[way] if way else TRUST_CLEAR)


RECORD_RESTART = "the installation's settings: the service ended itself, for its unit to start it again"


def record_forgotten(when):
    return ("the installation's settings made on the console were forgotten by the server's command (%s): the unit's "
            "arguments rule" % when)


def record_start_alarm(said):
    return "ALARM: a start of the console fell back: %s" % said


SERVER_START = "the server's start"
SERVER_TIMER = "the server's timer"   # ADR-0029 AK-5: who looked again at a key in trouble
LOG_START_RULES = "the console's settings rule over the unit's arguments: %s"
LOG_START_FELL = "ALARM: a start that fell back: %s"
LOG_END_ASKED = "the service ends itself, asked on the page, for its unit to start it again (code %d)"


def start_settings_not_read(why):
    return "the console's settings could not be read (%s): the unit's arguments rule" % why


def start_rules_origin(origin, unit):
    return "the proxy %s (the unit's: %s)" % (origin or "none", unit or "none")


def start_pair_fell(which, pid, said):
    return "the %s certificate set on the console (%s) could not be loaded: %s" % (
        "one before the" if which == "before" else "", pid[:12], said)


def start_pair_before(pid):
    return "it serves the certificate before (%s), kept for the way back" % pid[:12]


def start_rules_pair(pid, unit_cert):
    return "the certificate set on the console (%s), not the unit's (%s)" % (pid[:12], unit_cert or "none")


def start_pair_unit(unit_cert):
    return "it serves the unit's own certificate (%s)" % unit_cert


START_PAIR_NONE = "no certificate set on the console could be loaded, and the unit names none: it serves none"
START_PAIR_BEHIND = "behind the proxy the console's own certificate is not served (the proxy holds the one a browser sees)"


def start_listen_not_allowed(which, text, why):
    return "the %saddress %s set on the console is not taken now: %s" % (
        "one before the " if which == "listen_before" else "", text, why)


def start_listen_fell(which, text, why):
    return "the %saddress %s could not be listened on (%s)" % ("one before the " if which == "listen_before" else "",
                                                               text, why)


def start_listen_before(text):
    return "it listens on the address before, %s" % text


def start_rules_listen(text, unit_text):
    return "the address %s, not the unit's %s" % (text, unit_text)


def start_listen_unit(text):
    return "it listens on the unit's own address, %s" % text


def start_unit_whole(why):
    return "the console's settings make no whole with the unit's address (%s): the unit's whole configuration rules" % why


# the page of settings (ADR-0012 decision 10), as ADR-0013 brings the installation's settings to the console
SETTINGS_INSTALLATION_SAID = "The installation's own settings (ADR-0013), on the console:"
SETTINGS_INSTALLATION = (
    "The console's certificate and its key (D-19: each organisation's own)",
    "Its address and its port",
    "The proxy it stands behind",
    "What new machines are given to trust the console by",
)
SETTINGS_INSTALLATION_PROVIDER = "The provider's: set by its operators, not seen here"
SETTINGS_INSTALLATION_PAGE = "Installation"

# ADR-0013 decision 9 and the start's alarms: two kinds of the server's own findings
FINDING_KINDS["rules changed by another"] = "its engine's rules changed by another"
FINDING_KINDS["console settings"] = "the console's own settings: a start that fell back"


def rules_changed(said):
    return ("its engine's rules were changed by another: the endpoint brought them to the catalog as it comes, and says "
            "so (ADR-0012 C-4): %s" % said)


def installation_fault(kind):
    return ("The act failed on the server's folder (%s): what it wrote was taken away where it could be; the settings "
            "are as they were." % kind)


def silence_before(count, judged):
    """Decision 6, before the act: what follows where the trust handed out does not cover the new certificate."""
    each = "it" if count == 1 else "each"
    return ("Where the trust handed to the endpoints does not cover the new certificate (%s), the %s enrolled "
            "will not hear this console until %s is given the new trust - by the agent's own command on its machine "
            "(raqib2 agent server --server URL --ca FILE) or by installing it again - and %s will be shown silent. "
            "The console sends no trust to an endpoint." % (judged, endpoints_said(count), each, each))


def address_held(count):
    """Decision 7, before the act: every endpoint holds the console's address."""
    return ("Every endpoint holds this console's address, as it was given when it was installed: the %s "
            "enrolled %s it there and nowhere else. A new address leaves %s silent until it is given the "
            "new one on its own machine (raqib2 agent server --server URL) or installed again." % (
                endpoints_said(count), *(("reaches", "it") if count == 1 else ("reach", "each of them"))))


LOG_START_UNSAID = "ALARM: what the start fell back from could not be written in the store (%s): the log above says it"
INSTALLATION_UNRECORDED = ("The act may have been done, and its line in the record could not be written: the database "
                           "did not take it. This page says what is in force now.")
INSTALLATION_LINE_NOT_KNOWN = ("The act may have been done: this page says what is in force now. The store failed as "
                               "the act's line in the record was written, and it is not known whether that was "
                               "taken: the record may hold no line of it.")   # ADR-0024 D-2


# --- ADR-0013 Amendment A -------------------------------------------------------------------------------------------
TITLES["installation"] = "The installation"
LOG_PAIR_ENDING = "ALARM: the console's certificate in force: %s"
LOG_SWEPT = "a start removed %d folder(s) of pairs no setting named: keys written to be tried, and refused (A-7)"
HANDED_UNIT = "the unit's own"
TRUST_COVERED = "every trust handed covers it"
TRUST_AUTHORITY_JUDGED = "judged by the organisation's own authority handed to the machines"
TRUST_AUTHORITY_NONE = "the organisation's authority handed could not be read"
TRUSTS_HANDED = ("What the machines were handed, since the first endpoint (each a new certificate is judged by; this "
                 "server's own store stands in for each machine's own):")
TRUSTS_HANDED_NONE = "No endpoint is enrolled: no machine holds anything of this console's."
PAIR_NOT_UNDER_AUTHORITY = ("Refused: the trust handed to new machines is the organisation's own authority, and this "
                            "certificate is not one it signed; nothing was kept. Set another trust first.")
AUTHORITY_NONE = "Give the organisation's authority's certificate (PEM); nothing was changed."
AUTHORITY_NOT_READ = "The authority's certificates could not be read as certificates in PEM; nothing was changed."
AUTHORITY_NO_CERTIFICATE = ("Refused: this console has no certificate of its own for the authority to have signed; "
                            "nothing was changed.")
AUTHORITY_NOT_SIGNED = ("Refused: the console's certificate - served now, or in force at the next start - is not one "
                        "this authority signed, for its name; nothing was changed.")
TRUST_AUTHORITY_FIELD = ("The organisation's own authority (PEM: its certificate, or several), where that is what new "
                         "machines are given")
CONFIRM_SAID = "The act asks your confirmation, above. Give it here, with the same values:"
CONFIRM_KEY_AGAIN = "Its key again (PEM, never shown back)"
CONFIRM_GO = "Confirm, and go on"
ADDRESS_BEFORE = ("Before the act: an address that can be listened on may still not be reached by anything; a wrong "
                  "proxy's address refuses every post of every page of this console (its Origin is not this one's). "
                  "The shell's way back is named below.")
INSTALLATION_START_FELL_RECORD = ("At this start the console could not take all of its settings, and fell back - each "
                                  "also a line of the installation's record marked as an alarm (a provider's "
                                  "installation has no findings of its own):")
FINDING_KINDS["console certificate ending"] = "the console's certificate in force ended, or ending soon"


def pair_ending(fingerprint, not_after, ended):
    """A-4: the pair in force ended, or ending within thirty days: still served, since no other is better."""
    if ended:
        return ("the certificate in force (SHA-256 %s) ended at %s: every endpoint and browser refuses it; it is still "
                "served, since no other is better - set another on the Installation page" % (fingerprint, not_after))
    return ("the certificate in force (SHA-256 %s) ends at %s, within thirty days: set another on the Installation "
            "page before then" % (fingerprint, not_after))


def record_alarm(said):
    return "ALARM: %s" % said


def trusts_past_bound(most):
    """ADR-0013 C-3: past the bound of trusts kept, the change is refused: none is dropped."""
    return ("Refused: the trusts handed to the machines since the first endpoint are %d, the most this console keeps; "
            "keeping one more would let go of one that endpoints may still hold, by which every certificate after "
            "must be judged. Nothing was changed." % most)


def settings_past_bound(most):
    """ADR-0013 C-3: settings past the bound their own reader takes are not written."""
    return ("Refused: the installation's settings would pass the %d bytes their reader takes (the trusts handed, each "
            "with its certificates), and a start would then fall back from them; nothing was changed." % most)


def trust_change_asks(count, way):
    return ("What new machines are given to trust this console by changes to %s. The %s enrolled %s "
            "installed; every certificate after is judged by that as well as by this. "
            "Nothing was changed: confirm it below to go on." % (
                TRUST_WAYS[way] if way else TRUST_CLEAR, endpoints_said(count),
                "keeps what it was given when it was" if count == 1 else "keep what they were given when each was"))


def pair_silence_behind(count, proxy):
    """A-8: where the console serves no certificate now - behind its proxy, or on loopback alone."""
    where = ("behind the organisation's proxy, which holds the certificate the %s and every browser are "
             "served" % endpoints_said(count)) if proxy else "on loopback alone, with no certificate"
    return ("This console serves no certificate now: it stands %s. This certificate is kept and served only once that "
            "changes - then every endpoint must be given what it trusts this one by, on its own machine (raqib2 agent "
            "server --server URL --ca FILE) or by installing it again, and until then each will be shown silent. "
            "Nothing was kept: confirm it below to go on." % where)


def pair_not_read(what, kind):
    return "The certificate could not be read: %s (%s); nothing was kept." % (what, kind)


def name_not_taken(name):
    return ("%r is not a name the library takes as a server's (an empty host, a leading dot, a label over 63 "
            "characters); nothing was kept." % name)


def unreachable(address):
    return ("%s is an address nothing can connect to (multicast, broadcast, or the unspecified one given as a place to "
            "reach); nothing was changed." % address)


def authority_most(most):
    return "The organisation's authority: one certificate to %d; nothing was changed." % most


def authority_not_one(place):
    return ("The certificate at place %d is not an authority's (its basic constraints do not say so); nothing was "
            "changed." % place)


def authority_not_now(place, when):
    return "The authority's certificate at place %d does not hold now (it holds until %s); nothing was changed." % (
        place, when)


def forget_refused(path, why):
    return "%s: %s - nothing was moved" % (path, why)


# --- ADR-0014 E-5 (P4.4): the protected places on the console -----------------------------------------------------
STATES.update({"watched": "WATCHED", "unprotected": "NOT PROTECTED", "unwatched": "NOT WATCHED THERE",
               "unsaid": "NOT SAID"})
PLACE_STATE_KEYS = {"watched": "watched", "not protected": "unprotected"}   # the endpoint's two words, as states
# ADR-0029 R-4: of one place, in a plain word; PLAIN's "unwatched" is of an endpoint
PLACE_PLAIN = {"watched": "Watched", "unprotected": "Not protected", "unwatched": "Not watched there"}
FINDING_KINDS["rules not the policy's"] = "the rules its engine judges with are not its policy's"   # ADR-0014 B-0
PLACES_TITLE = "Protected places"
PLACES_NONE = "This policy names no protected place."
PLACE_LABEL = "Label"
PLACE_SYSTEM = "System"
PLACE_PATH = "Its whole path"
PLACE_NAMES = "The names inside it"
PLACE_NAMES_KEPT = "kept on the machine"
PLACE_NAMES_LEAVE = "may leave the machine"
PLACE_NAMES_CHOICES = (("kept", PLACE_NAMES_KEPT), ("leave", PLACE_NAMES_LEAVE))
PLACE_SYSTEMS = {"linux": "Linux", "windows": "Windows"}
PLACE_ADD = "Protect a place"
PLACE_ADD_DO, PLACE_ADD_DID = "Protect the place", "Protect it"
PLACE_CHANGE = "Change a protected place: its whole path, or whether the names inside it leave"
PLACE_CHANGE_DO, PLACE_CHANGE_DID = "Change the place", "Change it"
PLACE_REMOVE = "Take a protected place away"
PLACE_REMOVE_DO, PLACE_REMOVE_DID = "Take the place away", "Take it away"
PLACE_WHICH = "The place"
PLACE_WATCHED_SAYS = (
    "Watched means told: each reach of a protected place by a process of an AI agent's tree is a finding of the "
    "highest level (PROTECTED-PATH), and a reach by a process the watch could not place is a finding of its own "
    "(PROTECTED-PATH-UNPLACED), so that it is seen and not mistaken for an agent's. It does not prevent anything: no "
    "open is refused, delayed or answered. A copy made before the place was protected, or made elsewhere by another "
    "program, is outside it. The layers asked (an agent told to keep out) and blocked (an open refused) are not built.")
PLACE_NAMES_SAYS = (
    "The names inside a place stay on the machine unless the place is set to let them leave: a reach's line then holds "
    "no path and nothing made from it, and the whole reach is kept in the watch's own record on the machine. What "
    "still leaves: the place's label, what was done, whether a file or a folder, and a program's name where it lies "
    "outside the place. The place's own whole path is in the policy, which this page shows.")
PLACE_COST_SAYS = (
    "What watching costs: every open of a busy place reaches the endpoint's service; on Windows each is a line of the "
    "Security log, which fills the sooner. Not measured.")
PLACE_WINDOWS_SAYS = (
    "On Windows: the machine's own audit of its file system is turned on where a place is protected. At every stop of "
    "the service's watch - a policy taken, the service's Stop, an upgrade or an uninstall - the watch is first asked to "
    "end, and then takes its entry back from each place and puts the audit back as it found it, where that run was "
    "the one that turned it on. A watch that does not end within 25 s of being asked is ended hard: then its entry may "
    "be left on a place and the audit left on (the next watch takes back an entry it no longer names, never the "
    "audit), and that is said. For the moment the watch sets or takes back its entry - at its start and at each stop - "
    "another program's open of that place may be refused by the system.")
PLACE_SYSTEMS_SAYS = (
    "A place is a whole path of Linux or of Windows: an endpoint watches those of its own system and passes over the "
    "others, said by their count; macOS is not watched (D-18). Taking a place away, or letting the names inside it "
    "leave, asks a reason and leaves by the output with an alarm, as turning a rule off does.")
PLACE_HELD = ("This policy names a protected place of that label on that system already: change it, or take it away "
              "first. Nothing was kept.")
PLACE_NOT_HELD = "This policy names no such protected place; nothing was changed."
PLACE_NAMES_WRONG = "Whether the names inside it leave the machine: kept, or leave. Nothing was kept."
PLACE_CONFIRM = "Protect it all the same"
PLACE_CONFIRM_SAID = ("The act asks your confirmation, above. Give it here: the same act, as it was given, is done "
                      "all the same.")


def place_hole_gone(label, system):
    """A protected place taken away, said among what a change turns off or removes (decision 5)."""
    return "the protected place \"%s\" (%s)" % (label, system)


def place_hole_path(label, system, path):
    """P4.4b (ADR-0014 I-3): a place's whole path changed - the watch of the old path ends."""
    return "the watch of the protected place \"%s\" (%s) at its old path %s" % (label, system, path)


def place_hole_names(label, system):
    """The names inside a protected place let leave the machine, where they were kept."""
    return "the keeping on the machine of the names inside the protected place \"%s\" (%s)" % (label, system)


def places_first_asks(count):
    """ADR-0014 G-5: before a group's first protected place, its endpoints that have not said their places."""
    return ("This is the group's first protected place, and %d of its endpoints %s not said %s places: an agent before "
            "0.20.0 says nothing of them, and refuses the whole of a policy that names a place - its rules with it - "
            "and keeps the one it held, until it is installed anew. Nothing was kept: confirm it below to go on." % (
                count, "has" if count == 1 else "have", "its" if count == 1 else "their"))


def place_confirm_values(label, system, path, names):
    return "%s (%s): %s; the names inside it %s" % (label, PLACE_SYSTEMS.get(system, system), path, names)


# the endpoint's page, the fleet's and the group's members (E-4: from what each endpoint said, rule 4)
PLACES_ON_ENDPOINT = "Its protected places, as it said them"
PLACES_NOT_SAID = ("It has not said its protected places: an agent before 0.20.0, or one that takes no policy, says "
                   "nothing of them - never read as none watched.")
PLACES_SAID_NONE = "It said no protected place: the policy it holds names none of its system."
PLACE_STATE = "As it said"
PLACE_REASON = "Why"
PLACE_NOT_SAID_WHY = "not said watched by the endpoint"


def places_not_watched_there(system):
    return ("Places its group's policy names for %s that it does not say watched: not watched there" %
            PLACE_SYSTEMS.get(system, system or "every system (its own is not known)"))


def places_more(count):
    return "%d more said past the bound, or not of their form: not kept" % count


def places_other(count):
    return "%d place%s of another system passed over, as it said" % (count, "" if count == 1 else "s")


PLACES_COLUMN = "Protected places"
PLACES_ALL_WATCHED = "all watched"
PLACES_NONE_NAMED = "none named"


def places_unwatched_count(count):
    return "%d not watched" % count


def fleet_unwatched(count, total):
    return ("%d of the organisation's %d endpoints %s a protected place not watched - said NOT protected, or not said "
            "watched - whatever page is shown." % (count, total, "has" if count == 1 else "have"))


def group_unwatched(count, total):
    return "%d of this group's %d endpoints %s a protected place not watched." % (
        count, total, "has" if count == 1 else "have")


EVENT_PLACE = "the place"


# --- ADR-0014 B-0 (P4.4): a trust kept, let go ---------------------------------------------------------------------
NOT_POLICY_SHOWN = "The rules its engine judges with are not its policy's, as it says"
TRUSTS_KEPT = "The trusts kept, each a new certificate is judged by"
TRUST_KEPT_STOOD = "What it stood on"
TRUST_KEPT_SINCE = "Handed since"
TRUST_LET_GO = "Let a trust kept go"
TRUST_LET_GO_SAYS = (
    "A trust let go is no longer kept: the endpoints enrolled under it - given it to trust this console by - are no "
    "longer counted when a new certificate is judged, so a certificate it does not cover is no longer asked to be "
    "confirmed for them, and they may not hear this console after it changes. Let one go only where no endpoint holds "
    "it now. The trust handed to new machines now is never let go, nor the last one kept.")
TRUST_LET_GO_DO, TRUST_LET_GO_DID = "Let the trust go", "Let it go"
TRUST_NOT_KEPT = "No such trust is kept; nothing was changed."
TRUST_IN_FORCE = "The trust handed to new machines now is never let go; nothing was changed."
TRUST_LAST = ("The last trust kept is not let go: with none kept, the unit's own certificate would be counted in its "
              "place; nothing was changed.")
TRUST_LET_GONE = ("The trust was let go, and the act is in the record: the endpoints enrolled under it are no longer "
                  "counted when a new certificate is judged.")


def trust_kept_shown(way, marks):
    return "%s%s" % (TRUST_WAYS[way], (" - SHA-256 %s" % ", ".join(marks)) if marks else "")


def record_trust_let_go(way, since, marks):
    return ("a trust kept let go: %s, handed since %s%s; the endpoints enrolled under it are no longer counted when a "
            "new certificate is judged" % (TRUST_WAYS[way], since, (" (certificates %s)" % ", ".join(marks)) if marks
                                           else ""))



# --- ADR-0014 Amendment I (P4.4b) -----------------------------------------------------------------------------------
def place_under_refused(word):
    """I-4: a place the policy in force names, on an endpoint that refused that very policy."""
    return "not watched there: it refused the policy in force %s, which names this place" % word


def place_under_other(held, word):
    """I-4: a place the policy in force names, on an endpoint that holds another."""
    return "not watched there under the policy in force %s: it holds %s" % (word, held or "no policy it said")


def places_apart_says(system):
    """I-5: an endpoint of a system no place can be named for."""
    return ("Its system, as it said it: %s. No place can be named for it (a place is a whole path of Linux or of "
            "Windows; macOS is D-18): its group's places are passed over for it, and it is counted apart." % system)


def fleet_apart(count):
    return ("%d endpoint%s of a system no place can be named for (macOS: D-18): %s places passed over, counted apart."
            % (count, "" if count == 1 else "s", "its" if count == 1 else "their"))


PLACES_COUNTS_SAID = ("The counts of places not watched are read from what each endpoint said, at each view of this "
                      "page; their cost on a large fleet is not measured.")


def places_first_says(count):
    """I-8 (F-11): before any act - the group has no place yet, and endpoints that have not said their places."""
    return ("This group names no protected place yet, and %d of its endpoints %s not said %s places: an agent before "
            "0.20.0 says nothing of them, and refuses the whole of a policy that names a place - its rules with it. "
            "Adding the first place asks you to confirm it." % (count, "has" if count == 1 else "have",
                                                                 "its" if count == 1 else "their"))


def labels_marks_asks(count, labels):
    """I-6: before a label that holds a mark that joins a letter is kept."""
    return ("The label%s %s hold%s a mark that joins a letter, and %d of this group's endpoints run an engine before "
            "0.19.0+r2.5 (or one not known to take such a label): each refuses the whole of a policy that holds such a "
            "label - its rules with it - and keeps the one it held, until it is installed anew. Nothing was kept: "
            "confirm it below to go on." % ("" if len(labels) == 1 else "s", ", ".join('"%s"' % l for l in labels),
                                             "s" if len(labels) == 1 else "", count))


LABELS_MARKS_SAYS = ("A label may hold, directly after a letter, a run of at most four marks that join it (as some "
                     "scripts are written); it is kept in its composed form (Unicode NFC) - what is typed is composed "
                     "first - and marks that show nothing are refused. An endpoint whose engine is before 0.19.0+r2.5 "
                     "refuses the whole of a policy that holds such a label: the page counts them and asks.")
PLACE_LABEL_CHANGE_SAYS = ("A place's label is not changed in place: add the place anew under its new label first, then "
                           "take the old one away - the other way round leaves a moment in which neither is watched.")
EVENT_PLACE_UNBELIEVED = "a place whose label could not be believed"
TRUST_IN_FORCE_MARK = "the trust handed to new machines now"


def trust_let_go_asks(count):
    """I-7: letting a kept trust go asks the confirmation setting a trust asks, with the count of endpoints."""
    return ("A trust kept is let go: the %s enrolled may hold it, and those enrolled under it are no longer "
            "counted when a new certificate is judged - a certificate it does not cover is no longer asked about for "
            "them, and they may not hear this console after it changes. Nothing was changed: confirm it below to go "
            "on." % endpoints_said(count))


def move_unsaid_says(groups):
    """I-7: moving an endpoint that does not say its places into a group whose policy names places."""
    return ("It says nothing of its protected places: an agent before 0.20.0 refuses the whole of a policy that names "
            "a place, its rules with it. %d of the groups offered name places: %s." % (
                len(groups), ", ".join(groups) or "none"))


# ADR-0015 (P4.5): what the person at a machine is shown, on the group's page; what an endpoint told, on its own
NOTICES_WHAT = "what a person is shown"
NOTICE_LEVELS = (("all", "every finding"), ("high", "findings of high severity alone"), ("none", "no finding"))
NOTICE_PLACES = (("always", "always"), ("level", "by the level alone"))
NOTICES_SET = "What a person is shown"
NOTICES_LEVEL = "Findings shown to the person at the machine"
NOTICES_PLACES = "A reach of a protected place"
NOTICES_SET_DO = "Set what a person is shown"
NOTICES_SAYS = ("The person at a machine is told, by the status app the endpoint carries (`raqib2 status`), of each "
                "finding of an AI agent's tree that is theirs - by the system's own word of whose a tree is, kept on "
                "the machine alone: never a path, a command, a destination or a name inside a place, and a place by "
                "its label alone. The default is every finding, and a reach of a protected place always. Showing "
                "less is a hole: it asks a reason, is a line of the record with who chose it, and carries an alarm. "
                "The app always says that the service runs, since when, and when it last looked: there is no hidden "
                "mode. Where nothing is shown, it says one fixed line - that what is found on this machine is not "
                "shown there - and nothing of findings or of the policy.")
NOTICES_LESS_SAYS = ("On an endpoint that has taken the policy, a setting that shows less holds at once: a "
                     "notice kept on the machine that it would not show is no longer given, and what a "
                     "person was already shown stays shown.")
NOTICES_CONFIRM = "Set it all the same"
NOTICES_CONFIRM_SAID = ("The act asks your confirmation, above. Give it here: the same setting of what a person is "
                        "shown, as it was given, is made all the same.")
NOTICES_WRONG = ("What a person is shown: a level of all, high or none, and a reach of a protected place always or by "
                 "the level. Nothing was kept.")


def notices_said(setting):
    """What a policy shows a person, in words."""
    level = dict(NOTICE_LEVELS).get(setting["level"], setting["level"])
    return "%s; a reach of a protected place %s" % (level, "always" if setting["places_always"] else
                                                    "by the level alone")


def notices_changed(setting):
    """A change of what a person is shown, for the record and the output."""
    return "what a person is shown set: %s" % notices_said(setting)


def notices_hole(what, before, after):
    """Showing a person less (ADR-0015 decision 2): said among what a change turns off or removes."""
    if what == "level":
        return "the showing to the person at the machine of %s (now %s)" % (
            dict(NOTICE_LEVELS)[before["level"]], dict(NOTICE_LEVELS)[after["level"]])
    return "the showing to the person at the machine of every reach of a protected place"


def notices_first_asks(count):
    """ADR-0015 decision 2, as ADR-0014 G-5: before a group's first setting of what a person is shown that is not the
    default, its endpoints that have not said what they told their people."""
    return ("This is the group's first setting of what a person is shown that is not the default, and %d of its "
            "endpoints %s not said what %s told %s people: an agent of 0.21.0 or before refuses the whole of a policy "
            "that holds it - its rules with it - and keeps the one it held, until it is installed anew. Nothing was "
            "kept: confirm it below to go on." % (count, "has" if count == 1 else "have", "it" if count == 1 else
                                                  "they", "its" if count == 1 else "their"))


NOTICES_ENDPOINT = "Notices to the person at the machine"
NOTICES_ENDPOINT_SAYS = ("Counts alone, as the endpoint said them in its beat, since its service's start: no account's "
                         "number or identifier leaves the machine.")
NOTICES_UNSAID = ("This endpoint has not said what it told the person at the machine: an agent of 0.21.0 or before says "
                  "nothing of it.")


def notices_made(count, since):
    return "%d notice%s made for the person whose tree it was, since %s" % (count, "" if count == 1 else "s", since)


def notices_policy(count):
    return "%d finding%s not shown by the policy's word" % (count, "" if count == 1 else "s")


def notices_before(count):
    """P4.5b (A-7): findings a watch wrote before its service first looked - not made into notices for that reason."""
    return ("%d finding%s written before the service first looked: not made into notices for that reason" % (
        count, "" if count == 1 else "s"))


NOTICES_BEFORE_UNSAID = "Findings written before the service first looked: not said by this endpoint."
ROAD_HEADING = "The road the status app calls by"
ROAD_SAYS = ("Counts alone, since the service's start, with nothing of who called; any person of the machine can "
             "make them, so none of them raises an alarm.")
ROAD_UNSAID = "What its road counted: not said by this endpoint."


def road_said(road):
    """P4.5b (A-4): what an endpoint's road counted, in words."""
    return ("%d answered; %d refused, not of the fixed list; %d turned away, past the callers at once; %d past their "
            "seconds; %d gone before they were taken; %d ended by a fault of the service's own" % (
                road["answered"], road["refused"], road["busy"], road["slow"], road["gone"], road["fault"]))


def notices_nobody(count):
    """Rule 4: a line of its own - a finding no person was told of, for no person was known."""
    return ("%d finding%s told to nobody: no person was known for %s - a tree of the system's own accounts, one whose "
            "owner could not be read, or no tree at all" % (count, "" if count == 1 else "s",
                                                           "it" if count == 1 else "them"))


# --- ADR-0016: investigation - an endpoint's timeline, the search, ATT&CK as declared ------------------------------
TITLES["timeline"] = "Timeline"
TITLES["search"] = "Search"
STATES.update({"jump": "CLOCK JUMPED", "absent": "SERVER ABSENT"})
LINE_NOT_READ = "not read from the line"   # A-3: a name of its own (NOT_READ is the Endpoint page's "not read")
NOT_HELD_READ = "what was read of this line is not held: read it from the line itself"
TECHNIQUES = "Techniques"
TECHNIQUES_NONE = "the endpoint's engine declared none"
PROGRAM = "Program"
LEVEL = "Level"
TECHNIQUES_SAID = ("Techniques are shown as the endpoint's own engine declared them in the finding, from its catalog; "
                   "the console keeps no table of its own. A technique is what a finding is consistent with, never that "
                   "it happened. A rule added from the console declares none, and is shown so; a finding of the "
                   "server's own is a finding of sight, not a technique.")
READ_NOT_RECORDED = ("Reading this page is not yet written in the administrators' record; opening a timeline and each "
                     "search are (ADR-0016 decision 5), and this page is next.")
TIMELINE_OPEN = "Its timeline"
SERVER_AT = "Server's time"
SPAN = "Span"
SPAN_HOURS = "The hours before now"
TIME_EXAMPLE = "2026-11-28T10:00:00.000Z"   # ADR-0025 decision 6: the one written form's example, of UTC


def time_example(offset):
    """ADR-0025 decision 6: the example's instant written with its own offset (+04:00: 2026-11-28T14:00:00+04:00)."""
    sign = -1 if offset[:1] == "-" else 1
    minutes = 600 + sign * (int(offset[1:3]) * 60 + int(offset[4:6]))
    return "2026-11-%02dT%02d:%02d:00%s" % (28 + minutes // 1440, minutes % 1440 // 60, minutes % 60, offset[:6])


def time_ways(offset):
    """ADR-0025 decision 6: the two ways a time is typed, the organisation's present offset as the example."""
    return "UTC, as %s, or a time with its own offset, as %s" % (TIME_EXAMPLE, time_example(offset))


def span_since(offset):
    return "From (%s)" % time_ways(offset)


SPAN_UNTIL = "To, not taken (either way, the same forms)"
SPAN_SHOW = "Show"
SPAN_TIME_WRONG = ("A span is given by its start and its end, each a time of UTC in the one written form, of ASCII "
                   "digits, as 2026-11-28T10:00:00.000Z, or a time that carries its own offset, as "
                   "2026-11-28T14:00:00+04:00, with no space before or after it - a time with neither is not read as "
                   "the organisation's - or by the hours before now, of the list offered.")
SPAN_ORDER = "A span's end comes after its start."


def span_hours(hours):
    return "%d h" % hours


def span_too_long(days):
    return "A span is at most %d days long here." % days


def span_said(since, until):
    return "From %s to %s, by the server's clock (the end not taken)." % (since, until)


def timeline_intro(name):
    return ("What the server holds of the endpoint %s in the span, newest first, in the order the server received it: "
            "the lines it kept whole (alarms, holes, breaks - each with the server's time and the engine's own), its "
            "own findings of the endpoint, each run as begun with how many lines were counted and not kept, and the "
            "times the endpoint was not heard, as rows of their own - a quiet hour and a blind hour never look alike."
            % name)


TIMELINE_ON_THE_ENDPOINT = ("The lines counted and not kept are on the endpoint, in the engine's own file (ADR-0009); "
                            "the server holds that they were counted.")
TIMELINE_RECORD_ALONE = ("The acts of the administrators - an enrolment, a credential withdrawn, a move to a group, a "
                         "policy made - are in the administrators' record alone, not in this timeline: the Record page "
                         "holds them.")
TIMELINE_QUIET = ("In this span the server kept no line of this endpoint - no alarm, no break - and judged no silence "
                  "of it, and the server was judging through all of the span. Its other lines are on the endpoint.")
TIMELINE_JUMPS_READ = ("A jump of the endpoint's clock is judged among the kept lines of a run read here alone, by "
                       "their instants; a jump against a line not read is not seen.")   # A-12 (Q-10)
TIMELINE_PERSON = "A timeline of an endpoint, not of a person: whose a tree is stays on the machine."
TIMELINE_SOURCES = {"lines": "the kept lines", "findings": "the server's own findings of the endpoint",
                    "absences": "the server's absences", "runs": "the runs of sending"}


def timeline_bounded(source, most):
    return ("%s reached the bound of %d rows: the older ones of the span are not shown, and nothing says how many. "
            "Narrow the span." % (TIMELINE_SOURCES[source].capitalize(), most))


def silent_between(heard, again):
    return ("Not heard from %s to %s: what the endpoint did then is not known here; it is on the endpoint, where its "
            "engine wrote it." % (heard, again))


def silent_open(heard):
    return ("Not heard since %s, and not heard again before the span's end: what the endpoint did since is not known "
            "here." % heard)


def silent_unknown(heard):
    """A-10: a silence the server's findings at their bound cannot close: what is not known is said."""
    return ("Not heard since %s; the server's own findings of the span reached their bound, so whether it was heard "
            "again in the part not read is not known here." % heard)


def silent_again(heard, again):
    """A-10: a silence followed by another silence judged with no hearing again read between them."""
    return ("Not heard since %s; another silence was judged at %s with no hearing again read between them." % (
        heard, again))


def run_begun(run, count, counted):
    if counted is None:
        return ("Run %s begun: %d lines counted; how many of them are held whole is not kept (begun before the server "
                "kept runs' values)." % (run, count))
    return ("Run %s begun: %d lines counted, %d of them not kept - they are on the endpoint." % (run, count, counted))


def clock_jumped(before):
    return ("The endpoint's clock jumped back: this line's own time is before %s, that of the line of its run the "
            "server kept before it." % before)


ABSENCE_SAID = ("The server judged no silence of any endpoint then, nor for the six minutes after it (its hold after an "
                "absence): a blind time of the whole fleet.")   # ADR-0017 A-8 (G-3)
SEARCH_INTRO = ("The organisation's kept lines - or, by a kind of the server's own, its own findings - in a span, "
                "newest first. Every field is optional but the span; each is exact. A technique finds its "
                "sub-techniques. The words are looked for in a line's summary, whatever their case.")
SEARCH_FIELDS = {"endpoint": "Endpoint (its name, exactly)", "kind": "Kind", "rule": "Rule (its id, exactly)",
                 "technique": "Technique (T1059 or T1059.001)", "level": "Level", "broken": "Chain",
                 "program": "Program (exactly)", "words": "Words of the summary (at most 200 bytes)",
                 "unread": "Not read from the line"}
SEARCH_ANY = "any"
SEARCH_BROKEN = {"yes": "a break", "no": "no break"}
SEARCH_KINDS_LINES = "Kinds of a kept line"
SEARCH_KINDS_SERVER = "Kinds of the server's own findings"
SEARCH_GO = "Search"
SEARCH_ROWS_NONE = "No row holds what was searched for in this span."   # A-3: a name of its own


def search_rows_none_read(read):
    """A-4: a search that met its bound and found nothing: nothing among the rows read, never in the span."""
    return "No row among the %d read holds what was searched for; the older rows of the span were not read." % read


SEARCH_ONE_SOURCE = ("A search reads one source: the kept lines, or - by a kind of the server's own - the server's "
                     "own findings alone.")   # A-12 (Q-7)
SEARCH_REFUSED = "The search was refused: what was given does not fit together."
SEARCH_LINES = "Kept lines found"
SEARCH_FINDINGS = "The server's own findings found"
UNREAD_FIELDS = {"rule": "its rule", "level": "its level", "techniques": "its techniques", "time": "its own time",
                 "program": "its program"}


def search_wrong(fields):
    """ADR-0016 decision 3: the fields a value did not fit, by name - never the value."""
    return ("Refused: what was given does not fit %s: %s." % (
        "the field" if len(fields) == 1 else "the fields", ", ".join(SEARCH_FIELDS[f] for f in fields)))


def search_bounded(read, reached):
    return ("The search met its bound: it read %d lines, back to those received at %s, and found the rows shown among "
            "them; nothing older was read. Next reads on from there." % (read, reached))


def search_read(read):
    return "%d row%s read." % (read, "" if read == 1 else "s")


READING_TIMELINE = "opened the timeline of the endpoint "   # A-7: how a reading's line begins, of each kind
READING_SEARCH = "searched "


def record_timeline(name, since, until, shown):
    """ADR-0016 decision 5: an opening of a timeline - which endpoint, the span, how many rows were shown; never the
    rows."""
    return READING_TIMELINE + "%s from %s to %s (the server's clock): %d rows shown" % (name, since, until, shown)


def record_search(source, fields, since, until, shown, words_given):
    """ADR-0016 decision 5: a search - which fields, the span, how many rows were shown; never the rows, never the
    words searched for."""
    named = ", ".join("%s %s" % (k, v) for k, v in fields) or "no field"
    return READING_SEARCH + ("%s by %s%s, from %s to %s (the server's clock): %d rows shown on its first page; the "
                             "pages after it are read under this line" % (
                                 "the server's own findings" if source == "findings" else "the kept lines", named,
                                 "; words of a summary given, not written here" if words_given else "", since, until,
                                 shown))
SIGHT = "a finding of sight, not a technique"


# --- ADR-0016 B-2 (P5.2): the Fleet's search button, its own word again ----------------------------------------------
FLEET_FIND = "Find"

# --- ADR-0017: a case and its export with a manifest ---------------------------------------------------------------
TITLES["cases"] = "Cases"
TITLES["case"] = "Case"
STATES.update({"open": "OPEN", "closed": "CLOSED"})
FINDING_KINDS["case exported"] = "a case exported: its manifest's SHA-256"
READING_CASE = "opened the case "   # A-7: a case's page opened is a reading, under the hour's bound
CASES_INTRO = ("A case is a named set of this organisation's kept lines, the server's own findings and runs, with "
               "notes. It is open, or closed and never opened again: a new case is made from a closed one, with its "
               "items. A case is never deleted: it holds no evidence of its own, and its acts are in the record.")
CASES_NONE = "This organisation holds no case."
CASES_LIST_UNRECORDED = ("This list says the cases' names and counts alone; opening a case's page is written in the "
                         "administrators' record.")
CASE_NUMBER = "Case"
CASE_NAME = "Its name"
CASE_STATE = "State"
CASE_MADE = "Made (server's clock)"
CASE_BY = "By"
CASE_LINES = "Kept lines"
CASE_FINDINGS = "The server's own findings"
CASE_RUNS = "Runs"
CASE_SIZE = "Bytes of its lines"
CASE_NOTES = "Notes"
CASE_MAKE = "Make a case"
CASE_MAKE_DO = "Make it"
CASE_NAME_WRONG = ("A case's name is a text of 1 to 200 bytes, with no space at an end, no control character - none "
                   "below 32, none from 127 to 159 - and none of the characters that reorder what is read (U+061C, "
                   "U+200E, U+200F, U+202A to U+202E, U+2066 to U+2069); every other character is taken.")   # A-6
CASE_NOT_HELD = "Not held: nothing was added."
CASE_NOT_FOUND = "This organisation holds no such case."
CASE_CLOSED_TAKES_NOTHING = "The case is closed: it takes nothing more, and is never opened again."
CASE_READ = "Opening this page is written in the administrators' record (who, which case, how many items shown)."
CASE_CHOSEN = "A case is a chosen set, not all that is held."
CASE_ITEMS_LINES = "Its kept lines"
CASE_ITEMS_FINDINGS = "Its findings of the server's own"
CASE_ITEMS_RUNS = "Its runs of sending"
CASE_ITEMS_NONE = "None."
CASE_MORE = "More"
CASE_NOTE = "Add a note"
CASE_NOTE_FIELD = "The note (at most 4000 bytes; added, never changed; a case holds at most 200)"
CASE_NOTE_DO = "Add the note"
CASE_NOTE_WRONG = ("A note is a text of 1 to 4000 bytes, with no control character but a tab and a line's end - none "
                   "other below 32, none from 127 to 159 - and none of the characters that reorder what is read "
                   "(U+061C, U+200E, U+200F, U+202A to U+202E, U+2066 to U+2069); every other character is taken. "
                   "Nothing was added.")   # A-6
CASE_NOTED = "The note was added."
CASE_CLOSE = "Close the case"
CASE_CLOSE_DO = "Close it"
CASE_CLOSE_SAYS = ("Closing cannot be undone: a closed case takes nothing more and is never opened again; a new case can "
                   "be made from it.")
# ADR-0029 AI-5: before the first asking, and after it
CASE_CLOSE_TWICE = CASE_CLOSE_SAYS + " Closing is asked twice: the case is closed only when you confirm it."
CASE_CLOSE_ASK = CASE_CLOSE_SAYS + " Close it again here to confirm."
CASE_CLOSED_SAID = "The case is closed."
CASE_ANEW = "Make a new case from it, with its items"
CASE_ANEW_DO = "Make the new case"
CASE_ANEW_ONLY_CLOSED = "A new case is made only from a closed one."
CASE_EXPORT = "Export the case"
CASE_EXPORT_DO = "Export it"
CASE_EXPORT_SAID = ("One archive, made now and given once, kept nowhere on the server: every file named with its SHA-256 "
                    "in a manifest, whose own digest the case and the record keep.")
CASE_EXPORT_BOUNDS = ("An archive is at most 64 MiB and is made within 120 seconds, at most two at once. The time is "
                      "judged between the store's reads, so one slow read can run past it; the two at once are counted "
                      "in this console's process, not across consoles that share a database.")   # A-4 (F-13)
CASE_EXPORT_OPEN = "This case is open: its archive is not called final; only a closed case's archive is."
CASE_EXPORT_FINAL = "This case is closed: its archive is called final."
CASE_EXPORTS = "Its exports"
CASE_EXPORTS_NONE = "None yet."
CASE_EXPORT_NUMBER = "Export"
CASE_ARCHIVE_BYTES = "Bytes"
CASE_MANIFEST = "The manifest's SHA-256"
CASE_MANIFEST_SAID = ("The manifest's SHA-256 of each export is shown in the case's acts, written in the record and said "
                      "in a finding of the server's own - which leaves by the output where it is on - so that it "
                      "reaches a reader by a road other than the archive. A manifest proves nothing to one who did "
                      "not receive its digest so.")
CASE_EXPORT_BUSY = "Two archives are being made now, the most at once: this one was refused; ask again in a moment."
CASE_EXPORT_RACE = ("Another export of this case was made at the same moment; nothing of this one was given. Ask "
                    "again.")
CASE_SOURCE = "Made from case"
CASE_CLOSED_AT = "Closed (server's clock)"
CASE_ACTS = "Its acts, in the record"
CASE_ADD = "Add to a case"
CASE_ADD_CASE = "The case"
CASE_ADD_LINES = "The kept lines' numbers"
CASE_ADD_FINDINGS = "The server's findings' numbers"
CASE_ADD_RUNS = "The runs' ids"
CASE_ADD_DO = "Add them"
CASE_ADD_SHOWN = ("Filled with what this page shows; what is taken out is not added. A thing added twice is one item.")
CASE_ADD_NONE_OPEN = "No case of this organisation is open: make one on the Cases page."
CASE_ADD_WRONG = ("What was given is not of its form: numbers - or, for runs, ids - apart by commas or spaces, at most "
                  "2000 of a kind, and an open case of this organisation; nothing was added.")
CASE_ADD_NOTHING = "Nothing was named: nothing was added."
CASE_BOUNDS = ("A case holds at most 2000 kept lines, 2000 findings, 500 runs, 48 MiB of lines and 200 notes; an "
               "adding past a bound is refused whole.")
CASE_BOUND_WHAT = {"lines": "kept lines", "findings": "findings", "runs": "runs", "size": "bytes of lines",
                   "notes": "notes"}


def case_bound(what, most):
    """ADR-0017 decision 2: an adding past a bound, refused whole, in words that name the bound."""
    return ("Refused: the case would hold more than %d %s, its bound; nothing of this adding was added."
            % (most, CASE_BOUND_WHAT[what]))


def case_added(got):
    said = "Added: %d kept lines, %d findings, %d runs." % (got["lines"], got["findings"], got["runs"])
    if got["again"]:
        said += (" %d of what was named %s in the case already: a thing added twice is one item." % (
            got["again"], "was" if got["again"] == 1 else "were"))
    return said


def case_made(number):
    return "Case %d was made." % number


def case_anew_made(number):
    return "Case %d was made from this one, with its items." % number


def case_export_past(what, most):
    """ADR-0017 decision 5: at a bound nothing is given; the page names the bound."""
    if what == "size":   # A-4 (F-8): what can be done
        return ("Refused: the archive would pass %d MiB, its bound; nothing was given, and the refusal is a line of the "
                "record. What can be done: close this case and make a new one from it - it carries the items alone, "
                "not the notes nor the acts - or make a new case and add fewer kept lines to it from the timeline "
                "and the search." % (most // (1024 * 1024)))
    if what == "entries":   # ADR-0021: a case's collected lines are a file each
        return ("Refused: the archive would hold more than %d files, its bound; nothing was given, and the refusal is "
                "a line of the record." % most)
    return ("Refused: the archive was not made within %d seconds, its bound; nothing was given, and the refusal is a "
            "line of the record." % most)


def case_exported_said(export, digest):
    return ("Export %d was given. Its manifest's SHA-256 is %s: it is shown here, in the record and in a finding of the "
            "server's own." % (export, digest))


def record_case_opened(number, name, shown):
    """A-7: a case's page opened - which case, how many items shown; never the items."""
    return READING_CASE + "%d (%s): %d items shown" % (number, name, shown)


def record_case_made(number, name):
    return "made the case %d (%s)" % (number, name)


def record_case_added(number, name, got):
    return ("added to the case %d (%s): %d kept lines, %d findings, %d runs, %d bytes of lines; %d named were in it "
            "already" % (number, name, got["lines"], got["findings"], got["runs"], got["size"], got["again"]))


def record_case_noted(number, name, n, digest):
    """Decision 1: a note added - its number and the SHA-256 of its bytes; never its words."""
    return "noted in the case %d (%s): note %d, its SHA-256 %s" % (number, name, n, digest)


def record_case_closed(number, name):
    return "closed the case %d (%s): it takes nothing more" % (number, name)


def record_case_anew(new, name, old, old_name):
    return "made the case %d (%s) from the closed case %d (%s), with its items" % (new, name, old, old_name)


def record_case_exported(number, name, export, state, counts, size, digest):
    """Decision 7: who (the line's own), the case, the counts, the bytes and the manifest's digest - never a line's
    content."""
    return ("exported the case %d (%s), %s: export %d, %d kept lines, %d findings, %d runs, %d bytes of lines; the "
            "archive %d bytes; its manifest's SHA-256 %s" % (number, name, "closed, final" if state == "closed" else
                                                             "open, not final", export, counts["lines"],
                                                             counts["findings"], counts["runs"], counts["size"], size,
                                                             digest))


def record_case_refused(number, name, what, most):
    return "was refused an export of the case %d (%s): %s" % (number, name, {
        "size": "the archive would pass %d MiB" % (most // (1024 * 1024)),
        "time": "the archive was not made within %d seconds" % most,
        "busy": "%d archives were being made at once" % most}[what])


def case_exported_detail(who, number, name, export, digest, size):
    """Decision 3: the finding of the server's own that says an export's manifest's digest, by a second road."""
    return "by %s: the case %d (%s), export %d: its manifest's SHA-256 %s; the archive %d bytes" % (
        who, number, name, export, digest, size)


# decision 9: what the export does not hold; decision 10: no signature, and what a manifest proves - on the page and in
# the archive alike
ARCHIVE_HOLDS_NOT = (
    "The quiet lines are on the endpoint: counted, and not held here - a run's count less its lines held whole "
    "(D-12).",
    "Whose a tree is stays on the machine.",
    "Each line is what an endpoint said, as the console holds it.",   # A-5 (F-6)
    "Nothing was removed by age: retention is not built.",
    "Techniques are as the endpoint's engine declared them.",
    "A case is a chosen set, not all that is held.",
    "Lines are an agent's own text: open them as text, never as anything that runs what it reads.")
ARCHIVE_NOT_SIGNED = "Nothing is signed: the product holds no key of its own to sign with."
ARCHIVE_CAN = (
    "that the files are those the manifest names and unchanged since it was made - if the manifest's SHA-256 reached "
    "you by another road (the console's page, its record, a finding of its own sent by its output);",
    "each kept line's digest against its bytes;",
    "the server's own findings' chain over the case's range, link by link;",
    "the record's lines of the case's acts, and their links where they are neighbours;",
    "with an endpoint's own files, each run proved by the file whose first lines make its chain value, and each "
    "kept line among the lines a file's runs counted; what no file given proves is not proved, never disproved.")
ARCHIVE_CANNOT = (
    "that the server held these lines as they were sent;",
    "that an endpoint's lines are true;",
    "that nothing was left out;",
    "a run's chain value without the endpoint's own file;",
    "a finding's alarm and moment: its chained line holds its tenant, its number, its time, its kind, its endpoint, "
    "when it was last heard, its beat, its detail and its link, and not those two;",
    "the store's own check of the findings' chain written in export.json: it is the server's word of itself.")
ARCHIVE_CHAIN_RULE = ("A run's chain value: before its first line it is the word first; after each line, the SHA-256, in "
                      "small hexadecimal digits, of the value before, one space, and the line's digest - the SHA-256 "
                      "of the line's bytes without its line's end (a newline, and one carriage return before it). A "
                      "run's lines are the first lines of its count in the endpoint's file.")
ARCHIVE_FILES = (
    ("ABOUT.txt", "these words, the same in every archive"),
    ("case.json", "the case: its name, its state, who made and closed it, its items and its notes"),
    ("export.json", "when, by whom and the export's number; the heads of the record and of the server's findings then; "
                    "the counts; the findings' chain over the case's range, or why it is left out, and the store's "
                    "own check of it - the server's word of itself"),
    ("lines.jsonl", "each kept line's own columns of the server: its number, its endpoint, when received, its digest, "
                    "its chain's links, its break, its file"),
    ("lines/", "each kept line exactly as kept, byte for byte, named by its number"),
    ("findings.jsonl", "the server's own findings of the case, as kept, each with its line and its link"),
    ("findings-chain.jsonl", "the link of every finding of the organisation from the case's first to its last"),
    ("runs.jsonl", "each run's count, how many of its lines are held whole, and its chain value or that it is not "
                   "kept - as at the export: a run still sending counts more later, and a later export says more"),
    ("record.jsonl", "the administrators' record's lines of the case's acts, as kept"),
    ("collections.jsonl", "where the case holds a collection (ADR-0021): each collection's request, its state, its "
                          "proof and the words of what was not given"),
    ("collected/N/lines", "the lines a collection N gave, exactly as given, each with its line's end, in the order of "
                          "their places in the agent's run"),
    ("collected/N/proof.jsonl", "the fold before its first line (the endpoint's word), the digests after its last, and "
                                "the mark or snapshot the server folds to"),
    ("MANIFEST.sha256", "every other file with its SHA-256, in the form sha256sum -c reads, from inside this folder"))
ARCHIVE_VERIFY = ("raqib2 verify ARCHIVE checks it offline, on the standard library alone (--file ENDPOINT FILE gives "
                  "an endpoint's own file, again for each of its files; --digest SHA256 the manifest's digest received "
                  "by another road): it ends 0 where it agrees and the digest is the one given, 3 where it agrees with "
                  "itself and no digest was given, 1 where it does not agree, 2 where it cannot be read; its last line "
                  "names each check not made.")   # A-2
ARCHIVE_RUNS_SAID = "the runs are as at the export: a run still sending counts more later"   # A-5 (F-9)


def archive_about():
    """Decisions 3, 9, 10: the fixed words of an archive - what it is and is not - the same in every archive."""
    out = ["Raqib 2 - the export of a case", "",
           "What this is: one archive of one case of one organisation, made by the console when asked, in memory, "
           "given once and kept nowhere on the server. Its folder holds:"]
    out += ["  %s - %s" % (name, said) for name, said in ARCHIVE_FILES]
    out += ["", "What it does not hold:"] + ["- " + said for said in ARCHIVE_HOLDS_NOT]
    out += ["", ARCHIVE_NOT_SIGNED, "", "A reader can check:"] + ["- " + said for said in ARCHIVE_CAN]
    out += ["", "A reader cannot check:"] + ["- " + said for said in ARCHIVE_CANNOT]
    out += ["", ARCHIVE_CHAIN_RULE, "", ARCHIVE_VERIFY, ""]
    out += ["Collections (ADR-0021):"] + ["- " + said for said in COLLECT_ABOUT] + [""]
    return "\n".join(out)


def archive_chain_left_out(links, most):
    return ("left out: the findings' chain over the case's range holds %d links, past its bound of %d" % (links, most))


ARCHIVE_STATE = {"open": "the case is open: this archive is not final", "closed": "the case is closed: this archive is "
                 "final"}
ARCHIVE_RUN_NOT_KEPT = "not kept: the run was begun before the server kept runs' values"
ARCHIVE_RUN_UNPROVEN = "not kept: a gap of the run came without its digest"
ARCHIVE_LINE_DIGEST_ONLY = "only its digest came: the line is on the endpoint"
ARCHIVE_CAN_SAID = "What a reader of an archive can check:"
ARCHIVE_CANNOT_SAID = "What a reader of an archive cannot check:"


# --- ADR-0018: general reports, with statistics; an organisation's own time (D-14, D-21, D-22) -----------------------
TITLES["reports"] = "Reports"
TITLES["provider-reports"] = "The provider's report"
WEEKDAY_NAMES = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
REPORT_KINDS = {"sight": "The fleet's sight", "alarms": "Alarms kept", "endpoints": "Alarms by endpoint and by group",
                "places": "Protected places", "acts": "The administrators' acts",
                "cases": "Notices to persons, and cases"}
REPORT_GRAINS = {"day": "by day", "week": "by week", "month": "by month", "period": "as one period"}
PROVIDER_SPANS = {"day": "a day", "week": "a week", "month": "a month", "period": "a period"}
REPORTS_INTRO = ("Reports of this organisation over a span of its own days - by day, by week, by month, or as one "
                 "period - each a count of what the console keeps, with the sight of its time beside every count. A "
                 "report is shown here, and can be taken as one file (comma-separated, UTF-8).")
REPORTS_WHAT_NOT = ("What the console does not keep is not counted, and no report shows it: a rate by event or by line; "
                    "endpoints heard on a day (a heartbeat is not kept); findings over a time the server was blind, an "
                    "endpoint silent or the timer not passing; notices in a span; findings by the group an endpoint was "
                    "in then; a list of the most that drops its tail in silence. Nothing is removed by age yet.")
REPORTS_RECORDED = ("Opening a report and taking its file are each written in the administrators' record - who, the "
                    "kind, the span, the rows - under the hour's bound of readings.")
REPORT_NOT_SENT = ("Nothing is scheduled, mailed or sent: a report is made when it is asked here, and the console makes "
                   "no call out for it.")
REPORT_KEPT_STORED = ("Counted from what the console keeps: the lines that carry an alarm or break their chain, its own "
                      "findings, each run's count, the record and the cases (D-12).")
REPORT_OTHER_PAGES = ("Days, weeks and months are cut here by the organisation's own zone (Settings); every page of "
                      "the organisation shows its times in that zone, each with its offset, but a time inside a kept "
                      "line, which stands as it was written, in UTC. Every time is kept and sent in UTC, and so is "
                      "every time of a report's file but its days, which are the zone's.")
REPORT_PERSON = ("A report by endpoint or by program is knowledge of a person's doings (T-16): it is allowed, and it "
                 "is written in the record.")
REPORT_KIND = "Report"
REPORT_GRAIN = "Cut"
REPORT_FIRST = "First day"
REPORT_LAST = "Last day"
REPORT_DAYS_FORM = "YYYY-MM-DD, the organisation's own days, both taken"
REPORT_SHOW = "Show"
REPORT_FILE = "Take as a file"
REPORT_GRAIN_WRONG = "Refused: a report is cut by day, by week, by month, or as one period."
REPORT_KIND_WRONG = "Refused: a report is one of the six of the list."
REPORT_SPAN_ORDER = "Refused: a span's last day comes on or after its first."


def report_day_range(first, last):
    """A-2 (F-10): a day out of the range a report can cut, said in words."""
    return "Refused: a report cuts the days from %s to %s alone; a day before or after them is not taken." % (
        first, last)


REPORT_FAULT = ("The report could not be made: the store failed while it was read. Nothing of it is shown; the reading "
                "is written in the record. Ask again; if it fails again, the server's log says the kind of the fault.")
REPORT_DAY_WRONG = ("Refused: a day is given as YYYY-MM-DD, in ASCII digits, a real day of the calendar, with no space "
                    "before or after it.")
REPORT_ZONE_ODD = "Refused: the organisation's zone does not cut this span into days that follow one another."
REPORT_ZONE_GONE = ("Refused: the zone this organisation's days are cut by is not one this server knows now; its "
                    "administrator sets it again on the Settings page.")
REPORT_SERVER_BUSY = ("Refused: the server is making as many reports as it makes at once; ask again in a moment.")


def report_busy(each):
    """A-6: an organisation's own makings, or the provider's, at their bound - judged by what it makes alone."""
    return "Refused: %d reports of yours are being made at once, the most made at once; ask again in a moment." % each




def report_span_long(days):
    return "Refused: a span is at most %d days." % days


def report_by_day_long(days):
    return "Refused: by day a span is at most %d days; show it by week or by month." % days


def report_span_said(first, last, grain, zone, week):
    return "From %s to %s (both taken), %s, by the organisation's own days in the zone %s; its week begins on %s." % (
        first, last, REPORT_GRAINS[grain], zone, WEEKDAY_NAMES[week])


def report_past(what, most):
    """Decision 3, A-3, A-8: a span past a bound measured on the indexes - refused in words, never counted in part; the
    measure stopped at its bound, so the count is said as more than it."""
    return ("Refused: the span holds more than %d %s, the bound a report counts; nothing of it was counted. Narrow "
            "the span." % (most, {"lines": "kept lines", "findings": "of the server's own findings",
                                  "record": "lines of the record"}[what]))


def report_sight_past(most):
    return ("Refused: the organisation holds more than %d endpoints, or the server's own findings of sight in the span "
            "pass the bound read; nothing of it was counted." % most)


def report_groups_past(most):
    return ("Refused: more than %d kinds hold it in the span: the table is not shown rather than cut. Narrow the span."
            % most)


def report_others(count):
    return "the others: %d more" % count


REPORT_FROM = "From"
REPORT_TO = "To (taken)"
REPORT_SAID = "Said"
REPORT_COUNTS = {"enrolled": "Endpoints enrolled", "gaps": "Gaps its agents said", "holes": "Holes of capture kept",
                 "unwritten": "Findings not written (past their bound)", "breaks": "Breaks of a chain",
                 "digests": "Lines that came as a digest alone", "alarms": "Alarms kept",
                 "reaches": "Reaches of a protected place", "record": "Lines of the record",
                 "made": "Cases made", "anew": "Cases made anew", "closed": "Cases closed", "exported": "Cases exported",
                 "refused": "Exports refused"}
REPORT_CASE_ACTS = (("made", "made"), ("anew", "made from"), ("closed", "closed"), ("exported", "exported"),
                    ("refused", "refused"))
REPORT_SIGHT_COLUMNS = ("Server blind (min, with the hold)", "Past the timer's pass (min)",
                        "Endpoints silent for part", "Their silent minutes")
REPORT_NOT_OVER = "not over"
REPORT_NOT_BEGUN = "not begun"
REPORT_BEFORE_MADE = "before the organisation was made"
REPORT_BY_TIME = "By time"


def report_clocks(hours, days):
    return "the clocks changed: %g hours, not %d" % (hours, 24 * days)


def report_none_unseen(seen):
    """Decision 4: a row that counts nothing over a time not wholly seen - never nothing alone."""
    parts = []
    if seen["blind"]:
        parts.append("the server blind for %d min" % seen["blind"])
    if seen["past"]:
        parts.append("%d min past the timer's last pass" % seen["past"])
    if seen["silent"]:
        parts.append("%d endpoint%s silent for %d min" % (seen["silent"], "" if seen["silent"] == 1 else "s",
                                                           seen["silent_minutes"]))
    return "none kept, not seen for so long: " + ", ".join(parts)


def report_sight_said(seen):
    return ("Over the span: the server blind for %d min (each absence with its hold), %d min past the timer's last "
            "pass, %d endpoint%s silent for part of it, %d silent minutes in all." % (
                seen["blind"], seen["past"], seen["silent"], "" if seen["silent"] == 1 else "s",
                seen["silent_minutes"]))


REPORT_NO_HEARTBEAT = ("A heartbeat is not kept (D-12): an endpoint not judged silent is not shown as heard; what is "
                       "shown is what the server judged.")


def report_blind_now(count, of):
    return "Endpoints whose engine says it is blind to something, now (not of the span): %d of %d." % (count, of)


REPORT_ALARMS = "Alarms kept"
REPORT_ROW = "Row"   # A-5: a named row, or one of the console's own, kept apart
REPORT_ROW_NAMED = "named as it came"
REPORT_ROW_FIXED = "the console's own row"
REPORT_BY_RULE = "By rule"
REPORT_BY_LEVEL = "By level"
REPORT_BY_TECHNIQUE = "By technique, as declared"
REPORT_BY_PROGRAM = "By program"
REPORT_TECHNIQUES_NOTE = ("A line that declares several techniques is counted under each: this table's total may pass "
                          "the alarms'.")
REPORT_BY_ENDPOINT = "By endpoint"
REPORT_ENDPOINT = "Endpoint"
REPORT_BY_GROUP = "By the group each endpoint is in now"
REPORT_GROUP = "Group, now"
REPORT_GROUP_NOW = ("The groups are as they are now: the group an endpoint was in at the time is not kept, so an "
                    "endpoint moved since is counted under its group of now.")
REPORT_REACHES = "Reaches"
REPORT_REACHES_BY_ENDPOINT = "Reaches of a protected place, by endpoint"
REPORT_REACHES_BY_RULE = "Reaches of a protected place, by rule"
REPORT_PLACES_NOW = "Protected places by state, as each endpoint last said them"
REPORT_PLACE_STATES = {"watched": "places watched", "not protected": "places not protected"}
REPORT_ENDPOINTS_SAID = "endpoints that said"
REPORT_ENDPOINTS_UNSAID = "endpoints that never said"
REPORT_WHAT = "What"
REPORT_COUNT = "Count"
REPORT_AS_NOW = "As last said, now - not of the span."
REPORT_PLACES_SAID = ("A place is counted by its state alone: no label leaves the endpoint's own words here (T-15). A "
                      "reach is a kept line of the engine's rule of a protected place.")
REPORT_ACTS_BY_KIND = "The administrators' acts by kind"
REPORT_ACT_KIND = "Kind"
REPORT_LINES = "Lines"
REPORT_NOTICES_TITLE = "Notices to persons, as each endpoint last said them since its service began"
REPORT_NOTICES = {"made": "notices made for a person", "policy": "findings not shown, by the policy's word",
                  "nobody": "findings told to nobody: no person known"}
REPORT_NOTICES_SAID = ("The notices are the totals each endpoint last said since its service began: they are not of "
                       "this span, and an endpoint begun again counts from nought.")


def report_chain(count, problems):
    """Decision 2 (e): whether the record's chain over the span is whole."""
    if not count:
        return "The record holds no line in this span: there is no chain of it to check."
    if problems is None:   # A-2: said, never a fault
        return ("The record's chain over the span could NOT be checked whole: its lines pass what a report checks, or "
                "the store failed in the check. Its %d lines are counted; their chain is not said whole." % count)
    if not problems:
        return "The record's chain over the span - its %d lines and their link to the line before them - is whole." % (
            count)
    return "The record's chain over the span is NOT whole: %d problem%s, the first: %s" % (
        len(problems), "" if len(problems) == 1 else "s", problems[0])


# Decision 2 (e): the one fixed table of the record's own words - each kind and the words its lines begin with, first
# that fits; a line of no known form is other, never dropped. A test holds every line of the record's words to a kind.
RECORD_OTHER = "other: of no known form"
RECORD_KINDS = (
    ("signing in and out", ("signed in", "signed out", "a sign-in: ", "first run: ")),
    ("second factors", ("second factor", "a second factor could not be checked")),
    ("accounts", ("account added: ", "account's sessions ended: ", "account marked break-glass: ",   # ADR-0022
                  "account no more break-glass: ", "account unbound from its provider's subject: ",
                  "account removed: ", "own password changed: ", "a role changed by an administrator: ")),   # ADR-0024
    ("enrolment and machines", ("enrolment token ", "an enrolment token ", "the endpoint's bundle fetched",
                                "the Windows endpoint's bundle fetched", "the script of the token ",
                                "the script for Windows of the token ", "endpoint enrolled: ",
                                "endpoint's credential withdrawn: ")),
    ("groups, policies and an endpoint's group", ("group ", "policy of the group ", "endpoint ")),
    ("the output", ("the output to the collector: ", "a trial event ", "an output to a private network's address ")),
    ("the provider's operators", ("the provider's operator ", "the organisation was made by the provider's operator ",
                                  "a first administrator's code made by ", "the first administrator's code withdrawn by ",
                                  "the first administrator's code closed by ",   # ADR-0024 F-6
                                  "the provider read ")),
    ("readings: timelines, searches, cases and reports", ("opened the timeline of the endpoint ", "searched ",
                                                         "opened the case ", "opened the report ",
                                                         "took the report ", "was refused a reading: ",
                                                         "was refused a timeline, a search or a case: ")),
    ("cases", ("made the case ", "added to the case ", "noted in the case ", "closed the case ", "exported the case ",
               "was refused an export of the case ",
               "asked collection ", "the endpoint began to give collection ", "withdrew collection ",   # ADR-0021
               "ended collection ")),
    ("the organisation's own time", ("the organisation's own time set: ",)),
    ("the installation's settings", ("the installation's settings", "a trust kept let go", "ALARM: ")),
    ("reading tokens and their readings", ("made the reading token ", "ended the reading token ",   # ADR-0020
                                           "a reading token ended by its date: ", "the reading token ")),
    ("single sign-on", ("single sign-on", "a sign-in through the provider refused: ",   # ADR-0022
                        "an account bound, for good, to its subject at the provider: ",
                        "a role changed by the provider's claim: ", "no role by the provider's claim: ",
                        "a fresh sign-in at the provider")),
    ("the organisation's store at the machine", ("the organisation's store ",   # ADR-0023 decision 7, 8, E-5
                                                 "the organisation's sealed fields ")),
)
RECORD_KIND_NAMES = tuple(name for name, _beginnings in RECORD_KINDS)

READING_REPORT = "opened the report "
READING_REPORT_FILE = "took the report "
READING_REFUSED = "was refused a reading: "


def record_reading_refused(most, until):
    """A-7: the one line of an hour in which an account met the bound of the reading lines written for it."""
    return READING_REFUSED + ("%d timelines, searches, cases and reports opened were written in the record for this "
                              "account this hour, the most an hour holds; each is refused until %s" % (most, until))


def reading_refused(most, until):
    """A-7: the page's words of a reading refused at the bound of the record (T-7: a reading not recorded is worse
    than one refused)."""
    return ("Refused: %d timelines, searches, cases and reports of yours were written in the administrators' record "
            "this hour, the most it takes of one account in an hour; a reading that is not recorded is not shown. Ask "
            "again after %s (the server's clock)." % (most, until))


def record_report(kind, span, rows, said=None, file=False):
    """Decision 7: a report opened, or its file taken - who (the line's own), the kind, the span, the rows; never a
    count of it."""
    return (READING_REPORT_FILE if file else READING_REPORT) + "%s, %s: %s" % (
        REPORT_KINDS.get(kind, kind) if kind != "provider" else PROVIDER_REPORT_TITLE, span,
        said if said else "%d rows" % rows)


PROVIDER_READ = "the provider read "


def record_provider_read(operator, span):
    """Decision 6 (T-7): one line a day, of each operator, in the customer's own record."""
    return PROVIDER_READ + ("this organisation's counts, for its report across customers, by the provider's operator "
                            "%s: %s (one line a day of each operator)" % (operator, span))


READING_PROVIDER_MADE = "made the provider's report "   # A-6: an operator's readings, in the installation's record
READING_PROVIDER_TAKEN = "took the provider's report "


def provider_daily_unwritten(written, waiting):
    """ADR-0019 A-10 (G-2), B-2 (Q-6): a fault partway through the lines a reading writes in each customer's record:
    whether a customer's line of the day is written is read from that customer's own record when it is asked again."""
    return ("The store failed while the line of this reading was written in each customer's own record: %d of %d were "
            "written, and nothing of the report is shown. Ask again: each customer's own record says whether its line "
            "of today is written, and the rest are written then, before the report is shown." % (written, waiting))


def record_provider_report(span, read, others, file=False, said=None):
    return (READING_PROVIDER_TAKEN if file else READING_PROVIDER_MADE) + (
        "across customers: %s - %s" % (span, said if said else "%d customers read, each inside its own; %d more not read"
                                       % (read, others)))


def record_time_set(before, zone, week):
    """A-11: the organisation's own time set - the zone and week before and after, since the change moves where a
    day's alarms fall. before: {zone, week} as it was (UTC and Monday where none was set)."""
    return ("the organisation's own time set: the zone %s, the week beginning on %s; before it the zone %s, the week "
            "beginning on %s" % (zone, WEEKDAY_NAMES[week], before["zone"], WEEKDAY_NAMES[before["week"]]))


def record_provider_time(before, zone, week):
    return ("the provider's own time set: the zone %s, the week beginning on %s; before it the zone %s, the week "
            "beginning on %s" % (zone, WEEKDAY_NAMES[week], before["zone"], WEEKDAY_NAMES[before["week"]]))


ZONE_NOT_KNOWN = ("Refused: the zone is not one this server knows. A zone is given by its name in the common list of "
                  "zones, as Asia/Muscat or Europe/London.")
ZONE_NO_DATA = ("Refused: this server's system holds no data of time zones, so a zone other than UTC cannot be taken "
                "here (on Debian and Ubuntu that data is the package tzdata).")
WEEK_WRONG = "Refused: a week begins on one of the seven days."
SETTINGS_TIME = "The organisation's own time (ADR-0018): the zone its reports' days are cut by, and its week's first day"
SETTINGS_ZONE = "Zone (its name in the common list, as Asia/Muscat)"
SETTINGS_WEEK = "A week begins on"
SETTINGS_TIME_SET = "Set"
SETTINGS_TIME_NOW = "Its time, now"
TIME_SET = "The organisation's own time is set."


def time_said(zone, week, at, by):
    return "The zone %s; a week begins on %s%s." % (zone, WEEKDAY_NAMES[week], (
        "; set at %s by %s" % (at, by)) if at else "; as none was given (UTC and Monday)")


REPORT_CUSTOMER_UNREAD = "its counts could not be read"
REPORT_LINE_UNWRITTEN = ("its counts were read, but the line of this reading could not be written in its own record: "
                         "they are not shown (ADR-0023 C-1)")
REPORT_CUSTOMER = "Customer"
REPORT_SUFFIX = "Suffix"
PROVIDER_COLUMNS = (("Endpoints enrolled",) + tuple("Alarms kept, %s" % level for level in
                                                    ("high", "medium", "low", "info", "hole")) +
                    ("Alarms whose level was not read", "Endpoints silent for part", "Their silent minutes",
                     "Server blind (min, with the hold)", "Past the timer's pass (min)", "Gaps its agents said",
                     "Breaks of a chain", "Cases made", "Cases exported", "Administrators' acts"))
PROVIDER_TABLE = "Each customer, counts alone"
PROVIDER_REPORT_TITLE = "The provider's report across customers"
PROVIDER_REPORT_WHOSE = "the provider's, across its customers"
PROVIDER_REPORT_SAID = ("One row for each customer, counts alone: no endpoint's name, no program, no rule's words, no "
                        "line, no place, no person. Each customer is read inside its own, at most four at once; no read "
                        "joins two customers (D-2, D-10). Each making is in the installation's record, and one line a "
                        "day of each operator in the own record of each customer whose counts were read (ADR-0023 "
                        "C-1).")
def provider_read_apart(seconds_, at_once):
    """ADR-0023 decision 6: where each customer's counts were read from, and how."""
    return ("Each customer's store is its own (ADR-0023, D-10): each customer's counts are read from its own store, at "
            "most %d at once, each by a deadline of %d seconds of its own; a customer not read in that time, not served "
            "or of an older form is a row that says so, never left out and never a nought." % (at_once, seconds_))


PROVIDER_READ_APART = provider_read_apart(10, 4)   # apart.REPORT_SECONDS, apart.AT_ONCE (a test holds them equal)


def customer_not_reached(seconds_):
    return "not reached in %d s: its store did not answer within its deadline (ADR-0023 decision 6)" % seconds_


def customer_cut(seconds_, begun, what="page"):
    """K-8 q-1: a customer not read because the bound on the whole page (or report) fell - never left out (rule 4)."""
    return ("not read: the bound of %d s on the whole %s fell before its read %s (ADR-0023 K-8); nothing of it is "
            "shown - ask again" % (seconds_, what, "ended" if begun else "began"))


CUSTOMER_RUNNING = ("not read now: a read of it of this kind runs already, past its deadline or not yet ended - "
                    "one at a time (ADR-0023 C-6)")
CUSTOMER_CROWDED = ("not read now: eight reads of the installation's customers run past their deadline, and no "
                    "other is begun until one ends (ADR-0023 C-6)")
CUSTOMER_BUSY = ("its store is busy now: no connection came within its wait (ADR-0023 decision 5); nothing was read or "
                 "done - ask again")
LOG_CUSTOMER_UNREAD = "a customer's counts could not be read: a fault of the kind %s (its row says so)"
LOG_PASS_LATE = ("ALARM: %d customer(s) whose timer's pass did not end within its deadline, or failed (ADR-0023 "
                 "decision 6): each is a finding of the installation; the others were passed on time")
PROVIDER_ONE_STORE = ("Each customer's store is its own (ADR-0023, D-10): the customers' counts are read from each "
                      "one's store, one after another.")
PROVIDER_REPORT_INTRO = ("Statistics across the customers, over a day, a week, a month or a period of the provider's "
                         "own days.")
PROVIDER_SPAN = "Span"
PROVIDER_ON = "The day it holds (YYYY-MM-DD)"
PROVIDER_TIME_TITLE = "The provider's own time"
PROVIDER_TIME_SET = "The provider's own time is set."


def report_customer_seen(c):
    if not (c["blind"] or c["past"] or c["silent"]):
        return ""
    return report_none_unseen(c).replace("none kept, not seen for so long: ", "not wholly seen: ")


def report_customers_others(count, shown, at_least=False):
    """A-8: the customers past those shown, counted in the directory alone - said as at least where the count stopped
    at its bound."""
    return "%s%d more customers, not read in this report (the first %d by name are)" % (
        "at least " if at_least else "", count, shown)


FILE_REPORT = "Report"
FILE_ORGANISATION = "Organisation"
FILE_SPAN = "Span"
FILE_ZONE = "Its days"
FILE_MADE = "Made at (the server's clock, UTC)"
FILE_BY = "By"
FILE_SIGHT = "Sight"
FILE_TIMER = "The server's timer"
FILE_SAID = "Said"
FILE_CELLS = "Cells"


def file_zone(zone, week):
    return ("cut by the zone %s, the week beginning on %s; what is kept, and every time of this file but its days, is "
            "in the server's one time, UTC" % (zone, WEEKDAY_NAMES[week]))


def file_cells(marked, replaced, mark):
    return ("every cell is text; %d cell%s that would begin a formula %s given a leading %s; %d control or reordering "
            "character%s replaced by U+FFFD" % (marked, "" if marked == 1 else "s", "was" if marked == 1 else "were",
                                                mark, replaced, "" if replaced == 1 else "s"))
REPORT_TABLE_NONE = "No row: none of it is kept in the span - read it beside the sight of its time, above."


# --- ADR-0020 (P7.1): a program reads the console: reading tokens, and the reading API -----------------------------

# decision 13: the one form of error - {"error": WORD, "say": WORDS} - each word with its status and its words, fixed
READ_ERRORS = {
    "value": (400, "A key of the body is not known, or a value does not fit its field: refused, and not said back."),
    "query": (400, "The reading API takes nothing in an address's query: a token travels in the Authorization header "
                   "and a filter in the body. Refused, and not said back."),
    "seal": (400, "The next page's seal is not good here: of another token or organisation, past its hour, of another "
                  "query, or made before the console's last start. Ask the list again from its first page."),
    "too wide": (400, "The span is past what one answer counts: narrow it."),
    "token": (401, "Refused: no reading token that is good was given."),
    "kind": (403, "This token is not given this kind."),
    "origin": (403, "Refused: a request that carries an Origin header is not taken. No page of a browser reads this "
                    "API."),
    "not held": (404, "Not held."),
    "address": (404, "No address of the reading API: refused, and not said back."),
    "method": (405, "Not a method this address takes."),
    "slow": (408, "The body did not come whole within ten seconds: refused, and nothing was read."),   # A-4
    "too large": (413, "The body is past 64 KiB: refused."),
    "wait": (429, "Past a bound on asking: nothing was read. Ask again after the seconds Retry-After says."),
    "busy": (503, "The server is busy: nothing was read. Ask again after the seconds Retry-After says."),
    "unrecorded": (503, "The reading could not be written in the administrators' record, and a reading that is not "
                        "recorded is not given: nothing was read. Ask again later."),
    "failed": (500, "The store failed: nothing was read."),
}

# decision 12: what was not read, not seen or declared none, and a blind time - values of their own, never null,
# nought or empty
READ_NOT_READ = "not read from the line"
READ_NOT_WRITTEN = "not written: what was read of this line is not held"
READ_DECLARED_NONE = "declared none"
READ_NO_ENDPOINT = "of no endpoint"
READ_NEVER_HEARD = "never heard"
READ_NONE = "none"
READ_NOT_BLIND = "not a blind time"
READ_NO_ALARM = "no alarm"
READ_ALARM = "alarm"
READ_BROKEN = "broken"
READ_WHOLE = "whole"
READ_NOT_KEPT = "not kept: begun before the server kept it"
READ_JUDGED = "judged through all of it: no blind time and no time past the timer's last pass"
READ_NOT_WHOLLY_SEEN = "not wholly seen: read the timer's word and the blind times beside it"
READ_TIMER_PASSED = "the server's timer judged through the span"
READ_NOT_EVENT = "not an event"


def read_blind_bounded(most):
    return "the blind times met their bound: the newest %d are given" % most
READ_TIMER_NEVER = "not seen: the server's timer has not finished a pass of this organisation yet"
READ_GROUP_NOT_KEPT = "a group not kept"
READ_NOT_BOUNDED = "not bounded: every row of the span was read"
READ_SILENT_OPEN = "silent from its time, and not heard again in the span"
READ_SILENT_UNKNOWN = "silent from its time; whether it was heard again in the span is not known: the server's own " \
                      "findings met their bound"
READ_PLACE_SUMMARY = "a protected place was reached: its label is not given to a reading token (T-15)"
READ_SAYS_NONE = "says it sees all it is asked to"
READ_POLICY_STATES = {"held": "held", "behind": "behind", "refused": "refused", "none": "takes none", "lost": "lost",
                      "not_policy": "rules not the policy's"}   # ADR-0029 AR-4: as the server's own finding of it


def read_timer_past(passed):
    return "not seen past %s: the server's timer's last whole pass of this organisation" % passed


def read_bounded(read, reached):
    """Decision 11: a list that met its bound says so and how far it read."""
    return "met its bound: %d rows were read, back to %s (the server's clock); narrow the span to read the rest" % (
        read, reached)


def read_timeline_more(page):
    return "more rows than a page of %d: the rest are on the next page" % page


def read_who(name):
    """Decision 16: who a reading's line of the record names - the token, never a person."""
    return "the reading token %s" % name


READ_SERVER = "the server's timer"


def record_read_made(name, id, ends, kinds, quiet):
    """Decision 1: a token made - its name, its id, its end, what it may read, its longest quiet; never the token."""
    return "made the reading token %s (id %s): it ends %s, reads %s; %s" % (
        name, id, ends, ", ".join(kinds), read_quiet_said(quiet))


def read_hours_said(hours):
    """A-6: the counts of a token's hours not yet in the record, each by its hour."""
    if not hours:
        return "no hour of its reading waits to be said"
    return "; ".join("in the hour from %s it was asked %d times, gave %d rows and refused %d" % (
        h["hour"], h["requests"], h["rows"], h["refusals"]) for h in hours)


def record_read_ended(name, id, hours):
    """Decision 5, A-6: a token ended by a person, with its hours not yet said - the hour now among them."""
    return "ended the reading token %s (id %s): %s" % (name, id, read_hours_said(hours))


def record_read_by_date(name, id, ends, hours):
    return "a reading token ended by its date: %s (id %s), at %s: %s" % (name, id, ends, read_hours_said(hours))


def record_read_hour(name, id, kind, hours):
    """Decision 16, A-6: one line a token an hour, before the hour's first answer - the kind first read, and the counts
    of its hours over and not yet said; never the rows, never the words searched for."""
    return "the reading token %s (id %s) reads in this hour, first %s; %s" % (name, id, kind, read_hours_said(hours))


def record_read_hours(name, id, hours):
    """A-6: the timer's line of a token's hours over and not yet said - a reader that stopped has its last hour too."""
    return "the reading token %s (id %s) read: %s" % (name, id, read_hours_said(hours))


def read_quiet_said(quiet):
    """Decision 15: the token's longest quiet, or the stated choice."""
    if quiet is None:
        return "no reader is expected at set times (the stated choice)"
    return "reads at least every %d hours" % quiet


def read_failed_detail(name, id, most):
    """Decision 15: the finding of failures - never the secret, never an address."""
    return ("a reading token of this organisation was tried with a secret not right more than %d times in an hour: %s "
            "(id %s)" % (most, name, id))


def read_quiet_detail(name, since, hours):
    """Decision 15 (rule 4): the reader stopped reading."""
    return ("the reader of the token %s stopped reading: it reads at least every %d hours, and read nothing since %s"
            % (name, hours, since))


FINDING_KINDS["reading token tried"] = "a reading token tried with a secret not right"
FINDING_KINDS["collection answer to no request"] = "a part of a collection that answered no request held"   # ADR-0021
FINDING_KINDS["reader stopped reading"] = "a reader stopped reading"
LOG_READ_FAULT = "the reading API: a fault of the kind %s; its detail is not logged"
LOG_READ_UNRECORDED = "the reading API: a reading's line of the record could not be written (%s): refused"
LOG_READ_FAILED = "the reading API: a failure could not be counted in the store (%s)"
LOG_READ_DUE = "the timer: the reading tokens' ends and quiets: a fault of the kind %s"

# decision 18: the page in Settings
SETTINGS_READ = "Reading tokens: a program reads the console"
SETTINGS_READ_INTRO = ("A reading token lets a program of the organisation - a SIEM's puller, a script, a "
                       "ticketing system - read the console by the API under /api/read/v1/ (README says each"
                       " kind, its fields, its filters, its errors and its bounds). It reads, and does "
                       "nothing else; it never opens a page; it is of this organisation alone. Making one "
                       "asks that you confirm it is you, as its form says. Every making, every end and one "
                       "line an hour of each token's readings are written in the record.")
SETTINGS_READ_NOT_YOURS = "Its administrators make and end them; you read them."
SETTINGS_READ_NO_OPERATOR = ("The provider's operators make none, here or in any customer: a token would be a lasting "
                             "door that no entry opened.")
READ_FORM_NAME = "Its name (plain letters, digits, space, dot, hyphen, underline; 1 to 64)"
READ_FORM_DAYS = "It ends after this many days"
READ_FORM_KINDS = "What it may read"
READ_FORM_QUIET = "It reads at least every this many hours"
READ_FORM_UNSET = "Or: no reader is expected at set times (said here ever after)"
READ_FORM_MAKE = "Make the token"
READ_FORM_END = "End it now"
READ_SHOWN_ONCE = ("The token, shown this once and never again - keep it now where the program will read it. A token lost "
                   "is ended and made anew:")
READ_MADE = "Made. It is shown below this once."
READ_ENDED_NOW = "Ended: it reads nothing from now on."
READ_NAME_WRONG = "Refused: a name of plain characters, 1 to 64, is asked."
READ_DAYS_WRONG = "Refused: it ends after 1 to 366 days."
READ_KINDS_WRONG = "Refused: choose at least one kind it may read."
READ_QUIET_WRONG = ("Refused: say how often its reader reads at least (1 to 8784 hours), or choose that no reader is "
                    "expected at set times - one of them (rule 4: a reader that stops is said).")
READ_TOO_MANY = "Refused: the organisation holds 20 live reading tokens, the most; end one first."
READ_NAME_HELD = "Refused: a live reading token of the organisation holds that name."
READ_NOT_HELD = "No such token that is not ended."
READ_OPERATOR_REFUSED = "Refused: the provider's operators make no reading token."
READ_COLUMNS = ("Name", "Id", "Made by", "Made", "Ends", "Reads", "Its reader", "Last used", "Its last hour",
                "Failures this hour", "State")
READ_NONE_HELD = "No reading token is live, or ended in the last 90 days."
READ_STATES = {"live": "LIVE", "ended": "ENDED", "past": "PAST ITS END", "copy": "ENDED BY A COPY",
               "date": "ENDED BY ITS DATE"}
READ_UNUSED = "not used for 30 days"
READ_NEVER_USED = "never used"


def read_hour_said(hour):
    if hour is None:
        return "no reading yet"
    return "from %s: %d asked, %d rows, %d refused" % (hour["hour"], hour["requests"], hour["rows"], hour["refusals"])


# ADR-0020 A-8: a value not held, by its field's own word - listed here and in README; an empty list says none itself
READ_UNSAID = {
    "next": "no next page: the list is whole",
    "closed": "not closed",
    "closer": "not closed",
    "held": "it said no policy it holds",
    "engine": "its engine's version not said",
    "jump": "no jump of its clock among the rows judged",
    "heard": "not a silence: no time last heard",
    "silent_as_it_began": "not silent as the span began",
    "others": "no other rows",
    "note": "no note",
    "refused": "not refused",
    "timer": "the server's timer judged through the span",
    "jumps_not_judged": "every run's last time on this page is carried by its seal: none let go",   # ADR-0020 B-2
    "proof": "not yet judged: the collection is in hand",   # ADR-0021 A-3
    "alarms_unchecked": "not yet looked at: the collection is in hand",   # ADR-0022 A-17
}


def read_jumps_dropped(count, most):
    """ADR-0020 B-2 (Q-3): runs the timeline's seal let go past its bound - a jump across the page's edge is not judged
    for them."""
    return ("%d run(s) let go by the seal's bound of %d runs: a jump of their clock across this page's edge is NOT "
            "judged for them" % (count, most))


def read_jump_after(held):
    """A-9: a clock's jump across a page's edge - the next line of its run, on the page before, runs back from this
    one (its time there)."""
    return "the next line of its run, on the page before, runs back to %s: the endpoint's clock jumped" % held


def read_more_tokens(shown):
    """A-9 (F-10): the Settings page lists at most so many tokens."""
    return "More tokens are held than the %d listed here (live, or ended in the last 90 days)." % shown


# ADR-0021 (P8.1): the collection on request. Decision 13: the fixed words of what was not given, each a value of its
# own, never empty and never "nothing happened"; decision 7: a proof's three words; decision 8: what it does not prove
COLLECT_BOUND_SAID = {"lines": "the collection's lines", "bytes": "the collection's bytes of lines",
                      "digests": "the digests after the lines", "case": "the case's bytes (kept and collected lines "
                      "together)", "part": "a part's bytes: a line longer than a part"}
COLLECT_PROOF = {"proved": "proved - these are the lines the server counted at these places",
                 "does not agree": "does not agree - these are not the lines the server counted at these places",
                 "not proved": "not proved - no mark or snapshot was reached within the bound of digests, or the "
                               "lines were not given whole"}
COLLECT_RESIDUAL = (
    "A proof says the lines are those the endpoint sent when they were counted - not that they are true.",
    "An endpoint held by the one investigated, when the lines were written, gives a rightly chained record of what it "
    "liked (T-5).",
    "One held at the collection can refuse, say the file gone, or give lines not yet counted that prove nothing - each "
    "said as such, never agreed.",
    "A server that is taken can write any mark (T-9). The proof rests on SHA-256 and on a store not changed.")
COLLECT_ABOUT = (
    "A collection is the lines of the engine's events file one endpoint gave, over one span, for this case: the "
    "endpoint's word, exactly as given.",
    "Collected lines may hold paths that name people, and secrets the engine did not mask (O-7): nothing is masked.",
    "The console folds from the value before through the lines and the digests after; equal to the server's value at "
    "the mark: proved; not equal: does not agree; no mark or snapshot within the bound of digests: not proved.",
    "Lines not counted when asked are given after the others and never proved.") + COLLECT_RESIDUAL
COLLECT_STATE_SAID = {"waiting": "waiting: asked, not yet begun", "being given": "being given",
                      "given whole": "given whole", "given in part": "given in part", "not given": "not given"}
COLLECT_NOT_TAKING = "the endpoint's agent does not take collections"
COLLECT_PERSON_TOLD = ("The person at the machine is told, before a line leaves: that the organisation collected this "
                       "machine's watcher's lines, for which span, when asked and how many lines were given - for 30 "
                       "days, whatever the policy shows; never the case, the reason or who asked.")
COLLECT_ASK_SAID = ("Ask the endpoint for the lines of its engine's file over one span (at most 24 hours, ending no later "
                    "than now, beginning no earlier than 30 days ago), for this case: an administrator's guarded act. "
                    "The reason (8 to 500 characters) is kept as a note of the case; the record keeps its SHA-256 and "
                    "length.")
COLLECT_ASKED_DONE = "Asked: the collection waits for the endpoint's next beat."
COLLECT_ASKED_ENDED = "Asked and ended at once: see its words below."
COLLECT_WITHDRAWN_DONE = "Withdrawn."
COLLECT_ENDED_ALREADY = "That collection has ended: nothing was withdrawn."
COLLECT_NOT_HELD = "No such collection of this case."
COLLECT_SPAN_WRONG = ("Refused: the span is its start and its end, each in the one written form of UTC (as "
                      "2026-11-28T10:00:00.000Z) or with its own offset (as 2026-11-28T14:00:00+04:00), at most 24 "
                      "hours long, ending no later than now and beginning no earlier than 30 days ago; nothing was "
                      "asked.")
COLLECT_REASON_WRONG = ("Refused: the reason is 8 to 500 characters, no control but a tab and a line's end, nothing that "
                        "reorders what is read; nothing was asked.")
COLLECT_ENDPOINT_WRONG = "Refused: no endpoint of that name in the organisation; nothing was asked."
COLLECT_LINES_TITLE = "Collected lines"
COLLECT_LINES_SAID = ("The endpoint's word, exactly as given, shown as text: never followed or rendered. They may hold "
                      "paths that name people and secrets the engine did not mask.")
COLLECT_TITLE = "Collections"
COLLECT_SPAN = "Span (server's time)"
COLLECT_COUNTS = "Lines given / not counted when asked / bytes / digests after"
COLLECT_PROOF_TITLE = "Proof"
COLLECT_IN_HAND = "not yet judged: the collection is in hand"
COLLECT_WITHDRAW_DO = "Withdraw this collection"
COLLECT_PLACE = "Place"
COLLECT_TIME = "Engine's time"
COLLECT_KIND = "Kind"
COLLECT_COUNTED = "Counted when asked"
COLLECT_LINE = "The line, as text"
COLLECT_NOT_READ = "not read"
COLLECT_WAS_COUNTED = "counted"
COLLECT_NOT_COUNTED = "not counted when asked: never proved"
COLLECT_ASK = "Collect from an endpoint"
COLLECT_SINCE = "From"
COLLECT_UNTIL = "To"
COLLECT_REASON = "Reason"
COLLECT_ASK_DO = "Ask the endpoint"
COLLECT_NONE_YET = "No collection."


def collect_bound(what, most):
    """Decision 5: an asking past a bound, refused whole, in words that name it."""
    return "Refused: past the bound of %s (%d); nothing was asked." % (what, most)


def collect_said(entry):
    """Decision 13: one word of what was not given, from the store's value of it - fixed words, its numbers and times
    alone (never a line's bytes)."""
    word = entry.get("word")
    if word == "older":
        return "the span begins before the file's first line (its first line's time: %s)" % entry.get("first")
    if word == "gaps":
        return "a gap inside the span: %d of the server's own gap findings of this endpoint fall in it" % entry["count"]
    if word == "holes":
        return "a gap inside the span: %d of the engine's holes are among the lines" % entry["count"]
    if word == "silence":
        return ("a silence inside the span: no engine heartbeat for longer than two of its beats, %d time(s); the "
                "first from %s to %s" % (entry["count"], entry["from"], entry["to"]))
    if word == "prev":
        return "%d line(s) whose prev does not follow the line before it of its run" % entry["count"]
    if word == "cut":
        return "cut at a bound: %s" % COLLECT_BOUND_SAID.get(entry.get("bound"), "not named")
    if word == "backlog":
        return "%d line(s) not counted when asked: given after the others, never proved" % entry["count"]
    if word == "file":
        return "the file not there or not readable: %s" % entry.get("how")
    if word == "refused":
        return "refused by the agent: %s" % entry.get("refused")
    if word == "fault":   # ADR-0023 C-12
        return "the agent's own work failed (a fault of the kind %s): the collection ended there" % entry.get("kind")
    if word == "empty":
        return "no line in the span, and these were seen around it: the line before at %s, the line after at %s" % (
            entry.get("before") or "none", entry.get("after") or "none")
    if word in ("alarm missing",):
        return "%d alarm line(s) the server holds of these places are not among the lines given" % entry["count"]
    if word == "places":   # A-2
        return ("given in part: of the places asked, %d given as digests alone and %d not given" % (
            entry["digests"], entry["not_given"]))
    if word == "long":   # A-5
        return "%d line(s) too long to read, the first at place %d: passed over and counted" % (
            entry["count"], entry["place"])
    if word == "alarms unchecked":   # A-4
        return "the alarm lines the server holds of these places were NOT checked: %s" % "; ".join(
            COLLECT_UNCHECKED.get(why, "not said") for why in entry.get("why") or ["bound"])
    return COLLECT_FIXED[word]


COLLECT_UNCHECKED = {"places": "places of the span were given as digests alone or not given",
                     "cut": "the lines were cut at a bound",
                     "before places": "lines of this run were kept before the server kept their places",
                     "no lines": "no line was given", "bound": "more than the bound",
                     "clock": "the endpoint's clock chose the places: alarm lines of the span outside them were not "
                              "looked for",   # ADR-0022 A-20 (G-5)
                     "stopped": "the collection was stopped before its end was judged"}


def collect_unchecked(why):
    """ADR-0022 A-17: the word beside a collection's proof - its alarm lines not checked, and why - or None."""
    if why is None:
        return None
    return "the alarm lines the server holds of these places were NOT checked: %s" % "; ".join(
        COLLECT_UNCHECKED.get(w, "not said") for w in why)


COLLECT_FIXED = {
    "fold": "a fold that does not agree: these are not the lines the server counted at these places",
    "clock": "chosen by the endpoint's clock: no mark of the server reaches the span's start",
    "run": "the run asked is not the run the agent reads now",
    "withdrawn": "withdrawn",
    "closed": "the case closed",
    "unanswered": "not answered by its end",
    "not taking": COLLECT_NOT_TAKING,
    "no run": "the endpoint has sent no line of the engine's file: there is no run to collect from",
    "digests": "not proved: no mark or snapshot within the bound of digests, or the lines not given whole",
    "copy": "ended by a copy of the store, not answered",
    "before": "the value before does not agree with the server's mark at the first place given",   # A-2
    "nothing": "ended by the endpoint giving nothing and saying nothing",   # A-9
    "stopped taking": "the endpoint stopped taking collections: not one beat said it for 24 hours"}   # A-12


def record_collection(kind, name, row):
    """Decision 4: a collection's line of the record - who (the line's own), the case, the endpoint, the span, the
    bounds and the reason's SHA-256 and length at the asking; counts and digests at its answer and its end - never a
    line's content, never the reason's text."""
    head = "collection %d of the case %d (%s), of the endpoint %s, over %s to %s" % (
        row["number"], row["case_number"], name, row["endpoint"], row["since"], row["until"])
    if kind == "collection asked":
        return ("asked %s; within %d lines, %d bytes of lines, %d digests after; the reason's SHA-256 %s, %d "
                "characters (its text the case's note %d)" % (head, row["bounds"]["lines"], row["bounds"]["bytes"],
                                                              row["bounds"]["digests"], row["reason_digest"],
                                                              row["reason_size"], row.get("note", 0)))
    if kind == "collection answered":
        return "the endpoint began to give %s" % head
    return "%s %s: %s; %d lines, %d bytes, %d not counted when asked, %d digests after; the fold %s; its proof: %s" % (
        "withdrew" if kind == "collection withdrawn" else "ended", head, row["state"], row["lines"], row["size"],
        row["backlog_lines"], row["digests"], row["fold"] or "none", row["proof"] or "none")


# --- ADR-0022: single sign-on by OpenID Connect ----------------------------------------------------------------------

TITLES["sign-in-local"] = "Sign in by password"
TITLES["sign-in-lead"] = "Sign in"
TITLES["sign-in-back"] = "Sign in"
TITLES["sign-in-refused"] = "Sign in"
CONTINUE = "Continue"
SIGN_IN_NAME_FIRST = "Your name, as name@suffix: the console tells you next how you sign in"
SIGN_IN_NAME_FIRST_PLAIN = "Your name: the console tells you next how you sign in"
SIGN_IN_LOCAL_SAYS = ("Sign in by your password and, where it is on, your code. Where your organisation signs in "
                      "through its own sign-in service, only its break-glass administrators sign in here.")
SIGN_IN_LEAD = ("Your organisation signs in through its own provider. You are taken there now; if nothing happens, "
                "follow the link.")
SIGN_IN_LEAD_LINK = "Go to your organisation's sign-in"
SIGN_IN_LEAD_ADDRESS = "Its address:"
SIGN_IN_BACK = "Your organisation's sign-in vouched for you. Go on to the console."
SIGN_IN_BACK_LINK = "Go on"
SIGN_IN_BY_PASSWORD = "Sign in by password instead (break-glass administrators)"
SSO_ROAD_REFUSED = "That sign-in could not be completed. Begin again from the sign-in page."
SSO_NO_ROLE = ("Your organisation's sign-in vouched for you; this console gives you no role here; ask its "
               "administrator.")
SSO_STORE_FAILED = ("Your organisation's sign-in vouched for you, but this console's store failed before the act could "
                    "be let through. Try the act again; where it fails again, tell your administrator.")
SSO_STORE_NOT_KNOWN = ("Your organisation's sign-in vouched for you, but this console's store failed as it was "
                       "written, and it is not known what of it was taken: your role here may have changed - or, "
                       "where your organisation gives you none for this console, your sessions here may have been "
                       "ended. Your page and the record show it. Try the act again; where the console asks you to sign "
                       "in, your sessions were ended.")   # both: ADR-0024 D-8; the sessions: E-7
SSO_FRESH_STORE_FAILED = ("This console's store failed before your organisation's sign-in was judged here: the act was "
                          "not let through, and nothing of your account was changed. Try the act again; where it fails "
                          "again, tell your administrator.")   # ADR-0024 E-5
SSO_NO_ACCOUNT = ("Your organisation's sign-in vouched for you; this console holds no account for you; ask its "
                  "administrator.")
SSO_KEYS_WAIT = ("Your organisation's sign-in sent a token signed by a key the console does not hold yet, and it "
                 "fetched the provider's keys a short while ago; try again in five minutes.")
SSO_NOT_REACHED = "The console could not reach your organisation's sign-in to complete it; try again later."
SSO_PROVIDER_SAID = {
    "access_denied": "your organisation's sign-in refused it",
    "login_required": "your organisation's sign-in asks you to sign in there first",
    "interaction_required": "your organisation's sign-in asks something of you first",
    "consent_required": "your organisation's sign-in asks your consent first",
    "account_selection_required": "your organisation's sign-in asks you to choose an account",
    "temporarily_unavailable": "your organisation's sign-in is not available now",
    "server_error": "your organisation's sign-in failed on its side",
    "invalid_request": "your organisation's sign-in found the request not right",
    "unauthorized_client": "your organisation's sign-in does not let this console ask",
    "invalid_scope": "your organisation's sign-in did not take the scopes asked",
    "unsupported_response_type": "your organisation's sign-in does not offer the code flow",
    "other": "your organisation's sign-in answered with an error"}


def sso_provider_said(word):
    """Decision 6: the provider's error by its code alone, in the console's fixed words; never its description."""
    return "The sign-in did not complete: %s." % SSO_PROVIDER_SAID[word]


SIGN_OUT_SAYS = ("Signed out of the console. Where you came by your organisation's sign-in, you are still signed in "
                 "there: signing out of the console does not sign you out of your provider.")
SSO_FRESH_SAYS = ("You came by your organisation's sign-in: an act that asks your password asks instead that you "
                  "sign in at your provider again first. Confirm first, then do the act within five minutes; what you "
                  "typed is not carried across the provider.")
SSO_FRESH_DONE = "Confirmed at your organisation's sign-in: the act may be done once within five minutes."
SSO_FRESH_NEEDED = ("This act asks that you confirm at your organisation's sign-in first (the link above), then do it "
                    "within five minutes; nothing was changed.")
SSO_FRESH_OLD = ("Your organisation's sign-in did not ask you to sign in again (it sent no time of sign-in, or an "
                 "older one): the act is refused; a break-glass administrator can do it.")
SSO_ISSUER_WRONG = "The issuer: an https address with no query, user or fragment."
SSO_CLIENT_WRONG = "The client id: printable characters, no space, at most 200."
SSO_SECRET_WRONG = "The client secret: printable characters, no space, 8 to 256 (it is never shown back)."
SSO_CLAIM_WRONG = "A claim: a name, or a path of at most three plain parts joined by dots."
SSO_SCOPE_WRONG = "The scope more: one word of plain characters, not openid, profile, email or offline_access."
SSO_ROLES_WRONG = ("The role table: one row a line - the role (administrator, analyst or auditor), a space, then the "
                   "value, each value once, at most 100 rows.")
SSO_ADDRESS_WRONG = "an address that is not https, or not of plain characters"
SSO_FOUND_ISSUER = "The discovery document's issuer is not the issuer set, byte for byte: refused."
SSO_FOUND_ALGORITHMS = "The provider offers neither RS256 nor ES256 for its ID tokens: refused."
SSO_FOUND_PKCE = "The provider does not offer PKCE with S256: refused."
SSO_FOUND_AUTH = "The provider offers neither client_secret_basic nor client_secret_post: refused."


def sso_found_missing(name):
    return "The discovery document names no %s: refused." % name


def sso_found_wrong(name):
    return "The discovery document's %s is not an https address of plain characters: refused." % name


SSO_CALL_SAID = {"no connection": "no connection", "TLS not trusted": "TLS not trusted", "timed out": "timed out",
                 "not JSON": "not JSON", "too large": "too large", "refused by status": "refused by status",
                 "address refused": "the address refused", "busy": "too many calls at once; try again"}


def sso_call_failed(kind, status=None, said=None):
    """Decision 7: a call of the road failed - its kind from the fixed list, the status number with it; an address
    refused by the rule's own words."""
    text = SSO_CALL_SAID[kind]
    if status is not None:
        text += " (%d)" % status
    if said:
        text += ": " + said
    return "The call to the provider failed: %s." % text


FINDING_KINDS["sign-in provider changed"] = "the organisation's sign-in provider: turned on, or changed"   # ADR-0022
FINDING_KINDS["sign-in provider silent"] = ("the organisation's sign-in provider did not answer the daily fetch, in a "
                                            "row")   # ADR-0022 B-2 (Q-9): a silence, never a change
FINDING_KINDS["signed in without the provider"] = "a break-glass sign-in while single sign-on is on"
FINDING_KINDS["provider's sign-in refused"] = "a sign-in by the organisation's provider refused, as an alarm"


SIGN_OUT_NOTE = ("Signing out of the console does not sign you out of your organisation's own sign-in, where you came "
                 "by it: sign out there too.")
SIGN_IN_AGAIN = "Back to the sign-in page"
SSO_WHO = "the organisation's sign-in"   # who a record line of the road says, before an account is known
SSO_TITLE = "Single sign-on"
SSO_INTRO = ("Your organisation's own OpenID Connect provider, so that its people sign in through it (the code flow "
             "with PKCE; the console a confidential client). An account is made first on the Accounts page, marked "
             "to come by the provider; while it is on, only break-glass administrators sign in by password. Each "
             "change is a guarded act and a line of the record; turning it on and a change of its issuer are also a "
             "finding with an alarm, which leaves by the output.")
SSO_NOT_MEASURED = ("Not measured: no real provider (Microsoft Entra ID, Okta, Keycloak, Google, AD FS, Auth0 or any "
                    "other) and no real browser has been measured with this console; what was measured is a stand-in "
                    "provider of the tests' own on the loopback. Most likely to differ: the shape of the groups claim, "
                    "whether a fresh sign-in is honoured, when keys turn over, clock skew, whether iss is sent back, "
                    "and trailing slashes in an issuer.")
SSO_STATE = "Single sign-on"
SSO_ISSUER = "Issuer"
SSO_CLIENT = "Client id"
SSO_SECRET = "Client secret (asked again at a change of the issuer, the trust or an address; never shown)"
SSO_SECRET_AT = "Client secret set"
SSO_AUTHORIZATION = "Authorization address"
SSO_TOKEN = "Token address"
SSO_KEYS = "Keys address"
SSO_CLAIMS = "Claims and scopes"
SSO_ROLES = "Role table"
SSO_ROLES_NONE = "none: every account keeps the role its administrator gave it"
SSO_CONFIRMED = "Addresses confirmed"
SSO_NOT_CONFIRMED = "not yet (to be confirmed anew)"
SSO_DIFFERS = "The provider's addresses changed"
SSO_BREAK_GLASS = "Break-glass administrators"
SSO_TRUST = "Trust (empty: the system's store; or your authority's certificates, PEM)"
SSO_NAME_CLAIM = "The claim that names a person"
SSO_GROUP_CLAIM = "The claim that carries roles (empty: none)"
SSO_SCOPES = "Scopes"
SSO_SCOPE_MORE = "one more"
SSO_ENABLED = "On"
SSO_DISCOVER = "Fetch the provider's addresses"
SSO_SET = "Set single sign-on"
SSO_ROLES_TABLE = "Role table: one row a line - the role, a space, the value (compared exactly)"
SSO_ROLES_SET = "Set the role table"
SSO_FOUND_SAYS = ("The provider's discovery document names these addresses. Read them; Set below, with the client "
                  "secret, keeps them as confirmed by you - the document itself is not kept.")
SSO_PRIVATE_ALLOWED = "Its sign-in provider at a private network's address"
SSO_NO_KEY = ("The console was started without the server's key (raqib2 server run --factor-key FILE): the client "
              "secret cannot be sealed, so single sign-on cannot be set here.")
SSO_NO_ORIGIN = ("The console has no https address of its own (--origin, or the installation's address): the "
                 "provider's return could not be named, so single sign-on cannot be turned on here.")
SSO_SECRET_AGAIN = ("Enter the client secret again: a change of the issuer, the trust or an address the console "
                    "calls sends the secret only where it was entered for; nothing was changed.")
SSO_BREAK_GLASS_NEEDED = ("Single sign-on is on only with at least one break-glass administrator (a password and a "
                          "confirmed second factor, marked on the Accounts page); nothing was changed.")
SSO_DISCOVER_FIRST = ("Fetch the provider's addresses first, read them, then Set with them: nothing was changed.")
SSO_CONFIRM_STALE = ("The addresses shown are older than fifteen minutes, or were set already: fetch them again; "
                     "nothing was changed.")
SSO_FETCHES_SPENT = "Ten fetches of the provider's addresses an hour: try again later; nothing was fetched."
SSO_OFF_BY_GLASS = ("While single sign-on is on, it is turned off, and its issuer changed, by a break-glass "
                    "administrator in a session made at the password page since it was turned on - never by a person "
                    "who came by the provider, a session opened before, or an entered operator; nothing was changed.")
SSO_SET_DONE = "Single sign-on is set, and the act is in the record."
SSO_ROLES_DONE = "The role table is set, and the act is in the record."
SSO_PRIVATE_SET = "The setting of a private network's address for the sign-in provider is made, in both records."
SSO_SECRET_NEEDED = "Single sign-on is first set with its client secret; nothing was changed."


def sso_claims(name_claim, group_claim, scopes):
    return "a person named by %s; roles from %s; scopes %s" % (name_claim, group_claim or "no claim", scopes)


def sso_found_record(issuer, found):
    return ("single sign-on: the discovery document of %s fetched; it names the authorization address %s, the token "
            "address %s and the keys address %s" % (issuer, found["authorization"], found["token"], found["keys"]))


def sso_fetch_failed_record(issuer, said):
    return "single sign-on: the discovery document of %s not taken: %s" % (issuer, said)


def record_sso(changes):
    """Decision 2: a change of the setting, one line of the record - never the secret."""
    return "single sign-on set: " + "; ".join(changes)


LOG_RETURN_FAULT = "the sign-in provider's return: a fault of the kind %s; its detail is not logged; the one answer given"


def sso_alarm(changes, issuer):
    """Decision 2, Amendment A-13: every change that can change who gets in - the finding's words (T-7)."""
    said = []
    if changes.get("off"):   # ADR-0023 A-21 (G-2): turned off - every local password works again
        said.append("single sign-on turned off, its issuer %s: every local password signs in again" % issuer)
    if changes["on"]:
        said.append("single sign-on turned on, its issuer %s" % issuer)
    if changes["issuer"] is not None:
        said.append("the sign-in provider's issuer changed from %s to %s" % (changes["issuer"], issuer))
    if changes["changed"]:
        said.append("changed: %s" % ", ".join(changes["changed"]))
    added, changed, removed = changes["roles"]
    for word, values in (("added", added), ("changed", changed), ("taken out", removed)):
        if values:
            said.append("rows of the role table %s: %s" % (word, ", ".join(values)))
    return "single sign-on, a change of who gets in: " + "; ".join(said)


def sso_differs(changes):
    """Decision 4: what the timer's daily fetch found changed, not taken."""
    return ("the provider's discovery document names other addresses than those confirmed (%s): not taken; the "
            "confirmed ones serve on until an administrator confirms anew, with the secret" % "; ".join(changes))


SSO_REFUSED_SAID = {"form": "the token's form", "algorithm": "the token's algorithm", "header": "the token's header",
                    "key id": "the token names no key", "key unknown": "the token's key is not held",
                    "key": "the provider's key", "signature": "the token's signature", "issuer": "the token's issuer",
                    "audience": "the token's audience", "party": "the token's authorized party",
                    "expired": "the token ended", "not yet": "the token not yet good",
                    "issued": "the token's time of issue", "nonce": "the token's nonce", "subject": "the token's sub",
                    "auth time": "the token's time of sign-in", "state": "the return's state",
                    "iss": "the return's iss", "code": "the return's code", "no account": "no account for that name",
                    "no role": "no role matched", "moved": "the roles claim sent elsewhere",
                    "bound elsewhere": "the name of an account bound to another sub",
                    "fresh": "a fresh sign-in not honoured", "unsealed": "the secret not opened by the server's key",
                    "not reached": "the provider not reached", "provider error": "the provider's error",   # A-15
                    "email not verified": "the name claim email not vouched for (email_verified)",   # A-8
                    "bound at once": "two first sign-ins of one name at once"}   # A-9


def record_sso_refused(kind, detail=None):
    """Decision 9: a refusal of the road, by its kind - never the token, the code, the state or a description."""
    return "a sign-in through the provider refused: %s%s" % (SSO_REFUSED_SAID[kind], ": " + detail if detail else "")


def record_sso_signed_in(provider_name):
    return "signed in through the provider, as %s" % provider_name


def record_sso_bound(name, iss):
    return "an account bound, for good, to its subject at the provider: %s, at %s" % (name, iss)


def record_role_changed(name, before, role):
    return "a role changed by the provider's claim: %s, %s to %s" % (name, before, role)


def record_no_role(name, moved):
    return "no role by the provider's claim: %s - the provider vouched for it and %s; its sessions ended" % (
        name, "the roles claim was sent elsewhere" if moved else "no row of the role table matched")


def sso_local_alarm(name):
    return ("a sign-in: the break-glass administrator %s gave its password while single sign-on is on (its code is "
            "asked next)" % name)



def sso_bound_elsewhere(name):
    return ("a sign-in through the provider named the account %s, which is bound to another subject: refused (a name "
            "reassigned at the provider never inherits an account)" % name)


def record_fresh(act):
    return "a fresh sign-in at the provider, for one act on the page %s, within five minutes" % act


def record_sessions_ended(name):
    return "account's sessions ended: %s" % name


def record_way(name, way):
    return "account %s: %s" % ("marked break-glass" if way == "break-glass" else "no more break-glass", name)


def record_provider_account(name, role, provider_name):
    return "account added: %s, %s, coming by the provider as %s" % (name, role, provider_name)


def record_sso_private(allowed, operator):
    return "the provider's operator %s %s a private network's address for this organisation's sign-in provider" % (
        operator, "allowed" if allowed else "refused")


def record_sso_private_customer(name, allowed):
    return "a private network's address for %s's sign-in provider %s" % (name, "allowed" if allowed else "refused")


ACCOUNT_WAY = "Signs in"
WAYS_SAID = {"local": "by password", "break-glass": "by password: break-glass", "provider": "by the provider"}


def way_said(way, provider_name=None, bound=None):
    if way != "provider":
        return WAYS_SAID[way or "local"]
    return "%s as %s%s" % (WAYS_SAID["provider"], provider_name, "" if bound else " (not yet bound)")


END_SESSIONS = "End its sessions"
SESSIONS_ENDED = "Its sessions are ended, and the act is in the record."
ADD_PROVIDER_ACCOUNT = "Add an account that comes by the provider"
ADD_PROVIDER_SAYS = ("The provider's name for the person is the value of the name claim (it may hold @). At "
                     "its first sign-in the account is bound to the provider's subject, until it is unbound "
                     "here; no password opens it.")
PROVIDER_NAME = "The provider's name for the person"
ACCOUNT_PROVIDER_ADDED = "The account is added; it signs in through the provider."
ACCOUNT_PROVIDER_HELD = "An account of that name, or of that provider's name, is held already; nothing was changed."
BREAK_GLASS_MARK = "Break-glass"
BREAK_GLASS_SAYS = ("A break-glass account is an administrator with a password and a confirmed second factor: the way "
                    "in without the provider, at most three. Each of its sign-ins while single sign-on is on is an "
                    "alarm.")
BREAK_GLASS_ON = "Break-glass"
BREAK_GLASS_SET = "Set the break-glass mark"
BREAK_GLASS_DONE = "The mark is set, and the act is in the record."
BREAK_GLASS_REFUSED = ("Refused: a break-glass account is an administrator with a confirmed second factor, at most "
                       "three, and while single sign-on is on the last is kept; nothing was changed.")
LOG_SSO_DAILY = "single sign-on: the daily fetch of a provider's addresses: a fault of the kind %s; tried again tomorrow"


def sso_roles_said(rows):
    """Decision 13: the role table set, as the record says it."""
    return "the role table: %s" % ("; ".join("%s %s" % (role, value) for value, role in rows) or "no row")
SSO_OPENID = "openid (always)"


# --- ADR-0022 Amendment A (P9.1b) ------------------------------------------------------------------------------------

FINDING_KINDS["administrator bound to the provider"] = "an administrator's account bound to the provider's subject"
SSO_NAME_CLAIM_NEEDED = ("The claim that names a person: name one - there is no default. It must be one the provider "
                         "vouches for and a person cannot change; nothing was changed.")
SSO_NAME_CLAIM_SAYS = ("Name a claim the provider vouches for and a person cannot change (where it is email, the "
                       "token's email_verified must be true): an account made first is bound to the first token whose "
                       "claim names it.")
ACCOUNT_UNBOUND = "The account is unbound from its provider's subject; its next sign-in binds it again."
SSO_FRESH_LINK = "Confirm this act at your organisation's sign-in"
SSO_CHECKED = "The provider's addresses last fetched"
SSO_CHECK_NONE = "not yet fetched by the server's timer"
SSO_SAID = (
    "No hourly re-check: a person taken out at the provider keeps a session to its end, eight hours at most - taken "
    "under D-17, not on the careful side, the commander's to overrule.",
    "A shared client secret, not private_key_jwt: taken the same way.",
    "Turning single sign-on on ends every session of the organisation but the one that did it; turning it off, or "
    "changing its issuer, ends every session a provider made, and no other.",
    "Turned off at the server's own machine, for one organisation: raqib2 server sso-off (a record line and a "
    "finding with an alarm).",
    "After a change of the issuer, an account stays bound to the old one and is refused until an administrator "
    "unbinds it on the Accounts page, one account at a time.",
    "A token whose header holds no kid is refused, and a claim is named by a plain path: a real provider may differ.")


def sso_bound_at_once(name):
    return "two first sign-ins through the provider named the account %s at once: the second refused" % name


def sso_admin_bound(name):
    """Amendment A-8: an administrator's first binding - the account named, never its subject."""
    return "the administrator's account %s was bound to its subject at the provider at its first sign-in" % name


def record_unbound(name):
    return "account unbound from its provider's subject: %s" % name


def sso_fetch_failed_line(said):
    """Amendment A-11: the daily fetch failed - a line of the organisation's own record, in fixed words."""
    return "single sign-on: the daily fetch of the provider's addresses failed: %s" % said


def sso_check_alarm(n):
    return ("single sign-on: the provider's discovery could not be fetched %d times in a row by the server's daily "
            "fetch; the confirmed addresses serve on, unchecked" % n)


def record_sso_off(name):
    return "single sign-on turned off for %s (raqib2 server sso-off)" % name


def sso_off_alarm(name):
    return ("single sign-on of %s was turned off by the server's own command; every session its provider made is "
            "ended" % name)
UNBIND = "Unbind from the provider's subject"
UNBIND_SAYS = ("After a change of the issuer an account stays bound to the old one and is refused; unbind it here, one "
               "account at a time: its next sign-in through the provider binds it again (an administrator's is an "
               "alarm).")


# --- ADR-0024 (P11.1): the accounts in full - one's own password, a role changed, an account removed ---------------
TITLES["password"] = "Your password"
PASSWORD_NAV = "Password"   # ADR-0029 A-3: in the person's menu; the page's head stays its own
PASSWORD_INTRO = ("Change your own password: give the one you have (and your code, where your second factor is on) "
                  "and the new one twice.")
PASSWORD_ENDS = "Every other session of your account is ended; this one is kept."   # ADR-0029 C-2: in sight
NEW_PASSWORD = "The new password"
NEW_AGAIN = "The new password again"
PASSWORD_CHANGE = "Change the password"
PASSWORD_CHANGED = ("Your password is changed, every other session of your account is ended, and the act is in the "
                    "record.")
PASSWORD_SAME = "The new password is the one you have; nothing was changed."
PASSWORD_BY_PROVIDER = ("Your account comes by your organisation's sign-in: it holds no password anyone knows, and "
                        "none is changed here; nothing was changed.")


def record_password_changed(name, ended):
    return "own password changed: %s; %d other session(s) of it ended" % (name, ended)


CHANGE_ROLE = "Change another account's role"
CHANGE_ROLE_SAYS = ("Every session of the account is ended with the change: a role lowered holds at once, and a role "
                    "raised begins at its next sign-in. An account that comes by the provider takes its role there.")
ROLE_SET = "Change the role"
ROLE_CHANGED = "The role is changed, every session of the account is ended, and the act is in the record."
ROLE_SAME = "The account holds that role already; nothing was changed."
ROLE_SELF = "Your own role is changed by another administrator, never by you; nothing was changed."
ROLE_BY_PROVIDER = ("That account comes by the provider, and its role is not changed here: where a roles claim is "
                    "named on the Settings page, its role follows the role table at each of its sign-ins; where none "
                    "is named, the way is to remove the account and make it again. Nothing was changed.")   # A-8
LAST_ADMINISTRATOR = ("Refused: the organisation would hold no administrator that holds a password (one that signs "
                      "in here, not by the provider); nothing was changed.")   # ADR-0024 A-4
ACCOUNT_NAME_FORM = "No account's name is empty or longer than 200 bytes; nothing was changed."   # A-1
ACCOUNT_ACT_FAILED = ("The organisation's store failed at the act, and whether it was done is not known here: the "
                      "accounts' page and the record show whether it was. Look there before asking again; the server's "
                      "journal says the kind of the failure.")   # A-1, B-4: a failure, never said as nothing changed
LOG_ACCOUNT_ACT_FAILED = ("the organisation's store failed at an account's role or its removal (%s): whether it was "
                          "done is not known here - the accounts' page and the record show whether it was; the act "
                          "was answered in words that say so (ADR-0024 A-1, C-5)")
STORE_ACT_NOT_KNOWN = ("The store failed as this act was written, and it is not known whether it was done: this page "
                       "and the record show whether it was. Look there before asking again.")   # C-5
LOG_EARLIER_NOT_ENDED = ("a sign-in through the provider stands, but the browser's earlier session could not be ended "
                         "(%s): the browser holds it no more, and it ends by its own time (ADR-0024 C-2)")
LOG_COUNTS_NOT_PASSED = ("a sign-in through the provider stands, but what its start and its return counted could not "
                         "be taken back (%s): each count ends by itself (ADR-0024 C-2)")
LOG_SIGN_IN_EARLIER_NOT_ENDED = ("a sign-in on the console's own pages stands, but the browser's earlier session could "
                                 "not be ended (%s): the browser holds it no more, and it ends by its own time "
                                 "(ADR-0024 E-4)")
LOG_SIGN_IN_COUNTS_NOT_PASSED = ("a sign-in on the console's own pages stands, but what it counted could not be taken "
                                 "back (%s): each count ends by itself (ADR-0024 D-6)")
LOG_SIGN_IN_NOT_KNOWN = ("a sign-in through the provider was refused: the organisation's store failed at the commit "
                         "of its one write (%s), and it is not known whether that was taken - the account may be bound "
                         "and the record hold the sign-in's line, though the browser was given no session; the next "
                         "sign-in finds it (ADR-0024 D-5)")
LOG_FRESH_FAILED = ("a fresh sign-in through the provider was not completed: the organisation's store failed (%s); it "
                    "was answered as the store's failure (ADR-0024 D-8)")
LOG_NO_FACTOR_KEY = ("a code of a second factor could not be judged: this console was started without the server's "
                     "key that seals second factors (raqib2 server run --factor-key FILE); until it is given no such "
                     "code is taken here, but a spare code. Said once for the life of this console (ADR-0024 D-4)")


def record_role_set(name, before, role, ended):
    return "a role changed by an administrator: %s, %s to %s; %d session(s) of it ended" % (name, before, role, ended)


REMOVE_ACCOUNT = "Remove another account"
REMOVE_ACCOUNT_SAYS = ("Its sessions, its second factor, its way and its tie to the provider go with it, and the "
                       "enrolment tokens it made that are not used up are withdrawn. The record keeps every line, and "
                       "its name stays wherever it made something. The name may be made again later, as a new account.")
NAME_AGAIN = "Its name, typed again"
READING_END = "End the reading tokens it made"
REMOVE_SELF = "Your own account is removed by another administrator, never by you; nothing was changed."
REMOVE_NAME_DIFFERS = "The name typed again is not the same; nothing was changed."


def removed_said(said):
    """Decisions 5, 6: a removal's answer - what ended with it, and how many reading tokens of its making stay live."""
    text = ("The account is removed: %d session(s), %d enrolment token(s) and %d reading token(s) of its making ended "
            "with it, and the act is in the record." % (said["sessions"], said["enrolment"], said["reading"]))
    if said["reading_live"]:
        text += (" %d reading token(s) it made stay live: they are ended on the Settings page." %
                 said["reading_live"])
    return text


def record_account_removed(name, said):
    """Decisions 5, 6 and Amendment A-7: the removal's line - beside the counts, each reading token it ended named by
    the name and id its page shows (said["ended"]: [(name, id)]), never its value."""
    ended = said.get("ended") or ()
    return ("account removed: %s, %s, signing in %s; %d session(s) ended; %d enrolment token(s) and %d reading "
            "token(s) of its making ended; %d reading token(s) of its making left live%s" % (
                name, said["role"], WAYS_SAID[said["way"]], said["sessions"], said["enrolment"], said["reading"],
                said["reading_live"], "; the reading token(s) ended: %s" % ", ".join(
                    "%s (id %s)" % (token, id_) for token, id_ in ended) if ended else ""))


# --- the glossary (ADR-0029 A-8) ------------------------------------------------------------------------------
GLOSSARY_PLACES = "The places"
GLOSSARY_STATES = "The states"
GLOSSARY_PLAIN = "Plain word"
GLOSSARY_EXACT = "Exact word"
GLOSSARY_MEANING = "What it means"


def _sentence(said, which=0):
    """One sentence of words a page holds, as they stand there."""
    return said.split(". ")[which].rstrip(".") + "."


def glossary_places(kinds):
    """A-1: each place renamed - its plain name, the design's own, and what its page says it is."""
    return ((TITLES["fleet"], "Fleet", FLEET_INTRO), (TITLES["findings"], "Findings", findings_intro(kinds)),
            (TITLES["enrolment"], "Enrolment", _sentence(ENROLMENT_INTRO)),
            (TITLES["groups"], "Groups", _sentence(GROUPS_INTRO, 1)),
            (TITLES["output"], "Output; Output to Splunk", _sentence(OUTPUT_INTRO)),
            (TITLES["record"], "Record", _sentence(RECORD_INTRO)))


# A-9: what each state means, in the words the pages hold (beside each, whose they are)
MEANINGS = {
    "active": "It was heard within three of its own beats.",                                  # fleet_heard
    "silent": "It was not heard for more than three of its own beats.",                       # FLEET_INTRO
    "never": ("The console holds it and never heard it. Enrolling is itself a hearing, so no endpoint "
              "stands so today."),                                                            # ADR-0029 B-1
    "break": "A line of it does not follow the last line held of its run.",                   # BREAKS
    "whole": "The chain of its entries, and their link to the entry before them, is whole.",  # record_whole
    "alarm": "It carries an alarm - the engine's findings and holes in its capture alike.",   # findings_intro
    # what an endpoint said of its policy: POLICY_STATES_SAID, POLICY_LOST
    "held": "What it said it judges with is the word of its group's policy.",
    "behind": "What it said it judges with is another word than its group's policy.",
    "refused": "Its engine refused its group's policy and holds the one before.",
    "not_policy": ("It says that the rules in force are not its policy's, whatever word it holds: its engine's "
                   "folder is not its service's own, or is open to others, and it takes no policy while that "
                   "stands."),                                                                # AR-2
    "none": "Its agent says nothing of policies.",
    "lost": _sentence(POLICY_LOST),
    # M-6: what it said of its protected places: fleet_unwatched, PLACES_NOT_SAID
    "unwatched": "It has a protected place not watched - said NOT protected, or not said watched.",
    "unsaid": PLACES_NOT_SAID,
    # U-6: what is said of one protected place (PLACE_PLAIN): PLACE_WATCHED_SAYS, places_not_watched_there
    "place-watched": ("The endpoint said that it watches this place: a reach of it by an AI agent is told, and "
                      "nothing is prevented."),
    "place-unprotected": "The endpoint said that this place is not protected, and why.",
    "place-unwatched": ("Its group's policy names this place for its system, and the endpoint does not say "
                        "that it watches it under that policy.")}
# A-7: which of the three marks each state stands with: seen, not seen, or an alarm
MARKS = {"active": "seen", "whole": "seen", "held": "seen", "silent": "unseen", "never": "unseen",
         "break": "unseen", "behind": "unseen", "none": "unseen", "lost": "unseen", "alarm": "alarm",
         "refused": "alarm", "not_policy": "alarm", "unwatched": "unseen", "unsaid": "unseen"}
# AR-2: a state the stylesheet has no class of its own for, and the one of the same mark it is drawn as
DRAWN_AS = {"not_policy": "alarm"}
GLOSSARY = tuple((MARKS[key], PLAIN[key], STATES[key], MEANINGS[key]) for key in PLAIN) + tuple(
    (mark, PLACE_PLAIN[key], STATES[key], MEANINGS["place-" + key]) for key, mark in (
        ("watched", "seen"), ("unprotected", "alarm"), ("unwatched", "unseen")))   # U-6


# --- the Overview (ADR-0029 Amendment D) ----------------------------------------------------------------------
OVERVIEW_INTRO = ("What needs a person now, first; then how many endpoints are heard, the latest alerts, and "
                  "what the console cannot see. Each is read as the Endpoints page and the first page of "
                  "Alerts read it; a part that could not be read says so in its own place, and is never "
                  "shown as nought.")
OVERVIEW_ALARMS = ("An alarm is a finding, or a hole in what an endpoint captures. The console keeps no word "
                   "of an alarm having been dealt with: among the newest alerts, a finding stands in a row of "
                   "this page while it is one of the five highest of the last day, and a hole of the last day "
                   "while a row is left for it. The others are counted beneath the rows, and all stand on the "
                   "Alerts page.")
LOG_OVERVIEW_UNREAD = ("a part of the Overview could not be read (%s; a failure of the kind %s): the page "
                       "says so; this is said once for each part and kind while the console runs (ADR-0029 "
                       "D-2)")
OPEN = "Open"
ATTENTION = "Needs attention"
ATTENTION_HOLE = "Hole in capture"
ATTENTION_CONSOLE = "the console itself"
ATTENTION_ALERTS_UNREAD = ("The newest alerts could not be read: an alarm or a hole in capture may stand "
                           "that is not shown here.")
ATTENTION_SILENT_UNREAD = ("The endpoints could not be read: one that is silent, or whose record is broken, "
                           "may not be shown here.")
TIMER_UNREAD = ("When the server's timer last finished a pass could not be read: whether silence is being "
                "judged is not known.")
ATTENTION_SILENT_SUB = "nothing it does is seen until it is heard again"
ALL_ALERTS = "See all alerts"
ALL_ENDPOINTS = "See all endpoints"
GLANCE = "Endpoints"
GLANCE_COUNTS_UNREAD = "How many endpoints are reporting and how many are silent could not be read."
GLANCE_POLICY = "Policy:"
GLANCE_POLICY_UNREAD = "What the endpoints hold of their groups' policies could not be read."
GLANCE_POLICY_SAID = {"held": "up to date", "behind": "out of date", "refused": "refused it",
                      "none": "report none", "lost": "in a group that is missing"}
LATEST = "Latest alerts"
LATEST_NONE = "The console holds no alert of this organisation."
LATEST_UNREAD = "The newest alerts could not be read."
NOTE = "Note"   # a finding of the server's own that is no alarm and no silence: it holds no level
UNSEEN = "What the console cannot see"
UNSEEN_NONE = "No endpoint reported a thing it cannot see."
UNSEEN_NO_ENDPOINT = "No endpoint is held yet: the console sees nothing of any machine."
UNSEEN_ENDPOINTS_UNREAD = "What the endpoints say they cannot see could not be read."
UNSEEN_PLACES_UNREAD = "Whether their protected places are watched could not be read."
UNSEEN_ALERTS_UNREAD = "The holes in capture among the newest alerts could not be read."
UNSEEN_LEFT_OUT = "more than its beat could carry"
STARTED = "Getting started"
STARTED_DONE, STARTED_TO_DO = "Done", "To do"
STARTED_MACHINE = ("A first machine is added", "Add a first machine, to see what its agents do",
                   "Add a machine")
STARTED_OUTPUT = ("Alerts are sent on: an output is set", "Send alerts on, to your SIEM or your XDR",
                  "Set an output")
STARTED_OUTPUT_OFF = "An output is set, and it is turned off: nothing is sent on now"
# E-7: said instead of a link, where the server was given no key
STARTED_OUTPUT_NO_KEY = ("An output cannot be set on this installation: the console was started without the "
                         "server's key. Whoever runs the server can give it (raqib2 server run --factor-key "
                         "FILE).")
STARTED_OUTPUT_KEYLESS = ("An output is set, but alerts are not sent on: its token cannot be opened, for the "
                          "console was started without the server's key. Whoever runs the server can give it "
                          "(raqib2 server run --factor-key FILE).")
STARTED_OUTPUT_KEY = ("An output is set, but alerts are not sent on: its token cannot be opened, for this "
                      "organisation's own key is in trouble (%s). Whoever runs the server can put the key "
                      "back.")   # G-3
STARTED_OUTPUT_TOKEN = ("An output is set, but alerts are not sent on: its token cannot be opened by the key "
                        "this console has now.")   # H-1: the token was sealed by another key
STARTED_OUTPUT_NO_TOKEN = "An output is set, but alerts are not sent on: it holds no token."   # AB-4
# AK-4: none held, and no server's key to seal one with: the cause that stands in the way, and what follows from it
STARTED_OUTPUT_KEYLESS_NONE = ("An output is set, but alerts are not sent on: the console was started without the "
                               "server's key, so the output cannot be given the token it lacks. Whoever runs the "
                               "server can give the key (raqib2 server run --factor-key FILE); then the output's "
                               "token is to be set again.")
STARTED_OUTPUT_TOKEN_DO = "Set its token again"
STARTED_FACTOR_NO_KEY = ("A second factor cannot be turned on on this installation: the console was started "
                         "without the server's key. Whoever runs the server can give it (raqib2 server run "
                         "--factor-key FILE).")
STARTED_FACTOR = ("Your second factor is on", "Protect your own sign-in", "Turn on a second factor")
STARTED_MACHINE_UNREAD = "Whether a machine is added could not be read."
STARTED_OUTPUT_UNREAD = "Whether an output is set could not be read."


def many(count, one, more=None):
    return "%d %s" % (count, one if count == 1 else more or one + "s")


def endpoints_said(count):
    return many(count, "endpoint")


def overview_bounds(most):
    """D-2, D-3: what the page's counts are counted over."""
    return ("The newest alerts are the first page of Alerts: at most %d of the endpoints' and %d of the "
            "server's own. How many endpoints are reporting, silent or broken is counted over all of them. The "
            "rows of silent endpoints, and those of broken records, are the first of the Endpoints page's two "
            "lists of them, in the order it lists them: by name, and among the broken records the silent "
            "endpoints first. Where there are more, how many stands beneath the rows, as a link to that list. "
            "What is said of the endpoints' policies and of what they cannot see is read from the first %d as "
            "the Endpoints page lists them." % (most, most, most))


def overview_first(most):
    """D-4, D-6: said beside a count where the organisation holds more endpoints than one page reads."""
    return "Of the first %d endpoints as the Endpoints page lists them." % most


def heard_ago(ago_):
    return "last heard %s ago" % ago_


def since_ago(ago_):
    return "%s ago" % ago_


def beat_said(seconds):
    """How often an endpoint reports, after the word every: minute, 5 min, 90 s."""
    for size, one, short in ((3600, "hour", "h"), (60, "minute", "min")):
        if seconds >= size and seconds % size == 0:
            return one if seconds == size else "%d %s" % (seconds // size, short)
    return "%d s" % seconds


def span_every(seconds):
    """How often an endpoint reports: every minute, every 5 min, every 90 s."""
    return "every %s" % beat_said(seconds)


def attention_silent(ago_):
    return "has not been heard for %s" % ago_


def attention_silent_sub(seconds):
    return "It reports %s; %s." % (span_every(seconds), ATTENTION_SILENT_SUB)


ATTENTION_BROKEN = "holds a line that does not follow the one before it"


def attention_broken_sub(count):
    return "%s in its record: lines of it may be missing" % many(count, "break")


# E-3: beneath the rows, how many more of each kind there are - shown: how many of it stand in a row; read:
# where the counts of all could not be read, how many endpoints the line is counted from (F-2)
def _more(count, shown, one, more=None, read=None):
    of = "" if read is None else " among the %s read" % endpoints_said(read)
    if shown:
        return many(count, "more " + one, "more " + (more or one + "s")) + of
    return many(count, one, more) + of + " not shown here"


def attention_alarms(count, shown):
    return _more(count, shown, "alarm of the last day", "alarms of the last day")


def attention_silents(count, shown, read=None):
    return _more(count, shown, "silent endpoint", read=read)


def attention_brokens(count, shown, read=None):
    return _more(count, shown, "broken record", read=read)


def attention_holes(count, shown):
    return _more(count, shown, "hole in capture of the last day", "holes in capture of the last day")


def attention_day_old(count):
    return "%s older than a day among the newest alerts" % many(count, "alarm")


def attention_past(count, most):
    return "%s past the newest %d alerts" % (many(count, "alarm"), most)


ATTENTION_PAST_UNREAD = "How many alarms stand past the newest alerts could not be read."


def attention_first_alone(most):
    """F-2, M-2: where the counts of all could not be read, and there are more than were read."""
    return ("The lines that count silent and broken endpoints are of the first %d of each as the Endpoints "
            "page lists them: the counts of all the endpoints could not be read." % most)


# G-1: no row, and no verdict: the counts as they were read, each said as not read where it was not
ATTENTION_NO_ROW = "No row is shown here. The counts, as they were read:"
COUNT_ALARMS_UNREAD = "How many alarms stand among the newest alerts could not be read."
COUNT_BROKEN_UNREAD = "How many records are broken could not be read."


def attention_older(most):
    return "Counted among the newest %d alerts; the older ones are on the Alerts page." % most


def unseen_named(what):
    return "cannot see: %s" % what


def unseen_ways(count):
    return "said in %d ways" % count


def unseen_more(count):
    return "%s named by the endpoints, not shown here." % many(count, "more kind")


def unseen_unwatched(count):
    return "%s a protected place that is not watched there" % ("has" if count == 1 else "have")


def unseen_places_unsaid(count):
    return "%s not said whether protected places are watched" % ("has" if count == 1 else "have")


def unseen_machine_unsaid(count):
    return "%s not said %s machine's host name or system" % (
        ("has", "its") if count == 1 else ("have", "their"))


def unseen_address_unknown(count):
    return "%s the console from an address that is not known" % ("reaches" if count == 1 else "reach")


def unseen_apart(count):
    return "%s of a system no protected place can be named for" % ("is" if count == 1 else "are")


def unseen_holes(count, endpoints):
    return "%s among the newest alerts, on %s" % (many(count, "hole in capture", "holes in capture"),
                                                  endpoints_said(endpoints))


# the server's own findings in a row's short words, where the kind's word alone (FINDING_KINDS) is no sentence
SHORT_KINDS = {"silent": "fell silent", "heard again": "was heard again"}


def server_short(kind):
    """A finding of the server's own in short words: its kind as the Alerts page says it, as a sentence."""
    said = SHORT_KINDS.get(kind) or finding_kind(kind)
    return said[:1].upper() + said[1:]


# --- the first run and Add machines, in the order a person needs them (ADR-0029 Amendment I) -----------
FIRST_RUN_WHERE = "Where the code is"
FIRST_RUN_PRINTED = ("The install printed it once, on the terminal it ran in, on the line after the one that "
                     "says:")
# the words of raqib2 server init, which install-server.sh runs: the same before each code it prints
FIRST_RUN_LINE = ("made on the console's first-run page with this one-time code - shown once, kept nowhere "
                  "but as its digest:")
FIRST_RUN_ONCE = ("It is shown that once. The console keeps only its digest, from which the code cannot be "
                  "read back.")
FIRST_RUN_LOST = "If you do not have it"
FIRST_RUN_ANOTHER = ("Make another. On the machine this console was installed on, whoever is its "
                     "administrator (root, by sudo) types this, whole:")
# the product's own command, raqib2 server operator-code (cli.py), typed as install-server.sh runs its own:
# by the service's user, the store's address given on the input from the file the install wrote
FIRST_RUN_COMMAND = ("sudo sh -c \"sed -n 's/^RAQIB2_DB=//p' /etc/raqib2/server.env | runuser -u raqib2 -- "
                     "/opt/raqib2/server/bin/python -I -m raqib2.cli server operator-code --db-file -\"")
# true in every installation, for the page is the same in each and speaks of no other (ADR-0008 A-6)
FIRST_RUN_COMMAND_SAYS = ("It prints a new code on its last line, good for seven days: give that one here. The "
                          "code is for whichever first account is not made yet, and the line before it on the "
                          "terminal says which. Where it can make none, it says so.")
# J-3: the file form alone - a store's address can hold a password, and none stands on a command line
FIRST_RUN_COMMAND_ELSE = ("A console not installed by install-server.sh: raqib2 server operator-code "
                          "--db-file FILE, by the user it runs as; the first line of FILE is its store's "
                          "address, and nobody else can read the file (0600). Where somebody gave you the "
                          "code, ask them for another.")
FIRST_RUN_NAME_SAYS = "You choose it, and sign in with it."
FIRST_RUN_NEXT = "The Overview opens then, and its steps of getting started go on from there."

STAGE_SYSTEM = "Choose the system"
STAGE_SYSTEM_SAYS = ("Open the system of the machine to add. Its button makes what step 2 runs there, with a "
                     "token good for one machine and for one hour. For many machines by one key, open the "
                     "part beneath it.")
STAGE_SYSTEM_NOT_HERE = "Nothing can be made for it here now: step 2 says why."
STAGE_RUN = "Run this on that machine"
STAGE_RUN_EMPTY = "What to run stands here once the button of step 1 is pressed."
STAGE_RUN_DOES = {"linux": "It installs the agent on that machine and enrols it here.",
                  "windows": "The script installs the agent on that machine, as a service, and enrols it here."}
STAGE_RUN_NEEDS = {"linux": "It needs root there, by sudo, and the machine's own python3",
                   "windows": "It needs a command prompt opened as an administrator there"}
STAGE_RUN_WINDOWS = ("Save the script there, by the button or whole from the box, as raqib2-add-machine.cmd, "
                     "and run it in that prompt.")
STAGE_SEE = "See it here"
ENROLLED_LATELY = "Endpoints enrolled in the last hour"
ENROLLED_NONE = "None was enrolled in the last hour."
ENROLLED_LOOK = ("Where the machine should be here, look at its terminal: what you ran there says each step, "
                 "and stops in words at the first that fails.")
ENROLLED_LOOK_LINUX = ("On Linux, where it ended well, systemctl status raqib2-agent.service says whether "
                       "the agent runs, and journalctl -u raqib2-agent.service what it said.")
ENROLLED_UNREAD = ("Which endpoints were enrolled in the last hour could not be read: a machine added now "
                   "may not be shown here. Ask again in a moment.")
ENROLLED_BUSY = ("The store is busy now, and which endpoints were enrolled in the last hour was not read. Ask "
                 "again in a moment.")
ENROLLED_AGAIN = "Look again"
ENROLLED_AGAIN_LEAVES = "Looking again leaves this page, and the token on it is shown this once."
LOG_ENROLLED_UNREAD = ("the endpoints enrolled in the last hour could not be read for the Add machines page "
                       "(a failure of the kind %s): the page says so; this is said once for each kind while "
                       "the console runs (ADR-0029 I-2)")
LOG_BUNDLE_DIFFERS = ("the endpoint's bundle for %s that this console holds does not match its digest: no "
                      "script is made for that system, and the Add machines page says so as an alarm; said "
                      "once for each system at this console's start (ADR-0029 J-2)")
TOKEN_BY_HAND = "By hand: enrol with a token made here"
TOKEN_BY_HAND_SAYS = ("For a machine the steps above do not serve: make a token, and give it to the install "
                      "on that machine - from the endpoint's bundle for Linux, sudo sh install-agent.sh "
                      "--server URL --token-file FILE.")


def stage_needs(system, address=None, port=None):
    """I-2: what the command of step two needs, in one line; address, port: where the machine is to reach this
    console, once they are chosen."""
    where = "at its address" if address is None else "at %s, port %d" % (address, port)
    return "%s, and that the machine reaches this console %s." % (STAGE_RUN_NEEDS[system], where)


# --- many machines by one key (ADR-0030, decisions 2 to 6 and Amendment A) ---
MANY = "Many machines by one key"
MANY_SAYS = ("One key for many machines of this system, with the texts that carry it, ready to run from your own "
             "terminal or by your organisation's own tool. The console logs in to no machine, and asks for no "
             "password of one.")
MANY_ADDRESS = "The address those machines reach the console by (the names its certificate holds)"
MANY_MACHINES = "For how many machines (at most 1000)"
MANY_DAYS = "For how many days (at most 30)"
MANY_MAKE = "Make the key and its texts"
MANY_KEYS = "The keys made, what is left of each, and its withdrawal: beneath the steps"
MANY_BOUNDS = "A key for many is for 1 to 1000 machines and for 1 to 30 days. Nothing was made."
MANY_RUN = "Carry the key to those machines"   # step two's name, where a key for many was made
MANY_RUN_DOES = {"linux": ("Each way below installs the agent on the machines and enrols them here, all by the one "
                           "key. The console logs in to none of them: you do, or your organisation's tool."),
                 "windows": ("The script installs the agent on each machine, as a service, and enrols it here, all by "
                             "the one key. The console logs in to none of them: your organisation's own way of "
                             "running a program on its machines does.")}
MANY_RUN_NEEDS = {"linux": "It needs root on each machine, and each machine's own python3",
                  "windows": "It needs to be run on each machine by the system, or by an administrator"}
# Linux: the key's file, the script, and the two ways
MANY_LINUX_FILES = "The key, and the script"
MANY_KEY = ("The key, shown this once. Put it, alone, in a file named raqib2-token in a folder of yours, readable by "
            "you alone (mode 0600):")
MANY_FILE_WARNS = ("The file raqib2-token holds the key: whoever reads it can enrol a machine until the key ends or is "
                   "spent. Keep it readable by you alone, and remove it when the work is done.")
MANY_DOWNLOAD = "Download the script made for many"
MANY_DOWNLOAD_SAYS = ("into the same folder, as raqib2-add-many.sh. It holds no key. Where the console answers that the "
                      "machine is to wait, it waits and asks again, 10 times in all at most, and says each wait.")
MANY_THERE = ("It asks first whether the agent is on the machine: its state and its service, both. Where it is, it says "
              "so, changes nothing and ends well; whether it runs is not said. Where one of the two stands without the "
              "other - an agent removed and its state left, an install that did not end, one installed to be enrolled "
              "later - it says which and what to run there, changes nothing, and the machine is NOT added.")
MANY_LOOP = "From your own terminal, over SSH"
MANY_LOOP_SAYS = ("In that folder, write machines.txt: one machine a line, as your ssh names it. Then run this there. It "
                  "checks the script by its digest, and on each machine puts the key in a file root alone reads, runs "
                  "the script, and removes the file when the script ends:")
MANY_LOOP_ENDS = ("For each machine it prints its name, then what the script says there. One added now ends with the lines of "
                  "the agent's own install. One that has the agent is not added, and is not said as NOT added: the "
                  "script's line says that the agent is on this machine already, and whether it runs is not said. Every "
                  "other - not reached, half of the agent there, refused by the console, its install failed, its "
                  "connection cut, or stopped by anything else - is said as NOT added. What ssh, sudo or the script said "
                  "of it stands above that line; where they said nothing, as where the file raqib2-token is empty, its "
                  "name alone stands there.")
# ADR-0030 D-1: the two numbers are web.py LATELY and store.py ENROLLED_MOST, held by a test
MANY_LOOP_ENROLLED = ("NOT added does not say that a machine is not enrolled: one whose install failed after it enrolled, or "
                      "whose connection was cut after it enrolled, is enrolled all the same. That is read in the list "
                      "Endpoints, where all of your organisation's are, by the machine's own name, which may not be the "
                      "one in machines.txt; its page there says when it was enrolled. Step 3 alone does not tell it: it "
                      "shows those enrolled in the last hour, and of them the latest 20.")
MANY_LOOP_SUDO = ("It calls sudo on each machine, whatever login your ssh uses there, root's too: each machine needs the "
                  "program sudo. That sudo asks for no password, for the key comes where a password would be typed: the "
                  "login is to be root's, or one whose sudo asks for none. Where you have neither, take the play, by "
                  "Ansible's own way to ask for that password.")
MANY_LOOP_BROKEN = ("A run broken off - its connection cut, the machine turned off - may leave the key on that machine, in "
                    "a folder root alone reads: /root/raqib2-add. or /var/tmp/raqib2-add-machine. and six characters. "
                    "Look for them there and remove them.")
MANY_LOOP_MEASURED = ("Not measured: this loop was not run over SSH on a real machine, nor with its connection cut in the "
                      "middle.")
MANY_PLAY = "By Ansible"
MANY_PLAY_SAYS = ("Save this beside those two files as raqib2.yml, name the machines in a group raqib2_new of your "
                  "inventory, and run it by ansible-playbook. It asks first what the script asks: a machine that has the "
                  "agent is passed over, with a line of its own that says so - whether it runs is not said - and no key "
                  "is put on it; one that has its state or its service alone fails, "
                  "with what to run there, and no key is put on it either. On each of the others it runs the same "
                  "script, one machine at a time:")
MANY_PLAY_CARRIES = ("How Ansible carries a file to a machine is its own: the key may pass through a folder of the "
                     "login's there before it stands in root's.")
MANY_PLAY_BROKEN = ("A play broken off - stopped, its connection cut, the machine turned off - may leave the key on that "
                    "machine: in the folder the play makes, its name raqib2-add. and characters that Ansible adds, where "
                    "the system keeps its temporary files - that place is from memory, and was not looked at; in the "
                    "script's own, /var/tmp/raqib2-add-machine. and six characters; or in Ansible's temporary folder, "
                    "which is Ansible's own and was not looked at. Look for them there and remove them.")
MANY_PLAY_MEASURED = ("Not measured: this play was not run by Ansible, nor broken off in the middle, and how Ansible carries "
                      "the key's file was not looked at.")
# Windows: the script, and the two ways
MANY_WINDOWS_FILE = "The script, which carries the key"
MANY_WINDOWS_KEY = ("The key is written in the script below, and shown nowhere else. While it is good - not ended, not "
                    "spent, not withdrawn - the button gives the same script again, and each giving is written in the "
                    "record.")
MANY_SCRIPT_WARNS = ("This script carries the key. Placed where every signed-in person of a domain can read it, it gives "
                     "each of them the key until it ends or is spent: they can enrol a machine that is not the "
                     "organisation's. Let only those computers read it.")
MANY_WINDOWS_DOWNLOAD = "Download the script (raqib2-add-many.cmd)"
MANY_WINDOWS_SAYS = ("It does what the script for one machine does, and three things more: it asks first whether the "
                     "agent's service is on the machine already, and where it is ends there, with nothing fetched; "
                     "where the console answers that the machine is to wait, the system's curl asks again, 9 times at "
                     "most, after seconds each machine chooses for itself, from 5 to 64; and it says this key's count "
                     "and days.")
MANY_WINDOWS_LATER = ("A machine whose agent was installed to be enrolled later has that service, so this script does not "
                      "enrol it: enrol it on that machine, by the agent's own command, as its install said.")
MANY_WINDOWS_BROKEN = ("A run broken off - an interrupt, a closed window, a computer turned off - may leave the key on that "
                       "machine, in the script's own folder, which the system and administrators alone read: "
                       "Raqib2-add-machine- and a number, under the folder for programs. An administrator removes it.")
MANY_WINDOWS_MEASURED = ("Not measured: the script made for many was run on no Windows machine. The length of its waits was "
                         "chosen to stay within ten minutes, the time Group Policy is remembered to give a computer's "
                         "startup scripts: that is from memory, neither read nor measured.")
MANY_WINDOWS_ONE = "Of the script for one machine, which it is made from, its own page says:"
MANY_POLICY = "By Group Policy, as a computer's startup script"
MANY_POLICY_STEPS = (
    "Make a policy linked to the unit that holds those computers, and let those computers alone read and apply it.",
    "In it: Computer Configuration, Policies, Windows Settings, Scripts (Startup/Shutdown), Startup. Show Files opens "
    "the policy's own folder: put raqib2-add-many.cmd there; then Add it by its name.",
    "Each of those computers runs it as the system at its next start.",
    "Once they are seen in step 3 of this page, remove the script from the policy, and withdraw the key.")
MANY_POLICY_MEASURED = "Not measured: no computer was given its agent by Group Policy."
MANY_TOOL = "By a management tool"
MANY_TOOL_SAYS = ("The tool delivers raqib2-add-many.cmd to each machine and runs this, as the system, in the folder "
                  "where it put it:")
MANY_TOOL_SHELL = ("It is to be the 64-bit command shell: what a 32-bit tool starts sees another System32 and another "
                   "ProgramFiles. The number it ends with is the script's own.")
MANY_TOOL_NOUGHT = ("To the tool, 0 says one of two things: the agent was installed and enrolled now, or its service was "
                    "there already, enrolled or not. Whether a machine is enrolled is read on this console, among its "
                    "endpoints, and not by that number.")
MANY_TOOL_MEASURED = "Not measured: no management tool ran it, and it was not run as the system."
# both: decision 5, A-4
MANY_BOUNDED = "What bounds the key"
MANY_BOUNDED_SAYS = ("The days and the count it was made with; its withdrawal, on this page, when the work is done; the "
                     "record's line for every enrolment; and step 3, the endpoints enrolled in the last hour.")


def many_renewed(system, way):
    """ADR-0030 B-2: what becomes of the texts while the key is good, by the system and the trust handed to new
    machines: every one refuses another number's bundle; another certificate is refused by what they check, but for
    Windows under an authority, whose script holds no fingerprint of the console's own certificate to check."""
    if system == "windows" and way != "self":
        return ("This script checks the console by %s, and not by its one certificate: where that authority renews the "
                "certificate while the key is good, the script goes on working. Where this console is given a "
                "certificate not signed so, or another number's bundle, the script is refused by what it checks: make a "
                "new key then, and withdraw this one." % (
                    "the organisation's own authority" if way == "authority" else
                    "an authority each machine's own store trusts"))
    return ("Where this console is given another certificate, a renewed one too, or another number's bundle while the key "
            "is good, %s refused by what %s: make a new key then, and withdraw this one." % (
                ("the script above is", "it checks") if system == "windows" else ("the texts above are", "they check")))


def many_made(machines, days):
    return ("A key was made for many machines - %s - and the act is in the record. The key is shown this once." %
            _many(machines, days))


def many_needs(system, address, port):
    return "%s, and that each machine reaches this console at %s, port %d." % (MANY_RUN_NEEDS[system], address, port)


def many_digest(digest):
    return "That script's SHA-256: %s" % digest


def many_windows_digest(digest):
    return ("The script's SHA-256 - check the file each machine is given against it, by certutil -hashfile "
            "raqib2-add-many.cmd SHA256: %s" % digest)


def enrolled_ago(ago_):
    return "enrolled %s ago" % ago_


def enrolled_more(most):
    return "More than %d were enrolled in the last hour: the %d latest are shown." % (most, most)


# --- the forms, and Groups and policies (ADR-0029 Amendment U) ------------------------------------------------
# U-2: the one block of every guarded act, at its form's end
CONFIRM_YOU = "Confirm it is you"
CONFIRM_YOU_SAYS = ("An open session alone is not enough for this act: it asks for your own password again,"
                    " and for your code where your second factor is on.")
# V-5: the same block, to a person who comes by the organisation's provider (web.guarded: SSO_FRESH_NEEDED)
CONFIRM_YOU_PROVIDER = ("An open session alone is not enough for this act: confirm it first at your "
                        "organisation's sign-in, by this act's link at the head of this page, then do it "
                        "here within five minutes, with your code where your second factor is on. You have "
                        "no password here: leave that field empty.")
# U-3, V-1: beside each guarded act's button, what the act's own code changes: all of it that a person would
# want to know before pressing, and nothing it does not do; by the page and the act (a copy's: group_copies)
DOES = {
    "accounts.add": ("The account is made in that role, and signs in with this password; while single sign-"
                     "on is on, only a break-glass account signs in with one."),
    "accounts.provider": ("The account is made in that role, with no password anyone knows: it signs in "
                          "through the provider alone, and takes its role there where a roles claim is "
                          "named."),
    "accounts.unbind": ("Every session of the account is ended, and its next sign-in through the provider "
                        "binds it again."),
    "accounts.way": ("The account is marked as break-glass where the box is ticked, and the mark is taken "
                     "away where it is not."),
    "accounts.role": ("The account has that role from now on, and every session of it is ended; a break-"
                      "glass mark goes with the administrator's role."),
    "accounts.remove": ("The account is removed, and every session of it is ended; the enrolment tokens it "
                        "made that are not used up are withdrawn, and where the box is ticked the reading "
                        "tokens it made are ended."),
    "accounts.require": ("Where the box is ticked, an account with no second factor opens no other page "
                         "until it has turned one on; where it is not, that holds only of an administrator "
                         "who comes by the provider."),
    "accounts.reset": ("The account's second factor and its spare codes are gone, until its person turns one"
                       " on again; a break-glass mark it has is taken away. Its sessions are not ended."),
    "password": ("Your password is the new one from now on, and wherever else you are signed in you are "
                 "signed out."),
    "second-factor.off": ("Signing in, and every act that asks you to confirm it is you, no longer ask a code."
                          " Your spare codes are gone, and a break-glass mark with them; where a second factor"
                          " is required of you, no other page opens until you turn one on again."),
    "second-factor.begin": ("A key is made and shown this once, in the place of one not yet confirmed; it "
                            "counts only once you confirm it with a code."),
    "enrolment.make": ("The token is made and shown this once: it enrols as many machines as its uses, "
                       "within its hours."),
    "enrolment.machine": ("A token is made for one machine, one use and one hour, with the script that "
                          "machine runs."),
    "enrolment.machines": ("A key is made for that many machines and days, and shown this once, with the texts "
                           "that carry it. Whoever holds it can enrol a machine until it ends, is spent or is "
                           "withdrawn."),
    "output.set": ("Where On is ticked, what leaves goes to this address from now on, and with From the "
                   "beginning ticked what the server kept before now goes too; where On is not ticked, "
                   "sending stops. Where it is on already and the address is changed, what is still waiting "
                   "to be sent goes to the new address. Two things are still sent: a trial already asked, to"
                   " the address set here; and, first of all, an output that is on and is turned off, or "
                   "given another address, form, kind of destination or trust, is told of that change once, "
                   "at the address it had."),
    "output.trial": ("One trial event, which holds no line of any endpoint, is sent to the address that is "
                     "set, whether the output is on or off, at the server timer's next pass."),
    "case.collect": ("The endpoint is asked for these lines, and to tell the person at the machine before a "
                     "line leaves; the reason is kept as a note of this case. Where its agent never said "
                     "that it collects, or it sent no line yet, nothing is asked of it, and the case says "
                     "so."),
    "endpoint.move": ("The endpoint is in that group from now on. If it takes policies, that group's is "
                      "offered to it at its next beat, and its own engine judges it before it is taken."),
    "groups.make": ("The group is made with no endpoint and no policy; an endpoint is moved to it on its own"
                    " page."),
    "group.switch": "The group's next policy turns this rule off, or on again as its YAML says.",
    "group.threshold": ("The group's next policy judges the rule with this value, or with its YAML's own "
                        "where the field is left empty."),
    "group.add": "The group's next policy holds this rule as well, once the engine has judged it.",
    "group.remove-rule": "The group's next policy no longer holds this rule.",
    "group.beat": ("The group's next policy asks its endpoints to report this often, or as often as each "
                   "one's agent does by itself where the field is left empty."),
    "group.back": ("The group's next policy holds the document of the one chosen, and the history keeps them"
                   " all."),
    "group.place-add": ("The group's next policy names this place: it asks the group's endpoints of that "
                        "system to watch it and to tell of each reach by an AI agent. It prevents none."),
    "group.place-change": ("The group's next policy names the place by this path, with its names as chosen "
                           "here, in the place of the path and the choice it held."),
    "group.place-remove": ("The group's next policy no longer names this place, and no longer asks any "
                           "endpoint to watch it."),
    "group.notices": ("The group's next policy asks each of the group's machines to show the person there "
                      "this much of what is found."),
    "group.confirm": "The same act is done, as it was given, and makes the group's next policy.",
    "group.rename": "The group has this name from now on; its endpoints and its policies stay as they are.",
    "installation.confirm": "The act asked above is done, as its words above say.",
    "installation.certificate": ("This certificate is judged and tried, and then takes the place of the one "
                                 "in force: at once for new connections where this console serves one, else "
                                 "at the service's next start. The one in force is kept for the way back, in"
                                 " the place of the one kept before it. "
                                 "Where an authority signed it, new machines are no longer given this "
                                 "console's own certificate to trust it by."),
    "installation.pair": ("This certificate and its key are judged and tried, and then take the place of "
                          "those in force: at once for new connections where this console serves one, else "
                          "at the service's next start. Those in force are kept for the way back, in the "
                          "place of those kept before them. "
                          "Where an authority signed it, new machines are no longer given this console's own"
                          " certificate to trust it by."),
    "installation.request": ("A key is made and kept on this server, with a request to show an authority, in"
                             " the place of a request that waits; the certificate in force does not change."),
    "installation.back": ("The certificate before this one is judged and tried, and is then in force again: "
                          "at once for new connections where this console serves one, else at the service's "
                          "next start. The one in force now is kept in its place. "
                          "Where an authority signed it, new machines are no longer given this console's own"
                          " certificate to trust it by."),
    "installation.address": "The address, the port and the proxy take force at the service's next start.",
    "installation.trust": "Machines added from now on are given this to trust the console by.",
    "installation.letgo": "The trust is no longer kept, nor counted when a new certificate is judged.",
    "installation.restart": ("Every connection is cut, and this page answers again once the service has "
                             "started."),
    "provider.code": ("Another one-time code for this customer's first administrator is made and shown this "
                      "once; the one before no longer opens anything."),
    "provider.enter": ("You act inside this customer as an administrator until you leave it or your session "
                       "ends, and its record holds the reason; a customer you are in now is left first."),
    "provider.private": ("The customer's output may go to an address of a private network where the box is "
                         "ticked, and may not where it is not."),
    "provider.sso_private": ("The customer's sign-in provider may stand at an address of a private network "
                             "where the box is ticked, and may not where it is not."),
    "provider.customer": ("The customer is made, with a one-time code for its first administrator that is "
                          "shown this once."),
    "provider.operator": "A one-time code for a new operator is made and shown this once.",
    "provider.remove": ("The operator is removed, and every session of it is ended; a customer it is in is "
                        "left first, and that customer's record says so."),
    "provider.reset": ("The operator's second factor and its spare codes are gone; it opens no other page "
                       "until its person turns one on again. Its sessions are not ended."),
    "settings.sso_discover": ("The provider's addresses are fetched and shown here, and the record says so; "
                              "nothing is set."),
    "settings.sso_set": ("Single sign-on is set as this form gives it. Turning it on ends every session of "
                         "the organisation but this one, and only the break-glass accounts, those kept for "
                         "an emergency, then sign in by a password; turning it off, or changing its issuer, "
                         "ends every session of those who come by the provider. After a change of issuer an "
                         "account bound to the one before is refused until it is unbound on the Accounts "
                         "page."),
    "settings.sso_roles": ("The role table is this one from now on, in the place of the one before. Where a "
                           "roles claim is named, it is read at each sign-in through the provider, and a "
                           "person it gives no role is refused and their sessions are ended."),
    "settings.read_make": ("The token is made and shown this once: it reads the kinds ticked here, for the "
                           "days given.")}
PRIVATE_DO, SSO_PRIVATE_DO = "Set it for the output", "Set it for the sign-in provider"
REMOVE_ACCOUNT_DO = "Remove the account"
# U-4: the list of groups
GROUPS_LIST = "Groups"
GROUPS_SAY = "What its endpoints say of it"
GROUPS_SAID_NONE = "it holds no endpoint"
GROUPS_SAY_UNREAD = "What the endpoints say of their groups' policies could not be read."
LOG_GROUPS_UNREAD = ("what the endpoints say of their groups' policies could not be read (a failure of the "
                     "kind %s): the page says so; this is said once for each kind while the console runs "
                     "(ADR-0029 U-4)")
GROUP_ONE = "Group"
GROUP_POLICY_SINCE = "In force since"
GROUP_POLICY_NEVER = "no policy was made"
GROUP_MADE = "Group made"
GROUP_MADE_BY = "Group made by"


def group_said(state, count):
    """U-4: how many of a group's endpoints stand so with its policy, in the Overview's own words of it; V-4,
    W-3: those that say that the rules in force are not the policy's, in words of their own, on both pages."""
    if state == "not_policy":
        return "%d %s its rules in force are not the policy's" % (count, "says" if count == 1 else "say")
    return "%d %s" % (count, GLANCE_POLICY_SAID[state])


# U-5: a group's page: its sections, in the order they are used: each one's mark in the address, and its head
GROUP_SECTIONS = (("endpoints", GROUP_ENDPOINTS), ("policy", POLICY), ("places", PLACES_TITLE),
                  ("notices", "Notices"), ("remove", REMOVE_GROUP))
GROUP_ALL_LISTED = "Open them in the Endpoints list"
GROUP_FIRST = "Back to the first"
GROUP_MEMBERS_PAST = "No endpoint of this group stands past the place this page's address names."
GROUP_CHANGE = "Change the policy"
GROUP_CHANGE_SAYS = ("Each of these makes the group's next policy: the engine judges it here before it is "
                     "kept. It is offered to each endpoint that takes policies at its next beat, and the "
                     "endpoint's own engine judges it again before it is taken.")
# V-3: the one act of a group's page that changes another group's policy, apart from those of this one's
GROUP_COPY = "Change another group's policy"
GROUP_REMOVE_NONE = "The group holds %s: it is removed only when it holds none."
GROUP_REMOVE_LAST = "This cannot be undone: a group made later under the same name is another group."
POLICY_HISTORY_PAST = "No policy of this group is older than the place this page's address names."
FORM_AGAIN = "Go to the form of this act again"


def group_catalog(on, off):
    """U-5: the rules in force, in one line; each one stands beneath it."""
    return "The engine's rules: %d on, %d off" % (on, off)


def group_copies(name, others):
    """V-3: beside the copy's button: whose policy is replaced - the group chosen, by its name where only one
    can be - and by whose."""
    into = 'the group "%s"' % others[0]["name"] if len(others) == 1 else "the group chosen here"
    return ('The policy of %s is replaced: its next policy is the one of the group "%s", as it stands now. '
            'The policy of "%s" does not change.' % (into, name, name))


def group_copy_confirms(name, into):
    """V-3: the same in the copy's confirmation, which stands on the page of the group copied from."""
    return ('The policy copied is the one of the group "%s", and the group whose policy it replaces is "%s": '
            'the endpoints counted above are those of "%s".' % (name, into, into))


def group_copied(name, into):
    return ('The policy of the group "%s" is replaced by the one of the group "%s", as the act was given. '
            'The policy of "%s" does not change.' % (into, name, name))


def group_silent(count):
    return "%s of this group %s silent" % (many(count, "endpoint"), "is" if count == 1 else "are")


def group_broken(count):
    return "%s of this group %s a broken record" % (many(count, "endpoint"), "has" if count == 1 else "have")


def group_refused(count):
    return ("%s of this group refused a policy, or %s that the rules in force are not the policy's" % (
        many(count, "endpoint"), "says" if count == 1 else "say"))


def group_strange(count):
    return "%s of its policy %s no rule this console knows" % (many(count, "entry", "entries"),
                                                               "names" if count == 1 else "name")


def group_holds(count):
    """Why a group is not removed now."""
    return GROUP_REMOVE_NONE % many(count, "endpoint")


# --- the pages of administration (ADR-0029 Amendment AA) ------------------------------------------------------
# AA-2: each page's sections, in the order they are used: each one's mark in the page's address, and its head;
# the older heads stand as a head's title, as an act's own name or in "About this page"
AS_IT_STANDS = "How it stands now"
# AA-3: Accounts
CHANGE_ACCOUNT = "Change an account"
ACCOUNTS_SECTIONS = (("accounts", TITLES["accounts"]), ("add", ADD_ACCOUNT), ("change", CHANGE_ACCOUNT))
ACCOUNTS_ADMINISTRATORS = "Administrators"
FACTOR_OF_ALL, FACTOR_NOT_OF_ALL = "Required of every account", "Not required of every account"
ACCOUNT_SESSIONS = "Its sessions"
ADD_LOCAL_ACCOUNT = "Add an account that signs in by password"
BREAK_GLASS_ACT = "Mark an account as kept for an emergency, or take the mark away"
ACCOUNTS_CHANGE_READ_ONLY = ("Only an administrator changes another account here; this role reads the page and "
                             "changes nothing.")
ACCOUNTS_NONE = "This organisation holds no account."
ACCOUNTS_PAST = "No account stands past the place this page's address names."


def accounts_counted(count, whole):
    """AA-3: how many accounts; whole: whether the page holds every one of them - else only its own are counted,
    and it says so (rule 4)."""
    return "%d" % count if whole else "%d on this page, which does not hold them all" % count


# AA-4: Settings
SETTINGS_SECTIONS = (("time", "Time"), ("sso", SSO_TITLE), ("reading", "Reading tokens"),
                     ("installation", "What this installation says"), ("always", "What is always so"))
SETTINGS_TIME_ACT = "Set the organisation's time"
SSO_NEVER_SET = "Not set"
READ_ACT = "Make a reading token"
READ_TOKEN_MADE = "The token made now"
READ_ENDED_WHEN = "Ended, and by whom"
READ_STANDING_MORE = "More reading tokens are held than are listed here"
READ_PLAIN = {"live": "Good", "ended": "Ended", "past": "Past its end", "copy": "Ended by a copy",
              "date": "Ended by its date"}   # beside each its exact word, READ_STATES


def time_short(zone, week):
    """AA-4: the organisation's time as it is set, at a glance; time_said says it whole."""
    return "%s; a week begins on %s" % (zone, WEEKDAY_NAMES[week])


def read_good(count, most=None):
    """AA-4: how many reading tokens are good; most: only so many of them, the newest, were read for the
    page."""
    return "%d good" % count + ("" if most is None else " among the %d made last" % most)


# AA-5: Outputs
OUTPUT_SECTIONS = (("leaves", "What leaves"), ("output", "The output"), ("trial", "A trial"))
OUTPUT_ONE = "Output"
OUTPUT_NEVER_SET = "Not set"
OUTPUT_SENDS_TO = "Sends to"
OUTPUT_LAST_SENT = "Last sent"
OUTPUT_STANDING_KEY = "The output cannot be set here: this console was started without the server's key"
OUTPUT_STANDING_TOKEN = "The output's token cannot be opened now"
OUTPUT_STANDING_NO_TOKEN = "The output holds no token"
OUTPUT_TRIAL_NO = "No trial waits to be sent, and no answer of one is held."


def output_standing_failures(count):
    """AA-5: the output's failures in a row, as an alarm at the page's head."""
    return "The last try to send failed" if count == 1 else "The last %d tries to send failed" % count


# AA-6: the Activity record, and the installation's own
ACTIVITY_SECTIONS = (("chain", "The chain of its entries"), ("entries", "Entries"))
ACTIVITY_NEWEST = "Newest entry shown"
ACTIVITY_NUMBERS = "Entries shown"
ACTIVITY_CHAIN = "Their chain"
ACTIVITY_CHAIN_WHOLE, ACTIVITY_CHAIN_BROKEN = "Intact", "Broken"
ACTIVITY_STANDING = "The chain of the entries shown here is broken"
ACTIVITY_DONE = "What was done"
ACTIVITY_DIGEST = "Its digest"
ACTIVITY_BEFORE = "The digest of the entry before it"
ACTIVITY_PAST = "The record holds no entry older than the place this page's address names."


def activity_numbers(low, high):
    return "%d" % low if low == high else "%d to %d" % (low, high)


# AA-7: the installation
INSTALLATION_SECTIONS = (("authority", "A certificate by your own authority"),
                         ("pair", "A certificate and key you bring"), ("back", "The way back"),
                         ("address", "The address"), ("trust", "Trust"), ("restart", "Starting again"))
INSTALLATION_SERVED_HOW = "Served now"
INSTALLATION_HTTPS_CONSOLE = "HTTPS, by a certificate set on this console"
INSTALLATION_HTTPS_UNIT = "HTTPS, by the unit's own certificate"
INSTALLATION_HTTP = "Plain HTTP"
INSTALLATION_SERVED_UNREAD = "The certificate this console serves could not be read now."
INSTALLATION_AT = "Address"
INSTALLATION_ENROLLED = "Endpoints enrolled"
INSTALLATION_STEP = "Next step"
INSTALLATION_STEP_REQUEST = ("A request waits: take it to the organisation's authority, and bring the "
                             "certificate it gives")
CERTIFICATE_BRING_ACT = "Bring the certificate the authority gave"
INSTALLATION_STANDING_FELL = "At its last start this console could not take all of its settings, and fell back"
INSTALLATION_STANDING_STATE = "Nothing can be set here: this console was started without its state's folder"
INSTALLATION_STANDING_UNREAD = "The settings kept by this console could not be read, or cannot be believed"


def installation_at(listen, origin):
    """AA-7: where the console is reached now: the address it listens on, and the proxy it stands behind."""
    return listen if origin is None else "%s, behind the proxy at %s" % (listen, origin)


# --- the pages of Investigate (ADR-0029 Amendment AD) ---------------------------------------------------------
# AD-2: Search
SEARCH_FORM = "What to search for"
SEARCH_OTHERS = "More filters"
SEARCH_ASKED = "What was asked"
SEARCH_SAYS = "This says what this server holds, not what happened on an endpoint."
SEARCH_ROWS_NONE_OLDER = ("No row of this span older than those this search read before holds what was searched "
                          "for.")
KEPT_READ = "What was read of it"
CASE_ADD_ACT = "Add what this page shows"


def search_sections(source, adding):
    """AD-1, AD-2: the sections of a search that was made: what it found, by its source, and - where the page
    offers it - the adding of it to a case."""
    return (("found", SEARCH_LINES if source == "lines" else SEARCH_FINDINGS),) + (
        (("add", CASE_ADD),) if adding else ())


# AD-3: Cases
CASES_OPEN, CASES_CLOSED = "Open", "Closed"
CASES_MAKE_AT = "One is made beneath this list:"
CASES_PAST = "This organisation holds no case older than the place this page's address names."
CASE_HOLDS = "What it holds"


def cases_sections(may):
    return (("cases", TITLES["cases"]),) + ((("make", CASE_MAKE),) if may else ())


# AD-4: a case, its sections in the order a person works it; the last is the act that ends it, or, once it is
# closed, the one that begins another from it, for who may do it
CASE_SECTIONS = (("lines", CASE_ITEMS_LINES), ("findings", CASE_ITEMS_FINDINGS), ("runs", CASE_ITEMS_RUNS),
                 ("notes", CASE_NOTES), ("collections", COLLECT_TITLE), ("acts", CASE_ACTS),
                 ("export", CASE_EXPORT))
CASE_LAST = {"open": ("close", CASE_CLOSE), "closed": ("anew", CASE_ANEW)}
CASE_ARCHIVE_SAID = "Of what an archive holds, and what it does not:"
CASE_ITEMS_NONE_PAST = "None past the place this page's address names."


def case_sections(state, may):
    return CASE_SECTIONS + ((CASE_LAST[state],) if may else ())


# AD-5: Reports; AD-6: the timeline
REPORT_CUT_BY = "Its days are cut by"
TIMELINE_HELD = "What the server holds of it"
TIMELINE_NO_ROW = ("The server holds no row of this endpoint in this span; read it beside what is said of the "
                   "server's timer, above.")


def timeline_sections(adding):
    return (("held", TIMELINE_HELD),) + ((("add", CASE_ADD),) if adding else ())


# --- the provider's page, and a person's own (ADR-0029 Amendment AG) ------------------------------------------------
# AG-2, AG-3: the provider's page: its head, its sections, and what a customer's row says of a private network
CUSTOMERS = "Customers"
CUSTOMERS_ALARMED = "Holding an alarm"
CUSTOMERS_SILENT = "With a silent endpoint"
CUSTOMERS_UNREAD = "Not read"
PROVIDER_SECTIONS = (("customers", CUSTOMERS), ("add", ADD_CUSTOMER), ("operators", OPERATORS),
                     ("codes", OPERATOR_CODES), ("change", "Change an operator"))
# AG-4: the provider's report
PROVIDER_TIME_ACT = "Set the provider's own time"


def customers_counted(count, whole):
    """AG-2: how many customers; whole: whether the page lists every one - else its own alone are counted, and it
    says so (rule 4): after a search, and on a page that others stand before or behind."""
    return "%d" % count if whole else "%d on this page, which may not hold them all" % count


def customers_among(count, read, listed, whole):
    """AG-2: how many of the customers read are so: one not read is in no count, and it says so (rule 4)."""
    return customers_counted(count, whole) if read == listed else (
        "%d of the %d read" % (count, read) if whole else
        "%d of the %d read on this page, which may not hold them all" % (count, read))


def operators_most(count):
    """AI-3: the list of operators holds as many as one page shows: whether there are more is not read, and is said."""
    return "These are the first %d operators by name, the most this page shows: it may not hold them all." % count


def customers_unread(count):
    return "1, and its row says why" if count == 1 else "%d, and the row of each says why" % count


def private_state(allowed):
    return "allowed" if allowed else "not allowed"
