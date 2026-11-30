#!/bin/sh
# tools/build.sh - the two bundles of ADR-0005 (decision 3, Amendment A-7):
#   dist/raqib2-<version>-linux-agent/                 the endpoint's: pure wheels, any Python from 3.11
#   dist/raqib2-<version>-linux-server-cp3XY-<machine>/ a server's: for one CPython version and one machine
#
#   PYTHON=python3 tools/build.sh [--python X.Y] [--fetch] [--out DIR] [--wheels DIR]... [--pip-cache DIR]
#                                 [--lock FILE]
#
# PYTHON is the Python the tests ran on (the server's dependencies installed in it; the engine is not, its wheel is built from engine/): what the
# bundles hold is read from it, at the versions installed there. Without --fetch the build reads no network:
# wheels are taken from the folders given and from pip's cache, and where one cannot be had so the build stops
# and names it. --fetch is the one network act of a build, and never of an install: pip download takes from
# the index the wheels a server's bundle needs, by exact version, wheels alone, for CPython X.Y on manylinux
# x86_64; the build then holds each against its line in the lock file (packaging/linux/wheels.lock), refuses
# one that differs, and writes a line for one that has none. The engine is never fetched. The work is
# raqib2/bundle.py's, the standard library alone; nothing is installed.
set -eu

here=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
tree=$(dirname -- "$here")
python=${PYTHON:-python3}

fetch="" target="" out="" cache_given=""
for word in "$@"; do
    case "$word" in
        --fetch) fetch=1 ;;
        --pip-cache) cache_given=1 ;;
    esac
done
set -- "$@" --end-of-words
while [ "$1" != --end-of-words ]; do
    case "$1" in
        --fetch) shift; continue ;;
        --python) [ "$#" -ge 3 ] || { echo "tools/build.sh: refused: --python X.Y" >&2; exit 2; }; target=$2 ;;
        --out) [ "$#" -ge 3 ] || { echo "tools/build.sh: refused: --out DIR" >&2; exit 2; }; out=$2 ;;
    esac
    set -- "$@" "$1"
    shift
done
shift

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
