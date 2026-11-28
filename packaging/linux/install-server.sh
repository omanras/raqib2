#!/bin/sh
# install-server.sh - install Raqib 2's console on Linux by one command, as root (ADR-0005 decision 4).
#
#   sudo sh install-server.sh --organisation NAME [--db URL] [--listen ADDRESS:PORT]
#                             [--cert FILE --key FILE | --origin URL] [--root DIR --no-systemd]
#
# It checks the bundle against its SHA256SUMS and the system's own Python (3.11 or later); makes the user
# raqib2, which owns nothing but its state; a virtual environment under /opt/raqib2/server from the bundle's
# wheels alone (no network); the state under /var/lib/raqib2 (0700; SQLite there unless --db);
# /etc/raqib2/server.env (0640 root:raqib2: a database URL can hold a password); the unit raqib2-server.service,
# hardened; runs `raqib2 server init` only where the store is not yet made, which prints the one-time code of
# the console's first run once; enables and starts the unit; and says the address.
#
# --root DIR writes everything under DIR instead of / (a look at what an install writes, or a test): it then
# makes no user and gives nothing to one, and needs --no-systemd, the word that stops it before systemd (no
# unit is loaded, enabled or started). It stops at its first fault, and refuses before it writes anything.
set -eu
umask 022

me="raqib2 install-server"
MARK="# raqib2-install/1"
SAFE_PATH=/usr/sbin:/usr/bin:/sbin:/bin
say() { printf '%s: %s\n' "$me" "$*"; }
refuse() { printf '%s: refused: %s\n' "$me" "$*" >&2; exit 2; }
fail() { printf '%s: failed: %s\n' "$me" "$*" >&2; exit 1; }
value() { [ "$#" -ge 2 ] || refuse "$1 needs a value"; }
ours() { [ ! -e "$1" ] || { IFS= read -r first < "$1" || true; case "$first" in "$MARK"*) ;; *) false ;; esac; }; }

organisation="" db="" listen="127.0.0.1:8443" cert="" key="" origin="" root="/" no_systemd=""
while [ "$#" -gt 0 ]; do
    case "$1" in
        --organisation) value "$@"; organisation=$2; shift 2 ;;
        --db) value "$@"; db=$2; shift 2 ;;
        --listen) value "$@"; listen=$2; shift 2 ;;
        --cert) value "$@"; cert=$2; shift 2 ;;
        --key) value "$@"; key=$2; shift 2 ;;
        --origin) value "$@"; origin=$2; shift 2 ;;
        --root) value "$@"; root=$2; shift 2 ;;
        --no-systemd) no_systemd=1; shift ;;
        -h|--help) sed -n '2,19p' "$0"; exit 0 ;;
        *) refuse "not understood: $1 (--help says the words)" ;;
    esac
done

# The checks: nothing is written before every one has passed.
case "$root" in /*) ;; *) refuse "--root: an absolute folder" ;; esac
if [ "$root" != / ] && [ -z "$no_systemd" ]; then
    refuse "--root $root: a root other than / is for a look at what an install writes; give --no-systemd with it"
fi
[ "$(id -u)" = 0 ] || refuse "run it as root (sudo sh $0 ...): it asks for no elevation itself"
r=${root%/}
real=""
if [ -z "$r" ]; then real=1; fi

[ -n "$organisation" ] || refuse "--organisation NAME: the organisation's name is needed"
if [ -n "$cert" ] || [ -n "$key" ]; then
    if [ -z "$cert" ] || [ -z "$key" ]; then refuse "a certificate and its key, both or neither"; fi
    [ -f "$cert" ] || refuse "--cert: no file at $cert"
    [ -f "$key" ] || refuse "--key: no file at $key"
fi
if [ -n "$origin" ] && [ -n "$cert" ]; then
    refuse "--origin is for a proxy that holds the certificate; give one or the other"
fi
case "$listen" in *[!]0-9A-Fa-f.:[]*|'') refuse "--listen: an address and a port, as 127.0.0.1:8443" ;; esac
if [ -z "$cert" ]; then
    case "$listen" in
        127.*|'[::1]':*) ;;
        *) refuse "without --cert and --key the console listens on a loopback address alone; $listen is not one" ;;
    esac
fi
if [ -n "$origin" ]; then
    case "$origin" in https://?*) ;; *) refuse "--origin: the https address a browser sees, as https://console.example" ;; esac
    origin_host=${origin#https:}
    origin_host=${origin_host#//}
    case "$origin_host" in *[!A-Za-z0-9.:-]*) refuse "--origin: scheme and host alone, as https://console.example" ;; esac
fi
case "$db" in
    *[!A-Za-z0-9:/@._%+=?\&~,*-]*) refuse "--db: a URL of letters, digits and :/@._%+=?&~,*- alone (percent-encode the rest of a password)" ;;
esac

here=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
[ -f "$here/SHA256SUMS" ] || refuse "no SHA256SUMS beside this script: this is not a whole bundle"
command -v sha256sum >/dev/null 2>&1 || refuse "sha256sum is not on this system (coreutils)"
if ! (cd "$here" && sha256sum --check --quiet --strict SHA256SUMS >&2); then
    refuse "the bundle does not match its SHA256SUMS (a file said above was changed or is missing); nothing was written"
fi
for file in "$here"/* "$here"/wheels/*; do
    [ -f "$file" ] || continue
    rel=${file#"$here"/}
    if [ "$rel" != SHA256SUMS ] && ! awk -v n="$rel" '$2 == n { found = 1 } END { exit found ? 0 : 1 }' "$here/SHA256SUMS"; then
        refuse "$rel is in the bundle and not in its SHA256SUMS; nothing was written"
    fi
done

py=$(command -v python3 2>/dev/null) || refuse "no python3 on this system: Python 3.11 or later is needed"
info=$("$py" -I -c 'import platform, sys; print("%d %d %s" % (sys.version_info[0], sys.version_info[1], platform.machine()))') || refuse "python3 ($py) did not say its version"
major=${info%% *}
rest=${info#* }
minor=${rest%% *}
machine=${rest#* }
case "$major$minor" in *[!0-9]*|'') refuse "python3 ($py) said a version that is not read: $info" ;; esac
if [ "$major" -ne 3 ] || [ "$minor" -lt 11 ]; then
    refuse "the system's Python ($py) is $major.$minor; 3.11 or later is needed"
fi
want=$(awk '$1 == "server" { print $2 ($3 == "" ? "" : " " $3); exit }' "$here/TARGET")
if [ "$want" != any ] && [ "$want" != "$major.$minor $machine" ]; then
    refuse "this bundle's wheels for the server are for Python $want; this system's python3 is $major.$minor on $machine: make the bundle with a Python of this system's version (tools/build.sh)"
fi

venv="$r/opt/raqib2/server"
state="$r/var/lib/raqib2"
etc="$r/etc/raqib2"
unit="$r/etc/systemd/system/raqib2-server.service"
envfile="$etc/server.env"
if [ -e "$venv" ] && [ ! -f "$venv/raqib2-install" ]; then refuse "$venv is there and is not an install of ours: not touched"; fi
if [ -e "$state" ] && [ ! -f "$state/.raqib2-install" ]; then refuse "$state is there and was not made by an install of ours: not touched"; fi
ours "$unit" || refuse "$unit is there and is not ours (its first line is not our mark): not touched"
ours "$envfile" || refuse "$envfile is there and is not ours: not touched"

set --
while IFS= read -r line; do
    [ -n "$line" ] || continue
    wheel="$here/wheels/${line#* }"
    [ -f "$wheel" ] || refuse "the bundle's WHEELS names $wheel, which is not there"
    set -- "$@" "$wheel"
done < "$here/WHEELS"
[ "$#" -gt 0 ] || refuse "the bundle's WHEELS names no wheel"

db_real=${db:-sqlite:////var/lib/raqib2/raqib2.db}
db_here=${db:-sqlite:///$state/raqib2.db}

# The writing.
made_user=""
if [ -n "$real" ]; then
    if id raqib2 >/dev/null 2>&1; then
        say "the user raqib2 is there already: the service runs as it"
    else
        useradd --system --user-group --home-dir /var/lib/raqib2 --no-create-home --shell /usr/sbin/nologin raqib2
        made_user=1
        say "the user raqib2 is made: a system user with no shell, which owns nothing but its state"
    fi
else
    say "the user raqib2: not made, and nothing is given to it (the root is $root, not /)"
fi

if [ -e "$venv" ]; then rm -rf -- "$venv"; fi
mkdir -p "$r/opt/raqib2"
"$py" -m venv "$venv" || fail "the system's Python could not make a virtual environment at $venv (on Debian and Ubuntu that is the package python3-venv)"
printf '%s\n' "raqib2-install/1 server" > "$venv/raqib2-install"
env -i PATH="$SAFE_PATH" LANG=C.UTF-8 PIP_CONFIG_FILE=/dev/null PIP_NO_INPUT=1 PIP_DISABLE_PIP_VERSION_CHECK=1 \
    "$venv/bin/python" -I -m pip install --no-index --no-deps --no-cache-dir --quiet "$@" \
    || fail "the bundle's wheels could not be installed into $venv (pip's words are above)"
say "installed from the bundle alone, with no network: $(env -i PATH="$SAFE_PATH" "$venv/bin/python" -I -m raqib2.cli --version) in $venv"

mkdir -p "$state"
chmod 700 "$state"
if [ ! -f "$state/.raqib2-install" ]; then printf '%s\n' "raqib2-install/1 server" > "$state/.raqib2-install"; fi
if [ -n "$made_user" ]; then printf '%s\n' "made-user raqib2" >> "$state/.raqib2-install"; fi

mkdir -p "$etc"
chmod 755 "$etc"
(
    umask 077
    printf '%s\n' "$MARK server: written by install-server.sh, removed by uninstall.sh server." \
        "# Read by systemd for raqib2-server.service. Root's and the service's alone (0640 root:raqib2), since a" \
        "# database URL can hold a password; the URL stands on no command line." \
        "RAQIB2_DB=$db_real" > "$envfile.new"
)
chmod 640 "$envfile.new"
if [ -n "$real" ]; then chown root:raqib2 "$envfile.new"; fi
mv -f "$envfile.new" "$envfile"
if [ -n "$real" ]; then
    say "the environment file: $envfile (0640, root:raqib2)"
else
    say "the environment file: $envfile (0640; given to the group raqib2 by an install under / alone)"
fi

args="--listen $listen"
if [ -n "$cert" ]; then
    cp -- "$cert" "$etc/server.crt.new"
    chmod 644 "$etc/server.crt.new"
    mv -f "$etc/server.crt.new" "$etc/server.crt"
    (umask 077; cp -- "$key" "$etc/server.key.new")
    chmod 640 "$etc/server.key.new"
    if [ -n "$real" ]; then chown root:raqib2 "$etc/server.key.new"; fi
    mv -f "$etc/server.key.new" "$etc/server.key"
    args="$args --cert /etc/raqib2/server.crt --key /etc/raqib2/server.key"
    say "the certificate and its key: copied to $etc (the key 0640, root:raqib2)"
fi
if [ -n "$origin" ]; then args="$args --origin $origin"; fi

say "the store: raqib2 server init, where it is not yet made"
(
    umask 077
    env -i PATH="$SAFE_PATH" LANG=C.UTF-8 RAQIB2_DB="$db_here" \
        "$venv/bin/python" -I -m raqib2.cli server init --unless-made --organisation="$organisation"
) || fail "raqib2 server init did not make the store (its words are above); no unit is written"
if [ -n "$real" ]; then chown -R raqib2:raqib2 "$state"; fi

mkdir -p "$r/etc/systemd/system"
cat > "$unit.new" <<EOF
$MARK server: written by install-server.sh, removed by uninstall.sh server. A unit of
# this name whose first line is not this mark is not ours, and no script of ours touches it.

[Unit]
Description=Raqib 2: the console (raqib2 server run)
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=raqib2
Group=raqib2
EnvironmentFile=/etc/raqib2/server.env
ExecStart=/opt/raqib2/server/bin/python -I -m raqib2.cli server run $args
WorkingDirectory=/var/lib/raqib2
Restart=on-failure
RestartSec=5
UMask=0077
# Hardened: no new privileges, the system read-only to it but its state, a private temporary folder.
NoNewPrivileges=yes
ProtectSystem=strict
ReadWritePaths=/var/lib/raqib2
ProtectHome=yes
PrivateTmp=yes
PrivateDevices=yes
ProtectKernelTunables=yes
ProtectKernelModules=yes
ProtectKernelLogs=yes
ProtectControlGroups=yes
ProtectClock=yes
ProtectHostname=yes
LockPersonality=yes
RestrictRealtime=yes
RestrictSUIDSGID=yes
RestrictNamespaces=yes
RestrictAddressFamilies=AF_UNIX AF_INET AF_INET6
SystemCallArchitectures=native
CapabilityBoundingSet=CAP_NET_BIND_SERVICE
AmbientCapabilities=CAP_NET_BIND_SERVICE

[Install]
WantedBy=multi-user.target
EOF
chmod 644 "$unit.new"
mv -f "$unit.new" "$unit"
say "the unit: $unit (0644)"

if [ -n "$no_systemd" ]; then
    say "stopped before systemd (--no-systemd): the unit is written; it is not loaded, enabled or started"
else
    systemctl daemon-reload
    systemctl enable raqib2-server.service
    # restart, not start: an install run again replaces the virtual environment, and what runs must be it.
    systemctl restart raqib2-server.service
    systemctl is-active --quiet raqib2-server.service \
        || fail "raqib2-server.service is not active: journalctl -u raqib2-server.service says why"
    say "raqib2-server.service is enabled and active"
fi
if [ -n "$origin" ]; then
    say "the console: $origin (the organisation's proxy, in front of http://$listen/ on this machine)"
elif [ -n "$cert" ]; then
    say "the console: https://$listen/ (a browser reaches it by a name its certificate holds)"
else
    say "the console: http://$listen/ on this machine alone (no certificate was given; an ssh tunnel reaches it)"
fi
