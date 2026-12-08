#!/bin/sh
# install-agent.sh - install Raqib 2's agent on a Linux endpoint by one command, as root (ADR-0005 decision 5,
# Amendment A).
#
#   sudo sh install-agent.sh --server URL (--token-file FILE | --later) [--ca FILE | --system-store] [--name NAME]
#                            [--no-autostart]
#
# The start at sign-in (ADR-0015 C-3): one desktop entry in the system's own autostart folder,
# /etc/xdg/autostart/raqib2-status.desktop (root's, written by no other), starts `raqib2 status --keep` as each person
# who signs in to a desktop that reads that folder; uninstall.sh agent takes it away. A person can end the command, and
# nothing brings it back before their next sign-in. --no-autostart leaves it out (and removes one an earlier install of
# ours wrote). An entry of that name that is not ours, or an autostart folder that is not root's alone to write, never
# stops the watch's install: the entry is left out, said in a line of its own (ADR-0015 D-4). There is no icon on
# Linux in this number: no one way serves the desktops.
#
# --system-store (ADR-0007 A-3): the console is verified by this machine's own store alone; a certificate an earlier
# install kept (/etc/raqib2/agent-ca.pem) is removed, and the enrolment kept is moved to that store.
#                            [--root DIR --no-systemd]
#
# Run from the endpoint's bundle, raqib2-<version>-linux-agent/ (pure wheels, any Python from 3.11). Its first
# acts: a fixed PATH, and / as its place. It copies the bundle into a new folder only root can reach, checks the
# copy against its SHA256SUMS - every file, in folders and hidden too, and any file not listed is refused - and
# installs from that copy alone. The Python is the system's own, /usr/bin/python3 (3.11 or later), refused where
# it or a folder above it is not root's or can be written by others; every call of it is isolated and with a
# clean environment. It makes a virtual environment /opt/raqib2/agent from the bundle's wheels alone (raqib2 and
# the engine its bundle carried, built from engine/; made under a new name, marked, then put in its place); the agent's home
# /var/lib/raqib2-agent (0700), the engine's home inside it; enrols with the token in FILE where one is given (it
# stands on no command line), or else installs the service to wait unenrolled, which `raqib2 agent status`
# says; the unit raqib2-agent.service, hardened as far as the engine's reading allows and said in the unit where
# it is not; and enables and restarts it.
#
# The service runs as root: the engine must see every user's processes (ADR-0005 decision 2). It keeps two
# capabilities, said for what they truly give: CAP_DAC_READ_SEARCH lets it read every file on the system;
# CAP_SYS_PTRACE lets it reach other processes. /proc is read-only to it. It watches and says; it stops nothing
# but its own child, the engine's watch.
#
# Run again, it keeps what was configured (the enrolment, with --later, sent to another --server where one is
# given, its credential kept; the certificates of --ca) unless it is given anew, and says each change. What it
# wrote is named in /etc/raqib2/install-agent, where only root writes; uninstall.sh removes that alone.
#
# --root DIR writes everything under DIR instead of / (a test), with --no-systemd, the word that stops it before
# systemd; the word is refused at the real root. Under such a root the system's /usr/bin/python3 and /usr/bin/id
# are DIR's own. It stops at its first fault.
set -eu
PATH=/usr/sbin:/usr/bin:/sbin:/bin
export PATH
umask 022
here=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd -P)
cd /

me="raqib2 install-agent"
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
# unlinked FILE: no part of the path of FILE's folder is a link - the folder, resolved, is the folder as written
# (ADR-0017 A-8, G-6: an entry of ours is removed by its name, and never through a link at any part of its path)
unlinked() { [ "$(readlink -f -- "$(dirname -- "$1")" 2>/dev/null)" = "$(dirname -- "$1")" ]; }
mark_add() { grep -qxF -- "$1" "$markfile" 2>/dev/null || printf '%s\n' "$1" >> "$markfile"; }
mark_drop() { grep -vxF -- "$1" "$markfile" > "$markfile.new" || true; chmod 644 "$markfile.new"; mv -f -- "$markfile.new" "$markfile"; }

main() {
    server="" token_file="" later="" ca="" name="" root="/" no_systemd="" system_store="" no_autostart=""
    while [ "$#" -gt 0 ]; do
        case "$1" in
            --server) value "$@"; server=$2; shift 2 ;;
            --token-file) value "$@"; token_file=$2; shift 2 ;;
            --later) later=1; shift ;;
            --ca) value "$@"; ca=$2; shift 2 ;;
            --system-store) system_store=1; shift ;;
            --name) value "$@"; name=$2; shift 2 ;;
            --root) value "$@"; root=$2; shift 2 ;;
            --no-systemd) no_systemd=1; shift ;;
            --no-autostart) no_autostart=1; shift ;;
            -h|--help) sed -n '2,43p' "$here/install-agent.sh"; exit 0 ;;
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
    [ "$who" = 0 ] || refuse "run it as root (sudo sh install-agent.sh ...): it asks for no elevation itself"

    if [ -n "$token_file" ] && [ -n "$later" ]; then refuse "--token-file or --later, not both"; fi
    if [ -z "$token_file" ] && [ -z "$later" ]; then
        refuse "--token-file FILE (the enrolment token an administrator made, in a file), or --later to enrol later"
    fi
    if [ -n "$token_file" ]; then
        [ -n "$server" ] || refuse "--server URL: the console's https address is needed to enrol"
        [ -f "$token_file" ] || refuse "--token-file: no file at $token_file"
    fi
    if [ -n "$server" ]; then
        case "$server" in
            https://?*|http://127.*|'http://[::1]'*) ;;
            *) refuse "--server: the console's https address (plain http for a loopback address alone)" ;;
        esac
        case "$server" in *[!]A-Za-z0-9.:/[-]*) refuse "--server: scheme and host alone, as https://console.example" ;; esac
    fi
    if [ -n "$ca" ]; then [ -f "$ca" ] || refuse "--ca: no file at $ca"; fi
    if [ -n "$ca" ] && [ -n "$system_store" ]; then refuse "--ca FILE or --system-store, not both"; fi
    if [ -n "$name" ]; then
        case "$name" in *[!A-Za-z0-9._-]*) refuse "--name: letters, digits and ._- alone" ;; esac
    fi

    # The bundle, copied where only root reaches, checked there, and used from there alone.
    mkdir -p "$r/var/tmp"
    work=$(mktemp -d "$r/var/tmp/raqib2-install.XXXXXX")
    new=""
    trap 'rm -rf -- "$work"; if [ -n "$new" ]; then rm -rf -- "$new"; fi' EXIT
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
    [ "$role" = agent ] || refuse "this is not the endpoint's bundle (its TARGET says $role): a server's bundle is installed by install-server.sh"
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
    if [ "$want_minor" != any ] && [ "$want_minor $want_machine" != "$major.$minor $machine" ]; then
        refuse "this bundle's wheels are for Python $want_minor on $want_machine; this system's python3 is $major.$minor on $machine: the endpoint's bundle is raqib2-$version-linux-agent"
    fi
    set --
    while IFS= read -r wheel; do
        [ -n "$wheel" ] || continue
        case "$wheel" in */*|*[!A-Za-z0-9._+-]*|.*) refuse "the bundle's WHEELS names $wheel, which is not a plain name of a wheel" ;; esac
        case "$wheel" in *.whl) ;; *) refuse "the bundle's WHEELS names $wheel, which is not a wheel" ;; esac
        awk -v n="wheels/$wheel" '$2 == n { found = 1 } END { exit found ? 0 : 1 }' "$b/SHA256SUMS" \
            || refuse "the bundle's WHEELS names $wheel, which its SHA256SUMS does not list"
        set -- "$@" "$b/wheels/$wheel"
    done < "$b/WHEELS"
    [ "$#" -gt 0 ] || refuse "the bundle's WHEELS names no wheel"

    venv="$r/opt/raqib2/agent"
    home="$r/var/lib/raqib2-agent"
    etc="$r/etc/raqib2"
    unit="$r/etc/systemd/system/raqib2-agent.service"
    markfile="$etc/install-agent"
    if [ -e "$markfile" ]; then
        judged "$markfile" || refuse "$markfile, the mark of what an install of ours wrote: $why"
    fi
    if [ -e "$venv" ] && ! listed /opt/raqib2/agent; then refuse "$venv is there and is not an install of ours: not touched"; fi
    if [ -e "$home" ] && ! listed /var/lib/raqib2-agent; then refuse "$home is there and was not made by an install of ours: not touched"; fi
    if [ -n "$token_file" ] && [ -e "$home/state.json" ]; then
        refuse "this endpoint's agent has a state in $home already: install with --later to keep its enrolment, or remove it first (uninstall.sh agent --purge)"
    fi
    if [ -n "$later" ] && [ ! -e "$home/state.json" ] && [ -z "$server" ]; then
        refuse "--server URL: the console's https address is needed (it is said in the way to enrol later)"
    fi
    if [ -e "$unit" ]; then
        first=""
        IFS= read -r first < "$unit" || true
        case "$first" in "$MARK"*) ;; *) refuse "$unit is there and is not ours (its first line is not our mark): not touched" ;; esac
        listed /etc/systemd/system/raqib2-agent.service || refuse "$unit is not named in $markfile: not touched"
    fi
    if [ -n "$ca" ] && [ -e "$etc/agent-ca.pem" ] && ! listed /etc/raqib2/agent-ca.pem; then
        refuse "$etc/agent-ca.pem is there and was not written by an install of ours: not touched"
    fi
    # ADR-0015 C-3: the start at sign-in - an entry of ours alone, in a folder of root's that no other can write.
    # D-4: what stands in its way leaves the entry out, said; it never stops the watch's install.
    autostart="$r/etc/xdg/autostart"
    entry="$autostart/raqib2-status.desktop"
    entry_ours=""
    if [ -f "$entry" ] && [ ! -L "$entry" ] && listed /etc/xdg/autostart/raqib2-status.desktop; then
        first=""
        IFS= read -r first < "$entry" || true
        case "$first" in "$MARK"*) entry_ours=1 ;; esac
    fi
    left_out=""
    if [ -z "$no_autostart" ]; then
        if { [ -e "$entry" ] || [ -L "$entry" ]; } && [ -z "$entry_ours" ]; then
            left_out="$entry is there and is not ours (not a file whose first line is our mark, named in $markfile): it is not touched"
        elif [ -e "$autostart" ] && ! judged "$autostart"; then
            left_out="the system's autostart folder, $autostart: $why"
        fi
    fi

    # The writing.
    mkdir -p "$etc"
    chmod 755 "$etc"
    if [ ! -f "$markfile" ]; then
        printf '%s\n' "$MARK agent: what install-agent.sh wrote, read by uninstall.sh agent. Root's alone." > "$markfile"
        chmod 644 "$markfile"
    fi
    mkdir -p "$r/opt/raqib2"
    chmod 755 "$r/opt/raqib2"
    mark_add "wrote /opt/raqib2/agent"
    new=$(mktemp -d "$r/opt/raqib2/.agent.new.XXXXXX")
    printf '%s\n' "$MARK agent: being made by install-agent.sh" > "$new/raqib2-install"
    clean "$py" -I -m venv "$new" || fail "the system's Python could not make a virtual environment (on Debian and Ubuntu that is the package python3-venv)"
    clean PIP_CONFIG_FILE=/dev/null PIP_NO_INPUT=1 PIP_DISABLE_PIP_VERSION_CHECK=1 \
        "$new/bin/python" -I -m pip install --no-index --no-deps --only-binary=:all: --no-cache-dir --quiet "$@" \
        || fail "the bundle's wheels could not be installed (pip's words are above)"
    printf '%s\n' "$MARK agent: made by install-agent.sh, from the bundle's wheels alone" > "$new/raqib2-install"
    chmod 755 "$new"
    if [ -e "$venv" ]; then rm -rf -- "$venv"; fi
    mv -- "$new" "$venv"
    new=""
    say "installed from the bundle alone, with no network: $(clean "$venv/bin/python" -I -m raqib2.cli --version) in $venv"

    if [ ! -e "$home" ]; then mark_add "wrote /var/lib/raqib2-agent"; fi
    mkdir -p "$home/engine"
    chmod 700 "$home" "$home/engine"
    say "the agent's home: $home (0700, root's), the engine's home inside it: $home/engine"

    ca_args=""
    if [ -n "$ca" ]; then
        mark_add "wrote /etc/raqib2/agent-ca.pem"
        cp -- "$ca" "$etc/agent-ca.pem.new"
        chmod 644 "$etc/agent-ca.pem.new"
        mv -f -- "$etc/agent-ca.pem.new" "$etc/agent-ca.pem"
        say "the certificates the console's is verified by: copied to $etc/agent-ca.pem"
    elif [ -n "$system_store" ]; then
        if listed /etc/raqib2/agent-ca.pem && [ -f "$etc/agent-ca.pem" ]; then
            rm -f -- "$etc/agent-ca.pem"
            say "the certificate an earlier install kept, $etc/agent-ca.pem, is removed: the console is verified by this machine's own store alone"
        else
            say "the console is verified by this machine's own store alone"
        fi
    elif listed /etc/raqib2/agent-ca.pem && [ -f "$etc/agent-ca.pem" ]; then
        say "the certificates the console's is verified by: kept as they were, in $etc/agent-ca.pem"
    fi
    if [ -f "$etc/agent-ca.pem" ] && listed /etc/raqib2/agent-ca.pem; then ca_args=" --ca /etc/raqib2/agent-ca.pem"; fi

    if [ -n "$later" ] && [ -n "$server" ] && [ -e "$home/state.json" ]; then   # C-7: it follows its console
        set -- --home "$home" --server "$server"
        if [ -n "$ca_args" ]; then set -- "$@" --ca "$etc/agent-ca.pem"; fi
        say "run again with --later and --server $server: the enrolment in $home is kept, its credential with it, and it is to send to $server"
        (
            umask 077
            clean "$venv/bin/python" -I -m raqib2.cli agent server "$@"
        ) || fail "the enrolment could not be moved to $server (its words are above)"
    elif [ -n "$token_file" ]; then
        set -- --home "$home" --server "$server" --token-file "$token_file" --events "$home/engine/.raqib/host/events.jsonl"
        if [ -n "$name" ]; then set -- "$@" --name="$name"; fi
        if [ -n "$ca_args" ]; then set -- "$@" --ca "$etc/agent-ca.pem"; fi
        (
            umask 077
            clean "$venv/bin/python" -I -m raqib2.cli agent enrol "$@"
        ) || fail "the enrolment did not succeed (its words are above); nothing is started: run this again with a new token, or with --later"
    elif [ -e "$home/state.json" ]; then
        say "run again with --later: the enrolment in $home is kept as it was"
    else
        say "not enrolled: the service is installed to run the engine's watch and wait; \`raqib2 agent status\` says so. To enrol it, as root:"
        say "  /opt/raqib2/agent/bin/python -I -m raqib2.cli agent enrol --home /var/lib/raqib2-agent --server $server --token-file FILE --events /var/lib/raqib2-agent/engine/.raqib/host/events.jsonl$ca_args"
    fi

    mark_add "wrote /etc/systemd/system/raqib2-agent.service"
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
# ADR-0015 decision 4: the folder of root's own the service makes its listening end in, for a person's status
# app; the system makes it at each start and takes it away at each stop. Not measured on a real machine yet.
RuntimeDirectory=raqib2
RuntimeDirectoryMode=0755
# /proc is read-only to the service: it reads every process's entries there and writes none.
ReadOnlyPaths=/proc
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
# ptrace(2) and the calls that write another process's memory are outside @system-service.
SystemCallFilter=@system-service
# No ProtectProc= and no ProcSubset=pid: the engine reads /proc of every process, and /proc/net.
# Two capabilities are kept, said for what they truly give: CAP_DAC_READ_SEARCH lets this service read every file
# and folder on the system, whatever its mode; CAP_SYS_PTRACE lets it reach other processes (their /proc entries,
# their memory to read). Not measured: whether the engine's reader of the kernel's process events works under
# this set, which keeps no CAP_NET_ADMIN; it is the first thing read on a real machine.
CapabilityBoundingSet=CAP_SYS_PTRACE CAP_DAC_READ_SEARCH
# AF_INET and AF_INET6: the sender's, to the console; AF_NETLINK: the engine's reading of sockets and events.
RestrictAddressFamilies=AF_UNIX AF_INET AF_INET6 AF_NETLINK

[Install]
WantedBy=multi-user.target
EOF
    chmod 644 "$unit.new"
    mv -f -- "$unit.new" "$unit"
    say "the unit: $unit (0644)"

    status_cmd="/opt/raqib2/agent/bin/python -I -m raqib2.cli status --keep"
    if [ -n "$no_autostart" ]; then
        kept=""
        if [ -n "$entry_ours" ]; then
            if ! unlinked "$entry"; then
                kept=1
                say "the start at sign-in: the entry an earlier install of ours wrote, $entry, is NOT removed: a part of its path is a link, and an entry of ours is removed by its name alone, never through a link; it still starts \`raqib2 status --keep\` at sign-in, and stays named in $markfile"
            elif rm -f -- "$entry"; then
                say "the start at sign-in: the entry an earlier install of ours wrote, $entry, is removed (--no-autostart)"
            else
                kept=1
                say "the start at sign-in: the entry an earlier install of ours wrote, $entry, could NOT be removed (its removal failed, said above); it still starts \`raqib2 status --keep\` at sign-in, and stays named in $markfile"
            fi
        elif [ -e "$entry" ] || [ -L "$entry" ]; then
            say "the start at sign-in: $entry is there and is not ours: it is left as it is (--no-autostart)"
        fi
        if [ -z "$kept" ] && [ -f "$markfile" ]; then mark_drop "wrote /etc/xdg/autostart/raqib2-status.desktop"; fi
        say "the start at sign-in: left out (--no-autostart): nothing starts \`raqib2 status --keep\` at sign-in; a person may run it: $status_cmd"
    elif [ -n "$left_out" ]; then   # D-4: said in a line of its own; the watch is installed all the same
        # ADR-0016 A-11 (G-1): an entry of ours in a folder others may write is taken away - by its name, never
        # through a link - so that the mark and the disk agree; where its folder is a link it is kept, still named
        kept=""
        if [ -n "$entry_ours" ]; then
            if ! unlinked "$entry"; then   # ADR-0017 A-8 (G-6): every part of its path judged for a link
                kept=1
                say "the start at sign-in: the entry an earlier install of ours wrote, $entry, is NOT taken away: a part of its path is a link, and an entry of ours is removed by its name alone, never through a link; it still starts \`raqib2 status --keep\` at sign-in, and stays named in $markfile"
            elif rm -f -- "$entry"; then   # ADR-0018 A-10 (G-6): the time between judging and removing is said
                say "the start at sign-in: the entry an earlier install of ours wrote, $entry, is taken away: its folder can be written by others than root. Its path was judged for a link a moment before it was removed by its name: a link another made in that moment is not seen, and the removal reaches a file of that one name alone"
            else
                kept=1
                say "the start at sign-in: the entry an earlier install of ours wrote, $entry, could NOT be taken away (its removal failed, said above); it still starts \`raqib2 status --keep\` at sign-in, and stays named in $markfile"
            fi
        fi
        if [ -z "$kept" ] && [ -f "$markfile" ]; then mark_drop "wrote /etc/xdg/autostart/raqib2-status.desktop"; fi
        if [ -n "$kept" ]; then
            say "the start at sign-in is LEFT OUT of this install: $left_out; the watch is installed all the same, and the entry of an earlier install of ours still starts \`raqib2 status --keep\` at sign-in ($status_cmd)"
        else
            say "the start at sign-in is LEFT OUT: $left_out; the watch is installed all the same, and nothing starts \`raqib2 status --keep\` at sign-in (a person may run it: $status_cmd)"
        fi
    else
        mark_add "wrote /etc/xdg/autostart/raqib2-status.desktop"
        if [ ! -d "$autostart" ]; then
            mkdir -p "$autostart"
            chmod 755 "$autostart"
        fi
        cat > "$entry.new" <<EOF
$MARK agent: written by install-agent.sh, removed by uninstall.sh agent. An entry of
# this name whose first line is not this mark is not ours, and no script of ours touches it.
# ADR-0015 C-3: it starts the person's status command at sign-in, as the person, with no right. It changes nothing.
[Desktop Entry]
Type=Application
Name=Raqib 2 status
Comment=What the endpoint's service found on this machine for you (raqib2 status --keep)
Exec=$status_cmd
Terminal=false
EOF
        chmod 644 "$entry.new"
        mv -f -- "$entry.new" "$entry"
        say "the start at sign-in: $entry (0644, root's): it starts \`raqib2 status --keep\` ($status_cmd) as each person who signs in to a desktop that reads the system's autostart folder; a person can end it, and nothing brings it back before their next sign-in; there is no icon on Linux in this number (no one way serves the desktops); --no-autostart leaves it out"
    fi

    if [ -n "$no_systemd" ]; then
        say "stopped before systemd (--no-systemd): the unit is written; it is not loaded, enabled or started"
    else
        system systemctl daemon-reload
        system systemctl enable raqib2-agent.service
        # restart, not start: a run again replaces the virtual environment, and what runs must be it.
        system systemctl restart raqib2-agent.service
        system systemctl is-active --quiet raqib2-agent.service \
            || fail "raqib2-agent.service is not active: journalctl -u raqib2-agent.service says why"
        say "raqib2-agent.service is enabled and active; /opt/raqib2/agent/bin/python -I -m raqib2.cli agent status --home /var/lib/raqib2-agent says its state"
    fi
}

main "$@"; exit "$?"
