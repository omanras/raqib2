#!/bin/sh
# install-server.sh - install Raqib 2's console on Linux by one command, as root (ADR-0005 decision 4, Amendment A).
#
#   sudo sh install-server.sh --organisation NAME [--suffix SUFFIX] [--provider] [--db-file FILE] [--listen ADDRESS:PORT]
#                             [--zone ZONE] [--week-start DAY]
#                             [--cert FILE --key FILE | --self-signed NAME[,NAME...] | --origin URL]
#                             [--root DIR --no-systemd]
#
# Run from the server's bundle, raqib2-<version>-linux-server-cp3XY-<machine>/. Its first acts: a fixed PATH, and
# / as its place. It copies the bundle into a new folder only root can reach, checks the copy against its
# SHA256SUMS - every file, in folders and hidden too, and any file not listed is refused - and installs from that
# copy alone. The Python is the system's own, /usr/bin/python3 (3.11 or later, of the version the bundle names),
# refused where it or a folder above it is not root's or can be written by others; every call of it is isolated
# and with a clean environment. It makes the user raqib2 (a system account that cannot log in, which owns
# nothing but its state), or uses one of that name only where an install of ours made it or it is a system
# account that cannot log in; a virtual environment /opt/raqib2/server from the bundle's wheels alone (made
# under a new name, marked, then put in its place); the state /var/lib/raqib2 (0700, raqib2's); the store,
# made by raqib2 itself by `raqib2 server init`, which prints the console's one-time code once, where the store
# is not yet made - ADR-0017 A-1: a store of an older form is read by the new code before anything is replaced and
# moved forward by `raqib2 server upgrade-store` after the new code is in place and before the unit starts (the
# service stopped for it); where the move fails the code before is put back and the unit left stopped, and said; /etc/raqib2/server.env (0600, root's alone: systemd reads it); the unit
# raqib2-server.service, hardened; and enables and restarts it, and says the address.
#
# ADR-0018 decision 11 (D-21): --zone ZONE (its name in the common list, as Asia/Muscat) and --week-start DAY (monday to
# sunday) - the organisation's own time, where its reports' days, weeks and months begin (and the provider's, with
# --provider); UTC and Monday where none is given. Given to `raqib2 server init` when the store is made; a store made
# already keeps its own, changed on the console's Settings page. What is kept stays in the server's one time.
# ADR-0017 B-3: the store's move is run with the flag that says it cannot be undone (--cannot-be-undone).
#
# A console other machines reach (ADR-0005 B-2): --cert FILE --key FILE, a certificate of the organisation's own
# authority, the better way; or, for an organisation with none, --self-signed NAME[,NAME...], which makes with the
# system's own openssl (/usr/bin/openssl) a key and a certificate for the names and addresses given, for ten years
# (the key /etc/raqib2/server.key, 0600, raqib2's; the certificate /etc/raqib2/server.crt), listens on every
# IPv4 address at the port given (0.0.0.0, the port of --listen or 8443, unless --listen names an address), and
# says where the certificate is and its SHA-256 fingerprint: it is given to each endpoint by install-agent.sh --ca.
# The console then answers on every IPv4 address of the machine, to whatever can reach it; a firewall is the
# organisation's. Each name (letters, digits, - in labels) and each IPv4 address (four numbers of 0 to 255) is
# judged whole before anything is written; an IPv6 address is refused until listening there is measured and
# ruled. Names are compared as a set, whatever their order or case.
# Without a certificate, or with --origin, the console listens on loopback alone.
#
# ADR-0007 decision 5: the server's bundle carries the endpoint's bundle of the same number under endpoint/ (a tar
# file and its .sha256); it is checked against its digest, placed in /opt/raqib2/bundles (root's), and the
# console is run with --bundles there, so that its Enrolment page gives other machines their agent. ADR-0010 F-3: the
# Windows endpoint's bundle of the same number (a zip and its .sha256), where it carries one, is checked and placed
# beside it the same way; where it carries none, that is said, and Windows cannot be added from the console. A
# bundle that carries none is said, and the console's page says what to give it. A-2: it lies in /opt/raqib2/bundles,
# root's own, outside the state: the service reads it and root alone writes it.
#
# The database: SQLite under /var/lib/raqib2 unless --db-file FILE names a file (root's, read by no other) whose
# first line is the URL, or the variable RAQIB2_DB holds it. The URL stands on no command line. A SQLite URL
# outside the state is refused.
# ADR-0023 A-17: --stores-file FILE (root's, 0600 at most) names, where the database is not SQLite, the organisation's
# own database made beforehand at the machine (a line 'SUFFIX URL'): it is handed to `raqib2 server init` on its
# standard input, after the URL, and written nowhere. A-10: a store held before the split is split with the factor key
# and the key folder given, so that each customer's sealed fields are sealed again under its own key.
#
# Run again, it keeps what was configured (the database, the address, the certificate, the origin) unless it is
# given anew, and says each change; a certificate it made is made anew only for other names.
#
# ADR-0013: the console's certificate and its key, its address and port, its proxy and what new machines are given to
# trust it by can be set on the console's own page; they are kept in a closed folder of the state
# (/var/lib/raqib2/console, the service's alone), and at each start of the service they rule over the arguments this
# unit gives it, and say so in its log. The unit names the state (--state) and tells the console that it starts it
# again when it ends itself with code 75 (--unit-restarts; SuccessExitStatus and RestartForceExitStatus), which the
# page offers. Where settings were made on the console, a run again says that they rule over what it is given, and
# names the shell's way back: raqib2 server forget --state /var/lib/raqib2, then a start of the service. What it wrote is named in /etc/raqib2/install-server, where only root writes;
# uninstall.sh removes that alone.
#
# --root DIR writes everything under DIR instead of / (a test), with --no-systemd, the word that stops it before
# systemd; the word is refused at the real root. Under such a root the system's /usr/bin/python3 and /usr/bin/id
# are DIR's own, no user is made and nothing is given to one. It stops at its first fault.
set -eu
PATH=/usr/sbin:/usr/bin:/sbin:/bin
export PATH
umask 022
here=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd -P)
cd /
db_variable=${RAQIB2_DB-}
unset RAQIB2_DB

me="raqib2 install-server"
MARK="# raqib2-install/1"
SAFE_PATH=/usr/sbin:/usr/bin:/sbin:/bin
say() { printf '%s: %s\n' "$me" "$*"; }
refuse() { printf '%s: refused: %s\n' "$me" "$*" >&2; exit 2; }
fail() { printf '%s: failed: %s\n' "$me" "$*" >&2; exit 1; }
value() { [ "$#" -ge 2 ] || refuse "$1 needs a value"; }
# A command that touches the system is called through system, at the real root alone.
system() { [ -n "$real" ] || fail "$1 was called under a root of a test's own: a fault of this script"; "$@"; }
# Every interpreter: isolated (-I at each call) and with a clean environment.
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
listed() { [ -f "$markfile" ] && grep -qxF -- "wrote $1" "$markfile"; }
# unit_left: ADR-0028 decision 6 - what this run leaves of the unit where it ends at the store's move without starting it,
# put in words in left: the service stopped by this run (it was running before, or starting: unit_was, B-3);
# not active, or stopping, when this run came to the move (an install before this one may have stopped it for
# a move of its own: this run cannot know); or, under a root of a test alone (--no-systemd), the unit left as
# it was. Where systemd was asked, the one command that starts it is said
unit_left() {
    if [ -n "${stopped-}" ]; then
        left="raqib2-server.service is stopped now: it was $unit_was before, and this run stopped it for the store's move; this starts it, as root: systemctl start raqib2-server.service"
        said_stopped=1
    elif [ -z "${no_systemd-}" ]; then
        left="raqib2-server.service was $unit_was when this run came to the store's move (an install before this one may have stopped it for a move), and this run did not start it; this starts it, as root: systemctl start raqib2-server.service"
    else
        left="the unit is left as it was"
    fi
}
# unit_stilled: ADR-0028 A-7, B-3 - before the store's move, raqib2-server.service brought to where it serves
# no store, by systemd's own word of its state. One that runs, or is starting ("activating", between two
# starts of it among them, which is-active --quiet does not take for active), is stopped; one that is stopping
# is waited for, asked again each second, at most UNIT_WAIT of them (more than the 90 systemd itself gives a
# stop, unless it is set otherwise), and stopped where it starts again. Any other word but inactive and
# failed, or none, is a state not read: then, or where it cannot be stopped, or the wait ends first, the move
# does not go on - the run refuses here, before anything is replaced. unit_was: the state as it was found, for
# unit_left and ended_stopped
UNIT_WAIT=120
unit_stilled() {
    unit_waited=0
    unit_kept="the store is not moved while the service may hold it, and nothing was replaced"
    while :; do
        unit_state=$(system systemctl is-active raqib2-server.service) || :   # not 0 for every state but active
        case "$unit_state" in
            inactive|failed) return 0 ;;
            active|reloading|refreshing|activating)
                unit_was=running
                if [ "$unit_state" = activating ]; then unit_was=starting; fi
                system systemctl stop raqib2-server.service \
                    || refuse "raqib2-server.service was $unit_was and could not be stopped (systemd's words" \
                        "are above); whether it runs now is not known: $unit_kept. Where it does not run," \
                        "this starts it, as root: systemctl start raqib2-server.service"
                stopped=1
                say "raqib2-server.service was $unit_was and is stopped for the store's move: no console" \
                    "holds the store while it moves"
                return 0 ;;
            deactivating)
                unit_was=stopping
                [ "$unit_waited" -lt "$UNIT_WAIT" ] \
                    || refuse "raqib2-server.service is still stopping after $UNIT_WAIT seconds: $unit_kept;" \
                        "run this again once systemd says it has stopped"
                [ "$unit_waited" -gt 0 ] || say "raqib2-server.service is stopping: its end is waited for" \
                    "before the store's move, at most $UNIT_WAIT seconds"
                sleep 1
                unit_waited=$((unit_waited + 1)) ;;
            *)
                refuse "the state of raqib2-server.service could not be read (systemd's word for it was" \
                    "'$unit_state'; its other words, if any, are above): $unit_kept" ;;
        esac
    done
}
# ended_back: ADR-0018 A-10 (G-1), run by the EXIT trap - where the run ends while the store's move has not ended well,
# the code before is put back in its place (this number's taken away where there was none), and it is said
ended_back() {
    [ -n "${moving-}" ] || return 0
    rm -rf -- "$venv"
    if [ -n "$old" ]; then
        mv -- "$old" "$venv"
        old=""
        unit_left
        printf '%s\n' "install-server.sh: the run ended before the store's move ended well: the code before is put back in $venv, over the store as the move left it (its form is read by raqib2 server upgrade-store --check: the code before opens only a store of its own form); $left" >&2
    else
        printf '%s\n' "install-server.sh: the run ended before the store's move ended well: there was no code before to put back, so this number's is taken away from $venv" >&2
    fi
    moving=""
}
# ended_stopped: ADR-0019 A-10 (G-7), run by the EXIT trap after ended_back - where the run ends with the service
# stopped for the store's move and not started again (before the move began, or after it ended well and before the
# start), it is said in words, with how to start it; the service is not started from here
ended_stopped() {
    if [ -z "${stopped-}" ] || [ -n "${restarted-}" ] || [ -n "${said_stopped-}" ]; then return 0; fi
    printf '%s\n' "install-server.sh: the run ended with raqib2-server.service stopped for the store's move and not started again: it is stopped now, and it was $unit_was before this run; once the code in $venv and the store's form agree (raqib2 server upgrade-store --check reads the form) this starts it, as root: systemctl start raqib2-server.service" >&2
    said_stopped=1
}
# store_said VENV [--check]: raqib2 server upgrade-store of the code in VENV on the store, by the service's own user at
# the real root, the database's URL on its input (ADR-0017 A-1); its code is its word (0, 3 older, 4 none, else refused)
store_said() {
    if [ -n "$real" ]; then
        printf '%s\n' "$db" | (umask 077; system runuser -u raqib2 -- env -i PATH="$SAFE_PATH" LANG=C.UTF-8 \
            "$1/bin/python" -I -m raqib2.cli server upgrade-store --db-file - ${2-})
    else
        printf '%s\n' "$db_here" | (umask 077; clean "$1/bin/python" -I -m raqib2.cli server upgrade-store --db-file - ${2-})
    fi
}
# split_said VENV: ADR-0023 decision 4 - raqib2 server split-store of the code in VENV on the store held before the split,
# by the service's own user at the real root, the database's URL on its input; 0 where every organisation agrees
split_said() {
    # ADR-0023 A-10: the factor key (where one is) and the key folder, so that each customer's sealed fields are sealed
    # again under its own key; the folder made first where it is not, as the unit's own below makes it
    seals=""
    if [ ! -d "$etc/keys" ]; then
        if [ -e "$etc/keys" ] || [ -L "$etc/keys" ]; then refuse "$etc/keys is there and is not a folder: not touched"; fi
        mkdir -m 700 -- "$etc/keys"
        mark_add "wrote /etc/raqib2/keys"
    fi
    if [ -n "$real" ]; then system chown raqib2:raqib2 "$etc/keys"; fi
    chmod 700 "$etc/keys"
    if [ -f "$etc/factor.key" ]; then seals="--factor-key $etc/factor.key"; elif [ -f "$state/factor.key" ]; then seals="--factor-key $state/factor.key"; fi
    seals="$seals --keys $etc/keys"
    if [ -n "$stores_file" ]; then seals="$seals --stores-file -"; fi   # C-13: on the input after the URL
    if [ -n "$real" ]; then
        { printf '%s\n' "$db"; if [ -n "$stores_file" ]; then cat -- "$stores_file"; fi; } | (umask 077; system runuser -u raqib2 -- env -i PATH="$SAFE_PATH" LANG=C.UTF-8 \
            "$1/bin/python" -I -m raqib2.cli server split-store --db-file - --cannot-be-undone $seals)
    else
        { printf '%s\n' "$db_here"; if [ -n "$stores_file" ]; then cat -- "$stores_file"; fi; } | (umask 077; clean "$1/bin/python" -I -m raqib2.cli server split-store --db-file - --cannot-be-undone $seals)
    fi
}
# ipv4 TEXT: four numbers of 0 to 255, dot-separated, with no leading zero.
ipv4() {
    rest="$1." count=0
    while [ -n "$rest" ]; do
        octet=${rest%%.*}
        rest=${rest#*.}
        case "$octet" in ''|*[!0-9]*|0?*) return 1 ;; esac
        [ "${#octet}" -le 3 ] && [ "$octet" -le 255 ] || return 1
        count=$((count + 1))
    done
    [ "$count" -eq 4 ]
}
# dns_name TEXT: labels of letters, digits and - (none first or last), 63 at most each, 253 in all.
dns_name() {
    [ "${#1}" -le 253 ] || return 1
    rest="$1."
    while [ -n "$rest" ]; do
        label=${rest%%.*}
        rest=${rest#*.}
        case "$label" in ''|-*|*-|*[!A-Za-z0-9-]*) return 1 ;; esac
        [ "${#label}" -le 63 ] || return 1
    done
}
# name_set NAMES: the names as a set - lower case, sorted, each once - to compare two lists of them.
name_set() { printf '%s\n' "$1" | tr ',' '\n' | LC_ALL=C tr 'A-Z' 'a-z' | LC_ALL=C sort -u | paste -s -d, -; }
mark_add() { grep -qxF -- "$1" "$markfile" 2>/dev/null || printf '%s\n' "$1" >> "$markfile"; }
prev() { if [ -f "$markfile" ]; then sed -n "s/^config $1 //p" "$markfile" | head -n 1; fi; }

main() {
    organisation="" db_file="" stores_file="" listen="" cert="" key="" origin="" root="/" no_systemd="" self_signed=""
    suffix="" provider="" zone="" week_start=""
    while [ "$#" -gt 0 ]; do
        case "$1" in
            --organisation) value "$@"; organisation=$2; shift 2 ;;
            --suffix) value "$@"; suffix=$2; shift 2 ;;
            --provider) provider=1; shift ;;
            --zone) value "$@"; zone=$2; shift 2 ;;
            --week-start) value "$@"; week_start=$2; shift 2 ;;
            --db-file) value "$@"; db_file=$2; shift 2 ;;
            --stores-file) value "$@"; stores_file=$2; shift 2 ;;
            --db) refuse "--db URL is not taken: the URL would stand on a command line; give --db-file FILE" ;;
            --listen) value "$@"; listen=$2; shift 2 ;;
            --cert) value "$@"; cert=$2; shift 2 ;;
            --key) value "$@"; key=$2; shift 2 ;;
            --origin) value "$@"; origin=$2; shift 2 ;;
            --root) value "$@"; root=$2; shift 2 ;;
            --no-systemd) no_systemd=1; shift ;;
            --self-signed) value "$@"; self_signed=$2; shift 2 ;;
            -h|--help) sed -n '/^set -eu/q;2,$p' "$here/install-server.sh"; exit 0 ;;
            *) refuse "not understood: $1 (--help says the words)" ;;
        esac
    done

    # The checks: nothing is written before every one has passed but the copy of the bundle, removed at the end.
    case "$root" in /*) ;; *) refuse "--root: an absolute folder" ;; esac
    real="" r=""
    if [ "$root" = / ]; then
        real=1
        [ -z "$no_systemd" ] || refuse "--no-systemd is for a root of a test's own (--root DIR), never the real root"
    else
        [ -n "$no_systemd" ] || refuse "--root $root: a root other than / is for a test; give --no-systemd with it"
        [ -d "$root" ] || refuse "--root: no folder at $root"
        r=$(cd -- "$root" && pwd -P)
        [ "$r" != / ] || refuse "--root: give / without --root"
    fi
    runner=$(id -u)
    who=$("$r/usr/bin/id" -u 2>/dev/null) || refuse "$r/usr/bin/id did not say who runs this"
    [ "$who" = 0 ] || refuse "run it as root (sudo sh install-server.sh ...): it asks for no elevation itself"

    [ -n "$organisation" ] || refuse "--organisation NAME: the organisation's name is needed"
    if [ -n "$suffix" ]; then   # ADR-0008 decision 1: small letters, digits and hyphens, 32 at most
        case "$suffix" in *[!a-z0-9-]*|-*|*-|provider) refuse "--suffix: 1 to 32 small letters, digits and hyphens, not beginning or ending with one, and not the word provider" ;; esac
        [ "${#suffix}" -le 32 ] || refuse "--suffix: 32 characters at most"
    fi
    init_args=""
    if [ -n "$suffix" ]; then init_args="--suffix=$suffix"; fi
    if [ -n "$provider" ]; then init_args="$init_args --provider"; fi
    if [ -n "$zone" ]; then   # ADR-0018 decision 11: judged whole here by its form, and by raqib2 against the zones known
        case "$zone" in [!A-Za-z]*|*[!A-Za-z0-9_+/-]*|*//*|*/) refuse "--zone: a zone's name in the common list, as Asia/Muscat (letters, digits and _+-/ alone)" ;; esac
        [ "${#zone}" -le 64 ] || refuse "--zone: 64 characters at most"
        init_args="$init_args --zone=$zone"
    fi
    if [ -n "$week_start" ]; then
        case "$week_start" in monday|tuesday|wednesday|thursday|friday|saturday|sunday) ;; *) refuse "--week-start: one of monday, tuesday, wednesday, thursday, friday, saturday, sunday" ;; esac
        init_args="$init_args --week-start=$week_start"
    fi
    if [ -n "$cert" ] || [ -n "$key" ]; then
        if [ -z "$cert" ] || [ -z "$key" ]; then refuse "a certificate and its key, both or neither"; fi
        [ -f "$cert" ] || refuse "--cert: no file at $cert"
        [ -f "$key" ] || refuse "--key: no file at $key"
    fi
    if [ -n "$origin" ] && [ -n "$cert" ]; then
        refuse "--origin is for a proxy that holds the certificate; give one or the other"
    fi
    san="" cn="" ossl=""
    if [ -n "$self_signed" ]; then
        if [ -n "$cert" ]; then refuse "--self-signed makes a certificate and --cert gives one: one or the other"; fi
        if [ -n "$origin" ]; then refuse "--origin is for a proxy that holds the certificate; --self-signed makes one for this console: one or the other"; fi
        case "$self_signed" in
            *[!A-Za-z0-9.:,-]*|,*|*,|*,,*) refuse "--self-signed: names and addresses, comma-separated, of letters, digits and .:- alone, as console.example,192.0.2.10" ;;
        esac
        old_ifs=$IFS
        IFS=,
        for name in $self_signed; do
            case "$name" in
                *:*) refuse "--self-signed: $name holds a colon: an IPv6 address is refused, since the console listens on IPv4 alone until listening on IPv6 is measured and ruled, and a port is given by --listen; nothing was written" ;;
                *[!0-9.]*)
                    dns_name "$name" || refuse "--self-signed: $name is not a name of a machine (labels of letters, digits and -, none first or last); nothing was written"
                    san="$san,DNS:$name" ;;
                *)
                    ipv4 "$name" || refuse "--self-signed: $name is not an IPv4 address (four numbers of 0 to 255); nothing was written"
                    san="$san,IP:$name" ;;
            esac
            [ -n "$cn" ] || cn=$name
        done
        IFS=$old_ifs
        san=${san#,}
        [ "${#cn}" -le 64 ] || refuse "--self-signed: the first name stands in the certificate's subject, 64 characters at most: $cn"
        ossl="$r/usr/bin/openssl"
        [ -e "$ossl" ] || refuse "--self-signed makes the certificate with the system's own openssl, $ossl, and it is not there (on Debian and Ubuntu, the package openssl); or give a certificate of the organisation's own by --cert FILE --key FILE; nothing was written"
        judged "$ossl" || refuse "the system's openssl, $ossl: $why"
    fi
    if [ -n "$listen" ]; then
        case "$listen" in *[!]0-9A-Fa-f.:[]*) refuse "--listen: an address and a port, as 127.0.0.1:8443" ;; esac
    fi
    if [ -n "$origin" ]; then
        case "$origin" in https://?*) ;; *) refuse "--origin: the https address a browser sees, as https://console.example" ;; esac
        origin_host=${origin#https:}
        origin_host=${origin_host#//}
        case "$origin_host" in *[!A-Za-z0-9.:-]*) refuse "--origin: scheme and host alone, as https://console.example" ;; esac
    fi
    db=""
    if [ -n "$db_file" ] && [ -n "$db_variable" ]; then refuse "the database: --db-file or RAQIB2_DB, not both"; fi
    if [ -n "$db_file" ]; then
        [ -f "$db_file" ] || refuse "--db-file: no file at $db_file"
        info=$(stat -c '%u %a' -- "$db_file")
        mode=${info#* }
        case "$mode" in *00) ;; *) refuse "--db-file: $db_file can be read by others (mode $mode): 0600, root's" ;; esac
        if [ "${info%% *}" != 0 ] && [ "${info%% *}" != "$runner" ]; then refuse "--db-file: $db_file is not root's"; fi
        IFS= read -r db < "$db_file" || [ -n "$db" ] || refuse "--db-file: $db_file holds no URL on its first line"
    elif [ -n "$db_variable" ]; then
        db=$db_variable
    fi
    if [ -n "$stores_file" ]; then   # ADR-0023 A-17: root's, read by no other; handed on the input, written nowhere
        if [ -L "$stores_file" ] || [ ! -f "$stores_file" ]; then refuse "--stores-file: no regular file at $stores_file"; fi
        info=$(stat -c '%u %a' -- "$stores_file")
        mode=${info#* }
        case "$mode" in *00) ;; *) refuse "--stores-file: $stores_file can be read by others (mode $mode): 0600, root's" ;; esac
        if [ "${info%% *}" != 0 ] && [ "${info%% *}" != "$runner" ]; then refuse "--stores-file: $stores_file is not root's"; fi
    fi
    if [ -n "$db" ]; then
        case "$db" in
            *[!A-Za-z0-9:/@._%+=?\&~,*-]*) refuse "the database's URL: letters, digits and :/@._%+=?&~,*- alone (percent-encode the rest of a password)" ;;
        esac
        case "$db" in
            sqlite*)
                case "$db" in
                    *..*|sqlite:////var/lib/raqib2/*/*) refuse "a SQLite URL outside the state /var/lib/raqib2 is refused: the unit lets the console write there alone" ;;
                    sqlite:////var/lib/raqib2/?*) ;;
                    *) refuse "a SQLite URL outside the state /var/lib/raqib2 is refused: the unit lets the console write there alone" ;;
                esac ;;
        esac
    fi

    # The bundle, copied where only root reaches, checked there, and used from there alone.
    mkdir -p "$r/var/tmp"
    work=$(mktemp -d "$r/var/tmp/raqib2-install.XXXXXX")
    new="" keynew="" old=""
    # ADR-0017 A-1: the code before, kept aside while the new one is put in its place, is put back where the run ends
    # before the new one stands there
    # ADR-0018 A-10 (G-1): from the new code's placing until the store's move has ended well (moving), any end of the
    # run - an interrupt among them - puts the code before back (or, where there was none, takes this number's away)
    moving=""
    trap 'rm -rf -- "$work"; if [ -n "$new" ]; then rm -rf -- "$new"; fi; if [ -n "$keynew" ]; then rm -f -- "$keynew" "${keynew%.key.new}.crt.new"; fi; ended_back; ended_stopped; if [ -n "$old" ]; then if [ -e "$venv" ]; then rm -rf -- "$old"; else mv -- "$old" "$venv"; fi; fi' EXIT
    trap 'exit 130' INT TERM HUP
    b="$work/bundle"
    cp -RP -- "$here/." "$b" || refuse "the bundle could not be copied from $here"
    odd=$(find "$b" -name '*[!A-Za-z0-9._+-]*' | head -n 1)
    [ -z "$odd" ] || refuse "the bundle holds a file of a name outside letters, digits and ._+-: ${odd#"$b"/}; nothing was written"
    odd=$(find "$b" ! -type f ! -type d | head -n 1)
    [ -z "$odd" ] || refuse "the bundle holds what is neither a file nor a folder: ${odd#"$b"/}; nothing was written"
    [ -f "$b/SHA256SUMS" ] || refuse "no SHA256SUMS in the bundle: this is not a whole bundle"
    unlisted=$(find "$b" -type f | while IFS= read -r file; do
        rel=${file#"$b"/}
        if [ "$rel" != SHA256SUMS ] && ! awk -v n="$rel" '$2 == n { found = 1 } END { exit found ? 0 : 1 }' "$b/SHA256SUMS"; then
            printf '%s\n' "$rel"
            break
        fi
    done)
    [ -z "$unlisted" ] || refuse "$unlisted is in the bundle and not in its SHA256SUMS; nothing was written"
    if ! (cd "$b" && sha256sum --check --quiet --strict SHA256SUMS >&2); then
        refuse "the bundle does not match its SHA256SUMS (a file said above was changed or is missing); nothing was written"
    fi
    read -r role want_minor want_machine < "$b/TARGET" || true
    [ "$role" = server ] || refuse "this is not a server's bundle (its TARGET says $role): the endpoint's bundle is installed by install-agent.sh"
    version=$(sed -n 's/^raqib2-\([0-9][0-9A-Za-z.+]*\)-py3-none-any\.whl$/\1/p' "$b/WHEELS" | head -n 1)
    [ -n "$version" ] || refuse "the bundle's WHEELS names no wheel of raqib2"

    py="$r/usr/bin/python3"
    judged "$py" || refuse "the system's Python, $py: $why"
    info=$(clean "$py" -I -c 'import platform, sys; print("%d %d %s" % (sys.version_info[0], sys.version_info[1], platform.machine()))') || refuse "the system's Python ($py) did not say its version"
    major=${info%% *}
    rest=${info#* }
    minor=${rest%% *}
    machine=${rest#* }
    case "$major$minor" in *[!0-9]*|'') refuse "the system's Python ($py) said a version that is not read: $info" ;; esac
    if [ "$major" -ne 3 ] || [ "$minor" -lt 11 ]; then
        refuse "the system's Python ($py) is $major.$minor; 3.11 or later is needed"
    fi
    # ADR-0008 B-7: the server's wheels (cryptography's) are built for glibc 2.34 and later; an older C library, or
    # another, is refused in words before anything is written.
    libc=$(clean "$py" -I -c 'import platform; print(" ".join(platform.libc_ver()))') || refuse "the system's Python ($py) did not say its C library"
    case "$libc" in
        "glibc "*) ;;
        *) refuse "the system's C library is not glibc (its Python says: ${libc:-nothing}): the server's wheels ask glibc 2.34 or later; nothing was written" ;;
    esac
    glibc=${libc#glibc }
    glibc_major=${glibc%%.*}
    glibc_minor=${glibc#*.}
    glibc_minor=${glibc_minor%%.*}
    case "$glibc_major$glibc_minor" in *[!0-9]*|'') refuse "the system's glibc said a version that is not read: $glibc" ;; esac
    if [ "$glibc_major" -lt 2 ] || { [ "$glibc_major" -eq 2 ] && [ "$glibc_minor" -lt 34 ]; }; then
        refuse "the system's glibc is $glibc, older than 2.34: the server's wheels (cryptography's) ask glibc 2.34 or later; nothing was written"
    fi
    if [ "$want_minor" != any ] && [ "$want_minor $want_machine" != "$major.$minor $machine" ]; then
        refuse "this bundle's wheels are for Python $want_minor on $want_machine; this system's python3 is $major.$minor on $machine: the bundle for it is raqib2-$version-linux-server-cp3$minor-$machine (tools/build.sh --python $major.$minor)"
    fi
    set --
    while IFS= read -r name; do
        [ -n "$name" ] || continue
        case "$name" in */*|*[!A-Za-z0-9._+-]*|.*) refuse "the bundle's WHEELS names $name, which is not a plain name of a wheel" ;; esac
        case "$name" in *.whl) ;; *) refuse "the bundle's WHEELS names $name, which is not a wheel" ;; esac
        awk -v n="wheels/$name" '$2 == n { found = 1 } END { exit found ? 0 : 1 }' "$b/SHA256SUMS" \
            || refuse "the bundle's WHEELS names $name, which its SHA256SUMS does not list"
        set -- "$@" "$b/wheels/$name"
    done < "$b/WHEELS"
    [ "$#" -gt 0 ] || refuse "the bundle's WHEELS names no wheel"

    venv="$r/opt/raqib2/server"
    state="$r/var/lib/raqib2"
    etc="$r/etc/raqib2"
    unit="$r/etc/systemd/system/raqib2-server.service"
    envfile="$etc/server.env"
    markfile="$etc/install-server"
    if [ -e "$etc" ] || [ -L "$etc" ]; then   # C-3: the folder of the configuration, judged on every run
        judged "$etc" || refuse "$etc, the folder of the configuration: $why; nothing was written in it"
    fi
    if [ -e "$markfile" ]; then
        judged "$markfile" || refuse "$markfile, the mark of what an install of ours wrote: $why"
    fi
    if [ -e "$venv" ] && ! listed /opt/raqib2/server; then refuse "$venv is there and is not an install of ours: not touched"; fi
    bundles="$r/opt/raqib2/bundles"
    if { [ -e "$bundles" ] || [ -L "$bundles" ]; } && ! listed /opt/raqib2/bundles; then refuse "$bundles is there and is not an install of ours: not touched"; fi
    if [ -e "$state" ] && ! listed /var/lib/raqib2; then refuse "$state is there and was not made by an install of ours: not touched"; fi
    if [ -e "$envfile" ] && ! listed /etc/raqib2/server.env; then refuse "$envfile is there and is not ours: not touched"; fi
    if { [ -e "$etc/factor.key" ] || [ -L "$etc/factor.key" ]; } && ! listed /etc/raqib2/factor.key; then refuse "$etc/factor.key is there and is not ours: not touched"; fi
    if { [ -e "$etc/keys" ] || [ -L "$etc/keys" ]; } && ! listed /etc/raqib2/keys; then refuse "$etc/keys is there and is not ours: not touched"; fi
    # ADR-0008 C-6: the server's key, judged before anything is written - in /etc/raqib2 a regular file, the
    # service's user's, read by no other; in the state, a regular file (else no new key is made over factors already
    # sealed); in both, the same key (else which seals the factors is not known).
    key_owner=$runner
    if [ -n "$real" ]; then key_owner=$(id -u raqib2 2>/dev/null || echo none); fi
    if [ -e "$etc/factor.key" ] || [ -L "$etc/factor.key" ]; then
        if [ -L "$etc/factor.key" ] || [ ! -f "$etc/factor.key" ]; then refuse "$etc/factor.key is not a regular file: not touched"; fi
        key_info=$(stat -c '%u %a' -- "$etc/factor.key") || refuse "$etc/factor.key cannot be read"
        [ "${key_info%% *}" = "$key_owner" ] || refuse "$etc/factor.key is not the service's user's (raqib2's): not touched"
        case "${key_info#* }" in 600|400) ;; *) refuse "$etc/factor.key can be read by others than the service's user (mode ${key_info#* }): not touched" ;; esac
    fi
    if [ -e "$state/factor.key" ] || [ -L "$state/factor.key" ]; then
        if [ -L "$state/factor.key" ] || [ ! -f "$state/factor.key" ]; then refuse "$state/factor.key, the server's key in the state, is not a regular file: no new key is made over the second factors already sealed; nothing was written"; fi
        if [ -e "$etc/factor.key" ] && ! cmp -s -- "$state/factor.key" "$etc/factor.key"; then refuse "two keys: $state/factor.key and $etc/factor.key are not the same key, and which seals the second factors is not known; nothing was written"; fi
    fi
    if [ -e "$unit" ]; then
        first=""
        IFS= read -r first < "$unit" || true
        case "$first" in "$MARK"*) ;; *) refuse "$unit is there and is not ours (its first line is not our mark): not touched" ;; esac
        listed /etc/systemd/system/raqib2-server.service || refuse "$unit is not named in $markfile: not touched"
    fi
    for file in server.crt server.key; do
        if { [ -n "$cert" ] || [ -n "$self_signed" ]; } && [ -e "$etc/$file" ] && ! listed "/etc/raqib2/$file"; then
            refuse "$etc/$file is there and was not written by an install of ours: not touched"
        fi
    done

    # A-5: what was configured is kept unless it is given anew; each change is said.
    changes=""
    was_listen=$(prev listen)
    was_origin=$(prev origin)
    was_tls=$(prev tls)
    was_self=$(prev self-signed)
    if [ -z "$listen" ] && [ -n "$self_signed" ]; then
        port=8443
        if [ -n "$was_listen" ]; then port=${was_listen##*:}; fi
        listen="0.0.0.0:$port"
    fi
    if [ -z "$listen" ]; then listen=${was_listen:-127.0.0.1:8443}; fi
    if [ -n "$was_listen" ] && [ "$listen" != "$was_listen" ]; then changes="$changes|the address: $was_listen, now $listen"; fi
    tls="" made_for=""
    if [ -n "$cert" ]; then
        tls=new
        if [ -n "$was_self" ]; then
            changes="$changes|the certificate made here for $was_self: replaced by the one given (every endpoint given it by --ca is given the new one's authority)"
        elif [ -n "$was_tls" ]; then
            changes="$changes|the certificate and its key: given anew"
        fi
        if [ -n "$was_origin" ]; then changes="$changes|the origin $was_origin: no more (a certificate is given)"; fi
    elif [ -n "$self_signed" ]; then
        made_for=$self_signed
        if [ -n "$was_self" ] && [ "$(name_set "$self_signed")" = "$(name_set "$was_self")" ] && [ "$was_tls" = yes ] && [ -f "$etc/server.crt" ] && [ -f "$etc/server.key" ]; then
            tls=kept-self
        else
            tls=self
            if [ -n "$was_tls" ]; then changes="$changes|the certificate: made anew for $self_signed (every endpoint must be given the new one by --ca)"; fi
            if [ -n "$was_origin" ]; then changes="$changes|the origin $was_origin: no more (a certificate is made)"; fi
        fi
    elif [ "$was_tls" = yes ] && [ -f "$etc/server.crt" ] && [ -f "$etc/server.key" ]; then
        tls=kept
        made_for=$was_self
        if [ -n "$origin" ]; then refuse "--origin is for a proxy that holds the certificate; this console holds one (uninstall it, or give --cert and --key anew)"; fi
    fi
    if [ -n "$made_for" ] && [ -z "$cn" ]; then cn=${made_for%%,*}; fi
    if [ -n "$made_for" ] && [ -z "$ossl" ]; then
        ossl="$r/usr/bin/openssl"
        if [ ! -e "$ossl" ] || ! judged "$ossl"; then ossl=""; fi
    fi
    if [ -z "$origin" ] && [ -z "$cert" ] && [ -z "$self_signed" ]; then origin=$was_origin; fi
    if [ -n "$origin" ] && [ -n "$was_origin" ] && [ "$origin" != "$was_origin" ]; then changes="$changes|the origin: $was_origin, now $origin"; fi
    if [ -z "$tls" ]; then
        case "$listen" in
            127.*|'[::1]':*) ;;
            *) refuse "without a certificate the console listens on a loopback address alone; $listen is not one" ;;
        esac
    fi
    was_db=""
    if [ -f "$envfile" ]; then was_db=$(sed -n 's/^RAQIB2_DB=//p' "$envfile" | head -n 1); fi
    if [ -z "$db" ]; then
        db=${was_db:-sqlite:////var/lib/raqib2/raqib2.db}
    elif [ -n "$was_db" ] && [ "$db" != "$was_db" ]; then
        changes="$changes|the database: given anew (its URL is not said: it can hold a password)"
    fi
    case "$db" in
        sqlite:////var/lib/raqib2/*) db_here="sqlite:///$r${db#sqlite:///}" ;;
        *) db_here=$db ;;
    esac

    account=""
    if [ -n "$real" ]; then
        account=$(getent passwd raqib2 || true)
    elif [ -f "$r/etc/passwd" ]; then
        account=$(awk -F: '$1 == "raqib2"' "$r/etc/passwd")
    fi
    made_before=""
    if [ -f "$markfile" ] && grep -qx 'made-user raqib2' "$markfile"; then made_before=1; fi
    if [ -n "$account" ] && [ -z "$made_before" ]; then
        account_uid=$(printf '%s\n' "$account" | awk -F: '{ print $3 }')
        account_shell=$(printf '%s\n' "$account" | awk -F: '{ print $7 }')
        case "$account_uid" in ''|*[!0-9]*) refuse "an account named raqib2 is there, and its number is not read: not used" ;; esac
        if [ "$account_uid" -ge 1000 ]; then
            refuse "an account named raqib2 is there, made by no install of ours, and is not a system account (uid $account_uid): not used; the install stops"
        fi
        case "$account_shell" in
            /usr/sbin/nologin|/sbin/nologin|/bin/false|/usr/bin/false) ;;
            *) refuse "an account named raqib2 is there, made by no install of ours, and can log in (its shell is $account_shell): not used; the install stops" ;;
        esac
    fi

    # The writing.
    mkdir -p "$etc"
    chmod 755 "$etc"
    if [ ! -f "$markfile" ]; then
        printf '%s\n' "$MARK server: what install-server.sh wrote, read by uninstall.sh server. Root's alone." > "$markfile"
        chmod 644 "$markfile"
    fi
    if [ -n "$real" ]; then
        if [ -n "$account" ]; then
            say "the user raqib2 is there already, a system account that cannot log in: the service runs as it"
        else
            system useradd --system --user-group --home-dir /var/lib/raqib2 --no-create-home --shell /usr/sbin/nologin raqib2
            mark_add "made-user raqib2"
            say "the user raqib2 is made: a system account that cannot log in, which owns nothing but its state"
        fi
    elif [ -n "$account" ]; then
        say "the user raqib2 is in $r/etc/passwd, a system account that cannot log in: it would be used (nothing is given to it under a root of a test's own)"
    else
        say "the user raqib2: not made, and nothing is given to it (the root is $root, not /)"
    fi

    mkdir -p "$r/opt/raqib2"
    chmod 755 "$r/opt/raqib2"
    mark_add "wrote /opt/raqib2/server"
    new=$(mktemp -d "$r/opt/raqib2/.server.new.XXXXXX")
    printf '%s\n' "$MARK server: being made by install-server.sh" > "$new/raqib2-install"
    clean "$py" -I -m venv "$new" || fail "the system's Python could not make a virtual environment (on Debian and Ubuntu that is the package python3-venv)"
    clean PIP_CONFIG_FILE=/dev/null PIP_NO_INPUT=1 PIP_DISABLE_PIP_VERSION_CHECK=1 \
        "$new/bin/python" -I -m pip install --no-index --no-deps --only-binary=:all: --no-cache-dir --quiet "$@" \
        || fail "the bundle's wheels could not be installed (pip's words are above)"
    printf '%s\n' "$MARK server: made by install-server.sh, from the bundle's wheels alone" > "$new/raqib2-install"
    chmod 755 "$new"
    # ADR-0017 A-1: the store's form, read by the new code before anything is replaced: of this number's form, older
    # (moved by its own command below, before the unit starts), none (made by server init below), or refused here
    say "the store's form: read by this number's code before anything is replaced (raqib2 server upgrade-store --check: it changes nothing)"
    form=0
    store_said "$new" --check || form=$?
    case "$form" in
        0|4) ;;
        6) say "the stores of this number's form are served; one or more customers' stores cannot be read now (their words are above): those customers are not served, each a finding of the installation (ADR-0023 A-13)" ; form=0 ;;
        3) say "the store is of an older form: it is moved forward after the new code is in place and before the unit starts (raqib2 server upgrade-store); the move cannot be undone, and the number before will not open the store again" ;;
        5)
            # ADR-0023 decisions 4 and 9: a store held before the split, every organisation in one - split once, as a move is
            case "$db" in
                sqlite:*) say "the store is held before the split (ADR-0023): every organisation is moved into a store of its own after the new code is in place and before the unit starts (raqib2 server split-store), the old store kept as raqib2.db.before-split until ended by its own command; the split cannot be undone" ;;
                *) refuse "the store is held before the split (ADR-0023) on a database server: each organisation's database is made beforehand at the machine, and the split is run there (raqib2 server split-store --stores-file FILE --cannot-be-undone); nothing was replaced" ;;
            esac ;;
        *) refuse "this number cannot take the store (its words are above): nothing was replaced - the code, the unit and the store are as they were" ;;
    esac
    stopped="" restarted="" said_stopped="" unit_was="not active"
    if { [ "$form" = 3 ] || [ "$form" = 5 ]; } && [ -z "$no_systemd" ]; then unit_stilled; fi   # B-3
    if [ -e "$venv" ]; then
        old="$r/opt/raqib2/.server.old"
        rm -rf -- "$old"
        mv -- "$venv" "$old"
    fi
    if [ "$form" = 3 ] || [ "$form" = 5 ]; then moving=1; fi   # G-1: until the move has ended well, an end puts the code back
    mv -- "$new" "$venv"
    new=""
    say "installed from the bundle alone, with no network: $(clean "$venv/bin/python" -I -m raqib2.cli --version) in $venv"
    if [ "$form" = 3 ] || [ "$form" = 5 ]; then
        moved=0
        store_said "$venv" --cannot-be-undone || moved=$?
        if [ "$moved" = 6 ]; then moved=0; fi   # ADR-0023 A-13: moved; customers not read are not served
        if [ "$form" = 5 ] && { [ "$moved" = 0 ] || [ "$moved" = 5 ]; }; then   # ADR-0023: moved to this form, then split
            moved=0
            split_said "$venv" || moved=$?
            if [ "$moved" = 5 ]; then   # A-12: agreed, its finish not ended - the new code stays; never the old over it
                moving=""
                fail "the split agreed and its finish did not end (its words are above): the new code stays in $venv; run the installer again, or raqib2 server split-store --cannot-be-undone as the service's user, to finish it"
            fi
        fi
        if [ "$moved" = 0 ]; then moving=""; fi
        if [ "$moved" != 0 ]; then
            moving=""
            rm -rf -- "$venv"
            if [ -n "$old" ]; then
                mv -- "$old" "$venv"
                old=""
                unit_left
                fail "the store's move failed (its words are above): the code before is put back in $venv; it opens the store once that is mended, or restored from the backup taken before; nothing else was written; $left"
            fi
            fail "the store's move failed (its words are above): there was no code before to put back, so this number's is taken away from $venv; no unit is written"
        fi
    fi
    if [ -n "$old" ]; then rm -rf -- "$old"; old=""; fi

    if [ ! -e "$state" ]; then
        mark_add "wrote /var/lib/raqib2"
        mkdir -p "$r/var/lib"
        mkdir -m 700 -- "$state"
        if [ -n "$real" ]; then
            system chown raqib2:raqib2 "$state"
            say "the state: $state (0700, raqib2's)"
        else
            say "the state: $state (0700; given to raqib2 by an install at the real root alone)"
        fi
    else
        say "the state: $state, kept as it is"
    fi

    mark_add "wrote /etc/raqib2/server.env"
    (
        umask 077
        printf '%s\n' "$MARK server: written by install-server.sh, removed by uninstall.sh server." \
            "# Read by systemd (as root) for raqib2-server.service. Root's alone (0600): a database URL can hold a" \
            "# password; the URL stands on no command line." \
            "RAQIB2_DB=$db" > "$envfile.new"
    )
    chmod 600 "$envfile.new"
    mv -f -- "$envfile.new" "$envfile"
    say "the environment file: $envfile (0600, root's alone)"

    args="--listen $listen"
    # ADR-0007 A-2: the endpoint's bundle and its digest in a folder of root's own, outside the console's state:
    # read by the service, written by root alone, made under a new name and then put in its place.
    agent_tar=""
    for file in "$b/endpoint/"*.tar; do
        if [ -f "$file" ]; then agent_tar=$file; fi
    done
    # ADR-0010 F-3: the Windows endpoint's bundle of the same number, where the server's carries it, beside it
    win_zip=""
    for file in "$b/endpoint/"*.zip; do
        if [ -f "$file" ] || [ -L "$file" ]; then
            [ -z "$win_zip" ] || refuse "the server's bundle carries more than one Windows endpoint's bundle under endpoint/: $win_zip and $file"
            win_zip=$file
        fi
    done
    if [ -n "$win_zip" ]; then
        [ -n "$agent_tar" ] || refuse "the server's bundle carries a Windows endpoint's bundle and no Linux one's"
        zip_name=${win_zip##*/}
        [ "$zip_name" = "raqib2-$version-windows-agent-x64.zip" ] || refuse "the Windows endpoint's bundle the server's carries, $zip_name, is not of its number $version"
        read -r zip_sum _rest < "$win_zip.sha256" || refuse "the Windows endpoint's bundle carries no digest beside it"
        [ "$(sha256sum -- "$win_zip" | cut -d ' ' -f 1)" = "$zip_sum" ] || refuse "the Windows endpoint's bundle does not match its digest"
    fi
    if [ -n "$agent_tar" ]; then
        tar_name=${agent_tar##*/}
        [ "$tar_name" = "raqib2-$version-linux-agent.tar" ] || refuse "the endpoint's bundle the server's carries, $tar_name, is not of its number $version"
        read -r tar_sum _rest < "$agent_tar.sha256" || refuse "the endpoint's bundle carries no digest beside it"
        [ "$(sha256sum -- "$agent_tar" | cut -d ' ' -f 1)" = "$tar_sum" ] || refuse "the endpoint's bundle does not match its digest"
        mark_add "wrote /opt/raqib2/bundles"
        new=$(mktemp -d "$r/opt/raqib2/.bundles.new.XXXXXX")
        cp -- "$agent_tar" "$agent_tar.sha256" "$new/"
        chmod 644 "$new/$tar_name" "$new/$tar_name.sha256"
        if [ -n "$win_zip" ]; then
            cp -- "$win_zip" "$win_zip.sha256" "$new/"
            chmod 644 "$new/$zip_name" "$new/$zip_name.sha256"
        fi
        chmod 755 "$new"
        if [ -e "$bundles" ]; then rm -rf -- "$bundles"; fi
        mv -- "$new" "$bundles"
        new=""
        args="$args --bundles /opt/raqib2/bundles"
        if [ -n "$real" ]; then
            say "the endpoint's bundle of this number: placed in $bundles (root's, 0755, its files 0644: the console reads them, root alone writes them; SHA-256 $tar_sum)"
        else
            say "the endpoint's bundle of this number: placed in $bundles (0755, its files 0644; the runner's here, root's at the real root; SHA-256 $tar_sum)"
        fi
        if [ -n "$win_zip" ]; then
            say "the Windows endpoint's bundle of this number: placed beside it in $bundles (0644; SHA-256 $zip_sum): the console's Enrolment page offers Windows"
        else
            say "this server's bundle carries no Windows endpoint's bundle: Windows cannot be added from this console (tools/build.sh --windows-bundle FILE carries one)"
        fi
    else
        say "this server's bundle carries no endpoint's bundle: the console's Enrolment page says what to give it"
    fi
    if [ "$tls" = new ]; then
        mark_add "wrote /etc/raqib2/server.crt"
        mark_add "wrote /etc/raqib2/server.key"
        cp -- "$cert" "$etc/server.crt.new"
        chmod 644 "$etc/server.crt.new"
        mv -f -- "$etc/server.crt.new" "$etc/server.crt"
        (umask 077; cp -- "$key" "$etc/server.key.new")
        chmod 640 "$etc/server.key.new"
        if [ -n "$real" ]; then system chown root:raqib2 "$etc/server.key.new"; fi
        mv -f -- "$etc/server.key.new" "$etc/server.key"
        say "the certificate and its key: copied to $etc (the key 0640, root:raqib2, the service reads it)"
    elif [ "$tls" = self ]; then
        mark_add "wrote /etc/raqib2/server.crt"
        mark_add "wrote /etc/raqib2/server.key"
        printf '%s\n' "[req]" "distinguished_name = dn" "prompt = no" "[dn]" "CN = $cn" "[ext]" \
            "basicConstraints = critical,CA:FALSE" "keyUsage = critical,digitalSignature" \
            "extendedKeyUsage = serverAuth" "subjectAltName = $san" "subjectKeyIdentifier = hash" \
            "authorityKeyIdentifier = keyid:always" > "$work/certificate.cnf"
        rm -f -- "$etc/server.key.new" "$etc/server.crt.new"
        keynew="$etc/server.key.new"
        (umask 077; clean "$ossl" req -x509 -new -newkey ec -pkeyopt ec_paramgen_curve:prime256v1 -nodes -sha256 \
            -days 3650 -config "$work/certificate.cnf" -extensions ext -keyout "$etc/server.key.new" \
            -out "$etc/server.crt.new" > "$work/openssl.said" 2>&1) \
            || fail "the system's openssl did not make the certificate: $(tr '\n' ' ' < "$work/openssl.said")"
        chmod 600 "$etc/server.key.new"
        chmod 644 "$etc/server.crt.new"
        if [ -n "$real" ]; then system chown raqib2:raqib2 "$etc/server.key.new"; fi
        mv -f -- "$etc/server.key.new" "$etc/server.key"
        mv -f -- "$etc/server.crt.new" "$etc/server.crt"
        keynew=""
        if [ -n "$real" ]; then
            say "a key and a certificate are made by the system's openssl for $self_signed, for ten years: the key $etc/server.key (0600, raqib2's)"
        else
            say "a key and a certificate are made by the system's openssl for $self_signed, for ten years: the key $etc/server.key (0600; given to raqib2 by an install at the real root alone)"
        fi
    elif [ "$tls" = kept-self ]; then
        say "the certificate made here for $self_signed: kept as it was, in $etc (the endpoints given it reach the console still)"
    elif [ "$tls" = kept ]; then
        say "the certificate and its key: kept as they were, in $etc"
    fi
    if [ -n "$tls" ]; then args="$args --cert /etc/raqib2/server.crt --key /etc/raqib2/server.key"; fi
    if [ -n "$origin" ]; then args="$args --origin $origin"; fi

    # ADR-0008 A-5 and B-1: the server's own key that seals second factors, apart from the state and the database:
    # /etc/raqib2/factor.key (0600, the service's user's alone), so that a copy of the state's folder holds no key
    # beside what it seals. Made once - a run again keeps it; one an older install made in the state is moved here.
    key="$etc/factor.key"
    key_left=""   # C-6: the state's copy of the key, removed at the end, once the unit names the one in /etc/raqib2
    if [ -e "$key" ]; then
        say "the server's key that seals second factors: /etc/raqib2/factor.key, checked and kept as it is"
        if [ -e "$state/factor.key" ]; then key_left="$state/factor.key"; fi   # the same key: judged above
    elif [ -e "$state/factor.key" ]; then
        cp -- "$state/factor.key" "$key.new" && chmod 600 "$key.new" && mv -f -- "$key.new" "$key" \
            || fail "the server's key could not be copied from $state/factor.key to $key; the state's copy is as it was"
        if [ -n "$real" ]; then system chown raqib2:raqib2 "$key"; fi
        mark_add "wrote /etc/raqib2/factor.key"
        key_left="$state/factor.key"
        say "copied: the server's key that seals second factors, from the state to /etc/raqib2/factor.key - the second factors sealed under it are read as before; the state's copy is removed at the end"
    else
        clean "$venv/bin/python" -I -m raqib2.cli server factor-key --make "$key" \
            || fail "raqib2 server factor-key did not make the key (its words are above); no unit is written"
        if [ -n "$real" ]; then system chown raqib2:raqib2 "$key"; fi
        mark_add "wrote /etc/raqib2/factor.key"
    fi
    say "the server's key that seals second factors: /etc/raqib2/factor.key (0600, the service's alone) - in no copy of the store nor of the state: keep it with the organisation's backups of the database"
    args="$args --factor-key /etc/raqib2/factor.key"
    # ADR-0023 (ruled A, D): the installation's key folder, beside the factor key and never under the state - each
    # customer's own key and the sign-in counts' key are made there by the console at their first need
    if [ ! -d "$etc/keys" ]; then
        if [ -e "$etc/keys" ] || [ -L "$etc/keys" ]; then refuse "$etc/keys is there and is not a folder: not touched"; fi
        mkdir -m 700 -- "$etc/keys"
        mark_add "wrote /etc/raqib2/keys"
    fi
    if [ -n "$real" ]; then system chown raqib2:raqib2 "$etc/keys"; fi
    chmod 700 "$etc/keys"
    say "the installation's key folder: /etc/raqib2/keys (0700, the service's alone) - each customer's own key, made at its first sealing, and the sign-in counts' key: keep it with the factor key and the organisation's backups, never with a customer's store"
    say "a customer is removed at this machine alone, by the service's user, as this installer runs its own commands: raqib2 server store-detach, store-export (its whole store handed over, with a manifest), store-attach, store-destroy (deleted, not sanitised: the device's blocks and every backup made before still hold it; the product issues no certificate) and customer-key (ADR-0023 decisions 7 and 8); a detached customer's store is moved forward by an upgrade with the others, and a destroyed one's row keeps its day alone"
    args="$args --keys /etc/raqib2/keys"
    # ADR-0013 decisions 4, 7: the state, in which the console keeps the installation's settings made on its page;
    # and its unit starts it again when it ends itself, as the page offers
    args="$args --state /var/lib/raqib2 --unit-restarts"
    say "the store: raqib2 server init, by the service's own user, where the store is not yet made (a store made already - of this number's form, moved above where it was older - keeps the suffix and the provider it was made with, and init says so)"
    if [ -n "$stores_file" ]; then init_args="$init_args --stores-file -"; fi   # A-17: after the URL, on the input
    if [ -n "$real" ]; then
        { printf '%s\n' "$db"; if [ -n "$stores_file" ]; then cat -- "$stores_file"; fi; } | (umask 077; system runuser -u raqib2 -- env -i PATH="$SAFE_PATH" LANG=C.UTF-8 \
            "$venv/bin/python" -I -m raqib2.cli server init --unless-made --db-file - --organisation="$organisation" $init_args) \
            || fail "raqib2 server init did not make the store (its words are above); no unit is written"
    else
        { printf '%s\n' "$db_here"; if [ -n "$stores_file" ]; then cat -- "$stores_file"; fi; } | (umask 077; clean "$venv/bin/python" -I -m raqib2.cli server init --unless-made \
            --db-file - --organisation="$organisation" $init_args) \
            || fail "raqib2 server init did not make the store (its words are above); no unit is written"
    fi

    mark_add "wrote /etc/systemd/system/raqib2-server.service"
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
# The database's URL, from a file root's alone that systemd reads; it stands on no command line.
EnvironmentFile=/etc/raqib2/server.env
ExecStart=/opt/raqib2/server/bin/python -I -m raqib2.cli server run $args
WorkingDirectory=/var/lib/raqib2
Restart=on-failure
RestartSec=5
# ADR-0013 decision 7: the console ends itself with 75, asked on its page, for this unit to start it again: an end
# asked, not a failure, and started again whatever Restart= says. A console of an earlier unit, with no such line, is
# started again by Restart=on-failure all the same.
SuccessExitStatus=75
RestartForceExitStatus=75
UMask=0077
# ADR-0023 A-4: the open files of a console that holds each customer's store apart (ten connections each)
LimitNOFILE=4096
# Hardened: no new privileges, the system read-only to it but its state, a private temporary folder. Its state is
# where it keeps the installation's settings made on its page (ADR-0013), in a closed folder of its own.
NoNewPrivileges=yes
ProtectSystem=strict
ReadWritePaths=/var/lib/raqib2 /etc/raqib2/keys
ProtectHome=yes
PrivateTmp=yes
PrivateDevices=yes
ProtectKernelTunables=yes
ProtectKernelModules=yes
ProtectKernelLogs=yes
ProtectControlGroups=yes
ProtectClock=yes
ProtectHostname=yes
ProtectProc=invisible
LockPersonality=yes
RestrictRealtime=yes
RestrictSUIDSGID=yes
RestrictNamespaces=yes
RestrictAddressFamilies=AF_UNIX AF_INET AF_INET6
SystemCallArchitectures=native
# CAP_NET_BIND_SERVICE alone: to listen on a port below 1024 where --listen names one; nothing else.
CapabilityBoundingSet=CAP_NET_BIND_SERVICE
AmbientCapabilities=CAP_NET_BIND_SERVICE

[Install]
WantedBy=multi-user.target
EOF
    chmod 644 "$unit.new"
    mv -f -- "$unit.new" "$unit"
    if [ -n "$key_left" ]; then   # C-6: last, once the unit names the key in /etc/raqib2 - the same key, checked
        rm -f -- "$key_left"
        say "removed: the state's copy of the server's key ($key_left), the same as /etc/raqib2/factor.key"
    fi
    say "the unit: $unit (0644)"

    grep -v '^config ' "$markfile" > "$markfile.new" || true
    printf '%s\n' "config listen $listen" >> "$markfile.new"
    if [ -n "$origin" ]; then printf '%s\n' "config origin $origin" >> "$markfile.new"; fi
    if [ -n "$tls" ]; then printf '%s\n' "config tls yes" >> "$markfile.new"; fi
    if [ -n "$made_for" ]; then printf '%s\n' "config self-signed $made_for" >> "$markfile.new"; fi
    chmod 644 "$markfile.new"
    mv -f -- "$markfile.new" "$markfile"
    # ADR-0013 decision 8: settings made on the console rule over these arguments; the shell's way back is named
    if [ -e "$state/console/settings.json" ] || [ -L "$state/console/settings.json" ]; then
        say "the console's own settings, made on its page, are kept in $state/console: at each start they rule over the address, the certificate and the origin this unit gives it; to make the unit's rule again, as root: $venv/bin/python -I -m raqib2.cli server forget --state /var/lib/raqib2, then start raqib2-server.service again"
    fi
    if [ -n "$changes" ]; then
        printf '%s\n' "${changes#|}" | tr '|' '\n' | while IFS= read -r change; do say "changed: $change"; done
    elif [ -n "$was_listen" ]; then
        say "run again: what was configured is kept as it was (the database, the address, the certificate, the origin)"
    fi

    if [ -n "$no_systemd" ]; then
        say "stopped before systemd (--no-systemd): the unit is written; it is not loaded, enabled or started"
    else
        system systemctl daemon-reload
        system systemctl enable raqib2-server.service
        # restart, not start: a run again replaces the virtual environment, and what runs must be it.
        system systemctl restart raqib2-server.service
        restarted=1   # ADR-0019 A-10 (G-7): started again; an end from here says nothing of a stop for the move
        system systemctl is-active --quiet raqib2-server.service \
            || fail "raqib2-server.service is not active: journalctl -u raqib2-server.service says why"
        say "raqib2-server.service is enabled and active"
    fi
    if [ -e "$state/console/settings.json" ] || [ -L "$state/console/settings.json" ]; then
        # ADR-0013 A-8: the console's own settings rule over this unit's: its address and its certificate are theirs
        say "the console: its address and its certificate are the ones set on its own page (Installation), which rule over what this unit gives it, and its log says them at each start; give each endpoint the trust that page says, not this unit's certificate"
    elif [ -n "$origin" ]; then
        say "the console: $origin (the organisation's proxy, in front of http://$listen/ on this machine)"
    elif [ -n "$made_for" ]; then
        port=${listen##*:}
        case "$cn" in *:*) url_host="[$cn]" ;; *) url_host=$cn ;; esac
        print=""
        if [ -n "$ossl" ]; then
            print=$(clean "$ossl" x509 -in "$etc/server.crt" -noout -fingerprint -sha256 2>/dev/null | sed -n 's/^[^=]*=//p') || print=""
        fi
        case "$listen" in
            0.0.0.0:*) say "the console: https://$url_host:$port/ - it now answers on every IPv4 address of this machine, port $port, to whatever can reach it: a firewall is the organisation's. The names and addresses its certificate holds ($made_for) bind only an endpoint or a browser that checks them; they keep no one out" ;;
            *) say "the console: https://$url_host:$port/ - it answers on $listen, to whatever can reach that address: a firewall is the organisation's. The names and addresses its certificate holds ($made_for) bind only an endpoint or a browser that checks them; they keep no one out" ;;
        esac
        say "its certificate: $etc/server.crt (made here, self-signed, for ten years; SHA-256 ${print:-not read}). Copy it to each endpoint, check its fingerprint there (openssl x509 -in FILE -noout -fingerprint -sha256), and give it by --ca: sudo sh install-agent.sh --server https://$url_host:$port --ca FILE --token-file FILE"
        say "a self-signed certificate is for an organisation with no certificates of its own: a certificate of the organisation's own authority is the better way (--cert FILE --key FILE); a browser warns of this one until it is trusted there"
    elif [ -n "$tls" ]; then
        say "the console: https://$listen/ (a browser reaches it by a name its certificate holds)"
    else
        say "the console: http://$listen/ on this machine alone (no certificate was given; an ssh tunnel reaches it)"
    fi
}

main "$@"; exit "$?"
