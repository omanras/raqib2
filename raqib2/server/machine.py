"""Installing an endpoint from the console (ADR-0007 decisions 4 and 5, with Amendment A): what the console knows of
the certificate it serves and of the endpoint's bundle it holds - both read once, when it starts (A-1, A-7) - and
the short script it makes for one machine.

A-1: nothing of a request enters the script. The console's address written in it is one of the names the served
certificate holds, chosen by the administrator on the page, and held to a closed form: a DNS name, or an IP
address with no zone; a loopback name or address is never offered. Every other value is held to a closed form
before it is written (make()).

The script is run as root on the machine to be given its agent. Its first acts: a fixed PATH, / as its place, a
mask that keeps what it writes to root. In a new folder only root reaches it opens one connection to the console
and checks it (A-3): where the console's certificate is self-issued (made for itself), by its SHA-256 fingerprint
alone, and it hands that certificate to the agent, which verifies by it alone; where the certificate is of an
authority, by the machine's own store and the console's name, and the fingerprint is a second check on the same
connection, and the agent verifies by that store (install-agent.sh --system-store removes a certificate an earlier
install kept). Over that connection alone it sends the token and fetches the endpoint's bundle, no longer than its
size and refused unless its SHA-256 is the one written; then it runs the bundle's own install-agent.sh. The token
is asked for on the terminal - whose echo is given back on every way out (A-6) - or read from a file of root's that
no other reads; it never stands on a command line (ADR-0004 A-4).

A-6: the one command fetches the script from the console at an address good for the token's hour, checks it
against the digest the page shows, and runs it.

The standard library alone; nothing here reads a tenant's data.
"""

import hashlib
import ipaddress
import os
import re
import ssl

from raqib2 import __version__

BUNDLE_NAME = "raqib2-%s-linux-agent"     # the endpoint's bundle, a folder; the console serves it as NAME.tar
SCRIPT_NAME = "raqib2-add-machine.sh"
TARGET = "/root/" + SCRIPT_NAME           # where the one command writes the script on the other machine
SCRIPT_PATH = "/api/v1/script/"           # A-6: the address of the script, good for its token's hour
DNS = re.compile(r"(?=.{1,253}\Z)[A-Za-z0-9]([A-Za-z0-9-]{0,61}[A-Za-z0-9])?(\.[A-Za-z0-9]([A-Za-z0-9-]{0,61}"
                 r"[A-Za-z0-9])?)*\Z")
HEX64 = re.compile(r"[0-9a-f]{64}\Z")
VERSION = re.compile(r"[0-9][0-9A-Za-z.+]{0,40}\Z")
FETCH_KEY = re.compile(r"[0-9a-f]{32}\.[A-Za-z0-9_-]{32,64}\Z")
LOOPBACK_NAMES = ("localhost", "localhost.localdomain", "ip6-localhost", "ip6-loopback")
WAYS = ("self", "store")                  # A-3: by the certificate alone, or by the machine's own store
CERTIFICATE_MOST = 1024 * 1024
BUNDLE_MOST = 256 * 1024 * 1024           # the most a bundle may be, read once at the console's start
SCRIPT_MOST = 64 * 1024
SAN = b"\x55\x1d\x11"                     # the OID of subjectAltName (id-ce, its seventeenth)

# The fetch, run by the system's own python3 (-I, a clean environment). No single quote stands in it: the script
# holds it between single quotes. Its codes: 3 the console refused (its certificate), 4 the bundle refused, 5 the
# console refused the token, 6 the console not reached.
FETCH = """
import hashlib, http.client, ssl, sys
host, port, pin, digest, size, way, token_file, cert_out, bundle_out = sys.argv[1:10]
size = int(size)
if way == "store":
    context = ssl.create_default_context()
else:
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    context.check_hostname = False
    context.verify_mode = ssl.CERT_NONE
context.minimum_version = ssl.TLSVersion.TLSv1_2
connection = http.client.HTTPSConnection(host, int(port), context=context, timeout=60)
try:
    connection.connect()
except ssl.SSLCertVerificationError as exc:
    print("the console is not verified by the store of this machine for the name %s (%s); nothing was sent to it"
          % (host, " ".join(str(exc.verify_message or exc).split())[:200]), file=sys.stderr)
    sys.exit(3)
except OSError as exc:
    print("the console could not be reached at %s port %s (%s)" % (host, port, type(exc).__name__), file=sys.stderr)
    sys.exit(6)
der = connection.sock.getpeercert(binary_form=True) or b""
said = hashlib.sha256(der).hexdigest()
if said != pin:
    print("the certificate of the console is refused: its SHA-256 fingerprint is %s, not %s, the one written in this "
          "script; nothing was sent to it" % (said, pin), file=sys.stderr)
    sys.exit(3)
if way == "self":
    with open(cert_out, "w", encoding="ascii") as handle:
        handle.write(ssl.DER_cert_to_PEM_cert(der))
with open(token_file, "r", encoding="ascii") as handle:
    token = handle.readline().strip()
try:
    connection.request("GET", "/api/v1/bundle", headers={"Authorization": "Bearer " + token})
    answer = connection.getresponse()
    if answer.status != 200:
        word = answer.read(4096).decode("ascii", "replace")[:300]
        print("the console refused the bundle: %d %s" % (answer.status, word), file=sys.stderr)
        sys.exit(5)
    length = answer.getheader("content-length") or ""
    if not length.isdigit() or int(length) > size:
        print("the bundle is refused: the console says %s bytes, past its size, %d" % (length[:20] or "no length",
              size), file=sys.stderr)
        sys.exit(4)
    hashed, got = hashlib.sha256(), 0
    with open(bundle_out, "wb") as handle:
        while True:
            part = answer.read(65536)
            if not part:
                break
            got += len(part)
            if got > size:
                print("the bundle is refused: it is longer than its size, %d bytes" % size, file=sys.stderr)
                sys.exit(4)
            hashed.update(part)
            handle.write(part)
except (OSError, http.client.HTTPException) as exc:
    print("the console could not be read (%s)" % type(exc).__name__, file=sys.stderr)
    sys.exit(6)
if hashed.hexdigest() != digest:
    print("the bundle is refused: its SHA-256 is %s, not %s, the one written in this script" % (hashed.hexdigest(),
          digest), file=sys.stderr)
    sys.exit(4)
"""

SCRIPT = r"""#!/bin/sh
# raqib2-add-machine.sh - made by the console at @@SERVER@@ (Raqib 2 @@VERSION@@, ADR-0007 decision 4) to give
# one Linux machine its agent. Run it as root on that machine:
#
#   sudo sh raqib2-add-machine.sh [--token-file FILE] [--name NAME]
#
# It asks for the enrolment token on the terminal (it is not shown as typed; the echo is given back on every way
# out), or reads it from --token-file FILE, a file of root's that no other can read; the token never stands on a
# command line. Its first acts: a fixed PATH, and / as its place. In a new folder only root can reach, it opens one
# connection to the console and checks it: @@WAY_SAID@@
# Its SHA-256 fingerprint must be @@FINGERPRINT@@.
# Over that connection alone it sends the token and fetches the endpoint's bundle, at most @@SIZE@@ bytes, and
# refuses it unless its SHA-256 is @@DIGEST@@;
# then it runs the bundle's own install-agent.sh with the console's address and the token. The folder, and the
# token with it, is removed at its end.
#
# --root DIR writes everything under DIR instead of / (a test), with --no-systemd, the word that stops the install
# before systemd; the word is refused at the real root.
set -eu
PATH=/usr/sbin:/usr/bin:/sbin:/bin
export PATH
umask 077
cd /

SERVER='@@SERVER@@'
HOST='@@HOST@@'
PORT='@@PORT@@'
FINGERPRINT='@@FINGERPRINT@@'
DIGEST='@@DIGEST@@'
SIZE='@@SIZE@@'
BUNDLE='@@BUNDLE@@'
WAY='@@WAY@@'
FETCH='@@FETCH@@'

me="raqib2 add-machine"
SAFE_PATH=/usr/sbin:/usr/bin:/sbin:/bin
work="" echo_off=""
say() { printf '%s: %s\n' "$me" "$*"; }
refuse() { printf '%s: refused: %s\n' "$me" "$*" >&2; exit 2; }
value() { [ "$#" -ge 2 ] || refuse "$1 needs a value"; }
clean() { env -i PATH="$SAFE_PATH" LANG=C.UTF-8 "$@"; }
# On every way out: the terminal's echo given back, where it was taken; the folder, and the token in it, removed.
ending() {
    if [ -n "$echo_off" ]; then stty echo < /dev/tty 2>/dev/null || true; fi
    if [ -n "$work" ]; then rm -rf -- "$work"; fi
}
trap ending EXIT
trap 'exit 130' INT TERM HUP
# judged FILE: FILE, resolved, and every folder above it are root's (under a root of a test, the runner's) and
# can be written by no other; the folders above a root of a test are the test's, and are not judged.
judged() {
    p=$(readlink -f -- "$1" 2>/dev/null) || { why="$1 is not there"; return 1; }
    [ -e "$p" ] || { why="$1 is not there"; return 1; }
    while :; do
        info=$(stat -L -c '%u %a' -- "$p") || { why="$p cannot be read"; return 1; }
        owner=${info%% *}
        mode=${info#* }
        if [ "$owner" != 0 ] && [ "$owner" != "$runner" ]; then why="$p is not root's"; return 1; fi
        other=${mode#"${mode%?}"}
        group=${mode%?}
        group=${group#"${group%?}"}
        case "$other$group" in *[2367]*) why="$p can be written by others than root"; return 1 ;; esac
        if [ "$p" = / ] || [ "$p" = "$r" ]; then return 0; fi
        p=$(dirname -- "$p")
    done
}

main() {
    token_file="" name="" root="/" no_systemd=""
    while [ "$#" -gt 0 ]; do
        case "$1" in
            --token-file) value "$@"; token_file=$2; shift 2 ;;
            --name) value "$@"; name=$2; shift 2 ;;
            --root) value "$@"; root=$2; shift 2 ;;
            --no-systemd) no_systemd=1; shift ;;
            --token) refuse "--token is not taken: the token would stand on a command line; it is asked for, or read by --token-file FILE" ;;
            *) refuse "not understood: $1" ;;
        esac
    done
    case "$root" in /*) ;; *) refuse "--root: an absolute folder" ;; esac
    r=""
    if [ "$root" = / ]; then
        [ -z "$no_systemd" ] || refuse "--no-systemd is for a root of a test's own (--root DIR), never the real root"
    else
        [ -n "$no_systemd" ] || refuse "--root $root: a root other than / is for a test; give --no-systemd with it"
        [ -d "$root" ] || refuse "--root: no folder at $root"
        r=$(cd -- "$root" && pwd -P)
    fi
    runner=$(id -u)
    who=$("$r/usr/bin/id" -u 2>/dev/null) || refuse "$r/usr/bin/id did not say who runs this"
    [ "$who" = 0 ] || refuse "run it as root (sudo sh $SCRIPT_NAME_SAID ...): it asks for no elevation itself"
    py="$r/usr/bin/python3"
    judged "$py" || refuse "the system's Python, $py: $why (on Debian and Ubuntu, the package python3)"
    if [ -n "$token_file" ]; then
        [ -f "$token_file" ] && [ ! -L "$token_file" ] || refuse "--token-file: no file at $token_file"
        info=$(stat -c '%u %a' -- "$token_file")
        case "${info#* }" in *00) ;; *) refuse "--token-file: $token_file can be read by others (mode ${info#* }): 0600, root's" ;; esac
        if [ "${info%% *}" != 0 ] && [ "${info%% *}" != "$runner" ]; then refuse "--token-file: $token_file is not root's"; fi
    elif ! ( : < /dev/tty ) 2>/dev/null; then
        refuse "no terminal to ask the token on: give it by --token-file FILE"
    fi

    mkdir -p "$r/var/tmp"
    work=$(mktemp -d "$r/var/tmp/raqib2-add-machine.XXXXXX")
    if [ -n "$token_file" ]; then
        IFS= read -r token < "$token_file" || [ -n "${token-}" ] || refuse "--token-file: $token_file holds no token on its first line"
    else
        echo_off=1
        stty -echo < /dev/tty 2>/dev/null || true
        printf '%s' "$me: the enrolment token (made on the console's Enrolment page; it is not shown as typed): " > /dev/tty
        IFS= read -r token < /dev/tty || token=""
        stty echo < /dev/tty 2>/dev/null || true
        echo_off=""
        printf '\n' > /dev/tty
    fi
    case "$token" in ''|*[!A-Za-z0-9._-]*) refuse "the token: the value the console showed, of letters, digits and ._- alone" ;; esac
    printf '%s\n' "$token" > "$work/token"
    token=""

    if [ "$WAY" = store ]; then
        say "the console: $SERVER; it is checked by this machine's own store and by the fingerprint written here"
    else
        say "the console: $SERVER; its certificate, made for itself, is checked by the fingerprint written here"
    fi
    set +e
    clean "$py" -I -c "$FETCH" "$HOST" "$PORT" "$FINGERPRINT" "$DIGEST" "$SIZE" "$WAY" "$work/token" "$work/console.crt" "$work/bundle.tar"
    code=$?
    set -e
    case "$code" in
        0) ;;
        3) refuse "the console is not the one this script was made for (above); nothing was sent to it and nothing was installed" ;;
        4) refuse "the endpoint's bundle is not the one this script was made for (above); nothing was installed" ;;
        5) refuse "the console refused the bundle (above): a token not good - used, ended or withdrawn - or none of its number; nothing was installed" ;;
        *) refuse "the console could not be reached or read (above); nothing was installed" ;;
    esac
    say "the console and the bundle are the ones written here"
    odd=$(tar -t -f "$work/bundle.tar" | while IFS= read -r member; do
        case "$member" in
            *..*|/*) printf '%s\n' "$member"; break ;;
            "$BUNDLE"/*) ;;
            *) printf '%s\n' "$member"; break ;;
        esac
    done)
    [ -z "$odd" ] || refuse "the bundle holds $odd, outside its folder $BUNDLE; nothing was installed"
    mkdir "$work/b"
    tar -x -f "$work/bundle.tar" -C "$work/b" --no-same-owner --no-same-permissions
    [ -f "$work/b/$BUNDLE/install-agent.sh" ] || refuse "the bundle holds no install-agent.sh; nothing was installed"
    set -- --server "$SERVER" --token-file "$work/token"
    if [ "$WAY" = self ]; then
        set -- "$@" --ca "$work/console.crt"
        say "the agent verifies the console by its certificate alone, the one checked here"
    else
        set -- "$@" --system-store
        say "the agent verifies the console by this machine's own store, as was done here; a certificate an earlier install kept is removed"
    fi
    if [ -n "$name" ]; then set -- "$@" --name "$name"; fi
    if [ -n "$r" ]; then set -- "$@" --root "$r" --no-systemd; fi
    say "the bundle's own install-agent.sh is run"
    sh "$work/b/$BUNDLE/install-agent.sh" "$@"
}

main "$@"; exit "$?"
"""

# A-6: the one command. Its python fetches the script by one connection, checked as the script checks its own, and
# refuses it unless its SHA-256 is the digest the page shows; no double quote, dollar, backquote or exclamation
# mark stands in it, so that the shell it is pasted into reads it as it is.
COMMAND = ("sudo python3 -I -c \"import hashlib,http.client,os,ssl,sys;c=@@CONTEXT@@;"
           "c.minimum_version=ssl.TLSVersion.TLSv1_2;k=http.client.HTTPSConnection('@@HOST@@',@@PORT@@,context=c,"
           "timeout=60);k.connect();hashlib.sha256(k.sock.getpeercert(True)).hexdigest()=='@@FINGERPRINT@@' or "
           "sys.exit('raqib2: refused: the console is not the one of this page');k.request('GET','@@PATH@@');"
           "r=k.getresponse();d=r.read(@@MOST@@);r.status==200 and hashlib.sha256(d).hexdigest()=='@@DIGEST@@' or "
           "sys.exit('raqib2: refused: the script is not the one of this page');f=os.open('@@TARGET@@',"
           "os.O_WRONLY|os.O_CREAT|os.O_TRUNC|os.O_NOFOLLOW,0o700);os.write(f,d);os.close(f)\" && "
           "sudo sh @@TARGET@@\n")
CONTEXTS = {"store": "ssl.create_default_context()",
            "self": "ssl._create_unverified_context()"}


class Refused(Exception):
    """A script cannot be made: its words are words.py's, named by the key it carries."""


def bundle_name(version=__version__):
    if not isinstance(version, str) or not VERSION.match(version):
        raise Refused("NO_BUNDLE")
    return BUNDLE_NAME % version


def _der(data, at):
    """(tag, start, end) of the DER element at at: its value lies from start to end."""
    if at + 2 > len(data):
        raise ValueError("cut short")
    tag, length, at = data[at], data[at + 1], at + 2
    if length & 0x80:
        count = length & 0x7F
        if not 1 <= count <= 4 or at + count > len(data):
            raise ValueError("a length not read")
        length, at = int.from_bytes(data[at:at + count], "big"), at + count
    if at + length > len(data):
        raise ValueError("cut short")
    return tag, at, at + length


def _children(data, start, stop, most=64):
    at, seen = start, 0
    while at < stop and seen < most:
        tag, begin, end = _der(data, at)
        yield tag, begin, end
        at, seen = end, seen + 1


def _names(der, extensions):
    """The DNS names and IP addresses of the subjectAltName among a certificate's extensions, as texts."""
    names = []
    _tag, start, stop = _der(der, extensions)
    for _tag, begin, end in _children(der, start, stop):
        items = list(_children(der, begin, end, 3))
        if not items or der[items[0][1]:items[0][2]] != SAN:
            continue
        _tag, value, _end = items[-1]
        _tag, first, last = _der(der, value)
        for tag, b, e in _children(der, first, last):
            if tag == 0x82:
                names.append(der[b:e].decode("ascii", "replace"))
            elif tag == 0x87 and e - b in (4, 16):
                names.append(str(ipaddress.ip_address(der[b:e])))
    return names


def certificate_facts(path):
    """The console's certificate, the first of the PEM file at path, read once when the console starts (A-1):
    {fingerprint (SHA-256 of its DER, hex), self_issued (its issuer is its subject: a certificate made for itself),
    names (the DNS names and IP addresses its subjectAltName holds)}; None where it is not read."""
    try:
        with open(path, "rb") as handle:
            text = handle.read(CERTIFICATE_MOST).decode("ascii", "replace")
        begin = text.index("-----BEGIN CERTIFICATE-----")
        end = text.index("-----END CERTIFICATE-----", begin) + len("-----END CERTIFICATE-----")
        der = ssl.PEM_cert_to_DER_cert(text[begin:end] + "\n")
        _tag, start, stop = _der(der, 0)
        _tag, start, stop = _der(der, start)
        parts = [(tag, b, e) for tag, b, e in _children(der, start, stop, 12)]
        if parts and parts[0][0] == 0xA0:
            parts = parts[1:]
        if len(parts) < 6:
            return None
        names = []
        for tag, b, _e in parts[6:]:
            if tag == 0xA3:
                names = _names(der, b)
        return {"fingerprint": hashlib.sha256(der).hexdigest(),
                "self_issued": der[parts[2][1]:parts[2][2]] == der[parts[4][1]:parts[4][2]], "names": names}
    except (OSError, ValueError, IndexError):
        return None


def colons(fingerprint):
    """A fingerprint as openssl x509 -fingerprint -sha256 writes it."""
    return ":".join(fingerprint[i:i + 2] for i in range(0, len(fingerprint), 2)).upper()


def address_form(text):
    """A-1: the closed form of an address a script may hold - a DNS name (lower case), or an IP address with no
    zone - that is not a loopback name or address; None for anything else."""
    if not isinstance(text, str) or not text.isascii() or "%" in text or not 0 < len(text) <= 253:
        return None
    try:
        address = ipaddress.ip_address(text)
    except ValueError:
        address = None
    if address is not None:
        return None if address.is_loopback or address.is_unspecified else str(address)
    name = text.lower()
    if not DNS.match(name) or name in LOOPBACK_NAMES or name.endswith(".localhost"):
        return None
    return name


def offered(facts):
    """The addresses the page offers: the certificate's names of the closed form, each once, in its order."""
    found = []
    for name in (facts or {}).get("names", []):
        form = address_form(name)
        if form is not None and form not in found:
            found.append(form)
    return found


def endpoint_bundle(folder, version=__version__):
    """ADR-0007 decision 5 and A-7, read once when the console starts: the endpoint's bundle of this number in folder
    - {name, file, digest, data} - or Refused with the key of its words: none given, none of this number there
    (A-9), or one that does not match its digest file."""
    if not folder:
        raise Refused("NO_BUNDLE")
    name = bundle_name(version)
    path = os.path.join(folder, name + ".tar")
    try:
        with open(path + ".sha256", "rb") as handle:
            said = handle.read(4096).decode("ascii", "replace").split()
        with open(path, "rb") as handle:
            data = handle.read(BUNDLE_MOST + 1)
    except OSError:
        raise Refused("NO_BUNDLE") from None
    digest = hashlib.sha256(data).hexdigest()
    if len(data) > BUNDLE_MOST or not data or not said or said[0] != digest:
        raise Refused("BUNDLE_DIFFERS")
    return {"name": name, "file": name + ".tar", "digest": digest, "data": data}


def make(address, port, facts, bundle, version=__version__):
    """The script for one machine, to reach the console at an address its certificate holds, chosen on the page, at
    the port it listens on. Every value written is held to its closed form first (A-1); Refused where one is not."""
    host = address_form(address)
    if host is None or host not in offered(facts):
        raise Refused("ADDRESS_NOT_OFFERED")
    if isinstance(port, bool) or not isinstance(port, int) or not 0 < port < 65536:
        raise Refused("HOST_NOT_TAKEN")
    size = len(bundle.get("data", b""))
    if not (isinstance(facts.get("fingerprint"), str) and HEX64.match(facts["fingerprint"])
            and isinstance(bundle.get("digest"), str) and HEX64.match(bundle["digest"])
            and 0 < size <= BUNDLE_MOST and bundle.get("name") == bundle_name(version)
            and isinstance(facts.get("self_issued"), bool)):
        raise Refused("BUNDLE_DIFFERS")
    way = "self" if facts["self_issued"] else "store"
    shown = "[%s]" % host if ":" in host else host
    way_said = ("the certificate is the console's own, made for itself: it is checked by its fingerprint alone, and "
                "handed to the agent, which verifies the console by it alone." if way == "self" else
                "the certificate is of an authority: it is checked by this machine's own store and the console's "
                "name, and by its fingerprint; the agent verifies the console by that store.")
    text = SCRIPT
    for key, value in (("FETCH", FETCH), ("SERVER", "https" + "://" + "%s:%d" % (shown, port)), ("HOST", host),
                       ("PORT", str(port)), ("FINGERPRINT", facts["fingerprint"]), ("DIGEST", bundle["digest"]),
                       ("SIZE", str(size)), ("BUNDLE", bundle["name"]), ("WAY", way), ("WAY_SAID", way_said),
                       ("VERSION", version)):
        text = text.replace("@@%s@@" % key, value)
    return text.replace("$SCRIPT_NAME_SAID", SCRIPT_NAME)


def way_of(facts):
    return "self" if facts["self_issued"] else "store"


def command(address, port, facts, script, key):
    """A-6: the one command for the other machine: it fetches the script at the address good for the token's hour
    (key: TENANT.RANDOM), checks it against the digest the page shows, writes it where root alone writes, runs it."""
    host = address_form(address)
    if host is None or host not in offered(facts) or not FETCH_KEY.match(key or "") or not HEX64.match(
            facts["fingerprint"]) or isinstance(port, bool) or not isinstance(port, int) or not 0 < port < 65536:
        raise Refused("ADDRESS_NOT_OFFERED")
    text = COMMAND
    for name, value in (("CONTEXT", CONTEXTS[way_of(facts)]), ("HOST", host), ("PORT", str(port)),
                        ("FINGERPRINT", facts["fingerprint"]), ("PATH", SCRIPT_PATH + key),
                        ("MOST", str(SCRIPT_MOST)), ("DIGEST", hashlib.sha256(script.encode("ascii")).hexdigest()),
                        ("TARGET", TARGET)):
        text = text.replace("@@%s@@" % name, value)
    return text
