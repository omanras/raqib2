"""ADR-0022: single sign-on by OpenID Connect - an organisation's own provider.

Decisions 9 and 10, the ID token read whole: a small reader of ours that splits the token, decodes its three parts
(strict base64url), reads its header and its claims (JSON objects, no key twice) and judges them; the signature is
the pinned `cryptography` library's alone - RSASSA-PKCS1-v1_5 with SHA-256 (RS256) over an RSA key of 2048 to 8192
bits, ECDSA with SHA-256 (ES256) over a P-256 key, its raw r||s made DER by the library's own encode_dss_signature.
No cryptography of ours. The algorithm is the one the console's list (ALGORITHM_OF) gives the key's type, never the
token's header alone: the header's alg must equal it, and none, every HS algorithm and every other is refused before
any key is looked at. A header with crit, jku, x5u or jwk is refused, and nothing it names is fetched.

Decisions 4, 7 and 8, the outbound road: discovery, the keys and the token endpoint, each by one bounded call of
output.https_call (GET or POST, its own bound of bytes, ten seconds, the address judged at each call as an output's
is, no redirect followed, TLS checked always), at most two at once per organisation and eight in the installation;
the keys kept in the process per organisation for an hour, fetched again for a key id not known at most once in five
minutes. Of an answer only what is parsed is used, in the console's words; errors are of a fixed list (CALL_ERRORS).

Decisions 1, 2, 13: what an administrator sets, judged when set (issuer, client id, secret, claims, scopes, the role
table); the claim's values matched to a role.
"""

import base64
import binascii
import hashlib
import http.client
import ipaddress
import json
import math
import re
import secrets
import socket
import ssl
import threading
import time
import urllib.parse

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec, padding, rsa
from cryptography.hazmat.primitives.asymmetric.utils import encode_dss_signature

from raqib2.server import output, store, words

# --- decision 9: the token, verified whole ------------------------------------------------------------------------

TOKEN_MOST = 16 * 1024          # the bytes of an ID token at most
ALGORITHM_OF = {"RSA": "RS256", "EC": "ES256"}   # the console's one list: a key's type gives its one algorithm
ALGORITHMS = tuple(ALGORITHM_OF.values())
REFUSED_HEADER = ("crit", "jku", "x5u", "jwk")   # a header naming any of these is refused; nothing it names fetched
RSA_BITS = (2048, 8192)         # an RSA key's size, at least and at most
EC_COORDINATE = 32              # the bytes of a P-256 key's x and y, and of an ES256 signature's r and s
KID_MOST = 256                  # the characters of a key id
KEYS_MOST = 64                  # the keys of one keys document read at most
SKEW = 60                       # seconds of skew for exp, nbf and an iat ahead
IAT_BEHIND = 10 * 60            # an iat at most this many seconds behind now
SUB_MOST = 255                  # the bytes of a sub
AUDIENCES_MOST = 32             # the values of an aud list read at most
B64URL = re.compile(r"[A-Za-z0-9_-]*\Z")
# decision 9: every refusal by its kind - a record line says the kind alone, never the token
REFUSALS = ("form", "algorithm", "header", "key id", "key unknown", "key", "signature", "issuer", "audience",
            "party", "expired", "not yet", "issued", "nonce", "subject", "auth time")


class Refused(Exception):
    """The token refused, by its kind (one of REFUSALS): the words are the console's, never the token's."""

    def __init__(self, kind):
        super().__init__(kind)
        self.kind = kind


class UnknownKey(Refused):
    """The header's key id is not among the keys kept: the caller may fetch them again, within its bounds."""

    def __init__(self):
        super().__init__("key unknown")


def part_of(text):
    """Strict base64url, no padding, in its one form (the bits past the last byte nought): the bytes, else Refused."""
    if not isinstance(text, str) or not B64URL.match(text) or len(text) % 4 == 1:
        raise Refused("form")
    try:
        raw = base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))
    except (ValueError, binascii.Error):
        raise Refused("form") from None
    if base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=") != text:
        raise Refused("form")
    return raw


def _no_key_twice(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise ValueError("a key twice")
        out[key] = value
    return out


def _no_constant(name):
    raise ValueError(name)


def object_of(raw, kind="form"):
    """A JSON object of UTF-8 with no key twice in it or in any object it holds; else Refused(kind)."""
    try:
        got = json.loads(raw.decode("utf-8"), object_pairs_hook=_no_key_twice, parse_constant=_no_constant)
    except (ValueError, UnicodeDecodeError, RecursionError):
        raise Refused(kind) from None
    if not isinstance(got, dict):
        raise Refused(kind)
    return got


def _number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def _text_bytes(value):
    try:
        return len(value.encode("utf-8"))
    except UnicodeEncodeError:
        return -1


def key_of(jwk):
    """A key of a keys document (RFC 7517) as the console keeps it - (kid, algorithm, public key) - or None where it
    is not one the console takes: its use sig or absent; an alg, where given, the one its type gives; no private
    part; an RSA key of RSA_BITS, an EC key on P-256 alone."""
    if not isinstance(jwk, dict):
        return None
    kty, kid = jwk.get("kty"), jwk.get("kid")
    if kty not in ALGORITHM_OF or not isinstance(kid, str) or not 0 < len(kid) <= KID_MOST:
        return None
    algorithm = ALGORITHM_OF[kty]
    if jwk.get("use", "sig") != "sig" or jwk.get("alg", algorithm) != algorithm:
        return None
    if any(private in jwk for private in ("d", "p", "q", "dp", "dq", "qi", "oth", "k")):
        return None
    try:
        if kty == "RSA":
            n, e = int.from_bytes(part_of(jwk.get("n")), "big"), int.from_bytes(part_of(jwk.get("e")), "big")
            key = rsa.RSAPublicNumbers(e, n).public_key()
            if not RSA_BITS[0] <= key.key_size <= RSA_BITS[1]:
                return None
        else:
            if jwk.get("crv") != "P-256":
                return None
            x, y = part_of(jwk.get("x")), part_of(jwk.get("y"))
            if len(x) != EC_COORDINATE or len(y) != EC_COORDINATE:
                return None
            key = ec.EllipticCurvePublicNumbers(int.from_bytes(x, "big"), int.from_bytes(y, "big"),
                                                ec.SECP256R1()).public_key()
    except (Refused, ValueError, TypeError):
        return None
    return kid, algorithm, key


def keys_of(document):
    """The keys of a keys document ({"keys": [...]}) the console takes, by key id - the first of a key id held twice
    alone - at most KEYS_MOST read; {} where it holds none."""
    found = {}
    listed = document.get("keys") if isinstance(document, dict) else None
    for jwk in (listed if isinstance(listed, list) else [])[:KEYS_MOST]:
        got = key_of(jwk)
        if got is not None and got[0] not in found:
            found[got[0]] = (got[1], got[2])
    return found


def header_of(token):
    """Decision 9, before any key: the token's form (at most TOKEN_MOST, three parts of strict base64url, a header of
    JSON with no key twice), its alg one of the console's list, no crit, jku, x5u or jwk, and a key id. Returns
    (header, the three parts); else Refused."""
    if not isinstance(token, str) or not token.isascii() or not 0 < len(token) <= TOKEN_MOST:
        raise Refused("form")
    parts = token.split(".")
    if len(parts) != 3 or not all(parts):
        raise Refused("form")
    header = object_of(part_of(parts[0]))
    if header.get("alg") not in ALGORITHMS:
        raise Refused("algorithm")
    if any(name in header for name in REFUSED_HEADER):
        raise Refused("header")
    kid = header.get("kid")
    if not isinstance(kid, str) or not 0 < len(kid) <= KID_MOST:
        raise Refused("key id")
    return header, parts


def signature_checked(algorithm, key, signing_input, signature):
    """The signature, by the library's primitives alone: True where it verifies."""
    try:
        if algorithm == "RS256" and isinstance(key, rsa.RSAPublicKey):
            key.verify(signature, signing_input, padding.PKCS1v15(), hashes.SHA256())
            return True
        if algorithm == "ES256" and isinstance(key, ec.EllipticCurvePublicKey) and len(signature) == 2 * EC_COORDINATE:
            der = encode_dss_signature(int.from_bytes(signature[:EC_COORDINATE], "big"),
                                       int.from_bytes(signature[EC_COORDINATE:], "big"))
            key.verify(der, signing_input, ec.ECDSA(hashes.SHA256()))
            return True
    except (InvalidSignature, ValueError):
        return False
    return False


def verified(token, keys, issuer, client, nonce_digest, now_seconds):
    """Decision 9: the ID token verified whole against the keys kept ({kid: (algorithm, key)}), the issuer and the
    client id set, the nonce's digest kept with its start, at now_seconds. Returns its claims; else Refused by kind
    (UnknownKey where the key id is not kept)."""
    header, parts = header_of(token)
    held = keys.get(header["kid"])
    if held is None:
        raise UnknownKey()
    algorithm, key = held
    if header["alg"] != algorithm:
        raise Refused("algorithm")   # the key's own algorithm, from the console's list, never the header's alone
    payload, signature = part_of(parts[1]), part_of(parts[2])
    if not signature_checked(algorithm, key, (parts[0] + "." + parts[1]).encode("ascii"), signature):
        raise Refused("signature")
    claims = object_of(payload)
    return claims_judged(claims, issuer, client, nonce_digest, now_seconds)


def claims_judged(claims, issuer, client, nonce_digest, now_seconds):
    """Decision 9: iss, aud (and azp), exp, nbf, iat, nonce and sub of a verified token's claims."""
    if claims.get("iss") != issuer:
        raise Refused("issuer")
    aud = claims.get("aud")
    audiences = [aud] if isinstance(aud, str) else aud if isinstance(aud, list) and aud else None
    if audiences is None or len(audiences) > AUDIENCES_MOST or not all(isinstance(a, str) for a in audiences):
        raise Refused("audience")
    if client not in audiences:
        raise Refused("audience")
    if (len(audiences) > 1 or "azp" in claims) and claims.get("azp") != client:
        raise Refused("party")
    exp, nbf, iat = claims.get("exp"), claims.get("nbf"), claims.get("iat")
    if not _number(exp) or not now_seconds < exp + SKEW:
        raise Refused("expired")
    if nbf is not None and (not _number(nbf) or nbf - SKEW > now_seconds):
        raise Refused("not yet")
    if not _number(iat) or iat > now_seconds + SKEW or iat < now_seconds - IAT_BEHIND:
        raise Refused("issued")
    nonce = claims.get("nonce")
    if not isinstance(nonce, str) or not isinstance(nonce_digest, str) or not secrets.compare_digest(
            store.digest_of(nonce).encode("ascii"), nonce_digest.encode("ascii", "replace")):
        raise Refused("nonce")
    sub = claims.get("sub")
    if not isinstance(sub, str) or not 0 < _text_bytes(sub) <= SUB_MOST:
        raise Refused("subject")
    if "auth_time" in claims and not _number(claims["auth_time"]):
        raise Refused("auth time")
    return claims


# --- decision 6: PKCE, state, nonce -------------------------------------------------------------------------------

def random_value():
    """A random value of the road (state, nonce, a pending row's, the PKCE verifier): 32 bytes, base64url."""
    return secrets.token_urlsafe(32)


def challenge_of(verifier):
    """RFC 7636's S256: base64url of the SHA-256 of the verifier, without padding."""
    return base64.urlsafe_b64encode(hashlib.sha256(verifier.encode("ascii")).digest()).decode("ascii").rstrip("=")


# --- decisions 1, 2, 13: what is set, judged when set --------------------------------------------------------------

ADDRESS_MOST = 1000             # the bytes of an address an administrator sets or a document names
CLIENT = re.compile(r"[\x21-\x7e]{1,200}\Z")
SECRET = re.compile(r"[\x21-\x7e]{8,256}\Z")
CLAIM_PART = re.compile(r"[A-Za-z0-9_:-]{1,64}\Z")
CLAIM_PARTS_MOST = 3
SCOPE = re.compile(r"[A-Za-z0-9_.:-]{1,64}\Z")
SCOPES_TICKED = ("profile", "email")   # decision 1: the fixed list ticked; openid always; never offline_access
SCOPE_NEVER = ("openid", "offline_access", "profile", "email")
ROLE_ROWS_MOST = 100
VALUE_MOST = store.NAME
GROUP_VALUES_MOST = 500         # decision 13: the values of a claim read at most
NAME_CLAIM = "preferred_username"   # the claim that names a person where none is set
PATH_CHARS = r"[A-Za-z0-9._~%!$&'()*+,;=:@/-]"
QUERY_CHARS = r"[A-Za-z0-9._~%!$&'()*+,;=:@/?-]"
HOST = re.compile(r"(\[[0-9A-Fa-f:.]{2,45}\]|[A-Za-z0-9](?:[A-Za-z0-9.-]{0,251}[A-Za-z0-9])?)(?::([0-9]{1,5}))?\Z")
DISCOVERY = "/.well-known/openid-configuration"


class SettingRefused(Exception):
    """A setting refused, in the page's words."""


def address_parts(text):
    """An https address as the console takes it: (host, port, the path with its query) - https alone, no user, no
    fragment, plain characters, at most ADDRESS_MOST bytes; else None. A literal address is returned as it is (judged
    by the caller)."""
    if not isinstance(text, str) or not text.isascii() or not 8 < len(text) <= ADDRESS_MOST or not text.startswith(
            "https://"):
        return None
    rest = text[8:]
    if any(ch in rest for ch in "#\\@ ") or any(ord(ch) < 33 or ord(ch) > 126 for ch in rest):
        return None
    slash = min([i for i in (rest.find("/"), rest.find("?")) if i >= 0] or [len(rest)])
    authority, target = rest[:slash], rest[slash:]
    found = HOST.match(authority)
    if found is None:
        return None
    host, port = found.group(1), int(found.group(2)) if found.group(2) else 443
    if not 1 <= port <= 65535:
        return None
    path, _q, query = target.partition("?")
    if (path and not path.startswith("/")) or not re.fullmatch(PATH_CHARS + "*", path) or not re.fullmatch(
            QUERY_CHARS + "*", query):
        return None
    if host.startswith("["):
        try:
            ipaddress.IPv6Address(host[1:-1])
        except ValueError:
            return None
    elif re.fullmatch(r"[0-9.]+", host):
        try:
            ipaddress.IPv4Address(host)
        except ValueError:
            return None
    elif not all(output.HOST_LABEL.match(label) for label in host.split(".")):
        return None
    return host, port, (path or "/") + ("?" + query if query else "")


def literal_of(host):
    """The address a host given as one names, or None for a name."""
    if host.startswith("["):
        return host[1:-1]
    return host if re.fullmatch(r"[0-9.]+", host) else None


def address_judged(text, private_ok, words_wrong):
    """An address the server will call (discovery, token, keys), judged when set: its form, and a literal address
    as an output's is (output.address_refused). The address as given; else SettingRefused."""
    parts = address_parts(text)
    if parts is None:
        raise SettingRefused(words_wrong)
    literal = literal_of(parts[0])
    refused = output.address_refused(literal, private_ok) if literal is not None else None
    if refused:
        raise SettingRefused(refused)
    return text


def issuer_judged(typed, private_ok):
    """Decision 2: the issuer as typed (kept exactly: its trailing slash too), https, no query and no fragment."""
    text = typed.strip() if isinstance(typed, str) else ""
    parts = address_parts(text)
    if parts is None or "?" in text:
        raise SettingRefused(words.SSO_ISSUER_WRONG)
    return address_judged(text, private_ok, words.SSO_ISSUER_WRONG)


def discovery_of(issuer):
    """Decision 4: the discovery address of an issuer (OpenID Connect Discovery 4: a trailing slash taken away)."""
    return (issuer[:-1] if issuer.endswith("/") else issuer) + DISCOVERY


def client_judged(typed):
    text = typed.strip() if isinstance(typed, str) else ""
    if not CLIENT.match(text):
        raise SettingRefused(words.SSO_CLIENT_WRONG)
    return text


def secret_judged(typed):
    """Decision 3: a client secret as typed - printable ASCII, no space, 8 to 256 characters; else refused in words
    that never say it back."""
    if not isinstance(typed, str) or not SECRET.match(typed):
        raise SettingRefused(words.SSO_SECRET_WRONG)
    return typed


def claim_judged(typed, default=None):
    """Decision 13: a claim - top-level, or a path of at most three plain parts joined by dots; default where none
    is typed."""
    text = typed.strip() if isinstance(typed, str) else ""
    if not text:
        return default
    parts = text.split(".")
    if len(parts) > CLAIM_PARTS_MOST or not all(CLAIM_PART.match(p) for p in parts):
        raise SettingRefused(words.SSO_CLAIM_WRONG)
    return text


def scopes_judged(ticked, more):
    """Decision 1: openid, those ticked of SCOPES_TICKED, and at most one more word of plain characters (never
    offline_access): the scopes as the store keeps them, joined by a space."""
    chosen = ["openid"] + [s for s in SCOPES_TICKED if s in ticked]
    extra = more.strip() if isinstance(more, str) else ""
    if extra:
        if not SCOPE.match(extra) or extra in SCOPE_NEVER:
            raise SettingRefused(words.SSO_SCOPE_WRONG)
        chosen.append(extra)
    return " ".join(chosen)


def roles_judged(text):
    """Decision 13: the role table as typed - one row a line, the role first (one of store.ROLES) and then the value,
    compared exactly; at most ROLE_ROWS_MOST rows, a value once. [(value, role)]."""
    rows, seen = [], set()
    for line in (text or "").replace("\r\n", "\n").split("\n"):
        if not line.strip():
            continue
        role, _sp, value = line.strip().partition(" ")
        value = value.strip()
        if role not in store.ROLES or not value or not 0 < _text_bytes(value) <= VALUE_MOST or any(
                ord(ch) < 32 or ord(ch) == 127 for ch in value) or value in seen:
            raise SettingRefused(words.SSO_ROLES_WRONG)
        seen.add(value)
        rows.append((value, role))
    if len(rows) > ROLE_ROWS_MOST:
        raise SettingRefused(words.SSO_ROLES_WRONG)
    return rows


def roles_text(rows):
    """The role table as the page shows it back: one row a line."""
    return "\n".join("%s %s" % (role, value) for value, role in rows)


MOVED = "moved"   # decision 13: the claim's values were sent elsewhere (a reference instead of values)


def values_of(claims, path):
    """Decision 13: the values the claim at path holds - a string, or a list of strings (at most GROUP_VALUES_MOST
    read) - or MOVED where the provider sent a reference in their place, or [] where none."""
    parts = path.split(".")
    names = claims.get("_claim_names")
    if isinstance(names, dict) and parts[0] in names:
        return MOVED
    held = claims
    for part in parts:
        held = held.get(part) if isinstance(held, dict) else None
    if isinstance(held, str):
        return [held]
    if isinstance(held, list):
        return [v for v in held[:GROUP_VALUES_MOST] if isinstance(v, str)]
    return []


def role_matched(values, rows):
    """Decision 13: the highest role a row of the table gives a value held (rows: [(value, role)]); None: no match."""
    given = {value: role for value, role in rows}
    matched = {given[v] for v in values if v in given}
    for role in store.ROLES:   # the one list, highest first
        if role in matched:
            return role
    return None


def name_of(claims, path):
    """Decision 12: the provider's name for the person - the name claim's value, a string of at most store.NAME
    bytes with no control character - or None."""
    held = claims
    for part in path.split("."):
        held = held.get(part) if isinstance(held, dict) else None
    if not isinstance(held, str) or not 0 < _text_bytes(held) <= store.NAME or any(
            ord(ch) < 32 or ord(ch) == 127 for ch in held):
        return None
    return held


# --- decisions 4, 7, 8: the outbound road ---------------------------------------------------------------------------

CALL_SECONDS = 10               # decision 7: one bound of time for each call
DISCOVERY_MOST = 64 * 1024      # discovery and keys: the bytes of an answer at most
KEYS_MOST_BYTES = 64 * 1024
TOKEN_ANSWER_MOST = 32 * 1024   # the token endpoint's answer
AT_ONCE_TENANT, AT_ONCE_ALL = 2, 8   # calls at once: per organisation, and in the installation
WAIT_TURN = 2                   # seconds a call waits for its turn in the installation before it is refused
KEYS_KEPT = 3600                # the keys kept in the process, per organisation, for an hour
KEYS_AGAIN = 5 * 60             # a key id not known fetches them again at most once in five minutes
FETCHES_AN_HOUR = 10            # decision 8: discovery fetched from the page, per organisation, in an hour
CODE_MOST = 2048                # the characters of an authorization code read at most
# decision 7: the errors of a call, a fixed list (the status number said with "refused by status")
CALL_ERRORS = ("no connection", "TLS not trusted", "timed out", "not JSON", "too large", "refused by status",
               "address refused", "busy")
AUTH_METHODS = ("client_secret_basic", "client_secret_post")


class CallFailed(Exception):
    """A call of the road failed, by its kind (one of CALL_ERRORS), with the status where one was answered and the
    rule's words where an address was refused."""

    def __init__(self, kind, status=None, said=None):
        super().__init__(kind)
        self.kind, self.status, self.said = kind, status, said

    def words(self):
        return words.sso_call_failed(self.kind, self.status, self.said)


class Road:
    """Decision 7: the console's calls to organisations' providers. transport: output.https_call's form (the tests'
    seam); resolver: output.resolve's. Each organisation's calls and keys are its own (decision 19)."""

    def __init__(self, transport=None, resolver=None, clock=None):
        self.transport = transport or output.https_call
        self.resolver = resolver or output.resolve
        self.clock = clock or time.monotonic
        self.lock = threading.Lock()
        self.all = threading.BoundedSemaphore(AT_ONCE_ALL)
        self.each = {}      # {tenant: semaphore}
        self.keys = {}      # {tenant: {"address", "keys", "at", "tried"}}
        self.fetched = {}   # {tenant: [monotonic of each fetch from the page]}

    def _semaphore(self, tenant):
        with self.lock:
            if tenant not in self.each:
                self.each[tenant] = threading.BoundedSemaphore(AT_ONCE_TENANT)
            return self.each[tenant]

    def call(self, tenant, address, most, trust, private_ok, method="GET", body=None, headers=None):
        """One bounded call to address: (status, the JSON object answered) for a 200 answer of JSON; else
        CallFailed. Within the organisation's two at once and the installation's eight."""
        mine = self._semaphore(tenant)
        if not mine.acquire(blocking=False):
            raise CallFailed("busy")
        try:
            if not self.all.acquire(timeout=WAIT_TURN):
                raise CallFailed("busy")
            try:
                return self._call(address, most, trust, private_ok, method, body, headers)
            finally:
                self.all.release()
        finally:
            mine.release()

    def _call(self, address, most, trust, private_ok, method, body, headers):
        parts = address_parts(address)
        if parts is None:
            raise CallFailed("address refused", said=words.SSO_ADDRESS_WRONG)
        host, port, target = parts
        name = literal_of(host) or host
        deadline = time.monotonic() + CALL_SECONDS
        try:
            found = self.resolver(name, port, deadline - time.monotonic())
            if not found:
                raise CallFailed("no connection")
            for one in found:
                refused = output.address_refused(one, private_ok)
                if refused:
                    raise CallFailed("address refused", said=refused)
            context = output.context_of(trust)
            status, data = self.transport(name, port, context, target, body, dict(headers or {}, Accept=(
                "application/json")), address=found[0], deadline=deadline, method=method, most=most, whole=True)
        except CallFailed:
            raise
        except output.TooLarge:
            raise CallFailed("too large") from None
        except ssl.SSLCertVerificationError:
            raise CallFailed("TLS not trusted") from None
        except (socket.timeout, TimeoutError):
            raise CallFailed("timed out") from None
        except (OSError, http.client.HTTPException, ValueError):
            raise CallFailed("no connection") from None
        if status != 200:
            raise CallFailed("refused by status", status=status)
        try:
            return status, object_of(data)
        except Refused:
            raise CallFailed("not JSON") from None

    def page_fetch_allowed(self, tenant):
        """Decision 8: ten fetches of discovery an hour per organisation from the page; True where this one may go,
        counted."""
        now = self.clock()
        with self.lock:
            held = [t for t in self.fetched.get(tenant, []) if now - t < 3600]
            if len(held) >= FETCHES_AN_HOUR:
                self.fetched[tenant] = held
                return False
            self.fetched[tenant] = held + [now]
            return True

    def discover(self, tenant, issuer, trust, private_ok):
        """Decision 4: the issuer's discovery document fetched once and judged - its issuer equal to the one set, byte
        for byte; each address https and judged; RS256 or ES256 offered. What is found, in the console's own keeping:
        {issuer, authorization, token, keys, iss_sent, auth}; else CallFailed or SettingRefused."""
        _status, document = self.call(tenant, discovery_of(issuer), DISCOVERY_MOST, trust, private_ok)
        return found_of(document, issuer, private_ok)

    def keys_for(self, tenant, address, trust, private_ok, kid=None):
        """Decision 7: the organisation's keys - kept for KEYS_KEPT; fetched again where they are older, or where kid
        is not among them and the last fetch is KEYS_AGAIN behind (else kept as they are: the caller refuses in fixed
        words). {kid: (algorithm, key)}."""
        now = self.clock()
        with self.lock:
            held = self.keys.get(tenant)
            if held is not None and held["address"] != address:
                held = None
            fresh = held is not None and now - held["at"] < KEYS_KEPT
            wanted = kid is not None and held is not None and kid not in held["keys"]
            if fresh and not wanted:
                return held["keys"]
            if held is not None and now - held["tried"] < KEYS_AGAIN and (fresh or wanted):
                return held["keys"]   # fetched within five minutes: one call, not one each
            if held is not None:
                held["tried"] = now
            else:
                self.keys[tenant] = {"address": address, "keys": {}, "at": now - KEYS_KEPT, "tried": now}
        _status, document = self.call(tenant, address, KEYS_MOST_BYTES, trust, private_ok)
        got = keys_of(document)
        with self.lock:
            self.keys[tenant] = {"address": address, "keys": got, "at": now, "tried": now}
        return got

    def forget(self, tenant):
        """The organisation's keys let go (its setting changed)."""
        with self.lock:
            self.keys.pop(tenant, None)

    def token(self, tenant, setting, secret, code, verifier, redirect, private_ok):
        """Decision 6: the code taken to the token endpoint, with the verifier and the client's secret (basic or
        post, as discovery offered): the ID token (a string), else CallFailed or Refused("form")."""
        form = {"grant_type": "authorization_code", "code": code, "redirect_uri": redirect, "code_verifier": verifier}
        headers = {"Content-Type": "application/x-www-form-urlencoded"}
        if setting["auth"] == "client_secret_post":
            form.update(client_id=setting["client_id"], client_secret=secret)
        else:   # RFC 6749 2.3.1: each part form-encoded, then joined and base64
            pair = "%s:%s" % (urllib.parse.quote(setting["client_id"], safe=""), urllib.parse.quote(secret, safe=""))
            headers["Authorization"] = "Basic " + base64.b64encode(pair.encode("utf-8")).decode("ascii")
        body = urllib.parse.urlencode(form).encode("ascii")
        _status, answer = self.call(tenant, setting["token"], TOKEN_ANSWER_MOST, setting["trust"], private_ok,
                                    method="POST", body=body, headers=headers)
        token = answer.get("id_token")
        if not isinstance(token, str):
            raise Refused("form")
        return token


def found_of(document, issuer, private_ok):
    """Decision 4: what a discovery document says, judged: {issuer, authorization, token, keys, iss_sent, auth};
    else SettingRefused in the console's words (never the document's)."""
    if document.get("issuer") != issuer:
        raise SettingRefused(words.SSO_FOUND_ISSUER)
    found = {"issuer": issuer}
    for word, name in (("authorization", "authorization_endpoint"), ("token", "token_endpoint"),
                       ("keys", "jwks_uri")):
        value = document.get(name)
        if not isinstance(value, str):
            raise SettingRefused(words.sso_found_missing(name))
        if word == "authorization":   # the browser's, never called by the server: its form alone
            if address_parts(value) is None:
                raise SettingRefused(words.sso_found_wrong(name))
        else:
            address_judged(value, private_ok, words.sso_found_wrong(name))
        found[word] = value
    offered = document.get("id_token_signing_alg_values_supported")
    if not isinstance(offered, list) or not any(a in ALGORITHMS for a in offered):
        raise SettingRefused(words.SSO_FOUND_ALGORITHMS)
    methods = document.get("code_challenge_methods_supported")
    if isinstance(methods, list) and "S256" not in methods:
        raise SettingRefused(words.SSO_FOUND_PKCE)
    auths = document.get("token_endpoint_auth_methods_supported", ["client_secret_basic"])
    auths = auths if isinstance(auths, list) else []
    auth = next((a for a in AUTH_METHODS if a in auths), None)
    if auth is None:
        raise SettingRefused(words.SSO_FOUND_AUTH)
    found["auth"] = auth
    found["iss_sent"] = document.get("authorization_response_iss_parameter_supported") is True
    return found


def authorization_address(found, query):
    """Decision 6: the provider's authorization address with the road's query added (to a query it holds, where it
    holds one)."""
    base = found["authorization"]
    return base + ("&" if "?" in base else "?") + urllib.parse.urlencode(query)


# decision 6: the provider's error, shown only by its code from a short list; its description never
ERROR_CODES = ("access_denied", "login_required", "interaction_required", "consent_required",
               "account_selection_required", "temporarily_unavailable", "server_error", "invalid_request",
               "unauthorized_client", "invalid_scope", "unsupported_response_type")


def error_word(code):
    """The provider's error code as the console takes it: one of ERROR_CODES, else "other"."""
    return code if code in ERROR_CODES else "other"
