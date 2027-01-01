"""ADR-0011: the output to a collector - Splunk's HTTP event collector, from its published protocol. Nothing here was
measured against a real Splunk (open decision O-4): the collector's side in the tests is a stand of their own.

What is sent (decision 3): each alarm line the server keeps (its events) and each finding of the server's own, once
each, in order, one event each, of the tenant's own alone. How (decision 4): by the server's timer alone (Outputs),
never by the request that took a line; a mark per tenant, moved on the collector's word of success for the whole
batch alone; batches bounded by a count and by bytes; after a failure the same batch again, after a wait that grows.
The connection (decision 6): TLS, checked always - no setting turns the check off; no redirect followed (http.client
follows none); a time bound on the connection and on the answer, whose body is read bounded. Observe, do not act
(decision 8): the output tells, and changes nothing on any endpoint.

Amendment C: a finding that speaks of the output is never sent by it, and the events set aside in one pass make one
finding (C-1); an address the server's own system answers for and all of 0.0.0.0/8 are refused, an IPv6 address that
carries an IPv4 one judged as both, and no default takes a private network's address (C-2); a blank event, its
indexed fields and one event too large are the event's (C-4); the TLS handshake is within the one bound (C-5).

ADR-0019: each output has a form - the present one (unchanged, byte for byte), OCSF 1.3.0 or CEF, made in forms.py -
and a kind of destination: today's collector, which takes every form as its events, or a receiver of an HTTPS POST,
lines of JSON or of CEF, its secret in a header (decision 7). Three streams leave, each in its own order, merged by
the server's time: alarm lines, the server's findings, and the administrators' record (decision 6), each line keyed by
its stream and order number (decision 8). A change of the output's destination is first sent, as its own record
line, to the destination before, by one bounded call; then it takes effect, and where it was not taken an alarm of the
server's says so (decision 6). Failure is ADR-0011's, unchanged, for both kinds and every form (decision 9).
"""

import base64
import binascii
import heapq
import http.client
import ipaddress
import json
import logging
import re
import socket
import ssl
import threading
import time

from raqib import event
from raqib2 import onebound
from raqib2.server import forms, store, words

SCHEME = "https://"   # decision 6: https alone
PATH = "/services/collector/event"   # the collector's own path: the sender's, never the caller's
CALL_SECONDS = 15          # A-2: one bound of time for a whole call - the name, the connection, TLS, the
                           # sending and the whole answer - held whatever the far side does
ANSWER_MOST = 4096         # the bytes of an answer read at most
SAID_MOST = 200            # the characters of a collector's own words kept
BATCH_EVENTS = 100         # decision 4: the events of one batch at most
BATCH_BYTES = 512 * 1024   # and the bytes of its body at most (one event larger alone is sent alone)
PASS_BATCHES = 20          # the batches of one tenant's pass of the timer at most
PASS_SECONDS = 60          # and the time after which it begins no other batch
PASSES_MOST = 8            # A-7: the tenants' passes at once; the rest wait for a tick, the longest waiting first
STOP_SECONDS = 20          # A-7: what the server's stop waits for the passes running
REFUSED_CODES = (5, 6, 12, 13, 15)   # A-1, C-4: a 400 for what an event is (no data, its form, its event field,
                                     # a blank event, its indexed fields); and a 413 (TOO_LARGE), sent one by one
INDEX_CODE = 7             # a 400 for the index: the output's setting, never an event's
TRUST_CERTIFICATES = 16    # decision 1: the certificates a trust given may hold at most
SOURCETYPES = {"alarm": "raqib2:alarm", "finding": "raqib2:finding", "trial": "raqib2:trial",   # our names
               "record": "raqib2:record",   # ADR-0019 decision 6: the record's lines, in the present form
               store.FORM_OCSF: "raqib2:ocsf", store.FORM_CEF: "raqib2:cef"}   # and every line of the new forms
RECEIVER_EVENT_CODES = (400, 413, 422)   # ADR-0019 decision 7, A-3: a receiver's refusal of a line for its form
#                                          (415 and every other refusal are the destination's: the output's failure)
CONTENT_TYPES = {store.FORM_PRESENT: "application/x-ndjson", store.FORM_OCSF: "application/x-ndjson",
                 store.FORM_CEF: "text/plain; charset=us-ascii"}   # decision 7: a receiver's lines, by form
OWNER = "@output"          # A-5: a sealed token's owner beside its tenant - a name no account can have (no @)
TOKEN = re.compile(r"[\x21-\x7e]{8,128}\Z")   # a collector's token as typed: printable ASCII, no space
PEM = re.compile(r"-----BEGIN CERTIFICATE-----\n([A-Za-z0-9+/=\n]{1,8192}?)-----END CERTIFICATE-----")
HOST_LABEL = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?\Z")
LOG = logging.getLogger("raqib2.server.output")


class Refused(Exception):
    """A setting refused, in the page's words."""


# --- decisions 1 and 6: what is set, judged when set ------------------------------------------------------------

# A-4, C-2: what an address may be. Refused always: the machine's own (loopback, and an address the server's own
# system answers for), unspecified and all of 0.0.0.0/8, the link's alone, multicast; a private network's (RFC 1918,
# unique-local) taken only by the installation's kind and the provider's word (private_ok), never by a default.
REFUSED_ALWAYS = (("is_loopback", "the machine's own (loopback)"), ("is_unspecified", "unspecified"),
                  ("is_link_local", "of the link alone (link-local)"), ("is_multicast", "multicast"))
THIS_NETWORK = ipaddress.IPv4Network((0, 8))   # C-2: 0.0.0.0/8, "this network" (RFC 1122), by its number
PRIVATE = [ipaddress.ip_network((ipaddress.IPv4Address(first << 24 | second << 16), bits))   # RFC 1918's three,
           for first, second, bits in ((10, 0, 8), (172, 16, 12), (192, 168, 16))] + [   # by their numbers, and
    ipaddress.ip_network((ipaddress.IPv6Address(0xFC << 120), 7))]   # the unique-local range (RFC 4193)
NAT64 = ipaddress.IPv6Network((0x64FF9B << 96, 96))   # C-2: the well-known prefix of NAT64 (RFC 6052), by its number
# ADR-0012 C-13: NAT64's prefix for local use (RFC 8215), a /48 beside the well-known one, by its number; a network
# takes from it a prefix of 48 to 96 bits, so the IPv4 address it carries is read at each place RFC 6052 gives
NAT64_LOCAL = ipaddress.IPv6Network(((0x64FF9B << 16 | 1) << 80, 48))
# RFC 6052's places, by bytes: (its parts, where its suffix begins) for /48, /56, /64 - each a place only where its
# u octet (byte 8) and its suffix are nought - and /96, a place always
NAT64_PLACES = ((((6, 8), (9, 11)), 11), (((7, 8), (9, 12)), 12), (((9, 13),), 13), (((12, 16),), None))
ISATAP_ID, ISATAP_MASK = 0x00005EFE, 0xFDFFFFFF   # C-13: ISATAP's interface identifier (RFC 5214), its u bit aside
COMPATIBLE = ipaddress.IPv6Network((0, 96))           # an IPv4-compatible address's prefix (RFC 4291, deprecated)
DISCARD_PORT = 9   # C-2: the port a datagram socket is connected to, to ask the system its own source: nothing is sent


def own_address(address):
    """C-2: whether the server's own system answers for an address - the address it would send from to reach it is
    that address itself. Asked of the system by a datagram socket connected to it, which sends nothing; an address
    the system cannot reach is not its own."""
    ip = ipaddress.ip_address(address)
    try:
        with socket.socket(socket.AF_INET6 if ip.version == 6 else socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.connect((str(ip), DISCARD_PORT))
            return ipaddress.ip_address(sock.getsockname()[0].split("%")[0]) == ip
    except (OSError, ValueError):
        return False


def carried(ip):
    """C-2: the IPv4 addresses an IPv6 address carries - mapped, compatible, 6to4, Teredo (its server and its
    client), and NAT64's well-known prefix; ADR-0012 C-13: NAT64's prefix for local use (each place a prefix of its
    lengths puts one) and ISATAP's form. None for an IPv4 address or another IPv6 one."""
    if ip.version != 6:
        return []
    found = [ip.ipv4_mapped, ip.sixtofour] + list(ip.teredo or ())
    if ip in COMPATIBLE and int(ip) > 1:
        found.append(ipaddress.IPv4Address(int(ip) & 0xFFFFFFFF))
    if ip in NAT64:
        found.append(ipaddress.IPv4Address(int(ip) & 0xFFFFFFFF))
    if ip in NAT64_LOCAL:
        packed = ip.packed
        for parts, suffix in NAT64_PLACES:
            if suffix is None or (packed[8] == 0 and not any(packed[suffix:])):
                found.append(ipaddress.IPv4Address(b"".join(packed[a:b] for a, b in parts)))
    if (int(ip) >> 32) & ISATAP_MASK == ISATAP_ID:
        found.append(ipaddress.IPv4Address(int(ip) & 0xFFFFFFFF))
    return [one for one in found if one is not None]


def _refused_one(ip, private_ok, own):
    for name, said in REFUSED_ALWAYS:
        if getattr(ip, name):
            return words.output_refused_address(said)
    if ip.version == 4 and ip in THIS_NETWORK:
        return words.output_refused_address(words.OUTPUT_THIS_NETWORK)
    if any(ip in net for net in PRIVATE if net.version == ip.version) and not private_ok:
        return words.output_refused_address(words.OUTPUT_PRIVATE_NOT_ALLOWED)
    if own(str(ip)):
        return words.output_refused_address(words.OUTPUT_OWN_ADDRESS)
    return None


def address_refused(address, private_ok=False, own=None):
    """A-4, C-2: the rule that refuses an address (words), or None where it is taken. An IPv6 address that carries an
    IPv4 one is judged as itself and as each it carries, and all must pass. private_ok: a private network's address
    taken (no default takes one). own: the reader of whether the server's own system answers for an address
    (own_address, unless the caller gives its own)."""
    ip = ipaddress.ip_address(address)
    reader = own if own is not None else own_address
    for one in [ip] + carried(ip):
        said = _refused_one(one, private_ok, reader)
        if said:
            return said
    return None


def address_judged(typed, private_ok=False):
    """Decision 6: the collector's address as typed - https://collector.example:8088, or collector.example:8088: a
    host name or an address and a port from 1 to 65535; no path, query, user or fragment - in the one form the store keeps; else Refused."""
    text = typed.strip() if isinstance(typed, str) else ""
    if text[:8].lower() == SCHEME:
        text = text[8:]
    elif "://" in text:
        raise Refused(words.OUTPUT_ADDRESS_WRONG)
    text = text[:-1] if text.endswith("/") else text   # the empty path alone: the collector's path is ours
    found = re.fullmatch(r"(\[[0-9A-Fa-f:.]{2,45}\]|[A-Za-z0-9.-]{1,253}):([0-9]{1,5})", text)
    if found is None or not 1 <= int(found.group(2)) <= 65535:
        raise Refused(words.OUTPUT_ADDRESS_WRONG)
    host, port = found.group(1), int(found.group(2))
    try:
        if host.startswith("["):
            ipaddress.IPv6Address(host[1:-1])
        elif re.fullmatch(r"[0-9.]+", host):
            ipaddress.IPv4Address(host)
        elif not all(HOST_LABEL.match(label) for label in host.split(".")):
            raise ValueError(host)
    except ValueError:
        raise Refused(words.OUTPUT_ADDRESS_WRONG) from None
    literal = host[1:-1] if host.startswith("[") else host if re.fullmatch(r"[0-9.]+", host) else None
    refused = address_refused(literal, private_ok) if literal is not None else None
    if refused:
        raise Refused(refused)
    address = "%s%s:%d" % (SCHEME, host.lower(), port)
    if not store.OUTPUT_ADDRESS.match(address) or len(address) > store.NAME:
        raise Refused(words.OUTPUT_ADDRESS_WRONG)
    return address


def receiver_judged(typed, private_ok=False):
    """ADR-0019 decision 7: a receiver's address as typed - https://receiver.example:8443/a/path - judged as a
    collector's is (address_judged), with a path of plain characters (store.OUTPUT_PATH; "/" where none is typed) and
    no query, name-and-password or fragment: (the address as the store keeps it, its path); else Refused."""
    text = typed.strip() if isinstance(typed, str) else ""
    if any(ch in text for ch in "?#@\\") or not text.isascii():
        raise Refused(words.OUTPUT_RECEIVER_WRONG)
    rest = text[8:] if text[:8].lower() == SCHEME else text
    if "://" in rest:
        raise Refused(words.OUTPUT_RECEIVER_WRONG)
    slash = rest.find("/")
    head, path = (rest, "/") if slash < 0 else (rest[:slash], rest[slash:])
    if path != "/" and (len(path) > store.NAME or not store.OUTPUT_PATH.match(path)):
        raise Refused(words.OUTPUT_RECEIVER_WRONG)
    try:
        return address_judged(head, private_ok), path
    except Refused as exc:
        said = words.OUTPUT_RECEIVER_WRONG if exc.args[0] == words.OUTPUT_ADDRESS_WRONG else exc.args[0]
        raise Refused(said) from None


def token_judged(typed):
    """Decision 2: a collector's token as typed (printable ASCII, no space, 8 to 128 characters); else Refused."""
    if not isinstance(typed, str) or not TOKEN.match(typed):
        raise Refused(words.OUTPUT_TOKEN_WRONG)
    return typed


def field_judged(typed):
    """Decision 1: an index, a source or a source type: None where not given, else a short plain text."""
    text = typed.strip() if isinstance(typed, str) else ""
    if not text:
        return None
    if not store.OUTPUT_FIELD_TEXT.match(text):
        raise Refused(words.OUTPUT_FIELD_WRONG)
    return text


def trust_judged(typed):
    """Decision 1: the trust - None (the system's store) where nothing is given, else a certificate file's text:
    PEM CERTIFICATE blocks alone, 1 to TRUST_CERTIFICATES of them, at most store.TRUST_MOST bytes, each of base64
    that opens, and the whole taken by the TLS library as a trust; else Refused."""
    text = typed.replace("\r\n", "\n").strip() if isinstance(typed, str) else ""
    if not text:
        return None
    if not text.isascii() or len(text) > store.TRUST_MOST - 1:
        raise Refused(words.OUTPUT_TRUST_WRONG)
    blocks = PEM.findall(text)
    if PEM.sub("", text).strip() or not 1 <= len(blocks) <= TRUST_CERTIFICATES:
        raise Refused(words.OUTPUT_TRUST_WRONG)
    try:
        for block in blocks:
            if not base64.b64decode("".join(block.split()), validate=True):
                raise ValueError("empty")
        ssl.create_default_context(cadata=text + "\n")
    except (ValueError, binascii.Error, ssl.SSLError):
        raise Refused(words.OUTPUT_TRUST_WRONG) from None
    return text + "\n"


# --- decision 3: what is sent ------------------------------------------------------------------------------------

def plain(text, most=SAID_MOST):
    """Words of another's (a collector's) made plain: printable ASCII, bounded; anything else a question mark."""
    return "".join(ch if 32 <= ord(ch) < 127 else "?" for ch in str(text)[:most])


JSON_ESCAPE = re.compile(r'\\(?:u([0-9A-Fa-f]{4})|(["\\/bfnrt]))')
JSON_ESCAPED = {'"': '"', "\\": "\\", "/": "/", "b": "\b", "f": "\f", "n": "\n", "r": "\r", "t": "\t"}


def unescaped(text):
    """ADR-0020 A-12 (G-5): words with JSON's escapes unmade - a secret said back with a character escaped is the
    secret all the same."""
    return JSON_ESCAPE.sub(lambda m: chr(int(m.group(1), 16)) if m.group(1) else JSON_ESCAPED[m.group(2)], text)


def unsaid(text, secret):
    """ADR-0019 A-1: words of another's with a destination's secret taken out - each whole saying of it, and an end
    that is a beginning of it (where the words were cut there, by a read's bound or by a cut of words). ADR-0020 A-12
    (G-5): looked for as given and with JSON's escapes unmade; where it is found only so, the words are kept unmade."""
    if not secret or text is None:
        return text
    if secret in unescaped(text) and unescaped(text) != text:   # ADR-0021 A-17 (G-3): both forms taken out together
        text = unescaped(text)
    text = text.replace(secret, words.OUTPUT_TOKEN_WORD)   # its words hold a space, which no secret holds
    for k in range(min(len(secret) - 1, len(text)), 0, -1):
        if text.endswith(secret[:k]):
            return text[:-k]
    return text


def said_of(text, secret, most):
    """ADR-0019 A-1: words of another's made plain and bounded, the secret taken out before the cut, and an end the
    cut left that is a beginning of it taken out after: no whole or part of it at the cut, wherever it was said."""
    return unsaid(plain(unsaid(str(text), secret), most), secret)


def seconds_of(at):
    """The collector's time: seconds since 1970, with its fraction, of a time in the one written form."""
    return store.millis(at) / 1000.0


def _refuse_constant(name):
    raise ValueError(name)


def parsed(raw):
    """A line as the event holds it: its JSON where it is read as JSON, else its text (A-1: any failure of the
    reading - a depth past the reader's, a constant JSON has not - leaves it as its text)."""
    text = raw.decode("utf-8", "replace")
    try:
        got = json.loads(text, parse_constant=_refuse_constant)
        encoded(got)   # what is read must be written again
        return got
    except Exception:
        return text


def _framed(body, kind, host, row):
    out = {"time": None, "event": body}
    if host:
        out["host"] = host
    for word, column in (("index", "target_index"), ("source", "source")):
        if row.get(column):
            out[word] = row[column]
    out["sourcetype"] = row.get("sourcetype") or SOURCETYPES[kind]
    return out


def alarm_event(line_row, host, output_row):
    """Decision 3: one line the server keeps (an alarm line, or a break) as one event of the collector's form: its
    time the line's own where it has one (else its receipt's), its host the endpoint's host name, and its body the
    line whole - parsed where it is JSON - with the endpoint's enrolled name and the kind. A break that came as its
    digest alone is sent as what it is: its digest, the line on the endpoint."""
    raw = line_row["line"]
    body = {"raqib2": "alarm", "endpoint": line_row["endpoint"], "seq": line_row["seq"],
            "received": line_row["received"]}
    if raw:
        body["line"] = parsed(raw)
        body["kind"] = line_row["kind"] or store.NOT_AN_EVENT
    else:
        body["line"] = None
        body["digest"] = line_row["digest"]
        body["kind"] = "break"
    if line_row["broken"] is not None:
        body["broken"], body["reason"] = line_row["broken"], line_row["reason"]
    own = body["line"].get("time") if isinstance(body["line"], dict) else None
    out = _framed(body, "alarm", host, output_row)
    out["time"] = seconds_of(own if isinstance(own, str) and store.TIME_FORM.match(own) and event.instant(own)
                             else line_row["received"])   # ADR-0019 A-5: the console's one form, ASCII digits alone
    return out


def finding_event(finding_row, host, output_row):
    """Decision 3: one finding of the server's own as one event: its time, the endpoint's host name where it is an
    endpoint's, and its body - the endpoint's enrolled name, the kind and its words. Its line, which names its tenant
    by id, is not sent."""
    said = words.finding_kind(finding_row["kind"])
    body = {"raqib2": "finding", "endpoint": finding_row["endpoint"], "kind": finding_row["kind"],
            "words": said + (": " + finding_row["detail"] if finding_row["detail"] else ""),
            "seq": finding_row["seq"], "at": finding_row["at"]}
    for word in ("heard", "beat"):
        if finding_row[word] is not None:
            body[word] = finding_row[word]
    out = _framed(body, "finding", host, output_row)
    out["time"] = seconds_of(finding_row["at"])
    return out


def record_event(record_row, output_row):
    """ADR-0019 decision 6: one line of the administrators' record in the present form - its order, when, who, what,
    its digest and the digest before it; never its chained line, which names the store's own number of the
    organisation."""
    body = {"raqib2": "record", "seq": record_row["seq"], "at": record_row["at"], "who": record_row["who"],
            "what": record_row["what"], "digest": record_row["digest"], "prev": record_row["prev"]}
    out = _framed(body, "record", None, output_row)
    out["time"] = seconds_of(record_row["at"])
    return out


def encoded(one):
    return json.dumps(one, ensure_ascii=True, separators=(",", ":"), allow_nan=False).encode("ascii")


STREAM_OF = {0: "alarm", 1: "finding", 2: "record"}   # which stream a line of a batch is of, by its place in it


def made(which, row, host, output_row):
    """ADR-0019: one line of a stream (which: 0 an alarm line or a break, 1 a finding of the server's own, 2 a line of
    the record) in the output's form, for its kind of destination - (its bytes, its counts). The present form is
    today's, unchanged; a collector takes OCSF's object or CEF's text as its event, framed as today's (its time, the
    endpoint's host name, an index, a source and a source type where set); a receiver takes the line itself."""
    form = output_row["form"]
    if form == store.FORM_PRESENT:
        one = (alarm_event(row, host, output_row) if which == 0 else finding_event(row, host, output_row)
               if which == 1 else record_event(row, output_row))
        return encoded(one), {}
    if form == store.FORM_OCSF:
        body, counts = (forms.ocsf_line(row, host) if which == 0 else forms.ocsf_finding(row, host) if which == 1
                        else forms.ocsf_record(row))
        seconds = body["time"] / 1000.0
    else:
        body, counts = (forms.cef_alarm(row, host) if which == 0 else forms.cef_finding(row, host) if which == 1
                        else forms.cef_record(row))
        seconds = seconds_of(forms.line_time(row) if which == 0 else row["at"])   # A-7: one framing time
    if output_row["kind"] == store.KIND_RECEIVER:
        return (encoded(body) if form == store.FORM_OCSF else body.encode("ascii")), counts
    framed = _framed(body, form, host if which != 2 else None, output_row)
    framed["time"] = seconds
    return encoded(framed), counts


# --- decision 6 and A-2, A-4: the connection -------------------------------------------------------------------------

def context_of(trust):
    """TLS checked always: the system's store, or the certificates given as the trust alone. No option turns the
    check off: the context is the standard library's default, which requires a certificate and checks the name."""
    context = ssl.create_default_context(cadata=trust) if trust else ssl.create_default_context()
    context.minimum_version = ssl.TLSVersion.TLSv1_2
    return context


def resolve(host, port, seconds):
    """A-4: the addresses a name answers with, found once, within seconds (A-2: in a thread of its own, waited for
    no longer). An address given as such is its own answer."""
    found = {}

    def work():
        try:
            found["got"] = [info[4][0] for info in socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)]
        except Exception as exc:   # the name's own failure, by its kind
            found["fault"] = exc

    thread = threading.Thread(target=work, name="raqib2-output-name", daemon=True)
    thread.start()
    thread.join(max(seconds, 0))
    if thread.is_alive():
        raise TimeoutError("the name was not found within the time bound")
    if "fault" in found:
        raise found["fault"]
    return list(dict.fromkeys(found["got"]))


class TooLarge(ValueError):
    """ADR-0022 decision 7: an answer past the bound its caller gave, where the caller asked for it whole: refused."""


def https_post(host, port, context, path, body, headers, address=None, deadline=None):
    """The one way out (A-2, A-4): one POST over TLS to the address judged (address), TLS checking the NAME
    (host: the server's name and the Host header), within one deadline for the whole call - each wait (the
    connecting, the handshake, each write, each read) given what is left of it and no more (ADR-0028 D-7:
    raqib2/onebound.py), and a watchdog that shuts the socket at the deadline: the bound holds whether or not
    that wakes a wait. The answer is read to ANSWER_MOST bytes. A redirect is an answer like any other: never
    followed. Returns (status, its bytes). ADR-0022 decision 7: https_call, with POST and ANSWER_MOST."""
    return https_call(host, port, context, path, body, headers, address=address, deadline=deadline)


def https_call(host, port, context, path, body, headers, address=None, deadline=None, method="POST",
               most=ANSWER_MOST, whole=False):
    """ADR-0022 decision 7: https_post generalised - GET or POST, the answer read to most bytes (the caller's bound);
    whole: an answer past most is refused (TooLarge), never cut. The same deadline, watchdog, TLS and no redirect
    followed."""
    if method not in ("GET", "POST"):
        raise ValueError("a method of the road: GET or POST")
    deadline = deadline if deadline is not None else time.monotonic() + CALL_SECONDS
    left = lambda: deadline - time.monotonic()
    held, ended = {}, threading.Event()

    def shut():
        ended.set()
        for sock in list(held.values()):
            onebound.end_socket(sock)

    watchdog = threading.Timer(max(left(), 0), shut)
    watchdog.daemon = True
    watchdog.start()
    connection = None
    try:
        raw = onebound.connected((address or host, port), left)
        held["raw"] = raw
        tls = context.wrap_socket(raw, server_hostname=host, do_handshake_on_connect=False)
        held["tls"] = tls   # C-5: within the watchdog's reach before the handshake begins
        onebound.in_turns(tls, left, tls.do_handshake)
        connection = http.client.HTTPSConnection(host, port, context=context)
        connection.sock = onebound.Bounded(tls, left)   # D-7: each write, each read of the answer
        connection.request(method, path, body=body, headers=headers)
        # read on the socket held here, closed here alone
        response = http.client.HTTPResponse(connection.sock, method=method)
        response.begin()
        data = b""
        bound = most + 1 if whole else most   # whole: one byte past the bound read, to know it was passed
        while len(data) < bound:
            if time.monotonic() > deadline:
                raise TimeoutError("the answer took longer than its bound")
            chunk = response.read(min(1024, bound - len(data)))
            if not chunk:
                break
            data += chunk
        if ended.is_set():
            raise TimeoutError("the call took longer than its bound")
        if whole and len(data) > most:
            raise TooLarge("an answer past its bound of %d bytes" % most)
        return response.status, data
    except (OSError, http.client.HTTPException, ValueError):
        if ended.is_set() or time.monotonic() >= deadline:
            raise TimeoutError("the call took longer than its bound") from None
        raise
    finally:
        watchdog.cancel()
        if connection is not None:
            connection.close()
        for sock in held.values():
            try:
                sock.close()
            except OSError:
                pass


def answer_judged(status, data, secret=None):
    """Decision 5 and A-1: success is 200 with the collector's code 0, and nothing else. A 400 for what an event is
    (REFUSED_CODES) is the event's ("event"); the index refused is the setting's; anything else the output's
    ("failure"). (kind, words) - kind "ok", "event" or "failure". ADR-0019 A-1: the secret is taken out of each part
    of the collector's words before it is cut (said_of)."""
    try:
        said = json.loads(data[:ANSWER_MOST].decode("utf-8"))
    except Exception:
        said = None
    said = said if isinstance(said, dict) else {}
    code = said.get("code")
    if status == 200 and code == 0 and not isinstance(code, bool):
        return "ok", None
    text = said_of(said.get("text", ""), secret, ANSWER_MOST) if "text" in said else None
    told = words.output_answered(status, text, said_of(code, secret, 12) if code is not None else None)
    if status == 400 and code == INDEX_CODE:
        return "failure", words.OUTPUT_INDEX_REFUSED + "; " + told
    if status == 400 and code in REFUSED_CODES:
        return "event", told
    if status == 413:   # C-4: a batch too large is sent one by one; one event too large alone is set aside
        return "event", told
    return "failure", told


def receiver_answer_judged(status, data, secret=None):
    """ADR-0019 decision 7: a receiver's answer - any success (2xx) moves the marks; a refusal of a line for its form
    (RECEIVER_EVENT_CODES; A-3: never 415, which is the destination's) is the line's, sent one by one and set aside as
    a collector's is; anything else the output's failure. Its words are its own, plain and bounded, the secret taken
    out before the cut and after it (A-1)."""
    told = words.output_receiver_answered(status, said_of(data.decode("utf-8", "replace"), secret, SAID_MOST) or None)
    if 200 <= status < 300:
        return "ok", None
    if status in RECEIVER_EVENT_CODES:
        return "event", told
    return "failure", told


class Sender:
    """Decision 6, A-2, A-4: the events to one collector - address (as the store keeps it), its token in plain,
    its trust - through a transport (https_post; the tests' seam, so that no test needs the network). The name is
    found once at each sending (resolver), every address it answers with judged (private_ok: a private network's
    taken), and the connection made to an address judged."""

    def __init__(self, address, token, trust=None, transport=None, resolver=None, private_ok=False,
                 kind=store.KIND_COLLECTOR, path=None, form=store.FORM_PRESENT):
        found = store.OUTPUT_ADDRESS.match(address)
        if found is None:
            raise ValueError("an address as the store keeps it")
        self.host, self.port = found.group(1).strip("[]"), int(found.group(2))
        self.token, self.trust = token, trust
        self.transport, self.resolver = transport or https_post, resolver or resolve
        self.private_ok = private_ok
        self.kind, self.form = kind, form   # ADR-0019 decision 7: a receiver's path, its secret in a header
        self.path = PATH if kind == store.KIND_COLLECTOR else (path or "/")

    def send(self, events):
        """One POST of the events, one JSON object after another: (kind, words) as answer_judged() says, or
        ("failure", words) for a fault - its kind - or an address refused. A-5: the token's text is taken out of
        every word kept."""
        kind, said = self._send(events)
        if said is not None:   # ADR-0019 A-1: out before the cut, and an end the cut left that begins it out after
            said = said_of(said, self.token, SAID_MOST * 2)
        return kind, said

    def _send(self, events):
        lines = [one if isinstance(one, bytes) else encoded(one) for one in events]
        if self.kind == store.KIND_COLLECTOR:
            body = b"\n".join(lines)
            headers = {"Authorization": "Splunk " + self.token, "Content-Type": "application/json"}
        else:   # ADR-0019 decision 7: lines, each ended; the secret in a header
            body = b"".join(line + b"\n" for line in lines)
            headers = {"Authorization": "Bearer " + self.token, "Content-Type": CONTENT_TYPES[self.form]}
        deadline = time.monotonic() + CALL_SECONDS
        try:
            addresses = self.resolver(self.host, self.port, deadline - time.monotonic())
            if not addresses:
                return "failure", words.output_fault("name", "no address")
            for one in addresses:
                refused = address_refused(one, self.private_ok)
                if refused:
                    return "failure", refused
            context = context_of(self.trust)
            status, data = self.transport(self.host, self.port, context, self.path, body, headers,
                                          address=addresses[0], deadline=deadline)
        except ssl.SSLCertVerificationError as exc:
            return "failure", words.output_untrusted(plain(getattr(exc, "verify_message", "") or ""))
        except (socket.timeout, TimeoutError):
            return "failure", words.OUTPUT_TIMED_OUT
        except ssl.SSLError as exc:
            return "failure", words.output_fault("TLS", type(exc).__name__)
        except (OSError, http.client.HTTPException, ValueError) as exc:
            return "failure", words.output_fault("connection", type(exc).__name__)
        return (answer_judged if self.kind == store.KIND_COLLECTOR else receiver_answer_judged)(status, data,
                                                                                               self.token)


# --- decisions 4 and 5, A-1, A-2, A-7: the timer's sending ---------------------------------------------------

class Outputs:
    """The server's timer's sending. opener(tenant, sealed): the token in plain, or None where the server's key
    does not open it; private_ok(tenant): whether a private network's address is taken for it (A-4). due() is the
    tick's, for each tenant; dispatch() begins the passes of those due - at most PASSES_MOST at once, the longest
    waiting first, each in a thread of its own (threaded), so that one tenant's collector never delays another's
    sending or the rest of the tick. stop ends them with the server."""

    def __init__(self, s, opener, clock, transport=None, threaded=True, resolver=None, private_ok=None):
        self.store, self.opener, self.clock = s, opener, clock
        self.transport, self.resolver = transport, resolver
        self.private_ok = private_ok or (lambda tenant: False)   # C-2: a caller that does not say is refused
        self.threaded = threaded
        self.lock = threading.Lock()
        self.running = set()
        self.threads = []
        self.stop = threading.Event()

    def due(self, tenant, at):
        """The tick's, for one tenant: the millisecond since which its output waits where a pass is due - a trial
        asked, or it is on, past its wait, and something waits - else None."""
        row = self.store.output(tenant)
        if row is None:
            return None
        if row["trial_asked"] is not None:
            return store.millis(row["trial_asked"])
        if row["told"] is not None:   # ADR-0019 decision 6: a change waits to be told, whether it is on or off
            return store.millis(row["set_at"])
        if not row["enabled"] or row["next_try"] > store.millis(at):
            return None
        if not any(row["waiting"].values()):
            return None
        return row["next_try"] or store.millis(row["sent_at"] or row["set_at"])

    def dispatch(self, due):
        """A-7: the passes of the tenants due ({tenant: since}), the longest waiting first, while fewer than
        PASSES_MOST run; the rest wait for a tick. Returns the tenants begun."""
        begun = []
        for tenant in sorted(due, key=lambda t: (due[t], t)):
            with self.lock:
                if self.stop.is_set() or len(self.running) >= PASSES_MOST:
                    break
                if tenant in self.running:
                    continue
                self.running.add(tenant)
                self.threads = [t for t in self.threads if t.is_alive()]
            begun.append(tenant)
            if not self.threaded:
                self.run(tenant)
                continue
            thread = threading.Thread(target=self.run, args=(tenant,), name="raqib2-output", daemon=True)
            with self.lock:
                self.threads.append(thread)
            thread.start()
        return begun

    def offer(self, tenant, at):
        """One tenant's pass, where it is due: whether it began."""
        since = self.due(tenant, at)
        return since is not None and bool(self.dispatch({tenant: since}))

    def run(self, tenant):
        """A-1: whatever ends a pass is that output's failure - counted, said by its kind, its next try set."""
        try:
            self.step(tenant)
        except Exception as exc:
            try:
                self.store.output_failed(tenant, words.output_fault("pass", type(exc).__name__), self.clock())
            except Exception as again:   # the store itself failed: by its kind alone, never a tenant's data
                LOG.error(words.LOG_OUTPUT, type(again).__name__)
        finally:
            with self.lock:
                self.running.discard(tenant)

    def wait(self, timeout):
        """Every pass begun, waited for within timeout seconds in all: the tests' and the server's stop."""
        ends = time.monotonic() + timeout
        with self.lock:
            threads = list(self.threads)
        for thread in threads:
            thread.join(max(ends - time.monotonic(), 0))
        return not any(thread.is_alive() for thread in threads)

    def sender(self, tenant, row, token):
        return Sender(row["address"], token, row["trust"], self.transport, self.resolver, self.private_ok(tenant),
                      kind=row["kind"], path=row["path"], form=row["form"])

    def step(self, tenant):
        """One tenant's pass: a trial asked (A-2), then its batches past its marks, one after another, until none
        waits, one failed, one set an event aside, the server stops, or PASS_BATCHES or PASS_SECONDS are reached. The
        events set aside in the pass are said in one finding (C-1), written in the same write as the marks that pass
        them, before they move (ADR-0012 C-13): the pass ends with that batch. Returns the events the collector took
        or that were set aside."""
        return self.batches(tenant, [])

    def batches(self, tenant, asides):
        row = self.store.output(tenant)
        if row is not None and row["told"] is not None:   # ADR-0019 decision 6, A-2: the destination before, first -
            self.tell(tenant, row)                        # before a trial too: nothing goes by the new before
            row = self.store.output(tenant)
        if row is not None and row["trial_asked"] is not None and row["told"] is None:
            self.trial(tenant, row)
        begun, sent = time.monotonic(), 0
        for n in range(PASS_BATCHES):
            if self.stop.is_set() or (n and time.monotonic() - begun > PASS_SECONDS):
                break
            row = self.store.output(tenant)
            if row is None or not row["enabled"] or row["told"] is not None:   # a change since: told first, next pass
                break
            batch, to = self.batch(tenant, row)
            if not batch:
                break
            token = self.opener(tenant, row["token"])
            if token is None:
                self.store.output_failed(tenant, unopened_said(row), self.clock())
                break
            sender = self.sender(tenant, row, token)
            marks, settings = (row["events_mark"], row["findings_mark"], row["record_mark"]), row["settings"]
            kind, said = sender.send([line for _which, _seq, line, _counts in batch])
            if kind == "ok":
                if not self.store.output_sent(tenant, marks, to, self.clock(), settings,
                                              counts=summed(counts for _w, _s, _l, counts in batch)):
                    break   # set anew while it was sent: the next pass reads it as it is
                sent += len(batch)
            elif kind == "event":
                done = self.one_by_one(tenant, sender, batch, marks, settings, said if len(batch) == 1 else None,
                                       asides)
                if done is None:
                    break
                sent += done
                if asides:   # C-13: its finding written with its marks; the next pass reads on
                    break
            else:
                self.store.output_failed(tenant, said, self.clock())
                break
        return sent

    def one_by_one(self, tenant, sender, batch, marks, settings, said=None, asides=None):
        """A-1, C-1: a batch answered as an event's fault, sent one by one; the one the collector refuses for what it
        is, alone, is set aside - kept in asides (what, its seq, the collector's words) for the pass's one finding;
        the mark passes it; it stays in the store. ADR-0012 C-13: until the first is set aside each mark moves as its
        event is taken; from it on, the marks move once, at the batch's end (or before a failure), in the same write
        as the finding that says them, written first. The count done, or None where the pass ends (a failure of the
        output, or set anew)."""
        done, marks, start, taken = 0, list(marks), None, 0
        asides = asides if asides is not None else []
        carried = []   # ADR-0019 decision 9: the counts of what was taken, moved with the marks that pass it
        for which, seq, line, counts in batch:
            kind, told = ("event", said) if said is not None else sender.send([line])
            to = list(marks)
            to[which] = seq
            if kind not in ("event", "ok"):
                if not taken:   # ADR-0020 A-12 (G-1): no line of the batch taken - nothing set aside, no mark moves
                    del asides[:]
                elif start is not None and not self.passed(tenant, start, marks, settings, asides, carried):
                    return None
                self.store.output_failed(tenant, told, self.clock())
                return None
            if kind == "event":
                asides.append((ASIDE_WHAT[which], seq, told))
                start = tuple(marks) if start is None else start
            else:
                carried.append(counts)
                taken += 1
            if start is None:
                if not self.store.output_sent(tenant, tuple(marks), tuple(to), self.clock(), settings,
                                              counts=summed(carried)):
                    return None
                carried = []
            marks, done = to, done + 1
        if len(batch) > 1 and not taken:   # ADR-0019 A-3: a destination that takes no line of a batch is failing,
            what, seq, told = asides[0]     # not fed lines each at fault: no mark moves, nothing is set aside
            del asides[:]
            self.store.output_failed(tenant, words.output_all_refused(len(batch), told), self.clock())
            return None
        if start is not None and not self.passed(tenant, start, marks, settings, asides, carried):
            return None
        return done

    def passed(self, tenant, start, marks, settings, asides, carried=()):
        """C-13: the marks moved past the events set aside, in one write with the finding that says them."""
        what, seq, told = asides[0]
        return self.store.output_sent(tenant, start, tuple(marks), self.clock(), settings, aside=(
            len(asides), words.output_aside_said(len(asides), what, seq, told)), counts=summed(carried))

    def batch(self, tenant, row):
        """Decision 4 and A-3: what lies past the marks - the events the output sends and the findings, merged by
        the server's time of each, each in its own order - bounded by BATCH_EVENTS and BATCH_BYTES:
        ([(0 for an event or 1 for a finding, its seq, the event made)], the marks it reaches)."""
        events = self.store.output_events(tenant, after=row["events_mark"], limit=BATCH_EVENTS)
        findings = self.store.output_findings(tenant, after=row["findings_mark"], limit=BATCH_EVENTS)   # C-1
        record = self.store.output_record(tenant, after=row["record_mark"], limit=BATCH_EVENTS)   # ADR-0019 dec. 6
        merged = heapq.merge([(e["received"], 0, e["seq"], e) for e in events],
                             [(f["at"], 1, f["seq"], f) for f in findings],
                             [(r["at"], 2, r["seq"], r) for r in record], key=lambda one: one[:3])
        hosts, batch, size = {}, [], 0
        marks = [row["events_mark"], row["findings_mark"], row["record_mark"]]
        for _at, which, seq, one in merged:
            name = one.get("endpoint")
            if name is not None and name not in hosts:
                held = self.store.endpoint(tenant, name)
                hosts[name] = (held or {}).get("host") or name
            line, counts = made(which, one, hosts.get(name), row)
            length = len(line) + 1   # decision 8: the bounds of today, for each form after it is made
            if batch and (len(batch) >= BATCH_EVENTS or size + length > BATCH_BYTES):
                break
            batch.append((which, seq, line, counts))
            size += length
            marks[which] = seq
        return batch, tuple(marks)

    def trial(self, tenant, row):
        """Decision 7 and A-2: the trial asked on the page, sent by the timer's pass; its answer kept for the page
        and said in the record (A-5: what happened - sent and answered what, or not sent and why)."""
        token = self.opener(tenant, row["token"])
        if token is None:
            kind, said = "failure", unopened_said(row)
            what = words.record_trial(False, said)
        else:
            at = self.clock()
            kind, said = self.sender(tenant, row, token).send([trial_made(at, row)])
            what = words.record_trial(True, said)
        answer = words.OUTPUT_TRIAL_OK if kind == "ok" else words.output_trial_failed(said)
        self.store.output_trial_done(tenant, row["trial_asked"], answer[:store.REASON], self.clock(),
                                     words.record_output([what]))

    def tell(self, tenant, row):
        """ADR-0019 decision 6: the change of the output, as its own line of the record, sent first to the destination
        before (row["told"]: its address, kind, form, path, sealed secret and trust) by one call within its one bound;
        then the change takes effect - whether or not it was taken: where it was not, an alarm of the server's own
        says so and leaves by the output as it is now. No record line is written here."""
        before, seq = row["told"], row["told_seq"]
        token = self.opener(tenant, before["token"])
        lines = self.store.output_record(tenant, after=seq - 1, limit=1, upto=seq)
        if token is None:   # ADR-0029 AM-3: by what was kept of that destination - none held, or one not opened
            kind, said = "failure", words.OUTPUT_KEY_UNOPENED if before["token"] else words.OUTPUT_TOLD_UNHELD
        elif not lines:
            kind, said = "failure", words.OUTPUT_TOLD_GONE
        else:
            shape = {"form": before["form"], "kind": before["kind"], "path": before["path"],
                     "target_index": before["index"], "source": before["source"], "sourcetype": before["sourcetype"]}
            line, _counts = made(2, lines[0], None, shape)
            sender = Sender(before["address"], token, before["trust"], self.transport, self.resolver,
                            self.private_ok(tenant), kind=before["kind"], path=before["path"], form=before["form"])
            kind, said = sender.send([line])
        answer = words.OUTPUT_TOLD_TAKEN if kind == "ok" else words.output_told_not(said)
        self.store.output_told(tenant, seq, self.clock(), answer[:store.REASON], kind == "ok")


ASIDE_WHAT = {0: "alarm line", 1: "finding", 2: "record line"}   # A-1, ADR-0019: what an event set aside was


def unopened_said(row):
    """ADR-0029 AK-2: why the opener gave no token of an output's row, by the row itself: none is held, or the one
    held is not opened."""
    return words.OUTPUT_KEY_UNOPENED if row["token"] else words.OUTPUT_TOKEN_UNHELD


def summed(counts):
    """ADR-0019 decision 9: the counts of the lines given, added up."""
    out = dict.fromkeys(store.OUTPUT_COUNTS, 0)
    for one in counts:
        for key in out:
            out[key] += one.get(key, 0)
    return out


def trial_made(at, row):
    """ADR-0011 decision 7, ADR-0019: the trial in the output's form - one event that holds no line of any endpoint,
    framed for a collector as today's (the present form's is today's, unchanged), the line itself for a receiver."""
    form = row["form"]
    if form == store.FORM_PRESENT:   # the present form's own object, to a collector and a receiver alike
        body, kind = {"raqib2": "trial", "words": words.OUTPUT_TRIAL_EVENT, "at": at}, "trial"
    else:
        body, kind = (forms.ocsf_trial(at) if form == store.FORM_OCSF else forms.cef_trial(at)), form
    if row["kind"] == store.KIND_RECEIVER and form != store.FORM_PRESENT:
        return encoded(body) if isinstance(body, dict) else body.encode("ascii")
    one = _framed(body, kind, None, row)
    one["time"] = seconds_of(at)
    return encoded(one)
