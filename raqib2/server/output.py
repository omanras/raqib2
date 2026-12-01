"""ADR-0011: the output to a collector - Splunk's HTTP event collector, from its published protocol. Nothing here was
measured against a real Splunk (open decision O-4): the collector's side in the tests is a stand of their own.

What is sent (decision 3): each alarm line the server keeps (its events) and each finding of the server's own, once
each, in order, one event each, of the tenant's own alone. How (decision 4): by the server's timer alone (Outputs),
never by the request that took a line; a mark per tenant, moved on the collector's word of success for the whole
batch alone; batches bounded by a count and by bytes; after a failure the same batch again, after a wait that grows.
The connection (decision 6): TLS, checked always - no setting turns the check off; no redirect followed (http.client
follows none); a time bound on the connection and on the answer, whose body is read bounded. Observe, do not act
(decision 8): the output tells, and changes nothing on any endpoint.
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
from raqib2.server import store, words

SCHEME = "https://"   # decision 6: https alone
PATH = "/services/collector/event"   # the collector's own path: the sender's, never the caller's
CONNECT_SECONDS = 5        # decision 6: the bound of the connection's making
ANSWER_SECONDS = 10        # and of each read of the answer, and of the answer read whole after the request
ANSWER_MOST = 4096         # the bytes of an answer read at most
SAID_MOST = 200            # the characters of a collector's own words kept
BATCH_EVENTS = 100         # decision 4: the events of one batch at most
BATCH_BYTES = 512 * 1024   # and the bytes of its body at most (one event larger alone is sent alone)
PASS_BATCHES = 20          # the batches of one tenant's pass of the timer at most
PASS_SECONDS = 60          # and the time after which it begins no other batch
TRUST_CERTIFICATES = 16    # decision 1: the certificates a trust given may hold at most
SOURCETYPES = {"alarm": "raqib2:alarm", "finding": "raqib2:finding", "trial": "raqib2:trial"}   # our names
OWNER = "output"           # what a sealed token is sealed with, beside its tenant: [tenant, OWNER]
TOKEN = re.compile(r"[\x21-\x7e]{8,128}\Z")   # a collector's token as typed: printable ASCII, no space
PEM = re.compile(r"-----BEGIN CERTIFICATE-----\n([A-Za-z0-9+/=\n]{1,8192}?)-----END CERTIFICATE-----")
HOST_LABEL = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?\Z")
LOG = logging.getLogger("raqib2.server.output")


class Refused(Exception):
    """A setting refused, in the page's words."""


# --- decisions 1 and 6: what is set, judged when set ------------------------------------------------------------

def address_judged(typed):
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
    address = "%s%s:%d" % (SCHEME, host.lower(), port)
    if not store.OUTPUT_ADDRESS.match(address) or len(address) > store.NAME:
        raise Refused(words.OUTPUT_ADDRESS_WRONG)
    return address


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


def seconds_of(at):
    """The collector's time: seconds since 1970, with its fraction, of a time in the one written form."""
    return store.millis(at) / 1000.0


def _refuse_constant(name):
    raise ValueError(name)


def parsed(raw):
    """A line as the event holds it: its JSON where it is JSON, else its text."""
    text = raw.decode("utf-8", "replace")
    try:
        return json.loads(text, parse_constant=_refuse_constant)
    except ValueError:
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
    out["time"] = seconds_of(own if isinstance(own, str) and event.instant(own) else line_row["received"])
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


def encoded(one):
    return json.dumps(one, ensure_ascii=True, separators=(",", ":"), allow_nan=False).encode("ascii")


# --- decision 6: the connection ----------------------------------------------------------------------------------

def context_of(trust):
    """TLS checked always: the system's store, or the certificates given as the trust alone. No option turns the
    check off: the context is the standard library's default, which requires a certificate and checks the name."""
    context = ssl.create_default_context(cadata=trust) if trust else ssl.create_default_context()
    context.minimum_version = ssl.TLSVersion.TLSv1_2
    return context


def https_post(host, port, context, path, body, headers):
    """The one way out: one POST over TLS, its connection bounded by CONNECT_SECONDS and each read of the answer by
    ANSWER_SECONDS, the answer read whole within ANSWER_SECONDS more and bounded to ANSWER_MOST bytes. A redirect
    is an answer like any other: never followed. Returns (status, the answer's bytes)."""
    connection = http.client.HTTPSConnection(host, port, context=context, timeout=CONNECT_SECONDS)
    try:
        connection.connect()
        connection.sock.settimeout(ANSWER_SECONDS)
        connection.request("POST", path, body=body, headers=headers)
        response = connection.getresponse()
        deadline = time.monotonic() + ANSWER_SECONDS
        data = b""
        while len(data) < ANSWER_MOST:
            if time.monotonic() > deadline:
                raise TimeoutError("the answer took longer than its bound")
            chunk = response.read(min(1024, ANSWER_MOST - len(data)))
            if not chunk:
                break
            data += chunk
        return response.status, data
    finally:
        connection.close()


def answer_judged(status, data):
    """Decision 5: success is 200 with the collector's code 0, and nothing else; else the status and the
    collector's own text and code, bounded and plain. (True, None) or (False, words)."""
    try:
        said = json.loads(data[:ANSWER_MOST].decode("utf-8"))
    except (UnicodeDecodeError, ValueError):
        said = None
    said = said if isinstance(said, dict) else {}
    code = said.get("code")
    if status == 200 and code == 0 and not isinstance(code, bool):
        return True, None
    return False, words.output_answered(status, plain(said.get("text", "")) if "text" in said else None,
                                        plain(code, 12) if code is not None else None)


class Sender:
    """Decision 6: the events to one collector - address (as the store keeps it), its token in plain, its trust -
    through a transport (https_post; the tests' seam, so that no test needs the network)."""

    def __init__(self, address, token, trust=None, transport=None):
        found = store.OUTPUT_ADDRESS.match(address)
        if found is None:
            raise ValueError("an address as the store keeps it")
        self.host, self.port = found.group(1).strip("[]"), int(found.group(2))
        self.token, self.trust = token, trust
        self.transport = transport or https_post

    def send(self, events):
        """One POST of the events, one JSON object after another: (True, None) where the collector said success;
        else (False, words) - its status and its words, or the fault's kind - never the token."""
        body = b"\n".join(encoded(one) for one in events)
        headers = {"Authorization": "Splunk " + self.token, "Content-Type": "application/json"}
        try:
            context = context_of(self.trust)
            status, data = self.transport(self.host, self.port, context, PATH, body, headers)
        except ssl.SSLCertVerificationError as exc:
            return False, words.output_untrusted(plain(getattr(exc, "verify_message", "") or ""))
        except (socket.timeout, TimeoutError):
            return False, words.OUTPUT_TIMED_OUT
        except ssl.SSLError as exc:
            return False, words.output_fault("TLS", type(exc).__name__)
        except (OSError, http.client.HTTPException, ValueError) as exc:
            return False, words.output_fault("connection", type(exc).__name__)
        return answer_judged(status, data)


# --- decisions 4 and 5: the timer's sending ----------------------------------------------------------------------

class Outputs:
    """The server's timer's sending, tenant by tenant. opener(tenant, sealed): the token in plain, or None where
    the server's key does not open it. offer() is the tick's: where a tenant's output is on, due, has what waits and
    none of its passes runs, a pass begins - in a thread of its own (threaded), so that one tenant's collector never
    delays another's sending or the rest of the tick. trial() is the page's."""

    def __init__(self, s, opener, clock, transport=None, threaded=True):
        self.store, self.opener, self.clock = s, opener, clock
        self.transport = transport
        self.threaded = threaded
        self.lock = threading.Lock()
        self.running = set()
        self.threads = []

    def offer(self, tenant, at):
        """The tick's, for one tenant: whether a pass of its output began."""
        row = self.store.output(tenant)
        if row is None or not row["enabled"] or row["next_try"] > store.millis(at):
            return False
        if not row["waiting"]["events"] and not row["waiting"]["findings"]:
            return False
        with self.lock:
            if tenant in self.running:
                return False
            self.running.add(tenant)
            self.threads = [t for t in self.threads if t.is_alive()]
        if not self.threaded:
            self.run(tenant)
            return True
        thread = threading.Thread(target=self.run, args=(tenant,), name="raqib2-output", daemon=True)
        with self.lock:
            self.threads.append(thread)
        thread.start()
        return True

    def run(self, tenant):
        try:
            self.step(tenant)
        except Exception as exc:   # the timer goes on; the fault by its kind alone, never a tenant's data
            LOG.error(words.LOG_OUTPUT, type(exc).__name__)
        finally:
            with self.lock:
                self.running.discard(tenant)

    def wait(self, timeout):
        """Every pass begun, waited for (at most timeout seconds each): the tests' and a stop's."""
        with self.lock:
            threads = list(self.threads)
        for thread in threads:
            thread.join(timeout)
        return not any(thread.is_alive() for thread in threads)

    def step(self, tenant):
        """One tenant's pass: its batches past its marks, one after another, until none waits, one failed, or
        PASS_BATCHES or PASS_SECONDS are reached. Returns the events the collector said it took."""
        begun, sent = time.monotonic(), 0
        for n in range(PASS_BATCHES):
            if n and time.monotonic() - begun > PASS_SECONDS:
                break
            row = self.store.output(tenant)
            if row is None or not row["enabled"]:
                break
            batch, to = self.batch(tenant, row)
            if not batch:
                break
            token = self.opener(tenant, row["token"])
            if token is None:
                self.store.output_failed(tenant, words.OUTPUT_KEY_UNOPENED, self.clock())
                break
            ok, said = Sender(row["address"], token, row["trust"], self.transport).send(batch)
            if not ok:
                self.store.output_failed(tenant, said, self.clock())
                break
            if not self.store.output_sent(tenant, (row["events_mark"], row["findings_mark"]), to, self.clock()):
                break   # set anew while it was sent: the next pass reads it as it is
            sent += len(batch)
        return sent

    def batch(self, tenant, row):
        """Decision 4: what lies past the marks - the events and the findings, merged by the server's time of each,
        each in its own order - bounded by BATCH_EVENTS and BATCH_BYTES; with the marks it reaches."""
        events = self.store.events(tenant, after=row["events_mark"], limit=BATCH_EVENTS)
        findings = self.store.findings(tenant, after=row["findings_mark"], limit=BATCH_EVENTS)
        merged = heapq.merge([(e["received"], 0, e["seq"], e) for e in events],
                             [(f["at"], 1, f["seq"], f) for f in findings], key=lambda one: one[:3])
        hosts, batch, size = {}, [], 0
        marks = [row["events_mark"], row["findings_mark"]]
        for _at, which, seq, one in merged:
            name = one["endpoint"]
            if name is not None and name not in hosts:
                held = self.store.endpoint(tenant, name)
                hosts[name] = (held or {}).get("host") or name
            made = (alarm_event if which == 0 else finding_event)(one, hosts.get(name), row)
            length = len(encoded(made)) + 1
            if batch and (len(batch) >= BATCH_EVENTS or size + length > BATCH_BYTES):
                break
            batch.append(made)
            size += length
            marks[which] = seq
        return batch, tuple(marks)

    def trial(self, tenant, row, at):
        """Decision 7: one event marked as a trial, sent now: (ok, the collector's answer in words)."""
        token = self.opener(tenant, row["token"])
        if token is None:
            return False, words.OUTPUT_KEY_UNOPENED
        one = _framed({"raqib2": "trial", "words": words.OUTPUT_TRIAL_EVENT, "at": at}, "trial", None, row)
        one["time"] = seconds_of(at)
        return Sender(row["address"], token, row["trust"], self.transport).send([one])
