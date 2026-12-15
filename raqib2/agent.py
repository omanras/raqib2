"""The agent's sending (ADR-0004 decisions 1, 2 and 6, with Amendment A): the endpoint's side, the standard library
alone. It imports nothing of raqib2/server/ and nothing of the engine; it reads the engine's own event file and
never writes it.

Enrolment: `raqib2 agent enrol --server URL (--token TOKEN | --token-file FILE | RAQIB2_TOKEN) [--name NAME]
[--ca FILE]` gives the token, a name (the machine's own unless said), the system and the engine's version; the
credential the server answers is kept in a file of its own, CREDENTIAL. A-4: the agent refuses a home, a credential
or a state file that is not its user's own, is a link, or is open wider than 0700 and 0600 (measured on Linux). On
Windows (ADR-0010 decision 3, A-2, Amendment B) it refuses a home or a file of it that is a link, whose owner is not
trusted (the system, administrators, the installer service, the machine's administrator or the account it runs as),
whose list lets anyone else write or read it, or whose list cannot be read (the system's code said); a home it makes
there is given a list of its own, cut from above, before the server is asked; its code's folder and the
interpreter's are judged whole at `status` (raqib2/winlist.py). A temporary file is made new and alone; the server's
address is judged at every load as at enrolment.

The wire: https alone, its certificate and its name verified by the system's own store or by --ca FILE; plain
http for a loopback address alone. No redirect is followed. A request carries the credential and no cookie.

Identity (ADR-0007 decision 1): at enrolment and in every beat the agent says its machine - its host name, its
system and that system's version, and each interface that is up and is not the loopback, with its hardware address
and its IPv4 and IPv6 addresses - read from the system's own files and calls, the standard library alone, running no
command; bounded (IDENTITY_INTERFACES interfaces, IDENTITY_ADDRESSES addresses each, each text bounded). What
cannot be read is said in its list "not read", never left out in silence. On Linux: the host name by the system's
call, /etc/os-release and the kernel's release, /sys/class/net (flags, hardware address), the kernel's own netlink
socket for IPv4 and /proc/net/if_inet6 for IPv6. On Windows (ADR-0010 decision 7, A-4): the system's version by
platform's own reading, the interfaces by the system's call GetAdaptersAddresses (raqib2/winnet.py; ADAPTERS where a
test gives what was read); whether a device is behind one is said as not told, but for a tunnel. On another system
the interfaces are said as not read. ADR-0007 A-4 and A-5: the interfaces with a device behind them (on Linux, a device entry under
/sys/class/net) come first, then the others, and each says which; whatever a bound cuts is counted in a line of its
own; an address is sent with no zone. The identity is sent whole at enrolment and when it changes, and otherwise
as its digest; the server answers "wanted" where it holds another, and it is sent whole again. The address the
agent reaches the console from - the local address of its own connection, by the socket's own word - is said in
every beat.

ADR-0009 decisions 1 and 2: of the engine's lines, one travels whole where it carries an alarm - a kind of
ALARM_KINDS (the one list, which the console's Findings page reads too: ADR-0003 B-5), a line that says alarm:
true, a line that is no event of a run at all, and a line whose prev is not of the chain's shape (a break to be,
shown with its bytes); every other line - a tree, a note, the watch's own lines, the engine's heartbeat - travels
as its digest alone, in its place in the run (digest_entry). The server checks each against the run's chain and
stores nothing of it; the line stays in the engine's file, on the endpoint.

Sending: `raqib2 agent run [--once]` opens the engine's file once for a pass and reads every batch from that open
file (A-7); the cursor - the file (its device, its number, a digest of its first bytes), the place in it, the
count of lines passed and the run (an id the agent makes when it begins a file) - is kept in the state file,
STATE. The cursor follows the server's count, never its own; a count beyond what this agent sent is a gap, and a
new run begins. A file cut short, replaced or gone is a gap; a file not there, or not readable, is said in every
beat and by status for as long as it lasts (A-2); a gap found is said before the backlog is sent. Offline, the
agent holds no more than a batch in memory and asks again after a wait that grows to WAIT_MOST, with a random
part; a wait the server asks is kept. What the server bounds is checked before anything is sent (A-11).

ADR-0012 decision 7: a beat may carry what the endpoint's service says of its policy (step's said: takes, off,
refused; ADR-0014 E-4: places, places_more, places_other; B-0: not_policy) - `agent run` alone says none of it, as
before; the word its answer names is kept in Agent.answered (None
where it names none: keep what is held). A request may be bounded in its answer's bytes and in its whole time (send's
most and seconds: the policy's document). The policy held and the endpoint's own record (POLICY_HELD, POLICY_RECORD)
are private files of the home, judged at every load as its others; raqib2/policy.py and raqib2/service.py take it.

ADR-0021 (P8.1): an agent whose service said `collects` (raqib2/service.py, where its road to the person stands) reads a
collection's request in its beat's answer and gives one part of it a pass after its lines, in POST /api/v1/collected
(raqib2/collection.py); `agent run` alone never says it and is never asked.

`raqib2 agent status` says, from the state file alone: enrolled to which server and as what name, last sent, the
server's last answer, lines waiting, the engine's file, the last fault. A credential withdrawn is "not enrolled
any more". now() is the one function that reads a clock, and sleep() the one that waits: tests replace both, and
give the agent a transport that calls the app in process; mono() alone reads the clock that only goes forward, for
a request's bound (ADR-0012).
"""

import base64
import calendar
import hashlib
import http.client
import importlib.metadata
import ipaddress
import json
import os
import platform
import random
import re
import secrets
import socket
import ssl
import stat
import struct
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

from raqib2 import collection, winlist, winnet

API = "/api/v1/"
STATE, CREDENTIAL, SERVICE = "state.json", "credential", "service.json"   # SERVICE: the endpoint's service's
# ADR-0012 decisions 7, 8: the policy held, and the endpoint's own record of each policy taken, and (C-6) apart of
# each refused (each with the one older file kept at its turning over): private files of the agent's home, judged
# at every load as its others
POLICY_HELD, POLICY_RECORD, POLICY_RECORD_OLDER = "policy.json", "policy-record.jsonl", "policy-record.older.jsonl"
POLICY_REFUSED, POLICY_REFUSED_OLDER = "policy-refused.jsonl", "policy-refused.older.jsonl"
PRIVATE = (STATE, CREDENTIAL, SERVICE, POLICY_HELD, POLICY_RECORD, POLICY_RECORD_OLDER, POLICY_REFUSED,
           POLICY_REFUSED_OLDER)
SERVICE_FRESH = 15   # ADR-0005 A-4: seconds past which the service's word that the engine runs is said as not known
ENGINE_NOT_KNOWN = 4   # ADR-0005 A-4: what `agent status` ends with, enrolled, where the engine is not known to run
NO_SERVICE = "no service of this endpoint has written in its home: whether the engine's watch runs is not known"
HOME = os.path.join(os.path.expanduser("~"), ".raqib2-agent")
EVENTS = os.path.join(os.path.expanduser("~"), ".raqib", "host", "events.jsonl")   # the engine's own (watch --host)
TOKEN_VARIABLE = "RAQIB2_TOKEN"   # A-4: the token may come from this variable of the environment
LINES_MOST = 500               # decision 3: the lines of one request
BODY_MOST = 1024 * 1024        # decision 3: the bytes of one request
ENVELOPE = 4096                # what a body holds beside its lines
LINE_MOST = (BODY_MOST - ENVELOPE) // 4 * 3   # the longest line one request carries, as base64
BEAT, BEAT_LEAST, BEAT_MOST = 60, 10, 3600   # decision 4: seconds
WORD, NAME, LIST_MOST = 64, 200, 64          # what the server bounds of a beat (A-11)
# ADR-0005 B-1: the last line of a list of what the endpoint cannot see that its bound cut; the console reads its count
LEFT_OUT = "%d more named, left out of the beat by its bound of " + "%d lines" % LIST_MOST
POLL = 2                       # seconds between two looks at the engine's file, when all went well
WAIT_FIRST, WAIT_MOST = 5, 300   # decision 6: the wait after a failure grows to five minutes
HEAD = 4096                    # the first bytes of the file a cursor keeps a digest of
GAPS_MOST = 64                 # the gaps kept to be said; past them one more says how many were dropped
WAITING_BYTES = 64 * 1024 * 1024   # A-7: the backlog read to count the lines waiting; past it, "more than"
TIMEOUT = 30                   # seconds one wait of a request's socket takes at most
REQUEST_SECONDS = 60           # ADR-0012 C-3: the whole of a request, at most, on every road
ANSWER_MOST = 1024 * 1024
NOT_ENROLLED = "not enrolled any more"
# ADR-0009 decision 1 and ADR-0003 B-5, one list in one place: the kinds of the engine's lines that carry an alarm
# (its findings and its holes) - those the console's Findings page holds (web.ALARM_KINDS is this list).
ALARM_KINDS = ("finding", "source-finding", "hole")
# ADR-0009 A-3, one list in one place: the kinds of the engine's lines known to carry no alarm (decision 2's: a tree,
# a note, the watch's own lines, the engine's heartbeat). A line of any other kind - an alarm's, or one this list does
# not know - travels whole and is kept: a kind the engine adds is whole until it is listed here.
QUIET_KINDS = ("tree", "note", "watch", "heartbeat")
N_MOST = 2 ** 63 - 2          # A-6: the one bound of a line's n, the agent's and the server's
REFUSED_MOST = 200            # A-6: the bytes of the server's reason for a line it refused, passed as a gap
FIRST = "first"                # the engine's prev of a run's first line (its H-1)
SHA256 = re.compile(r"[0-9a-f]{64}\Z")
# ADR-0001 D-6: the system whose protection of the agent's home and files is judged - os.name, as the agent reads
# it; a test sets it ("nt", "posix") to read the other system's words. ADR-0010 decision 3, A-2, Amendment B: on
# Windows who may write the agent's folder, its files and its code, and who may read its home, its state and its
# credential, is the system's access lists, read and judged by winlist.judge_path; a list that cannot be read is a
# refusal (B-1). The seams: READ_LIST (the reader of a path's list, (text, owner, fault)), OWN (the account the
# process runs as, (sid, fault)), MAKE_HOME (a home made with its list closed in the one call that makes it, D-11,
# (path, accounts) -> None or the fault); None is the system's own (winlist.read_whole, winlist.own_account,
# winlist.make_closed).
SYSTEM = os.name
READ_LIST = OWN = MAKE_HOME = None
CODE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # the folder the agent's code is imported from
CODE_MOST = 20000   # B-3: the things beneath the code's folder and the interpreter's judged, at most
# ADR-0010 B-1: no road says these words - a list that cannot be read is a refusal; the tests hold that none does
PROTECTION_NOT_JUDGED = "the protection of its files: not judged"
# ADR-0001 E-2: what `agent enrol` says of the credential's file, true on each system - write_private() gives it the
# mode 0600 where the system has modes; on Windows it is born in a home whose list is cut (B-4), and judged written
KEPT_MODE = "(mode 0600)"
KEPT_LIST = "(its list judged: none but the system, administrators and the account it runs as may read it)"
WITHDRAW_KEPT = ("the credential the server issued could NOT be removed from %s (%s): remove it, withdraw it on this "
                 "endpoint's page in the console, then enrol again, with a token")
WITHDRAW = ("the credential the server issued is removed from this endpoint: withdraw it on this endpoint's page in "
            "the console, then enrol again, with a token")
WITHDRAW_UNWRITTEN = ("the credential the server issued was never written on this endpoint: withdraw it on this "
                      "endpoint's page in the console, then enrol again, with a token")
NAME_ENROLLED = ("the server refused the enrolment: an endpoint of this name is enrolled in the organisation already "
                 "- perhaps by an earlier try of this enrolment whose answer was lost. An administrator withdraws "
                 "that endpoint's credential on its page in the console; then enrol again, with a token")


class Fault(Exception):
    """A refusal or a fault of the agent's own, in words."""


class Withdrawn(Exception):
    """The server said the credential is withdrawn: not enrolled any more."""


class Unreachable(Exception):
    """The server could not be reached."""


class Wait(Exception):
    """The server asked a wait, of these seconds."""


def now():
    """The agent's clock: the one function of the agent that reads one."""
    return time.time()


def sleep(seconds):
    """The agent's wait: the one function of the agent that waits."""
    time.sleep(seconds)


def mono():
    """ADR-0012 decision 7: the agent's clock that only goes forward - the one it reads, a request's bound alone."""
    return time.monotonic()


def written(t):
    return time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime(t)) + ".%03dZ" % (int(t * 1000) % 1000)


def parse_written(text):
    """A time as written() writes it (and as the engine writes its own heartbeat: ISO 8601 in UTC, a fraction of a
    second, Z), as seconds of the wall clock; None where it is not one."""
    found = re.fullmatch(r"(\d{4})-(\d\d)-(\d\d)T(\d\d):(\d\d):(\d\d)\.(\d{1,6})Z", text) if isinstance(
        text, str) else None
    if not found:
        return None
    parts = [int(part) for part in found.groups()[:6]]
    try:
        whole = calendar.timegm(time.struct_time((parts[0], parts[1], parts[2], parts[3], parts[4], parts[5], 0, 0, 0)))
    except (ValueError, OverflowError):
        return None
    if not (1 <= parts[1] <= 12 and 1 <= parts[2] <= 31 and parts[3] < 24 and parts[4] < 60 and parts[5] < 62):
        return None
    return whole + int(found.group(7)) / 10 ** len(found.group(7))


def server_url(text):
    """Decision 1: an https address, or plain http to a loopback address alone; scheme and host, nothing after."""
    parts = urllib.parse.urlsplit(text if isinstance(text, str) else "")
    if not parts.hostname or "@" in parts.netloc or parts.path not in ("", "/") or parts.query or parts.fragment:
        raise Fault("the server: the console's address, scheme and host alone, as https://console.example")
    if parts.scheme == "http":
        try:
            loopback = ipaddress.ip_address(parts.hostname).is_loopback
        except ValueError:
            loopback = False
        if not loopback:
            raise Fault("the server: plain http is taken for a loopback address alone; give an https address")
    elif parts.scheme != "https":
        raise Fault("the server: an https address")
    return parts.scheme + "://" + parts.netloc


def text_problem(value, bound, what):
    """What the server would refuse of a text it bounds (A-11), or None."""
    if not isinstance(value, str) or not value or any(ord(ch) < 32 or ord(ch) == 127 for ch in value):
        return "%s: a text with no control character" % what
    if len(value.encode("utf-8", "replace")) > bound:
        return "%s: at most %d bytes" % (what, bound)
    return None


def protection_judged():
    """ADR-0001 D-6, ADR-0010 decision 3: whether the protection of the agent's folder and files is judged on this
    system - by their POSIX owner and modes, or on Windows by their owner and list."""
    return SYSTEM in ("posix", "nt")


def own_account():
    """ADR-0010 B-2: (the SID of the account this process runs as, None) or (None, the fault)."""
    try:
        return (OWN or winlist.own_account)()
    except Exception as exc:   # a reader of a test's that raised: not read, nothing widened
        return None, type(exc).__name__


RUNNING = object()   # judged(): the account this process runs as (B-2); None: the system and administrators alone


def judged(path, widest, secret=True, cut=False, own=RUNNING):
    """A-4: a folder or a file of the agent's: no link; on POSIX its user's own, open no wider than widest; on
    Windows (ADR-0010 A-2, B-1 to B-5) by winlist.judge_path - no link or point of reparse, its owner trusted, its
    list letting nobody else write it, nor, where secret, read it; where cut, its list cut from above; a list that
    cannot be read refused. A refusal is a Fault, in the same shape on each system."""
    if SYSTEM != "nt":
        st = os.lstat(path)
        if stat.S_ISLNK(st.st_mode):
            raise Fault("%s is a link: refused" % path)
        if st.st_uid != os.getuid():
            raise Fault("%s is not this user's own: refused" % path)
        if st.st_mode & 0o777 & ~widest:
            raise Fault("%s is open wider than %o (it is %o): refused" % (path, widest, st.st_mode & 0o777))
        return
    if own is RUNNING:
        own, _fault = own_account()
    answer, _text, _owner = winlist.judge_path(path, secret=secret, own=own, cut=cut, reader=READ_LIST)
    if answer is not None:
        raise Fault("%s %s: refused" % (path, answer))


def home_made(folder):
    """ADR-0010 B-4, D-11: a folder of the agent's (its home, the engine's home) made where it is not, 0700; on
    Windows made with its list closed to the system, administrators and the account this runs as, inheritance cut, in
    the one call that makes it. Then judged: no one
    else may write or read it, and on Windows its list must be so cut."""
    if not os.path.lexists(folder):
        if SYSTEM != "nt":
            os.makedirs(folder, mode=0o700)
        else:   # D-11: made with its list closed in the one call that makes it; nothing is left where that fails
            own, fault = own_account()
            if own is None:
                raise Fault("%s: the account this runs as could not be read (%s): not made: refused" % (folder, fault))
            parent = os.path.dirname(folder)
            if parent and not os.path.isdir(parent):   # G-8: never made here with an inherited list
                raise Fault("%s: the folder above it, %s, is not there: nothing is made: refused" % (folder, parent))
            fault = (MAKE_HOME or winlist.make_closed)(folder, (winlist.SYSTEM_SID, winlist.ADMINISTRATORS_SID, own))
            if fault is not None:
                raise Fault("%s could not be made with its list closed (%s): nothing is made: refused" % (
                    folder, fault))
    judged(folder, 0o700, cut=True)


def code_folders():
    """ADR-0010 B-3: our code's folder and, where the bundle has one beside it, the interpreter's (python/)."""
    beside = os.path.join(os.path.dirname(CODE), "python")
    return [CODE] + ([beside] if os.path.isdir(beside) and not os.path.islink(beside) else [])


def interpreter_words():
    """D-11: None where the interpreter running this code is the bundle's own beside it (python/), else the words."""
    beside = os.path.join(os.path.dirname(CODE), "python")
    here = os.path.dirname(os.path.abspath(sys.executable or "?"))
    if os.path.normcase(here) == os.path.normcase(beside):
        return None
    return ("the interpreter that runs this code (%s) is not the bundle's own beside it: its folder is not judged"
            % (sys.executable or "not known"))[:NAME]


def code_judged(folders=None, say=None, own=RUNNING):
    """ADR-0010 B-3: on Windows, the code's folder and the interpreter's judged whole - each folder and file beneath,
    by its own list (nobody else may write it; a folder's inherit-only entries judged too); a link refused. folders:
    those of the code this runs (code_folders()), or those the install copied (C-4). Returns the count judged; 0 on
    another system. own: G-4 - the install judges the code it copied as the service will, with own=None (the system
    and administrators alone)."""
    if SYSTEM != "nt":
        return 0
    if folders is None and say is not None and interpreter_words():
        say(interpreter_words())

    def unlisted(exc):   # D-11: a folder that cannot be listed is a refusal, never passed over
        raise Fault("%s could not be listed (%s): what is beneath it is not judged: refused" % (
            getattr(exc, "filename", None) or "a folder of the code", type(exc).__name__))
    count = 0
    for top in (code_folders() if folders is None else folders):
        judged(top, 0o755, secret=False, own=own)
        count += 1
        for base, folders, names in os.walk(top, onerror=unlisted):
            folders.sort()
            for name in sorted(folders) + sorted(names):
                count += 1
                if count > CODE_MOST:
                    raise Fault("%s holds more than %d things, which are not all judged: refused" % (top, CODE_MOST))
                judged(os.path.join(base, name), 0o755, secret=False, own=own)
    return count


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def transport_for(server, ca=None):
    """The wire: a function (method, url, headers, body) -> (status, body). https verifies the certificate and the
    server's name by the system's own store, or by the file ca; no proxy for plain http (a loopback address); no
    redirect is followed. ADR-0012 C-3: one bound of time over the whole of every request (REQUEST_SECONDS unless
    given) - the connecting, the handshake, the answer's first line and headers, its body - and a watchdog that ends
    the request's connections at the bound whatever the far side does (as the console's output holds its one bound).
    E-2: what a request holds is its own (its connections, its lock, its bound; this thread's request alone, never
    the transport's); each connection is held from the moment it is made, before any handshake, and one made after
    the bound has passed is ended at once; each wait - the connecting, the handshake, the first line and headers,
    each read of the body - is given only what is left of the bound; the ending and the closing hold the request's
    one lock. ADR-0012 F-2: the address a request went out from is the request's own (held in it, and read after it
    by the thread that sent it, as send.local), never the transport's."""
    local = threading.local()   # E-2: the request this thread sends - its own

    def hold(sock):
        """A connection of this thread's request, held for its watchdog; one made after its bound is ended at once."""
        request = getattr(local, "request", None)
        if request is None:
            return
        with request["lock"]:
            request["held"].append(sock)
            late = request["ended"].is_set() or mono() >= request["deadline"]
        if late:
            end_socket(sock)
            raise TimeoutError("a connection was made after the request's bound had passed: ended at once")
        left_given(sock, request)

    def left_given(sock, request):
        try:
            sock.settimeout(max(0.001, request["deadline"] - mono()))
        except OSError:
            pass

    def recording(base):
        class Recording(base):
            """ADR-0007 A-5: the connection's own local address, by its socket's word; C-3, E-2: its socket held by
            the request's watchdog from the moment it is made, and each of its waits given what is left."""

            def __init__(self, *args, **kwargs):
                super().__init__(*args, **kwargs)
                made = self._create_connection

                def held(address, timeout=None, *given, **more):
                    request = getattr(local, "request", None)
                    if request is not None:
                        left = request["deadline"] - mono()
                        timeout = max(0.001, min(timeout, left) if isinstance(timeout, (int, float)) else left)
                    sock = made(address, timeout, *given, **more)
                    hold(sock)
                    return sock
                self._create_connection = held

            def connect(self):
                super().connect()
                try:
                    address = str(self.sock.getsockname()[0]).split("%")[0] or None
                except (OSError, IndexError, TypeError, AttributeError):
                    address = None
                request = getattr(local, "request", None)
                if request is not None:   # F-2: the request's own
                    request["local"] = address

            def getresponse(self):
                request = getattr(local, "request", None)
                if request is not None and self.sock is not None:   # E-2: the first line and headers: what is left
                    left_given(self.sock, request)
                return super().getresponse()
        return Recording

    context = ssl.create_default_context(cafile=ca) if server.startswith("https:") else None
    if context is not None:
        class Held(ssl.SSLSocket):
            """E-2: the request's TLS connection, held by its watchdog before its handshake (the socket it is made
            from gives its number over to it), and the handshake given what is left of the bound."""

            def do_handshake(self, *given, **more):
                hold(self)
                return super().do_handshake(*given, **more)
        context.sslsocket_class = Held

    class Https(urllib.request.HTTPSHandler):
        def do_open(self, http_class, req, **kwargs):
            return super().do_open(recording(http_class), req, **kwargs)

    class Http(urllib.request.HTTPHandler):
        def do_open(self, http_class, req, **kwargs):
            return super().do_open(recording(http_class), req, **kwargs)

    handlers = [NoRedirect()]
    if server.startswith("https:"):
        handlers.append(Https(context=context))
    else:
        handlers += [urllib.request.ProxyHandler({}), Http()]
    opener = urllib.request.build_opener(*handlers)

    def send(method, url, headers, body, most=ANSWER_MOST, seconds=None):
        """most: the bytes of the answer read at most (past them, read as no answer); seconds: the bound of the whole
        request (REQUEST_SECONDS where it is not given) - past it a TimeoutError, whatever stage it was in."""
        seconds = REQUEST_SECONDS if seconds is None else seconds
        request_ = {"held": [], "lock": threading.Lock(), "ended": threading.Event(), "closed": False,
                    "deadline": mono() + seconds, "local": None}
        local.request, local.last = request_, None

        def shut():
            """The watchdog: under the request's own lock, its own connections ended - never once it is closed."""
            with request_["lock"]:
                request_["ended"].set()
                if request_["closed"]:
                    return
                for sock in list(request_["held"]):
                    end_socket(sock)
        watchdog = threading.Timer(seconds, shut)
        watchdog.daemon = True
        request = urllib.request.Request(url, data=body, headers=headers, method=method)
        watchdog.start()
        try:
            try:
                got = opener.open(request, timeout=max(0.5, min(TIMEOUT, seconds)))
                status = got.status
            except urllib.error.HTTPError as exc:
                got, status = exc, exc.code
            try:
                data = read_bounded(got, most, request_["deadline"], waits=lambda: [
                    left_given(sock, request_) for sock in list(request_["held"])])
            finally:
                watchdog.cancel()
                with request_["lock"]:   # E-2: the closing and the ending hold one lock
                    request_["closed"] = True
                    got.close()
        except (OSError, http.client.HTTPException, ValueError):
            if request_["ended"].is_set() or mono() >= request_["deadline"]:
                raise TimeoutError("the request was not answered whole within its bound of %g s" % seconds) from None
            raise
        finally:
            watchdog.cancel()
            with request_["lock"]:
                request_["closed"] = True
            local.request, local.last = None, request_["local"]   # F-2: this thread's request's own
        if request_["ended"].is_set():
            raise TimeoutError("the request was not answered whole within its bound of %g s" % seconds)
        return status, data

    class Sent:
        """The wire, called as send(method, url, headers, body, most, seconds); its .local the address the last request
        of the thread that reads it went out from (F-2): the request's own, never another thread's."""

        def __call__(self, method, url, headers, body, most=ANSWER_MOST, seconds=None):
            return send(method, url, headers, body, most=most, seconds=seconds)

        @property
        def local(self):
            return getattr(local, "last", None)
    return Sent()


def end_socket(sock):
    """C-3, E-2: a request's own connection ended, both ways, from the watchdog's thread: whatever waits on it ends.
    By the socket object itself - one closed since has no number, and nothing of another's is touched; it is not
    closed here (its own request closes it)."""
    try:
        sock.shutdown(socket.SHUT_RDWR)
    except (OSError, ValueError):
        pass


def read_bounded(stream, most, deadline=None, waits=None):
    """An answer's bytes, most + 1 at most; with a deadline (mono()'s), read in parts and given up as a TimeoutError
    once it passes; waits (E-2): called before each part, to give each wait of the socket what is left of it."""
    if deadline is None:
        return stream.read(most + 1)
    data, read = b"", getattr(stream, "read1", None) or stream.read   # read1: what one wait of the socket gives
    while len(data) <= most:
        if mono() > deadline:
            raise TimeoutError("the answer was not read whole within its bound")
        if waits is not None:
            waits()
        part = read(min(65536, most + 1 - len(data)))
        if not part:
            break
        data += part
    return data


def refused_words(exc):
    """ADR-0005 B-2: the words of a console's certificate this agent refused (not verified by the system's store or
    by --ca, or not for the server's name), or None for any other fault of the wire."""
    reason = getattr(exc, "reason", exc)
    if isinstance(reason, ssl.SSLCertVerificationError):
        said = " ".join(str(reason.verify_message or reason).split())[:NAME]
        return "the console's certificate is refused by this agent: %s" % said
    return None


def engine_version():
    try:
        return importlib.metadata.version("raqib")[:WORD]
    except importlib.metadata.PackageNotFoundError:
        return "not installed"


def system():
    return (platform.system() or "unknown").lower()[:WORD]


IDENTITY_INTERFACES, IDENTITY_ADDRESSES = 16, 8   # ADR-0007 decision 1: the bounds of what an endpoint says of itself
IDENTITY_NOT_READ = 32                           # the lines of what it could not read (and one that counts more)
NET_ENTRIES_MOST, INET6_MOST = 256, 256 * 1024   # A-4: the entries of /sys/class/net, the bytes of if_inet6 read
SYS_NET, IF_INET6, OS_RELEASE = "/sys/class/net", "/proc/net/if_inet6", "/etc/os-release"
IFF_UP, IFF_LOOPBACK = 0x1, 0x8
MAC = re.compile(r"[0-9a-f]{2}(:[0-9a-f]{2}){5,19}\Z")


def bounded(text, most=NAME):
    """A text cut to most bytes of UTF-8, with no control character; None where nothing is left."""
    if not isinstance(text, str):
        return None
    text = "".join(ch for ch in text if ord(ch) >= 32 and ord(ch) != 127).strip()
    text = text.encode("utf-8", "replace")[:most].decode("utf-8", "ignore")
    return text or None


def read_small(path, most=4096):
    with open(path, "rb") as handle:
        return handle.read(most).decode("utf-8", "replace")


def netlink_ipv4(limit=64):
    """{interface index: [IPv4 addresses]} by the kernel's own netlink socket (RTM_GETADDR): a socket's call, no
    command. OSError where the system gives no such socket."""
    rtm_getaddr, rtm_newaddr, nlmsg_done, nlmsg_error = 22, 20, 3, 2
    with socket.socket(socket.AF_NETLINK, socket.SOCK_RAW, 0) as link:
        link.settimeout(2)
        link.bind((0, 0))
        link.send(struct.pack("=IHHII", 24, rtm_getaddr, 0x1 | 0x300, 1, 0) + struct.pack("=BBBBI", socket.AF_INET,
                                                                                          0, 0, 0, 0))
        found = {}
        for _ in range(limit):
            data, at = link.recv(65536), 0
            if not data:
                return found
            while at + 16 <= len(data):
                length, kind = struct.unpack_from("=IH", data, at)
                if length < 16 or kind == nlmsg_done:
                    return found
                if kind == nlmsg_error:
                    raise OSError("netlink said an error")
                if kind == rtm_newaddr and length >= 24:
                    index = struct.unpack_from("=I", data, at + 20)[0]
                    place, end, local, address = at + 24, min(at + length, len(data)), None, None
                    while place + 4 <= end:
                        size, what = struct.unpack_from("=HH", data, place)
                        if size < 4:
                            break
                        value = data[place + 4:place + size]
                        if what == 2 and len(value) == 4:
                            local = socket.inet_ntoa(value)
                        elif what == 1 and len(value) == 4:
                            address = socket.inet_ntoa(value)
                        place += (size + 3) & ~3
                    if local or address:
                        found.setdefault(index, []).append(local or address)
                at += (length + 3) & ~3
        return found


def ipv6_of(path=IF_INET6, nots=None):
    """{interface name: [IPv6 addresses]} from the kernel's own file; past INET6_MOST bytes, said in nots."""
    found = {}
    text = read_small(path, INET6_MOST + 1)
    if len(text.encode("utf-8", "replace")) > INET6_MOST:
        text = text[:text.rfind("\n", 0, INET6_MOST) + 1]
        if nots is not None:
            nots.append("its IPv6 addresses: %s is longer than %d bytes; what is past it is not read" % (
                path, INET6_MOST))
    for line in text.splitlines():
        parts = line.split()
        if len(parts) >= 6 and re.fullmatch(r"[0-9a-f]{32}", parts[0]):
            found.setdefault(parts[5], []).append(str(ipaddress.IPv6Address(bytes.fromhex(parts[0]))))
    return found


def os_version(path=OS_RELEASE):
    """The system's version: its release's own name (os-release) and the kernel's release."""
    pretty = None
    try:
        for line in read_small(path, 16384).splitlines():
            if line.startswith("PRETTY_NAME="):
                pretty = line.partition("=")[2].strip().strip("\"'")
    except OSError:
        pretty = None
    kernel = platform.release() or None
    if pretty and kernel:
        return "%s (kernel %s)" % (pretty, kernel)
    return pretty or kernel


ADAPTERS = None   # ADR-0010 decision 7: the reader of Windows' adapters: None, the system's (winnet.read)


def windows_version(ver=None, edition=None):
    """The system's version on Windows, by platform's own reading: its release, its version and its edition."""
    release, version, _pack, _kind = platform.win32_ver() if ver is None else ver
    if edition is None:
        edition = platform.win32_edition()
    return " ".join(part for part in (release, version, edition) if part) or None


def windows_interfaces(nots):
    """ADR-0010 decision 7, A-4: the interfaces that are up and are not the loopback, by the system's list of
    adapters, bounded as on Linux; what cannot be read or told is said in nots."""
    records, fault, notes = (ADAPTERS or winnet.read)()
    nots.extend(notes)
    if fault is not None:
        nots.append("its interfaces: the system's list of adapters could not be read (%s)" % fault)
        return []
    up = []
    for entry in winnet.interfaces(records):
        name = bounded(entry["name"], WORD)
        if name is None:
            nots.append("an interface whose name is no text: left out")
            continue
        mac = entry["mac"] if isinstance(entry["mac"], str) and MAC.match(entry["mac"]) else None
        if mac is None:
            nots.append("the interface %s: no hardware address is given by the system" % name)
        ipv4, ipv6 = entry["ipv4"], entry["ipv6"]
        if len(ipv4) + len(ipv6) > IDENTITY_ADDRESSES:
            nots.append("the interface %s: %d addresses more, left out by the bound of %d" % (
                name, len(ipv4) + len(ipv6) - IDENTITY_ADDRESSES, IDENTITY_ADDRESSES))
            ipv4 = ipv4[:IDENTITY_ADDRESSES]
            ipv6 = ipv6[:IDENTITY_ADDRESSES - len(ipv4)]
        up.append({"name": name, "mac": mac, "device": entry["device"], "ipv4": ipv4, "ipv6": ipv6})
    if any(entry["device"] is None for entry in up):
        nots.append(winnet.DEVICE_NOT_TOLD)
    up.sort(key=lambda e: (e["device"] is not True, e["name"]))   # A-5: those with a device behind them first
    if len(up) > IDENTITY_INTERFACES:
        nots.append("%d interfaces more, left out by the bound of %d" % (len(up) - IDENTITY_INTERFACES,
                                                                       IDENTITY_INTERFACES))
    return up[:IDENTITY_INTERFACES]


def identity(sys_net=SYS_NET, if_inet6=IF_INET6, os_release=OS_RELEASE, ipv4=netlink_ipv4, system_name=None):
    """ADR-0007 decision 1: what this endpoint says of itself, bounded; what could not be read is said."""
    said = {"host": None, "system": (system_name or system()), "version": None, "interfaces": [], "not read": []}
    nots = said["not read"]
    try:
        said["host"] = bounded(socket.gethostname())
    except OSError:
        pass
    if said["host"] is None:
        nots.append("its host name: the system said none")
    if said["system"] == "linux":
        said["version"] = bounded(os_version(os_release))
    elif said["system"] == "windows":
        said["version"] = bounded(windows_version() or "")
    else:
        said["version"] = bounded(platform.release() or "")
    if said["version"] is None:
        nots.append("its system's version: the system said none")
    if said["system"] == "windows":
        said["interfaces"] = windows_interfaces(nots)
        said["not read"] = cut_lines(nots)
        return said
    if said["system"] != "linux":
        nots.append("its interfaces: not read on %s" % said["system"])
        said["not read"] = cut_lines(nots)
        return said
    try:
        names = sorted(os.listdir(sys_net))
        if len(names) > NET_ENTRIES_MOST:
            nots.append("%d entries more of %s, past the bound of %d: not read" % (
                len(names) - NET_ENTRIES_MOST, sys_net, NET_ENTRIES_MOST))
            names = names[:NET_ENTRIES_MOST]
    except OSError as exc:
        nots.append("its interfaces: %s could not be read (%s)" % (sys_net, type(exc).__name__))
        said["not read"] = cut_lines(nots)
        return said
    try:
        v4 = ipv4()
    except (OSError, ValueError, struct.error) as exc:
        v4 = None
        nots.append("its IPv4 addresses: the kernel's netlink socket could not be read (%s)" % type(exc).__name__)
    try:
        v6 = ipv6_of(if_inet6, nots)
    except (OSError, ValueError) as exc:
        v6 = None
        nots.append("its IPv6 addresses: %s could not be read (%s)" % (if_inet6, type(exc).__name__))
    up = []
    for name in names:
        folder = os.path.join(sys_net, name)
        try:
            flags = int(read_small(os.path.join(folder, "flags")).strip(), 16)
        except (OSError, ValueError):
            nots.append("the interface %s: its flags could not be read" % bounded(name, WORD))
            continue
        if not flags & IFF_UP or flags & IFF_LOOPBACK:
            continue
        entry = {"name": bounded(name, WORD), "mac": None, "device": os.path.lexists(os.path.join(folder, "device")),
                 "ipv4": [], "ipv6": []}
        if entry["name"] is None:
            nots.append("an interface whose name is no text: left out")
            continue
        try:
            mac = read_small(os.path.join(folder, "address")).strip().lower()
        except OSError:
            mac = ""
        if MAC.match(mac) and mac.replace(":", "").strip("0"):
            entry["mac"] = mac
        else:
            nots.append("the interface %s: no hardware address is given by the system" % entry["name"])
        if v4 is not None:
            try:
                index = int(read_small(os.path.join(folder, "ifindex")).strip())
            except (OSError, ValueError):
                index = None
                nots.append("the interface %s: its index could not be read, so its IPv4 addresses" % entry["name"])
            entry["ipv4"] = list(v4.get(index, []))
        if v6 is not None:
            entry["ipv6"] = list(v6.get(name, []))
        entry["ipv4"] = [a.split("%")[0] for a in entry["ipv4"]]
        entry["ipv6"] = [a.split("%")[0] for a in entry["ipv6"]]
        addresses = entry["ipv4"] + entry["ipv6"]
        if len(addresses) > IDENTITY_ADDRESSES:
            nots.append("the interface %s: %d addresses more, left out by the bound of %d" % (
                entry["name"], len(addresses) - IDENTITY_ADDRESSES, IDENTITY_ADDRESSES))
            entry["ipv4"] = entry["ipv4"][:IDENTITY_ADDRESSES]
            entry["ipv6"] = entry["ipv6"][:IDENTITY_ADDRESSES - len(entry["ipv4"])]
        up.append(entry)
    up.sort(key=lambda e: (not e["device"], e["name"]))   # A-5: those with a device behind them first
    if len(up) > IDENTITY_INTERFACES:
        nots.append("%d interfaces more, left out by the bound of %d" % (len(up) - IDENTITY_INTERFACES,
                                                                       IDENTITY_INTERFACES))
    said["interfaces"] = up[:IDENTITY_INTERFACES]
    said["not read"] = cut_lines(nots)
    return said


def bare(raw):
    """A line's bytes without its line end, as the engine reads them: one carriage return before it is one too."""
    return raw[:-1] if raw.endswith(b"\r") else raw


def digest_entry(raw):
    """ADR-0009 decisions 1 and 2: None where the line (its bytes without its newline) travels whole - it is no
    event of a run (not ASCII, not one JSON object, no watch.host and watch.run of 1 to NAME bytes), its kind is not
    one of QUIET_KINDS (A-3), it says alarm: true, or its prev is not of the chain's shape; else what travels
    in its place: {sha256: the engine's digest of it, prev, host, run, n}. The server judges a whole line by it."""
    raw = bare(raw)
    try:
        text = raw.decode("ascii")
        obj = json.loads(text) if text and "\n" not in text else None
    except (UnicodeDecodeError, ValueError, RecursionError):
        return None
    watch = obj.get("watch") if isinstance(obj, dict) else None
    if not isinstance(watch, dict):
        return None
    host, run, kind, prev, n = watch.get("host"), watch.get("run"), obj.get("kind"), obj.get("prev"), obj.get("n")
    for part in (host, run):
        try:
            if not isinstance(part, str) or not 0 < len(part.encode("utf-8")) <= NAME or any(
                    ord(ch) < 32 or ord(ch) == 127 for ch in part):
                return None
        except UnicodeEncodeError:
            return None
    if not isinstance(kind, str) or kind not in QUIET_KINDS or obj.get("alarm") is True:   # A-3
        return None
    if not isinstance(prev, str) or not (prev == FIRST or SHA256.match(prev)):
        return None
    entry = {"sha256": hashlib.sha256(raw).hexdigest(), "prev": prev, "host": host, "run": run}
    if isinstance(n, int) and not isinstance(n, bool) and 0 <= n <= N_MOST:
        entry["n"] = n
    return entry


def cut_lines(nots):
    """A-4: the lines of what was not read, bounded; what the bound cuts is counted in a line of its own."""
    lines = [line for line in (bounded(text, NAME) for text in nots) if line]
    if len(lines) > IDENTITY_NOT_READ:
        return lines[:IDENTITY_NOT_READ] + ["%d lines more of what was not read, left out by the bound of %d" % (
            len(lines) - IDENTITY_NOT_READ, IDENTITY_NOT_READ)]
    return lines


def identity_digest(said):
    """A-4: the digest an identity is named by when it is not sent whole (the server works out the same)."""
    return hashlib.sha256(json.dumps(said, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode(
        "ascii")).hexdigest()


def write_private(path, data):
    """A file others cannot read (0600 where the system has modes), written whole or not at all, by way of a
    temporary file made new and alone (A-4)."""
    temp = "%s.%s.new" % (path, secrets.token_hex(8))
    # O_BINARY: read on GitHub's Windows - without it the system writes every line's end as two bytes
    fd = os.open(temp, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0)
                 | getattr(os, "O_BINARY", 0), 0o600)
    try:
        try:
            os.write(fd, data)
            os.fsync(fd)
        finally:
            os.close(fd)
        if os.name != "nt":
            os.chmod(temp, 0o600)
        os.replace(temp, path)
    except BaseException:   # D-11: no temporary file is left where the writing failed
        try:
            os.unlink(temp)
        except OSError:
            pass
        raise


def token_of(token=None, token_file=None, environ=None):
    """A-4: the token, given on the command line, in a file, or in the variable TOKEN_VARIABLE - one of them."""
    environ = os.environ if environ is None else environ
    if token and token_file:
        raise Fault("the token: give it once, by --token, --token-file or %s" % TOKEN_VARIABLE)
    if token:
        return token
    if token_file:
        try:
            with open(token_file, "rb") as handle:
                return handle.read(400).decode("ascii", "replace").strip()
        except OSError as exc:
            raise Fault("--token-file: it could not be read (%s)" % type(exc).__name__) from None
    if environ.get(TOKEN_VARIABLE, "").strip():
        return environ[TOKEN_VARIABLE].strip()
    raise Fault("the token: give it by --token, --token-file or %s" % TOKEN_VARIABLE)


BEAT_BODY_MOST = 64 * 1024 + 32 * 1024   # ADR-0012 C-9: the server's bound on a beat's body (ADR-0004 A-11)
FITTED_WHY = 200   # C-9: the characters of a refusal's reason a beat past its bound keeps (store.SAYING_CUT reads it)
POLICY_CUT = ("what this endpoint says of its policy was cut to the beat's bound: %d of the rules its engine reports "
              "off left out of this beat")
# ADR-0014 E-4: and of its protected places (each said by its label in every beat): cut after the rules off and the
# refusal's reason, before the identity and the gaps
PLACES_CUT = ("what this endpoint says of its protected places was cut to the beat's bound: %d of them left out of "
              "this beat")
LEFT_OUT_SAID = re.compile(r"([0-9]+) more named, left out of the beat by its bound of [0-9]+ lines\Z")   # G-8


def size_of(body):
    return len(json.dumps(body, ensure_ascii=True, separators=(",", ":")))


def fitted(body, digest):
    """ADR-0012 C-9: a beat held to the server's bound before it is sent - what it says of its policy cut first (the
    rules off, from the last; where none is left, no list said; a refusal's reason to its first 200 bytes; ADR-0014
    E-4: then its protected places, from the last, only while the beat is past its bound with the words of the cut in
    it (G-8) - where none is left, no list said - the count left out said beside them, places_more), and each cut
    said in what the endpoint cannot see, the lines it pushes out of that list counted there (G-8: LEFT_OUT, the
    count of a LEFT_OUT line pushed out carried); then the identity said by its digest; then the gaps, from the last
    (those not sent wait for the next beat)."""
    if size_of(body) <= BEAT_BODY_MOST:
        return body
    body = dict(body)
    given, cuts = list(body.get("blind") or []), []

    def blind_with(lines):   # the list of what cannot be seen, its bound kept, with these words of the cuts
        room = LIST_MOST - len(lines)
        if len(given) <= room:
            return given + lines
        kept = given[:room - 1]
        pushed = len(given) - len(kept)
        earlier = LEFT_OUT_SAID.match(given[-1]) if isinstance(given[-1], str) else None
        if earlier is not None:   # the service's own count of what its bound left out, carried
            pushed += int(earlier.group(1)) - 1
        return kept + [LEFT_OUT % pushed] + lines

    def said(line):   # each cut said
        cuts.append(line)
        body["blind"] = blind_with(cuts)
    off, cut = list(body.get("off") or []), 0
    while off and size_of(dict(body, off=off)) > BEAT_BODY_MOST:
        off.pop()
        cut += 1
    if cut:
        if off:
            body["off"] = off
        else:
            body.pop("off", None)   # a list emptied by its bound is not "none off": it is not said
        said(POLICY_CUT % cut)
    for key in ("refused", "not_policy"):   # ADR-0014 B-0 (P4.4): the saying in words of its own, cut alike
        if size_of(body) > BEAT_BODY_MOST and isinstance(body.get(key), dict):
            body[key] = dict(body[key], why=str(body[key].get("why"))[:FITTED_WHY])
    places = list(body.get("places") or [])   # ADR-0014 E-4, G-8: cut only while the beat is past its bound
    if places and size_of(body) > BEAT_BODY_MOST:
        more, cut = int(body.get("places_more") or 0), 0

        def cut_by(kept, n):
            out = dict(body, places=kept, places_more=more + n, blind=blind_with(cuts + [PLACES_CUT % n]))
            if not kept:   # a list emptied by its bound is not "no place": it is not said
                out.pop("places", None)
                out.pop("places_more", None)
            return out
        while places and size_of(cut_by(places, cut)) > BEAT_BODY_MOST:
            places.pop()
            cut += 1
        if cut:
            body = cut_by(places, cut)
            cuts.append(PLACES_CUT % cut)
    if size_of(body) > BEAT_BODY_MOST and "identity" in body:
        body.pop("identity")
        body["identity_digest"] = digest
    gaps = list(body.get("gaps") or [])
    while gaps and size_of(dict(body, gaps=gaps)) > BEAT_BODY_MOST:
        gaps.pop()
    body["gaps"] = gaps
    return body


COLLECT_REFUSALS = collection.REFUSALS   # ADR-0021 decision 10: the agent's fixed words of a refusal (the API's list)
COLLECT_SKIP = 20000           # ADR-0021: the lines one pass looks at for lines not counted when asked, at most
UNSAID = object()   # Agent.answered: no beat was answered in this pass
POLICY_WORD = re.compile(r"(none|p[1-9][0-9]{0,17}-[0-9a-f]{12})\Z")   # ADR-0012 decision 3: a word a beat names


class Agent:
    """The agent over its home folder (its state file and its credential's file)."""

    def __init__(self, home=HOME, transport=None):
        self.home = home
        self.transport = transport
        self.state = self.load()
        self.most_lines, self.most_bytes = LINES_MOST, BODY_MOST
        # ADR-0012 decision 7: what the beat of this pass was answered of the group's policy - UNSAID where no beat
        # was answered, None where its answer named no word (keep what is held), else the word
        self.answered = UNSAID

    # the state file (A-4: judged at every load)

    def path(self, name):
        return os.path.join(self.home, name)

    def load(self):
        if not os.path.lexists(self.home):
            return None
        judged(self.home, 0o700, cut=True)
        for name in PRIVATE:
            if os.path.lexists(self.path(name)):
                judged(self.path(name), 0o600)
        self.ca_judged = False
        try:
            with open(self.path(STATE), "rb") as handle:
                state = json.loads(handle.read(ANSWER_MOST))
        except FileNotFoundError:
            return None
        except (OSError, ValueError) as exc:
            raise Fault("the state file could not be read (%s)" % type(exc).__name__) from None
        if not isinstance(state, dict):
            raise Fault("the state file holds no state")
        state["server"] = server_url(state.get("server"))
        if state.get("ca") is not None and not os.path.isfile(state["ca"]):
            raise Fault("the certificates the server is verified by are not at %s" % state["ca"])
        if state.get("ca") is not None and SYSTEM == "nt":   # ADR-0010 D-1: written by ours alone, judged each load
            if not os.path.isabs(state["ca"]):
                raise Fault("the certificates the server is verified by are named by a path that is not whole (%s): "
                            "refused" % state["ca"])
            judged(state["ca"], 0o644, secret=False)
        return state

    def save(self):
        home_made(self.home)
        write_private(self.path(STATE), json.dumps(self.state, ensure_ascii=True, sort_keys=True).encode("ascii"))

    def credential(self):
        try:
            with open(self.path(CREDENTIAL), "rb") as handle:
                return handle.read(400).decode("ascii").strip()
        except (OSError, UnicodeDecodeError) as exc:
            raise Fault("no credential could be read in %s (%s): enrol first" % (self.home, type(exc).__name__)) from None

    # the wire

    def send(self, path, given, credential, most=ANSWER_MOST, seconds=None):
        """One request; most and seconds (ADR-0012 decision 7, the policy's document): its answer's bound in bytes,
        and the whole request's in seconds - given to the transport where they are not the wire's own."""
        if self.transport is None:
            self.transport = transport_for(self.state["server"], self.state.get("ca"))
        body = json.dumps(given, ensure_ascii=True, separators=(",", ":")).encode("ascii")
        headers = {"content-type": "application/json"}
        if credential:
            headers["authorization"] = "Bearer " + credential
        url = self.state["server"] + API + path
        try:
            if most == ANSWER_MOST and seconds is None:
                status, data = self.transport("POST", url, headers, body)
            else:
                status, data = self.transport("POST", url, headers, body, most=most, seconds=seconds)
        except (OSError, http.client.HTTPException) as exc:
            raise Unreachable(refused_words(exc) or (str(exc) if isinstance(exc, TimeoutError) and str(exc) else
                                                     type(exc).__name__)) from None
        try:   # ADR-0012 C-2: an answer not read - nested past the reader, or not of the shape expected - is none
            got = json.loads(data) if len(data) <= most else None
        except (ValueError, RecursionError):
            got = None
        got = got if isinstance(got, dict) else {}
        self.state["answer"] = {"at": written(now()), "status": status, "word": str(got.get("word", ""))[:64]}
        local = getattr(self.transport, "local", None)
        if isinstance(local, str) and local:
            self.state["local"] = local[:WORD]
        if status == 403 and got.get("word") == "withdrawn":
            self.state["enrolled"], self.state["fault"] = False, NOT_ENROLLED
            raise Withdrawn()
        if status == 429:
            seconds = got.get("seconds")
            raise Wait(seconds if isinstance(seconds, int) and not isinstance(seconds, bool) and seconds > 0 else 1)
        return status, got

    # decision 2: enrolment

    def enrol(self, server, token, name=None, ca=None, events=None):
        if self.state is not None and self.state.get("enrolled"):
            raise Fault("enrolled already to %s as %s; this agent's home holds its credential" % (
                self.state.get("server"), self.state.get("name")))
        if ca is not None and not os.path.isfile(ca):
            raise Fault("--ca: no file at %s" % ca)
        ca = os.path.abspath(ca) if ca is not None else None   # D-1: a relative path never reaches the state
        if ca is not None and SYSTEM == "nt":   # D-1: whoever may write it decides which console is trusted
            judged(ca, 0o644, secret=False)
        name = name or platform.node() or "unnamed"
        problem = text_problem(name, NAME, "--name")
        if problem:
            raise Fault(problem)
        url = server_url(server)
        if SYSTEM == "nt":   # ADR-0010 B-4: the home made, cut and judged before the server is asked for anything
            home_made(self.home)
        self.state = {"server": url, "name": name, "ca": ca, "events": events or EVENTS,
                      "enrolled": False, "gaps": [], "cursor": None}
        try:
            said = identity()
            status, got = self.send("enrol", {"token": token, "name": name, "system": system(),
                                              "engine": engine_version(), "identity": said}, None)
        except Unreachable as exc:
            raise Fault("the server could not be reached (%s)" % exc) from None
        except Wait as exc:
            raise Fault("the server asked a wait of %s s before another try" % exc) from None
        if status == 409:
            raise Fault(NAME_ENROLLED)
        credential = got.get("credential")
        if status != 200 or got.get("word") != "enrolled" or not isinstance(credential, str):
            raise Fault("the server refused the enrolment: %s (%d)" % (got.get("word", "no answer"), status))
        try:   # D-11: whatever fails after the server issued the credential says that it must be withdrawn
            if not os.path.lexists(self.home):   # on Windows made before the server was asked (B-4)
                os.makedirs(self.home, mode=0o700)
            judged(self.home, 0o700, cut=True)
            write_private(self.path(CREDENTIAL), credential.encode("ascii") + b"\n")
            if SYSTEM == "nt":   # ADR-0010 B-4: born inside the cut home, and judged once written
                judged(self.path(CREDENTIAL), 0o600)
            self.state["enrolled"], self.state["fault"] = True, None
            self.state["identity_kept"] = identity_digest(said)
            self.save()
        except BaseException as exc:   # G-8: whatever fails, the words of withdrawal, true of the file
            words = str(exc) if isinstance(exc, Fault) else "the enrolment could not be kept (%s)" % type(
                exc).__name__
            try:
                written_ = os.path.lexists(self.path(CREDENTIAL))
                if written_:
                    os.unlink(self.path(CREDENTIAL))
            except OSError as gone:
                raise Fault("%s; %s" % (words, WITHDRAW_KEPT % (self.path(CREDENTIAL), type(gone).__name__))) from None
            raise Fault("%s; %s" % (words, WITHDRAW if written_ else WITHDRAW_UNWRITTEN)) from None
        return name

    # ADR-0005 C-7: an endpoint follows its console to a new address

    def move(self, server, ca=None):
        """Where an enrolled agent sends, changed: the address judged as at enrolment, --ca as at enrolment (the
        system's store where it is not given), the credential kept as it is. Returns the (server, ca) it sent to,
        or None where nothing changed. Said in status."""
        if self.state is None or not self.state.get("enrolled"):
            raise Fault("not enrolled: %s holds no enrolment to move (enrol it, with a token)" % self.home)
        judged(self.home, 0o700, cut=True)
        if ca is not None and not os.path.isfile(ca):
            raise Fault("--ca: no file at %s" % ca)
        ca = os.path.abspath(ca) if ca is not None else None   # D-1: a relative path never reaches the state
        if ca is not None and SYSTEM == "nt":
            judged(ca, 0o644, secret=False)
        url = server_url(server)
        self.credential()   # the credential is there and is read: it is kept as it is
        was = (self.state.get("server"), self.state.get("ca"))
        if (url, ca) == was:
            return None
        self.state["moved"] = {"from": was[0], "at": written(now())}
        self.state["server"], self.state["ca"], self.state["fault"] = url, ca, None
        self.transport = None
        self.save()
        return was

    # decision 6 and A-7: the cursor, over one open file a pass

    def gap(self, kind, detail):
        gaps = self.state.setdefault("gaps", [])
        if len(gaps) < GAPS_MOST:
            gaps.append({"kind": kind, "detail": detail})
        else:
            self.state["dropped"] = self.state.get("dropped", 0) + 1

    def begin(self, st, path):
        self.state["cursor"] = {"file": path, "dev": st.st_dev, "ino": st.st_ino, "offset": 0, "count": 0,
                                "head": hashlib.sha256(b"").hexdigest(), "head_size": 0,
                                "run": secrets.token_hex(16)}
        return self.state["cursor"]

    def open(self):
        """The engine's file opened once for the pass, and judged against the cursor by that open file: the same
        file, not shorter, its first bytes the same - else a gap and a new cursor at its start. None where there is
        no file to read, which is said (A-2) in the state's "file" for every beat and for status."""
        path, cursor = self.state["events"], self.state.get("cursor")
        try:
            handle = open(path, "rb")
        except FileNotFoundError:
            self.state["file"] = "not there: no engine's file at %s" % path
            if cursor is not None and not cursor.get("gone"):
                self.gap("gone", "the engine's file is not there; %d lines of it were passed" % cursor["count"])
                cursor["gone"] = True
            return None
        except OSError as exc:
            self.state["file"] = "not readable: the engine's file at %s could not be read (%s)" % (
                path, type(exc).__name__)
            return None
        self.state["file"] = None
        st = os.fstat(handle.fileno())
        fresh = cursor is None or cursor.get("gone")
        if not fresh and [st.st_dev, st.st_ino] != [cursor["dev"], cursor["ino"]]:
            self.gap("replaced", "the engine's file is another file; what the first held after the line %d and was "
                                 "not sent is lost" % cursor["count"])
            fresh = True
        elif not fresh and st.st_size < cursor["offset"]:
            self.gap("cut short", "the engine's file holds %d bytes, fewer than the %d passed; what it held after "
                                  "is lost" % (st.st_size, cursor["offset"]))
            fresh = True
        elif not fresh and self.head(handle, cursor["head_size"]) != cursor["head"]:
            self.gap("replaced", "the engine's file was written again from its start; what it held after the line "
                                 "%d and was not sent is lost" % cursor["count"])
            fresh = True
        if fresh:
            cursor = self.begin(st, path)
        self.mark(handle)
        return handle

    @staticmethod
    def head(handle, size):
        handle.seek(0)
        return hashlib.sha256(handle.read(size)).hexdigest()

    def mark(self, handle):
        cursor = self.state["cursor"]
        size = min(HEAD, cursor["offset"])
        if size > cursor["head_size"]:
            cursor["head"], cursor["head_size"] = self.head(handle, size), size

    def batch(self, handle):
        """The next whole lines after the cursor, at most a batch, from the open file: (entries, the place after
        each)."""
        cursor = self.state["cursor"]
        entries, ends, size = [], [], ENVELOPE
        handle.seek(cursor["offset"])
        while len(entries) < self.most_lines:
            line = handle.readline(LINE_MOST + 1)
            if not line:
                break
            if line.endswith(b"\n"):
                entry = digest_entry(line[:-1]) or base64.b64encode(line[:-1]).decode("ascii")   # ADR-0009
                cost = len(entry) + 4 if isinstance(entry, str) else len(json.dumps(entry)) + 4
            elif len(line) <= LINE_MOST:
                break   # not whole yet: the engine is writing it
            else:
                digest, total, part, kept = hashlib.sha256(), len(line), line, b""
                while True:   # the engine's digest of the line: a carriage return before its end is not of it
                    data = kept + part
                    if data.endswith(b"\n"):
                        digest.update(bare(data[:-1]))
                        break
                    digest.update(data[:-1])
                    kept = data[-1:]
                    part = handle.readline(65536)
                    if not part:
                        return entries, ends   # not whole yet
                    total += len(part)
                entry, cost = {"too long": total - 1, "sha256": digest.hexdigest()}, 200
            if entries and size + cost > self.most_bytes:
                break
            entries.append(entry)
            ends.append(handle.tell())
            size += cost
        return entries, ends

    def place_of(self, handle, count):
        """The place after the first count lines of the open file (a count the server said, at most the agent's)."""
        handle.seek(0)
        start, seen = 0, 0
        while seen < count:
            part = handle.readline(65536)
            if not part:
                break
            start += len(part)
            if part.endswith(b"\n"):
                seen += 1
        return start

    def follow(self, handle, count, start, ends):
        """Decision 3: the cursor follows the server's count, never the agent's own. A-7: a count beyond what this
        agent sent is a gap, and a new run begins at the file's start."""
        cursor = self.state["cursor"]
        if count > start + len(ends):
            self.gap("ahead", "the server holds %d lines of this run, more than this agent sent (%d): another sends "
                              "under this credential, or this agent's state was restored; a new run begins" % (
                                  count, start + len(ends)))
            self.begin(os.fstat(handle.fileno()), cursor["file"])
            return
        if start < count:
            cursor["offset"] = ends[count - start - 1]
        elif count < start:
            cursor["offset"] = self.place_of(handle, count)
        cursor["count"] = count
        self.mark(handle)

    def waiting(self, handle):
        """A-7: the whole lines after the cursor, counted in parts up to WAITING_BYTES; (count, more than it)."""
        if handle is None:
            return 0, False
        handle.seek(self.state["cursor"]["offset"])
        count, read = 0, 0
        while read < WAITING_BYTES:
            part = handle.read(min(65536, WAITING_BYTES - read))
            if not part:
                return count, False
            read += len(part)
            count += part.count(b"\n")
        return count, handle.read(1) != b""

    # decision 6: a pass

    def send_lines(self, handle, credential):
        """One batch: True where the server's count moved the cursor (on, or back to what it holds)."""
        entries, ends = self.batch(handle)
        if not entries:
            return False
        cursor = self.state["cursor"]
        start, run = cursor["count"], cursor["run"]
        status, got = self.send("lines", {"run": run, "from": start, "lines": entries}, credential)
        if status == 400:   # A-6: a batch refused is sent line by line; a line refused alone is passed as a gap
            if len(entries) > 1:
                self.most_lines = 1
                return True
            entry = entries[0]
            digest = entry["sha256"] if isinstance(entry, dict) else hashlib.sha256(
                bare(base64.b64decode(entry))).hexdigest()
            why = bounded(got.get("why") if isinstance(got.get("why"), str) else "no reason was said", REFUSED_MOST)
            status, got = self.send("lines", {"run": run, "from": start, "lines": [
                {"refused": why, "sha256": digest}]}, credential)
        if status == 413:
            self.most_lines = max(1, min(int(got.get("most_lines") or LINES_MOST), len(entries) // 2 or 1))
            self.most_bytes = max(ENVELOPE + 1024, min(int(got.get("most_bytes") or BODY_MOST), self.most_bytes))
            return len(entries) > 1
        count = got.get("count")
        if status != 200 or got.get("word") != "lines" or isinstance(count, bool) or not isinstance(count, int) or (
                count < 0):
            raise Fault("the server answered the lines %d %s" % (status, got.get("word", "with no word")))
        self.follow(handle, count, start, ends)
        self.state["sent"] = written(now())
        return count != start or self.state["cursor"]["run"] != run

    def send_beat(self, handle, credential, beat, policy, blind, said=None):
        """said (ADR-0012 decisions 6, 7; the endpoint's service alone): what it says of its policy beside the word -
        takes, the rules its engine reports off (off, where its report was read) and a refusal that stands; the
        answer's word kept in self.answered (None where it named none: keep what is held)."""
        gaps = list(self.state.get("gaps", []))
        if self.state.get("dropped"):
            gaps.append({"kind": "dropped", "detail": "%d gaps more were found and not kept" % self.state["dropped"]})
        waiting, more = self.waiting(handle)
        body = {"beat": beat, "engine": engine_version(), "policy": policy, "blind": list(blind), "waiting": waiting,
                "more": more, "gaps": gaps[:GAPS_MOST]}
        if said:
            body.update(said)
        said = identity()
        digest = identity_digest(said)
        if digest == self.state.get("identity_kept"):   # A-4: whole at a change, else its digest
            body["identity_digest"] = digest
        else:
            body["identity"] = said
        if self.state.get("local"):
            body["local"] = self.state["local"]
        if self.state.get("file"):
            body["file"] = self.state["file"][:900]
        body = fitted(body, digest)
        status, got = self.send("beat", body, credential)
        if status != 200 or got.get("word") != "heard":
            raise Fault("the server answered the beat %d %s" % (status, got.get("word", "with no word")))
        if body.get("collects") == 1:   # ADR-0021 decision 10: read only by an agent that said it collects
            self.collect_taken(got.get("collect"))
        named = got.get("policy")
        self.answered = named if isinstance(named, str) and POLICY_WORD.match(named) else None
        self.state["identity_kept"] = digest if got.get("identity") == "kept" else None
        kept, sent = len(self.state.get("gaps", [])), len(body["gaps"])   # C-9: what was not sent waits
        self.state["gaps"] = self.state.get("gaps", [])[min(kept, sent):]
        if sent > kept:
            self.state["dropped"] = 0
        self.state["waiting"], self.state["more"], self.state["beat_at"] = waiting, more, now()
        self.state["file_said"] = self.state.get("file")

    # ADR-0021: the collection on request - the endpoint's service alone (`agent run` never says collects)

    @staticmethod
    def collect_digest(raw):
        """Decision 7: the digest the run's fold took of a line - what this agent sends in its place, or its bytes'."""
        entry = digest_entry(raw)
        return entry["sha256"] if entry is not None else hashlib.sha256(raw).hexdigest()

    def collect_taken(self, request):
        """Decision 10: the request a beat's answer carried - judged whole by the agent's own bounds too (A-1); one
        not of its form refused whole, in a fixed word (where its id can be answered). A-9: where the server names as
        its next part the one after a part whose answer was lost, that part was taken: what it gave is kept. None: the
        server holds none in hand for it now, and one held here ended there: let go, said in the state."""
        held = self.state.get("collect")
        if request is None:
            if held:
                self.collect_done(held, "a collection ended at the server: let go")
            return
        if held and isinstance(request, dict) and request.get("id") == held["id"]:
            pending = held.get("pending")
            if pending and request.get("part") == pending["part"] + 1:
                self.collect_taken_part(held, pending)
            return
        if held:
            self.collect_done(held, "a collection ended at the server, another asked: let go")
        if isinstance(request, dict) and request.get("id") in self.state.get("collect_ended", []):
            return   # A-8: ended here (refused by the server, or not taken in its tries): never taken again
        got = collection.judged(request, now())   # ADR-0022 A-18: thirty days by the agent's own clock
        if got is None:
            rid, part = (request.get("id"), request.get("part")) if isinstance(request, dict) else (None, None)
            if isinstance(rid, str) and collection.ID.match(rid) and isinstance(part, int) and not isinstance(
                    part, bool) and 1 <= part <= collection.BIG:
                self.state["collect"] = {"id": rid, "stage": "end", "part": part - 1, "request": None,
                                         "said": [{"word": "refused", "refused": collection.REFUSED_FORM}],
                                         "found": {}, "given": 0, "backlog": 0, "tries": 0}
            self.state["collect_said"] = "a collection asked was not of its form: refused, %s" % written(now())
            return
        self.state["collect"] = {"id": got["id"], "request": got, "stage": "begin", "part": got["part"] - 1,
                                 "said": [], "found": {}, "given": 0, "backlog": 0, "tries": 0, "long": None,
                                 "scan": None, "most": collection.bounded(got["most"])}

    def collect_done(self, held, why=None):
        self.state["collect"] = None
        self.state["collect_ended"] = (self.state.get("collect_ended", []) + [held["id"]])[-8:]
        for entry in self.state.get("told", []):
            if entry.get("id") == held["id"]:
                entry["done"] = True
        self.state["collect_said"] = "%s, %s" % (why or "a collection given", written(now()))

    def collect_taken_part(self, k, pending):
        k.update(pending["new"])
        k["part"], k["pending"], k["tries"] = pending["part"], None, 0
        for entry in self.state.get("told", []):
            if entry.get("id") == k["id"]:
                entry["lines"] = k["given"] + k["backlog"]

    def collect_begin(self, handle, k, tell):
        """Decisions 1, 6, 9; A-1, A-7, A-8: the places the request names, found in the one file this agent reads - of
        the run it reads now, or not given - with the fold before the first, folded from the file's start at most
        collection.FOLD_PASS lines a pass and gone on with at the next (the state keeps where); the places chosen by
        each line's own time where the request names none; then the person told, and that written to the state file
        before any part leaves. True where it is done."""
        r, most = k["request"], k["most"]

        def ended(word):
            k.update(stage="end", said=k["said"] + [word])
            return True

        if handle is None:
            return ended({"word": "file", "how": "not there" if str(self.state.get("file") or "").startswith(
                "not there") else "not readable"})
        if (self.state.get("cursor") or {}).get("run") != r["run"]:
            return ended({"word": "run"})
        scan = k.get("scan") or {"place": 0, "offset": 0, "value": FIRST, "a": r["from"], "fold_a": None,
                                 "offset_a": None, "last_in": None, "last_time": None, "first": None,
                                 "before": None, "after": None}
        if scan["a"] == 0 and scan["fold_a"] is None:
            scan.update(fold_a=FIRST, offset_a=0)
        clock = r["from"] is None
        reader = collection.Lines(handle, scan["offset"], self.collect_digest, LINE_MOST)
        folded = 0
        while scan["place"] < r["to"] and folded < collection.FOLD_PASS:
            got = reader.next()
            if got is None:
                break
            raw, digest, _size, after = got
            t = collection.time_of(raw) if raw is not None else None
            place = scan["place"]
            if place == 0:
                scan["first"] = t
            if clock and scan["a"] is None and t is not None and t >= r["since"]:
                scan.update(a=place, fold_a=scan["value"], offset_a=scan["offset"], before=scan["last_time"],
                            after=t)
            if clock and scan["a"] is not None and t is not None and t <= r["until"]:
                scan["last_in"] = place
            scan.update(value=collection.fold(scan["value"], digest), place=place + 1, offset=after,
                        last_time=t if t is not None else scan["last_time"])
            if not clock and scan["place"] == scan["a"]:
                scan.update(fold_a=scan["value"], offset_a=scan["offset"], before=scan["last_time"])
            folded += 1
        k["scan"] = scan
        if scan["place"] < r["to"]:
            if folded >= collection.FOLD_PASS:
                return False   # A-8: on at the next pass
            return ended({"word": "run"})   # the file holds fewer lines than the server counted of this run
        if clock and scan["a"] is None:
            scan.update(a=r["to"], fold_a=scan["value"], offset_a=scan["offset"], before=scan["last_time"])
        a = scan["a"]
        b = (scan["last_in"] + 1 if scan["last_in"] is not None else a) if clock else r["to"]
        found = {"first": scan["first"], "before": scan["before"], "after": scan["after"]}
        if a == b and found["after"] is None and b == r["to"]:   # an empty span: the line after it, where there is one
            peek = collection.Lines(handle, scan["offset_a"], self.collect_digest, LINE_MOST).next()
            found["after"] = collection.time_of(peek[0]) if peek and peek[0] is not None else None
        if b - a > most["lines"]:
            b = a + most["lines"]
            k["said"] = k["said"] + [{"word": "cut", "bound": "lines"}]
        entry = {"id": k["id"], "since": r["since"], "until": r["until"], "asked": r["asked"], "lines": 0,
                 "at": written(now()), "done": False}
        if not tell(dict(entry)):   # decision 9: told before the lines leave, or nothing leaves
            return ended({"word": "refused", "refused": collection.NOT_TOLD})
        told = [e for e in self.state.get("told", []) if isinstance(e, dict) and e.get("id") != k["id"] and (
            parse_written(e.get("at")) or 0) >= now() - collection.TOLD_DAYS * 86400]
        self.state["told"] = (told + [entry])[-collection.TOLD_MOST:]
        k.update(stage="lines", place=a, offset=scan["offset_a"], a=a, b=b, to=r["to"], before=scan["fold_a"],
                 bytes=0, sent=False, found=found, scan=None)
        self.save()   # A-7: that the person was told, lastingly, before the first part leaves
        return True

    def collect_next(self, handle, k):
        """Decisions 6, 7, 11; A-5: the next part - lines (a part's lines and bytes at most, within the collection's;
        a full part goes on in the next), then the digests after them up to the mark, then lines not counted when
        asked whose time falls in the span, then its end with its words: each stop at a bound said by its cut word,
        a line too long to read said by its place and counted. (part, what the state becomes once it is taken), or
        (None, None): nothing this pass."""
        base = {"id": k["id"], "part": k["part"] + 1}
        r, most = k["request"], k.get("most")
        while True:
            if k["stage"] == "lines":
                if k["place"] < k["b"]:
                    reader = collection.Lines(handle, k["offset"], self.collect_digest, LINE_MOST)
                    lines, size, place, offset, cut = [], 0, k["place"], k["offset"], None
                    while place < k["b"] and len(lines) < most["part_lines"]:
                        got = reader.next()
                        if got is None:
                            cut = "run"
                            break
                        raw, _digest, length, after = got
                        if raw is None or length > most["part_bytes"]:
                            cut = "part"
                            break
                        if k["bytes"] + size + length > most["bytes"]:
                            cut = "bytes"
                            break
                        if lines and size + length > most["part_bytes"]:
                            break
                        lines.append(raw)
                        size, place, offset = size + length, place + 1, after
                    new = {"place": place, "offset": offset, "bytes": k["bytes"] + size, "given": k["given"] +
                           len(lines), "sent": True}
                    if cut == "run":
                        new.update(stage="end", said=k["said"] + [{"word": "run"}])
                    elif cut:
                        new.update(b=place, said=k["said"] + [{"word": "cut", "bound": cut}] + (
                            [{"word": "long", "count": 1, "place": place}] if cut == "part" else []))
                    if lines:
                        part = dict(base, kind="lines", place=k["place"], lines=[collection.base64_of(x) for x in lines])
                        if not k["sent"]:
                            part["before"] = k["before"]
                        return part, new
                    k.update({key: v for key, v in new.items() if key not in ("sent", "given", "bytes")})
                    if k["stage"] == "end":
                        continue
                k["stage"] = "digests"
            elif k["stage"] == "digests":
                if k["to"] - k["b"] > most["digests"]:
                    k.update(stage="backlog", said=k["said"] + [{"word": "digests"}])
                    continue
                if k["place"] < k["to"]:
                    reader = collection.Lines(handle, k["offset"], self.collect_digest, LINE_MOST)
                    digests, place, offset = [], k["place"], k["offset"]
                    while place < k["to"] and len(digests) < most["part_digests"]:
                        got = reader.next()
                        if got is None:
                            break
                        digests.append(got[1])
                        place, offset = place + 1, got[3]
                    if not digests:
                        k.update(stage="end", said=k["said"] + [{"word": "run"}])
                        continue
                    part = dict(base, kind="digests", place=k["place"], digests=digests)
                    if not k["sent"]:
                        part["before"] = k["before"]
                    return part, {"place": place, "offset": offset, "sent": True}
                k["stage"] = "backlog"
            elif k["stage"] == "backlog":
                got = self.collect_backlog(handle, k, base)
                if got is not None:
                    return got
                if k["stage"] == "backlog":
                    return None, None   # looked at its bound of lines this pass: on at the next
            else:
                return self.collect_end(k, base)

    def collect_backlog(self, handle, k, base):
        """A-5: lines not counted when asked whose time falls in the span, a part at most - a full part goes on in the
        next; the collection's bound of lines or bytes met, the cut word naming it; a line too long, counted."""
        r, most = k["request"], k["most"]
        room = (most["lines"] - k["given"] - k["backlog"], most["bytes"] - k["bytes"])
        if not r["backlog"]:
            k["stage"] = "end"
            return None
        reader = collection.Lines(handle, k["offset"], self.collect_digest, LINE_MOST)
        lines, places, size, place, offset, looked, done, cut = [], [], 0, k["place"], k["offset"], 0, False, None
        long_ = dict(k.get("long") or {"count": 0, "place": None})
        while looked < COLLECT_SKIP:
            got = reader.next()
            if got is None:
                done = True
                break
            raw, _digest, length, after = got
            looked += 1
            t = collection.time_of(raw) if raw is not None and length <= most["part_bytes"] else None
            if place >= k["to"] and (raw is None or length > most["part_bytes"]):
                long_ = {"count": long_["count"] + 1, "place": long_["place"] if long_["place"] is not None else
                         place}
            elif place >= k["to"] and t is not None and r["since"] <= t <= r["until"]:
                if len(lines) >= room[0]:
                    cut, done = "lines", True
                    break
                if size + length > room[1]:
                    cut, done = "bytes", True
                    break
                if len(lines) >= most["part_lines"] or size + length > most["part_bytes"]:
                    break   # a full part: on in the next
                lines.append(raw)
                places.append(place)
                size += length
            place, offset = place + 1, after
        new = {"place": place, "offset": offset, "bytes": k["bytes"] + size, "backlog": k["backlog"] + len(lines),
               "long": long_ if long_["count"] else None}
        if done:
            new["stage"] = "end"
        if cut:
            new["said"] = k["said"] + [{"word": "cut", "bound": cut}]
        if lines:
            return dict(base, kind="not counted", places=places, lines=[collection.base64_of(x) for x in lines]), new
        k.update(new)
        return None

    def collect_end(self, k, base):
        """Decision 13: the end, with the endpoint's words - the span older than the file, an empty span and the lines
        seen around it, a cut, the digests past their bound, a line too long; where no part held its first place, the
        value before goes with it."""
        found, r, said = k.get("found") or {}, k["request"], list(k["said"])
        if r is not None and found.get("first") and r["since"] < found["first"]:
            said.append({"word": "older", "first": found["first"]})
        if k.get("long"):
            said.append({"word": "long", "count": k["long"]["count"], "place": k["long"]["place"]})
        part = dict(base, kind="end")
        if r is not None and k.get("before") is not None and not any(
                w["word"] in ("run", "file", "refused", "digests") for w in said):
            if not k["given"] and not k["backlog"]:
                said.append({"word": "empty", "before": found.get("before"), "after": found.get("after")})
            if not k.get("sent"):
                part.update(place=k["a"], before=k["before"])
        part["said"] = said
        return part, {"stage": "done"}

    def collect_part(self, handle, credential, tell):
        """Decision 11; A-7, A-8, A-9: one part of the collection in hand at most, on the road the lines go (POST
        /api/v1/collected), after the lines of the pass - begun with the person told, and told again (where the road
        stands) before each part that holds a line, so that after a restart nothing leaves untold. A part's failure is
        never the lines': refused (400), the collection ends here, said; another failure is tried again at a later
        pass, collection.TRIES times at most, then ended, said. The part sent is kept in the state as pending, so that
        an answer lost is followed by the server's next part (or answered as taken when sent again)."""
        k = self.state.get("collect")
        if not k:
            return
        if k["stage"] == "begin" and not self.collect_begin(handle, k, tell):
            return
        if k["stage"] not in ("end", "done") and (handle is None or (self.state.get("cursor") or {}).get("run") !=
                                                  k["request"]["run"]):
            k.update(stage="end", said=k["said"] + [{"word": "run"} if handle is not None else {
                "word": "file", "how": "not readable"}])
        pending = k.get("pending")
        if pending:
            part, new = pending["sent"], pending["new"]
        else:
            part, new = self.collect_next(handle, k)
            if part is None:
                return
        if part["kind"] != "end":
            entry = next((e for e in self.state.get("told", []) if e.get("id") == k["id"]), None)
            if entry is None or not tell(dict(entry)):
                return   # A-7: nothing leaves untold; on at a later pass
        k["pending"] = {"part": part["part"], "new": new, "sent": part}
        self.save()
        try:
            status, got = self.send("collected", part, credential)
        except (Unreachable, Wait) as exc:
            status, got = None, {"word": str(exc)}
        if status == 200 and got.get("word") == "collected":
            self.collect_taken_part(k, k["pending"])
            if got.get("ended") or k["stage"] == "done":
                self.collect_done(k)
            return
        if status == 404:
            self.collect_done(k, "a part of a collection answered no request held at the server: let go")
            return
        if status == 400:
            self.collect_done(k, "a part of a collection refused by the server as not understood: ended here")
            return
        k["tries"] = k.get("tries", 0) + 1
        if k["tries"] >= collection.TRIES:
            self.collect_done(k, "a part of a collection not taken in %d tries: ended here" % collection.TRIES)

    def collect_guarded(self, handle, credential, tell):
        """ADR-0022 A-20 (G-6): one part, and no fault of the collection's own work - a read of the file among them -
        reaching the lines' answer or their pacing: such a fault ends the collection here with its word (the file not
        readable), said in the state, its end sent at a later pass. The road's own faults (the server not reached, a
        wait asked, a credential withdrawn) are the lines' and go on as they do."""
        try:
            self.collect_part(handle, credential, tell)
        except (Unreachable, Wait, Withdrawn):
            raise
        except Exception as exc:   # ADR-0023 A-21 (G-3): any fault of its own work, not four kinds
            k = self.state.get("collect")
            # C-12: a read of the file that failed is said as that; any other fault by a word of its own, its kind
            word = ({"word": "file", "how": "not readable"} if isinstance(exc, OSError) else
                    {"word": "fault", "kind": type(exc).__name__[:64]})
            if k:
                k.update(stage="end", pending=None, scan=None, said=list(k.get("said") or []) + [word])
            self.state["collect_said"] = "a collection's own work failed (%s): ended here, its end sent next, %s" % (
                type(exc).__name__, written(now()))

    def step(self, beat=BEAT, policy="none", blind=(), batches=10000, before=None, said=None, tell=None):
        """One pass: the file opened and looked at, a gap found said first, its whole lines sent batch by batch (at
        most batches of them, each after before() where it is given, which ends the pass by False), a beat where one
        is due (said: what the endpoint's service says of its policy, in each beat). Returns ("sent", 0), ("wait",
        seconds the server asked, or 0) or ("offline", 0)."""
        handle = None
        try:
            credential = self.credential()
            handle = self.open()
            if self.state.get("gaps") or self.state.get("dropped"):   # A-7: a gap is said before the backlog
                self.send_beat(handle, credential, beat, policy, blind, said)
            if handle is not None:
                for _ in range(batches):
                    if before is not None and not before():   # ADR-0005 A-3: the service looks at its child first
                        break
                    if not self.send_lines(handle, credential):
                        break
            # A-2: what the agent says of the engine's file is said again when it changes, not a beat later -
            # else the console shows "not there" for a file that is being read (seen by hand).
            if (now() >= self.state.get("beat_at", 0) + beat
                    or self.state.get("file") != self.state.get("file_said")):
                self.send_beat(handle, credential, beat, policy, blind, said)
            if tell is not None and self.state.get("collect") and (before is None or before()):
                self.collect_guarded(handle, credential, tell)   # ADR-0021 decision 11: after the lines, one part
            self.state["fault"] = self.state.get("file")
            return "sent", 0
        except Unreachable as exc:
            self.state["fault"] = "the server could not be reached (%s), at %s" % (exc, written(now()))
            return "offline", 0
        except Wait as exc:
            self.state["fault"] = "the server asked a wait of %s s, at %s" % (exc, written(now()))
            return "wait", exc.args[0]
        except OSError as exc:
            self.state["fault"] = "the engine's file could not be read (%s), at %s" % (type(exc).__name__,
                                                                                     written(now()))
            return "wait", 0
        except Fault as exc:
            self.state["fault"] = "%s, at %s" % (exc, written(now()))
            return "wait", 0
        finally:
            if handle is not None:
                handle.close()
            self.save()

    def run(self, once=False, beat=BEAT, policy="none", blind=(), passes=None):
        """Decision 6: passes until stopped (passes bounds them for a test); 0, or 1 where the pass of --once
        failed, or 3 where the credential was withdrawn. What the server bounds is checked first (A-11)."""
        if self.state is None or not self.state.get("enrolled"):
            raise Fault("not enrolled" if self.state is None else NOT_ENROLLED)
        self.check(beat, policy, blind)
        failures, done = 0, 0
        while True:
            try:
                said, asked = self.step(beat, policy, blind)
            except Withdrawn:
                self.save()
                return 3
            done += 1
            if once:
                return 0 if said == "sent" else 1
            if passes is not None and done >= passes:
                return 0
            if said == "sent":
                failures = 0
                sleep(POLL)
            else:
                wait = min(WAIT_MOST, WAIT_FIRST * 2 ** min(failures, 10))
                failures += 1
                sleep(max(asked, wait / 2 + random.uniform(0, wait / 2)))

    @staticmethod
    def check(beat, policy, blind):
        """What the server bounds of a beat, checked before anything is sent (A-11)."""
        if isinstance(beat, bool) or not isinstance(beat, int) or not BEAT_LEAST <= beat <= BEAT_MOST:
            raise Fault("--beat: %d to %d seconds" % (BEAT_LEAST, BEAT_MOST))
        blind = list(blind)
        problems = [text_problem(policy, WORD, "the policy's word")] + [text_problem(b, NAME, "--blind") for b in blind]
        if len(blind) > LIST_MOST:
            problems.append("--blind: at most %d" % LIST_MOST)
        problems = [p for p in problems if p]
        if problems:
            raise Fault(problems[0])

    # decision 6: the status, from the state file alone

    def service(self):
        """ADR-0005 decision 5 and A-4: what the endpoint's service last wrote of the engine's watch, with its age. A
        dict: known (True only where the service said, SERVICE_FRESH seconds ago at most, that the engine's watch
        runs and beats), there (its file is there), engine (its word) and lines."""
        path = self.path(SERVICE)
        got = {"known": False, "there": os.path.lexists(path), "engine": None, "lines": [NO_SERVICE]}
        if not got["there"]:
            return got
        try:
            judged(path, 0o600)
            with open(path, "rb") as handle:
                kept = json.loads(handle.read(ANSWER_MOST))
        except (OSError, ValueError, Fault) as exc:
            got["lines"] = ["the service: its file %s could not be read (%s): whether the engine's watch runs is not "
                            "known" % (path, exc if isinstance(exc, Fault) else type(exc).__name__)]
            return got
        if not isinstance(kept, dict):
            got["lines"] = ["the service: its file %s holds nothing it wrote: whether the engine's watch runs is not "
                            "known" % path]
            return got
        at = parse_written(kept.get("at"))
        age = None if at is None else now() - at
        fresh = age is not None and -SERVICE_FRESH <= age <= SERVICE_FRESH
        aged = "%s, %s" % (kept.get("at"), "of an age not read" if age is None else "%d s ago" % age)
        engine = got["engine"] = kept.get("engine")
        if engine == "running" and not fresh:
            first = ("it said the engine's watch runs (pid %s); that word is older than %d s, so whether the engine's "
                     "watch runs is NOT known (a service that ended without its stop writes no more)" % (
                         kept.get("pid"), SERVICE_FRESH))
        elif engine == "running" and kept.get("beating") is False:
            first = "the engine's watch runs (pid %s) and does NOT beat: it watches nothing that is known" % kept.get(
                "pid")
        elif engine == "running":
            got["known"] = kept.get("beating") is True
            first = "the engine's watch is running (pid %s) since %s, %s" % (
                kept.get("pid"), kept.get("since"), "and beats" if got["known"] else
                "its own heartbeat not yet read: whether it watches is not yet known")
        elif engine == "stopped":
            first = "the service stopped at %s, and the engine's watch with it" % kept.get("at")
        else:
            first = "the engine's watch is NOT running, since %s" % kept.get("since")
        got["fresh"] = fresh
        lines = ["the service, as it wrote at %s: %s" % (aged, first),
                 "the service: the engine's watch ended %s time(s) under it%s" % (
                     kept.get("deaths", 0), "; the last: %s" % kept["last_end"] if kept.get("last_end") else "")]
        if kept.get("not_pin"):
            lines.append("the service: %s" % kept["not_pin"])
        if kept.get("sender"):
            lines.append("the service's sender: %s" % kept["sender"])
        got["lines"] = lines
        return got

    def policy_lines(self):
        """ADR-0012 decision 7: the policy this endpoint holds and a refusal that stands, as its service wrote them in
        POLICY_HELD (judged at the load) - said from the file alone."""
        path = self.path(POLICY_HELD)
        if not os.path.lexists(path):
            return ["the policy held: none (none taken: the engine's catalog as it comes)"]
        try:
            with open(path, "rb") as handle:
                held = json.loads(handle.read(4 * 1024 * 1024))
        except (OSError, ValueError) as exc:
            return ["the policy held: its file could not be read (%s)" % type(exc).__name__]
        if not isinstance(held, dict):
            return ["the policy held: its file holds nothing of its form"]
        lines = ["the policy held: %s%s%s%s" % (
            held.get("word"), ", taken at %s" % held["taken"] if held.get("taken") else "",
            ", its beat %s s" % held["beat"] if held.get("beat") else "",
            "; NOT yet whole in the engine's home (its placing is to be completed)" if held.get("placing") else "")]
        refused = held.get("refused")
        if isinstance(refused, dict):
            lines.append("a policy refused: %s at %s: %s" % (refused.get("policy"), refused.get("at"),
                                                             refused.get("why")))
        return lines

    def status(self):
        interpreter = []   # D-11: where the interpreter is not the bundle's own, said as the last line
        code_judged(say=interpreter.append)   # ADR-0010 B-3: on Windows our code and the interpreter, whole
        code, lines = self.status_lines()
        return code, lines + ["raqib2 agent status: %s" % words for words in interpreter]

    def status_lines(self):
        if self.state is None:
            service = self.service()
            said = []
            if not service["there"]:
                return 2, ["raqib2 agent status: not enrolled (no state file in %s)" % self.home] + said
            how = (": the service stopped, and waited to be enrolled" if service["engine"] == "stopped" else
                   ": the service runs and waits to be enrolled" if service.get("fresh") else
                   ": the service's last word is old, and whether it runs is not known")
            return 2, ["raqib2 agent status: not enrolled (no state file in %s)%s" % (self.home, how)] + service[
                "lines"] + said
        lines = []
        if self.state.get("enrolled"):
            moved = self.state.get("moved") if isinstance(self.state.get("moved"), dict) else None
            lines.append("enrolled to %s as %s%s" % (self.state.get("server"), self.state.get("name"), (
                " (moved from %s at %s, its credential kept)" % (moved.get("from"), moved.get("at")) if moved
                else "")))
        else:
            lines.append("%s (was enrolled to %s as %s)" % (NOT_ENROLLED, self.state.get("server"),
                                                             self.state.get("name")))
        answer = self.state.get("answer") or {}
        waiting = self.state.get("waiting", "not yet said")
        lines.append("last sent: %s" % (self.state.get("sent") or "never"))
        lines.append("the server's last answer: %s" % ("%s %s at %s" % (answer.get("status"), answer.get("word"),
                                                                          answer.get("at")) if answer else "none"))
        lines.append("lines waiting, at the last beat: %s%s" % ("more than " if self.state.get("more") else "",
                                                               waiting))
        lines.append("the engine's file: %s" % (self.state.get("file") or "read"))
        lines.append("gaps found and not yet said: %d" % len(self.state.get("gaps", [])))
        lines.append("last fault: %s" % (self.state.get("fault") or "none"))
        lines.extend(self.policy_lines())
        service = self.service()
        lines.extend(service["lines"])
        if not self.state.get("enrolled"):
            return 3, lines
        return (0 if service["known"] else ENGINE_NOT_KNOWN), lines   # ADR-0005 A-4: non-zero where not known


def judge_main(path, secret):
    """ADR-0010 B-5: `raqib2 agent judge PATH [--secret]` - a thing's owner and list read and judged as the agent
    judges its own, said for an administrator and for the rig; 0 where accepted, 2 where refused."""
    if SYSTEM != "nt":
        print("raqib2 agent judge: refused: a thing's list is judged on Windows alone (on this system the agent "
              "judges its files by their owner and mode)", file=sys.stderr)
        return 2
    own, fault = own_account()
    print("raqib2 agent judge: the account this runs as: %s" % (
        own if own is not None else "not read (%s): nothing is widened for it" % fault))
    answer, text, owner = winlist.judge_path(path, secret=secret, own=own, reader=READ_LIST)
    if text is not None:
        print("raqib2 agent judge: %s: its owner %s, its owner and list as read: %s" % (path, owner, text))
    if answer is None:
        print("raqib2 agent judge: %s: accepted%s" % (path, " as a secret's" if secret else ""))
        return 0
    print("raqib2 agent judge: %s %s: refused" % (path, answer))
    return 2


def main(args):
    """`raqib2 agent enrol|run|status|server|judge`, from the command's arguments."""
    if args.agent_command == "judge":
        return judge_main(args.path, args.secret)
    try:
        agent = Agent(args.home)
        if args.agent_command == "enrol":
            token = token_of(args.token, args.token_file)
            name = agent.enrol(args.server, token, name=args.name, ca=args.ca, events=args.events)
            print("raqib2 agent enrol: enrolled as %s; the credential is kept in %s %s" % (
                name, agent.path(CREDENTIAL), KEPT_MODE if SYSTEM != "nt" else KEPT_LIST))
            return 0
        if args.agent_command == "server":   # ADR-0005 C-7
            was = agent.move(args.server, ca=args.ca)
            if was is None:
                print("raqib2 agent server: it sends to %s already%s; nothing is changed" % (
                    agent.state["server"], ", verified by %s" % args.ca if args.ca else ""))
            else:
                print("raqib2 agent server: it now sends to %s%s (it sent to %s); its credential is kept, and the "
                      "service takes the new address at its next pass, with no start again" % (
                          agent.state["server"], ", verified by %s" % args.ca if args.ca else
                          " (verified by the system's store)", was[0]))
            return 0
        if args.agent_command == "run":
            if args.events and agent.state is not None:
                agent.state["events"] = args.events
            return agent.run(once=args.once, beat=args.beat, blind=args.blind or ())   # ADR-0013 decision 9: no --policy
        if args.agent_command == "status":
            code, lines = agent.status()
            for line in lines:
                print(line)
            return code
    except Fault as exc:
        print("raqib2 agent %s: refused: %s" % (args.agent_command, exc), file=sys.stderr)
        return 2
    return 2
