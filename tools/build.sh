#!/bin/sh
# tools/build.sh - the bundle of ADR-0005 decision 3: dist/raqib2-<version>-linux/, made with no network.
#
#   PYTHON=python3 tools/build.sh [--out DIR] [--wheels DIR]... [--pip-cache DIR]
#
# PYTHON is the Python the tests ran on (the engine and the server's dependencies installed in it): what the
# bundle holds is read from it, at the versions installed there. Wheels are taken from the folders given and
# from pip's cache (asked of pip, which reads no network for it), never fetched; where one cannot be had so,
# the build stops and names it, and leaves no bundle half made. The work is raqib2/bundle.py's, the standard
# library alone.
set -eu

here=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
tree=$(dirname -- "$here")
python=${PYTHON:-python3}

cache=""
given=""
for word in "$@"; do
    if [ "$word" = "--pip-cache" ]; then
        given=1
    fi
done
if [ -z "$given" ]; then
    cache=$("$python" -m pip cache dir 2>/dev/null) || cache=""
fi

if [ -n "$cache" ]; then
    exec "$python" -I "$tree/raqib2/bundle.py" --tree "$tree" --pip-cache "$cache" "$@"
fi
exec "$python" -I "$tree/raqib2/bundle.py" --tree "$tree" "$@"
