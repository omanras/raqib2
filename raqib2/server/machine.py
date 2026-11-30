"""Installing an endpoint from the console (ADR-0007 decisions 4 and 5): what the console knows of its own
certificate and of the endpoint's bundle it holds, and the short script it makes for one machine.

The script is run as root on the machine to be given its agent. Its first acts: a fixed PATH, / as its place, a
mask that keeps what it writes to root. In a new folder only root reaches, it takes the console's certificate and
refuses it unless its SHA-256 fingerprint is the one written in it; over that very connection, and only then, it
sends the token and fetches the endpoint's bundle, and refuses the bundle unless its SHA-256 is the one written in
it; then it runs the bundle's own install-agent.sh with the console's address, the certificate (where the console's
is self-issued; else the machine's own store verifies it) and the token. The token is asked for on the terminal, or
read from a file of root's that no other reads; it never stands on a command line (ADR-0004 A-4).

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
HEREDOC = "RAQIB2_ADD_MACHINE"
DNS = re.compile(r"(?=.{1,253}\Z)[A-Za-z0-9]([A-Za-z0-9-]{0,61}[A-Za-z0-9])?(\.[A-Za-z0-9]([A-Za-z0-9-]{0,61}"
                 r"[A-Za-z0-9])?)*\Z")
HEX64 = re.compile(r"[0-9a-f]{64}\Z")
CERTIFICATE_MOST = 1024 * 1024

# The fetch, run by the system's own python3 (-I, a clean environment). No single quote stands in it: the script
# holds it between single quotes. Its codes: 3 the certificate refused, 4 the bundle refused, 5 the console refused,
# 6 the console not reached.
FETCH = """
import hashlib, http.client, ssl, sys
host, port, pin, digest, token_file, cert_out, bundle_out = sys.argv[1:8]
most = 512 * 1024 * 1024
context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
context.check_hostname = False
context.verify_mode = ssl.CERT_NONE
context.minimum_version = ssl.TLSVersion.TLSv1_2
connection = http.client.HTTPSConnection(host, int(port), context=context, timeout=60)
try:
    connection.connect()
except OSError as exc:
    print("the console could not be reached at %s port %s (%s)" % (host, port, type(exc).__name__), file=sys.stderr)
    sys.exit(6)
der = connection.sock.getpeercert(binary_form=True) or b""
said = hashlib.sha256(der).hexdigest()
if said != pin:
    print("the certificate of the console is refused: its SHA-256 fingerprint is %s, not %s, the one written in this "
          "script; nothing was sent to it" % (said, pin), file=sys.stderr)
    sys.exit(3)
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
    hashed, size = hashlib.sha256(), 0
    with open(bundle_out, "wb") as handle:
        while True:
            part = answer.read(65536)
            if not part:
                break
            size += len(part)
            if size > most:
                print("the bundle is refused: it is longer than %d bytes" % most, file=sys.stderr)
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
# It asks for the enrolment token on the terminal (it is not shown as typed), or reads it from --token-file FILE, a
# file of root's that no other can read; the token never stands on a command line. Its first acts: a fixed PATH,
# and / as its place. In a new folder only root can reach, it takes the console's certificate and refuses it
# unless its SHA-256 fingerprint is @@FINGERPRINT@@;
# over that connection alone it sends the token and fetches the endpoint's bundle, and refuses it unless its
# SHA-256 is @@DIGEST@@;
# then it runs the bundle's own install-agent.sh with the console's address, the certificate and the token. The
# folder, and the token with it, is removed at its end.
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
BUNDLE='@@BUNDLE@@'
GIVE_CA='@@GIVE_CA@@'
FETCH='@@FETCH@@'

me="raqib2 add-machine"
SAFE_PATH=/usr/sbin:/usr/bin:/sbin:/bin
say() { printf '%s: %s\n' "$me" "$*"; }
refuse() { printf '%s: refused: %s\n' "$me" "$*" >&2; exit 2; }
value() { [ "$#" -ge 2 ] || refuse "$1 needs a value"; }
clean() { env -i PATH="$SAFE_PATH" LANG=C.UTF-8 "$@"; }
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
    [ "$who" = 0 ] || refuse "run it as root (sudo sh $0 ...): it asks for no elevation itself"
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
    trap 'rm -rf -- "$work"' EXIT
    trap 'exit 130' INT TERM HUP
    if [ -n "$token_file" ]; then
        IFS= read -r token < "$token_file" || [ -n "${token-}" ] || refuse "--token-file: $token_file holds no token on its first line"
    else
        printf '%s' "$me: the enrolment token (made on the console's Enrolment page; it is not shown as typed): " > /dev/tty
        stty -echo < /dev/tty 2>/dev/null || true
        IFS= read -r token < /dev/tty || token=""
        stty echo < /dev/tty 2>/dev/null || true
        printf '\n' > /dev/tty
    fi
    case "$token" in ''|*[!A-Za-z0-9._-]*) refuse "the token: the value the console showed, of letters, digits and ._- alone" ;; esac
    printf '%s\n' "$token" > "$work/token"
    token=""

    say "the console: $SERVER; its certificate is taken and checked against the fingerprint written here"
    set +e
    clean "$py" -I -c "$FETCH" "$HOST" "$PORT" "$FINGERPRINT" "$DIGEST" "$work/token" "$work/console.crt" "$work/bundle.tar"
    code=$?
    set -e
    case "$code" in
        0) ;;
        3) refuse "the console's certificate is not the one this script was made for (above); nothing was sent to it and nothing was installed" ;;
        4) refuse "the endpoint's bundle is not the one this script was made for (above); nothing was installed" ;;
        5) refuse "the console refused the bundle (above): a token not good - used, ended or withdrawn - or none of its number; nothing was installed" ;;
        *) refuse "the console could not be reached or read (above); nothing was installed" ;;
    esac
    say "the certificate's fingerprint and the bundle's SHA-256 are the ones written here"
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
    if [ "$GIVE_CA" = yes ]; then
        set -- "$@" --ca "$work/console.crt"
    else
        say "the console's certificate is of the organisation's own authority: the agent verifies it by this machine's own store, where that authority must be"
    fi
    if [ -n "$name" ]; then set -- "$@" --name "$name"; fi
    if [ -n "$r" ]; then set -- "$@" --root "$r" --no-systemd; fi
    say "the bundle's own install-agent.sh is run"
    sh "$work/b/$BUNDLE/install-agent.sh" "$@"
}

main "$@"; exit "$?"
"""


class Refused(Exception):
    """A script cannot be made: its words are words.py's, named by the key it carries."""


def bundle_name(version=__version__):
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


def certificate_facts(path):
    """The console's certificate, the first of the PEM file at path: {fingerprint (SHA-256 of its DER, hex),
    self_issued (its issuer is its subject: made by install-server.sh --self-signed, or of no authority)}; None
    where it is not read."""
    try:
        with open(path, "rb") as handle:
            text = handle.read(CERTIFICATE_MOST).decode("ascii", "replace")
        begin = text.index("-----BEGIN CERTIFICATE-----")
        end = text.index("-----END CERTIFICATE-----", begin) + len("-----END CERTIFICATE-----")
        der = ssl.PEM_cert_to_DER_cert(text[begin:end] + "\n")
        _tag, start, stop = _der(der, 0)
        _tag, start, stop = _der(der, start)
        parts, at = [], start
        while at < stop and len(parts) < 7:
            tag, value, after = _der(der, at)
            parts.append((tag, der[value:after]))
            at = after
        if parts and parts[0][0] == 0xA0:
            parts = parts[1:]
        if len(parts) < 5:
            return None
        return {"fingerprint": hashlib.sha256(der).hexdigest(), "self_issued": parts[2][1] == parts[4][1]}
    except (OSError, ValueError):
        return None


def colons(fingerprint):
    """A fingerprint as openssl x509 -fingerprint -sha256 writes it."""
    return ":".join(fingerprint[i:i + 2] for i in range(0, len(fingerprint), 2)).upper()


def endpoint_bundle(folder, version=__version__):
    """ADR-0007 decision 5: the endpoint's bundle of this number in folder - {path, name, file, digest} - or Refused
    with the key of its words: none given, none there, or one that does not match its digest file."""
    if not folder:
        raise Refused("NO_BUNDLE")
    name = bundle_name(version)
    path = os.path.join(folder, name + ".tar")
    try:
        with open(path + ".sha256", "rb") as handle:
            said = handle.read(4096).decode("ascii", "replace").split()
        hashed = hashlib.sha256()
        with open(path, "rb") as handle:
            for part in iter(lambda: handle.read(1024 * 1024), b""):
                hashed.update(part)
    except OSError:
        raise Refused("NO_BUNDLE") from None
    digest = hashed.hexdigest()
    if not said or said[0] != digest:
        raise Refused("BUNDLE_DIFFERS")
    return {"path": path, "name": name, "file": name + ".tar", "digest": digest}


def host_of(host):
    """A host the script may hold: a name of letters, digits and - in labels, or an IP address; else None."""
    if not isinstance(host, str) or not host:
        return None
    try:
        return str(ipaddress.ip_address(host))
    except ValueError:
        return host if DNS.match(host) else None


def make(host, port, facts, bundle, version=__version__):
    """The script for one machine, to reach the console at host:port (as the administrator's browser reached it),
    pinned to the certificate's fingerprint and to the bundle's digest."""
    host = host_of(host)
    if host is None or not (isinstance(port, int) and 0 < port < 65536):
        raise Refused("HOST_NOT_TAKEN")
    if not HEX64.match(facts["fingerprint"]) or not HEX64.match(bundle["digest"]):
        raise Refused("BUNDLE_DIFFERS")
    shown = "[%s]" % host if ":" in host else host
    server = "https" + "://" + "%s:%d" % (shown, port)
    text = SCRIPT
    for key, value in (("FETCH", FETCH), ("SERVER", server), ("HOST", host), ("PORT", str(port)),
                       ("FINGERPRINT", facts["fingerprint"]), ("DIGEST", bundle["digest"]),
                       ("BUNDLE", bundle["name"]), ("GIVE_CA", "yes" if facts["self_issued"] else "no"),
                       ("VERSION", version)):
        text = text.replace("@@%s@@" % key, value)
    return text


def command(script):
    """The script as one command to paste into a terminal of the machine: the shell reads it from what follows."""
    return "sudo sh -s <<'%s'\n%s%s\n" % (HEREDOC, script, HEREDOC)
