"""What a test needs that a machine may not have (ADR-0028 decisions 1 to 3), said with its reason where it is
not there.

- A zone by its name: `@needs.zones`. The system's Python holds none on Windows, where no console runs, and no
  dependency is added to give it any: a test of named zones is skipped there, counted, and its reason said. The
  console itself shows UTC on such a machine and says so (ADR-0025 decision 3): tested on every system,
  tests/test_needs.py.
- A file's owner by its number: `@needs.owners`. A POSIX system's alone, and judged on no other (the acts at the
  machine): the test that is another user for a while is skipped where a user has no number.
- Root on Linux: no mark. Such a test is in a file of the gate's list ROOT_ALONE (tools/gate.py, ADR-0014 I-1).
- What only a POSIX system has (its lock of a folder, its sockets of a path): no mark. Such a test is in a file
  of the gate's list LINUX_ALONE (ADR-0005 A-9, ADR-0001 D-6).

The gate takes a skip by these reasons alone, word for word, and only where its own look finds that the machine
lacks the thing (ADR-0028 A-1, tools/gate.py SKIPS): a reason changed here alone, or a new one, is red there."""

import os
import zoneinfo

import pytest

NO_ZONES = "a zone by its name: this machine holds no data of time zones (ADR-0028 decision 2)"
NO_OWNERS = "a file's owner by its number: this system gives a user none (ADR-0028 decision 3)"
ZONES = bool(zoneinfo.available_timezones())
zones = pytest.mark.skipif(not ZONES, reason=NO_ZONES)
owners = pytest.mark.skipif(not hasattr(os, "geteuid"), reason=NO_OWNERS)


def known(name):
    """The zone's name, or UTC's where the machine holds none: for a test that keeps a zone as any other setting
    and holds nothing of the zone itself - on a machine that holds zones it is the name given."""
    return name if ZONES else "UTC"


def zone(name):
    """The zone of a name, or None where the machine holds none - for a name a module of tests holds, whose
    tests that use it are marked `zones`."""
    return zoneinfo.ZoneInfo(name) if ZONES else None
