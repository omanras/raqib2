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

ADR-0030: many machines by one key. The scripts made for many are the scripts for one with a few parts put in their
places (MANY_LINUX, MANY_WINDOWS); the texts an administrator or his tool runs - the loop, the play, a management
tool's command - are here too, and hold no key. The console logs in to no machine.

The standard library alone; nothing here reads a tenant's data.
"""

import base64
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
WAYS = ("self", "store", "authority")     # A-3: by the certificate alone, or by the machine's own store; ADR-0013 A-3:
                                          # or by the organisation's own authority, handed as the self-made one is
CERTIFICATE_MOST = 1024 * 1024
BUNDLE_MOST = 256 * 1024 * 1024           # the most a bundle may be, read once at the console's start
SCRIPT_MOST = 64 * 1024
SAN = b"\x55\x1d\x11"                     # the OID of subjectAltName (id-ce, its seventeenth)
AUTHORITIES_MOST = 8                      # ADR-0013 A-3: the organisation's authority's certificates handed at most

# The fetch, run by the system's own python3 (-I, a clean environment). No single quote stands in it: the script
# holds it between single quotes. Its codes: 3 the console refused (its certificate), 4 the bundle refused, 5 the
# console refused the token, 6 the console not reached.
FETCH = """
import hashlib, http.client, ssl, sys
host, port, pin, digest, size, way, token_file, cert_out, bundle_out = sys.argv[1:10]
size = int(size)
if way == "store":
    context = ssl.create_default_context()
elif way == "authority":
    context = ssl.create_default_context(cafile=cert_out)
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
AUTHORITY='@@AUTHORITY@@'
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
    elif [ "$WAY" = authority ]; then
        printf '%s\n' "$AUTHORITY" > "$work/console.crt"
        say "the console: $SERVER; it is checked by the organisation's own authority written here, its name, and the fingerprint written here"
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
    elif [ "$WAY" = authority ]; then
        set -- "$@" --ca "$work/console.crt"
        say "the agent verifies the console by the organisation's own authority, the one written here"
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
                "self_issued": der[parts[2][1]:parts[2][2]] == der[parts[4][1]:parts[4][2]], "names": names,
                "pem": ssl.DER_cert_to_PEM_cert(der)}   # ADR-0010 F-2: what the script for Windows writes, line by line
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


def offered_names(facts):
    """G-5: the names the page offers for Windows - the certificate's names of the closed form, no address by number."""
    return [name for name in offered(facts) if windows_address(name) == name]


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
    return _bundle_read(folder, bundle_name(version), ".tar", "NO_BUNDLE", "BUNDLE_DIFFERS")


def _bundle_read(folder, name, end, none, differs):
    """A bundle of the name given, NAME + end, beside its digest file, in folder: read once, whole; only that named
    file of that folder, never a path a caller gave."""
    if not folder:
        raise Refused(none)
    path = os.path.join(folder, name + end)
    try:
        with open(path + ".sha256", "rb") as handle:
            said = handle.read(4096).decode("ascii", "replace").split()
        with open(path, "rb") as handle:
            data = handle.read(BUNDLE_MOST + 1)
    except OSError:
        raise Refused(none) from None
    digest = hashlib.sha256(data).hexdigest()
    if len(data) > BUNDLE_MOST or not data or not said or said[0] != digest:
        raise Refused(differs)
    return {"name": name, "file": name + end, "digest": digest, "data": data}


def make(address, port, facts, bundle, version=__version__, many=False):
    """The script for one machine, to reach the console at an address its certificate holds, chosen on the page, at
    the port it listens on. Every value written is held to its closed form first (A-1); Refused where one is not.
    many: the script made for many machines (ADR-0030 A-2, A-3): it holds no key, nor a word of one."""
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
    way = way_of(facts)
    authority = ""
    if way == "authority":   # ADR-0013 A-3: its certificates, held to their closed form before they are written
        lines = authority_lines(facts.get("authority"))
        if lines is None:
            raise Refused("BUNDLE_DIFFERS")
        authority = "\n".join(lines)
    shown = "[%s]" % host if ":" in host else host
    way_said = ("the certificate is the console's own, made for itself: it is checked by its fingerprint alone, and "
                "handed to the agent, which verifies the console by it alone." if way == "self" else
                "the certificate is one the organisation's own authority signed: it is checked by that authority, "
                "written here and handed to the agent, which verifies the console by it, and by its fingerprint."
                if way == "authority" else
                "the certificate is checked by this machine's own store of authorities and the console's name, "
                "and by its fingerprint; the agent verifies the console by that store.")
    text, fetch = (SCRIPT_MANY, FETCH_MANY) if many else (SCRIPT, FETCH)
    for key, value in (("FETCH", fetch), ("SERVER", "https" + "://" + "%s:%d" % (shown, port)), ("HOST", host),
                       ("PORT", str(port)), ("FINGERPRINT", facts["fingerprint"]), ("DIGEST", bundle["digest"]),
                       ("SIZE", str(size)), ("BUNDLE", bundle["name"]), ("WAY", way), ("WAY_SAID", way_said),
                       ("AUTHORITY", authority),
                       ("VERSION", version)):
        text = text.replace("@@%s@@" % key, value)
    return text.replace("$SCRIPT_NAME_SAID", MANY_NAME if many else SCRIPT_NAME)


def authority_lines(pem):
    """ADR-0013 A-3: the organisation's authority's certificates as a script writes them - for each, its two marker
    lines and plain lines of base64 between them, nothing else, AUTHORITIES_MOST at most; else None."""
    if not isinstance(pem, str) or not pem.isascii() or len(pem) > 48 * 1024:
        return None
    lines = [line for line in pem.replace("\r\n", "\n").split("\n") if line]
    out, inside, count = [], False, 0
    for line in lines:
        if line == PEM_BEGIN and not inside:
            inside, count = True, count + 1
        elif line == PEM_END and inside:
            inside = False
        elif not inside or not BASE64_LINE.match(line):
            return None
        out.append(line)
    if inside or not 0 < count <= AUTHORITIES_MOST:
        return None
    return out


def authority_der(pem):
    """The authority's certificates as one DER text, base64 (what the one command's context is given)."""
    lines = authority_lines(pem) or []
    blocks, body = [], []
    for line in lines:
        if line == PEM_BEGIN:
            body = []
        elif line == PEM_END:
            blocks.append(base64.b64decode("".join(body)))
        else:
            body.append(line)
    return base64.b64encode(b"".join(blocks)).decode("ascii")


def way_of(facts):
    """A-3 and ADR-0013 decision 6: the trust handed to new machines - "self", the console's own certificate, pinned and
    handed to the agent, or "store", each machine's own store of authorities: the way set on the console (facts'
    "way") where one is, else the one its certificate asks (self for a certificate made for itself)."""
    if facts.get("way") in WAYS:
        return facts["way"]
    return "self" if facts["self_issued"] else "store"


def command(address, port, facts, script, key):
    """A-6: the one command for the other machine: it fetches the script at the address good for the token's hour
    (key: TENANT.RANDOM), checks it against the digest the page shows, writes it where root alone writes, runs it."""
    host = address_form(address)
    if host is None or host not in offered(facts) or not FETCH_KEY.match(key or "") or not HEX64.match(
            facts["fingerprint"]) or isinstance(port, bool) or not isinstance(port, int) or not 0 < port < 65536:
        raise Refused("ADDRESS_NOT_OFFERED")
    text = COMMAND
    way = way_of(facts)
    if way == "authority":   # ADR-0013 A-3: the context verifies by the authority's certificates, carried as base64
        if authority_lines(facts.get("authority")) is None:
            raise Refused("ADDRESS_NOT_OFFERED")
        context = "ssl.create_default_context(cadata=__import__('base64').b64decode('%s'))" % authority_der(
            facts["authority"])
    else:
        context = CONTEXTS[way]
    for name, value in (("CONTEXT", context), ("HOST", host), ("PORT", str(port)),
                        ("FINGERPRINT", facts["fingerprint"]), ("PATH", SCRIPT_PATH + key),
                        ("MOST", str(SCRIPT_MOST)), ("DIGEST", hashlib.sha256(script.encode("ascii")).hexdigest()),
                        ("TARGET", TARGET)):
        text = text.replace("@@%s@@" % name, value)
    return text


# --- ADR-0010 decision 6, Amendment F (F-2, F-3): Windows from the console -----------------------------------------
#
# The Windows endpoint's bundle is read once when the console starts, as Linux's is, from the same folder, by its
# one name. The script is one of the command shell (cmd.exe), made for this console from the facts Linux's takes and
# the token, which it carries (F-2). Run by an administrator, it: is refused where it is not elevated (`net
# session`, read by its errorlevel); makes a folder of its own, new, under %TEMP%; writes there the console's
# certificate and the token, line by line; fetches the Windows bundle with the system's own curl by that certificate
# alone (https alone, no redirect, TLS 1.2 or later), the token sent from a file (curl's --header @FILE), never on a
# command line; holds the bundle's SHA-256, as the system's certutil gives it, against the digest it carries before
# anything of it is unpacked (findstr /i /x); unpacks it with the system's tar; runs the bundle's own install.cmd
# with the console's address, the token's file and the certificate's file; and removes its folder whether the
# install succeeded or not. Each step is said in one line; the first that fails stops it in words with a number
# that is not 0. The system's tools are named by their whole paths, every path is quoted, no block of parentheses
# is used, and every value written is held first to a set of characters the command shell reads nothing in.

WINDOWS_BUNDLE_NAME = "raqib2-%s-windows-agent-x64"   # raqib2/bundle.py windows_name; the console serves NAME.zip
WINDOWS_END = ".zip"
WINDOWS_SCRIPT_NAME = "raqib2-add-machine.cmd"
WINDOWS_SYSTEM = "windows"                            # the bundle route's word for it: /api/v1/bundle?system=windows
WINDOWS_TOKEN = re.compile(r"[0-9a-f]{32}\.[A-Za-z0-9_-]{32,128}\Z")   # TENANT.SECRET, as api.TOKEN reads it
PLAIN = re.compile(r"[A-Za-z0-9._-]{1,253}\Z")        # a name: letters, digits and . - _ alone
PEM_BEGIN, PEM_END = "-----BEGIN CERTIFICATE-----", "-----END CERTIFICATE-----"
BASE64_LINE = re.compile(r"[A-Za-z0-9+/]{1,76}={0,2}\Z")
SHELL_READS = "%^&|<>\"!();,= \t"                     # never in a value written (F-2), said in the refusal's words
# every character a line of the script may hold: the script's own words, and the values held above
WINDOWS_LINE = frozenset("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789 .:-_/\\=%\"@>?+'()*")
SYSTEM32 = "%SystemRoot%\\System32\\"

WINDOWS_SCRIPT = r"""@echo off
setlocal EnableExtensions DisableDelayedExpansion
set "ERRORLEVEL="
set "RANDOM="
set "W="
set "CODE="
rem @@SCRIPT_NAME@@ - made by the console at @@SERVER@@ - Raqib 2 @@VERSION@@ - ADR-0010 decision 6 and
rem Amendments F and G - to give one Windows machine its agent. Save it on that machine and run it there in a
rem command prompt opened as an administrator. It carries an enrolment token good for one use and one hour.
rem Whatever already runs as that administrator on that machine can change this script before it is run - or the
rem prompt it is run in: add a machine before it is in the hands of what it is to watch.
rem @@WAY_SAID@@
rem The Windows bundle: @@BUNDLE@@.zip - @@SIZE@@ bytes - its SHA-256 @@DIGEST@@.
rem Its folder is made new under the folder for programs and closed to the system and administrators before
rem anything is written in it. A run broken off - an interrupt or a closed window - leaves that folder there with
rem the token in it for its one use and one hour: an administrator removes it.
rem No PowerShell is used. net - icacls - curl - certutil - findstr and tar are called by whole paths found by
rem the SystemRoot of the prompt it is run in - and its folder is made under that prompt's ProgramFiles: two values
rem of the prompt - which whatever runs as that administrator can change. Its own names are cleared at its start.
set "CODE=1"
echo raqib2 add-machine: the console @@SERVER@@
echo raqib2 add-machine: 1. an administrator: asked of the system by net session
"@@SYSTEM32@@net.exe" session >nul 2>nul
if not "%ERRORLEVEL%"=="0" goto :not_administrator
echo raqib2 add-machine: 2. a folder of its own - new - under the folder for programs - closed to the system and administrators before anything is written in it
if not defined ProgramFiles goto :no_folder
set "W=%ProgramFiles%\Raqib2-add-machine-%RANDOM%%RANDOM%"
mkdir "%W%" 2>nul
if not "%ERRORLEVEL%"=="0" goto :no_folder
"@@SYSTEM32@@icacls.exe" "%W%" /inheritance:r /grant:r "*S-1-5-18:(OI)(CI)F" "*S-1-5-32-544:(OI)(CI)F" >nul
if not "%ERRORLEVEL%"=="0" goto :not_closed
"@@SYSTEM32@@icacls.exe" "%W%" /setowner "*S-1-5-32-544" >nul
if not "%ERRORLEVEL%"=="0" goto :not_closed
dir /b /a "%W%" >"%W%\listing.txt" 2>nul
if not "%ERRORLEVEL%"=="0" goto :not_empty
if not exist "%W%\listing.txt" goto :not_empty
"@@SYSTEM32@@findstr.exe" /x /c:"listing.txt" "%W%\listing.txt" >nul
if not "%ERRORLEVEL%"=="0" goto :not_empty
"@@SYSTEM32@@findstr.exe" /v /x /c:"listing.txt" "%W%\listing.txt" >nul
if not "%ERRORLEVEL%"=="1" goto :not_empty
del /q "%W%\listing.txt" >nul 2>nul
echo raqib2 add-machine: 3. @@FILES_SAID@@ written in that folder and read back
@@CERTIFICATE_LINES@@
>>"%W%\token.txt" echo @@TOKEN@@
>>"%W%\header.txt" echo Authorization: Bearer @@TOKEN@@
@@CERTIFICATE_READ@@
"@@SYSTEM32@@findstr.exe" /r "." "%W%\token.txt" >nul
if not "%ERRORLEVEL%"=="0" goto :not_written
"@@SYSTEM32@@findstr.exe" /r "." "%W%\header.txt" >nul
if not "%ERRORLEVEL%"=="0" goto :not_written
echo raqib2 add-machine: 4. the Windows bundle fetched from the console by the system's curl: @@FETCH_SAID@@ - https alone - no redirect - no configuration of curl's own read
"@@SYSTEM32@@curl.exe" --disable --silent --show-error --fail --proto =https --max-redirs 0 --tlsv1.2 @@CACERT@@--header "@%W%\header.txt" --output "%W%\bundle.zip" "@@SERVER@@/api/v1/bundle?system=@@SYSTEM@@"
if not "%ERRORLEVEL%"=="0" goto :not_fetched
echo raqib2 add-machine: 5. its SHA-256 by the system's certutil held against @@DIGEST@@ - before anything of it is unpacked
"@@SYSTEM32@@certutil.exe" -hashfile "%W%\bundle.zip" SHA256 >"%W%\digest.txt"
if not "%ERRORLEVEL%"=="0" goto :not_hashed
"@@SYSTEM32@@findstr.exe" /i /x /c:"@@DIGEST@@" "%W%\digest.txt" >nul
if not "%ERRORLEVEL%"=="0" goto :not_the_bundle
echo raqib2 add-machine: 6. the bundle unpacked by the system's tar
mkdir "%W%\b"
if not "%ERRORLEVEL%"=="0" goto :not_unpacked
"@@SYSTEM32@@tar.exe" -xf "%W%\bundle.zip" -C "%W%\b"
if not "%ERRORLEVEL%"=="0" goto :not_unpacked
if not exist "%W%\b\@@BUNDLE@@\python\python.exe" goto :not_unpacked
echo raqib2 add-machine: 7. the bundle's own interpreter runs its install@@INSTALL_SAID@@
"%W%\b\@@BUNDLE@@\python\python.exe" "%W%\b\@@BUNDLE@@\app" agent install @@INSTALL@@
set "CODE=%ERRORLEVEL%"
if not "%CODE%"=="0" goto :not_installed
echo raqib2 add-machine: installed
goto :end
:not_administrator
echo raqib2 add-machine: refused: this command prompt is not an administrator's - or the system's Server service is off: open one as an administrator and run it there - nothing was made
exit /b 2
:no_folder
echo raqib2 add-machine: refused: a new folder could not be made under the folder for programs - or one of its name was there already - nothing was made
exit /b 2
:not_closed
echo raqib2 add-machine: refused: its folder could not be closed to the system and administrators by icacls - nothing was written in it
set "CODE=2"
goto :end
:not_empty
echo raqib2 add-machine: refused: its new folder held something before the token or the certificate was written in it - neither was written
set "CODE=2"
goto :end
:not_written
echo raqib2 add-machine: refused: the files could not be written in its folder and read back - nothing was installed
set "CODE=2"
goto :end
:not_fetched
echo raqib2 add-machine: refused: the bundle was not fetched - curl said why above: a console that is not the one this script names - a token not good: used or ended or withdrawn - or the console not reached - nothing was installed
set "CODE=3"
goto :end
:not_hashed
echo raqib2 add-machine: refused: certutil could not take the bundle's SHA-256 - nothing was unpacked and nothing was installed
set "CODE=4"
goto :end
:not_the_bundle
echo raqib2 add-machine: refused: the bundle's SHA-256 is not @@DIGEST@@ - the one written in this script - nothing was unpacked and nothing was installed
set "CODE=4"
goto :end
:not_unpacked
echo raqib2 add-machine: refused: the bundle could not be unpacked - or holds no @@BUNDLE@@\python\python.exe - nothing was installed
set "CODE=5"
goto :end
:not_installed
echo raqib2 add-machine: refused: the bundle's install ended with the number below - it said why above and undid what it made
echo raqib2 add-machine: the install's number: %CODE%
goto :end
:end
echo raqib2 add-machine: 8. its folder removed with the token in it
rmdir /s /q "%W%"
if exist "%W%" goto :not_removed
exit /b %CODE%
:not_removed
echo raqib2 add-machine: its folder could NOT be removed: an administrator removes it - it holds the token for its one use and one hour
if "%CODE%"=="0" set "CODE=7"
exit /b %CODE%
"""


# --- ADR-0030: many machines by one key -----------------------------------------------------------------------------
#
# The scripts made for many are the two above with the parts below put in their places, and no others: the scripts for
# one machine hold nothing of this (A-2, A-3: byte for byte as they were). Each part's place is found once or this
# module is not read at all.

MACHINES_MOST, DAYS_MOST = 1000, 30   # decision 2: a key for 1 to 1000 machines and 1 to 30 days, the store's own bounds
ASKS = 10                             # A-2: the times a script made for many asks the console for the bundle, at most
SPREAD = 60                           # A-2: the seconds over which each machine chooses its own wait
WAIT_LEAST = 5                        # A-2: on Windows, where curl reads no seconds of the answer: past the one it names
WINDOWS_SERVICE = "Raqib2Agent"       # A-3: raqib2/winsvc.py NAME
MANY_NAME, WINDOWS_MANY_NAME = "raqib2-add-many.sh", "raqib2-add-many.cmd"   # B-6: a name of their own
# B-1: on Linux the agent is there where both of these stand (packaging/linux/install-agent.sh writes them); where one
# stands without the other, what to run there - words that hold no quote, dollar, backquote or backslash: the script
# holds them between double quotes, and the play between its own.
STATE_FILE, UNIT_FILE = "/var/lib/raqib2-agent/state.json", "/etc/systemd/system/raqib2-agent.service"
THERE = ("nothing was fetched and nothing was changed; whether it runs, and whether the console still takes it, is not said "
         "here")   # C-2: said of a machine that has the agent, by the script and by the play
# C-3: where the bundle stands that both ways are in (packaging/linux/install-server.sh puts it there; TAR: its file, by
# its whole name in the script, which knows it), and its SHA-256, which the script holds (D-2; SUM: the value in the
# script, and where it is read in the play); first the way that is true whatever became of the credential; then the one
# that keeps the enrolment, with its condition (the credential's line on the endpoint's page, words.CREDENTIAL_GOOD, is
# said of a name: D-2, that the one held is this machine's own).
STATE_ALONE = ("the agent was removed and its state left, or its install did not end. Nothing was fetched and nothing was "
               "changed. What to run is in the endpoint's bundle: @@TAR@@, in /opt/raqib2/bundles on the console's "
               "machine, where install-server.sh puts it. Copy it to this machine, into a folder that root alone can "
               "write. Its SHA-256 (sha256sum) is to be @@SUM@@; where it is another, do not unpack it. Then unpack it "
               "there as root (tar -xf), and go into its folder. Whatever became of the machine's credential: "
               "sh uninstall.sh agent --purge removes that state, and the engine's record on this machine with it; "
               "withdraw the credential on the console, on the endpoint's page, where it still stands; then add the "
               "machine again. Or, only where that page says a credential is held under this machine's name, and it is "
               "the one this machine was given - no other machine was enrolled under that name since: "
               "sh install-agent.sh --later --server @@URL@@, with --ca FILE (the certificate the console is checked "
               "by) or --system-store, as it was installed, keeps the enrolment")
UNIT_ALONE = ("it was installed to be enrolled later, or its state was removed. Nothing was fetched and nothing was "
              "changed. To enrol it, as root, the key in FILE: /opt/raqib2/agent/bin/python -I -m raqib2.cli agent enrol "
              "--home /var/lib/raqib2-agent --server @@URL@@ --token-file FILE --events "
              "/var/lib/raqib2-agent/engine/.raqib/host/events.jsonl")


def key_bounds(machines, days):
    """Decision 2: whether a key may be for that many machines and days."""
    return all(isinstance(n, int) and not isinstance(n, bool) and 1 <= n <= most for n, most in (
        (machines, MACHINES_MOST), (days, DAYS_MOST)))


def key_said(machines, days):
    """A-4: a key's count and days, as the Windows script says them."""
    return "%d machine%s and %d day%s" % (machines, "" if machines == 1 else "s", days, "" if days == 1 else "s")


def _put(text, *changes):
    for old, new in changes:
        if text.count(old) != 1:
            raise ValueError("the script made for many: a part's place is not found once: %r" % old[:80])
        text = text.replace(old, new)
    return text


# A-2, Linux: an answer that says to wait is waited out here, with seconds of this machine's own choosing added, and
# the fetch ends with 7: the script runs it again, whole - a new connection, checked as the first. No single quote.
FETCH_MANY = _put(FETCH, ("""    if answer.status != 200:
""", """    if answer.status == 429:
        import json, random, time
        try:
            named = min(max(int(json.loads(answer.read(4096))["seconds"]), 1), 300)
        except Exception:   # an answer that names no seconds: one
            named = 1
        connection.close()
        asked, most = int(sys.argv[10]), int(sys.argv[11])
        if asked >= most:
            print("the console answered that this machine is to wait (asked %d of %d times)" % (asked, most),
                  file=sys.stderr)
        else:
            wait = named + random.randint(0, @@SPREAD@@)
            print("the console answered that this machine is to wait (asked %d of %d times): it is asked again in "
                  "%d seconds" % (asked, most, wait), file=sys.stderr, flush=True)
            time.sleep(wait)
        sys.exit(7)
    if answer.status != 200:
""")).replace("@@SPREAD@@", str(SPREAD))

MANY_LINUX = (
    ("# It asks for the enrolment token on the terminal (", """# Made for many machines by one key (ADR-0030): it asks first whether the agent is on this machine already - its state
# and its service's unit, both - and where it is, says so and ends well, nothing fetched. Where one of the two stands
# without the other it says which and what to run, fetches nothing, and ends as refused. Where the console answers that
# it is to wait, it waits the seconds named and up to @@SPREAD@@ of its own choosing, and asks again over a new
# connection, checked as the first: @@ASKS@@ times in all, at most. A run broken off - the machine turned off - may
# leave its folder, /var/tmp/raqib2-add-machine. and six characters, root's alone, with the key in it: root removes it.
#
# It asks for the enrolment token on the terminal ("""),
    ("""    py="$r/usr/bin/python3"
""", """    state="$r@@STATE_FILE@@"
    unit="$r@@UNIT_FILE@@"
    if [ -e "$state" ] && [ -e "$unit" ]; then
        say "the agent is on this machine already, its state ($state) and its service ($unit): @@THERE@@"
        exit 0
    fi
    if [ -e "$state" ]; then
        refuse "an agent's state is on this machine ($state) and its service is not ($unit is not there): @@STATE_ALONE@@"
    fi
    if [ -e "$unit" ]; then
        ca=""
        if [ -e "$r/etc/raqib2/agent-ca.pem" ]; then ca=" --ca /etc/raqib2/agent-ca.pem"; fi
        refuse "the agent's service is on this machine ($unit) and its state is not ($state is not there): @@UNIT_ALONE@@$ca"
    fi
    py="$r/usr/bin/python3"
"""),
    ("""    set +e
    clean "$py" -I -c "$FETCH" "$HOST" "$PORT" "$FINGERPRINT" "$DIGEST" "$SIZE" "$WAY" "$work/token" "$work/console.crt" "$work/bundle.tar"
    code=$?
    set -e
""", """    asked=1
    while :; do
        set +e
        clean "$py" -I -c "$FETCH" "$HOST" "$PORT" "$FINGERPRINT" "$DIGEST" "$SIZE" "$WAY" "$work/token" "$work/console.crt" "$work/bundle.tar" "$asked" @@ASKS@@
        code=$?
        set -e
        if [ "$code" != 7 ] || [ "$asked" -ge @@ASKS@@ ]; then break; fi
        asked=$((asked + 1))
    done
"""),
    ("""        *) refuse "the console could not be reached or read (above); nothing was installed" ;;
""", """        7) refuse "the console answered each of the @@ASKS@@ times it was asked that this machine is to wait; nothing was installed: run this again later" ;;
        *) refuse "the console could not be reached or read (above); nothing was installed" ;;
"""))
SCRIPT_MANY = _put(SCRIPT, *MANY_LINUX).replace(SCRIPT_NAME, MANY_NAME)
for _key, _value in (("ASKS", str(ASKS)), ("SPREAD", str(SPREAD)), ("STATE_FILE", STATE_FILE), ("UNIT_FILE", UNIT_FILE),
                     ("THERE", THERE), ("STATE_ALONE", STATE_ALONE), ("UNIT_ALONE", UNIT_ALONE), ("URL", "$SERVER"),
                     ("TAR", "$BUNDLE.tar"), ("SUM", "$DIGEST")):
    SCRIPT_MANY = SCRIPT_MANY.replace("@@%s@@" % _key, _value)

# A-2, Windows: curl's own --retry, which asks again on an answer that says to wait (and on a console that answers it
# is not served now), the seconds between two askings chosen by each machine for itself: RANDOM alone is drawn from the
# second cmd.exe started in, alike on machines started together, so the clock's hundredths are added. Not silent: curl
# says each wait.
WINDOWS_MANY_LINE = WINDOWS_LINE | {"~"}   # %TIME:~-2%, the hundredths of the clock
MANY_WINDOWS = (
    ("""rem Amendments F and G - to give one Windows machine its agent. Save it on that machine and run it there in a
rem command prompt opened as an administrator. It carries an enrolment token good for one use and one hour.
""", """rem Amendments F and G - and ADR-0030 - to give each of many Windows machines its agent. It is run on each of them
rem as the system - by a startup script of Group Policy or by a management tool - or by an administrator. It
rem carries a key: an enrolment token good for @@KEY_SAID@@. Whoever reads this file holds that key.
rem Where the agent's service is on the machine already it says so and ends well - nothing fetched: a startup
rem script runs at every start. An agent installed to be enrolled later has that service: it is not enrolled by
rem this script and is to be enrolled on that machine by the agent's own command. So the number 0 says that the agent
rem was installed and enrolled now - or that its service was there already - enrolled or not. Where the console answers
rem that the machine is to wait curl asks again - @@AGAIN@@ times at most.
"""),
    ("rem the token in it for its one use and one hour: an administrator removes it.\n",
     "rem the key in it: an administrator removes it.\n"),
    ("""set "W="
set "CODE="
""", """set "W="
set "CODE="
set "TIME="
set "WAIT="
"""),
    ("echo raqib2 add-machine: 1. an administrator: ", """echo raqib2 add-machine: first whether the agent is on this machine already: its service asked of the system by sc query
"@@SYSTEM32@@sc.exe" query @@SERVICE@@ >nul 2>nul
if "%ERRORLEVEL%"=="0" goto :there
echo raqib2 add-machine: 1. an administrator: """),
    ("echo raqib2 add-machine: 4. ", """set "WAIT=30"
set /a "WAIT=%RANDOM%+1%TIME:~-2%"
set /a "WAIT=WAIT %% @@SPREAD@@ + @@LEAST@@"
echo raqib2 add-machine: where the console answers that this machine is to wait it is asked again - @@AGAIN@@ times at most - %WAIT% seconds apart
echo raqib2 add-machine: 4. """),
    (" --disable --silent --show-error --fail ", " --disable --fail --retry @@AGAIN@@ --retry-delay %WAIT% "),
    ("- a token not good: used or ended or withdrawn - or the console not reached - nothing was installed",
     "- a key not good: spent or ended or withdrawn - the console not reached - or its answer each time that this "
     "machine is to wait - nothing was installed"),
    ("goto :end\n:not_administrator\n", """goto :end
:there
echo raqib2 add-machine: the agent's service is on this machine already: nothing was fetched and nothing was changed - whether it is enrolled or runs is not said here: an agent installed to be enrolled later is not enrolled by this script
exit /b 0
:not_administrator
"""),
    ("- it holds the token for its one use and one hour\n",
     "- it holds the key: an enrolment token good for @@KEY_SAID@@\n"))
WINDOWS_MANY = _put(WINDOWS_SCRIPT, *MANY_WINDOWS)
for _key, _value in (("AGAIN", str(ASKS - 1)), ("SPREAD", str(SPREAD)), ("LEAST", str(WAIT_LEAST)),
                     ("SERVICE", WINDOWS_SERVICE)):
    WINDOWS_MANY = WINDOWS_MANY.replace("@@%s@@" % _key, _value)

# Decision 3: the loop an administrator runs at his own terminal, by his own ssh. The key goes from his file by the
# session's input into a file of root's on each machine: never on a command line. Its folder there is removed when the
# script ends, well or not, and on a hangup, an interrupt or an end asked of that shell; a run broken off any other way -
# the machine turned off, the shell killed - leaves it there, with the key in it, and a connection cut may: the page says
# so (words.MANY_LOOP_BROKEN). grep gives the key's line whole, with its end, where the file was saved without one;
# where it holds none, no script is run.
LOOP = r"""printf '%s  %s\n' '@@DIGEST@@' raqib2-add-many.sh | sha256sum -c - &&
while IFS= read -r machine <&3 || [ -n "$machine" ]; do
  [ -n "$machine" ] || continue
  echo "== $machine"
  { grep -m 1 . raqib2-token && cat raqib2-add-many.sh; } | ssh -- "$machine" 'sudo -n sh -c '\''
    umask 077
    d=$(mktemp -d /root/raqib2-add.XXXXXX) || exit 1
    trap "rm -rf -- $d" EXIT
    trap "exit 130" HUP INT TERM
    IFS= read -r t && printf "%s\n" "$t" > "$d/token" && cat > "$d/add.sh" &&
    sh "$d/add.sh" --token-file "$d/token"'\''' || echo "== $machine: NOT added"
done 3< machines.txt
"""
# Decision 3: the Ansible play that runs the same script, one machine at a time at the console (throttle). B-1: it asks
# first, by its own means, what the script asks: a machine that has the agent is passed over, with a line of its own that
# says so (C-2) and no key put on it; one that has its state or its service alone fails, with what to run there, and no
# key is put on it either. The play holds no value of this console: its words say URL, and where that is read (C-2).
PLAY = """- name: Raqib 2 - add machines
  hosts: raqib2_new
  become: true
  gather_facts: false
  tasks:
    - name: Whether the agent's state is on the machine
      ansible.builtin.stat:
        path: @@STATE_FILE@@
      register: raqib2_state
    - name: Whether the agent's service is on the machine
      ansible.builtin.stat:
        path: @@UNIT_FILE@@
      register: raqib2_unit
    - name: The agent is there already - passed over
      ansible.builtin.debug:
        msg: "the agent is on this machine already, its state and its service: no key was put on it, @@THERE@@"
      when: raqib2_state.stat.exists and raqib2_unit.stat.exists
    - name: Its state without its service - NOT added
      ansible.builtin.fail:
        msg: "NOT added - an agent's state is on this machine and its service is not: @@STATE_ALONE@@. @@URL_SAID@@"
      when: raqib2_state.stat.exists and not raqib2_unit.stat.exists
    - name: Its service without its state - NOT added
      ansible.builtin.fail:
        msg: "NOT added - the agent's service is on this machine and its state is not: @@UNIT_ALONE@@ - and --ca /etc/raqib2/agent-ca.pem where that file is there. @@URL_SAID@@"
      when: raqib2_unit.stat.exists and not raqib2_state.stat.exists
    - name: Add the machine, and leave no token on it
      when: not raqib2_state.stat.exists and not raqib2_unit.stat.exists
      block:
        - name: A folder root alone reaches
          ansible.builtin.tempfile:
            state: directory
            prefix: raqib2-add.
          register: place
        - name: The script
          ansible.builtin.copy:
            src: raqib2-add-many.sh
            dest: "{{ place.path }}/add.sh"
            mode: "0600"
        - name: The token's file
          ansible.builtin.copy:
            src: raqib2-token
            dest: "{{ place.path }}/token"
            mode: "0600"
          no_log: true
        - name: The script, run
          ansible.builtin.command:
            argv: [sh, "{{ place.path }}/add.sh", --token-file, "{{ place.path }}/token"]
          throttle: 1
      always:
        - name: The folder removed, and the token with it
          ansible.builtin.file:
            path: "{{ place.path }}"
            state: absent
          when: place.path is defined
"""
URL_SAID = ("URL is the address of the console: it is read in raqib2-add-many.sh, the script beside this play, in its line "
            "that begins with SERVER")
# D-2: the play holds no digest, and says where the bundle's is read
SUM_READ = "the one that raqib2-add-many.sh, the script beside this play, holds in its line that begins with DIGEST"
for _key, _value in (("STATE_FILE", STATE_FILE), ("UNIT_FILE", UNIT_FILE), ("THERE", THERE), ("STATE_ALONE", STATE_ALONE),
                     ("UNIT_ALONE", UNIT_ALONE), ("URL", "URL"), ("URL_SAID", URL_SAID),
                     ("TAR", BUNDLE_NAME % "VERSION" + ".tar"), ("SUM", SUM_READ)):
    PLAY = PLAY.replace("@@%s@@" % _key, _value)
# Decision 4: what a management tool runs, as the system, in the folder where it put the script.
TOOL = "%SystemRoot%\\System32\\cmd.exe /d /c " + WINDOWS_MANY_NAME + "\n"


def loop(script):
    """Decision 3: the loop, for the script made for many that the page gives: its digest, and no other value."""
    return LOOP.replace("@@DIGEST@@", hashlib.sha256(script.encode("ascii")).hexdigest())


def windows_name(version=__version__):
    if not isinstance(version, str) or not VERSION.match(version):
        raise Refused("NO_WINDOWS_BUNDLE", "the version is not of its form")
    return WINDOWS_BUNDLE_NAME % version


def windows_bundle(folder, version=__version__):
    """F-3, read once when the console starts, from the folder Linux's is read from: the Windows endpoint's bundle
    of this number - {name, file, digest, data} - or Refused with the key of its words."""
    return _bundle_read(folder, windows_name(version), WINDOWS_END, "NO_WINDOWS_BUNDLE", "WINDOWS_BUNDLE_DIFFERS")


def windows_address(text):
    """G-5: the address a script for Windows may hold: a DNS name (lower case) of characters the command shell reads
    nothing in; None for anything else - an address by number (IPv4 or IPv6) above all, which was not measured with
    the system's curl. Which names are offered is the page's (offered(): no loopback, A-1); localhost is taken here,
    for the rig (F-4)."""
    if not isinstance(text, str) or not text.isascii() or not 0 < len(text) <= 253:
        return None
    if any(c in SHELL_READS for c in text):
        return None
    try:
        ipaddress.ip_address(text)
        return None
    except ValueError:
        pass
    name = text.lower()
    if re.match(r"[0-9.]+\Z", name):   # a number in a form the parser above does not take: not a name either
        return None
    return name if DNS.match(name) and PLAIN.match(name) else None


def pem_lines(pem, fingerprint):
    """F-2: the certificate's lines as the script writes them - its two marker lines and plain lines of base64
    between them, nothing else - and the certificate they make is the one of the fingerprint; else None."""
    if not isinstance(pem, str) or not pem.isascii() or not isinstance(fingerprint, str):
        return None
    lines = pem.strip("\n").split("\n")
    body = lines[1:-1]
    if len(lines) < 3 or lines[0] != PEM_BEGIN or lines[-1] != PEM_END or len(body) > 200:
        return None
    if not all(BASE64_LINE.match(line) for line in body) or any("=" in line for line in body[:-1]):
        return None
    try:
        der = base64.b64decode("".join(body), validate=True)
    except ValueError:
        return None
    return lines if hashlib.sha256(der).hexdigest() == fingerprint else None


def windows_script(address, port, facts, bundle, token, version=__version__, later=False, many=None):
    """F-2, G-1 to G-6: the script of the command shell for one Windows machine, CRLF and ASCII, made for this console:
    its address (a DNS name its certificate holds, chosen on the page - no address by number, G-5; the rig's stand
    takes localhost), its port, the token for one use and one hour, and the Windows bundle's name and SHA-256 as the
    console read them. Where the certificate is the console's own (made for itself), the script writes its lines and
    names it to curl and to the install (--cacert, --ca); where it is an authority's, the script names none: the
    machine's own store judges the console, and the install is told --system-store (G-6). Refused, in words, where
    a value holds a character the command shell reads for itself or is not of its form. later: the bundle's install
    is asked for --later (the rig's stand, F-4); never on the page. many: (machines, days), the key's count and
    days - the script made for many machines (ADR-0030 decision 4, A-2 to A-4), which says them."""
    try:
        ipaddress.ip_address(address)
        raise Refused("WINDOWS_BY_NUMBER", "an address by number is not taken for Windows (G-5): not measured")
    except (ValueError, TypeError):
        pass
    host = windows_address(address)
    if host is None:
        raise Refused("WINDOWS_NOT_PLAIN", "the address %r is not a DNS name of letters, digits and . - _ alone" %
                      str(address)[:80])
    if isinstance(port, bool) or not isinstance(port, int) or not 0 < port < 65536:
        raise Refused("WINDOWS_NOT_PLAIN", "the port is not a number from 1 to 65535")
    if not isinstance(token, str) or not WINDOWS_TOKEN.match(token):
        raise Refused("WINDOWS_NOT_PLAIN", "the token is not TENANT.SECRET of letters, digits and . - _ alone")
    facts = facts if isinstance(facts, dict) else {}
    fingerprint = facts.get("fingerprint")
    if not isinstance(fingerprint, str) or not HEX64.match(fingerprint) or not isinstance(facts.get("self_issued"),
                                                                                          bool):
        raise Refused("WINDOWS_NOT_PLAIN", "the console's certificate was not read")
    way = way_of(facts)   # ADR-0013 decision 6 and A-3: the trust handed to new machines
    own = way in ("self", "authority")
    if way == "authority":
        lines = authority_lines(facts.get("authority"))
    else:
        lines = pem_lines(facts.get("pem"), fingerprint) if own else []
    if lines is None:
        raise Refused("WINDOWS_NOT_PLAIN", "the certificate is not two marker lines with plain lines of base64 "
                      "between them, of the fingerprint the console serves")
    bundle = bundle if isinstance(bundle, dict) else {}
    size = len(bundle.get("data", b"") or b"")
    if not (isinstance(bundle.get("digest"), str) and HEX64.match(bundle["digest"]) and 0 < size <= BUNDLE_MOST
            and bundle.get("name") == windows_name(version)):
        raise Refused("WINDOWS_BUNDLE_DIFFERS", "the Windows bundle is not of this number, or its digest not read")
    if many is not None and not key_bounds(*many):
        raise Refused("MANY_BOUNDS", "a key for many is for 1 to 1000 machines and for 1 to 30 days")
    server = "https" + "://" + host + ":%d" % port
    if later:
        install = "--later"
    else:
        install = '--server "%s" --token-file "%%W%%\\token.txt" %s' % (
            server, '--ca "%W%\\console.crt"' if own else "--system-store")
    read = ('"%sfindstr.exe" /x /c:"%s" "%%W%%\\console.crt" >nul\nif not "%%ERRORLEVEL%%"=="0" goto :not_written'
            % (SYSTEM32, PEM_END)) if own else ""
    text, allowed = (WINDOWS_SCRIPT, WINDOWS_LINE) if many is None else (
        WINDOWS_MANY.replace("@@KEY_SAID@@", key_said(*many)), WINDOWS_MANY_LINE)
    for key, value in (("CERTIFICATE_LINES", "\n".join('>>"%%W%%\\console.crt" echo %s' % line for line in lines)),
                       ("CERTIFICATE_READ", read),
                       ("CACERT", '--cacert "%W%\\console.crt" ' if own else ""),
                       ("FILES_SAID", "the organisation's authority and the token" if way == "authority" else
                        "the console's certificate and the token" if own else
                        "the token - no certificate: this machine's own store judges the console"),
                       ("FETCH_SAID", "by the organisation's authority written here alone" if way == "authority" else
                        "by the certificate written here alone" if own else
                        "by this machine's own store of authorities"),
                       ("WAY_SAID", ("The organisation's own authority is written below and named to curl and to the "
                                     "install as the one they trust - the console's certificate: SHA-256 %s." % colons(
                                         fingerprint)) if way == "authority" else
                        ("The console's certificate - made for itself - is written below and named to curl "
                         "and to the install as the one they trust: SHA-256 %s." % colons(fingerprint))
                        if own else ("No certificate is named - this machine's own store of authorities judges the "
                                     "console - and the install is told --system-store.")),
                       ("INSTALL_SAID", " with --later: nothing enrolled - a stand of the rig's" if later else
                        " with the console's address and the token's file" + (" and the authority's file" if
                                                                              way == "authority" else
                                                                              " and the certificate's file" if own
                                                                              else " - by the system's store")),
                       ("INSTALL", install), ("SERVER", server), ("DIGEST", bundle["digest"]), ("SIZE", str(size)),
                       ("BUNDLE", bundle["name"]), ("TOKEN", token), ("SYSTEM32", SYSTEM32),
                       ("SYSTEM", WINDOWS_SYSTEM), ("SCRIPT_NAME", WINDOWS_SCRIPT_NAME if many is None else
                                                    WINDOWS_MANY_NAME), ("VERSION", version)):
        text = text.replace("@@%s@@" % key, value)
    text = "\n".join(line for line in text.split("\n") if line != "") + "\n"
    text = text.replace("\n", "\r\n")
    for line in text.split("\r\n"):   # held, not hoped: no line holds a character outside the set
        outside = set(line) - allowed
        bare = "".join(line.split('"')[0::2])   # what lies outside double quotes
        if outside or set(bare) & set("()*|&<^!"):
            raise Refused("WINDOWS_NOT_PLAIN", "a line of the script would hold %r" % sorted(
                outside | (set(bare) & set("()*|&<^!"))))
    return text


def certutil_holds(text, digest):
    """F-2: the script's digest step, as findstr /i /x /c:"DIGEST" judges certutil -hashfile's words: a line, whole,
    that is the digest, whatever its case. certutil was read giving three lines, the second the digest in
    lower-case hexadecimal with no space (docs/measurements/2026-12-01-windows-runner.md)."""
    if not isinstance(digest, str) or not HEX64.match(digest.lower()) or not isinstance(text, str):
        return False
    return any(line.lower() == digest.lower() for line in text.replace("\r\n", "\n").split("\n"))
