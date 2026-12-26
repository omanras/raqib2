"""ADR-0013: the installation's settings on the console - its certificate and key, its address and port, the proxy it
stands behind, and the trust it hands to new machines. Each can lock everybody out, so each is judged before it is
kept, tried before it takes force, and has a way back that needs no page.

Decision 4, where they are kept: a closed folder of the server's state, FOLDER under the folder `server run --state`
names (0700, the service's user's alone; every file 0600, written whole or not at all: a new file, synced, then put
in its place). Never in the database, so that no copy of a database holds a key. The settings are one file
(SETTINGS); each pair - a certificate with its chain, and its key - a folder of its own under PAIRS, named by a random
id, so that a pair is put in force by one write of SETTINGS, which names it, and the pair before it is kept beside
it, one back. A key made here for a request (decision 2, the first way) lies in such a folder with its request, and
no certificate, until the certificate is brought. A key is never read back into a page, a log line, a record line,
a finding, an error or an exception's text: what is refused of it is said in fixed words.

Decision 3, judged before it is kept, by the `cryptography` library and never by code of ours where it can judge
(judged()): the key is the certificate's; the chain is in order, each certificate issued by the next; every
certificate of it holds now and for a day more at least; the key is RSA of 2048 bits or more, or an elliptic key of
P-256 or P-384; the names of its subjectAltName are read and shown.

Decision 5, tried before it takes force (tried()): the server makes a TLS handshake with itself over the new pair, in
its own process, bounded (HANDSHAKE_SECONDS) - the very context that is to serve, against a client of the standard
library that verifies it by the top of its own chain and by the name the console will be reached by; a pair that
does not serve is refused. Then it takes force for new connections without a restart where the console serves TLS
already (Serving: the context uvicorn is given - by its public ssl_context_factory - chooses, for each new
connection, the context of the pair in force, by the standard library's own SNI callback, which is called for every
connection, a name sent or not; the connections open keep theirs), and otherwise at the service's next start.

Decisions 5 and 7, a start (started()): the console's settings rule over the unit's arguments, and that is said in
the log. A pair that cannot be loaded falls back to the one before, and then to the unit's own; an address that
cannot be listened on falls back to the one before, and then to the unit's whole configuration; each fall-back is a
line with an alarm. An address beyond loopback only under a certificate; behind a proxy (an origin) on loopback alone,
and the console's own certificate is then not served (the proxy holds the one a browser sees) - every combination a
start makes is judged as `server run` judges the unit's.

Decision 6, what the endpoints trust (covered()): the trust the console has been handing to new machines - its own
certificate, pinned and handed to each (self), or each machine's own store of authorities (store) - and a new
certificate judged by it, by `cryptography`'s verifier: by the certificate it served (self), or by this server's own
store of authorities, which stands in for each endpoint's, said as such (store).

Decision 8, the shell's way back (forget()): `raqib2 server forget --state DIR` moves the closed folder aside, closed
as it was, so that the unit's arguments rule again at the next start; that start writes it in the record.

The standard library and `cryptography` alone; nothing here reads a tenant's data.
"""

import datetime
import hashlib
import ipaddress
import json
import os
import re
import secrets
import socket
import ssl
import stat
import time

from cryptography import x509
from cryptography.exceptions import InvalidSignature, UnsupportedAlgorithm
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec, rsa
from cryptography.x509.oid import NameOID
from cryptography.x509.verification import DNSName, IPAddress, PolicyBuilder, Store, VerificationError

from raqib2.server import words
from raqib2.server.shown import Kept, Told

FOLDER = "console"                 # decision 4: the closed folder, in the state's folder
SETTINGS = "settings.json"
PAIRS = "pairs"
CERT, KEY, REQUEST = "certificate.pem", "key.pem", "request.pem"
FORGOTTEN = "console.forgotten-"   # decision 8: a folder the shell's command moved aside
FORGOT_NOTE = "forgotten"          # in it, until a start has written it in the record
END = 75                           # decision 7: the code the service ends itself with, for its unit to start it again
FORMAT = 1
UNIT = "unit"                      # a pair's source: the unit's own --cert and --key, not a folder of the console's
PAIR_ID = re.compile(r"[0-9a-f]{32}\Z")
PEM_MOST = 48 * 1024               # the bytes of a chain's text, or a key's, given on the page
CHAIN_MOST = 8                     # the certificates of a chain
NAMES_MOST = 32                    # the names of a request
FILE_MOST = 64 * 1024              # the bytes of a file of the folder read at most
SETTINGS_MOST = 512 * 1024       # A-2: the trusts handed, each with its certificates, are kept in it
KEY_PEM_MOST = 8 * 1024            # A-4: a key's text: an RSA key of 8192 bits is some 6.5 KiB of PEM
RSA_MOST = 8192                    # A-4: an RSA key of 2048 bits at least, 8192 at most
AUTHORITIES_MOST = 8               # A-3: the authority's certificates given at most
HANDED_MOST = 16                   # A-2: the trusts handed kept at most (the newest)
ENDING_DAYS = 30                   # A-4: a pair in force that ends within thirty days is said, with an alarm
HANDSHAKE_SECONDS = 5              # decision 5: the handshake with itself, bounded
HANDSHAKE_TURNS = 64
DAY = 24 * 3600                    # decision 3: holds now and for a day more at least
ANCHORS_MOST = 2000                # the certificates of this server's own store read at most (decision 6)
FORGOTTEN_MOST = 16                # the folders moved aside a start looks at
KINDS = {"ec-p256": "EC P-256", "ec-p384": "EC P-384", "rsa-2048": "RSA 2048", "rsa-3072": "RSA 3072",
         "rsa-4096": "RSA 4096"}  # decision 2, the first way: the keys made here
TRUSTS = ("self", "store", "authority")   # decision 6 and A-3: the ways new machines are given what they trust the
                                           # console by - its own certificate, their own store, the organisation's
                                           # own authority
DEFAULT = {"format": FORMAT, "pair": None, "before": None, "pending": None, "listen": None, "listen_before": None,
           "origin": None, "trust": None, "names": None, "authority": None, "handed": []}
NEW_KEYS = ("authority", "handed")   # A-2, A-3: a file of the number before holds neither: read as none
DNS = re.compile(r"(?=.{1,253}\Z)[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?(\.[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?)*\Z")


class Refused(Exception):
    """What is refused, in the console's words (words.py): never a key, never a library's own text of one."""


# --- the closed folder ---------------------------------------------------------------------------------------------

def folder_of(state):
    return os.path.join(state, FOLDER)


def _judged(path, folder):
    """A file or a folder of the closed folder: no link; the service's user's own; open to nobody else."""
    st = os.lstat(path)
    if stat.S_ISLNK(st.st_mode) or not (stat.S_ISDIR(st.st_mode) if folder else stat.S_ISREG(st.st_mode)):
        raise Refused(words.installation_not_ours(path, "not a %s" % ("folder" if folder else "regular file")))
    if os.name != "nt" and st.st_uid != os.geteuid():
        raise Refused(words.installation_not_ours(path, "not the service's user's own"))
    if os.name != "nt" and st.st_mode & 0o077:
        raise Refused(words.installation_not_ours(path, "open to others (mode %o)" % (st.st_mode & 0o777)))


def judged_folder(path):
    """K-8 q-2: a folder of the closed folder (the policies' judging), judged as the closed folder is."""
    _judged(path, True)


def closed(state, make=False):
    """Decision 4: the closed folder of the state - made 0700 where it is not and make is given - judged; its path,
    or None where it is not there and make is not given. Refused where it is not the service's alone."""
    if not state:
        raise Refused(words.INSTALLATION_NO_STATE)
    path = folder_of(state)
    if not os.path.lexists(path):
        if not make:
            return None
        os.mkdir(path, 0o700)
    _judged(path, True)
    return path


def _sync_folder(path):
    if os.name == "nt":
        return
    fd = os.open(path, os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def write(path, data):
    """A file 0600, whole or not at all: a new file of its own, synced, then put in its place, and its folder synced."""
    temp = "%s.%s.new" % (path, secrets.token_hex(8))
    fd = os.open(temp, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0), 0o600)
    try:
        try:
            view = memoryview(data)
            while view:
                view = view[os.write(fd, view):]
            os.fsync(fd)
        finally:
            os.close(fd)
        os.replace(temp, path)
    except BaseException:
        try:
            os.unlink(temp)
        except OSError:
            pass
        raise
    _sync_folder(os.path.dirname(path))


def read(path, most=FILE_MOST):
    """A file of the closed folder, judged, at most `most` bytes."""
    _judged(path, False)
    with open(path, "rb") as handle:
        data = handle.read(most + 1)
    if len(data) > most:
        raise Refused(words.installation_not_ours(path, "longer than %d bytes" % most))
    return data


def settings_problem(given):
    """None where given is of the settings' form; else why not, in words."""
    if not isinstance(given, dict) or set(given) != set(DEFAULT) or given["format"] != FORMAT:
        return "not of its form"
    for key in ("pair", "before", "pending"):
        value = given[key]
        if value is not None and not (isinstance(value, str) and (PAIR_ID.match(value) or (
                key == "before" and value == UNIT))):
            return "its %s" % key
    for key in ("listen", "listen_before"):
        if given[key] is not None:
            try:
                listen_of(given[key])
            except Refused:
                return "its %s" % key
    if given["origin"] is not None and given["origin"] != "":
        try:
            origin_of(given["origin"])
        except Refused:
            return "its origin"
    if given["trust"] is not None and given["trust"] not in TRUSTS:
        return "its trust"
    if (given["trust"] == "authority") != (given["authority"] is not None):
        return "its authority"
    if given["authority"] is not None and not (isinstance(given["authority"], str) and given["authority"].isascii()
                                               and len(given["authority"]) <= PEM_MOST):
        return "its authority"
    handed = given["handed"]
    if not isinstance(handed, list) or len(handed) > HANDED_MOST or not all(entry_problem(e) is None for e in handed):
        return "the trusts it handed"
    names = given["names"]
    if names is not None and not (isinstance(names, list) and len(names) <= NAMES_MOST and all(
            isinstance(n, str) and len(n) <= 253 for n in names)):
        return "its names"
    return None


def entry_problem(entry):
    """A-2: None where entry is a trust handed of its form - {way, pem (the console's certificate for self, the
    authority's for authority, None for store), since}; public things alone."""
    if not isinstance(entry, dict) or set(entry) != {"way", "pem", "since"} or entry["way"] not in TRUSTS:
        return "not of its form"
    if (entry["pem"] is None) != (entry["way"] == "store"):
        return "its certificate"
    if entry["pem"] is not None and not (isinstance(entry["pem"], str) and entry["pem"].isascii()
                                         and len(entry["pem"]) <= PEM_MOST):
        return "its certificate"
    if not isinstance(entry["since"], str) or len(entry["since"]) > 32:
        return "its time"
    return None


def settings_read(state):
    """The settings kept, or None where nothing is set on the console (no folder, or no file). Refused where they
    are there and cannot be believed: the folder or the file not the service's alone, or not of their form."""
    folder = closed(state)
    if folder is None:
        return None
    path = os.path.join(folder, SETTINGS)
    if not os.path.lexists(path):
        return None
    try:
        given = json.loads(read(path, SETTINGS_MOST).decode("ascii"))
    except (ValueError, UnicodeDecodeError, RecursionError):
        raise Refused(words.installation_not_ours(path, "not of its form")) from None
    if isinstance(given, dict) and set(DEFAULT) - set(given) <= set(NEW_KEYS):
        given = dict({k: DEFAULT[k] for k in NEW_KEYS}, **given)   # a file of the number before: none of them
    problem = settings_problem(given)
    if problem is not None:
        raise Refused(words.installation_not_ours(path, problem))
    return given


def settings_write(state, settings):
    problem = settings_problem(settings)
    if problem is not None:
        raise ValueError("the settings: %s" % problem)
    data = json.dumps(settings, sort_keys=True, ensure_ascii=True).encode("ascii")
    if len(data) > SETTINGS_MOST:   # ADR-0013 C-3: never a file its own reader (settings_read) would refuse
        raise Refused(words.settings_past_bound(SETTINGS_MOST))
    folder = closed(state, make=True)
    write(os.path.join(folder, SETTINGS), data)


def pair_folder(state, pid):
    return os.path.join(folder_of(state), PAIRS, pid)


def pair_paths(state, pid):
    folder = pair_folder(state, pid)
    return os.path.join(folder, CERT), os.path.join(folder, KEY)


def pair_new(state):
    """A new folder of a pair, closed, empty: (its id, its path)."""
    folder = closed(state, make=True)
    pairs = os.path.join(folder, PAIRS)
    if not os.path.lexists(pairs):
        os.mkdir(pairs, 0o700)
    _judged(pairs, True)
    pid = secrets.token_hex(16)
    path = os.path.join(pairs, pid)
    os.mkdir(path, 0o700)
    return pid, path


def pair_removed(state, pid):
    """A pair's folder removed (its files first); True where it is gone."""
    if not pid or not PAIR_ID.match(pid):
        return True
    path = pair_folder(state, pid)
    try:
        for name in os.listdir(path):
            os.unlink(os.path.join(path, name))
        os.rmdir(path)
    except FileNotFoundError:
        return True
    except OSError:
        return False
    return True


def pairs_swept(state, keep):
    """The folders of pairs no setting names, removed (at most a bounded number): what is kept is the pair in force,
    the one before it, and a request's key waiting for its certificate. Returns how many were removed."""
    pairs = os.path.join(folder_of(state), PAIRS)
    try:
        names = sorted(os.listdir(pairs))[:256]
    except OSError:
        return 0
    removed = 0
    for name in names:
        if PAIR_ID.match(name) and name not in keep and pair_removed(state, name):
            removed += 1
    return removed


# --- what is given, judged (decision 3) ----------------------------------------------------------------------------

def listen_of(text):
    """ADDRESS:PORT - an address, never a name - as (an address, a port); Refused in words where it is not (as
    `server run --listen` judges it)."""
    if not isinstance(text, str) or len(text) > 64:
        raise Refused(words.INSTALLATION_LISTEN_WRONG)
    host, colon, port = text.rpartition(":")
    if not colon or not port.isdigit() or not 0 < int(port) < 65536:
        raise Refused(words.INSTALLATION_LISTEN_WRONG)
    if host.startswith("[") and host.endswith("]"):
        host = host[1:-1]
    try:
        address = ipaddress.ip_address(host)
    except ValueError:
        raise Refused(words.INSTALLATION_LISTEN_WRONG) from None
    if address.is_multicast or broadcast(address):   # A-5: binds, and nothing can connect to it
        raise Refused(words.unreachable(str(address)))
    return address, int(port)


def broadcast(address):
    return address.version == 4 and address == ipaddress.IPv4Address("255.255.255.255")


def reachable(host):
    """A-5: a host given as a place to reach - an IP address of a range nothing can connect to (multicast,
    broadcast, the unspecified one) refused, in words; a name, as it is."""
    try:
        address = ipaddress.ip_address(host.strip("[]"))
    except ValueError:
        return host
    if address.is_multicast or address.is_unspecified or broadcast(address):
        raise Refused(words.unreachable(str(address)))
    return host


def listen_text(address, port):
    address = ipaddress.ip_address(str(address))
    return "%s:%d" % ("[%s]" % address if address.version == 6 else address, port)


def origin_of(text):
    """The https origin a browser sees in front of the organisation's proxy (as `server run --origin` judges it)."""
    from urllib.parse import urlsplit
    if not isinstance(text, str) or len(text) > 300:
        raise Refused(words.INSTALLATION_ORIGIN_WRONG)
    parts = urlsplit(text)
    try:
        host = parts.hostname
        parts.port
    except ValueError:
        raise Refused(words.INSTALLATION_ORIGIN_WRONG) from None
    if (parts.scheme != "https" or not parts.netloc or "@" in parts.netloc or parts.path not in ("", "/")
            or parts.query or parts.fragment or not host):
        raise Refused(words.INSTALLATION_ORIGIN_WRONG)
    reachable(host)
    return parts.scheme + "://" + parts.netloc.lower()


def combination(address, cert, origin):
    """Decision 7, as `server run` judges: an address beyond loopback only under a certificate and with no proxy's
    origin; an origin only for a console on loopback. None where it holds; else the words of why not."""
    loopback = ipaddress.ip_address(str(address)).is_loopback
    if origin and not loopback:
        return words.INSTALLATION_ORIGIN_LOOPBACK
    if not loopback and not cert:
        return words.INSTALLATION_BEYOND_LOOPBACK
    return None


def names_of(text):
    """Decision 2, the first way: the names a request is made for, as typed - DNS names (small letters, digits and
    hyphens in labels) or IP addresses with no zone, apart by commas or spaces, each once, NAMES_MOST at most."""
    found = []
    for name in re.split(r"[,\s]+", (text or "").strip()):
        if not name:
            continue
        if len(found) >= NAMES_MOST:
            raise Refused(words.request_names_most(NAMES_MOST))
        try:
            address = ipaddress.ip_address(name)
        except ValueError:
            address = None
        if address is not None and "%" not in name:
            name = str(address)
        elif not name.isascii() or not DNS.match(name.lower()):
            raise Refused(words.request_name_wrong(name[:80]))
        else:
            name = name.lower()
        if name not in found:
            found.append(name)
    if not found:
        raise Refused(words.REQUEST_NO_NAME)
    if len(found[0]) > 64:
        raise Refused(words.REQUEST_FIRST_LONG)
    return found


def key_kind(key):
    """Decision 3: the key's kind in words, where it is RSA of 2048 bits or more, or an elliptic key of P-256 or
    P-384; Refused otherwise."""
    if isinstance(key, rsa.RSAPrivateKey) or isinstance(key, rsa.RSAPublicKey):
        if 2048 <= key.key_size <= RSA_MOST:
            return "RSA %d" % key.key_size
        raise Refused(words.pair_key_weak("RSA of %d bits" % key.key_size))
    if isinstance(key, (ec.EllipticCurvePrivateKey, ec.EllipticCurvePublicKey)):
        if isinstance(key.curve, ec.SECP256R1):
            return "EC P-256"
        if isinstance(key.curve, ec.SECP384R1):
            return "EC P-384"
        raise Refused(words.pair_key_weak("an elliptic key of the curve %s" % key.curve.name))
    raise Refused(words.pair_key_weak("a key of another kind"))


def key_read(data):
    """A private key's PEM as cryptography reads it; Refused in fixed words (never the library's text of it)."""
    if not isinstance(data, (bytes, bytearray)) or not data.strip():
        raise Refused(words.PAIR_KEY_NONE)
    if len(data) > KEY_PEM_MOST:   # A-4: before the library reads it, whatever its size would cost
        raise Refused(words.pair_too_long("the key", KEY_PEM_MOST))
    try:
        return serialization.load_pem_private_key(bytes(data), password=None)
    except TypeError:
        raise Refused(words.PAIR_KEY_PASSWORD) from None
    except (ValueError, UnsupportedAlgorithm):
        raise Refused(words.PAIR_KEY_NOT_READ) from None


def chain_read(data):
    """The certificates of a PEM text, the server's first and each issuer after the one it issued."""
    if not isinstance(data, (bytes, bytearray)) or not data.strip():
        raise Refused(words.PAIR_CERT_NONE)
    if len(data) > PEM_MOST:
        raise Refused(words.pair_too_long("the certificate and its chain", PEM_MOST))
    try:
        chain = x509.load_pem_x509_certificates(bytes(data))
    except ValueError:
        raise Refused(words.PAIR_CERT_NOT_READ) from None
    if not chain:
        raise Refused(words.PAIR_CERT_NONE)
    if len(chain) > CHAIN_MOST:
        raise Refused(words.pair_chain_most(CHAIN_MOST))
    return chain


def names_read(cert):
    """The DNS names and the IP addresses of a certificate's subjectAltName, as cryptography reads them; Refused, with
    its reason, where its extensions cannot be read (A-4)."""
    try:
        san = cert.extensions.get_extension_for_class(x509.SubjectAlternativeName).value
    except x509.ExtensionNotFound:
        return []
    except (x509.DuplicateExtension, ValueError, UnsupportedAlgorithm) as exc:
        raise Refused(words.pair_not_read("its extensions", type(exc).__name__)) from None
    return [str(n) for n in san.get_values_for_type(x509.DNSName)] + [
        str(a) for a in san.get_values_for_type(x509.IPAddress)]


def fingerprint(cert):
    return cert.fingerprint(hashes.SHA256()).hex()


def public_key(cert):
    """A-4: a certificate's public key, as the library reads it; Refused, with its reason, where it cannot."""
    try:
        return cert.public_key()
    except (ValueError, UnsupportedAlgorithm, TypeError) as exc:
        raise Refused(words.pair_not_read("its public key", type(exc).__name__)) from None


def stamped(moment):
    """ADR-0025 A-1: a certificate's time in its written form, to the second - in a refusal's words shown on the page in
    the page's zone; as text (at the machine) as before."""
    return Kept(moment.strftime("%Y-%m-%dT%H:%M:%SZ"))


def judged(chain_pem, key, at):
    """Decision 3, by cryptography: the chain (PEM, the server's certificate first) and its key (a key object), at the
    time at (seconds). Returns what is shown of it: {names, fingerprint, self_issued, not_after, kind, chain};
    Refused, with the reason, where any check fails."""
    chain = chain_read(chain_pem)
    leaf = chain[0]
    kind = key_kind(key)
    if public_key(leaf) != key.public_key():
        raise Refused(words.PAIR_NOT_ITS_KEY)
    for place in range(len(chain) - 1):
        try:
            chain[place].verify_directly_issued_by(chain[place + 1])
        except (ValueError, TypeError, InvalidSignature, UnsupportedAlgorithm):
            raise Refused(words.pair_chain_order(place + 1, place + 2)) from None
    now = datetime.datetime.fromtimestamp(at, datetime.timezone.utc)
    for place, cert in enumerate(chain, 1):
        if cert.not_valid_before_utc > now:
            raise Refused(Told(words.pair_not_yet, place, stamped(cert.not_valid_before_utc)))
        if cert.not_valid_after_utc < now + datetime.timedelta(seconds=DAY):
            raise Refused(Told(words.pair_ends, place, stamped(cert.not_valid_after_utc)))
    names = names_read(leaf)
    if not names:
        raise Refused(words.PAIR_NO_NAMES)
    return {"names": names, "fingerprint": fingerprint(leaf), "self_issued": leaf.issuer == leaf.subject,
            "not_after": leaf.not_valid_after_utc.strftime("%Y-%m-%dT%H:%M:%SZ"), "kind": kind, "chain": len(chain),
            "ends": leaf.not_valid_after_utc.timestamp()}


def facts_of(cert_path):
    """What is shown of a certificate kept or named (a file): {names, fingerprint, self_issued, not_after, kind,
    chain}, read by cryptography; None where it cannot be read."""
    try:
        with open(cert_path, "rb") as handle:
            chain = chain_read(handle.read(PEM_MOST + 1))
        leaf = chain[0]
        try:
            kind = key_kind(public_key(leaf))
        except Refused:
            kind = "-"
        return {"names": names_read(leaf), "fingerprint": fingerprint(leaf), "self_issued": leaf.issuer == leaf.subject,
                "not_after": leaf.not_valid_after_utc.strftime("%Y-%m-%dT%H:%M:%SZ"), "kind": kind,
                "chain": len(chain), "ends": leaf.not_valid_after_utc.timestamp(),
                "pem": chain_pem(chain[:1]).decode("ascii")}
    except (OSError, Refused, ValueError):
        return None


def key_pem(key):
    return key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                             serialization.NoEncryption())


def chain_pem(chain):
    return b"".join(c.public_bytes(serialization.Encoding.PEM) for c in chain)


def request_made(names, kind):
    """Decision 2, the first way: a new key of the kind named, and a request for a certificate for the names given,
    signed by it with SHA-256 - (the key, the request's PEM as text)."""
    if kind not in KINDS:
        raise Refused(words.REQUEST_KIND_WRONG)
    if kind.startswith("ec-"):
        key = ec.generate_private_key(ec.SECP256R1() if kind == "ec-p256" else ec.SECP384R1())
    else:
        key = rsa.generate_private_key(public_exponent=65537, key_size=int(kind[4:]))
    general = []
    for name in names:
        try:
            general.append(x509.IPAddress(ipaddress.ip_address(name)))
        except ValueError:
            general.append(x509.DNSName(name))
    request = (x509.CertificateSigningRequestBuilder()
               .subject_name(x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, names[0][:64])]))
               .add_extension(x509.SubjectAlternativeName(general), critical=False)
               .sign(key, hashes.SHA256()))
    return key, request.public_bytes(serialization.Encoding.PEM).decode("ascii")


def request_key(state, pid):
    """The key a request was made with, kept in its folder: read and judged, never shown."""
    _cert, path = pair_paths(state, pid)
    return key_read(read(path))


# --- tried (decision 5) --------------------------------------------------------------------------------------------

def context(cert_path, key_path):
    """The context that serves a pair: TLS 1.2 at least, the certificate with its chain and its key loaded by the
    standard library from their files. Refused where they cannot be loaded (the library's words are not passed on:
    they are said by their kind alone)."""
    made = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    made.minimum_version = ssl.TLSVersion.TLSv1_2
    try:
        made.load_cert_chain(cert_path, key_path)
    except (OSError, ssl.SSLError, ValueError) as exc:
        raise Refused(words.pair_not_loaded(type(exc).__name__)) from None
    return made


def tried(server, anchor_pem, name, seconds=HANDSHAKE_SECONDS, mono=time.monotonic):
    """Decision 5: a TLS handshake of the server with itself, in this process, through memory alone: the context that
    is to serve, against a client that verifies it - by anchor_pem (the top of the pair's own chain: a certificate it
    trusts as given) and by the name the console will be reached by. Bounded by seconds and a count of turns.
    Returns the SHA-256 of the certificate the client was served; Refused - "name" in .kind where it is the name
    alone that the certificate does not hold."""
    client = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)   # check_hostname and CERT_REQUIRED, the library's own
    client.minimum_version = ssl.TLSVersion.TLSv1_2
    client.verify_flags |= ssl.VERIFY_X509_PARTIAL_CHAIN   # the top of the chain given is what is trusted
    try:
        client.load_verify_locations(cadata=anchor_pem)
    except (ssl.SSLError, ValueError) as exc:
        raise Refused(words.pair_not_served(type(exc).__name__)) from None
    server_in, server_out, client_in, client_out = ssl.MemoryBIO(), ssl.MemoryBIO(), ssl.MemoryBIO(), ssl.MemoryBIO()
    served = server.wrap_bio(server_in, server_out, server_side=True)
    try:   # A-4: a name the library does not take as a server's: refused with its reason
        asking = client.wrap_bio(client_in, client_out, server_hostname=name)
    except (ValueError, UnicodeError, TypeError):
        failed = Refused(words.name_not_taken(str(name)[:80]))
        failed.kind = "badname"
        raise failed from None
    done = [False, False]
    deadline = mono() + seconds
    for _turn in range(HANDSHAKE_TURNS):
        for i, side in enumerate((asking, served)):
            if done[i]:
                continue
            try:
                side.do_handshake()
                done[i] = True
            except ssl.SSLWantReadError:
                pass
            except ssl.SSLCertVerificationError as exc:
                failed = Refused(words.pair_not_served_why(name, exc.verify_message or "not verified"))
                failed.kind = "name" if exc.verify_code in (62, 64) else "chain"
                raise failed from None
            except (ssl.SSLError, ValueError, OSError) as exc:
                raise Refused(words.pair_not_served(type(exc).__name__)) from None
        server_in.write(client_out.read())
        client_in.write(server_out.read())
        if all(done):
            break
        if mono() > deadline:
            raise Refused(words.pair_not_served_time(seconds))
    else:
        raise Refused(words.pair_not_served_time(seconds))
    return hashlib.sha256(asking.getpeercert(binary_form=True) or b"").hexdigest()


class Serving:
    """Decision 5: what serves TLS. front is the context uvicorn is given; for each new connection its SNI callback
    (the standard library's, called with a name sent or none) gives the connection the context of the pair in force
    now. put() puts a new one in force for new connections; those open keep theirs."""

    def __init__(self, first):
        self.front = first
        self.context = first
        first.sni_callback = self.chosen

    def chosen(self, ssl_object, _name, _front):
        now = self.context
        if now is not self.front:
            ssl_object.context = now
        return None

    def put(self, made):
        self.context = made


# --- what the endpoints trust (decision 6) -------------------------------------------------------------------------

def anchors_of_server():
    """This server's own store of authorities, as the standard library names its places, read by cryptography -
    at most ANCHORS_MOST certificates; what cannot be read is passed over."""
    paths = ssl.get_default_verify_paths()
    found, files = [], []
    for name in (paths.cafile, paths.openssl_cafile):
        if name and os.path.isfile(name) and name not in files:
            files.append(name)
    for folder in (paths.capath, paths.openssl_capath):
        if folder and os.path.isdir(folder):
            try:
                listed = sorted(os.listdir(folder))[:ANCHORS_MOST]
            except OSError:
                listed = []
            files.extend(os.path.join(folder, n) for n in listed if os.path.isfile(os.path.join(folder, n)))
    seen = set()
    for name in files:
        if len(found) >= ANCHORS_MOST:
            break
        try:
            with open(name, "rb") as handle:
                data = handle.read(4 * 1024 * 1024)
            for cert in x509.load_pem_x509_certificates(data):
                mark = cert.fingerprint(hashes.SHA256())
                if mark not in seen:
                    seen.add(mark)
                    found.append(cert)
        except (OSError, ValueError):
            continue
    return found[:ANCHORS_MOST]


def authority_read(data, at):
    """A-3: the organisation's own authority, given on the page - its certificates in PEM, each read by cryptography,
    each an authority's by its basic constraints and holding now; AUTHORITIES_MOST at most, PEM_MOST bytes at most.
    Returns (the certificates, their PEM as one text); Refused with the reason."""
    if not isinstance(data, (bytes, bytearray)) or not data.strip():
        raise Refused(words.AUTHORITY_NONE)
    if len(data) > PEM_MOST:
        raise Refused(words.pair_too_long("the authority's certificates", PEM_MOST))
    try:
        certs = x509.load_pem_x509_certificates(bytes(data))
    except ValueError:
        raise Refused(words.AUTHORITY_NOT_READ) from None
    if not certs or len(certs) > AUTHORITIES_MOST:
        raise Refused(words.authority_most(AUTHORITIES_MOST))
    now = datetime.datetime.fromtimestamp(at, datetime.timezone.utc)
    for place, cert in enumerate(certs, 1):
        try:
            constraints = cert.extensions.get_extension_for_class(x509.BasicConstraints).value
        except x509.ExtensionNotFound:
            constraints = None
        except (x509.DuplicateExtension, ValueError, UnsupportedAlgorithm) as exc:
            raise Refused(words.pair_not_read("its extensions", type(exc).__name__)) from None
        if constraints is None or not constraints.ca:
            raise Refused(words.authority_not_one(place))
        if cert.not_valid_before_utc > now or cert.not_valid_after_utc < now:
            raise Refused(Told(words.authority_not_now, place, stamped(cert.not_valid_after_utc)))
        public_key(cert)
    return certs, chain_pem(certs).decode("ascii")


def entry(way, pem, since):
    """A-2: a trust handed, as the settings keep it: public things alone."""
    return {"way": way, "pem": pem if way != "store" else None, "since": since}


def fingerprints(pem):
    """The SHA-256 of each certificate of a PEM text, as cryptography reads them ([] where none is read)."""
    try:
        return [fingerprint(c) for c in x509.load_pem_x509_certificates(pem.encode("ascii"))] if pem else []
    except (ValueError, UnicodeError):
        return []


def entry_shown(handed):
    """A-2: what the page shows of a trust handed - its way, since when, and its certificates' fingerprints. ADR-0025
    B-3: since None where what is kept is no time but the word of the unit's own certificate (words.HANDED_UNIT, which
    the page then says as it is): never marked as a time not read."""
    since = handed["since"] if handed["since"] != words.HANDED_UNIT else None
    return {"way": handed["way"], "since": since, "marks": [f[:16] for f in fingerprints(handed["pem"])]}


def subject_of(name):
    try:
        return IPAddress(ipaddress.ip_address(name))
    except ValueError:
        return DNSName(name)


def covered(trust, served_pem, chain, name, at, anchors=None):
    """Decision 6: whether the trust handed to the machines covers a new certificate (chain: cryptography's
    certificates, the server's first), reached by name, at the time at (seconds) - judged by cryptography's verifier,
    by the certificate each machine was handed (trust self: served_pem), by the organisation's authority handed to
    them (authority: served_pem holds its certificates, A-3) or by this server's own store of authorities, which
    stands in for each endpoint's own (store). (covered, the words of what was judged)."""
    now = datetime.datetime.fromtimestamp(at, datetime.timezone.utc)
    if trust == "authority":
        try:
            held = x509.load_pem_x509_certificates(served_pem.encode("ascii")) if served_pem else []
        except ValueError:
            held = []
        if not held:
            return False, words.TRUST_AUTHORITY_NONE
        store, said = held, words.TRUST_AUTHORITY_JUDGED
    elif trust == "self":
        try:
            held = x509.load_pem_x509_certificates(served_pem.encode("ascii")) if served_pem else []
        except ValueError:
            held = []
        if not held:
            return False, words.TRUST_SELF_NONE
        store, said = [held[0]], words.TRUST_SELF_JUDGED
    else:   # store
        store, said = (anchors or anchors_of_server)(), words.TRUST_STORE_JUDGED
        if not store:
            return False, words.TRUST_STORE_NONE
    try:
        subject = subject_of(name)
        verifier = PolicyBuilder().store(Store(store)).time(now).build_server_verifier(subject)
        verifier.verify(chain[0], list(chain[1:]))
    except (VerificationError, ValueError, TypeError, UnsupportedAlgorithm):
        return False, said
    return True, said


# --- a start (decisions 5, 7) --------------------------------------------------------------------------------------

def bound(address, port):
    """A socket bound to the address and the port, as uvicorn binds one (SO_REUSEADDR); OSError where it cannot be."""
    family = socket.AF_INET6 if ipaddress.ip_address(str(address)).version == 6 else socket.AF_INET
    sock = socket.socket(family, socket.SOCK_STREAM)
    try:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        if family == socket.AF_INET6:
            sock.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_V6ONLY, 1)
        sock.bind((str(address), port))
    except BaseException:
        sock.close()
        raise
    return sock


class Started:
    """What a start composed: the socket it listens on, its address and port, the pair it serves (paths, and its
    source: an id of the console's, or UNIT) and the context, the origin, the settings read, the lines said in the
    log (rules: the console's settings over the unit's arguments) and the lines that carry an alarm (fell)."""

    def __init__(self):
        self.sock, self.address, self.port, self.cert, self.key, self.context = None, None, None, None, None, None
        self.source, self.origin, self.settings, self.rules, self.fell = None, None, None, [], []
        self.swept = 0   # A-7: the pairs' folders no setting named, removed at this start


def started(state, unit, bind=bound, load=context):
    """Decisions 5 and 7: a start. unit: the unit's own arguments as `server run` judged them - {address, port, cert,
    key, origin}. The console's settings, where they are kept and believed, rule over them: the pair in force, else
    the one before, else the unit's own; the address set, else the one before, else the unit's whole configuration.
    Each fall-back is a line in .fell; each setting that rules over the unit's, a line in .rules. OSError, or
    Refused, where even the unit's own cannot be served (as a console of an earlier number fails)."""
    got = Started()
    settings = None
    if state is not None:
        try:
            settings = settings_read(state)
            if closed(state) is not None:   # A-7: a key written to be tried, and its act ended by a death, goes
                got.swept = pairs_swept(state, {(settings or DEFAULT)[k] for k in ("pair", "before", "pending")})
        except (Refused, OSError) as exc:
            got.fell.append(words.start_settings_not_read(str(exc) if isinstance(exc, Refused) else type(exc).__name__))
    got.settings = settings
    s = settings or DEFAULT
    origin = unit["origin"] if s["origin"] is None else (s["origin"] or None)
    if s["origin"] is not None and (s["origin"] or None) != unit["origin"]:
        got.rules.append(words.start_rules_origin(s["origin"] or None, unit["origin"]))
    pair = None
    if origin is None:
        for which in ("pair", "before"):
            pid = s[which]
            if pid is None or pid == UNIT:
                continue
            cert, key = pair_paths(state, pid)
            try:
                _judged(cert, False), _judged(key, False)
                pair = (pid, cert, key, load(cert, key))
            except (Refused, OSError) as exc:
                said = str(exc) if isinstance(exc, Refused) else type(exc).__name__
                got.fell.append(words.start_pair_fell(which, pid, said))
                continue
            if which == "before":
                got.fell.append(words.start_pair_before(pid))
            break
        if pair is not None:
            got.rules.append(words.start_rules_pair(pair[0], unit["cert"]))
        elif s["pair"] is not None and unit["cert"]:
            got.fell.append(words.start_pair_unit(unit["cert"]))
        elif s["pair"] is not None:
            got.fell.append(words.START_PAIR_NONE)
    elif s["pair"] is not None:
        got.rules.append(words.START_PAIR_BEHIND)
    unit_pair = None
    if unit["cert"] and pair is None and origin is None:
        unit_pair = (UNIT, unit["cert"], unit["key"], load(unit["cert"], unit["key"]))
    chosen = pair or unit_pair
    tried_listens = []
    for which in ("listen", "listen_before"):
        if s[which] is not None and s[which] not in [text for _w, text in tried_listens]:
            tried_listens.append((which, s[which]))
    for which, text in tried_listens:
        address, port = listen_of(text)
        why = combination(address, chosen is not None, origin)
        if why is not None:
            got.fell.append(words.start_listen_not_allowed(which, text, why))
            continue
        try:
            sock = bind(address, port)
        except OSError as exc:
            got.fell.append(words.start_listen_fell(which, text, exc.strerror or type(exc).__name__))
            continue
        if which == "listen_before":
            got.fell.append(words.start_listen_before(text))
        unit_text = listen_text(unit["address"], unit["port"])
        if text != unit_text:
            got.rules.append(words.start_rules_listen(text, unit_text))
        got.sock, got.address, got.port = sock, address, port
        break
    if got.sock is None:
        if tried_listens:
            got.fell.append(words.start_listen_unit(listen_text(unit["address"], unit["port"])))
        why = combination(unit["address"], chosen is not None, origin)
        if why is not None:   # the settings' certificate or origin with the unit's address: the unit's whole
            got.fell.append(words.start_unit_whole(why))
            origin, pair = unit["origin"], None
            chosen = (UNIT, unit["cert"], unit["key"], load(unit["cert"], unit["key"])) if unit["cert"] else None
            got.rules = []
        got.sock, got.address, got.port = bind(unit["address"], unit["port"]), unit["address"], unit["port"]
    got.origin = origin
    if chosen is not None:
        got.source, got.cert, got.key, got.context = chosen
    return got


# --- the shell's way back (decision 8) -----------------------------------------------------------------------------

def stamp(at):
    return datetime.datetime.fromtimestamp(at, datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def forget(state, at):
    """Decision 8 and A-6: the console's settings forgotten. What it moves is judged first - the state's folder and the
    console's closed folder in it: folders, no link, the console's of the state's own user - and nothing is moved
    where either is refused (Refused). The closed folder is moved aside by name within the state's folder held open,
    under a name that says when, and a note is made in it through the moved folder held open, never by a path, for
    the next start to write in the record. Returns (the new path, whether it is closed - open to none but its user),
    or None where nothing was set on the console."""
    flags = os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0)
    try:
        held = os.open(state, flags)
    except OSError as exc:
        raise Refused(words.forget_refused(state, "not a folder that is not a link (%s)" % type(exc).__name__)) from None
    try:
        top = os.fstat(held)
        if not stat.S_ISDIR(top.st_mode) or stat.S_ISLNK(os.lstat(state).st_mode):
            raise Refused(words.forget_refused(state, "not a folder, or a link"))
        try:
            inner = os.stat(FOLDER, dir_fd=held, follow_symlinks=False)
        except FileNotFoundError:
            return None
        path = os.path.join(state, FOLDER)
        if stat.S_ISLNK(inner.st_mode) or not stat.S_ISDIR(inner.st_mode):
            raise Refused(words.forget_refused(path, "a link, or not a folder"))
        if os.name != "nt" and inner.st_uid != top.st_uid:
            raise Refused(words.forget_refused(path, "not the state's own user's"))
        name = FORGOTTEN + stamp(at)
        n = 1
        while True:
            try:
                os.stat(name, dir_fd=held, follow_symlinks=False)
            except FileNotFoundError:
                break
            n += 1
            name = "%s%s-%d" % (FORGOTTEN, stamp(at), n)
        os.rename(FOLDER, name, src_dir_fd=held, dst_dir_fd=held)
        moved = os.open(name, flags, dir_fd=held)
        try:
            again = os.fstat(moved)
            if (again.st_dev, again.st_ino) != (inner.st_dev, inner.st_ino):
                raise Refused(words.forget_refused(os.path.join(state, name), "not the folder that was moved"))
            note = os.open(FORGOT_NOTE, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0), 0o600,
                           dir_fd=moved)
            os.close(note)
            os.fsync(moved)
        finally:
            os.close(moved)
        os.fsync(held)
    finally:
        os.close(held)
    return os.path.join(state, name), not (inner.st_mode & 0o077)


def forgotten_unsaid(state):
    """Decision 8: the folders the shell's command moved aside whose forgetting no start has written yet - (the
    folder's name, the time it says) each; the note is taken away by forgotten_said()."""
    try:
        names = sorted(n for n in os.listdir(state) if n.startswith(FORGOTTEN))[:FORGOTTEN_MOST]
    except OSError:
        return []
    found = []
    for name in names:
        if os.path.lexists(os.path.join(state, name, FORGOT_NOTE)):
            found.append((name, name[len(FORGOTTEN):]))
    return found


def forgotten_said(state, name):
    try:
        os.unlink(os.path.join(state, name, FORGOT_NOTE))
    except OSError:
        pass
