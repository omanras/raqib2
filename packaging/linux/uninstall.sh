#!/bin/sh
# uninstall.sh - remove what an install of Raqib 2 wrote on Linux, as root (ADR-0005 decision 6, Amendment A-5).
#
#   sudo sh uninstall.sh (server | agent) [--purge] [--root DIR --no-systemd]
#
# agent (ADR-0015 C-3): the start at sign-in an install of ours wrote, /etc/xdg/autostart/raqib2-status.desktop, is
# taken away and said, or said not there; a status command a person runs now goes on until it is ended or its person
# signs out, and nothing starts it at the next sign-in.
# It removes only what an install of ours wrote, as /etc/raqib2/install-server or /etc/raqib2/install-agent names
# it (a mark kept where only root writes): it stops and removes the unit, the virtual environment and the
# configuration, and names what it leaves - the state, the database, the credential - unless --purge, which
# removes those too and says each, and the user raqib2 where an install of ours made it. A database on a server
# of its own is never removed by this script: it is said.
#
# --root DIR works under DIR instead of / (a test), with --no-systemd, the word that stops it before systemd; the
# word is refused at the real root. It stops at its first fault.
set -eu
PATH=/usr/sbin:/usr/bin:/sbin:/bin
export PATH
umask 022
here=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd -P)
cd /

me="raqib2 uninstall"
MARK="# raqib2-install/1"
say() { printf '%s: %s\n' "$me" "$*"; }
refuse() { printf '%s: refused: %s\n' "$me" "$*" >&2; exit 2; }
fail() { printf '%s: failed: %s\n' "$me" "$*" >&2; exit 1; }
value() { [ "$#" -ge 2 ] || refuse "$1 needs a value"; }
# A command that touches the system is called through system, at the real root alone.
system() { [ -n "$real" ] || fail "$1 was called under a root of a test's own: a fault of this script"; "$@"; }
listed() { grep -qxF -- "wrote $1" "$markfile"; }
unmark() { grep -vxF -- "$1" "$markfile" > "$markfile.new" || true; chmod 644 "$markfile.new"; mv -f -- "$markfile.new" "$markfile"; }
# unlinked FILE: no part of the path of FILE's folder is a link - the folder, resolved, is the folder as written
# (ADR-0018 A-10, G-5: judged as install-agent.sh judges it; an entry of ours is removed by its name alone, never through
# a link at any part of its path)
unlinked() { [ "$(readlink -f -- "$(dirname -- "$1")" 2>/dev/null)" = "$(dirname -- "$1")" ]; }

main() {
    role="" purge="" root="/" no_systemd=""
    while [ "$#" -gt 0 ]; do
        case "$1" in
            server|agent) [ -z "$role" ] || refuse "server or agent, once"; role=$1; shift ;;
            --purge) purge=1; shift ;;
            --root) value "$@"; root=$2; shift 2 ;;
            --no-systemd) no_systemd=1; shift ;;
            -h|--help) sed -n '2,17p' "$here/uninstall.sh"; exit 0 ;;
            *) refuse "not understood: $1 (--help says the words)" ;;
        esac
    done
    [ -n "$role" ] || refuse "say which: uninstall.sh server, or uninstall.sh agent"
    case "$root" in /*) ;; *) refuse "--root: an absolute folder" ;; esac
    real="" r=""
    if [ "$root" = / ]; then
        real=1
        [ -z "$no_systemd" ] || refuse "--no-systemd is for a root of a test's own (--root DIR), never the real root: a live unit is stopped before its files go"
    else
        [ -n "$no_systemd" ] || refuse "--root $root: a root other than / is for a test; give --no-systemd with it"
        [ -d "$root" ] || refuse "--root: no folder at $root"
        r=$(cd -- "$root" && pwd -P)
        [ "$r" != / ] || refuse "--root: give / without --root"
    fi
    runner=$(id -u)
    who=$("$r/usr/bin/id" -u 2>/dev/null) || refuse "$r/usr/bin/id did not say who runs this"
    [ "$who" = 0 ] || refuse "run it as root (sudo sh uninstall.sh ...): it asks for no elevation itself"

    name="raqib2-$role.service"
    unit="$r/etc/systemd/system/$name"
    etc="$r/etc/raqib2"
    markfile="$etc/install-$role"
    if [ "$role" = server ]; then
        state_path=/var/lib/raqib2
    else
        state_path=/var/lib/raqib2-agent
    fi
    state="$r$state_path"
    if [ ! -f "$markfile" ]; then
        say "no install of ours is named here ($markfile is not there): nothing is touched"
        exit 0
    fi
    info=$(stat -c '%u %a' -- "$markfile")
    if [ "${info%% *}" != 0 ] && [ "${info%% *}" != "$runner" ]; then refuse "$markfile is not root's: nothing is touched"; fi
    case "${info#* }" in *[2367]?|*[2367]) refuse "$markfile can be written by others than root: nothing is touched" ;; esac
    first=""
    IFS= read -r first < "$markfile" || true
    case "$first" in "$MARK $role:"*) ;; *) refuse "$markfile is not our mark of an install of the $role: nothing is touched" ;; esac
    if [ -e "$unit" ] && listed "/etc/systemd/system/$name"; then
        first=""
        IFS= read -r first < "$unit" || true
        case "$first" in "$MARK"*) ;; *) refuse "$unit is not ours (its first line is not our mark): nothing is touched" ;; esac
    fi
    entry="$r/etc/xdg/autostart/raqib2-status.desktop"   # ADR-0015 C-3: the start at sign-in
    entry_ours=""   # D-4: one that is not ours is left and said; it never stops the uninstall
    if [ "$role" = agent ] && [ -f "$entry" ] && [ ! -L "$entry" ] && listed /etc/xdg/autostart/raqib2-status.desktop; then
        first=""
        IFS= read -r first < "$entry" || true
        case "$first" in "$MARK"*) entry_ours=1 ;; esac
    fi

    # What the server's store is in, read before its environment file is removed.
    external=""
    if [ "$role" = server ] && [ -f "$etc/server.env" ] && listed /etc/raqib2/server.env; then
        url=$(sed -n 's/^RAQIB2_DB=//p' "$etc/server.env" | head -n 1)
        case "$url" in sqlite:////var/lib/raqib2/*|'') ;; *) external=1 ;; esac
    fi

    if listed "/etc/systemd/system/$name"; then
        if [ -e "$unit" ]; then
            if [ -n "$real" ]; then
                system systemctl disable --now "$name" || say "systemd did not stop or disable $name (its words are above); its file is removed all the same"
            else
                say "stopped before systemd (--no-systemd): $name is neither stopped nor disabled by this run"
            fi
            rm -f -- "$unit"
            if [ -n "$real" ]; then system systemctl daemon-reload; fi
            say "removed: the unit $unit"
        else
            say "no unit at $unit: nothing to stop"
        fi
        unmark "wrote /etc/systemd/system/$name"
    fi
    if [ "$role" = agent ]; then
        if listed /etc/xdg/autostart/raqib2-status.desktop; then
            entry_kept=""
            if [ -n "$entry_ours" ] && ! unlinked "$entry"; then   # G-5: every part of its path judged for a link
                entry_kept=1
                say "the start at sign-in, $entry, is NOT removed: a part of its path is a link, and an entry of ours is removed by its name alone, never through a link; it still starts \`raqib2 status --keep\` at sign-in - remove it by hand"
            elif [ -n "$entry_ours" ]; then
                rm -f -- "$entry"   # G-6: removed by its name a moment after its path was judged; a link made between the two is not seen, and the removal reaches a file of that one name alone
                say "removed: the start at sign-in, $entry (its path judged for a link a moment before, and removed by its name alone): nothing starts \`raqib2 status --keep\` at the next sign-in; a status command a person runs now goes on until it is ended or its person signs out"
            elif [ -e "$entry" ] || [ -L "$entry" ]; then
                say "the start at sign-in, $entry, is NOT ours (not a file whose first line is our mark): it is left as it is"
            else
                say "the start at sign-in, $entry: not there (nothing to take away)"
            fi
            if [ -z "$entry_kept" ]; then unmark "wrote /etc/xdg/autostart/raqib2-status.desktop"; fi
        elif [ -f "$entry" ] && [ ! -L "$entry" ] && IFS= read -r first < "$entry" && case "$first" in "$MARK"*) true ;; *) false ;; esac; then
            # ADR-0016 A-11 (G-1): the words agree with the disk - an entry with our mark that no install named
            say "the start at sign-in: $entry holds our mark, but $markfile does not name it (an earlier install left it out of its mark): it is left as it is, and it still starts \`raqib2 status --keep\` at sign-in; remove it by hand"
        else
            say "the start at sign-in: none was written by an install of ours (it was left out, or never made)"
        fi
    fi
    if listed "/opt/raqib2/$role"; then
        if [ -e "$r/opt/raqib2/$role" ]; then
            rm -rf -- "$r/opt/raqib2/$role"
            say "removed: the virtual environment $r/opt/raqib2/$role"
        fi
        unmark "wrote /opt/raqib2/$role"
    fi
    if [ "$role" = server ] && listed /opt/raqib2/bundles; then   # ADR-0007 A-2: root's own folder
        if [ -e "$r/opt/raqib2/bundles" ]; then
            rm -rf -- "$r/opt/raqib2/bundles"
            say "removed: the endpoint's bundle $r/opt/raqib2/bundles"
        fi
        unmark "wrote /opt/raqib2/bundles"
    fi
    for file in server.env server.crt server.key agent-ca.pem; do
        if listed "/etc/raqib2/$file"; then
            if [ -e "$etc/$file" ]; then
                rm -f -- "$etc/$file"
                say "removed: the configuration $etc/$file"
            fi
            unmark "wrote /etc/raqib2/$file"
        fi
    done
    rmdir -- "$r/opt/raqib2" 2>/dev/null || true

    made_user=""
    if grep -qx 'made-user raqib2' "$markfile"; then made_user=1; fi
    ours_state=""
    if listed "$state_path"; then ours_state=1; fi
    # ADR-0008 B-1: the server's key that seals second factors, apart from the state: left with it, and purged with it
    if [ "$role" = server ] && listed /etc/raqib2/factor.key; then
        if [ -n "$purge" ]; then
            if [ -e "$etc/factor.key" ]; then
                rm -f -- "$etc/factor.key"
                say "removed: the server's key that seals second factors, $etc/factor.key"
            fi
            unmark "wrote /etc/raqib2/factor.key"
        elif [ -e "$etc/factor.key" ]; then
            say "left: the server's key that seals second factors, $etc/factor.key: a store kept reads its second factors by it; --purge removes it"
        fi
    fi
    # ADR-0023 A-9: the installation's key folder - each customer's own key and the sign-in counts' key - apart from
    # the state: left with it, and purged with it (a folder this installer made, by its mark)
    if [ "$role" = server ] && listed /etc/raqib2/keys; then
        if [ -n "$purge" ]; then
            if [ -d "$etc/keys" ] && [ ! -L "$etc/keys" ]; then
                rm -rf -- "$etc/keys"
                say "removed: the installation's key folder, $etc/keys (each customer's own key) - deleted, not sanitised: its blocks stay on the device, and every backup of it made before still holds the keys"
            fi
            unmark "wrote /etc/raqib2/keys"
        elif [ -e "$etc/keys" ]; then
            say "left: the installation's key folder, $etc/keys - each customer's own key that seals its fields: a store kept reads them by it; --purge removes it"
        fi
    fi
    if [ -z "$purge" ]; then
        if [ "$role" = server ]; then
            if [ -n "$ours_state" ] && [ -e "$state" ]; then say "left: the state, $state, and the database in it where it is SQLite (raqib2.db: the installation's directory, and stores/: each customer's own store - its endpoints, their lines and findings, its accounts - a detached customer's among them), and, where an install before this one made it there, the server's key that seals second factors (factor.key); --purge removes it"; fi
            # ADR-0013 decision 4: the installation's settings made on the console lie in a closed folder of the state
            if [ -n "$ours_state" ] && [ -e "$state/console" ]; then say "left with it: the installation's settings made on the console, $state/console - the console's certificate and its key among them, closed to all but the service; --purge removes them"; fi
            if [ -n "$external" ]; then say "left: the database the environment file named, on a server of its own - the installation's directory - and each customer's own database named in it (raqib2 server stores --check lists them), an emptied one of a destroyed customer too: this script removes none of them, with --purge or without; drop each there"; fi
            if [ -n "$made_user" ]; then say "left: the user raqib2 (--purge removes it: an install of ours made it)"; fi
        elif [ -n "$ours_state" ] && [ -e "$state" ]; then
            held=""
            if [ -e "$state/state.json" ]; then held="$held, its state (state.json)"; fi
            if [ -e "$state/credential" ]; then held="$held, its credential (credential)"; fi
            if [ -e "$state/engine" ]; then held="$held, the engine's home and what it wrote there: its record, its event file (engine)"; fi
            if [ -z "$held" ]; then held=", which holds nothing of the agent's yet"; fi
            say "left: the agent's home, $state${held}; --purge removes it"
            if [ ! -e "$state/credential" ]; then say "no credential is left: this endpoint was not enrolled"; fi
        fi
        say "the mark $markfile is kept, and names what is left"
        exit 0
    fi

    if [ -n "$ours_state" ] && [ -e "$state" ]; then
        if [ "$role" = server ]; then
            rm -rf -- "$state"
            say "removed: the state and the database in it, $state (raqib2.db: the installation's directory, and every customer's store, detached ones too) - deleted, not sanitised: the device's blocks and every backup made before still hold them until the device is sanitised; no certificate of sanitisation is issued"
        else
            if [ -e "$state/credential" ]; then say "removed: the credential, $state/credential - it is withdrawn on the console only by an administrator, on the endpoint's page"; fi
            if [ -e "$state/state.json" ]; then say "removed: the state, $state/state.json"; fi
            if [ -e "$state/engine" ]; then say "removed: the engine's record and its event file, $state/engine"; fi
            rm -rf -- "$state"
            say "removed: the agent's home, $state"
        fi
    elif [ -e "$state" ]; then
        say "left: $state, which no install of ours names as its own"
    fi
    if [ "$role" = server ]; then
        if [ -n "$external" ]; then say "not removed: the database the environment file named, on a server of its own: drop it there"; fi
        if [ -z "$made_user" ]; then
            say "left: the user raqib2, which no install of ours made here (or it was never made)"
        elif [ -z "$real" ]; then
            say "left: the user raqib2: the root is $root, not /"
        else
            system userdel raqib2
            say "removed: the user raqib2"
        fi
    fi
    rm -f -- "$markfile"
    say "removed: the mark $markfile"
    rmdir -- "$etc" 2>/dev/null || true
}

main "$@"; exit "$?"
