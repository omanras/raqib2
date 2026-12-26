#!/usr/bin/env python3
"""The gate of Raqib 2 (ADR-0001 and its Amendment A): it says whether a commit may land.

One Python program, standard library only, the same lines of code on Linux, Windows and macOS. It reads what git
tracks; it installs nothing and calls no network, and the tests it starts write no bytecode. It prints one line
per check, `ok` or `FAIL`, with the file and line of each offence under a FAIL; then the lines of what it does
not see; then `GATE: GREEN` (exit 0) or `GATE: RED` (exit 1). A check that cannot run, or that raises, is that
check failed and never a pass; the other checks still run.

Usage: python tools/gate.py [ROOT] [--part K/N]
ROOT is the tree this file is in, unless another is given. --part K/N (ADR-0028 B-1): the tests' run is the K-th
of N parts of the test files, a fixed share of them by their sorted names, and check (f)'s line says so; the
other checks run whole. Told no part, the gate runs every test file.
"""

from __future__ import annotations

import ast
import functools
import hashlib
import importlib.metadata
import importlib.util
import ipaddress
import os
import re
import site
import subprocess
import sys
import sysconfig
import urllib.parse
import zoneinfo
from collections import Counter, namedtuple

HANDOFF = "HANDOFF.md"
HANDOFF_MAX_LINES = 30
ASCII_FREE = "docs/"
LINK_MODE = "120000"

# The gate's own lists. An exception is never a comment beside the offending line: it is a change of these lists,
# in a commit the Table reviews (ADR-0001, decision 4).
PUBLIC_HOSTS = ("github.com",)
EXAMPLE_DOMAINS = ("example.com", "example.net", "example.org")
RESERVED_SUFFIXES = (".example", ".invalid", ".test", ".localhost")
# The name after a user's folder: decision 4's three, and folders every such system has, no person's (A-9).
# Compared exactly after /home/ and /Users/; without regard to case after the Windows users folder.
PLACEHOLDER_USERS = ("user", "alice", "bob", "Public", "Default", "Shared", "linuxbrew")
MADE_UP_SID = "S-1-5-21-1000000001-1000000002-1000000003-1001"
DOCUMENTATION_NETWORKS = tuple(
    ipaddress.ip_network(net) for net in ("192.0.2.0/24", "198.51.100.0/24", "203.0.113.0/24", "2001:db8::/32")
)
# Addresses allowed beside decision 4's (A-7), each with why. Any other is a change of this list.
WELL_KNOWN_ADDRESSES = {
    "255.255.255.255": "the limited broadcast address",
    "255.0.0.0": "a whole-byte mask",
    "255.255.0.0": "a whole-byte mask",
    "255.255.255.0": "a whole-byte mask",
    "169.254.169.254": "the link-local address cloud machines ask their own settings of (THREAT_MODEL, T-11)",
}
# Tracked files that must not be text (an image), by exact path, each with why (A-3). The list starts empty.
NOT_TEXT_FILES = {}
# A tracked file named as a key store is refused by its name (A-8).
KEY_STORE_SUFFIXES = (".key", ".p12", ".pfx", ".ppk", ".jks", ".keystore")

# What the gate does not see, said before the verdict on every run, one line each (A-10; decision 2).
NOT_SEEN = (
    "a name in plain prose",
    "a name built from parts when a program runs",
    "a user and a host written with no dot, a share's path, an account's name inside a public site's URL",
    "an IPv4 address not written as four numbers, and an IPv6 address of short groups around one double colon",
    "a file not yet added (the gate reads what git tracks: it is run after `git add`)",
    "the engine's files against its base",
)
ENGINE_NOT_CHECKED = (
    "not seen: " + NOT_SEEN[-1] + " - check (e) compares two strings of the tree (the version engine/raqib/__init__.py "
    "says and raqib2/engine.py's) and looks for a distribution or a top-level module raqib in this Python's install "
    "folders: an engine reached by a .pth file or by PYTHONPATH is not seen; whether the engine the service or a "
    "bundle runs is the tree's is not seen; a version is not a digest of code. The digests of engine/BASE.sha256 and "
    "engine/ALLOWED are held by check (c); the engine's files against BASE.sha256 by a test of the tests' run"
)
UNSEEN_LINES = tuple("not seen: " + what for what in NOT_SEEN[:-1]) + (ENGINE_NOT_CHECKED,)
# ADR-0005 A-9: the tests that need a POSIX shell and its signals are collected on Linux alone; ADR-0001 D-6: so are
# the server's tests of a fact of POSIX (a file's mode, the lock of the console's judging folder and that
# folder's mode; ADR-0028 C-2, E-1: the customers' stores', of a mode, a file removed while it is held open and
# its lock, a path under a file, a link's own text), the service's of its road (a socket of a path) and the
# agent's judging of its files by their POSIX owner and modes. Elsewhere the gate says so in a line of its own
# (tests/conftest.py reads LINUX_ALONE).
LINUX_ALONE = ("tests/test_service.py", "tests/test_install_linux.py", "tests/test_bundle.py",
               "tests/test_server_posix.py", "tests/test_stores_posix.py", "tests/test_agent_posix.py",
               "tests/test_installation.py")


def linux_alone_line(system=None):
    """The line of what was not seen where the system is not Linux; None on Linux."""
    system = sys.platform if system is None else system
    if system.startswith("linux"):
        return None
    return ("not seen: the tests that need a POSIX shell and its signals, or a socket of a path (the "
            "service's road to the person), the server's tests of a fact of POSIX (a file's mode, the lock of "
            "the console's judging folder and that folder's mode; of the key folder and the customers' stores, "
            "a mode judged, a file removed while it is held open and its lock, a path under a file, a link's "
            "own text - fifteen tests, moved whole but for one, of which one case of two is, so that what else "
            "each holds is not seen either: each "
            "customer's own store and own key, a key missing or another, an export whole and with nothing of "
            "another customer, a store made already read through a link, an init and an adding whose place "
            "another run took) and the agent's judging of its files by their POSIX owner and modes (%s) - "
            "collected on Linux alone (ADR-0005 A-9, ADR-0001 D-6, ADR-0028 C-2, D-4, E-1), not run on %s"
            % (", ".join(LINUX_ALONE), system))

# ADR-0014 I-1: a test of this repository that can only run as root (the engine's watch of a protected place holds
# real marks as root alone) is in a file of this list: collected on Linux as root alone, never skipped. Elsewhere
# the gate says so in a line of its own; on GitHub's Linux the workflow runs these files as root in a step of
# their own (tests/conftest.py reads ROOT_ALONE).
ROOT_ALONE = ("tests/test_whole_watch.py", "tests/test_notice_root.py")


def root_alone_line(system=None, euid=None):
    """The line of what was not seen where this run is not root's on Linux; None where it is."""
    system = sys.platform if system is None else system
    euid = (os.geteuid() if hasattr(os, "geteuid") else 1) if euid is None else euid
    if system.startswith("linux") and euid == 0:
        return None
    return ("not seen: the tests that need root on Linux (%s) - collected as root on "
            "Linux alone (ADR-0014 I-1, ADR-0015 decision 9), not run by this run's user on %s; the workflow runs "
            "each as root on GitHub's Linux in a step of its own" % (", ".join(ROOT_ALONE), system))


# ADR-0028 A-1: a skip of this repository's own tests is taken only by one of these reasons - word for word what
# tests/needs.py gives - and only where the gate's own look, never the test's word, finds that this machine
# lacks the thing the reason names. Any other skip is red.
def holds_zones(built=None):
    """Whether this machine holds data of time zones: what this Python finds, or - whatever PYTHONTZPATH says -
    a zone's file in a folder this Python was built to look in."""
    built = sysconfig.get_config_var("TZPATH") if built is None else built
    folders = [folder for folder in (built or "").split(os.pathsep) if folder]
    return bool(zoneinfo.available_timezones()) or any(
        os.path.isfile(os.path.join(folder, "Etc", "UTC")) for folder in folders)


def holds_owners():
    """Whether this system gives a user a number, by which a file's owner is told."""
    return os.name == "posix" or hasattr(os, "geteuid")


SKIPS = (
    ("a zone by its name: this machine holds no data of time zones (ADR-0028 decision 2)", holds_zones),
    ("a file's owner by its number: this system gives a user none (ADR-0028 decision 3)", holds_owners),
)
# ADR-0028 G-1, ADR-0029 I-5: the slowest of the tests' run, as pytest names them (--durations), said in a
# line of the gate's own, green or not: pytest times a test's setup, its call and its teardown each apart
SLOWEST = 20
SLOWEST_SAID = ("the slowest of this repository's own tests, by pytest's times, a test's setup, call and "
                "teardown each apart (ADR-0028 G-1): ")
SLOWEST_NONE = "pytest named none"
SLOWEST_RE = re.compile(r"=+ slowest [0-9]+ durations =+")
DURATION_RE = re.compile(r"([0-9]+\.[0-9]+s) (call|setup|teardown) +(\S.*)")
SKIPPED_NONE = "this repository's own tests skipped for what this machine lacks (ADR-0028 A-1): none"
SKIPPED_TAKEN = ("not seen: %d of this repository's own tests, skipped for what this machine lacks, as the "
                 "gate's own look finds it (ADR-0028 A-1): %s")
# pytest's line of a skip (-rs): how many, the file and its line, and the reason whole
SKIPPED_RE = re.compile(r"SKIPPED \[([0-9]+)\] [^:]+(?::[0-9]+)?: (.*)")

OPENSSL = "/usr/bin/openssl"   # ADR-0005 C-8: the system's own, which install-server.sh --self-signed takes


def openssl_line(path=OPENSSL):
    """The line of what was not seen where the system has no openssl; None where it has one."""
    if os.path.isfile(path) and os.access(path, os.X_OK):
        return None
    return ("not seen: a certificate made by install-server.sh --self-signed, and the agent's check of it - this "
            "system has no %s, and those tests read the install's refusal in words alone (ADR-0005 C-8)" % path)


# The three answers of check (e), word for word (decision 2; ADR-0006 decision 3 and A-4).
THE_TREE = "THE TREE'S ENGINE"
NOT_THE_TREE = "NOT THE TREE'S ENGINE"
NOT_KNOWN = "NOT KNOWN"
ENGINE_INIT = ("engine", "raqib", "__init__.py")

# ADR-0006 A-1 (D-15): the lines of the engine's files check (c) finds, recorded at its bringing by file, kind and
# the digest of the line; such a line in an engine file passes only where it is in this list for that file.
ENGINE_DIR = "engine/"
ALLOWANCE = "engine/ALLOWED"
KIND_RE = re.compile(r": '.*'\Z")

# ADR-0006 A-3: the engine's own tests, run as their own run from engine/ where the tracked tree differs from MAIN
# under engine/; the skips of that run are counted and said; this repository's own are judged by SKIPS.
MAIN = "main"
ENGINE_RUN_NONE = "not seen: the engine's own tests - this tree holds no engine/tests/"
ENGINE_RUN_LINUX_ALONE = ("not seen: the engine's own tests (engine/tests/) - not run: they are made on Linux alone "
                          "(ADR-0006 D-3: the count of the engine's own skips the gate holds is measured there), and "
                          "this system is %s; %d test files of the engine are not brought, each named in engine/LEFT")
ENGINE_RUN_NOT = ("not seen: the engine's own tests (engine/tests/) - not run: %s (ADR-0006 B-3: they are run where "
                  "the working tree differs from main under engine/, in pyproject.toml or in tools/gate.py, or where "
                  "main is not found); %d test files of the engine are not brought, each named in engine/LEFT")
ENGINE_SKIPPED = ("not seen: %d of the engine's own tests, skipped by the engine itself on this system (tests of "
                  "other systems; at most %d held), %d deselected and %d test files not brought, each named with its "
                  "reason in engine/LEFT (ADR-0006 A-3, B-3)")
ENGINE_TRIGGER = ("engine", "pyproject.toml", "tools/gate.py")   # B-3: what the engine's run depends on
# B-2: the lists fixed at the engine's bringing (ADR-0006 P1.6c), held here and not by the tree's own tests alone.
BASE_LIST = "engine/BASE.sha256"
ENGINE_DOCUMENTS = ("engine/README.md", "engine/docs/GUIDE.md")   # C-1: documents, read as docs/ is
# ADR-0006 Amendment E-1: a document of the engine's that this repository changed stays a document while its
# digest is one the Table wrote here at that change (the README's sample report follows the catalog: ADR-0014).
ENGINE_DOCUMENTS_SINCE = {
    "engine/README.md": ("e0ef949f1343d36602fc9ace6e91e034e255355b99496b7d33cfe08727a01eb8",),
}
ALLOWANCE_DIGEST = "a6f8d908ad70eb47a3a3399e4f39c9e42eb69388c00d44819ca54e94c775030b"
ALLOWANCE_LINES = 595
BASE_DIGEST = "eaaba7e27958b4735beb44fae7c9d3daa95cb28dd712635adc4c0aaddad16a8b"
FIXED = (ALLOWANCE_DIGEST, ALLOWANCE_LINES, BASE_DIGEST)
# B-3: the engine's own skips, measured on Linux; more fails the run. 110 on 2026-11-30; 112 on 2026-12-02 as
# root (ADR-0014: two more files of the catalog, each a skip of the test that needs PyYAML), and three more
# where the run is not root's (the tests of the real path helper): ADR-0006 Amendment E-2.
ENGINE_SKIPS_ROOT = 112
ENGINE_SKIPS_MOST = 115


def engine_skips_most(euid=None):
    """E-2: the bound of the engine's own skips for the user this run is (root's, or another's)."""
    euid = (os.geteuid() if hasattr(os, "geteuid") else 1) if euid is None else euid
    return ENGINE_SKIPS_ROOT if euid == 0 else ENGINE_SKIPS_MOST
LEFT = "engine/LEFT"   # A-3: the engine's tests not brought, and those brought and not run, each with its reason

TITLE_A = "(a) HANDOFF.md is at most 30 lines"
TITLE_B = "(b) every tracked file outside docs/ is ASCII"
TITLE_C = "(c) no real address, host or user's name, as far as a program can tell"
TITLE_D = "(d) no tracked file is, or holds, a private key"
TITLE_E = "(e) the engine"
TITLE_F = "(f) the tests pass (python -m pytest)"
TITLE_G = "(g) the tree read is the tracked tree (git ls-files)"

# A URL: its scheme; its authority, read up to the first slash, white space or quote, braces and angle brackets
# included (A-2); and the rest of it, which the folder rule does not read (A-9).
NOT_HOSTS = ("otpauth",)   # ADR-0008 A-8: the schemes whose first part is not a host (otpauth://totp/...)
URL_RE = re.compile(r"(?<![A-Za-z0-9+.-])([A-Za-z][A-Za-z0-9+.-]*)://([^\s/?#\"'`\\()\[\]|^,;]*)([^\s\"'`<>()]*)")
VARIABLE_RE = re.compile(r"\$\{[^}]*\}|\$[A-Za-z_][A-Za-z0-9_]*|%[^%\s]+%|\{[^}]*\}|<[^>]*>|\*")
MADE_UP_LABEL = "variable"
MAIL_RE = re.compile(
    r"(?<![A-Za-z0-9._%+-])[A-Za-z0-9._%+-]+@([A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,})(?![A-Za-z0-9-])"
)
IPV4_RE = re.compile(r"(?<![0-9.])[0-9]{1,3}(?:\.[0-9]{1,3}){3}(?![0-9]|\.[0-9])")
HEX_RUN_RE = re.compile(r"[0-9A-Fa-f:.]+")
HEX_GROUP_RE = re.compile(r"[0-9A-Fa-f]{3,}")
FOLDER_RE = re.compile(r"/home/|/Users/|(?i:(?<![A-Za-z])[A-Za-z]:(?:\\+|/)users(?:\\+|/))")
FOLDER_NAME_RE = re.compile(r"[^\s/\\\"'`<>(){}\[\],;:|*$%]*")
SID_RE = re.compile(r"(?<![A-Za-z0-9-])[Ss]-1-(?:5-21|12-1)(?:-[0-9]+)+")
KEY_LINE_RES = (
    re.compile("-" * 5 + r"BEGIN [A-Z0-9 ]*PRIVATE KEY[A-Z0-9 ]*" + "-" * 5),  # PEM, a PGP block's included
    re.compile("-" * 4 + r" BEGIN [A-Z0-9 ]*PRIVATE KEY " + "-" * 4),  # the SSH2 form
    re.compile(r"PuTTY-User-Key-File-[0-9]+:"),  # a PuTTY key file's first line
)
OUTCOME_RE = re.compile(r"([0-9]+) ([a-z]+)")
NOT_OUTCOMES = ("passed", "warning", "warnings")

Result = namedtuple("Result", "ok title detail offences unseen skips slowest", defaults=((), None, None, None))
Words = namedtuple("Words", "repository commit version")


class Unknown(Exception):
    """Which engine this is cannot be read: the answer NOT KNOWN."""


def _show(value):
    return "'" + value + "'"


def _read(root, path):
    try:
        with open(os.path.join(root, path), "rb") as handle:
            return handle.read()
    except OSError:
        return None


def _lines(data):
    """The one way lines are counted and numbered: split at each newline; a last newline ends the last line."""
    lines = data.split(b"\n")
    if lines[-1] == b"":
        lines.pop()
    return lines


def _numbered(data):
    return enumerate(_lines(data), 1)


def _result(title, offences, read, unseen=None):
    offences = tuple(offences)
    if offences:
        return Result(False, title, "%d offence(s) in %d files read" % (len(offences), read), offences, unseen)
    return Result(True, title, "%d files read" % read, (), unseen)


# --- (a) ---------------------------------------------------------------------------------------------------------
def check_handoff(root, files, links=()):
    if HANDOFF not in files:
        return Result(False, TITLE_A, "HANDOFF.md is not in the tracked tree")
    if HANDOFF in links:
        return Result(False, TITLE_A, "HANDOFF.md is a symbolic link (see (g))")
    data = _read(root, HANDOFF)
    if data is None:
        return Result(False, TITLE_A, "HANDOFF.md is tracked but cannot be read")
    count = len(_lines(data))
    if count > HANDOFF_MAX_LINES:
        offence = "HANDOFF.md:%d: line %d of %d; at most %d" % (
            HANDOFF_MAX_LINES + 1, HANDOFF_MAX_LINES + 1, count, HANDOFF_MAX_LINES)
        return Result(False, TITLE_A, "%d lines" % count, (offence,))
    return Result(True, TITLE_A, "%d lines" % count)


# --- (b) ---------------------------------------------------------------------------------------------------------
def engine_documents(root):
    """ADR-0006 C-1: the engine's two documents, read as docs/ is read, each only while its digest is the one
    engine/BASE.sha256 holds for it (the base's own list, held by check (c))."""
    held = {}
    for raw in _lines(_read(root, BASE_LIST) or b""):
        digest, _sep, path = raw.decode("ascii", "replace").partition("  ")
        held[path] = digest
    found = set()
    for path in ENGINE_DOCUMENTS:
        data = _read(root, path)
        if data is not None and (held.get(path) == line_digest(data)
                                 or line_digest(data) in ENGINE_DOCUMENTS_SINCE.get(path, ())):
            found.add(path)
    return found


def check_ascii(root, files, links=()):
    offences, read = [], 0
    documents = engine_documents(root)
    for path in files:
        if path.startswith(ASCII_FREE) or path in documents:
            continue
        if not path.isascii():
            offences.append("%s: its path is not ASCII" % path)
        if path in links:
            continue
        data = _read(root, path)
        if data is None:
            offences.append("%s: tracked but cannot be read" % path)
            continue
        read += 1
        for number, line in _numbered(data):
            if not line.isascii():
                column = next(i for i, byte in enumerate(line, 1) if byte > 0x7F)
                offences.append("%s:%d: not ASCII (byte 0x%02x at column %d)" % (path, number, line[column - 1], column))
    return _result(TITLE_B, offences, read)


# --- (c) ---------------------------------------------------------------------------------------------------------
def host_allowed(host):
    """A host of a URL or a domain of a mail address the gate lets through (decision 4 (c))."""
    name = host.lower().rstrip(".")
    if name == "localhost" or name.endswith(RESERVED_SUFFIXES):
        return True
    if any(name == domain or name.endswith("." + domain) for domain in EXAMPLE_DOMAINS):
        return True
    return name in PUBLIC_HOSTS


def address_allowed(address):
    """Decision 4's addresses (the documentation ranges, loopback, unspecified), and A-7's list."""
    if address.version == 6 and address.ipv4_mapped is not None:
        address = address.ipv4_mapped
    if address.is_loopback or address.is_unspecified or str(address) in WELL_KNOWN_ADDRESSES:
        return True
    return any(address in net for net in DOCUMENTATION_NETWORKS if net.version == address.version)


def _is_address(text):
    if IPV4_RE.fullmatch(text):
        return True
    try:
        ipaddress.ip_address(text)
    except ValueError:
        return False
    return True


def _url_offences(authority, before):
    """A-2, B-1: an at-sign is refused whatever stands before it; a host that is wholly one variable form names
    nothing, whatever port stands after it; in any other, each variable form is read as one made-up label and what
    results is held to the host rule."""
    found = []
    if before == "<" and authority.endswith(">") and authority.count(">") > authority.count("<"):
        authority = authority[:-1]
    authority = authority.rstrip(".:!")
    if "@" in authority:
        found.append("a URL carries a user before its host")
        authority = authority.rpartition("@")[2]
    if not authority or VARIABLE_RE.fullmatch(authority):
        return found
    marked = VARIABLE_RE.sub("\0", authority).partition(":")[0].rstrip(".")
    if marked == "\0":
        return found                # B-1: the host is wholly one variable, whatever port stands after it
    host = marked.replace("\0", MADE_UP_LABEL)
    if host and not _is_address(host) and not host_allowed(host):
        found.append("the host of a URL is not a name the gate allows: %s" % _show(host))
    return found


def ipv6_in(run):
    """A-7: the IPv6 address in one longest run of hex digits, colons and dots, tried as it stands and with one
    colon or dot taken from either end; an address where it parses and holds a group of three or more hex digits
    or three or more colons. Returns (address, text) or None."""
    candidates = [run]
    if run[:1] in (":", "."):
        candidates.append(run[1:])
    if run[-1:] in (":", "."):
        candidates.append(run[:-1])
    if len(run) > 2 and run[:1] in (":", ".") and run[-1:] in (":", "."):
        candidates.append(run[1:-1])
    for text in candidates:
        if text.count(":") < 2:
            continue
        try:
            address = ipaddress.IPv6Address(text)
        except ValueError:
            continue
        if text.count(":") >= 3 or any(HEX_GROUP_RE.fullmatch(group) for group in text.split(":")):
            return address, text
    return None


def _folder_name(rest, windows):
    """The user's name after /home/, /Users/ or the Windows users folder, or None where it is a placeholder."""
    if not rest or rest[0] in "$*":
        return None
    for opening, closing in (("<", ">"), ("{", "}"), ("%", "%")):
        if rest[0] == opening:
            if rest.find(closing, 1) > 1:
                return None
            rest = rest[1:]
            break
    name = FOLDER_NAME_RE.match(rest).group().rstrip(".")
    if not name:
        return None
    if windows:
        if name.lower() in [placeholder.lower() for placeholder in PLACEHOLDER_USERS]:
            return None
    elif name in PLACEHOLDER_USERS:
        return None
    return name


def name_offences(line):
    """Every real-looking address, host or user's name on one line of text (decision 4 (c), A-2, A-7, A-9)."""
    found, authorities, urls = [], [], []
    for match in URL_RE.finditer(line):
        authorities.append(match.span(2))
        urls.append(match.span())
        before = line[match.start() - 1] if match.start() else ""
        if match.group(1).lower() in NOT_HOSTS:
            continue
        found.extend(_url_offences(match.group(2), before))
    for match in MAIL_RE.finditer(line):
        if any(start <= match.start() < end for start, end in authorities):
            continue
        if not host_allowed(match.group(1)):
            found.append("the domain of a mail address is not a name the gate allows: %s" % _show(match.group(1)))
    for match in IPV4_RE.finditer(line):
        parts = [int(part) for part in match.group().split(".")]
        if max(parts) > 255:
            continue
        if not address_allowed(ipaddress.IPv4Address(".".join(str(part) for part in parts))):
            found.append("an IPv4 address outside the documentation ranges: %s" % _show(match.group()))
    for match in HEX_RUN_RE.finditer(line):
        seen = ipv6_in(match.group())
        if seen is not None and not address_allowed(seen[0]):
            found.append("an IPv6 address outside the documentation range: %s" % _show(seen[1]))
    for match in FOLDER_RE.finditer(line):
        if any(start <= match.start() < end for start, end in urls):
            continue
        windows = match.group() not in ("/home/", "/Users/")
        name = _folder_name(line[match.end():], windows)
        if name is not None:
            found.append("the name after %s is not a placeholder: %s" % (match.group(), _show(name)))
    for match in SID_RE.finditer(line):
        if match.group().upper() != MADE_UP_SID:
            found.append("a security identifier of a user that is not the made-up one: %s" % _show(match.group()))
    return found


def _not_text(data):
    if b"\x00" in data:
        return "it holds a zero byte"
    try:
        data.decode("utf-8")
    except UnicodeDecodeError:
        return "it is not UTF-8"
    return None


def kind_of(reason):
    """A-1: the kind of an offence: its words without the value it shows."""
    return KIND_RE.sub("", reason)


def line_digest(raw):
    return hashlib.sha256(raw).hexdigest()


def allowance_of(path, data):
    """A-1, B-2: {(digest of the line, path, kind): how many lines of the file hold it} for every line of a file's
    text that check (c) finds."""
    found = Counter()
    for _number, raw in _numbered(data):
        for kind in sorted({kind_of(reason) for reason in name_offences(raw.decode("utf-8"))}):
            found[(line_digest(raw), path, kind)] += 1
    return found


def allowance_text(entries):
    return "".join("%s  %s  %d  %s\n" % (digest, path, count, kind) for (digest, path, kind), count in
                   sorted(entries.items(), key=lambda item: (item[0][1], item[0][0], item[0][2])))


def read_allowance(root):
    """A-1, B-2: the allowance, {(digest, path, kind): count}; empty where the tree holds none. A line not of its
    form raises: the check fails, it never passes more."""
    data = _read(root, ALLOWANCE)
    if data is None:
        return {}
    entries = {}
    for number, raw in _numbered(data):
        parts = raw.decode("ascii").split("  ", 3)
        if (len(parts) != 4 or not re.fullmatch("[0-9a-f]{64}", parts[0]) or not parts[1].startswith(ENGINE_DIR)
                or not re.fullmatch("[1-9][0-9]{0,5}", parts[2]) or (parts[0], parts[1], parts[3]) in entries):
            raise ValueError("%s:%d: not a line of the allowance" % (ALLOWANCE, number))
        entries[(parts[0], parts[1], parts[3])] = int(parts[2])
    return entries


def lists_offences(root, fixed):
    """B-2: engine/ALLOWED and engine/BASE.sha256 are those fixed at the engine's bringing - their digests, and the
    allowance's count of lines, as this file holds them."""
    allowance_digest, allowance_lines, base_digest = fixed
    found = []
    data = _read(root, ALLOWANCE)
    if data is None:
        found.append("%s: absent; the allowance fixed at the engine's bringing is held by the gate" % ALLOWANCE)
    else:
        if line_digest(data) != allowance_digest:
            found.append("%s: its digest is not the one fixed at the engine's bringing (ADR-0006 B-2)" % ALLOWANCE)
        if len(_lines(data)) != allowance_lines:
            found.append("%s: %d lines, not the %d fixed at the engine's bringing (ADR-0006 B-2)" % (
                ALLOWANCE, len(_lines(data)), allowance_lines))
    data = _read(root, BASE_LIST)
    if data is None:
        found.append("%s: absent; the base's digests fixed at the engine's bringing are held by the gate" % BASE_LIST)
    elif line_digest(data) != base_digest:
        found.append("%s: its digest is not the one fixed at the engine's bringing (ADR-0006 B-2)" % BASE_LIST)
    return found


def check_names(root, files, links=(), fixed=None):
    offences, read, passed, used, allowance = [], 0, set(), Counter(), {}
    if any(path.startswith(ENGINE_DIR) for path in files):
        offences.extend(lists_offences(root, FIXED if fixed is None else fixed))
        allowance = read_allowance(root)
    for path in files:
        for reason in name_offences(path):
            offences.append("%s: in its path: %s" % (path, reason))
        if path in links:
            continue
        data = _read(root, path)
        if data is None:
            offences.append("%s: tracked but cannot be read" % path)
            continue
        if path in NOT_TEXT_FILES:
            continue
        why = _not_text(data)
        if why:
            offences.append("%s: not read as text (%s): its names were not seen" % (path, why))
            continue
        read += 1
        for number, raw in _numbered(data):
            reasons = name_offences(raw.decode("utf-8"))
            if reasons and allowance and path.startswith(ENGINE_DIR):
                allowed = set()
                for kind in sorted({kind_of(reason) for reason in reasons}):
                    key = (line_digest(raw), path, kind)
                    used[key] += 1
                    if used[key] <= allowance.get(key, 0):   # B-2: no more often than the base held it
                        allowed.add(kind)
                if allowed:
                    passed.add((path, number))
                reasons = [reason for reason in reasons if kind_of(reason) not in allowed]
            for reason in reasons:
                offences.append("%s:%d: %s" % (path, number, reason))
    result = _result(TITLE_C, offences, read)
    if passed:
        result = result._replace(detail="%s; %d line(s) of the engine passed by the allowance fixed at its bringing "
                                 "(ADR-0006 A-1, D-15)" % (result.detail, len(passed)))
    return result


# --- (d) ---------------------------------------------------------------------------------------------------------
def check_keys(root, files, links=()):
    offences, read = [], 0
    for path in files:
        lowered = path.lower()
        for suffix in KEY_STORE_SUFFIXES:
            if lowered.endswith(suffix):
                offences.append("%s: named as a key store (%s)" % (path, suffix))
                break
        if path in links:
            continue
        data = _read(root, path)
        if data is None:
            offences.append("%s: tracked but cannot be read" % path)
            continue
        read += 1
        for number, raw in _numbered(data):
            text = raw.decode("latin-1")
            if any(pattern.search(text) for pattern in KEY_LINE_RES):
                offences.append("%s:%d: a private key begins here" % (path, number))
    return _result(TITLE_D, offences, read)


# --- (e) ---------------------------------------------------------------------------------------------------------
def read_words(root):
    """The three words of raqib2/engine.py, read as text: the tree's code is not run to learn them."""
    with open(os.path.join(root, "raqib2", "engine.py"), "rb") as handle:
        tree = ast.parse(handle.read())
    words = {}
    for node in tree.body:
        if (isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name)
                and isinstance(node.value, ast.Constant) and isinstance(node.value.value, str)):
            words[node.targets[0].id] = node.value.value
    return Words(words["REPOSITORY"], words["COMMIT"], words["VERSION"])


def site_folders():
    """The folders this Python installs into: its own, and the user's where the user's are read."""
    paths = sysconfig.get_paths()
    folders = {paths["purelib"], paths["platlib"]}
    if site.ENABLE_USER_SITE:
        folders.add(site.getusersitepackages())
    return sorted(folders)


class TreeEngine:
    """The reader of decision 3's check (ADR-0006 A-4): the version the tree's engine says (engine/raqib/__init__.py,
    read as text, not run), and every other engine this Python has installed - a distribution named raqib, or a
    module raqib in a folder it installs into."""

    def __init__(self, root, sites=None, distributions=None):
        self.root = root
        self.sites = sites
        self.distributions = distributions or (lambda: list(importlib.metadata.distributions(name="raqib")))

    def version(self):
        try:
            with open(os.path.join(self.root, *ENGINE_INIT), "rb") as handle:
                tree = ast.parse(handle.read())
        except OSError as exc:
            raise Unknown("the tree holds no engine at engine/raqib/ (%s)" % type(exc).__name__)
        except (SyntaxError, ValueError):
            raise Unknown("engine/raqib/__init__.py cannot be read as Python")
        for node in tree.body:
            if (isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name)
                    and node.targets[0].id == "__version__" and isinstance(node.value, ast.Constant)
                    and isinstance(node.value.value, str) and node.value.value):
                return node.value.value
        raise Unknown("the tree's engine says no version of itself")

    def others(self):
        found = ["a distribution raqib %s in %s" % (dist.version, dist.locate_file("")) for dist in self.distributions()]
        for folder in (site_folders() if self.sites is None else self.sites):
            for name in ("raqib", "raqib.py"):
                if os.path.exists(os.path.join(folder, name)):
                    found.append("a module %s in %s" % (name, folder))
        return found


def check_engine(reader, words):
    """THE TREE'S ENGINE, NOT THE TREE'S ENGINE or NOT KNOWN, from what `reader` reads (ADR-0006 decision 3, A-4)."""
    def answer(ok, detail):
        return Result(ok, TITLE_E, detail, (), ENGINE_NOT_CHECKED)
    try:
        version = reader.version()
    except Unknown as exc:
        return answer(False, "%s: %s" % (NOT_KNOWN, exc))
    try:
        others = reader.others()
    except Unknown as exc:
        return answer(False, "%s: what this Python has installed cannot be read: %s" % (NOT_KNOWN, exc))
    differs = []
    if version != words.version:
        differs.append("the tree's engine says %s, raqib2/engine.py %s" % (_show(version), _show(words.version)))
    if others:
        differs.append("another engine is installed beside it: %s" % "; ".join(others))
    if differs:
        return answer(False, "%s: %s" % (NOT_THE_TREE, "; ".join(differs)))
    return answer(True, "%s: version %s at engine/raqib/, and no other installed beside it" % (THE_TREE, version))


def _engine(root, reader, words):
    if words is None:
        try:
            words = read_words(root)
        except (OSError, SyntaxError, ValueError, KeyError) as exc:
            return Result(False, TITLE_E, "the engine's words cannot be read from raqib2/engine.py (%s)"
                          % type(exc).__name__)
    return check_engine(reader or TreeEngine(root), words)


# --- (f) ---------------------------------------------------------------------------------------------------------
ERRORS_LINES, ERRORS_WIDTH = 120, 240   # ADR-0010 H-3: the lines of pytest's error stream the gate prints at most
TIMEOUT_MARK = "Timeout ("   # the first words of what faulthandler writes when a test waits past its bound
THREAD = re.compile(r"(Current thread|Thread) 0x[0-9a-fA-F]+")   # the head of one thread's stack in that dump
TEST_FRAMES = ("pytest_pyfunc_call", "_pytest", "runtestprotocol")   # frames of the thread that runs a test
RUN_MINUTES = 60   # ADR-0011 A-8, ADR-0023 I-9: a run of pytest the gate ends past this (slowest seen: past thirty)
PART_MINUTES = 40   # ADR-0028 B-1: the same bound of a run told a part, shorter than the sixty of its job
RUN_ENDED = -999   # the exit the gate gives a run it ended at its bound
DATABASES = "RAQIB2_TEST_DATABASES"   # A-8: the tests' databases, whose address is never printed
DATABASES_WORD = "(the tests' databases)"


# ADR-0028 B-1: the tests in parts. The files are those pytest collects by their names (its own two patterns)
# under tests/, but those tests/conftest.py keeps out on this system (LINUX_ALONE, ROOT_ALONE), which the gate
# says in lines of their own; each part takes every N-th of them by their sorted names, so that the parts share
# no file and are together the whole.
PART_RE = re.compile(r"([1-9][0-9]?)/([1-9][0-9]?)")
PART_WORDS = "--part K/N: the K-th of N parts, K from 1 to N, N at most 99"


def part_of(text):
    """(K, N) of the words K/N; ValueError where they name no part."""
    found = PART_RE.fullmatch(text)
    if found is None or int(found.group(1)) > int(found.group(2)):
        raise ValueError("the part told is not one (%s)" % PART_WORDS)
    return int(found.group(1)), int(found.group(2))


def test_files(root, system=None, euid=None):
    """B-1: the test files a run told no part collects on this system, sorted by their names (a path as git
    writes it)."""
    left = set(LINUX_ALONE if linux_alone_line(system) is not None else ()) | set(
        ROOT_ALONE if root_alone_line(system, euid) is not None else ())
    found = []
    for folder, folders, names in os.walk(os.path.join(root, "tests")):
        folders[:] = [name for name in folders if name != "__pycache__" and not name.startswith(".")]
        place = os.path.relpath(folder, root).replace(os.sep, "/")
        found += [place + "/" + name for name in names if name.endswith(".py") and (
            name.startswith("test_") or name.endswith("_test.py"))]
    return sorted(set(found) - left)


def part_files(files, part):
    """B-1: the files of one part (K, N) of a sorted list of them."""
    return files[part[0] - 1::part[1]]


def _ran(command, cwd, env, minutes=RUN_MINUTES):
    """A-8: a run of pytest, ended by the gate past its minutes: (exit, standard output, error stream)."""
    try:
        done = subprocess.run(command, cwd=cwd, capture_output=True, env=env, timeout=minutes * 60)
    except subprocess.TimeoutExpired as exc:
        return (RUN_ENDED, (exc.stdout or b"").decode("utf-8", "replace"),
                (exc.stderr or b"").decode("utf-8", "replace"))
    return done.returncode, done.stdout.decode("utf-8", "replace"), done.stderr.decode("utf-8", "replace")


def database_parts(url):
    """ADR-0011 C-6: what of one database's address stands alone in a driver's words - its host (with its port, and
    without), and its database's name; none of a text that is no URL."""
    try:
        parts = urllib.parse.urlsplit(url)
        host, port = parts.hostname, parts.port
    except ValueError:
        return set()
    if not parts.scheme or not parts.netloc:
        return set()
    found = {urllib.parse.unquote(parts.path.lstrip("/"))}
    if host:
        found |= {host, "%s:%s" % (host, port) if port else host, "[%s]" % host if ":" in host else host}
    return {part for part in found if part}


def masked(line):
    """A-8, C-6: the tests' databases' address, where it appears, replaced by a word - the whole string, each of its
    URLs, and each URL's host and its database's name where they stand alone."""
    value = os.environ.get(DATABASES, "")
    urls = {part for part in re.split(r"[,\s]+", value) if part}
    parts = {value.strip()} | urls | {p for url in urls for p in database_parts(url)}
    for part in sorted(parts, key=len, reverse=True):
        if part:
            line = line.replace(part, DATABASES_WORD)
    return line


def run_pytest(root, files=(), minutes=RUN_MINUTES):
    """The tests' run (A-4): no PYTEST_ADDOPTS or PYTEST_PLUGINS, no bytecode written; its standard output,
    each failure, error and skip named at its end (-rfEs; ADR-0028 A-1), and its error stream kept beside it
    (ADR-0010 H-3). ADR-0028 B-2: not -q, so that a line is begun for each file with its name, and a mark for
    each test that ended follows it: what a run the gate ended is read by (stood). B-1: files, a part's own;
    none, all. ADR-0028 G-1: its SLOWEST slowest named by pytest before that end (slowest_said)."""
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONIOENCODING="utf-8")
    env.pop("PYTEST_ADDOPTS", None)
    env.pop("PYTEST_PLUGINS", None)
    return _ran([sys.executable, "-m", "pytest", "-rfEs", "--durations=%d" % SLOWEST, "-p",
                 "no:cacheprovider"] + list(files), root, env, minutes)


def error_lines(errors):
    """ADR-0010 H-3: pytest's error stream, bounded, as the gate prints it where the run did not end green - from
    the line where a test waited past its bound (faulthandler names it and every thread's stack) where there is
    one, else its last lines; each line made ASCII and cut to its width."""
    lines = [masked(line) for line in (errors or "").splitlines() if line.strip()]
    if not lines:
        return ()
    marked = [n for n, line in enumerate(lines) if line.startswith(TIMEOUT_MARK)]
    if marked:   # A-8: the thread that ran the test first, wherever it lies in the dump, then the others
        dump = lines[marked[0]:]
        heads = [n for n, line in enumerate(dump) if THREAD.match(line)] + [len(dump)]
        blocks = [dump[a:b] for a, b in zip(heads, heads[1:])]
        first = ([b for b in blocks if b[0].startswith("Current thread")] +
                 [b for b in blocks if any(frame in line for line in b for frame in TEST_FRAMES)] + blocks[:1])
        ordered = ([first[0]] + [b for b in blocks if b is not first[0]]) if blocks else []
        lines = (dump[:heads[0]] + [line for b in ordered for line in b])[:ERRORS_LINES]
    else:
        lines = lines[-ERRORS_LINES:]
    plain = ["".join(ch if " " <= ch <= "~" else "?" for ch in line)[:ERRORS_WIDTH] for line in lines]
    return ("pytest's error stream (ADR-0010 H-3), %d lines of it:" % len(plain),) + tuple("| " + line
                                                                                          for line in plain)


def read_left(root):
    """A-3: [(a test file or a test's id under engine/, its reason)] of engine/LEFT; empty where there is none."""
    data = _read(root, LEFT)
    if data is None:
        return []
    left = []
    for number, raw in _numbered(data):
        name, _sep, why = raw.decode("ascii").partition("  ")
        if not name.startswith("tests/") or not why.strip():
            raise ValueError("%s:%d: not a line of the list of what was left" % (LEFT, number))
        left.append((name, why.strip()))
    return left


def engine_command(root):
    """A-3: the engine's own run, from engine/; a test engine/LEFT names by its id is deselected."""
    command = [sys.executable, "-m", "pytest", "-p", "no:cacheprovider", "tests"]   # B-2: a line a file
    for name, _why in read_left(root):
        if "::" in name:
            command += ["--deselect", "engine/" + name]   # an id is read from the rootdir, the tree's root
    return command


def run_engine_tests(root):
    """A-3: the engine's own run, from engine/, as the public repository ran its tests; no bytecode written."""
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONIOENCODING="utf-8")
    env.pop("PYTEST_ADDOPTS", None)
    env.pop("PYTEST_PLUGINS", None)
    return _ran(engine_command(root), os.path.join(root, "engine"), env)   # A-8: kept, and bounded, as ours


def engine_differs(root, git="git", main=MAIN):
    """B-3: (True, words) where the working tree - what git tracks and what it does not - differs from main under
    engine/, in pyproject.toml or in tools/gate.py; (False, words) where it does not; (None, words) where git cannot
    tell, as where main is not found - and then the run is made."""
    where = "under engine/, in pyproject.toml or in tools/gate.py"
    try:
        done = subprocess.run([git, "-C", root, "diff", "--quiet", main, "--"] + list(ENGINE_TRIGGER),
                              capture_output=True, env=_git_env())
        if done.returncode == 0:
            others = subprocess.run([git, "-C", root, "ls-files", "--others", "--exclude-standard", "-z", "--"]
                                    + list(ENGINE_TRIGGER), capture_output=True, env=_git_env())
    except OSError as exc:
        return None, "git cannot be run (%s)" % type(exc).__name__
    if done.returncode == 1:
        return True, "the working tree differs from %s %s" % (main, where)
    if done.returncode != 0:
        return None, "whether the working tree differs from %s %s cannot be told (git says: %s)" % (
            main, where, _first_line(done.stderr))
    if others.returncode != 0:
        return None, "the files git does not track cannot be listed (git says: %s)" % _first_line(others.stderr)
    if others.stdout.strip(b"\0"):
        return True, "the working tree holds files git does not track %s" % where
    return False, "the working tree does not differ from %s %s" % (main, where)


def _summary(output):
    lines = [line.strip() for line in output.splitlines() if line.strip()]
    summary = lines[-1].strip("= ") if lines else "pytest said nothing on its standard output"
    return lines, summary, OUTCOME_RE.findall(summary.partition(" in ")[0])


# ADR-0028 B-2: pytest's own lines of how far it is - how many tests it collected (and chose, where some were
# deselected), and a file's line: its name, a mark for each test that ended, and how much of the whole is done;
# a long file's marks go on on lines with no name
COLLECTED_RE = re.compile(r"collected ([0-9]+) items?(?:.* ([0-9]+) selected)?.*")
FILE_RE = re.compile(r"(?:(\S+\.py)(?: |\Z))?([.FEsxX]*)(?: *\[ *[0-9]+%\])?")


def stood(output):
    """B-2: where a run the gate ended stood, in words, from its own output: how many tests had ended, of how
    many collected where it says that, and the last file it names. (A test that ended and whose clearing up then
    failed has two marks, and is counted twice.)"""
    collected, ended, last = None, 0, None
    for line in output.splitlines():
        found = COLLECTED_RE.fullmatch(line.strip())
        if found:
            collected = found.group(2) or found.group(1)
            continue
        if collected is not None and line.startswith("==="):
            break   # the tests had all ended: the report of the run begins
        found = FILE_RE.fullmatch(line.rstrip())
        if found:
            last = found.group(1) or last
            ended += len(found.group(2))
    whole = ", of %s collected" % collected if collected is not None else " (of how many is not said)"
    return "%d tests had ended%s; %s" % (ended, whole, "the last file its output names is %s" % last.replace(
        "\\", "/") if last else "its output names no file")


def judged_skips(lines, skipped):
    """ADR-0028 A-1: the skips of this repository's own run, judged - (the line that says their count by reason,
    the offences: none where each skip is taken). lines: pytest's output; skipped: the count its last line says,
    which the skips it names with their reasons must come to."""
    looks, taken, offences, named = dict(SKIPS), Counter(), [], 0
    for line in lines:
        found = SKIPPED_RE.fullmatch(line)
        if not found:
            continue
        number, reason = int(found.group(1)), found.group(2)
        named += number
        if reason not in looks:
            offences.append("%s - not one of the gate's fixed reasons (ADR-0028 A-1)" % masked(line))
        elif looks[reason]():
            offences.append("%s - the gate's own look finds that this machine holds it (ADR-0028 A-1)"
                            % masked(line))
        else:
            taken[reason] += number
    if named != skipped:
        offences.append("%d skipped, and %d named with a reason (ADR-0028 A-1)" % (skipped, named))
    if not skipped and not named:
        return SKIPPED_NONE, ()
    by_reason = "; ".join("%d - %s" % (taken[reason], reason) for reason, _look in SKIPS if taken[reason])
    return SKIPPED_TAKEN % (sum(taken.values()), by_reason) if taken else None, tuple(offences)


def slowest_said(output):
    """ADR-0028 G-1: the gate's line of the slowest tests, read from the part of pytest's output that names them
    (its last of that head, to the next head); a run that named none - each too short for pytest to say, or a
    run ended before its end - is said so."""
    named, reading = [], False
    for line in output.splitlines():
        line = line.strip()
        if SLOWEST_RE.fullmatch(line):
            named, reading = [], True
        elif line.startswith("==="):
            reading = False
        elif reading and DURATION_RE.fullmatch(line):
            named.append("%s %s %s" % DURATION_RE.fullmatch(line).groups())
    return SLOWEST_SAID + (masked("; ".join(named)) if named else SLOWEST_NONE)


def _our_tests(root, runner, pytest_found, part=None):
    """This repository's own run: all of it, or a part (ADR-0028 B-1), which its line says, green or not."""
    if part is None:
        return _tests_run(root, runner, pytest_found)
    files = test_files(root)
    mine = part_files(files, part)
    if not mine:   # never a run given no file: pytest would take it for the whole
        result = Result(False, TITLE_F, "no test file is of this part")
    else:
        result = _tests_run(root, runner, pytest_found, mine)
    said = "part %d of %d, %d of the %d test files collected on this system (ADR-0028 B-1)" % (
        part + (len(mine), len(files)))
    return result._replace(detail="%s: %s" % (said, result.detail))


def _tests_run(root, runner, pytest_found, files=None):
    if pytest_found is None:
        pytest_found = importlib.util.find_spec("pytest") is not None
    if not pytest_found:
        return Result(False, TITLE_F, "pytest is not installed for this Python: the tests cannot run here")
    minutes = RUN_MINUTES if files is None else PART_MINUTES
    ran = (runner or run_pytest)(root) if files is None else (runner or run_pytest)(root, files, minutes)
    return _tests_judged(ran, minutes)._replace(slowest=slowest_said(ran[1]))


def _tests_judged(ran, minutes):
    """What a run of this repository's tests is, by its exit and pytest's own output."""
    code, output = ran[0], ran[1]
    lines, summary, counts = _summary(output)
    passed = sum(int(number) for number, word in counts if word == "passed")
    skips, refused = judged_skips(lines, sum(int(number) for number, word in counts if word == "skipped"))
    aside = NOT_OUTCOMES + (() if refused or not passed else ("skipped",))   # A-1: every skip taken
    others = ["%s %s" % (number, word) for number, word in counts if word not in aside]
    offences = tuple(masked(line) for line in lines if line.startswith(("FAILED ", "ERROR "))) + refused
    summary = masked(summary)
    green = code == 0 and passed > 0 and not others and not refused
    if not green:   # H-3: what names a test that waited reaches the log
        offences += error_lines(ran[2] if len(ran) > 2 else "")
    if code == RUN_ENDED:   # A-8: the run itself has a bound of time; ADR-0028 B-2: and says where it stood
        return Result(False, TITLE_F, "the tests' run was ended by the gate at its bound of %d minutes: %s" % (
            minutes, masked(stood(output))), offences)
    if green:
        return Result(True, TITLE_F, summary, skips=skips)
    if others or refused:
        return Result(False, TITLE_F, "not every test passed - %s; a test that did not run is not a test that "
                      "passed (pytest exit %d): %s" % (", ".join(others) or "its skips cannot be read", code,
                                                       summary), offences, skips=skips)
    if code == 5:
        return Result(False, TITLE_F, "no test ran (%s)" % summary, offences)
    if code == 0:
        return Result(False, TITLE_F, "the count of tests passed cannot be read (%s)" % summary, offences)
    return Result(False, TITLE_F, "the tests do not pass (pytest exit %d): %s" % (code, summary), offences)


def check_tests(root, runner=None, pytest_found=None, engine_runner=None, differs=None, skips_most=None,
                system=None, part=None):
    """This repository's tests, whose skips are refused but those of a thing this machine lacks (ADR-0028 A-1);
    then, where A-3 asks it, the engine's own run, whose skips (tests of other systems) are counted and said in
    a line of what was not seen. part (ADR-0028 B-1): of this repository's tests alone; the engine's run is
    made, or not, by its own rule whatever the part."""
    ours = _our_tests(root, runner, pytest_found, part)
    if not os.path.isdir(os.path.join(root, "engine", "tests")):
        return ours._replace(unseen=ENGINE_RUN_NONE)
    left = read_left(root)
    ids = sum(1 for name, _why in left if "::" in name)
    files = len(left) - ids
    skips_most = engine_skips_most() if skips_most is None else skips_most
    system = sys.platform if system is None else system
    if not system.startswith("linux"):   # ADR-0007 A-8: the gate's own rule, said in its own line
        return ours._replace(unseen=ENGINE_RUN_LINUX_ALONE % (system, files))
    changed, why = (differs or engine_differs)(root)
    if changed is False:
        return ours._replace(unseen=ENGINE_RUN_NOT % (why, files))
    ran = (engine_runner or run_engine_tests)(root)
    code, output = ran[0], ran[1]
    lines, summary, counts = _summary(output)
    passed = sum(int(number) for number, word in counts if word == "passed")
    skipped = sum(int(number) for number, word in counts if word == "skipped")
    deselected = sum(int(number) for number, word in counts if word == "deselected")
    others = ["%s %s" % (number, word) for number, word in counts
              if word not in NOT_OUTCOMES + ("skipped", "deselected")]
    engine_ok = code == 0 and passed > 0 and not others
    detail = "%s; the engine's own run (engine/; %s): %s" % (ours.detail, why, summary)
    if code == RUN_ENDED:
        detail += " - the engine's run was ended by the gate at its bound of %d minutes: %s" % (
            RUN_MINUTES, stood(output))
    elif not engine_ok:
        detail += " - the engine's run does not pass (pytest exit %d)" % code
    if deselected != ids:   # B-3: --deselect is a prefix; the count holds it to engine/LEFT's ids
        engine_ok = False
        detail += " - %d deselected, not the %d ids engine/LEFT names" % (deselected, ids)
    if skipped > skips_most:
        engine_ok = False
        detail += " - %d skipped by the engine, past the %d the gate holds" % (skipped, skips_most)
    offences = ours.offences + tuple("engine/tests: " + line for line in lines
                                     if line.startswith(("FAILED ", "ERROR ")))
    if not engine_ok:   # A-8: the engine's run's error stream kept and printed as ours is
        offences += tuple("engine/tests: " + line for line in error_lines(ran[2] if len(ran) > 2 else ""))
    return Result(ours.ok and engine_ok, TITLE_F, detail, offences,
                  ENGINE_SKIPPED % (skipped, skips_most, deselected, files), ours.skips, ours.slowest)


# --- (g) ---------------------------------------------------------------------------------------------------------
def _git_env():
    env = dict(os.environ)
    for name in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE"):
        env.pop(name, None)
    return env


def _first_line(data):
    text = data.decode("utf-8", "replace").strip()
    return text.splitlines()[0] if text else "nothing"


def parse_ls_files(output):
    """(mode, path) for each tracked path in the output of `git ls-files -s -z`, each path once."""
    entries, seen = [], set()
    for item in output.decode("utf-8", "surrogateescape").split("\0"):
        meta, _, path = item.partition("\t")
        if not path or path in seen:
            continue
        seen.add(path)
        entries.append((meta.split(" ")[0], path))
    return entries


def judge_tracked(entries):
    """The line of check (g) for the tracked paths and their modes: a symbolic link is refused (A-3)."""
    if not entries:
        return None, Result(False, TITLE_G, "git ls-files lists no file")
    links = [path for mode, path in entries if mode == LINK_MODE]
    detail = "%d files listed by git ls-files" % len(entries)
    if links:
        offences = tuple("%s: a symbolic link, refused: the gate does not follow it, and a link is not the same "
                         "thing on every system" % path for path in links)
        return entries, Result(False, TITLE_G, "%s, %d of them symbolic links" % (detail, len(links)), offences)
    return entries, Result(True, TITLE_G, detail)


def list_tracked(root, git="git"):
    """The tracked (mode, path) entries under `root` by `git ls-files`, or None, with the line of check (g)."""
    def run(*args):
        return subprocess.run([git, "-C", root] + list(args), capture_output=True, env=_git_env())
    try:
        top = run("rev-parse", "--show-cdup")
    except OSError as exc:
        return None, Result(False, TITLE_G, "git cannot be run here (%s): the tracked tree cannot be listed"
                            % type(exc).__name__)
    if top.returncode != 0:
        return None, Result(False, TITLE_G, "the root given is not a git checkout git will read: git says: %s"
                            % _first_line(top.stderr))
    if top.stdout.strip():
        return None, Result(False, TITLE_G, "the root given is inside a git checkout but is not its top")
    listed = run("ls-files", "-s", "-z")
    if listed.returncode != 0:
        return None, Result(False, TITLE_G, "git ls-files failed (exit %d): git says: %s"
                            % (listed.returncode, _first_line(listed.stderr)))
    return judge_tracked(parse_ls_files(listed.stdout))


# --- the gate ----------------------------------------------------------------------------------------------------
def _guarded(title, check, *args):
    """A check that raises is that check failed, with the kind and the words (A-5)."""
    try:
        return check(*args)
    except Exception as exc:
        return Result(False, title, "the check raised %s: %s" % (type(exc).__name__, exc))


def gate(root, reader=None, runner=None, pytest_found=None, words=None, git="git", engine_runner=None,
         differs=None, part=None):
    """Run every check on the tree at `root` - of the tests a part alone, where one is told; return the exit
    code and the lines to print."""
    try:
        entries, tracked = list_tracked(root, git)
    except Exception as exc:
        entries, tracked = None, Result(False, TITLE_G, "the check raised %s: %s" % (type(exc).__name__, exc))
    results = []
    if entries is None:
        for title in (TITLE_A, TITLE_B, TITLE_C, TITLE_D):
            results.append(Result(False, title, "cannot run: the tracked tree is not known (see (g))"))
    else:
        files = [path for _mode, path in entries]
        links = frozenset(path for mode, path in entries if mode == LINK_MODE)
        for title, check in ((TITLE_A, check_handoff), (TITLE_B, check_ascii), (TITLE_C, check_names),
                             (TITLE_D, check_keys)):
            results.append(_guarded(title, check, root, files, links))
    results.append(_guarded(TITLE_E, _engine, root, reader, words))
    results.append(_guarded(TITLE_F, functools.partial(check_tests, part=part), root, runner, pytest_found,
                            engine_runner, differs))
    results.append(tracked)
    lines = []
    for result in results:
        lines.append("%-4s %s: %s" % ("ok" if result.ok else "FAIL", result.title, result.detail))
        lines.extend("       " + offence for offence in result.offences)
    lines += [result.skips for result in results if result.skips]   # ADR-0028 A-1: by reason, or none
    lines += [result.slowest for result in results if result.slowest]   # ADR-0028 G-1
    lines += [result.unseen for result in results if result.title == TITLE_F and result.unseen]   # A-3
    lines += list(UNSEEN_LINES)
    if openssl_line():
        lines.append(openssl_line())
    if linux_alone_line() is not None:
        lines.append(linux_alone_line())
    if root_alone_line() is not None:
        lines.append(root_alone_line())
    green = all(result.ok for result in results)
    lines.append("GATE: GREEN" if green else "GATE: RED")
    return (0 if green else 1), lines


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    part = None
    if "--part" in argv:   # ADR-0028 B-1: a part that is none is red, and nothing is run in its place
        at = argv.index("--part")
        told = argv[at + 1:at + 2]
        del argv[at:at + 2]
        try:
            part = part_of(told[0] if told else "")
        except ValueError as exc:
            print("FAIL %s\nGATE: RED" % exc)
            return 1
    root = argv[0] if argv else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    code, lines = gate(root, part=part)
    for line in lines:
        print(line.encode("ascii", "backslashreplace").decode("ascii"))
    return code


if __name__ == "__main__":
    sys.exit(main())
