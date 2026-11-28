#!/bin/sh
# install-agent.sh - install Raqib 2's agent on a Linux endpoint by one command, as root (ADR-0005 decision 5).
#
#   sudo sh install-agent.sh --server URL (--token-file FILE | --later) [--ca FILE] [--name NAME]
#                            [--root DIR --no-systemd]
#
# It checks the bundle against its SHA256SUMS and the system's own Python (3.11 or later); makes a virtual
# environment under /opt/raqib2/agent from the bundle's wheels alone (raqib2 and the engine at its pin; no
# network); the agent's home /var/lib/raqib2-agent (0700), the engine's home inside it; enrols with the token
# in FILE where one is given (it stands on no command line), or else installs the service to wait unenrolled,
# which `raqib2 agent status` says; the unit raqib2-agent.service, hardened as far as the engine's reading
# allows and said in the unit where it is not; enables and starts it.
#
# The service runs as root: the engine must see every user's processes (ADR-0005 decision 2). It watches and
# says; it stops nothing but its own child, the engine's watch.
#
# --root DIR writes everything under DIR instead of / (a look at what an install writes, or a test), and needs
# --no-systemd, the word that stops it before systemd. It stops at its first fault, and refuses before it
# writes anything.
set -eu
umask 022

me="raqib2 install-agent"
MARK="# raqib2-install/1"
SAFE_PATH=/usr/sbin:/usr/bin:/sbin:/bin
say() { printf '%s: %s\n' "$me" "$*"; }
refuse() { printf '%s: refused: %s\n' "$me" "$*" >&2; exit 2; }
fail() { printf '%s: failed: %s\n' "$me" "$*" >&2; exit 1; }
value() { [ "$#" -ge 2 ] || refuse "$1 needs a value"; }
ours() { [ ! -e "$1" ] || { IFS= read -r first < "$1" || true; case "$first" in "$MARK"*) ;; *) false ;; esac; }; }

server="" token_file="" later="" ca="" name="" root="/" no_systemd=""
while [ "$#" -gt 0 ]; do
    case "$1" in
        --server) value "$@"; server=$2; shift 2 ;;
        --token-file) value "$@"; token_file=$2; shift 2 ;;
        --later) later=1; shift ;;
        --ca) value "$@"; ca=$2; shift 2 ;;
        --name) value "$@"; name=$2; shift 2 ;;
        --root) value "$@"; root=$2; shift 2 ;;
        --no-systemd) no_systemd=1; shift ;;
        -h|--help) sed -n '2,21p' "$0"; exit 0 ;;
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

[ -n "$server" ] || refuse "--server URL: the console's https address is needed"
case "$server" in
    https://?*|http://127.*|'http://[::1]'*) ;;
    *) refuse "--server: the console's https address (plain http for a loopback address alone)" ;;
esac
case "$server" in *[!]A-Za-z0-9.:/[-]*) refuse "--server: scheme and host alone, as https://console.example" ;; esac
if [ -n "$token_file" ] && [ -n "$later" ]; then refuse "--token-file or --later, not both"; fi
if [ -z "$token_file" ] && [ -z "$later" ]; then
    refuse "--token-file FILE (the enrolment token an administrator made, in a file), or --later to enrol later"
fi
if [ -n "$token_file" ]; then [ -f "$token_file" ] || refuse "--token-file: no file at $token_file"; fi
if [ -n "$ca" ]; then [ -f "$ca" ] || refuse "--ca: no file at $ca"; fi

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
want=$(awk '$1 == "agent" { print $2 ($3 == "" ? "" : " " $3); exit }' "$here/TARGET")
if [ "$want" != any ] && [ "$want" != "$major.$minor $machine" ]; then
    refuse "this bundle's wheels for the agent are for Python $want; this system's python3 is $major.$minor on $machine"
fi

venv="$r/opt/raqib2/agent"
home="$r/var/lib/raqib2-agent"
etc="$r/etc/raqib2"
unit="$r/etc/systemd/system/raqib2-agent.service"
if [ -e "$venv" ] && [ ! -f "$venv/raqib2-install" ]; then refuse "$venv is there and is not an install of ours: not touched"; fi
if [ -e "$home" ] && [ ! -f "$home/.raqib2-install" ]; then refuse "$home is there and was not made by an install of ours: not touched"; fi
if [ -n "$token_file" ] && [ -e "$home/state.json" ]; then
    refuse "this endpoint's agent has a state in $home already: install with --later to keep its enrolment, or remove it first (uninstall.sh agent --purge)"
fi
ours "$unit" || refuse "$unit is there and is not ours (its first line is not our mark): not touched"

set --
while IFS= read -r line; do
    [ -n "$line" ] || continue
    case "$line" in agent\ *) ;; *) continue ;; esac
    wheel="$here/wheels/${line#agent }"
    [ -f "$wheel" ] || refuse "the bundle's WHEELS names $wheel, which is not there"
    set -- "$@" "$wheel"
done < "$here/WHEELS"
[ "$#" -gt 0 ] || refuse "the bundle's WHEELS names no wheel of the agent"

# The writing.
if [ -e "$venv" ]; then rm -rf -- "$venv"; fi
mkdir -p "$r/opt/raqib2"
"$py" -m venv "$venv" || fail "the system's Python could not make a virtual environment at $venv (on Debian and Ubuntu that is the package python3-venv)"
printf '%s\n' "raqib2-install/1 agent" > "$venv/raqib2-install"
env -i PATH="$SAFE_PATH" LANG=C.UTF-8 PIP_CONFIG_FILE=/dev/null PIP_NO_INPUT=1 PIP_DISABLE_PIP_VERSION_CHECK=1 \
    "$venv/bin/python" -I -m pip install --no-index --no-deps --no-cache-dir --quiet "$@" \
    || fail "the bundle's wheels could not be installed into $venv (pip's words are above)"
say "installed from the bundle alone, with no network: $(env -i PATH="$SAFE_PATH" "$venv/bin/python" -I -m raqib2.cli --version) in $venv"

mkdir -p "$home/engine"
chmod 700 "$home" "$home/engine"
if [ ! -f "$home/.raqib2-install" ]; then printf '%s\n' "raqib2-install/1 agent" > "$home/.raqib2-install"; fi
chmod 600 "$home/.raqib2-install"
say "the agent's home: $home (0700, root's), the engine's home inside it: $home/engine"

ca_args=""
if [ -n "$ca" ]; then
    mkdir -p "$etc"
    chmod 755 "$etc"
    cp -- "$ca" "$etc/agent-ca.pem.new"
    chmod 644 "$etc/agent-ca.pem.new"
    mv -f "$etc/agent-ca.pem.new" "$etc/agent-ca.pem"
    ca_args=" --ca /etc/raqib2/agent-ca.pem"
    say "the certificates the console's is verified by: copied to $etc/agent-ca.pem"
fi

if [ -n "$token_file" ]; then
    set -- --home "$home" --server "$server" --token-file "$token_file" --events "$home/engine/.raqib/host/events.jsonl"
    if [ -n "$name" ]; then set -- "$@" --name="$name"; fi
    if [ -n "$ca" ]; then set -- "$@" --ca "$etc/agent-ca.pem"; fi
    (
        umask 077
        env -i PATH="$SAFE_PATH" LANG=C.UTF-8 "$venv/bin/python" -I -m raqib2.cli agent enrol "$@"
    ) || fail "the enrolment did not succeed (its words are above); nothing is started: run this again with a new token, or with --later"
else
    say "not enrolled: the service is installed to run the engine's watch and wait; \`raqib2 agent status\` says so. To enrol it, as root:"
    say "  /opt/raqib2/agent/bin/python -I -m raqib2.cli agent enrol --home /var/lib/raqib2-agent --server $server --token-file FILE --events /var/lib/raqib2-agent/engine/.raqib/host/events.jsonl$ca_args"
fi

mkdir -p "$r/etc/systemd/system"
cat > "$unit.new" <<EOF
$MARK agent: written by install-agent.sh, removed by uninstall.sh agent. A unit of
# this name whose first line is not this mark is not ours, and no script of ours touches it.

[Unit]
Description=Raqib 2: the endpoint's agent - the engine's watch of this host, and its sender (raqib2 agent service)
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
# As root: the engine must see every user's processes (ADR-0005 decision 2). It watches and says; it stops
# nothing but its own child, the engine's watch, which it stops at its own stop (SIGTERM to it alone).
ExecStart=/opt/raqib2/agent/bin/python -I -m raqib2.cli agent service --home /var/lib/raqib2-agent
Restart=always
RestartSec=5
KillMode=mixed
KillSignal=SIGTERM
TimeoutStopSec=90
UMask=0077
# Hardened as far as the engine's reading allows. Where it is not, it is said on the line above the setting.
NoNewPrivileges=yes
ProtectSystem=strict
ReadWritePaths=/var/lib/raqib2-agent
# Not ProtectHome=yes: the engine reads what every user's processes hold under their homes; read-only.
ProtectHome=read-only
PrivateTmp=yes
PrivateDevices=yes
ProtectKernelTunables=yes
ProtectKernelModules=yes
ProtectKernelLogs=yes
ProtectControlGroups=yes
ProtectClock=yes
ProtectHostname=yes
LockPersonality=yes
MemoryDenyWriteExecute=yes
RestrictRealtime=yes
RestrictSUIDSGID=yes
RestrictNamespaces=yes
SystemCallArchitectures=native
SystemCallFilter=@system-service
# No ProtectProc= and no ProcSubset=pid: the engine reads /proc of every process, and /proc/net.
# CAP_SYS_PTRACE and CAP_DAC_READ_SEARCH are kept: to read the /proc entries of other users' processes.
CapabilityBoundingSet=CAP_SYS_PTRACE CAP_DAC_READ_SEARCH
# AF_INET and AF_INET6: the sender's, to the console; AF_NETLINK: the engine's reading of sockets (ss).
RestrictAddressFamilies=AF_UNIX AF_INET AF_INET6 AF_NETLINK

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
    systemctl enable raqib2-agent.service
    # restart, not start: an install run again replaces the virtual environment, and what runs must be it.
    systemctl restart raqib2-agent.service
    systemctl is-active --quiet raqib2-agent.service \
        || fail "raqib2-agent.service is not active: journalctl -u raqib2-agent.service says why"
    say "raqib2-agent.service is enabled and active; /opt/raqib2/agent/bin/python -I -m raqib2.cli agent status --home /var/lib/raqib2-agent says its state"
fi
