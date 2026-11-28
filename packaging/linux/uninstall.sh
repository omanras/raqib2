#!/bin/sh
# uninstall.sh - remove what an install of Raqib 2 wrote on Linux, as root (ADR-0005 decision 6).
#
#   sudo sh uninstall.sh (server | agent) [--purge] [--root DIR --no-systemd]
#
# It stops and removes the unit, the virtual environment and the configuration, and names what it leaves: the
# state, the database, the credential. --purge removes those too, and says each. It removes only what an install
# of ours wrote: a unit or a file whose first line is not our mark, and a folder without our mark file, are not
# touched. A database on a server of its own (a --db URL) is never removed by this script: it is said.
#
# --root DIR works under DIR instead of / (a test), and needs --no-systemd, the word that stops it before
# systemd. It stops at its first fault.
set -eu
umask 022

me="raqib2 uninstall"
MARK="# raqib2-install/1"
say() { printf '%s: %s\n' "$me" "$*"; }
refuse() { printf '%s: refused: %s\n' "$me" "$*" >&2; exit 2; }
value() { [ "$#" -ge 2 ] || refuse "$1 needs a value"; }
ours() { [ ! -e "$1" ] || { IFS= read -r first < "$1" || true; case "$first" in "$MARK"*) ;; *) false ;; esac; }; }

role="" purge="" root="/" no_systemd=""
while [ "$#" -gt 0 ]; do
    case "$1" in
        server|agent) [ -z "$role" ] || refuse "server or agent, once"; role=$1; shift ;;
        --purge) purge=1; shift ;;
        --root) value "$@"; root=$2; shift 2 ;;
        --no-systemd) no_systemd=1; shift ;;
        -h|--help) sed -n '2,13p' "$0"; exit 0 ;;
        *) refuse "not understood: $1 (--help says the words)" ;;
    esac
done
[ -n "$role" ] || refuse "say which: uninstall.sh server, or uninstall.sh agent"
case "$root" in /*) ;; *) refuse "--root: an absolute folder" ;; esac
if [ "$root" != / ] && [ -z "$no_systemd" ]; then
    refuse "--root $root: a root other than / is for a test; give --no-systemd with it"
fi
[ "$(id -u)" = 0 ] || refuse "run it as root (sudo sh $0 ...): it asks for no elevation itself"
r=${root%/}

name="raqib2-$role.service"
unit="$r/etc/systemd/system/$name"
venv="$r/opt/raqib2/$role"
etc="$r/etc/raqib2"
if [ "$role" = server ]; then
    state="$r/var/lib/raqib2"
else
    state="$r/var/lib/raqib2-agent"
fi
remove() {
    if [ -e "$1" ]; then
        rm -f -- "$1"
        say "removed: the configuration $1"
    fi
}
ours "$unit" || refuse "$unit is not ours (its first line is not our mark): nothing is touched"
if [ "$role" = server ]; then ours "$etc/server.env" || refuse "$etc/server.env is not ours: nothing is touched"; fi
if [ -e "$venv" ] && [ ! -f "$venv/raqib2-install" ]; then refuse "$venv is not an install of ours: nothing is touched"; fi
if [ -n "$purge" ] && [ -e "$state" ] && [ ! -f "$state/.raqib2-install" ]; then
    refuse "$state was not made by an install of ours: nothing is touched"
fi

# What the server's store is in, read before its environment file is removed.
external=""
if [ "$role" = server ] && [ -f "$etc/server.env" ]; then
    url=$(sed -n 's/^RAQIB2_DB=//p' "$etc/server.env")
    case "$url" in sqlite:////var/lib/raqib2/*|'') ;; *) external=1 ;; esac
fi

if [ -e "$unit" ]; then
    if [ -z "$no_systemd" ]; then
        systemctl disable --now "$name"
    else
        say "stopped before systemd (--no-systemd): $name is neither stopped nor disabled by this run"
    fi
    rm -f -- "$unit"
    if [ -z "$no_systemd" ]; then systemctl daemon-reload; fi
    say "removed: the unit $unit"
else
    say "no unit at $unit: nothing to stop"
fi
if [ -e "$venv" ]; then
    rm -rf -- "$venv"
    say "removed: the virtual environment $venv"
fi
if [ "$role" = server ]; then
    remove "$etc/server.env"
    remove "$etc/server.crt"
    remove "$etc/server.key"
else
    remove "$etc/agent-ca.pem"
fi
rmdir -- "$r/opt/raqib2" 2>/dev/null || true
rmdir -- "$etc" 2>/dev/null || true

made_user=""
if [ -f "$state/.raqib2-install" ] && grep -qx 'made-user raqib2' "$state/.raqib2-install"; then made_user=1; fi
if [ -z "$purge" ]; then
    if [ "$role" = server ]; then
        if [ -e "$state" ]; then say "left: the state, $state, and the database in it (raqib2.db: the console's store - its endpoints, their lines and findings, its accounts); --purge removes it"; fi
        if [ -n "$external" ]; then say "left: the database the environment file named (not under $state): its store is not removed by this script, with --purge or without; drop it on its own server"; fi
        say "left: the user raqib2 (--purge removes it, where an install of ours made it)"
    else
        if [ -e "$state" ]; then
            held=""
            if [ -e "$state/state.json" ]; then held="$held, its state (state.json)"; fi
            if [ -e "$state/credential" ]; then held="$held, its credential (credential)"; fi
            if [ -e "$state/engine" ]; then held="$held, the engine's home and what it wrote there: its record, its event file (engine)"; fi
            if [ -z "$held" ]; then held=", which holds nothing of the agent's yet"; fi
            say "left: the agent's home, $state${held}; --purge removes it"
            if [ ! -e "$state/credential" ]; then say "no credential is left: this endpoint was not enrolled"; fi
        fi
    fi
    exit 0
fi

if [ -e "$state" ]; then
    if [ "$role" = server ]; then
        rm -rf -- "$state"
        say "removed: the state and the database in it, $state (raqib2.db: the console's store)"
    else
        if [ -e "$state/credential" ]; then say "removed: the credential, $state/credential - it is withdrawn on the console only by an administrator, on the endpoint's page"; fi
        if [ -e "$state/state.json" ]; then say "removed: the state, $state/state.json"; fi
        if [ -e "$state/engine" ]; then say "removed: the engine's record and its event file, $state/engine"; fi
        rm -rf -- "$state"
        say "removed: the agent's home, $state"
    fi
fi
if [ "$role" = server ]; then
    if [ -n "$external" ]; then say "not removed: the database the environment file named, on a server of its own: drop it there"; fi
    if [ -z "$made_user" ]; then
        say "left: the user raqib2, which no install of ours made here (or it was never made)"
    elif [ -n "$r" ]; then
        say "left: the user raqib2: the root is $root, not /"
    else
        userdel raqib2
        say "removed: the user raqib2"
    fi
fi
