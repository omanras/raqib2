#!/bin/sh
# tools/build.sh - the two bundles of ADR-0005 (decision 3, Amendment A-7):
#   dist/raqib2-<version>-linux-agent/                 the endpoint's: pure wheels, any Python from 3.11
#   dist/raqib2-<version>-linux-server-cp3XY-<machine>/ a server's: for one CPython version and one machine
#
#   PYTHON=python3 tools/build.sh [--python X.Y] [--fetch] [--out DIR] [--wheels DIR]... [--pip-cache DIR]
#                                 [--lock FILE] [--windows-bundle FILE]
#
# ADR-0010 F-3: --windows-bundle FILE carries the Windows endpoint's bundle of the same number, made first by the road
# below (tools/build.sh --windows, its package by --package DIR or --fetch), whole in the server's bundle beside the
# Linux endpoint's, under endpoint/ with its .sha256, and so in its SHA256SUMS. A server's bundle built without it
# says that it carries none, and so do its install and its console's page: Windows cannot be added from that console.
#
# PYTHON is the Python the tests ran on (the server's dependencies installed in it; the engine is not, its wheel is built from engine/): what the
# bundles hold is read from it, at the versions installed there. Without --fetch the build reads no network:
# wheels are taken from the folders given and from pip's cache, and where one cannot be had so the build stops
# and names it. --fetch is the one network act of a build, and never of an install: pip download takes from
# the index the wheels a server's bundle needs, by exact version, wheels alone, for CPython X.Y on manylinux
# x86_64; the build then holds each against its line in the lock file (packaging/linux/wheels.lock), refuses
# one that differs, and writes a line for one that has none. The engine is never fetched. The work is
# raqib2/bundle.py's, the standard library alone; nothing is installed.
#
#   PYTHON=python3 tools/build.sh --windows [--fetch | --package DIR...] [--out DIR] [--python-lock FILE]
#
# ADR-0010 decision 4, A-1: the Windows endpoint's bundle, dist/raqib2-<version>-windows-agent-x64.zip, made on any
# system. python.org's package for embedding is taken from a folder given, or with --fetch by curl from python.org
# (the address said by raqib2/bundle.py from packaging/windows/python.lock: https alone, following no redirect, its
# one network act); the build refuses a package whose sha256 is not its lock line, and removes what it fetched where
# curl failed or the digest refused it (ADR-0010 B-6). Nothing is installed; the Linux bundles are untouched.
set -eu

here=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
tree=$(dirname -- "$here")
python=${PYTHON:-python3}

fetch="" target="" out="" cache_given="" windows="" python_lock=""
for word in "$@"; do
    case "$word" in
        --fetch) fetch=1 ;;
        --pip-cache) cache_given=1 ;;
        --windows) windows=1 ;;
    esac
done
set -- "$@" --end-of-words
while [ "$1" != --end-of-words ]; do
    case "$1" in
        --fetch) shift; continue ;;
        --python) [ "$#" -ge 3 ] || { echo "tools/build.sh: refused: --python X.Y" >&2; exit 2; }; target=$2 ;;
        --out) [ "$#" -ge 3 ] || { echo "tools/build.sh: refused: --out DIR" >&2; exit 2; }; out=$2 ;;
        --python-lock) [ "$#" -ge 3 ] || { echo "tools/build.sh: refused: --python-lock FILE" >&2; exit 2; }
            python_lock=$2 ;;
    esac
    set -- "$@" "$1"
    shift
done
shift

if [ -n "$windows" ]; then
    if [ -n "$fetch" ]; then
        if [ -n "$python_lock" ]; then
            said=$("$python" -I "$tree/raqib2/bundle.py" --tree "$tree" --windows --address --python-lock "$python_lock")
        else
            said=$("$python" -I "$tree/raqib2/bundle.py" --tree "$tree" --windows --address)
        fi
        name=${said%% *}
        address=${said#* }
        case "$name" in *[!A-Za-z0-9._-]*|'') echo "tools/build.sh: refused: $name" >&2; exit 2 ;; esac
        case "$address" in https://*) ;; *) echo "tools/build.sh: refused: $address" >&2; exit 2 ;; esac
        case "$address" in *[!A-Za-z0-9._/:-]*) echo "tools/build.sh: refused: $address" >&2; exit 2 ;; esac
        dest="${out:-$tree/dist}/.fetched-windows"
        mkdir -p "$dest"
        rm -f "$dest/$name"
        if ! curl --fail --silent --show-error --proto =https --max-time 300 --output "$dest/$name" "$address"; then
            rm -f "$dest/$name"
            echo "tools/build.sh: refused: $name could not be fetched from $address (no redirect is followed)" >&2
            exit 2
        fi
        set -- "$@" --fetched "$dest"
    fi
    exec "$python" -I "$tree/raqib2/bundle.py" --tree "$tree" "$@"
fi

cache=""
if [ -z "$cache_given" ]; then
    cache=$("$python" -m pip cache dir 2>/dev/null) || cache=""
fi
set -- --tree "$tree" "$@"
if [ -n "$cache" ]; then
    set -- "$@" --pip-cache "$cache"
fi

if [ -n "$fetch" ]; then
    if [ -z "$target" ]; then
        target=$("$python" -I -c 'import sys; print("%d.%d" % sys.version_info[:2])')
    fi
    case "$target" in 3.[0-9]|3.[0-9][0-9]) ;; *) echo "tools/build.sh: refused: --python $target: as 3.13" >&2; exit 2 ;; esac
    abi="cp3${target#3.}"
    dest="${out:-$tree/dist}/.fetched-$abi"
    mkdir -p "$dest"
    wanted=$("$python" -I "$tree/raqib2/bundle.py" --tree "$tree" --needed)
    for requirement in $wanted; do
        case "$requirement" in *[!A-Za-z0-9._+=!-]*) echo "tools/build.sh: refused: $requirement" >&2; exit 2 ;; esac
        if ! "$python" -m pip download --quiet --no-deps --only-binary=:all: --python-version "$target" \
            --implementation cp --abi "$abi" --abi abi3 --abi none --platform manylinux_2_28_x86_64 \
            --platform manylinux_2_17_x86_64 --platform manylinux2014_x86_64 \
            --dest "$dest" "$requirement"; then
            echo "tools/build.sh: refused: no wheel of $requirement for CPython $target on manylinux x86_64 could be fetched" >&2
            exit 2
        fi
    done
    set -- "$@" --fetched "$dest"
fi
exec "$python" -I "$tree/raqib2/bundle.py" "$@"
